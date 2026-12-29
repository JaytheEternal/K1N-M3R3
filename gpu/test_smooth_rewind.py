# test_smooth_rewind.py -- rewind points taken at one moment and put away in pieces,
# so the picture does not hitch every 100 steps.
#   python -B test_smooth_rewind.py          part 1: no graphics card, a stand-in card
#   python -B test_smooth_rewind.py --gpu    part 2: a real lowlands world (for Jay)
import sys
import time
import types

import numpy as np

import rewind

BAD = []
CAP = 9000


def check(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


class Buf:
    def __init__(self, size):
        self.size = size
        self.data = bytearray(size)
        self.destroyed = False

    def destroy(self):
        self.destroyed = True


class Queue:
    def __init__(self):
        self.fail_reads = 0

    def submit(self, batches):
        for cmds in batches:
            for src, dst, size in cmds:
                dst.data[:size] = src.data[:size]

    def read_buffer(self, buf, offset=0, size=None):
        if self.fail_reads:
            self.fail_reads -= 1
            raise RuntimeError("read failed")
        size = buf.size - offset if size is None else size
        return bytes(buf.data[offset:offset + size])


class Enc:
    def __init__(self):
        self.cmds = []

    def copy_buffer_to_buffer(self, src, _so, dst, _do, size):
        self.cmds.append((src, dst, size))

    def finish(self):
        return self.cmds


class Device:
    def __init__(self):
        self.queue = Queue()
        self.fail_create = False
        self.made = []

    def create_buffer(self, size, usage):
        if self.fail_create:
            raise RuntimeError("no room")
        buf = Buf(size)
        self.made.append(buf)
        return buf

    def create_command_encoder(self):
        return Enc()


class World:
    """A stand-in GPU world whose buffers are numpy arrays that go on changing."""

    def __init__(self, cap=CAP):
        self.p = types.SimpleNamespace(NROWS=11, capacity=cap, N=32)
        self.t = 0
        self.device = Device()
        self.record = None
        rng = np.random.default_rng(3)
        self.parts = rng.integers(0, 1000, (11, cap), dtype=np.uint32)
        self.field = rng.integers(0, 1000, (4, 100), dtype=np.uint32)
        self.mem = rng.integers(-50, 50, (cap, 32), dtype=np.int32)
        self.bgene = rng.integers(0, 1000, (cap, 10), dtype=np.uint32)
        self.bond = rng.integers(0, 1000, (cap, 6), dtype=np.uint32)
        self.parts_buf = self._buf(self.parts)
        self.bgene_buf = self._buf(self.bgene)
        self.bond_buf = self._buf(self.bond)
        self.brains = types.SimpleNamespace(HSb=self._buf(self.mem),
                                            get_memories=lambda: self.mem.astype(np.int8))
        self.forest = None
        self.terrain = None
        self.chem_on = False
        self.bgene_seed = 7
        self.bond_on = True
        self.undo = None
        for name in ("carry16", "pool1", "pool3", "bgene_ms16", "bgene_test16",
                     "bond_shut", "glog", "follow", "overflow_at"):
            setattr(self, name, 0)
        self._sync()

    def _buf(self, a):
        buf = Buf(a.nbytes)
        return buf

    def _sync(self):
        for buf, a in ((self.parts_buf, self.parts), (self.bgene_buf, self.bgene),
                       (self.bond_buf, self.bond), (self.brains.HSb, self.mem)):
            buf.data[:] = np.ascontiguousarray(a).tobytes()

    def step(self):
        self.t += 1
        self.parts[:, rewind.ROWS::7] += 1        # the first piece stays as it is, so it must be shared
        self.mem[::5] = (self.mem[::5] + 51) % 100 - 50
        self.bgene[::11] += 1
        self.bond[::13] += 1
        self.field += 1
        self._sync()

    def get_parts(self):
        return self.parts.copy()

    def get_field(self):
        return self.field.copy()

    def family(self):
        return np.arange(self.p.capacity, dtype=np.uint32)

    def light_mult(self):
        return np.ones(100, dtype=np.uint32)

    def slot_words(self):
        return np.zeros(self.p.capacity, dtype=np.uint32)

    def bgenes(self):
        return self.bgene.copy()

    def line(self):
        return np.arange(self.p.capacity, dtype=np.uint32)

    def bonds(self):
        return self.bond.copy()


def same_point(a, b):
    if a.t != b.t or a.plain != b.plain or set(a.arrays) != set(b.arrays):
        return False
    for name in a.arrays:
        axis_a, pieces_a = a.arrays[name]
        axis_b, pieces_b = b.arrays[name]
        if axis_a != axis_b or len(pieces_a) != len(pieces_b):
            return False
        for x, y in zip(pieces_a, pieces_b):
            if x.shape != y.shape or x.dtype != y.dtype or not np.array_equal(x, y):
                return False
    return True


def part1():
    wgpu = types.SimpleNamespace(BufferUsage=types.SimpleNamespace(
        STORAGE=1, COPY_SRC=2, COPY_DST=4))
    sys.modules.setdefault("wgpu", wgpu)

    # 1. The point made in pieces equals Snap's at the same moment, world run on.
    for steps in (1, 17, 60):
        w = World()
        snaps = rewind.Snaps()
        snaps.take_smooth(w)
        want = rewind.Snap(w, None)
        for _ in range(steps):
            w.step()
        snaps.finish_pending()
        check("the point in pieces equals Snap's, world run on %d steps" % steps,
              same_point(snaps.items[-1], want))
    # Several points in a row, sharing of equal pieces checked.
    w = World()
    snaps = rewind.Snaps()
    wants = []
    for i in range(5):
        snaps.take_smooth(w)
        wants.append(rewind.Snap(w, wants[-1] if wants else None))
        for _ in range(10):
            w.step()
        snaps.work(0.001)
    snaps.finish_pending()
    shared = all(snaps.items[i].arrays["parts"][1][0] is snaps.items[i - 1].arrays["parts"][1][0]
                 and snaps.items[i].arrays["parts"][1][1] is not snaps.items[i - 1].arrays["parts"][1][1]
                 for i in range(1, 5))
    check("several points in a row equal Snap's, equal pieces shared",
          all(same_point(a, b) for a, b in zip(snaps.items, wants)) and shared)

    # 2. Every case of A4, at every stage.
    def staged(stage):
        w = World()
        snaps = rewind.Snaps()
        snaps.take_smooth(w)
        want = rewind.Snap(w, None)
        snap = snaps.items[-1]
        if stage == "half":
            while len(snap.pending) > 4:
                snap.work(0.0)
        elif stage == "one":
            while len(snap.pending) > 1:
                snap.work(0.0)
        w.step()
        return w, snaps, snap, want

    for stage in ("just started", "half", "one"):
        w, snaps, snap, want = staged(stage)
        snaps.finish_pending()                    # rewind / save finish it first
        check("finished first (%s): the point is whole and right" % stage,
              snap.done and same_point(snap, want))
        w, snaps, snap, want = staged(stage)
        snaps.clear()                             # new world / load / history off
        check("dropped (%s): no point left, buffers freed" % stage,
              len(snaps.items) == 0 and all(b.destroyed for b in w.device.made))
        w, snaps, snap, want = staged(stage)
        snaps.take_smooth(w)                      # the next point finishes it first
        check("the next point (%s) finishes it first, nothing doubled" % stage,
              snap.done and same_point(snap, want) and len(snaps.items) == 2)

    # 3. No room, and a failure half way: the old way, no point missing or doubled.
    w = World()
    snaps = rewind.Snaps()
    snaps.take_smooth(w, room=False)
    check("no room on the card: the old way takes the point",
          len(snaps.items) == 1 and snaps.items[-1].done)
    w = World()
    w.device.fail_create = True
    snaps = rewind.Snaps()
    snaps.take_smooth(w)
    check("making the buffers fails: the old way takes the point",
          len(snaps.items) == 1 and snaps.items[-1].done)
    w = World()
    snaps = rewind.Snaps()
    snaps.take_smooth(w)
    want = rewind.Snap(w, None)
    w.device.queue.fail_reads = 1
    ok = snaps.work(1.0)
    snaps.finish_pending()
    check("a failure half way: retried, one whole point, none missing or doubled",
          not ok and len(snaps.items) == 1 and same_point(snaps.items[-1], want))

    # 3b. The old way, or a failing one, while a point is still half put away.
    for how in ("no room", "no buffers"):
        w, snaps, snap, want = staged("half")
        want2 = rewind.Snap(w, None)
        if how == "no buffers":
            w.device.fail_create = True
            for b in list(snaps.copy_bufs.values()):
                b.size = 0                        # as if they were too small: new ones are wanted and fail
        snaps.take_smooth(w, room=how != "no room")
        check("%s while a point is half done: both points whole, buffers freed" % how,
              len(snaps.items) == 2 and same_point(snap, want) and same_point(snaps.items[1], want2)
              and not snaps.copy_bufs)
    # 3c. A piece that can never be read: no hang, the point goes, the log of old brains stays whole.
    w = World()
    snaps = rewind.Snaps()
    snaps.take_smooth(w)
    snaps.finish_pending()
    first = snaps.items[0]
    first.undo.want([1, 2])
    first.undo.append((1, np.array([1, 2]), np.ones((2, 5), np.int32)))
    snaps.take_smooth(w)
    w.undo.want([3])
    w.undo.append((2, np.array([3]), np.ones((1, 5), np.int32)))
    w.device.queue.fail_reads = 10 ** 9
    try:
        snaps.finish_pending()
        raised = False
    except Exception:
        raised = True
    check("a lasting failure: said once, the point is dropped, nothing hangs",
          raised and snaps.items == [first] and snaps.work() is True)
    check("the log of old brains goes on in the point before",
          first.undo is w.undo and [e[0] for e in first.undo] == [1, 2]
          and list(np.flatnonzero(first.undo.seen)) == [1, 2, 3])
    w.device.queue.fail_reads = 0
    snaps.take_smooth(w)
    snaps.finish_pending()
    check("the next point after it is fine", len(snaps.items) == 2 and same_point(snaps.items[1], rewind.Snap(w, None)))
    # 3d. The 1 GB limit counts the pieces that came later.
    w = World()
    snaps = rewind.Snaps()
    for i in range(3):
        snaps.take_smooth(w)
        snaps.finish_pending()
        w.step()
    snaps.budget = snaps.nbytes() + 1000
    w.parts += 1
    w.mem[:] = 1
    w._sync()
    snaps.take_smooth(w)
    snaps.finish_pending()
    check("finishing a point drops the oldest when it goes over the limit", snaps.nbytes() <= snaps.budget and len(snaps.items) < 4)

    # 4. 200 points: the same buffers, the ring keeps to its limits.
    w = World()
    snaps = rewind.Snaps()
    for i in range(200):
        snaps.take_smooth(w)
        snaps.finish_pending()
        w.step()
    check("200 points: the buffers are the same ones",
          len(w.device.made) == 4 and len(snaps.copy_bufs) == 4)
    check("200 points: the ring keeps to 20 points and 1 GB",
          len(snaps.items) <= 20 and snaps.nbytes() <= rewind.BUDGET,
          "%d points, %.1f MB" % (len(snaps.items), snaps.nbytes() / 1e6))


def part2():
    import recipe
    import savegame

    def world():
        return savegame.make("gpu", recipe.lowlands_params(32, seed=3))

    w = world()
    for _ in range(150):
        w.step()
    smooth, old = rewind.Snaps(), rewind.Snaps()
    rounds = {"smooth": [], "old": []}
    for i in range(10):
        for _ in range(20):
            w.step()
        t0 = time.perf_counter()
        old.take(w)
        rounds["old"].append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        smooth.take_smooth(w)
        rounds["smooth"].append(time.perf_counter() - t0)
        while not smooth.items[-1].done:
            t0 = time.perf_counter()
            smooth.work(0.004)
            rounds["smooth"].append(time.perf_counter() - t0)
            w.step()                              # the world goes on while the point is put away
        check("points made both ways at step %d are equal" % w.t,
              same_point(smooth.items[-1], old.items[-1]))
    for name, times in rounds.items():
        times = sorted(times)
        print("%s: longest round %.1f ms, median %.1f ms"
              % (name, times[-1] * 1000, times[len(times) // 2] * 1000))
    want = old.items[-1]
    while w.t < want.t + 60:
        w.step()
    later = rewind.Snap(w, None)
    back = smooth.rewind(w)
    check("rewinding lands exactly on that step, every table", back == want.t and same_point(rewind.Snap(w, None), want))
    while w.t < later.t:
        w.step()
    check("run on from there, everything comes out the same again (old brains too)", same_point(rewind.Snap(w, None), later))
    a, b = world(), world()
    sa = rewind.Snaps()
    for i in range(300):
        a.step()
        b.step()
        if i % 100 == 99:
            sa.take_smooth(a)
            sa.finish_pending()
    check("the world ends identical with and without points",
          np.array_equal(a.get_parts(), b.get_parts())
          and np.array_equal(a.get_field(), b.get_field()))


def main():
    if "--gpu" in sys.argv:
        import wgpu  # noqa: F401  the real one first: part 1 only puts its stand-in where there is none
    part1()
    if "--gpu" in sys.argv:
        part2()
    print("SMOOTH REWIND FAILED", len(BAD)) if BAD else print("SMOOTH REWIND OK")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
