# Spec RECIPE: new lowlands worlds, switches and the record (viewer step 4b, Claude 12/27)

**B1 The record.** `world.record` is plain data and goes into the save as `record`: `rules` (version text), `start` (`kind`, `settings`) or None when the beginning is not known, `changes` = [step, switch, value] in
order. A switch at step t is thrown before the step t -> t + 1. Saves without a record open as before; from the first switch on they get one with `start` None.
**B2 The same world again.** `recipe.rerun(record, until)` makes the world from its start and throws every switch at its step: the result equals the saved world in every table of the save. `python -B recipe.py SAVE`
does this for a file.
**B3 Rewind.** A snapshot holds the record as it was then. Rewound to before a switch and run on = never switched, also when the switch was thrown on the very step of the snapshot.
**B4 Switches** are listed from what the world offers: *Sharing energy through bonds* (valves open or shut) with bonds on, *Diets can change from parent to child* (`mut_sigma`, back on at its old strength) in worlds
of the study kind. A switch that is already so does nothing and writes nothing.
**B5 A new lowlands world** follows the settings of the bonding study, scaled to the planet (sun, founders and room per square), with natural land shapes, forests, brains of 16, body genes and bonds from step 0. One
difference from the study: all four kinds of founders, one per food, begin together; the study let them in one after the other over 8 days and switched land, genes, bonds and diet changes on later. Trials on 12/27
(planet 64, seed 1, 16 days): all together keeps all five ways of life (waste eaters 10 % on day 16); with the last two kinds let in on days 4 and 8 but everything else on from the start, waste eaters nearly vanish
(0.1 %); the study's own order gave 18 %. It is a world to watch and play with, not study evidence.
**B6 The window.** New world offers *Lowlands with bonds* and *Plain world*; the memory line counts genes and bonds. The World menu lists the switches of the open world and says whether its beginning was written down.
**B7 The readout in the window** is made in the worker thread from numbers read off the card, at most every 2 s and never more than about 2 % of the time; it only reads. `before` is the newest earlier reading at
least one day old, or else the oldest reading when that is at least an eighth of a day old. Readings from the first quarter day of a world are never `before`: it is still filling up then. Readings from later than the present step are dropped after a rewind. With the readout hidden nothing is read.
