# spec SPEEDS: picture speed and sim speed are two things (viewer 0.3.6, step 2)

Today the viewer draws after every step (or every n steps), so a slow picture slows the sim. After this change the sim runs at its own speed
and the picture at its own. Watching never changes the world.

Names: everything is in viewer.py, class Viewer (v). The worker thread steps and draws; the window only sets fields.

S1 Sim speed. LEVELS is a list of steps per second: [1, 2, 5, 10, 20, 50, 100, None]; None is full speed. DEFAULT_LEVEL is the place of 50. v.speed_idx is the
   chosen place, v.rate_cap its value. faster() and slower() move one place and stop at the ends. speed_label() gives "5/s" or "full speed". v.speed (steps per
   picture) no longer exists.
S2 Picture speed. PICTURES = [60, 30, 15, 5, 1, None] pictures per second; None is "every step". v.pic_rate is the chosen value, 60 at the start (30 before 1/1/2027).
S3 tick() is one round of the worker. Running: if a step is due by the sim speed, exactly one step; then a picture if one is due. Paused: no step, a picture if one is
   due. It returns the new picture, or None when none was drawn. With pic_rate None a picture is due after every step, and while paused on every call.
S4 A picture is due when 1 / pic_rate seconds have passed since the last one began. Drawing never takes more than about half of the time while the sim runs:
   after a picture that took d seconds, the next one begins at least d seconds after it ended. (Not with pic_rate None.) That half-the-time rule counts only
   while the sim is running and behind (full speed, or more than one step interval late); otherwise a picture is due 1 / pic_rate after the last one began,
   however long it took.
S5 Hidden. v.hidden True, or v.minimized True (the window sets it): no picture is drawn at all, tick() returns None, the sim runs on at its speed. When both are False
   again, the next tick() draws at once. A picture is also due at once after: a rewind, a new or loaded world, one single step, pausing.
S6 The average sim speed is exact: with rate_cap 20, 3 seconds give 60 steps, give or take 2, whatever the picture does. A lag of up to half a second (a slow picture) is made up,
   after a longer one the clock starts again. A new sim speed counts at once.
S7 A command from the window (save, load, rewind, pause) waits for at most one step and one picture.
S8 v.last_sps is the real number of steps per second, v.last_pps the real number of pictures per second, both over windows of at least 0.5 s. The status line shows both, or
   "picture hidden".
S9 Nothing a viewer sets here changes the world: the same number of steps gives the same world, byte for byte, with any sim speed, any picture speed, hidden or not.
S10 The window: menu View has "Picture smoothness (fps)" with the choices of S2 and a check mark "Hide picture" (key K). The Controls window lists K (table KEYS). The window
   puts a picture on the screen only when it is new, or when the size, zoom or position changed: showing the same picture again costs time the sim needs.
   While hidden, the picture area says "Picture hidden. The world runs on."
S11 The card way: on Windows with a card world, the worker presents the painted picture straight from the card into the picture widget, with no
   read-back; the window only counts it. KINMERE_PICTURE = card, fast or plain forces a way. Three show failures in a row fall back to the usual way.
S12 The rules of spec OPEN stay as they are, above all O3 (an error pauses the world, gives one message, and is tried again at most once a second).
