# Gemini adversarial review: 29e7dc5..833f47e

- Model: gemini-4-hydrogen (gemini-4-hydrogen)
- Range: `29e7dc5..833f47e`
- Specs: PROJECTS/clouds/spec-CLOUDS.md#B. Counting (job 2; reads only, changes nothing), PROJECTS/clouds/spec-CLOUDS.md#C. What creatures die of
- Tokens: prompt 20868, output 2193, thinking 26383, total 49444
- Finish: STOP, 220.6 s
- Date: 2026-12-29 16:42

---

No critical bugs or determinism breaks were found in the visible diff, and the path without `--from` leaves `bp_terrain.run()` and `bp_terrain.extend(..., new=None)` unchanged. There is one minor edge-case bug in `cloud_day.py` (`speed.all()` returning `None` instead of `0.0` when creatures under shade are stationary) and one spec-B5 testing gap in `test_cloud_day.py` (comparing `follow()` only against `by_hand()`, which also reads the world, rather than against an unread stepped world). Additionally, key interactions with code outside the diff—most importantly whether `Films` sets `head["t0"]` to `w.t - start_day * day` so `film_swarm(..., 29, 32)` matches the right days on `--from` runs—cannot be confirmed from the diff alone.

## Findings

### 1. `test_cloud_day.py` does not test against an unread world (Spec B5)
- **Severity:** Major
- **Category:** 2 (Spec mismatch) / 4 (Untested path)
- **Location:** `gpu/test_cloud_day.py:53-66`
- **What is wrong:** Spec B5 requires: *"A world that is read is byte for byte the world that is not."* In `g_day()`, `test_cloud_day.py` compares `cloud_day.follow` against `by_hand`:
  ```python
  for how in (cloud_day.follow, by_hand):
      w = fw.world()
      if mode:
          w.set_clouds(mode, seed=2)
      fw.run(w, 100)
      got.append(how(w, 1, 4, 5))
      got.append(fw.state(w))
  ```
  Both `cloud_day.follow` and `by_hand` call `w.get_parts()`, `w.light_mult()`, and `bp_ladder.birth_pairs(w, ...)`. Neither side runs without reading.
- **Concrete failure scenario:** If `w.get_parts()`, `w.light_mult()`, or `bp_ladder.birth_pairs()` mutated any buffer or counter on `w`, `s1` and `s2` would experience the same mutation and `"the world is not touched"` would still pass.
- **Confidence:** High.
- **Smallest fix:** Run a third world with `fw.run(w, 4 * 5)` (stepping without any reads) and assert `fw.state(w)` equals `s1`.

### 2. `cloud_day.follow` returns `None` instead of `0.0` when all shaded creatures are stationary
- **Severity:** Minor
- **Category:** 1 (Bug)
- **Location:** `gpu/cloud_day.py:53`
- **What is wrong:**
  ```python
  ratio = float(speed[0, 1] / speed[0, 0] / (speed[1, 1] / speed[1, 0])) if speed.all() else None
  ```
  `speed.all()` checks that all four entries (both creature counts `speed[:, 0]` and both speed sums `speed[:, 1]`) are non-zero. When creatures exist in both shade and bright sun (`speed[0, 0] > 0`, `speed[1, 0] > 0`) and bright-sun creatures are moving (`speed[1, 1] > 0`), but every shaded creature has zero speed (`speed[0, 1] == 0`), the true ratio is `0.0`, yet `speed.all()` evaluates to `False` and produces `None`.
- **Concrete failure scenario:** A run or small synthetic test in which all surviving grass/plains eaters in shade happen to be stationary (`vu = vv = 0`) records `shade_over_sun: null` in `RUN-cday.json` instead of `0.0`.
- **Confidence:** High.
- **Smallest fix:** Replace `if speed.all()` with `if speed[0, 0] and speed[1, 0] and speed[1, 1]`.

