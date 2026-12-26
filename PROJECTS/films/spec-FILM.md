# Films for every run (Claude, 12/26/2026; plan: faster-runs/plan.md, Jay's go 12/26)
The films only READ the world. A run with films must leave a byte-identical world, and a film that fails must never spoil a run.

**What a run leaves** (all beside its CSV, named after the run):
| File | What | Size (16 days) |
|---|---|---|
| `NAME-film.bin` | creatures per square and way of life, 24 looks a day | about 50 MB |
| `NAME-film.mp4` | the whole world, 24 frames a second, 16 s | a few MB |
| `NAME-strip.png` | one small picture a day | 1-2 MB |
| `NAME-odd.json`, `NAME-odd-*.png` | odd moments (a guild or a way of life doubles or halves within a day, or all creatures change by 15 %) and the frame that belongs to each | small |
| `NAME-close-dDD.bin / .mp4` | 240 steps in a row at one lowland border, only when asked for (`--closeups 1,8,16`, days of the whole run; the last day is filmed over the last 240 steps; days outside the run or overlapping are left out and named) | about 8 MB each |

- Classes are numbers with names and colours in the file header, so bodies can become new classes later without a new format.
- The look (Jay picked it 12/26, change it only with Jay's OK): neon creatures on dark, earthy land, bright by day and dim by night; no blue land, blue is kept for water. The header also carries `land` (names and colours of the kinds of ground: 0 land, 1 lowland, 2 first-food land, 3 second-food land) and `sun`. A recording without `land` is drawn the old, plain way. Close-ups have no night: they last 240 steps, and the point is to see each creature.
- Colours keep one fixed scale over the whole film: a square that gets brighter really got fuller.
- The recording is written look by look, so a crash loses at most the last look.
- Films, strips and recordings are not tracked in git.

Modules: `gpu/film.py` (whole world), `gpu/closeup.py` (close-ups). Hook: `bp_ladder.track(..., look=)` hands over the creature table it
already read; `bp_terrain.py` wires both. Exact rules: briefs/task-FILM-WORLD.txt, briefs/task-FILM-CLOSE.txt.
