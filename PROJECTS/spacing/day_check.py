# day_check.py GPUFOLDER START-world.npz OUT today|real [--steps 4300] [--save]: part E1 of spec SPACING.
# A finished bonding run goes on for two days: day 1 the bodies grow to full size (arm real), day 2 is the result. Arm today: the
# same two days without bodies. Writes OUT/<start>-<arm>.json; --save also keeps the last world. It only reads the world.
import json, os, sys, time
g, save, out, arm = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4]
DAY = int(sys.argv[sys.argv.index("--steps") + 1]) if "--steps" in sys.argv else 4300
assert arm in ("today", "real")
sys.path.insert(0, g)
os.chdir(g)
import numpy as np
import body_stats, bond_run, bp_ladder, bp_terrain, globe_cpu as gc, globe_geom as gg, lean_load, savegame
lean_load.lean_loading()
os.makedirs(out, exist_ok=True)
name = os.path.basename(save).replace("-world.npz", "") + "-" + arm
w = savegame.load(save, "gpu")[0]
p, N, t0 = w.p, int(w.p.N), int(w.t)
SQ = 2 * N / np.pi                                    # squares in one radian
CROWD = (1, 3, 6, 11)                                 # others on one's own square: 0, 1-2, 3-5, 6-10, 11 and more
WAYS = list(bp_terrain.WAYS)
nq = w.geom["nq"].astype(np.int64)


def lit(t):
    return (nq * np.array(gc.sun_vector(p, t), np.int64)).sum(axis=1) > 0


def where(P, q):
    """unit directions of creatures q"""
    return gg.pos_to_dir(P[gc.ROW_FACE, q], P[gc.ROW_PU, q], P[gc.ROW_PV, q], N * 65536)


def far(a, b):
    return 2 * np.arcsin(np.clip(np.linalg.norm(a - b, axis=1) / 2, 0, 1)) * SQ


def look():
    """One step, read just before and just after."""
    A, bond, t = w.get_parts(), w.bonds(), int(w.t)
    r = step()
    B, kids = w.get_parts(), np.asarray(bp_ladder.birth_pairs(w, r["births"]), np.int64).reshape(-1, 2)[:, 0]
    alive = A[gc.ROW_ALIVE] == 1
    bad = bond_run.check(bond, alive, body_stats.bodies(bond, alive.astype(np.uint32))[0])
    if bad:
        raise RuntimeError("step %d: %s" % (t, "; ".join(bad)))
    gone = alive & (B[gc.ROW_ALIVE] != 1)
    gone[kids] = alive[kids]                          # died, and its place went to a child in the same step
    q = np.flatnonzero(alive)
    sq = (A[gc.ROW_FACE, q].astype(np.int64) * N + (A[gc.ROW_PU, q] >> 16)) * N + (A[gc.ROW_PV, q] >> 16)
    others = np.bincount(sq, minlength=6 * N * N)[sq] - 1
    size = body_stats.bodies(bond, alive.astype(np.uint32))[1][q]
    tied, way, dead = size > 1, bp_terrain.ways(A[gc.ROW_A:gc.ROW_A + 4][:, q]), gone[q]
    dark = ~lit(t)[sq]
    dusk = dark & lit(t - p.day_steps // 12)[sq]      # the sun went down less than two hours ago (24 to a day)
    vu, vv = (B[k, q].astype(np.int32).astype(np.float64) / 65536 for k in (gc.ROW_VU, gc.ROW_VV))
    tried, made = np.hypot(vu, vv), far(where(A, q), where(B, q))
    crowd = np.searchsorted(CROWD, others, side="right")
    ij = bond_run.pairs(bond)
    d = far(where(A, ij[:, 0]), where(A, ij[:, 1]))
    stay = w.bgenes()[q, 0].astype(np.float64)       # not of the dead: a child may stand there now
    row = dict(t=t, alive=int(q.size), tied=int(tied.sum()), ties=int(len(ij)), bodies=int(round((1 / size[tied]).sum())), largest=int(size.max()),
               sizes=[int(((size >= a) & (size < b)).sum()) for a, b in ((1, 2), (2, 3), (3, 5), (5, 9), (9, 17), (17, 10 ** 9))],
               tie_far=[float(x) for x in np.percentile(d, [10, 50, 90, 99])], tie_over3=float((d > 3).mean()),
               crowd=[float(x) for x in np.percentile(others, [50, 90, 99])], most=int(others.max()) + 1,
               full=float((np.bincount(sq, minlength=6 * N * N) > 9).mean()))
    if arm == "real":
        T = w.touch()[q]
        row["touched"], row["press"] = float((T != 0).any(axis=1).mean()), [float(x) / 65536 for x in np.percentile(T[:, 2], [50, 90])]
    for k, c in (("dusk", dusk), ("night", dark), ("day", ~dark)):   # creatures and deaths by how crowded their square is
        row[k] = [np.bincount(crowd[c], minlength=5).tolist(), np.bincount(crowd[c & dead], minlength=5).tolist()]
    row["ways"] = [[[int(m.sum()), int((m & dead).sum()), float(others[m].sum()), float(tried[m & ~dead].sum()), float((tried[m & ~dead] ** 2).sum()),
                     float(made[m & ~dead].sum())] for m in ((way == k) & tied, (way == k) & ~tied)] for k in range(len(WAYS))]
    row["sun"] = [[int((way == k).sum()), int(((way == k) & ~dark).sum())] for k in range(len(WAYS))]   # of each way: all, in daylight
    row["stay"] = [float(stay[tied & ~dead].mean()), float(stay[~tied & ~dead].mean())]
    return row


sums = []


def step():
    s = int(w.t) - t0 + 1
    if arm == "real" and s <= DAY + 1:                # the bodies grow: r16 = 10923 x s / 4300, cut
        w.set_spacing(8, min(10923 * s // DAY, 10923), 1)
    r = w.step()
    if r["error"] != 0 or r["overflow"]:
        raise RuntimeError("step %d: the energy books are off: %s" % (w.t, r["error"]))
    sums.append([r[k] for k in ("births", "deaths", "bonds_made", "bonds_died", "bonds_snapped")])
    return r


start, ties0, looks = time.time(), len(bond_run.pairs(w.bonds())), []
for s in range(2 * DAY):
    if (s + 1) % 20 == 0:
        looks.append(look())
    else:
        step()
    if (s + 1) % (DAY // 5) == 0:
        k = looks[-1]
        print("%s step %d: alive %d, tied %.2f %%, touched %s, %.0f s" % (name, s + 1, k["alive"], 100 * k["tied"] / k["alive"],
              "%.2f" % k["touched"] if "touched" in k else "-", time.time() - start), flush=True)
S = np.array(sums, np.int64)
book = ties0 + int(S[:, 2].sum() - S[:, 3].sum() - S[:, 4].sum())
if book != len(bond_run.pairs(w.bonds())):
    raise RuntimeError("the book of ties is off")
json.dump(dict(name=name, t0=t0, day=DAY, N=N, ways=WAYS, ties0=ties0, sums_every=20,
               sums=S.reshape(-1, 20, 5).sum(axis=1).tolist(), looks=looks), open(os.path.join(out, name + ".json"), "w"))
print("DONE", name, "%.0f s, both books exact" % (time.time() - start), flush=True)
if "--save" in sys.argv:
    savegame.save(w, os.path.join(out, name + "-world.npz"))
    print("SAVED", flush=True)
