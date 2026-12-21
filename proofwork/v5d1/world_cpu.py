# world_cpu.py -- integer CPU answer key + shared helpers for SPEC-M4-particles-gpu.md.
# numpy + math only. Hash/energy math in np.uint64; motion math in np.int64.
# Particles stored as ONE uint32 array, shape (NROWS, capacity).
import math
from dataclasses import dataclass

import numpy as np

import field_cpu as fc

M = 0xFFFFFFFF


# ---------------------------------------------------------------- section 2: parameters

@dataclass
class WorldParams:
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
    n0: int = 5000
    capacity: int = 20000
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
    mut_sigma: float = 0.05
    split_sigma: float = 0.5

    def __post_init__(self):
        self.ar16 = round(self.absorb_r * 65536)
        assert 0 <= self.ar16 <= 65536
        self.wf16 = round(self.write_frac * 65536)
        assert 0 <= self.wf16 <= 65536
        self.tg16 = round(self.taxis_gain * 65536)
        assert 0 <= self.tg16 < 2 ** 24
        self.vd16 = round(self.v_damp * 65536)
        assert 0 <= self.vd16 <= 65536
        self.n16 = round(self.noise * 65536)
        assert 0 <= self.n16 < 2 ** 24
        self.vmax16 = round(self.vmax * 65536)
        assert 1 <= self.vmax16 <= 2 ** 20
        self.cm16 = round(self.c_move * 65536)
        assert 0 <= self.cm16 < 2 ** 20
        self.cb_q = round(self.c_basal * self.Q)
        self.death_q = max(1, round(self.e_death * self.Q))
        self.split_q = round(self.split_at * self.Q)
        self.e_init_q = round(self.e_init * self.Q)
        assert 0 <= self.cb_q < 2 ** 32
        assert 2 <= self.split_q < 2 ** 32
        assert 0 <= self.e_init_q < 2 ** 32
        self.ms16 = round(self.mut_sigma * 65536)
        self.so16 = round(self.split_sigma * 65536)
        assert 0 <= self.ms16 < 2 ** 24
        assert 0 <= self.so16 < 2 ** 24
        self.L = self.G * 65536
        self.NROWS = 6 + 3 * self.F
        assert self.Q == 2 ** 20
        assert 2 <= self.F <= 64
        assert 1 <= self.G <= 4096
        assert 1 <= self.capacity <= 16000000
        assert 0 <= self.n0 <= self.capacity

    def field_params(self):
        return fc.FieldParams(G=self.G, F=self.F, Q=self.Q, D=self.D, decay=self.decay,
                               sun_S=self.sun_S, sun_sigma=self.sun_sigma,
                               sun_radius=self.sun_radius, sun_omega=self.sun_omega,
                               sun_phases=self.sun_phases, field_init=self.field_init,
                               seed=self.seed)


ROW_PX = 0
ROW_PY = 1
ROW_VX = 2
ROW_VY = 3
ROW_E = 4
ROW_ALIVE = 5
ROW_A = 6


def row_w(F):
    return 6 + F


def row_gr(F):
    return 6 + 2 * F


# ---------------------------------------------------------------- section 3: helpers

def hash3(slots, key, stream):
    sub = int(fc.pcg(np.array([(int(key) ^ int(stream)) & M]))[0])
    return fc.pcg(np.asarray(slots).astype(np.uint64) ^ np.uint64(sub))


def gauss(slots, key, stream):
    a = hash3(slots, key, stream).astype(np.int64)
    b = hash3(slots, key, stream + 1).astype(np.int64)
    s = (a & 0xFFFF) + (a >> 16) + (b & 0xFFFF) + (b >> 16)
    return ((s - 131070) * 1774) >> 10


def isqrt64(x):
    x = np.asarray(x)
    r = np.floor(np.sqrt(x.astype(np.float64))).astype(np.int64)
    prev = r.copy()
    while True:
        r = np.where(r * r > x, r - 1, r)
        r = np.where((r + 1) * (r + 1) <= x, r + 1, r)
        if np.array_equal(r, prev):
            break
        prev = r
    return r


