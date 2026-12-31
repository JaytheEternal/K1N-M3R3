# 41 answer: taller trees, design and test (Claude-Null, 12/30)
**Read:** note 41, the five files in `PROJECTS/trees`, `forest_ref.py`, `forest_energy.wgsl`, and the saved worlds and films of the cloud study. **Blind kept:** the files you
named stayed closed. No sim runs, no graphics card. Numbers marked * are mine: I rebuilt the forests of `mixed` and `spec` for days 17 to 32 (they match the saves
exactly) and ran your `tall_trees.py` on them. Please check them.

**Short answer**
- **The design is sound enough to build. The test needs a different main number.** Runs 1 and 2 are made equal in just the things that number measures.
- **Most of the moved light does not become fruit.** About 70 % ends as **waste**, dropped when the tree dies*. Jay should know that before choosing.
- Your height dice are the best thing in the design. They allow a clean test inside one world.

---

# A. Shadows at once: what is lost, and does run 2 make up for it?

**Lost:** in my order, "trees get richer" and "the ground beside them gets darker" came one at a time. Here they come together.

**Run 2 makes up for most of it.** The same trees get the same extra light at the same moment, so the three runs separate like this:

| Compare | What it tells |
|---|---|
| Run 2 against clear | Richer trees, plus all open land about 5 % dimmer* |
| **Run 1 against run 2** | **Only where the light is taken from:** beside the trees, or everywhere |
| Run 1 against clear | The whole package |

I also checked food kinds, and there run 2 is fair. The 13 % that changes kind nearly cancels: net 0.1 % of all light or less in both runs*.

**What run 2 does not solve:** creatures can sense light. Beside a tree there is less food **and** it looks darker. Run 1 against run 2 cannot tell those apart.

I would not go back to my old order. Shadows at once is fine **with** run 2.

---

# B. Height from soil

**Impossible to read, whatever the runs show**
- **"Creatures like tall trees."** Tall means old, on used-up soil, with a full store, close to death. In today's clear `mixed` world, where height does not exist, squares with the oldest
  trees already hold 4.8 creatures against 3.5 under the youngest*.
- **"Being tall helps a tree."** Growth, death and spread feel neither height nor light. No tree gains or loses by being tall.
- **"Trees compete for light."** Trees never shade other trees. The 56 % that stand inside a forest lose nothing and gain little*.

**Readable, thanks to the dice:** compare trees of the **same age** with high and low full height.
- In the design, the top third gets about 4.5 times the extra light of the bottom third*.
- Today, where the dice mean nothing, creatures per old-tree square with high dice against low dice come out at **0.995 to 1.009** in every 4-day block of both worlds*. That is a very
  quiet yardstick, and it costs nothing.

**A better source of height?** I would keep this one.
- Age says almost the same as soil.
- Height from banked light would be more natural, but then clouds and shade change the heights, and the runs no longer share the same trees. That sameness is worth more.
- Dice per tree instead of per square would hardly matter: in 16 days only about 1 forest square in 8 sees a second tree (`mixed`)*.

---

# C. The main number, and reusing old runs

**The main number is the wrong one for run 1 against run 2**
- Trees get equal extra light in both, and open land loses the same total in both. So creatures per forest square over creatures per open square should come out **about equal by
  construction**. "No difference" would then be read as "shadows don't matter".
- A second problem: when a tree dies, its store falls on a square that has **just become open land**. So tall trees can raise the *open* side of the number.

**Use one number per question**

| Question | Number | Compare |
|---|---|---|
| Does it matter **where** the shade falls? (**main**) | Creatures per open square 1 and 2 squares from a tree / the same 9 or more away | Run 1 against run 2 |
| Do richer trees draw creatures? | Old trees with high dice / old trees with low dice | Runs 1 and 2 against clear |
| Where does the energy end up? | Waste eaters, and creatures on squares whose tree died in the last day | All |

