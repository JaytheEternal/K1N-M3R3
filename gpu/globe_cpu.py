# globe_cpu.py -- integer CPU answer key for the cube-sphere globe (SPEC-G1-globe.md).
# numpy + math only. Hash/energy math in np.uint64; velocity/position/gauss/sun in np.int64.
# Creatures: ONE uint32 array, shape (NROWS, capacity). Field: uint32, shape (F, S).
import math
import dataclasses
from dataclasses import dataclass

import numpy as np

import field_cpu as fc
import world_cpu as wc
import globe_geom as gg
import brain
import clouds
import spacing

M = 0xFFFFFFFF
BRAIN_KEY = 0x0B4A1E5   # randomness key for the first creatures' brains (spec v0.5 D5)


# ---------------------------------------------------------------- section 2: parameters

@dataclass
class GlobeParams:
    N: int = 320
    F: int = 4
    Q: int = 2 ** 20
    D: float = 0.1
    decay: float = 0.001
    sun_total: float = 4000.0
    sun_beam: int = 1
    day_steps: int = 4300
    tilt_deg: float = 0.0
    year_days: int = 12
    field_init: float = 0.01
    seed: int = 1
    n0: int = 300000
    capacity: int = 400000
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
    brains: int = 0           # spec v0.5: 1 = every creature has a brain (0 = the v0.4 sim, bit for bit)
    brain_H: int = 64         # hidden neurons (= memory); 64 -> 8,776 numbers per brain
    brain_rate16: int = 655   # chance per number to change at a birth, out of 65536 (~1%)
    brain_size: int = 4       # largest change of one number at a birth
    brain_push: float = 0.25  # strongest brain push (output 127), squares per step
    brain_gain: int = 0       # spec v0.6 F1: size-fair wiring of NEW random brains (hundredths of loop gain); 0 = off
    brain_senses: int = 0     # spec v0.6 C1: senses ladder stage: 0 = S0 (random number only), 1 = S1 (+ food slope)
                              # spec LS1 B1: 2 = S1 with a random sign per creature, step and axis (scrambled control)
    brain_noise: int = 127    # spec LS1 B2: size of the slot-0 random number, 0..127 (127 = today)
    brain_round: int = 0      # spec LS1 B3: 0 = activations floor (today), 1 = round to nearest
    brain_const: int = 0      # spec LS1 B4: constant input in slot 3, 0..127 (0 = today)
    sense_shift: int = 10     # spec LS1 B5: slope sense = |d| >> sense_shift (10 = today)
    brain_table: str = ""     # spec FP1 S1: sense rows (gpu/senses.py); "" = rows from the four knobs above (today)
    brain_v2: int = 0        # spec BV2 v2: 1 = brain v2 (GpuBrainsV2: I 64, HMAX 32, O 16); needs brains 1 (brain_H is then unused)
    brain_scramble: int = 0  # spec BV2 v2 V6: 1 = the scrambled-senses control arm (needs brain_v2 1)
    brain_pull: int = 0     # consult 22: 1 = keep the food-slope pull, ignore the brain push (needs brains 1)
    brain_nogate: int = 0   # consult 22: 1 = split at split_q whatever brain output 2 says (needs brains 1)
    brain_walk: int = 0     # consult 23: 1 = fixed random heading per creature, 2 = fresh heading every step, instead of the
                            # brain push (needs brains 1, bp_on 1); headings are not saved (a loaded world draws new ones)
    brain_walk_q: int = 0   # consult 23: size of that push, 1/65536 square per step
    brain_h0: int = 16       # spec BV2 v2: founders' width (V11), 4..32 step 4
    brain_leak: int = 0      # spec BV2 v2: leak 0..7
    brain_rmul: int = 0      # spec BV2 v2: reflex multiplier, >= 0
    brain_r0: int = 64       # spec BV2 v2: reflex founder range 1..127
    brain_jump16: int = 0    # spec BV2 v2: big-jump draws per birth = birth_count(jump16) (655 -> 28)
    brain_jump: int = 32     # spec BV2 v2: largest big jump
    brain_grow16: int = 0    # spec BV2 v2: V11 size step chance each way, 0..65536 (0 = fixed width)
    brain_bc16: int = 0      # spec BV2 v2: V11 upkeep: a 4-unit block costs (cb_q * bc16) >> 16 per step; 0..16384
    energy_cap: float = 0.0   # spec FP1 E1 (D10): most energy a creature holds, x split_at (0 = no cap = today)
    forests: int = 0           # spec FC: 1 = forests on (gpu/forest_world.py); 0 = today
    forest_share: float = 0.5  # spec FC (D2): share of the sunlight a forest square banks in its tree store
    forest_spinup: float = 0.0 # spec FC (F5): days of forest-only growth before step 0
    forest_store_max: int = 1 << 30  # spec FC v2: a tree store is full at this (sunlight then stays on the ground)
    chem_k: int = 0            # spec CH1: chemistry force strength (0 = off = today)
    chem_scale: int = 64       # spec CH1: relative-slope scale (rel_sense)
    chem_floor: int = 1024     # spec CH1: relative-slope floor (rel_sense)
    chem_preset: int = 0       # spec CH1: 0 none, 1 A+B founders, 2 all A, 3 all B
    chem_preset_gain: int = 64 # spec CH1: preset gain size G
    chem_scramble: int = 0     # spec CH1b: 1 = chem push gets a random sign per creature, step and axis (control)
    poison_f16: int = 0        # spec PZ: share of an absorbed poisonous quantum destroyed, /65536 (0 = off = today)
    tox_on: int = 0            # spec SA: 1 = channel 3 is TOXIN (M1-M5); 0 = today
    tox_hz16: int = 0          # spec SA M2: toxin harm strength /65536 (0 with tox_on 1 = harmless toxin)
    tox_mk16: int = 0          # spec SA M4: extra energy per toxin quantum written /65536 (65536 = 1 extra per 1)
    tox_tc16: int = 0          # spec SA M5: running cost of FULL tolerance as a share of the basal cost /65536
    chem_mut16: int = 0        # spec SA M6: chance per chemistry gene byte to change at a birth /65536 (0 = today)
    chem_size: int = 0         # spec SA M6: largest step of a changed byte
    chem_jump16: int = 0       # spec SA M6: chance per byte to be redrawn at a birth /65536
    sun_split16: int = 0       # spec BP-1 B0: share of sunlight (and forest capture + fruit) put on ch2 /65536
    bp_on: int = 0             # spec BP-1 B1: 1 = waste kind from the diet (eat ch i, write ch i+1); 0 = today
    bp_link: int = 1           # spec BP-1 B1: 1 = linked; 0 = UNLINKED (write shares from the write recipe)
    bp_hz16: int = 0           # spec BP-1 B3: harm strength /65536 (0 = harmless)
    bp_noimm: int = 0          # spec BP-1 NO-IMMUN arm: 1 = immunity forced 0
    clouds: int = 0            # spec CLOUDS: 0 = off (today's world), 1 = drifting, 2 = frozen
    cloud_seed: int = 0        # spec CLOUDS: the dice of the cloud table (0..2**32-1)
    cloud_strength16: int = 0  # spec CLOUDS: the sun's strength with clouds /65536 (0..16*65536)
    luck: int = 0              # spec CLOUDS: extra dice key for everything after the decay (0..2**32-1)
    # The new trees (tree_ref.py). Everything below counts only with tree_rules 1; energy is in u (half an average square's light in a day).
    tree_rules: int = 0             # 0 = today's trees, 1 = trees that inherit height, fruit and seeds; chosen when a world starts (needs forests 1)
    tree_ground_shade: int = 1      # 1 = a tree also takes half the light of the open ground in its shadow; a switch
    tree_k: float = 0.186109        # price: wood of a tree = k * height^2. k, e0 and q0 belong together
    tree_e0: float = 1.016091       # usual light of a tree in a day
    tree_q0: float = 1.074          # usual seeds of a tree
    tree_through: float = 0.5       # share of the light a shaded tree still gets
    tree_living: float = 0.8        # living costs a day, as a share of the wood
    tree_night: float = 0.75        # days of living costs a tree keeps in store
    tree_soil_grow: float = 0.8     # no seedling below this soil
    tree_soil_die: float = 0.3      # trees may die below this soil
    tree_p_die: float = 0.02        # chance to die there, per tick of 43 steps
    tree_soil_use: float = 0.0025   # share of the soil a tree uses up per tick
    tree_soil_half: int = 1         # 1 = half of that goes with the light the tree has had lately, 0 = the same for every tree
    tree_spread: float = 0.08       # chance of a seedling on the best ground with plenty of seeds around, per tick
    tree_sprout: float = 1e-6       # chance of a rare sprout without a parent, per tick
    tree_noise: float = 0.05        # size of a change at birth, in squares of height (the traits from 0 to 1: a sixth)
    tree_seed_half: float = 1.0     # days in which half the seeds fail
    tree_seed_take: float = 1 / 64  # share of its parent's seeds that a sprouting seed takes along as energy (at most 0.25)
    tree_heap_half: float = 1.0     # days in which half of a heap of dead wood and failed seeds rots
    tree_settle: float = 800.0      # days the forest grows alone before step 0 (recipe.new). From planets of N 64: a start value for bigger ones
    tree_every: int = 5             # ticks between two looks at light, costs, growth and shadows

    def __post_init__(self):
        assert self.brain_senses in (0, 1, 2), "brain_senses must be 0, 1 or 2"
        assert 0 <= self.brain_noise <= 127, "brain_noise must be 0..127"
        assert self.brain_round in (0, 1), "brain_round must be 0 or 1"
        assert 0 <= self.brain_const <= 127, "brain_const must be 0..127"
        assert 0 <= self.sense_shift <= 30, "sense_shift must be 0..30"
        wp = wc.WorldParams(G=self.N, F=self.F, Q=self.Q, n0=self.n0,
                            capacity=self.capacity, absorb_r=self.absorb_r,
                            write_frac=self.write_frac, c_basal=self.c_basal,
                            c_move=self.c_move, v_damp=self.v_damp,
                            taxis_gain=self.taxis_gain, noise=self.noise,
                            vmax=self.vmax, split_at=self.split_at,
                            e_death=self.e_death, e_init=self.e_init,
                            mut_sigma=self.mut_sigma, split_sigma=self.split_sigma)
        self.ar16 = wp.ar16
        self.wf16 = wp.wf16
        self.tg16 = wp.tg16
        self.vd16 = wp.vd16
        self.n16 = wp.n16
        self.vmax16 = wp.vmax16
        self.cm16 = wp.cm16
        self.cb_q = wp.cb_q
        self.death_q = wp.death_q
        self.split_q = wp.split_q
        self.e_init_q = wp.e_init_q
        self.ms16 = wp.ms16
        self.so16 = wp.so16
        self.d16 = round(self.D * 65536)
        assert 0 <= 4 * self.d16 <= 65536
        self.dk = round(self.decay * 2 ** 32)
        assert 0 <= self.dk < 2 ** 31
        self.S = 6 * self.N * self.N
        self.L = self.N * 65536
        self.NROWS = 7 + 3 * self.F
        assert self.Q == 2 ** 20
        assert 2 <= self.N <= 2048
        assert 2 <= self.F <= 64
        assert 1 <= self.sun_beam <= 256
        assert self.day_steps >= 1
        assert self.year_days >= 1
        assert 0.0 <= self.tilt_deg <= 45.0
        assert self.sun_total >= 0.0
        assert self.forests in (0, 1)
        assert 0.0 <= self.forest_share <= 1.0
        assert self.forest_spinup >= 0.0
        assert 1 <= self.forest_store_max <= 2 ** 31
        assert 0 <= self.chem_k <= 2 ** 24
        assert 1 <= self.chem_scale <= 65535
        assert 1 <= self.chem_floor <= 2 ** 31
        assert self.chem_preset in (0, 1, 2, 3)
        assert 1 <= self.chem_preset_gain <= 127
        assert self.chem_scramble in (0, 1)
        assert 0 <= self.poison_f16 <= 65536
        assert self.tox_on in (0, 1)
        assert 0 <= self.tox_hz16 <= 65536 and 0 <= self.tox_mk16 <= 262144 and 0 <= self.tox_tc16 <= 65536
        assert 0 <= self.chem_mut16 <= 65536 and 0 <= self.chem_size <= 127 and 0 <= self.chem_jump16 <= 65536
        if self.tox_on:
            assert self.F == 4 and self.poison_f16 == 0, "tox_on needs F == 4 and poison_f16 0"
        assert 0 <= self.sun_split16 <= 65536 and 0 <= self.bp_hz16 <= 65536
        assert self.bp_on in (0, 1) and self.bp_link in (0, 1) and self.bp_noimm in (0, 1)
        assert self.clouds in (0, 1, 2), "clouds must be 0, 1 or 2"
        assert 0 <= self.cloud_seed < 2 ** 32, "cloud_seed must be 0..2**32-1"
        assert 0 <= self.luck < 2 ** 32, "luck must be 0..2**32-1"
        assert 0 <= self.cloud_strength16 <= 16 * 65536, "cloud_strength16 must be 0..16*65536"
        if self.sun_split16:
            assert self.F == 4, "sun_split16 needs F == 4"
        if self.bp_on:
            assert self.F == 4 and self.tox_on == 0 and self.poison_f16 == 0, "bp_on needs F == 4, tox_on 0, poison_f16 0"
        assert self.tree_rules in (0, 1), "tree_rules must be 0 or 1"
        if self.tree_rules:
            assert self.forests == 1, "tree_rules 1 needs forests 1"
            assert self.tree_ground_shade in (0, 1) and self.tree_soil_half in (0, 1), "tree_ground_shade and tree_soil_half must be 0 or 1"
            assert 1 <= self.tree_every <= 50, "tree_every must be 1..50"
            assert 0 <= self.tree_settle <= 10000, "tree_settle must be 0..10000 days"
            assert 0 <= self.tree_through <= 1 and 0 <= self.tree_living <= 10 and 0 <= self.tree_night <= 10
            assert 0 < self.tree_soil_die <= self.tree_soil_grow <= 1 and 0 <= self.tree_soil_use <= 0.1
            assert 0 <= self.tree_p_die <= 0.99 and 0 <= self.tree_spread <= 0.5 and 0 <= self.tree_sprout <= 0.1
            assert 0 <= self.tree_noise <= 1 and 0 <= self.tree_seed_take <= 0.25
            assert self.tree_seed_half > 0 and self.tree_heap_half > 0
        if self.chem_preset != 0:
            assert self.F >= 4 and self.mut_sigma == 0.0, "chem_preset needs F >= 4 and mut_sigma 0"
        assert 1 <= self.capacity <= 16000000
        assert 0 <= self.n0 <= self.capacity
        self.push_q = round(self.brain_push * 65536 / 127)
        assert self.brains in (0, 1)
        assert 0 <= self.push_q * 127 <= 65536
        assert 0 <= self.brain_rate16 <= 65536 and 0 <= self.brain_size <= 127
        assert self.brain_v2 in (0, 1), "brain_v2 must be 0 or 1"
        if self.brain_v2:
            assert self.brains == 1, "brain_v2 needs brains 1"
        assert self.brain_scramble in (0, 1), "brain_scramble must be 0 or 1"
        if self.brain_scramble:
            assert self.brain_v2 == 1, "brain_scramble needs brain_v2 1 (spec BV2 v2 V6)"
        assert self.brain_pull in (0, 1), "brain_pull must be 0 or 1"
        assert self.brain_nogate in (0, 1), "brain_nogate must be 0 or 1"
        if self.brain_pull:
            assert self.brains == 1, "brain_pull needs brains 1"
        if self.brain_nogate:
            assert self.brains == 1, "brain_nogate needs brains 1"
        assert self.brain_walk in (0, 1, 2), "brain_walk must be 0, 1 or 2"
        assert 0 <= self.brain_walk_q < 2 ** 24, "brain_walk_q must be 0..2^24 - 1"
        if self.brain_walk:
            assert self.brains == 1 and self.bp_on == 1 and self.brain_pull == 0, \
                "brain_walk needs brains 1, bp_on 1 and brain_pull 0"
        assert 4 <= self.brain_h0 <= 32 and self.brain_h0 % 4 == 0, "brain_h0 must be 4..32 step 4"
        assert 0 <= self.brain_leak <= 7, "brain_leak must be 0..7"
        assert self.brain_rmul >= 0, "brain_rmul must be >= 0"
        assert 1 <= self.brain_r0 <= 127, "brain_r0 must be 1..127"
        assert 0 <= self.brain_jump16 <= 65536, "brain_jump16 must be 0..65536"
        assert self.brain_jump >= 0, "brain_jump must be >= 0"
        assert 0 <= self.brain_grow16 <= 65536, "brain_grow16 must be 0..65536"
        assert 0 <= self.brain_bc16 <= 16384, "brain_bc16 must be 0..16384"


