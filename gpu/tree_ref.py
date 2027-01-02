# tree_ref.py -- trees that inherit their shape, in whole numbers: the answer key for trees.wgsl (tree_rules = 1).
# The rules are PROJECTS/forests/spec-FOREST-ALONE.md part B; its decimals became the whole numbers below. Three things differ,
# because here the trees stand in a world with creatures and an energy book:
#   * light is taken from the food of each square at every step; only the shadows are made again every tree_every ticks;
#   * dead wood, unspent stores and failed seeds go to a heap on the tree's own square. Half of a heap rots in
#     tree_heap_half days, into the waste of that ground's own kind;
#   * a seed that sprouts takes its energy along (tree_seed_take of its parent's seeds), so no energy is made or lost.
# Energy is in quanta (2^20 = 1 unit of food). One u = half the light an average square gets in a day.
# Processor only, numpy only. All rules are uint64 / int64 maths; decimals only turn the settings into whole numbers, once.
import math

import numpy as np

import clouds
import field_cpu as fc
import forest_ref as fr
import tall_trees as tt

TICK = fr.TICK_STEPS                 # 43 steps, 0.01 day
TICKS_DAY = 100
COVER = fr.COVER
NONE = tt.NONE
U32MAX = 0xFFFFFFFF
ONE30 = 1 << 30                      # soil: 1.0
ONE20 = 1 << 20                      # recent light / e0: 1.0
TOP16 = (6 << 16, 1 << 16, 1 << 16, 1 << 16, 6 << 16)   # H, F, C, W, Z run from 0 to these, /65536
SALT = 0x7EE5A17E                    # the trees' own dice
K_LUCK, K_PARENT, K_NOISE, K_START = 1, 2, 3, 4
SETTLING = 16                        # added to the purpose while the forest settles, so the living world throws other dice

# One row a square, uint32. This list is THE list: saves, rewind and the tests take their tables from here.
ROWS = ("soil",                      # /2^30
        "height",                    # squares * 65536
        "store", "pot", "seeds", "wood", "heap",   # quanta
        "recent",                    # recent light a day / e0, * 2^20
        "age",                       # ticks
        "H", "F", "C", "W", "Z",     # traits * 65536, of the tree or remembered by free ground
        "by")                        # the tree that stands between this square and the sun, or NONE
SOIL, HEIGHT, STORE, POT, SEEDS, WOOD, HEAP, RECENT, AGE, TH, TF, TC, TW, TZ, BY = range(len(ROWS))
ENERGY = (STORE, POT, SEEDS, WOOD, HEAP)   # with the caught light (catch): all the energy the trees hold
TRAITS = (TH, TF, TC, TW, TZ)

NOBODY, DIES, SPROUTS, FROM = 0, 1, 2, 3   # who[sq] after choose(): FROM + d = born from the tree in direction d

u64, i64 = np.uint64, np.int64
W = u64(32)


def unit(p):
    """u in quanta: half the light an average square gets in a day"""
    return round(0.5 * p.sun_total * p.Q * p.day_steps / p.S)


MAP16 = 98304                        # 1.5: a map makes the sun on dry land at most this much stronger (1.33 on today's maps)


def most_caught(p, mult16=MAP16):
    """More light than one tree can catch between two looks, in quanta. On an average world the tallest tree standing alone catches at
    most 1.9 u in 5 ticks (tried on planets of 16 to 128); 2.5 leaves room. It goes up with the ticks between two looks, with a
    narrower beam, and with what a map (mult16) and the clouds do to the sun's strength."""
    strength = max(clouds.STRENGTH16, p.cloud_strength16)              # clouds can be switched on later
    return 2.5 * unit(p) * p.tree_every / 5 * (p.sun_beam + 1) / 2 * max(mult16, MAP16) / 65536 * strength / 65536


def light_fits(p, mult16=MAP16):
    """Says so in a plain sentence when the light a tree catches could be more than its number holds: the rest would be lost."""
    if most_caught(p, mult16) > U32MAX:
        raise ValueError("The sun is so strong that the new trees can't hold the light they catch between two updates. "
                         "Use less sunlight, weaker clouds or a smaller tree_every.")


