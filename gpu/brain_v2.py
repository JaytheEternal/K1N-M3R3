# brain_v2.py -- Kinmere creature brains, brain v2 (spec BV2 V11). One whole-number (i8) recurrent brain per slot,
# with a per-creature active width h in {4, 8, ..., HMAX} kept in the row own OFF_H word, and 16 outputs.
# GpuBrainsV2 (brain_v2.wgsl) must give EXACTLY the numbers of the CPU answer key: class SizedBrains in
# Kinmere/bv2size/bv2_size_ref.py (which builds on V2Brains in Kinmere/proofwork/bv2/brain_v2_ref.py).
#   python -B brain_v2.py --selftest      (prints BRAIN V2 SELFTEST OK)

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # this folder, whatever the loader did
import brain                                     # this folder: hash3, fair_scale, pack_rows, unpack_rows
from brain import hash3, fair_scale, pack_rows, unpack_rows, ROWS_CHUNK

HERE = os.path.dirname(os.path.abspath(__file__))                 # .../Kinmere/proofwork/bv2gpu
KINMERE = next((d for d in (os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE)))
                if os.path.isdir(os.path.join(d, 'bv2size'))), os.path.dirname(HERE))   # gpu/ or proofwork/x/

I = 64                 # sense slots
HMAX = 32              # V11: the widest brain; sizes go HMIN..HMAX in steps of HSTEP
HMIN = 4
HSTEP = 4
O = 16                 # outputs
R = 8                  # reflex columns
SHIFT = 9
M = 0xFFFFFFFF
REFLEX_ROWS = (1, 2) + tuple(range(4, 20))       # the sense rows whose reflex weights are not 0
SALTS = dict(found=0xF0D50000, mut=0x6D750000)
BLOCKS = ('win', 'whh', 'wout', 'wr', 'bh', 'bo')
TESTED = 2816              # spec BV2 v2 V4: birth_count is pinned to the tested I32 H32 rule
BSALTS = dict(pick=0x42500000, step=0x42530000, jpick=0x424A0000, jstep=0x424B0000)
SIZE_SALTS = dict(grow=0x535A4700, shrink=0x535A5300, new=0x535A4E00)
REF_IN = REFLEX_ROWS       # every reflex row is < I, so the pool holds all 18 of them


def salt(kind, block):
    """SALTS[kind] + the index of the block (as brain_v2_ref.salt)."""
    return (SALTS[kind] + BLOCKS.index(block)) & M


def birth_count(rate16):
    """spec BV2 v2 V4: FIXED draws per birth, pinned to the tested rule: 655 -> 28."""
    return (int(rate16) * TESTED + 32768) >> 16


def pool_size(h, n_ref=18):
    """spec V4 POOL: W_in (I*h) + W_hh (h*h) + W_out (h*O) + the W_r rows: h 4 -> 480, h 32 -> 3728 at n_ref 18."""
    return I * h + h * h + h * O + n_ref * R   # spec SPACING C3: the pool ends with n_ref * R, 18 rows or 21


