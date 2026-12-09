# SPEC v0: CPU reference sim (Neural Kimchi M1)
Written by Claude 2026-12-07 11:10 PM EST. Status: v0.1 (12/7 11:27 PM: velocity kept, wrap edge, image orientation). Code = local agents; this file is the contract.
Purpose: a small, exact, slow-but-correct NumPy sim. It is the ANSWER KEY for the later GPU (WGSL) version.
No neural nets yet (v0 = fixed chemistry). The one thing that must be perfect: ENERGY ACCOUNTING.

## 1. Files (folder `cpu-sim\` in the project folder)
- `nk_cpu.py`: the sim (NumPy only + Pillow for pictures). No other packages. Python 3.13.
- `test_nk_cpu.py`: fixed tests (written BEFORE the code, by a different model than the coder). Plain Python, no pytest.
  Prints `PASS <name>` / `FAIL <name>: <reason>` per test, then `ALL TESTS PASSED` only if all passed.
- `run.py`: `python -B run.py --steps 2000 --every 50 --out frames --seed 1` prints a ledger line every 100 steps and saves
  `frames/step_000050.png` etc.

## 2. State (all float64; fixed capacity, matches the future GPU layout)
`Params` dataclass, defaults:
G=128, F=4, n0=5000, capacity=20000, D=0.1, decay=0.001, sun_S=200.0, sun_sigma=10.0, sun_radius=30.0, sun_omega=0.01,
absorb_r=0.5, write_frac=0.01, c_basal=0.01, c_move=0.05, v_damp=0.9, taxis_gain=0.5, noise=0.1, vmax=1.0,
split_at=2.0, e_death=1e-6, e_init=1.0, field_init=0.01, mut_sigma=0.05.

`World(params, seed)` holds (attribute names EXACTLY: params, field, px, py, vx, vy, e, a, w, alive, t, rng; n0 may be 0):
- `field`: shape (F, G, G), >= 0. Channel 0 = light (sun), 1 = detritus (dead bodies), 2-3 = signals. Torus (wraps at edges).
  One unit of field value = one unit of energy.
- Particles, arrays of length `capacity`: `px, py` in [0, G); `vx, vy`; `e` (energy, >= 0); `a` (capacity, F) absorb
  vector; `w` (capacity, F) write vector; `alive` (bool). `a` and `w` rows are on the SIMPLEX: all >= 0, sum = 1.
- `rng = numpy.random.default_rng(seed)`; `t` = step counter (starts 0). Same seed = identical run.
- Start: `field[:] = field_init`; n0 particles at uniform random positions, `e = e_init`, velocity 0, `a` and `w` =
  random simplex rows (rng.dirichlet(ones(F))). All other slots dead (e = 0).

## 3. One step, in this exact order (`World.step()` returns the ledger dict, section 4)
1. SUN: centre cx = G/2 + sun_radius*cos(sun_omega*t), cy = G/2 + sun_radius*sin(sun_omega*t). Weights = Gaussian of the
   TORUS distance from each cell centre (i+0.5, j+0.5) to (cx, cy), sigma sun_sigma, NORMALISED to sum exactly 1.
   `field[0] += sun_S * weights`. sun_in = sun_S.
2. DIFFUSE every channel: `f += D * (up + down + left + right - 4*f)` with np.roll (wrap). Conserves the sum; D <= 0.25
   keeps values >= 0 (assert D <= 0.25 in Params).
3. DECAY: `out = decay * field`; `field -= out`; decay_out = out.sum().
4. ABSORB (alive particles; cell = (floor(px), floor(py)), field index [c, ix, iy]):
   request[i, c] = absorb_r * a[i, c] * field[c, cell_i]. Sum requests per cell+channel (np.add.at). If the sum exceeds the
   cell's value, scale those requests by value/sum (never take more than is there). field -= granted (np.add.at with minus);
   e[i] += sum over c of granted[i, c].
