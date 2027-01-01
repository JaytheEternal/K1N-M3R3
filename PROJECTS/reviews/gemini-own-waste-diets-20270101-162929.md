# Gemini adversarial review: origin/main..HEAD

- Model: gemini-4-hydrogen (gemini-4-hydrogen)
- Range: `origin/main..HEAD` paths: PROJECTS/spacing/
- Specs: none
- Tokens: prompt 11898, output 4043, thinking 20390, total 36331
- Finish: STOP, 89.5 s
- Date: 2027-01-01 16:29

---

The split arithmetic in `own_waste_diets.py` (`families grew`, `slid`, `really changed`) and the day-32-to-day-16 ancestor chain indexing in `back()` are mathematically sound given `line` is the previous day's slot, and `own-waste-diets.md` accurately reports the underlying tables in Sections 1–4. However, the commit message, `long-run.md` summary, and the "In short" headline of `own-waste-diets.md` overclaim relative to Section 3's own numbers ("mostly a small move past a line" contradicts 23% and -1% `slid` at the pre-registered 10-point threshold, and 67% `families grew` in `specialists, real`), `own_waste_more.py` has a real indexing bug that swaps fresh and waste deltas whenever an own-waste eater's largest share is waste, and `own-waste-diets.md` misstates a filtered subgroup ("same largest food then and now") as "All creatures whose largest food is fresh". Because `gpu/bp_terrain.py` and the daily `genes-d*.npz` writer are outside the diff, I cannot independently confirm `ways()` edge-case parity beyond the runtime `assert`s.

## Findings

### 1. Headline and `long-run.md` overclaim relative to Section 3 tables
- **Severity:** major
- **Category:** 2 (Spec / commit-message mismatch; claiming more than the tables support)
- **Location:** Commit `af387f0`; `PROJECTS/spacing/long-run.md:106`; `PROJECTS/spacing/own-waste-diets.md:46,77`
- **What is wrong:**
  - Commit `af387f0`, `long-run.md:106` (`"Most of the rise below is a small move of that crowd past the line"`), and `own-waste-diets.md:46` (`"**In short: the jump in the label is mostly a small move of one crowd past a line that runs through its middle.**"`) claim that *most* of the jump/rise is a small move across the line.
  - Section 3 of `own-waste-diets.md` (lines 72–75) shows that under the pre-registered `< 10 points` rule, `slid` is only **23 %** of the rise in `mixed, real` (`+6.6` of `+28.8`) and **-1 %** in `specialists, real` (`-0.1` of `+23.6`), where **67 %** (`+15.7` of `+23.6`) is existing day-16 own-waste families growing and **34 %** (`+8.1`) is >=10-point shifts. Even stretching "small step" to `< 15 points`, `slid` is only **28 %** in `specialists, real`. Moreover, Section 3's table does not include the `no bodies` worlds that `long-run.md` immediately presents below line 106.
  - Additionally, `own-waste-diets.md:77` states `"In the mixed world nobody's old own-waste families grew: all of it is grass and plains lines that changed label."` Table 3 only shows a *net* population-share change of `-4.8` points (individual old own-waste families could still have grown while others shrank) and does not break down `+33.6` (`changed label`) by day-16 label (grass/plains vs. waste/everything).
- **Concrete failure scenario:** A reader taking the headline or `long-run.md` at face value concludes that the specialists' +23.6-point rise was mostly small drift across 75%, when two-thirds of it was pre-existing own-waste eaters reproducing faster than other lines.
- **Confidence:** high
- **Smallest fix:** Soften the commit summary, `long-run.md:106`, and `own-waste-diets.md:46` to match Sections 2–3: the 75% line cuts through a crowd so the label exaggerates small shifts (and in `mixed` all net rise came from label-changers, mostly 5–15 point movers), whereas in `specialists` two-thirds of the rise is existing own-waste families growing. Qualify `own-waste-diets.md:77` as net share (`-4.8`) rather than "nobody's ... grew".

### 2. `own_waste_more.py` swaps fresh food and waste deltas when waste is the largest share
- **Severity:** major
- **Category:** 1 (Bug: wrong index)
- **Location:** `PROJECTS/spacing/own_waste_more.py:41-47`
- **What is wrong:**
  ```python
  i, top = np.arange(e.shape[1]), np.argmax(e, 0)
  ...
  for who, m in (("became own-waste eaters", j), ("everyone whose largest food is fresh, then and now", same & (top % 2 == 0))):
      one, two = top[m], top[m] ^ 1
      d = (b - a)[:, m]
      ...
      print("   %s (%.0f %%), mean change in points: own fresh food %+.1f, its waste %+.1f (from %.1f to %.1f), the two other foods %+.1f" % (
          who, 100 * m.mean(), d[one, k].mean(), d[two, k].mean(), ...))
  ```
  For `who == "became own-waste eaters"`, `j` does not require `top % 2 == 0`. Whenever an own-waste eater has `< 50 %` fresh food (for example `grass = 35, grass_waste = 55, plains = 10, plains_waste = 0`), `top` is odd (`1` or `3`), so `one = top[m]` indexes the **waste** share and `two = top[m] ^ 1` indexes the **fresh** share. The printed `own fresh food` and `its waste` means average fresh and waste changes together with inverted roles.
