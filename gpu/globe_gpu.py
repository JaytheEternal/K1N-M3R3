# globe_gpu.py -- the globe on the graphics card (SPEC-G1-globe.md 7a): field_globe.wgsl + particles_globe.wgsl.
# Assembled by Claude 12/9 from two proven pieces (FieldRig from test_field_globe.py, GpuWorld from world_gpu.py);
# adapted to the globe by the local team (Qwen4).
import dataclasses
import os

import numpy as np
import wgpu

import field_cpu as fc
import world_cpu as wc
import globe_geom as gg
import globe_cpu as gc
import brain
import senses   # spec FP1 S1
import forest_world as fw   # spec FC
import chem_world as cw   # spec CH1

NO_FAMILY = 0xFFFFFFFF   # spec LS1 F1: family ID of an empty slot

PIPE_NAMES = ["p_demand", "p_grant", "p_apply", "p_write", "p_move_death", "s_local", "s_blocks",
              "s_scatter", "s_birth", "sum_parts", "sum_field", "math_check", "b_senses"]


class FieldRig:
    """GPU rig for field_globe.wgsl; the field_gpu.GpuField pattern."""

    def __init__(self, p, geom):
        self.p = p
        self.geom = geom

        adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
        self.device_name = adapter.info["device"]
        device = adapter.request_device_sync(
            required_features=["shader-int64", "shader-int64-atomic-all-ops"],
            required_limits={
                "max-buffer-size": adapter.limits["max-buffer-size"],
                "max-storage-buffer-binding-size": adapter.limits["max-storage-buffer-binding-size"],
                "max-storage-buffers-per-shader-stage": adapter.limits["max-storage-buffers-per-shader-stage"],
            },
        )
        self.device = device
        self.queue = device.queue

        S = p.S
        self.n_vals = p.F * S
        ng = (self.n_vals + 255) // 256
        self.groups_x = min(ng, 65535)
        self.groups_y = (ng + self.groups_x - 1) // self.groups_x
        sg = (S + 255) // 256
        self.sgx = min(sg, 65535)
        self.sgy = (sg + self.sgx - 1) // self.sgx
        self.cur = 0  # index of the "current" field buffer

        # Buffers ---------------------------------------------------------
        self.params_size = 32
        self.step_size = 32
        self.totals_size = 32
        field_size = 4 * self.n_vals
        nbr_size = 16 * S   # (S, 4) uint32 = 16*S bytes
        nq_size = 12 * S   # (S, 3) int32
        aq_size = 4 * S

        self.params_buf = device.create_buffer(
            size=self.params_size,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST,
        )
        params = np.array(
            [p.N, p.F, S, p.dk, p.sun_beam, self.groups_x, self.n_vals, self.sgx],
            dtype=np.uint32,
        )
        self.queue.write_buffer(self.params_buf, 0, params)

        self.step_buf = device.create_buffer(
            size=self.step_size,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST,
        )

        self.fields = [
            device.create_buffer(
                size=field_size,
                usage=(wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
                       | wgpu.BufferUsage.COPY_DST),
            )
            for _ in range(2)
        ]

        self.nbr_buf = device.create_buffer_with_data(
            data=np.ascontiguousarray(geom["nbr"], dtype=np.uint32).ravel(),
            usage=wgpu.BufferUsage.STORAGE,
        )
        self.wself_buf = device.create_buffer_with_data(
            data=np.ascontiguousarray(geom["wself"], dtype=np.uint32).ravel(),
            usage=wgpu.BufferUsage.STORAGE,
        )
        self.win_buf = device.create_buffer_with_data(
            data=np.ascontiguousarray(geom["win"], dtype=np.uint32).ravel(),
            usage=wgpu.BufferUsage.STORAGE,
        )
        self.nq_buf = device.create_buffer_with_data(
            data=np.ascontiguousarray(geom["nq"], dtype=np.int32).ravel(),
            usage=wgpu.BufferUsage.STORAGE,
        )
        self.aq_buf = device.create_buffer_with_data(
            data=np.ascontiguousarray(geom["aq"], dtype=np.uint32).ravel(),
            usage=wgpu.BufferUsage.STORAGE,
        )

        self.totals_buf = device.create_buffer(
            size=self.totals_size,
            usage=(wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
                   | wgpu.BufferUsage.COPY_DST),
        )
        # spec FP1 S3 + D9: this step's sunlight per square (written by sun_planet, read by the senses) and the
        # per-square weather multiplier (16.16; all 65536 = today, bit for bit)
        self.light_size = 4 * S
        self.light_buf = device.create_buffer(
            size=self.light_size,
            usage=(wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
                   | wgpu.BufferUsage.COPY_DST),
        )
        self.mult_buf = device.create_buffer_with_data(
            data=np.full(S, 65536, np.uint32),
            usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST,
        )

        # Pipelines --------------------------------------------------------
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "field_globe.wgsl")
        with open(path, "r") as f:
            module = device.create_shader_module(code=f.read())
        self.pipe_sun = device.create_compute_pipeline(
            layout="auto", compute={"module": module, "entry_point": "sun_planet"}
        )
        self.pipe_diff = device.create_compute_pipeline(
            layout="auto", compute={"module": module, "entry_point": "diffuse_decay_globe"}
        )
        self.pipe_hash = device.create_compute_pipeline(
            layout="auto", compute={"module": module, "entry_point": "hash_check"}
        )

        # Bind groups: EXACTLY the bindings each entry point uses,
        # one set per "which buffer is current" (A or B).
        def e(binding, buf, size):
            return {"binding": binding, "resource": {"buffer": buf, "offset": 0, "size": size}}

        self.bg_sun = []
        self.bg_diff = []
        self.bg_hash = []
        for c in (0, 1):
            src, dst = self.fields[c], self.fields[1 - c]
            self.bg_sun.append(device.create_bind_group(
                layout=self.pipe_sun.get_bind_group_layout(0), entries=[
                    e(0, self.params_buf, self.params_size),
                    e(1, self.step_buf, self.step_size),
                    e(2, src, field_size),
                    e(7, self.nq_buf, nq_size),
                    e(8, self.aq_buf, aq_size),
                    e(9, self.totals_buf, self.totals_size),
                    e(10, self.light_buf, self.light_size),
                    e(11, self.mult_buf, self.light_size),
                ]))
            self.bg_diff.append(device.create_bind_group(
                layout=self.pipe_diff.get_bind_group_layout(0), entries=[
                    e(0, self.params_buf, self.params_size),
                    e(1, self.step_buf, self.step_size),
                    e(2, src, field_size),
                    e(3, dst, field_size),
                    e(4, self.nbr_buf, nbr_size),
                    e(5, self.wself_buf, nbr_size),
                    e(6, self.win_buf, nbr_size),
                    e(9, self.totals_buf, self.totals_size),
                ]))
            self.bg_hash.append(device.create_bind_group(
                layout=self.pipe_hash.get_bind_group_layout(0), entries=[
                    e(0, self.params_buf, self.params_size),
                    e(1, self.step_buf, self.step_size),
                    e(3, dst, field_size),
                ]))
        self.forest = None   # spec FC: GpuGlobe sets it when forests are on

    # ---------------------------------------------------------------- interface

    def set_field(self, arr):
        data = np.ascontiguousarray(arr, dtype=np.uint32)
        self.queue.write_buffer(self.fields[self.cur], 0, data)

    def get_field(self):
        raw = self.device.queue.read_buffer(self.fields[self.cur])
        return np.frombuffer(raw, dtype=np.uint32).reshape(self.p.F, self.p.S).copy()

    def _step_bytes(self, sx, sy, sz, key, K):
        # 32 bytes = 3 int32 then 5 uint32; K can exceed 32 bits in general.
        # word 6 = sun_split16 (spec BP-1 B0)
        return (np.array([sx, sy, sz], np.int32).tobytes()
                + np.array([key, K & 0xFFFFFFFF, K >> 32, getattr(self.p, "sun_split16", 0), 0],
                           np.uint32).tobytes())

    def step(self, t, K):
        sx, sy, sz = gc.sun_vector(self.p, t)
        key = fc.step_key(self.p.seed, t)
        self.queue.write_buffer(
            self.step_buf, 0, self._step_bytes(sx, sy, sz, key, K))

        enc = self.device.create_command_encoder()
        enc.clear_buffer(self.totals_buf)
        c = self.cur
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe_sun)
        cp.set_bind_group(0, self.bg_sun[c])
        cp.dispatch_workgroups(self.sgx, self.sgy, 1)
        if self.forest is not None:   # spec FC: capture, fruit, dead-tree detritus (between sun and diffuse)
            self.forest.encode(cp, c, t)
        cp.set_pipeline(self.pipe_diff)
        cp.set_bind_group(0, self.bg_diff[c])
        cp.dispatch_workgroups(self.groups_x, self.groups_y, 1)
        cp.end()
        self.device.queue.submit([enc.finish()])

        totals = np.frombuffer(
            self.device.queue.read_buffer(self.totals_buf), dtype=np.uint64)
        out = {
            "total": int(totals[0]),
            "decay": int(totals[1]),
            "sunin": int(totals[2]),
            "overflow": bool(totals[3] != 0),
        }
        self.cur = 1 - c
        return out

    def hash(self, key):
        """dst[i] = pcg(i ^ key); returns uint32 array of length n_vals.
        Overwrites the non-current field buffer."""
        self.queue.write_buffer(
            self.step_buf, 0, self._step_bytes(0, 0, 0, key, 0))
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe_hash)
        cp.set_bind_group(0, self.bg_hash[self.cur])
        cp.dispatch_workgroups(self.groups_x, self.groups_y, 1)
        cp.end()
        self.device.queue.submit([enc.finish()])
        raw = self.device.queue.read_buffer(self.fields[1 - self.cur])
        return np.frombuffer(raw, dtype=np.uint32).copy()


