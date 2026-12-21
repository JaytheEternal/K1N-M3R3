# bp_world.py -- job BP-CODE2 helpers: the SPEC BP-1 v1.1 B7 UNLINKED branch and the day-0 branch switch.
# Imports: numpy as np, globe_cpu as gc.
import numpy as np
import globe_cpu as gc


def unlink_copy(world):
    """Spec BP-1 B7 (CS 32): every alive creature's write recipe becomes its diet-derived write shares.
    Copy from a COPY of the absorb rows, so nothing is read after it was overwritten."""
    parts = world.get_parts()
    alive = parts[gc.ROW_ALIVE] == 1
    src = parts[gc.ROW_A:gc.ROW_A + 4].copy()
    for j in range(4):
        parts[gc.ROW_A + 4 + j, alive] = src[(j + 3) % 4, alive]
    world.set_parts(parts)
    return world


def branch(world, **dials):
    """The day-0 switch of one arm: unlink first when the arm moves from LINKED to UNLINKED, then the dials."""
    if dials.get("bp_link", world.p.bp_link) == 0 and world.p.bp_link == 1:
        unlink_copy(world)
    world.set_bp_dials(**dials)
    return world
