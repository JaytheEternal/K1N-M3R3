# IDEA: bonds (bodies of many creatures) + eating + trait stealing  (Kinmere, later layers)
Written by Claude 2026-12-09 ~12:40 AM EST after the Owner's question ("are parent-child bonds enough for real
multicellular structures?", raised by Claude Sonnet). Status: IDEA / PROPOSALS for discussion. Nothing gets built
before the Owner's OK. Terms: "creature" = one living thing (one "cell" in biology); "body" = a bonded group of them
(an organism); "square" = one grid square.

## Short answer
Parent-child bonds are the RIGHT ROOT but not enough on their own. Every complex multicellular lineage on Earth
(animals, land plants, red algae, brown algae, two fungus groups) became multicellular by "staying together after
dividing" (clonal), never by strangers clumping. Relatives share genes, so helping each other pays. But staying
stuck together only makes CLUMPS. Real bodies also need: sharing through the joins, messages through the joins,
ways to catch and cut off cheaters, and a regular restart from ONE creature (the egg/spore trick).

## Science anchors (what the proposals copy)
- Gap junctions (animals) / plasmodesmata (plants): pores between neighbouring cells that pass food and small
  signal molecules. In animals EACH cell builds HALF the pore; it only works when both halves line up and are open.
- Egg/spore bottleneck: each new body starts from ONE cell, so all its cells are near-identical relatives; a
  cheater line inside one body cannot carry over into the next body. This is a main reason bodies stay honest.
- Cadherins: "same type sticks to same type" glue proteins. Cells sort themselves into tissues by glue type.
- Cheaters are real: slime moulds (strangers that clump together) suffer cheater strains; cancer (cells breaking the
  body's cooperation) is found across nearly all multicellular life. Bodies fight it with policing, not by magic.
- Lab proof it can evolve fast: "snowflake yeast" became multicellular in about 2 months of selection (Ratcliff
  2012) and grew to visible size over ~3,000 generations in the long-term experiment (Bozdag 2023).
- Eating does NOT pass on memories (1960s flatworm "memory transfer by cannibalism" claims did not hold up). What IS
  real: sea slugs that eat algae and keep the stolen chloroplasts making sugar for months (kleptoplasty); sea slugs
  that keep their prey's stinging cells; bacteria that pick up genes from dead cells (transformation); and the
  biggest one: mitochondria and chloroplasts are swallowed bacteria that were never digested (endosymbiosis).

## Proposals (B1-B9; plain English; the Owner decides)
 B1. ROOT: bonds form at birth, parent to child (clonal route). LATER TOGGLE: touching creatures may also bond if
     their "glue type" genes match (cadherin rule). Relatives match naturally; a stranger can evolve a fake match =
     a real cheater arms race.
 B2. TWO-HALF PORE: each bond has a valve on each side (a brain output, or a gene before brains exist). Energy flows
     only when BOTH valves are open, downhill (richer side -> poorer side) at a rate set by the smaller opening.
     Pushing energy UPHILL (feeding a richer partner on purpose) costs extra energy, like real pumps do.
     Either side can close its half = the first defence against parasite children AND parasite parents.
 B3. MESSAGES: each creature writes a few numbers (2-4) into each bond; the partner's brain reads them. This is how
     identical relatives can become different cell types (skin vs gut vs "egg" cells), as real embryos do.
 B4. SENSES: per bond, the brain also reads the partner's energy and last step's net flow (who has been taking).
     Without this, a body cannot even notice a parasite.
 B5. LET GO: per bond, a brain output "release". A body can cut off a parasite; a child can leave and start a new
     body alone (the egg/spore restart). At birth the brain chooses: stay bonded or swim free.
 B6. BODY PHYSICS: bonds act like springs, so a body moves and turns as one thing. Up to 6 bonds per creature (cells in
     a flat sheet touch about 6 neighbours). Memory: about 38 MB for 400k creatures; small.
 B7. PARASITES: NO hard-coded ban. Give victims the tools (B2 valves, B4 senses, B5 let-go) and let evolution fight
     it out. Metrics track net-taker bonds per lineage. If "cancer" appears, that is a realistic result, not a bug.
 B8. EATING (predation): a new direct action. A "bite" output takes energy from a creature in the same square; an
     "armour" trait reduces bites but costs upkeep. A body eats a body bite by bite; bonded prey share energy, so
     biting one member drains the whole body (like real tissue). The bite loss is NOT 100% efficient (some energy
     goes to the ground as detritus), so the ledger stays exact and food chains stay realistic.
 B9. STEALING FROM PREY ("traits, not memories"), each part a separate toggle, rates are genes (evolution decides):
     a) kleptoplasty: the eater may take over part of the prey's chemistry (what it absorbs) for the rest of its life.
     b) gene transfer: a small piece of the prey's genes (chemistry, or one brain neuron block) may enter the
        eater's NEXT child (cheap for rewind: brains still only change at birth).
     c) brain-piece transplant during life: LATER toggle. Expected mostly harmful between strangers (different
        lineages wire neurons differently, like swapping one random brain region), but interesting among relatives.
     Body eats body = the same rules, applied per creature eaten.

## Order (each = one toggleable layer, measured alone)
 brains (i8, approved) -> bonds B1-B7 -> eating B8 -> stealing B9.
 Option: bonds can be tested BEFORE brains by making valves/messages/let-go plain genes (fixed numbers per creature).

## GPU notes (for Claude; keeps the three promises)
- Slots are stable for life (M4 rule), so a bond = partner slot + partner birth serial (detects a reused slot).
- Exact ledger without atomics: both sides compute the SAME flow from last step's values in a fixed order (lower
  slot first); one adds it, the other subtracts it. Bit-identical runs, GPU == CPU.
- Bonds across globe face seams use the G1 edge map to turn the partner's position into my face's frame.
- Eating needs "who is in my square": a per-step counting sort by (square, slot) = deterministic. A few MB.
- Cost: unknown until measured. Plan a small probe (like the brain probe) before building.
