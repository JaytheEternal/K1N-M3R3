# 08 answer: brain design v2, groundwork hooks, check order (Claude Science, 12/13)
Understood, and agreed: brains are the point of Kinmere, and the feature work is the order of building, not a detour. Today's base is
sound. What it lacks is a clear route from a sense to an action, a calmer memory, and senses scaled so they can be heard. v2 below is
"adjust", not "rebuild".

## 1. Brain design v2: one page

| part | what | why | cost |
|---|---|---|---|
| **Sense table** | Inputs come from a small table in the world params, one row per slot: kind (slope u/v, own-square level, constant, noise, energy, ...), field channel, scale. The GPU senses pass reads the table; new senses are new rows, not new shader code. | Every coming feature (patches, poison, writes, bonds) adds senses. Without a table, each one is a shader + proof job. | ~0 per step |
| **Relative slope** | Slope sense = (f+ - f-) / (f_here + small floor), scaled so a typical value is ~32-64, with <= ~20% saturation. | Patches make absolute food levels swing by orders of magnitude. A relative ("percent better over there") sense means the same thing in a bright patch and at its dim edge, and in any world size. It also fixes S1b. | ~0 |
| **Reflex path** | Direct input -> output weights, all 64 x 8 (later 64 x 16), int8, random start (about +-64), added before the output shift (scale picked by the CPU check). | Following, avoiding poison and reacting to a partner are each roughly *one weight*. Mutation can climb a single weight; it cannot reliably re-wire a chaotic loop. Also readable: you can plot "slope -> push" per family. | +6-12% of brain numbers |
| **Leaky memory, smaller** | H 32 (setting; 64 allowed), h' = h + (new - h) >> 2, rounding on. | Phase C and the churn check say the loop drowns the sense (step-to-step sd 71 vs mean 37). A leak turns churn into slow drift. Memory is still there for later behaviours (timing, following a partner) and modulates the reflex instead of replacing it. | **faster**: W_hh is 1/4 the size |
| **Constant input** | Slot 3 = 64 (already built). | Working biases: default push, default split timing. | 0 |
| **Typed outputs, room to grow** | O = 16 (from 8): 0-1 push, 2 split, 3 child energy share, 4-7 field write (gate, aim u/v, amount), 8-11 bond (later), 12-15 message (later). A per-type output scale (push cap ~0.15). | Reserving the space now avoids another layout change. Unused outputs cost little. | small |
| **Mutation** | Today's 1% / +-4, plus rare big jumps (1 hit in 100 becomes +-32). Later, optionally, a heritable mutation rate. | Rare big steps can flip a reflex in one birth. Small steps fine-tune. | 0 |
| **Layout version** | A brain-format version number in saves. | Lets v2 load and refuse v1 saves cleanly. | 0 |

**Speed (estimate; measure on the real world):** numbers per brain, today H64 = 8,776. v2 at H32, I 64, O 16:
64x32 + 32x32 + 32x16 + 64x16 (reflex) + biases ~ **4,650** (about 0.53x). The brain pass is memory-bound, so expect the brain share of
step time to fall by roughly 40-50%. Today brains make the world ~5x slower than no brains, so a 4-day run could drop from ~256 s to
roughly **150-180 s**. Thinking only for living slots (code review 3) adds another ~13-29% on the brain pass. With H64 + leak + reflex
instead, cost is about today's +10%.

## 2. Groundwork hooks to build in now (so brains need no redo later)
- **Patches / moving sources:**
  - Build the senses pass around the **sense table** (even if it has only today's rows). Make **relative slope** a table option, default off
    so today's worlds stay bit-identical.
  - Add a **"light on own square"** sense row, because moving sources make light worth feeling.
  - Log from day one: the chemotactic index with its **null (smell 0) and positive (smell 0.5) controls** in the new world; per-family counts
    (already there); intake of channel 0 per creature-step.
- **Poison:**
  - Senses must be able to read **any channel** (slope and own-square level per channel). The sense table gives that for free.
  - Reserve slots 4-11 for channels 1-3 slope u/v + level. Log energy destroyed by poison per family (the ledger term exists anyway).
- **CF1:** add a per-family summary column slot in family.csv (empty for now). v2 will put the population-weighted reflex weights there,
  e.g. "slope u -> push u".
- **Recorder (cheap, general):** every quarter day, write ~2,000 sampled (inputs, outputs) rows. With saves holding brains, that is
  enough for offline response checks without new code each time.
- **Outputs:** if field writes come before v2, implement them as **output rows 4-7 of a 16-output layout**, so v2 is a pure brain change.

## 3. Order of brain checks once the groundwork is in
CPU first, all seconds, from a save of the patches world:
1. **Sense calibration:** the distribution of every sense row in the new world; typical |value| 32-64, saturation <= 20%. Fix the scales here.
2. **Evolvability** of the candidates (today + tune; v2 at reflex scale 2-3 settings; H32 vs H64 leak): **V / L >= 2x today** and
   **M / V >= 0.03**, using real sense distributions. Check the lifetime response's split-half stability (r >= 0.8) instead of per-step C.
3. **Speed:** bytes per brain and a one-day timing run of the best candidate.

Then **one on/off study, bundled into the next feature study** (patches or poison, whichever is current):
- Arms: v2 S1 vs v2 scrambled, plus today's brain S1 vs scrambled if not already run in that world. Full start, 8 paired seeds, 4 days.
- **Adopt v2 if:** the paired delta mean >= +1.5 units with delta > 0 in >= 7/8 seeds, the population-weighted reflex weight "slope -> push"
  rises in S1 and stays ~0 in scrambled, and a run is no slower than today.
- **If it fails:** the readable reflex weights will show *why* (no variation, no selection, or selection the wrong way). That points to
  the next adjustment directly, instead of another round of tests.
