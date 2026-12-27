# test_bonds_key.py -- the graphics card against Muse's answer key, number for number, on single steps of a small real world.
# Usage: python -B test_bonds_key.py <folder with the world code>     (spec BOND-PHYSICS, passes when 3)
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
code = os.path.abspath(sys.argv[1])
sys.path[:0] = [code, HERE]
os.chdir(code)
import kin_tmp; kin_tmp.use()   # noqa: E402
import bond_key as bk   # noqa: E402
import field_cpu as fc   # noqa: E402
import globe_cpu as gc   # noqa: E402
import globe_geom   # noqa: E402
import make_ref_genes as ref   # noqa: E402
import world_cpu as wc   # noqa: E402

np.seterr(over="ignore")
EM = globe_geom.build_edge_map()
R = dict(f=gc.ROW_FACE, a=gc.ROW_PU, b=gc.ROW_PV, va=gc.ROW_VU, vb=gc.ROW_VV)
BAD, seen = [], dict(bonds=0, edge=0, flow=0, died=0, snapped=0, made=0, full=0)


def look(P):
    return [P[R[k]].astype(np.int64) for k in ("f", "a", "b")] + [P[R[k]].astype(np.uint32).view(np.int32).astype(np.int64) for k in ("va", "vb")]


w = ref.world()
w.set_bgenes(5)
w.set_bonds()
L = w.p.N * 65536
for t in range(60):
    if t % 5:
        w.step()
        continue
    if t in (30, 40):   # in so short a run nobody starves and hardly any bond snaps: make both happen
        P = w.get_parts()
        i = np.flatnonzero((w.bonds()[:, 0] != bk.NONE) & (P[gc.ROW_ALIVE] == 1))[::50]
        if t == 30:   # these and their first partners have no energy left
            P[gc.ROW_E, np.concatenate([i, w.bonds()[i, 0].astype(np.int64)])] = 0
        else:   # these are thrown away from their partners
            P[gc.ROW_PU, i] = (P[gc.ROW_PU, i].astype(np.int64) + 7 * 65536) % L
        G, line, B = w.bgenes(), w.line(), w.bonds()
        w.set_parts(P)
        w.set_bgenes(5, G, line)
        w.set_bonds(table=B)
    P0, b0, G0 = w.get_parts(), w.bonds(), w.bgenes()
    key = fc.step_key(w.p.seed, w.t)
    r = w.step()
    P1, b1, G1 = w.get_parts(), w.bonds(), w.bgenes()
    pull, eold, enew = w.bond_debug()
    al0 = P0[gc.ROW_ALIVE] == 1
    f, a, b, va, vb = look(P0)
    fx, fy = bk.pull(EM, L, b0, al0, f, a, b, va, vb)
    d = bk.flow(b0, al0, eold, G0[:, 1], False)
    bl = np.frombuffer(w.device.queue.read_buffer(w.bbufs[2]), np.uint32)[:2 * r["births"]].astype(np.int64)
    kid, par = bl[0::2], bl[1::2]
    mid = P1[gc.ROW_ALIVE] == 1
    mid[kid] = False
    f1, a1, b1_, _, _ = look(P1)
    nb, died, snapped = bk.clear(EM, L, b0, mid, f1, a1, b1_)
    draw = (wc.hash3(par.astype(np.uint32), key, 6020) & 65535).astype(np.int64)
    nb, made, full = bk.births(nb, kid, par, G1[kid, 0], draw)
    ok = dict(pull=np.array_equal(pull[al0, 0], fx[al0]) and np.array_equal(pull[al0, 1], fy[al0]),
              flow=np.array_equal(enew[al0].astype(np.int64) - eold[al0].astype(np.int64), d[al0]),
              table=np.array_equal(np.sort(nb, 1), np.sort(b1, 1)), places=np.array_equal(nb, b1),
              counts=(died, snapped, made, full) == tuple(r["bonds_" + k] for k in ("died", "snapped", "made", "full")),
              body=bk.body_check(b1, P1[gc.ROW_ALIVE])["ok"], books=r["error"] == 0)
    for k, v in ok.items():
        if not v:
            BAD.append("step %d %s" % (t, k))
    i, k = np.nonzero(b0 != bk.NONE)
    seen["bonds"] += i.size // 2
    seen["edge"] += int((f[i] != f[b0[i, k].astype(np.int64)]).sum()) // 2
    seen["flow"] += int((d != 0).sum())
    for k, v in zip(("died", "snapped", "made", "full"), (died, snapped, made, full)):
        seen[k] += v
print("compared", seen)
few = [k for k in seen if k != "full" and seen[k] < 20]
print("BONDS KEY OK" if not BAD and not few else "BONDS KEY FAILED %s too few: %s" % (BAD[:8], few))
sys.exit(1 if BAD or few else 0)