- **Concrete failure scenario:** Any world among the twelve that has own-waste eaters below 50% fresh food (note `own-waste-diets.md:84` reports up to 1,677 such creatures) corrupts the `"became own-waste eaters"` summary line (`own_waste_more.py` output backing `own-waste-diets.md:85`).
- **Confidence:** high
- **Smallest fix:** Use the even index of the food pair for fresh and `+ 1` for its waste:
  ```python
  one = (top[m] // 2) * 2
  two = one + 1
  ```

### 3. `own-waste-diets.md` misstates the `"largest food is fresh"` cohort in `own_waste_more.py`
- **Severity:** minor
- **Category:** 2 (Claiming more than the supporting code/tables compute)
- **Location:** `PROJECTS/spacing/own-waste-diets.md:86`; `PROJECTS/spacing/own_waste_more.py:33,43`
- **What is wrong:** `own-waste-diets.md:86` reports `"- **All creatures whose largest food is fresh:** own waste +2.7 and +3.4 points with real touch..."`. In `own_waste_more.py:43`, the mask is `same & (top % 2 == 0)`, where `same = np.argmax(s, 0)[at] == np.argmax(e, 0)` (line 33). It excludes any day-32 creature whose largest food is fresh if its day-16 ancestor had a different largest food (e.g., switched from grass to plains, or from waste to fresh).
- **Concrete failure scenario:** A creature whose day-16 ancestor's largest food was waste (`grass_waste = 55, grass = 45`) and shifted to fresh (`grass = 55, grass_waste = 45`) is silently excluded from what the markdown describes as "All creatures whose largest food is fresh".
- **Confidence:** high
- **Smallest fix:** Change `own-waste-diets.md:86` to `"Creatures whose largest food is fresh and unchanged since day 16:"`, or compute `top % 2 == 0` without `& same` if all fresh-dominant day-32 creatures were intended.

### 4. `back()` hardcodes a 1,000,000-slot lookup table and silently mishandles `-1` sentinels if slot 999,999 is alive
- **Severity:** minor
- **Category:** 1 (Bug: hardcoded capacity / negative-index wraparound)
- **Location:** `PROJECTS/spacing/own_waste_diets.py:53-57`
- **What is wrong:**
  ```python
  row = np.full(1000000, -1)
  row[before] = np.arange(len(before))
  at = row[Z[k][1][at]]
  assert (at >= 0).all(), "an ancestor is missing"
  ```
  1. If any living slot or `line` entry is `>= 1000000`, `row[...]` raises `IndexError`.
  2. If `Z[k][1]` uses `-1` to mark a missing ancestor and slot `999999` happens to be occupied in `before`, `row[-1]` reads the last element (`>= 0`) instead of `-1`, passing `assert (at >= 0).all()` and silently grafting that lineage onto whatever creature lives in slot `999999`.
  3. (Minor doc inaccuracy) `back()`'s docstring says `"checks the chain and the labels on the way"`, but line 50 only asserts `Z[-1][2]` (day 32) against `ways(end["eat"])`; days 17–31 labels are loaded into `Z[k][2]` and never checked.
- **Concrete failure scenario:** A run with `max_parts >= 1_000_000` crashes; a run with `-1` in `line` and an occupied slot `999999` silently corrupts `at` instead of failing the assertion.
- **Confidence:** high
- **Smallest fix:** Size `row` dynamically from `max(before.max(), Z[k][1][at].max()) + 1` (with `before.size` check) and assert `(Z[k][1][at] >= 0).all()` before indexing `row`.

