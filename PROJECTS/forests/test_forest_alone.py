# test_forest_alone.py -- the seven tests of spec-FOREST-ALONE.md, part F. Each prints OK or FAIL with its numbers; exit code 1 on any FAIL.
# python -B test_forest_alone.py --out FOLDER [--only 1,4] [--k 0.24 --e0 1.0 --q0 0.5]     (the three numbers are stand-ins until step 1 is checked)
import argparse
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forest_alone as fa                      # first: it sets the thread count before numpy
import numpy as np
import forest_ref as fr
import tall_trees as tt

QUIET = lambda *_: None


class Bench:
    def __init__(self, out, k, E0, Q0):
        self.out, self.num, self.globe = out, dict(k=k, E0=E0, Q0=Q0), fa.Globe()

    def cfg(self, **more):
        return fa.settings(**{"seed": 1, "run": 0, **self.num, **more})

    def world(self, **more):
        c = self.cfg(**more)
        return fa.World(c, self.globe, *fa.forest400(self.out, c["seed"], self.globe)[:3])

    def bare(self, trees, **more):
        """a globe with only these trees, {square: H}, grown, with the stores of a start"""
        cover, soil = np.zeros(fa.S, np.uint32), np.full(fa.S, 65535, np.uint32)
        cover[list(trees)] = fr.COVER
        w = fa.World(self.cfg(**more), self.globe, cover, soil, fr.init_state(1, fa.S)[2])
        w.traits[:, 1] = 0
        for sq, H in trees.items():
            w.traits[sq, 0] = w.grow[sq] = w.h[sq] = H
        w.w = np.where(w.tree, self.num["k"] * w.h ** 2, 0.0)
        w.s = fa.NIGHT * fa.LIVING * w.w
        return w


def test1(b):
    """today's rule comes back"""
    w = b.world(k=0.0, shade=False, soil_rule="fixed", start="all:0", all_q0=True, mutation=False)
    w.traits[:, 1] = 0                                                    # F = 0
    c, so, kq, _ = fa.forest400(b.out, 1, b.globe)
    mine, ref = np.zeros(2), np.zeros(2)                                  # tree-ticks, births over days 100 to 200
    for t in range(200 * fa.TICKS_DAY):
        late = t >= 100 * fa.TICKS_DAY
        born, _ = w.tick()
        p = c
        c, so = fr.tick(c, so, b.globe.l16, kq, b.globe.nbr, 1, 400 * fa.TICKS_DAY + t)
        if late:
            mine += w.tree.sum(), len(born)
            ref += (c == fr.COVER).sum(), ((p == 0) & (c == fr.COVER)).sum()
    n = 100 * fa.TICKS_DAY * fa.S
    cm, cr, lm, lr = mine[0] / n, ref[0] / n, mine[0] / mine[1] / fa.TICKS_DAY, ref[0] / ref[1] / fa.TICKS_DAY
    return (abs(cm - cr) <= 0.02 and abs(lm - lr) <= 0.3 and w.sum["deaths_debt"] == 0,
            f"cover {cm:.4f} against {cr:.4f}, mean life {lm:.3f} against {lr:.3f} days, deaths by debt {w.sum['deaths_debt']:.0f}")


def test2(b):
    """energy book, 20 days"""
    w = b.world()
    cover = w.tree.mean()
    for _ in range(20 * fa.TICKS_DAY):
        w.tick()
    m = w.sum
    e, d = w.energy_book(), w.wood_book()
    used = all(m[n] > 0 for n in ("burned", "wood", "seeds", "fruit", "deaths_soil", "deaths_debt"))
    return (e < 1e-6 and d < 1e-6 and used,
            f"off by {e:.1e} of income and starting stores (wood by itself: {d:.1e}); income {m['income']:.0f}, starting stores "
            f"{m['start_stores']:.0f}, burned {m['burned']:.0f}, wood {m['wood']:.0f}, seeds {m['seeds']:.0f}, fruit {m['fruit']:.0f}, "
            f"deaths soil {m['deaths_soil']:.0f} and debt {m['deaths_debt']:.0f}, births {m['births']:.0f}; "
            f"cover {cover:.3f} at the start, {w.tree.mean():.3f} at the end")


def test3(b):
    """light book, every update of a day, both shade rules"""
    w, worst, chain, ground, n = b.world(), 0.0, 0, 0, 0
    for _ in range(fa.TICKS_DAY):
        if w.t % fa.EVERY == 0:
            L, by, _ = w.light_now()
            hid = by != tt.NONE
            ground += int((hid & ~w.tree).sum())
            chain += int(hid[by[hid].astype(np.int64)].sum())
            for through in (0.5, 0.0):
                bank, open_, under = fa.share_light(L, by, w.tree, through)
                worst = max(worst, abs(bank.sum() + open_ + under - L.sum()) / L.sum(), bank[~w.tree].sum() / L.sum())
                n += 1
        w.tick()
    worst = max(worst, w.worst_light)
    return worst < 1e-9 and chain > 0 and ground > 0, (f"{n} sums, worst off by {worst:.1e} of all light; in them {ground} blocked open "
                                                       f"squares and {chain} squares whose blocker is blocked itself")


