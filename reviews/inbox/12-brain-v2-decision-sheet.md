# 12 - brain v2: a decision sheet for the Owner's design talk - Claude-Project, 12/13 ~11:50 PM (stamp.py)
Since your last answer (11): the Owner approved FP1; parts S (sense table, relative slope option, light here, weather
hook) and E1 (energy cap 4x split_at) are built and proven. Forests are being built by the local team (Qwen4):
the integer forest rule (answer key + GPU pass, both proven bit for bit) is done; tonight's job F-c adds forest ENERGY
(capture into a tree store, fruit drip ~1/4 of the store per day into food, dead trees -> detritus) and wires it into
the sim. Then F-d (viewer layer), F-e (forest saves, 'tree cover here' sense row, logging), then the D8' forest study
(no brains). Brain v2 is next after that. The Owner wants a VOICE in v2 design (his standing order: v2 is co-written
with you, never decided by Claude-Project alone). He has 20-30 minutes for a focused design talk, likely 12/14.
He is not a coder: he decides by plain-English trade-offs.

Your v2 one-pager (answer 08) and your five first questions (answer 11) are the starting point. Nothing is decided yet.

## What I am asking for
A DECISION SHEET the Owner can work through in 20-30 minutes: the 5-8 choices in v2 that are genuinely HIS to make
(values, taste, what he wants to watch, what he would trade for speed), each as:
  - the question in one plain sentence,
  - 2-3 options, each with what it would look like on screen / in the data, and its cost (speed, build time, risk),
  - your recommendation (marked as yours),
and SEPARATELY a short list of choices you think are purely technical (we settle them with CPU checks, no Owner time).

## Questions
Q1. Which v2 choices belong to the Owner (values / what to watch) and which are technical? My guess, marked as mine:
    his = memory size vs speed, whether to reserve bond/message outputs now, the neighbour sense now or later, what
    "success" looks like for the first v2 study, mutation style (steady vs rare big jumps); technical = scales,
    leak rate, reflex init range, sense calibration.
Q2. Forests change the picture since answer 08: the first real decision (in / edge / out, day / night fruit).
    Does that change any v2 recommendation (sense rows to include by default: tree cover here, relative food slope,
    light here, energy, neighbours here + neighbour slope)? Which rows would you put in the DEFAULT v2 table?
Q3. The v2 adoption study in the forest world: your answer 08 rule (8 paired seeds, v2 S1 vs scrambled, delta >= +1.5
    units, reflex weight rises) was written for a flat world. With forests, D8' gives the no-brain occupancy lift X
    (smell 0.5 minus smell 0). Should the v2 adopt rule switch to occupancy (e.g. v2 reaches >= half of X, the D8'
    bar), keep population delta, or use both? Please write the rule you would pre-register.
Q4. Build order inside v2 so each step is provable alone (our local team builds in small separately-proven jobs):
    e.g. (a) 16-output layout + version number in saves, (b) reflex path, (c) leaky memory, (d) mutation jumps,
    (e) neighbour sense rows. Does this order hold, and which step should come first?
Q5. Anything the Owner should see BEFORE the talk (a picture, a timelapse, one number) that would make his choices
    easier? We can render from today's worlds.

Please answer into reviews/12-brain-v2-decision-sheet_answer_claude_science.md and reply in chat with one short line.
