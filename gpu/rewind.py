# rewind.py -- Kinmere exact rewind snapshots (spec v0.5 V5D2c3, everything since: proofwork/viewer1/spec-REWIND.md).
#
# A snapshot (class Snap) holds every part of a world's state except the brain weights, as copies, never views. The weights are
# too big to copy (4 GB in a full study world), so the world hands over the OLD brain of a slot just before a newborn overwrites
# it: world.undo is the log (class Undo) of the newest snapshot. Going back puts the old brains back and then restores the rest
# through the world's own calls, in the order savegame.load uses.

import copy
import functools
import time

import numpy as np

BUDGET = 1_000_000_000   # Owner decision D12: 1 GB of snapshot memory
READ = 1 << 17           # words a smooth rewind point reads from the card in one go (0.5 MB)
TRIES = 5                # a piece that cannot be read this many times in a row: the point is given up
ROWS = 4096              # an array is kept in pieces of this many rows; equal pieces are shared between snapshots


class Undo(list):
    """spec REWIND R5: the old brains of ONE interval between two snapshots; entries are (step, slots, rows,
    columns, kept, width): of the old brains only the rows and columns with something in them."""

    def __init__(self, capacity):
        super().__init__()
        self.seen = np.zeros(capacity, bool)

    def want(self, slots):
        """The slots whose old brain this log does not have yet; remembers them."""
        slots = np.asarray(slots)
        new = slots[~self.seen[slots]]
        self.seen[new] = True
        return new

    def append(self, entry):
        """entry = (step, slots, W). A slot that never held a creature has an all-0 row: a young world hands over
        thousands of those, so rows and columns of zeros are not kept."""
        t, slots, W = entry
        rows = np.flatnonzero(W.any(axis=1)).astype(np.uint32)
        W = W[rows]
        cols = np.flatnonzero(W.any(axis=0)).astype(np.uint32)
        super().append((t, np.array(slots), rows, cols, W[:, cols].copy(), W.shape[1]))

    @staticmethod
    def full(entry):
        """The old brains W of one entry, exactly as they were handed over."""
        t, slots, rows, cols, kept, width = entry
        W = np.zeros((len(slots), width), kept.dtype)
        W[np.ix_(rows, cols)] = kept
        return W

    @property
    def nbytes(self):
        return self.seen.nbytes + sum(a.nbytes for e in self for a in e[1:5])


def _cut(a, axis, before):
    """a as a list of copied pieces of ROWS rows; a piece equal to the same piece of `before` IS that piece (spec REWIND R6)."""
    out = []
    for i, start in enumerate(range(0, a.shape[axis], ROWS)):
        piece = a[start:start + ROWS] if axis == 0 else a[:, start:start + ROWS]
        old = before[i] if before is not None and i < len(before) else None
        out.append(old if old is not None and np.array_equal(old, piece) else piece.copy())
    return out