def settings_of(p):
    """The settings as they are written into saves and records. The tree settings stay out while today's trees stand,
    so the files of those worlds keep every byte."""
    return {f.name: getattr(p, f.name) for f in dataclasses.fields(p)
            if f.init and (p.tree_rules or not f.name.startswith("tree_"))}


def params_of(settings):
    """The other way round: written settings -> GlobeParams. New trees without a word on settling began before step 0 knew any."""
    if settings.get("tree_rules") and "tree_settle" not in settings:
        settings = dict(settings, tree_settle=0.0)
    return GlobeParams(**settings)


ROW_PU = 0
ROW_PV = 1
ROW_VU = 2
ROW_VV = 3
ROW_E = 4
ROW_ALIVE = 5
ROW_FACE = 6
ROW_A = 7


def row_w(F):
    return 7 + F


def row_gr(F):
    return 7 + 2 * F


# ---------------------------------------------------------------- section 4: the planet sun

def sim_clock(t, p):
    """Sim time in human terms (spec v0.5 D11): 1 day = p.day_steps steps, 1 year = p.year_days days.
    The time of day is the planet clock (00:00 at step 0)."""
    days, into = divmod(int(t), p.day_steps)
    year, day = divmod(days, p.year_days)
    minutes = into * 1440 // p.day_steps
    return f"day {day + 1} of year {year + 1}, {minutes // 60:02d}:{minutes % 60:02d}"


