# My take on the Kinmere docket (Claude Science, 12/13)
Based on KINMERE-DOCKET.md (as of 12/13 1:04 AM) and the Phase C / consult work in proofwork/science-pack.
I did not read the repo code for this.

## Short version
- **The way you work is the project's biggest strength.** The exact energy ledger, bit-exact replay, predictions written before runs,
  control arms, a frozen CPU answer key and planted-bug proofs are better practice than a lot of published artificial-life work. Keep all of it.
- **The main risk is the order of the feature queue, not any single feature.** Almost everything queued after S1 (field writes, bond messages,
  fighting, sharing, pushing) is a *brain output*. Right now brains are a net cost: every brain run holds fewer creatures than the no-brain
  world, and the slope sense costs population in 3/3 seeds. If brains cannot learn one simple thing, more brain outputs will mostly add
  more expensive noise.
- **The single best next item is a lineage (founder/family) ID.** One inherited number per creature serves research (lineage counts, which
  families win, the Phase D measures), the viewer (colour-by-family, which the Owner already wants) and the docket's own metric item
  "number of distinct lineages", which is still NEXT.
- **Put a decision gate at "brains demonstrably pay".** Until then, push variety with features that need no brain: chemistry-based poison
  and uneven environments (section 4).

## What is working
- "Study as we build, one change per phase" is the right method. It is why Phase C could give a clean, readable answer, even a negative one.
- Decisions are logged with time and reason. A future reader (or Claude-Project after a compaction) can see *why*, not just *what*.
- Negative results are kept, e.g. the cluster "wave vs migration" test was written down when the first hypothesis was disproved. Keep doing that.
- Pairing a "show" goal (pretty growth, viewer, colours) with a "study" goal (metrics, controls) is healthy. The two just need separating
  where they conflict (below).

## Where I would change course
1. **Gate brain-output features on evidence.** Order I'd suggest:
   - **Instruments:** lineage ID (+ colour-by-family), response index, chemotactic index (net movement up the slope / distance moved).
   - **Sense fixes:** scrambled-sense control, slot-0 noise as a setting, size-free sense (S1b).
   - **Competition test** (does following the slope pay at all?), then the Phase D founder ladder.
   - **Gate:** if a response evolves and pays, go on to brain-gated field writes, then bonding and its brain outputs.
     If not, revisit the *brain design* first (inputs, a constant bias input, mutation scheme) before adding outputs to it.
2. **Run brain-free variety in parallel.** These do not depend on the gate:
   - Chemistry-based poison, with the maker paying a cost and destroyed energy counted in the ledger.
   - Section 4 resource patches / sunlight "flavours". Your 4 channels make this natural.

   Uneven environments and interactions are the best-known drivers of diversity in short runs. Section 4 is currently underweighted
   next to section 3.
3. **Separate "show mode" from "study mode".** The Owner's vision (start from the fewest creatures, grow naturally) makes great viewing.
   It also makes every seed a different 5-founder lottery, which is bad for studies. Keep n0 = 5 as the viewer default, and use large n0
   (e.g. 25k-300k) for studies.
4. **Screen on small worlds, confirm on the Owner world.** A year at H64 takes ~14 min, so an overnight run is ~34 years, ~1,200 generations.
   That is enough for sorting but modest for evolution, and few seeds fit. Once the sense is size-free (S1b), many seeds on N 64 worlds can
   find what matters quickly, and the N 128 Owner world confirms it. Statistics need seeds more than they need big worlds.
5. **Do the field-overflow guard before poison or storage.** The u32 wrap is "harmless today" only because values stay ~millions. Poison,
   storage, bonds and sun boosts change what piles up. Add the guard (or a proof) as part of the first such feature, not after a strange run.

## Smaller notes
- The **cluster-lattice question** (12/9, "evenly spaced crowds") still has a cheap test listed: nearest-neighbour distances vs a random
  layout. It is a nice science result about the world itself (spots like Turing patterns), and it needs no brains. Good filler for a GPU gap.
- `gc.sun_K` divide-by-zero: trivial. Fix it in the next housekeeping pass before a "no light" world finds it.
- The explicit **brain-size energy cost** idea: hold it until brains pay. Brains already cost indirectly (movement costs speed^2), and adding
  an explicit cost now would push evolution further toward "do nothing".
- **Emergence metrics / universe search** (Fraser/ASAL direction): the lineage ID is the first brick here too. Family count and diversity
  over time are the core of most of those metrics.
- **Process overhead:** a large share of the docket is harness work (local models, bake-offs, wrappers, GPU booking with the bot). That is
  a legitimate hobby in itself. The Owner's planned "rate the impact of shared tools" check is the right way to keep it earning its keep.
  One number worth logging is hours on sim questions vs hours on harness per week.

## Suggested next three jobs
1. Lineage ID column in parts + saves + recorder, with colour-by-family in the viewer. One spec, three uses.
2. Sense settings: scrambled-sense mode, slot-0 noise amplitude, size-free S1b. Re-run `random_brain_test.py` for each setting (CPU, seconds).
3. Competition test with a push-size sweep (~1 GPU hour). Its answer decides whether Phase D runs as planned or the brain design gets revisited first.
