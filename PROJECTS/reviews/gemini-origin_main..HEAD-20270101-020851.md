# Gemini adversarial review: origin/main..HEAD

- Model: gemini-4-hydrogen (gemini-4-hydrogen)
- Range: `origin/main..HEAD` paths: PROJECTS/spacing/
- Specs: none
- Tokens: prompt 19464, output 2720, thinking 29157, total 51341
- Finish: STOP, 291.6 s
- Date: 2027-01-01 02:08

---

The tied-against-single comparison is sound for every result cited in `ties-why.md`: the newborn tie draw `coin` matches `tied` with zero mismatches whenever the parent had fewer than six ties (`wrong == 0` over 24.7M births rules out post-birth bond-snapping contamination of `full`), `toss()` in `tie_table.py` and `tie_checks.py` estimates the exact `p(1 - p)` overlap-weighted effect using the true propensity `p = stay / 65536`, and `tie_checks.py` clusters standard errors by pre-window ancestor and confirms pre-birth balance. The claims in `ties-why.md` are fair and properly caveated, with one reproducibility gap: the `1/10`, `1/5`, and `3/10` day descendant rows in `ties-why.md` are not produced by any committed script in this diff (`tie_table.py` hardcodes `1/2` day). In `tie_count.py`, the `shut` arm differs from `real` only in calling `w.set_bonds(shut=True)`, asserting zero energy flow, and naming outputs, though `w.set_bonds` itself is outside the diff and must be inspected to confirm it touches nothing beyond energy sharing. No determinism issues found (the scripts are post-hoc/diagnostic instrumentation).

## Findings

### 1. Reproducibility / spec mismatch: shorter-window descendant rows in `ties-why.md` are missing from `tie_table.py`
- **Severity:** minor
- **Category:** 2 (claim vs code mismatch)
- **Location:** `PROJECTS/spacing/ties-why.md:45-52`, `PROJECTS/spacing/tie_table.py:64-69`
- **What is wrong:** `ties-why.md` presents a table of living descendants at `1/10 day`, `1/5 day`, `3/10 day`, and `1/2 day (planned)`, noting *"The three shorter times were added after seeing that."* However, `tie_table.py` hardcodes `H = DAY // 2` (`tie_table.py:64`) and `tie_checks.py` hardcodes `H = 2150` (`tie_checks.py:4`). Neither script computes the `1/10`, `1/5`, or `3/10` day windows.
- **Concrete failure scenario:** Re-running `tie_table.py` and `tie_checks.py` on the saved `.npz` files reproduces the `1/2 day` row only, not the three shorter-window rows reported in `ties-why.md`.
- **Confidence:** high
- **Smallest fix:** Loop `H` over `(DAY // 10, DAY // 5, 3 * DAY // 10, DAY // 2)` in `tie_table.py` (or `tie_checks.py` with family-clustered SEs) for `"both"`.

