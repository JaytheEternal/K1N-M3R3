# test_rewind_card.py -- the rewind history on the card: bookkeeping with stand-ins,
# no card needed. The shaders themselves run in test_rewind_exact.py, on the card.
# Run: python -B test_rewind_card.py -> REWIND CARD OK
import sys
import types

import numpy as np

import rewind
import rewind_card

BAD = []
BW = 8
PER = 10
CAP = 35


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

    def words(self):
        return np.frombuffer(bytes(self.data), np.uint32).copy()

    def set_words(self, a):
        self.data[:] = np.ascontiguousarray(a, np.uint32).tobytes()


class Queue:
    def __init__(self, device):
        self.device = device

    def write_buffer(self, buf, offset, data):
        raw = np.ascontiguousarray(data).tobytes()
        buf.data[offset:offset + len(raw)] = raw

    def read_buffer(self, buf, offset=0, size=None):
        size = buf.size - offset if size is None else size
        return bytes(buf.data[offset:offset + size])

    def submit(self, batches):
        for batch in batches:
            for cmd in batch:
                if cmd[0] == "copy":
                    _k, src, so, dst, do, size = cmd
                    dst.data[do:do + size] = src.data[so:so + size]
                else:
                    _k, entry, bufs, groups = cmd
                    self.device.run_pass(entry, bufs)


class Enc:
    def __init__(self):
        self.cmds = []

    def copy_buffer_to_buffer(self, src, so, dst, do, size):
        self.cmds.append(("copy", src, so, dst, do, size))

    def begin_compute_pass(self):
        return Pass(self)

    def finish(self):
        return self.cmds


class Pass:
    def __init__(self, enc):
        self.enc = enc

    def set_pipeline(self, pipe):
        self.pipe = pipe

    def set_bind_group(self, _i, bg):
        self.bg = bg

    def dispatch_workgroups(self, x, y, z):
        self.enc.cmds.append(("pass", self.pipe, self.bg, (x, y, z)))

    def end(self):
        pass


class Device:
    """A stand-in card: buffers are bytes, passes run the shader's logic in numpy."""

    def __init__(self):
        self.queue = Queue(self)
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

    def create_shader_module(self, code):
        assert "record_rows" in code and "restore_rows" in code
        return object()

    def create_bind_group_layout(self, entries):
        return entries

    def create_pipeline_layout(self, bind_group_layouts):
        return bind_group_layouts

    def create_compute_pipeline(self, layout, compute):
        return compute["entry_point"]

    def create_bind_group(self, layout, entries):
        return [e["resource"]["buffer"] for e in entries]

    def run_pass(self, entry, bufs):
        params = bufs[0].words()
        count, first, per, bw, start = [int(x) for x in params[:5]]
        blocks, lst, rows, slots = bufs[1:5], bufs[5], bufs[6], bufs[7]
        row_words = rows.words().reshape(-1, bw)
        slot_words = slots.words()
        list_words = lst.words()
        for k in range(count):
            if entry == "record_rows":
                slot = int(list_words[(first + k) * 2])
                slot_words[start + k] = slot
                c, o = slot // per, slot % per
                row_words[start + k] = blocks[c].words().reshape(-1, bw)[o]
            else:
                slot = int(slot_words[start + k])
                c, o = slot // per, slot % per
                block = blocks[c].words().reshape(-1, bw)
                block[o] = row_words[start + k]
                blocks[c].set_words(block)
        rows.set_words(row_words)
        slots.set_words(slot_words)


