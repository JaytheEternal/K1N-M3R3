# who_eats_read.py -- the tables of who-eats.md from the counts of who_eats.py. Run from the repo: python -B PROJECTS/deadwood/who_eats_read.py FOLDER mixed|spec
import json, os, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.modules.setdefault("wgpu", types.ModuleType("wgpu"))
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(HERE)), "gpu"), HERE]; sys.dont_write_bytecode = True
import numpy as np
from tally import KINDS, W, HEADS, BORN, DIED, E0
FIVE = KINDS[:5]; PL = ["on a tree", "fresh deadwood", "other land", "lowland"]; CH = ["grass", "waste 1", "plains", "waste 2"]


def five(x, axis):
    """7 kinds to the viewer's 5: both nearly-kinds are own-waste creatures"""
    x = np.moveaxis(x, axis, 0); y = x[:5].copy(); y[3] += x[5] + x[6]
    return np.moveaxis(y, 0, axis)


def fall_table(F, sel, look):
    """per kind: the numbers near falls and near standing trees, and the difference with its standard error over falls (ratio of sums, jackknife by 40 groups)"""
    X = F[sel]; n = len(X); grp = np.arange(n) % 40; out = []
    num = X[:, :, look].sum(2)                                             # (n, 2, 9, W)
    heads, born, died, food = num[:, :, HEADS], num[:, :, BORN], num[:, :, DIED], num[:, :, E0:E0 + 4].sum(2)
    arr = X[:, :, look, 8].sum(2) - X[:, :, look, 7].sum(2) - born + died
    tot = heads.sum(0)
    for v in (food, num[:, :, E0 + 1], born, died, arr):
        G = np.array([[v[grp != g].sum(0), heads[grp != g].sum(0)] for g in range(40)]); r = G[:, 0] / np.maximum(G[:, 1], 1)
        full = v.sum(0) / np.maximum(tot, 1); q = r[:, 0] / np.where(r[:, 1] == 0, np.nan, r[:, 1]); f = full[0] / np.where(full[1] == 0, np.nan, full[1])
        out.append((full, f, np.sqrt(39 / 40 * ((q - q.mean(0)) ** 2).sum(0))))
    return tot, out


