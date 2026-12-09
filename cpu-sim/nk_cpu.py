"""NK CPU reference sim (SPEC v0). NumPy + Pillow only."""
import math
from dataclasses import dataclass

import numpy as np


@dataclass
class Params:
    G: int = 128
    F: int = 4
    n0: int = 5000
    capacity: int = 20000
    D: float = 0.1
    decay: float = 0.001
    sun_S: float = 200.0
    sun_sigma: float = 10.0
    sun_radius: float = 30.0
    sun_omega: float = 0.01
    absorb_r: float = 0.5
    write_frac: float = 0.01
    c_basal: float = 0.01
    c_move: float = 0.05
    v_damp: float = 0.9
    taxis_gain: float = 0.5
    noise: float = 0.1
    vmax: float = 1.0
    split_at: float = 2.0
    e_death: float = 1e-6
    e_init: float = 1.0
    field_init: float = 0.01
    mut_sigma: float = 0.05

    def __post_init__(self):
        assert self.D <= 0.25, "D must be <= 0.25"


def sun_weights(G, cx, cy, sigma):
    """Gaussian of torus distance from cell centres (i+0.5, j+0.5), normalised to sum 1."""
    idx = np.arange(G) + 0.5
    dx = idx[:, None] - cx
    dy = idx[None, :] - cy
    dx = np.minimum(np.abs(dx), G - np.abs(dx))
    dy = np.minimum(np.abs(dy), G - np.abs(dy))
    w = np.exp(-(dx * dx + dy * dy) / (2.0 * sigma * sigma))
    return w / w.sum()


def diffuse(field, D):
    """One diffusion step with wrap; returns a new array, input untouched."""
    up = np.roll(field, 1, axis=1)
    down = np.roll(field, -1, axis=1)
    left = np.roll(field, 1, axis=2)
    right = np.roll(field, -1, axis=2)
    return field + D * (up + down + left + right - 4.0 * field)


def mutate(v, sigma, rng):
    """v + noise, clip >= 0, renormalise to the simplex."""
    v = v + rng.normal(0.0, sigma, v.shape[0])
    v = np.maximum(v, 0.0)
    s = v.sum()
    if s == 0.0:
        v = np.full(v.shape[0], 1.0 / v.shape[0])
    else:
        v = v / s
    return v


