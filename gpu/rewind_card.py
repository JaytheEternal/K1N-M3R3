# rewind_card.py -- the rewind history lives on the graphics card (JOB-009).
#
# Old brains are copied on the card at each birth (CardLog.record, one compute pass,
# nothing read back), and a point's tables are copied on the card with one submit
# (CardSnap). Nothing comes to the processor unless someone rewinds or asks
# Snap.get(name). Processor worlds and Snaps.take are untouched; a mixed history is
# not kept: switching between card points and smooth points starts a new history.
import copy
import os

import numpy as np

import rewind

CHUNK_BYTES = 64_000_000       # about 64 MB of whole brain rows a chunk
PARAMS = 8                     # u32 words: births, first, per, BW, chunk_start, 0, 0, 0
BLOCK = 1 << 28   # the driver hands out card memory in blocks of this size: a chunk may cost a whole new one


def _usage():
    import wgpu
    return (wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
            | wgpu.BufferUsage.COPY_DST)


class CardLog:
    """The old brains of one interval, in chunks on the card. Entries are
    (step, chunk, start, count) in the order they were recorded; repeats are kept,
    and going back newest first leaves the oldest kept row of a slot in place."""

    def __init__(self, world, free_list, on_no_room=None, pipes=None, may_grow=None):
        self.world = world
        self.device = world.device
        self.free_list = free_list          # [(rows_buf, slots_buf, capacity_rows)]
        self.on_no_room = on_no_room        # called when a chunk cannot be made
        self.may_grow = may_grow            # asked with a size before a chunk is made: may the history hold that too?
        self.chunks = []                    # [rows_buf, slots_buf, capacity, used]
        self.entries = []
        self.dead = False
        bw = world.brains.L["BW"]
        self.bw = bw
        self.rows_per_chunk = max(1, CHUNK_BYTES // (bw * 4))
        self._pipes = {} if pipes is None else pipes   # shared by all logs of a history: compiled once

    @property
    def nbytes(self):
        return sum(c[2] * (self.bw * 4 + 4) for c in self.chunks)

    def _pipeline(self, entry):
        if not self._pipes:
            import wgpu
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "rewind_card.wgsl")
            with open(path, encoding="utf-8") as f:
                module = self.device.create_shader_module(code=f.read())
            entries = [dict(binding=0, visibility=wgpu.ShaderStage.COMPUTE,
                            buffer=dict(type=wgpu.BufferBindingType.uniform))]
            entries += [dict(binding=i, visibility=wgpu.ShaderStage.COMPUTE,
                             buffer=dict(type=wgpu.BufferBindingType.storage))
                        for i in range(1, 8)]
            bgl = self.device.create_bind_group_layout(entries=entries)
            layout = self.device.create_pipeline_layout(bind_group_layouts=[bgl])
            for name in ("record_rows", "restore_rows"):
                self._pipes[name] = self.device.create_compute_pipeline(
                    layout=layout, compute=dict(module=module, entry_point=name))
            self._pipes["layout"] = bgl
        return self._pipes[entry]

    def _chunk(self, need):
        """A chunk with room for need more rows, from the free list or made new.
        None when it cannot be made."""
        if self.chunks and self.chunks[-1][3] + need <= self.chunks[-1][2]:
            return self.chunks[-1]
        cap = max(self.rows_per_chunk, need)
        for i, (rows, slots, have) in enumerate(self.free_list):
            if have >= cap:
                self.free_list.pop(i)
                chunk = [rows, slots, have, 0]
                self.chunks.append(chunk)
                return chunk
        if self.may_grow is not None and not self.may_grow(cap * (self.bw * 4 + 4)):
            return None
        rows = None
        try:
            rows = self.device.create_buffer(size=cap * self.bw * 4, usage=_usage())
            slots = self.device.create_buffer(size=cap * 4, usage=_usage())
        except Exception:
            if rows is not None:
                rows.destroy()
            return None
        chunk = [rows, slots, cap, 0]
        self.chunks.append(chunk)
        return chunk

    def _pass(self, entry, brains, rows_buf, slots_buf, count, first, start):
        """One compute pass, submitted on its own: so the
        parameters of one never meet those of the next."""
        import wgpu
        params = np.array([count, first, brains.per, self.bw, start, 0, 0, 0],
                          dtype=np.uint32)
        pipe = self._pipeline(entry)
        pbuf = self._pipes.get("params")   # one for all: every pass writes it and is submitted before the next writes
        if pbuf is None:
            pbuf = self._pipes["params"] = self.device.create_buffer(
                size=PARAMS * 4, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        self.device.queue.write_buffer(pbuf, 0, params)
        bufs = [pbuf] + list(brains.blocks) + [brains.LIST, rows_buf, slots_buf]
        bg = self.device.create_bind_group(layout=self._pipes["layout"], entries=[
            dict(binding=i, resource=dict(buffer=b, offset=0, size=b.size))
            for i, b in enumerate(bufs)])
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(pipe)
        cp.set_bind_group(0, bg)
        groups = (count + 63) // 64
        cp.dispatch_workgroups(min(groups, 65535), (groups + 65534) // 65535, 1)
        cp.end()
        self.device.queue.submit([enc.finish()])

    def record(self, brains, births, t):
        """Copy each child slot's brain row and slot number into the log, on the card.
        Runs before mutate_listed overwrites them; nothing is read back. A step must
        never fail because the history has no room: on_no_room drops old points, and
        if still no room the log dies quietly and the viewer takes a fresh point."""
        if self.dead or births <= 0:
            return
        done = 0
        while done < births:
            chunk = self._chunk(1)
            if chunk is None:
                if self.on_no_room is not None and self.on_no_room():
                    continue
                self.dead = True
                self.world.undo = None      # nothing hangs on to a log that has ended
                return
            take = min(births - done, chunk[2] - chunk[3])
            self._pass("record_rows", brains, chunk[0], chunk[1], take, done,
                       chunk[3])
            self.entries.append((t, len(self.chunks) - 1, chunk[3], take))
            chunk[3] += take
            done += take

    def restore(self, brains):
        """Write the old rows back, newest entry first, so the oldest kept row of a
        slot ends up in place. Each pass is submitted on its own, in that order."""
        for _t, ci, start, count in reversed(self.entries):
            chunk = self.chunks[ci]
            self._pass("restore_rows", brains, chunk[0], chunk[1], count, 0, start)

    def free(self):
        """Hand the chunks back to the free list."""
        for rows, slots, cap, _used in self.chunks:
            self.free_list.append((rows, slots, cap))
        self.chunks = []
        self.entries = []

    def destroy(self):
        for rows, slots, _cap, _used in self.chunks:
            for buf in (rows, slots):
                if hasattr(buf, "destroy"):
                    buf.destroy()
        self.chunks = []
        self.entries = []


def card_tables(world):
    """(name, source buffer, shape, dtype) of the point tables copied on the card.
    Read at once as today instead, being small or without one card buffer:
    light_mult, slot_words, cover, soil, store, terrain and line."""
    cap = world.p.capacity
    out = [("parts", world.parts_buf, (world.p.NROWS, cap), np.uint32),
           ("field", world.fld.fields[world.fld.cur],
            (world.p.F, world.fld.fields[world.fld.cur].size // (4 * world.p.F)),
            np.uint32)]
    if world.brains is not None and hasattr(world.brains, "HSb"):
        out.append(("memories", world.brains.HSb,
                    (cap, world.brains.HSb.size // (4 * cap)), np.int32))
    out.append(("family", world.fam_buf, (cap,), np.uint32))
    if world.chem_on:
        out.append(("genome", world.gene_buf,
                    (cap, world.gene_buf.size // (4 * cap)), np.uint32))
    if world.bgene_seed is not None:
        out.append(("bgenes", world.bgene_buf,
                    (cap, world.bgene_buf.size // (4 * cap)), np.uint32))
    if world.bond_on:
        out.append(("bonds", world.bond_buf, (cap, 6), np.uint32))
    if getattr(world.p, "tree_rules", 0):
        out += [("tree_" + name, buf, shape, np.uint32) for name, buf, shape in world.forest.buffers()]
    return out


class CardSnap(rewind.Snap):
    """One point whose large tables live on the card. get(name) reads that table
    from the card only when asked, byte for byte as today's Snap of the same moment.
    Plain values, the record, and the small or awkward tables are kept as today."""

    def __init__(self, world, tables, buf):
        self.card, at = {}, 0              # name: (where it starts in the one buffer, shape, dtype)
        for name, _src, shape, dt in tables:
            self.card[name] = (at, shape, dt)
            at += int(np.prod(shape)) * 4
        super().__init__(world, None, defer=tuple(self.card))
        self.buf = buf
        self._device = world.device

    @property
    def nbytes_card(self):
        return self.buf.size if self.buf is not None else 0

    def has(self, name):
        return name in self.card or super().has(name)

    def get(self, name):
        if name not in self.card:
            return super().get(name)
        at, shape, dt = self.card[name]
        raw = self._device.queue.read_buffer(self.buf, at, int(np.prod(shape)) * 4)
        a = np.frombuffer(raw, dt).reshape(shape)
        if name == "memories":
            if np.any((a < -127) | (a > 127)):
                raise ValueError("a memory value does not fit one byte")
            return a.astype(np.int8)
        return a.copy()

    def destroy(self):
        if self.buf is not None:
            self.buf.destroy()
        self.buf = None
        self.card = {}


class CardHistory(rewind.Snaps):
    """The viewer's rewind history (a Snaps): on the card when there is room for it there, else today's way, in
    `take` and `take_smooth` alike. The points are all of one kind: changing the way starts a new history."""

    def __init__(self, keep=20):
        super().__init__(keep)
        self.free_list = []        # chunks of dropped logs, used again
        self.pipes = {}
        self.room = None           # what the history may hold, as measured at the last point
        self.need_fresh = False    # the card ran out of room between two points: a new point is due now

    # ---- which way
    @property
    def on_card(self):
        return bool(self.items) and isinstance(self.items[0], CardSnap)

    def card_bytes(self):
        """What the history holds on the card."""
        free = sum(r.size + s.size for r, s, _cap in self.free_list)   # counted also when no point is left
        return free + (self._used() if self.on_card else sum(b.size for b in self.copy_bufs.values()))

    def _used(self):
        return sum(s.nbytes_card + s.undo.nbytes for s in self.items)

    def nbytes(self):
        return self._used() if self.on_card else super().nbytes()

    def point_bytes(self, world):
        return sum(int(np.prod(shape)) * 4 for _n, _b, shape, _d in card_tables(world))

    def limit(self, world):
        """How much the history may hold on the card, or None when this world's cannot live there."""
        if not hasattr(world, "family") or world.brains is None or not world.p.brain_v2:
            return None
        import memory_need
        free, _name = memory_need.card_room(getattr(world, "device_name", None))
        if free is None:
            return None
        limit = free + self.card_bytes() - memory_need.SPARE - BLOCK
        return limit if limit >= 2 * self.point_bytes(world) + 256_000_000 else None

    # ---- points
    def take(self, world):
        if self.on and not self._card_way(world):
            super().take(world)

    def take_smooth(self, world, room=True):
        if self.on and not self._card_way(world):
            super().take_smooth(world, room)

    def _card_way(self, world):
        limit = self.limit(world)
        if limit is not None:
            try:
                self.take_card(world, limit)
                return True
            except Exception:              # the card said no after all: the old way, with a new history
                world.undo = None
                self.clear()
        if self.on_card:
            world.undo = None
            self.clear()
        self.need_fresh = False
        return False

    def take_card(self, world, limit):
        """Copy every card table of the point into one buffer with one submit and start its log. Old points go first,
        so that this point and the first chunk of its log fit; the log drops more of them as it grows. (One buffer: the
        driver hands out memory in blocks of 256 MB, and a table each wasted half of them.)"""
        self.room = limit
        if self.items and not self.on_card:
            self.clear()
        tables = card_tables(world)
        coming = self.point_bytes(world) + CHUNK_BYTES
        while self.items and (len(self.items) >= self.keep or self._used() + coming > limit):
            self._drop_oldest()
        while self.free_list and self.card_bytes() + self.point_bytes(world) > limit:
            for buf in self.free_list.pop()[:2]:
                buf.destroy()
        buf = world.device.create_buffer(size=self.point_bytes(world), usage=_usage())
        try:
            enc, at = world.device.create_command_encoder(), 0
            for _name, src, shape, _dt in tables:
                size = int(np.prod(shape)) * 4
                enc.copy_buffer_to_buffer(src, 0, buf, at, size)
                at += size
            world.device.queue.submit([enc.finish()])
            snap = CardSnap(world, tables, buf)
        except Exception:
            buf.destroy()
            raise
        self._new_log(world, snap)
        self.items.append(snap)
        self.need_fresh = False
        return snap

    def _new_log(self, world, snap):
        snap.undo = world.undo = CardLog(world, self.free_list, self._no_room, self.pipes, self._may_grow)

    def _drop_oldest(self):
        snap = self.items.pop(0)
        snap.undo.free()
        snap.destroy()

    def _may_grow(self, size):
        return self.room is None or self.card_bytes() + size <= self.room

    def _no_room(self):
        """A chunk could not be made between two points: drop the oldest point; if only the newest is left, drop
        the whole history and ask for a fresh point."""
        if len(self.items) > 1:
            self._drop_oldest()
            return True
        self.clear()
        self.need_fresh = True
        return False

    # ---- going back
    def rewind(self, world):
        if not self.on_card:
            return super().rewind(world)
        k = max((i for i, s in enumerate(self.items) if s.t < world.t), default=None)
        if k is None:
            return None
        for snap in reversed(self.items[k:]):
            snap.undo.restore(world.brains)
        snap = self.items[k]
        snap.put_back(world)
        for later in self.items[k + 1:]:
            later.undo.free()
            later.destroy()
        del self.items[k + 1:]
        snap.undo.free()
        self._new_log(world, snap)         # its log starts empty again
        return snap.t

    def clear(self):
        for snap in self.items:
            if isinstance(snap, CardSnap):
                snap.undo.destroy()
                snap.destroy()
        for rows, slots, _cap in self.free_list:
            rows.destroy()
            slots.destroy()
        self.free_list.clear()             # the same list: a log may still hold it
        super().clear()