def test4(b):
    """two squares by hand"""
    low = int(np.argmin(np.abs(b.globe.nq.astype(np.int64) - np.array([32768, 0, 0]) * (np.abs(b.globe.nq).max() / 32768)).sum(1)))
    for tall in b.globe.nbr[low]:
        w = b.bare({low: 1.0, int(tall): 5.0})
        for w.t in range(0, fa.TICKS_DAY, fa.EVERY):
            L, by, to_u = w.light_now()
            if by[low] == tall and by[tall] == tt.NONE and L[low] > 0:
                only = np.zeros(fa.S)                                     # only these two squares are lit
                only[[low, tall]] = L[[low, tall]]
                w.s[:] = 0                                                # empty stores and no costs: what lies in store and pot
                w.cfg["k"] = 0.0                                          # afterwards is the income; all spare goes into a pot
                w.traits[:, 1], w.traits[:, 3] = 1, 1                     # that holds 2 u
                w.energy(only, by, to_u)
                got = (w.s + w.f)[[low, tall]] / to_u
                want = np.array([0.25 * L[low], 0.5 * L[tall] + 0.5 * L[low]])
                err = float(np.max(np.abs(got / want - 1)))
                return err < 1e-9, (f"light low {L[low]:.0f}, tall {L[tall]:.0f}; income low {got[0]:.1f} (by hand {want[0]:.1f}), "
                                    f"tall {got[1]:.1f} (by hand {want[1]:.1f})")
    return False, "no update of the day in which the tall tree shades the low one"