class Snap:
    """spec REWIND R2: one moment of a world. arrays: name -> pieces; plain: name -> number; p: its settings object."""

    def __init__(self, world, before=None, defer=()):
        """defer: names of large tables already copied on the card, to be put away in
        pieces later (Snaps.take_smooth); everything else is read at once, as today."""
        self.t, self.p, self.undo = world.t, world.p, None   # p is never changed in place: every switch makes a new one
        self.arrays, self.plain = {}, {}
        self.pending, self.failures = [], 0   # jobs for deferred tables not yet put away; failures in a row
        self.record = copy.deepcopy(getattr(world, "record", None))   # spec RECIPE: the switches as they were written down then
        self.before = before.arrays if before is not None else {}
        if "parts" not in defer:
            self._put("parts", world.get_parts(), 1)
        if "field" not in defer:
            self._put("field", world.get_field(), 1)
        if world.brains is not None and "memories" not in defer:
            self._put("memories", world.brains.get_memories())
        if hasattr(world, "family"):   # the worlds on the graphics card have more than parts, field and brains
            if "family" not in defer:
                self._put("family", world.family())
            self._put("light_mult", world.light_mult())
            self._put("slot_words", world.slot_words())
            if getattr(world.p, "tree_rules", 0):   # the new trees: every table of tree_world.STATE
                for name, a in world.forest.tables(skip=[n[5:] for n in defer if n.startswith("tree_")]).items():
                    if name == "ttick":
                        self.plain["ttick"] = a
                    else:
                        self._put("tree_" + name, a, a.ndim - 1)
            elif world.forest is not None:
                cover, soil = world.forest.cover_soil()
                self._put("cover", cover)
                self._put("soil", soil)
                self._put("store", world.forest.get_store())
                self.plain["tick"] = world.forest.tick_no
            self._put("terrain", world.terrain)
            if world.chem_on and "genome" not in defer:
                self._put("genome", world.genome())
            if world.bgene_seed is not None:
                if "bgenes" not in defer:
                    self._put("bgenes", world.bgenes())
                self._put("line", world.line())
            if world.bond_on and "bonds" not in defer:
                self._put("bonds", world.bonds())
            for name in ("carry16", "pool1", "pool3", "bgene_seed", "bgene_ms16", "bgene_test16", "bond_shut", "glog",
                         "follow", "overflow_at"):
                self.plain[name] = getattr(world, name)
            self.plain["compass"] = getattr(world, "compass", 0)   # spec GLOBE-DIRECTIONS: going back restores on and off
            if world.spacing != 0:   # spec SPACING C5: card worlds keep spacing and touch for going back
                self.plain["spacing"] = world.spacing
                self.plain["body_r16"] = world.body_r16
                self.plain["touch_mode"] = world.touch_mode
                self._put("touch", world.touch())
        if not defer:
            self.before = None   # only needed while cutting: an old snapshot must be free to go

    @property
    def done(self):
        return not self.pending

    def work(self, budget=0.004):
        """Put away deferred pieces for at most about budget seconds (at least one piece).
        True when the point is finished. A piece that cannot be read yet stays for the
        next round; after TRIES failures in a row the error is raised (Snaps then drops the point)."""
        t0 = time.perf_counter()
        while self.pending:
            job = self.pending[0]
            try:
                got = job()
            except Exception:
                self.failures += 1
                if self.failures >= TRIES:
                    raise
                return False
            self.failures = 0
            self.pending.pop(0)
            if got is not None:            # None: the job only read a stretch, nothing to put away yet
                name, axis, index, count, piece = got
                if name not in self.arrays:
                    self.arrays[name] = (axis, [None] * count)
                old = self.before.get(name, (0, ()))[1]
                old = old[index] if index < len(old) else None
                same = old is not None and np.array_equal(old, piece)
                self.arrays[name][1][index] = old if same else piece.copy()
            if time.perf_counter() - t0 >= budget:
                break
        if not self.pending:
            self.before = None
        return not self.pending

    def _put(self, name, a, axis=0):
        if a is not None:
            self.arrays[name] = (axis, _cut(np.asarray(a), axis, self.before.get(name, (0, None))[1]))

    def has(self, name):
        return name in self.arrays

    def get(self, name):
        """The whole array, or None when the world did not have it."""
        if name not in self.arrays:
            return None
        axis, pieces = self.arrays[name]
        return np.concatenate(pieces, axis=axis)

    def put_back(self, world):
        """Everything but the brain weights (those are in place already, see Snaps.rewind)."""
        gpu, brains = hasattr(world, "family"), world.brains is not None
        if gpu:
            world.put_settings(self.p)   # spec REWIND R3
        if brains:
            world.reset(keep_brains=True)   # genes and bonds are off after this, forest and pools empty
        else:
            world.reset()
        if gpu:
            packed = self.get("terrain")
            if packed is not None:
                import terrain
                split, sink, kind = terrain.unpack(packed)
                world.set_terrain(dict(light=self.get("light_mult"), split=split, sink=sink, kind=kind), self.plain["carry16"])
            elif world.terrain is not None:
                world.clear_terrain()
            world.set_light_mult(self.get("light_mult"))
            world.pool1, world.pool3 = self.plain["pool1"], self.plain["pool3"]
            if "ttick" in self.plain:
                world.set_tree_tables(dict({n: self.get("tree_" + n) for n in ("ttab", "tcatch", "tcover")}, ttick=self.plain["ttick"]))
            if "tick" in self.plain:
                world.set_forest_state(self.get("cover"), self.get("soil"), self.get("store"), self.plain["tick"])
        world.set_field(self.get("field"))
        world.set_parts(self.get("parts"))
        if brains:
            world.brains.set_memories(self.get("memories"))
        world.t = self.t
        world.record = copy.deepcopy(self.record)
        if not gpu:
            return
        world.set_family(self.get("family"))
        if self.has("slot_words"):
            world.put_slot_words(self.get("slot_words"), self.plain["glog"])
        if self.has("genome"):
            world.set_genome(self.get("genome"))
        if self.has("bgenes"):
            world.set_bgenes(self.plain["bgene_seed"], self.get("bgenes"), self.get("line"), self.plain["bgene_ms16"],
                             self.plain["bgene_test16"])
        if self.has("bonds"):
            world.set_bonds(shut=bool(self.plain["bond_shut"]), table=self.get("bonds"))
        if world.follow != self.plain["follow"]:
            world.set_follow(self.plain["follow"])
        world.overflow_at = self.plain["overflow_at"]
        if "spacing" in self.plain:   # spec SPACING C5: a point kept spacing and touch brings both back
            world.set_spacing(self.plain["spacing"], self.plain["body_r16"], self.plain["touch_mode"])
            world.set_touch(self.get("touch"))
        if hasattr(world, "set_compass"):   # spec GLOBE-DIRECTIONS: on and off both come back
            world.set_compass(bool(self.plain.get("compass", 0)))


