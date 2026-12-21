# brain_probe.py -- measure how fast the GPU runs fake creature brains (brain_probe.wgsl).
import argparse
import os
import sys
import time

import numpy as np
import wgpu

MODES_PK = {"f32": 1, "f16": 2, "i8": 4}
WGSL = "brain_probe.wgsl"
KERNELS = ("layout_info", "init_brain", "init_inputs", "brain_step_float", "brain_step_int")


def make_device():
    adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
    device = adapter.request_device_sync(
        required_limits={
            "max-buffer-size": adapter.limits["max-buffer-size"],
            "max-storage-buffer-binding-size": adapter.limits["max-storage-buffer-binding-size"],
        },
    )
    return adapter, device


def validate(I, H, O, PK):
    if I > 64 or H > 64 or O > 64:
        raise ValueError("I, H, O must all be <= 64")
    if I % PK != 0 or H % PK != 0:
        raise ValueError("I=%d H=%d not divisible by PK=%d" % (I, H, PK))


def compute_layout(I, H, O, PK):
    validate(I, H, O, PK)
    OFF_WIN = 0
    OFF_WHH = (I // PK) * H
    OFF_WOUT = OFF_WHH + (H // PK) * H
    OFF_BH = OFF_WOUT + (H // PK) * O
    OFF_BO = OFF_BH + H
    BW_RAW = OFF_BO + O
    BW = ((BW_RAW + 63) // 64) * 64
    params = I * H + H * H + H * O + H + O
    return {"OFF_WIN": OFF_WIN, "OFF_WHH": OFF_WHH, "OFF_WOUT": OFF_WOUT,
            "OFF_BH": OFF_BH, "OFF_BO": OFF_BO, "BW_RAW": BW_RAW, "BW": BW, "params": params}


def make_shader(device, I, H, O, PK):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), WGSL)
    with open(path, "r") as f:
        code = f.read()
    code = code.replace("__I__", str(int(I))).replace("__H__", str(int(H)))
    code = code.replace("__O__", str(int(O))).replace("__PK__", str(int(PK)))
    return device.create_shader_module(code=code)


def word_dispatch(n_words):
    wg = (n_words + 255) // 256
    x = min(wg, 32768)
    y = (wg + x - 1) // x
    return x, y


def step_dispatch(n_chunk):
    x = min(n_chunk, 32768)
    y = (n_chunk + x - 1) // x
    return x, y


def build_case(device, mode, I, H, O, n, seed, chunk_opt, max_bytes):
    PK = MODES_PK[mode]
    L = compute_layout(I, H, O, PK)
    BW = L["BW"]

    per_chunk = max_bytes // (BW * 4)
    if chunk_opt > 0:
        per_chunk = min(per_chunk, chunk_opt)

    chunks = []
    base = 0
    while base < n:
        nc = min(per_chunk, n - base)
        chunks.append((base, nc))
        base += nc

    st = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST
    un = wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST

    x_size = n * I * 4
    hs_size = n * H * 4
    out_size = max(n * O, 8) * 4

    X = device.create_buffer(size=x_size, usage=st)
    HS = device.create_buffer(size=hs_size, usage=st)
    OUT = device.create_buffer(size=out_size, usage=st)

    W = []
    params = []
    all_buffers = [X, HS, OUT]
    for i in range(len(chunks)):
        nc = chunks[i][1]
        wb = device.create_buffer(size=nc * BW * 4, usage=st)
        pb = device.create_buffer(size=16, usage=un)
        device.queue.write_buffer(pb, 0, np.array([nc, chunks[i][0], seed, nc * BW], np.uint32))
        W.append(wb)
        params.append(pb)
        all_buffers.extend([wb, pb])

    inputs_params = device.create_buffer(size=16, usage=un)
    device.queue.write_buffer(inputs_params, 0, np.array([0, 0, seed, n * I], np.uint32))
    all_buffers.append(inputs_params)

    entries = [{"binding": 0, "visibility": wgpu.ShaderStage.COMPUTE,
                "buffer": {"type": wgpu.BufferBindingType.uniform}}]
    for b in range(1, 5):
        entries.append({"binding": b, "visibility": wgpu.ShaderStage.COMPUTE,
                        "buffer": {"type": wgpu.BufferBindingType.storage}})
    bgl = device.create_bind_group_layout(entries=entries)
    pl = device.create_pipeline_layout(bind_group_layouts=[bgl])

    module = make_shader(device, I, H, O, PK)
    pipes = {}
    for name in KERNELS:
        pipes[name] = device.create_compute_pipeline(
            layout=pl, compute={"module": module, "entry_point": name})

    def e(binding, buf, size):
        return {"binding": binding, "resource": {"buffer": buf, "offset": 0, "size": size}}

    chunk_bgs = []
    for k in range(len(chunks)):
        nc = chunks[k][1]
        chunk_bgs.append(device.create_bind_group(layout=bgl, entries=[
            e(0, params[k], 16), e(1, W[k], nc * BW * 4),
            e(2, X, x_size), e(3, HS, hs_size), e(4, OUT, out_size)]))
    inputs_bg = device.create_bind_group(layout=bgl, entries=[
        e(0, inputs_params, 16), e(1, W[0], chunks[0][1] * BW * 4),
        e(2, X, x_size), e(3, HS, hs_size), e(4, OUT, out_size)])

    step_name = "brain_step_float" if PK in (1, 2) else "brain_step_int"

    return {"mode": mode, "PK": PK, "L": L, "I": I, "O": O, "H": H, "n": n,
            "chunks": chunks, "per_chunk": per_chunk,
            "X": X, "HS": HS, "OUT": OUT, "W": W, "all_buffers": all_buffers,
            "pipes": pipes, "chunk_bgs": chunk_bgs, "inputs_bg": inputs_bg, "step_name": step_name}


def run_setup(device, case, H):
    L = case["L"]

    # a. layout_info, cross-check the GPU's offsets against Python's.
    enc = device.create_command_encoder()
    cp = enc.begin_compute_pass()
    cp.set_pipeline(case["pipes"]["layout_info"])
    cp.set_bind_group(0, case["inputs_bg"])
    cp.dispatch_workgroups(1, 1, 1)
    cp.end()
    device.queue.submit([enc.finish()])

    words = np.frombuffer(device.queue.read_buffer(case["OUT"], 0, 28), np.uint32)[:7]
    expect = [L["BW"], L["OFF_WIN"], L["OFF_WHH"], L["OFF_WOUT"],
              L["OFF_BH"], L["OFF_BO"], L["BW_RAW"]]
    if [int(w) for w in words] != expect:
        raise RuntimeError("layout mismatch: GPU %r vs python %r" % (words.tolist(), expect))
    print("LAYOUT OK mode=%s H=%d BW=%d chunks=%d per_chunk=%d" % (
        case["mode"], H, L["BW"], len(case["chunks"]), case["per_chunk"]))

    # b. init_inputs, c. init_brain for every chunk, d. clear HS to zeros.
    enc = device.create_command_encoder()
    cp = enc.begin_compute_pass()
    cp.set_pipeline(case["pipes"]["init_inputs"])
    cp.set_bind_group(0, case["inputs_bg"])
    x, y = word_dispatch(case["n"] * case["I"])
    cp.dispatch_workgroups(x, y, 1)
    cp.set_pipeline(case["pipes"]["init_brain"])
    for bg, chunk in zip(case["chunk_bgs"], case["chunks"]):
        cp.set_bind_group(0, bg)
        x, y = word_dispatch(chunk[1] * L["BW"])
        cp.dispatch_workgroups(x, y, 1)
    cp.end()
    device.queue.submit([enc.finish()])
    enc = device.create_command_encoder()
    enc.clear_buffer(case["HS"])
    device.queue.submit([enc.finish()])


def run_step(device, case):
    enc = device.create_command_encoder()
    cp = enc.begin_compute_pass()
    cp.set_pipeline(case["pipes"][case["step_name"]])
    for bg, chunk in zip(case["chunk_bgs"], case["chunks"]):
        cp.set_bind_group(0, bg)
        x, y = step_dispatch(chunk[1])
        cp.dispatch_workgroups(x, y, 1)
    cp.end()
    device.queue.submit([enc.finish()])


def sync(device, case):
    device.queue.read_buffer(case["OUT"], 0, 256)


def decode(words, rows, cols, PK):
    words = np.ascontiguousarray(words)
    n = words.shape[0]
    if PK == 1:
        return words.view(np.float32).reshape(n, rows, cols).astype(np.float64)
    if PK == 2:
        return words.view(np.float16).reshape(n, rows // 2, cols, 2).transpose(
            0, 1, 3, 2).reshape(n, rows, cols).astype(np.float64)
    return words.view(np.int8).reshape(n, rows // 4, cols, 4).transpose(
        0, 1, 3, 2).reshape(n, rows, cols).astype(np.int64)


def reference(blocks, X, L, I, H, O, PK, n):
    Win = decode(blocks[:, L["OFF_WIN"]:L["OFF_WHH"]], I, H, PK)
    Whh = decode(blocks[:, L["OFF_WHH"]:L["OFF_WOUT"]], H, H, PK)
    Wout = decode(blocks[:, L["OFF_WOUT"]:L["OFF_BH"]], H, O, PK)
    bh = np.ascontiguousarray(blocks[:, L["OFF_BH"]:L["OFF_BO"]])
    bo = np.ascontiguousarray(blocks[:, L["OFF_BO"]:L["BW_RAW"]])
    x = np.ascontiguousarray(X)
    if PK == 4:
        bh = bh.view(np.int32).astype(np.int64)
        bo = bo.view(np.int32).astype(np.int64)
        x = x.view(np.int32).astype(np.int64)

        def act(a):
            return np.clip(a >> 9, -127, 127)
    else:
        bh = bh.view(np.float32).astype(np.float64)
        bo = bo.view(np.float32).astype(np.float64)
        x = x.view(np.float32).astype(np.float64)

        def act(a):
            return np.tanh(np.clip(a, -15.0, 15.0))

    h = np.zeros((n, H), dtype=x.dtype)
    out = None
    for _ in range(2):
        h_new = act(bh + np.einsum("nk,nkj->nj", x, Win) + np.einsum("nk,nkj->nj", h, Whh))
        out = act(bo + np.einsum("nk,nkj->nj", h_new, Wout))
        h = h_new
    return h, out


def check_mode(device, mode, I, H, O, n, seed, max_bytes):
    case = build_case(device, mode, I, H, O, n, seed, 300, max_bytes)
    run_setup(device, case, H)
    for _ in range(2):
        run_step(device, case)

    L = case["L"]
    BW = L["BW"]
    blocks = np.concatenate([np.frombuffer(device.queue.read_buffer(w, 0, w.size),
                                           np.uint32) for w in case["W"]]).reshape(n, BW)
    X = np.frombuffer(device.queue.read_buffer(case["X"], 0, case["X"].size), np.uint32).reshape(n, I)
    HS = np.frombuffer(device.queue.read_buffer(case["HS"], 0, case["HS"].size), np.uint32).reshape(n, H)
    OUT = np.frombuffer(device.queue.read_buffer(case["OUT"], 0, case["OUT"].size), np.uint32).reshape(n, O)

    h_ref, out_ref = reference(blocks, X, L, I, H, O, case["PK"], n)

    hs_g = np.ascontiguousarray(HS)
    out_g = np.ascontiguousarray(OUT)
    if case["PK"] == 4:
        hs_g = hs_g.view(np.int32).astype(np.int64)
        out_g = out_g.view(np.int32).astype(np.int64)
        ok = bool(np.array_equal(hs_g, h_ref) and np.array_equal(out_g, out_ref))
        maxdiff = max(int(np.max(np.abs(hs_g - h_ref))), int(np.max(np.abs(out_g - out_ref))))
    else:
        hs_g = hs_g.view(np.float32).astype(np.float64)
        out_g = out_g.view(np.float32).astype(np.float64)
        maxdiff = max(float(np.max(np.abs(hs_g - h_ref))), float(np.max(np.abs(out_g - out_ref))))
        ok = maxdiff <= 1e-3

    print("CHECK mode=%s H=%d n=%d maxdiff=%s %s" % (mode, H, n, maxdiff, "PASS" if ok else "FAIL"))
    for buf in case["all_buffers"]:
        buf.destroy()
    return ok


def time_mode(device, mode, I, H, O, n, seed, chunk_opt, steps, warmup, max_bytes):
    case = build_case(device, mode, I, H, O, n, seed, chunk_opt, max_bytes)
    run_setup(device, case, H)
    for _ in range(warmup):
        run_step(device, case)
    sync(device, case)
    t0 = time.perf_counter()
    for _ in range(steps):
        run_step(device, case)
    sync(device, case)
    t1 = time.perf_counter()
    ms = (t1 - t0) * 1000.0 / steps
    L = case["L"]
    weight_bytes = n * L["BW"] * 4
    params = I * H + H * H + H * O + H + O
    print("RESULT mode=%s H=%d params=%d n=%d chunks=%d weights_MB=%.0f ms_per_step=%.2f GB_per_s=%.1f brain_steps_per_s=%.1f"
          % (mode, H, params, n, len(case["chunks"]), weight_bytes / 1e6, ms,
             weight_bytes / 1e9 / (ms / 1000.0), 1000.0 / ms))
    for buf in case["all_buffers"]:
        buf.destroy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modes", default="f32,f16,i8")
    ap.add_argument("--H", default="8,32,60")
    ap.add_argument("--I", type=int, default=64)
    ap.add_argument("--O", type=int, default=40)
    ap.add_argument("--n", type=int, default=255000)
    ap.add_argument("--steps", type=int, default=50)
    ap.add_argument("--warmup", type=int, default=5)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--chunk", type=int, default=0)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    Hs = [int(h) for h in args.H.split(",") if h.strip()]

    adapter, device = make_device()
    max_bytes = min(adapter.limits["max-buffer-size"],
                    adapter.limits["max-storage-buffer-binding-size"])

    all_ok = True
    if args.check:
        for mode in modes:
            for H in Hs:
                all_ok &= check_mode(device, mode, args.I, H, args.O, 1000, args.seed, max_bytes)
        print("ALL CHECKS PASSED" if all_ok else "SOME CHECKS FAILED")
        sys.exit(0 if all_ok else 1)
    else:
        for mode in modes:
            for H in Hs:
                time_mode(device, mode, args.I, H, args.O, args.n, args.seed,
                          args.chunk, args.steps, args.warmup, max_bytes)


if __name__ == "__main__":
    main()
