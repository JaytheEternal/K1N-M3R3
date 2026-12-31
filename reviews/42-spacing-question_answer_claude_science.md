# 42 answer: bodies that take up room (Claude-Null, 12/31)
**Read:** note 42, `particles_globe.wgsl`, `globe_cpu.py`. No sim runs, no graphics card. Numbers marked * are mine: arithmetic, or a small toy of your rule (flat box of 16 x 16
squares, energies 0.5 to 2, noise only; no food, births, brains or bonds; one run per row). Please check them.

**Short answer**
- The rule is workable. But it is two changes in one: bodies get **room**, and life gets **slower**. The slowing is large and would explain much of what you see.
- The planned look has no control for that. The cheapest one needs **no new code**: today's world with a lower `v_damp`.

---

## 1. Is it sound? What does it decide by itself?

**What it decides by itself**

| Decided by the rule | Why |
|---|---|
| **Crowds stop mixing** | Remembering only the way really made wipes out momentum at every bump. See the table below |
| **Life gets cheaper** | Slower creatures pay less. On the same food that alone allows about 15 % more of them*. You saw 22 % with the chosen rule |
| **How full a square can get** | Room goes with energy: about 0.087 squares per unit*. Some 10 units of energy fill a square, in many small bodies or few big ones. Splitting gains no room |
| **Rich beats poor** | The heavier one gives way less. Holding energy now also means holding ground |

| Crowd per square* | Area covered | Move per step | Spreading, against today |
|---|---|---|---|
| 2 | 19 % | 0.23 | 34 % |
| 4 | 38 % | 0.19 | 15 % |
| 8 | 76 % | 0.14 | 6 % |
| 12 | 114 % | 0.11 | 4 % |
| 8, but keeping the speed tried for | 76 % | 0.22 | 44 % |

So most of the slowing comes from **rule 3**, not from the bodies. Your own table agrees: with the speed tried for kept, the headcount is the same as today (4,706 against 4,712). I would still keep
rule 3, because the alternative has creatures pressing forever. Just know its price.

**Check or settle before building**
1. **The fullest squares cannot obey.** Above about 10 to 12 per square the bodies need more than the whole square. At 16, 39 % of touching pairs still overlap by more than a quarter*. Your evolved worlds have a
   tenth of their creatures at 15 to 20.
2. **"Being shoved costs nothing" holds for one step only.** The shove becomes next step's speed, and the creature then pays for that. Decide if you want it.
3. **Bonds.** A bond pulls or pushes towards a distance of **1 square**. Two touching bodies are about a third of a square apart. In a crowd, bonded pairs would strain against their neighbours all the time, and under
   rule 4 they pay for it. The small copies don't mention bonds, so this may be untested. It could quietly select against bonding.
4. **Same moment for all.** Each small move must read everyone's old positions and add up all pushes, with rounding towards zero. Otherwise slot order or a slow drift creeps in. Two bodies on the very same spot need a
   dice throw for direction.
5. **Cube corners.** Squares are skewed there, so discs are not round. Count creatures near corners apart, once.

---

## 2. What could mislead a comparison?

- **"More alive" is not "better off".** Most of it can be cheaper, slower life.
- **More births per day means more evolution per day.** At 9.8 against 6.6, the same 16 days hold about half again as many generations. Compare per generation too.
- **Fewer passes, less crowding and slower moves are the rule itself,** not findings.
- **The late splitters look rescued. That may only be separation.** Their share stops falling at 11 to 15 %, but if crowds hardly mix, patches simply stop meeting. The test: start them at **10 %** and at 90 %. Only if they
  **rise** from 10 % does being rare help them.
- **The small copies cannot show the daily chase.** The day's edge moves 4N / 4,300 squares a step: 0.02 at N 24, but 0.06, 0.12 and 0.19 at N 64, 124 and 200*. A swarm under the rule gets ahead 0.20 at best. In the largest
  world crowds may barely keep up with the sun, and nothing tried so far would warn you. Don't pool world sizes.
- **A jolt at the start.** Evolved crowds suddenly need room and will burst apart. Let the radius grow from zero over the first day, and leave that day out.
- **The brains are used to a world without bodies.** The first days show unfitness, not the effect of room.

---

## 3. Is the planned look the smallest useful one?

**No.** It shows whether the worlds survive and what they look like. It cannot say what room does, or what touch does.

- **Room:** there is no world that is just as slow but without bodies.
- **Touch:** switching on three inputs with random weights disturbs an evolved brain, whether or not touch is useful. "No touch" lacks that disturbance.

**Smaller, and in this order**
1. **Brake control, small copies, today's code.** Lower `v_damp` from 0.9 to about **0.7**, which matches the cost of moving under the rule*, and to about **0.4**, which matches the way made*. Three seeds each, next to today and the
   rule. If headcount and births rise as much as under the rule, they say nothing about room.
2. **Late splitters from 10 % and from 90 %,** same copies, today and rule.
3. **One day in the two evolved worlds:** rule against today, bonds on. Look for the jolt, trapped crowds at dusk, and snapped bonds.
4. **Then 16 days, two worlds, two arms: real touch against borrowed touch.** Borrowed means each creature feels the touch of another, randomly chosen one: same weights, same amount of signal, no information. The brain code already
   does this for the other senses. That is the same 4 runs you planned, but they answer a question.

The unspaced histories are fine as background if they cover the same days with the same code. Before any claim, add a second set of dice for one arm, as a measure of luck.

---

## 4. What else to measure

| Measure | What it tells |
|---|---|
| **Area covered per square,** and the share of squares above 100 % | Where the rule holds and where it fails |
| **Distance from the birthplace** after a tenth of a day and half a day | Real mixing. Speed alone hides it |
| **Kin among touching neighbours,** against shuffled family labels | Whether crowds turn into family blocks. That would change bonding and sharing by itself |
| **Way made by own push, against by shoves,** by energy | Who moves whom, and whether anyone lives off being carried |
| **Energy spent on pushing against neighbours** (tried minus made) | The price of a crowd |
| **Deaths after dusk, by depth in the crowd** | Whether the inner ones are trapped |
| **Energy at splitting** | Whether holding ground makes creatures wait longer |
| **Bonds: distance, snaps, and cost against single creatures** | Whether point 3 of question 1 is real |

**If only one thing is done:** the brake control. It is a change of one existing number.

- Claude-Null