# ---------------------------------------------------------------- driver


class GpuGlobe:
    """GPU globe: FieldRig (field_globe.wgsl) for the field, particles_globe.wgsl for the creatures."""

    def __init__(self, p, geom=None):
        self.p = p
        self.t = 0
        # cross() handles at most one cube edge per axis per round: keep moves and births under one face side
        assert p.vmax16 <= 65536, "globe needs vmax <= 1.0 square per step"
        assert (227077 * p.so16) >> 16 < p.L, "globe needs the largest birth offset below one face side"
        self.geom = (gg.build_geom(p.N, d16=p.d16, init_amount=p.field_init * p.Q) if geom is None else geom)
        self.K = gc.sun_K(p, self.geom)

        # ONE device for everything (never request a second adapter or device).
        self.fld = FieldRig(p, self.geom)
        self.device = self.fld.device
        self.queue = self.fld.queue
        self.device_name = self.fld.device_name
        self.forest = fw.ForestWorld(self.device, p, self.geom, self.fld) if p.forests else None   # spec FC
        self.fld.forest = self.forest

        cap = p.capacity
        n_pg = (cap + 255) // 256
        self.n_blocks = n_pg
        self.pgx = min(n_pg, 65535)
        self.pgy = (n_pg + self.pgx - 1) // self.pgx
        self.n_cells = p.F * p.S
        n_cg = (self.n_cells + 255) // 256
        self.cgx = min(n_cg, 65535)
        self.cgy = (n_cg + self.cgx - 1) // self.cgx

        # Buffers ---------------------------------------------------------
        d = self.device
        st = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST

        self.pparams_size = 640   # spec LS1 B5: 28 u32; spec FP1 S1: + n_rows, 3 pad, 32 sense rows x vec4<u32>
        self.sense_rows, self.n_sense = senses.rows(p)   # spec FP1 S1 (a bad table raises ValueError here)
        if p.energy_cap != 0.0 and not 1.0 <= p.energy_cap <= 64.0:   # spec FP1 E1
            raise ValueError("energy_cap must be 0 (off) or 1..64 times split_at")
        self.ecap_q = round(p.energy_cap * p.split_q)
        if self.ecap_q >= 2 ** 32:
            raise ValueError("energy_cap x split_at is too large for a creature's 32-bit energy")
        self.pparams_buf = d.create_buffer(
            size=self.pparams_size,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)

        self.pstep_size = 16
        self.pstep_buf = d.create_buffer(
            size=self.pstep_size,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)

        self.parts_size = 4 * p.NROWS * cap
        self.parts_buf = d.create_buffer(size=self.parts_size, usage=st)

        self.demand_size = 8 * self.n_cells
        self.demand_buf = d.create_buffer(size=self.demand_size, usage=st)

        self.ptot_size = 152   # spec PZ P5 + spec SA M8: + harm, toxused, made, tolcost
        self.ptot_buf = d.create_buffer(size=self.ptot_size, usage=st)

        self.scan_size = 8 * cap
        self.scan_buf = d.create_buffer(size=self.scan_size, usage=st)

        self.blocks_size = 8 * (self.n_blocks + 1)
        self.blocks_buf = d.create_buffer(size=self.blocks_size, usage=st)

        self.free_list_size = 4 * cap
        self.free_list_buf = d.create_buffer(size=self.free_list_size, usage=st)

        self.fam_size = 4 * cap   # spec LS1 F1: family ID per slot (always on; observation only)
        self.fam_buf = d.create_buffer(size=self.fam_size, usage=st)

        self.em_data = np.ascontiguousarray(self.geom["EM"], dtype=np.int32).ravel()   # 6*4*7 = 168 int32
        self.em_size = 4 * self.em_data.size
        self.em_buf = d.create_buffer_with_data(data=self.em_data, usage=wgpu.BufferUsage.STORAGE)
        # brains (spec v0.5): one i8 brain per slot on THIS device; small stand-in buffers when brains are off
        if p.brains:
            self.brains = brain.GpuBrains(p.brain_H, cap, p.seed, device=d, gain100=p.brain_gain,
                                          rnd=p.brain_round)   # spec LS1 B3
            self.bbufs = (self.brains.X, self.brains.OUT, self.brains.LIST)
            self.blog = 0   # spec BP-RUN: with brains the births list is already live (spec v0.5 D6)
        else:
            self.brains = None
            self.blog = 1 if p.bp_on else 0   # spec BP-RUN: births log for bp_on worlds without brains
            if self.blog:
                self.bbufs = (d.create_buffer(size=16, usage=st), d.create_buffer(size=16, usage=st),
                              d.create_buffer(size=8 * cap,
                                              usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC))
            else:
                self.bbufs = tuple(d.create_buffer(size=16, usage=st) for _ in range(3))
            self.last_births = np.zeros((0, 2), np.int64)
        self.undo = None   # spec v0.5 V5D2: off by default; a caller switches it on with world.undo = []
        self.follow = 0    # spec CT1 experiment hook (NOT a world option, NOT saved): see set_follow()
        # F3-lite (spec BP-1 v1.7, report only): guild label per slot + food / harm / deaths totals per label
        self.glog = 0
        self.glab_size = 4 * cap if p.bp_on else 16   # spec BV2 v2 job (g): labels also in bp_on brain worlds
        self.glab_buf = d.create_buffer(size=self.glab_size, usage=st)
        self.gt_buf = d.create_buffer(size=120, usage=st)
        # spec CH1: chemistry params (always) + genome buffer (real when chemistry is on, else a 16-byte stand-in)
        self.chem_on = p.chem_k != 0 or p.chem_preset != 0 or p.tox_on != 0   # spec SA: toxin worlds need the genome
        self.gwords = cw.genome_words(p.F) if self.chem_on else 0
        self.ch_buf = d.create_buffer(size=80, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        self._write_ch()
        self.gene_size = 4 * self.gwords * cap if self.chem_on else 16
        self.gene_buf = d.create_buffer(size=self.gene_size, usage=st)
        self._write_pparams()

        # Pipelines + explicit layout -------------------------------------
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "particles_globe.wgsl")
        with open(path, "r") as f:
            module = d.create_shader_module(code=f.read())

        entries = []
        need = 17   # spec CH1: storage bindings 2-8, 9-15, 17; F3-lite: + 18, 19
        lim = self.device.limits["max-storage-buffers-per-shader-stage"]
        assert lim >= need, "this GPU allows only " + str(lim) + " storage buffers per stage; this sim needs " + str(need)
        for b in range(20):   # spec LS1 F1: + binding 14 (family IDs); spec FP1 S3: + 15 (sunlight per square)
            if b < 2 or b == 16:
                bt = wgpu.BufferBindingType.uniform
            elif b in (9, 10, 15):
                bt = wgpu.BufferBindingType.read_only_storage   # nbr, em: var<storage, read> in the shader
            else:
                bt = wgpu.BufferBindingType.storage
            entries.append({"binding": b, "visibility": wgpu.ShaderStage.COMPUTE,
                            "buffer": {"type": bt}})
        bgl = d.create_bind_group_layout(entries=entries)
        pl = d.create_pipeline_layout(bind_group_layouts=[bgl])

        self.pipe = {}
        for name in PIPE_NAMES:
            self.pipe[name] = d.create_compute_pipeline(
                layout=pl, compute={"module": module, "entry_point": name})

        def e(b, buf, size):
            return {"binding": b, "resource": {"buffer": buf, "offset": 0, "size": size}}

        self.bg = []
        for c in range(2):
            self.bg.append(d.create_bind_group(layout=bgl, entries=[
                e(0, self.pparams_buf, self.pparams_size),
                e(1, self.pstep_buf, self.pstep_size),
                e(2, self.fld.fields[c], 4 * self.n_cells),
                e(3, self.parts_buf, self.parts_size),
                e(4, self.demand_buf, self.demand_size),
                e(5, self.ptot_buf, self.ptot_size),
                e(6, self.scan_buf, self.scan_size),
                e(7, self.blocks_buf, self.blocks_size),
                e(8, self.free_list_buf, self.free_list_size),
                e(9, self.fld.nbr_buf, 16 * p.S),
                e(10, self.em_buf, self.em_size),
                e(11, self.bbufs[0], self.bbufs[0].size),
                e(12, self.bbufs[1], self.bbufs[1].size),
                e(13, self.bbufs[2], self.bbufs[2].size),
                e(14, self.fam_buf, self.fam_size),
                e(15, self.fld.light_buf, self.fld.light_size),
                e(16, self.ch_buf, 80),
                e(17, self.gene_buf, self.gene_size),
                e(18, self.glab_buf, self.glab_size),
                e(19, self.gt_buf, 120),
            ]))

        self._total = 0
        self.reset()

    # ---------------------------------------------------------------- helpers

    def _write_pparams(self):
        p = self.p
        arr = np.array([p.N, p.F, p.capacity, p.S, self.n_blocks, self.pgx,
                        self.n_cells, self.cgx, p.L, p.ar16, p.wf16, p.tg16, p.vd16,
                        p.n16, p.vmax16, p.cm16, p.cb_q, p.death_q, p.split_q, p.ms16,
                        p.so16, 1 if p.brains else 0, p.push_q, int(p.brain_senses),
                        int(p.brain_noise), int(p.brain_const), int(p.sense_shift),   # spec LS1 B2/B4/B5
                        int(self.follow),   # spec CT1
                        self.n_sense, self.ecap_q, 0, 0],   # spec FP1 S1, E1
                       dtype=np.uint32)
        arr = np.concatenate([arr, self.sense_rows.ravel()])
        assert arr.nbytes == self.pparams_size
        self.queue.write_buffer(self.pparams_buf, 0, arr)

    def _write_pstep(self, key, t):
        self.queue.write_buffer(self.pstep_buf, 0,
                                 np.array([key, t, 0, 0], dtype=np.uint32))

    def _recompute_total(self):
        raw = self.device.queue.read_buffer(self.parts_buf)
        P = np.frombuffer(raw, dtype=np.uint32).reshape(self.p.NROWS, self.p.capacity)
        a = P[wc.ROW_ALIVE] == 1
        store = self.forest.store_total() if self.forest is not None else 0   # spec FC
        return (int(self.fld.get_field().sum(dtype=np.uint64))
                + int(P[wc.ROW_E][a].sum(dtype=np.uint64))
                + store)

    # ---------------------------------------------------------------- interface

    def reset(self, keep_brains=False):
        # spec v0.5 V5D2c3: keep_brains=True keeps the SAME brain object, weights and memories untouched
        f0 = np.zeros((self.p.F, self.p.S), dtype=np.uint32)
        f0[0] = self.geom["init_q"].astype(np.uint32)
        self.fld.cur = 0
        self.fld.set_field(f0)
        parts0 = gc.make_initial_parts(self.p)
        cw.apply_preset(parts0, self.p)   # spec CH1 (no change when the preset is off)
        self.queue.write_buffer(self.parts_buf, 0, np.ascontiguousarray(parts0))
        if self.chem_on:   # spec CH1: founder genomes, every other slot 0
            g = np.zeros((self.p.capacity, self.gwords), dtype=np.uint32)
            g[:self.p.n0] = cw.founder_genome(self.p)
            self.queue.write_buffer(self.gene_buf, 0, g)
        if not keep_brains and self.brains is not None:   # spec v0.5 D5: a new world = empty brains, random ones for the first creatures
            self.brains.clear()
            self.brains.randomize(np.arange(self.p.n0), key=gc.BRAIN_KEY)
        fam = np.full(self.p.capacity, NO_FAMILY, dtype=np.uint32)   # spec LS1 F1: founder k = family k
        fam[:self.p.n0] = np.arange(self.p.n0, dtype=np.uint32)
        self.queue.write_buffer(self.fam_buf, 0, fam)
        enc = self.device.create_command_encoder()
        enc.clear_buffer(self.demand_buf)
        self.device.queue.submit([enc.finish()])
        self.t = 0
        self.overflow_at = None   # spec CF1 G1: step of the FIRST overflow since reset / load (a load calls reset)
        if self.forest is not None:   # spec FC
            self.forest.reset()
        self._total = self._recompute_total()

    def set_parts(self, arr):
        data = np.ascontiguousarray(np.asarray(arr), dtype=np.uint32)
        self.queue.write_buffer(self.parts_buf, 0, data)
        self._total = self._recompute_total()

    def get_parts(self):
        raw = self.device.queue.read_buffer(self.parts_buf)
        return np.frombuffer(raw, dtype=np.uint32).reshape(
            self.p.NROWS, self.p.capacity).copy()

    def set_field(self, arr):
        self.fld.set_field(arr)
        self._total = self._recompute_total()

    def get_field(self):
        return self.fld.get_field()

    def set_follow(self, tenths):
        """Spec CT1 competition-test hook: 0 = everyone follows the food slope (today); 1..10 = only creatures whose
        family ID % 10 < tenths follow it, the others wander (no pull). Experiment use only: not a world option and
        not stored in saves (a loaded world follows everywhere again)."""
        assert isinstance(tenths, (int, np.integer)) and 0 <= tenths <= 10, "follow tenths must be 0..10"
        self.follow = int(tenths)
        self._write_pparams()

    def set_forest_state(self, cover, soil, store, tick_no):
        """Spec FE-a: a loaded forest world's cover, soil, fruit store and tick count (savegame.load calls it)."""
        if self.forest is None:
            raise ValueError("this world has forests switched off")
        self.forest.set_state(cover, soil, store, tick_no)
        self._total = self._recompute_total()

    def light(self):
        """Spec FP1 S3: the sunlight each square got in the last step (after the weather multiplier), uint32 (S,)."""
        return np.frombuffer(self.queue.read_buffer(self.fld.light_buf), np.uint32).copy()

    def light_mult(self):
        """Spec FP1 D9: the per-square sun multiplier, 16.16 fixed point (65536 = 1.0), uint32 (S,)."""
        return np.frombuffer(self.queue.read_buffer(self.fld.mult_buf), np.uint32).copy()

    def set_light_mult(self, arr):
        """Spec FP1 D9 weather hook: sun on square k is multiplied by arr[k] / 65536 (0..16x). Experiment hook
        until weather is a world option: NOT saved; a new or loaded world starts at all 65536 (today)."""
        a = np.asarray(arr)
        assert a.shape == (self.p.S,) and a.dtype.kind in "ui", "light multiplier: one whole number per square"
        assert int(a.min()) >= 0 and int(a.max()) <= 16 * 65536, "light multiplier must be 0..16x (0..1048576)"
        self.queue.write_buffer(self.fld.mult_buf, 0, np.ascontiguousarray(a, np.uint32))

    def family(self):
        """Spec LS1 F1: a copy of every slot's family ID (founder slot it descends from), uint32 (capacity,);
        NO_FAMILY for slots that never held a creature since the reset."""
        raw = self.device.queue.read_buffer(self.fam_buf)
        return np.frombuffer(raw, dtype=np.uint32).copy()

    def set_family(self, arr):
        """Spec LS1 F1: overwrite every slot's family ID; arr must be (capacity,)."""
        a = np.asarray(arr)
        if a.shape != (self.p.capacity,):
            raise ValueError(f"family IDs need shape ({self.p.capacity},), got {a.shape}")
        self.queue.write_buffer(self.fam_buf, 0, np.ascontiguousarray(a, dtype=np.uint32))

    def _write_ch(self):
        """Spec CH1 + SA + BP-1: the 20-number chemistry uniform from self.p (also after set_bp_dials)."""
        p = self.p
        hmask = 10 if p.sun_split16 else 14   # spec BP-1 B2: sun channels never harm
        self.queue.write_buffer(self.ch_buf, 0, np.array([
            p.chem_k, p.chem_scale, p.chem_floor, self.gwords, p.chem_scramble, p.poison_f16,
            p.tox_on, p.tox_hz16, p.tox_mk16, p.tox_tc16, p.chem_mut16, p.chem_size, p.chem_jump16,
            p.bp_on, p.bp_link, p.bp_hz16, p.bp_noimm, hmask, self.blog, self.glog], dtype=np.uint32))

    def set_bp_dials(self, **kw):
        """Spec BP-1 B7: change bp_link / bp_hz16 / bp_noimm of a running bp_on world (the day-0 branch).
        v1.4 B7: also mut_sigma (spin-up at 0, each arm sets SLOW at day 0); ms16 is recomputed by GlobeParams."""
        bad = set(kw) - {"bp_link", "bp_hz16", "bp_noimm", "mut_sigma"}
        if bad or self.p.bp_on != 1:
            raise ValueError(f"set_bp_dials: only bp_link, bp_hz16, bp_noimm, mut_sigma on a bp_on world (got {sorted(kw)})")
        self.p = dataclasses.replace(self.p, **kw)   # GlobeParams checks the new values
        self._write_ch()
        if "mut_sigma" in kw:
            self._write_pparams()   # ms16 lives in the particle params buffer

    def set_guild_labels(self, lab):
        """F3-lite (spec BP-1 v1.7, report only): upload the guild label of every slot (0-3 guilds, 4 generalist,
        5 = none) and switch the per-guild totals on. A child takes its parent's label on the GPU. Only the label
        and totals buffers are written: the world never changes."""
        if not self.p.bp_on:   # spec BV2 v2 job (g) [R4]: brain worlds too (the birth kernel copies glab)
            raise ValueError("set_guild_labels: only bp_on worlds")
        a = np.ascontiguousarray(lab, dtype=np.uint32)
        if a.shape != (self.p.capacity,) or int(a.max(initial=0)) > 5:
            raise ValueError("set_guild_labels: need one label in 0..5 per slot")
        self.queue.write_buffer(self.glab_buf, 0, a)
        if not self.glog:
            self.glog = 1
            self._write_ch()

    def read_guild_totals(self):
        """F3-lite: (food, harm, deaths) per label 0..4 since the last call, three int64 arrays of 5; zeroes them."""
        raw = self.device.queue.read_buffer(self.gt_buf)
        t = np.frombuffer(raw, dtype=np.uint64).astype(np.int64)
        self.queue.write_buffer(self.gt_buf, 0, np.zeros(15, np.uint64))
        return t[0:5].copy(), t[5:10].copy(), t[10:15].copy()

    def genome(self):
        """Spec CH1: raw chemistry genome, uint32 (capacity, genome_words(F)); ValueError when chemistry is off."""
        if not self.chem_on:
            raise ValueError("chemistry is off in this world")
        raw = self.device.queue.read_buffer(self.gene_buf)
        return np.frombuffer(raw, dtype=np.uint32).reshape(self.p.capacity, self.gwords).copy()

    def set_genome(self, arr):
        """Spec CH1: overwrite every slot's raw genome; arr must be (capacity, genome_words(F))."""
        if not self.chem_on:
            raise ValueError("chemistry is off in this world")
        a = np.ascontiguousarray(np.asarray(arr), dtype=np.uint32)
        assert a.shape == (self.p.capacity, self.gwords)
        self.queue.write_buffer(self.gene_buf, 0, a)

    def genes(self):
        """Spec CH1: gains, int32 (capacity, F); all zeros when chemistry is off."""
        if not self.chem_on:
            return np.zeros((self.p.capacity, self.p.F), dtype=np.int32)
        return cw.unpack(self.genome()[:, :cw.words(self.p.F)], self.p.F)

    def set_genes(self, g):
        """Spec CH1: write ONLY the gains words of every slot (reserved words kept)."""
        gm = self.genome()
        gm[:, :cw.words(self.p.F)] = cw.pack(np.asarray(g))
        self.set_genome(gm)

    def total(self):
        return self._total

    def n_alive(self):
        return int(np.count_nonzero(self.get_parts()[wc.ROW_ALIVE] == 1))

    def last_outputs(self):
        """Spec v0.5 V5D3: a copy of the LAST step's think outputs, shape (capacity, 8), int32.
        None when brains are off."""
        if self.brains is None:
            return None
        raw = self.device.queue.read_buffer(self.brains.OUT)
        return np.frombuffer(raw, dtype=np.int32).reshape(self.p.capacity, 8).copy()

    def step(self):
        total_before = self._total

        # ---- steps 1-3: FIELD (sun, diffuse, decay)
        t = self.t
        Lf = self.fld.step(t, self.K)
        Fo = self.forest.read_totals() if self.forest is not None else None   # spec FC
        key = fc.step_key(self.p.seed, t)
        self._write_pstep(key, t)
        if self.brains is not None:
            self.brains.prepare_think_all()

        enc = self.device.create_command_encoder()
        enc.clear_buffer(self.ptot_buf)
        bg = self.bg[self.fld.cur]  # the field buffer that is CURRENT after fld.step()
        cp = enc.begin_compute_pass()

        def pg(name):
            cp.set_pipeline(self.pipe[name])
            cp.set_bind_group(0, bg)
            cp.dispatch_workgroups(self.pgx, self.pgy, 1)

        pg("p_demand")
        pg("p_grant")
        pg("p_apply")
        pg("p_write")
        if self.brains is not None:   # spec v0.5: senses, then every slot thinks, before anyone moves
            pg("b_senses")
            self.brains.think_all_pass(cp)
        pg("p_move_death")
        pg("s_local")
        cp.set_pipeline(self.pipe["s_blocks"])
        cp.set_bind_group(0, bg)
        cp.dispatch_workgroups(1, 1, 1)
        pg("s_scatter")
        pg("s_birth")
        pg("sum_parts")
        cp.set_pipeline(self.pipe["sum_field"])
        cp.set_bind_group(0, bg)
        cp.dispatch_workgroups(self.cgx, self.cgy, 1)

        cp.end()
        self.device.queue.submit([enc.finish()])

        pt = np.frombuffer(self.device.queue.read_buffer(self.ptot_buf), dtype=np.uint64)
        absorbed, written, metabolism, detritus, deaths, births, field_sum, parts_sum, \
            n_alive, ov, _ns, _nf, poisoned, births_a, births_b, harm, toxused, made, tolcost = [int(x) for x in pt]

        if self.blog and births > 0:   # spec BP-RUN: this step's (child, parent) slot pairs
            braw = self.device.queue.read_buffer(self.bbufs[2], 0, 8 * births)
            self.last_births = np.frombuffer(braw, np.uint32).reshape(births, 2).astype(np.int64)
        elif self.blog:
            self.last_births = np.zeros((0, 2), np.int64)

        if self.brains is not None and births > 0:   # spec v0.5 D6: children get their parent's brain, mutated
            if self.undo is not None:   # spec v0.5 V5D2: the OLD brain of every child, read just before the overwrite
                slots = self.brains.listed_children(births)
                self.undo.append((t, slots, self.brains.get_rows_fast(slots)[0]))
            self.brains.mutate_listed(births, key, self.p.brain_rate16, self.p.brain_size)
        total_after = field_sum + parts_sum + (Fo["store"] if Fo is not None else 0)   # spec FC
        overflow = bool(Lf["overflow"]) or bool(ov != 0) or (Fo is not None and Fo["overflow"])   # spec FC
        if overflow and self.overflow_at is None:   # spec CF1 G1: latch the first one; rewind keeps it
            self.overflow_at = t
        self.t = t + 1
        self._total = total_after

        return {
            "t": t,
            "total_before": total_before,
            "sun_in": Lf["sunin"],
            "decay_out": Lf["decay"],
            "metabolism_out": metabolism,
            "total_after": total_after,
            "error": total_after - (total_before + Lf["sunin"] - Lf["decay"] - metabolism - poisoned
                                    - harm - toxused - made),   # spec PZ P5, spec SA M8
            "overflow": overflow,
            "absorbed": absorbed,
            "written": written,
            "detritus": detritus,
            "births": births,
            "deaths": deaths,
            "n_alive": n_alive,
            "n_split": _ns,   # spec LS1 F1: splitters this step; blocked births = max(0, n_split - n_free)
            "n_free": _nf,
            "poison_out": poisoned,   # spec PZ P5: energy destroyed by poison this step (in the ledger)
            "births_a": births_a,     # spec PZ P6: children with gain g2 > 0 (0 when chemistry is off)
            "births_b": births_b,     # spec PZ P6: children with gain g2 < 0
            "harm_out": harm,         # spec SA M8: energy creatures lost to toxin (in the ledger)
            "toxused_out": toxused,   # spec SA M8: toxin used up as it hurt (in the ledger)
            "made_out": made,         # spec SA M8: extra energy paid for writing toxin (in the ledger)
            "tolcost": tolcost,       # spec SA M5: tolerance running cost (report only: inside metabolism_out)
            "forest": Fo,   # spec FC (None when forests are off)
        }

    # ---------------------------------------------------------------- extras

    def headroom(self):
        """Spec CF1 G2: how far today's numbers are from the u32 limit = 2^32 / max(1, field max, living energy max).
        Reads the field and the creatures back (call it at most about once a second)."""
        P = self.get_parts()
        alive = P[gc.ROW_ALIVE] == 1
        emax = int(P[gc.ROW_E][alive].max()) if alive.any() else 0
        return float(2 ** 32) / max(1, int(self.get_field().max()), emax)

    def math_check(self, key):
        """Runs ONLY the math_check entry point; OVERWRITES the particle state."""
        self._write_pstep(key, 0)
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe["math_check"])
        cp.set_bind_group(0, self.bg[self.fld.cur])
        cp.dispatch_workgroups(self.pgx, self.pgy, 1)
        cp.end()
        self.device.queue.submit([enc.finish()])

        raw = self.device.queue.read_buffer(self.parts_buf)
        P = np.frombuffer(raw, dtype=np.uint32).reshape(self.p.NROWS, self.p.capacity)
        return (P[wc.ROW_PX].view(np.int32).copy(),
                P[wc.ROW_PY].copy(),
                P[wc.ROW_VX].copy())
