# field_cpu.py -- integer CPU answer key + shared helpers for SPEC-M3-field-gpu.md.
# numpy + math only. Hash/energy math in np.uint64; field stored as np.uint32.
import math
from dataclasses import dataclass

import numpy as np

M = 0xFFFFFFFF


# ---------------------------------------------------------------- section 3: helpers

def pcg(v):
    """PCG hash (Jarzynski & Olano 2020). Bit-identical to field.wgsl pcg().
    v: numpy integer array (any dtype). Returns np.uint64 array, values < 2**32."""
    v = np.asarray(v).astype(np.uint64) & np.uint64(M)
    s = (v * np.uint64(747796405) + np.uint64(2891336453)) & np.uint64(M)
    w = (((s >> ((s >> np.uint64(28)) + np.uint64(4))) ^ s)
         * np.uint64(277803737)) & np.uint64(M)
    return ((w >> np.uint64(22)) ^ w) & np.uint64(M)


def step_key(seed, t):
    """Per-step random key, Python int."""
    k0 = pcg(np.array([seed]))[0]
    return int(pcg(np.array([(t ^ int(k0)) & M]))[0])


def sun_cell(p, t):
    """Sun cell + sub-cell phase. Returns (ix0, iy0, phase) Python ints."""
    cx = (p.G / 2 + p.sun_radius * math.cos(p.sun_omega * t)) % p.G
    cy = (p.G / 2 + p.sun_radius * math.sin(p.sun_omega * t)) % p.G
    qx = math.floor(cx * p.P) % (p.G * p.P)
    qy = math.floor(cy * p.P) % (p.G * p.P)
    ix0 = qx // p.P
    iy0 = qy // p.P
    phase = (qx % p.P) * p.P + (qy % p.P)
    return int(ix0), int(iy0), int(phase)


def make_stamps(p):
    """Integer sun stamps. Returns np.uint32 array, shape (P*P, W, W); each sums to S_q."""
    P = p.P
    W = p.W
    R = p.R
    S_q = p.S_q
    stamps = np.zeros((P * P, W, W), dtype=np.uint32)
    a = np.arange(W) - R
    for phx in range(P):
        for phy in range(P):
            ddx = a + 0.5 - (phx + 0.5) / P          # varies along axis 0
            ddy = a + 0.5 - (phy + 0.5) / P          # varies along axis 1
            w = np.exp(-(ddx[:, None] ** 2 + ddy[None, :] ** 2) / (2 * p.sun_sigma ** 2))
            target = S_q * w / w.sum()
            base = np.floor(target).astype(np.int64)
            rest = S_q - int(base.sum())
            frac = (target - base).ravel()
            order = np.argsort(-frac, kind="stable")
            flat = base.ravel()
            flat[order[:rest]] += 1
            stamps[phx * P + phy] = flat.reshape(W, W)
    return stamps


# ---------------------------------------------------------------- section 2: parameters

@dataclass
class FieldParams:
    G: int = 128
    F: int = 4
    Q: int = 2 ** 20
    D: float = 0.1
    decay: float = 0.001
    sun_S: float = 200.0
    sun_sigma: float = 10.0
    sun_radius: float = 30.0
    sun_omega: float = 0.01
    sun_phases: int = 8
    field_init: float = 0.01
    seed: int = 1

    def __post_init__(self):
        self.d16 = round(self.D * 65536)
        assert 0 <= 4 * self.d16 <= 65536
        self.dk = round(self.decay * 2 ** 32)
        assert 0 <= self.dk < 2 ** 31
        self.S_q = round(self.sun_S * self.Q)
        assert 0 <= self.S_q < 2 ** 32
        self.R = math.ceil(3 * self.sun_sigma)
        self.W = 2 * self.R + 1
        assert self.W <= self.G
        self.P = self.sun_phases
        self.init_q = round(self.field_init * self.Q)


# ---------------------------------------------------------------- section 5: CpuField

class CpuField:
    def __init__(self, p):
        self.p = p
        self.stamps = make_stamps(p)
        self.t = 0
        self.reset()

    def reset(self):
        p = self.p
        self.field = np.full((p.F, p.G, p.G), p.init_q, dtype=np.uint32)
        self.t = 0

    def set_field(self, arr):
        self.field = np.array(arr, dtype=np.uint32, copy=True)

    def get_field(self):
        return self.field.copy()

    def total(self):
        return int(self.field.sum(dtype=np.uint64))

    def step(self):
        p = self.p
        t = self.t
        total_before = self.total()
        key = step_key(p.seed, t)
        overflow = False
        R, W, G = p.R, p.W, p.G

        # 1. SUN
        ix0, iy0, phase = sun_cell(p, t)
        xs = (ix0 - R + np.arange(W)) % G
        ys = (iy0 - R + np.arange(W)) % G
        f0 = self.field[0].astype(np.uint64)
        f0[np.ix_(xs, ys)] += self.stamps[phase].astype(np.uint64)
        sun_in = int(self.stamps[phase].sum())
        if int(f0.max()) > M:
            overflow = True
        f0 &= np.uint64(M)
        self.field[0] = f0.astype(np.uint32)

        # 2. DIFFUSE (every channel, torus)
        f = self.field.astype(np.uint64)
        q = (f * np.uint64(p.d16)) >> np.uint64(16)
        new = (f - np.uint64(4) * q
               + np.roll(q, 1, axis=1) + np.roll(q, -1, axis=1)
               + np.roll(q, 1, axis=2) + np.roll(q, -1, axis=2))
        if int(new.max()) > M:
            overflow = True
        new &= np.uint64(M)

        # 3. DECAY (stochastic rounding)
        i = np.arange(p.F * p.G * p.G, dtype=np.uint64).reshape(p.F, p.G, p.G)
        r = pcg(i ^ np.uint64(key))
        out = (new * np.uint64(p.dk) + r) >> np.uint64(32)
        self.field = (new - out).astype(np.uint32)
        decay_out = int(out.sum())

        total_after = self.total()
        error = total_after - (total_before + sun_in - decay_out)
        self.t = t + 1

        return {
            "t": t,
            "total_before": total_before,
            "sun_in": sun_in,
            "decay_out": decay_out,
            "total_after": total_after,
            "error": error,
            "overflow": overflow,
        }
