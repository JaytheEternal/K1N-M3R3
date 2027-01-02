# What changed in Kinmere

Plain words, newest version first. Add a line in the same commit as each merged change. At release time, the "next" section becomes the release notes.

## next

**The world**
- The daily gene files now save every living creature's full diet, not only its way of life, so later readings can ask finer questions. (1/1)
- "Same directions everywhere (east and north)", a switch in the World menu: brains sense and push east and north instead of along the sides of the cube face they stand on, so a steady lean no longer walks back into the edges where those sides turn. Off is exactly the world as it was. (1/1)
- New trees, a choice when you make a new lowlands world: each tree inherits its height, how much fruit it gives and how many seeds it makes, and shades the squares around it. Dead wood and failed seeds rot on their own square, half of them a day. "Trees shade the open ground" is a switch in the World menu. Saves and rewind keep everything. Without the choice a world is exactly as it was. (1/2)
- A world with the new trees starts from a grown-up forest. Before its first step the forest grows alone for 800 days, from a mix of every shape, so the tallest, the widest sowing and the rest have already sorted themselves out. That takes a while the first time; the same settings open at once after that. 800 days is a setting (`tree_settle`), measured on small planets, so a start value for bigger ones. (1/2)
- New trees grow only while they get light. A seedling that came up at night used to turn all the energy from its seed into wood and starve before morning; now it keeps it until it can catch light. (1/2)
- A step of the world asks less of the graphics card: the light that new trees catch, the brains, the pushing apart of bodies and all the adding up do the same sums with less work, and the whole step is sent to the card once instead of in pieces. Every world is exactly as it was, byte for byte. (1/2)
- Grown-up forests are stored even when Kinmere lies in a folder it may not write to, such as Program Files: they then go to Documents, Kinmere, tree-starts, so they don't have to grow again at the next start. (1/2)
- Drifting clouds, a switch in the World menu: soft patches of shade travel round the globe in four days and change shape on the way. Less light falls under them, so less food grows there. The sun is 1.32 times stronger while clouds are on, so the planet gets as much light as before in the long run. Off is exactly the world as it was. (12/29)

