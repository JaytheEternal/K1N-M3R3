# test_cloud_day.py -- spec CLOUDS B4, B5, C: the followed day only reads, and its table equals one made by hand. Prints CLOUD DAY OK.
import dataclasses
import traceback
import kin_tmp; kin_tmp.use()

import numpy as np

import bp_ladder
import bp_terrain
import clouds
import full_world as fw
import globe_cpu as gc

BAD = []


def want(name, ok, why=""):
    print("ok  " if ok else "FAIL", name, "" if ok else why, flush=True)
    if not ok:
        BAD.append(name)


def by_hand(w, seed, looks, every):
    """The same day the slow way, creature by creature."""
    dead, speed, deaths = np.zeros((5, 5, 5), np.int64), np.zeros((2, 2)), 0
    N, F = int(w.p.N), int(w.p.F)
    for _ in range(looks):
        fw.run(w, every - 1)
        t, A = int(w.t), w.get_parts()
        mode, s = (w.p.clouds, w.p.cloud_seed) if w.p.clouds else (clouds.DRIFT, seed)
        shade = clouds.shade(w.geom["nq"], *clouds.words(s, mode, t, w.p.day_steps)).astype(np.int64)
        sun, light = gc.sun_light(w.p, w.geom, w.K, gc.sun_vector(w.p, t)), w.light_mult()
        r = w.step()
        B = w.get_parts()
        born = set(int(x) for x in np.asarray(bp_ladder.birth_pairs(w, r["births"])).reshape(-1, 2)[:, 0])
        deaths += r["deaths"]
        for i in np.flatnonzero(A[gc.ROW_ALIVE] == 1):
            q = (int(A[gc.ROW_FACE, i]) * N + (int(A[gc.ROW_PU, i]) >> 16)) * N + (int(A[gc.ROW_PV, i]) >> 16)
            way = int(bp_terrain.ways(A[gc.ROW_A:gc.ROW_A + 4, i:i + 1])[0])
            place = 0 if light[q] == 0 else 1 if sun[q] == 0 else 2 if shade[q] < 0.7 * 65536 else 3 if shade[q] <= 0.95 * 65536 else 4
            vu, vv = (int(np.uint32(B[k, i]).astype(np.int32)) for k in (gc.ROW_VU, gc.ROW_VV))
            food = sum(int(x) for x in B[gc.row_gr(F):gc.row_gr(F) + F, i])
            move = ((vu * vu + vv * vv) * w.p.cm16) >> 28
            if int(i) in born:
                dead[way, place, 4] += 1
            elif B[gc.ROW_ALIVE, i] != 1:
                dead[way, place, 0 if 10 * food < w.p.cb_q else 1 if food < w.p.cb_q else 2 if food < w.p.cb_q + move else 3] += 1
            elif way in (1, 2) and place in (2, 4):
                speed[place // 4] += (1, (vu * vu + vv * vv) ** 0.5 / 65536)
    return dead, speed, deaths


def g_day():
    import cloud_day
    for mode, name in ((0, "clear"), (1, "drifting"), (2, "frozen")):
        got = []
        for how in (cloud_day.follow, by_hand, lambda w, seed, looks, every: fw.run(w, looks * every)):   # the last one reads nothing
            w = fw.world()
            if mode:
                w.set_clouds(mode, seed=2)
            fw.run(w, 100)
            got.append(how(w, 1, 4, 5))
            got.append(fw.state(w))
            del w
        doc, s1, (dead, speed, deaths), _, _, s2 = got
        want(name + ": the world is not touched", s1.keys() == s2.keys() and all(np.array_equal(s1[k], s2[k]) for k in s1), "a table differs after the day")
        want(name + ": creatures died, some in shade or sun", deaths > 20 and dead[:, 2:].sum() > 0, "%d" % deaths)
        want(name + ": the table of deaths", np.array_equal(np.asarray(doc["dead"]), dead), "way, place, kind: %s" % np.argwhere(np.asarray(doc["dead"]) != dead).tolist()[:9])
        want(name + ": all of them", doc["deaths"] == deaths == int(dead.sum()), "%s, right is %d" % (doc["deaths"], deaths))
        want(name + ": speeds", np.allclose(doc["speed"], speed), "%s, right is %s" % (doc["speed"], speed.tolist()))
        a = [speed[k][1] / speed[k][0] for k in (0, 1)]
        want(name + ": speed in shade / in sun", abs(doc["shade_over_sun"] - a[0] / a[1]) < 1e-9, "%s, right is %.6f" % (doc["shade_over_sun"], a[0] / a[1]))
        want(name + ": the rest of the page", (doc["looks"], doc["every"], doc["clouds"], doc["sky_seed"]) == (4, 5, mode, 2 if mode else 1), str({k: v for k, v in doc.items() if k != "dead"})[:300])


def g_refuse():
    """Worlds where resting costs more than cb_q: the kinds of death would be wrong."""
    import cloud_day
    w = fw.world()
    p = w.p
    for more in (dict(brain_bc16=3277), dict(bp_hz16=655)):
        w.p = dataclasses.replace(p, **more)
        t = w.t
        try:
            cloud_day.follow(w, 1, 1, 1)
            want("refused: %s" % more, False, "no ValueError")
        except ValueError:
            want("refused: %s" % more, w.t == t, "it stepped first")
    w.p = p
    w.bgene_test16 = 655
    try:
        cloud_day.follow(w, 1, 1, 1)
        want("refused: the test gene", False, "no ValueError")
    except ValueError:
        want("refused: the test gene", True)


if __name__ == "__main__":
    for g in (g_refuse, g_day):
        try:
            g()
        except Exception:
            BAD.append(g.__name__)
            print("FAIL", g.__name__, "stopped:", "\n     ".join(traceback.format_exc().strip().splitlines()[-3:]), flush=True)
    print("CLOUD DAY OK" if not BAD else "CLOUD DAY FAILED %d" % len(BAD))
    raise SystemExit(1 if BAD else 0)
