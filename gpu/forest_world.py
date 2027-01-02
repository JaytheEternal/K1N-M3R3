# forest_world.py -- host code for the forest ENERGY pass (job FC-CODE).
# Imports: os, sys, numpy as np, wgpu, forest_ref as fr, forest_gpu as fg.
import os
import sys
import numpy as np
import wgpu
import forest_ref as fr
import forest_gpu as fg

DQ_DEN = 4                 # fruit = about 1/4 of the store per day
TICK_STEPS = fr.TICK_STEPS # 43 sim steps per forest tick
U32MAX = 4294967295


class ForestWorld:
    def __init__(self, device, p, geom, fld):
        S = int(p.S)
        smax = getattr(p, "forest_store_max", 2 ** 30)
        if not (0.0 <= float(p.forest_share) <= 1.0) or not (1 <= smax <= 2 ** 31):
            raise ValueError("forest_share must be in [0, 1]")
        if p.forest_spinup < 0:
            raise ValueError("forest_spinup must be >= 0")
        if p.F < 2:
            raise ValueError("F must be >= 2")
        if (S + 63) // 64 > 65535:
            raise ValueError("too many workgroups for one dispatch")
        self.device = device
        self.queue = device.queue
        self.p = p
        self.S = S
        self.share16 = round(p.forest_share * 65536)
        self.dq32 = (2 ** 32) // (DQ_DEN * p.day_steps)
        self.smax = int(smax)
        self.n_spin = round(p.forest_spinup * 100)
        self.light16 = fr.light16(geom["centre"])   # spec TR1: the trees' own light, kept for set_dark
        self.rig = fg.ForestRig(device, np.asarray(geom["nbr"]).astype(np.int64).reshape(S, 4),
                                self.light16)
        self.fld = fld   # spec TR1: set_dark / the map buffer live on the field rig
        self.store = device.create_buffer(
            size=4 * S, usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
            | wgpu.BufferUsage.COPY_DST)
        self.params = device.create_buffer(
            size=32, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        self.totals = device.create_buffer(
            size=40, usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
            | wgpu.BufferUsage.COPY_DST)
        code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                  "forest_energy.wgsl")).read()
        module = device.create_shader_module(code=code)
        self.pipe = device.create_compute_pipeline(
            layout="auto", compute=dict(module=module, entry_point="forest_energy"))

        def e(b, buf, sz):
            return dict(binding=b, resource=dict(buffer=buf, offset=0, size=sz))

        size = 4 * S
        fsize = 4 * p.F * S
        self.bg = []
        for c in range(2):
            grp = []
            for r in range(2):
                grp.append(device.create_bind_group(
                    layout=self.pipe.get_bind_group_layout(0),
                    entries=[e(0, self.params, 32), e(1, fld.fields[c], fsize),
                             e(2, fld.light_buf, size), e(3, self.rig.cover[r], size),
                             e(4, self.store, size), e(5, self.totals, 40),
                             e(6, fld.terr_buf, size)]))
            self.bg.append(grp)
        self.tick_no = 0

    def reset(self):
        cover, soil, kq = fr.init_state(self.p.seed, self.S)
        self.rig.cur = 0
        self.rig.upload(cover, soil, kq)
        self.queue.write_buffer(self.store, 0, np.zeros(self.S, np.uint32))
        for t in range(self.n_spin):
            self.rig.tick(self.p.seed, t)
        self.tick_no = self.n_spin

    def _prepare(self):
        self.queue.write_buffer(self.params, 0,
                                np.array([self.S, self.share16, self.dq32, self.smax,
                                          getattr(self.p, "sun_split16", 0),
                                          int(self.fld.terr_on), 0, 0], np.uint32))
        self.queue.write_buffer(self.totals, 0, np.zeros(5, np.uint64))

    def encode(self, cp, c, t):
        if t % TICK_STEPS == 0:
            self.rig.tick(self.p.seed, self.tick_no)
            self.tick_no += 1
        self._prepare()
        cp.set_pipeline(self.pipe)
        cp.set_bind_group(0, self.bg[c][self.rig.cur])
        cp.dispatch_workgroups((self.S + 255) // 256, 1, 1)

    def energy_step(self, c):
        self._prepare()
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe)
        cp.set_bind_group(0, self.bg[c][self.rig.cur])
        cp.dispatch_workgroups((self.S + 255) // 256, 1, 1)
        cp.end()
        self.queue.submit([enc.finish()])
        return self.read_totals()

    def read_totals(self):
        return self.totals_of(np.frombuffer(self.queue.read_buffer(self.totals), np.uint64))

    def totals_of(self, raw):
        """read_totals() from a copy of the totals that was read already"""
        return dict(store=int(raw[0]), captured=int(raw[1]), drip=int(raw[2]),
                    dumped=int(raw[3]), overflow=bool(raw[4] != 0))

    def store_total(self):
        raw = np.frombuffer(self.device.queue.read_buffer(self.store),
                            dtype=np.uint32).copy()
        return int(raw.astype(np.uint64).sum())

    def get_store(self):
        return np.frombuffer(self.device.queue.read_buffer(self.store),
                             dtype=np.uint32).copy()

    def set_store(self, arr):
        arr = np.asarray(arr)
        if arr.shape != (self.S,):
            raise ValueError("arr must have shape (S,)")
        if int(arr.min()) < 0 or int(arr.max()) > U32MAX:
            raise ValueError("values must be 0 .. 2**32 - 1")
        self.queue.write_buffer(self.store, 0, arr.astype(np.uint32))

    def cover_soil(self):
        return self.rig.read()

    def set_dark(self, mask):
        """spec TR1 dark hook: mask (bool (S,)) True squares get 0 of the trees' own light,
        the others keep today's values; None restores all of them."""
        if mask is None:
            self.rig.set_light(self.light16)
            return
        m = np.asarray(mask, dtype=bool)
        if m.shape != (self.S,):
            raise ValueError("mask must have shape (S,)")
        self.rig.set_light(np.where(m, np.uint32(0), self.light16))

    def set_state(self, cover, soil, store, tick_no):
        """Spec FE-a: put a saved forest back (kq comes from the seed; buffer 0 becomes the current one)."""
        if int(tick_no) < 0:
            raise ValueError("tick_no must be >= 0")
        kq = fr.init_state(self.p.seed, self.S)[2]
        self.rig.cur = 0
        self.rig.upload(cover, soil, kq)
        self.set_store(store)
        self.tick_no = int(tick_no)


if __name__ == "__main__" and "--selftest" in sys.argv:
    import types
    import globe_geom as gg
    geom = gg.build_geom(8)
    S = geom["S"]
    F = 4
    device = fg.make_device()

    class Fl:
        def __init__(self, dev):
            u = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST
            self.fields = [dev.create_buffer(size=4 * F * S, usage=u) for _ in range(2)]
            self.light_buf = dev.create_buffer(size=4 * S, usage=u)
            self.terr_buf = dev.create_buffer(size=4 * S, usage=u)
            self.terr_on = 0

    fld = Fl(device)

    rng = np.random.default_rng(7)
    field = rng.integers(0, 2 ** 31, size=(F, S)).astype(np.uint32)
    light = rng.integers(0, 2 ** 24, size=S).astype(np.uint32)
    cover = np.where(rng.random(S) < 0.5, np.uint32(255), np.uint32(0))
    store = np.where(rng.random(S) < 0.5, rng.integers(0, 1000, S),
                     rng.integers(1001, 2 ** 31, S)).astype(np.uint32)
    device.queue.write_buffer(fld.light_buf, 0, light)

    def run_case(p):
        device.queue.write_buffer(fld.fields[0], 0, field.ravel())
        fw = ForestWorld(device, p, geom, fld)
        fw.reset()
        fw.rig.upload(cover, fr.init_state(1, S)[1], fr.init_state(1, S)[2])
        fw.set_store(store)
        tot = fw.energy_step(0)

        # THE RULE in numpy uint64
        sh = np.uint64(fw.share16)
        dq = np.uint64(fw.dq32)
        smax = np.uint64(fw.smax)
        f0 = field[0].astype(np.uint64)
        f1 = field[1].astype(np.uint64)
        L = light.astype(np.uint64)
        st = store.astype(np.uint64)
        isf = cover == 255
        cap = np.where(isf, np.minimum((L * sh) >> np.uint64(16), f0), np.uint64(0))
        room = np.where(st < smax, smax - st, np.uint64(0))
        cap = np.minimum(cap, room)
        st2 = st + cap
        drip = np.where(isf, (st2 * dq) >> np.uint64(32), np.uint64(0))
        st3 = np.where(isf, st2 - drip, np.uint64(0))
        f0n = np.where(isf, f0 - cap + drip, f0)
        f1n = np.where(isf, f1, f1 + st)
        dump = np.where(isf, np.uint64(0), st)
        M = np.uint64(0xFFFFFFFF)
        exp_f0 = (f0n & M).astype(np.uint32)
        exp_f1 = (f1n & M).astype(np.uint32)
        exp_store = (st3 & M).astype(np.uint32)
        exp_tot = dict(store=int((st3 & M).sum(dtype=np.uint64)),
                       captured=int(cap.sum(dtype=np.uint64)),
                       drip=int(drip.sum(dtype=np.uint64)),
                       dumped=int(dump.sum(dtype=np.uint64)),
                       overflow=bool(((st3 > M) | (f0n > M) | (f1n > M)).any()))

        got_field = np.frombuffer(device.queue.read_buffer(fld.fields[0]),
                                  dtype=np.uint32).copy().reshape(F, S)
        got_store = fw.get_store()
        bad = []
        for c in range(F):
            if not np.array_equal(got_field[c], exp_f0 if c == 0 else exp_f1 if c == 1
                                  else field[c]):
                idx = np.flatnonzero(got_field[c] != (exp_f0 if c == 0 else exp_f1
                                                      if c == 1 else field[c]))
                bad.append("field channel " + str(c) + " differs at " + str(idx[:8].tolist()))
        if not np.array_equal(got_store, exp_store):
            idx = np.flatnonzero(got_store != exp_store)
            bad.append("store differs at " + str(idx[:8].tolist()))
        for k in ("store", "captured", "drip", "dumped", "overflow"):
            if tot[k] != exp_tot[k]:
                bad.append("total " + k + " gpu " + repr(tot[k]) + " expected " + repr(exp_tot[k]))
        return bad

    base = dict(S=S, F=4, seed=1, day_steps=4300, forest_share=0.5, forest_spinup=0.0)
    bad = run_case(types.SimpleNamespace(**base))                       # default smax 2**30
    bad += run_case(types.SimpleNamespace(**base, forest_store_max=1000))
    for bmv in (0, 2 ** 31 + 1):
        try:
            ForestWorld(device, types.SimpleNamespace(**base, forest_store_max=bmv), geom, fld)
            bad.append("no ValueError for forest_store_max " + str(bmv))
        except ValueError:
            pass
    if bad:
        for b in bad:
            print("FAIL", b)
        sys.exit(1)
    print("FC SELFTEST OK")
    sys.exit(0)
