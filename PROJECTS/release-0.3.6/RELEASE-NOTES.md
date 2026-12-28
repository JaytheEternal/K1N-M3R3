# Kinmere 0.3.6: a world you can open and watch

Kinmere is an artificial-life evolution sim for one home PC. Small creatures with tiny inherited brains live on a globe under
a moving sun. They eat, move, split, mutate and die, and nobody tells them how to live. This version is about seeing them: a new
viewer, a download that starts with a double-click, and a world with dark lowlands, body genes and bonds.

![The turning planet, creatures multiplying where old trees fell, and glass creatures close up](kinmere-0.3.6.gif)

**Watch it first:** `kinmere-0.3.6-film.mp4` is 20 seconds from the viewer's own drawing code. The planet turns, the view dives to
the night side, old trees fall and creatures multiply on what they leave, and then the world is paused for a close look at the glass
creatures. Every picture is a real step of the world.

## Try it

**Windows:** download `Kinmere-0.3.6-windows.zip`, unpack it, and double-click `Kinmere.exe`. There is nothing to install. A small
world opens on the turning globe, already running. Kinmere times its two looks on your PC and recommends one.

- You need a 64-bit Windows PC and a graphics card with 64-bit whole numbers in shaders. If something is missing, Kinmere says
  what it is.
- So far the download was only tried on the PC it was built on (an AMD RX 7800 XT). Reports from other cards are very welcome.
- The program isn't signed with a paid certificate, so Windows may warn you the first time. The source of the small starter is in
  `tools/starter/`, and `tools/pack_viewer.py` builds the same folder.

**From source, on any system with a fitting card:** see "Running it" in the README, and start with `python start.py`.

## New to look at

- **The Quality look** (key L): a lit planet with hills, a thin layer of air, and real day and night. Each way of life has its own
  colour and shape.
- **Creatures of glass:** come close and you see a glowing nucleus, one arm for every real bond, violet threads that show brain
  size, and gold flecks on a creature that nearly starved and recovered while you watched.
- **Forests at their true size:** seen from above when you are far away, and tall when you are close.
- **A line in plain words** says what is happening: the day, how many are alive, and which ways of life grow or shrink.
- **Going back in time** (key B) brings back everything, and a world that went back runs on exactly like one that never did.
- **Key A** hides the creatures, so you can see the land alone. **Key P** saves a picture with the guide, the day and the step.
- **The picture has its own speed** and no longer holds the world back.

Hills, tree height, soft edges and air are decoration. The rest is the real world as the sim computes it.

## New in the world

- **Dark lowlands:** land without sunlight, where waste gathers and feeds the creatures that eat it.
- **Two kinds of land** that grow different foods, with natural, irregular shapes.
- **Body genes:** ten inherited numbers for every creature, besides its brain.
- **Bonds:** a child can stay tied to its parent, so families can form bodies.
- **Faster:** a step takes about a third of the time on the developer's card, and the world comes out exactly the same.
- **Saves** keep the terrain, genes and bonds, and remember how the world began, so it can be made again exactly.

## What the studies say so far

- **Lowlands:** waste eaters lived on in the lowland worlds, and every bar set beforehand was passed. That is two seeds, so it still
  needs more.
- **Herding:** creatures follow food and waste, not each other. Bonds make them bunch up.
- **Bonding is a first look, and only a sign:** in two worlds, evolution leaned towards staying tied in waste eaters and away from
  it in sun eaters. Tied sun eaters did not survive the dark better than single ones.

The world that opens by itself is scaled down from the bonding study. It is a world to watch, not study evidence.

## Known limits

- Every 100 steps the picture hitches for a moment while a rewind point is saved. "Keep rewind history" in the Sim menu turns that off.
- Very close views of large, crowded worlds are drawn more slowly.

The full list of changes is in `CHANGELOG.md`.

Made by Jay the Eternal with Claude (Anthropic), Team Sylas (open-weight models run locally) and Gemini (Google). Inspired by Fraser
Price's *Neural Kimchi*. MIT license.