def test5(b):
    """a night, and deep shade"""
    sq = int(np.argmax(b.globe.daylight))                                 # at the equator
    end = {}
    for H, shaded in ((2.0, False), (6.0, True)):
        w = b.bare({sq: H})
        by = np.full(fa.S, tt.NONE, np.uint32)
        if shaded:
            by[sq] = b.globe.nbr[sq, 0]                                   # always behind another tree
        least, died = np.inf, None
        for w.t in range(0, 5 * fa.TICKS_DAY, fa.EVERY):
            _, _, to_u = w.light_now()
            dead = w.energy(b.globe.light[w.t % fa.TICKS_DAY // fa.EVERY], by, to_u)
            if len(dead):
                died = w.t / fa.TICKS_DAY
                break
            least = min(least, float(w.s[sq]))
        end[H] = died, least
    (d2, s2), (d6, _) = end[2.0], end[6.0]
    return d2 is None and d6 is not None, (
        "H = 2 in full light: " + (f"alive after 5 days, store never below {s2:.3f} u" if d2 is None else f"in debt on day {d2}")
        + "; H = 6 in deep shade: " + (f"in debt on day {d6}" if d6 is not None else "alive after 5 days"))


def test6(b):
    """luck: own H from the parent, grown height not"""
    w = b.world(luck=True)
    i = np.flatnonzero(w.tree)
    r_start = float(np.corrcoef(w.traits[i, 0], w.grow[i])[0, 1])
    own, grown, par, real = [], [], [], True
    for _ in range(5 * fa.TICKS_DAY):
        H0, alive = w.traits[:, 0].copy(), w.tree.copy()
        born, parent = w.tick()
        ok = parent >= 0
        own.append(w.traits[born[ok], 0]); grown.append(w.grow[born[ok]]); par.append(H0[parent[ok]])
        real &= bool(np.isin(w.grow[born], H0[alive]).all())
    own, grown, par = map(np.concatenate, (own, grown, par))
    far = float(np.abs(own - par).max())
    r_own, r_grown = float(np.corrcoef(own, par)[0, 1]), float(np.corrcoef(grown, par)[0, 1])
    bar = 4 / np.sqrt(len(par))                                           # four standard errors of no link at all
    return (far < 0.3 and r_own > 0.99 and abs(r_grown) < bar and abs(r_start) < 4 / np.sqrt(len(i)) and real,
            f"{len(par)} births: child's own H at most {far:.3f} from its parent's (r {r_own:.4f}); grown height against parent's H "
            f"r {r_grown:+.3f} (must be within {bar:.3f}), always the H of a living tree: {real}; at the start r {r_start:+.3f}")


def test7(b):
    """same files: twice, and stopped and continued"""
    base = os.path.join(b.out, "test7-scratch")
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(base)
    name = "forest400-seed1.npz"
    fa.forest400(b.out, 1, b.globe)
    cfg, files = b.cfg(luck=True, mutation_off_day=15), ("settings.json", "days.jsonl", "save.npz")
    got = []
    for run in ("one", "two", "stopped"):
        out = os.path.join(base, run)
        os.makedirs(out)
        shutil.copyfile(os.path.join(b.out, name), os.path.join(out, name))
        if run == "stopped":                                              # broken off at day 13.37, after the save of day 10
            fa.run(out, "r", cfg, 20, b.globe, stop_tick=1337, say=QUIET)
            with open(os.path.join(out, "r", "days.jsonl"), "a", encoding="utf-8") as f:
                f.write('{"day": 20.0, "glo')                             # and half a line, as after a power cut
        fa.run(out, "r", cfg, 20, b.globe, say=QUIET)
        got.append([open(os.path.join(out, "r", f), "rb").read() for f in files])
    twice, cont = got[0] == got[1], got[0] == got[2]
    other = b.cfg(luck=True, mutation_off_day=15, run=1)
    fa.run(os.path.join(base, "one"), "other", other, 10, b.globe, say=QUIET)
    differs = open(os.path.join(base, "one", "other", "days.jsonl"), "rb").read().split(b"\n")[1] != got[0][1].split(b"\n")[1]
    shutil.rmtree(base, ignore_errors=True)
    return twice and cont and differs, (f"20 days, {len(files)} files byte for byte: twice {twice}, stopped and continued {cont}; "
                                        f"another run number gives something else: {differs}")


def test8(b):
    """the rare type comes in later: 5 %, books close, same files after a stop"""
    bad, text = [], []
    for start, H in (("two:3:0.5", 3.0), ("two:0.5:3", 0.5)):
        w = b.world(start=start, mutation=False, rare_day=10)
        while w.t < 10 * fa.TICKS_DAY:
            w.tick()
        early, trees, wood = int(w.rare.sum()), int(w.tree.sum()), float(w.w.sum())
        w.add_rare()
        r = w.rare & w.tree
        share = r.sum() / trees
        ok = early == 0 and abs(share - 0.05) < 0.5 / trees + 1e-9 and (w.traits[w.rare, 0] == H).all() and (w.h <= w.grow).all()
        ok = ok and ((w.w.sum() < wood) == (H < 3)) and w.wood_book() < 1e-9
        w = b.world(start=start, mutation=False, rare_day=10)
        for _ in range(12 * fa.TICKS_DAY):
            w.tick()
        ok = ok and w.energy_book() < 1e-6 and w.wood_book() < 1e-6 and w.rare.any()
        bad.append(not ok)
        text.append(f"{start}: marked before {early}, then {share:.4f} of {trees} trees; books off by {w.energy_book():.0e} and {w.wood_book():.0e}")
    base = os.path.join(b.out, "test8-scratch")
    shutil.rmtree(base, ignore_errors=True)
    got = []
    for run in ("one", "stopped"):
        out = os.path.join(base, run)
        os.makedirs(out)
        shutil.copyfile(os.path.join(b.out, "forest400-seed1.npz"), os.path.join(out, "forest400-seed1.npz"))
        c = b.cfg(start="two:0.5:3", mutation=False, rare_day=10)
        if run == "stopped":                                              # goes on from the save of day 20, after the rare type came in
            fa.run(out, "r", c, 30, b.globe, stop_tick=2337, say=QUIET)
        fa.run(out, "r", c, 30, b.globe, say=QUIET)
        got.append([open(os.path.join(out, "r", f), "rb").read() for f in ("settings.json", "days.jsonl", "save.npz")])
    shutil.rmtree(base, ignore_errors=True)
    return not any(bad) and got[0] == got[1], "; ".join(text) + f"; stopped and continued {got[0] == got[1]}"


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--out")
    ap.add_argument("--only", default="1,2,3,4,5,6,7,8")
    ap.add_argument("--k", type=float, default=0.24)
    ap.add_argument("--e0", type=float, default=1.0)
    ap.add_argument("--q0", type=float, default=0.5)
    o = ap.parse_args()
    tests = (test1, test2, test3, test4, test5, test6, test7, test8)
    only = [int(x) if x.strip().isdigit() else 0 for x in o.only.split(",")]
    if not all(1 <= x <= 8 for x in only):
        sys.exit("--only takes numbers from 1 to 8, such as 1,4")
    b = Bench(fa.out_folder(o.out), o.k, o.e0, o.q0)
    fa.low_priority()
    a = time.time()
    sec = fa.forest400(b.out, 1, b.globe)[3]
    print(f"k = {o.k}, E0 = {o.e0}, Q0 = {o.q0}; forest of day 400, seed 1: " + (f"made in {sec:.0f} s" if sec else "was there already"), flush=True)
    bad = 0
    for n in only:
        a = time.time()
        ok, text = tests[n - 1](b)
        bad += not ok
        print(f"{'OK  ' if ok else 'FAIL'} {n} {tests[n - 1].__doc__}: {text} [{time.time() - a:.0f} s]", flush=True)
    print(f"{len(only) - bad} of {len(only)} OK")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
