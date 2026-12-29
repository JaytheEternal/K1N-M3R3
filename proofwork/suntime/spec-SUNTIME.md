# spec SUNTIME: sun_time.py, the bookkeeping of time in light (numpy only)
A world has `cap` slots. A slot holds one creature at a time; when it dies, a newborn may take the slot. The caller looks at the world every few steps
and calls look(); between two looks it calls births() once per step, in order.

U1 State. SunTime(cap) keeps one array of length cap for each of: open (bool: a creature is being followed here), born (bool: its birth was seen), way, looks, lit, shade, home,
   streak, best, line (all int64, all start at 0; open and born start False).
U2 births(pairs): pairs is an integer array (n, 2) of (child slot, parent slot); n may be 0. No child slot appears twice in one call; a child slot may be a parent slot of another pair
   only if that parent is still the old creature, so read all parents' values BEFORE writing any child. For every pair: if the child slot is open, its old creature is dead: close it with
   dead = 1 (U4). Then the slot starts a new creature: open True, born True, way = the parent's way, looks = lit = shade = home = streak = best = 0, line = the parent's line.
U3 look(alive, way, light, shade, home): five arrays of length cap (bool, int, bool, bool, bool). In this order:
   a. every open slot that is not alive is closed with dead = 1 (U4), and open becomes False;
   b. every alive slot that is not open starts a creature whose birth was NOT seen: open True, born False, counts, streak, best and line 0;
   c. for every alive slot: way = the given way; looks + 1; lit + 1 if light; shade + 1 if light and shade; home + 1 if home;
      streak = streak + 1 if light, else 0; line = line + 1 if light, else 0; best = max(best, streak).
   Slots that are not alive keep whatever they hold and are never read again before they are started anew.
U4 Closing slots appends one row per creature, int64 columns in the order of COLS = (way, born, dead, looks, lit, shade, home, best, streak, line), with the values held at that moment.
   Rows are kept in a list of arrays; inside one call the order is by slot number.
U5 finish(): closes all open slots with dead = 0, sets open False everywhere, and returns all rows as one int64 array (n, 10) in the order they were closed; (0, 10) when there are none.
U6 No loops over slots: a call with cap = 1,000,000 must take well under 0.2 s. The given arrays are never changed.
U7 top(values, share): the value at which the top `share` of the values begins: sort ascending, take index ceil(n * (1 - share)) capped at n - 1, using round(n * (1 - share), 9) before ceil;
   nan for no values. top(x, 0.5) of 1..10 is 6; top(x, 0.25) of 1..10 is 9.