def layout_v2():
    """One row of BW u32 words per slot: 4 signed bytes per word, byte p = bits 8p..8p+7."""
    L = dict(OFF_WIN=0)
    L["OFF_WHH"] = (I // 4) * HMAX
    L["OFF_WOUT"] = L["OFF_WHH"] + (HMAX // 4) * HMAX
    L["OFF_WR"] = L["OFF_WOUT"] + (HMAX // 4) * O
    L["OFF_BH"] = L["OFF_WR"] + (I // 4) * R
    L["OFF_BO"] = L["OFF_BH"] + HMAX
    L["OFF_H"] = L["OFF_BO"] + O
    L["BW"] = L["OFF_H"] + 1
    return L


def _blocks():
    """(name, row offset in words, words per row group, columns of the array) of the four weight blocks."""
    L = layout_v2()
    return (("win", L["OFF_WIN"], I // 4, HMAX), ("whh", L["OFF_WHH"], HMAX // 4, HMAX),
            ("wout", L["OFF_WOUT"], HMAX // 4, O), ("wr", L["OFF_WR"], I // 4, R))


def pack(blocks):
    """The v2 arrays -> (n, BW) uint32 rows in slot order (win, whh, wout, wr, bh, bo, h)."""
    L = layout_v2()
    n = int(np.asarray(blocks["h"]).shape[0])
    W = np.zeros((n, L["BW"]), np.uint32)
    A = W.view(np.int8).reshape(n, L["BW"] * 4)
    B = W.view(np.int32).reshape(n, L["BW"])
    for name, off, groups, width in _blocks():
        src = np.ascontiguousarray(np.asarray(blocks[name], np.int8))
        src = src.reshape(n, groups, 4, width).transpose(0, 1, 3, 2)
        start, size = off * 4, groups * width * 4
        A[:, start:start + size] = np.ascontiguousarray(src).reshape(n, -1)
    B[:, L["OFF_BH"]:L["OFF_BH"] + HMAX] = np.asarray(blocks["bh"], np.int32)
    B[:, L["OFF_BO"]:L["OFF_BO"] + O] = np.asarray(blocks["bo"], np.int32)
    B[:, L["OFF_H"]] = np.asarray(blocks["h"], np.int32)
    return W


def unpack(W):
    """The inverse of pack: (n, BW) uint32 rows -> the v2 arrays of pack(), exactly."""
    L = layout_v2()
    W = np.ascontiguousarray(W, np.uint32)
    n = W.shape[0]
    A = W.view(np.int8).reshape(n, L["BW"] * 4)
    B = W.view(np.int32).reshape(n, L["BW"])
    d = dict()
    for name, off, groups, width in _blocks():
        shape = dict(win=(n, I, HMAX), whh=(n, HMAX, HMAX), wout=(n, HMAX, O), wr=(n, I, R))[name]
        part = np.ascontiguousarray(A[:, off * 4:off * 4 + groups * width * 4])
        part = part.reshape(n, groups, width, 4).transpose(0, 1, 3, 2)
        d[name] = np.ascontiguousarray(part).reshape(shape)
    d["bh"] = np.array(B[:, L["OFF_BH"]:L["OFF_BH"] + HMAX], np.int32)
    d["bo"] = np.array(B[:, L["OFF_BO"]:L["OFF_BO"] + O], np.int32)
    d["h"] = np.array(B[:, L["OFF_H"]], np.int32)
    return d


class GpuBrainsV2:
    """GPU brains, spec BV2 V11. The same names and meaning as GpuBrains in brain.py, plus get_sizes."""

    def __init__(self, capacity, seed, device=None, per=0, h0=16, rnd=1, leak=0, rmul=0, gain100=0, r0=64,
                 grow16=0):
        import wgpu
        self.wgpu = wgpu
        assert HMIN <= h0 <= HMAX and h0 % HSTEP == 0, "h0 must be 4..HMAX and divisible by 4"
        assert rnd in (0, 1), "rnd must be 0 (floor) or 1 (round to nearest)"
        assert 0 <= leak <= 7, "leak must be 0..7"
        assert rmul >= 0, "rmul must be >= 0"
        assert 1 <= r0 <= 127, "r0 must be 1..127"
        assert 0 <= grow16 <= 65536, "grow16 must be 0..65536"
        self.capacity, self.seed = int(capacity), int(seed) & M
        self.h0, self.rnd = int(h0), int(rnd)
        self.leak, self.rmul = int(leak), int(rmul)
        self.r0, self.grow16 = int(r0), int(grow16)
        self.gain100 = int(gain100)
        self.n_ref = 18   # spec SPACING C3: direct rows of the pool; the world sets 18 or 21 (touch) at any time
        self.fair = fair_scale(h0, gain100)
        self.L = layout_v2()
        BW = self.L["BW"]
        if device is None:
            adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
            need = ["max-buffer-size", "max-storage-buffer-binding-size", "max-storage-buffers-per-shader-stage"]
            limits = dict((k, adapter.limits[k]) for k in need)
            limits[need[2]] = max(9, limits[need[2]])   # 9 storage buffers (W0-W3, X, HS, OUT, LIST, HV)
            device = adapter.request_device_sync(required_limits=limits)
        self.device = device
        lim = min(device.limits["max-buffer-size"], device.limits["max-storage-buffer-binding-size"])
        self.per = per if per else max(1, lim // (BW * 4))
        nblocks = (self.capacity + self.per - 1) // self.per
        assert nblocks <= 4, "brain table needs more than 4 blocks: lower the capacity"
        st = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST
        self.blocks = []
        for b in range(4):
            n = min(self.per, self.capacity - b * self.per) if b < nblocks else 1
            self.blocks.append(device.create_buffer(size=max(4, n * BW * 4), usage=st))
        self.X = device.create_buffer(size=self.capacity * I * 4, usage=st)
        self.HSb = device.create_buffer(size=self.capacity * HMAX * 4, usage=st)
        self.OUT = device.create_buffer(size=self.capacity * O * 4, usage=st)
        self.LIST = device.create_buffer(size=self.capacity * 2 * 4, usage=st)
        self.HV = device.create_buffer(size=self.capacity * 4, usage=st)
        self.P = device.create_buffer(size=80, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brain_v2.wgsl")
        with open(path, "r") as f:
            code = f.read()
        module = device.create_shader_module(code=code)
        entries = []
        entries.append(dict(binding=0, visibility=wgpu.ShaderStage.COMPUTE,
                            buffer=dict(type=wgpu.BufferBindingType.uniform)))
        for b in range(1, 10):
            entries.append(dict(binding=b, visibility=wgpu.ShaderStage.COMPUTE,
                                buffer=dict(type=wgpu.BufferBindingType.storage)))
        bgl = device.create_bind_group_layout(entries=entries)
        pl = device.create_pipeline_layout(bind_group_layouts=[bgl])
        self.pipes = dict((name, device.create_compute_pipeline(layout=pl, compute=dict(module=module,
                                           entry_point=name))) for name in ("randomize", "think", "copy_rows",
                                                                             "birth"))
        bufs = [self.P] + self.blocks + [self.X, self.HSb, self.OUT, self.LIST, self.HV]
        self.bg = device.create_bind_group(layout=bgl, entries=[
            dict(binding=i, resource=dict(buffer=b, offset=0, size=b.size)) for i, b in enumerate(bufs)])

    def _params(self, count, key, mode, rate16=0, size=0, jump16=0, jump=0):
        """The 20 u32 of P: count, per, key, rate16, size, seed, mode, fair, rnd, leak, rmul, h0, r0, grow16, jump16,
        jump, n_ref, pad0, pad1, pad2 (grow16 is used for the shrink chance too, as the key does)."""
        return np.array([count, self.per, key & M, rate16 & M, size & M, self.seed, mode, self.fair, self.rnd,
                         self.leak, self.rmul, self.h0, self.r0, self.grow16, jump16 & M, jump & M,
                         self.n_ref, 0, 0, 0], np.uint32)

    def _run(self, name, pairs, key=0, mode=0, per_word=True):
        count = len(pairs) // 2
        if count == 0:
            return
        q = self.device.queue
        q.write_buffer(self.LIST, 0, np.asarray(pairs, np.uint32))
        q.write_buffer(self.P, 0, self._params(count, key, mode))
        groups = (count * self.L["BW"] + 63) // 64 if per_word else count
        gx = min(groups, 32768)
        gy = (groups + gx - 1) // gx
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipes[name])
        cp.set_bind_group(0, self.bg)
        cp.dispatch_workgroups(gx, gy, 1)
        cp.end()
        q.submit([enc.finish()])

    def randomize(self, slots, key):
        """Founder brains of width h0 in the top-left of HMAX, memories 0 (one thread per listed slot, word)."""
        s = np.asarray(slots, np.uint32)
        self._run("randomize", np.stack([s, s], axis=1).ravel(), key=key)

    def _pairs(self, children, parents):
        """(child, parent) pairs of one birth round as a flat uint32 array for LIST (pair k at words 2k, 2k+1)."""
        c = np.asarray(children, np.uint32)
        p = np.asarray(parents, np.uint32)
        return np.stack([c, p], axis=1).ravel()

    def _launch(self, cp, name, count, words):
        """Record one dispatch of `name` over `count` LIST pairs: `words` threads per pair (BW for copy_rows,
        1 for birth), 64 threads per workgroup, so the grid covers count * words threads."""
        groups = (count * words + 63) // 64
        gx = min(groups, 32768)
        cp.set_pipeline(self.pipes[name])
        cp.set_bind_group(0, self.bg)
        cp.dispatch_workgroups(gx, (groups + gx - 1) // gx, 1)

    def copy_mutate(self, children, parents, key, rate16=655, size=4, jump16=655, jump=32):
        """Spec BV2 v2 V11: parent -> child copy, size step, V4 pool draws, bias step, memories 0."""
        children = np.asarray(children, np.int64)
        if children.size == 0:
            return
        count = int(children.size)
        q = self.device.queue
        q.write_buffer(self.LIST, 0, self._pairs(children, parents))
        q.write_buffer(self.P, 0, self._params(count, key, 0, rate16, size, jump16, jump))
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        self._launch(cp, "copy_rows", count, self.L["BW"])
        self._launch(cp, "birth", count, 1)
        cp.end()
        q.submit([enc.finish()])

    def mutate_listed(self, count, key, rate16=655, size=4, jump16=655, jump=32):
        """World use: LIST already holds (child, parent) pairs (written by the world's birth kernel); same kernels."""
        count = int(count)
        if count == 0:
            return
        q = self.device.queue
        q.write_buffer(self.P, 0, self._params(count, key, 0, rate16, size, jump16, jump))
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        self._launch(cp, "copy_rows", count, self.L["BW"])
        self._launch(cp, "birth", count, 1)
        cp.end()
        q.submit([enc.finish()])

    def think(self, slots, X):
        """One step on the listed slots (k-th listed slot, row k of X) -> int32 (n, O); writes the memories."""
        s = np.asarray(slots, np.uint32)
        if s.size == 0:
            return np.zeros((0, O), np.int32)
        self.device.queue.write_buffer(self.X, 0,
                                       np.ascontiguousarray(np.asarray(X, np.int32).reshape(s.size, I)))
        self._run("think", np.stack([s, s], axis=1).ravel(), per_word=False)
        out = self.device.queue.read_buffer(self.OUT, 0, s.size * O * 4)
        return np.frombuffer(out, np.int32).reshape(s.size, O).copy()

    def clear(self):
        """All brains and memories to 0 (a new world)."""
        enc = self.device.create_command_encoder()
        for b in self.blocks + [self.HSb]:
            enc.clear_buffer(b)
        self.device.queue.submit([enc.finish()])

    def prepare_think_all(self, living=None):
        """World use (spec BV2): the next think_all_pass makes EVERY slot think (slot k = row k of X and OUT), or,
        with living = n, only the n slots the world wrote into LIST[2k] (mode 2: X and OUT stay one row per slot)."""
        self.n_think = self.capacity if living is None else int(living)
        self.device.queue.write_buffer(self.P, 0, self._params(self.n_think, 0, 1 if living is None else 2))

    def think_all_pass(self, cp):
        """World use: record the prepared think (every slot, or the living ones) into the world's open pass."""
        n = self.n_think
        gx = max(1, min(n, 32768))
        cp.set_pipeline(self.pipes["think"])
        cp.set_bind_group(0, self.bg)
        cp.dispatch_workgroups(gx, (n + gx - 1) // gx, 1)

    def get_state(self):
        """The whole table: (capacity, BW) uint32 rows and (capacity, HMAX) int32 memories."""
        q, BW = self.device.queue, self.L["BW"]
        parts = []
        for b in range(4):
            n = min(self.per, self.capacity - b * self.per)
            if n > 0:
                parts.append(np.frombuffer(q.read_buffer(self.blocks[b], 0, n * BW * 4),
                                           np.uint32).reshape(n, BW))
        HS = np.frombuffer(q.read_buffer(self.HSb, 0, self.capacity * HMAX * 4), np.int32)
        return np.concatenate(parts).copy(), HS.reshape(self.capacity, HMAX).copy()

    def set_state(self, W, HS):
        """The whole table becomes W / HS."""
        q, BW = self.device.queue, self.L["BW"]
        W = np.ascontiguousarray(W, np.uint32).reshape(self.capacity, BW)
        for b in range(4):
            n = min(self.per, self.capacity - b * self.per)
            if n > 0:
                q.write_buffer(self.blocks[b], 0, W[b * self.per:b * self.per + n])
        q.write_buffer(self.HSb, 0, np.ascontiguousarray(HS, np.int32))

    def get_memories(self):
        """Every slot's memories as int8, shape (capacity, HMAX): ONE read of the memory buffer, never the
        weight table. A memory that does not fit one signed byte raises ValueError. (spec REWIND R2.)"""
        raw = np.frombuffer(self.device.queue.read_buffer(self.HSb, 0, self.capacity * HMAX * 4), np.int32)
        if np.any((raw < -127) | (raw > 127)):
            raise ValueError("a memory value does not fit one byte")
        return raw.reshape(self.capacity, HMAX).astype(np.int8)

    def set_memories(self, M):
        """Every slot's memories become M (any integer dtype, shape (capacity, HMAX)) with ONE contiguous
        write; the weights are NOT touched. (spec REWIND R2.)"""
        M = np.asarray(M)
        if M.shape != (self.capacity, HMAX):
            raise ValueError("memories have the wrong shape")
        self.device.queue.write_buffer(self.HSb, 0, np.ascontiguousarray(M, np.int32))

    def _pieces(self):
        """(block, first row in block, rows, first slot) pieces of at most ROWS_CHUNK rows covering every slot."""
        for b in range(4):
            n = min(self.per, self.capacity - b * self.per)
            for a in range(0, max(n, 0), ROWS_CHUNK):
                yield b, a, min(ROWS_CHUNK, n - a), b * self.per + a

    def get_rows(self, slots):
        """Brains + memories of the listed slots (any order) -> (W rows, HS rows) in that order."""
        L, q, BW = self.L, self.device.queue, self.L["BW"]
        s = np.asarray(slots, np.int64)
        idx = np.argsort(s, kind="stable")
        ss = s[idx]
        W = np.empty((s.size, BW), np.uint32)
        for b, a, m, first in self._pieces():
            i0, i1 = np.searchsorted(ss, [first, first + m])
            if i1 > i0:
                rows = np.frombuffer(q.read_buffer(self.blocks[b], a * BW * 4, m * BW * 4),
                                    np.uint32).reshape(m, BW)
                W[idx[i0:i1]] = rows[ss[i0:i1] - first]
        HS = np.frombuffer(q.read_buffer(self.HSb, 0, self.capacity * HMAX * 4), np.int32)
        return W, HS.reshape(self.capacity, HMAX)[s].copy()

    def get_rows_fast(self, slots):
        """Same result as get_rows but one copy per slot, so the undo path of birth stays fast."""
        L, q = self.L, self.device.queue
        s = np.asarray(slots, np.int64)
        n = s.size
        BW = self.L["BW"]
        if n == 0:
            return np.zeros((0, BW), np.uint32), np.zeros((0, HMAX), np.int32)
        st = self.wgpu.BufferUsage.COPY_DST | self.wgpu.BufferUsage.COPY_SRC
        sw = self.device.create_buffer(size=n * BW * 4, usage=st)
        sh = self.device.create_buffer(size=n * HMAX * 4, usage=st)
        enc = self.device.create_command_encoder()
        for i, v in enumerate(s):
            v = int(v)
            enc.copy_buffer_to_buffer(self.blocks[v // self.per], (v % self.per) * BW * 4,
                                      sw, i * BW * 4, BW * 4)
            enc.copy_buffer_to_buffer(self.HSb, v * HMAX * 4, sh, i * HMAX * 4, HMAX * 4)
        q.submit([enc.finish()])
        W = np.frombuffer(q.read_buffer(sw, 0, n * BW * 4), np.uint32).reshape(n, BW).copy()
        HS = np.frombuffer(q.read_buffer(sh, 0, n * HMAX * 4), np.int32).reshape(n, HMAX).copy()
        return W, HS

    def load_rows(self, slots, W, HS):
        """A fresh table: the listed slots (any order) get W / HS rows, every other slot is 0 (load of a save)."""
        q, BW = self.device.queue, self.L["BW"]
        s = np.asarray(slots, np.int64)
        idx = np.argsort(s, kind="stable")
        ss = s[idx]
        for b, a, m, first in self._pieces():
            piece = np.zeros((m, BW), np.uint32)
            i0, i1 = np.searchsorted(ss, [first, first + m])
            if i1 > i0:
                piece[ss[i0:i1] - first] = W[idx[i0:i1]]
            q.write_buffer(self.blocks[b], a * BW * 4, piece)
            q.submit([])                      # a write waits in PC memory until a submit: without this and the wait,
            q.on_submitted_work_done_sync()   # the whole table (8.6 GB in a world of 2 million places) waits at once
        hs = np.zeros((self.capacity, HMAX), np.int32)
        hs[s] = HS
        q.write_buffer(self.HSb, 0, hs)

    def put_rows(self, slots, W, HS):
        """The listed slots get the W / HS rows (one write per row), every other slot keeps what it had."""
        q, BW = self.device.queue, self.L["BW"]
        s = np.asarray(slots, np.int64)
        if s.size == 0:
            return
        W = np.ascontiguousarray(W, np.uint32).reshape(s.size, BW)
        HS = np.ascontiguousarray(HS, np.int32).reshape(s.size, HMAX)
        for i, v in enumerate(s):
            v = int(v)
            q.write_buffer(self.blocks[v // self.per], (v % self.per) * BW * 4, W[i])
            q.write_buffer(self.HSb, v * HMAX * 4, HS[i])

    def listed_children(self, count):
        """The first `count` CHILD slots of LIST, which holds (child, parent) pairs: pair k at words 2k, 2k+1."""
        if count <= 0:
            return np.zeros(0, np.int64)
        pairs = np.frombuffer(self.device.queue.read_buffer(self.LIST, 0, 2 * count * 4), np.uint32)
        return pairs[0::2].astype(np.int64)

    def get_sizes(self, slots):
        """The active width h of each listed slot (int32), read from the rows own OFF_H word."""
        W, _ = self.get_rows(slots)
        return np.array(W[:, self.L["OFF_H"]], np.int32)


def _cpu(n, h0, seed=5, rnd=1, leak=0, rmul=0, gain100=0, r0=64, grow16=0):
    """A CPU answer key of active width h0: SizedBrains from Kinmere/bv2size (imports this folder brain)."""
    where = os.path.join(KINMERE, "bv2size")
    if where not in sys.path:
        sys.path.insert(0, where)          # bv2_size_ref puts the bv2 folder on the path itself
    try:
        from bv2_size_ref import SizedBrains
    except Exception as e:
        raise RuntimeError("no bv2_size_ref in " + where + ": " + repr(e))
    return SizedBrains(n, I=I, HMAX=HMAX, h0=h0, seed=seed, rnd=rnd, leak=leak, rmul=rmul,
                       gain100=gain100, r0=r0, grow16=grow16)


def _loose(n, h0, seed, gain100, r0):
    """A V2Brains of width h0 built without the key own size assert: V2Brains.__init__ rejects h below 16,
    so founders of width 4 and 8 are filled by the same code at that width (see cpu_founders)."""
    import brain_v2_ref as ref
    v = ref.V2Brains.__new__(ref.V2Brains)
    v.n, v.I, v.H = int(n), I, int(h0)
    v.seed, v.rnd = int(seed) & M, 1
    v.leak, v.rmul, v.gain100, v.r0 = 0, 0, int(gain100), int(r0)
    v.fair = fair_scale(h0, gain100)
    v.win = np.zeros((v.n, I, h0), np.int8)
    v.whh = np.zeros((v.n, h0, h0), np.int8)
    v.wout = np.zeros((v.n, h0, O), np.int8)
    v.wr = np.zeros((v.n, I, R), np.int8)
    v.bh = np.zeros((v.n, h0), np.int32)
    v.bo = np.zeros((v.n, O), np.int32)
    v.HS = np.zeros((v.n, h0), np.int32)
    v.mut = "birth"
    return v


def cpu_founders(key, slots, fkey):
    """Founders of the keys own width: the key itself for h0 >= 16, else V2Brains at that width embedded in
    the top-left of the keys HMAX arrays exactly as SizedBrains.randomize does."""
    slots = np.asarray(slots, np.int64)
    h0 = key.h0
    if h0 >= 16:
        return key.randomize(slots, fkey)
    v = _loose(key.n, h0, key.seed, key.gain100, key.r0)
    v.randomize(slots, fkey)
    key.win[slots] = 0
    key.whh[slots] = 0
    key.wout[slots] = 0
    key.bh[slots] = 0
    key.HS[slots] = 0
    key.win[slots, :, :h0] = v.win[slots]
    key.whh[slots, :h0, :h0] = v.whh[slots]
    key.wout[slots, :h0, :] = v.wout[slots]
    key.wr[slots] = v.wr[slots]
    key.bh[slots, :h0] = v.bh[slots]
    key.bo[slots] = v.bo[slots]
    key.h[slots] = h0
    return key


def key_arrays(key):
    """The keys arrays as a dict, to compare against unpack() of the GPU rows."""
    return dict(win=key.win, whh=key.whh, wout=key.wout, wr=key.wr, bh=key.bh, bo=key.bo, h=key.h, HS=key.HS)


def _say(ok, text):
    print(("PASS  " if ok else "FAIL  ") + text)
    return bool(ok)


def same_arrays(d, k, names):
    return all(np.array_equal(d[a], k[a]) for a in names)


WEIGHTS = ("win", "whh", "wout", "wr", "bh", "bo", "h")


def check_layout():
    """1. LAYOUT: BW == 1073 and unpack(pack(x)) == x exactly, h included."""
    L = layout_v2()
    rng = np.random.default_rng(3)
    n = 9
    h = rng.choice(np.arange(HMIN, HMAX + 1, HSTEP), size=n).astype(np.int32)
    blocks = dict(win=rng.integers(-127, 128, size=(n, I, HMAX)), whh=rng.integers(-127, 128, size=(n, HMAX, HMAX)),
                  wout=rng.integers(-127, 128, size=(n, HMAX, O)), wr=rng.integers(-127, 128, size=(n, I, R)),
                  bh=rng.integers(-32767, 32768, size=(n, HMAX)), bo=rng.integers(-32767, 32768, size=(n, O)),
                  h=h)
    for k in range(n):   # units j >= h are 0 in and out (review 12/18: was sliced on the wrong axis)
        blocks["win"][k, :, h[k]:] = 0
        blocks["whh"][k, h[k]:, :] = 0
        blocks["whh"][k, :, h[k]:] = 0
        blocks["wout"][k, h[k]:, :] = 0
        blocks["bh"][k, h[k]:] = 0
    cast = dict(win=np.int8, whh=np.int8, wout=np.int8, wr=np.int8, bh=np.int32, bo=np.int32, h=np.int32)
    for a in blocks:
        blocks[a] = np.ascontiguousarray(blocks[a], cast[a])
    W = pack(blocks)
    y = unpack(W)
    ok = L["BW"] == 1073 and W.shape == (n, L["BW"]) and W.dtype == np.uint32
    ok = ok and all(np.array_equal(y[a], blocks[a]) and y[a].dtype == blocks[a].dtype for a in blocks)
    return _say(ok, "BW 1073, round trip of %d random rows exact (h included)" % n)


def check_founders():
    """2. FOUNDERS: 3000 slots, per 1000 (3 blocks), seed 5, key 11, h0 16/8/32, gain100 0/80."""
    slots = np.arange(0, 3000, 3)
    rest = np.setdiff1d(np.arange(3000), slots)
    bad = []
    for h0 in (16, 8, 32):
        for g in (0, 80):
            tag = "h0 %d gain100 %d" % (h0, g)
            try:
                gpu = GpuBrainsV2(3000, seed=5, per=1000, h0=h0, gain100=g)
                key = _cpu(3000, h0, seed=5, gain100=g)
                cpu_founders(key, slots, 11)
                gpu.randomize(slots, 11)
                W, H = gpu.get_rows(slots)
                d, k = unpack(W), dict((a, v[slots]) for a, v in key_arrays(key).items())   # listed slots only
                if not same_arrays(d, k, WEIGHTS):
                    bad.append(tag + " arrays differ")
                elif not np.array_equal(H, key.HS[slots]):
                    bad.append(tag + " memories differ")
                elif gpu.get_rows(rest)[0].any() or gpu.get_rows(rest)[1].any():
                    bad.append(tag + " unlisted slots are not 0")
            except Exception as e:
                bad.append(tag + " " + repr(e))
    return _say(not bad, "; ".join(bad) if bad else "6 founders match the key, unlisted slots 0")


def check_think():
    """3. THINK: 300 random slots, 12 steps, random X in -127..127, 5 (rnd, leak, rmul) configs."""
    rng = np.random.default_rng(4)
    slots = rng.choice(np.arange(3000), size=300, replace=False)
    X = rng.integers(-127, 128, size=(300, I)).astype(np.int32)
    bad = []
    for rnd, leak, rmul in ((1, 0, 0), (1, 2, 0), (0, 3, 0), (1, 0, 2), (0, 2, 4)):
        tag = "rnd %d leak %d rmul %d" % (rnd, leak, rmul)
        try:
            gpu = GpuBrainsV2(3000, seed=5, h0=16, rnd=rnd, leak=leak, rmul=rmul)
            key = _cpu(3000, 16, seed=5, rnd=rnd, leak=leak, rmul=rmul)
            cpu_founders(key, slots, 11)
            gpu.randomize(slots, 11)
            for step in range(12):
                oc, og = key.think(slots, X), gpu.think(slots, X)
                _, Hg = gpu.get_rows(slots)
                if not np.array_equal(oc, og):
                    bad.append(tag + " OUT differs at step %d" % step)
                    break
                if not np.array_equal(key.HS[slots], Hg):
                    bad.append(tag + " memories differ at step %d" % step)
                    break
        except Exception as e:
            bad.append(tag + " " + repr(e))
    return _say(not bad, "; ".join(bad) if bad else "5 configs, 12 steps each, OUT and memories exact")


def check_mixed():
    """4. MIXED WIDTHS: h 4, 8, 16, 32 in one table, loaded from the key, then 6 steps and the world path."""
    widths = (4, 8, 16, 32)
    groups = [np.arange(500 * g, 500 * (g + 1)) for g in range(4)]
    slots = np.concatenate(groups)                     # 2000 slots, the last 1000 stay empty
    rng = np.random.default_rng(8)
    keys, want_h, rows, hs = [], np.zeros(3000, np.int32), [], []
    for g, h in enumerate(widths):
        key = _cpu(3000, h, seed=5, rnd=1, leak=0, rmul=2)
        cpu_founders(key, groups[g], 11)
        keys.append(key)
        want_h[groups[g]] = key.h[groups[g]]
        sl = groups[g]
        rows.append(pack(dict(win=key.win[sl], whh=key.whh[sl], wout=key.wout[sl], wr=key.wr[sl],
                              bh=key.bh[sl], bo=key.bo[sl], h=key.h[sl])))
        hs.append(key.HS[sl])
    gpu = GpuBrainsV2(3000, seed=5, rnd=1, leak=0, rmul=2)
    gpu.load_rows(slots, np.concatenate(rows), np.concatenate(hs))
    bad = []
    for step in range(6):
        for g, key in enumerate(keys):
            X = rng.integers(-127, 128, size=(groups[g].size, I)).astype(np.int32)
            oc, og = key.think(groups[g], X), gpu.think(groups[g], X)
            _, Hg = gpu.get_rows(groups[g])
            if not (np.array_equal(oc, og) and np.array_equal(key.HS[groups[g]], Hg)):
                bad.append("h %d differs at step %d" % (widths[g], step))
    sz = gpu.get_sizes(slots)
    if not np.array_equal(sz, want_h[slots]):
        bad.append("get_sizes differs")
    gpu.prepare_think_all()
    enc = gpu.device.create_command_encoder()
    cp = enc.begin_compute_pass()
    gpu.think_all_pass(cp)
    cp.end()
    gpu.device.queue.submit([enc.finish()])
    HV = np.frombuffer(gpu.device.queue.read_buffer(gpu.HV, 0, 3000 * 4), np.uint32).astype(np.int32)
    if not np.array_equal(HV, want_h):
        bad.append("HV differs after think_all")
    return _say(not bad, "; ".join(bad) if bad else "h 4/8/16/32 think 6 steps and HV exact")


def check_world():
    """5. WORLD PATH: prepare_think_all + think_all_pass in one open pass == think(arange(capacity), X)."""
    rng = np.random.default_rng(6)
    gpu = GpuBrainsV2(3000, seed=9, h0=16, rnd=1, leak=2, rmul=1)
    born = np.arange(0, 3000, 2)
    gpu.randomize(born, 3)
    X = rng.integers(-127, 128, size=(3000, I)).astype(np.int32)
    gpu.device.queue.write_buffer(gpu.X, 0, X)
    W0, HS0 = gpu.get_state()   # the listed think below must start from the same memories
    gpu.prepare_think_all()
    enc = gpu.device.create_command_encoder()
    cp = enc.begin_compute_pass()
    gpu.think_all_pass(cp)
    cp.end()
    gpu.device.queue.submit([enc.finish()])
    q = gpu.device.queue
    OUT_all = np.frombuffer(q.read_buffer(gpu.OUT, 0, 3000 * O * 4), np.int32).reshape(3000, O).copy()
    HS_all = np.frombuffer(q.read_buffer(gpu.HSb, 0, 3000 * HMAX * 4), np.int32).reshape(3000, HMAX).copy()
    all_slots = np.arange(3000)
    gpu.set_state(W0, HS0)
    og = gpu.think(all_slots, X)
    _, Hg = gpu.get_rows(all_slots)
    HV = np.frombuffer(q.read_buffer(gpu.HV, 0, 3000 * 4), np.uint32).astype(np.int32)
    sz = gpu.get_sizes(all_slots)
    ok = (np.array_equal(OUT_all, og) and np.array_equal(HS_all, Hg) and np.array_equal(HV, sz))
    return _say(ok, "world pass equals listed think on 3000 slots (OUT, memories, HV)")


def check_rows():
    """6. ROWS: get_rows, get_rows_fast, put_rows, load_rows and get_state/set_state round trips."""
    born = np.arange(0, 600, 2)
    kids = born[::3][:60]
    other = np.setdiff1d(np.arange(600), kids)
    bad = []
    g1 = GpuBrainsV2(600, seed=5, h0=16, per=200, rnd=1)
    g1.randomize(born, 11)
    if not np.array_equal(g1.listed_children(len(born)), born):
        bad.append("listed_children")
    Wf, Hf = g1.get_rows_fast(kids)
    Wr, Hr = g1.get_rows(kids)
    if not (np.array_equal(Wf, Wr) and np.array_equal(Hf, Hr)):
        bad.append("get_rows_fast")
    g2 = GpuBrainsV2(600, seed=5, h0=16, per=200, rnd=1)
    g2.load_rows(kids, Wr, Hr)
    W2, H2 = g2.get_rows(kids)
    if not (np.array_equal(W2, Wr) and np.array_equal(H2, Hr)):
        bad.append("load_rows")
    Wz, Hz = g2.get_rows(other)
    if Wz.any() or Hz.any():
        bad.append("load_rows left junk")
    keep = g2.get_state()
    g2.clear()
    g2.randomize(np.arange(600), 99)
    before = g2.get_state()
    if np.array_equal(before[0][kids], keep[0][kids]):
        bad.append("junk setup")
    g2.put_rows(kids, Wr, Hr)
    after = g2.get_state()
    if not (np.array_equal(after[0][kids], Wr) and np.array_equal(after[1][kids], Hr)):
        bad.append("put_rows")
    if not (np.array_equal(after[0][other], before[0][other]) and np.array_equal(after[1][other], before[1][other])):
        bad.append("put_rows changed other slots")
    g3 = GpuBrainsV2(600, seed=5, h0=16, per=200, rnd=1)
    st = g2.get_state()
    g3.set_state(*st)
    g3b = g3.get_state()
    if not (np.array_equal(g3b[0], st[0]) and np.array_equal(g3b[1], st[1])):
        bad.append("set_state")
    return _say(not bad, "; ".join(bad) if bad else "rows, fast rows, put/load and state exact")


def _rows_match(gpu, key, slots, bad, tag, det=False):
    """The GPU rows + memories of the listed slots == the key's arrays there; appends what differs."""
    W, H = gpu.get_rows(slots)
    d, k = unpack(W), dict((a, v[slots]) for a, v in key_arrays(key).items())
    for a in WEIGHTS:
        if not np.array_equal(d[a], k[a]):
            ne = int((d[a] != k[a]).sum())
            if det:
                rows = int(np.any(d[a] != k[a], axis=tuple(range(1, d[a].ndim))).sum())
                bad.append("%s %s %d/%d rows %d hbad %d" % (tag, a, ne, d[a].size, rows,
                           int((d["h"] != k["h"]).sum())))
            else:
                bad.append(tag + " " + a)
    if not np.array_equal(H, key.HS[slots]):
        bad.append(tag + " HS")


def _round(gpu, key, ch, pa, k, rate16, size, jump16, jump):
    """One birth round on both sides: the key and the GPU each do the same copy_mutate."""
    key.copy_mutate(ch, pa, key=k, rate16=rate16, size=size, jump16=jump16, jump=jump)
    gpu.copy_mutate(ch, pa, key=k, rate16=rate16, size=size, jump16=jump16, jump=jump)


def _hist(key):
    """The key's h as '4:12 16:900' -- a histogram of the active widths over all its slots."""
    b = np.bincount(np.asarray(key.h, np.int64))
    return " ".join("%d:%d" % (int(h), int(n)) for h, n in enumerate(b) if n)


def check_no_size_step():
    """7. NO SIZE STEP: grow16 0, capacity 4000, per 1500, seed 9, h0 16, 8 alternating rounds: all exact."""
    cap, per, seed, h0, n = 4000, 1500, 9, 16, 2000
    gpu = GpuBrainsV2(cap, seed=seed, per=per, h0=h0)
    key = _cpu(cap, h0, seed=seed)
    born = np.arange(n)
    cpu_founders(key, born, 3)
    gpu.randomize(born, 3)
    bad = []
    every = np.arange(cap)
    for r in range(8):
        ch, pa = (born + n, born) if r % 2 == 0 else (born, born + n)
        _round(gpu, key, ch, pa, 100 + r, 655, 4, 655, 32)
        _rows_match(gpu, key, every, bad, "round %d" % r)
    return _say(not bad, "; ".join(bad[:3]) if bad else "8 rounds, 2000 children, rows and memories exact")


def check_size_step():
    """8. SIZE STEP: grow16 16384 both ways, 12 rounds, h0 16/4/32 (HMIN and HMAX edges): rows, h, memories."""
    cap, per, seed, n = 4000, 1500, 9, 2000
    bad, hist, grew, shrunk = [], [], 0, 0
    for h0 in (16, 4, 32):
        gpu = GpuBrainsV2(cap, seed=seed, per=per, h0=h0, grow16=16384)
        key = _cpu(cap, h0, seed=seed, grow16=16384)
        born = np.arange(n)
        cpu_founders(key, born, 3)
        gpu.randomize(born, 3)
        for r in range(12):
            ch, pa = (born + n, born) if r % 2 == 0 else (born, born + n)
            _round(gpu, key, ch, pa, 200 + r, 655, 4, 655, 32)
            _rows_match(gpu, key, np.arange(cap), bad, "h0 %d round %d" % (h0, r), det=r == 1)
            grew += int(key.last_mut["grew"])
            shrunk += int(key.last_mut["shrunk"])
        hist.append("h0 %2d h: %s" % (h0, _hist(key)))
    for line in hist:
        print("      " + line)
    ok = not bad and grew > 0 and shrunk > 0
    return _say(ok, "; ".join(bad[:6]) if bad else "12 rounds each, grew %d shrunk %d" % (grew, shrunk))


def check_zero_off():
    """9. ZERO = OFF: rate16 0, jump16 0, grow16 0 -> children rows equal the parents' rows exactly."""
    cap, per, seed = 1500, 500, 5
    gpu = GpuBrainsV2(cap, seed=seed, per=per, h0=16)
    key = _cpu(cap, 16, seed=seed)
    born = np.arange(500)
    cpu_founders(key, born, 3)
    gpu.randomize(born, 3)
    kids = 500 + born
    args = dict(key=42, rate16=0, size=4, jump16=0, jump=32)
    gpu.copy_mutate(kids, born, **args)
    key.copy_mutate(kids, born, **args)
    bad = []
    Wg, Hg = gpu.get_rows(kids)
    Wp, _ = gpu.get_rows(born)
    rows = pack(dict(win=key.win[kids], whh=key.whh[kids], wout=key.wout[kids], wr=key.wr[kids],
                     bh=key.bh[kids], bo=key.bo[kids], h=key.h[kids]))
    if not np.array_equal(Wg, Wp):
        bad.append("children differ from the parents")
    if not np.array_equal(Wg, rows):
        bad.append("children differ from the key")
    if not np.array_equal(Wg[:, gpu.L["OFF_BH"]:], Wp[:, gpu.L["OFF_BH"]:]):
        bad.append("biases changed")
    if not np.array_equal(Hg, key.HS[kids]):
        bad.append("memories differ")
    return _say(not bad, "; ".join(bad) if bad else "no draws, no bias hit, rows are the parents' rows")


def check_world_path():
    """10. WORLD PATH: pairs written into LIST by hand, mutate_listed == copy_mutate, think_all == key.think."""
    cap, per, seed = 2000, 1000, 7
    rng = np.random.default_rng(11)
    gpu = GpuBrainsV2(cap, seed=seed, per=per, h0=16, rnd=1, leak=0, rmul=0)
    key = _cpu(cap, 16, seed=seed, rnd=1, leak=0, rmul=0)
    born = np.arange(1000)
    cpu_founders(key, born, 3)
    gpu.randomize(born, 3)
    ch, pa = np.arange(1000, cap), born
    pairs = gpu._pairs(ch, pa)
    st0 = gpu.get_state()
    args = dict(key=77, rate16=655, size=4, jump16=655, jump=32)
    key.copy_mutate(ch, pa, **args)
    gpu.copy_mutate(ch, pa, **args)
    st1 = gpu.get_state()
    bad = []
    gpu.set_state(*st0)
    gpu.device.queue.write_buffer(gpu.LIST, 0, pairs)
    gpu.mutate_listed(len(ch), **args)
    st2 = gpu.get_state()
    if not (np.array_equal(st1[0], st2[0]) and np.array_equal(st1[1], st2[1])):
        bad.append("mutate_listed differs from copy_mutate")
    _rows_match(gpu, key, np.arange(cap), bad, "world")
    X = rng.integers(-127, 128, size=(cap, I)).astype(np.int32)
    oc = key.think(np.arange(cap), X)
    q = gpu.device.queue
    q.write_buffer(gpu.X, 0, X)   # the world writes X before the pass (fix: the test never wrote it)
    gpu.prepare_think_all()
    enc = gpu.device.create_command_encoder()
    cp = enc.begin_compute_pass()
    gpu.think_all_pass(cp)
    cp.end()
    q.submit([enc.finish()])
    og = np.frombuffer(q.read_buffer(gpu.OUT, 0, cap * O * 4), np.int32).reshape(cap, O).copy()
    Hg = np.frombuffer(q.read_buffer(gpu.HSb, 0, cap * HMAX * 4), np.int32).reshape(cap, HMAX).copy()
    if not np.array_equal(og, oc):
        bad.append("think_all OUT differs")
    if not np.array_equal(Hg, key.HS):
        bad.append("think_all memories differ")
    return _say(not bad, "; ".join(bad[:3]) if bad else "mutate_listed == copy_mutate, think_all == the key")


def selftest():
    """Every check prints PASS/FAIL with one detail; the run passes only if all of them do."""
    checks = (check_layout, check_founders, check_think, check_mixed, check_world, check_rows,
              check_no_size_step, check_size_step, check_zero_off, check_world_path)
    ok = True
    for f in checks:
        try:
            ok = f() and ok
        except Exception as e:
            ok = False
            print("FAIL  " + f.__name__ + " " + repr(e))
    print("BRAIN V2 SELFTEST OK" if ok else "BRAIN V2 SELFTEST FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    raise SystemExit(selftest() if a.selftest else 0)
