# Consult 28: last soundness check of the bonding plan, before anything is built

**Asked by Jay, 12/26, 4:46 PM ET:** "Before we do, we run this plan by claude science one final time to ensure its soundness."

**The plan:** `bonding/bonding-design-draft-8.md`. Nothing is built. The build costs days of local-team work, so this is the cheapest moment to find a fault.

**Read first:** draft 8 whole. **Then as needed:** consult 25's answer (it shaped the design), `bonding/bonding-review-draft-6.md` with its code and saved worlds in `bonding/review-draft-6/`, `lowlands/TR1-verdict.md`, consult 27's answer, and the public code on main (`gpu/bp_terrain.py`, the globe step, `runs/tr1/` tables).

## What changed since consult 25 and the review
- 33 runs became five stages, with a stop after each.
- The world is lowlands plus food regions, starting from four saved worlds (two kinds of start, seeds 1 and 7).
- The "chosen" bar is measured against eight idle genes, not consult 25's twin rule.
- The race has six kinds in one world, with valves shut (Jay, today).
- Steps are 3.2 times as fast. A 16-day run takes 12 minutes instead of about 27, films included, before the unknown cost of bonds. The whole study is now under 2 GPU hours, so several cuts made for time could be undone.
- Jay noticed in the first film that the map's regions are square blocks. A natural-shaped map (a quarter lowland, same total sunlight) was approved by Jay at 4:42 PM ET today. The four starting worlds are being made again on it now.

## Questions
1. **Verdict: build, build with fixes, or stop?** Look hardest for a fault that would waste the build or make the main answer unreadable. Separate "must fix before the build" from "can wait until the runs".
2. **Can stages 1 and 2 answer the main question?** The review puts the chance of finding a 5 % advantage at 12-72 % in stage 1 and 2-56 % in all four worlds. The time budget has since loosened. What is the best use of about 2 to 4 GPU hours: seeds 8 and 9 (which need their own starting worlds), more repeats, all four worlds at once, a different rule than "all 4 of 4", or the plan as it is? If you change the number of worlds, give the exact rule, with its false-sign and finding rates in the review's settings.
3. ***Stay* and *valve* together.** Open valves probably cost births, and valves start spread from 0 to 1. Could *stay* be "rejected" only because of sharing? Is splitting by low and high *valve* enough, or is a run with valves shut needed beside it?
4. **What if bonding is rejected everywhere?** Consult 25's toy at the real sun speed points that way. Would the study then show *why*, and would it still tell us what to do in step 1b? Is anything in the bond physics (spring 1/4, rest 1, snap 4, damping 1/32, joining only at birth) likely to decide the answer by itself?
5. **The race.** Are the "holding together", "overpowered" and "whoever bonds wins" readings right with six kinds and shut valves? Are 4 days, the 60 % bar and the extension to day 8 sound, now that longer runs are cheap?
6. **The map.** The start worlds move to natural shapes before stage 0. What must be checked on them before bonding starts, and does anything in the plan still lean on the square map?
7. **The answer keys.** Would the tests in "Building it" catch a wrong bond rule in the real world, where the CPU version can't run?
8. **Too much?** Name anything that could be dropped without losing the answer.
9. **Your forecast** for stages 1 and 2, with odds, before any run. Say where it differs from consult 25's.

## Rules for the answer
- Short, plain English, verdict first. Every fix gets a place in the plan and the wording to use.
- Say what you computed, what you only read, and what is a guess.
- Jay's settled choices stay unless you find that one breaks the study: genes first, damped bonds, no bonus if evolution says no, sharing off in the race, six kinds. If one does, say so plainly.
- Don't tune the rules until bonding wins. Evolution decides.
- No runs on Jay's PC, no commits, no edits to the plan. Reedbed and Oracle questions are closed.
- Answer in `consults/28-bonding-final-check_answer_claude_science.md`, code and data beside it as `28-*`.