def renorm16(x):
    x = np.asarray(x).astype(np.int64)
    F, n = x.shape
    S = x.sum(axis=0)
    y = (x * 65536) // np.maximum(S, 1)
    deficit = 65536 - y.sum(axis=0)
    m = np.argmax(x, axis=0)  # first max
    y[m, np.arange(n)] += deficit
    for col in np.flatnonzero(S == 0):
        y[:, col] = 65536 // F
        y[0, col] += 65536 - F * (65536 // F)
    return y


def mutate16(v, slots, key, base, ms16):
    F, n = v.shape
    noise = np.empty((F, n), dtype=np.int64)
    for c in range(F):
        noise[c] = (gauss(slots, key, base + 2 * c) * np.int64(ms16)) >> 16
    return renorm16(np.maximum(v.astype(np.int64) + noise, 0))


def blank_parts(p):
    return np.zeros((p.NROWS, p.capacity), np.uint32)


def put_particle(parts, p, slot, x, y, e, a, w, vx=0, vy=0):
    F = p.F
    ROW_W, ROW_GR = row_w(F), row_gr(F)
    parts[ROW_PX, slot] = np.uint32(x)
    parts[ROW_PY, slot] = np.uint32(y)
    parts[ROW_VX, slot] = np.int32(vx).view(np.uint32)
    parts[ROW_VY, slot] = np.int32(vy).view(np.uint32)
    parts[ROW_E, slot] = np.uint32(e)
    parts[ROW_ALIVE, slot] = np.uint32(1)
    parts[ROW_A:ROW_A + F, slot] = np.asarray(a, dtype=np.uint32)
    parts[ROW_W:ROW_W + F, slot] = np.asarray(w, dtype=np.uint32)
    parts[ROW_GR:ROW_GR + F, slot] = 0


def make_initial_parts(p):
    parts = blank_parts(p)
    n0 = p.n0
    kinit = fc.step_key(p.seed, M)  # t = 2**32-1 is never a real step
    s = np.arange(n0)
    L = np.uint64(p.L)
    F = p.F
    ROW_W, ROW_GR = row_w(F), row_gr(F)
    parts[ROW_PX, :n0] = (hash3(s, kinit, 1001) % L).astype(np.uint32)
    parts[ROW_PY, :n0] = (hash3(s, kinit, 1002) % L).astype(np.uint32)
    parts[ROW_E, :n0] = np.uint32(p.e_init_q)
    parts[ROW_ALIVE, :n0] = np.uint32(1)
    a = np.stack([(hash3(s, kinit, 1100 + c) & 0xFFFF) + 1 for c in range(F)])
    parts[ROW_A:ROW_A + F, :n0] = renorm16(a).astype(np.uint32)
    w = np.stack([(hash3(s, kinit, 1200 + c) & 0xFFFF) + 1 for c in range(F)])
    parts[ROW_W:ROW_W + F, :n0] = renorm16(w).astype(np.uint32)
    # vx = vy = 0, gr = 0 already from blank_parts
    return parts


# ---------------------------------------------------------------- section 5: CpuWorld

class CpuWorld:
    def __init__(self, p):
        self.p = p
        self.t = 0
        self.fld = fc.CpuField(p.field_params())
        self._total = 0
        self.reset()

    def reset(self):
        self.fld.reset()
        self.parts = make_initial_parts(self.p)
        self.t = 0
        self._total = self._kept_total()

    def _kept_total(self):
        a = self.parts[ROW_ALIVE] == 1
        return (int(self.fld.field.sum(dtype=np.uint64))
                + int(self.parts[ROW_E][a].sum(dtype=np.uint64)))

    def set_parts(self, arr):
        self.parts = np.array(arr, dtype=np.uint32, copy=True)
        self._total = self._kept_total()

    def get_parts(self):
        return self.parts.copy()

    def set_field(self, arr):
        self.fld.set_field(arr)
        self._total = self._kept_total()

    def get_field(self):
        return self.fld.get_field()

    def total(self):
        return self._total

    def n_alive(self):
        return int(np.count_nonzero(self.parts[ROW_ALIVE] == 1))

    def step(self):
        p = self.p
        F, G, L = p.F, p.G, p.L
        ROW_W, ROW_GR = row_w(F), row_gr(F)
        GG = G * G
        total_before = self._total

        # ---- steps 1-3: FIELD (sun, diffuse, decay)
        Lf = self.fld.step()
        t = Lf["t"]
        key = fc.step_key(p.seed, t)
        self.t = t + 1
        overflow = bool(Lf["overflow"])

        ff = self.fld.field.astype(np.uint64).ravel()  # index c*G*G + x*G + y

        alive = self.parts[ROW_ALIVE] == 1
        idx = np.flatnonzero(alive)  # ascending, alive slots only
        px = self.parts[ROW_PX, idx].astype(np.int64)
        py = self.parts[ROW_PY, idx].astype(np.int64)
        cell = (px >> 16) * G + (py >> 16)
        cs = np.arange(F, dtype=np.int64)
        k = cs[:, None] * GG + cell[None, :]  # (F, n)

        # ---- step 4: ABSORB
        e = self.parts[ROW_E, idx].astype(np.uint64)
        a = self.parts[ROW_A:ROW_A + F][:, idx].astype(np.uint64)
        fv = ff[k]
        req = (fv * (a * np.uint64(p.ar16))) >> np.uint64(32)
        demand = np.zeros(F * GG, dtype=np.uint64)
        np.add.at(demand, k.ravel(), req.ravel())
        D = demand[k]
        gr = np.where(D <= fv, req, (req * fv) // np.maximum(D, 1))
        self.parts[ROW_GR:ROW_GR + F][:, idx] = gr.astype(np.uint32)
        gr_sum = gr.sum(axis=0)
        e_new = e + gr_sum
        if bool((e_new > M).any()):
            overflow = True
        e = e_new & np.uint64(M)
        absorbed = int(gr.sum())
        np.subtract.at(ff, k.ravel(), gr.ravel())

        # ---- step 5: WRITE
        amount = (e * np.uint64(p.wf16)) >> np.uint64(16)
        w = self.parts[ROW_W:ROW_W + F][:, idx].astype(np.uint64)
        wr = (amount[None, :] * w) >> np.uint64(16)
        e = e - wr.sum(axis=0)
        self.parts[ROW_E, idx] = e.astype(np.uint32)
        np.add.at(ff, k.ravel(), wr.ravel())
        written = int(wr.sum())
        if int(ff.max()) > M:
            overflow = True
        ff &= np.uint64(M)

        # ---- step 6: MOVE + PAY
        f0 = ff[:GG].reshape(G, G).astype(np.int64)
        cx = px >> 16
        cy = py >> 16
        xm = (cx - 1) % G
        xp = (cx + 1) % G
        ym = (cy - 1) % G
        yp = (cy + 1) % G
        vx = self.parts[ROW_VX, idx].view(np.int32).astype(np.int64)
        vy = self.parts[ROW_VY, idx].view(np.int32).astype(np.int64)
        tx = ((f0[xp, cy] - f0[xm, cy]) * p.tg16) >> 21
        ty = ((f0[cx, yp] - f0[cx, ym]) * p.tg16) >> 21
        vx1 = ((vx * p.vd16) >> 16) + tx + ((gauss(idx, key, 1) * p.n16) >> 16)
        vy1 = ((vy * p.vd16) >> 16) + ty + ((gauss(idx, key, 3) * p.n16) >> 16)
        vx1 = np.clip(vx1, -(2 ** 30), 2 ** 30)
        vy1 = np.clip(vy1, -(2 ** 30), 2 ** 30)
        s2 = vx1 * vx1 + vy1 * vy1
        over = s2 > p.vmax16 * p.vmax16
        s = isqrt64(s2)
        ax = np.abs(vx1)
        ay = np.abs(vy1)
        vx1 = np.where(over, np.sign(vx1) * ((ax * p.vmax16) // np.maximum(s, 1)), vx1)
        vy1 = np.where(over, np.sign(vy1) * ((ay * p.vmax16) // np.maximum(s, 1)), vy1)
        self.parts[ROW_VX, idx] = vx1.astype(np.int32).view(np.uint32)
        self.parts[ROW_VY, idx] = vy1.astype(np.int32).view(np.uint32)
        px = np.mod(px + vx1, L)
        py = np.mod(py + vy1, L)
        self.parts[ROW_PX, idx] = px.astype(np.uint32)
        self.parts[ROW_PY, idx] = py.astype(np.uint32)
        s2c = vx1 * vx1 + vy1 * vy1  # FINAL velocities
        cost = p.cb_q + ((s2c * p.cm16) >> 28)
        paid = np.minimum(cost.astype(np.uint64), e)
        e = e - paid
        self.parts[ROW_E, idx] = e.astype(np.uint32)
        metabolism_out = int(paid.sum())

        # ---- step 7: DEATH
        dq = np.uint64(p.death_q)
        dying = e < dq
        ed = e[dying]
        ncell = ((px >> 16) * G + (py >> 16))[dying]  # NEW position
        np.add.at(ff, GG + ncell, ed)
        detritus = int(ed.sum())
        deaths = int(dying.sum())
        self.parts[ROW_E, idx[dying]] = 0
        self.parts[ROW_ALIVE, idx[dying]] = 0
        if int(ff.max()) > M:
            overflow = True
        ff &= np.uint64(M)
        self.fld.set_field(ff.reshape(F, G, G).astype(np.uint32))

        # ---- step 8: SPLIT FLAGS (all slots)
        alive2 = self.parts[ROW_ALIVE] == 1
        e_all = self.parts[ROW_E].astype(np.uint64)
        spl = np.flatnonzero(alive2 & (e_all >= np.uint64(p.split_q)))
        free = np.flatnonzero(~alive2)
        n_split = spl.size
        n_free = free.size
        nb = min(n_split, n_free)

        # ---- step 9: BIRTHS
        births = nb
        if nb > 0:
            i = spl[:nb]
            j = free[:nb]
            ei = e_all[i]
            ce = ei >> np.uint64(1)
            ei_new = ei - ce
            px_i = self.parts[ROW_PX, i].astype(np.int64)
            py_i = self.parts[ROW_PY, i].astype(np.int64)
            ox = (gauss(i, key, 5) * np.int64(p.so16)) >> 16
            oy = (gauss(i, key, 7) * np.int64(p.so16)) >> 16
            nx = np.mod(px_i + ox, L)
            ny = np.mod(py_i + oy, L)
            a_i = self.parts[ROW_A:ROW_A + F][:, i].astype(np.int64)
            w_i = self.parts[ROW_W:ROW_W + F][:, i].astype(np.int64)
            a_new = mutate16(a_i, i, key, 16, p.ms16)
            w_new = mutate16(w_i, i, key, 144, p.ms16)
            self.parts[ROW_E, i] = ei_new.astype(np.uint32)
            self.parts[ROW_E, j] = ce.astype(np.uint32)
            self.parts[ROW_ALIVE, j] = np.uint32(1)
            self.parts[ROW_VX, j] = np.uint32(0)
            self.parts[ROW_VY, j] = np.uint32(0)
            self.parts[ROW_PX, j] = nx.astype(np.uint32)
            self.parts[ROW_PY, j] = ny.astype(np.uint32)
            self.parts[ROW_A:ROW_A + F][:, j] = a_new.astype(np.uint32)
            self.parts[ROW_W:ROW_W + F][:, j] = w_new.astype(np.uint32)
            # gr[:, j] unchanged

        # ---- step 10: TOTALS
        field_sum = int(self.fld.field.sum(dtype=np.uint64))
        a3 = self.parts[ROW_ALIVE] == 1
        parts_sum = int(self.parts[ROW_E][a3].sum(dtype=np.uint64))
        n_alive = int(a3.sum())
        total_after = field_sum + parts_sum
        self._total = total_after

        return {
            "t": t,
            "total_before": total_before,
            "sun_in": Lf["sun_in"],
            "decay_out": Lf["decay_out"],
            "metabolism_out": metabolism_out,
            "total_after": total_after,
            "error": total_after - (total_before + Lf["sun_in"] - Lf["decay_out"]
                                    - metabolism_out),
            "overflow": overflow,
            "absorbed": absorbed,
            "written": written,
            "detritus": detritus,
            "births": births,
            "deaths": deaths,
            "n_alive": n_alive,
        }
