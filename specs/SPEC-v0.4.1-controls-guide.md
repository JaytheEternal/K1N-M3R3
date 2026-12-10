# SPEC v0.4.1 -- controls guide + cleaner bottom bar

STATUS: DRAFT for the Owner (12/10). The Owner approved the direction ("I like all your suggestions, lets
implement it"); the decisions below are the details to approve.

## Why
Owner note (12/10): the keys line under the sim gets messier with every feature (v0.4 alone added Ctrl+S,
Ctrl+O and b; it is now one 400-character run of text). Owner wants a dedicated controls/guide place in the
top menu. The colour/symbol guide is fine. A cleaner keys line under the sim is OK to keep.

## What is there now (measured from gpu/viewer.py, 12/10)
- Bottom of the window, top to bottom: symbols guide line, keys line (`help_lbl`, 22 items separated by `|`),
  status line.
- Help menu has one item, "Keys and symbols...", which shows the same two lines as a plain message box.
- Keys are handled in ONE place (`do_key`), which the menu bar also calls (spec v0.3E D6). Ctrl+S / Ctrl+O are
  bound separately. Mouse: wheel zooms, drag pans (map) or rotates (sphere).
- The keys text is typed by hand in two places (keys line, menu accelerators), so it can drift from what the
  keys really do.

## Decisions for the Owner

**D1 Controls window.** Recommend **Help -> Controls... (F1)**: a small window (not blocking the sim) with the
keys in groups, one row per key: a key-cap box, then a plain-English description.

| Group | Keys |
|---|---|
| Sim | SPACE play/pause, + / - speed, s one step (paused), b rewind 100 steps, n new world |
| View | v net/map/sphere, c creature symbols, g graphs, h relative hue, d ground brightness, r auto-rotate (sphere) |
| Move | mouse wheel or [ ] zoom, drag or arrows pan (map), drag rotates (sphere), 0 reset zoom |
| File | Ctrl+S save world, Ctrl+O open world, p save picture, q or Esc quit |
| Help | F1 this window |

A second part of the same window, **Symbols**, holds the creature symbol guide (circle = eats food, ...), so
the guide has one home. Pressing F1 again (or Esc in the window) closes it.

**D2 One key list.** Recommend the window, the bottom bar and the proof test all read ONE table in the code
(group, key, description). Adding a feature later = adding one row, and nothing can drift.

**D3 Bottom bar.** Recommend only the keys used every minute:
`SPACE play/pause  ·  + - speed  ·  b rewind  ·  n new world  ·  v view  ·  F1 all controls`
Styling: each key as a small key-cap (dark grey box, white text), the description in dim grey, extra space
between items. The symbols guide line keeps its words (Owner: it is fine) but gets the same dim style so the
two lines match. The status line is unchanged.

**D4 Hide the bars.** Recommend **View -> Show bottom bars** (tick box, on by default): untick hides the keys bar
and the symbols line for clean screenshots / streaming. The status line stays (it is the sim's live info).
Menu only, no key (fewer keys to remember; F1 and the menu still work when hidden).
Alternative: a key for it (for example F2).

**D5 Old Help item.** Recommend "Keys and symbols..." is REPLACED by "Controls... (F1)" (same content, better
layout). Help menu then: "Controls...  F1".

## Jobs (after approval; local team builds, Claude proves)
- **V41A** key table + Controls window (F1, Help menu) + restyled bottom bar, built from the table.
- **V41B** View -> Show bottom bars tick box; `--menutest` extended to cover it and the Controls window.

## Proofs (must be able to fail)
1. **Every key in the table works**: headless test presses each table key through `do_key` (except quit and
   picture-save) and checks the matching state changed. Mutation: remove one key's line from `do_key` -> FAIL.
2. **Every `do_key` key is in the table**: the test reads the keys `do_key` handles and checks each one has a
   row. Mutation: drop a row from the table -> FAIL.
3. **Window**: `--menutest` opens Help -> Controls..., checks it shows every table row and the symbols part,
   closes it. Mutation: window without one group -> FAIL.
4. **Hide bars**: `--menutest` unticks Show bottom bars -> both bars hidden, status line still shown; tick -> back.
5. Existing checks still pass (headless gpu/cpu, menutest, save/load, rewind).
6. **Owner look**: F1 window and the new bottom bar on the real screen (screenshot goes to snapshots/).
