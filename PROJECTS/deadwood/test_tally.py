# test_tally.py -- the counting against a small world on the processor, whose step says what was eaten and written. python -B PROJECTS/deadwood/test_tally.py
import os, sys, types
sys.modules.setdefault("wgpu", types.ModuleType("wgpu"))
sys.path[:0] = [os.path.join(os.getcwd(), "gpu"), os.path.dirname(os.path.abspath(__file__))]; sys.dont_write_bytecode = True
import numpy as np, globe_cpu as gc, tally

p = gc.GlobeParams(N=16, F=4, n0=1500, capacity=4000, seed=3, sun_total=94.0)
w = gc.CpuGlobe(p); S = 6 * p.N ** 2; low = np.arange(S) % 5 == 0
T = tally.Tally(w.get_parts(), p.N, p.wf16, False, 0, low, 50); born = died = 0; alive0 = w.n_alive()
for t in range(300):
    P = w.get_parts(); r = w.step(); Q = w.get_parts()
    a0, a1 = P[gc.ROW_ALIVE] == 1, Q[gc.ROW_ALIVE] == 1
    same = (P[gc.ROW_A:gc.ROW_A + 8] == Q[gc.ROW_A:gc.ROW_A + 8]).all(0)
    c = np.flatnonzero(a1 & (~a0 | ~same)); assert c.size == r["births"], (t, c.size, r["births"])
    before = T.wrote.sum(); ate, gone = T.step(t, P, Q, Q[gc.row_gr(4):gc.row_gr(4) + 4], np.stack([c, np.zeros_like(c)], 1))
    assert ate == r["absorbed"] and gone == r["deaths"] and T.wrote.sum() - before == r["written"], t
    born += r["births"]; died += r["deaths"]
assert T.B[tally.BORN].sum() == born and T.B[tally.DIED].sum() == died and alive0 + born - died == w.n_alive() and born and died
# kinds: labels by hand
a = np.array([[80, 10, 5, 5], [10, 10, 75, 5], [5, 50, 5, 40], [68, 20, 6, 6], [6, 6, 70, 18], [50, 40, 5, 5], [30, 30, 20, 20]]).T
assert tally.kinds(a).tolist() == [1, 2, 0, 5, 6, 3, 4]
# the split of the waste eaters: one that was in a lowland 40 steps ago counts, one that never was does not
P = gc.blank_parts(p)
for s, sqv in ((0, 6), (1, 7)): gc.put_creature(P, p, s, 0, (sqv // 16) * 65536 + 9, (sqv % 16) * 65536 + 9, 10 ** 6, [0, 65536, 0, 0], [0, 0, 65536, 0])
T = tally.Tally(P, p.N, p.wf16, False, 0, low, 50); T.seen[0] = 60; food = np.zeros((4, P.shape[1]), np.uint32); food[1, :2] = 7
T.step(100, P, P, food, np.zeros((0, 2), np.int64)); assert T.lowly.sum() == 7 and T.B[tally.E1, 0].sum() == 14
print("ALL OK, births", born, "deaths", died)
