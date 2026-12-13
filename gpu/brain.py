# brain.py -- Kinmere creature brains (spec v0.5 V5B). One whole-number (i8) recurrent brain per creature slot.
# CpuBrains is the answer key (numpy); GpuBrains (brain.wgsl) must give EXACTLY the same numbers.
# Both offer: randomize(slots, key), copy_mutate(children, parents, key, rate16, size), think(slots, X) -> OUT,
# get_state() -> (W, HS), set_state(W, HS). Senses X and outputs OUT are i32 in [-127, 127], one row per slot.
#   python -B brain.py --selftest      (GPU == CPU on small worlds, 3 sizes, several blocks; prints BRAIN SELFTEST OK)

import argparse
import os
import zlib

import numpy as np

I = 64                 # sense slots (senses are added one at a time; unused slots read 0)
O = 8                  # outputs (v0.5 uses 3: push u, push v, ready to split)
SHIFT = 9
M = 0xFFFFFFFF
ROWS_CHUNK = 16384     # rows per piece when moving many brains at once (keeps memory use small)


def layout(H):
    assert H % 4 == 0 and 4 <= H <= 128, "H must be 4..128 and divisible by 4"
    L = {"OFF_WIN": 0, "OFF_WHH": (I // 4) * H}
    L["OFF_WOUT"] = L["OFF_WHH"] + (H // 4) * H
    L["OFF_BH"] = L["OFF_WOUT"] + (H // 4) * O
    L["OFF_BO"] = L["OFF_BH"] + H
    L["BW"] = L["OFF_BO"] + O
    L["numbers"] = I * H + H * H + H * O + H + O
    return L


SIGMA = float(np.sqrt((255 ** 2 - 1) / 12.0))     # 73.6115932898254 = spread of uniform -127..127


def fair_scale(H, gain100):
    """Size-fair wiring (spec v0.6 F1): the factor f (1..256, out of 256) for W_hh and W_out of NEW random brains.
    gain100 = 0 -> 256 (today's brains, unchanged). Else the factor that gives loop gain gain100/100 at size H,
    capped at 256 because numbers cannot grow past +-127."""
    assert isinstance(gain100, (int, np.integer)) and 0 <= gain100 <= 200, "brain_gain must be a whole number 0..200"
    if gain100 == 0:
        return 256
    return int(min(256, max(1, np.floor(gain100 * 512 * 256 / (100 * SIGMA * np.sqrt(H)) + 0.5))))


def mix32(x):
    x = np.asarray(x, dtype=np.uint64) & np.uint64(M)
    x = x ^ (x >> np.uint64(16))
    x = (x * np.uint64(0x7feb352d)) & np.uint64(M)
    x = x ^ (x >> np.uint64(15))
    x = (x * np.uint64(0x846ca68b)) & np.uint64(M)
    x = x ^ (x >> np.uint64(16))
    return x


def hash3(a, b, c):
    return mix32(np.uint64(a & M) ^ mix32(np.asarray(b, np.uint64) ^ mix32(c)))


def pack_rows(W):
    """Brains (rows of BW words) -> (order, data). Sorted by family (first 16 words) so relatives sit side by side,
    each row stored as its byte difference from the row before, then zipped. unpack_rows gives the rows back EXACTLY,
    in the sorted order: row k of the result = W[order[k]]."""
    W = np.ascontiguousarray(W, np.uint32)
    n, BW = W.shape
    order = np.lexsort(tuple(W[:, k] for k in range(min(16, BW) - 1, -1, -1))) if n else np.zeros(0, np.int64)
    z = zlib.compressobj(1)
    out = []
    prev = np.zeros(BW * 4, np.uint8)
    for a in range(0, n, ROWS_CHUNK):
        S = W[order[a:a + ROWS_CHUNK]].view(np.uint8)
        D = S.copy()
        D[0] -= prev
        D[1:] -= S[:-1]
        prev = S[-1].copy()
        out.append(z.compress(D.tobytes()))
    out.append(z.flush())
    return order, b"".join(out)


def unpack_rows(data, n, BW):
    """The inverse of pack_rows: data -> (n, BW) uint32 rows in the packed (sorted) order. Bad data raises ValueError."""
    W = np.empty((n, BW), np.uint32)
    B = W.view(np.uint8)
    rb = BW * 4
    d = zlib.decompressobj()
    mv = memoryview(data)
    pos = 0
    pending = bytearray()
    prev = np.zeros(rb, np.uint8)
    try:
        for a in range(0, n, ROWS_CHUNK):
            m = min(ROWS_CHUNK, n - a)
            need = m * rb
            while len(pending) < need:
                if pos >= len(mv):
                    raise ValueError("brain data is cut short")
                pending += d.decompress(mv[pos:pos + (1 << 20)])
                pos += 1 << 20
            D = np.frombuffer(bytes(pending[:need]), np.uint8).reshape(m, rb)
            del pending[:need]
            S = np.cumsum(np.concatenate([prev[None, :], D]), axis=0, dtype=np.uint8)[1:]
            B[a:a + m] = S
            prev = S[-1].copy()
        if pending or d.unused_data or (pos < len(mv) and d.decompress(mv[pos:])):
            raise ValueError("brain data is longer than expected")
    except zlib.error as e:
        raise ValueError(f"brain data is damaged ({e})")
    return W


class CpuBrains:
    def __init__(self, H, capacity, seed, gain100=0, rnd=0):
        self.H, self.capacity, self.seed = H, capacity, seed & M
        self.gain100 = gain100
        assert rnd in (0, 1), "rnd must be 0 (floor) or 1 (round to nearest)"
        self.rnd = int(rnd)   # spec LS1 B3
        self.fair = fair_scale(H, gain100)
        self.L = layout(H)
        self.W = np.zeros((capacity, self.L["BW"]), np.uint32)
        self.HS = np.zeros((capacity, H), np.int32)

    def randomize(self, slots, key):
        L, BW = self.L, self.L["BW"]
        slots = np.asarray(slots, np.int64)
        wq = np.arange(L["OFF_BH"], dtype=np.uint64)
        for a in range(0, slots.size, 256):
            s = slots[a:a + 256].astype(np.uint64)
            c = wq[None, :, None] * np.uint64(4) + np.arange(4, dtype=np.uint64)[None, None, :]
            h = hash3((self.seed ^ key) & M, s[:, None, None], c)
            v = ((h % np.uint64(255)).astype(np.int64) - 127).astype(np.int8)
            # size-fair wiring (spec v0.6 F1): scale W_hh and W_out (words OFF_WHH .. OFF_BH - 1); f 256 = unchanged
            vw = v[:, L["OFF_WHH"]:L["OFF_BH"]].astype(np.int32)
            vw = np.sign(vw) * ((np.abs(vw) * self.fair + 128) >> 8)
            v[:, L["OFF_WHH"]:L["OFF_BH"]] = vw.astype(np.int8)
            blk = np.zeros((s.size, BW), np.uint32)
            blk[:, :L["OFF_BH"]] = np.ascontiguousarray(v).view(np.uint32).reshape(s.size, L["OFF_BH"])
            hb = hash3((self.seed ^ key ^ 0xb1a5b1a5) & M, s[:, None],
                       np.arange(L["OFF_BH"], BW, dtype=np.uint64)[None, :])
            blk[:, L["OFF_BH"]:] = ((hb % np.uint64(129)).astype(np.int64) - 64).astype(np.int32).view(np.uint32)
            self.W[slots[a:a + 256]] = blk
            self.HS[slots[a:a + 256]] = 0

    def copy_mutate(self, children, parents, key, rate16, size):
        L, BW = self.L, self.L["BW"]
        children = np.asarray(children, np.int64)
        parents = np.asarray(parents, np.int64)
        span = np.uint64(2 * size + 1)
        for a in range(0, children.size, 256):
            ch = children[a:a + 256]
            blk = self.W[parents[a:a + 256]].copy()
            cu = ch.astype(np.uint64)
            nb = L["OFF_BH"]
            b = blk[:, :nb].view(np.int8).reshape(ch.size, nb, 4).astype(np.int64)
            c = np.arange(nb, dtype=np.uint64)[None, :, None] * np.uint64(4) + np.arange(4, dtype=np.uint64)[None, None, :]
            h = hash3(key ^ 0x6d757461, cu[:, None, None], c)
            hit = (h & np.uint64(0xffff)) < np.uint64(rate16)
            d = ((h >> np.uint64(16)) % span).astype(np.int64) - size
            b = np.where(hit, np.clip(b + d, -127, 127), b)
            blk[:, :nb] = np.ascontiguousarray(b.astype(np.int8)).view(np.uint32).reshape(ch.size, nb)
            bi = blk[:, nb:].view(np.int32).astype(np.int64)
            hb = hash3(key ^ 0x6d757461, cu[:, None], np.arange(nb, BW, dtype=np.uint64)[None, :] * np.uint64(4))
            hitb = (hb & np.uint64(0xffff)) < np.uint64(rate16)
            db = ((hb >> np.uint64(16)) % span).astype(np.int64) - size
            bi = np.where(hitb, np.clip(bi + db, -32767, 32767), bi)
            blk[:, nb:] = bi.astype(np.int32).view(np.uint32)
            self.W[ch] = blk
            self.HS[ch] = 0

    def think(self, slots, X):
        L, H = self.L, self.H
        slots = np.asarray(slots, np.int64)
        n = slots.size
        Wb = self.W[slots]
        x = np.asarray(X, np.int64).reshape(n, I)
        h = self.HS[slots].astype(np.int64)
        win = Wb[:, L["OFF_WIN"]:L["OFF_WHH"]].view(np.int8).reshape(n, I // 4, H, 4) \
            .transpose(0, 1, 3, 2).reshape(n, I, H).astype(np.int64)
        whh = Wb[:, L["OFF_WHH"]:L["OFF_WOUT"]].view(np.int8).reshape(n, H // 4, H, 4) \
            .transpose(0, 1, 3, 2).reshape(n, H, H).astype(np.int64)
        wout = Wb[:, L["OFF_WOUT"]:L["OFF_BH"]].view(np.int8).reshape(n, H // 4, O, 4) \
            .transpose(0, 1, 3, 2).reshape(n, H, O).astype(np.int64)
        bh = Wb[:, L["OFF_BH"]:L["OFF_BO"]].view(np.int32).astype(np.int64)
        bo = Wb[:, L["OFF_BO"]:L["BW"]].view(np.int32).astype(np.int64)
        r = 256 if self.rnd == 1 else 0   # spec LS1 B3: round to nearest adds half a step before the shift
        hn = np.clip((bh + np.einsum("ni,nih->nh", x, win) + np.einsum("nk,nkh->nh", h, whh) + r) >> SHIFT, -127, 127)
        out = np.clip((bo + np.einsum("nk,nko->no", hn, wout) + r) >> SHIFT, -127, 127)
        self.HS[slots] = hn.astype(np.int32)
        return out.astype(np.int32)

    def get_state(self):
        return self.W.copy(), self.HS.copy()

    def set_state(self, W, HS):
        self.W[...] = W
        self.HS[...] = HS

    def get_memories(self):
        """Every slot's memories as int8, shape (capacity, H) -- a new array, never a view of self.HS.
        A memory that does not fit one signed byte raises ValueError."""
        HS = self.HS
        if np.any((HS < -127) | (HS > 127)):
            raise ValueError("a memory value does not fit one byte")
        return HS.astype(np.int8)

    def set_memories(self, M):
        """Every slot's memories become M (any integer dtype, shape (capacity, H)); the weights are NOT touched."""
        M = np.asarray(M)
        if M.shape != (self.capacity, self.H):
            raise ValueError("memories have the wrong shape")
        self.HS[...] = M.astype(np.int32)

    def get_rows(self, slots):
        """Brains + memories of the listed slots (any order) -> (W rows, HS rows) in that order."""
        s = np.asarray(slots, np.int64)
        return self.W[s].copy(), self.HS[s].copy()

    def get_rows_fast(self, slots):
        """Same result as get_rows (the undo path of birth); on the CPU the direct read already IS the fast path."""
        return self.get_rows(slots)

    def load_rows(self, slots, W, HS):
        """A fresh table: the listed slots get W / HS rows, every other slot is 0 (load of a save)."""
        s = np.asarray(slots, np.int64)
        self.W[...] = 0
        self.HS[...] = 0
        self.W[s] = W
        self.HS[s] = HS

    def put_rows(self, slots, W, HS):
        """The listed slots get the W / HS rows, every other slot keeps what it had (undo of birth)."""
        s = np.asarray(slots, np.int64)
        if s.size == 0:
            return
        self.W[s] = np.ascontiguousarray(W, np.uint32)
        self.HS[s] = np.ascontiguousarray(HS, np.int32)


class GpuBrains:
    def __init__(self, H, capacity, seed, device=None, per=0, gain100=0, rnd=0):
        import wgpu
        self.wgpu = wgpu
        self.H, self.capacity, self.seed = H, capacity, seed & M
        self.gain100 = gain100
        assert rnd in (0, 1), "rnd must be 0 (floor) or 1 (round to nearest)"
        self.rnd = int(rnd)   # spec LS1 B3
        self.fair = fair_scale(H, gain100)
        self.L = layout(H)
        BW = self.L["BW"]
        if device is None:
            adapter = wgpu.gpu.request_adapter_sync(power_preference="high-performance")
            device = adapter.request_device_sync(required_limits={
                "max-buffer-size": adapter.limits["max-buffer-size"],
                "max-storage-buffer-binding-size": adapter.limits["max-storage-buffer-binding-size"],
                "max-storage-buffers-per-shader-stage": max(8, adapter.limits["max-storage-buffers-per-shader-stage"]),
            })
        self.device = device
        lim = min(device.limits["max-buffer-size"], device.limits["max-storage-buffer-binding-size"])
        self.per = per if per else max(1, lim // (BW * 4))
        nblocks = (capacity + self.per - 1) // self.per
        assert nblocks <= 4, "brain table needs more than 4 blocks: lower H or the capacity"
        st = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST
        self.blocks = []
        for b in range(4):
            n = min(self.per, capacity - b * self.per) if b < nblocks else 1
            self.blocks.append(device.create_buffer(size=max(4, n * BW * 4), usage=st))
        self.X = device.create_buffer(size=capacity * I * 4, usage=st)
        self.HSb = device.create_buffer(size=capacity * H * 4, usage=st)
        self.OUT = device.create_buffer(size=capacity * O * 4, usage=st)
        self.LIST = device.create_buffer(size=capacity * 8, usage=st)
        self.P = device.create_buffer(size=48, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brain.wgsl")
        with open(path, "r") as f:
            code = f.read().replace("__H__", str(int(H))).replace("__WG__", str(max(I, int(H))))
        module = device.create_shader_module(code=code)
        entries = [{"binding": 0, "visibility": wgpu.ShaderStage.COMPUTE,
                    "buffer": {"type": wgpu.BufferBindingType.uniform}}]
        for b in range(1, 9):
            entries.append({"binding": b, "visibility": wgpu.ShaderStage.COMPUTE,
                            "buffer": {"type": wgpu.BufferBindingType.storage}})
        bgl = device.create_bind_group_layout(entries=entries)
        pl = device.create_pipeline_layout(bind_group_layouts=[bgl])
        self.pipes = {name: device.create_compute_pipeline(layout=pl, compute={"module": module, "entry_point": name})
                      for name in ("randomize", "copy_mutate", "think")}
        bufs = [self.P] + self.blocks + [self.X, self.HSb, self.OUT, self.LIST]
        self.bg = device.create_bind_group(layout=bgl, entries=[
            {"binding": i, "resource": {"buffer": b, "offset": 0, "size": b.size}} for i, b in enumerate(bufs)])

    def _run(self, name, pairs, key=0, rate16=0, size=0, per_word=True):
        count = len(pairs) // 2
        if count == 0:
            return
        q = self.device.queue
        q.write_buffer(self.LIST, 0, np.asarray(pairs, np.uint32))
        q.write_buffer(self.P, 0, np.array([count, self.per, key & M, rate16, size, self.seed, 0, self.fair,
                                            self.rnd, 0, 0, 0], np.uint32))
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
        s = np.asarray(slots, np.uint32)
        self._run("randomize", np.stack([s, s], axis=1).ravel(), key=key)

    def copy_mutate(self, children, parents, key, rate16, size):
        pairs = np.stack([np.asarray(children, np.uint32), np.asarray(parents, np.uint32)], axis=1).ravel()
        self._run("copy_mutate", pairs, key=key, rate16=rate16, size=size)

    def think(self, slots, X):
        s = np.asarray(slots, np.uint32)
        if s.size == 0:
            return np.zeros((0, O), np.int32)
        self.device.queue.write_buffer(self.X, 0, np.ascontiguousarray(np.asarray(X, np.int32).reshape(s.size, I)))
        self._run("think", np.stack([s, s], axis=1).ravel(), per_word=False)
        out = self.device.queue.read_buffer(self.OUT, 0, s.size * O * 4)
        return np.frombuffer(out, np.int32).reshape(s.size, O).copy()

    def clear(self):
        """All brains and memories to 0 (a new world)."""
        enc = self.device.create_command_encoder()
        for b in self.blocks + [self.HSb]:
            enc.clear_buffer(b)
        self.device.queue.submit([enc.finish()])

    def prepare_think_all(self):
        """World use (spec v0.5): the next think_all_pass makes EVERY slot think (slot k = row k of X and OUT)."""
        self.device.queue.write_buffer(self.P, 0, np.array([self.capacity, self.per, 0, 0, 0, self.seed, 1, self.fair,
                                                            self.rnd, 0, 0, 0], np.uint32))

    def think_all_pass(self, cp):
        """World use: record 'every slot thinks' into the world's open compute pass."""
        gx = min(self.capacity, 32768)
        cp.set_pipeline(self.pipes["think"])
        cp.set_bind_group(0, self.bg)
        cp.dispatch_workgroups(gx, (self.capacity + gx - 1) // gx, 1)

    def mutate_listed(self, count, key, rate16, size):
        """World use: the world's birth kernel already wrote (child, parent) pairs into LIST; copy + mutate them."""
        q = self.device.queue
        q.write_buffer(self.P, 0, np.array([count, self.per, key & M, rate16, size, self.seed, 0, self.fair,
                                            self.rnd, 0, 0, 0], np.uint32))
        groups = (count * self.L["BW"] + 63) // 64
        gx = min(groups, 32768)
        enc = self.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipes["copy_mutate"])
        cp.set_bind_group(0, self.bg)
        cp.dispatch_workgroups(gx, (groups + gx - 1) // gx, 1)
        cp.end()
        q.submit([enc.finish()])

    def get_state(self):
        BW, q = self.L["BW"], self.device.queue
        parts = []
        for b in range(4):
            n = min(self.per, self.capacity - b * self.per)
            if n > 0:
                parts.append(np.frombuffer(q.read_buffer(self.blocks[b], 0, n * BW * 4), np.uint32).reshape(n, BW))
        HS = np.frombuffer(q.read_buffer(self.HSb, 0, self.capacity * self.H * 4), np.int32)
        return np.concatenate(parts).copy(), HS.reshape(self.capacity, self.H).copy()

    def set_state(self, W, HS):
        BW, q = self.L["BW"], self.device.queue
        W = np.ascontiguousarray(W, np.uint32).reshape(self.capacity, BW)
        for b in range(4):
            n = min(self.per, self.capacity - b * self.per)
            if n > 0:
                q.write_buffer(self.blocks[b], 0, W[b * self.per:b * self.per + n])
        q.write_buffer(self.HSb, 0, np.ascontiguousarray(HS, np.int32))

    def get_memories(self):
        """Every slot's memories as int8, shape (capacity, H): ONE read of the memory buffer, never the 4 GB
        weight table. A memory that does not fit one signed byte raises ValueError."""
        raw = np.frombuffer(self.device.queue.read_buffer(self.HSb, 0, self.capacity * self.H * 4), np.int32)
        if np.any((raw < -127) | (raw > 127)):
            raise ValueError("a memory value does not fit one byte")
        return raw.reshape(self.capacity, self.H).astype(np.int8)

    def set_memories(self, M):
        """Every slot's memories become M (any integer dtype, shape (capacity, H)) with ONE contiguous write;
        the weights are NOT touched."""
        M = np.asarray(M)
        if M.shape != (self.capacity, self.H):
            raise ValueError("memories have the wrong shape")
        self.device.queue.write_buffer(self.HSb, 0, np.ascontiguousarray(M, np.int32))

    def _pieces(self):
        """(block, first row in block, rows, first slot) pieces of at most ROWS_CHUNK rows covering every slot."""
        for b in range(4):
            n = min(self.per, self.capacity - b * self.per)
            for a in range(0, max(n, 0), ROWS_CHUNK):
                yield b, a, min(ROWS_CHUNK, n - a), b * self.per + a

    def get_rows(self, slots):
        """Brains + memories of the listed slots (any order) -> (W rows, HS rows) in that order.
        Reads the table piece by piece, so memory use stays small even for a 4 GB table."""
        BW, q = self.L["BW"], self.device.queue
        s = np.asarray(slots, np.int64)
        idx = np.argsort(s, kind="stable")
        ss = s[idx]
        W = np.empty((s.size, BW), np.uint32)
        for b, a, m, first in self._pieces():
            i0, i1 = np.searchsorted(ss, [first, first + m])
            if i1 > i0:
                rows = np.frombuffer(q.read_buffer(self.blocks[b], a * BW * 4, m * BW * 4), np.uint32).reshape(m, BW)
                W[idx[i0:i1]] = rows[ss[i0:i1] - first]
        HS = np.frombuffer(q.read_buffer(self.HSb, 0, self.capacity * self.H * 4), np.int32).reshape(self.capacity,
                                                                                                    self.H)
        return W, HS[s].copy()

    def get_rows_fast(self, slots):
        """Brains + memories of the listed slots (any order) in that order; same result as get_rows but one
        copy per slot instead of whole-table pieces, so the undo path of birth stays fast."""
        BW, H, q = self.L["BW"], self.H, self.device.queue
        s = np.asarray(slots, np.int64)
        n = s.size
        if n == 0:
            return np.zeros((0, BW), np.uint32), np.zeros((0, H), np.int32)
        st = self.wgpu.BufferUsage.COPY_DST | self.wgpu.BufferUsage.COPY_SRC
        sw = self.device.create_buffer(size=n * BW * 4, usage=st)
        sh = self.device.create_buffer(size=n * H * 4, usage=st)
        enc = self.device.create_command_encoder()
        for i, v in enumerate(s):
            v = int(v)
            enc.copy_buffer_to_buffer(self.blocks[v // self.per], (v % self.per) * BW * 4,
                                      sw, i * BW * 4, BW * 4)
            enc.copy_buffer_to_buffer(self.HSb, v * H * 4, sh, i * H * 4, H * 4)
        q.submit([enc.finish()])
        W = np.frombuffer(q.read_buffer(sw, 0, n * BW * 4), np.uint32).reshape(n, BW).copy()
        HS = np.frombuffer(q.read_buffer(sh, 0, n * H * 4), np.int32).reshape(n, H).copy()
        return W, HS

    def load_rows(self, slots, W, HS):
        """A fresh table: the listed slots (any order) get W / HS rows, every other slot is 0 (load of a save)."""
        BW, q = self.L["BW"], self.device.queue
        s = np.asarray(slots, np.int64)
        idx = np.argsort(s, kind="stable")
        ss = s[idx]
        for b, a, m, first in self._pieces():
            piece = np.zeros((m, BW), np.uint32)
            i0, i1 = np.searchsorted(ss, [first, first + m])
            if i1 > i0:
                piece[ss[i0:i1] - first] = W[idx[i0:i1]]
            q.write_buffer(self.blocks[b], a * BW * 4, piece)
        hs = np.zeros((self.capacity, self.H), np.int32)
        hs[s] = HS
        q.write_buffer(self.HSb, 0, hs)

    def put_rows(self, slots, W, HS):
        """The listed slots get the W / HS rows (one write per row), every other slot keeps what it had
        (undo of birth)."""
        BW, H, q = self.L["BW"], self.H, self.device.queue
        s = np.asarray(slots, np.int64)
        if s.size == 0:
            return
        W = np.ascontiguousarray(W, np.uint32).reshape(s.size, BW)
        HS = np.ascontiguousarray(HS, np.int32).reshape(s.size, H)
        for i, v in enumerate(s):
            v = int(v)
            q.write_buffer(self.blocks[v // self.per], (v % self.per) * BW * 4, W[i])
            q.write_buffer(self.HSb, v * H * 4, HS[i])

    def listed_children(self, count):
        """The first `count` CHILD slots of LIST, which holds (child, parent) pairs: pair k at words 2k, 2k+1."""
        if count <= 0:
            return np.zeros(0, np.int64)
        pairs = np.frombuffer(self.device.queue.read_buffer(self.LIST, 0, 2 * count * 4), np.uint32)
        return pairs[0::2].astype(np.int64)


def selftest():
    rng = np.random.default_rng(7)
    for H, cap, per in ((16, 600, 0), (40, 600, 250), (64, 900, 300), (96, 700, 0), (128, 700, 200)):
        cpu = CpuBrains(H, cap, seed=11)
        gpu = GpuBrains(H, cap, seed=11, per=per)
        born = np.arange(0, cap, 3)
        cpu.randomize(born, key=5)
        gpu.randomize(born, key=5)
        Wc, Hc = cpu.get_state()
        Wg, Hg = gpu.get_state()
        if not (np.array_equal(Wc, Wg) and np.array_equal(Hc, Hg)):
            print(f"BRAIN SELFTEST FAIL randomize H={H}")
            return 1
        for t in range(3):
            slots = rng.permutation(born)[:born.size - 7]
            X = rng.integers(-127, 128, size=(slots.size, I), dtype=np.int32)
            oc, og = cpu.think(slots, X), gpu.think(slots, X)
            if not np.array_equal(oc, og) or not np.array_equal(cpu.get_state()[1], gpu.get_state()[1]):
                print(f"BRAIN SELFTEST FAIL think H={H} t={t}")
                return 1
        if np.all(oc == 0) or np.all(np.abs(oc) == 127):
            print(f"BRAIN SELFTEST FAIL think outputs look dead H={H}")
            return 1
        kids = np.arange(1, cap, 3)[:120]
        pars = born[:120][::-1].copy()
        cpu.copy_mutate(kids, pars, key=9, rate16=6554, size=3)
        gpu.copy_mutate(kids, pars, key=9, rate16=6554, size=3)
        Wc, Hc = cpu.get_state()
        Wg, Hg = gpu.get_state()
        if not (np.array_equal(Wc, Wg) and np.array_equal(Hc, Hg)):
            print(f"BRAIN SELFTEST FAIL copy_mutate H={H}")
            return 1
        nb = cpu.L["OFF_BH"]
        changed = float(np.mean(Wc[kids, :nb].view(np.int8) != Wc[pars, :nb].view(np.int8)))
        if not (0.05 <= changed <= 0.15) or np.any(Hc[kids] != 0):
            print(f"BRAIN SELFTEST FAIL mutation share {changed:.3f} (want ~0.10) H={H}")
            return 1
        kids2 = np.arange(2, cap, 3)[:50]
        cpu.copy_mutate(kids2, born[:50], key=10, rate16=0, size=3)
        gpu.copy_mutate(kids2, born[:50], key=10, rate16=0, size=3)
        Wg = gpu.get_state()[0]
        if not np.array_equal(Wg[kids2], Wg[born[:50]]) or not np.array_equal(cpu.get_state()[0], Wg):
            print(f"BRAIN SELFTEST FAIL exact copy (rate 0) H={H}")
            return 1
        cpu2 = CpuBrains(H, cap, seed=11)
        cpu2.set_state(*gpu.get_state())
        if not np.array_equal(cpu2.think(slots, X), gpu.think(slots, X)):
            print(f"BRAIN SELFTEST FAIL state round trip H={H}")
            return 1
        print(f"brain H={H} numbers={cpu.L['numbers']} blocks={(cap + gpu.per - 1) // gpu.per} ok "
              f"(mutated share {changed:.3f})")
    r5 = np.random.default_rng(5)
    kids = r5.choice(cap, size=50, replace=False)
    pars = r5.choice(cap, size=50, replace=False)
    Wrf, Hrf = cpu.get_rows_fast(kids)
    Wrr, Hrr = cpu.get_rows(kids)
    Wgf, Hgf = gpu.get_rows_fast(kids)
    Wgr, Hgr = gpu.get_rows(kids)
    if not (np.array_equal(Wrf, Wrr) and np.array_equal(Hrf, Hrr)
            and np.array_equal(Wgf, Wgr) and np.array_equal(Hgf, Hgr)):
        print("BRAIN SELFTEST FAIL rows")
        return 1
    bc, bh = cpu.get_state()
    bg0, bg1 = gpu.get_state()
    oldc = cpu.get_rows_fast(kids)
    oldg = gpu.get_rows_fast(kids)
    cpu.copy_mutate(kids, pars, key=7, rate16=6554, size=3)
    gpu.copy_mutate(kids, pars, key=7, rate16=6554, size=3)
    cpu.put_rows(kids, *oldc)
    gpu.put_rows(kids, *oldg)
    if not (np.array_equal(cpu.get_state()[0], bc) and np.array_equal(cpu.get_state()[1], bh)
            and np.array_equal(gpu.get_state()[0], bg0) and np.array_equal(gpu.get_state()[1], bg1)):
        print("BRAIN SELFTEST FAIL undo")
        return 1
    cpu.think(slots, X)  # the last gpu.think above only wrote the GPU's memories; re-sync so both match again
    mc, mg = cpu.get_memories(), gpu.get_memories()
    if not (np.array_equal(mc, mg)
            and np.array_equal(mc, cpu.get_state()[1].astype(np.int8))
            and np.array_equal(mg, gpu.get_state()[1].astype(np.int8))):
        print("BRAIN SELFTEST FAIL memories")
        return 1
    nm = np.random.default_rng(6).integers(-127, 128, size=(cap, H), dtype=np.int8)
    cpu.set_memories(nm)
    gpu.set_memories(nm)
    if not (np.array_equal(cpu.get_state()[1], nm.astype(np.int32))
            and np.array_equal(gpu.get_state()[1], nm.astype(np.int32))
            and np.array_equal(cpu.get_state()[0], bc)
            and np.array_equal(gpu.get_state()[0], bg0)):
        print("BRAIN SELFTEST FAIL memories")
        return 1
    print("BRAIN SELFTEST OK")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    raise SystemExit(selftest() if a.selftest else 0)