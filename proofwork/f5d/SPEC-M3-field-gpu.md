# SPEC M3: the FIELD on the graphics card, in whole-number energy (Kinmere v0.2, part 1)
Written by Claude 2026-12-08 1:49 AM EST. Status: v1.0. Python = local agents; field.wgsl = Claude (never edited by workers).
Purpose: run the field part of a step (sun, diffuse, decay) on the GPU with energy stored as WHOLE NUMBERS ("quanta"):
1. energy is conserved EXACTLY: the ledger error is 0, not "tiny";
2. the same start gives a bit-identical run (needed for rewind);
3. the GPU result equals the CPU answer key EXACTLY (np.array_equal) after every step.
Particles come in M4. The float sim in cpu-sim\ (v0.1) stays as the behaviour reference.

## 1. Files (folder gpu\)
- field.wgsl: GPU kernels (Claude). Entry points: sun_add, diffuse_decay, hash_check.
- check_wgsl.py: compiles field.wgsl and builds the 3 pipelines; prints COMPILE OK.
- field_cpu.py: integer CPU answer key + shared helpers. numpy only.
- field_gpu.py: runs field.wgsl through wgpu. Same interface as the CPU class. Imports field_cpu for the helpers.
- test_field.py: fixed tests (plain Python, no pytest).

## 2. Units and parameters (field_cpu.py)
Quantum: Q = 2**20 quanta = 1 energy unit. Field cells hold uint32 quanta. All sums are Python int (or uint64).
`FieldParams` dataclass, defaults: G=128, F=4, Q=2**20, D=0.1, decay=0.001, sun_S=200.0, sun_sigma=10.0,
sun_radius=30.0, sun_omega=0.01, sun_phases=8, field_init=0.01, seed=1.
Derived values (properties or set in __post_init__; names EXACTLY):
- d16 = round(D * 65536); assert 0 <= 4 * d16 <= 65536
- dk = round(decay * 2**32); assert 0 <= dk < 2**31
- S_q = round(sun_S * Q); assert 0 <= S_q < 2**32
- R = math.ceil(3 * sun_sigma); W = 2 * R + 1; assert W <= G
- P = sun_phases
- init_q = round(field_init * Q)
Field layout: shape (F, G, G), index [c, x, y]. Flat index i = c*G*G + x*G + y (numpy C order).

## 3. Shared helpers (field_cpu.py; field_gpu.py IMPORTS these, never copies them)
M = 0xFFFFFFFF. All hash math in np.uint64, masked with M after each multiply/add.
- `pcg(v)`: v = numpy integer array (any int dtype). Returns np.uint64 array, values < 2**32:
    v = v.astype(np.uint64) & M
    s = (v * 747796405 + 2891336453) & M
    w = (((s >> ((s >> 28) + 4)) ^ s) * 277803737) & M
    return ((w >> 22) ^ w) & M
  (use np.uint64(...) for every constant). This equals the WGSL pcg in field.wgsl bit for bit.
- `step_key(seed, t)` -> int: k0 = pcg(np.array([seed]))[0]; return int(pcg(np.array([(t ^ int(k0)) & M]))[0]).
- `sun_cell(p, t)` -> (ix0, iy0, phase) ints: cx = (p.G/2 + p.sun_radius*math.cos(p.sun_omega*t)) % p.G;
  cy = (p.G/2 + p.sun_radius*math.sin(p.sun_omega*t)) % p.G; qx = math.floor(cx * p.P) % (p.G * p.P);
  qy likewise; ix0 = qx // p.P; iy0 = qy // p.P; phase = (qx % p.P) * p.P + (qy % p.P).
- `make_stamps(p)` -> np.uint32 array, shape (P*P, W, W). For phx in range(P), phy in range(P):
    a = np.arange(W) - R
    ddx = a + 0.5 - (phx + 0.5) / P            (varies along axis 0)
    ddy = a + 0.5 - (phy + 0.5) / P            (varies along axis 1)
    w = np.exp(-(ddx[:, None]**2 + ddy[None, :]**2) / (2 * sun_sigma**2))
    target = S_q * w / w.sum();  base = np.floor(target).astype(np.int64)
    rest = S_q - int(base.sum());  frac = (target - base).ravel()
    order = np.argsort(-frac, kind="stable");  flat = base.ravel(); flat[order[:rest]] += 1
    stamps[phx * P + phy] = flat.reshape(W, W)
  Every stamp sums EXACTLY to S_q. stamp[phase, dx, dy] goes to field[0, (ix0 - R + dx) % G, (iy0 - R + dy) % G].

## 4. One field step (exact order; identical in CPU and GPU)
key = step_key(p.seed, t). Work in np.uint64 copies; store back as np.uint32.
1. SUN: (ix0, iy0, phase) = sun_cell(p, t). xs = (ix0 - R + np.arange(W)) % G, ys likewise.
   f0 = field[0] as uint64; f0[np.ix_(xs, ys)] += stamps[phase]. sun_in = int(stamps[phase].sum()) (= S_q).
   If f0.max() > M: overflow = True. f0 &= M. field[0] = f0.
