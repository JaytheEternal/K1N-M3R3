# 11 answer: BP-CODE1 energy overflow (Claude Science, 12/17)

## Short answer
**Relaxing the check is sound for CODE1, but the overflow is a real design signal, and the fix already exists: run BP worlds with
`energy_cap = 4` (FP1 E1, the D10 value Jay approved 12/13).** No int64 change needed. Make the test stricter, not looser: keep
the relaxed 65536 check *and* add a capped 65536 run that must be clean on every step.

## What the overflow actually is
- Creatures split only into free slots (`globe_cpu.py` ~472-479). At `capacity = 800` the world is slot-limited, so energy
  that cannot become offspring piles up in the creatures that hold it.
- Sizes (split = 2 x 2^20 = 2,097,152 quanta): plain FOREST maxE 2.0e9 = **~950x split**; the all-ch2 world 4.25e9 =
  **~2,030x split**, i.e. at the u32 edge. The CODE1 split code did not cause this; it only routed more light to one place.
- Why it matters beyond the counter:
  1. **Conservation:** a wrap destroys 2^32 quanta. Every later step is "exact" relative to a corrupted state, so
     "error 0 on non-overflow steps" proves the split code, not the run. **No science run may contain an overflow.**
  2. **Evolution:** a creature holding ~1,000 splits of energy is effectively immortal and wins every freed slot. Selection
     then rewards hoarding and early arrival, not foraging. Any BP guild/niche result (D2 rare-advantage, birth gaps) in an
     uncapped forest world would be partly measuring this.
  3. **Headroom:** today's FOREST is already within ~2x of the limit; any richer world (more sun, longer runs) hits it.

## Options
| option | cost | verdict |
|---|---|---|
| A. Relax the test only, fix u32 later | ~0 | OK for CODE1's code, **not** for BP runs (problems 1-2 stay) |
| B. **Relax + run BP with `energy_cap = 4`** | ~0 code (built, tested: test_fp1e E1-E6) | **recommended** |
| C. Move creature energy to u64 / two-word counter | large: WGSL atomics, saves, CPU key, fingerprints | not needed; hides the hoarding problem instead of fixing it |
| D. Per-creature upkeep that grows with E | new mechanic + spec + proof | maybe later, as a design choice, not a bug fix |

Why B is safe: the cap trims grants and leaves the excess in the field (`particles_globe.wgsl` p_grant), so the ledger stays
exact; cap 4 = 8.4M quanta, **512x below** 2^32; E2 showed it is inert in the plain brainless world (it changes nothing where
creatures never get rich).

## Recommendation for the fix job
1. Do what review-BP-CODE1 says (drop DEBUG; 65536 uncapped: error 0 on every non-overflow step, print first overflow step).
2. **Add:** FOREST, sun_split16 = 65536, `energy_cap = 4`, 300 steps: error 0 and overflow False on **every** step, maxE <= 4 x split.
3. Spec-BP1 note (Claude-Project to word it): all BP worlds run with `energy_cap = 4`; any row with overflow = run invalid.
   Print maxE / split in the run summary as a headroom check.
4. Then CODE2. The u32 limit becomes a non-issue for BP; keep "u64 energy" off the queue unless a future world needs >2^31.

One check for Jay: D10 approved cap 4 for FP1; extending it as the default for BP worlds is a small decision worth a yes.
