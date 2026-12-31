# who_eats.py -- two days of a saved study world, every meal counted (who-eats.md). Needs the graphics card; reads the save, never writes it.
# Run from the repo: python -B PROJECTS/deadwood/who_eats.py mixed|spec OUT_FOLDER [BINS]       (BINS: a short try, no tables)
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); GPU = os.path.join(os.path.dirname(os.path.dirname(HERE)), "gpu")
sys.path[:0] = [GPU, HERE, os.path.join(os.path.dirname(HERE), "clouds")]
import numpy as np
import forest_ref as fr, globe_cpu as gc, globe_geom as gg, terrain, tally
from tally import W, BORN, DIED, HEADS, E0

SRC, BIN, HALF, AFTER = "F:/Kinmere-data/clouds/first/", 43, 50, 10        # 50 forest updates = half a day; 10 = 430 steps
name, out = sys.argv[1], os.path.abspath(sys.argv[2]); BINS = int(sys.argv[3]) if len(sys.argv) > 3 else 4 * HALF
FULL = BINS == 4 * HALF; run = name + "-clear"; os.makedirs(out, exist_ok=True); os.chdir(GPU)


def forests(p, geom, low, tick0):
    """cover and soil after every forest update from one day before the save to the end: [0] belongs to update tick0 - 101"""
    S, nbr = p.S, geom["nbr"].astype(np.int64).reshape(p.S, 4)
    light = fr.light16(geom["centre"]); dark = np.where(low, 0, light).astype(np.uint32); on = tick0 - 48 * 100       # map on 32 days before "day 16", the runs are 16 days
    cover, soil, kq = fr.init_state(p.seed, S); C, G = [], []
    for t in range(tick0 + BINS):
        cover, soil = fr.tick(cover, soil, light if t < on else dark, kq, nbr, p.seed, t)
        if t >= tick0 - 101: C.append(cover == 255); G.append(soil.astype(np.uint16))
    return np.array(C), np.array(G)


def zones(nbr, S):
    """(S, 13) squares within 2 steps, the square itself first; -1 where a cube corner makes two of them one"""
    z = np.concatenate([np.arange(S)[:, None], nbr, nbr[nbr].reshape(S, 16)], 1); z.sort(1)
    z[:, 1:][z[:, 1:] == z[:, :-1]] = -1
    z = -np.sort(-z, 1); assert (z[:, 13:] == -1).all()
    return z[:, :13]