**Viewer**
- "Colour by body size" no longer slows the picture down. The body sizes are worked out about once a second instead of for every picture, and the guide under the picture says so while the world runs. A paused world catches up within a moment. Colour by way of life is unchanged. (1/2)
- The window title now says which world is open and where it has got to: its kind, size and seed, the day, how many are alive, and whether it is paused or running. (1/2)
- A new world made in the New world window starts with "Same directions everywhere (east and north)", "Drifting clouds" and, for a lowlands world, the new trees already ticked. Untick any of them before Create to start without it. Saved worlds, and worlds made by scripts, start exactly as they did. (1/2)
- In a world with the new trees, the Quality look now shows the trees as they are: a taller tree stands taller, its crown seen from above is bigger, and orange dots of fruit appear on it, more and bigger as the fruit ripens towards dropping. The guide under the picture says so. With today's trees the picture and the guide are exactly as they were, tree height still only for looks. Looking changes nothing in the world. (1/2)
- Two tabs, Watch and Study. Watch is the planet with the sentence on top. Study puts every number of the Details window, the readout and the graphs around the planet. Keys g and t switch the graphs and the readout of the tab that is open, and each tab remembers its own. Kinmere opens on Watch. All keys are as they were. (1/2)
- A new look: dark and calm, with one font and one set of colours in every window. (1/2)
- Graphs you can read: a sentence over each one says what it shows, the lines have names, and the scales are round numbers such as 20,000 instead of 8.09e+07. Energy is now in the same units as the sunlight setting. The lowest and highest value stand under each graph, as before. (1/2)
- "1995 look" in the View menu: grey raised panels, blue title bars and black graphs with a green grid. Kinmere remembers the choice for the next start, in window-look.json in the saves folder. (1/2)
- One plain sentence on top says what time it is in the world, how many creatures are alive and how that changed in a day. It replaces the long line of numbers at the bottom. Everything that line showed is now in the new Details window, in groups and plain words: key m, the Details button, or the View menu. Messages such as "saved" stand on a line of their own under the sentence and go away after eight seconds; a failure is red and stays. (1/1)
- A save can't be cut off any more: it is written beside its name first and only put in place when it is whole, so closing Kinmere, or a full disk, never leaves half a file under a good name or takes an older save with it. Closing while a save runs now waits for it, and says so. (1/1)
- Grass eaters are now blue and creatures that eat their own waste are a softer pink, so every way of life stays apart for colour-blind viewers too. (1/1)
- Saved worlds can go to another drive: put the folder's path on the first line of a file called saves-folder.local.txt in the Kinmere folder. Save and Open then start there, and the File menu still opens the old folder. If the drive isn't connected, the viewer asks before it uses the old folder. A save that fails now says so in a box, and the world stays open. (1/1)
- A small fps counter in the corner of the picture, like a game's: "48/60 fps" is the pictures that reached the screen in the last second, then the goal. Key i, or the View menu, switches between small, with details and off. The details show the longest wait between two pictures, how long a step, a picture and the window take, and the steps a second. (1/1)
- On Windows the graphics card now shows the picture itself. Before, every picture went from the card to the processor and back. If a card can't do it, the viewer says so once and goes on the old way. (1/1)
- Pictures come on time. A world that has time to spare no longer holds the picture back at about 40 a second, and on Windows a picture gets into the window several times faster. The world itself is the same. (1/1)
- "Pictures per second" is now called "Picture smoothness (fps)", starts at 60 instead of 30, and says that it changes only the picture, not how fast the world runs. On large worlds 60 takes some speed from the world; 30 gives it back. (1/1)
- Clouds in the picture, with their own opacity slider beside the one for forests. The slider changes only the picture. The guide and saved pictures say whether clouds are drifting, frozen or off, and whether they are shown. (12/29)
- The drawn clouds glide. Before, they stood still for 43 steps and then jumped, 100 times a day. Now they move evenly by the clock at every speed. Only the picture changed: the shade in the world still moves every 43 steps. (12/30)
- "Clouds in the picture" in the View menu now says when a world's drifting clouds are off, and a click there turns them on. (12/30)
- With auto-rotate off, the globe now holds its spot: the ground stays where you left it, also while you zoom, and day and night move over it. Before, the camera followed the sun. (12/29)
- Click "The largest body has ... members" in the readout and the camera flies there. (12/29)
- Click a creature to see a card about it: way of life, diet, energy, brain size, who it is tied to and which founder it descends from. A ring marks it in the picture. (12/29)
- A click finds the creature you saw, also at full speed: it searches the picture that was on screen, not the world a few steps later. (12/29)
- Key f, or the follow button on the card, keeps the camera on that creature until it dies or you move away. (12/29)
- Zooming in on the Quality look, the glowing specks now turn into solid shapes little by little. Before, they all changed at once. (12/29)
- With auto-rotate on, the globe turns evenly, at one speed whatever the world does. Before, it stuttered, most of all just after the start, because the camera also followed the sun. Daylight now moves over the ground by itself. (12/29)
- A new world that can't be opened no longer costs you the open one when it is too big for the brain tables. A box says what went wrong and which world is open, and a new world says when it is ready and paused. (12/29)
- Big worlds run about three times faster in the viewer with rewind on, close to a run without a window: on a world of 890,000 creatures, 50 steps a second in the Quality look where it was 17. The rewind points and the old brains now stay on the graphics card, and the picture and the safety reading cost far less. The world is the same to the last bit, and rewind reaches a little further back. (12/30)
- The picture no longer hitches every 100 steps, when the viewer keeps a point to rewind to: the point is copied on the graphics card at once and put away a little at a time. (12/29)
- For developers: `tools/session_tokens.py` counts the tokens of a Claude Code session and can say when it is time for a fresh one. (12/29)

**Who wrote it**
- Vesper (Meta's Muse, in Meta's app) wrote the code of fourteen jobs for this version, from designs and with reviews by Claude and the rest of the team: clicking the largest body and a flight that stays on target, the globe that holds still and turns evenly, the creature card and following, clicks that land at full speed, the smooth change from specks to shapes, rewind without a hitch and its history on the graphics card, the token counter, gliding clouds, bodies that take up room on the graphics card, the fps counter and the faster window, and the picture shown by the card itself. (12/29 to 1/1)

