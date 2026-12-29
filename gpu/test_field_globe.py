# test_field_globe.py -- fixed J1 field-shader harness (SPEC-G1-globe.md section 8d).
# Judges field_globe.wgsl ALONE (before the driver), bit for bit against globe_cpu.py.
# Plain Python 3.13 + numpy + wgpu, no pytest. Layout as test_globe.py.

import math
import os
import sys
import time

import numpy as np
import wgpu

import field_cpu as fc
import globe_cpu as gc


FAILS = 0


def check(name, ok, reason=""):
    global FAILS
    if ok:
        print(f"PASS {name}")
    else:
        print(f"FAIL {name}: {reason}")
        FAILS += 1


def params(**kw):
    d = dict(N=16, F=4, n0=0, capacity=1, sun_total=30.0, sun_beam=1,
             day_steps=40, tilt_deg=23.4, year_days=2, seed=1)
    d.update(kw)
    return gc.GlobeParams(**d)


# ---------------------------------------------------------------- FieldRig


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
        # spec TR1: a zero map buffer, bound as binding 12 in bg_sun only (terr_on stays 0; never written).
        self.terr_buf = device.create_buffer(size=4 * S, usage=wgpu.BufferUsage.STORAGE)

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
        # spec FP1 S3/D9: sun_planet also writes the sunlight layer and reads the weather multiplier (all 1.0 here)
        self.light_buf = device.create_buffer(size=4 * S, usage=wgpu.BufferUsage.STORAGE)
        self.mult_buf = device.create_buffer_with_data(data=np.full(S, 65536, np.uint32),
                                                       usage=wgpu.BufferUsage.STORAGE)

        # spec CLOUDS: the cloud table (never read, cloud_on = 0)
        self.cloud_buf = device.create_buffer(size=4 * S, usage=wgpu.BufferUsage.STORAGE)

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
                    e(10, self.light_buf, 4 * S),
                    e(11, self.mult_buf, 4 * S),
                    e(12, self.terr_buf, 4 * S),   # spec TR1: the map (never read, terr_on = 0)
                    e(13, self.cloud_buf, 4 * S),   # spec CLOUDS (never read, cloud_on = 0)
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

    # ---------------------------------------------------------------- interface

    def set_field(self, arr):
        data = np.ascontiguousarray(arr, dtype=np.uint32)
        self.queue.write_buffer(self.fields[self.cur], 0, data)

    def get_field(self):
        raw = self.device.queue.read_buffer(self.fields[self.cur])
        return np.frombuffer(raw, dtype=np.uint32).reshape(self.p.F, self.p.S).copy()

    def _step_bytes(self, sx, sy, sz, key, K):
        # 48 bytes = 3 int32 then 9 uint32; the last words (spec TR1: terr_on, add1, add3, pad, pad) are 0.
        return (np.array([sx, sy, sz], np.int32).tobytes()
                + np.array([key, K & 0xFFFFFFFF, K >> 32, 0, 0, 0, 0, 0, 0], np.uint32).tobytes())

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


def run_pair(p, steps, tag, extra=None):
    """Upload, run `steps` CPU/GPU pairs, one main check. `extra` (optional)
    is called with (t, G) each step and returns (ok, msg); its failures are
    reported by one additional check."""
    cpu = gc.CpuGlobe(p)
    rig = FieldRig(p, cpu.geom)
    rig.set_field(cpu.get_field())
    check(f"{tag} upload", np.array_equal(rig.get_field(), cpu.get_field()),
          "uploaded field differs from the CPU field")
    ok = True
    detail = ""
    extra_ok = True
    extra_detail = ""
    for t in range(steps):
        L = cpu.step()
        G = rig.step(t, cpu.K)
        bad = []
        for name, gv, lv in (("sunin", G["sunin"], L["sun_in"]),
                             ("decay", G["decay"], L["decay_out"]),
                             ("total", G["total"], L["total_after"]),
                             ("overflow", G["overflow"], L["overflow"])):
            if gv != lv:
                bad.append(f"{name}: gpu={gv} cpu={lv}")
        fcpu = cpu.get_field()
        fgpu = rig.get_field()
        if not np.array_equal(fgpu, fcpu):
            i = int(np.argmax(fgpu != fcpu))
            c, sq = i // p.S, i % p.S
            bad.append(f"first field diff at (c={c}, sq={sq}): gpu={fgpu[c, sq]} cpu={fcpu[c, sq]}")
        if extra is not None:
            eok, emsg = extra(t, G)
            if not eok:
                extra_ok = False
                if not extra_detail:
                    extra_detail = emsg
        if bad:
            ok = False
            detail = f"step {t}: " + "; ".join(bad)
            break
    check(f"{tag} {steps} steps", ok, detail)
    if extra is not None:
        check(f"{tag} extras", extra_ok, extra_detail)
    return (cpu, rig)


