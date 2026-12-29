# Spec QUALITY: the Quality look (viewer step 6, Claude 12/27)

The world look of spec LOOK gets a second finish. `paint(..., quality=False)`: False is the Performance look, byte for byte as before. True is drawn by the same painter from the same tables. Watching never changes the world.
What is real and what is decoration: the kind of ground, forests, day and night, creatures, their places, colours, energy and bonds are real, as in spec LOOK. Relief, soft edges between two kinds of ground, the air and the
direction the light on a creature comes from are decoration. The help page says so.

- **Q1 Ground.** For each pixel its direction d on the planet (all three views). The ground colour flows smoothly from the middle of one square to the next, looked up at most 0.45 of a square beside d, so edges are soft and
  irregular. Forest is mixed in as in LOOK L4. From afar (a square under 26 pixels, in full under 9) borders are wide and ragged: the colour and height of a pixel are a mean over about two squares, drawn from up to about four squares
  away. Close up they are where they are.
- **Q2 Relief** (second version, after Jay: "no way to see depth"). Every kind of land has a height: lowlands lowest, then grassland, land with both foods, dry plains highest. Ridges and valleys fixed to the planet come on top, strong on high
  land, weak in the lowlands. Slopes facing the sun are bright, the others dark; valleys are darker, high ridges a little paler. From afar the floor of the lowlands also lies in shade; close up the slopes are gentle, so that no hill shadow looks like a lowland. The relief is decoration: the sim has no height. That lowlands are dark and separate is real.
- **Q3 Light.** Real sun direction. Night is dark and bluish (about a third of the day), the edge between day and night is soft.
- **Q4 Air.** Sphere only. The globe is drawn at 0.94 of the size it has in Performance. Its edge is shaded, with a thin blue veil that is strong on the day side, and a thin blue glow outside the edge fades into black.
- **Q5 Far** (a square under 9 pixels; Performance: 8; from 9 to 22 the solid body of Q6 fades in over the speck, 12/29): every creature is a small glowing speck in the colour of LOOK L5, added up; where many overlap the light grows towards full colour and keeps their mean hue. No bonds. Towards the edge of the globe the specks fade a little, by day and night alike.
- **Q6 Near** (fully from 22 pixels a square on). Every creature is a solid body at the place of LOOK L7, in the colour of L5. The shape always tells its way of life, also when the colour tells the body size; it follows the older key (circle, triangle, diamond, square):
  waste eaters a pyramid, grass eaters a ball, plains eaters a double pyramid, those that eat everything a cube, those that eat their own waste a ring. All five cover about the same area for the same energy; radius 1.3 times L7, at most 24
  pixels, times a factor for the shape. The body's long axis points where the creature is moving. Light from the upper left of the screen, bright edges and a small highlight from 4 pixels on, a faint halo of its own colour. Bonds are
  lit tubes with the course and width of LOOK L8. Creatures and bonds are never darkened by night. The higher slot wins, as in L7. In net and map `bonds_drawn` is the same number as in Performance wherever both are near.
- **Q7 The switch.** `v.quality`: off when started with `viewer.py`, chosen in the opening window (spec START D) when started with Kinmere.exe. View menu: "Quality look" on or off; beside it the time one picture takes on this PC with it on and with it off, each as soon as it has been seen. Key `l`. Only for the world look; off is the Performance look.
- **Q8 The guide** under the picture shows the shape in front of each way of life while bodies are drawn, and a line with the five shapes when the colour tells the body size.
- **Q9 Forests** (Jay, 12/27: the creatures are microscopic, so forests are tiny moss trees that tower over them). Far: forest cover raises the ground of Q2 into a rough carpet. Near: a square has one tree, with a chance that follows its
  cover. Each has a stem and tiers of fronds, is seen from the side and is 1.7 to 3.2 squares tall, about five to ten creatures. The tree whose foot is lower on the screen stands in front. Where a tree would hide a creature or a bond it is
  at most 18 % solid. The forest slider fades them, at 0 there are none. How much forest a square has is real; place within the square, height and form of a tree are decoration, and the guide says so.
- **Q10 Trees from afar** (Jay, 12/28, with Claude Science: trees seen from the side make a forest look larger than it is). Under 16 pixels a square there are no single trees, only the carpet of Q9. From there up to 36 a tree is seen from above: a ragged crown of three tiers, 0.42 of a square wide from its middle
  to its edge, inside its own square also where the globe turns away (on the flat map not near the poles, where squares are torn). From 36 to 110 pixels it rises out of its crown, which fades; from 110 on it is the tree of Q9, unchanged.
- **Q11 Creatures hidden.** Key `a`, both world looks: `paint(..., creatures=False)` draws the land alone, without creatures and bonds. The world runs on.
- **Q12 Words.** The guide says in plain words: bigger creature = more energy; dark ground = night or lowland; hills and tree height are only for looks; bonds are not drawn from afar. A saved picture carries the guide, the day and the step in
  a strip under it.
