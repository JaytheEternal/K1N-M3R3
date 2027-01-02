# forest_alone.py -- trees that inherit traits, no creatures: the rules (spec-FOREST-ALONE.md, parts A and B) and ONE run.
# Processor only: Python and numpy. Changes nothing in gpu/, only imports from it. Own choices: NOTES.md beside this file.
# Start or continue a run (the same line does both: it goes on from the last save if there is one):
#   python -B forest_alone.py --out FOLDER --seed 1 --run 0 --days 1000 --k K --e0 E0 --q0 Q0
# Starting traits:  --start mixed          H and Z even between 0 and 6; F, C, W even between 0 and 1
#                   --start all:0.5        every H = 0.5, the other traits as in mixed
#                   --start two:RARE:COMMON  a random 5 % have H = RARE, the rest H = COMMON; F = W = 0, C = 0.5, Z = 0
#                                          (two:2:2 is a neutral run: the marked 5 % differ in nothing)
# --rare-day 100 (only with two:) the common type is alone until then; then a random 5 % of trees and free squares turn rare
# Switches: --shade off, --soil-rule fixed, --mutation off, --mutation-off-day 800, --luck on
# In FOLDER: forest400-seed<seed>.npz (made once, reused) and <name>/ with settings.json, days.jsonl (a line every 10 days), save.npz
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"                       # a run uses one core; must stand before numpy is imported
import argparse
import json
import sys
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
# set-up lines as in shade-and-speed.py (beside this file): a stand-in for wgpu, and the paths
sys.modules.setdefault("wgpu", types.ModuleType("wgpu"))
sys.path[:0] = [os.path.join(REPO, "gpu"), os.path.join(REPO, "PROJECTS", "trees")]
sys.dont_write_bytecode = True
import numpy as np
import forest_ref as fr
import globe_cpu as gc
import globe_geom as gg
import tall_trees as tt

N, S = 64, 6 * 64 * 64
TICKS_DAY, EVERY = 100, 5                      # ticks in a day; light and energy every 5th tick
DT = EVERY / TICKS_DAY                         # 0.05 day
LIVING, NIGHT = 0.8, 0.75                      # living costs LIVING*k*h^2 a day; the reserve is NIGHT days of it
GROW, DIE, P_DIE, USE = 0.8, 0.3, 0.02, 0.0025
SPREAD, SPROUT = 0.08, 1e-6
TRAITS = ("H", "F", "C", "W", "Z")
TOP = np.array([6.0, 1.0, 1.0, 1.0, 6.0])      # each trait runs from 0 to its TOP
NOISE = np.array([0.05, 0.05 / 6, 0.05 / 6, 0.05 / 6, 0.05])
WRITE_DAYS = 10
BANDS = ("below20", "20to45", "above45")
H_EDGES = np.linspace(0, 6, 25)
FLOWS = ("income", "burned", "wood", "seeds", "fruit", "heap", "heap_wood", "light", "light_trees", "light_open", "light_under",
         "births", "sprouts", "deaths_soil", "deaths_debt", "age_soil", "age_debt")


# ------------------------------------------------------------------ the globe, light and shade

def blockers_all(tab, nq, cover, h16, sv):
    """The body is copied unchanged from PROJECTS/forests/shade-and-speed.py (a script: importing it would start its loops).
    Like tall_trees.blockers, but trees look too, from their own tops."""
    q,s=nq.astype(np.int64),np.array(sv,np.int64); by=np.full(len(q),tt.NONE,np.uint32); i=np.flatnonzero(q@s>0)
    lim=tt.limit(tab,h16); top=int(lim.max()); base=(q*q).sum(1)-lim       # a ray that starts h higher
    for j in range(1,2*tt.REACH+1):
        v=q[i]+((s*(j*tab.stride))>>15); rise=(v*v).sum(1)-base[i]; k=rise<top; i,v,rise=i[k],v[k],rise[k]
        if i.size==0: break
        sq=tab.square(v); hit=(rise<lim[sq])&(sq!=i); by[i[hit]]=sq[hit]; i=i[~hit]
    return by


