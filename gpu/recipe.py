# recipe.py -- where a world came from, and every switch thrown since (viewer 0.3.6, step 4; proofwork/spec-RECIPE.md).
# world.record is plain data that goes into the save: how the world began, the version of these rules, and each switch with its
# step number. rerun() makes the same world again from it. python -B recipe.py SAVE does that and compares the two.
import copy
import dataclasses
import json

import clouds
import globe_cpu as gc

RULES = "0.3.6"       # the version whose beginnings and switches this file describes
STUDY_MUT = 0.005     # how much diets change from parent to child in the study worlds
KINDS = ("plain", "lowlands")
LOWLANDS = dict(genes=True, bonds=True)   # what a new lowlands world has from its first step on


def _settings(p):
    return gc.settings_of(p)


# ---------------------------------------------------------------- beginnings

def lowlands_params(N=64, seed=1, n0=None, capacity=None, sun=None):
    """The settings of the bonding study, scaled to a planet of N: the same sunlight, founders and room per square."""
    import bp_detect as bd
    import bp_ladder as bl
    part = (N / 128.0) ** 2
    p = bl.brain_params(dataclasses.replace(bd.world_params("B", False, 1000000), mut_sigma=0.0))
    n0 = max(4, round(1000 * part)) if n0 is None else n0
    return dataclasses.replace(p, N=N, seed=seed, n0=n0, mut_sigma=STUDY_MUT,
                               capacity=max(n0 + n0 % 2, 2 * round(500000 * part)) if capacity is None else capacity,
                               sun_total=6000.0 * part if sun is None else sun)


def new(kind, p, device="gpu", progress=None):
    """A fresh world at step 0 with its record. plain: only the settings. lowlands: the study's map, body genes and bonds, and four
    kinds of founders in equal numbers, one per food (the study let them in one after the other, over 8 days).
    With the new trees its forest has settled for tree_settle days (tree_start.py). That takes a while the first time;
    progress(done, all) hears how far it is."""
    import savegame
    if kind not in KINDS:
        raise ValueError("unknown kind of world %r" % (kind,))
    if kind == "lowlands" and device != "gpu":
        raise ValueError("a lowlands world needs the graphics card")
    w = savegame.make(device, p)
    if kind == "lowlands":
        import bp_detect as bd
        import terrain
        bd.set_founders(w, [0, 1, 2, 3])
        w.set_terrain(terrain.build(w.p, w.geom, w.K, regions=True, sham=False, natural=True), 32768)
        w.set_bgenes(p.seed)
        w.set_bonds()
    if p.tree_rules:   # last, so the forest settles under the world's own map and sky
        import tree_start
        w.settled = tree_start.settle(w, progress=progress)
    w.record = dict(rules=RULES, start=dict(kind=kind, settings=_settings(p)), changes=[])
    return w


# ---------------------------------------------------------------- switches

def switches(w):
    """The switches this world offers: list of dict(key, name, on). A new bond kind adds its own line here."""
    out = []
    if getattr(w, "bond_on", False):
        out.append(dict(key="sharing", name="Sharing energy through bonds", on=not w.bond_shut))
    if getattr(w.p, "bp_on", 0) and hasattr(w, "set_bp_dials"):
        out.append(dict(key="diets", name="Diets can change from parent to child", on=w.p.mut_sigma > 0))
    if hasattr(w, "family") and w.p.clouds != clouds.FROZEN:   # spec CLOUDS A9: a frozen sky is for studies only
        out.append(dict(key="clouds", name="Drifting clouds", on=w.p.clouds == clouds.DRIFT))
    if getattr(w.p, "tree_rules", 0):   # only worlds that began with the new trees
        out.append(dict(key="tree_shade", name="Trees shade the open ground", on=w.p.tree_ground_shade == 1))
    if hasattr(w, "set_spacing") and getattr(w.p, "brain_walk", 0) == 0:   # spec SPACING C5: only a room-taking world
        out.append(dict(key="spacing", name="Bodies take room", on=w.spacing > 0))
    if hasattr(w, "set_compass") and getattr(w, "scr_ok", False) \
            and getattr(w.p, "brain_walk", 0) == 0:   # spec GLOBE-DIRECTIONS: last in the list
        import senses
        try:
            senses.check_pairs(w.p)
        except ValueError:
            pass
        else:
            out.append(dict(key="compass", name="Same directions everywhere (east and north)",
                            on=bool(getattr(w, "compass", 0))))
    return out


def _apply(w, key, value):
    if key == "sharing":
        w.set_bonds(shut=not value)
    elif key == "diets":
        w.set_bp_dials(mut_sigma=value)
    elif key == "clouds":
        if value is False:
            w.set_clouds(clouds.OFF)
        else:
            w.set_clouds(clouds.DRIFT, seed=value[0], strength16=value[1])
    elif key == "spacing":   # spec SPACING C5: off is zero spacing, on is the three numbers written down
        if value is False:
            w.set_spacing(0)
        else:
            w.set_spacing(*value)
    elif key == "tree_shade":
        w.set_ground_shade(bool(value))
    elif key == "compass":   # spec GLOBE-DIRECTIONS: a plain bool
        w.set_compass(bool(value))
    else:
        raise ValueError("this version does not know the switch %r" % (key,))


