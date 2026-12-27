# BOND PHYSICS: the exact rules for parts 2 to 4 of the bonding build

Claude, 12/26/2026, written before any code. The plan is `spec-BONDS.md` (draft 9); the genes are `spec-GENES.md`. This page turns the plan's words into whole-number rules, so two people who never see each other's code must get the same world. It changes no rule and no bar of draft 9.

## Settled here
| Open point | Settled | Why |
|---|---|---|
| Damping | On the whole speed difference of the two creatures, not only along the bond | The checking model did this, and the plan's safety sum (spring + 2 x damping) assumes it |
| Rounding | Every division cuts toward zero | A pull and its counter-pull are then exact opposites, also after a quarter turn at a cube edge |
| When a bond snaps | Distance measured **after** the move of the same step | As in the checking model. A pair at 4.1 squares can be pulled back inside 4 before it is measured, so the forced-snap test uses 7 squares |
| Faces that don't touch | The bond snaps | Opposite faces are never within 4 squares |
| Dead and too far in one step | Counts as ended by death | One ending per bond |
| Bonding without genes | Refused, and also together with the test gene | Gene 0 can't be *stay* and the test gene at once |

## The table
**P1.** `bond`: 6 numbers (u32) per slot, a partner's slot or NONE = 0xFFFFFFFF. Both partners list each other. Empty places may lie between full ones. A dead slot has six NONE. When bonds are switched on, nobody is bonded.

## Order of one step
Food and waste as today up to and including `p_write`; **P3 energy flow**; senses and brains (they see the energy after the flow); **P4 pull**, from the positions and speeds before anyone moves; `p_move_death` with the pull added; **P5 clear**; births; **P6 new bonds**.

## Where is my partner?
**P2.** L = squares per face side x 65536; positions are 0..L-1. For creature i on face f at (a, b) and partner j on face g at (p, q):
- g = f: D = (p - a, q - b), and W = j's speed.
- g touches f across side d of f (`EM[f, d]` = (g, dp, rev, R)): undo the crossing. inward = p if dp is 0 or 1, else q; along = the other one. o = inward if dp is 1 or 3, else L - 1 - inward. s = L - 1 - along if rev is 1, else along. In f's own axes the partner stands at out coordinate L + o if d is 0 or 2, or -1 - o if d is 1 or 3, and at along coordinate s. For d 0 and 1 "out" is the first axis, for d 2 and 3 the second. D = that position - (a, b). W = j's speed turned back: the transpose of R times j's speed.
- Otherwise: out of reach. No pull, and P5 snaps the bond.

Seen from j, the same pair must give exactly -D turned into j's axes.

## Energy flow (P3)
From one snapshot of all energies after `p_write`. For each bond of i with j:
q = (|e_i - e_j| x min(*valve* i, *valve* j)) >> 19, in u64. That is 1/8 of the difference when the smaller valve is fully open (65536). The richer one gives q, the poorer one gets q. All six bonds use the same snapshot. With the switch `shut` every q is 0 and genes stay as they are.

No creature can fall below 0 or rise above its richest partner. The sum of energies does not change by one unit.

## The pull (P4)
For each bond, with r = floor(sqrt(Dx^2 + Dy^2)) and T(x, n) = x / n cut toward zero:
- spring = T(Dx x (r - 65536), 4r) and the same for y; 0 if r = 0
- damping = T(Wx - vx, 32) and the same for y

pull = the sum over the creature's bonds. It is added to vx and vy where the push and the noise are added: before the clip, the speed limit and the cost of moving. All in i64.

## Letting go (P5)
After `p_move_death`, before births. For each bond, with the new positions:
1. Either partner dead: ended by death.
2. Else out of reach, or Dx^2 + Dy^2 > (4 x 65536)^2: snapped.

Both sides clear their own place. Each bond is counted once.

## New bonds (P6)
At each birth, after the child has its genes: the child *wants to stay* if (h3(parent slot, 6020) & 65535) < the child's own *stay* (gene 0). So 0 never stays and 65536 always does.
- Wants to stay and the parent has an empty place: the child's slot goes into the parent's first empty place, and the child's row is [parent, NONE, NONE, NONE, NONE, NONE]. Counted as made.
- Wants to stay, parent full: single. Counted as full.
- Else single.

A creature gives birth at most once a step, so no two births touch the same row.

## Counts
**P7.** Every step reports made, ended by death, snapped and full. **Bond book:** bonds now = bonds before + made - ended by death - snapped, exactly.

## Checks on a saved state (body checks)
1. Every bond is listed by both partners.
2. None leads to a dead or empty slot, to the creature itself, or past the last slot.
3. No partner stands twice in one row.
4. Number of bonds = living creatures - bodies, where a loner is a body of one. Ends with step 1b.

## Switches
`set_bonds(shut=False)` turns bonding on in a running world with genes. Off means unchanged: no buffers, no kernel reads them, the same save keys, and the world equals today's bit for bit, with and without lowlands.

## Passes when
1. **Hand-worked cases,** noise and brains off: two creatures at a known distance on one face; a pair across each of the 12 cube edges, from both sides; a chain of three whose middle dies; a parent with 6 bonds giving birth; a slot freed and used again in the same step; a pair 7 squares apart that snaps; a pair 4.1 squares apart that is pulled back and stays.
2. **Opposites:** with the speed limit out of reach, the two pulls of a pair add up to zero (turned at edges), and so do the flows.
3. **Snapshots:** for single steps of a real small world, the answer key's flow, pull, snaps, deaths and new bonds equal the graphics card's, number for number.
4. The body checks and the bond book hold at every table row.
5. Everybody's *stay* at 0: the world without bonds. Valves shut: the energies follow no flow.
6. **Planted bugs that must be caught:** a bond kept after a death, a speed not turned at an edge, the parent's *stay* used instead of the child's, the larger valve used instead of the smaller, rounding toward minus infinity, distance measured before the move, a reused slot that keeps an old bond.

## Who writes what
| Piece | Who | Sees |
|---|---|---|
| Answer key `bond_key.py` (numpy, stand-alone: P2 to P7 and the body checks) | Muse, scratchpad | this page, `globe_geom.py` for the edge map |
| Hand-worked cases | Claude, frozen before both | this page |
| Graphics card code | Qwen4 | this page and the code, never the answer key |
| Body measurements and made-up test data | Flint, scratchpad | this page |

## Measured 12/26/2026
- Speed on a real world after one day with bonds (about 370,000 creatures, 1,500 steps): 6.43 ms a step without bonds, 7.03 with bonds, 6.96 with shut valves. So bonds cost about 9 %. Running it twice gave the same world.
- Two worlds with bonds at once: **not measured.** The memory guard stopped the pair while the second world was loading, at 1.9 GB of free memory (floor 2.0). The card held 13.9 GB of its 16 just before. Until more memory is free, the study runs one world at a time.
- A one-day technical run through the study's runner (`nat-mixed-s1`, gene seed 11, valves free) took 132 s with films. The bond book and the body checks held at every table row, and the energy book was exact.
