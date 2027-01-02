# globe_gpu.py -- the globe on the graphics card (SPEC-G1-globe.md 7a): field_globe.wgsl + particles_globe.wgsl.
# Assembled by Claude 12/9 from two proven pieces (FieldRig from test_field_globe.py, GpuWorld from world_gpu.py);
# adapted to the globe by the local team (Qwen4).
import dataclasses
import gc as pygc
import os

import numpy as np
import wgpu

import field_cpu as fc
import world_cpu as wc
import globe_geom as gg
import globe_cpu as gc
import brain
import brain_v2   # spec BV2 v2
import senses   # spec FP1 S1
import compass   # spec GLOBE-DIRECTIONS
import forest_world as fw   # spec FC
import tree_world   # the new trees (tree_rules 1)
import tree_ref
import chem_world as cw   # spec CH1
import clouds   # spec CLOUDS
import terrain   # spec TR1 (pack only; terrain never imports globe_gpu)

NO_FAMILY = 0xFFFFFFFF   # spec LS1 F1: family ID of an empty slot
SCR_SALT = 0x53435200   # spec BV2 v2 V6 donor salt (particles_globe.wgsl has the same constant)
BGENES = 10        # spec GENES: body genes per creature; gene g of slot i sits at i * 10 in bgene
BGENE_MS16 = 3277  # spec GENES: default mutation size of the body genes, 3277 / 65536 of a full step

