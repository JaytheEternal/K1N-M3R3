import argparse
import time
import numpy as np
import wgpu

ADD_ONE = """
@group(0) @binding(0) var<storage, read_write> d: array<f32>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = gid.x;
    if (i < arrayLength(&d)) { d[i] = d[i] + 1.0; }
}
"""

MARK_ENDS = """
@group(0) @binding(0) var<storage, read_write> big: array<u32>;
@compute @workgroup_size(1)
fn main() {
    let n = arrayLength(&big);
    big[0] = 777u;
    big[n - 1u] = 12345u;
}
"""

COPY = """
@group(0) @binding(0) var<storage, read> a: array<f32>;
@group(0) @binding(1) var<storage, read_write> b: array<f32>;
@compute @workgroup_size(256)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = gid.x + gid.y * 131072u;
    if (i < arrayLength(&b)) { b[i] = a[i] * 2.0; }
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--big", action="store_true")
    args = ap.parse_args()

    print(f"wgpu version: {wgpu.__version__}")
    for a in wgpu.gpu.enumerate_adapters_sync():
        print(f"adapter: {a.info}")

    adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
    print(f"chosen: {adapter.info}")

    print(f"features: {sorted(adapter.features)}")
    for k in sorted(adapter.limits):
        print(f"limit {k} = {adapter.limits[k]}")

    device = adapter.request_device_sync(required_limits={
        "max-buffer-size": adapter.limits["max-buffer-size"],
        "max-storage-buffer-binding-size": adapter.limits["max-storage-buffer-binding-size"],
    })

    ok = True

    # SMALL TEST
    n = 1048576
    data = np.arange(n, dtype=np.float32)
    buf = device.create_buffer_with_data(
        data=data, usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC)
    module = device.create_shader_module(code=ADD_ONE)
    pipeline = device.create_compute_pipeline(
        layout="auto", compute={"module": module, "entry_point": "main"})
    bind = device.create_bind_group(
        layout=pipeline.get_bind_group_layout(0),
        entries=[{"binding": 0, "resource": {"buffer": buf, "offset": 0, "size": buf.size}}])
    enc = device.create_command_encoder()
    p = enc.begin_compute_pass()
    p.set_pipeline(pipeline)
    p.set_bind_group(0, bind)
    p.dispatch_workgroups(n // 256, 1, 1)
    p.end()
    device.queue.submit([enc.finish()])
    out = np.frombuffer(device.queue.read_buffer(buf), dtype=np.float32)
    if np.array_equal(out, data + 1.0):
        print("small test: PASS")
    else:
        print("small test: FAIL")
        ok = False

    if args.big:
        mbs = adapter.limits["max-buffer-size"]
        smbs = adapter.limits["max-storage-buffer-binding-size"]
        size = min(2 ** 31, mbs, smbs)
        size -= size % 4
        big = device.create_buffer(size=size,
                                   usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC)
        module = device.create_shader_module(code=MARK_ENDS)
        pipeline = device.create_compute_pipeline(
            layout="auto", compute={"module": module, "entry_point": "main"})
        bind = device.create_bind_group(
            layout=pipeline.get_bind_group_layout(0),
            entries=[{"binding": 0, "resource": {"buffer": big, "offset": 0, "size": size}}])
        enc = device.create_command_encoder()
        p = enc.begin_compute_pass()
        p.set_pipeline(pipeline)
        p.set_bind_group(0, bind)
        p.dispatch_workgroups(1, 1, 1)
        p.end()
        device.queue.submit([enc.finish()])
        first = int(np.frombuffer(device.queue.read_buffer(big, 0, 4), dtype=np.uint32)[0])
        last = int(np.frombuffer(device.queue.read_buffer(big, size - 4, 4), dtype=np.uint32)[0])
        if first == 777 and last == 12345:
            print(f"big buffer {size / 2 ** 30:.2f} GiB: PASS")
        else:
            print(f"big buffer {size / 2 ** 30:.2f} GiB: FAIL")
            ok = False

        # BANDWIDTH
        nb = 67108864
        a = device.create_buffer_with_data(data=np.ones(nb, dtype=np.float32),
                                           usage=wgpu.BufferUsage.STORAGE)
        b = device.create_buffer(size=4 * nb,
                                 usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC)
        module = device.create_shader_module(code=COPY)
        pipeline = device.create_compute_pipeline(
            layout="auto", compute={"module": module, "entry_point": "main"})
        bind = device.create_bind_group(
            layout=pipeline.get_bind_group_layout(0),
            entries=[{"binding": 0, "resource": {"buffer": a, "offset": 0, "size": a.size}},
                     {"binding": 1, "resource": {"buffer": b, "offset": 0, "size": b.size}}])

        def one_pass(enc):
            p = enc.begin_compute_pass()
            p.set_pipeline(pipeline)
            p.set_bind_group(0, bind)
            p.dispatch_workgroups(512, 512, 1)
            p.end()

        # warm-up
        enc = device.create_command_encoder()
        one_pass(enc)
        device.queue.submit([enc.finish()])
        device.queue.read_buffer(b, 0, 4)

        t0 = time.perf_counter()
        enc = device.create_command_encoder()
        for _ in range(50):
            one_pass(enc)
        device.queue.submit([enc.finish()])
        device.queue.read_buffer(b, 0, 4)
        t = time.perf_counter() - t0
        bw = 50 * 2 * 4 * nb / t / 1e9
        print(f"bandwidth: {bw:.1f} GB/s")
        val = float(np.frombuffer(device.queue.read_buffer(b, 0, 4), dtype=np.float32)[0])
        if val != 2.0:
            print("bandwidth value check: FAIL")
            ok = False

    print("PROBE OK" if ok else "PROBE FAILED")


if __name__ == "__main__":
    main()
