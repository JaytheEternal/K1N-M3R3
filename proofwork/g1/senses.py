"""Spec FP1 part S: the brain SENSE TABLE (GPU worlds only).

A world's senses are rows of text in GlobeParams.brain_table, split by ';':
    SLOT KIND [LAYER] [key=value ...]
e.g. "0 noise size=127; 1 slope_u food shift=10; 2 slope_v food shift=10; 4 rel_u food scale=512 floor=64;
      6 level light shift=8; 7 energy at_split=31"
An empty table means: the rows today's four knobs give (brain_senses, brain_noise, brain_const, sense_shift),
so every world made before FP1 senses exactly as before.

rows(p) -> (32, 4) uint32 array for the GPU (PParams.rows) and the number of rows used.
Row layout (vec4<u32>): x = slot | kind << 8 | layer << 16 | flags << 24, y = a, z = b, w = 0.
"""
import numpy as np

MAX_ROWS = 32
N_SLOTS = 64

# kind name -> (code, needs a layer, {key: (default or None = required, lo, hi)}, axis flag)
KINDS = {
    "noise":   (1, False, {"size": (127, 0, 127), "salt": (9, 0, 2 ** 31)}, 0),
    "const":   (2, False, {"value": (None, -127, 127)}, 0),
    "slope_u": (3, True, {"shift": (10, 0, 30), "scramble": (0, 0, 1), "salt": (300, 0, 2 ** 31)}, 0),
    "slope_v": (3, True, {"shift": (10, 0, 30), "scramble": (0, 0, 1), "salt": (301, 0, 2 ** 31)}, 1),
    "rel_u":   (4, True, {"scale": (None, 1, 2 ** 20), "floor": (None, 1, 2 ** 31), "scramble": (0, 0, 1),
                          "salt": (300, 0, 2 ** 31)}, 0),
    "rel_v":   (4, True, {"scale": (None, 1, 2 ** 20), "floor": (None, 1, 2 ** 31), "scramble": (0, 0, 1),
                          "salt": (301, 0, 2 ** 31)}, 1),
    "level":   (5, True, {"shift": (0, 0, 30)}, 0),
    "energy":  (6, False, {"at_split": (31, 1, 127)}, 0),   # 31: the E1 cap (4 x split) reads 124, no saturation
}
LIGHT = 32          # layer code of 'light' (this step's sunlight per square, after the weather multiplier)
NOT_YET = {"trees": "the 'trees' layer arrives with the forests (spec FP1 part F)",
           "crowd": "the 'crowd' layer is reserved for the brain v2 neighbour sense"}


def layer_code(name, F):
    n = name.lower()
    if n == "food":
        return 0
    if n == "detritus":
        return 1
    if n == "light":
        return LIGHT
    if n.startswith("ch") and n[2:].isdigit() and int(n[2:]) < F:
        return int(n[2:])
    if n in NOT_YET:
        raise ValueError(NOT_YET[n])
    raise ValueError(f"unknown layer '{name}' (food, detritus, ch0..ch{F - 1}, light)")


def default_text(p):
    """Today's senses as table text (spec LS1 knobs)."""
    rows = [f"0 noise size={p.brain_noise}", f"3 const value={p.brain_const}"]
    if p.brain_senses >= 1:
        sc = 1 if p.brain_senses == 2 else 0
        rows += [f"1 slope_u food shift={p.sense_shift} scramble={sc}",
                 f"2 slope_v food shift={p.sense_shift} scramble={sc}"]
    return "; ".join(rows)


def parse(text, F):
    """text -> list of (slot, kind code, layer code, flags, a, b). Raises ValueError with a plain message."""
    out = []
    seen = set()
    for raw in text.split(";"):
        words = raw.split()
        if not words:
            continue
        if len(out) == MAX_ROWS:
            raise ValueError(f"more than {MAX_ROWS} sense rows")
        if not words[0].isdigit() or int(words[0]) >= N_SLOTS:
            raise ValueError(f"'{raw.strip()}': the slot must be a number 0..{N_SLOTS - 1}")
        slot = int(words[0])
        if slot in seen:
            raise ValueError(f"slot {slot} is used twice")
        seen.add(slot)
        if len(words) < 2 or words[1].lower() not in KINDS:
            raise ValueError(f"'{raw.strip()}': unknown kind (one of {', '.join(KINDS)})")
        kname = words[1].lower()
        code, needs_layer, keys, axis = KINDS[kname]
        rest = words[2:]
        layer = 0
        if needs_layer:
            if not rest or "=" in rest[0]:
                raise ValueError(f"'{raw.strip()}': {kname} needs a layer")
            layer = layer_code(rest[0], F)
            rest = rest[1:]
        vals = {}
        for kv in rest:
            k, eq, v = kv.partition("=")
            k = k.lower()
            if not eq or k not in keys:
                raise ValueError(f"'{raw.strip()}': unknown setting '{kv}' (for {kname}: {', '.join(keys)})")
            try:
                vals[k] = int(v)
            except ValueError:
                raise ValueError(f"'{raw.strip()}': {k} must be a whole number")
        for k, (dflt, lo, hi) in keys.items():
            if k not in vals:
                if dflt is None:
                    raise ValueError(f"'{raw.strip()}': {kname} needs {k}=")
                vals[k] = dflt
            if not lo <= vals[k] <= hi:
                raise ValueError(f"'{raw.strip()}': {k} must be {lo}..{hi}")
        flags = axis | (vals.get("scramble", 0) << 1)
        if code == 1:
            a, b = vals["size"], vals["salt"]
        elif code == 2:
            a, b = vals["value"] & 0xFFFFFFFF, 0
        elif code == 3:
            a, b = vals["shift"], vals["salt"]
        elif code == 4:
            a, b = vals["scale"], vals["floor"]   # rel rows keep their scramble salt in the w lane
        elif code == 5:
            a, b = vals["shift"], 0
        else:
            a, b = vals["at_split"], 0
        out.append((slot, code, layer, flags, a, b, vals.get("salt", 0) if code == 4 else 0))
    return out


def rows(p):
    """GlobeParams -> ((MAX_ROWS, 4) uint32, n_rows) for the GPU."""
    if p.brain_table.strip():
        if (p.brain_senses, p.brain_noise, p.brain_const, p.sense_shift) != (0, 127, 0, 10):
            raise ValueError("use either a sense table or the old sense settings (senses, noise, constant, "
                             "shift), not both")
        text = p.brain_table
    else:
        text = default_text(p)
    parsed = parse(text, p.F)
    arr = np.zeros((MAX_ROWS, 4), np.uint32)
    for k, (slot, code, layer, flags, a, b, w) in enumerate(parsed):
        arr[k] = (slot | (code << 8) | (layer << 16) | (flags << 24), a, b, w)
    return arr, len(parsed)
