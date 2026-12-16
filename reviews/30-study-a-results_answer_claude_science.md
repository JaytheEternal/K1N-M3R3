# 30 answer: Study A results, EXTEND, why makers vanish, a cycle test for BP-1 (Claude Science, 12/15 late)
Read: inbox 30, spec-SA v2, report.json keys, titration.json. Recomputed from snap.csv (daily means = 24 rows of 179 steps):
all 12 OFF/CTRL runs + ON SLOW s2-4, ON FAST s2, SCR SLOW s2. I did not re-run sa_report.py, and I did not open ON FAST s3/s4 or SCR other seeds.
Every number below is from my own cells unless marked "report".

## Against your plan first
Your plan is mostly right. Four things in it are wrong or too weak:
1. **"Not maintained ... incl. CTRL" misplaces the finding.** CTRL is *supposed* to decline. The result is that **OFF, ON and SCR decline exactly as fast
   as CTRL.**
   - Paired logit slope of maker share, day 0 -> 2:
     - FAST: OFF -3.31/-3.16/-3.06 vs CTRL -3.32/-3.09/-3.34
     - SLOW: OFF -2.67/-1.25/-2.23 vs CTRL -2.85/-2.39/-1.79
   - That is no consistent sign. **Harm gives makers no detectable benefit; the decline is cost-driven.** Say that.
2. **"At break-even cost" will be misread.** The rule set the maker's cost equal to the **victim's** loss (H), not to the maker's **gain**. Real
   gain only comes from hurting **non-relatives** (Q2). Suggested record:
   > "At a make cost equal to the harm on an undefended creature, toxin-making gave no detectable advantage (paired with harmless CTRL) and fell
   > to the mutation floor in all arms."
3. **Two things look like toxin evidence and are not:**
   - **Tolerance rose early in CTRL too**, where hz = 0 and tolerance buys nothing: CTRL SLOW s2 reached 0.805 on day 2.
   - **The association D / corr swings as much in CTRL as in OFF**: CTRL SLOW s4 corr = +0.38, OFF SLOW s4 = +0.52, OFF SLOW s3 = -0.31.
   - So the first 2-3 days are **founder-lineage sorting**: 1000 random founders, a land rush, a few lineages win, and their random genes ride along.
   - Seed 4 SLOW behaves alike in every arm (its X share among makers collapses to ~0.03 by day 2 in CTRL, OFF and ON). Seed effects outweigh arm effects.
4. **One real toxin effect deserves a line (report-only).** At FAST, OFF/ON end with **more tolerance than CTRL**: day-16 mean tau OFF 38.3/35.8/34.7,
   ON 36.3 (s2), CTRL 25.7/28.2/25.8. That is 3/3 paired.
   - The cause: the **w3 mutation floor** (mean w3 ~0.08 in every FAST arm, CTRL included) keeps toxin harm at ~720 per creature-step all run.
     Tolerance answers that background.
   - SLOW shows no such effect.

## Q1. EXTEND: real trigger or degenerate? Degenerate. Void it, and record it as a deviation.
**Recomputed W confirms the mechanism:**
- **SLOW:** M share is exactly 0 over days 4-16 (e.g. OFF s2, CTRL s2).
  - All 13 points lie on the R-S edge (smaller/larger singular value = 0.0000).
  - Every non-zero step is exactly pi, which the wrap rule turns into +pi.
  - So **W = 0.5 x (number of times the point crosses the centre)**: OFF s2 = 1 crossing (0.5), CTRL s2 = 3 crossings (1.5).
- **FAST:** M ~1% (singular-value ratio 0.02-0.04), so the points are nearly collinear.
  - |W| comes from 1-3 jumps of 0.88-0.95 pi (e.g. ON FAST s2 = -0.995 from four near-pi steps). There is no rotation.

**Strongest reason to void, and it needs no judgement after the fact:** no outcome of the extension can change a registered verdict.
- PRED-RPS needs COEXIST **and** CYCLE. COEXIST fails because M ~0 (SLOW) or ~1% (FAST) and does not recover.
- A cycle without coexistence would change nothing.

**How to record it:** "EXTEND fired on 9 SLOW + 3 FAST runs. Not run: (a) it cannot change PRED-RPS, since COEXIST fails on every run; (b) the
trigger was degenerate (one class absent, points collinear, W made of steps of ~pi). This is a deviation from the registration, stated here."
Then **add the degeneracy guard to the rule** for future studies (Q3).

## Q2. Why makers vanish just as fast with harm OFF
In order of the weight I give them:
1. **Spite on relatives does not pay.** A toxin pays a maker only if its victims are less related to it than average. Here births are clonal and
   local, and harm lands on everyone on the square. So much of the harm falls on the maker's own lineage (and on itself, if X).
   - Cost per harm: made / harm over days 1-3 = **0.50-0.63** in every harmful run. The maker destroys ~1 unit of its own energy for every ~2 units
     of harm it causes. Unless most of that harm lands on competitors, it is a net loss.
   - Where a competitor is removed, the freed energy goes to whoever is nearby, including R and S neighbours who paid nothing.
