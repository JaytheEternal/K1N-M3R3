# field_gpu.py -- runs field.wgsl on the GPU (SPEC-M3-field-gpu.md, sections 5-6).
# Imports field_cpu for the shared helpers; never copies them.
import os

import numpy as np
import wgpu

import field_cpu as fc


def _bind_group(device, pipeline, entries):
    """Create a bind group from the layout the pipeline derived for group 0."""
    return device.create_bind_group(
        layout=pipeline.get_bind_group_layout(0), entries=entries)


class GpuField:
    """GPU field with the same interface as field_cpu.CpuField."""

    def __init__(self, p):
        self.p = p
        self.t = 0

        adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
        self.device_name = adapter.info["device"]
        device = adapter.request_device_sync(
            required_features=["shader-int64", "shader-int64-atomic-all-ops"],
            required_limits={
                "max-buffer-size": adapter.limits["max-buffer-size"],
                "max-storage-buffer-binding-size": adapter.limits["max-storage-buffer-binding-size"],
            },
        )
        self.device = device
        self.queue = device.queue

        F, G, W = p.F, p.G, p.W
        self.n_cells = F * G * G
        n_groups = (self.n_cells + 255) // 256
        self.groups_x = min(n_groups, 65535)
        self.groups_y = (n_groups + self.groups_x - 1) // self.groups_x

        # Buffers ---------------------------------------------------------
        self.params_size = 32
        self.step_size = 16
        self.totals_size = 32
        self.stamps_size = 4 * p.P * p.P * W * W

        self.params_buf = device.create_buffer(
            size=self.params_size,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST,
        )
        params = np.array(
            [G, F, W, p.R, p.d16, p.dk, self.groups_x, self.n_cells], dtype=np.uint32
        )
        self.queue.write_buffer(self.params_buf, 0, params)

        self.step_buf = device.create_buffer(
            size=self.step_size,
            usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST,
        )

        field_size = 4 * self.n_cells
        self.fields = [
            device.create_buffer(
                size=field_size,
                usage=(wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
                       | wgpu.BufferUsage.COPY_DST),
            )
            for _ in range(2)
        ]
        self.cur = 0  # index of the "current" field buffer

        stamps = fc.make_stamps(p).ravel().astype(np.uint32)
        self.stamps_buf = device.create_buffer_with_data(
            data=stamps,
            usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST,
        )

        self.totals_buf = device.create_buffer(
            size=self.totals_size,
            usage=(wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
                   | wgpu.BufferUsage.COPY_DST),
        )

        # Pipelines --------------------------------------------------------
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "field.wgsl")
        with open(path, "r") as f:
            module = device.create_shader_module(code=f.read())
        self.pipe_sun = device.create_compute_pipeline(
            layout="auto", compute={"module": module, "entry_point": "sun_add"}
        )
        self.pipe_diff = device.create_compute_pipeline(
            layout="auto", compute={"module": module, "entry_point": "diffuse_decay"}
        )
        self.pipe_hash = device.create_compute_pipeline(
            layout="auto", compute={"module": module, "entry_point": "hash_check"}
        )

        # Bind groups: exactly the bindings each entry point uses,
        # one set per "which buffer is current" (A or B).
        def e(binding, buf, size):
            return {"binding": binding, "resource": {"buffer": buf, "offset": 0, "size": size}}


        self.bg_sun = []
        self.bg_diff = []
        self.bg_hash = []
        for c in (0, 1):
            src, dst = self.fields[c], self.fields[1 - c]
            self.bg_sun.append(_bind_group(device, self.pipe_sun, [
                e(0, self.params_buf, self.params_size),
                e(1, self.step_buf, self.step_size),
                e(2, src, field_size),
                e(4, self.stamps_buf, self.stamps_size),
                e(5, self.totals_buf, self.totals_size),
            ]))
            self.bg_diff.append(_bind_group(device, self.pipe_diff, [
                e(0, self.params_buf, self.params_size),
                e(1, self.step_buf, self.step_size),
                e(2, src, field_size),
                e(3, dst, field_size),
                e(5, self.totals_buf, self.totals_size),
            ]))
            self.bg_hash.append(_bind_group(device, self.pipe_hash, [
                e(0, self.params_buf, self.params_size),
                e(1, self.step_buf, self.step_size),
                e(3, dst, field_size),
            ]))

        self.reset()

    # ---------------------------------------------------------------- interface

    def reset(self):
        p = self.p
        init = np.full(self.n_cells, p.init_q, dtype=np.uint32)
        for buf in self.fields:
            self.queue.write_buffer(buf, 0, init)
        self.t = 0
        self._total = int(init.sum(dtype=np.uint64))

    def set_field(self, arr):
        data = np.ascontiguousarray(arr, dtype=np.uint32)
        self.queue.write_buffer(self.fields[self.cur], 0, data)
        self._total = int(data.sum(dtype=np.uint64))

    def get_field(self):
        raw = self.device.queue.read_buffer(self.fields[self.cur])
        return np.frombuffer(raw, dtype=np.uint32).reshape(
            self.p.F, self.p.G, self.p.G).copy()

    def total(self):
        return self._total

    def step(self):
        p = self.p
        t = self.t
        total_before = self._total

        ix0, iy0, phase = fc.sun_cell(p, t)
        key = fc.step_key(p.seed, t)
        self.queue.write_buffer(
            self.step_buf, 0, np.array([ix0, iy0, phase, key], dtype=np.uint32))

        enc = self.device.create_command_encoder()
        enc.clear_buffer(self.totals_buf)
        c = self.cur
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe_sun)
        cp.set_bind_group(0, self.bg_sun[c])
        cp.dispatch_workgroups((p.W * p.W + 63) // 64, 1, 1)
        cp.set_pipeline(self.pipe_diff)
        cp.set_bind_group(0, self.bg_diff[c])
        cp.dispatch_workgroups(self.groups_x, self.groups_y, 1)
        cp.end()
        self.device.queue.submit([enc.finish()])

        totals = np.frombuffer(
            self.device.queue.read_buffer(self.totals_buf), dtype=np.uint64)
        total_after = int(totals[0])
        decay_out = int(totals[1])
        sun_in = int(totals[2])
        overflow = bool(totals[3] != 0)

        self.cur = 1 - c
        self.t = t + 1
        self._total = total_after

        return {
            "t": t,
            "total_before": total_before,
            "sun_in": sun_in,
            "decay_out": decay_out,
            "total_after": total_after,
            "error": total_after - (total_before + sun_in - decay_out),
            "overflow": overflow,
        }

    # ---------------------------------------------------------------- extras

    def hash_check(self, key):
        """dst[i] = pcg(i ^ key) on the GPU; returns uint32 array of length F*G*G.
        Overwrites the non-current field buffer."""
        self.queue.write_buffer(
            self.step_buf, 0, np.array([0, 0, 0, key], dtype=np.uint32))
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe_hash)
        cp.set_bind_group(0, self.bg_hash[self.cur])
        cp.dispatch_workgroups(self.groups_x, self.groups_y, 1)
        cp.end()
        self.device.queue.submit([enc.finish()])
        raw = self.device.queue.read_buffer(self.fields[1 - self.cur])
        return np.frombuffer(raw, dtype=np.uint32).copy()
