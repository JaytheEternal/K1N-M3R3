# Checks of the answer key tall_trees.py. CPU only. Usage: python -B test_tall_trees.py PATH_TO_gpu
import sys, types, math
sys.modules.setdefault('wgpu', types.ModuleType('wgpu')); sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import numpy as np, globe_cpu as gc, globe_geom as gg, forest_ref as fr, tall_trees as tt
def ok(name, x): print(("ok   " if x else "FAIL ") + name); assert x
for N in (16, 32, 64, 128, 200):
    g = gg.build_geom(N); tab = tt.Tables(N); S = 6 * N * N
    ok("N %d: the middle of every square finds its own square" % N, (tab.square(g["nq"].astype(np.int64)) == np.arange(S)).all())
    d = np.random.default_rng(N).standard_normal((200000, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    FR = gg.FRAMES.astype(float); f = np.argmax(d @ FR[:, 0].T, 1); n = (d * FR[f, 0]).sum(1)
    c = [np.clip(((np.arctan((d * FR[f, i]).sum(1) / n) + math.pi / 4) * N / (math.pi / 2)).astype(int), 0, N - 1) for i in (1, 2)]
    ok("N %d: random points, same square as exact maths in %.4f" % (N, (m := (tab.square(np.round(d * 32768).astype(np.int64)) == (f * N + c[0]) * N + c[1]).mean())), m > .98)
N = 64; S = 6 * N * N; p = gc.GlobeParams(N=N, F=4, n0=10, capacity=1000, seed=1, sun_total=6000.0); g = gg.build_geom(N); K = gc.sun_K(p, g); tab = tt.Tables(N)
nbr = g["nbr"].astype(np.int64).reshape(S, 4); full = tt.full_height(1, S)
ok("full heights lie between 1 and 6 squares", full.min() >= 65536 and full.max() < 6 * 65536)
# one lone tree, 3 squares high, on the equator: shadow on the side away from the sun, as long as the angle says
one = np.zeros(S, np.uint32); q = g["nq"] / 32768.; tree = int(np.argmin(np.abs(q[:, 2]) + 9 * (1 - q[:, 0]))); one[tree] = 255; h = np.where(one, 3 << 16, 0).astype(np.uint32)
R = 4 * N / (2 * math.pi)
for hour in (-5, -3, 3, 5):
    sv = gc.sun_vector(p, int(hour / 24 * p.day_steps)); by = tt.blockers(tab, g["nq"], one, h, sv); hitsq = np.flatnonzero(by == tree)
    east = q[hitsq] @ np.cross([0, 0, 1], q[tree]); sun_east = np.array(sv) @ np.cross([0, 0, 1], q[tree]); ang = np.arccos(np.clip(q[hitsq] @ q[tree], -1, 1)).max() * R
    el = math.radians(90 - 15 * abs(hour))
    # exact: the farthest ground point whose ray grazes the top: angle a with cos(e)/cos(e+a) = 1+3/R, sun height e there = el - a
    a = max((v for v in np.arange(0, .6, 1e-4) if el - v > 0 and math.cos(el - v) / math.cos(el) < 1 + 3 / R), default=0) * R
    ok("lone tree, %+d h from noon: %d squares shaded, on the far side, %.1f long (exact %.1f)" % (hour, hitsq.size, ang, a), hitsq.size > 0 and (east * sun_east < 0).all() and abs(ang - min(a, tt.REACH)) < 1.5)
ok("sun overhead: a lone tree shades nothing", (tt.blockers(tab, g["nq"], one, h, gc.sun_vector(p, 0)) == tree).sum() == 0)
ok("no trees, no shadows", (tt.blockers(tab, g["nq"], one * 0, h * 0, gc.sun_vector(p, 900)) == tt.NONE).all())
# books: a real forest, three days, both modes, small stores so that some are full
light16 = fr.light16(g["centre"])
for mode in (tt.TALL, tt.EVEN):
    for smax in (2 ** 30, 3 * 10 ** 7):
        cover, soil, kq = fr.init_state(1, S)
        for t in range(2500): cover, soil = fr.tick(cover, soil, light16, kq, nbr, 1, t)
        rng = np.random.default_rng(5); field = rng.integers(0, 10 ** 6, (4, S)).astype(np.uint64); store = np.where(cover == 255, rng.integers(0, smax, S), 0).astype(np.uint64); split = np.where(rng.random(S) < .5, 65536, 0).astype(np.uint64)
        got = 0; sp = 0; gifts = 0; good = True
        for k in range(100):
            t = 1 + 43 * k; by = tt.blockers(tab, g["nq"], cover, tt.height(cover, soil, full), gc.sun_vector(p, tt.sun_step(t)))
            L = gc.sun_light(p, g, K, gc.sun_vector(p, t)).astype(np.uint64); part = (L * split) >> np.uint64(16); field[2] += part; field[0] += L - part
            before = int(field.sum()) + int(store.sum()); r = tt.move(mode, L, by, cover, field, split, store, 32768, smax)
            good &= int(field.sum()) + int(store.sum()) == before + r["gift"] and int(field.max()) < 2 ** 40 and 0 <= r["gift"] < S; got += r["moved"]; sp += r["spilled"]; gifts += r["gift"]
            good &= int(store.max()) <= smax
        ok("books exact, mode %d, store limit %.0e: moved %.3e, spilled %.3e, gift %.1e of moved" % (mode, smax, got, sp, gifts / got), good and got > 0 and sp > 0)
# whole steps in the order of the sim: table, sun, move, forest tick inside every step that divides by 43, forest energy. From step 0, trees die on the way
def forest_energy(L, cover, field, split, store, dq32, smax):
    tree = cover == 255; room = np.where(store < smax, smax - np.minimum(store, np.uint64(smax)), 0).astype(np.uint64)
    cap = np.where(tree, np.minimum((L * np.uint64(32768)) >> np.uint64(16), room), 0).astype(np.uint64); c2 = np.minimum((cap * split) >> np.uint64(16), field[2]); c0 = np.minimum(cap - ((cap * split) >> np.uint64(16)), field[0])
    st = store + c0 + c2; drip = np.where(tree, (st * np.uint64(dq32)) >> np.uint64(32), 0).astype(np.uint64); d2 = (drip * split) >> np.uint64(16)
    field[0] += drip - d2 - c0; field[2] += d2 - c2; field[1] += np.where(tree, 0, store).astype(np.uint64); store[:] = np.where(tree, st - drip, 0)
ok("step 0 has a table of its own", tt.sun_step(0) == -21 and tt.sun_step(1) == tt.sun_step(43) == 22 and tt.sun_step(44) == 65)
for mode in (tt.TALL, tt.EVEN):
    cover, soil, kq = fr.init_state(1, S)
    for t in range(2500): cover, soil = fr.tick(cover, soil, light16, kq, nbr, 1, t)
    field = np.zeros((4, S), np.uint64); store = np.zeros(S, np.uint64); key = None; deaths = 0; good = True
    for t in range(0, 5 * 43 + 5):
        if (t - 1) // 43 != key: key = (t - 1) // 43; by = tt.blockers(tab, g["nq"], cover, tt.height(cover, soil, full), gc.sun_vector(p, tt.sun_step(t)))
        L = gc.sun_light(p, g, K, gc.sun_vector(p, t)).astype(np.uint64); part = (L * split) >> np.uint64(16); field[2] += part; field[0] += L - part
        before = int(field.sum()) + int(store.sum()); fed = np.bincount(by[(by != tt.NONE) & (L > 1)].astype(np.int64), minlength=S) > 0; r = tt.move(mode, L, by, cover, field, split, store, 32768, 2 ** 30)
        if t % 43 == 0:
            old = cover; cover, soil = fr.tick(cover, soil, light16, kq, nbr, 1, 2500 + t // 43); gone = (old == 255) & (cover == 0) & fed; deaths += int(gone.sum()); waste = field[1].copy(); had = store.copy()
        forest_energy(L, cover, field, split, store, 2 ** 32 // (4 * p.day_steps), 2 ** 30)
        if t % 43 == 0: good &= (field[1][gone] - waste[gone] == had[gone]).all() and (had[gone] > 0).all() and not store[gone].any()
        good &= int(field.sum()) + int(store.sum()) == before + r["gift"] and int(field.max()) < 2 ** 40
    ok("whole steps from step 0, mode %d: books exact, %d trees died with light coming in and dropped it as waste" % (mode, deaths), good and deaths > 0)
# even shade with no light on open ground: at night, and a world that is all forest
for name, cov, sun in (("night", cover, 0), ("all forest", np.full(S, 255, np.uint32), 1)):
    L = gc.sun_light(p, g, K, gc.sun_vector(p, 0)).astype(np.uint64) * np.uint64(sun); f = np.full((4, S), 10 ** 6, np.uint64); st = np.zeros(S, np.uint64)
    r = tt.move(tt.EVEN, L, tt.blockers(tab, g["nq"], cov, tt.height(cov, soil, full), gc.sun_vector(p, 0)) , cov, f, split, st, 32768, 2 ** 30)
    ok("even shade, no light on open ground (%s): nothing moves" % name, r == dict(moved=0, spilled=0, gift=0) and (f == 10 ** 6).all() and not st.any())