class Globe:
    """What never changes: the squares, their neighbours, and the sun and light of the 20 updates of a day."""
    def __init__(self):
        p = gc.GlobeParams(N=N, F=4, n0=1000, capacity=450000, seed=1, sun_total=6000.0 * (N / 128) ** 2)   # the seed isn't used here
        g = gg.build_geom(N, d16=p.d16)
        K = gc.sun_K(p, g)
        self.nq = g["nq"]
        self.nbr = g["nbr"].astype(np.int64).reshape(S, 4)
        self.l16 = fr.light16(g["centre"])
        self.daylight = self.l16 / 65536
        self.tab = tt.Tables(N)
        self.sun = [gc.sun_vector(p, t * 43 + 22) for t in range(0, TICKS_DAY, EVERY)]
        self.light = [gc.sun_light(p, g, K, sv).astype(float) for sv in self.sun]
        self.to_u = [DT / (0.5 * L.mean()) for L in self.light]           # light -> u, in one update
        c = np.asarray(g["centre"], float)
        lat = np.abs(np.degrees(np.arcsin(np.clip(c[:, 2] / np.linalg.norm(c, axis=1), -1, 1))))
        self.band = np.digitize(lat, (20, 45))

    def blockers(self, h, part):
        """part: which of the 20 updates of the day; h: heights now, 0 on free ground"""
        h16 = np.round(h * 65536).astype(np.uint32)
        if not h16.any():
            return np.full(S, tt.NONE, np.uint32)
        return blockers_all(self.tab, self.nq, None, h16, self.sun[part])


def share_light(L, by, tree, through=0.5):
    """-> (light banked per square, light left on open ground, light that reaches the ground under trees; the last two are sums)"""
    blocked = by != tt.NONE
    b = np.flatnonzero(blocked)
    bank = np.where(tree, np.where(blocked, 0.5 * through * L, 0.5 * L), 0.0)
    bank += np.bincount(by[b].astype(np.int64), 0.5 * L[b], minlength=len(L))      # also from open ground, and to a blocked blocker
    free_tree, blocked_tree = L[tree & ~blocked].sum(), L[tree & blocked].sum()
    open_ = L[~tree & ~blocked].sum() + 0.5 * L[~tree & blocked].sum()
    return bank, open_, 0.5 * free_tree + (0.5 - 0.5 * through) * blocked_tree


# ------------------------------------------------------------------ the forest every run starts from

def save_npz(path, **arrays):
    """Writes beside the target and then swaps, so a stopped run never leaves half a file."""
    tmp = f"{path}.{os.getpid()}.part"
    with open(tmp, "wb") as f:
        np.savez(f, **arrays)
    os.replace(tmp, path)


def forest400(out, seed, globe):
    """400 days of today's rule, kept in the --out folder -> (cover, soil) as whole numbers, kq32, seconds (0 if it was there)"""
    path = os.path.join(out, f"forest400-seed{seed}.npz")
    _, _, kq = fr.init_state(seed, S)
    if os.path.isfile(path):
        with np.load(path) as z:
            return z["cover"], z["soil"], kq, 0.0
    a = time.time()
    c, so, _ = fr.init_state(seed, S)
    for t in range(400 * TICKS_DAY):
        c, so = fr.tick(c, so, globe.l16, kq, globe.nbr, seed, t)
    save_npz(path, cover=c, soil=so)
    return c, so, kq, time.time() - a


# ------------------------------------------------------------------ the settings of a run

def settings(seed, run, k, E0, Q0, shade=True, soil_rule="half", mutation=True, mutation_off_day=None, luck=False,
             start="mixed", all_q0=False, rare_day=None):
    """all_q0 is for test 1 only: every tree counts as q = Q0."""
    d = dict(locals())
    if rare_day is None:
        del d["rare_day"]                                                 # older runs go on with the settings they began with
    elif not start.startswith("two:") or rare_day % WRITE_DAYS or rare_day <= 0:
        raise ValueError(f"rare_day goes with a start of two types and is a multiple of {WRITE_DAYS}")
    if not (k >= 0 and E0 > 0 and Q0 > 0):
        raise ValueError("k must be 0 or more, E0 and Q0 above 0")
    if soil_rule not in ("half", "fixed"):
        raise ValueError("soil_rule is half or fixed")
    parse_start(start)
    return d


