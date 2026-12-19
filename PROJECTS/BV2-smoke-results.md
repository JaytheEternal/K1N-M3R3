# BV2 V8 (5) smoke check - results (supports no claim) [N2]
Claude, 12/19 12:23 AM ET. Code: claude/project-thread-j8n83r @ caeb8db. Script PROJECTS/bv2_smoke.py, log
PROJECTS/bv2-smoke-run.log, data runs/bv2-smoke (branch.npz, smoke_full.csv, smoke_scrambled.csv, smoke.json).
World: brain-era seeded spin-up (V3), seed 1, capacity 1M, F5 settings (H16, grow16 0, bc16 0, V4 counts, calib
table centre 19); both arms from the same day-0 save, hz 0, recipe mutation SLOW, 1 day. Runtime ~23 min in total.

| per guild, 1 day   | g0      | g1      | g2      | g3      | gen |
|--------------------|---------|---------|---------|---------|-----|
| food full (1e12)   | 15.11   | 7.39    | 15.15   | 5.77    | 0   |
| food scrambled     | 15.37   | 7.90    | 15.58   | 6.19    | 0   |
| scrambled / full   | 1.017   | 1.069   | 1.028   | 1.073   | -   |
| births full        | 256,175 | 695,295 | 271,281 | 109,445 | 0   |
| births scrambled   | 320,301 | 691,261 | 352,555 | 153,293 | 0   |
| deaths full        | 257,094 | 691,125 | 271,951 | 112,729 | 0   |
| deaths scrambled   | 321,183 | 677,881 | 350,237 | 153,306 | 0   |
| alive at end full  | 115,478 | 66,429  | 116,501 | 43,375  | 0   |
| alive at end scr.  | 115,515 | 75,639  | 119,489 | 46,646  | 0   |
End n_alive: full 341,783, scrambled 357,289. invalid 0 in both. Capacity never bound (peak well under 1M).

Reading (no claim): the code path runs end to end at 1M with no error. On this one day the scrambled arm eats
1.7-7.3% MORE per guild and turns over faster (births/deaths +25-40% in g0, g2, g3); the full-brain arm shows no
intake advantage yet. Expected before recalibration: the sense rows are still calibrated on the PRE-brain bank
(sense-v9). Step (6) recalibrates them from this full-brain run, then F5. Owner decides before (6).
