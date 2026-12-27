# What changed in Kinmere

Plain words, newest version first. Add a line in the same commit as each merged change. At release time, the "next" section becomes the release notes.

## 0.3.6 (next, not released)

**The world**
- Terrain: dark lowlands without sunlight, where waste gathers and feeds the creatures that eat it. The land can have natural, irregular shapes, and grassland and dry plains grow different foods. (12/25 and 12/26)
- Body genes: every creature carries ten inherited numbers besides its brain. (12/26)
- Bonds: a child can stay tied to its parent, so families can form bodies. Genes decide who stays and how freely energy is shared through the bond. (12/26)

**Speed**
- Steps take about a third of the time on the developer's graphics card (6.1 ms instead of 19.6), and the world comes out exactly the same. (12/26)
- Two worlds can run side by side, for about 1.4 times as many worlds an hour. (12/26)

**Watching**
- Study runs on terrain now film themselves: the whole world, one picture a day, odd moments and close-ups. Creatures glow in the colour of their way of life on earth-coloured land. (12/26)
- With bonds on, a second film shows bodies by size. (12/26)

**Viewer**
- Going back in time now brings back everything in a study world: terrain, forests, body genes, bonds, brains, and every switch as it was. A world that went back and ran on is exactly the world that never went back. (12/27)

**Saves**
- Terrain, body genes and bonds are saved and loaded with the world. (12/25 and 12/26)

**Studies**
- Lowlands: waste eaters lived on in the lowland worlds, and every bar set beforehand was passed on two seeds. (12/25)
- Test gene: the reading method found a gene known to help, in all five ways of life. (12/26)
- Herding: creatures follow food and waste, not each other. Bonds make them bunch up. (12/27)
- Bonding, first look (two worlds, signs only): evolution leaned towards staying tied in waste eaters and away from it in sun eaters. Tied sun eaters did not survive the dark better than single ones. (12/27)

**Study runs look after themselves**
- A study run checks the computer and the written predictions before it starts, keeps a log of its own speed, and checks its files when it ends. The numbers stay closed until the films were watched. (12/27)

**Known problems, to be fixed before release**
- The viewer can't open worlds with the newer brains, which includes all recent study worlds.
- Rewind loses bonds, body genes, tree stores, soil and waste pools.
- The README doesn't list Pillow, which the viewer needs.
- A small file of brain-sense numbers is missing from the public repo, so two tests stop on a fresh download and lowlands study worlds can't be made.
- Rewinding to before a settings change keeps the changed setting.
- The New world window shows far too low a memory need for large worlds.

## 0.3.5 (12/21/2026)

First public release: the sim, its tests, and the full working record. See the release page on GitHub.