def sun_vector(p, t):
    """Sun direction as 3 Python ints (scaled by 32768). The spot moves WEST."""
    spin = 2.0 * math.pi * (t % p.day_steps) / p.day_steps
    year_steps = p.year_days * p.day_steps
    decl = math.radians(p.tilt_deg) * math.sin(2.0 * math.pi * (t % year_steps) / year_steps)
    sx = math.cos(decl) * math.cos(-spin)
    sy = math.cos(decl) * math.sin(-spin)
    sz = math.sin(decl)
    return (int(round(32768 * sx)), int(round(32768 * sy)), int(round(32768 * sz)))


def _cb(c, beam):
    """cos^beam fixed point: cb = c, then cb = (cb * c) >> 15, beam-1 more times."""
    cb = c.copy()
    for _ in range(beam - 1):
        cb = (cb * c) >> 15
    return cb


def sun_K(p, geom):
    """Fixed integer gain K so the total light matches sun_total * Q (t = 0 sun vector)."""
    nq = geom["nq"].astype(np.int64)
    dot = (nq * np.array((32768, 0, 0), dtype=np.int64)).sum(axis=1)
    cb0 = _cb(np.where(dot > 0, dot >> 15, 0), p.sun_beam)
    denom = int((cb0 * geom["aq"].astype(np.int64)).sum())
    if p.sun_total == 0.0:
        return 0
    return int(round(p.sun_total * p.Q * 2 ** 27 / denom))


