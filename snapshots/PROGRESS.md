# Kinmere: snapshot progress log

Every snapshot of the world, oldest first, until the live viewer exists. One folder per milestone:
`NN_date_what`. Inside each: `step_XXXXXX.png` frames and, from #2 on, `sheet.png` (all frames on one page, labelled).

How to read a picture:
- **Red** = food / sunlight (channel 0). The bright blob is the moving sun.
- **Green** = detritus (channel 1): what dead particles leave behind.
- **Blue** = channel 2 (particles write into it).
- **White dots** = living particles.
- Each colour is scaled to its own brightest 1%, so colours compare *within* a picture, not across pictures.

| # | When (EST) | Milestone | World | What to look for |
|---|---|---|---|---|
| 01 | 12/7 11:29 PM | v0.1, first CPU sim (decimal maths) | 128 x 128 cells, 4 channels, 5,000 particles at start, frames every 100 steps to 1,000 | One big white swarm sits on the sun and follows it as it moves (it wraps around the edges). Red shows only at the swarm's leading edge: fresh sunlight not eaten yet. Cyan halo = detritus + what particles write. Population 5k -> ~13k plateau. 128 px pictures (small). |
| 02 | 12/8 6:56 AM | M4 step 1: the new whole-number (integer) world on CPU, the exact "answer key" the GPU must match | 128 x 128 cells, 4 channels, 5,000 particles at start (room for 20,000), frames every 100 steps to 900; 512 px frames + sheet.png | SAME behaviour as #01, now in exact whole-number maths: one swarm rides the sun's edge and follows it around (wraps at the edges, e.g. step 400 left edge, 500 top). Red only at the leading edge (uneaten sunlight). Faint green/blue rings = detritus + particle trails left behind. Population 5k -> 9,291 (step 100) -> steady ~13,000 from step 200 on; ~60-75 births and deaths per step balance out. Energy books balance EXACTLY every step (error 0). Whole run took ~8 seconds. |
| 03 | 12/8 7:09 AM | M4 DONE: the full-size world running ON THE GRAPHICS CARD (exact match with #02's maths) | 1,024 x 1,024 cells, 32 channels (33.5 million cells), 262,144 particles at start (room for 524,288), frames every 50 steps to 450; 1,024 px frames | PICTURE IS WASHED OUT (tool flaw, fix brief written: SNAP2): colours are scaled to each colour's brightest 1%, and in this huge world the sun covers far less than 1%, so the pale background fills that 1%. Best view = step_000450.png (full size). What happened: the sun here is the SAME size as in the small world, so it can only feed ~12,000 particles -> the great starvation: 258k alive at step 50, 7.5k at step 100, then a steady ~12,000 (births ~ deaths). The swarm sits on the sun mid-picture with a bright cyan core (what particles write); the whole world turns pale green = detritus from ~250,000 dead. Energy books balance exactly (error 0) every frame. |
| 04 | 12/8 9:06 PM | BUDGET TEST + fixed picture colours (SNAP2): a FULL world, big sun (20x today's light: sun_S 4000, spread 45, same brightness per square) on the graphics card | 768 x 768 squares, 32 channels, 300,000 creatures at start (room for 1,048,576), frames every 250 steps to 1,500; 768 px frames + sheet.png | First full-population picture: ~250,000-255,000 creatures form one dense white disc riding the sun as it circles. Red rim = fresh sunlight on the leading edge (not eaten yet); teal ring trailing behind = remains of the dead + chemicals left as the swarm moves on. Black background = the colour fix works (03 was washed out). Ledger error 0 every step. Speed at this size: ~183 steps/s. |
