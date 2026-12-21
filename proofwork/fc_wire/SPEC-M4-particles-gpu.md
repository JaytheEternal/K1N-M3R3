# SPEC M4: PARTICLES on the graphics card, in whole numbers (Kinmere v0.2, part 2)
Written by Claude 2026-12-08 5:36 AM EST. Status: v1.0 APPROVED (Owner 12/8 ~5:5x AM: section 0 OK, "start WGSL").
Python = local agents; particles.wgsl = Claude (never edited by workers). M3 files (field.wgsl, field_cpu.py,
field_gpu.py, test_field.py) are NOT changed: M4 uses them as they are.
Purpose: the v0.1 particle rules (cpu-sim\SPEC-v0-cpu-sim.md steps 4-8) on the GPU, with the same three promises as M3:
1. energy conserved EXACTLY (ledger error 0); 2. same start = bit-identical run (rewind); 3. GPU == CPU answer key
EXACTLY (np.array_equal on field AND particles) after every step.

## 0. Design choices (plain English; the Owner decides)
- Positions and velocities are WHOLE NUMBERS too ("fixed-point": 1 unit = 1/65536 of a cell). This keeps promise 3
  for particles (decimals on a GPU can round differently from the CPU).
- Random numbers come from the same hash as M3 (pcg), keyed by slot, step and "stream". The bell-curve noise is the
  sum of four even random numbers (very close to a true bell curve; never beyond about 3.5 sigma).
- Shared food: when the particles in one cell ask for more than the cell holds, each gets its fair share
  (request x available / total requests, rounded down). Same rule as v0.1, in whole numbers.
- Births: the k-th splitting particle (in slot order) gets the k-th empty slot (lowest first). Same rule as v0.1;
  on the GPU this uses a "prefix sum" (counting what comes before each slot), so thread order never matters.
- Death: a particle dies when its energy falls below death_q quanta (with v0.1's e_death = 1e-6 that is 1 quantum,
  i.e. "dies at zero"). Its leftover energy goes to the detritus channel.
- Absorb and write vectors (a, w) are whole numbers that add up to exactly 65536 (= 1.0).

## 1. Files (folder gpu\)
- particles.wgsl: GPU kernels (Claude). Entry points listed in section 6.
- check_world_wgsl.py: compiles particles.wgsl with the explicit layout (section 6); prints COMPILE OK.
- world_cpu.py: integer CPU answer key + shared helpers. numpy + math only. Imports field_cpu as fc.
- world_gpu.py: runs field (via field_gpu.GpuField) + particles.wgsl. Imports world_cpu as wc, field_cpu as fc.
- test_world.py: fixed tests (plain Python, no pytest).

## 2. Units and parameters (world_cpu.py)
Energy quantum Q = 2**20 (as M3). Position/velocity unit = 1/65536 cell. Simplex unit A1 = 65536.
`WorldParams` dataclass, defaults (field part = M3's FieldParams; particle part = v0.1's Params):
G=128, F=4, Q=2**20, D=0.1, decay=0.001, sun_S=200.0, sun_sigma=10.0, sun_radius=30.0, sun_omega=0.01,
sun_phases=8, field_init=0.01, seed=1, n0=5000, capacity=20000, absorb_r=0.5, write_frac=0.01, c_basal=0.01,
c_move=0.05, v_damp=0.9, taxis_gain=0.5, noise=0.1, vmax=1.0, split_at=2.0, e_death=1e-6, e_init=1.0,
mut_sigma=0.05, split_sigma=0.5.
Derived (set in __post_init__; names EXACTLY):
- ar16 = round(absorb_r*65536)   assert 0 <= ar16 <= 65536
- wf16 = round(write_frac*65536)  assert 0 <= wf16 <= 65536
- tg16 = round(taxis_gain*65536)  assert 0 <= tg16 < 2**24
- vd16 = round(v_damp*65536)      assert 0 <= vd16 <= 65536
- n16 = round(noise*65536)        assert 0 <= n16 < 2**24
- vmax16 = round(vmax*65536)      assert 1 <= vmax16 <= 2**20
- cm16 = round(c_move*65536)      assert 0 <= cm16 < 2**20
- cb_q = round(c_basal*Q); death_q = max(1, round(e_death*Q)); split_q = round(split_at*Q); e_init_q = round(e_init*Q)
  assert 0 <= cb_q < 2**32, 2 <= split_q < 2**32, 0 <= e_init_q < 2**32
