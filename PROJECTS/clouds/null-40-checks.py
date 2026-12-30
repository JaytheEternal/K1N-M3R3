# null-40-checks.py -- repeats three calculations of Claude-Null's answer 40 from the saved files. CPU only, half a minute. Run from the repo: python -B PROJECTS/clouds/null-40-checks.py
import sys, json, csv, numpy as np
sys.path.insert(0, "gpu")
from concurrent.futures import ProcessPoolExecutor
D = "F:/Kinmere-data/clouds/first/"
def thin(a):
    w, sky = a
    import cloud_count as cc, globe_cpu as gc, globe_geom as gg, clouds, film
    def setup(s):
        with np.load(D + f"{w}-{s}-world.npz") as z: return gc.GlobeParams(**json.loads(str(z["settings"]))), z["tlight"]
    p, light = setup(sky); geom = gg.build_geom(p.N, d16=p.d16); K = gc.sun_K(p, geom); land = light > 0
    def looks(s):
        h = film.head(D + f"{w}-{s}-film.bin")
        for t, c in film.looks(D + f"{w}-{s}-film.bin"):
            if 28 * h["day"] < t - h["t0"] <= 32 * h["day"]: yield t, c[1].astype(np.int64) + c[2]
    def cls(t):
        sh = clouds.shade(geom["nq"], *clouds.words(p.cloud_seed, p.clouds, t, p.day_steps)) / 65536
        lit = land & (gc.sun_light(p, geom, K, gc.sun_vector(p, t)) > 0)
        return lit, np.where(sh < .7, 0, np.where(sh <= .95, 1, 2))
    tot = {}
    for s in ("clear", "luck", sky):
        v = np.zeros(3)
        for t, c in looks(s):
            lit, k = cls(t); v += np.bincount(k[lit], c[lit], minlength=3)
        tot[s] = v
    out = []
    for s in ("clear", "luck"):
        f = np.round(1000 * tot[sky] / tot[s]).astype(np.int64)
        out.append((s, (f / 1000).tolist(), round(100 * np.mean([cc.swarm(c * f[k], lit, geom["nbr"], p.N) for t, c in looks(s) for lit, k in [cls(t)]]), 1)))
    return w, sky, out
if __name__ == "__main__":
    print("deaths per sun eater per day, shade / bright sun")
    for w in ("mixed", "spec"):
        for s in ("clear", "luck", "drift", "frozen"):
            d = json.load(open(D + f"{w}-{s}-cday.json")); q = np.array(d["dead"])[1:3].sum((0, 2)); n = [x[0] for x in d["speed"]]
            print(w, s, round(4300 * q[2] / n[0], 1), round(4300 * q[4] / n[1], 1))
    g = np.random.default_rng(1).standard_normal((5, 2000000)); a = np.abs(g[2]-g[0]) > 2*np.abs(g[1]-g[0])
    print("chance one world", a.mean().round(3), "both, same direction", round(a.mean()**2/2, 3))
    for w in ("mixed", "spec"):
        r = {s: {int(x["day"]): 100*(float(x["n_waste_low"])+float(x["n_waste_land"]))/float(x["n"]) for x in csv.DictReader(open(D+f"{w}-{s}-days.csv"))} for s in ("clear","luck")}
        print(w, "waste luck by 4 days", [round(np.mean([r["luck"][d]-r["clear"][d] for d in range(b, b+4)]), 2) for b in (17,21,25,29)])
    with ProcessPoolExecutor(4) as ex:
        for x in ex.map(thin, [(w, s) for w in ("mixed","spec") for s in ("drift","frozen")]): print("thinned only", x)
