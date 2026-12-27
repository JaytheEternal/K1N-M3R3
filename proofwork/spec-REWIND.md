# Spec REWIND: going back brings back everything (viewer 0.3.6, step 1)

The viewer keeps snapshots of the running world (gpu/rewind.py, class Snaps) and can go back to one. The sim has no hidden random
state, so a world that went back and runs on must become the very same world as one that never went back.

## Rules
**R1 Exact.** Run a world to step a, take a snapshot, run on to step b, rewind. The world is now byte for byte the world of step a,
in every part of its state, dead slots included. Run on to b again: byte for byte the world of step b.
This holds for every world the viewer can open: with and without brains, old brains and brain v2, terrain, forests, body genes, bonds.

**R2 Everything.** A snapshot holds: step number, creatures, ground fields, families, memories, forest (cover, soil, store, tick),
the two waste pools, terrain map with its carry share, the per-square sunlight multiplier, body genes, second ancestor label, gene
seed and gene dials, the bond table, whether the valves are shut, the chemistry genome (chemistry worlds only), and the settings (R3).

**R3 Switches as they were.** The settings object `world.p` and the switches in R2 are the ones of the snapshot's moment. If somebody
changed a switch after the snapshot (harm, mutation size, brain scramble, brain dials, brain size, blind walk, valves, bonds or genes
switched on, terrain switched on), going back undoes that change, and running on gives the world in which the switch was never touched.

**R4 Watching changes nothing.** A world with snapshots taken along the way stays byte for byte the world without any.

**R5 Old brains, once.** Brains are too big to copy whole (a full study world: 4 GB). Instead the world hands over the OLD brain of a slot
just before a newborn overwrites it. Between two snapshots a slot's old brain is kept only the FIRST time; later overwrites of the same slot
in the same interval are not read from the graphics card at all.

**R6 Memory.** `Snaps(keep=20, budget=1_000_000_000)`. After each take the oldest snapshots are dropped while there are more than `keep`,
or while `nbytes()` is over `budget`, but the newest one always stays. `nbytes()` is the real size: every array held, each counted once.
Parts of the state that did not change since the snapshot before are shared between the two, not stored twice.

**R7 How far back.** `reach(world)` = the number of steps from the oldest snapshot to now; 0 when there is none.

**R8 Off switch.** `switch(world, on)`. Off: all snapshots are dropped, the world hands over no old brains any more (`world.undo` is None), and
`take` does nothing. On: works again and takes a snapshot at once. `on` is an attribute (True at the start). Switching never changes the world.

## Calls (class Snaps)
`take(world)`; `rewind(world)` goes to the newest snapshot OLDER than now, returns its step number, and drops the newer ones; it returns None and
changes nothing when there is none. A second rewind goes further back. After a rewind the snapshot it landed on is still there, so running on
and rewinding again lands on it again. `nbytes()`, `reach(world)`, `switch(world, on)`, `clear()`, `len(snaps)`.
`snaps.items` is the list of snapshots, oldest first; each has the attribute `t`.
