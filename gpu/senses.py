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
    # spec BV2 v2: centred level. y = med, z = div, w = centre (i32 two's complement), flags bit 2 = others.
    "clevel":  (7, True, {"med": (None, 0, 2 ** 31), "div": (None, 1, 2 ** 31),
                         "centre": (0, -127, 127), "others": (0, 0, 1)}, 0),
    # spec SPACING C1: touch, the direct rows 20..22; axis (0..2) picks the slot (20 + axis), full is required
    "touch":   (8, False, {"axis": (None, 0, 2), "full": (None, 1, 2 ** 31 - 1)}, 0),
}
LIGHT = 32          # layer code of 'light' (this step's sunlight per square, after the weather multiplier)
ENERGY = 33         # layer code of 'energy' (the creature's OWN energy; not a square value: parts ROW_E)
TREES = 34          # layer code of 'trees' (forest cover of the square: 0 or 255; needs a forest world)
CROWD = 35          # layer code of 'crowd' (number of LIVING creatures on the square, the creature included)
NOT_YET = {}        # (spec BV2 v2: 'trees' and 'crowd' arrived; every layer name is known now)


def layer_code(name, F):
    n = name.lower()
    if n == "food":
        return 0
    if n == "detritus":
        return 1
    if n == "light":
        return LIGHT
    if n == "energy":
        return ENERGY
    if n == "trees":
        return TREES
    if n == "crowd":
        return CROWD
    if n.startswith("ch") and n[2:].isdigit() and int(n[2:]) < F:
        return int(n[2:])
    raise ValueError(f"unknown layer '{name}' (food, detritus, ch0..ch{F - 1}, light, energy, trees, crowd)")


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
            if layer == ENERGY and code != 7:   # not a square layer: only clevel reads it (parts ROW_E)
                raise ValueError(f"'{raw.strip()}': the 'energy' layer works only with clevel")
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
        w = 0
        if code == 1:
            a, b = vals["size"], vals["salt"]
        elif code == 2:
            a, b = vals["value"] & 0xFFFFFFFF, 0
        elif code == 3:
            a, b = vals["shift"], vals["salt"]
        elif code == 4:
            a, b = vals["scale"], vals["floor"]   # rel rows keep their scramble salt in the w lane
            w = vals.get("salt", 0)
        elif code == 5:
            a, b = vals["shift"], 0
        elif code == 7:   # spec BV2 v2 clevel: y = med, z = div, w = centre (u32 two's complement)
            a, b = vals["med"], vals["div"]
            flags |= vals["others"] << 2   # bit 2 (value 4): subtract 1 from the raw layer value
            w = vals["centre"] & 0xFFFFFFFF
        elif code == 8:   # spec SPACING C1 touch: slot must be 20 + axis; a = axis, b = full, w = 0, flags 0
            a = vals["axis"]
            if slot != 20 + a:
                raise ValueError(f"'{raw.strip()}': touch axis {a} needs slot {20 + a}")
            b = vals["full"]
        else:
            a, b = vals["at_split"], 0
        out.append((slot, code, layer, flags, a, b, w))
    return out


TOUCH_FULL = (13107, 13107, 65536)   # spec SPACING C1: the touch fulls before any table row: axis 0, axis 1, press


def touch_fulls(p):
    """spec SPACING C1: what reads 127 on the first axis, the second axis and for press. Starts from TOUCH_FULL and
    parses p.brain_table (an empty table: just TOUCH_FULL); a touch row puts its own full in its place, and a row of
    ANOTHER kind in slot 20, 21 or 22 is a ValueError."""
    fulls = list(TOUCH_FULL)
    text = p.brain_table
    if text.strip():
        for slot, code, layer, flags, a, b, w in parse(text, p.F):
            if code == 8:
                fulls[a] = b
            elif slot in (20, 21, 22):
                raise ValueError(f"slot {slot} is not a touch row: slots 20..22 belong to touch")
    return fulls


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
    if any(t[2] == TREES for t in parsed) and getattr(p, "forests", 0) != 1:
        raise ValueError("'trees' layer needs a forest world (forests 1): a world without forests has no cover")
    arr = np.zeros((MAX_ROWS, 4), np.uint32)
    for k, (slot, code, layer, flags, a, b, w) in enumerate(parsed):
        arr[k] = (slot | (code << 8) | (layer << 16) | (flags << 24), a, b, w)
    return arr, len(parsed)