# ---------------------------------------------------------------- parts


def part_J1a_hash():
    p = params()
    cpu = gc.CpuGlobe(p)
    rig = FieldRig(p, cpu.geom)
    n_vals = p.F * p.S
    for key in (0, 12345, 0xDEADBEEF):
        want = fc.pcg(np.arange(n_vals, dtype=np.uint64) ^ np.uint64(key)).astype(np.uint32)
        got = rig.hash(key)
        if got.shape != want.shape:
            ok, reason = False, f"length {got.size} != {want.size}"
        elif np.array_equal(got, want):
            ok, reason = True, ""
        else:
            i = int(np.argmax(got != want))
            ok = False
            reason = (f"first differing index {i} (c={i // p.S}, sq={i % p.S}): "
                      f"gpu={got[i]}, want={want[i]}")
        check(f"J1a hash key={key:#x}", ok, reason)


def part_J1b_field():
    for beam in (1, 8):
        run_pair(params(sun_beam=beam), 100, f"J1b beam={beam}")


def part_J1c_odd():
    # n_vals = 3*7*6*7*7 = 882 is not a multiple of 256: tests the tail guards.
    run_pair(params(N=7, F=3, sun_beam=2), 30, "J1c N=7 F=3")


def part_J1d_overflow():
    p = params()
    cpu = gc.CpuGlobe(p)
    rig = FieldRig(p, cpu.geom)
    f = cpu.get_field()
    light = gc.sun_light(p, cpu.geom, cpu.K, gc.sun_vector(p, 0))
    sq0 = int(np.argmax(light))
    f[0, sq0] = 2 ** 32 - 5
    cpu.set_field(f)
    rig.set_field(f)
    L = cpu.step()
    G = rig.step(0, cpu.K)
    check("J1d cpu_overflow", L["overflow"] is True, f"cpu overflow={L['overflow']}")
    check("J1d gpu_overflow", G["overflow"] is True, f"gpu overflow={G['overflow']}")
    check("J1d overflow_field", np.array_equal(rig.get_field(), cpu.get_field()),
          "field differs after the overflow step")


def part_J1e_diffusion_only():
    p = params(sun_total=0.0, decay=0.0)
    start = int(gc.CpuGlobe(p).get_field().sum(dtype=np.uint64))

    def extra(t, G):
        if G["sunin"] != 0:
            return False, f"step {t}: sunin={G['sunin']} != 0"
        if G["decay"] != 0:
            return False, f"step {t}: decay={G['decay']} != 0"
        if G["total"] != start:
            return False, f"step {t}: total={G['total']} != start={start}"
        return True, ""

    run_pair(p, 50, "J1e", extra=extra)


PARTS = [
    ("J1a_hash", part_J1a_hash),
    ("J1b_field", part_J1b_field),
    ("J1c_odd", part_J1c_odd),
    ("J1d_overflow", part_J1d_overflow),
    ("J1e_diffusion_only", part_J1e_diffusion_only),
]


def main():
    for name, fn in PARTS:
        t0 = time.perf_counter()
        try:
            fn()
        except Exception as e:
            check(name, False, f"{type(e).__name__}: {e}")
        print(f"time {name} {time.perf_counter() - t0:.1f}s")
    print("ALL TESTS PASSED" if FAILS == 0 else f"FAILS: {FAILS}")
    sys.exit(0 if FAILS == 0 else 1)


if __name__ == "__main__":
    main()