### Categories with nothing found
- **Category 3 (Determinism and bit-exactness):** None found in the diff (`test_cloud_run.py` checks bit-exact equality between `carry_on(..., sky="off", luck=0)` and `extend()`, and `cloud_count.py`/`cloud_day.py` use deterministic CPU NumPy reductions).
- **Category 5 (Silent science changes):** None found (`bp_terrain.run()` and `bp_terrain.extend(..., new=None)` are unchanged; `lean_load.py` moves `sun_run.py`'s existing loader into `gpu/lean_load.py`).

## Untested paths
- **`cloud_count.film_swarm` on a film produced by `bp_terrain.carry_on`:** `test_cloud_count.py` tests `film_swarm` on a synthetic `film.Recorder` file (`t0=1000`), and `test_cloud_run.py` runs `carry_on(..., films=True)` with `run_check.check`, but nothing calls `film_swarm` on a `carry_on` film (especially where `w.t` is e.g. `258,000` and `start_day` is `16`).
- **`bp_terrain.py` CLI (`main`, `_checked`) and `lean_load.lean_loading()`:** `test_cloud_run.py` invokes `bp_terrain.carry_on(...)` directly in Python, leaving `--from`, `--clouds`, `--cloud-seed`, `--luck`, seed range validation, mutually-exclusive flag errors, `SKIP` on existing `.json`, and `lean_load.lean_loading()` unexercised by the new tests.
- **`cloud_day.follow` at 0 alive creatures (extinction) and `looks=0`:** `test_cloud_day.py` tests worlds with >20 deaths; if `A[ROW_ALIVE] == 1` has 0 true entries, `bp_terrain.ways(A[ROW_A:ROW_A+4][:, alive])` receives shape `(4, 0)` (not tested).
- **`cloud_count.swarm` invalid `N` (`ValueError`) and `N != 32`:** Only `N=32` and `k=8` are tested.
- **`bp_terrain.extend` on a carried-on run with `films=True`:** `test_cloud_run.py` extends `"drift"` only with `films=False`.

## Questions for the author
To verify the remaining cross-file assumptions, I would need to see `bp_terrain.Films`, `bp_terrain.ways`, `bp_ladder.birth_pairs`, and the `step()` / `Params` definitions:

1. **Film `t0` offset in `bp_terrain.Films` (`gpu/bp_terrain.py:562` vs `gpu/cloud_count.py:47`):** `_watch` (`bp_terrain.py:358`) explicitly passes `int(w.t) - int(start_day) * bd.DAY` as `t0`, whereas `Films` is only passed `start_day`. In `cloud_count.film_swarm`, `if (first - 1) * head["day"] < t - head["t0"] <= last * head["day"]` with `first=29, last=32` assumes `head["t0"]` is day 0 (`w.t - start_day * bd.DAY`), not `w.t` (which for `s1-mixed-free` at step 258,000 and `start_day=16` differs by `16 * day`). What does `Films` write for `head["t0"]`?
2. **Tolerance cost & `Params` check (`gpu/cloud_day.py:29`):** Spec C says *"the count refuses a world where it [`brain_bc16`], tolerance cost or waste harm is not 0."* `cloud_day.py:29` checks `p.brain_bc16 or p.bp_hz16 or p.tox_on or w.bgene_test16`. Is `bp_hz16` the only tolerance-cost parameter (and `tox_on` the only waste-harm flag)?
3. **Move cost formula and `r["sun_in"]` (`gpu/cloud_count.py:78`, `gpu/bp_terrain.py:217-220`):** Does the GPU `p_move_death` kernel compute move cost identically as `((vu*vu + vv*vv) * cm16) >> 28`, and does `r["sun_in"]` equal total light reaching the planet's surface (after clouds, matching Spec B2 *"light that reached the ground"*)? Also, is `w.forest.read_totals()["dumped"]` reset every step rather than cumulative?
4. **Empty `(4, 0)` slice in `bp_terrain.ways` and `births=0` in `bp_ladder.birth_pairs` (`gpu/cloud_day.py:42-44`):** Does `bp_terrain.ways` handle an array with 0 columns (extinction) without failing (e.g., if it uses `np.argmax` on axis 0), and does `bp_ladder.birth_pairs(w, 0)` return an empty array/list compatible with `.reshape(-1, 2)[:, 0]`?