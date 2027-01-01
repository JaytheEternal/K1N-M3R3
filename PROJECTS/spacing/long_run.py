# long_run.py real|borrowed [--compass] [the options of gpu/bp_terrain.py, with --from]: part E2 of spec SPACING.
# A finished run goes on with bodies that take room. They grow over its first day, as in day_check.py and tie_count.py; after that the
# size stays. real = a creature feels its own touch, borrowed = that of a random other one. The rest is bp_terrain.py's own run:
# --compass: same directions everywhere (spec GLOBE-DIRECTIONS), on before the first step.
# launch check, study page, films, tables, genes of every day. Nothing in gpu/ changes.
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "gpu"))
MODES, MOVES, FULL = dict(real=1, borrowed=2), 8, 10923


def growing(w, day, mode):
    """w.step, with the bodies set before each step of the first day"""
    plain, n = w.step, [0]

    def step():
        n[0] += 1
        if n[0] <= day + 1:
            w.set_spacing(MOVES, min(FULL * n[0] // day, FULL), mode)
        return plain()
    return step


def main():
    mode, compass = MODES[sys.argv.pop(1)], "--compass" in sys.argv
    if compass:
        sys.argv.remove("--compass")
    if "--from" not in sys.argv:
        raise SystemExit("long_run.py needs --from FOLDER/RUN")
    import bp_detect as bd
    import bp_terrain
    drive, note = bp_terrain._drive, bp_terrain._note

    def drive_(w, *a, **k):
        if not w.bond_on or w.bond_shut or w.spacing:
            raise ValueError("the start must have ties with sharing on, and no bodies yet")
        if w.compass:
            raise ValueError("the start already has the same directions everywhere")
        w.set_compass(compass)
        w.step = growing(w, bd.DAY, mode)           # bp_terrain wraps this one and takes it off again at the end
        return drive(w, *a, **k)

    def note_(w, doc, *a):
        if (w.spacing, w.body_r16, w.touch_mode) != (MOVES, FULL, mode):
            raise ValueError("the bodies are not as they should be: %s" % ((w.spacing, w.body_r16, w.touch_mode),))
        if bool(w.compass) != compass:
            raise ValueError("the directions are not as they should be")
        doc["compass"] = int(w.compass)
        doc["spacing"] = [w.spacing, w.body_r16, w.touch_mode]
        return note(w, doc, *a)
    bp_terrain._drive, bp_terrain._note = drive_, note_
    bp_terrain.main()


if __name__ == "__main__":
    main()