## 0.3.6 (12/28/2026)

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
- A Quality look (key L, or the View menu): a lit planet with hills, valleys, real day and night and a thin layer of air. From far away creatures are glowing specks. Closer in, each way of life has its own solid shape: ball for grass eaters, pyramid for waste eaters, double pyramid for plains eaters, cube for those that eat everything, ring for those that eat their own waste. Forests are tiny moss trees that turn see-through in front of a creature. Hills, tree height, soft edges and air are decoration, the rest is the real world. (12/27)
- Close up, in the Quality look, creatures turn into glass: see-through bodies with a glowing nucleus in the shape of their way of life, one arm for every real bond, violet threads for brain size, and gold flecks on a creature that nearly starved and recovered while you watched. You can zoom in closer on larger worlds. (12/28)
- From far away, forests are now drawn from above, every tree inside its own square, so a forest looks as large as it is. Come closer and the trees rise to their full height. (12/28)
- Key A, or the View menu, hides the creatures, so you can see the land alone. The world runs on. (12/28)
- The guide says in plain words that a bigger creature has more energy, that dark ground is night or lowland, and that hills and tree height are only for looks. A saved picture (key P) carries the guide, the day and the step under it. (12/28)
- The picture moves more evenly: the window shows every picture that is drawn, on the test PC about 25 a second instead of 15. (12/28)
- Letter keys work with Caps Lock on too, and the key bar names key R, which stops and starts the turning globe. (12/28)
- The globe turns more slowly by itself: once around in 90 seconds instead of 40. (12/28)
- Menus no longer flash or disappear when they stay open for a while. (12/28)
- Small screens: the guide under the picture goes on in a second line instead of being cut off, and the Controls window (F1) uses two columns when one would be taller than the screen. (12/28)
- Kinmere times both looks on your PC when it starts, recommends one, and lets you choose. The View menu shows what each look costs. (12/27)
- Kinmere starts with a double-click now: a folder with Kinmere.exe that brings everything it needs, with nothing to install. A small lowlands world opens on the turning globe, already running. (12/27)
- When the graphics card can't run Kinmere, a message says in plain words what is missing. (12/27)
- Going back in time now brings back everything in a study world: terrain, forests, body genes, bonds, brains, and every switch as it was. A world that went back and ran on is exactly the world that never went back. (12/27)
- Study worlds open in the viewer, with their terrain, genes, bonds and brains, from .kin and .npz files. (12/27)
- Opening a broken file, or a world that can't be built, says what went wrong and keeps the world that was open. When two worlds don't fit on the graphics card together, the viewer asks before it closes the old one. (12/27)
- An error while running pauses the world and shows a message; before, the picture just froze. (12/27)
- The picture has its own speed now, so it no longer holds the world back: on the test PC a full world runs about three times as fast with a picture, and about six times as fast with the picture hidden (key K). The View menu sets the pictures per second. (12/27)
- The viewer shows the real world now, in the colours of the study films: land, day and night, forests (with a slider for how strongly they show) and every creature in the colour of its way of life. Zoom in and every bond is drawn, wider where more energy can be shared. Key X colours creatures by the size of their body instead, key W goes back to the older measuring colours, and a guide under the picture names the colours. (12/27)
- The new look costs less than the old one: on the test PC a full world runs about one and a half times as fast while you watch. (12/27)
- The globe can be turned while you are zoomed in. (12/27)
- A line above the picture says in words what is happening: the day, how many are alive, which ways of life grow or shrink, and how large the largest body is. It reports and never says why. Key T hides it. (12/27)
- New world can make a lowlands world with bonds, scaled from the bonding study, with all five ways of life. It is a world to watch, not study evidence. (12/27)
- The new World menu holds the switches of the open world: sharing energy through bonds, and whether diets can change from parent to child. (12/27)
- The New world window shows the real graphics memory a world needs, and rewind history can be switched off in the Sim menu. (12/27)

**Setting up**
- The README lists everything the viewer needs, and the brain-sense numbers for lowlands study worlds are part of the download. (12/27)

**Saves**
- Terrain, body genes and bonds are saved and loaded with the world. (12/25 and 12/26)
- A save remembers how its world began and every switch thrown since, with its step. The same world can be made again from that, exactly. Older saves open as before. (12/27)
- A world with an odd number of places broke on its first step on the graphics card. It is refused with a message now, and the New world window rounds the number up. (12/27)

**Studies**
- Lowlands: waste eaters lived on in the lowland worlds, and every bar set beforehand was passed on two seeds. (12/25)
- Test gene: the reading method found a gene known to help, in all five ways of life. (12/26)
- Herding: creatures follow food and waste, not each other. Bonds make them bunch up. (12/27)
- Bonding, first look (two worlds, signs only): evolution leaned towards staying tied in waste eaters and away from it in sun eaters. Tied sun eaters did not survive the dark better than single ones. (12/27)

**Study runs look after themselves**
- A study run checks the computer and the written predictions before it starts, keeps a log of its own speed, and checks its files when it ends. The numbers stay closed until the films were watched. (12/27)

## 0.3.5 (12/21/2026)

First public release: the sim, its tests, and the full working record. See the release page on GitHub.
