# spacing_gpu.py -- spec SPACING part B: the card passes of spacing.wgsl, owned by one class.
# GpuGlobe.set_spacing() makes one of these the first time spacing is switched on in a world; the
# buffers and the bind group are its own, and add() lines the passes up between p_move_death and b_clear.
# Nothing here runs while spacing is off: no buffers are made until it is first switched on.
import os

import numpy as np
import wgpu

PIPE_NAMES = ["sp_init", "sp_move", "sp_count", "sp_bin_local", "sp_bin_blocks", "sp_scatter",
              "sp_shove", "sp_finish", "sp_test_guards"]
MAX_SMALL = 16   # set_spacing(n): n is 0 (off) or 1..16 small moves per step


class Spacing:
    """The spacing passes for one world: bins half a square wide, counted, prefix-summed and scattered
    afresh for every small move (see spacing.wgsl), so a bin never has a fixed number of places."""

    def __init__(self, world):
        p = world.p
        self.world = world
        self.device = world.device
        self.queue = world.queue
        self.cap = p.capacity
        self.side = 2 * p.N                 # bins per face side
        self.nbins = 6 * self.side * self.side
        self.bin_blocks = (self.nbins + 255) // 256
        self.pgx, self.pgy = world.pgx, world.pgy
        n_bg = (self.nbins + 255) // 256
        self.bgx = min(n_bg, 65535)
        self.bgy = (n_bg + self.bgx - 1) // self.bgx
        self.last_stamp = 0                 # step + 1 of the last step spacing ran, 0 = never / cleared

        d = self.device
        st = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST
        # One params buffer per small move k: the k of a pass is in its uniform, and a queue write
        # between two passes of one command buffer would land before both of them.
        self.params_bufs = [d.create_buffer(size=64, usage=wgpu.BufferUsage.UNIFORM
                                            | wgpu.BufferUsage.COPY_DST) for _ in range(MAX_SMALL)]
        self.state_buf = d.create_buffer(size=48 * self.cap, usage=st)    # 6 i64 a slot: W, A, touch
        self.touch_buf = d.create_buffer(size=12 * self.cap, usage=st)    # 3 i32 a slot: tu, tv, press
        self.stamp_buf = d.create_buffer(size=4 * self.cap, usage=st)
        self.rad_buf = d.create_buffer(size=4 * self.cap, usage=st)
        self.counts_buf = d.create_buffer(size=4 * self.nbins, usage=st)
        self.offsets_buf = d.create_buffer(size=4 * self.nbins, usage=st)
        self.blocks_buf = d.create_buffer(size=4 * (self.bin_blocks + 1), usage=st)
        self.cursor_buf = d.create_buffer(size=4 * self.nbins, usage=st)
        self.records_buf = d.create_buffer(size=24 * self.cap, usage=st)  # 6 u32 a living creature

        self.rmax_buf = d.create_buffer(size=4, usage=st)                 # largest radius alive

        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spacing.wgsl")
        with open(path, encoding="utf-8") as f:
            module = d.create_shader_module(code=f.read())
        entries = []
        for b in range(13):
            bt = (wgpu.BufferBindingType.uniform if b == 0 else
                  wgpu.BufferBindingType.read_only_storage if b == 2 else
                  wgpu.BufferBindingType.storage)
            entries.append({"binding": b, "visibility": wgpu.ShaderStage.COMPUTE,
                            "buffer": {"type": bt}})
        self.bgl = d.create_bind_group_layout(entries=entries)
        pl = d.create_pipeline_layout(bind_group_layouts=[self.bgl])
        self.pipe = {name: d.create_compute_pipeline(layout=pl, compute={"module": module,
                                                                         "entry_point": name})
                     for name in PIPE_NAMES}

        def e(b, buf):
            return {"binding": b, "resource": {"buffer": buf, "offset": 0, "size": buf.size}}

        shared = [e(1, world.parts_buf), e(2, world.em_buf), e(3, self.state_buf), e(4, self.touch_buf),
                  e(5, self.stamp_buf), e(6, self.rad_buf), e(7, self.counts_buf), e(8, self.offsets_buf),
                  e(9, self.blocks_buf), e(10, self.cursor_buf), e(11, self.records_buf),
                  e(12, self.rmax_buf)]
        self.bg = [d.create_bind_group(layout=self.bgl, entries=[e(0, self.params_bufs[k])] + shared)
                   for k in range(MAX_SMALL)]
        self.clear()

    def _write_params(self, t, small, r16, vmax=None):
        p = self.world.p
        for k in range(MAX_SMALL):
            self.queue.write_buffer(self.params_bufs[k], 0, np.array(
                [self.cap, self.side, self.nbins, p.L, p.vmax16 if vmax is None else vmax,
                 t, small, r16, k, self.pgx, self.bin_blocks, self.bgx, 0, 0, 0, 0], dtype=np.uint32))

    def clear(self):
        """Touch back to all 0, as it stands while spacing is off (spec A10)."""
        enc = self.device.create_command_encoder()
        enc.clear_buffer(self.touch_buf)
        enc.clear_buffer(self.stamp_buf)
        self.queue.submit([enc.finish()])
        self.last_stamp = 0

    def add(self, enc, cp, t, small, r16):
        """Line the spacing passes up in the world's command encoder, after p_move_death and before
        b_clear. cp is the open compute pass; the bin counts are cleared between passes, so this ends
        and restarts it and gives the new pass back."""
        self._write_params(t, small, r16)
        self.last_stamp = t + 1

        def pg(name, k=0, groups=None):
            cp.set_pipeline(self.pipe[name])
            cp.set_bind_group(0, self.bg[k])
            cp.dispatch_workgroups(*(groups or (self.pgx, self.pgy, 1)))

        cp.end()
        enc.clear_buffer(self.rmax_buf)
        cp = enc.begin_compute_pass()
        pg("sp_init")
        for k in range(small):
            pg("sp_move", k)
            cp.end()
            enc.clear_buffer(self.counts_buf)
            enc.clear_buffer(self.cursor_buf)
            cp = enc.begin_compute_pass()
            pg("sp_count", k)
            pg("sp_bin_local", k, (self.bgx, self.bgy, 1))
            pg("sp_bin_blocks", k, (1, 1, 1))
            pg("sp_scatter", k)
            pg("sp_shove", k)
        pg("sp_finish")
        return cp

    def run(self, t, small, r16):
        """The passes alone, in their own command buffer (the test's ref cases: parts already hold the
        wanted speeds in the speed rows, as p_move_death leaves them)."""
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp = self.add(enc, cp, t, small, r16)
        cp.end()
        self.queue.submit([enc.finish()])

    def touch(self):
        """Spec A7: (capacity, 3) int32, tu, tv and press of the last step spacing ran. 0 for the
        dead, the newborn and every slot not alive then: sp_init clears every slot, and a slot born
        after the passes still holds the stamp of that clearing, so it reads 0 here."""
        raw = self.queue.read_buffer(self.touch_buf)
        out = np.frombuffer(raw, dtype=np.int32).reshape(self.cap, 3).copy()
        if self.last_stamp == 0:
            return np.zeros_like(out)
        stamp = np.frombuffer(self.queue.read_buffer(self.stamp_buf), dtype=np.uint32)
        out[stamp != self.last_stamp] = 0
        return out

    def guard_check(self, x, y, most, press, pr):
        """The two guards alone (spec B5 check 2): limit_vec(x, y, most) and press + pr held at
        2^31 - 1, as (x, y, press). Overwrites slot 0's state and touch; for the test only."""
        self._write_params(0, 1, 0, vmax=most)
        self.queue.write_buffer(self.state_buf, 0, np.array([x, y, pr], dtype=np.int64))
        self.queue.write_buffer(self.touch_buf, 0, np.array([0, 0, press], dtype=np.int32))
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe["sp_test_guards"])
        cp.set_bind_group(0, self.bg[0])
        cp.dispatch_workgroups(1, 1, 1)
        cp.end()
        self.queue.submit([enc.finish()])
        return tuple(int(z) for z in np.frombuffer(self.queue.read_buffer(self.touch_buf, 0, 12),
                                                   dtype=np.int32))
