# KINMERE-DOCKET history (DONE blocks moved out of the docket to keep it under 40 KB)

## from section 7 (moved 12/14)
- 12/9 Owner LIVE TEST of the viewer: works ('awesome'). Asked: ZOOM (mouse wheel + keys) -> job V3A-ZOOM; window
  title K1N-M3R3 (like the GitHub repo). IDEA (Owner decides): a 3D GLOBE view (sphere seen from space, turning)
  so the planet's rotation is visible -> OWNER DECIDED 12/9: YES -> DONE 12/9 6:41 PM (V cycles net/map/sphere;
  camera follows the sun). 6:48 PM rotation (drag/auto/r) + ground dim (d) DONE. Owner: some LAG while spinning =
  expected (every frame re-projects ~1M pixels in numpy on the CPU). Fix = Phase B GPU painter (or a cheaper
  interim: draw the sphere at half resolution while it spins).
  12/9 8:25 PM GPU painter (P1-P4) DONE: Owner live test "much smoother, less lag". ONE hitch seen once: sphere
  stuck while spinning, cleared itself. Not reproduced, cause unknown (suspects, unproven: the painter's every-30-
  frames refresh read-back, Python garbage collection, sim thread holding the lock). Watch for it; chase only if
  it comes back.