2. DIFFUSE (every channel, torus): f = field as uint64; q = (f * d16) >> 16;
   new = f - 4*q + roll(q, 1, axis=1) + roll(q, -1, axis=1) + roll(q, 1, axis=2) + roll(q, -1, axis=2).
   If new.max() > M: overflow = True. new &= M.
3. DECAY: i = np.arange(F*G*G, dtype=np.uint64).reshape(F, G, G); r = pcg(i ^ np.uint64(key));
   out = (new * np.uint64(dk) + r) >> np.uint64(32); field = (new - out).astype(np.uint32); decay_out = int(out.sum()).
4. t += 1.
Ledger dict, all values Python int except overflow (bool):
{"t": t before the step, "total_before", "sun_in", "decay_out", "total_after", "error", "overflow"}
total = int(field.sum(dtype=np.uint64)). error = total_after - (total_before + sun_in - decay_out). MUST be 0 when no overflow.

## 5. Classes (same interface)
`CpuField(p)` in field_cpu.py and `GpuField(p)` in field_gpu.py:
- attributes p, t (starts 0). Constructor builds everything, then calls reset().
- reset(): field = init_q in every cell, t = 0.
- set_field(arr): copy a uint32 (F, G, G) array in.   get_field() -> uint32 (F, G, G) copy.
- total() -> int.   step() -> ledger dict (section 4).
GpuField extras: device_name (str, adapter.info["device"]); hash_check(key) -> np.uint32 array of length F*G*G, equal to
pcg(np.arange(F*G*G) ^ key), computed ON THE GPU (entry point hash_check). It may overwrite the non-current field buffer.

## 6. GPU details (field_gpu.py)
- adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance");
  device = adapter.request_device_sync(required_features=["shader-int64", "shader-int64-atomic-all-ops"],
  required_limits={"max-buffer-size": adapter.limits["max-buffer-size"],
  "max-storage-buffer-binding-size": adapter.limits["max-storage-buffer-binding-size"]}).
- Buffers (usage flags from wgpu.BufferUsage):
  params: UNIFORM|COPY_DST, 32 bytes = 8 uint32 in this order: G, F, W, R, d16, dk, groups_x, n_cells. Written once.
  step: UNIFORM|COPY_DST, 16 bytes = 4 uint32: ix0, iy0, phase, key. Written before every step (queue.write_buffer).
  fieldA, fieldB: STORAGE|COPY_SRC|COPY_DST, 4*F*G*G bytes. One is "current", the other "next"; swap after each step.
  stamps: STORAGE|COPY_DST, make_stamps(p).ravel() as uint32 (create_buffer_with_data is fine). Written once.
  totals: STORAGE|COPY_SRC|COPY_DST, 32 bytes = 4 uint64: total, decay, sunin, overflow.
- n_cells = F*G*G; n_groups = ceil(n_cells / 256); groups_x = min(n_groups, 65535); groups_y = ceil(n_groups / groups_x).
- Pipelines: module = device.create_shader_module(code=open("field.wgsl").read()) (path next to field_gpu.py);
  device.create_compute_pipeline(layout="auto", compute={"module": module, "entry_point": NAME}).
  Bindings: 0 params, 1 step, 2 src (current field), 3 dst (next field), 4 stamps, 5 totals.
  With layout="auto" a bind group must list EXACTLY the bindings its entry point uses:
  sun_add: 0, 1, 2, 4, 5.   diffuse_decay: 0, 1, 2, 3, 5.   hash_check: 0, 1, 3.
  Entry form: {"binding": b, "resource": {"buffer": buf, "offset": 0, "size": buf.size}}.
  Make bind groups once per pipeline and per "which buffer is current" (A or B).
- step(): (ix0, iy0, phase) = sun_cell(p, t); key = step_key(p.seed, t); queue.write_buffer(step, 0, uint32 array);
  enc = device.create_command_encoder(); enc.clear_buffer(totals); one compute pass:
  sun_add with dispatch_workgroups(ceil(W*W / 64), 1, 1), then diffuse_decay with dispatch_workgroups(groups_x, groups_y, 1);
  pass.end(); queue.submit([enc.finish()]); read totals as 4 uint64 (np.frombuffer(device.queue.read_buffer(totals),
  dtype=np.uint64)). total_after = totals[0], decay_out = totals[1], sun_in = totals[2], overflow = totals[3] != 0.
  total_before = the total kept from before. Swap current/next. t += 1. Keep the new total.
