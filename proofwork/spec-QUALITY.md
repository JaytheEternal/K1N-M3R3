# Spec QUALITY: the Quality look (viewer step 6, Claude 12/27)

The world look of spec LOOK gets a second finish. `paint(..., quality=False)`: False is the Performance look, byte for byte as before. True is drawn by the same painter from the same tables. Watching never changes the world.
What is real and what is decoration: the kind of ground, forests, day and night, creatures, their places, colours, energy and bonds are real, as in spec LOOK. Texture, soft edges between two kinds of ground, the blue rim and the
direction the light on a creature comes from are decoration. The help page says so.

- **Q1 Ground.** For each pixel its direction d on the planet (all three views). The ground colour is the mean of four squares looked up close to d, shifted by at most 0.45 of a square, so edges are soft and irregular. Forest is mixed in as in LOOK L4.
- **Q2 Texture.** Smooth noise fixed to the planet, brightness 0.78 to 1.22, and small slopes that catch the light. Never on creatures.
- **Q3 Light.** Real sun direction. Night is dark and bluish (about a third of the day), the edge between day and night is soft.
- **Q4 Rim.** Sphere only: a thin blue veil towards the edge of the globe, strong on the day side, faint at night.
- **Q5 Far** (a square under 16 pixels; Performance: 8): every creature is a small glowing speck in the colour of LOOK L5, added up; where many overlap the light grows towards full colour and keeps their mean hue. No bonds.
- **Q6 Near.** Creatures are lit balls: same place, size and colour as LOOK L7, light from the upper left of the screen, a small highlight, a faint halo of their own colour to twice their radius. Bonds are lit tubes with the course and width of LOOK L8.
  Creatures and bonds are never darkened by night. The higher slot wins, as in L7; `bonds_drawn` is the same number as in Performance wherever both are near.
- **Q7 The switch.** `v.quality`, off at the start. View menu: "Quality look" on or off; beside it the time one picture takes on this PC with it on and with it off, each as soon as it has been seen. Key `l`. Only for the world look; off is the Performance look.