class World:
    def __init__(self):
        self.p = types.SimpleNamespace(NROWS=11, capacity=CAP, N=32, F=4, brain_v2=1)
        self.t = 0
        self.device = Device()
        self.record = None
        rng = np.random.default_rng(5)
        self.parts = rng.integers(0, 999, (11, CAP), dtype=np.uint32)
        self.field = rng.integers(0, 999, (4, 50), dtype=np.uint32)
        self.mem = rng.integers(-40, 40, (CAP, 32), dtype=np.int32)
        self.bgene = rng.integers(0, 999, (CAP, 10), dtype=np.uint32)
        self.bond = rng.integers(0, 999, (CAP, 6), dtype=np.uint32)
        self.parts_buf = self._buf(self.parts)
        self.bgene_buf = self._buf(self.bgene)
        self.bond_buf = self._buf(self.bond)
        self.fam_buf = self._buf(np.arange(CAP, dtype=np.uint32))
        self.gene_buf = self._buf(np.zeros((CAP, 4), np.uint32))
        fld = self._buf(self.field)
        self.fld = types.SimpleNamespace(fields=[fld, self._buf(self.field)], cur=0)
        blocks = []
        brains_words = rng.integers(0, 999, (CAP, BW), dtype=np.uint32)
        for b in range(4):
            part = brains_words[b * PER:(b + 1) * PER]
            if len(part) < PER:
                part = np.vstack([part, np.zeros((PER - len(part), BW), np.uint32)])
            blocks.append(self._buf(part))
        self.brains = types.SimpleNamespace(
            HSb=self._buf(self.mem), blocks=blocks, per=PER,
            L={"BW": BW}, LIST=self._buf(np.zeros(CAP * 2, np.uint32)),
            get_memories=lambda: self.mem.astype(np.int8))
        self.forest = None
        self.terrain = None
        self.chem_on = True
        self.bgene_seed = 7
        self.bond_on = True
        self.undo = None
        for name in ("carry16", "pool1", "pool3", "bgene_ms16", "bgene_test16",
                     "bond_shut", "glog", "follow", "overflow_at"):
            setattr(self, name, 0)
        self._sync()

    def _buf(self, a):
        buf = Buf(np.ascontiguousarray(a).nbytes)
        buf.set_words(np.ascontiguousarray(a, np.uint32).ravel())
        return buf

    def _sync(self):
        for buf, a in ((self.parts_buf, self.parts), (self.bgene_buf, self.bgene),
                       (self.bond_buf, self.bond), (self.brains.HSb, self.mem),
                       (self.fld.fields[0], self.field)):
            buf.data[:] = np.ascontiguousarray(a).tobytes()

    def brain_words(self):
        return np.vstack([b.words().reshape(-1, BW) for b in self.brains.blocks])[:CAP]

    def set_births(self, slots):
        lst = np.zeros(CAP * 2, np.uint32)
        lst[0:2 * len(slots):2] = slots
        self.brains.LIST.set_words(lst)

    def get_parts(self):
        return self.parts.copy()

    def get_field(self):
        return self.field.copy()

    def family(self):
        return np.arange(CAP, dtype=np.uint32)

    def light_mult(self):
        return np.ones(50, dtype=np.uint32)

    def slot_words(self):
        return np.zeros(CAP, dtype=np.uint32)

    def genome(self):
        return np.zeros((CAP, 4), np.uint32)

    def bgenes(self):
        return self.bgene.copy()

    def line(self):
        return np.arange(CAP, dtype=np.uint32)

    def bonds(self):
        return self.bond.copy()


