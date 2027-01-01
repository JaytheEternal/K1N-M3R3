# The rest of the cause: held tight, or kept near the family? (design, 1/1/2027, nothing built)

With sharing shut a tied newborn still has 4 to 5 % fewer children than a single one (`ties-why.md`). This is the smallest test for why.

**What is left to blame.** In the code a tie does two things: energy flows through it, and it pulls. With sharing shut only the pull is left. So "the pull or staying close to family" is really a question about what the pull does:
- **Held tight:** every step it tugs a creature off the way its brain chose and toward its partner's speed.
- **Kept near:** it makes the family stand in the same place, on the same food.

The energy bill of the pull is out already: tied newborns pay slightly less for moving.

**The switch: a long leash.** For testing only, off by default. A tie does nothing while the two are within 3 squares: no spring, no matching of speeds. Beyond that it pulls back as it does now, measured from 3 squares instead of 1. It has to stay below 4, because there a tie snaps. So a tied creature is free step by step but still can't leave its family.
- One number in a spare place of the ties' settings on the card (`leash16`, a 32-bit number, 0 = off = today's rule), and one line in `b_pull`.
- Off, every world must stay the same byte for byte (`digest.py` and the tie tests before and after).
- Not in the viewer's menu and not in saves. A world with the switch on refuses to be saved, so it can't slip into a normal world.

**The run:** bodies on, sharing shut, leash 3, the same two starts, the same two days and the same coin toss. About 15 minutes on the card.

**Measured beside it, for the same coin toss:** distance to the parent, family members on the same square, food on the square. Without these the leash could fail unseen. It works only if tied ones move as freely as single ones inside 3 squares and yet stay clearly nearer to the parent than single ones do. If single ones stay within 3 squares anyway, or if more than one in twenty ties ends by snapping (now fewer than one in a thousand), the test says nothing.

**Reading, the child's own children, both starts** (now -3.9 and -5.1 %, errors 0.3):

| With the long leash | Meaning |
|---|---|
| Half or more of the loss is left | Living near the family is most of it |
| Less than half is left, and tied ones still share their square with as much family as today | Being held tight was most of it |
| Less than half is left, and they share their square with less family | Either the tight hold or the shared square; the long leash can't say which |
| The starts fall in different rows | Not settled |

The third row is the likely weak spot (Gemini's review): a long leash also lets a family spread over several squares. If it comes out, the next step would be to compare, within one run, creatures on squares with much and with little family.

**What it can't say:** which part of holding tight costs (the spring or the matching of speeds), and whether family is worse company than strangers in an equally full place.

**Work:** small. The switch and its tests, one review, then the run. It touches the rules file on the card, so it is built only after the 16-day runs are done.