5. WRITE: amount_i = write_frac * e[i]; e[i] -= amount_i; field[c, cell_i] += w[i, c] * amount_i (np.add.at).
6. MOVE + PAY: gradient of channel 0 at the cell by central difference with wrap (gx, gy).
   v = v_damp*v + taxis_gain*(gx, gy) + noise*rng.normal(size=2 per particle); clip speed |v| to vmax (keep direction).
   Store v back in vx, vy (it carries to the next step). p = (p + v) mod G; a result equal to G (float rounding) becomes 0.
   cost_i = c_basal + c_move*|v_i|^2; paid_i = min(cost_i, e_i); e_i -= paid_i;
   metabolism_out = sum(paid). (A particle can never go negative: it pays at most what it has.)
7. DEATH: alive and e < e_death -> its remaining e goes into field[1, cell] (detritus); e = 0; alive = False.
8. SPLIT: alive and e >= split_at, in ascending index order, while a dead slot exists: child takes the LOWEST free slot;
   child e = parent e * 0.5, parent e -= child e; child position = parent + rng.normal(scale 0.5, size 2), wrapped;
   child v = 0; child a = mutate(parent a), child w = mutate(parent w). No free slot -> no split (no error).
9. t += 1.
`mutate(v)`: v + rng.normal(0, mut_sigma, F); clip to >= 0; if the sum is 0 use uniform 1/F; divide by the sum.
"cell" always means the cell of the particle's CURRENT position (steps 4-5 before the move, step 7 after it).
Gradient: gx = (f[ix+1, iy] - f[ix-1, iy]) / 2, gy likewise, indices wrapped. Torus distance: min(|d|, G - |d|).
Vectorise steps 1-7 with NumPy (no Python loop over particles). Step 8 may loop over the splitting particles only.

## 4. Energy ledger (THE core rule)
total = field.sum() + e[alive].sum()   (dead slots hold e = 0 anyway)
Each step returns `{"t", "total_before", "sun_in", "decay_out", "metabolism_out", "total_after", "error"}` with
error = total_after - (total_before + sun_in - decay_out - metabolism_out).
RULE: |error| <= 1e-9 * max(1, total_after) on EVERY step. Nothing else may create or destroy energy.

## 5. Helper functions (tests call them directly)
`sun_weights(G, cx, cy, sigma) -> (G, G)`, `diffuse(field, D) -> new field`, `mutate(v, sigma, rng) -> v`,
`World.add_particle(x, y, e, a, w) -> slot index` (lowest free slot, None if full), `World.total_energy()`,
`World.n_alive()`, `save_png(world, path)`: channels 0-2 -> R, G, B, each scaled by its 99th percentile (0-255, clip),
alive particles drawn as white pixels. Image size G x G.
Orientation: image pixel (x, y) (PIL getpixel((x, y))) shows field[c, x, y]: x runs ACROSS, y runs DOWN.

## 6. Fixed tests (test writer: one function each; small worlds for speed, e.g. G=32, n0=200)
1. ledger: 200 steps, seed 1, every step |error| within the rule.
2. non-negative: after each of 200 steps, field.min() >= 0 and e.min() >= 0.
3. diffuse alone keeps the sum (relative 1e-12) and no negatives (D = 0.25, random field).
4. sun alone: sun_weights sums to 1 (1e-12); with D = 0, decay = 0, no particles, field sum grows by exactly sun_S per step.
5. decay alone: sun_S = 0, no particles, D = 0: total after k steps = start * (1 - decay)^k (relative 1e-9).
6. overdraw: 100 particles in ONE cell, absorb_r = 1, tiny field value: that cell never goes below 0; ledger still OK.
7. death: absorb_r = 0, write_frac = 0, c_basal = c_move = 0; one particle with e = 1e-7: it dies in step 1, channel 1
   gains exactly 1e-7 (1e-15 abs) at its cell, ledger OK.
8. split: sun_S = 0, absorb_r = 0, write_frac = 0, c_basal = c_move = 0; one particle with e = 3.0: after one step there
   are 2 alive with e = 1.5 each.
9. full world: capacity = n0 and every particle above split_at: no crash, no new particles, ledger OK.
10. simplex: 1000 mutate() calls: all >= 0, sum = 1 (1e-12).
11. wrap: after 200 steps all px, py in [0, G).
12. determinism: two worlds with seed 7, 50 steps: identical field and e arrays.
13. png: save_png writes a G x G image file (open with Pillow, check size).

## 7. Out of scope for v0 (later versions)
Neural nets, evolved sensing ranges, push/pull chemistry, terrain, multiple suns, GPU. Do not add them.