def settle_ticks(p):
    """Tree ticks the forest grows alone before step 0: tree_settle days, made longer to end on a look at the light."""
    return -(-round(p.tree_settle * TICKS_DAY) // p.tree_every) * p.tree_every


class Numbers:
    """The settings as whole numbers, the same for the card. Says so in a plain sentence when a world can't hold these trees."""
    NAMES = ("S", "every", "k", "e0", "q0", "living32", "reserve16", "through16", "grow30", "die30", "pdie32", "use32",
             "spread32", "sprout32", "keep32", "rot32", "take32", "dt32", "u", "noise_long", "noise_short", "ground_shade", "soil_half")

    def __init__(self, p):
        if p.day_steps != TICKS_DAY * TICK:
            raise ValueError("The new trees need days of %d steps." % (TICKS_DAY * TICK))
        dt = p.tree_every / TICKS_DAY
        u = unit(p)
        self.S, self.every, self.u = p.S, int(p.tree_every), u
        self.k, self.e0, self.q0 = round(p.tree_k * u), round(p.tree_e0 * u), round(p.tree_q0 * u)
        self.living32 = round(p.tree_living * dt * 2 ** 32)
        self.reserve16 = round(p.tree_night * p.tree_living * 65536)
        self.through16 = round(p.tree_through * 65536)
        self.grow30, self.die30 = round(p.tree_soil_grow * ONE30), round(p.tree_soil_die * ONE30)
        self.pdie32 = round(p.tree_p_die * 2 ** 32)
        self.use32 = round(p.tree_soil_use * 2 ** 32)
        self.spread32 = round(p.tree_spread * 2 ** 32)
        self.sprout32 = round(p.tree_sprout * 2 ** 32)
        self.keep32 = round(0.5 ** (dt / p.tree_seed_half) * 2 ** 32)
        self.rot32 = round((1 - 0.5 ** (1 / TICKS_DAY / p.tree_heap_half)) * 2 ** 32)
        self.take32 = round(p.tree_seed_take * 2 ** 32)
        self.dt32 = round(dt * 2 ** 32)
        self.noise_long = round(p.tree_noise * 2 ** 28)
        self.noise_short = round(p.tree_noise / 6 * 2 ** 28)
        self.ground_shade, self.soil_half = int(p.tree_ground_shade), int(p.tree_soil_half)
        if u < 1 or min(self.k, self.e0, self.q0) < 1:
            raise ValueError("There is too little sunlight in this world for the new trees.")
        tallest = 36 * self.k                                          # a tree of height 6: its wood, and its reserve with a day's light on top
        if max(u, self.e0, self.q0, tallest, ((tallest * self.reserve16) >> 16) + 4 * u) > U32MAX:
            raise ValueError("There is so much sunlight on each square that the numbers of a tall tree don't fit. "
                             "Use less sunlight, more squares or a lower tree price.")
        light_fits(p)
        for n in self.NAMES:
            if not 0 <= getattr(self, n) <= U32MAX:
                raise ValueError("The tree setting %s is out of range." % n)

    def words(self):
        return np.array([getattr(self, n) for n in self.NAMES], np.uint32)


# ------------------------------------------------------------------ dice

def key(seed, t, purpose):
    """One key for each world, tree tick and purpose."""
    a = int(fc.pcg(np.array([int(fr.fseed(seed)) ^ SALT]))[0])
    b = int(fc.pcg(np.array([a ^ int(t)]))[0])
    return int(fc.pcg(np.array([b ^ purpose]))[0])


def die(sq, k):
    return fc.pcg(np.asarray(sq).astype(u64) ^ u64(k))


def normal17(sq, k, trait):
    """int64: a bell curve, 2^17 = one standard deviation: the sum of twelve dice of 16 bits, so never beyond 6 of them"""
    g = die(sq, k)
    n = np.zeros(len(g), i64)
    for j in range(6):
        d = fc.pcg(g ^ u64(0x9E3779B9 * (6 * trait + j + 1) & U32MAX)).astype(i64)
        n += (d & 0xFFFF) + (d >> 16)
    return 2 * n - 12 * 65535


def pick(qn, throw):
    """which of the four neighbours is the parent: in proportion to their seeds"""
    reach = np.cumsum(qn, 1)
    x = ((throw >> u64(4)) * reach[:, 3]) >> u64(28)
    return (x[:, None] >= reach[:, :3]).sum(1)


# ------------------------------------------------------------------ the shape of a tree

def wood(n, h16):
    """quanta of wood in a tree this high: k * h * h"""
    h = np.asarray(h16).astype(u64)
    return (u64(n.k) * ((h * h) >> u64(8))) >> u64(24)


def root(x):
    """floor of the square root, uint64 below 2^52"""
    r = np.sqrt(np.asarray(x).astype(float)).astype(u64)
    r = np.where(r * r > x, r - u64(1), r)
    return np.where((r + u64(1)) * (r + u64(1)) <= x, r + u64(1), r)


def height(n, w):
    """the height this much wood makes"""
    return root((w.astype(u64) << W) // u64(n.k))


# ------------------------------------------------------------------ the world

class TreeRef:
    """T (rows, S), catch (S,) and cover (S,): everything that lasts. tick: tree ticks done. field: uint64 (F, S), the world's."""

    def __init__(self, p, geom, light16=None, terr_split=None):
        """terr_split: uint32 (S,), the share of plains food of each square /65536 (a world with a map), else p.sun_split16"""
        self.p, self.n, S = p, Numbers(p), p.S
        self.nq = geom["nq"].astype(i64)
        self.nbr = np.asarray(geom["nbr"]).astype(i64).reshape(S, 4)
        self.l16 = (fr.light16(geom["centre"]) if light16 is None else np.asarray(light16)).astype(u64)
        self.kq = fr.init_state(p.seed, S)[2].astype(u64)
        self.split = np.full(S, p.sun_split16, u64) if terr_split is None else np.asarray(terr_split).astype(u64)
        self.tab = tt.Tables(p.N)
        self.T, self.catch, self.cover, self.tick, self.dice = None, None, None, 0, 0
        self.clear()

    def clear(self):
        """the counts of one step"""
        self.sum = dict.fromkeys(("captured", "moved", "fruit", "rot", "living", "births", "sprouts", "deaths_soil", "deaths_debt"), 0)
        self.overflow = False

    def start(self, cover, soil16):
        self.cover, self.T = first(self.n, self.p.seed, cover, soil16)
        self.catch, self.tick = np.zeros(self.n.S, np.uint32), 0

    def energy(self):
        return {**{ROWS[r]: int(self.T[r].sum(dtype=u64)) for r in ENERGY}, "catch": int(self.catch.sum(dtype=u64))}

    def total(self):
        return sum(self.energy().values())

    # ---- small helpers

    def put(self, row, value):
        self.T[row] = value.astype(np.uint32)

    def waste(self, field, x):
        """into the waste of the ground's own kind: channel 1 under mountain food, channel 3 under plains food"""
        b = (x * self.split) >> u64(16)
        self.add(field, 1, x - b)
        if b.any():
            self.add(field, 3, b)

    def food(self, field, x):
        b = (x * self.split) >> u64(16)
        self.add(field, 0, x - b)
        if b.any():
            self.add(field, 2, b)

    def add(self, field, c, x):
        field[c] += x
        self.overflow |= bool((field[c] > u64(U32MAX)).any())

    def to_heap(self, field, x):
        """A heap that is full turns the rest into waste at once."""
        new = self.T[HEAP].astype(u64) + x
        over = np.where(new > u64(U32MAX), new - u64(U32MAX), u64(0))
        self.put(HEAP, new - over)
        if over.any():
            self.sum["rot"] += int(over.sum())
            self.waste(field, over)

    # ---- every step: trees take their light from the food the sun has just put down

    def give(self, field, light):
        """light: uint64 (S,), what the sun put on each square in this step"""
        T, n, tree = self.T, self.n, self.cover == COVER
        by = T[BY]
        b = np.flatnonzero(by != NONE)
        blocked = np.zeros(n.S, bool)
        blocked[b] = T[HEIGHT][by[b]] > 0                              # a tree that has fallen since casts no shadow
        light = np.minimum(light, u64(U32MAX))
        own = np.where(tree, np.where(blocked, (light * u64(n.through16)) >> u64(17), light >> u64(1)), u64(0))
        away = np.where(blocked & (tree | bool(n.ground_shade)), light >> u64(1), u64(0))
        take = own + away
        c2 = (take * self.split) >> u64(16)
        field[0] -= take - c2
        if c2.any():
            field[2] -= c2
        got = self.catch.astype(u64) + own
        i = np.flatnonzero(away)
        np.add.at(got, by[i].astype(i64), away[i])
        self.overflow |= bool((got > u64(U32MAX)).any())
        self.catch = (got & u64(U32MAX)).astype(np.uint32)
        self.sum["captured"] += int(take.sum())
        self.sum["moved"] += int(away.sum())

    # ---- every 43 steps

    def ticks(self, field, sun_of):
        """One tree tick. sun_of(steps): the sun's direction that many steps from now."""
        self.choose()
        self.ground(field)
        if self.tick % self.n.every == 0:
            if self.tick > 0:                                          # at the very start no light has been caught yet
                self.live(field)
            self.shade(sun_of(self.n.every * TICK // 2))
        self.settle(field)
        self.tick += 1

    def grow(self, light, sun, ticks=None, each=None):
        """The forest settles alone, before step 0, where the living world takes over. One look a tree tick: the light of its 43 steps
        comes at once. light(t), uint64 (S,): what the sun puts down in the 43 steps from step t on; sun(t): its direction. Steps count up
        to 0, so the sun, the seasons and the clouds run on without a jump. Nobody lives on the ground yet: what falls on it, the light
        the trees leave, fruit and rot, is thrown away. -> the energy book of the trees: has = had + captured - living - fruit - rot."""
        n, p = settle_ticks(self.p) if ticks is None else ticks, self.p
        book = dict(had=self.total(), light=0)
        self.clear()
        self.dice = SETTLING
        for i in range(n):
            t, field = (i - n) * TICK, np.zeros((p.F, p.S), u64)
            x = light(t)
            part = (x * self.split) >> u64(16)
            field[0] += x - part
            if p.F > 2:
                field[2] += part
            self.ticks(field, lambda ahead: sun(t + ahead))
            self.give(field, x)
            book["light"] += int(x.sum())
            if each is not None:
                each(self)
        self.hand_over()
        return dict(book, has=self.total(), **self.sum)

    def hand_over(self):
        """The light caught since the last look is paid out, and the trees' clock stands at 0, as at any start."""
        if self.tick > 0:
            self.live(np.zeros((self.p.F, self.p.S), u64))
        self.T[BY] = NONE
        self.tick, self.dice = 0, 0

    def chances(self):
        """-> (the seeds of the four neighbours, the chance of a seedling from a seed, that plus the chance of a rare sprout; * 2^32)"""
        T, n = self.T, self.n
        soil = T[SOIL].astype(u64)
        qn = T[SEEDS][self.nbr].astype(u64)                            # 0 on free ground
        m = np.minimum(np.minimum((qn << u64(20)) // u64(n.q0), u64(4 << 20)).sum(1), u64(4 << 20))
        mm = (m * m) >> u64(12)                                        # (m / 4)^2, * 2^32
        x = (u64(n.spread32) * soil) >> u64(30)
        p_seed = (((x * self.l16) >> u64(16)) * mm) >> W
        s2 = (soil * soil) >> u64(30)
        return qn, p_seed, p_seed + ((u64(n.sprout32) * ((s2 * s2) >> u64(30))) >> u64(30))

    def choose(self):
        """Who dies and who is born, all from the state before the tick. One throw a square."""
        n, tree, seed, t, sq = self.n, self.cover == COVER, self.p.seed, self.tick, np.arange(self.n.S)
        soil = self.T[SOIL]
        u = die(sq, key(seed, t, self.dice + K_LUCK))
        who = np.zeros(n.S, np.uint32)
        who[tree & (soil < n.die30) & (u < u64(n.pdie32))] = DIES
        qn, p_seed, p_all = self.chances()
        ready = ~tree & (soil >= n.grow30)
        who[ready & (u < p_all)] = SPROUTS
        seeds = ready & (u < p_seed)
        d = pick(qn, die(sq, key(seed, t, self.dice + K_PARENT)))
        who[seeds] = FROM + d[seeds]
        gift = np.zeros(n.S, u64)
        gift[seeds] = (qn[seeds, d[seeds]] * u64(n.take32)) >> W       # the seed takes its energy along
        self.who, self.gift = who, gift

    def ground(self, field):
        """Soil, the heaps rot, and the seeds that sprout leave their parents."""
        T, n, tree = self.T, self.n, self.cover == COVER
        soil = T[SOIL].astype(u64)
        lately = T[RECENT].astype(u64) if n.soil_half else u64(ONE20)
        used = (((soil * u64(n.use32)) >> W) * (u64(ONE20) + lately)) >> u64(21)
        rest = (self.kq * (u64(ONE30) - soil)) >> W
        self.put(SOIL, np.where(tree, soil - np.minimum(used, soil), soil + rest))
        rot = (T[HEAP].astype(u64) * u64(n.rot32)) >> W
        self.put(HEAP, T[HEAP].astype(u64) - rot)
        self.sum["rot"] += int(rot.sum())
        self.waste(field, rot)
        i = np.flatnonzero(self.who >= FROM)
        gone = np.zeros(n.S, u64)
        np.add.at(gone, self.nbr[i, self.who[i].astype(i64) - FROM], self.gift[i])
        self.put(SEEDS, T[SEEDS].astype(u64) - gone)

    def live(self, field):
        """Every tree_every ticks: income, living costs, growth, fruit and seeds. A tree that can't pay dies."""
        T, n, tree = self.T, self.n, self.cover == COVER
        O = u64(0)
        e = np.where(tree, self.catch, 0).astype(u64)
        s, f, q, w, h, a, goal = (T[r].astype(u64) for r in (STORE, POT, SEEDS, WOOD, HEIGHT, RECENT, TH))
        full = u64(U32MAX)
        heap = self.catch.astype(u64) - e                              # a tree that fell since: what its light had brought (always 0: settle moved it)
        self.catch = np.zeros(n.S, np.uint32)
        s = s + e                                                      # 1 income
        a = np.where(tree, np.minimum(a + (e << u64(20)) // u64(n.e0) - ((a * u64(n.dt32)) >> W), full), a)
        cost = np.where(tree, (wood(n, h) * u64(n.living32)) >> W, O)  # 2 living
        debt = tree & (s < cost)
        burn = np.minimum(s, cost)
        self.sum["living"] += int(burn.sum())
        s = s - burn
        ok = tree & ~debt
        R = (wood(n, h) * u64(n.reserve16)) >> u64(16)                 # 3 reserve
        g = ok & (e > O) & (h < goal) & (s > R)                        # 4 growing, only while it gets light
        room = wood(n, goal) - np.minimum(w, wood(n, goal))
        spare = np.where(s > R, s - R, O)
        put = np.where(g, np.minimum(spare, room), O)
        s, w = s - put, w + put
        h = np.where(g, np.where(put == room, goal, np.minimum(height(n, w), goal)), h)
        R = (wood(n, h) * u64(n.reserve16)) >> u64(16)
        x = np.where(ok & (h == goal) & (s > R), s - np.minimum(s, R), O)   # 5 spare: the pot and the seeds
        s = s - x
        pot = (x * T[TF].astype(u64)) >> u64(16)
        f, q = f + pot, q + x - pot
        drop = ok & (f >= ((u64(2 * n.u) * T[TW].astype(u64)) >> u64(16)))   # 6 fruit, back into the food it came from
        fruit = np.where(drop, f, O)
        f = f - fruit
        self.sum["fruit"] += int(fruit.sum())
        self.food(field, fruit)
        for_seeds = np.minimum(q, full)                                # more seeds than a number holds go to the heap
        keep = (for_seeds * u64(n.keep32)) >> W                        # 7 seeds that fail
        heap, q = heap + q - keep, keep
        for r, y in ((STORE, s), (POT, f), (SEEDS, q)):                # so does what is too much in the store and the pot
            over = np.where(y > full, y - full, O)
            heap = heap + over
            self.put(r, y - over)
        self.put(WOOD, w)
        self.put(HEIGHT, h)
        self.put(RECENT, a)
        self.to_heap(field, heap)
        self.sum["deaths_debt"] += int(debt.sum())
        self.fell(field, debt)

    def fell(self, field, gone):
        """These trees die. Everything they held goes to the heap of their square; the ground remembers their traits."""
        rows = (STORE, POT, SEEDS, WOOD)
        x = sum(self.T[r].astype(u64) for r in rows) + self.catch.astype(u64)
        for r in rows + (HEIGHT, RECENT, AGE):
            self.T[r][gone] = 0
        self.catch = np.where(gone, 0, self.catch).astype(np.uint32)
        self.cover = np.where(gone, 0, self.cover).astype(np.uint32)
        self.to_heap(field, np.where(gone, x, u64(0)))

    def shade(self, sv):
        """Which tree stands between each square and the sun, until the next time. Trees look from their own tops."""
        q, s = self.nq, np.array(sv, i64)
        h16 = self.T[HEIGHT]
        by = np.full(self.n.S, NONE, np.uint32)
        lim = tt.limit(self.tab, h16)
        top, base = int(tt.limit(self.tab, TOP16[0])), (q * q).sum(1) - lim   # above the highest tree that can be, a ray is free
        i = np.flatnonzero(q @ s > 0)
        for j in range(1, 2 * tt.REACH + 1):
            v = q[i] + ((s * (j * self.tab.stride)) >> 15)
            rise = (v * v).sum(1) - base[i]
            near = rise < top
            i, v, rise = i[near], v[near], rise[near]
            if i.size == 0:
                break
            sq = self.tab.square(v)
            hit = (rise < lim[sq]) & (sq != i) & (lim[sq] > 0)        # rounding can put a ray a hair below bare ground on a big planet: that stops nothing
            by[i[hit]] = sq[hit]
            i = i[~hit]
        self.T[BY] = by

    def settle(self, field):
        """Everyone is a tick older; the dying fall; the newborn stand."""
        T, n = self.T, self.n
        tree = self.cover == COVER
        T[AGE][tree] = np.minimum(T[AGE][tree], U32MAX - 1) + 1
        gone = tree & (self.who == DIES)
        self.sum["deaths_soil"] += int(gone.sum())
        self.fell(field, gone)
        i = np.flatnonzero(self.who >= SPROUTS)
        seed = self.who[i] >= FROM
        self.sum["births"] += len(i)
        self.sum["sprouts"] += int((~seed).sum())
        source = np.where(seed, self.nbr[i, np.maximum(self.who[i].astype(i64) - FROM, 0)], i)
        k = key(self.p.seed, self.tick, self.dice + K_NOISE)
        new = []
        for j, row in enumerate(TRAITS):
            x = T[row][source].astype(i64)
            size = n.noise_long if row in (TH, TZ) else n.noise_short
            x = np.abs(x + np.where(seed, (normal17(i, k, j) * size + (1 << 28)) >> 29, 0))   # mirrored at 0
            new.append(np.where(x > TOP16[j], 2 * TOP16[j] - x, x))                           # and at the top
        for row, x in zip(TRAITS, new):
            T[row][i] = x.astype(np.uint32)
        self.cover[i] = COVER
        T[RECENT][i] = ONE20
        T[STORE][i] = self.gift[i].astype(np.uint32)


def first(n, seed, cover, soil16):
    """The start: trees of every shape, full grown, with a night's reserve -> (cover, T). Free ground remembers traits too."""
    S, sq = n.S, np.arange(n.S)
    T = np.zeros((len(ROWS), S), np.uint32)
    tree = np.asarray(cover) == COVER
    T[SOIL] = np.asarray(soil16).astype(np.uint32) << 14
    g = die(sq, key(seed, 0, K_START))
    for j, row in enumerate(TRAITS):
        T[row] = (fc.pcg(g ^ u64(0x9E3779B9 * (j + 1) & U32MAX)) * u64(TOP16[j] + 1)) >> W
    T[HEIGHT] = np.where(tree, T[TH], 0)
    w = np.where(tree, wood(n, T[TH]), 0)
    T[WOOD] = w
    T[STORE] = (w.astype(u64) * u64(n.reserve16)) >> u64(16)
    T[SEEDS] = np.where(tree, n.q0, 0)
    T[RECENT] = np.where(tree, ONE20, 0)
    T[BY] = NONE
    return np.where(tree, COVER, 0).astype(np.uint32), T