def main():
    wgpu = types.SimpleNamespace(
        BufferUsage=types.SimpleNamespace(STORAGE=1, COPY_SRC=2, COPY_DST=4,
                                          UNIFORM=8),
        ShaderStage=types.SimpleNamespace(COMPUTE=1),
        BufferBindingType=types.SimpleNamespace(uniform="uniform",
                                               storage="storage"))
    sys.modules.setdefault("wgpu", wgpu)
    rewind_card.CHUNK_BYTES = BW * 4 * 6       # six rows a chunk: many chunks

    # Old brains: several blocks, more than one chunk, repeated slots, 0 births.
    w = World()
    hist = rewind_card.CardHistory()
    hist.take_card(w, limit=10 ** 12)
    before = w.brain_words().copy()
    log = w.undo
    log.record(w.brains, 0, 1)
    check("0 births records nothing", log.entries == [])
    for t, slots in enumerate(([3, 25, 3], list(range(20)), [25, 3]), start=1):
        w.set_births(slots)
        log.record(w.brains, len(slots), t)
        words = w.brain_words()
        words[slots] += 1000                   # mutate_listed overwrites them
        for b in range(4):
            part = words[b * PER:(b + 1) * PER]
            if len(part) < PER:
                part = np.vstack([part, np.zeros((PER - len(part), BW), np.uint32)])
            w.brains.blocks[b].set_words(part)
    check("births spanning chunks are all recorded",
          sum(e[3] for e in log.entries) == 25 and len(log.chunks) > 1)
    log.restore(w.brains)
    check("going back leaves the oldest kept row of each slot",
          np.array_equal(w.brain_words(), before))

    # The point: get(name) byte for byte as Snap of the same moment.
    w = World()
    hist = rewind_card.CardHistory()
    snap = hist.take_card(w, limit=10 ** 12)
    want = rewind.Snap(w, None)
    w.parts += 5
    w.mem += 1
    w._sync()
    ok = all(np.array_equal(snap.get(name), want.get(name))
             for name in ("parts", "field", "memories", "family", "genome",
                          "bgenes", "bonds"))
    check("Snap.get from the card equals today's Snap, world run on", ok)

    # Room: oldest goes first, keep = 20.
    w = World()
    hist = rewind_card.CardHistory(keep=20)
    for i in range(25):
        w.t = i * 100
        hist.take_card(w, limit=10 ** 12)
    check("keep = 20 points", len(hist.items) == 20 and hist.items[0].t == 500)
    w = World()
    hist = rewind_card.CardHistory()
    hist.take_card(w, limit=10 ** 12)
    one = hist.nbytes()
    for i in range(1, 6):
        w.t = i * 100
        hist.take_card(w, limit=one * 2 + rewind_card.CHUNK_BYTES)
    check("over the room limit the oldest point goes first",
          hist.nbytes() <= one * 2 and [s.t for s in hist.items] == [400, 500], hist.nbytes())
    check("a point asks has() for a table on the card", all(hist.items[0].has(n) for n in ("bgenes", "bonds", "genome", "slot_words")))

    # The log grows past the room between two points: the oldest point goes, the newest stays, the room holds.
    w = World()
    hist = rewind_card.CardHistory()
    hist.take_card(w, limit=10 ** 12)
    w.t = 100
    room = hist.point_bytes(w) * 2 + 3 * (rewind_card.CHUNK_BYTES + 6 * 4)
    hist.take_card(w, limit=room)
    most = 0
    for t in range(4):
        w.set_births(list(range(6)))
        w.undo.record(w.brains, 6, 100 + t)
        most = max(most, hist.card_bytes())
    check("a growing log drops the oldest point and stays in the room",
          [s.t for s in hist.items] == [100] and most <= room and not hist.need_fresh and len(w.undo.entries) == 4, (most, room))

    # Failure to make a chunk mid-interval.
    w = World()
    hist = rewind_card.CardHistory()
    hist.take_card(w, limit=10 ** 12)
    w.t = 100
    hist.take_card(w, limit=10 ** 12)
    w.device.fail_create = True
    w.set_births(list(range(30)))
    w.undo.record(w.brains, 30, 101)           # drops oldest, then whole history
    check("no room mid-interval: history dropped, fresh point asked for, step safe",
          hist.need_fresh and len(hist.items) == 0)
    w.device.fail_create = False
    hist.take_card(w, limit=10 ** 12)
    check("a fresh point after that works", len(hist.items) == 1
          and not hist.need_fresh)

    # Mixed history: switching starts a new one (viewer clears the other side);
    # here, card points rewind among themselves and buffers are destroyed on clear.
    w = World()
    hist = rewind_card.CardHistory()
    hist.take_card(w, limit=10 ** 12)
    w.t = 100
    hist.take_card(w, limit=10 ** 12)
    made = list(w.device.made)
    hist.clear()
    check("clear destroys the card buffers", all(b.destroyed for b in made)
          and len(hist.items) == 0)

    # A card that suddenly has little room: the chunks of the dropped point go too.
    w = World()
    hist = rewind_card.CardHistory()
    hist.take_card(w, limit=10 ** 12)
    for t in range(30):
        w.set_births(list(range(30)))
        w.undo.record(w.brains, 30, t)
    w.t = 100
    hist.take_card(w, limit=hist.point_bytes(w) * 2)
    check("less room: the free chunks go", hist.card_bytes() <= hist.point_bytes(w) * 2, hist.card_bytes())
    w.device.fail_create = True
    hist.limit = lambda world: 10 ** 12
    old, rewind.Snaps.take = rewind.Snaps.take, lambda self, world: None
    hist.take(w)
    rewind.Snaps.take = old
    check("the card says no to a point: no dead log stays with the world", w.undo is None and not hist.items)

    print("REWIND CARD FAILED", len(BAD)) if BAD else print("REWIND CARD OK")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