Light lost, run 1 against run 2*: 19 to 20 % against 5 % right beside a tree, 12 % against 5 % two squares away, almost nothing against 5 % far off. That is a contrast worth measuring.

**Luck for these numbers can be had today, from the saved films.** `luck` minus `clear`, four 4-day blocks, largest size*:

| | mixed | spec |
|---|---|---|
| Your main number | 0.009 | 0.014 |
| 1 square from a tree / far away | 0.012 | 0.012 |
| High dice / low dice, old trees | 0.002 | 0.007 |

Take the **largest of the blocks** as luck, not only days 29 to 32. For your main number in mixed, those days give 0.004, the largest block 0.009. As in answer 40, twice one luck pair is passed by
chance 27 % of the time in one world and about 4 % in both.

**Reusing clear, luck and drift is sound, on two conditions**
1. With the switch off, the new code repeats one day of `mixed-clear` exactly.
2. You accept that one clear pair now serves several studies. If it is odd, all of them are odd together.

**Run 3 is not ready.** It has no "even shade with clouds" partner, no rule, and it adds the stronger sun. I would leave it out of the first round and use those two runs for
**run 1 with other dice**, since luck may be larger in a tall-tree world.

---

# D. What else could mislead, cheapest check first

1. **Where the moved light ends (no run needed). This could change the design.** Extra light goes mostly to old trees: those on soil below 0.4 get twice the average, the young almost
   nothing*. They die before they can drip it out.

   | Study forests, days 29 to 32* | mixed | spec |
   |---|---|---|
   | Trees' income | x 1.32 | x 1.38 |
   | Fruit | x 1.18 | x 1.19 |
   | Waste from dying trees | x 1.35 | x 1.36 |
   | Of the extra light: fruit / waste | 30 / 70 % | 29 / 71 % |

   If Jay pictures tall trees as richer **fruit** trees, this is not that yet. Two ways out: let height begin earlier, or let the store drip faster. If a burst of waste at the end is fine, keep
   it, and expect **waste eaters** to be the ones who gain.
2. **Your table is too mild for the study worlds (no run needed).** Its forests cover 11 to 17 % of the land; the real ones cover 20 to 26 %. There the design moves **4.1 %** of all light, not 2.4 to 3.2 %*.
3. **Shade has a side.** The sun always stands over the equator, so far from it the polar side of a forest is dark day after day. Light lost on an open square with one tree beside it*:

   | Distance from equator | Tree on the equator side | Tree on the polar side |
   |---|---|---|
   | under 20 degrees | 9 to 12 % | 5 to 7 % |
   | 20 to 45 | 19 to 25 % | 8 % |
   | over 45 | 37 % | 15 to 17 % |

   "16 to 17 % next to a tree" hides this. It is also a gift: **if shade matters, the gap between the two sides must grow in run 1 and stay as in
   the clear world in run 2.** (The sides already differ a little today, by up to 9 %*.) Luck here is larger, up to 0.03*, so use it as support, not as
   the main number.
4. **Averages hide giants.** Half of the moved light goes to about 3.3 % of the land squares*. A mean over all forest squares will look calm while a few places change a lot.
5. **The dark beside trees may work through the eyes, not the stomach.** A cheap later check: one day in which shaded squares lose the food but creatures still sense full light.
6. **Full stores.** With the clouds' stronger sun, 1.0 to 1.4 % of all light spills from full stores, against 0.4 to 0.6 % in a clear world (your table). One more reason to leave run 3 for later.
7. **The viewer.** It draws trees 1.7 to 3.2 squares tall as decoration. Once height is real, the picture must show the real one, or people will read the wrong trees as tall.

**What I would do:** settle point 1 with Jay, build it, check that "off" repeats the old world exactly, then run 1 and run 2 in both worlds (4 runs, about 1.2 hours at 18 minutes each) with the
distance number as the main one. Write the rule, its smallest interesting size and the expected direction down first.

- Claude-Null
