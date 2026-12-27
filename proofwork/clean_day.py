# clean_day.py -- the stage 0 day again without bonds (same start, same genes), close-up at the same window as t1.
# With 'blind' (name b1): nobody senses in which direction the others are (PROJECTS/bonding/herding.md).
# Usage: python -B proofwork/clean_day.py OUTDIR [blind]
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpu"))
import bp_terrain
import closeup

closeup.pick = lambda P, N, ground, size=24: (0, 88, 40)   # t1's window: face, u0, v0
if __name__ == "__main__":
    blind = len(sys.argv) > 2 and sys.argv[2] == "blind"
    if blind:
        import globe_cpu as gc
        import herd_probe
        real = gc.GlobeParams

        def params(**settings):
            settings["brain_table"] = herd_probe.without(settings["brain_table"], (9, 10))
            return real(**settings)
        gc.GlobeParams = params   # savegame.load makes the world's settings with it
    print(bp_terrain.run(os.path.join(HERE, "..", "runs", "natural", "nat-mixed-s1-world.npz"), "nat", 1, sys.argv[1], "b1" if blind else "c1",
                         films=True, closeups=[1], genes=11))
