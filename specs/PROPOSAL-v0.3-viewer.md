# PROPOSAL v0.3: the live viewer (Kinmere)  -  draft 2026-12-09, the Owner decides
Goal (docket section 1): watch the globe LIVE, with pause and speed controls, in the nature-map colours
(gpu/globe_colors.py), instead of waiting for snapshot sheets.

## What the host has (checked 12/9)
| Technical | Value | Plain English |
|---|---|---|
| tkinter + Pillow ImageTk | installed | A window with buttons and a live picture, NO install needed |
| rendercanvas | installed, but no window backend (glfw / Qt not installed) | Drawing straight from the GPU into a window would need one small install |
| wgpu 0.33 | installed | The sim already runs on the GPU |

## The one real problem: moving data off the GPU
A picture needs the field + creatures. Copying them to the CPU each frame costs:
- small globe (N=64, 4 channels, 200k creatures): ~15 MB per frame -> fine, ~10-20 frames per second.
- full globe (N=418, 32 channels, 1M room): ~550 MB per frame -> ~1 frame per second or worse. Too slow.
The fix: paint the picture ON THE GPU and copy only the finished picture (1024 x 768 x 4 bytes = 3 MB).

## Proposed plan (two phases, no installs in either)
PHASE A  -  viewer.py with tkinter (local team writes it; Claude specs + reviews):
- one window: the picture (net or map), a stats bar (step, alive, steps/s, births, deaths, energy error), a legend.
- keys/buttons: SPACE pause/resume; + / - speed (steps per frame 1, 2, 4 ... 64); S one step while paused;
  V net <-> map; H hue relative <-> absolute; P save a snapshot PNG into snapshots/; Q quit.
- uses GpuGlobe + globe_colors.py exactly as snap_globe does (same look as the snapshots).
- a --headless mode for tests: runs K frames, saves the last frame, prints frames/s; the test checks that the frame
  equals snap_globe's render of the same world state (same colours, pixel for pixel).
- good for small and medium globes (N up to ~128).
PHASE B  -  full-size speed (only if Phase A is too slow for the worlds you want to watch):
- paint_globe.wgsl: a GPU "painter" that turns the field + creatures into the picture on the graphics card
  (the local team writes it from globe_colors.py; tested against globe_colors.py within a small tolerance).
- viewer.py copies only the 3 MB picture per frame -> full-size globe live at roughly 10+ frames per second.
LATER (docket): click a creature to inspect it; zoom; rewind (v0.4 snapshots); colony colours when bonds exist.

## Decisions for the Owner
1. Phase A now, Phase B only if needed?  (Claude recommends: yes)
2. Window size: 1024 x 768 (fits a 1080p screen with the controls) or larger?
3. Anything else you want on screen from the start (e.g. a population graph over time)?
