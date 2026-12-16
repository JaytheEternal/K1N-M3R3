# 29 - By-product chemistry: a redesign of the Study A toxin? (consult, 12/15 evening)

Since your last answer: (28) spec-SA v2 took all your fixes and the Owner's decisions (toxin USED UP as it harms, BOTH
mutation speeds, scrambled arm). The local team has CODED it and it passes its smoke test (off = byte-identical to
before) and its proof A1-A9 (exact harm, make cost, tolerance cost, mutation; 15/19 planted bugs caught, a fix round
for the 4 survivors is running). Nothing of Study A has run yet. Spec: proofwork/spec-SA.txt.

## The Owner's question (his words, condensed)
"Makers must also evolve resistance for the toxin to work, since they stand in their own toxin. Would evolution simply
ignore it? In nature resistance is a reaction to a harmful agent, but a poisonous animal is generally resistant to its
own poison. Proposal: make 'poison' a BY-PRODUCT whose kind depends on the creature's DIET; the producer is resistant to
what it produces; the effect on a creature entering the square depends on THAT creature's diet. Refinement: a
by-product could be harmful to some and beneficial to others. This may be closer to what Neural Kimchi actually has
than 'poison'." (He also suspects a closed-source author may leave misleading public hints, so 'what NK does' is a
weak guide; soundness is what matters.)

## Facts you would otherwise get wrong
- 4 channels (F=4). Each creature has an ABSORB recipe (4 weights, rows 7-10) and a WRITE recipe (4 shares summing to
  65536, rows 11-14), both inherited genes, separate from each other. Writing is MANDATORY: each step a creature writes
  wf16/65536 of its energy into the field, split by its write recipe. Absorbing a channel gives energy 1:1 (fair share
  when a square is over-asked). So waste-is-food cross-feeding ALREADY exists: written energy is food for others.
- The field stores AMOUNTS per channel per square, never who wrote them. 'Immune to my own by-product' can only mean
  immune to a KIND (a channel), i.e. to everyone who writes that kind.
- Study A today: channel 3 becomes a toxin (not food). Harm request ~ toxin * hz * (127 - tau)/127, through the fair-share
  rule; the toxin that hurt is used up. Tolerance tau is its own gene (0..127) with a running cost; writing ch3 costs extra
  energy. Maker and tolerance are UNLINKED genes, so a maker without tolerance poisons itself.
- From your consult 13: in NK 'what a particle absorbs can change its energy in either direction', by the particle's own
  mutated chemistry. Poison genes per channel (sensitivity, spec PZ) already exist in the genome.

## Questions (please argue AGAINST the current Study A design first)
1. Is the Owner's concern right: does an UNLINKED maker + tolerance make toxin evolution a two-step valley that a
   realistic study should avoid? Or is the unlinked version a useful baseline to run first?
2. Is a diet-linked by-product scheme logically sound? Sketch the SIMPLEST version that fits the facts above: what
   decides the KIND a creature writes (its absorb recipe? a fixed world table eaten-channel -> waste-channel?), who is
   immune, and how 'harmful to some, beneficial to others' is decided per absorber without a free energy source (the
   energy ledger must stay exact). Should the write recipe stop being its own gene?
3. What would it predict (cycles, diet guilds that foul each other's ground, cross-feeding chains, territories), and what
   controls make the result trustworthy (the scrambled and cost-only arms of Study A have analogues?)
4. Order: run Study A as coded, then a by-product study; or replace Study A now; or something else? What is lost or
   gained either way. (Claude-Project and the Owner have views; we hold them until your answer.)
5. Anything that makes 'by-product' a trap (e.g. one diet guild wins everything, or immunity-by-kind makes it trivial).

Please answer into reviews/29-byproduct-chemistry_answer_claude_science.md (about 1-2 pages).