def parse_start(text):
    kind, *v = text.split(":")
    try:
        v = [float(x) for x in v]
    except ValueError:
        v = [-1.0]
    if {"mixed": 0, "all": 1, "two": 2}.get(kind) != len(v) or not all(0 <= x <= 6 for x in v):
        raise ValueError("start is mixed, all:H or two:RARE:COMMON, with heights from 0 to 6")
    return kind, v


# ------------------------------------------------------------------ the world

class World:
    KEEP = ("tree", "soil", "h", "s", "f", "q", "a", "age", "w", "grow", "traits", "founder", "rare")

    def __init__(self, cfg, globe, cover, soil16, kq32):
        """cover, soil16: the whole-number forest of day 400; turned into floats here, once."""
        self.cfg, self.globe, self.t = cfg, globe, 0
        self.refill = kq32.astype(float) / 2 ** 32
        self.rng = np.random.default_rng([cfg["seed"], cfg["run"]])
        self.tree = cover == fr.COVER
        self.soil = soil16.astype(float) / 65536
        # every starting draw is made in every run, whatever the switches say
        even, pick, mark = self.rng.random((S, 5)), self.rng.random(S), self.rng.random(S)
        self.traits = even * TOP                                          # of the tree, or remembered by free ground
        self.rare = np.zeros(S, bool)
        kind, v = parse_start(cfg["start"])
        if kind == "all":
            self.traits[:, 0] = v[0]
        elif kind == "two":
            if cfg.get("rare_day") is None:
                self.rare = self.marked(mark)
            self.traits[:] = (0, 0, 0.5, 0, 0)
            self.traits[:, 0] = np.where(self.rare, v[0], v[1])
        self.founder = np.arange(S)
        self.grow = self.traits[:, 0].copy()                              # the height it grows to: its own H, unless `luck`
        i = np.flatnonzero(self.tree)
        if cfg["luck"] and len(i) > 1:
            j = np.minimum((pick[i] * (len(i) - 1)).astype(np.int64), len(i) - 2)
            self.grow[i] = self.traits[i[j + (j >= np.arange(len(i)))], 0]   # another tree, never itself
        k = cfg["k"]
        self.h = np.where(self.tree, self.grow, 0.0)
        self.w = k * self.h ** 2
        self.s = NIGHT * LIVING * self.w
        self.f = np.zeros(S)
        self.q = np.where(self.tree, cfg["Q0"], 0.0)
        self.a = np.where(self.tree, cfg["E0"], 0.0)
        self.age = np.zeros(S, np.int64)                                  # in ticks
        self.sum = dict.fromkeys(FLOWS, 0.0)                              # since day 0
        self.sum["start_stores"], self.sum["start_wood"] = float(self.s.sum()), float(self.w.sum())
        self.worst_light = 0.0                                            # largest error of the light book in any update
        self.new_period()

    def marked(self, mark):
        """an exact 5 % of the trees and of the free squares, by the lowest throws"""
        on = np.zeros(S, bool)
        for part in (np.flatnonzero(self.tree), np.flatnonzero(~self.tree)):
            n = int(round(0.05 * len(part)))
            on[part[np.argsort(mark[part], kind="stable")[:n]]] = True
        return on

    def add_rare(self):
        """The marked 5 % turn into the rare type. One that is taller now is cut to its new height (the wood goes to the heap);
        one that is lower has to grow and pay for it. Stores, seeds, age and ground stay."""
        self.rare = self.marked(self.rng.random(S))
        H = parse_start(self.cfg["start"])[1][0]
        self.traits[self.rare, 0] = self.grow[self.rare] = H
        i = np.flatnonzero(self.rare & self.tree & (self.h > H))
        wood = self.cfg["k"] * H ** 2
        cut = float((self.w[i] - wood).sum())
        self.h[i], self.w[i] = H, wood
        self.sum["heap"] += cut
        self.sum["heap_wood"] += cut

    def new_period(self):
        """what the next 10-day line counts from"""
        self.since = dict(self.sum)
        self.by_h = np.zeros((4, 6))                                      # births and tree counts per 1 of H: own H, grown height
        self.looks = 0

    # ---- energy, every 5th tick

    def light_now(self):
        part = self.t % TICKS_DAY // EVERY
        L = self.globe.light[part]
        by = self.globe.blockers(self.h, part) if self.cfg["shade"] else np.full(S, tt.NONE, np.uint32)
        return L, by, self.globe.to_u[part]

    def energy(self, L, by, to_u):
        """Part B, 'each energy update' -> the squares whose tree ends in debt (not yet taken away)"""
        k, sm = self.cfg["k"], self.sum
        bank, open_, under = share_light(L, by, self.tree)
        banked, all_ = bank.sum(), L.sum()
        for name, x in (("light", all_), ("light_trees", banked), ("light_open", open_), ("light_under", under)):
            sm[name] += float(x)
        self.worst_light = max(self.worst_light, abs(banked + open_ + under - all_) / all_)
        i = np.flatnonzero(self.tree)
        h, s, f, q, a, w, goal = (x[i] for x in (self.h, self.s, self.f, self.q, self.a, self.w, self.grow))
        F, W = self.traits[i, 1], self.traits[i, 3]
        e = bank[i] * to_u                                                # 1 income
        s = s + e
        a = a + (e / DT - a) * DT
        cost = LIVING * k * h ** 2 * DT                                   # 2 living
        debt = s < cost
        burn = np.where(debt, s, cost)
        s = np.where(debt, 0.0, s - burn)
        live = ~debt
        R = NIGHT * LIVING * k * h ** 2                                   # 3 reserve
        g = live & (h < goal) & (s > R)                                   # 4 growing
        room = k * goal ** 2 - w
        full = g & (s - R >= room)
        put = np.where(g, np.where(full, room, s - R), 0.0)
        s = s - put
        w = np.where(full, k * goal ** 2, w + put)
        h = np.where(full, goal, np.where(g, np.minimum(np.sqrt(w / k) if k > 0 else h, goal), h))
        R = NIGHT * LIVING * k * h ** 2                                   # the reserve of the height it has now
        x = np.where(live & (h == goal) & (s > R), s - R, 0.0)            # 5 spare
        s = s - x
        to_pot = F * x
        seeds = x - to_pot
        f = f + to_pot
        q = q + seeds
        drop = live & (f >= 2 * W)                                        # 6 fruit
        fruit = np.where(drop, f, 0.0)
        f = f - fruit
        q = q * 0.5 ** DT                                                 # 7
        for name, y in (("income", e), ("burned", burn), ("wood", put), ("seeds", seeds), ("fruit", fruit)):
            sm[name] += float(y.sum())
        self.h[i], self.s[i], self.f[i], self.q[i], self.a[i], self.w[i] = h, s, f, q, a, w
        return i[debt]

    def kill(self, i, cause):
        self.sum["deaths_" + cause] += len(i)
        self.sum["age_" + cause] += float(self.age[i].sum()) / TICKS_DAY
        self.sum["heap"] += float((self.w[i] + self.s[i] + self.f[i]).sum())
        self.sum["heap_wood"] += float(self.w[i].sum())
        self.tree[i] = False                                              # traits, founder and rare stay: the ground remembers
        for x in (self.h, self.s, self.f, self.q, self.w, self.a, self.age):
            x[i] = 0

    # ---- one tick

    def tick(self):
        """Who dies and who is born is settled first, all from the state before the tick. -> (born, parents; -1 = rare sprout)"""
        cfg, rng, E0, Q0 = self.cfg, self.rng, self.cfg["E0"], self.cfg["Q0"]
        if self.t == cfg.get("rare_day", -1) * TICKS_DAY:
            self.add_rare()
        tree0, soil0 = self.tree.copy(), self.soil
        u = rng.random(S)                                                 # one throw per square, as in forest_ref
        dying = np.flatnonzero(tree0 & (soil0 < DIE) & (u < P_DIE))
        i = np.flatnonzero(~tree0 & (soil0 >= GROW))
        nb = self.globe.nbr[i]
        qn = tree0[nb] * Q0 if cfg["all_q0"] else self.q[nb]              # q is 0 on free ground
        m = np.minimum(np.minimum(qn / Q0, 4).sum(1), 4)
        p_seed = SPREAD * soil0[i] * self.globe.daylight[i] * (m / 4) ** 2
        hit = u[i] < p_seed + SPROUT * soil0[i] ** 4
        born, qn, from_seed = i[hit], qn[hit], u[i[hit]] < p_seed[hit]
        n = len(born)
        throw, noise, pick = rng.random(n), rng.standard_normal((n, 5)), rng.random(n)   # drawn whatever the switches say
        reach = np.cumsum(qn, 1)
        which = np.minimum((throw[:, None] * reach[:, 3:] >= reach).sum(1), 3)
        parent = np.where(from_seed, self.globe.nbr[born, which], -1)
        source = np.where(from_seed, parent, born)                        # a rare sprout: its own square's memory
        new = self.traits[source]
        off = cfg["mutation_off_day"]
        if cfg["mutation"] and (off is None or self.t < off * TICKS_DAY):
            new = new + np.where(from_seed[:, None], noise * NOISE, 0.0)
            new = np.abs(new)                                             # mirrored at 0
            new = np.where(new > TOP, 2 * TOP - new, new)                 # mirrored at the top
        goal = new[:, 0].copy()
        if cfg["luck"]:
            alive = np.flatnonzero(tree0)
            if len(alive):
                goal = self.traits[alive[np.minimum((pick * len(alive)).astype(np.int64), len(alive) - 1)], 0]
        founder, rare = self.founder[source], self.rare[source]
        ph = np.stack([self.traits[source, 0], self.grow[source]])[:, from_seed]

        use = 1.0 if cfg["soil_rule"] == "fixed" else 0.5 + 0.5 * self.a / E0
        self.soil = np.where(tree0, soil0 - soil0 * USE * use, soil0 + self.refill * (1 - soil0))

        if self.t % EVERY == 0:
            self.looks += 1
            self.by_h[1] += steps_of_1(self.traits[tree0, 0])
            self.by_h[3] += steps_of_1(self.grow[tree0])
            self.kill(self.energy(*self.light_now()), "debt")
        self.age[self.tree] += 1
        self.kill(dying[self.tree[dying]], "soil")

        self.tree[born] = True                                            # h, s, f, q, w, age are 0 there already
        self.a[born] = E0
        self.traits[born], self.grow[born], self.founder[born], self.rare[born] = new, goal, founder, rare
        self.by_h[0] += steps_of_1(ph[0])
        self.by_h[2] += steps_of_1(ph[1])
        self.sum["births"] += n
        self.sum["sprouts"] += int((~from_seed).sum())
        self.t += 1
        return born, parent

    # ---- the books and the 10-day line

    def energy_book(self):
        """error of: starting stores + income = burned + wood + seeds + fruit + stores and pots now + stores and pots gone to the heap"""
        m = self.sum
        have = m["start_stores"] + m["income"]
        gone = m["burned"] + m["wood"] + m["seeds"] + m["fruit"] + float(self.s.sum() + self.f.sum()) + m["heap"] - m["heap_wood"]
        return abs(have - gone) / have if have else abs(gone)

    def wood_book(self):
        """error of: starting wood + wood made = wood standing + wood gone to the heap"""
        m = self.sum
        have = m["start_wood"] + m["wood"]
        return abs(have - float(self.w.sum()) - m["heap_wood"]) / have if have else 0.0

    def line(self):
        """everything the page wants every 10 days; flows are since the line before"""
        g, tr = self.globe, self.tree
        d = {n: self.sum[n] - self.since[n] for n in FLOWS}
        rest = ~tr & (self.soil < GROW)
        out = dict(day=self.t / TICKS_DAY)
        for name, on in (("globe", np.ones(S, bool)), *((b, g.band == j) for j, b in enumerate(BANDS))):
            t = tr & on
            z = dict(squares=int(on.sum()), trees=int(t.sum()), cover=float(t.sum() / on.sum()),
                     resting=float((rest & on).sum() / on.sum()), rested=float((~tr & ~rest & on).sum() / on.sum()),
                     H=spread_of(self.traits[t, 0]), Z=spread_of(self.traits[t, 4]))
            if parse_start(self.cfg["start"])[0] == "two":
                z["rare"] = mean(self.rare[t])
            out[name] = z
        H = self.traits[tr, 0]
        out.update(H_below_0_25=mean(H < 0.25), H_above_5_75=mean(H > 5.75), height=spread_of(self.h[tr]),
                   F=mean(self.traits[tr, 1]), C=mean(self.traits[tr, 2]), W=mean(self.traits[tr, 3]),
                   births=int(d["births"]), sprouts=int(d["sprouts"]))
        trees_h = self.by_h[1::2] / max(self.looks, 1)
        for name, j in (("births_per_tree_by_H", 0), ("births_per_tree_by_grown_height", 1)):
            out[name] = [float(b / n) if n else None for b, n in zip(self.by_h[2 * j], trees_h[j])]
        for c in ("soil", "debt"):
            n = d["deaths_" + c]
            out["deaths_" + c] = int(n)
            out["age_at_death_" + c] = d["age_" + c] / n if n else None
        out["open_light"] = d["light_open"] / d["light"] if d["light"] else None
        out["energy"] = {n: d[n] for n in ("income", "burned", "wood", "seeds", "fruit", "heap")}
        out["energy"]["stores_and_pots_now"] = float(self.s.sum() + self.f.sum())
        out["founders_trees"] = len(np.unique(self.founder[tr]))
        out["founders_all_squares"] = len(np.unique(self.founder))
        out["books"] = dict(energy=self.energy_book(), wood=self.wood_book(), light_worst=self.worst_light)
        return out

    # ---- saving

    def save(self, path):
        more = dict(t=self.t, sum=self.sum, worst_light=self.worst_light, dice=self.rng.bit_generator.state)
        save_npz(path, more=np.array(json.dumps(more)), **{n: getattr(self, n) for n in self.KEEP})

    def load(self, path):
        """Saves are only made right after a 10-day line, so the period starts anew."""
        with np.load(path) as z:
            for n in self.KEEP:
                setattr(self, n, z[n])
            more = json.loads(str(z["more"]))
        self.t, self.sum, self.worst_light = more["t"], more["sum"], more["worst_light"]
        self.rng.bit_generator.state = more["dice"]
        self.new_period()


