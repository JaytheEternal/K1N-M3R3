# Stage 0: the first day with bonds

**The run.** `t1`: start `runs/natural/nat-mixed-s1-world.npz`, 1 day, gene seed 11, bonds on, valves free, everybody single at the start. It was made on 12/26/2026 as a technical test; the Owner decided that it counts as stage 0 (12/26, 11:55 PM ET). No claims are made from it.

## What Jay saw, before any measurement was opened
12/27/2026, 12:07 AM ET, own words: "Visually, the last t1-film, is the most interesting. You can see the groups of waste eaters and everything eaters moving together in those areas, where as before it was mostly static"

Not blind in one point: Claude had seen the shares of body sizes printed on one frame of the bodies film while checking the drawing.

12/27/2026, 12:10 AM ET, own words: "also the sun eaters still seem to stay as individuals, either that or its hard to discern the groups because of how fast its moving (this is why the viewer slowdown feature was added)"

(Jay wrote this without having seen any numbers. Claude had opened them a minute or two earlier, after the first observation was written down.)

## The numbers, opened after the first observation
**What is compared.** Day 1 of `t1` (with bonds) and day 1 of stage 0a's `0a-mixed-s1` (genes, no bonds), both from the same starting world. Both films take a picture every 179 steps and play 24 a second, so playing speed is not the reason for a difference. The 16-day film only runs on for longer. Not a perfect control: stage 0a gave one gene a small built-in advantage. One world, one day, no error bars.

**1. Waste eaters and everything eaters moving together: fits, not proven.**
- Clumping in the whole-world film (spread of the counts divided by their mean), without and with bonds: waste 1.49 and 1.77, everything 2.66 and 3.44, own waste 1.76 and 2.56, grass 4.59 and 4.98, plains 3.78 and 4.17. All five rose.
- In the close-up, creatures of one body move much the same way over 20 steps: 0.62 to 0.71, where 0 is no agreement and 1 is exactly the same way.
- Neighbours of the same kind that are not known to share a body: everything 0.29 with bonds, 0.06 and 0.08 in two close-ups without; waste 0.15 and 0.01, but on about 100 creatures and very uneven. The close-ups show different places, and a body tied together outside the picture counts as strangers here, so this is weak evidence.
- They do not travel further. Every group in the run's table moved 5 to 10 % slower at the end of the day than without bonds, and the patches of waste and everything eaters shifted slightly less between pictures (4.1 against 4.6 squares, and 6.3 against 7.3).

**2. Sun eaters staying single: partly.** Share of creatures by body size at the end of day 1, in %:

| Way of life | Creatures | Alone | Pair | 3 to 8 | 9 or more |
|---|---|---|---|---|---|
| waste | 29,302 | 23.5 | 12.2 | 33.5 | 30.8 |
| everything | 96,659 | 39.5 | 15.1 | 23.8 | 21.6 |
| own waste | 29,194 | 46.8 | 16.1 | 20.9 | 16.2 |
| grass (sun) | 103,562 | 50.8 | 15.8 | 19.0 | 14.4 |
| plains (sun) | 111,402 | 55.4 | 15.3 | 16.4 | 13.0 |

**3. The "stay" gene after one day** (mean, start 0.50): waste 0.54, everything 0.46, own waste 0.38, grass 0.33, plains 0.30.

Largest body at the end 380 creatures. Creatures in mixed bodies: 5.4 % of those in bodies.

Scripts: `proofwork/film_compare.py`, `proofwork/move_together.py`, `proofwork/slow_sun.py`.

## Later remark from Jay, after the numbers were opened
12/27/2026, 12:11 AM ET, pinned on `t1-odd-1.png` at a stream of everything eaters crossing the plains between two lowlands: "Here in the movies you can see them shifting around with the waste as groups. we should consider observing for herding of sorts. It makes sense while predation still isnt a thing no?"

**Idea for a herding check (not built, not approved):** ask whether creatures that are *not* tied to each other head the same way more than their food and waste explain. Three things look alike in a film and must be told apart: tied bodies, everybody following the same waste, and real herding. Measuring it before predation exists gives the starting level to compare with later.

**Followed up the same night:** a clean day without bonds at the same spot, and a herding check. Results in `herding.md`: the extra bunching with bonds holds up (waste +21 %, everything +34 %), and there is no real herding.