def main():
    import lean_load, savegame, bp_ladder
    from switch_day import brains_from_disk
    lean_load.lean_loading(); brains_from_disk(SRC + run + "-world.npz", out)
    w = savegame.load(SRC + run + "-world.npz")[0]; p = w.p; N, S, cap = p.N, p.S, p.capacity
    assert not (p.clouds or p.tox_on or p.bp_hz16) and p.bp_on and w.t % BIN == 0
    geom = w.geom; nbr = geom["nbr"].astype(np.int64).reshape(S, 4); kind = terrain.build(p, geom, w.K, regions=True, natural=True)["kind"]
    low = kind == terrain.LOW; assert np.array_equal(np.asarray(w.terrain) >> 24 == terrain.LOW, low); far = terrain.edge_dist(kind, nbr)
    t0, tick0 = int(w.t), int(w.forest.tick_no); C, G = forests(p, geom, low, tick0)
    assert np.array_equal(w.forest.cover_soil()[0] == 255, C[100]) and np.array_equal(w.forest.cover_soil()[1], G[100]); print("forest rebuilt, step", t0, flush=True)
    cov = lambda b: C[101 + b]                                             # cover during stretch b (the update happens inside its first step, before the meals)
    q = geom["nq"].astype(np.int64); Z = zones(nbr, S); Zi = np.where(Z < 0, S, Z)
    day = [(q @ np.asarray(gc.sun_vector(p, t0 + b * BIN + 21), np.int64)) > 0 for b in range(BINS)]
    # ---- falls and standing trees, chosen now from the forest alone
    dice = np.random.default_rng(41); falls, lost = [], 0                   # rows: stretch, fallen tree, standing tree
    for b in range(HALF, 3 * HALF) if FULL else range(1, BINS - AFTER):
        a, z = C[100 + b], C[101 + b]; dead = np.flatnonzero(a & ~z & ~low); stays = a & ~low & C[101 + b:101 + b + AFTER].all(0)
        trees = np.append(a, False)[Zi].sum(1); cls = np.digitize(trees, [5, 9]); g = G[100 + b].astype(np.int64) // 1311
        key = (g * 3 + cls) * 2 + day[b]; pool = np.flatnonzero(stays); pool = pool[np.argsort(key[pool], kind="stable")]; pk = key[pool]
        for s in dead:
            i, j = np.searchsorted(pk, [key[s], key[s] + 1])
            if j > i: falls.append((b, s, pool[dice.integers(i, j)]))
            else: lost += 1
    falls = np.array(falls, np.int64).reshape(-1, 3); print(len(falls), "falls with a match,", lost, "without", flush=True)
    # ---- the replay
    q_, buf = w.device.queue, w.parts_buf; gr = gc.row_gr(4)
    rows = lambda r, n: np.frombuffer(q_.read_buffer(buf, 4 * cap * r, 4 * cap * n), np.uint32).reshape(n, cap)
    P = rows(0, 19)[:15]; T = tally.Tally(P, N, p.wf16, bool(p.bp_link), w.carry16, low, HALF * BIN)
    kinds0 = np.bincount(T.kind[P[gc.ROW_ALIVE] == 1], minlength=W)
    place_t = np.zeros((7, W, 2, 4)); lowly_t = np.zeros((2, 4)); written = np.zeros((4, 2), np.int64); books = dict.fromkeys(("sun_in", "absorbed", "written", "detritus", "sent1", "sent3", "drip", "dumped", "captured"), 0)
    F = np.zeros((len(falls), 2, AFTER + 1, 9, W), np.float32)             # 7 counts, number at the start and at the end of the stretch
    D = np.zeros((len(falls), 2, AFTER + 1, 3, 4), np.float32)             # summed diets of those present (at the start), born, died
    cum = np.zeros((W + 2, S)); spots, start = [], {}                      # channel 1 eaten per square: the 7 kinds, waste eaters lately in a lowland, dropped by creatures
    count = lambda P: (lambda i: np.bincount(T.kind[i] * S + tally.square(P, i, N), minlength=W * S).reshape(W, S))(np.flatnonzero(P[gc.ROW_ALIVE] == 1))
    def diets(P, i): sq = tally.square(P, i, N); return np.array([np.bincount(sq, P[gc.ROW_A + c, i] / 65536, minlength=S) for c in range(4)])
    clock, t1 = time.time(), None
    for b in range(BINS):
        dead = C[100 + b] & ~cov(b); store = w.forest.get_store(); drop = np.where(dead, store, 0).astype(np.int64)
        main_day = HALF <= b < 3 * HALF; T.clear(); n0 = count(P); d0 = diets(P, np.flatnonzero(P[gc.ROW_ALIVE] == 1)); db, dd = np.zeros((2, 4, S))
        if main_day:
            for s in np.flatnonzero(dead): spots.append([b, s, drop[s], far[s]]); start[len(spots) - 1] = cum[:, s].copy()
        for k in range(BIN):
            t = t0 + b * BIN + k; r = w.step()
            assert r["t"] == t and r["error"] == 0 and not r["overflow"] and r["harm_out"] == 0 and r["poison_out"] == 0
            Q = rows(0, 19); Q, food = Q[:15], Q[gr:gr + 4]; pairs = np.asarray(bp_ladder.birth_pairs(w, r["births"]), np.int64).reshape(-1, 2)
            was = T.wrote.copy(); ate, gone = T.step(t, P, Q, food, pairs); now = T.wrote - was
            assert ate == r["absorbed"] and gone == r["deaths"] and now.sum() == r["written"] and now[1, 1] == r["sent1"] and now[3, 1] == r["sent3"], t
            assert k or r["forest"]["dumped"] == drop.sum(), "the dead trees dropped something else"
            ch = pairs[:, 0]; fell = np.zeros(cap, bool); fell[ch] = True; fell = np.flatnonzero((P[gc.ROW_ALIVE] == 1) & (fell | (Q[gc.ROW_ALIVE] != 1)))
            if ch.size: db += diets(Q, ch)
            dd += diets(P, fell)
            if main_day:
                for x in books: books[x] += r["forest"][x] if x in ("drip", "dumped", "captured") else r[x]
            P = Q
        B = T.B; n1 = count(P); fresh = C[1 + b:101 + b].any(0) & ~cov(b)
        place = np.where(low, 3, np.where(cov(b), 0, np.where(fresh, 1, 2))); pn = np.where(day[b], 0, 1) * 4 + place
        if main_day:
            written += T.wrote
            for a in range(7):
                for i in range(W): place_t[a, i] += np.bincount(pn, B[a, i], minlength=8).reshape(2, 4)
            lowly_t += np.bincount(pn, T.lowly, minlength=8).reshape(2, 4)
        cum[:W] += B[E0 + 1]; cum[W] += T.lowly; cum[W + 1] += T.wrote1
        for n, sp in enumerate(spots):
            if b == sp[0] + HALF - 1: start[n] = cum[:, sp[1]] - start[n]
        A = np.concatenate([B, n0[None], n1[None]]).reshape(9 * W, S); A = np.concatenate([A, np.zeros((9 * W, 1))], 1); X = np.concatenate([np.concatenate([d0, db, dd]), np.zeros((12, 1))], 1)
        o = b - falls[:, 0] + 1; m = np.flatnonzero((o >= 0) & (o <= AFTER))
        for side in (0, 1):
            z = Zi[falls[m, 1 + side]]; F[m, side, o[m]] = A[:, z].sum(2).T.reshape(-1, 9, W); D[m, side, o[m]] = X[:, z].sum(2).T.reshape(-1, 3, 4)
        if b % 20 == 19 or not FULL:                                       # a look at the "lately in a lowland" split itself: alive creatures per kind, those lately in a lowland, their squares from it
            i = np.flatnonzero(P[gc.ROW_ALIVE] == 1); age = t - T.seen[i]; k_ = T.kind[i]; fr_ = far[tally.square(P, i, N)]; new = age <= T.recent
            print("   lately in a lowland, % per kind:", " ".join("%.2f" % (100 * new[k_ == j].mean()) for j in range(W)), "| waste eaters: %d, not lately %d, 16+ squares away %d (of these not lately %d), oldest visit %d steps ago"
                  % ((k_ == 0).sum(), ((k_ == 0) & ~new).sum(), ((k_ == 0) & (fr_ > 15)).sum(), ((k_ == 0) & (fr_ > 15) & ~new).sum(), age[k_ == 0].max()), flush=True)
        if b % 20 == 19 or not FULL: print("stretch %d of %d, %.0f s, %d alive" % (b + 1, BINS, time.time() - clock, r["n_alive"]), flush=True)
    assert np.array_equal(w.forest.cover_soil()[0] == 255, C[100 + BINS]), "the forest went another way"
    np.savez_compressed(os.path.join(out, name + ("-meals.npz" if FULL else "-try.npz")), kinds0=kinds0, place=place_t, lowly=lowly_t, written=written, books=json.dumps(books), falls=falls, lost=lost, F=F, D=D,
                        spots=np.array(spots, np.int64).reshape(-1, 4), eaten=np.array([start[n] for n in range(len(spots))]).reshape(-1, W + 2), day=np.array([day[f[0]][f[1]] for f in falls], bool), carry16=w.carry16, t0=t0)
    print("DONE", name, "%.0f s" % (time.time() - clock))


if __name__ == "__main__":
    main()