class World:
    def __init__(self, params, seed):
        self.params = params
        P = params
        self.rng = np.random.default_rng(seed)
        self.field = np.full((P.F, P.G, P.G), P.field_init, dtype=np.float64)
        self.px = np.zeros(P.capacity, dtype=np.float64)
        self.py = np.zeros(P.capacity, dtype=np.float64)
        self.vx = np.zeros(P.capacity, dtype=np.float64)
        self.vy = np.zeros(P.capacity, dtype=np.float64)
        self.e = np.zeros(P.capacity, dtype=np.float64)
        self.a = np.zeros((P.capacity, P.F), dtype=np.float64)
        self.w = np.zeros((P.capacity, P.F), dtype=np.float64)
        self.alive = np.zeros(P.capacity, dtype=bool)
        self.t = 0
        if P.n0 > 0:
            pos = self.rng.random((P.n0, 2)) * P.G
            self.px[:P.n0] = pos[:, 0]
            self.py[:P.n0] = pos[:, 1]
            self.e[:P.n0] = P.e_init
            self.alive[:P.n0] = True
            self.a[:P.n0] = self.rng.dirichlet(np.ones(P.F), size=P.n0)
            self.w[:P.n0] = self.rng.dirichlet(np.ones(P.F), size=P.n0)

    def total_energy(self):
        return float(self.field.sum() + self.e[self.alive].sum())

    def n_alive(self):
        return int(self.alive.sum())

    def add_particle(self, x, y, e, a, w):
        free = np.flatnonzero(~self.alive)
        if free.size == 0:
            return None
        slot = int(free[0])
        self.px[slot] = x
        self.py[slot] = y
        self.vx[slot] = 0.0
        self.vy[slot] = 0.0
        self.e[slot] = e
        self.a[slot] = np.asarray(a, dtype=np.float64)
        self.w[slot] = np.asarray(w, dtype=np.float64)
        self.alive[slot] = True
        return slot

    def step(self):
        P = self.params
        G = P.G
        F = P.F
        total_before = self.total_energy()

        # 1. SUN
        cx = G / 2.0 + P.sun_radius * math.cos(P.sun_omega * self.t)
        cy = G / 2.0 + P.sun_radius * math.sin(P.sun_omega * self.t)
        self.field[0] += P.sun_S * sun_weights(G, cx, cy, P.sun_sigma)
        sun_in = P.sun_S

        # 2. DIFFUSE
        self.field = diffuse(self.field, P.D)

        # 3. DECAY
        out = P.decay * self.field
        self.field -= out
        decay_out = float(out.sum())

        flat = self.field.ravel()
        m = self.alive
        n = int(m.sum())
        ix = np.floor(self.px[m]).astype(np.int64) % G
        iy = np.floor(self.py[m]).astype(np.int64) % G
        k = (np.arange(F)[:, None] * G * G + ix[None, :] * G + iy[None, :])

        # 4. ABSORB (no overdraw)
        vals = self.field[:, ix, iy]                       # (F, n)
        req = P.absorb_r * self.a[m].T * vals             # (F, n)
        req_sum = np.zeros(F * G * G, dtype=np.float64)
        np.add.at(req_sum, k.ravel(), req.ravel())
        avail = flat[k.ravel()]
        rs = req_sum[k.ravel()]
        scale = np.where(rs > avail, avail / np.maximum(rs, 1e-300) * (1.0 - 1e-12), 1.0)
        granted = req * scale.reshape(vals.shape)
        np.add.at(flat, k.ravel(), -granted.ravel())
        self.e[m] += granted.sum(axis=0)

        # 5. WRITE
        amount = P.write_frac * self.e[m]
        self.e[m] -= amount
        np.add.at(flat, k.ravel(), (self.w[m].T * amount[None, :]).ravel())

        # 6. MOVE + PAY
        f0 = self.field[0]
        gx = (np.roll(f0, -1, axis=0) - np.roll(f0, 1, axis=0)) / 2.0
        gy = (np.roll(f0, -1, axis=1) - np.roll(f0, 1, axis=1)) / 2.0
        vx = P.v_damp * self.vx[m] + P.taxis_gain * gx[ix, iy] + P.noise * self.rng.normal(size=n)
        vy = P.v_damp * self.vy[m] + P.taxis_gain * gy[ix, iy] + P.noise * self.rng.normal(size=n)
        speed = np.sqrt(vx * vx + vy * vy)
        with np.errstate(divide="ignore", invalid="ignore"):
            cap = np.where(speed > P.vmax, P.vmax / np.maximum(speed, 1e-300), 1.0)
        vx *= cap
        vy *= cap
        self.vx[m] = vx
        self.vy[m] = vy
        px_new = (self.px[m] + vx) % G
        px_new[px_new >= G] = 0.0
        self.px[m] = px_new
        py_new = (self.py[m] + vy) % G
        py_new[py_new >= G] = 0.0
        self.py[m] = py_new
        cost = P.c_basal + P.c_move * (vx * vx + vy * vy)
        paid = np.minimum(cost, self.e[m])
        self.e[m] -= paid
        metabolism_out = float(paid.sum())

        # 7. DEATH (cell = current, post-move position)
        dm = self.alive & (self.e < P.e_death)
        didx = np.flatnonzero(dm)
        if didx.size:
            dix = np.floor(self.px[didx]).astype(np.int64) % G
            diy = np.floor(self.py[didx]).astype(np.int64) % G
            kd = G * G + dix * G + diy  # channel 1
            np.add.at(flat, kd, self.e[didx])
            self.e[didx] = 0.0
            self.alive[didx] = False

        # 8. SPLIT (ascending index; child takes lowest free slot)
        splitters = np.flatnonzero(self.alive & (self.e >= P.split_at))
        for i in splitters:
            free = np.flatnonzero(~self.alive)
            if free.size == 0:
                break
            j = int(free[0])
            child_e = self.e[i] * 0.5
            self.e[i] -= child_e
            self.e[j] = child_e
            self.px[j] = (self.px[i] + self.rng.normal(scale=0.5)) % G
            self.py[j] = (self.py[i] + self.rng.normal(scale=0.5)) % G
            self.vx[j] = 0.0
            self.vy[j] = 0.0
            self.a[j] = mutate(self.a[i], P.mut_sigma, self.rng)
            self.w[j] = mutate(self.w[i], P.mut_sigma, self.rng)
            self.alive[j] = True

        # 9. TICK + LEDGER
        self.t += 1
        total_after = self.total_energy()
        return {
            "t": self.t,
            "total_before": total_before,
            "sun_in": sun_in,
            "decay_out": decay_out,
            "metabolism_out": metabolism_out,
            "total_after": total_after,
            "error": total_after - (total_before + sun_in - decay_out - metabolism_out),
        }


def save_png(world, path):
    from PIL import Image

    G = world.params.G
    img = np.zeros((G, G, 3), dtype=np.uint8)
    for ch in range(3):
        f = world.field[ch]
        p99 = np.percentile(f, 99)
        if p99 > 0.0:
            img[:, :, ch] = np.clip(f.T / p99 * 255.0, 0, 255).astype(np.uint8)
    if world.alive.any():
        ax = np.floor(world.px[world.alive]).astype(int)
        ay = np.floor(world.py[world.alive]).astype(int)
        img[ay, ax] = 255
    Image.fromarray(img).save(path)