- set_field(arr): queue.write_buffer(current, 0, arr as uint32 contiguous); keep total = int(arr.sum(dtype=np.uint64)).
- get_field(): np.frombuffer(device.queue.read_buffer(current), dtype=np.uint32).reshape(F, G, G).copy().
- hash_check(key): write step = [0, 0, 0, key]; bind group (0 params, 1 step, 3 = the NEXT buffer); dispatch
  (groups_x, groups_y, 1); read that buffer as uint32 and return it.

## 7. Fixed tests (test_field.py)
Plain Python. Prints `PASS <name>` / `FAIL <name>: <reason>` per check, then `ALL TESTS PASSED` or `FAILS: <n>`.
Flags: `--cpu` = run only parts 1-8 (no GPU import). `--perf` = also run the perf part. Default = parts 1-15.
Import field_gpu ONLY inside GPU parts. Helper: small(**kw) = fc.FieldParams(G=32, F=4, sun_sigma=3.0,
sun_radius=8.0, **kw) (W = 19 fits G = 32). Each part in try/except: an exception = FAIL with the error text.
1 stamps: p = small(); st = fc.make_stamps(p). shape == (64, 19, 19); dtype uint32; every stamp's int64 sum == p.S_q;
  for every phase, np.unravel_index(argmax) == (p.R, p.R).
2 pcg: h = fc.pcg(np.arange(1000)); all < 2**32; len(set(h.tolist())) == 1000; fc.pcg(np.arange(1000)) equal again.
3 sun_key: p = small(); for t in range(700): sun_cell in range (0 <= ix0, iy0 < G, 0 <= phase < 64);
  step_key(1, t) for t in range(700) are 700 different values.
4 cpu_reset: c = fc.CpuField(small()); c.total() == 4*32*32*c.p.init_q; get_field() dtype uint32, shape (4, 32, 32).
5 cpu_ledger: c = fc.CpuField(small()); 300 steps: every error == 0, overflow False, sun_in == p.S_q, ledger t == step no.
6 cpu_diffuse: p = small(sun_S=0.0, decay=0.0, field_init=0.0); c = fc.CpuField(p); a = zeros uint32 (4, 32, 32);
  a[2, 5, 7] = 1000000; c.set_field(a); c.step(); f = c.get_field(): f[2,5,7] == 599976 and f[2,4,7] == f[2,6,7] ==
  f[2,5,6] == f[2,5,8] == 100006 and channels 0, 1, 3 all zero. Then 50 more steps: total == 1000000 after each.
7 cpu_decay: p = fc.FieldParams(G=64, F=4, D=0.0, sun_S=0.0, sun_sigma=3.0, sun_radius=8.0); c = fc.CpuField(p);
  L = c.step(): every cell of the new field is init_q - 10 or init_q - 11 (init_q = 10486);
  abs(L["decay_out"] - L["total_before"] * p.dk / 2**32) < 2000; error == 0.
8 cpu_overflow: p = small(); c = fc.CpuField(p); ix0, iy0, _ = fc.sun_cell(p, 0); a = c.get_field();
  a[0, ix0, iy0] = 2**32 - 10; c.set_field(a); L = c.step(): L["overflow"] is True and no exception.
9 gpu_hash: g = GpuField(small()); h = g.hash_check(123456789); np.array_equal(h.astype(np.uint64),
  fc.pcg(np.arange(4*32*32, dtype=np.uint64) ^ np.uint64(123456789))). Print g.device_name.
10 gpu_equals_cpu: p = small(); c = fc.CpuField(p); g = GpuField(p); 200 steps: after EVERY step the two ledger dicts
  are equal and np.array_equal(g.get_field(), c.get_field()). On failure report the first step that differs.
11 gpu_ledger: g = GpuField(small()); 200 steps: error == 0, overflow False, sun_in == p.S_q every step.
12 gpu_determinism: two GpuField(small()); 100 steps each; identical ledger lists and identical final fields.
13 gpu_roundtrip: g = GpuField(small()); a = np.random.default_rng(3).integers(0, 2**20, (4, 32, 32)).astype(np.uint32);
  g.set_field(a); np.array_equal(g.get_field(), a) and g.total() == int(a.sum(dtype=np.uint64)).
14 gpu_big_2d: p = fc.FieldParams(G=2048, F=4); a = np.random.default_rng(4).integers(0, 2**24, (4, 2048, 2048))
  .astype(np.uint32); c = fc.CpuField(p); g = GpuField(p); both set_field(a); 2 steps: ledgers equal and fields equal.
  (16.7M cells > 65535*256, so this checks the 2-D dispatch.)
15 gpu_overflow: same as part 8 with GpuField: overflow True, no exception.
perf (only with --perf): p = fc.FieldParams(G=1024, F=32); g = GpuField(p); 5 warm-up steps; time 200 steps;
  print "perf: <steps/s, 1 decimal> steps/s, <F*G*G> cells, device <name>"; every ledger error == 0 (check).