class Snaps:
    """A bounded ring of rewind snapshots, oldest first in `items` (spec REWIND R6 to R8)."""

    def __init__(self, keep=20, budget=BUDGET):
        self.keep = keep
        self.budget = budget
        self.items = []
        self.on = True
        self.copy_bufs = {}        # card buffers for the large tables, kept for the next point
        self.copy_device = None

    def take(self, world):
        """Append a snapshot of the world as it is now, then drop the oldest while over the limits."""
        if not self.on:
            return
        self._settle()
        snap = Snap(world, self.items[-1] if self.items else None)
        if world.brains is not None:
            snap.undo = world.undo = Undo(world.p.capacity)   # the SAME object: every later birth goes into it
        self.items.append(snap)
        self._trim()

    def _large(self, world):
        """(name, source buffer, shape, dtype, axis) of the large tables, read from the
        outside; None when this world cannot be copied on the card (processor worlds,
        old brains), so the old way is used."""
        if not hasattr(world, "family") or getattr(world, "device", None) is None:
            return None
        cap = world.p.capacity
        out = [("parts", world.parts_buf, (world.p.NROWS, cap), np.uint32, 1)]
        if world.brains is not None:
            hsb = getattr(world.brains, "HSb", None)
            if hsb is None:
                return None
            out.append(("memories", hsb, (cap, hsb.size // (4 * cap)), np.int32, 0))
        if world.bgene_seed is not None:
            out.append(("bgenes", world.bgene_buf, (cap, world.bgene_buf.size // (4 * cap)),
                        np.uint32, 0))
        if world.bond_on:
            out.append(("bonds", world.bond_buf, (cap, 6), np.uint32, 0))
        if getattr(world.p, "tree_rules", 0):
            buf = world.forest.T
            out.append(("tree_ttab", buf, (buf.size // (4 * world.p.S), world.p.S), np.uint32, 1))
        return out

    def copy_bytes(self, world):
        """Room on the card a smooth point still needs: 0 once its copy buffers are there. They are the viewer's,
        not the world's, so memory_need.world_bytes does not count them; the viewer asks for this room instead."""
        if self.copy_bufs and self.copy_device is world.device:
            return 0
        large = self._large(world)
        return sum(int(np.prod(shape)) * np.dtype(dt).itemsize
                   for _n, _b, shape, dt, _a in large) if large else 0

    def take_smooth(self, world, room=True):
        """A rewind point taken at one moment and put away over the next rounds: the large
        tables are copied on the card with one copy command, the small ones read at once,
        and the new Undo log starts at that very moment. Without room, or if making the
        buffers or the copy fails, the point is taken the old way. Only the viewer uses
        this; take() is unchanged for everyone else."""
        if not self.on:
            return
        self._settle()   # the copy buffers are about to be used again
        large = self._large(world) if room else None
        if large is None:
            self.free_buffers()
            return self.take(world)
        try:
            import wgpu
            device = world.device
            if self.copy_device is not device:
                self.free_buffers()
                self.copy_device = device
            for name, _src, shape, dt, _axis in large:
                size = int(np.prod(shape)) * np.dtype(dt).itemsize
                buf = self.copy_bufs.get(name)
                if buf is None or buf.size < size:
                    if buf is not None:
                        del self.copy_bufs[name]
                        buf.destroy()
                    self.copy_bufs[name] = device.create_buffer(
                        size=size, usage=wgpu.BufferUsage.STORAGE
                        | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST)
            enc = device.create_command_encoder()
            for name, src, shape, dt, _axis in large:
                size = int(np.prod(shape)) * np.dtype(dt).itemsize
                enc.copy_buffer_to_buffer(src, 0, self.copy_bufs[name], 0, size)
            device.queue.submit([enc.finish()])
        except Exception:
            self.free_buffers()
            return self.take(world)
        snap = Snap(world, self.items[-1] if self.items else None,
                    defer=tuple(name for name, *_ in large))
        if world.brains is not None:
            snap.undo = world.undo = Undo(world.p.capacity)
        for name, _src, shape, dt, axis in large:
            snap.pending.extend(self._pieces(world, name, shape, dt, axis))
        self.items.append(snap)
        self._trim()

    def _pieces(self, world, name, shape, dt, axis):
        """The jobs that put one deferred table away, converted exactly as the old way converts the whole table.
        A job gives (name, axis, index, count, piece), or None when it only read a stretch. Parts lie row after
        row on the card, so they are read in long stretches first: a read for each row of each piece would be
        thousands of waits for the card."""
        buf, queue = self.copy_bufs[name], world.device.queue
        words, count = shape[0] * shape[1], len(range(0, shape[axis], ROWS))
        jobs, whole = [], []

        def stretch(start):
            if not whole:
                whole.append(np.empty(words, dt))
            n = min(READ, words - start)
            whole[0][start:start + n] = np.frombuffer(queue.read_buffer(buf, start * 4, n * 4), dt)

        def piece(index):
            start, stop = index * ROWS, min(shape[axis], (index + 1) * ROWS)
            if axis == 1:
                return name, axis, index, count, whole[0].reshape(shape)[:, start:stop]
            raw = queue.read_buffer(buf, start * shape[1] * 4, (stop - start) * shape[1] * 4)
            a = np.frombuffer(raw, dt).reshape(stop - start, shape[1])
            if name == "memories":
                if np.any((a < -127) | (a > 127)):
                    raise ValueError("a memory value does not fit one byte")
                a = a.astype(np.int8)
            return name, axis, index, count, a

        if axis == 1:
            jobs += [functools.partial(stretch, start) for start in range(0, words, READ)]
        return jobs + [functools.partial(piece, index) for index in range(count)]

    def work(self, budget=0.004):
        """Put away pieces of the unfinished point, about budget seconds a round. Only the newest can be
        unfinished. When it is finished the limits are kept; when it cannot be, it is dropped and the error raised."""
        snap = self.items[-1] if self.items else None
        if snap is None or snap.done:
            return True
        try:
            done = snap.work(budget)
        except Exception:
            self._drop(snap)
            raise
        if done:
            self._trim()
        return done

    def finish_pending(self):
        while not self.work(3600.0):
            time.sleep(0.001)

    def _settle(self):
        """Finish the unfinished point before a new one; if it cannot be finished it is gone, and the new one stands alone."""
        try:
            self.finish_pending()
        except Exception:
            pass

    def _drop(self, snap):
        """Take one point out. Its log of old brains goes on as the log of the point before it, which must know
        every brain replaced since; world.undo is that same object."""
        k = self.items.index(snap)
        if k and snap.undo is not None and self.items[k - 1].undo is not None:
            before = self.items[k - 1]
            snap.undo[:0] = before.undo
            snap.undo.seen |= before.undo.seen
            before.undo = snap.undo
        del self.items[k]

    def free_buffers(self):
        for buf in self.copy_bufs.values():
            buf.destroy()
        self.copy_bufs = {}
        self.copy_device = None

    def _trim(self):
        while len(self.items) > 1 and (len(self.items) > self.keep or self.nbytes() > self.budget):
            self.items.pop(0)

    def nbytes(self):
        """What the snapshots really hold: every piece once, however many snapshots share it, and the old brains."""
        pieces = {id(a): a.nbytes for s in self.items for axis, cut in s.arrays.values() for a in cut if a is not None}
        return sum(pieces.values()) + sum(s.undo.nbytes for s in self.items if s.undo is not None)

    def reach(self, world):
        """spec REWIND R7: how many steps back the oldest snapshot is."""
        return world.t - self.items[0].t if self.items else 0

    def rewind(self, world):
        """Go back to the newest snapshot older than now; None when there is none, then nothing changed.
        An unfinished point is finished first, so rewinding to it works at once."""
        self.finish_pending()
        k = max((i for i, s in enumerate(self.items) if s.t < world.t), default=None)
        if k is None:
            return None
        snap = self.items[k]
        if world.brains is not None:
            self._old_brains(world, k)
        snap.put_back(world)
        del self.items[k + 1:]
        if world.brains is not None:
            snap.undo = world.undo = Undo(world.p.capacity)   # its log starts empty again
        return snap.t

    def _old_brains(self, world, k):
        """From snapshot k on, the FIRST old brain handed over for a slot is the brain it had at that snapshot."""
        done = np.zeros(world.p.capacity, bool)
        slots, rows, n = [], [], 0

        def write():
            S = np.concatenate(slots)
            world.brains.put_rows(S, np.concatenate(rows), np.zeros((S.size, width), np.int32))   # put_back sets the memories

        width = self.items[k].arrays["memories"][1][0].shape[1]
        for snap in self.items[k:]:
            for entry in snap.undo:
                new = np.flatnonzero(~done[entry[1]])
                if new.size == 0:
                    continue
                done[entry[1][new]] = True
                slots.append(entry[1][new])
                rows.append(Undo.full(entry)[new])
                n += new.size
                if n >= ROWS:   # in portions: a long way back can be gigabytes of brains
                    write()
                    slots, rows, n = [], [], 0
        if n:
            write()

    def switch(self, world, on):
        """spec REWIND R8: rewind history on or off; never changes the world."""
        if bool(on) == self.on:
            return   # already so: the history stays
        self.on = bool(on)
        self.clear()
        world.undo = None
        self.take(world)

    def clear(self):
        self.items = []
        self.free_buffers()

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