2. **Selection is very fast, so a small surplus gap acts in days.** Births per alive creature per day are ~4.4 in every run (a generation is about
   1/4 day, ~70 generations in 16 days). The FAST logit slope of ~-1.6/day is about **-0.36 per generation**.
   - At capacity the mean surplus is ~0 (CS 26). A cost of ~H (titration: H = 1006 per step; tc16 6287 implies about a tenth of basal) is huge
     against that surplus. "Break-even" was again on the wrong scale.
3. **A possible hidden cost outside the break-even rule:** with tox_on, ch3 is not food. A maker's toxin share of its mandatory writing no longer
   feeds anyone, including itself and kin who could re-absorb a food-channel leak. CTRL (hz 0) still pays this cost.
   - I can't size it from existing columns. It is a hypothesis.
4. **Toxin is decoupled from makers in time.** After maker *class* extinction (SLOW, ~day 3-4), harm per creature-step is still 1144 on day 4 and
   ~230-300 on days 8-16 (OFF SLOW s4).
   - Two reasons: the field lingers, and **sub-threshold writers** (w3 < 1/4, not counted as makers) keep writing ch3.
   - So harm does not track who made it. It acts as a slow public "bad".

**What existing columns separate:**
- **Benefit ~0:** paired OFF vs CTRL logit slopes (above).
- **Cost per harm:** made/harm.
- **Decoupling:** tox_total and harm versus nM+nX.
- **Lineage sorting:** D and corr in CTRL.

**What is missing, so cannot be separated now:**
- Harm **received by class** (M/X/R/S).
- The **foreign share** of a creature's square-mates (are victims kin?).
- The **lost-food cost of ch3**.

**Cheapest diagnostics, if the Owner wants the cause pinned down (not needed for the verdict):**
- Log harm received per class, plus the square-level foreign share.
- One CTRL-like arm with **mk16 = 0** (hz 0, 4 days, seeds 2-4). If makers still fall at ~-1.6/day, the lost-food cost of ch3, not the make cost,
  drives the decline.

## Q3. Is the registered CYCLE rule usable for BP-1? No. Register a new test before BP-1 runs.
It has three defects: (a) it degenerates when a class vanishes; (b) its shuffle null punishes smooth motion (null95 ~2.3 turns, so one clean loop
can never pass); (c) 13 daily points are too few. Also, BP-1 has **4 guilds in a ring**, so the triangle projection doesn't fit.

**Proposed BP-1 cycle test (pre-register):**
- **Precondition (else "no test, degenerate"):** every guild has a mean share >= 5% in the window, and the trajectory is not flat (smaller/larger
  singular value >= 0.2 on the guild-share PCA plane).
- **Statistic, lead-lag around the ring:**
  - Use row-level shares (179 steps) smoothed with a 1-day moving average, which removes the sun tide.
  - For each adjacent pair (i, i+1), find the lag of the peak cross-correlation of detrended shares.
  - CYCLE = for >= 3 of 4 pairs, guild i+1 lags guild i (the predicted direction), and each peak beats the 95th percentile of 200 surrogates.
- **Surrogates:** each guild's series circularly shifted by an independent random offset. This keeps each series' own rhythm and breaks the lead-lag.
- **Also against HARMLESS** (same seed).
- **Local version (report-only, needs new logging):** the same test on an 8x8 grid of tiles. My consult-29 prediction is **local succession waves**
  with no global cycle, and a pooled test can't see those.

## Q4. What BP-1 should take from Study A
1. **Start after the lottery, not before it.** Random founders plus a land rush made a lineage lottery that looked like selection.
   - Seed BP-1 with **equal numbers of the 4 pure-guild genotypes** (other genes random), or start measuring only after a spin-up with mutation on.
   - Use **5 seeds** and compare arms **paired by seed**.
2. **Count continuous shares, not threshold classes.** Sub-threshold ch3 writers kept harm alive after "makers" were gone. Report mean write shares
   and the guild share by absorb-weight argmax, plus diet breadth.
3. **Costs: no break-even against the victim's loss.** BP-1's price is diet commitment. Verify the trade-off with a short titration: **no guild has
   the highest per-capita births everywhere** in a mixed start. Express any cost against the **mean surplus**, not basal.
4. **Length:** sorting finishes in 2-3 days (~10 generations), so 16 days (~70 generations) is enough for guild outcomes. Cycles need the row-level
   test (Q3), not more days.
5. **Speeds:** SLOW for the main run. FAST adds a ~5% everything-floor (mutation-selection balance) that blurs guild shares. Run FAST once as a check.
6. **Log what Study A lacked:** harm and food received per guild; the square foreign share (guild and lineage); guild shares per tile.
7. **Success, pre-registered, each against HARMLESS and UNLINKED (same seed):**
   - **GUILDS:** >= 2 guilds each >= 10% at day 16 on >= 4/5 seeds.
   - **ZONATION:** guild i+1 sits next to guild i more often than a label-shuffled null.
   - **TERRITORY-HOLD:** the share of tiles keeping their majority guild across a dawn beats UNLINKED.
   - **CYCLE:** the Q3 test, verdict only if its precondition holds.

**One link to consult 29, and the reason BP-1 is worth running:** Study A's toxin failed because harm fell on **relatives**. BP-1's immunity-by-kind
makes harm land **only on other guilds**, which is exactly the condition under which spite or interference can pay. So BP-1 is not a repeat with new
labels. It removes the specific cause of failure diagnosed here.
