# rewind.py -- Kinmere exact rewind snapshots (spec v0.5 V5D2c3).
#
# A snapshot is the tuple (t, parts, field, mem, undo, fam):
#   t     the world step number when the snapshot was taken
#   parts the creatures table (a copy, never a view)
#   field the ground fields (a copy, never a view)
#   mem   every slot's memories as int8, or None when brains are off
#   undo  the world's undo log from this point on, or None when brains are off: entries
#         (t, slots, W) with the OLD brain rows of the child slots, taken just before they
#         were overwritten. world.undo IS this same list object, so every later birth on
#         the world appends to it (spec v0.5 V5D2).
#   fam   every slot's family ID (spec LS1 F3), or None for worlds without family IDs (CPU)
#
# rewind() replays the undo logs newest-first until the weights sit exactly as they were at
# the snapshot's t, then restores parts / field / memories through the world's own reset path.

import numpy as np

BUDGET = 1_000_000_000   # Owner decision D12: 1 GB of snapshot memory


class Snaps:
    """A bounded ring of rewind snapshots (spec v0.5 V5D2c3)."""

    def __init__(self, keep=20, budget=BUDGET):
        self.keep = keep
        self.budget = budget
        self.items = []

    def take(self, world):
        """Append a snapshot of the world as it is now, then drop the oldest while over the limits."""
        if world.brains is not None:
            mem = world.brains.get_memories()
            undo = []
            world.undo = undo   # the SAME list object: every later birth appends to it
        else:
            mem = None
            undo = None         # brains off: world.undo stays untouched
        fam = world.family() if hasattr(world, "family") else None   # spec LS1 F3
        self.items.append((world.t, world.get_parts(), world.get_field(), mem, undo, fam))
        while len(self.items) > self.keep:
            self.items.pop(0)
        while len(self.items) > 1 and self.nbytes() > self.budget:
            self.items.pop(0)

    def nbytes(self):
        """Total bytes of every snapshot: parts + field + memories + every undo row."""
        total = 0
        for t, parts, field, mem, undo, fam in self.items:
            total += parts.nbytes + field.nbytes
            if fam is not None:
                total += fam.nbytes
            if mem is not None:
                total += mem.nbytes
            if undo is not None:
                for ut, slots, W in undo:
                    total += slots.nbytes + W.nbytes
        return total

    def rewind(self, world):
        """Go back to the newest snapshot older than now; None when there is none, then nothing changed."""
        k = None
        for i in range(len(self.items) - 1, -1, -1):
            if self.items[i][0] < world.t:
                k = i
                break
        if k is None:
            return None
        t, parts, field, mem, undo, fam = self.items[k]
        if world.brains is not None:
            # weights: undo every birth after t -- snapshots newest first, undo entries newest first
            for i in range(len(self.items) - 1, k - 1, -1):
                for ut, slots, W in reversed(self.items[i][4]):
                    world.brains.put_rows(slots, W, world.brains.get_rows_fast(slots)[1])
            world.reset(keep_brains=True)
            world.set_field(field)
            world.set_parts(parts)
            world.brains.set_memories(mem)
            undo.clear()   # the target's log starts empty again; world.undo stays the SAME list
            world.undo = undo
        else:
            world.reset()
            world.set_field(field)
            world.set_parts(parts)
        if fam is not None:   # spec LS1 F3: reset() put founder IDs back; restore the snapshot's
            world.set_family(fam)
        del self.items[k + 1:]
        world.t = t
        return t

    def clear(self):
        self.items = []

    def __len__(self):
        return len(self.items)


def selftest():
    """GPU world: two rewinds must land EXACTLY on the state remembered at step 30."""
    import globe_cpu as gc
    import savegame

    def run(brains):
        p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0,
                           brains=brains, brain_H=16)
        w = savegame.make("gpu", p)
        s = Snaps()
        s.take(w)
        for _ in range(30):
            w.step()
        s.take(w)
        parts = w.get_parts()
        field = w.get_field()
        if brains:
            W, HS = w.brains.get_state()
        for _ in range(30):
            w.step()
        s.take(w)
        for _ in range(20):
            w.step()
        t1 = s.rewind(w)
        if t1 != 60:
            print(f"REWIND SELFTEST FAIL first rewind returned {t1}, expected 60")
            return False
        t2 = s.rewind(w)
        if t2 != 30:
            print(f"REWIND SELFTEST FAIL second rewind returned {t2}, expected 30")
            return False
        if w.t != 30:
            print(f"REWIND SELFTEST FAIL world.t is {w.t}, expected 30")
            return False
        if not np.array_equal(w.get_parts(), parts):
            print("REWIND SELFTEST FAIL parts differ")
            return False
        if not np.array_equal(w.get_field(), field):
            print("REWIND SELFTEST FAIL field differs")
            return False
        if brains:
            W2, HS2 = w.brains.get_state()
            if not np.array_equal(W2, W):
                print("REWIND SELFTEST FAIL weights differ")
                return False
            if not np.array_equal(HS2, HS):
                print("REWIND SELFTEST FAIL memories differ")
                return False
        return True

    if not run(1) or not run(0):
        return 1
    print("REWIND SELFTEST OK")
    return 0


def main():
    import sys
    if "--selftest" in sys.argv:
        return selftest()
    print("usage: python -B rewind.py --selftest")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