PIPE_NAMES = ["p_demand", "p_grant", "p_apply", "p_write", "p_move_death", "s_local", "s_blocks",
              "s_scatter", "s_birth", "sum_parts", "sum_field", "math_check", "b_senses", "p_crowd",
              "sl_local", "sl_blocks", "sl_scatter", "b_scr_fill",   # spec BV2 v2 V6: the scrambled senses
              "b_flow", "b_flow2", "b_pull", "b_clear",   # spec BOND: flow, pull and letting go
              "c_in"]   # spec GLOBE-DIRECTIONS: c_in turns the sense pairs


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
        self.step_size = 48   # spec TR1: 3 int32, key, K lo/hi, ss16, then terr_on, add1, add3, pad, pad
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

        # spec TR1: the per-square terrain map (terrain.pack words); terr_on = 0 keeps today's behaviour.
        self.terr_buf = device.create_buffer(
            size=4 * S,
            usage=(wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
                   | wgpu.BufferUsage.COPY_DST),
        )
        self.queue.write_buffer(self.terr_buf, 0, np.zeros(S, np.uint32))
        self.terr_on = 0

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

        # spec CLOUDS A2, A4: the cloud table per square, the waves it is made from and the sine table
        self.cloud_buf = device.create_buffer(
            size=4 * S,
            usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST,
        )
        self.waves_size = 16 * clouds.WAVES + 16
        self.waves_buf = device.create_buffer(
            size=self.waves_size,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST,
        )
        self.sine_buf = device.create_buffer_with_data(data=clouds.SIN.astype(np.int32), usage=wgpu.BufferUsage.STORAGE)
        self.cloud_on = 0   # spec CLOUDS A3: the world sets it; self.p goes stale after put_settings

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

        self.pipe_cloud = device.create_compute_pipeline(   # spec CLOUDS A4
            layout="auto", compute={"module": module, "entry_point": "cloud_table"}
        )

        # Bind groups: EXACTLY the bindings each entry point uses,
        # one set per "which buffer is current" (A or B).
        def e(binding, buf, size):
            return {"binding": binding, "resource": {"buffer": buf, "offset": 0, "size": size}}

        self.bg_cloud = device.create_bind_group(
            layout=self.pipe_cloud.get_bind_group_layout(0), entries=[
                e(0, self.params_buf, self.params_size),
                e(7, self.nq_buf, nq_size),
                e(13, self.cloud_buf, 4 * S),
                e(14, self.waves_buf, self.waves_size),
                e(15, self.sine_buf, self.sine_buf.size),
            ])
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
                    e(12, self.terr_buf, 4 * S),   # spec TR1: the map, read only when terr_on != 0
                    e(13, self.cloud_buf, 4 * S),   # spec CLOUDS A5: read only when cloud_on != 0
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

    def set_terrain(self, packed):
        """spec TR1: put the terrain.pack words (uint32 (S,)) on the map buffer; None turns the map off."""
        if packed is None:
            self.terr_on = 0
            return
        packed = np.asarray(packed)
        if self.p.F != 4:
            raise ValueError("set_terrain needs F = 4")
        if packed.shape != (self.p.S,):
            raise ValueError("packed must have shape (S,)")
        if packed.dtype != np.uint32:
            raise ValueError("packed must be uint32")
        self.queue.write_buffer(self.terr_buf, 0, np.ascontiguousarray(packed, np.uint32))
        self.terr_on = 1

    def waves_bytes(self, kq, start, strength16):
        w = np.concatenate([kq, start[:, None]], axis=1).astype(np.int32)   # (24, 4): k, start
        return w.tobytes() + np.array([strength16, 0, 0, 0], np.uint32).tobytes()

    def make_clouds(self, kq, start, strength16):
        """spec CLOUDS A4: work the cloud table out on the card from clouds.words() and the sun's strength."""
        self.queue.write_buffer(self.waves_buf, 0, self.waves_bytes(kq, start, strength16))
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe_cloud)
        cp.set_bind_group(0, self.bg_cloud)
        cp.dispatch_workgroups(self.sgx, self.sgy, 1)
        cp.end()
        self.queue.submit([enc.finish()])

    def get_clouds(self):
        """spec CLOUDS A8: the table on the card, uint32 (S,)."""
        return np.frombuffer(self.queue.read_buffer(self.cloud_buf), np.uint32).copy()

    def _step_bytes(self, sx, sy, sz, key, K, add1=0, add3=0):
        # 48 bytes = 3 int32 then 9 uint32; K can exceed 32 bits in general.
        # word 6 = sun_split16 (spec BP-1 B0), word 7 = terr_on, words 8-9 = add1, add3 (spec TR1), word 10 = cloud_on.
        return (np.array([sx, sy, sz], np.int32).tobytes()
                + np.array([key, K & 0xFFFFFFFF, K >> 32, getattr(self.p, "sun_split16", 0),
                            self.terr_on, add1 & 0xFFFFFFFF, add3 & 0xFFFFFFFF, self.cloud_on, 0],
                           np.uint32).tobytes())

    def step(self, t, K, add1=0, add3=0):
        enc = self.device.create_command_encoder()
        self.encode(enc, t, K, add1, add3)
        self.device.queue.submit([enc.finish()])
        return self.totals_of(np.frombuffer(self.device.queue.read_buffer(self.totals_buf), dtype=np.uint64))

    def encode(self, enc, t, K, add1=0, add3=0):
        """The field's part of a step into the command encoder enc, which the caller sends off. The other field buffer is the
        current one from here on."""
        sx, sy, sz = gc.sun_vector(self.p, t)
        key = fc.step_key(self.p.seed, t)
        self.queue.write_buffer(
            self.step_buf, 0, self._step_bytes(sx, sy, sz, key, K, add1, add3))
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
        self.cur = 1 - c

    def totals_of(self, totals):
        return {
            "total": int(totals[0]),
            "decay": int(totals[1]),
            "sunin": int(totals[2]),
            "overflow": bool(totals[3] != 0),
        }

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
        pygc.collect()   # a dropped world hangs in a ring of references: give its graphics memory back before taking more
        if p.capacity % 2:   # Claude 12/27: 64-bit totals need it; an odd number broke the books on the first step
            raise ValueError("a world on the graphics card needs an even number of places, not %d" % p.capacity)
        self.p = p
        self.t = 0
        # cross() handles at most one cube edge per axis per round: keep moves and births under one face side
        assert p.vmax16 <= 65536, "globe needs vmax <= 1.0 square per step"
        assert (227077 * p.so16) >> 16 < p.L, "globe needs the largest birth offset below one face side"
        self.geom = (gg.build_geom(p.N, d16=p.d16, init_amount=p.field_init * p.Q) if geom is None else geom)
        self.K = gc.sun_K(p, self.geom)

        # ONE device for everything (never request a second adapter or device).
        self.fld = FieldRig(p, self.geom)
        self._cloud_key = None   # spec CLOUDS A3: what the table on the card was made for
        self.device = self.fld.device
        self.queue = self.fld.queue
        self.device_name = self.fld.device_name
        Trees = tree_world.TreeWorld if p.tree_rules else fw.ForestWorld
        self.forest = Trees(self.device, p, self.geom, self.fld) if p.forests else None   # spec FC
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

        self.pparams_size = 656   # spec LS1 B5: 28 u32; spec FP1 S1: + n_rows, 3 pad, 32 sense rows x vec4<u32>;
                                  # spec BV2 v2 V6: + scr + 3 alignment pads (36 u32 = 144 bytes + 512 rows)
        self.sense_rows, self.n_sense = senses.rows(p)   # spec FP1 S1 (a bad table raises ValueError here)
        # spec BV2 v2: which sense-table layers the GPU must fill (a 16-byte stand-in when unused)
        used_layers = (self.sense_rows[:self.n_sense, 0] >> 16) & 0xFF   # flags sit in bits 24..31
        self.use_crowd = bool(np.any(used_layers == senses.CROWD))
        self.use_trees = bool(np.any(used_layers == senses.TREES))
        self.crowd_buf = d.create_buffer(size=4 * p.S if self.use_crowd else 16, usage=st)
        self.trees_buf = d.create_buffer(size=4 * p.S if self.use_trees else 16, usage=st)
        if p.energy_cap != 0.0 and not 1.0 <= p.energy_cap <= 64.0:   # spec FP1 E1
            raise ValueError("energy_cap must be 0 (off) or 1..64 times split_at")
        self.ecap_q = round(p.energy_cap * p.split_q)
        if self.ecap_q >= 2 ** 32:
            raise ValueError("energy_cap x split_at is too large for a creature's 32-bit energy")
        self.pparams_buf = d.create_buffer(
            size=self.pparams_size,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST
                  | wgpu.BufferUsage.COPY_SRC)   # consult 22: read-back of the dial words

        self.pstep_size = 16
        self.pstep_buf = d.create_buffer(
            size=self.pstep_size,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)

        self.parts_size = 4 * p.NROWS * cap
        self.parts_buf = d.create_buffer(size=self.parts_size, usage=st)

        self.demand_size = 8 * self.n_cells
        self.demand_buf = d.create_buffer(size=self.demand_size, usage=st)

        self.ptot_size = 208   # spec PZ P5 + spec SA M8: + harm, toxused, made, tolcost; spec BV2 v2: + brainup;
                               # spec TR1: + sent1, sent3; spec BOND P7: + bmade, bdied, bsnap, bfull (4 x 8 bytes)
        self.ptot_buf = d.create_buffer(size=self.ptot_size, usage=st)

        self.scan_size = 8 * cap
        self.scan_buf = d.create_buffer(size=self.scan_size, usage=st)

        self.blocks_size = 8 * (self.n_blocks + 1)
        self.blocks_buf = d.create_buffer(size=self.blocks_size, usage=st)

        self.free_list_size = 4 * cap
        self.free_list_buf = d.create_buffer(size=self.free_list_size, usage=st)

        self.fam_size = 4 * cap   # spec LS1 F1: family ID per slot (always on; observation only)
        self.fam_buf = d.create_buffer(size=self.fam_size, usage=st)

        # spec BV2 v2 V6: the scrambled-senses control arm. The donor list, its count and the X scratch are
        # allocated only for a world that CAN scramble (brain_v2 1, on or off brain_scramble); every other world
        # gets 16-byte stand-ins that the (never dispatched) kernels are the only reader of.
        self.scr_ok = bool(p.brains and p.brain_v2)   # what a running world could switch on (set_brain_scramble)
        self.scr = bool(self.scr_ok and p.brain_scramble)
        self.think_living = self.scr_ok   # v2 brains: only the living think (False = every slot, as before; same world)
        self._living = None               # creatures alive when the next step starts; None = count them
        if self.scr_ok:
            self.slist_buf = d.create_buffer(size=4 * cap, usage=st)   # the living slots, ascending
            self.slistn_buf = d.create_buffer(size=16, usage=st)       # [0] = n_alive
            self.sx_buf = d.create_buffer(size=64 * cap * 4, usage=st)   # the X scratch (capacity, 64) u32
        else:
            self.slist_buf = d.create_buffer(size=16, usage=wgpu.BufferUsage.STORAGE)
            self.slistn_buf = d.create_buffer(size=16, usage=wgpu.BufferUsage.STORAGE)
            self.sx_buf = d.create_buffer(size=16, usage=wgpu.BufferUsage.STORAGE)

        # spec GLOBE-DIRECTIONS: the 168 edge-map numbers, then the compass table
        # (four i32 a square), in every world; no new binding for it.
        self.em_data = np.concatenate([
            np.ascontiguousarray(self.geom["EM"], dtype=np.int32).ravel(),
            compass.table(self.geom).ravel()])
        self.em_size = 4 * self.em_data.size
        self.em_buf = d.create_buffer_with_data(data=self.em_data, usage=wgpu.BufferUsage.STORAGE)
        # brains (spec v0.5): one i8 brain per slot on THIS device; small stand-in buffers when brains are off
        if p.brains:
            if p.brain_v2:   # spec BV2 v2: GpuBrainsV2 (I 64, HMAX 32, O 16); brain_H is then unused
                self.brains = brain_v2.GpuBrainsV2(cap, p.seed, device=d, h0=p.brain_h0,
                                                   rnd=p.brain_round, leak=p.brain_leak, rmul=p.brain_rmul,
                                                   gain100=p.brain_gain, r0=p.brain_r0, grow16=p.brain_grow16)
            else:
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
        if p.brains and p.brain_v2:   # spec BV2 v2: h per slot, written by think, read by p_move_death
            self.bhv_buf, self.bhv_size = self.brains.HV, self.brains.HV.size
        else:
            self.bhv_buf = d.create_buffer(size=16, usage=st)
            self.bhv_size = 16
        self._hr = None   # headroom(): made when first asked for
        self.undo = None   # spec v0.5 V5D2: off by default; a caller switches it on with world.undo = []
        self.follow = 0    # spec CT1 experiment hook (NOT a world option, NOT saved): see set_follow()
        # F3-lite (spec BP-1 v1.7, report only): guild label per slot + food / harm / deaths totals per label
        self.glog = 0
        self.glab_size = 8 * cap if p.bp_on else 16   # labels, then consult 23 headings; spec BV2 v2 job (g): labels also in bp_on brain worlds
        self.glab_buf = d.create_buffer(size=self.glab_size, usage=st)
        self.gt_buf = d.create_buffer(size=120, usage=st)
        # spec CH1: chemistry params (always) + genome buffer (real when chemistry is on, else a 16-byte stand-in)
        self.chem_on = p.chem_k != 0 or p.chem_preset != 0 or p.tox_on != 0   # spec SA: toxin worlds need the genome
        self.gwords = cw.genome_words(p.F) if self.chem_on else 0
        self.ch_buf = d.create_buffer(size=80, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        self._write_ch()
        self.gene_size = 4 * self.gwords * cap if self.chem_on else 16
        self.gene_buf = d.create_buffer(size=self.gene_size, usage=st)
        # spec GENES (G1, G6): 10 body genes per slot + the second ancestor label + the dials uniform;
        # 16-byte stand-ins (zero) until set_bgenes builds the real ones. Must exist before reset().
        self.bgene_seed = None   # None = genes off in this world
        self.bgene_ms16 = 0
        self.bgene_test16 = 0
        self._bg_real = False    # True once the bgene / line buffers are the real ones
        self.bgene_buf = d.create_buffer(size=16, usage=st)
        self.line_buf = d.create_buffer(size=16, usage=st)
        self.bgp_buf = d.create_buffer(size=32, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        # spec BOND (P1, P3, P4): bond table, pull and energy-flow scratch; 16-byte stand-ins (zero) until the
        # first set_bonds makes the real ones (24, 8 and 8 bytes a slot). Must exist before reset().
        self._bond_real = False
        self.bond_buf = d.create_buffer(size=16, usage=st)
        self.bpull_buf = d.create_buffer(size=16, usage=st)
        self.bflow_buf = d.create_buffer(size=16, usage=st)
        self.bond_on = False   # spec BOND: set_bonds switches on; reset() switches off
        self.bond_shut = False
        self._write_pparams()

        # Pipelines + explicit layout -------------------------------------
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "particles_globe.wgsl")
        with open(path, "r") as f:
            module = d.create_shader_module(code=f.read())

        entries = []
        need = 31   # spec CH1: storage bindings 2-8, 9-15, 17; F3-lite: + 18, 19; spec BV2 v2: + 20 (h per slot),
                    # + 21 (crowd per square) and 22 (forest cover per square) for the v2 sense table;
                    # + 23 (the living-slot donor list), 24 (its count) and 25 (the X scratch) for V6;
                    # spec GENES: + 26 (body genes per slot) and 27 (second ancestor label per slot), 28 (dials);
                    # spec BOND: + 29 (bond table), 30 (pull) and 31 (energy-flow scratch)
        n_st = sum(1 for b in range(need + 1) if b not in (0, 1, 16, 28))   # spec GENES: count storage buffers only
        lim = self.device.limits["max-storage-buffers-per-shader-stage"]
        assert lim >= n_st, "this GPU allows only " + str(lim) + " storage buffers per stage; this sim needs " + str(n_st)
        for b in range(need + 1):   # spec LS1 F1: + binding 14 (family IDs); spec FP1 S3: + 15 (sunlight per square)
            if b < 2 or b == 16 or b == 28:
                bt = wgpu.BufferBindingType.uniform   # 0, 1, 16 (CH) and 28 (spec GENES: BG dials)
            elif b in (9, 10, 15, 20, 22):
                bt = wgpu.BufferBindingType.read_only_storage   # nbr, em, bhv, trees: var<storage, read> in the shader
            else:
                bt = wgpu.BufferBindingType.storage
            entries.append({"binding": b, "visibility": wgpu.ShaderStage.COMPUTE,
                            "buffer": {"type": bt}})
        self.bgl = d.create_bind_group_layout(entries=entries)
        pl = d.create_pipeline_layout(bind_group_layouts=[self.bgl])

        self.pipe = {}
        for name in PIPE_NAMES:
            self.pipe[name] = d.create_compute_pipeline(
                layout=pl, compute={"module": module, "entry_point": name})

        self._make_bg()   # spec GENES: the bind groups are built by _make_bg so they can be rebuilt

        self.terrain = None   # spec TR1: packed map when set_terrain ran, None = today
        self.carry16 = 0      # spec TR1: share of ch1/ch3 waste carried, /65536 (0 = off = today)
        self.n_sink = 0       # spec TR1: number of sink squares (of the current map)
        self.pool1 = 0        # spec TR1: quanta of ch1 waste in the world pool (Python whole numbers)
        self.pool3 = 0        # spec TR1: quanta of ch3 waste in the world pool
        self._total = 0
        self.reset()

    # ---------------------------------------------------------------- helpers

    def _make_bg(self):
        """Build the two bind groups (double-buffered field) and store them in self.bg. spec GENES: bindings
        26-28 (body genes, second ancestor label, dials) are in there, so a world whose buffers were
        stand-ins can be rebuilt after set_bgenes made the real ones."""
        d = self.device
        p = self.p

        def e(b, buf, size):
            return {"binding": b, "resource": {"buffer": buf, "offset": 0, "size": size}}

        groups = []
        for c in range(2):
            groups.append(d.create_bind_group(layout=self.bgl, entries=[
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
                e(20, self.bhv_buf, self.bhv_size),   # spec BV2 v2: h per slot (read-only in the shader)
                e(21, self.crowd_buf, self.crowd_buf.size),   # spec BV2 v2: living creatures per square
                e(22, self.trees_buf, self.trees_buf.size),   # spec BV2 v2: forest cover per square (copied each step)
                e(23, self.slist_buf, self.slist_buf.size),   # spec BV2 v2 V6: the living-slot donor list
                e(24, self.slistn_buf, self.slistn_buf.size),   # spec BV2 v2 V6: its count n_alive
                e(25, self.sx_buf, self.sx_buf.size),   # spec BV2 v2 V6: the X scratch of the scrambled read
                e(26, self.bgene_buf, self.bgene_buf.size),   # spec GENES: ten body genes per slot
                e(27, self.line_buf, self.line_buf.size),   # spec GENES: second ancestor label per slot
                e(28, self.bgp_buf, 32),   # spec GENES: [on, ms16, test16, bonds, shut, three pads]
                e(29, self.bond_buf, self.bond_buf.size),   # spec BOND P1: bond table (cap, 6) u32
                e(30, self.bpull_buf, self.bpull_buf.size),   # spec BOND P4: pull (cap, 2) i32
                e(31, self.bflow_buf, self.bflow_buf.size),   # spec BOND P3: (before, after) per slot u32
            ]))
        self.bg = groups

    def _write_bgdials(self):
        """spec GENES: write the gene dials uniform (32 bytes, eight u32) from the current attributes; the
        spec BOND dials (bonds, shut) keep whatever the attributes hold."""
        self.queue.write_buffer(self.bgp_buf, 0, np.array(
            [1, self.bgene_ms16, self.bgene_test16, 1 if self.bond_on else 0,
             1 if self.bond_shut else 0, 0, 0, 0], dtype=np.uint32))

    def set_bgenes(self, seed, genes=None, line=None, ms16=BGENE_MS16, test16=0):
        """spec GENES (G1): switch the body genes on in a running world; changes no creature and no field value.
        seed: a whole number 0..2**32-1. ms16 / test16: 0..65536. genes None: start values for ALL slots from the
        seed alone (fc.pcg, the hash world_cpu uses); else uint32 (capacity, 10) up to 65536. line None: every
        slot's label = its own slot number; else uint32 (capacity,)."""
        if not isinstance(seed, int) or not 0 <= seed < 2 ** 32:
            raise ValueError(f"set_bgenes: seed must be 0..2**32-1, got {seed!r}")
        for name, v in (("ms16", ms16), ("test16", test16)):
            if not isinstance(v, int) or not 0 <= v <= 65536:
                raise ValueError(f"set_bgenes: {name} must be 0..65536, got {v!r}")
        if test16 and self.bond_on:   # spec BOND: gene 0 can't be *stay* and the test gene at once
            raise ValueError("set_bgenes: bonds are on in this world; they refuse the test gene")
        cap = self.p.capacity
        if not self._bg_real:   # spec GENES: the buffers are still the 16-byte stand-ins -- make the real ones
            st = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST | wgpu.BufferUsage.COPY_SRC
            self.bgene_buf = self.device.create_buffer(size=40 * cap, usage=st)
            self.line_buf = self.device.create_buffer(size=4 * cap, usage=st)
            self._bg_real = True
        if genes is None:   # spec GENES (G2): start values from the seed alone, pcg on uint32 arrays
            key = fc.step_key(seed, 0)
            slots = np.arange(cap, dtype=np.uint32)
            genes = np.empty((cap, BGENES), dtype=np.uint32)
            for g in range(BGENES):
                sub = fc.pcg(np.array([(key ^ (6100 + g)) & fc.M], dtype=np.uint32))[0]
                genes[:, g] = (fc.pcg(slots ^ sub) & 65535).astype(np.uint32)
        else:
            a = np.asarray(genes)
            if a.dtype != np.uint32 or a.shape != (cap, BGENES) or int(a.max(initial=0)) > 65536:
                raise ValueError(f"set_bgenes: genes must be uint32 ({cap}, {BGENES}) with values up to 65536")
            genes = np.ascontiguousarray(a)
        if line is None:   # spec GENES (G1): every slot starts its own label
            line = np.arange(cap, dtype=np.uint32)
        else:
            a = np.asarray(line)
            if a.dtype != np.uint32 or a.shape != (cap,):
                raise ValueError(f"set_bgenes: line must be uint32 ({cap},)")
            line = np.ascontiguousarray(a)
        self.bgene_seed = seed
        self.bgene_ms16 = ms16
        self.bgene_test16 = test16
        self.queue.write_buffer(self.bgene_buf, 0, genes)
        self.queue.write_buffer(self.line_buf, 0, line)
        self._write_bgdials()
        self._make_bg()

    def set_test_gene(self, test16):
        """spec GENES (G5): switch the test gene on or off in a running world; the world itself is untouched."""
        if self.bond_on:   # spec BOND: gene 0 can't be *stay* and the test gene at once
            raise ValueError("set_test_gene: bonds are on in this world")
        if self.bgene_seed is None:
            raise ValueError("set_test_gene: the body genes are off in this world")
        if not isinstance(test16, int) or not 0 <= test16 <= 65536:
            raise ValueError(f"set_test_gene: test16 must be 0..65536, got {test16!r}")
        self.bgene_test16 = test16
        self._write_bgdials()

    def bgenes(self):
        """spec GENES: a copy of every slot's ten body genes, uint32 (capacity, 10); ValueError when genes are off."""
        if self.bgene_seed is None:
            raise ValueError("the body genes are off in this world")
        raw = self.device.queue.read_buffer(self.bgene_buf)
        return np.frombuffer(raw, dtype=np.uint32).reshape(self.p.capacity, BGENES).copy()

    def line(self):
        """spec GENES: a copy of the second ancestor label of every slot, uint32 (capacity,); ValueError when off."""
        if self.bgene_seed is None:
            raise ValueError("the body genes are off in this world")
        raw = self.device.queue.read_buffer(self.line_buf)
        return np.frombuffer(raw, dtype=np.uint32).copy()

    def reset_line(self):
        """spec GENES (G4): every second ancestor label back to its own slot number; ValueError when genes are off."""
        if self.bgene_seed is None:
            raise ValueError("the body genes are off in this world")
        self.queue.write_buffer(self.line_buf, 0, np.arange(self.p.capacity, dtype=np.uint32))

    # ---------------------------------------------------------------- spec BOND

    def set_bonds(self, shut=False, table=None):
        """spec BOND: switch bonding on in a running world with genes; changes no creature, no gene and no
        field value. shut: 1 = the valves are shut, no energy flows. table None: nobody bonded, or, when bonds are
        already on, the bonds stay as they are; else uint32
        (capacity, 6), a partner slot per place with 0xFFFFFFFF for an empty one. A second call may change
        shut or the table."""
        if self.bgene_seed is None:
            raise ValueError("set_bonds: the body genes are off in this world")
        if self.bgene_test16 != 0:   # spec BOND: gene 0 can't be *stay* and the test gene at once
            raise ValueError("set_bonds: the test gene is on; bonds refuse the test gene")
        cap = self.p.capacity
        if table is None and self.bond_on:   # only the valves change
            data = None
        elif table is None:
            data = np.full((cap, 6), 0xFFFFFFFF, dtype=np.uint32)
        else:
            a = np.asarray(table)
            if a.dtype != np.uint32 or a.shape != (cap, 6):
                raise ValueError(f"set_bonds: table must be uint32 ({cap}, 6), got {a.dtype} {a.shape}")
            m = a != 0xFFFFFFFF   # the listed places
            if not bool(((a == 0xFFFFFFFF) | (a < np.uint32(cap))).all()):
                raise ValueError("set_bonds: a bond slot number is past the last slot")
            idx = np.arange(cap, dtype=np.uint32)[:, None]
            if bool((m & (a == idx)).any()):
                raise ValueError("set_bonds: a bond leads to the creature itself")
            srt = np.sort(a, axis=1)   # none-sorted last; equal non-NONE neighbours = a partner twice
            sm = srt != 0xFFFFFFFF
            if bool(((srt[:, 1:] == srt[:, :-1]) & sm[:, 1:] & sm[:, :-1]).any()):
                raise ValueError("set_bonds: a partner stands twice in one row")
            fi, fk = np.nonzero(m)
            fj = a[fi, fk].astype(np.int64)
            lo = np.minimum(fi, fj)   # each bond = two directed entries with the same (low, high) key
            hi = np.maximum(fi, fj)
            _k, counts = np.unique(lo.astype(np.int64) * (cap + 1) + hi, return_counts=True)
            if bool((counts != 2).any()):
                raise ValueError("set_bonds: a bond is not listed by both partners")
            P = self.get_parts()
            if not bool((P[gc.ROW_ALIVE][fj] == 1).all()):
                raise ValueError("set_bonds: a bond leads to a dead or empty slot")
            data = np.ascontiguousarray(a)
        if not self._bond_real:   # the buffers are still the 16-byte stand-ins -- make the real ones
            st = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST | wgpu.BufferUsage.COPY_SRC
            self.bond_buf = self.device.create_buffer(size=24 * cap, usage=st)
            self.bpull_buf = self.device.create_buffer(size=8 * cap, usage=st)
            self.bflow_buf = self.device.create_buffer(size=8 * cap, usage=st)
            self._bond_real = True
            self._make_bg()
        if data is not None:
            self.queue.write_buffer(self.bond_buf, 0, data)
        self.bond_on = True
        self.bond_shut = bool(shut)
        self._write_bgdials()

    def bonds(self):
        """spec BOND P1: a copy of the bond table, uint32 (capacity, 6); ValueError when bonds are off."""
        if not self.bond_on:
            raise ValueError("bonds are off in this world")
        raw = self.device.queue.read_buffer(self.bond_buf)
        return np.frombuffer(raw, dtype=np.uint32).reshape(self.p.capacity, 6).copy()

    def bond_debug(self):
        """spec BOND (the last step; only the rows of creatures alive then mean anything): (pull int32 (capacity, 2), energy before uint32 (capacity,),
        energy after uint32 (capacity,)); ValueError when bonds are off."""
        if not self.bond_on:
            raise ValueError("bonds are off in this world")
        cap = self.p.capacity
        pull = np.frombuffer(self.device.queue.read_buffer(self.bpull_buf), np.int32).reshape(cap, 2).copy()
        fb = np.frombuffer(self.device.queue.read_buffer(self.bflow_buf), np.uint32).reshape(cap, 2)
        return pull, fb[:, 0].copy(), fb[:, 1].copy()

    def set_spacing(self, n, r16=10923, touch_mode=1):
        """spec SPACING A10/B4: switch bodies taking up room on or off in a running world; changes no
        creature, no gene and no field value. n = small moves per step, 0 = off, 1 to 16; r16 = the
        body radius at one unit of energy, 0 to 10923, so bodies can grow slowly after switching on.
        Calling it again in a running world changes both numbers and nothing else. Refused together
        with the blind walk (brain_walk). While it is off, touch() is all 0 and the world is today's
        byte for byte: no spacing buffers are made until it is first switched on.
        touch_mode (spec SPACING C5): what rows 20..22 read -- 0 = nothing (numb), 1 = the creature's own
        touch (real), 2 = the touch of another living creature (borrowed)."""
        if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n <= 16:
            raise ValueError(f"set_spacing: n must be a whole number 0..16, got {n!r}")
        if isinstance(r16, bool) or not isinstance(r16, int) or not 0 <= r16 <= 10923:
            raise ValueError(f"set_spacing: r16 must be a whole number 0..10923, got {r16!r}")
        if isinstance(touch_mode, bool) or not isinstance(touch_mode, int) or touch_mode not in (0, 1, 2):
            raise ValueError(f"set_spacing: touch_mode must be 0, 1 or 2, got {touch_mode!r}")
        if n and self.p.brain_walk:
            raise ValueError("set_spacing: spacing refuses the blind walk (brain_walk is on)")
        fulls = senses.touch_fulls(self.p) if n and self.scr_ok else None   # spec SPACING C5: raises if a sense sits in 20..22
        was = getattr(self, "spacing", 0)
        if n and getattr(self, "_spacing", None) is None:
            if self.device.limits["max-storage-buffers-per-shader-stage"] < 12:
                raise ValueError("set_spacing: this graphics card allows too few tables at once (12 needed)")
            import spacing_gpu   # spec SPACING B1: its own buffers and bind group, made on first use
            self._spacing = spacing_gpu.Spacing(self)
        self.spacing = n
        self.body_r16 = r16
        if not n or not was:   # off, or turning on: touch stands at all 0 until a step with spacing
            if getattr(self, "_spacing", None) is not None:
                self._spacing.clear()
        self.touch_mode = touch_mode   # spec SPACING C5: the mode rows 20..22 read while spacing runs
        if self.scr_ok:   # spec SPACING C5: v2 brains only; row 21 while on, row 18 while off
            self.brains.n_ref = 21 if n else 18
            if n:
                self.touch_fulls = fulls
        # p_move_death reads the small-move count from the gene dials' pad2 word (spec SPACING A2);
        # step() writes the dials again each step, so set_bgenes / set_bonds cannot switch it off.
        self.queue.write_buffer(self.bgp_buf, 0, np.array(
            [1 if self.bgene_seed is not None else 0, self.bgene_ms16, self.bgene_test16,
             1 if self.bond_on else 0, 1 if self.bond_shut else 0, n, 0, 0], dtype=np.uint32))
        if was and not n:   # spec SPACING C5: spacing went off; _write_pparams clears the brains' inputs, rows 20..22 read 0
            self._write_pparams()

    def touch(self):
        """spec SPACING A7/B4: (capacity, 3) int32, tu, tv and press of the last step spacing ran;
        0 for the dead, the newborn and every slot not alive then, and all 0 while spacing is off."""
        if not getattr(self, "spacing", 0) or getattr(self, "_spacing", None) is None:
            return np.zeros((self.p.capacity, 3), np.int32)
        return self._spacing.touch()

    def set_touch(self, arr):
        """spec SPACING C5: put a whole touch table back (a save, a rewind); self.t must already be right."""
        if not getattr(self, "spacing", 0):
            raise ValueError("set_touch: spacing is off")
        if np.asarray(arr).shape != (self.p.capacity, 3):
            raise ValueError("set_touch: arr must be (capacity, 3)")
        self._spacing.set_touch(arr, self.t)

    def _write_pparams(self):
        p = self.p
        v2 = bool(p.brains and p.brain_v2)   # spec BV2 v2
        bo_n = 16 if v2 else 8   # spec BV2 v2: bout stride (16 for v2 brains, 8 otherwise)
        bc_u = (p.cb_q * p.brain_bc16) >> 16 if v2 else 0   # spec BV2 v2 (V11): upkeep per 4-unit block
        arr = np.array([p.N, p.F, p.capacity, p.S, self.n_blocks, self.pgx,
                        self.n_cells, self.cgx, p.L, p.ar16, p.wf16, p.tg16, p.vd16,
                        p.n16, p.vmax16, p.cm16, p.cb_q, p.death_q, p.split_q, p.ms16,
                        p.so16, 1 if p.brains else 0, p.push_q, int(p.brain_senses),
                        int(p.brain_noise), int(p.brain_const), int(p.sense_shift),   # spec LS1 B2/B4/B5
                        int(self.follow),   # spec CT1
                        self.n_sense, self.ecap_q, bo_n, bc_u,   # spec FP1 S1, E1; spec BV2 v2
                        int(p.brain_scramble) if self.scr_ok else 0, int(p.brain_pull),
                        int(p.brain_nogate),   # consult 22: scr, bpull, bngate
                        (int(p.brain_walk) << 24) | int(p.brain_walk_q)],   # consult 23
                       dtype=np.uint32)
        arr = np.concatenate([arr, self.sense_rows.ravel()])
        assert arr.nbytes == self.pparams_size
        self.queue.write_buffer(self.pparams_buf, 0, arr)
        if self.brains is not None:   # b_senses writes only the inputs that have a table row: the others are 0 from here
            enc = self.device.create_command_encoder()
            enc.clear_buffer(self.brains.X)
            self.queue.submit([enc.finish()])

    def _write_pstep(self, key, t):
        word = (getattr(self, "compass", 0) & 1) \
            | (2 if getattr(self, "compass", 0) and getattr(self, "spacing", 0) else 0)
        self.queue.write_buffer(self.pstep_buf, 0,
                                 np.array([key, t, self.carry16, word], dtype=np.uint32))

    def set_compass(self, on):
        """spec GLOBE-DIRECTIONS: brains sense and push in east and north instead of
        the face's (u, v). Only a plain True or False, or 1 or 0. On is refused
        without second-generation brains, with the blind walk on, or when the sense
        pairs are not pairs (senses.check_pairs). Changes no creature, gene or
        field value; off is today's world, byte for byte."""
        if on is True or (type(on) is int and on == 1):
            on = 1
        elif on is False or (type(on) is int and on == 0):
            on = 0
        else:
            raise ValueError(f"set_compass: on must be True or False, or 1 or 0, got {on!r}")
        if on:
            if not self.scr_ok:
                raise ValueError("set_compass: the compass needs second-generation brains")
            if self.p.brain_walk:
                raise ValueError("set_compass: the compass refuses the blind walk (brain_walk is on)")
            senses.check_pairs(self.p)
        self.compass = on

    def _recompute_total(self):
        self._living = None   # somebody wrote creatures: count again before the next think
        raw = self.device.queue.read_buffer(self.parts_buf)
        P = np.frombuffer(raw, dtype=np.uint32).reshape(self.p.NROWS, self.p.capacity)
        a = P[wc.ROW_ALIVE] == 1
        store = self.forest.store_total() if self.forest is not None else 0   # spec FC
        return (int(self.fld.get_field().sum(dtype=np.uint64))
                + int(P[wc.ROW_E][a].sum(dtype=np.uint64))
                + store + self.pool1 + self.pool3)   # spec TR1: the pools hold energy of this world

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
        self.pool1 = 0   # spec TR1: a new world starts with empty pools
        self.pool3 = 0
        self.bgene_seed = None   # spec GENES (G6): a new world / a load starts without genes (the buffers may stay)
        self.bgene_ms16 = 0
        self.bgene_test16 = 0
        self.bond_on = False   # spec BOND: a new world / a load starts with bonds off
        self.bond_shut = False
        self.compass = 0   # spec GLOBE-DIRECTIONS: a new world / a load starts with the compass off
        was_sp = getattr(self, "spacing", 0)   # spec SPACING C5: remember whether spacing was on before switching it off
        self.spacing = 0   # spec SPACING A10: a new world / a load starts with spacing off, as with ties
        self.body_r16 = 10923
        self.touch_mode = 1   # spec SPACING C5: reset puts the touch mode back to the creature's own touch
        if self.scr_ok:   # spec SPACING C5: v2 worlds only; row 18 (no touch rows) reads again
            self.brains.n_ref = 18
        if getattr(self, "_spacing", None) is not None:
            self._spacing.clear()
        self.queue.write_buffer(self.bgp_buf, 0, np.zeros(8, dtype=np.uint32))
        self._total = self._recompute_total()
        if was_sp:   # spec SPACING C5: clears the brains' inputs, so rows 20..22 read 0 again
            self._write_pparams()

    def set_parts(self, arr):
        data = np.ascontiguousarray(np.asarray(arr), dtype=np.uint32)
        self.queue.write_buffer(self.parts_buf, 0, data)
        self._total = self._recompute_total()
        if getattr(self, "_spacing", None) is not None:
            self._spacing.clear()   # spec SPACING A7: these creatures have felt nothing yet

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
        if self.p.tree_rules:
            raise ValueError("this world has the new trees: use set_tree_tables")
        self.forest.set_state(cover, soil, store, tick_no)
        self._total = self._recompute_total()

    def tree_tables(self):
        """Every table of the new trees that lasts (tree_world.STATE), or None in a world without them."""
        return self.forest.tables() if self.p.tree_rules else None

    def set_tree_tables(self, d):
        """Put tree_tables() of the same world back."""
        if not self.p.tree_rules:
            raise ValueError("this world has today's trees")
        self.forest.put_tables(d)
        self._total = self._recompute_total()

    def set_ground_shade(self, on):
        """A switch for a running world: do trees take half the light of the open ground in their shadow?"""
        if not self.p.tree_rules:
            raise ValueError("ground shade needs the new trees")
        self.put_settings(dataclasses.replace(self.p, tree_ground_shade=int(bool(on))))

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
        if self.p.tree_rules:
            tree_ref.light_fits(self.p, int(a.max()))                  # refuses a sun too strong for the new trees
        self.queue.write_buffer(self.fld.mult_buf, 0, np.ascontiguousarray(a, np.uint32))

    def _fresh_clouds(self):
        """spec CLOUDS A3: the table on the card belongs to the settings and the update of the current step. Asked before every
        step and every read, so a switch, a load or a rewind needs no code of its own."""
        p = self.p
        self.fld.cloud_on = 1 if p.clouds else 0
        if not p.clouds:
            return
        tick = 0 if p.clouds == clouds.FROZEN else self.t // clouds.TICK
        key = (p.clouds, p.cloud_seed, p.cloud_strength16, tick)
        if key != self._cloud_key:
            self.fld.make_clouds(*clouds.words(p.cloud_seed, p.clouds, self.t, p.day_steps), p.cloud_strength16)
            self._cloud_key = key

    def set_clouds(self, mode, seed=None, strength16=None):
        """spec CLOUDS A8: 0 off, 1 drifting, 2 frozen, from the next step on. Off keeps the seed and the strength."""
        self.p = gc.clouds_settings(self, mode, seed, strength16)

    def cloud_table(self):
        """spec CLOUDS A8: what the light of each square is multiplied by at the current step, /65536, uint32 (S,)."""
        if not self.p.clouds:
            return np.full(self.p.S, 65536, np.uint32)
        self._fresh_clouds()
        return self.fld.get_clouds()

    def set_terrain(self, terr, carry16):
        """Spec TR1: switch a RUNNING world onto the per-square map, like set_bp_dials. terr = a dict of
        terrain.build / terrain.flat (kind, light, split, sink). It changes no creature and no field value:
        the pools keep their values."""
        p = self.p
        if p.bp_on != 1:
            raise ValueError("set_terrain needs a bp_on world")
        if p.sun_split16 <= 0:
            raise ValueError("set_terrain needs sun_split16 > 0")
        if p.F != 4:
            raise ValueError("set_terrain needs F = 4")
        if not (isinstance(carry16, int) and 0 <= carry16 <= 65536):
            raise ValueError(f"carry16 must be 0..65536, got {carry16}")
        for name in ("light", "split", "sink"):
            arr = np.asarray(terr[name])
            if arr.shape != (p.S,):
                raise ValueError(f"set_terrain: {name} must have shape ({p.S},), got {arr.shape}")
        kind = np.asarray(terr["kind"])
        if kind.shape != (p.S,):
            raise ValueError(f"set_terrain: kind must have shape ({p.S},), got {kind.shape}")
        n_sink = int(np.count_nonzero(np.asarray(terr["sink"]) == 1))
        if n_sink <= 0:
            raise ValueError("set_terrain needs at least one sink square")
        packed = terrain.pack(terr["split"], terr["sink"], kind)
        self.terrain = np.ascontiguousarray(packed, dtype=np.uint32)
        self.carry16 = int(carry16)
        self.n_sink = n_sink
        self.fld.set_terrain(self.terrain)
        self.set_light_mult(terr["light"])
        if self.forest is not None:   # spec TR1 dark hook: the lowland squares get no trees' own light
            self.forest.set_dark(np.asarray(terr["light"]) == 0)

    def clear_terrain(self):
        """spec REWIND R1/R3: the opposite of set_terrain -- a world WITHOUT a map goes back to no map at
        all: the map off, the carry share off, the sinks gone, the sunlight back to all 65536, the trees no
        longer darkened by the lowlands."""
        self.terrain = None
        self.carry16 = 0
        self.n_sink = 0
        self.fld.set_terrain(None)
        self.set_light_mult(np.full(self.p.S, 65536, np.uint32))
        if self.forest is not None:   # spec TR1 dark hook: restore the trees' own light
            self.forest.set_dark(None)

    def put_settings(self, p):
        """spec REWIND R3: give a RUNNING world the settings object of an EARLIER moment of the SAME world.
        Nothing when p already is self.p. Only the switch fields listed below may differ; any other
        difference (a dataclass field with init) is an error."""
        if p is self.p:
            return
        allowed = {"bp_link", "bp_hz16", "bp_noimm", "mut_sigma", "brain_scramble", "brain_pull",
                   "brain_nogate", "brain_grow16", "brain_bc16", "brain_walk", "brain_walk_q",
                   "clouds", "cloud_seed", "cloud_strength16", "tree_ground_shade"}   # spec CLOUDS A1: luck is not a switch
        for f in dataclasses.fields(self.p):
            if f.init and getattr(self.p, f.name) != getattr(p, f.name) and f.name not in allowed:
                raise ValueError("put_settings: " + f.name + " differs; it is not a switch (spec REWIND R3)")
        self.p = p
        if p.tree_rules:
            self.forest.n.ground_shade = p.tree_ground_shade
        self.scr = bool(self.scr_ok and p.brain_scramble)   # spec BV2 v2 V6: as set_brain_scramble does
        if self.brains is not None and self.p.brain_v2:   # spec BV2 V11: the kernel reads the object's field
            self.brains.grow16 = p.brain_grow16
        self._write_ch()
        self._write_pparams()

    def slot_words(self):
        """spec REWIND R2: the guild labels then the blind-walk headings of every slot as uint32
        (2 * capacity,), or None when this world has no labels (glab_size 16 = the stand-in buffer)."""
        if self.glab_size == 16:
            return None
        raw = self.device.queue.read_buffer(self.glab_buf, 0, self.glab_size)
        return np.frombuffer(raw, np.uint32).copy()

    def put_slot_words(self, arr, glog):
        """spec REWIND R2: put guild labels and blind-walk headings back, and the per-guild totals on or
        off (glog), exactly as set_guild_labels / set_brain_walk leave them."""
        a = np.ascontiguousarray(np.asarray(arr), np.uint32)
        if a.shape != (2 * self.p.capacity,):
            raise ValueError("put_slot_words: need one word per slot for each of the two halves")
        self.queue.write_buffer(self.glab_buf, 0, a)
        self.glog = int(glog)
        self._write_ch()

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
        """Spec v0.5 V5D3 / spec BV2 v2: a copy of the LAST step's think outputs, shape (capacity, 16) for v2
        brains, (capacity, 8) otherwise; None when brains are off. The brain's own numbers: with the
        compass on, outputs 0 and 1 are east and north (spec GLOBE-DIRECTIONS)."""
        if self.brains is None:
            return None
        o = 16 if self.p.brain_v2 else 8   # spec BV2 v2: O = 16
        raw = self.device.queue.read_buffer(self.brains.OUT)
        return np.frombuffer(raw, dtype=np.int32).reshape(self.p.capacity, o).copy()

    def set_brain_scramble(self, on):
        """Spec BV2 v2 V6 [R8] (job h, the day-0 branch): switch the scrambled-senses control arm of a RUNNING
        world. Writes the param (GlobeParams checks it) and the shader uniform; the world itself is untouched.
        1 needs a brain_v2 world (the donor list and the X scratch belong to that world's X buffer)."""
        on = int(bool(on))
        if on and not self.scr_ok:
            raise ValueError("set_brain_scramble(1) needs a brain_v2 world")
        self.p = dataclasses.replace(self.p, brain_scramble=on)
        self.scr = bool(self.scr_ok and self.p.brain_scramble)
        self._write_pparams()

    def set_brain_dials(self, pull, nogate):
        """Consult 22: switch the F5 brain dials of a RUNNING world. Writes the params (GlobeParams
        checks them) and the shader uniform; the world itself is untouched. A 1 needs brains 1."""
        pull = int(bool(pull))
        nogate = int(bool(nogate))
        if (pull or nogate) and not self.p.brains:
            raise ValueError("set_brain_dials(1, ...) needs a brains world")
        self.p = dataclasses.replace(self.p, brain_pull=pull, brain_nogate=nogate)
        self._write_pparams()

    def set_brain_size(self, grow16, bc16):
        """BV2-S (spec BV2 V11): switch evolvable brain size of a RUNNING brain_v2 world: grow16 = the grow (and the
        shrink) chance per birth of 65536, bc16 = the upkeep dial. 0, 0 = fixed sizes, no upkeep (F5)."""
        if self.brains is None or not self.p.brain_v2:
            raise ValueError("set_brain_size needs a brain_v2 world")
        self.p = dataclasses.replace(self.p, brain_grow16=int(grow16), brain_bc16=int(bc16))
        self.brains.grow16 = self.p.brain_grow16
        self._write_pparams()

    def think_sizes(self):
        """The active width h of every slot as of its last think (0 or an old value for a slot that never thought, so
        a creature born in the last step reads wrong: leave this step's children out)."""
        return np.frombuffer(self.device.queue.read_buffer(self.brains.HV), np.uint32).astype(np.int32)

    def set_brain_walk(self, mode, q=0):
        """Consult 23: replace the brain push of a RUNNING bp_on brain world by a blind walk of push size q (1/65536
        square per step): 1 = a fixed random heading per creature (drawn on its first step), 2 = a fresh heading
        every step, 0 = the brain push again. The brains still think and choose when to split. Forgets old headings."""
        if int(mode) != 0 and getattr(self, "compass", 0):
            raise ValueError("set_brain_walk: the blind walk refuses the compass (compass is on)")
        self.p = dataclasses.replace(self.p, brain_walk=int(mode), brain_walk_q=int(q))
        if self.p.brain_walk:
            self.queue.write_buffer(self.glab_buf, 4 * self.p.capacity, np.zeros(self.p.capacity, np.uint32))
        self._write_pparams()

    def walk_headings(self):
        """Consult 23 (tests): the raw heading word of every slot (0 = not drawn yet)."""
        cap = self.p.capacity
        return np.frombuffer(self.device.queue.read_buffer(self.glab_buf, 4 * cap, 4 * cap), np.uint32).copy()

    def read_senses(self, scrambled=False):
        """spec BV2 v2 job (e): run ONLY the crowd pass (if the table uses layer 35) + the forest-cover copy
        (if it uses layer 34) + b_senses on the CURRENT state -- no time step, no other change -- and return
        the X buffer (capacity, 64) int32. Brains must be on (X is the brains' input buffer). This does NOT
        refresh lt: the sunlight row reads lt as of the last step (or of construction). PStep is written with
        the CURRENT world.t first, so a donor hash in a scramble pass sees the same t the CPU computes with.

        scrambled=True (spec BV2 v2 V6) ALSO runs the donor list (a) + the X scratch (b) and returns X'; the
        brains' X buffer itself is left holding X'. It works in any brain_v2 world, on or off brain_scramble."""
        if self.brains is None:
            raise ValueError("read_senses needs brains switched on (X is the brains' input buffer)")
        if scrambled and not self.scr_ok:
            raise ValueError("read_senses(scrambled=True) needs a brain_v2 world (spec BV2 v2 V6)")
        self._write_pstep(fc.step_key(self.p.seed ^ self.p.luck, self.t), self.t)   # spec BV2 v2 V6: t of the current world
        enc = self.device.create_command_encoder()
        bg = self.bg[self.fld.cur]
        if self.use_crowd:
            enc.clear_buffer(self.crowd_buf)
        if self.use_trees and self.forest is not None:
            enc.copy_buffer_to_buffer(self.forest.rig.cover[self.forest.rig.cur], 0,
                                      self.trees_buf, 0, 4 * self.p.S)
        cp = enc.begin_compute_pass()
        if self.use_crowd:
            cp.set_pipeline(self.pipe["p_crowd"])
            cp.set_bind_group(0, bg)
            cp.dispatch_workgroups(self.pgx, self.pgy, 1)
        cp.set_pipeline(self.pipe["b_senses"])
        cp.set_bind_group(0, bg)
        cp.dispatch_workgroups(self.pgx, self.pgy, 1)
        cp.end()
        if scrambled:
            self._scr_pass(enc, bg)   # a copy pass, then the scratch is copied back over X
        if getattr(self, "spacing", 0) and self.scr_ok:   # spec SPACING C5b: shows what the next step will read
            cp = enc.begin_compute_pass()
            cp.set_pipeline(self.pipe["sl_local"])
            cp.set_bind_group(0, bg)
            cp.dispatch_workgroups(self.pgx, self.pgy, 1)
            cp.set_pipeline(self.pipe["sl_blocks"])
            cp.set_bind_group(0, bg)
            cp.dispatch_workgroups(1, 1, 1)
            cp.set_pipeline(self.pipe["sl_scatter"])
            cp.set_bind_group(0, bg)
            cp.dispatch_workgroups(self.pgx, self.pgy, 1)
            self._spacing.sense(cp, self.t, self.touch_mode, self.touch_fulls)
            if getattr(self, "compass", 0):   # spec GLOBE-DIRECTIONS: shows what the next step will read
                cp.set_pipeline(self.pipe["c_in"])
                cp.set_bind_group(0, bg)
                cp.dispatch_workgroups(self.pgx, self.pgy, 1)
            cp.end()
        elif getattr(self, "compass", 0):
            cp = enc.begin_compute_pass()
            cp.set_pipeline(self.pipe["c_in"])
            cp.set_bind_group(0, bg)
            cp.dispatch_workgroups(self.pgx, self.pgy, 1)
            cp.end()
        self.device.queue.submit([enc.finish()])
        raw = self.device.queue.read_buffer(self.brains.X)
        return np.frombuffer(raw, np.int32).reshape(self.p.capacity, 64).copy()

    def _scr_pass(self, enc, bg):
        """spec BV2 v2 V6 (a)+(b): sl_local, sl_blocks and sl_scatter build LIST (the living slots, ascending)
        and n_alive in the style of the births free_list, then b_scr_fill writes the donor rows into the X
        scratch sx; the caller copies sx over the brains' X, so every donor is read UNscrambled. b_senses has
        already run on this state and PS.t already holds this step's t."""
        cp = enc.begin_compute_pass()
        for name in ("sl_local", "sl_blocks", "sl_scatter", "b_scr_fill"):
            cp.set_pipeline(self.pipe[name])
            cp.set_bind_group(0, bg)
            if name == "sl_blocks":   # ONE workgroup, as s_blocks does
                cp.dispatch_workgroups(1, 1, 1)
            else:
                cp.dispatch_workgroups(self.pgx, self.pgy, 1)
        cp.end()
        enc.copy_buffer_to_buffer(self.sx_buf, 0, self.brains.X, 0, self.sx_buf.size)

    def last_scramble_debug(self):
        """Spec BV2 v2 V6 (the test only): (LIST[:n_alive], n_alive) of the LAST scramble pass, i.e. the living
        slots in ascending order and how many there are. Never called by the world itself."""
        if not self.scr_ok:
            raise ValueError("last_scramble_debug needs a brain_v2 world")
        n = int(np.frombuffer(self.device.queue.read_buffer(self.slistn_buf, 0, 4), np.uint32)[0])
        lst = (np.zeros(0, np.uint32) if n == 0 else
               np.frombuffer(self.device.queue.read_buffer(self.slist_buf, 0, 4 * n), np.uint32).copy())
        return lst, n

    def _send_and_read(self, enc, bufs):
        """Send the work in enc and wait for it once -> the contents of these small buffers after it, each as uint64."""
        size = sum(b.size for b in bufs)
        if getattr(self, "count_buf", None) is None or self.count_buf.size != size:
            self.count_buf = self.device.create_buffer(size=size, usage=wgpu.BufferUsage.COPY_DST | wgpu.BufferUsage.MAP_READ)
        at = 0
        for b in bufs:
            enc.copy_buffer_to_buffer(b, 0, self.count_buf, at, b.size)
            at += b.size
        self.device.queue.submit([enc.finish()])
        self.count_buf.map_sync("READ")
        try:
            raw = np.frombuffer(bytes(self.count_buf.read_mapped()), np.uint64)
        finally:
            self.count_buf.unmap()
        out, at = [], 0
        for b in bufs:
            out.append(raw[at:at + b.size // 8])
            at += b.size // 8
        return out

    def step(self):
        if getattr(self, "compass", 0) and self.p.brain_walk:
            raise ValueError("step: the compass refuses the blind walk (brain_walk is on)")
        if getattr(self, "spacing", 0):
            if self.p.brain_walk:   # spec SPACING A10: refused together with the blind walk
                raise ValueError("step: spacing refuses the blind walk (brain_walk is on)")
            # spec SPACING A2: p_move_death's branch reads the small-move count from pad2; write the
            # dials as they stand now, in case set_bgenes / set_bonds rewrote them since set_spacing.
            self.queue.write_buffer(self.bgp_buf, 0, np.array(
                [1 if self.bgene_seed is not None else 0, self.bgene_ms16, self.bgene_test16,
                 1 if self.bond_on else 0, 1 if self.bond_shut else 0, self.spacing, 0, 0],
                dtype=np.uint32))
        total_before = self._total

        # ---- steps 1-3: FIELD (sun, diffuse, decay)
        t = self.t
        add1 = add3 = 0   # spec TR1: the pools feed the sink squares this step (lands there one step later)
        if self.terrain is not None:
            add1 = self.pool1 // self.n_sink
            add3 = self.pool3 // self.n_sink
            if add1 >= 2 ** 32 or add3 >= 2 ** 32:
                raise OverflowError("spec TR1: a pool add of this size does not fit one u32")
            self.pool1 -= add1 * self.n_sink
            self.pool3 -= add3 * self.n_sink
        self._fresh_clouds()   # spec CLOUDS A3
        # The whole step is one list of work for the card, sent once, and its counts come back in one piece at the end: every
        # extra sending and waiting leaves the card idle. Nothing the host writes for the creatures is read by the field or the trees.
        enc = self.device.create_command_encoder()
        self.fld.encode(enc, t, self.K, add1, add3)
        key = fc.step_key(self.p.seed ^ self.p.luck, t)   # spec CLOUDS A10: luck = other dice for the creatures only
        self._write_pstep(key, t)
        if self.brains is not None:
            if self.think_living:
                if self._living is None:
                    self._living = self.n_alive()
                self.brains.prepare_think_all(self._living)
            else:
                self.brains.prepare_think_all()

        enc.clear_buffer(self.ptot_buf)
        if self.use_crowd:   # spec BV2 v2: the crowd pass starts from zero (p_crowd adds the living slots)
            enc.clear_buffer(self.crowd_buf)
        if self.use_trees and self.forest is not None:   # spec BV2 v2: this step's forest cover (layer 34)
            enc.copy_buffer_to_buffer(self.forest.rig.cover[self.forest.rig.cur], 0,
                                      self.trees_buf, 0, 4 * self.p.S)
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
        if self.bond_on:   # spec BOND P3: the energy flow, from ONE snapshot after p_write
            pg("b_flow")
            pg("b_flow2")
        if self.use_crowd:   # spec BV2 v2: the per-square living-creature count (layer 35), then senses
            pg("p_crowd")
        if self.brains is not None:   # spec v0.5: senses, then every slot thinks, before anyone moves
            pg("b_senses")
            if self.scr:   # spec BV2 v2 V6: after b_senses, before the think -- the donor list + the X scratch
                cp.end()
                self._scr_pass(enc, bg)   # sl_local, sl_blocks, sl_scatter, b_scr_fill, then sx over X
                cp = enc.begin_compute_pass()
            # spec SPACING C5b: borrowed touch (mode 2) reads the list, so this branch must run when spacing is on with mode 2
            elif self.think_living or (getattr(self, "spacing", 0) and self.scr_ok and self.touch_mode == 2):   # living list, spec SPACING C5b
                pg("sl_local")
                cp.set_pipeline(self.pipe["sl_blocks"])
                cp.set_bind_group(0, bg)
                cp.dispatch_workgroups(1, 1, 1)
                pg("sl_scatter")
            if getattr(self, "spacing", 0) and self.scr_ok:   # spec SPACING C5b: step-before touch (add() runs later)
                self._spacing.sense(cp, t, self.touch_mode, self.touch_fulls)
            if getattr(self, "compass", 0):   # spec GLOBE-DIRECTIONS: after the scrambled senses and touch, before the think
                pg("c_in")
            self.brains.think_all_pass(cp)
        if self.bond_on:   # spec BOND P4: the pull, from the positions and speeds before anyone moves
            pg("b_pull")
        pg("p_move_death")
        if getattr(self, "spacing", 0):   # spec SPACING A3-A6: small moves and making room, then ties let go
            cp = self._spacing.add(enc, cp, t, self.spacing, self.body_r16)
        if self.bond_on:   # spec BOND P5: letting go, with the new positions, before births
            pg("b_clear")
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
        counts = [self.fld.totals_buf, self.ptot_buf] + ([self.forest.totals] if self.forest is not None else [])
        raw = self._send_and_read(enc, counts)
        Lf = self.fld.totals_of(raw[0])
        Fo = self.forest.totals_of(raw[2]) if self.forest is not None else None   # spec FC
        pt = raw[1]
        absorbed, written, metabolism, detritus, deaths, births, field_sum, parts_sum, \
            n_alive, ov, _ns, _nf, poisoned, births_a, births_b, harm, toxused, made, tolcost, brainup, \
            sent1, sent3, bmade, bdied, bsnap, bfull = [int(x) for x in pt]   # spec BV2 v2: brainup; spec TR1:
            # sent1, sent3; spec BOND P7: bmade, bdied, bsnap, bfull at the end
        if self.terrain is not None:   # spec TR1: this step's carry lands in the pools
            self.pool1 += sent1
            self.pool3 += sent3

        if self.blog and births > 0:   # spec BP-RUN: this step's (child, parent) slot pairs
            braw = self.device.queue.read_buffer(self.bbufs[2], 0, 8 * births)
            self.last_births = np.frombuffer(braw, np.uint32).reshape(births, 2).astype(np.int64)
        elif self.blog:
            self.last_births = np.zeros((0, 2), np.int64)

        if self.brains is not None and births > 0:   # spec v0.5 D6: children get their parent's brain, mutated
            if self.undo is not None:   # spec v0.5 V5D2: the OLD brain of every child, read just before the overwrite
                if hasattr(self.undo, "record"):   # JOB-009: copied on the card, nothing read back
                    self.undo.record(self.brains, births, t)
                else:
                    slots = self.brains.listed_children(births)
                    if hasattr(self.undo, "want"):   # spec REWIND R5: only the slots this log has not seen yet
                        slots = self.undo.want(slots)
                    if slots.size > 0:   # spec REWIND R5: a plain list keeps today's behaviour; an empty log holds nothing
                        self.undo.append((t, slots, self.brains.get_rows_fast(slots)[0]))
            if self.p.brain_v2:   # spec BV2 v2: the V11 mutation (fixed pool draws + big jumps)
                self.brains.mutate_listed(births, key, self.p.brain_rate16, self.p.brain_size,
                                          self.p.brain_jump16, self.p.brain_jump)
            else:
                self.brains.mutate_listed(births, key, self.p.brain_rate16, self.p.brain_size)
        living = Fo["living"] if self.p.tree_rules else 0   # the new trees' living costs leave the world
        total_after = field_sum + parts_sum + (Fo["store"] if Fo is not None else 0) \
            + self.pool1 + self.pool3   # spec FC; spec TR1: the pools hold energy of this world
        overflow = bool(Lf["overflow"]) or bool(ov != 0) or (Fo is not None and Fo["overflow"])   # spec FC
        if overflow and self.overflow_at is None:   # spec CF1 G1: latch the first one; rewind keeps it
            self.overflow_at = t
        self.t = t + 1
        self._total = total_after
        self._living = n_alive

        out = {
            "t": t,
            "total_before": total_before,
            "sun_in": Lf["sunin"],
            "decay_out": Lf["decay"],
            "metabolism_out": metabolism,
            "total_after": total_after,
            "error": total_after - (total_before + Lf["sunin"] - Lf["decay"] - metabolism - poisoned
                                    - harm - toxused - made - living),   # spec PZ P5, spec SA M8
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
        if self.p.tree_rules:
            out["tree_living_out"] = living
        if self.bond_on:   # spec BOND P7: the bond counts, only when bonds are on (today's keys unchanged)
            out["bonds_made"] = bmade
            out["bonds_died"] = bdied
            out["bonds_snapped"] = bsnap
            out["bonds_full"] = bfull
        if self.p.brain_v2:   # spec BV2 v2 (V11): report-only upkeep total (inside metabolism_out); v0.5 keys unchanged
            out["brainup_out"] = brainup
        if self.terrain is not None:   # spec TR1: the carry keys, only when the map is on (today's keys unchanged)
            out["sent1"] = sent1
            out["sent3"] = sent3
            out["pool1"] = self.pool1
            out["pool3"] = self.pool3
        return out

    # ---------------------------------------------------------------- extras

    def headroom(self):
        """Spec CF1 G2: how far today's numbers are from the u32 limit = 2^32 / max(1, field max, living energy max).
        The card finds the largest number itself: reading the tables back held a full world up for 78 ms a second."""
        d, q = self.device, self.device.queue
        if self._hr is None:
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "headroom.wgsl")
            with open(path, encoding="utf-8") as f:
                mod = d.create_shader_module(code=f.read())
            pipe = d.create_compute_pipeline(layout="auto", compute=dict(module=mod, entry_point="largest"))
            U = wgpu.BufferUsage
            out = d.create_buffer(size=4, usage=U.STORAGE | U.COPY_SRC | U.COPY_DST)

            def sizes(*n):
                return d.create_buffer_with_data(data=np.array([*n, 0], np.uint32), usage=U.UNIFORM)

            def group(values, n, alive_at, energy_at):
                return d.create_bind_group(layout=pipe.get_bind_group_layout(0), entries=[
                    dict(binding=i, resource=dict(buffer=b, offset=0, size=b.size))
                    for i, b in enumerate((sizes(n, alive_at, energy_at), values, out))])
            cap = self.p.capacity
            parts = group(self.parts_buf, cap, cap * gc.ROW_ALIVE, cap * gc.ROW_E)
            self._hr = pipe, out, parts, [group(b, self.n_cells, 0xFFFFFFFF, 0) for b in self.fld.fields]
        pipe, out, parts, fields = self._hr
        enc = d.create_command_encoder()
        enc.clear_buffer(out)
        cp = enc.begin_compute_pass()
        cp.set_pipeline(pipe)
        for bg, n in ((parts, self.p.capacity), (fields[self.fld.cur], self.n_cells)):
            groups = (n + 255) // 256
            cp.set_bind_group(0, bg)
            cp.dispatch_workgroups(min(groups, 256), (groups + 255) // 256, 1)
        cp.end()
        q.submit([enc.finish()])
        return float(2 ** 32) / max(1, int(np.frombuffer(q.read_buffer(out), np.uint32)[0]))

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