### 2. Selection/replacement bias in `toss1` ("the parent" per-step looks)
- **Severity:** minor
- **Category:** 1 (wrong logic)
- **Location:** `PROJECTS/spacing/tie_count.py:84-88`, `PROJECTS/spacing/tie_count.py:185`, `PROJECTS/spacing/tie_table.py:141-145`
- **What is wrong:** For `role == 1` (`"the parent"`), `tie_count.py` indexes `last[q]`, which is overwritten every time `mum` gives birth (`last[mum] = ids` at `tie_count.py:185`). Because tied parents breed slower (`-16.6 %` to `-17.3 %` later children), `coin == 0` parents have `last[mum]` replaced by a newer birth at `age = 0` more often than `coin == 1` parents. Thus at `age >= 50`, `toss1` compares differentially selected parents. (`ties-why.md` only reports `toss0`, `"the child"`, which uses `idof[q]` and is unaffected.)
- **Concrete failure scenario:** Any per-step `toss1` summary printed by `tie_table.py:141-145` mixes differential fertility censoring into energy/moving differences at ages `50..400+`.
- **Confidence:** high
- **Smallest fix:** Either drop `toss1` or stop overwriting `last[mum]` once set within an evaluation window (or analyze only the child's own `toss0`).

### 3. `int16` overflow and sentinel collision for `--steps` >= 15000
- **Severity:** minor
- **Category:** 1 (dtype / overflow)
- **Location:** `PROJECTS/spacing/tie_count.py:7`, `PROJECTS/spacing/tie_count.py:64`, `PROJECTS/spacing/tie_table.py:55`, `PROJECTS/spacing/tie_checks.py:31`
- **What is wrong:** `tie_count.py` exposes `--steps` (`DAY`), runs `2 * DAY` steps, and stores `born` and `died` as `np.int16` (`max 32767`). Meanwhile `tie_table.py:55` uses `30000` and `tie_checks.py:31` uses `32000` as alive-at-end sentinels. Any run with `DAY >= 15000` collides with the sentinel, and `DAY >= 16384` wraps `born`/`died` negative.
- **Concrete failure scenario:** Passing `--steps 20000` silently writes negative `born`/`died` values past step `32767`, corrupting all age, survival, and descendant filters in `tie_table.py` and `tie_checks.py`.
- **Confidence:** high
- **Smallest fix:** Use `np.int32` for `born` and `died` in `tie_count.py` (or `assert 2 * DAY < 30000`).

### 4. Unchecked `idof[mum]` if a parent dies on the same step it births
- **Severity:** minor
- **Category:** 1 (stale / sentinel index)
- **Location:** `PROJECTS/spacing/tie_count.py:173-185`
- **What is wrong:** `idof[gone], last[gone] = -1, -1` executes before `if kid.size:`. If a parent `mum` ever died in the same step it birthed (`gone[mum]` is True), `par=idof[mum]` would silently become `-1` and `who.c["deep"][idof[mum]] + 1` would read the unallocated tail element `who.c["deep"][-1]`.
- **Concrete failure scenario:** A kernel change or edge step where a parent dies on its birth step silently assigns `par=-1`, `deep=1`, and writes `last[mum]` for a dead slot without failing any assert.
- **Confidence:** medium (depends on whether `w.step()` forbids same-step parent death)
- **Smallest fix:** Add `assert (idof[mum] >= 0).all()` before `who.add(...)` at `tie_count.py:184`.

### 5. `tie_checks.py` and `lowlands_look.py` edge-case crashes and unused/biased check
- **Severity:** minor
- **Category:** 1 (wrong logic / edge cases)
- **Location:** `PROJECTS/spacing/tie_checks.py:59-62`, `PROJECTS/spacing/tie_checks.py:86-93`, `PROJECTS/spacing/tie_count.py:132`, `PROJECTS/spacing/lowlands_look.py:24-26`
- **What is wrong:**
  - `tie_checks.py:62` computes `toss` for `"child: steps to the first child (those with one)"` conditioned on `had = t1[q] <= H`, which is conditioning on a post-treatment outcome (not reported in `ties-why.md`). Line 59 also computes `y` and discards it.
  - `tie_checks.py:93` calls `marks.index(e)` where `e = min(marks[i] + H, marks[-1])`, which raises `ValueError` whenever `--steps` is not divisible by 10 (e.g., `H` not a multiple of `MARK`).
  - `tie_count.py:132` asserts `shared.any() != (arm == "shut")`, which crashes a `"today"` or `"real"` run if a single `look` step happens to have zero bond energy flow.
  - `lowlands_look.py:24-26` sets `kind = None` when `"tmap"` is absent, then evaluates `low = kind == terrain.LOW` (`False`) and `S = low.size`, raising `AttributeError`.
- **Confidence:** high
- **Smallest fix:** Remove the unused `y` and biased `had` line (or flag it); use `np.searchsorted` or exact mark index in `tie_checks.py`; change `tie_count.py:132` to `if arm == "shut": assert not shared.any()`; guard `if kind is None: continue` in `lowlands_look.py`.

## Untested paths
- **`arm == "shut"` execution:** `tie_count.py`'s `shut` branch (`w.set_bonds(shut=True)` and `assert not shared.any()`) has not been run yet (by design, as the commits precede Jay's go-ahead / the run).
- **Empty subgroup `k == 0` in `toss()`:** Both `tie_table.py:14` and `tie_checks.py:14` divide by `k = (d * d).sum()` and `h.sum()` without guarding against an empty subset (e.g. a `way` or `3-5` parent-ties bucket with zero eligible births in a window).
- **Cross-face ties in `energy()`:** `tie_count.py:118-134` skips cross-face ties (`~other[q]`) when computing `"tied"`, `"tied_near"`, `"tied_far"`, and `"crowd"` bills, so push/pull bills on cube-edge ties are unmeasured (small fraction of `6 * N * N` squares, and still included in `misfit` via `pull[q]`).
- **`--steps` != 4300:** Non-default `--steps` values (including `--steps` not divisible by 10 or `>= 15000`) are untested.

## Questions for the author
1. **Needs context (`w.set_bonds`):** What does `w.set_bonds(shut=True)` modify in `gpu/`? Does it zero only energy transfer (`flow[q, 1] - flow[q, 0]`) for both pre-existing and newly formed bonds across all `w.step()` calls, without altering bond-spring forces, bond formation/snapping, valve genes, or RNG calls?
2. **Missing code for shorter windows:** Where were the `1/10 day`, `1/5 day`, and `3/10 day` numbers in `ties-why.md` computed, since `tie_table.py` only evaluates `H = DAY // 2`?
3. **`tie_table.py` stdout label (`eaten`):** `tie_table.py:147` still prints `eaten %.5f` for `took = flow[q, 0] - P[ROW_E, q]` (which `ties-why.md` explicitly corrected to *"food less waste given off"*); was leaving `"eaten"` in `tie_table.py` intentional?