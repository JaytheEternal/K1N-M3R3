# test_cross_globe.py -- section 8e: J2 crossing harness (v0.2.4 12/9)
# Judges particles_globe.wgsl's cross() ALONE via the cross_check entry point.
import math
import sys
import time
from pathlib import Path

import numpy as np
import wgpu
import globe_geom as gg

# Parts-buffer row layout (globe_geom.py does not export these here).
ROW_PU = 0
ROW_PV = 1
ROW_VU = 2
ROW_VV = 3
ROW_FACE = 6

HERE = Path(__file__).parent
SHADER_PATH = HERE / "particles_globe.wgsl"

FAILS = 0
RESULTS = []  # module-level list of (face, pu, pv, vu, vv, L) kept from J2b-J2d


def check(name, ok, reason=""):
    global FAILS
    if ok:
        print(f"PASS {name}")
    else:
        print(f"FAIL {name}: {reason}")
        FAILS += 1


def e(binding, buf, size):
    return {"binding": binding, "resource": {"buffer": buf, "offset": 0, "size": size}}


class CrossRig:
    def __init__(self, N, cap, F=2, pgx=None):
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

        self.N = N
        self.cap = cap
        self.F = F
        self.S = 6 * N * N
        self.L = N * 65536
        self.NROWS = 7 + 3 * F
        self.nwg = math.ceil(cap / 256)
        self.pgx = min(self.nwg, 65535) if pgx is None else pgx
        self.pgy = math.ceil(self.nwg / self.pgx)

        # params: 28 uint32 = 112 bytes (spec LS1 B5 added noise, konst, shift, pad_a)
        params = np.zeros(164, dtype=np.uint32)   # PParams = 656 bytes (sense rows unused here)
        params[0] = N
        params[1] = F
        params[2] = cap
        params[3] = self.S
        params[4] = self.nwg
        params[5] = self.pgx
        params[6] = F * self.S
        params[7] = 0
        params[8] = self.L
        # params[9..23] stay 0
        self.params_buf = device.create_buffer(size=params.nbytes,
                                               usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        self.queue.write_buffer(self.params_buf, 0, params.tobytes())

        # parts: row-major (NROWS, cap) uint32
        self.parts_size = 4 * self.NROWS * cap
        self.parts_buf = device.create_buffer(size=self.parts_size,
                                              usage=(wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
                                                     | wgpu.BufferUsage.COPY_DST))

        # em: (6,4,7) int64 -> int32 ravel, 168 values = 672 bytes
        EM = gg.build_geom(N)["EM"]
        self.em = EM
        em32 = EM.astype(np.int32).ravel()
        self.em_size = len(em32) * 4  # 168 * 4 = 672
        self.em_buf = device.create_buffer(size=self.em_size,
                                           usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST)
        self.queue.write_buffer(self.em_buf, 0, em32.tobytes())

        # pipeline: layout="auto", entry "cross_check", bindings 0/3/10
        src = SHADER_PATH.read_text(encoding="utf-8")
        module = device.create_shader_module(code=src)
        self.pipeline = device.create_compute_pipeline(
            layout="auto",
            compute={"module": module, "entry_point": "cross_check"})
        bgl = self.pipeline.get_bind_group_layout(0)
        self.bind_group = device.create_bind_group(layout=bgl, entries=[
            e(0, self.params_buf, params.nbytes),
            e(3, self.parts_buf, self.parts_size),
            e(10, self.em_buf, self.em_size),
        ])

    def run(self, f, a, b, vu, vv):
        """int64 arrays of length cap; returns (face, pu, pv, vu, vv) as int64."""
        host = np.zeros((self.NROWS, self.cap), dtype=np.uint32)
        host[ROW_FACE] = f.astype(np.int32).view(np.uint32)
        host[ROW_PU] = a.astype(np.int32).view(np.uint32)
        host[ROW_PV] = b.astype(np.int32).view(np.uint32)
        host[ROW_VU] = vu.astype(np.int32).view(np.uint32)
        host[ROW_VV] = vv.astype(np.int32).view(np.uint32)
        self.queue.write_buffer(self.parts_buf, 0, host.tobytes())

        encoder = self.device.create_command_encoder()
        cp = encoder.begin_compute_pass()
        cp.set_pipeline(self.pipeline)
        cp.set_bind_group(0, self.bind_group)
        cp.dispatch_workgroups(self.pgx, self.pgy, 1)
        cp.end()
        self.queue.submit([encoder.finish()])

        raw = self.queue.read_buffer(self.parts_buf)
        out = np.frombuffer(raw, dtype=np.uint32).reshape(self.NROWS, self.cap)

        face = out[ROW_FACE].astype(np.int64)
        pu = out[ROW_PU].astype(np.int64)               # positions come back as u32
        pv = out[ROW_PV].astype(np.int64)
        vu = out[ROW_VU].view(np.int32).astype(np.int64)  # velocities: vbits
        vv = out[ROW_VV].view(np.int32).astype(np.int64)
        return face, pu, pv, vu, vv


def points(N, n, seed):
    rng = np.random.default_rng(seed)
    L = N * 65536
    f = rng.integers(0, 6, n)
    a = rng.integers(-3 * 65536, L + 3 * 65536, n)
    b = rng.integers(-3 * 65536, L + 3 * 65536, n)
    vu = rng.integers(-65536, 65537, n)
    vv = rng.integers(-65536, 65537, n)

    # Overwrite the first 6*4*9 = 216 points: every face x every corner x 9
    # offset pairs, combined as (a out, b out) at that corner.
    Lo = [-1, -65536, -3 * 65536]
    Hi = [L, L + 65535, L + 3 * 65536 - 1]
    i = 0
    for face in range(6):
        for c in range(4):
            side_a = Lo if c in (0, 1) else Hi   # corner c: a low for c 0/1, b low for c 0/2
            side_b = Lo if c in (0, 2) else Hi
            for x in side_a:
                for y in side_b:
                    f[i] = face
                    a[i] = x
                    b[i] = y
                    vu[i] = 1000
                    vv[i] = -2000
                    i += 1
                    if i == 216:
                        break
    return f, a, b, vu, vv


def _mismatch_reason(got, want, f, a, b, vu, vv, nm, j):
    if not np.array_equal(got[j], want[j]):
        d = np.nonzero(got[j] != want[j])[0]
        i = int(d[0])
        return (f"output {nm} differs at index {i}: inputs f={f[i]} a={a[i]} b={b[i]} "
                f"vu={vu[i]} vv={vv[i]}; gpu={got[j][i]} want={want[j][i]}")
    return None


def j2a():
    adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
    device = adapter.request_device_sync(
        required_features=["shader-int64", "shader-int64-atomic-all-ops"],
        required_limits={
            "max-buffer-size": adapter.limits["max-buffer-size"],
            "max-storage-buffer-binding-size": adapter.limits["max-storage-buffer-binding-size"],
        },
    )
    src = SHADER_PATH.read_text(encoding="utf-8")
    try:
        module = device.create_shader_module(code=src)
    except Exception as ex:
        check("J2a compile", False, f"shader module: {type(ex).__name__}: {ex}")
        return
    entry_points = ["p_demand", "p_grant", "p_apply", "p_write", "p_move_death",
                    "s_local", "s_blocks", "s_scatter", "s_birth",
                    "sum_parts", "sum_field", "math_check", "cross_check"]
    first_fail = None
    for name in entry_points:
        try:
            device.create_compute_pipeline(layout="auto",
                                           compute={"module": module,
                                                    "entry_point": name})
        except Exception as ex:
            if first_fail is None:
                first_fail = (name, f"{type(ex).__name__}: {ex}")
    if first_fail is None:
        check("J2a compile", True)
    else:
        check("J2a compile", False, f"first failure at {first_fail[0]}: {first_fail[1]}")


def j2b():
    N = 16
    rig = CrossRig(N, 6000)  # 6000 is not a multiple of 256
    f, a, b, vu, vv = points(N, 6000, 1)
    L = N * 65536
    EM = gg.build_geom(N)["EM"]
    want = gg.cross(EM, f, a, b, vu, vv, L)
    got = rig.run(f, a, b, vu, vv)
    RESULTS.append((got[0], got[1], got[2], got[3], got[4], L))
    names = ["face", "pu", "pv", "vu", "vv"]
    for j, nm in enumerate(names):
        reason = _mismatch_reason(got, want, f, a, b, vu, vv, nm, j)
        if reason is not None:
            check("J2b cross N=16", False, reason)
            return
    check("J2b cross N=16", True)


def j2c():
    N = 7
    rig = CrossRig(N, 3000)
    f, a, b, vu, vv = points(N, 3000, 2)
    L = N * 65536
    EM = gg.build_geom(N)["EM"]
    want = gg.cross(EM, f, a, b, vu, vv, L)
    got = rig.run(f, a, b, vu, vv)
    RESULTS.append((got[0], got[1], got[2], got[3], got[4], L))
    names = ["face", "pu", "pv", "vu", "vv"]
    for j, nm in enumerate(names):
        reason = _mismatch_reason(got, want, f, a, b, vu, vv, nm, j)
        if reason is not None:
            check("J2c cross N=7", False, reason)
            return
    check("J2c cross N=7", True)


def j2d():
    N = 16
    rig = CrossRig(N, 6000, pgx=3)  # rows of 3 workgroups, gid.y up to 7
    f, a, b, vu, vv = points(N, 6000, 3)
    L = N * 65536
    EM = gg.build_geom(N)["EM"]
    want = gg.cross(EM, f, a, b, vu, vv, L)
    got = rig.run(f, a, b, vu, vv)
    RESULTS.append((got[0], got[1], got[2], got[3], got[4], L))
    names = ["face", "pu", "pv", "vu", "vv"]
    for j, nm in enumerate(names):
        reason = _mismatch_reason(got, want, f, a, b, vu, vv, nm, j)
        if reason is not None:
            check("J2d 2-D dispatch", False, reason)
            return
    check("J2d 2-D dispatch", True)


def j2e():
    if not RESULTS:
        check("J2e in range", False, "no results")
        return
    ok = True
    for face, pu, pv, vu, vv, L in RESULTS:
        bad = (not np.all((pu >= 0) & (pu < L))
               or not np.all((pv >= 0) & (pv < L))
               or not np.all((face >= 0) & (face <= 5)))
        if bad:
            ok = False
    check("J2e in range", ok, "" if ok else "out-of-range values in results")


PARTS = [
    ("J2a compile", j2a),
    ("J2b cross N=16", j2b),
    ("J2c cross N=7", j2c),
    ("J2d 2-D dispatch", j2d),
    ("J2e in range", j2e),
]


def main():
    for name, fn in PARTS:
        t0 = time.perf_counter()
        try:
            fn()
        except Exception as ex:
            check(name, False, f"{type(ex).__name__}: {ex}")
        print(f"time {name} {time.perf_counter() - t0:.1f}s")
    print("ALL TESTS PASSED" if FAILS == 0 else f"FAILS: {FAILS}")
    sys.exit(0 if FAILS == 0 else 1)


if __name__ == "__main__":
    main()
