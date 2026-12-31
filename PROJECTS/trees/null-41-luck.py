# null-41-luck.py -- repeats Claude-Null's luck figures of answer 41 (luck minus clear) from the saved films. CPU only, about a minute.
# Run from the repo: python -B PROJECTS/trees/null-41-luck.py
import sys, types, json, zlib
sys.modules.setdefault('wgpu', types.ModuleType('wgpu')); sys.path[:0] = ["gpu", "PROJECTS/trees"]; sys.dont_write_bytecode = True
import numpy as np
from concurrent.futures import ProcessPoolExecutor
D = "F:/Kinmere-data/clouds/first/"
def world(a):
    w, seed, start = a                                                  # start: the step where the runs (day 17) begin
    import film, globe_cpu as gc, globe_geom as gg, forest_ref as fr, terrain, tall_trees as tt
    N = 128; S = 6 * N * N
    p = gc.GlobeParams(N=N, F=4, n0=1000, capacity=450000, seed=seed, sun_total=6000.0, bp_on=1, sun_split16=32768)
    g = gg.build_geom(N, d16=p.d16); nbr = g["nbr"].astype(np.int64).reshape(S, 4)
    low = terrain.build(p, g, gc.sun_K(p, g), regions=True, natural=True)["kind"] == terrain.LOW
    allL = fr.light16(g["centre"]); L16 = np.where(low, 0, allL).astype(np.uint32)
    full = tt.full_height(seed, S); lo, hi = np.quantile(full[~low], [1/3, 2/3])
    t0 = 3000 + (start - 32 * 4300) // 43
    cover, soil, kq = fr.init_state(seed, S); done = 0
    looks = {s: film.looks(D + f"{w}-{s}-film.bin") for s in ("clear", "luck")}
    A = {s: np.zeros((4, 7, 2)) for s in looks}                         # block; forest, open, near (1-2), far (9+), high dice, low dice, 1 square; creatures, squares
    n = 0
    for (t, c), (t2, c2) in zip(looks["clear"], looks["luck"], strict=True):
        assert t == t2
        day = (t - start - 1) // 4300                                   # 0..15 = days 17..32
        if not 0 <= day < 16: continue
        while done < 3000 - (-t // 43):                                # the forest ticks inside the steps 0, 43, 86 ...
            cover, soil = fr.tick(cover, soil, allL if done < t0 else L16, kq, nbr, seed, done); done += 1
        tree = cover == 255; land = ~low; dist = np.where(tree, 0, 9)
        for i in range(1, 9): dist = np.where((dist == 9) & (dist[nbr] == i - 1).any(1), i, dist)
        old = tree & land & (soil < fr_04)
        M = [tree & land, ~tree & land, ~tree & land & (dist <= 2), ~tree & land & (dist >= 9), old & (full >= hi), old & (full < lo), ~tree & land & (dist == 1)]
        n += 1
        for s, x in (("clear", c), ("luck", c2)):
            x = x.sum(0, dtype=np.int64)
            for j, m in enumerate(M): A[s][day // 4, j] += [x[m].sum(), m.sum()]
    with np.load(D + f"{w}-clear-world.npz") as z:
        names = {k: z[k] for k in z.files if "cover" in k or "soil" in k}
    same = {k: bool(v.size == S and np.array_equal(v.ravel(), cover if "cover" in k else soil)) for k, v in names.items()}
    out = [f"== {w}: {n} looks; forest rebuilt, equal to the save: {same}"]
    for name, i, j in (("forest / open (note's main number)", 0, 1), ("1-2 squares from a tree / 9+ away (spec)", 2, 3), ("1 square from a tree / 9+ away (Null)", 6, 3), ("high dice / low dice, old trees", 4, 5)):
        r = {s: (A[s][:, i, 0] / A[s][:, i, 1]) / (A[s][:, j, 0] / A[s][:, j, 1]) for s in A}; d = r["luck"] - r["clear"]
        out.append(f"{name}: clear {np.round(r['clear'], 3)} luck {np.round(r['luck'], 3)} difference {np.round(d, 4)} largest {np.abs(d).max():.4f}")
    return "\n".join(out)
fr_04 = 26214
if __name__ == "__main__":
    with ProcessPoolExecutor(2) as ex:
        for x in ex.map(world, [("mixed", 1, 258000), ("spec", 7, 189200)]): print(x)