def sun_light(p, geom, K, sv):
    """Per-square light as np.uint64 (S,). int64 maths, 0 where dot <= 0."""
    nq = geom["nq"].astype(np.int64)
    dot = (nq * np.array(sv, dtype=np.int64)).sum(axis=1)
    c = np.where(dot > 0, dot >> 15, 0)
    cb = _cb(c, p.sun_beam)
    light = (np.uint64(K) * cb.astype(np.uint64) * geom["aq"].astype(np.uint64)) >> np.uint64(27)
    assert int(light.max()) < 2 ** 32
    return light


# ---------------------------------------------------------------- helpers

def blank_parts(p):
    return np.zeros((p.NROWS, p.capacity), np.uint32)


def put_creature(parts, p, slot, face, u, v, e, a, w, vu=0, vv=0):
    F = p.F
    ROW_W, ROW_GR = row_w(F), row_gr(F)
    parts[ROW_PU, slot] = np.uint32(u)
    parts[ROW_PV, slot] = np.uint32(v)
    parts[ROW_VU, slot] = np.int32(vu).view(np.uint32)
    parts[ROW_VV, slot] = np.int32(vv).view(np.uint32)
    parts[ROW_E, slot] = np.uint32(e)
    parts[ROW_ALIVE, slot] = np.uint32(1)
    parts[ROW_FACE, slot] = np.uint32(face)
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
    parts[ROW_PU, :n0] = (wc.hash3(s, kinit, 1001) % L).astype(np.uint32)
    parts[ROW_PV, :n0] = (wc.hash3(s, kinit, 1002) % L).astype(np.uint32)
    parts[ROW_FACE, :n0] = (wc.hash3(s, kinit, 1003) % np.uint64(6)).astype(np.uint32)
    parts[ROW_E, :n0] = np.uint32(p.e_init_q)
    parts[ROW_ALIVE, :n0] = np.uint32(1)
    a = np.stack([(wc.hash3(s, kinit, 1100 + c) & 0xFFFF) + 1 for c in range(F)])
    parts[ROW_A:ROW_A + F, :n0] = wc.renorm16(a).astype(np.uint32)
    w = np.stack([(wc.hash3(s, kinit, 1200 + c) & 0xFFFF) + 1 for c in range(F)])
    parts[ROW_W:ROW_W + F, :n0] = wc.renorm16(w).astype(np.uint32)
    # velocities and gr are 0 already from blank_parts
    return parts