def bv2_table(cal, cover_centre, noise=127):
    """Spec BV2 v2 V2: the 20-row sense table (slots 0-19) from a bv2_sense calibration dict
    (the keys of calib.npz). cover_centre recentres row 4 (the cover row, spec V10)."""
    bad = sorted(k for k in cal if (k.endswith("_div") or k.endswith("_cs")) and int(cal[k]) <= 0)
    if bad:   # a NO SIGNAL row of bv2_sense (div / scale 0): the calibration must be redone or the row replaced
        raise ValueError("bv2_table: NO SIGNAL calibration (0) for " + ", ".join(bad))
    return "; ".join([
        f"0 noise size={noise}",
        f"1 rel_u food scale={cal['food_cs']} floor={cal['food_cf']}",
        f"2 rel_v food scale={cal['food_cs']} floor={cal['food_cf']}",
        "3 const value=64",
        f"4 clevel trees med={cal['cover_med']} div={cal['cover_div']} centre={cover_centre}",
        f"5 clevel light med={cal['light_med']} div={cal['light_div']}",
        f"6 clevel energy med={cal['energy_med']} div={cal['energy_div']}",
        f"7 clevel food med={cal['food_here_med']} div={cal['food_here_div']}",
        f"8 clevel crowd others=1 med={cal['crowd_med']} div={cal['crowd_div']}",
        f"9 rel_u crowd scale={cal['crowd_cs']} floor={cal['crowd_cf']}",
        f"10 rel_v crowd scale={cal['crowd_cs']} floor={cal['crowd_cf']}",
        f"11 rel_u ch2 scale={cal['ch2_cs']} floor={cal['ch2_cf']}",
        f"12 rel_v ch2 scale={cal['ch2_cs']} floor={cal['ch2_cf']}",
        f"13 rel_u ch1 scale={cal['ch1_cs']} floor={cal['ch1_cf']}",
        f"14 rel_v ch1 scale={cal['ch1_cs']} floor={cal['ch1_cf']}",
        f"15 rel_u ch3 scale={cal['ch3_cs']} floor={cal['ch3_cf']}",
        f"16 rel_v ch3 scale={cal['ch3_cs']} floor={cal['ch3_cf']}",
        f"17 clevel ch1 med={cal['ch1_here_med']} div={cal['ch1_here_div']}",
        f"18 clevel ch2 med={cal['ch2_here_med']} div={cal['ch2_here_div']}",
        f"19 clevel ch3 med={cal['ch3_here_med']} div={cal['ch3_here_div']}",
    ])


def check_pairs(p):
    """spec GLOBE-DIRECTIONS: the sense pairs the compass turns must come in pairs.
    Raises ValueError with a plain sentence unless every slope_u / rel_u row is
    followed directly by its slope_v / rel_v row and no v row stands alone, the two
    agree in kind, layer and the scramble flag (slope also in shift, rel also in
    scale and floor; the salt may differ), and the fulls of touch axis 0 and 1 are
    equal. Uses the rows as rows(p) makes them, so an empty table works too."""
    arr, n_rows = rows(p)
    parsed = []
    for k in range(n_rows):
        x, a, b, w = (int(v) for v in arr[k])
        parsed.append((x & 0xFF, (x >> 8) & 0xFF, (x >> 16) & 0xFF, (x >> 24) & 0xFF, a, b, w))
    k = 0
    while k < len(parsed):
        slot, kind, layer, flags, a, b, w = parsed[k]
        if kind in (3, 4) and flags & 1:
            raise ValueError("the compass needs sense pairs: a v row stands alone "
                             f"(slot {slot}); put its u row directly before it")
        if kind in (3, 4):
            name = "slope" if kind == 3 else "rel"
            if k + 1 >= len(parsed):
                raise ValueError(f"the compass needs sense pairs: the {name}_u row in slot {slot} "
                                 f"has no {name}_v row directly after it")
            slot2, kind2, layer2, flags2, a2, b2, w2 = parsed[k + 1]
            if kind2 != kind or not flags2 & 1:
                raise ValueError(f"the compass needs sense pairs: the {name}_u row in slot {slot} "
                                 f"is not followed directly by its {name}_v row")
            if layer2 != layer:
                raise ValueError(f"the compass needs sense pairs that agree: the {name} pair in "
                                 f"slots {slot} and {slot2} reads two different layers")
            if (flags2 >> 1) & 1 != (flags >> 1) & 1:
                raise ValueError(f"the compass needs sense pairs that agree: the {name} pair in "
                                 f"slots {slot} and {slot2} disagrees on scramble")
            if kind == 3 and a2 != a:
                raise ValueError(f"the compass needs sense pairs that agree: the slope pair in "
                                 f"slots {slot} and {slot2} has two different shifts")
            if kind == 4 and (a2 != a or b2 != b):
                raise ValueError(f"the compass needs sense pairs that agree: the rel pair in "
                                 f"slots {slot} and {slot2} has two different scales or floors")
            k += 2
            continue
        k += 1
    fulls = touch_fulls(p)
    if fulls[0] != fulls[1]:
        raise ValueError("the compass needs the touch fulls of axis 0 and axis 1 to be equal, "
                         f"not {fulls[0]} and {fulls[1]}")