def flip(w, key, on):
    """Throw a switch between two steps and write it down. Already so: nothing happens and nothing is written."""
    now = dict((s["key"], s["on"]) for s in switches(w))
    if key not in now:
        raise ValueError("this world has no switch %r" % (key,))
    on = bool(on)
    if now[key] == on:
        return False
    if getattr(w, "record", None) is None:   # an older save: its beginning is not known, but from here on it is written down
        w.record = dict(rules=RULES, start=None, changes=[])
    value = on
    if key == "diets":   # the number itself is kept: back on means the strength this world had
        value = (_diets(w) or STUDY_MUT) if on else 0.0
        if not on:
            w.record["diets"] = w.p.mut_sigma
    if key == "clouds" and on:   # spec CLOUDS A9: the sky itself is written down; on again means the sky this world had
        value = [w.p.cloud_seed, w.p.cloud_strength16] if w.p.cloud_strength16 else [w.p.seed, clouds.STRENGTH16]
    if key == "spacing":   # spec SPACING C5: on means real touch with the most room, off means no room at all
        value = [8, 10923, 1] if on else False
    _apply(w, key, value)
    w.record["changes"].append([int(w.t), key, value])
    return True


def _diets(w):
    return w.record.get("diets") or ((w.record["start"] or {}).get("settings") or {}).get("mut_sigma")


# ---------------------------------------------------------------- the record

def _good_value(key, value):
    """spec CLOUDS A9: clouds are off (False) or [seed, strength16]; spec SPACING C5: spacing is off (False) or
    [spacing, room, mode] as three plain ints; every other switch is one plain value."""
    if key == "spacing":
        return value is False or (type(value) is list and len(value) == 3 and all(type(x) is int for x in value)
                                  and 1 <= value[0] <= 16 and 0 <= value[1] <= 10923 and 0 <= value[2] <= 2)
    if key in ("compass", "tree_shade"):
        return type(value) is bool
    if key != "clouds":
        return type(value) in (bool, float, int)
    return value is False or (type(value) is list and len(value) == 2 and all(type(x) is int for x in value)
                              and 0 <= value[0] < 2 ** 32 and 0 <= value[1] <= 16 * 65536)


def check(record):
    """A record read from a file: returned as it is, or ValueError with a plain sentence."""
    try:
        start, changes = record["start"], record["changes"]
        good = isinstance(record["rules"], str) and (start is None or (start["kind"] in KINDS and isinstance(start["settings"], dict)))
        good = good and all(len(c) == 3 and type(c[0]) is int and c[0] >= 0 and isinstance(c[1], str) and _good_value(c[1], c[2])
                            for c in changes)
        good = good and all(a[0] <= b[0] for a, b in zip(changes, changes[1:]))
    except (KeyError, TypeError, IndexError):
        good = False
    if not good:
        raise ValueError("the save file's history of switches is damaged")
    return record


def copy_of(w):
    return copy.deepcopy(getattr(w, "record", None))


def words(record):
    """The record in a few plain words, for the window."""
    if record is None:
        return "Its beginning and its switches were not written down."
    n = len(record["changes"])
    switched = "no switch thrown" if n == 0 else "1 switch thrown" if n == 1 else "%d switches thrown" % n
    return ("Beginning not known, %s since." if record["start"] is None else "Written down from its first step, %s.") % switched


def rerun(record, until, device="gpu", each=None):
    """The same world again: from its start, every switch at its step, up to step `until`. each(world) after every step."""
    import globe_cpu as gc
    check(record)
    if record["start"] is None:
        raise ValueError("this world's beginning was not written down, so it can only be run on from the save itself")
    w = new(record["start"]["kind"], gc.params_of(record["start"]["settings"]), device)
    todo = list(record["changes"])
    while True:
        while todo and todo[0][0] == w.t:
            t, key, value = todo.pop(0)
            _apply(w, key, value)
            w.record["changes"].append([t, key, value])
        if w.t >= until:
            break
        w.step()
        if each is not None:
            each(w)
    if "diets" in record:
        w.record["diets"] = record["diets"]
    return w


def main():
    import sys
    import savegame
    if len(sys.argv) != 2:
        print("python -B recipe.py SAVE    runs a saved world again from its start and compares the two")
        return 2
    old, _hist = savegame.load(sys.argv[1])
    if old.record is None:
        print("NOT POSSIBLE: this save was made before beginnings were written down")
        return 2
    print(words(old.record), json.dumps(old.record["changes"]), flush=True)
    a, until, record = savegame.pack(old), old.t, old.record
    del old
    b = savegame.pack(rerun(record, until))
    differ = savegame.differences(a, b)
    print("SAME WORLD at step %d" % until if not differ else "DIFFERENT at step %d: %s" % (until, ", ".join(differ)))
    return 1 if differ else 0


if __name__ == "__main__":
    raise SystemExit(main())
