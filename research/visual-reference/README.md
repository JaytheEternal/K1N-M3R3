# Kinmere visual reference (started 12/13 5:38 AM, Owner idea)

> Public copy: the images indexed below are third-party material (mostly stills from Fraser Price, our inspiration:
> https://x.com/fraserpricee) and are kept only on the author's PC. The index and what we took from each stay here.

Inspiration for how Kinmere should LOOK. Read this before any viewer or visual-appeal work (docket: VISUAL APPEAL, TRAIL
LOOK, colour-by-family). Kinmere takes inspiration and builds its own look ("we aren't copy cats"). Keep a note of what
we take from each image, and never clone an image. Private reference only: the material belongs to its authors.

## How to add
- Owner sends a screenshot / video, and Claude-Project saves it here:
  - `inspiration/<date>_<short-name>.png` for single images;
  - `<source>-<n>/` for frame sets.
- Claude-Project adds ONE line to the index: file, source, what it shows, and what we take from it (or "nothing yet").
- Videos go in `videos/`, which is kept locally and gitignored (too big for git history). Stills from a video go in a
  committed folder.

## Index
### Fraser Price's sim (the inspiration for Kinmere), 3 videos the Owner sent on 12/12
- **fraser-video-1/** (video `videos/fraser-video-1.mp4`, sent 12/12 8:35 AM; 65 s highlight reel of many evolved
  universes)
  - Contact sheets: `scenes_1`, `even_1`, `even_2`. Single frames: `full_7`, `full_63`. Crop: `zoom_7`.
  - What it gave us (docket 12/12 8:47 AM):
    - colour-by-family (lineage hue drifting with mutation);
    - readable field depletion / dark cells;
    - the Owner's WHITE-background option (ink-style multiply blending; dark keeps additive glow).
- **fraser-video-2/** (video `videos/fraser-video-2.mp4`, sent 12/12 9:13 AM; frames `v01`-`v08`, full frames
  `full0` / `full40` + HUD crops)
  - What it gave us (docket 12/12 9:14 AM):
    - brain-gated field writes;
    - evolved sensing range, per-creature chemistry, moving sunlight sources;
    - a live zoom viewer with ball shading.
- **fraser-video-3/** (video `videos/fraser-video-3.mp4`, sent 12/12 9:37 AM; timelapse frames `v01`-`v12`, `f20`
  / `f20s`, HUD crops `hud1`-`hud3`)
  - What it gave us (docket 12/12 9:38 AM):
    - emergence metrics (family count, patch size, compressibility, trails);
    - disturbance experiments / controlled extinction;
    - a plateau detector;
    - a timelapse HUD line.
- **fraser-posts/** (16 screenshots the Owner resent on 12/13; the 12/12 originals were lost to compaction). Summaries only
  here; read the images for the words.
  - **A1-A5, "evolving universes to search for evolution" (7-post thread, 11 Dec).**
    - His pipeline follows Sakana's ASAL: sample world settings, simulate, embed the footage (JEPA), keep a new world if
      it is unlike the pool, or else an LLM judges which is more open-ended.
    - His twist: a cheap model (xgboost) PREDICTS a world's embedding straight from its settings, without running it.
      This gives a predicted diversity score, plus a predicted open-endedness Elo ladder from pairwise guesses.
    - Exploration bonus from disagreement between an ensemble of predictors; predictors re-trained online; ~2,000 worlds
      simulated so far.
    - A1 shows his MAP-Elites UI: an embedding map beside the world view.
    - Take: our universe-search phase (docket) could start with a settings -> outcome SURROGATE trained on runs we
      already log, before an LLM judge. Our emergence metrics would play the embedding's role. Not built; Owner decides.
  - **B1-B2, "field tensor" thread (7 Nov).**
    - Particles never interact directly: everything goes through the field (read, absorb, write back).
    - Sunlight is injected from random, SHIFTING gauss sources.
    - Per-particle mutated chemistry (what absorbing does to you), with tradeoffs: you can't just eat everything.
    - NN outputs: split gate + child energy; field-write gate + aim + amount.
    - ~10k params per particle on average; the goal is the "simplest set of mutateable primitives".
    - Take: already in our docket (moving sunlight, per-creature chemistry, brain-gated field writes).
  - **C1, 3 million cells video (7 Dec).**
    - ~13 min on 4 RTX Pros; evolved RNN brains of ~20k params, ~60B params total.
    - Random spawning plus division with mutation; "just basic selection for persistence".
    - Take: scale reference. Our goal is the opposite end: one RX 7800 XT.
  - **D1, "neural mold evolution timelapse".**
    - Big saturated lineage-coloured colonies with bubble-like cells on black; a HUD line (zoom, pop, steps/s, fps).
    - He says this world plateaus fast, that he can't yet quantify "interesting emergence", and that he wiped out
      millions of bloodlines halfway.
    - Take: colour-by-family look, a HUD line, plateau detector, emergence metrics, controlled extinction (all docket).
  - **E1, his reason for not open-sourcing** a state-of-the-art evolution sim (Oppenheimer concern; he demos to labs).
    - Take: a release-ethics note for RELEASE-IDEAS.md (decide what Kinmere publishes, and how).
  - **F1-F6, "self-replicating multi-agent systems are an overlooked risk" (14-post thread, 16 Sep).**
    - Neural CA with energy patches. Agents sense, signal, move, bond, split, apply forces, harvest, share and fight.
      NO programmed survival instinct, no training objective.
    - "Multicellular" cooperative behaviour emerges from selection for persistence. His risk argument follows.
    - F1 image: dark teal ground, glowing cream energy patches, colonies with BANDED pink/purple rings.
    - Take:
      - the banding check (docket);
      - a dark background with soft glowing food;
      - "no programmed survival instinct": our built-in smell is exactly such an instinct, which is why the brain gate
        runs with it off.

### Other inspiration
- **inspiration/2026-12-13_afterlight-browser-gi-demo.png**: a post about "Afterlight", a browser demo of real-time
  global illumination built with an AI model (abandoned pool, sun shafts, bounce light on wet tile).
  - What we take: light as mood. Later candidates that fit what the sim already computes:
    - day/night shading from the sun we already simulate;
    - soft glow on food-rich ground;
    - warm family-coloured trails.
  - Nothing built yet.
