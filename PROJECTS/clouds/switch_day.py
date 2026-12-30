# switch_day.py -- PROJECTS/clouds/switch-day.md: day 33 of a finished first-look world with the clouds switched on or off, followed as cloud_day.py does.
# Reads the saved world, never writes it. Needs the graphics card. Run from gpu/: python -B ../PROJECTS/clouds/switch_day.py RUN on|off FROM OUT
import json, os, sys
import numpy as np
sys.path.insert(0, os.getcwd())
import cloud_count as cc, cloud_day, clouds, lean_load, savegame

SEED, FIFTHS, LOOKS = 1, 5, 43      # 5 x 43 looks of 20 steps = one day


def main():
    run, way, src, out = sys.argv[1:5]
    assert way in ("on", "off")
    lean_load.lean_loading()
    w = savegame.load(os.path.join(src, run + "-world.npz"))[0]
    assert int(w.p.clouds) == (0 if way == "on" else 1), "the world already has this sky"
    if way == "on":
        w.set_clouds(1, SEED, clouds.STRENGTH16)
        want = np.asarray(clouds.table(w.geom["nq"], SEED, 1, int(w.t), w.p.day_steps, clouds.STRENGTH16))
    else:
        w.set_clouds(0)
        want = np.full(w.p.S, 65536)
    assert np.array_equal(np.asarray(w.cloud_table()).astype(np.int64), want.astype(np.int64)), "the card's sky is not the one asked for"
    parts = [cloud_day.follow(w, SEED, LOOKS) for _ in range(FIFTHS)]
    assert all(q["clouds"] == (1 if way == "on" else 0) for q in parts)
    s = sum(np.array(q["speed"]) for q in parts)
    doc = dict(run=run, switched=way, t0=parts[0]["t0"], looks=FIFTHS * LOOKS, sky_seed=SEED, deaths=sum(q["deaths"] for q in parts),
               dead=sum(np.array(q["dead"]) for q in parts).tolist(), places=cc.PLACES, kinds=cc.KINDS, ways=parts[0]["ways"], speed=s.tolist(),
               shade_over_sun=float(s[0, 1] / s[0, 0] / (s[1, 1] / s[1, 0])), fifths=parts)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "%s-%s-cday.json" % (run, way)), "w") as fh:
        json.dump(doc, fh)
    print("DONE", run, way, "deaths", doc["deaths"])      # the result itself is read later, all four together


if __name__ == "__main__":
    main()
