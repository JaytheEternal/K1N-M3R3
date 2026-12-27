# Spec OPEN: opening worlds in the viewer (viewer 0.3.6, step 1)

## Rules
**O1 Study worlds open.** Every world savegame can load on the graphics card opens in the viewer, with its bonds, genes and terrain, and rewinds (spec-REWIND.md).

**O2 A failed load keeps the old world.** Whatever goes wrong while opening a file or making a new world, at any point (reading, building, the picture, the first snapshot):
the world that was open is still there, the same object, unchanged, still pausing, stepping and drawing. `v.status_msg` says what happened in one plain line that starts with
"LOAD FAILED: " (new world: `v.rebuild_error` holds the text). A file that is not a saved world gives "LOAD FAILED: <file name> is not a saved Kinmere world".

**O3 The picture never dies silently.** The worker thread must not end because of an error. An error while stepping or drawing pauses the world and puts "STOPPED: " and the error in
`v.status_msg`; the worker goes on and answers the next command. The same error on every picture must not flood anything: one message, and drawing tries again at most once a second.

**O4 Room on the card.** Before a file is loaded or a new world is made, the viewer compares its need with the room (memory_need.py: world_bytes, card_room, verdict).
- "fits": go on.
- "after closing": it does not start. It sets `v.question = dict(text=..., yes=...)`: the text says in plain words that both worlds do not fit together, how much the new one needs, that the open
  world must be closed first, and that everything since its last save is lost. The window shows it as a yes / no box. Yes = the same request again, now allowed to close the old world first. No = nothing changes.
- "too big": nothing starts; the message says how much it needs and how much there is: "LOAD FAILED: this world needs about 5.2 GB of graphics memory, and this card has room for about 3.1 GB". For a new world the line starts with "NEW WORLD FAILED: " instead.
- Room unknown (None): go on as before.
**O5 Closing first.** On a yes the old world, its picture and its snapshots are dropped and their memory is freed BEFORE the new world is built. The file is checked first (settings, format), so a broken
file never costs the old world. If building still fails, a small new world (the settings the viewer starts with) opens, and the message says so.

**O5b Memory comes back.** A world that was closed, or half built when something failed, gives its graphics memory back at once (Python keeps dropped worlds in a ring
of references, so this needs gc.collect() after the last reference is gone). Opening ten worlds one after another, or failing ten times, needs no more memory than doing it once.

**O6 Files.** The Open window lists .kin and .npz files together as "Kinmere worlds", and All files. Saving still suggests .kin.

**O7 Rewind switch.** `v.rewind_on` (True at the start), Sim menu: "Keep rewind history" (a check mark). Off = snaps.switch(world, False): no snapshots, no old brains read. On again starts a new history.
It stays as set when another world opens. The B key with history off says "rewind is off (Sim menu)". The status line shows how far back it goes: "rewind 300 steps", or "rewind off".

**O8 Honest memory line.** The New world window shows the real need from world_bytes: "graphics memory about 5.2 GB", with "of 7.3 GB free" when the room is known.

**O9 Watching changes nothing.** A world opened in the viewer and stepped n times is byte for byte the world stepped n times without it.