def mean(x):
    return float(np.mean(x)) if len(x) else None


def steps_of_1(H):
    return np.bincount(np.minimum(H.astype(np.int64), 5), minlength=6)


def spread_of(x):
    if not len(x):
        return None
    p = np.percentile(x, (10, 50, 90))
    return dict(mean=float(x.mean()), p10=float(p[0]), p50=float(p[1]), p90=float(p[2]),
                bins=np.histogram(x, H_EDGES)[0].tolist())


# ------------------------------------------------------------------ one run, start to end

def run(out, name, cfg, days, globe=None, stop_tick=None, say=print):
    """Starts the run, or goes on from its last save. stop_tick: break off there without saving (for test 7). -> the World"""
    if days % WRITE_DAYS:
        raise ValueError(f"--days must be a multiple of {WRITE_DAYS}")
    globe = globe or Globe()
    folder = os.path.join(out, name)
    os.makedirs(folder, exist_ok=True)
    f_set, f_days, f_save = (os.path.join(folder, x) for x in ("settings.json", "days.jsonl", "save.npz"))
    text = json.dumps(cfg, indent=1, sort_keys=True) + "\n"
    if os.path.isfile(f_set):
        with open(f_set, encoding="utf-8") as f:
            if f.read() != text:
                raise ValueError(f"the run '{name}' is there already with other settings: give another --name")
    else:
        write_text(f_set, text)
    c, so, kq, _ = forest400(out, cfg["seed"], globe)
    w = World(cfg, globe, c, so, kq)
    if os.path.isfile(f_save):
        w.load(f_save)
        with open(f_days, encoding="utf-8") as f:                         # lines after the save, or half a line, are made again
            kept = f.readlines()[:w.t // (WRITE_DAYS * TICKS_DAY) + 1]
        write_text(f_days, "".join(kept))                                 # after closing it: Windows can't replace an open file
        say(f"{name}: goes on from day {w.t // TICKS_DAY}")
    else:
        write_text(f_days, json.dumps(w.line()) + "\n")
    while w.t < days * TICKS_DAY:
        if w.t == stop_tick:
            return w
        w.tick()
        if w.t % (WRITE_DAYS * TICKS_DAY) == 0:
            d = w.line()
            with open(f_days, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(d) + "\n")
            w.save(f_save)
            w.new_period()
            m = d["globe"]["H"]
            say(f"{name}: day {w.t // TICKS_DAY}, cover {d['globe']['cover']:.3f}, mean H " + (f"{m['mean']:.2f}" if m else "-"))
    return w


def write_text(path, text):
    tmp = f"{path}.{os.getpid()}.part"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def out_folder(text):
    """The --out folder, checked and made. Stops with a plain sentence if there is none or it is in a wrong place."""
    if not text:
        sys.exit("Say where the output may go with --out FOLDER: a folder outside the repo, and on Windows not on the system drive.")
    path = os.path.realpath(text)
    norm = os.path.normcase(path)
    repo = os.path.normcase(os.path.realpath(REPO))
    if norm == repo or norm.startswith(repo + os.sep):
        sys.exit("The --out folder must lie outside the repo.")
    if os.name == "nt" and os.path.splitdrive(norm)[0] == os.path.normcase(os.environ.get("SystemDrive", "C:")):
        sys.exit("The --out folder must not be on the system drive.")
    os.makedirs(path, exist_ok=True)
    return path


def low_priority():
    try:
        if os.name == "nt":
            import ctypes
            k32 = ctypes.windll.kernel32
            k32.GetCurrentProcess.restype = ctypes.c_void_p
            k32.SetPriorityClass(ctypes.c_void_p(k32.GetCurrentProcess()), 0x4000)     # below normal
        else:
            os.nice(10)
    except (OSError, AttributeError):
        pass


def main():
    ap = argparse.ArgumentParser(description="One forest without creatures. The same line starts a run and continues it.", allow_abbrev=False)
    ap.add_argument("--out")
    ap.add_argument("--name", help="folder of this run inside --out (default: run<run>-seed<seed>)")
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--run", type=int, required=True, help="run number; the dice are default_rng([seed, run])")
    ap.add_argument("--days", type=int, required=True)
    ap.add_argument("--k", type=float, required=True, help="price of wood")
    ap.add_argument("--e0", type=float, required=True)
    ap.add_argument("--q0", type=float, required=True)
    ap.add_argument("--start", default="mixed")
    ap.add_argument("--shade", choices=("on", "off"), default="on")
    ap.add_argument("--soil-rule", choices=("half", "fixed"), default="half")
    ap.add_argument("--mutation", choices=("on", "off"), default="on")
    ap.add_argument("--mutation-off-day", type=int)
    ap.add_argument("--rare-day", type=int)
    ap.add_argument("--luck", choices=("on", "off"), default="off")
    o = ap.parse_args()
    out = out_folder(o.out)
    low_priority()
    a = time.time()
    try:
        cfg = settings(o.seed, o.run, o.k, o.e0, o.q0, o.shade == "on", o.soil_rule, o.mutation == "on", o.mutation_off_day,
                       o.luck == "on", o.start, rare_day=o.rare_day)
        w = run(out, o.name or f"run{o.run}-seed{o.seed}", cfg, o.days)
    except ValueError as e:
        sys.exit(f"Stopped: {e}")
    print(f"done: day {w.t // TICKS_DAY}, {time.time() - a:.0f} s; energy book off by {w.energy_book():.1e}, light book by {w.worst_light:.1e}")


if __name__ == "__main__":
    main()
