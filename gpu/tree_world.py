# tree_world.py -- trees that inherit their shape (tree_rules = 1), on the graphics card: the host of trees.wgsl.
# It stands where a ForestWorld stands (GpuGlobe.forest) and offers the same things. tree_ref.py is its answer key.
import os

import numpy as np
import wgpu

import forest_gpu as fg
import forest_ref as fr
import globe_cpu as gc
import tall_trees as tt
import tree_ref as tr

STATE = ("ttab", "tcatch", "tcover", "ttick")   # everything that lasts: saves, rewind and the tests go by this list
COUNTS = ("store", "captured", "moved", "fruit", "rot", "living", "births", "sprouts", "deaths_soil", "deaths_debt", "overflow")
WORDS = 10 + len(tr.ROWS) + 3                   # numbers a square: today's forest rig, the rows, caught light, who, gift
PASSES = ("give", "total_up", "rows_up", "choose", "ground", "live", "shade", "settle")
EVERY_STEP = ("give", "total_up", "rows_up")     # these never change the table T


def table_bytes(N):
    """the small tables that a world size needs once"""
    return 4 * (54 + 1025 + N + 1) + 8 * (len(COUNTS) + 1) + 144


class TreeWorld:
    def __init__(self, device, p, geom, fld):
        self.n = tr.Numbers(p)                   # refuses worlds that can't hold these trees
        if not 0 <= p.forest_spinup:
            raise ValueError("forest_spinup must be >= 0")
        self.device, self.queue, self.p, self.S, self.fld = device, device.queue, p, int(p.S), fld
        S = self.S
        if (S + 255) // 256 > 65535:
            raise ValueError("too many workgroups for one dispatch")
        self.groups = (S + 255) // 256
        self.n_spin = round(p.forest_spinup * tr.TICKS_DAY)
        self.light16 = fr.light16(geom["centre"])
        self.rig = fg.ForestRig(device, np.asarray(geom["nbr"]).astype(np.int64).reshape(S, 4), self.light16)
        tab = tt.Tables(p.N)
        u = wgpu.BufferUsage
        rw = u.STORAGE | u.COPY_SRC | u.COPY_DST
        self.T = device.create_buffer(size=4 * len(tr.ROWS) * S, usage=rw)
        self.caught, self.who, self.gift = (device.create_buffer(size=4 * S, usage=rw) for _ in range(3))
        self.sums = device.create_buffer(size=8 * (len(COUNTS) + 1), usage=rw)   # COUNTS, then what the table T holds
        self.totals = self.sums                  # the name a ForestWorld has for it
        self.in_rows, self.asked = None, False   # the energy in the table T as last counted, None = not known; do the sums hold a step's answer
        self.params = device.create_buffer(size=144, usage=u.UNIFORM | u.COPY_DST)
        words = np.concatenate([tab.axes.ravel(), tab.first, tab.edge]).astype(np.int32)
        self.tab = device.create_buffer_with_data(data=words, usage=u.STORAGE)
        top = int(tt.limit(tab, tr.TOP16[0]))
        self.fixed = [p.N, tab.stride, tab.per_square, top & 0xFFFFFFFF, top >> 32]
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "trees.wgsl")) as f:
            module = device.create_shader_module(code=f.read())
        uses = dict(give=(0, 1, 2, 3, 6, 7, 8, 14), total_up=(0, 2, 14), rows_up=(0, 1, 14), choose=(0, 1, 3, 4, 5, 9, 11),
                    ground=(0, 1, 3, 4, 5, 6, 8, 9, 10, 14), live=(0, 1, 2, 3, 6, 8, 14), shade=(0, 1, 12, 13),
                    settle=(0, 1, 2, 3, 4, 5, 6, 8, 9, 14))
        self.pipe, self.bg = {}, ({}, {})
        for name in PASSES:
            pipe = self.pipe[name] = device.create_compute_pipeline(layout="auto", compute=dict(module=module, entry_point=name))
            for c in (0, 1):
                bufs = {0: self.params, 1: self.T, 2: self.caught, 3: self.rig.cover[0], 4: self.who, 5: self.gift, 6: fld.fields[c],
                        7: fld.light_buf, 8: fld.terr_buf, 9: self.rig.nbrb, 10: self.rig.kq, 11: self.rig.light, 12: fld.nq_buf,
                        13: self.tab, 14: self.sums}
                self.bg[c][name] = device.create_bind_group(layout=pipe.get_bind_group_layout(0), entries=[
                    dict(binding=b, resource=dict(buffer=bufs[b], offset=0, size=bufs[b].size)) for b in uses[name]])
        self.tick_no = 0

    # ---- start, read and put back

    def reset(self):
        """The ground and the trees' places grow under today's rules for forest_spinup days; then every tree gets a shape of its own."""
        self.rig.cur = 0
        self.rig.upload(*fr.init_state(self.p.seed, self.S))
        for t in range(self.n_spin):
            self.rig.tick(self.p.seed, t)
        self.start(*self.rig.read())

    def start(self, cover, soil16):
        cover, T = tr.first(self.n, self.p.seed, cover, soil16)
        self.put_tables(dict(ttab=T, tcatch=np.zeros(self.S, np.uint32), tcover=cover, ttick=0))

    def buffers(self):
        """(name, buffer, shape) of every table of STATE that is on the card"""
        return [("ttab", self.T, (len(tr.ROWS), self.S)), ("tcatch", self.caught, (self.S,)), ("tcover", self.rig.cover[0], (self.S,))]

    def tables(self, skip=()):
        """Everything that lasts, by the names of STATE"""
        d = {name: np.frombuffer(self.queue.read_buffer(buf), np.uint32).reshape(shape).copy()
             for name, buf, shape in self.buffers() if name not in skip}
        return dict(d, ttick=self.tick_no)

    def put_tables(self, d):
        check(d, self.S)
        kq = fr.init_state(self.p.seed, self.S)[2]
        self.rig.cur = 0                         # cover[0] is the trees' cover from now on; today's rules never run again
        self.rig.upload(d["tcover"], np.asarray(d["ttab"])[tr.SOIL] >> 14, kq)
        self.queue.write_buffer(self.T, 0, np.ascontiguousarray(d["ttab"], np.uint32))
        self.queue.write_buffer(self.caught, 0, np.ascontiguousarray(d["tcatch"], np.uint32))
        self.tick_no = int(d["ttick"])
        self.in_rows, self.asked = None, False

    def row(self, r):
        return np.frombuffer(self.queue.read_buffer(self.T, 4 * r * self.S, 4 * self.S), np.uint32).copy()

    def cover_soil(self):
        """cover 0 or 255, and soil as today's forest counts it, 65536 = full"""
        return np.frombuffer(self.queue.read_buffer(self.rig.cover[0]), np.uint32).copy(), self.row(tr.SOIL) >> np.uint32(14)

    def store_total(self):
        """all the energy the trees and the heaps hold"""
        d = self.tables()
        return sum(int(d["ttab"][r].sum(dtype=np.uint64)) for r in tr.ENERGY) + int(d["tcatch"].sum(dtype=np.uint64))

    def set_dark(self, mask):
        """spec TR1 dark hook: no seedlings from seeds on the True squares"""
        light = self.light16 if mask is None else np.where(np.asarray(mask, bool), np.uint32(0), self.light16)
        self.rig.set_light(light)

    # ---- a step

    def words(self, sun, dice=True, more=0):
        """What the passes are told, 144 bytes. sun: where the shadows come from; more: tree_ref.SETTLING while the forest settles."""
        p, keys = self.p, [tr.key(self.p.seed, self.tick_no, more + k) for k in (tr.K_LUCK, tr.K_PARENT, tr.K_NOISE)] if dice else [0, 0, 0]
        return self.n.words().tobytes() + np.array([p.sun_split16, int(self.fld.terr_on)] + keys, np.uint32).tobytes() \
            + np.array(sun, np.int32).tobytes() + np.array(self.fixed, np.uint32).tobytes()

    def encode(self, cp, c, t):
        """After the sun, before the food spreads. c: which field buffer is current; t: the step."""
        names = []
        sv = (0, 0, 0)
        if t % tr.TICK == 0:
            names = ["choose", "ground"]
            if self.tick_no % self.n.every == 0:
                names += ["live"] * (self.tick_no > 0) + ["shade"]
                sv = gc.sun_vector(self.p, t + self.n.every * tr.TICK // 2)
            names.append("settle")
        self.queue.write_buffer(self.params, 0, self.words(sv, bool(names)))
        self.tick_no += bool(names)
        if names:
            self.passes(cp, c, names)            # the table changes, so it has to be counted again
        count = self.in_rows is None
        self.queue.write_buffer(self.sums, 0, np.array([0] * len(COUNTS) + [0 if count else self.in_rows], np.uint64))
        self.passes(cp, c, ["rows_up"] * count + ["give", "total_up"])
        self.in_rows, self.asked = None, True    # not known until this step's answer is read

    def passes(self, cp, c, names):
        if any(name not in EVERY_STEP for name in names):
            self.in_rows, self.asked = None, False
        for name in names:
            cp.set_pipeline(self.pipe[name])
            cp.set_bind_group(0, self.bg[c][name])
            cp.dispatch_workgroups(self.groups, 1, 1)

    def read_totals(self):
        """The counts of this step. store: all the energy trees and heaps hold; drip and dumped: today's names for fruit and rot."""
        return self.totals_of(np.frombuffer(self.queue.read_buffer(self.sums), np.uint64))

    def totals_of(self, sums):
        """read_totals() from a copy of the sums that was read already"""
        sums = [int(x) for x in sums]
        d = dict(zip(COUNTS, sums))
        d["store"] += sums[-1]
        if self.asked:
            self.in_rows = sums[-1]
        d["overflow"] = d["overflow"] != 0
        return dict(d, drip=d["fruit"], dumped=d["rot"])


def check(d, S):
    """A plain error when these tables can't be the trees of a world of S squares"""
    want = dict(ttab=(len(tr.ROWS), S), tcatch=(S,), tcover=(S,), ttick=())
    for k in STATE:
        if k not in d or np.shape(d[k]) != want[k] or np.asarray(d[k]).dtype.kind not in "iu" or (k != "ttick" and np.asarray(d[k]).dtype != np.uint32):
            raise ValueError("the trees' table %s is missing or of the wrong kind or size" % k)
    T, cover = np.asarray(d["ttab"]), np.asarray(d["tcover"])
    good = int(d["ttick"]) >= 0 and np.all((cover == 0) | (cover == tr.COVER)) and np.all((T[tr.BY] < S) | (T[tr.BY] == tr.NONE)) \
        and np.all(T[tr.SOIL] <= tr.ONE30) and np.all(T[tr.HEIGHT] <= tr.TOP16[0]) and all(np.all(T[r] <= x) for r, x in zip(tr.TRAITS, tr.TOP16))
    if not good:
        raise ValueError("the trees' tables hold impossible numbers")
    free = cover == 0
    if any(np.any(T[r][free]) for r in (tr.HEIGHT, tr.STORE, tr.POT, tr.SEEDS, tr.WOOD)) or np.any(np.asarray(d["tcatch"])[free]):
        raise ValueError("the trees' tables hold energy where no tree stands")