### 5. `own_waste_more.py` crashes unless given a dummy third CLI argument, and `own_waste_picture.py` hardcodes a Windows font path
- **Severity:** minor
- **Category:** 1 (Bug: CLI / platform portability)
- **Location:** `PROJECTS/spacing/own_waste_more.py:1-3`; `PROJECTS/spacing/own_waste_diets.py:7`; `PROJECTS/spacing/own_waste_picture.py:8`
- **What is wrong:** `own_waste_more.py` imports `own_waste_diets`, which executes `F, WORLD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]` at import time, requiring a dummy `-` third argument. `own_waste_picture.py:8` hardcodes `C:/Windows/Fonts/segoeui%s.ttf`, which raises `OSError` on non-Windows hosts.
- **Concrete failure scenario:** Running `python own_waste_more.py DATA mixed` fails immediately with `IndexError`; running `own_waste_picture.py` on Linux/macOS fails with `OSError: cannot open resource`.
- **Confidence:** high
- **Smallest fix:** Parse `sys.argv` inside `main()` in `own_waste_diets.py` (passing `data_folder, world` explicitly to `world()`/`back()`), and fall back to `ImageFont.load_default()` if `segoeui.ttf` is missing.

### 6. `own_waste_diets.ways()` vs `gpu/bp_terrain.ways()` cannot be fully verified from the diff alone
- **Severity:** minor (potential spec mismatch if tie-breaking differs)
- **Category:** 2 (Verification gap / tie-breaking edge case)
- **Location:** `PROJECTS/spacing/own_waste_diets.py:22-33`
- **What is wrong:** `ways()` uses `np.argsort(-a, axis=0, kind="stable")`. If a creature has ties between its 2nd and 3rd largest shares (e.g. `a = [0, 20, 60, 20]`, where `o = [2, 1, 3, 0]`, so `one = 2, two = 1`, `one // 2 != two // 2` even though `a[2] + a[3] = 80 >= 80`), the result depends on tie-break order. While `main()` and `back()` assert exact equality with saved `z["way"]` on day 16 and day 32 at `cut=75`, `gpu/bp_terrain.py` is not in the diff to inspect whether its tie-breaking and precedence match `own_waste_diets.ways()` in general.
- **Confidence:** medium (assertions pass on the saved worlds, so any discrepancy would only affect tied diets not present or handled identically in `bp_terrain.py`).
- **Smallest fix:** Inspect `gpu/bp_terrain.py:ways()` directly, or import and assert `bp_terrain.ways(a) == ways(a, 75)` on synthetic tie cases.

*(Determinism and bit-exactness, category 3: none found — all scripts are deterministic post-processing on CPU, though `ThreadPoolExecutor` in `own_waste_diets.py:109` only loads independent `.npz` dicts into `W` keyed by fixed `jobs` order.)*
*(Silent science changes, category 5: none found — no simulation code in `gpu/` is modified.)*

## Untested paths
- **Zero-population / extinction (`a.shape[1] == 0`) and `rise == 0`:** `own_waste_diets.py` divides by `a.sum(0)` in `spread()`, `fresh()`, `split()`, `grid()` and divides by `rise` in `split()` (`100 * slid / rise`); an extinct world or zero-rise world produces `ZeroDivisionError` / `NaN` / `inf`.
- **`tot == 0` in `split()` and `spread()`:** `ways()` guards `tot == 0`, and `fresh()` filters it via `0 < 0`, but `spread()`, `split()` (`moved`), and `grid()` divide by `a.sum(0)` without a zero guard (`NaN` in `moved` silently falls into `~k` / `really changed`).
- **Pre-`ways` checks for `cut != 75` and `idle` shares:** `z["way"]` is only compared against `ways(eat, 75)` at day 16 and day 32; `cut in (65, 70, 80)` and `ways(idle)` are not cross-checked against `gpu/bp_terrain.py`.
- **`own-waste-diets.md` claims without script coverage in the diff:** `"Four of five take up 65 % or more from the fresh food"` (`own-waste-diets.md:84`) is not directly printed by `own_waste_more.py` or `own_waste_diets.py` (though derivable from `own_waste_diets.py` stdout at cuts 65 and 75); `"89 % of them descend from day-17 creatures..."` in `long-run.md` is prior work, not re-verified here.

## Questions for the author
1. Can you share `gpu/bp_terrain.py` (`ways()`), `gpu/globe_cpu.py` (`row_w()` and `bp_link`), and the script that writes `genes-d%02d.npz` (`slot` and `line` definitions) so `ways()` tie-breaking, `ROW_W` layout, and `line` semantics can be verified without trusting only the two-day `assert`s?
2. Could you paste the stdout of `own_waste_diets.py` and `own_waste_more.py` for `mixed` and `spec` (especially verifying whether any `j` creatures in `mixed, real` or `spec, real` had `< 50 %` fresh food, which determines whether bug #2 affected the `+7` / `+5` numbers in `own-waste-diets.md:85`)?
3. Why did the commit message, `long-run.md:106`, and `own-waste-diets.md:46` summarize the result as `"mostly a small move past a line"` when Section 3 shows `slid` (< 10 pts) is 23% in `mixed, real` and -1% in `specialists, real` (with 67% `families grew` in `specialists, real`)?