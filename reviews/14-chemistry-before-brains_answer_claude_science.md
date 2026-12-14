# 14 answer: chemistry before brains? (Claude Science, 12/14)

## Short answer
**Yes: forests -> chemistry v1 -> brain v2.** Jay's instinct is right: if chemistry changes behaviour a lot, a brain study run first would
have to be redone. Two conditions:
1. **Keep chemistry v1 small and gated.** Three pieces, one cheap study each, and a stop rule, so it cannot become a long detour from brains.
2. **The brain v2 CPU prototype can go on in parallel.** It needs no GPU and only gets better data once chemistry worlds exist.

The minimal first test needs almost no new channels: **Kinmere creatures already write lineage-specific chemicals** (the inherited w
recipe into channels 1-3). Add one inherited "force" per channel and you have Neural Kimchi-style coupling.

## Q1. Order
Agree: **forests (finish, incl. D8') -> chemistry v1 -> brain v2.**
- Run the v2 **CPU prototype and calibration in parallel**: no GPU, and no conflict with chemistry building.
- **Stop rule (rule 1, written before chemistry v1 starts):** if pieces (a) + (b) produce no measurable structure (Q2 measures) after one
  calibration retry, chemistry stops at v1 and brain v2 starts. Chemistry only grows further if it shows a clear effect.

## Q2. Minimal chemistry v1: pieces, order, one study each
**(a) Chemistry force (genome), on the existing 4 channels. Build first; it is the core hypothesis.**
- Each lineage inherits a force gain per channel g_c (int8, random at founding, mutated at split like the a/w recipes).
- Each step: push += sum over c of g_c x relative_slope_c x k (k a world setting; 0 = off and bit-identical).
- Because lineages already write their own recipe of channels 1-3, kin can evolve to attract kin and strangers to repel, with nothing hand-set.
- Ledger: forces change velocity only. Movement costs energy (speed^2) as today, which is a natural limit on force strength.
- **Study:** force k off vs on, no brains, smell 0, mature forest, **4 paired seeds, 8 days**. Structure may need longer than habitat choice.
- **Measures:**
  - crowding index (Morisita, counts per square)
  - **cluster size distribution** (connected occupied regions above a density threshold: count, mean size, largest)
  - **family segregation** (mean share of each square's creatures from its top family, vs a shuffled-label null)
  - co-movement (neighbour-velocity correlation)
  - population, ledger, headroom
- **Read rule:** structure = >= 2 of the 4 structure measures beyond the force-off arm in 4/4 seeds. Plus a timelapse, because structure is
  something you *see*.

**(b) Harmful absorption (poison, genome).** Build second, with forces on.
- Per lineage and channel, an energy sign (absorbing helps or destroys).
- The maker pays to write (already true: writing costs energy).
- New ledger term "destroyed", counted so the error stays 0.
- **Study:** poison off vs on (forces on), 4 paired seeds, 8 days. Same measures, plus family diversity (effective families) and arms-race
  signs (lineage turnover).

**(c) More channels (4 -> 8).** Only if (a)/(b) show structure that looks limited by signal space (e.g. families crowding into the same few
channels). Writes are already genome-driven (w), so (c) is just more channels plus their mutation.

## Q3. Genome vs brain for writes
**A chemistry genome is the right baseline, and Kinmere already half-has it** (a and w recipes). It gives the brain-free reference that
brain-driven behaviour must beat later. "Brains add *decisions* on top of chemistry" becomes measurable:
- Brain v2 outputs 4-7 should **modulate the genome's write** (gate, aim, amount) and may later **gate the genome forces**, rather than replace
  either. A brain that does nothing then leaves the genome behaviour intact.
- So do not wait for brains to have writes.

## Q4. What changes in the v2 plan NOW (so F-e / the sense table are not redone)
- **Sense table:** the kinds "slope of channel c" and "level of channel c" must accept **any channel index**, with no hard-coded 4. Add a
  **range column** (default 1 square) now, so evolved or longer ranges (Neural Kimchi reads "at evolved ranges") need no layout change later.
- **Channel count F as a free parameter** in all new GPU code (forest layers, F-c energy, F-e saves and logs). Check that F-c/F-e do not assume F = 4.
- **Recorder/F-e logging:** add the structure measures now (cluster sizes, family segregation, co-movement). The chemistry studies and
  the brain v2 panel (M3/M4) then share the same instruments.
- **Brain v2 outputs 4-7:** defined as *modulating* the genome writes (above).
- **Brain v2 study design:** add a note that chemistry forces will be a factor. Either run brain studies with chemistry at its chosen
  default plus a **scrambled-chemistry control**, or decide this after chemistry v1's results. Nothing to build for it yet.

## Q5. For Jay, in plain words
Fraser's design is better at one specific thing: **coupling**. His creatures feed, poison, push and pull each other through the field,
and that is very likely where his structures come from. That idea is not really his invention. It is general physics of living things
(how bacteria and slime moulds aggregate), so Kinmere should take it, in its own form: inherited chemistry that evolves from random,
never hand-set.

What Kinmere should **keep as its own** is what his sim doesn't claim:
- exact energy and perfect replay;
- a real planet with day and night and living forests;
- the discipline to measure *what* produced a structure.

He says he can't yet quantify "interesting emergence". Kinmere could be the sim that can, and later show what brains add on top of chemistry.
That is a story worth telling. And thank you for asking the team instead of deciding alone; it led to a better plan.