def main():
    folder, name = sys.argv[1:3]; z = np.load(os.path.join(folder, name + "-meals.npz")); bk = json.loads(str(z["books"])); sun = bk["sun_in"] / 100
    pl, F, D, fd = z["place"], z["F"], z["D"], z["day"]; e = pl[E0:E0 + 4]; say = print
    say(f"==== {name}: the day from step {int(z['t0']) + 2150}; everything in % of that day's sunlight unless said otherwise")
    say("\n1a. Where channel 1 (waste) comes from, and the rest creatures write")
    wr = z["written"]
    for c in range(4): say(f"  {CH[c]:8s} written by creatures {wr[c].sum() / sun:6.2f}, of which carried to the lowlands {wr[c, 1] / sun:6.2f}")
    say(f"  dead trees drop {bk['dumped'] / sun:.2f} into waste 1 | dead creatures leave {bk['detritus'] / sun:.2f} | fruit {bk['drip'] / sun:.2f} | all food eaten {bk['absorbed'] / sun:.1f}")
    say("\n1b. Who eats what (all places, day and night)     " + " ".join(f"{c:>8s}" for c in CH) + "      all | share of creatures")
    h = pl[HEADS].sum((1, 2)); tab = e.sum((2, 3)) / sun
    for i, k in enumerate(KINDS): say(f"  {k:28s}{'':20s}" + " ".join(f"{x:8.2f}" for x in tab[:, i]) + f" {tab[:, i].sum():8.2f} | {100 * h[i] / h.sum():5.1f} %")
    say("\n1c. Waste 1 eaten, by place and side       " + " ".join(f"{k[:12]:>12s}" for k in FIVE) + "   together | waste share of all food eaten there")
    w1, al = five(e[1], 0), e.sum(0)
    for j, pn in enumerate(PL):
        for d in (0, 1): say(f"  {pn:15s}{('day', 'night')[d]:6s}{'':20s}" + " ".join(f"{x:12.2f}" for x in w1[:, d, j] / sun) + f" {w1[:, d, j].sum() / sun:10.2f} | {100 * e[1, :, d, j].sum() / max(al[:, d, j].sum(), 1):.0f} %")
    say("\n1d. Energy eaten per creature and step, against the mean of all = 1")
    ph, hh = five(al, 0), five(pl[HEADS], 0); mean = ph.sum() / hh.sum()
    for j, pn in enumerate(PL):
        for d in (0, 1): say(f"  {pn:15s}{('day', 'night')[d]:6s}{'':20s}" + " ".join(f"{x:12.2f}" for x in ph[:, d, j] / np.maximum(hh[:, d, j], 1) / mean) + f" {ph[:, d, j].sum() / max(hh[:, d, j].sum(), 1) / mean:10.2f} | {100 * hh[:, d, j].sum() / hh.sum():.0f} % of creatures")
    s, ea = z["spots"], z["eaten"]; drop, far = s[:, 2].astype(float), s[:, 3]
    say(f"\n2. Lowlands: {len(s)} trees died on land. Distance = squares from the nearest lowland. Who ate the waste 1 on those squares in the next half day, % of what was eaten there")
    say(f"  {'distance':10s}{'trees':>7s}{'drop, %':>9s} | {'eaten/drop':>10s} {'creatures dropped/drop':>23s} | {'waste eaters lately in a lowland':>33s} {'other waste eaters':>19s} " + " ".join(f"{k[:12]:>12s}" for k in FIVE[1:]))
    for a, b in ((0, 3), (4, 7), (8, 15), (16, 999), (0, 999)):
        m = (far >= a) & (far <= b)
        if not m.any(): continue
        x = ea[m].sum(0); y = five(x[:W], 0); t = x[:W].sum()
        say(f"  {(str(a) + '-' + str(b)) if b < 999 else str(a) + '+':10s}{m.sum():7d}{100 * drop[m].sum() / drop.sum():9.1f} | {t / drop[m].sum():10.2f} {x[W + 1] / drop[m].sum():23.2f} | {100 * x[W] / t:33.2f} {100 * (y[0] - x[W]) / t:19.2f} " + " ".join(f"{v:12.1f}" for v in 100 * y[1:] / t))
    say(f"\n3. Falling trees: {len(F)} falls against as many standing trees ({int(z['lost'])} falls had no match). Squares within 2 steps. Ratio near falls / near standing trees, +- standard error")
    for lab, sel in (("all", np.ones(len(F), bool)), ("day", fd), ("night", ~fd)):
        for when, look in (("43 steps before", slice(0, 1)), ("430 steps after", slice(1, None))):
            for names, G in ((FIVE, five(F, 4)), (KINDS[5:], F[..., 5:])):
                if names is not FIVE and lab != "all": continue
                tot, r = fall_table(G, sel, look)
                for i, k in enumerate(names):
                    if tot[:, i].min() < 1: say(f"  {lab:6s}{when:17s}{k:26s} too few"); continue
                    s_ = " ".join(f"{t} {v[1][i]:5.2f} +-{v[2][i]:4.2f}" for t, v in zip(("eaten", "waste 1 eaten", "births", "deaths"), r))
                    say(f"  {lab:6s}{when:17s}{k:26s}{s_} | arrivals per 100 creatures and 43 steps {4300 * r[4][0][0, i]:6.2f} / {4300 * r[4][0][1, i]:6.2f} | creature-steps {tot[0, i]:.0f}"
                        + ("  GAINS" if when.endswith("after") and all(v[1][i] - 1 > 2 * v[2][i] for v in (r[0], r[2])) else ""))
    G = five(F, 4)[:, :, 1:, E0 + 1].sum((0, 2)); x = G[0] - G[1]; dr = drop.sum()
    say("  Extra waste 1 eaten near falls in 430 steps, % by way of life: " + ", ".join(f"{k} {v:.1f}" for k, v in zip(FIVE, 100 * x / x.sum())))
    k0 = z["kinds0"]; say(f"\n4. Labels at the start: of the own-waste creatures {100 * k0[5] / k0[[3, 5, 6]].sum():.1f} % are nearly grass eaters and {100 * k0[6] / k0[[3, 5, 6]].sum():.1f} % nearly plains eaters. All kinds, %: " + ", ".join(f"{k} {v:.1f}" for k, v in zip(KINDS, 100 * k0 / k0.sum())))
    say("   Mean diet, %  " + " ".join(f"{c:>8s}" for c in CH))
    for j, what in enumerate(("present", "born", "died")):
        for side, w in enumerate(("near falls", "near standing trees")):
            v = D[:, side, 1:, j].sum((0, 1)); say(f"   {what:8s}{w:20s}" + " ".join(f"{u:7.2f}" for u in 100 * v / v.sum()))


if __name__ == "__main__":
    main()