# ---------------------------------------------------------------- section 5: CpuGlobe

def clouds_settings(w, mode, seed, strength16):
    """spec CLOUDS: the settings object for w.set_clouds; mode 0 turns the clouds off, the others fill in the defaults"""
    if mode not in (0, 1, 2):
        raise ValueError("mode must be 0, 1 or 2")
    p = w.p
    if mode == 0:
        return dataclasses.replace(p, clouds=0)
    if seed is None:
        seed = p.seed
    if strength16 is None:
        if mode == 1:
            strength16 = clouds.STRENGTH16
        else:
            strength16 = clouds.strength_frozen(p, w.geom, w.K, w.light_mult(), seed)
    p = dataclasses.replace(p, clouds=mode, cloud_seed=seed, cloud_strength16=strength16)
    if p.tree_rules:
        import tree_ref
        tree_ref.light_fits(p, int(w.light_mult().max()))              # refuses a sun too strong for the new trees
    return p


class CpuGlobe:
    def __init__(self, p, geom=None):
        if (p.brain_senses != 0 or p.brain_noise != 127 or p.brain_round != 0 or p.brain_const != 0
                or p.sense_shift != 10 or p.brain_table != "" or p.brain_v2 != 0
                or p.energy_cap != 0.0 or p.forests != 0 or p.chem_k != 0 or p.chem_preset != 0 or p.chem_scramble != 0 or p.poison_f16 != 0 or p.tox_on != 0 or p.chem_mut16 != 0 or p.chem_jump16 != 0 or p.sun_split16 != 0 or p.bp_on != 0
                or p.brain_scramble != 0 or p.brain_pull != 0 or p.brain_nogate != 0 or p.brain_walk != 0):
            raise ValueError("brain settings (senses S1/S2, noise, rounding, constant input, sense shift, sense "
                             "table, brain v2, energy cap, forests, chemistry) are "
                             "GPU-only: the CPU world thinks with S0 senses")
        self.p = p
        self.t = 0
        self.geom = (gg.build_geom(p.N, d16=p.d16, init_amount=p.field_init * p.Q)
                     if geom is None else geom)
        self.K = sun_K(p, self.geom)
        self.field = np.zeros((p.F, p.S), dtype=np.uint32)
        self._total = 0
        self.undo = None   # spec v0.5 V5D2: off by default; a caller switches it on with world.undo = []
        self.last_out = None   # spec v0.5 V5D3: outputs of the most recent think, (capacity, 8) int32
        self.body_r16 = spacing.R16
        self.on_move = None   # spec SPACING: called before every small move, for counting
        self.reset()

    def reset(self, keep_brains=False):
        # spec v0.5 V5D2c3: keep_brains=True keeps the SAME brain object, weights and memories untouched
        self.spacing = 0      # spec SPACING: small moves per step; 0 = bodies pass through each other, as before
        self.touch = None     # spec SPACING A7: (capacity, 3) int32 after a step with spacing, else None
        self.field = np.zeros((self.p.F, self.p.S), dtype=np.uint32)
        self.field[0] = self.geom["init_q"].astype(np.uint32)
        self.parts = make_initial_parts(self.p)
        if not keep_brains:
            self.brains = None
            if self.p.brains:   # spec v0.5 D5: the first creatures get random brains
                self.brains = brain.CpuBrains(self.p.brain_H, self.p.capacity, self.p.seed, gain100=self.p.brain_gain)
                self.brains.randomize(np.arange(self.p.n0), key=BRAIN_KEY)
        self.t = 0
        self._total = self._kept_total()

    def _think(self, key):
        """Spec v0.5 stage S0 senses: slot 0 = a random number, the other 63 read 0. Every slot thinks."""
        cap = self.p.capacity
        X = np.zeros((cap, brain.I), np.int32)
        X[:, 0] = (wc.hash3(np.arange(cap), key, 9) % np.uint64(255)).astype(np.int32) - 127
        return self.brains.think(np.arange(cap), X)

    def last_outputs(self):
        """Spec v0.5 V5D3: a copy of the LAST step's think outputs, shape (capacity, 8), int32.
        None when brains are off, or when no step has run yet."""
        if self.brains is None or self.last_out is None:
            return None
        return self.last_out.copy()

    def _kept_total(self):
        a = self.parts[ROW_ALIVE] == 1
        return (int(self.field.sum(dtype=np.uint64))
                + int(self.parts[ROW_E][a].sum(dtype=np.uint64)))

    def set_parts(self, arr):
        self.parts = np.array(arr, dtype=np.uint32, copy=True)
        self._total = self._kept_total()

    def get_parts(self):
        return self.parts.copy()

    def set_field(self, arr):
        self.field = np.array(arr, dtype=np.uint32, copy=True)
        self._total = self._kept_total()

    def get_field(self):
        return self.field.copy()

    def total(self):
        return self._total

    def n_alive(self):
        return int(np.count_nonzero(self.parts[ROW_ALIVE] == 1))

    def light_mult(self):
        return np.full(self.p.S, 65536, np.uint32)   # spec CLOUDS: the base light of each square, /65536

    def set_clouds(self, mode, seed=None, strength16=None):
        self.p = clouds_settings(self, mode, seed, strength16)   # spec CLOUDS: swap the cloud settings, keep the world

    def cloud_table(self):
        p = self.p
        return clouds.table(self.geom["nq"], p.cloud_seed, p.clouds, self.t, p.day_steps, p.cloud_strength16)

    def step(self):
        p = self.p
        F, N, S, L = p.F, p.N, p.S, p.L
        ROW_W, ROW_GR = row_w(F), row_gr(F)
        GG = N * N
        EM = self.geom["EM"]
        total_before = self._total
        t = self.t

        # ---- step 1: SUN
        sv = sun_vector(p, t)
        light = sun_light(p, self.geom, self.K, sv)
        if p.clouds:   # spec CLOUDS: the sky of waves dims the sunlight of each square
            table = self.cloud_table().astype(np.uint64)
            light = (light.astype(np.uint64) * table) >> np.uint64(16)
        sun_in = int(light.sum())
        key = fc.step_key(p.seed, t)   # spec CLOUDS A10: the ground's decay keeps today's key
        self.t = t + 1
        overflow = False
        ff = self.field.astype(np.uint64).ravel()  # index c*S + sq
        ch0 = ff[:S]
        ch0 += light
        if int(ch0.max()) > M:
            overflow = True
        ch0 &= np.uint64(M)

        # ---- step 2: DIFFUSE (send based, every channel)
        nbr = self.geom["nbr"]
        nidx = nbr.ravel().astype(np.int64)
        wself = self.geom["wself"].astype(np.uint64)  # (S, 4)
        win = self.geom["win"].astype(np.uint64)      # (S, 4)
        g = ff.reshape(F, S)
        out = ((g[:, :, None] * wself[None, :, :]) >> np.uint64(16)).sum(axis=2)
        inn = ((g[:, nidx].reshape(F, S, 4) * win[None, :, :]) >> np.uint64(16)).sum(axis=2)
        new = g - out + inn
        if int(new.max()) > M:
            overflow = True
        new &= np.uint64(M)

        # ---- step 3: DECAY (stochastic rounding, exactly M3)
        i = np.arange(F * S, dtype=np.uint64).reshape(F, S)
        r = fc.pcg(i ^ np.uint64(key))
        out = (new * np.uint64(p.dk) + r) >> np.uint64(32)
        ff = (new - out).ravel()
        decay_out = int(out.sum())
        key = fc.step_key(p.seed ^ p.luck, t)   # spec CLOUDS A10: everything after the decay uses the luck key

        alive = self.parts[ROW_ALIVE] == 1
        idx = np.flatnonzero(alive)  # ascending, alive slots only
        pu = self.parts[ROW_PU, idx].astype(np.int64)
        pv = self.parts[ROW_PV, idx].astype(np.int64)
        face = self.parts[ROW_FACE, idx].astype(np.int64)
        nbri = nbr.astype(np.int64)
        sq = face * GG + (pu >> 16) * N + (pv >> 16)
        cs = np.arange(F, dtype=np.int64)
        k = cs[:, None] * S + sq[None, :]  # (F, n)

        # ---- step 4: ABSORB
        e = self.parts[ROW_E, idx].astype(np.uint64)
        a = self.parts[ROW_A:ROW_A + F][:, idx].astype(np.uint64)
        fv = ff[k]
        req = (fv * (a * np.uint64(p.ar16))) >> np.uint64(32)
        demand = np.zeros(F * S, dtype=np.uint64)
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
        f0 = ff[:S].astype(np.int64)  # channel 0 as int64, AFTER steps 4-5
        vx = self.parts[ROW_VU, idx].view(np.int32).astype(np.int64)
        vy = self.parts[ROW_VV, idx].view(np.int32).astype(np.int64)
        if p.brains:   # spec v0.5 D4: the brain's push replaces the fixed pull up the food slope
            out_all = self._think(key)
            self.last_out = out_all   # spec v0.5 V5D3: keep this step's outputs for the recorder
            tu = out_all[idx, 0].astype(np.int64) * p.push_q
            tv = out_all[idx, 1].astype(np.int64) * p.push_q
        else:
            tu = ((f0[nbri[sq, 0]] - f0[nbri[sq, 1]]) * p.tg16) >> 21
            tv = ((f0[nbri[sq, 2]] - f0[nbri[sq, 3]]) * p.tg16) >> 21
        vx1 = ((vx * p.vd16) >> 16) + tu + ((wc.gauss(idx, key, 1) * p.n16) >> 16)
        vy1 = ((vy * p.vd16) >> 16) + tv + ((wc.gauss(idx, key, 3) * p.n16) >> 16)
        vx1 = np.clip(vx1, -(2 ** 30), 2 ** 30)
        vy1 = np.clip(vy1, -(2 ** 30), 2 ** 30)
        s2 = vx1 * vx1 + vy1 * vy1
        over = s2 > p.vmax16 * p.vmax16
        s = wc.isqrt64(s2)
        ax = np.abs(vx1)
        ay = np.abs(vy1)
        vx1 = np.where(over, np.sign(vx1) * ((ax * p.vmax16) // np.maximum(s, 1)), vx1)
        vy1 = np.where(over, np.sign(vy1) * ((ay * p.vmax16) // np.maximum(s, 1)), vy1)
        if self.spacing:   # spec SPACING A2: pay for the wanted speed; the way is made after the deaths
            face2, pu2, pv2, vu2, vv2 = [np.array(z, np.int64) for z in (face, pu, pv, vx1, vy1)]
        else:
            face2, pu2, pv2, vu2, vv2 = gg.cross(EM, face, pu + vx1, pv + vy1, vx1, vy1, L)
        self.parts[ROW_FACE, idx] = face2.astype(np.uint32)
        self.parts[ROW_VU, idx] = vu2.astype(np.int32).view(np.uint32)
        self.parts[ROW_VV, idx] = vv2.astype(np.int32).view(np.uint32)
        self.parts[ROW_PU, idx] = pu2.astype(np.uint32)
        self.parts[ROW_PV, idx] = pv2.astype(np.uint32)
        s2c = vu2 * vu2 + vv2 * vv2  # FINAL (rotated) velocities
        cost = p.cb_q + ((s2c * p.cm16) >> 28)
        paid = np.minimum(cost.astype(np.uint64), e)
        e = e - paid
        self.parts[ROW_E, idx] = e.astype(np.uint32)
        metabolism_out = int(paid.sum())

        # ---- step 7: DEATH
        dq = np.uint64(p.death_q)
        dying = e < dq
        ed = e[dying]
        ncell = (face2 * GG + (pu2 >> 16) * N + (pv2 >> 16))[dying]  # NEW square
        np.add.at(ff, S + ncell, ed)
        detritus = int(ed.sum())
        deaths = int(dying.sum())
        self.parts[ROW_E, idx[dying]] = 0
        self.parts[ROW_ALIVE, idx[dying]] = 0
        if int(ff.max()) > M:
            overflow = True
        ff &= np.uint64(M)
        self.field = ff.reshape(F, S).astype(np.uint32)

        self.touch = None
        if self.spacing:   # spec SPACING part A: everybody alive moves in small moves and makes room
            q = np.flatnonzero(self.parts[ROW_ALIVE] == 1)
            P = self.parts
            res = spacing.step(EM, gg.cross, q, P[ROW_FACE, q].astype(np.int64), P[ROW_PU, q].astype(np.int64),
                               P[ROW_PV, q].astype(np.int64), P[ROW_VU, q].view(np.int32).astype(np.int64),
                               P[ROW_VV, q].view(np.int32).astype(np.int64), P[ROW_E, q].astype(np.int64),
                               L, p.vmax16, t, self.spacing, self.body_r16, self.on_move)
            for row, z in zip((ROW_FACE, ROW_PU, ROW_PV, ROW_VU, ROW_VV), res):
                P[row, q] = z.astype(np.int32).view(np.uint32)
            self.touch = np.zeros((P.shape[1], 3), np.int32)   # tu, tv, press; 0 for the dead and the newborn
            self.touch[q] = np.stack(res[5:], 1)

        # ---- step 8: SPLIT FLAGS (all slots)
        alive2 = self.parts[ROW_ALIVE] == 1
        e_all = self.parts[ROW_E].astype(np.uint64)
        ready = e_all >= np.uint64(p.split_q)
        if p.brains:   # spec v0.5 D4: a brain may wait ("ready to split" = output 2 above 0)
            ready = ready & (out_all[:, 2] > 0)
        spl = np.flatnonzero(alive2 & ready)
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
            face_i = self.parts[ROW_FACE, i].astype(np.int64)
            pu_i = self.parts[ROW_PU, i].astype(np.int64)
            pv_i = self.parts[ROW_PV, i].astype(np.int64)
            ox = (wc.gauss(i, key, 5) * np.int64(p.so16)) >> 16
            oy = (wc.gauss(i, key, 7) * np.int64(p.so16)) >> 16
            cf, cu, cv, _, _ = gg.cross(EM, face_i, pu_i + ox, pv_i + oy, 0, 0, L)
            a_i = self.parts[ROW_A:ROW_A + F][:, i].astype(np.int64)
            w_i = self.parts[ROW_W:ROW_W + F][:, i].astype(np.int64)
            a_new = wc.mutate16(a_i, i, key, 16, p.ms16)
            w_new = wc.mutate16(w_i, i, key, 144, p.ms16)
            self.parts[ROW_E, i] = ei_new.astype(np.uint32)
            self.parts[ROW_E, j] = ce.astype(np.uint32)
            self.parts[ROW_ALIVE, j] = np.uint32(1)
            self.parts[ROW_FACE, j] = cf.astype(np.uint32)
            self.parts[ROW_VU, j] = np.uint32(0)
            self.parts[ROW_VV, j] = np.uint32(0)
            self.parts[ROW_PU, j] = cu.astype(np.uint32)
            self.parts[ROW_PV, j] = cv.astype(np.uint32)
            self.parts[ROW_A:ROW_A + F][:, j] = a_new.astype(np.uint32)
            self.parts[ROW_W:ROW_W + F][:, j] = w_new.astype(np.uint32)
            # gr[:, j] unchanged
            if p.brains:   # spec v0.5 D6: the child gets its parent's brain with small changes
                if self.undo is not None:   # spec v0.5 V5D2: the OLD brain of every child, read just before the overwrite
                    slots = np.asarray(j, np.int64)
                    self.undo.append((t, slots, self.brains.get_rows_fast(slots)[0]))
                self.brains.copy_mutate(j, i, key, p.brain_rate16, p.brain_size)

        # ---- step 10: TOTALS
        field_sum = int(self.field.sum(dtype=np.uint64))
        a3 = self.parts[ROW_ALIVE] == 1
        parts_sum = int(self.parts[ROW_E][a3].sum(dtype=np.uint64))
        n_alive = int(a3.sum())
        total_after = field_sum + parts_sum
        self._total = total_after

        return {
            "t": t,
            "total_before": total_before,
            "sun_in": sun_in,
            "decay_out": decay_out,
            "metabolism_out": metabolism_out,
            "total_after": total_after,
            "error": total_after - (total_before + sun_in - decay_out - metabolism_out),
            "overflow": overflow,
            "absorbed": absorbed,
            "written": written,
            "detritus": detritus,
            "births": births,
            "deaths": deaths,
            "n_alive": n_alive,
        }
