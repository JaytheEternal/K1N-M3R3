# tie_count.py GPUFOLDER START-world.npz OUT today|real|shut|saved [--steps 4300] [--compass]: the two days of day_check.py again, with every birth and death written down.
# A newborn is tied when a random draw falls below its own "stay" gene, so among newborns with the same gene being tied is a coin toss.
# today: no bodies; real: bodies take room; shut: bodies take room and no energy flows through ties; saved: the world as its
# save has it, bodies already full size (the end of a long run).
# --compass: same directions everywhere, on before the first step (a save keeps its own).
# tie_table.py compares the two sides of that toss. Only reads the world. Writes OUT/<start>-<arm>-ties.npz and -ties.json.
import json, os, sys, time
g, save, out, arm = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4]
DAY = int(sys.argv[sys.argv.index("--steps") + 1]) if "--steps" in sys.argv else 4300
assert arm in ("today", "real", "shut", "saved")
assert 2 * DAY < 30000                   # born and died are 16 bits
sys.path.insert(0, g)
os.chdir(g)
import numpy as np
import bond_run, bp_ladder, bp_terrain, compass, field_cpu as fc, globe_cpu as gc, lean_load, savegame
lean_load.lean_loading()
os.makedirs(out, exist_ok=True)
name = os.path.basename(save).replace("-world.npz", "") + "-" + arm
w = savegame.load(save, "gpu")[0]
p, N, t0, cap, Q = w.p, int(w.p.N), int(w.t), int(w.p.capacity), w.device.queue
HI = min(cap, 600000)                    # births fill the lowest empty places, so nobody lives higher up; checked at every birth
NONE, MARK, LOOK = 0xFFFFFFFF, max(DAY // 10, 1), 50
AGES = (0, 50, 150, 400)                 # steps since the birth, for the energy comparison
assert w.bgene_test16 == 0 and p.brain_bc16 == 0 and not p.tox_on and not p.chem_k and p.brain_v2 and not w.bond_shut
assert (w.spacing > 0) == (arm == "saved"), "bodies: not as the arm says"
if "--compass" in sys.argv:
    assert arm != "saved" and not w.compass
    w.set_compass(True)
J = compass.table(w.geom) if w.compass else None
if arm == "shut":                        # only the valves change: the same ties, no energy through them
    before = w.bonds().copy()
    w.set_bonds(shut=True)
    assert w.bond_shut and np.array_equal(before, w.bonds())


def buf(b, kind, words, first=0, n=None):
    n = HI * words if n is None else n
    return np.frombuffer(Q.read_buffer(b, 4 * first, 4 * n), kind)


def row(r, kind=np.uint32):
    return buf(w.parts_buf, kind, 1, r * cap)


def h3(slot, stream, key):
    return fc.pcg(slot.astype(np.uint64) ^ fc.pcg(np.array([key ^ stream]))[0])


def gauss(slot, stream, key):
    a, b = h3(slot, stream, key).astype(np.int64), h3(slot, stream + 1, key).astype(np.int64)
    return (((a & 65535) + (a >> 16) + (b & 65535) + (b >> 16) - 131070) * 1774) >> 10


def tdiv(x, n):
    return np.sign(x) * (np.abs(x) // n)


class Grow:
    """columns that grow: one entry per creature that ever lived here"""
    def __init__(self, **kinds):
        self.n, self.c = 0, {k: np.zeros(1 << 20, v) for k, v in kinds.items()}

    def add(self, n, **v):
        while self.n + n > len(next(iter(self.c.values()))):
            self.c = {k: np.concatenate([a, np.zeros_like(a)]) for k, a in self.c.items()}
        ids = np.arange(self.n, self.n + n)
        for k, x in v.items():
            self.c[k][ids] = x
        self.n += n
        return ids


# par: id of the parent; born, died: step; coin: 1 = the draw said tied; tied: it was; full: the parent had six ties already
who = Grow(par=np.int32, born=np.int16, died=np.int16, stay=np.uint32, coin=np.int8, tied=np.int8, full=np.int8, way=np.int8, crowd=np.int16, deep=np.int16)
alive = row(gc.ROW_ALIVE) == 1
assert alive.sum() == w.n_alive()
idof = np.full(HI, -1, np.int64)
q = np.flatnonzero(alive)
idof[q] = who.add(q.size, par=-1, born=0, died=-1, coin=-1, tied=-1)
way, crowd = np.zeros(HI, np.int8), np.zeros(HI, np.int16)
last = np.full(HI, -1, np.int64)         # the youngest child of the creature in each place
marks, looks, sums, misfit, checked = [], [], [], 0, 0


def refresh(P):
    q = np.flatnonzero(alive)
    way[q] = bp_terrain.ways(P[gc.ROW_A:gc.ROW_A + 4][:, q])
    sq = (P[gc.ROW_FACE, q].astype(np.int64) * N + (P[gc.ROW_PU, q] >> 16)) * N + (P[gc.ROW_PV, q] >> 16)
    crowd[q] = np.bincount(sq, minlength=6 * N * N)[sq] - 1
    return q


def toss(q, s, role):
    """for the creatures q: entry of the coin they stand under (their own, or their youngest child's), its age"""
    e = idof[q] if role == 0 else last[q]
    ok = e >= 0
    ok[ok] &= (who.c["coin"][e[ok]] >= 0) & (who.c["full"][e[ok]] == 0)
    return q[ok], e[ok], s - who.c["born"][e[ok]]


def energy(P, bond, s, key):
    """After the step: what each creature took in, paid for moving, and what the ties' pull did to that bill."""
    global misfit, checked
    pull = buf(w.bpull_buf, np.int32, 2).reshape(HI, 2).astype(np.int64)
    flow = buf(w.bflow_buf, np.uint32, 2).reshape(HI, 2).astype(np.int64)
    bo = buf(w.brains.OUT, np.int32, 16).reshape(HI, 16)[:, :2].astype(np.int64)
    after = row(gc.ROW_E).astype(np.int64)
    keep = was & alive & ~split & ~fresh
    q = np.flatnonzero(keep)
    v = P[[gc.ROW_VU, gc.ROW_VV]][:, q].astype(np.int32).astype(np.int64)
    push = bo[q].T * p.push_q
    if J is not None:                    # the brain pushes east and north: back to the face's own directions
        sq = (P[gc.ROW_FACE, q].astype(np.int64) * N + (P[gc.ROW_PU, q] >> 16)) * N + (P[gc.ROW_PV, q] >> 16)
        push = compass.push_out(J[sq], bo[q, 0], bo[q, 1], p.push_q)
    own = np.stack([((v[a] * p.vd16) >> 16) + push[a] + ((gauss(q, 1 + 2 * a, key) * p.n16) >> 16) for a in (0, 1)])

    def bill(x):
        x = np.clip(x, -VLIM, VLIM)
        s2 = (x ** 2).sum(0)
        k = np.minimum(1, p.vmax16 / np.sqrt(np.maximum(s2, 1)))
        return s2 * k * k * p.cm16 / 2 ** 28

    full = bill(own + pull[q].T)
    paid = flow[q, 1] - after[q] - p.cb_q
    misfit, checked = misfit + int((np.abs(paid - full) > 40 + full * 1e-3).sum()), checked + q.size
    # the spring of every tie whose two ends are on one face: pushing (nearer than one square) and pulling (farther)
    near = np.zeros((2, HI), np.int64)
    ij = bond_run.pairs(bond)
    i, j = np.concatenate([ij[:, 0], ij[:, 1]]), np.concatenate([ij[:, 1], ij[:, 0]])
    same = P[gc.ROW_FACE, i] == P[gc.ROW_FACE, j]
    other = np.zeros(HI, bool)
    other[i[~same]] = True
    i, j = i[same], j[same]
    D = np.stack([P[r, j].astype(np.int64) - P[r, i].astype(np.int64) for r in (gc.ROW_PU, gc.ROW_PV)])
    r = np.maximum(np.floor(np.sqrt((D.astype(np.float64) ** 2).sum(0))), 1)
    F = D * (r - 65536) / (4 * r)
    for a in (0, 1):
        near[a] = np.bincount(i, np.where(r < 65536, F[a], 0), minlength=HI).astype(np.int64)
    squeezed = np.bincount(i, r < 65536, minlength=HI)
    no_tie, no_push = bill(own), bill(own + pull[q].T - near[:, q])
    tied = (bond[q] != NONE).any(axis=1)
    took = flow[q, 0] - P[gc.ROW_E, q].astype(np.int64)
    shared = flow[q, 1] - flow[q, 0]
    assert shared.any() != (arm == "shut"), "energy through ties: not as the arm says"
    U = float(p.Q)
    one = dict(s=s, tied=[], single=[])
    m = tied & ~other[q]
    for lab, m in (("tied", m), ("tied_near", m & (squeezed[q] > 0)), ("tied_far", m & (squeezed[q] == 0)), ("single", ~tied)):
        one[lab] = [int(m.sum())] + [float(x[m].sum() / U) for x in (took, shared, full, no_tie, no_push)] + [float(crowd[q][m].sum())]
    one["crowd"] = [[int((m & c).sum()), float(full[m & c].sum() / U), float(no_tie[m & c].sum() / U), float(no_push[m & c].sum() / U)]
                    for m in (tied & ~other[q],) for c in (crowd[q] < 6, (crowd[q] >= 6) & (crowd[q] < 11), crowd[q] >= 11)]
    val = dict(took=took / U, shared=shared / U, moved=full / U, others=crowd[q].astype(float), energy=after[q] / U, tied=tied.astype(float))
    at = np.full(HI, -1)
    at[q] = np.arange(q.size)
    for role in (0, 1):
        qq, e, age = toss(q, s, role)
        pr = who.c["stay"][e] / 65536
        c = who.c["coin"][e]
        ok = (pr > 0.02) & (pr < 0.98)
        a = np.searchsorted(AGES, age, side="right") - 1
        h = np.where(c == 1, 1 / np.maximum(pr, 1e-9), 1 / np.maximum(1 - pr, 1e-9)) * pr * (1 - pr)   # the overlap weight
        one["toss%d" % role] = [[[float(h[z].sum())] + [float((h[z] * val[k][at[qq[z]]]).sum()) for k in val]
                                 for z in (ok & (a == A) & (c == C) for C in (0, 1))] for A in range(len(AGES))]
    one["what"] = list(val)
    return one


VLIM = int(next(x for x in open(os.path.join(g, "particles_globe.wgsl"), encoding="utf-8") if "const VLIM" in x).split("=")[1].split("li")[0].strip(" ;\n"))
start, ties0, wrong = time.time(), len(bond_run.pairs(w.bonds())), 0
refresh(w.get_parts())
for s in range(1, 2 * DAY + 1):
    if (s - 1) % MARK == 0:              # a list of everybody, before the step: groups fixed here are followed by tie_table.py
        P, bond = w.get_parts()[:, :HI], w.bonds()[:HI]
        q = refresh(P)
        marks.append(dict(s=s - 1, id=idof[q].astype(np.int32), ties=(bond[q] != NONE).sum(axis=1).astype(np.int8), energy=P[gc.ROW_E, q].copy(),
                          genes=buf(w.bgene_buf, np.uint32, 10).reshape(HI, 10)[q].astype(np.float32) / 65536, way=way[q].copy(), crowd=crowd[q].copy()))
    look = s % LOOK == 0
    if look:
        P, bond0 = w.get_parts()[:, :HI], w.bonds()[:HI]
        refresh(P)
    if arm in ("real", "shut") and s <= DAY + 1:
        w.set_spacing(8, min(10923 * s // DAY, 10923), 1)
    key = fc.step_key(p.seed ^ p.luck, int(w.t))
    r = w.step()
    if r["error"] != 0 or r["overflow"]:
        raise RuntimeError("step %d: the energy books are off: %s" % (w.t, r["error"]))
    sums.append([r[k] for k in ("births", "deaths", "bonds_made", "bonds_died", "bonds_snapped")])
    pairs = np.asarray(bp_ladder.birth_pairs(w, r["births"]), np.int64).reshape(-1, 2)
    kid, mum = pairs[:, 0], pairs[:, 1]
    assert not kid.size or kid.max() < HI
    was, alive = alive, row(gc.ROW_ALIVE) == 1
    fresh, split = np.zeros(HI, bool), np.zeros(HI, bool)
    fresh[kid], split[mum] = True, True
    gone = was & (~alive | fresh)
    assert gone.sum() == r["deaths"] and (alive & ~was & ~fresh).sum() == 0
    who.c["died"][idof[gone]] = s
    idof[gone], last[gone] = -1, -1
    if kid.size:
        B, G = buf(w.bond_buf, np.uint32, 6).reshape(HI, 6), buf(w.bgene_buf, np.uint32, 10).reshape(HI, 10)
        stay = G[kid, 0]
        coin = (h3(mum, 6020, key) & np.uint64(65535)).astype(np.int64) < stay
        tied = B[kid, 0] == mum
        full = ~tied & (B[mum] != NONE).all(axis=1)
        wrong += int((coin != tied)[~full].sum())
        way[kid], crowd[kid] = way[mum], crowd[mum]
        assert (idof[mum] >= 0).all()
        ids = who.add(kid.size, par=idof[mum], born=s, died=-1, stay=stay, coin=coin, tied=tied, full=full, way=way[mum], crowd=crowd[mum],
                      deep=who.c["deep"][idof[mum]] + 1)
        idof[kid], last[mum], last[kid] = ids, ids, -1
    if look:
        looks.append(energy(P, bond0, s, key))
    if s % (DAY // 5) == 0:
        print("%s step %d: alive %d, born %d, draws that don't fit %d, move bills that don't fit %d of %d, %.0f s" % (
            name, s, alive.sum(), who.n, wrong, misfit, checked, time.time() - start), flush=True)
S = np.array(sums, np.int64)
if ties0 + int(S[:, 2].sum() - S[:, 3].sum() - S[:, 4].sum()) != len(bond_run.pairs(w.bonds())):
    raise RuntimeError("the book of ties is off")
assert ((who.c["died"][:who.n] < 0).sum()) == w.n_alive()
flat = {"m%02d_%s" % (k, a): x for k, m in enumerate(marks) for a, x in m.items() if a != "s"}
np.savez(os.path.join(out, name + "-ties.npz"), marks=np.array([m["s"] for m in marks]), sums=S, **{k: v[:who.n] for k, v in who.c.items()}, **flat)
json.dump(dict(name=name, t0=t0, day=DAY, cap=cap, ages=AGES, wrong=wrong, misfit=misfit, checked=checked, looks=looks), open(os.path.join(out, name + "-ties.json"), "w"))
print("DONE", name, "%.0f s, both books exact" % (time.time() - start), flush=True)