- ms16 = round(mut_sigma*65536); so16 = round(split_sigma*65536)   (both assert 0 <= x < 2**24)
- L = G * 65536 (position range); NROWS = 6 + 3*F
- asserts: Q == 2**20; 2 <= F <= 64; 1 <= G <= 4096; 1 <= capacity <= 16000000; 0 <= n0 <= capacity
- method field_params() -> fc.FieldParams(G=G, F=F, Q=Q, D=D, decay=decay, sun_S=sun_S, sun_sigma=sun_sigma,
  sun_radius=sun_radius, sun_omega=sun_omega, sun_phases=sun_phases, field_init=field_init, seed=seed)
Particle state = ONE uint32 array `parts`, shape (NROWS, capacity) (row-major: row r, slot i):
  row 0 px, 1 py (uint32, 0 <= x < L), 2 vx, 3 vy (int32 stored as uint32 bits: use .view(np.int32)),
  4 e (uint32 quanta), 5 alive (0/1), 6..6+F-1 a (absorb, column sums to 65536),
  6+F..6+2F-1 w (write, column sums to 65536), 6+2F..6+3F-1 gr (last step's absorb grants, scratch but compared).
Constants (module level): ROW_PX=0, ROW_PY=1, ROW_VX=2, ROW_VY=3, ROW_E=4, ROW_ALIVE=5, ROW_A=6;
ROW_W and ROW_GR depend on F: row_w(F) = 6+F, row_gr(F) = 6+2F.
Rule: a dead slot has e = 0. Rows of a dead slot are never written, except by a birth into that slot (section 4 step 9).

## 3. Shared helpers (world_cpu.py; world_gpu.py and the tests IMPORT these, never copy them)
M = 0xFFFFFFFF. Use fc.pcg (M3). All integer math in np.int64 / np.uint64 as stated; Python ints for scalars.
- hash3(slots, key, stream) -> np.uint64 array: sub = int(fc.pcg(np.array([(key ^ stream) & M]))[0]);
  return fc.pcg(np.asarray(slots).astype(np.uint64) ^ np.uint64(sub)).
- gauss(slots, key, stream) -> np.int64 array (about normal, sigma = 65536):
    a = hash3(slots, key, stream).astype(np.int64); b = hash3(slots, key, stream + 1).astype(np.int64)
    s = (a & 0xFFFF) + (a >> 16) + (b & 0xFFFF) + (b >> 16)
    return ((s - 131070) * 1774) >> 10          (int64, >> is a floor shift; range -227069..227068)
- isqrt64(x) -> np.int64 array, exact floor(sqrt(x)) for 0 <= x < 2**62:
    r = np.floor(np.sqrt(x.astype(np.float64))).astype(np.int64)
    then repeat until no change: r = np.where(r * r > x, r - 1, r); r = np.where((r + 1) * (r + 1) <= x, r + 1, r)
- renorm16(x) -> np.int64 array, same shape (F, n). x = int64 >= 0. Each column sums to EXACTLY 65536:
    S = x.sum(axis=0); y = (x * 65536) // np.maximum(S, 1)
    deficit = 65536 - y.sum(axis=0); m = np.argmax(x, axis=0)  (first max); y[m, cols] += deficit
    for columns with S == 0: y[:, col] = 65536 // F, then y[0, col] += 65536 - F * (65536 // F)
- mutate16(v, slots, key, base, ms16) -> int64 (F, n). v = (F, n) column simplex rows, slots = parent slots (n,):
    noise[c] = (gauss(slots, key, base + 2*c) * ms16) >> 16   for c in range(F)
    return renorm16(np.maximum(v.astype(np.int64) + noise, 0))
- blank_parts(p) -> np.zeros((p.NROWS, p.capacity), np.uint32).
- put_particle(parts, p, slot, x, y, e, a, w, vx=0, vy=0): sets column `slot`: px=x, py=y,
  vx/vy = np.int32(v).view(np.uint32), e, alive=1, a rows = a, w rows = w, gr rows = 0. (a, w: F ints summing 65536.)
- make_initial_parts(p) -> parts: blank_parts; kinit = fc.step_key(p.seed, M) (t = 2**32-1 is never a real step);
  s = np.arange(p.n0); px = hash3(s, kinit, 1001) % L; py = hash3(s, kinit, 1002) % L; e = e_init_q; alive = 1;
  a[c] = renorm16(stack over c of (hash3(s, kinit, 1100 + c) & 0xFFFF) + 1); w likewise with streams 1200 + c;
  vx = vy = 0; gr = 0.
Stream numbers in a step: noise x 1 (uses 1, 2), noise y 3 (3, 4), child offset x 5 (5, 6), child offset y 7 (7, 8),
mutate a base 16 (16 .. 16+2F-1), mutate w base 144 (144 .. 144+2F-1).

## 4. One world step (exact order; identical CPU and GPU)
1-3. FIELD: Lf = field.step() (M3: sun, diffuse, decay). t = Lf["t"], key = fc.step_key(seed, t).
   Use ONLY Lf's t, sun_in, decay_out and overflow (its own totals do not see the particle steps).
Then, on the field after decay, ff = field as uint64 flat (index c*G*G + x*G + y), GG = G*G, and over the alive
slots in ascending order (idx = np.flatnonzero(alive == 1)); cell = (px >> 16) * G + (py >> 16); k[c] = c*GG + cell:
4. ABSORB: fv[c] = ff[k[c]]; req[c] = (fv[c] * (a[c] * ar16)) >> 32 (uint64; a*ar16 computed in uint64 first).
   demand = zeros(F*GG, uint64); np.add.at(demand, k, req) (all channels, all alive particles).
   D = demand[k]; gr[c] = req where D <= fv, else (req * fv) // np.maximum(D, 1). Store gr in rows 6+2F..
   (alive slots only).
   e_new = e + sum_c gr (uint64): if e_new > M anywhere: overflow = True; e = e_new & M.
   absorbed = sum of all gr. np.subtract.at(ff, k, gr) (never goes below 0).
5. WRITE: amount = (e * wf16) >> 16 (e after step 4); wr[c] = (amount * w[c]) >> 16; e -= sum_c wr.
   np.add.at(ff, k, wr); written = sum of all wr. If ff.max() > M: overflow = True. ff &= M.
6. MOVE + PAY: f0 = ff channel 0 (G, G) as int64. xm, xp, ym, yp = neighbours of (px>>16, py>>16) with wrap.
   tx = ((f0[xp, cy] - f0[xm, cy]) * tg16) >> 21;  ty = ((f0[cx, yp] - f0[cx, ym]) * tg16) >> 21   (int64 floor shift)
   vx1 = ((vx * vd16) >> 16) + tx + ((gauss(idx, key, 1) * n16) >> 16);  vy1 likewise with ty and stream 3.
   vx1 = np.clip(vx1, -2**30, 2**30); vy1 likewise (keeps every product below 2**63).
   s2 = vx1*vx1 + vy1*vy1. Where s2 > vmax16*vmax16: s = isqrt64(s2); vx1 = sign(vx1) * ((|vx1| * vmax16) // s),
   vy1 likewise (TRUNCATE toward zero: work on the absolute value, then put the sign back; divide by
   np.maximum(s, 1) when computing for all particles with np.where).
   Store vx, vy (int32). px = (px + vx1) mod L, py = (py + vy1) mod L (np.mod on int64: result in [0, L)).
   s2c = vx1*vx1 + vy1*vy1 using the FINAL vx1, vy1 (after the clip AND the vmax rescale); cost = cb_q + ((s2c * cm16) >> 28); paid = min(cost, e); e -= paid.
   metabolism_out = sum of paid.
7. DEATH: alive slots with e < death_q: ncell = (px>>16)*G + (py>>16) (NEW position); np.add.at(ff, GG + ncell, e);
   detritus = sum of those e; deaths = their count; e = 0; alive = 0. If ff.max() > M: overflow = True. ff &= M.
   Store field = ff as uint32 (F, G, G) back into the field object.
8. SPLIT FLAGS (after step 7, over ALL slots): spl = np.flatnonzero((alive == 1) & (e >= split_q));
   free = np.flatnonzero(alive == 0); nb = min(len(spl), len(free)). n_split = len(spl); n_free = len(free).
9. BIRTHS for k in range(nb) (vectorise): i = spl[k], j = free[k]:
   ce = e[i] >> 1; e[i] -= ce; e[j] = ce; alive[j] = 1; vx[j] = vy[j] = 0;
   px[j] = (px[i] + ((gauss(i, key, 5) * so16) >> 16)) mod L; py[j] likewise with stream 7;
   a[:, j] = mutate16(a[:, i], i, key, 16, ms16); w[:, j] = mutate16(w[:, i], i, key, 144, ms16). gr[:, j] unchanged.
   births = nb.
10. TOTALS: field_sum = int(field.sum(dtype=np.uint64)); parts_sum = int(e[alive == 1].sum(dtype=np.uint64));
   n_alive = count of alive. total_after = field_sum + parts_sum.
Ledger dict (Python ints; overflow bool) with EXACTLY these keys:
{"t", "total_before", "sun_in", "decay_out", "metabolism_out", "total_after", "error", "overflow",
 "absorbed", "written", "detritus", "births", "deaths", "n_alive"}
sun_in, decay_out from Lf; overflow = Lf["overflow"] or any particle overflow; total_before = the world total kept
from before the step; error = total_after - (total_before + sun_in - decay_out - metabolism_out). MUST be 0.

## 5. Classes (same interface)
`CpuWorld(p)` in world_cpu.py and `GpuWorld(p)` in world_gpu.py (p = WorldParams):
- attributes p, t (starts 0), fld (fc.CpuField(p.field_params()) / field_gpu.GpuField(p.field_params())).
  Constructor builds everything, then calls reset().
- reset(): fld.reset(); parts = make_initial_parts(p); t = 0; keep total = field total + sum of alive e.
- set_parts(arr) / get_parts() -> uint32 (NROWS, capacity) copy.  set_field(arr) / get_field() -> uint32 (F, G, G).
  Both setters recompute the kept total.  total() -> int.  n_alive() -> int.  step() -> ledger (section 4).
- CpuWorld: CpuField.step() replaces fld.field with a NEW array: always read fld.field AFTER fld.step().
GpuWorld extras: device_name (= fld.device_name); math_check(key) -> (g, r, q): runs entry point math_check with
step key = key; returns g = int32 array (capacity,), r = uint32 (capacity,), q = uint32 (capacity,) read from parts
rows 0, 1, 2. It OVERWRITES the particle state (call reset() after). CPU reference for slot i (Python ints):
  g = gauss(np.arange(cap), key, 1); n_i = (pcg(i) << 22) | i; r_i = isqrt(n_i); d_i = pcg(i ^ 0x5bd1e995) | 1;
  q_i = (n_i // d_i) & M.

## 6. GPU details (world_gpu.py)
- self.fld = field_gpu.GpuField(p.field_params()); self.device = self.fld.device (ONE device for everything).
- Buffers (usage from wgpu.BufferUsage; STORAGE ones also COPY_SRC|COPY_DST):
  pparams UNIFORM|COPY_DST, 96 bytes = 24 uint32 in this order: G, F, capacity, GG, n_blocks, pgx, n_cells, cgx, L,
    ar16, wf16, tg16, vd16, n16, vmax16, cm16, cb_q, death_q, split_q, ms16, so16, 0, 0, 0. Written once.
  pstep UNIFORM|COPY_DST, 16 bytes = 4 uint32: key, t, 0, 0. Written before every particle pass.
  parts STORAGE, 4*NROWS*capacity bytes.  demand STORAGE, 8*F*GG bytes (must start all zero; kernels keep it zero).
  ptot STORAGE, 96 bytes = 12 uint64: absorbed, written, metabolism, detritus, deaths, births, field_sum, parts_sum,
    n_alive, overflow, n_split, n_free.  scan STORAGE, 8*capacity bytes.  blocks STORAGE, 8*(n_blocks+1) bytes.
  free_list STORAGE, 4*capacity bytes.
- Sizes: n_pg = ceil(capacity/256); n_blocks = n_pg; pgx = min(n_pg, 65535); pgy = ceil(n_pg/pgx).
  n_cells = F*GG; n_cg = ceil(n_cells/256); cgx = min(n_cg, 65535); cgy = ceil(n_cg/cgx).
- EXPLICIT layout (all particle entry points share it; do NOT use layout="auto" here):
  bgl = device.create_bind_group_layout(entries=[{"binding": b, "visibility": wgpu.ShaderStage.COMPUTE,
  "buffer": {"type": T}} for b in 0..8]) with T = wgpu.BufferBindingType.uniform for b = 0, 1 and
  wgpu.BufferBindingType.storage for b = 2..8. pl = device.create_pipeline_layout(bind_group_layouts=[bgl]);
  pipelines: device.create_compute_pipeline(layout=pl, compute={"module": pmod, "entry_point": NAME}).
  Bindings: 0 pparams, 1 pstep, 2 field (the field buffer that is CURRENT after fld.step()), 3 parts, 4 demand,
  5 ptot, 6 scan, 7 blocks, 8 free_list. Make TWO bind groups (field = fld.fields[0] or fld.fields[1]); every
  particle pipeline uses the one whose field buffer is fld.fields[fld.cur] at that moment.
- Entry points and dispatch, in this order, in ONE compute pass per step: p_demand PG, p_grant PG, p_apply PG,
  p_write PG, p_move_death PG, s_local PG, s_blocks (1, 1, 1), s_scatter PG, s_birth PG, sum_parts PG, sum_field CG.
  PG = dispatch_workgroups(pgx, pgy, 1); CG = dispatch_workgroups(cgx, cgy, 1). (math_check: PG, test only.)
- step(): Lf = self.fld.step(); t = Lf["t"]; key = fc.step_key(p.seed, t); write pstep [key, t, 0, 0];
  enc = device.create_command_encoder(); enc.clear_buffer(ptot); the pass above; submit; read ptot as 12 uint64
  (np.frombuffer(device.queue.read_buffer(ptot), dtype=np.uint64)); build the ledger (overflow = Lf["overflow"] or
  ptot[9] != 0; total_after = ptot[6] + ptot[7]; n_alive = ptot[8]; births = ptot[5]; deaths = ptot[4]);
  keep total_after as the new total; self.t = t + 1.
- reset(): fld.reset(); write make_initial_parts(p) to parts; clear demand (encoder with enc.clear_buffer(demand),
  then submit); t = 0; total as section 5.
- set_parts / get_parts: queue.write_buffer(parts, 0, contiguous uint32) / read_buffer(parts) reshaped (NROWS, cap).
- set_field / get_field: fld.set_field / fld.get_field (then recompute the kept total).

## 7. Fixed tests (test_world.py)
Plain Python. `PASS <name>` / `FAIL <name>: <reason>` per check; end `ALL TESTS PASSED` or `FAILS: <n>`; exit code.
Flags: --cpu = parts 1-16 only (never import world_gpu); --perf = also the perf part. Default = parts 1-24.
Import world_gpu ONLY inside GPU parts. Each part in try/except (exception = FAIL with the error text).
small(**kw): d = dict(G=32, F=4, sun_sigma=3.0, sun_radius=8.0, n0=400, capacity=2048); d.update(kw);
  return wc.WorldParams(**d)   (v1.0 fix 12/8 6:5x AM: passing n0/capacity twice was a TypeError).
quiet(**kw) = small(n0=0, D=0.0, decay=0.0, sun_S=0.0, absorb_r=0.0, write_frac=0.0, c_basal=0.0, c_move=0.0,
  noise=0.0, taxis_gain=0.0, **kw)  (kw overrides: build the dict, then update it with kw).
A0 = [65536, 0, 0, 0]. Q = 2**20. Unit setups (parts 7-14) use blank_parts + put_particle + set_parts.
"A particle at cell (x, y)" means px = x*65536, py = y*65536; with no cell given use cell (10, 10).
a = A0 and w = A0 unless given. Field values are read with get_field() as [channel, x, y].
1 params: wc.WorldParams(): ar16 32768, wf16 655, tg16 32768, vd16 58982, n16 6554, vmax16 65536, cm16 3277,
  cb_q 10486, death_q 1, split_q 2097152, e_init_q 1048576, ms16 3277, so16 32768, L 8388608, NROWS 18;
  field_params() is an fc.FieldParams with G 128, F 4, seed 1.
2 gauss: g = wc.gauss(np.arange(100000), 12345, 1): dtype int64; abs(mean) < 0.02*65536; abs(std/65536 - 1) < 0.02;
  min >= -227069 and max <= 227068; a second call is equal.
3 renorm: rng = np.random.default_rng(5); for F in (2, 4, 32): x = rng.integers(0, 100000, (F, 300)); x[:, 0] = 0;
  y = wc.renorm16(x): every column sums to 65536; y.min() >= 0; column 0 is uniform (65536 // F, rest on row 0).
4 isqrt: rng = np.random.default_rng(6); v = np.concatenate([rng.integers(0, 2**54, 10000), (k*k for k in 0..999), (k*k - 1 for k in 1..999)])
  (int64); wc.isqrt64(v) equals [math.isqrt(int(x)) for x in v].
5 init: w = wc.CpuWorld(small()); n_alive == 400; P = w.get_parts(): for slots < 400: e == 1048576, px and py < L,
  vx == vy == 0, a and w columns sum 65536; slots >= 400: every row 0; w.total() == field total + 400*1048576.
6 cpu_ledger: w = CpuWorld(small()); 300 steps: every error == 0 and overflow False; print total births and deaths.
7 absorb_share: w = CpuWorld(quiet(absorb_r=1.0)); 100 particles at x = 5*65536+100, y = 7*65536+100, e = Q,
  a = A0, w = A0 (slots 0..99). One step: field[0,5,7] == 86; every e == 1048680; every gr row 0 == 104; error 0.
8 write: w = CpuWorld(quiet(write_frac=0.5)); one particle at cell (3,4), e = 1000000, w = [16384,16384,32768,0]:
  field[:,3,4] == [10486+125000, 10486+125000, 10486+250000, 10486]; e == 500000; written == 500000; error 0.
9 move: w = CpuWorld(quiet(v_damp=1.0)); slot 0: x = 10, y = 5*65536, vx = -20, vy = 3*65536, e = Q;
  slot 1: x = 2, y = 0, vx = -5, vy = 0, e = Q. One step: slot 0 px == 4, py == 393216, vx == -6, vy == 65536;
  slot 1 px == 2097149, py == 0, vx == -5; error 0.
10 cost: w = CpuWorld(quiet(v_damp=1.0, c_basal=0.01, c_move=0.05)); one particle vx = 65536, vy = 0, e = Q:
  e == 985658; metabolism_out == 62918; error 0.
11 death: w = CpuWorld(quiet(e_death=0.5)); one particle at cell (2,3), e = 262144: alive == 0, e == 0,
  field[1,2,3] == 10486 + 262144; deaths == 1; detritus == 262144; error 0.
12 split: w = CpuWorld(quiet()); slot 0 e = 3*Q: n_alive == 2; e[0] == e[1] == 1572864; slot 1 vx == vy == 0;
  slot 1 a and w columns sum 65536; births == 1; error 0.
13 split_order: w = CpuWorld(quiet(capacity=16)); slots 0 (e = Q), 2, 5, 9 (e = 3*Q): alive slots ==
  [0, 1, 2, 3, 4, 5, 9]; e[1] == e[3] == e[4] == 1572864; births == 3.
14 full: w = CpuWorld(quiet(n0=50, capacity=50, e_init=3.0)): one step: n_alive == 50, births == 0, every e == 3*Q.
15 cpu_determinism: two CpuWorld(small()), 50 steps: identical ledgers, get_parts and get_field.
16 wrap: w = CpuWorld(small()); 200 steps: all alive px, py < L.
17 gpu_math: g = GpuWorld(small()); (gg, r, q) = g.math_check(987654321): equal to the section 5 reference for all
  2048 slots. Print g.device_name.
18 gpu_equals_cpu: small(): CpuWorld + GpuWorld, 200 steps: after EVERY step ledgers equal, get_parts equal,
  get_field equal. On failure report the step and the first differing parts row.
19 gpu_ledger: GpuWorld(small()), 300 steps: error == 0 and overflow False every step.
20 gpu_unit_cases: the setups of parts 7-14 on GpuWorld AND CpuWorld: after one step ledgers, parts, fields equal.
21 gpu_determinism: two GpuWorld(small()), 100 steps: identical ledgers, parts, fields.
22 gpu_roundtrip: random parts (rng.integers, then alive row set to 0/1 and e = 0 where alive == 0) and random field:
  set then get returns the same arrays; total() == field sum + sum of e where alive.
23 gpu_scan_big: p = wc.WorldParams(G=64, F=4, sun_sigma=3.0, sun_radius=8.0, n0=60000, capacity=70000,
  e_init=3.0) (274 blocks): 3 steps CPU vs GPU equal (ledgers, parts, fields); first step births == 10000.
24 gpu_overflow: quiet(absorb_r=1.0) on both: field[0,3,3] = 1000 (set_field), one particle at cell (3,3),
  e = 2**32 - 100, a = A0: ledgers equal and overflow is True.
perf (only with --perf): p = wc.WorldParams(G=1024, F=32, n0=262144, capacity=524288); GpuWorld; 5 warm-up steps;
  time 100 steps; print "perf: <steps/s, 1 decimal> steps/s, <n_alive> alive, <F*G*G> cells, device <name>";
  check every ledger error == 0.
