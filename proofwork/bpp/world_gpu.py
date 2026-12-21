# world_gpu.py -- particles.wgsl on the graphics card, on top of the M3 field
# (SPEC-M4-particles-gpu.md sections 5-6). Imports the shared helpers; never copies them.
import os

import numpy as np
import wgpu

import world_cpu as wc
import field_cpu as fc
import field_gpu

PIPE_NAMES = ["p_demand", "p_grant", "p_apply", "p_write", "p_move_death", "s_local", "s_blocks",
              "s_scatter", "s_birth", "sum_parts", "sum_field", "math_check"]


class GpuWorld:
    """GPU world: GpuField for the field, particles.wgsl for the particles."""

    def __init__(self, p):
        self.p = p
        self.t = 0

        # ONE device for everything (never request a second adapter or device).
        self.fld = field_gpu.GpuField(p.field_params())
        self.device = self.fld.device
        self.queue = self.fld.queue
        self.device_name = self.fld.device_name

        cap = p.capacity
        n_pg = (cap + 255) // 256
        self.n_blocks = n_pg
        self.pgx = min(n_pg, 65535)
        self.pgy = (n_pg + self.pgx - 1) // self.pgx
        self.n_cells = p.F * p.G * p.G
        n_cg = (self.n_cells + 255) // 256
        self.cgx = min(n_cg, 65535)
        self.cgy = (n_cg + self.cgx - 1) // self.cgx

        # Buffers ---------------------------------------------------------
        d = self.device
        st = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST

        self.pparams_size = 96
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

        self.ptot_size = 96
        self.ptot_buf = d.create_buffer(size=self.ptot_size, usage=st)

        self.scan_size = 8 * cap
        self.scan_buf = d.create_buffer(size=self.scan_size, usage=st)

        self.blocks_size = 8 * (self.n_blocks + 1)
        self.blocks_buf = d.create_buffer(size=self.blocks_size, usage=st)

        self.free_list_size = 4 * cap
        self.free_list_buf = d.create_buffer(size=self.free_list_size, usage=st)

        self._write_pparams()

        # Pipelines + explicit layout -------------------------------------
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "particles.wgsl")
        with open(path, "r") as f:
            module = d.create_shader_module(code=f.read())

        entries = []
        for b in range(9):
            bt = wgpu.BufferBindingType.uniform if b < 2 else wgpu.BufferBindingType.storage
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
            ]))

        self._total = 0
        self.reset()

    # ---------------------------------------------------------------- helpers

    def _write_pparams(self):
        p = self.p
        arr = np.array([p.G, p.F, p.capacity, p.G * p.G, self.n_blocks, self.pgx,
                        self.n_cells, self.cgx, p.L, p.ar16, p.wf16, p.tg16, p.vd16,
                        p.n16, p.vmax16, p.cm16, p.cb_q, p.death_q, p.split_q, p.ms16,
                        p.so16, 0, 0, 0], dtype=np.uint32)
        self.queue.write_buffer(self.pparams_buf, 0, arr)

    def _write_pstep(self, key, t):
        self.queue.write_buffer(self.pstep_buf, 0,
                                 np.array([key, t, 0, 0], dtype=np.uint32))

    def _recompute_total(self):
        raw = self.device.queue.read_buffer(self.parts_buf)
        P = np.frombuffer(raw, dtype=np.uint32).reshape(self.p.NROWS, self.p.capacity)
        a = P[wc.ROW_ALIVE] == 1
        return (int(self.fld.total())
                + int(P[wc.ROW_E][a].sum(dtype=np.uint64)))

    # ---------------------------------------------------------------- interface

    def reset(self):
        self.fld.reset()
        self.queue.write_buffer(self.parts_buf, 0,
                                 np.ascontiguousarray(wc.make_initial_parts(self.p)))
        enc = self.device.create_command_encoder()
        enc.clear_buffer(self.demand_buf)
        self.device.queue.submit([enc.finish()])
        self.t = 0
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

    def total(self):
        return self._total

    def n_alive(self):
        return int(np.count_nonzero(self.get_parts()[wc.ROW_ALIVE] == 1))

    def step(self):
        total_before = self._total

        # ---- steps 1-3: FIELD (sun, diffuse, decay)
        Lf = self.fld.step()
        t = Lf["t"]
        key = fc.step_key(self.p.seed, t)
        self._write_pstep(key, t)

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
            n_alive, ov, _ns, _nf = [int(x) for x in pt]

        total_after = field_sum + parts_sum
        overflow = bool(Lf["overflow"]) or bool(ov != 0)
        self.t = t + 1
        self._total = total_after

        return {
            "t": t,
            "total_before": total_before,
            "sun_in": Lf["sun_in"],
            "decay_out": Lf["decay_out"],
            "metabolism_out": metabolism,
            "total_after": total_after,
            "error": total_after - (total_before + Lf["sun_in"] - Lf["decay_out"] - metabolism),
            "overflow": overflow,
            "absorbed": absorbed,
            "written": written,
            "detritus": detritus,
            "births": births,
            "deaths": deaths,
            "n_alive": n_alive,
        }

    # ---------------------------------------------------------------- extras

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
