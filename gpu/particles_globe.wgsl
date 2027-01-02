// Kinmere globe creatures (SPEC-G1-globe.md 7a + 8e): particles.wgsl adapted by the local team (Qwen4) 12/9.
// One world step = the M3 field step (field.wgsl), then these entry points in this order, in ONE compute pass:
//   p_demand, p_grant, p_apply, p_write, p_move_death, s_local, s_blocks (1 group), s_scatter, s_birth,
//   sum_parts, sum_field.   (math_check = test helper only.)
// Everything is integer math (u32 / u64 / i64), so results never depend on thread order: the GPU equals the CPU
// answer key (world_cpu.py) bit for bit. parts[r * cap + i] = row r of slot i (rows: spec section 2).
// 64-bit rules used below: u32 -> i64 always goes through u64 (no sign extension); no 64-bit builtins
// (min / abs / clamp are written out); kernels that do a workgroup sum never return early (barrier uniformity).

struct PParams {
    g: u32,         // grid side G
    f: u32,         // channels F (2..64)
    cap: u32,       // particle slots
    gg: u32,        // G*G
    n_blocks: u32,  // ceil(cap/256) scan blocks
    pgx: u32,       // particle workgroups along x (2-D dispatch)
    n_cells: u32,   // F*G*G
    cgx: u32,       // cell workgroups along x
    l: u32,         // position range L = G*65536
    ar16: u32,      // absorb rate / 65536
    wf16: u32,      // write fraction / 65536
    tg16: u32,      // taxis gain / 65536
    vd16: u32,      // velocity damping / 65536
    n16: u32,       // noise sigma / 65536
    vmax16: u32,    // speed limit (1/65536 cell per step)
    cm16: u32,      // move cost / 65536
    cb_q: u32,      // basal cost (quanta)
    death_q: u32,   // dies below this (quanta)
    split_q: u32,   // splits at or above this (quanta)
    ms16: u32,      // mutation sigma / 65536
    so16: u32,      // child offset sigma / 65536
    brains: u32,    // spec v0.5: 1 = brains steer and choose when to split
    push_q: u32,    // brain push per output unit (1/65536 square per step)
    senses: u32,   // spec v0.6 C1: 0 = S0, 1 = S1; spec LS1 B1: 2 = scrambled sign
    noise: u32,    // spec LS1 B2: slot-0 noise size 0..127 (127 = today)
    konst: u32,    // spec LS1 B4: slot 3 constant input 0..127 (0 = today)
    shift: u32,    // spec LS1 B5: slope-sense shift (10 = today)
    follow: u32,   // spec CT1 (competition test hook): 0 = everyone follows the food slope (today); 1..10 = only
                   // families with fam % 10 < follow follow it, the rest wander (no pull). Brainless worlds only matter.
    n_rows: u32,   // spec FP1 S1: sense rows used (gpu/senses.py)
    ecap_q: u32,   // spec FP1 E1: energy cap in quanta (0 = no cap = today)
    bo_n: u32,     // spec BV2 v2: stride of bout (16 = v2 brains, 8 = today)
    bc_u: u32,     // spec BV2 v2 (V11): upkeep of a 4-unit block per step = (cb_q * brain_bc16) >> 16 (0 otherwise)
    scr: u32,      // spec BV2 v2 V6: 1 = the scrambled-senses control arm (needs brain_v2 1); 0 = today
    bpull: u32,    // consult 22: 1 = pull, push ignored
    bngate: u32,   // consult 22: 1 = split ignores output 2
    walk: u32,     // consult 23: blind walk instead of the brain push: mode << 24 | size (1/65536 square per step);
                   // mode 1 = fixed heading per creature, 2 = fresh heading every step; 0 = today
    rows: array<vec4<u32>, 32>,   // x = slot | kind << 8 | layer << 16 | flags << 24, y = a, z = b, w = rel salt
}

struct PStep {
    key: u32,       // fc.step_key(seed, t)
    t: u32,
    carry16: u32,   // spec TR1: share of ch1/ch3 waste carried into the pool, /65536 (0 = off = today)
    compass: u32,   // spec GLOBE-DIRECTIONS: bit 0 = sense and push in east and north, bit 1 = touch is turned too
}

struct PTot {
    absorbed: atomic<u64>,
    written: atomic<u64>,
    metabolism: atomic<u64>,
    detritus: atomic<u64>,
    deaths: atomic<u64>,
    births: atomic<u64>,
    field_sum: atomic<u64>,
    parts_sum: atomic<u64>,
    n_alive: atomic<u64>,
    overflow: atomic<u64>,
    n_split: atomic<u64>,
    n_free: atomic<u64>,
    poisoned: atomic<u64>,   // spec PZ P5: energy destroyed by poison this step
    births_a: atomic<u64>,   // spec PZ P6: children with gain g2 > 0
    births_b: atomic<u64>,   // spec PZ P6: children with gain g2 < 0
    harm: atomic<u64>,       // spec SA M2: energy creatures LOST to toxin (destroyed)
    toxused: atomic<u64>,    // spec SA M2: toxin taken out of the field as it hurt (destroyed)
    made: atomic<u64>,       // spec SA M4: extra energy paid for writing toxin (destroyed)
    tolcost: atomic<u64>,    // spec SA M5: tolerance running cost (REPORT ONLY: already inside metabolism)
    brainup: atomic<u64>,    // spec BV2 v2 (V11): upkeep bc_u * h / 4 summed over payers (REPORT ONLY: inside metabolism)
    sent1: atomic<u64>,      // spec TR1: ch1 waste carried into the pool this step (report: inside written)
    sent3: atomic<u64>,      // spec TR1: ch3 waste carried into the pool this step (report: inside written)
    bmade: atomic<u64>,      // spec BOND P6: bonds made at births this step
    bdied: atomic<u64>,      // spec BOND P5: bonds ended by death this step
    bsnap: atomic<u64>,      // spec BOND P5: bonds snapped this step
    bfull: atomic<u64>,      // spec BOND P6: births where the parent was full (report)
}

@group(0) @binding(11) var<storage, read_write> bx: array<u32>;     // brain senses (cap, 64) i32 (spec v0.5)
@group(0) @binding(12) var<storage, read_write> bout: array<u32>;   // brain outputs (cap, 8) i32
@group(0) @binding(13) var<storage, read_write> blist: array<u32>;  // births this step: (child, parent) pairs
@group(0) @binding(14) var<storage, read_write> fam: array<u32>;    // spec LS1 F1: family ID (founder slot) per slot
@group(0) @binding(15) var<storage, read> lt: array<u32>;   // spec FP1 S3: this step's sunlight per square
struct CHParams {
    k: u32,       // spec CH1: chemistry force strength (0 = off)
    scale: u32,   // rel_sense scale
    flr: u32,     // rel_sense floor
    words: u32,   // GENOME words per creature (2*ceil(F/4)+1); 0 when chemistry is off
    scr: u32,     // spec CH1b: 1 = scrambled sign (control)
    pf16: u32,    // spec PZ: poison share destroyed /65536 (0 = off)
    tox: u32,     // spec SA: 1 = channel 3 is toxin
    hz16: u32,    // spec SA M2: harm strength /65536
    mk16: u32,    // spec SA M4: make cost /65536
    tc16: u32,    // spec SA M5: tolerance cost /65536 of cb_q
    cmut16: u32,  // spec SA M6: chance per gene byte /65536
    csize: u32,   // spec SA M6: largest step
    cjump16: u32, // spec SA M6: chance of a redraw /65536
    bp: u32,      // spec BP-1 B1: 1 = waste kind from the diet
    link: u32,    // spec BP-1 B1: 1 = linked, 0 = UNLINKED (write recipe genes)
    bhz16: u32,   // spec BP-1 B3: harm strength /65536
    noimm: u32,   // spec BP-1 NO-IMMUN: 1 = immunity forced 0
    hmask: u32,   // spec BP-1 B2: bit c set = channel c harms (host: 14 = ch 1,2,3; 10 = ch 1,3 when the sun is split)
    blog: u32,    // spec BP-RUN: 1 = write (child, parent) pairs into blist (bp_on worlds without brains)
    glog: u32,    // F3-lite (spec BP-1 v1.7): 1 = sum food / harm / deaths per guild label into GT (report only)
}
@group(0) @binding(16) var<uniform> CH: CHParams;
@group(0) @binding(17) var<storage, read_write> gene: array<u32>;   // genome word w of slot i at i * CH.words + w
@group(0) @binding(18) var<storage, read_write> glab: array<u32>;          // F3-lite: guild label per slot (5 = none)
@group(0) @binding(19) var<storage, read_write> GT: array<atomic<u64>>;    // F3-lite: food[5], harm[5], deaths[5]
@group(0) @binding(0) var<uniform> PP: PParams;
@group(0) @binding(1) var<uniform> PS: PStep;
@group(0) @binding(2) var<storage, read_write> fld: array<atomic<u32>>;       // CURRENT field buffer
@group(0) @binding(3) var<storage, read_write> parts: array<u32>;            // (NROWS, cap) row-major
@group(0) @binding(4) var<storage, read_write> demand: array<atomic<u64>>;   // F*G*G, zero between steps
@group(0) @binding(5) var<storage, read_write> T: PTot;
@group(0) @binding(6) var<storage, read_write> scan: array<vec2<u32>>;       // per slot: (split, free) local rank | flag<<31
@group(0) @binding(7) var<storage, read_write> blocks: array<vec2<u32>>;     // per block sums -> exclusive offsets; [n_blocks] = totals
@group(0) @binding(8) var<storage, read_write> free_list: array<u32>;        // free slots, lowest first
@group(0) @binding(9) var<storage, read> nbr: array<u32>;    // (S, 4): neighbour square of sq in direction d, index sq*4+d (+u, -u, +v, -v)
@group(0) @binding(10) var<storage, read> em: array<i32>;    // edge map (6, 4, 7): em[(f*4+d)*7 + k], k = nf, d', rev, R00, R01, R10, R11
@group(0) @binding(20) var<storage, read> bhv: array<u32>;   // spec BV2 v2: h per slot (written by think before p_move_death)
@group(0) @binding(21) var<storage, read_write> crowd: array<atomic<u32>>;  // spec BV2 v2: living creatures per square
@group(0) @binding(22) var<storage, read> trees: array<u32>;        // spec BV2 v2: this step's forest cover per square (0 or 255)
@group(0) @binding(23) var<storage, read_write> slist: array<u32>;  // spec BV2 v2 V6: the living slots, ascending (lowest first)
@group(0) @binding(24) var<storage, read_write> slistn: array<u32>; // spec BV2 v2 V6: [0] = n_alive of that list
@group(0) @binding(25) var<storage, read_write> sx: array<u32>;     // spec BV2 v2 V6: the X scratch (cap, 64) of the scrambled read

// spec GENES (G1, G2): ten body genes per slot and a second ancestor label, copied and mutated at birth
struct BGParams {   // 8 u32: [on, ms16, test16, bonds, shut, pad2, pad3, pad4]; a name ending in 16 is x / 65536
    on: u32, ms16: u32, test16: u32,
    bonds: u32, shut: u32, pad2: u32, pad3: u32, pad4: u32,
};
@group(0) @binding(26) var<storage, read_write> bgene: array<u32>;   // spec GENES: gene g of slot i at i * 10u + g, 0..65536 = 1.0
@group(0) @binding(27) var<storage, read_write> lin: array<u32>;     // spec GENES: second ancestor label per slot
@group(0) @binding(28) var<uniform> BG: BGParams;                    // spec GENES: on, ms16, test16; spec BOND: bonds, shut

// spec BOND (P1): the bond table. Partner slot of place k of slot i at i * 6u + k; NONE = 4294967295u.
@group(0) @binding(29) var<storage, read_write> bond: array<u32>;
// spec BOND (P4): the pull (x, y) of slot i at i * 2u, i32.
@group(0) @binding(30) var<storage, read_write> bpull: array<i32>;
// spec BOND (P3): (energy before, energy after) of slot i at i * 2u.
@group(0) @binding(31) var<storage, read_write> bflow: array<u32>;

const M64: u64 = 4294967295lu;      // u32 max as u64
const BNONE: u32 = 4294967295u;     // spec BOND P1: an empty bond place
const VLIM: i64 = 1073741824li;     // 2^30 velocity clip
const FLAG: u32 = 2147483648u;      // bit 31
const LOW31: u32 = 2147483647u;
const ROW_PX: u32 = 0u;
const ROW_PY: u32 = 1u;
const ROW_VX: u32 = 2u;
const ROW_VY: u32 = 3u;
const ROW_E: u32 = 4u;
const ROW_ALIVE: u32 = 5u;
const ROW_FACE: u32 = 6u;           // cube face 0..5 (new on the globe)
const ROW_A: u32 = 7u;              // w rows start at ROW_A + F, gr rows at ROW_A + 2F

var<workgroup> wa: array<u64, 256>;
var<workgroup> wv: array<vec2<u32>, 256>;
var<workgroup> wv2: array<vec2<u32>, 256>;
var<workgroup> wt: array<vec2<u64>, 256>;

// ------------------------------------------------------------------ helpers

// PCG hash, same as field.wgsl and fc.pcg, bit for bit.
fn pcg(v: u32) -> u32 {
    let s = v * 747796405u + 2891336453u;
    let w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
    return (w >> 22u) ^ w;
}

// wc.hash3(slot, key, stream) with key = this step's key.
fn h3(slot: u32, stream: u32) -> u32 {
    return pcg(slot ^ pcg(PS.key ^ stream));
}

// wc.gauss: sum of four 16-bit pieces, centred and scaled; sigma ~ 65536, range -227069..227068.
fn gauss(slot: u32, stream: u32) -> i64 {
    let a = h3(slot, stream);
    let b = h3(slot, stream + 1u);
    let s = i32((a & 65535u) + (a >> 16u) + (b & 65535u) + (b >> 16u));
    return i64(((s - 131070) * 1774) >> 10u);
}

fn ix(r: u32, i: u32) -> u32 {
    return r * PP.cap + i;
}

// brain.wgsl's mix32 / hash3, bit for bit (spec BV2 v2 V6: the donor of the scrambled senses).
fn mix32(x0: u32) -> u32 {
    var x = x0;
    x = x ^ (x >> 16u);
    x = x * 0x7feb352du;
    x = x ^ (x >> 15u);
    x = x * 0x846ca68bu;
    x = x ^ (x >> 16u);
    return x;
}

fn hash3(a: u32, b: u32, c: u32) -> u32 {
    return mix32(a ^ mix32(b ^ mix32(c)));
}

fn u2i(x: u32) -> i64 {
    return i64(u64(x));
}

// spec v0.6 C1: food slope -> sense, cut toward zero then capped: sign(d) * min(127, |d| >> 10)
fn slope_sense(d: i64, shift: u32) -> i32 {
    var m = d;
    if (m < 0li) {
        m = -m;
    }
    m = m >> shift;   // spec LS1 B5 (10 = today); spec FP1 S1: per row
    if (m > 127li) {
        m = 127li;
    }
    if (d < 0li) {
        m = -m;
    }
    return i32(m);
}

fn vget(bits: u32) -> i64 {
    return i64(bitcast<i32>(bits));
}

fn vbits(v: i64) -> u32 {
    return bitcast<u32>(i32(v));
}

// np.mod(x, L): result in [0, L).
fn wrapl(x: i64) -> u32 {
    let l = u2i(PP.l);
    var r = x % l;
    if (r < 0li) {
        r = r + l;
    }
    return u32(u64(r));
}

// One cube-edge crossing for a single point; mirrors the numpy answer key (_cross_side) bit for bit.
struct CrossOut { f: u32, a: i64, b: i64, vu: i64, vv: i64 }

fn cross_side(f: u32, d: u32, a: i64, b: i64, vu: i64, vv: i64, L: i64) -> CrossOut {
    let base = (f * 4u + d) * 7u;
    let nf = u32(em[base + 0u]);
    let dp = em[base + 1u];
    let rev = em[base + 2u];
    let R00 = i64(em[base + 3u]);
    let R01 = i64(em[base + 4u]);
    let R10 = i64(em[base + 5u]);
    let R11 = i64(em[base + 6u]);
    var k: i64;   // out coordinate
    var s: i64;   // along coordinate
    if (d == 2u) || (d == 3u) {
        k = b;    // v sides: out coord is b, along is a
        s = a;
    } else {
        k = a;
        s = b;
    }
    let o = select(-1li - k, k - L, k >= L);
    var inward: i64;
    if (dp == 1) || (dp == 3) {
        inward = o;
    } else {
        inward = L - 1li - o;
    }
    var along: i64;
    if (rev == 1) {
        along = L - 1li - s;
    } else {
        along = s;
    }
    var na: i64;
    var nb: i64;
    if (dp == 0) || (dp == 1) {   // inward axis is nf's u?
        na = inward;
        nb = along;
    } else {
        na = along;
        nb = inward;
    }
    let nvu = R00 * vu + R01 * vv;
    let nvv = R10 * vu + R11 * vv;
    return CrossOut(nf, na, nb, nvu, nvv);
}

// Cross cube edges: two rounds; a < 0 or a >= L crosses the u side (d = 0 if a >= L else 1),
// else b < 0 or b >= L crosses the v side (d = 2 if b >= L else 3), else nothing this round.
fn cross(f0: u32, a0: i64, b0: i64, vu0: i64, vv0: i64) -> CrossOut {
    let L = u2i(PP.l);
    var f = f0;
    var a = a0;
    var b = b0;
    var vu = vu0;
    var vv = vv0;
    for (var round = 0u; round < 2u; round = round + 1u) {
        if (a < 0li) || (a >= L) {
            let d = select(1u, 0u, a >= L);
            let r = cross_side(f, d, a, b, vu, vv, L);
            f = r.f; a = r.a; b = r.b; vu = r.vu; vv = r.vv;
        } else if (b < 0li) || (b >= L) {
            let d = select(3u, 2u, b >= L);
            let r = cross_side(f, d, a, b, vu, vv, L);
            f = r.f; a = r.a; b = r.b; vu = r.vu; vv = r.vv;
        }
    }
    return CrossOut(f, a, b, vu, vv);
}

fn slot_id(gid: vec3<u32>) -> u32 {
    return gid.y * (PP.pgx * 256u) + gid.x;
}

// spec BOND P4: cut toward zero (n > 0). WGSL's / on i64 already cuts toward zero; the function keeps
// the rule in one place.
fn tdiv(x: i64, n: i64) -> i64 {
    return x / n;
}

// spec BOND P2: where creature j stands in creature i's axes. ok = false when the faces do not touch;
// dx, dy = the partner's position minus i's; wx, wy = j's speed turned back into i's axes (R transpose).
struct BondLook { ok: bool, dx: i64, dy: i64, wx: i64, wy: i64 }

fn bond_look(i: u32, j: u32) -> BondLook {
    let f = parts[ix(ROW_FACE, i)];
    let a = vget(parts[ix(ROW_PX, i)]);
    let b = vget(parts[ix(ROW_PY, i)]);
    let g = parts[ix(ROW_FACE, j)];
    let L = u2i(PP.l);
    let jx = vget(parts[ix(ROW_PX, j)]);
    let jy = vget(parts[ix(ROW_PY, j)]);
    var dx = 0li;
    var dy = 0li;
    var wx = 0li;
    var wy = 0li;
    var ok = true;
    if (g == f) {
        dx = jx - a;
        dy = jy - b;
        wx = vget(parts[ix(ROW_VX, j)]);
        wy = vget(parts[ix(ROW_VY, j)]);
    } else {
        var d = 0u;   // the side of f that g touches across, if any
        var found = false;
        for (var dd = 0u; dd < 4u; dd = dd + 1u) {
            if (!found && u32(em[(f * 4u + dd) * 7u]) == g) {
                d = dd;
                found = true;
            }
        }
        if (!found) {
            ok = false;   // out of reach: no pull, and P5 snaps the bond
        } else {
            let base = (f * 4u + d) * 7u;
            let dp = em[base + 1u];
            let rev = em[base + 2u];
            let R00 = i64(em[base + 3u]);
            let R01 = i64(em[base + 4u]);
            let R10 = i64(em[base + 5u]);
            let R11 = i64(em[base + 6u]);
            var inward = jx;   // the partner's coordinate on the axis that crosses
            var along = jy;   // the other one
            if (dp == 2) || (dp == 3) {
                inward = jy;
                along = jx;
            }
            var o = L - 1li - inward;
            if (dp == 1) || (dp == 3) {
                o = inward;
            }
            var s = along;
            if (rev == 1) {
                s = L - 1li - along;
            }
            // in f's own axes the partner stands at out coordinate L + o (d 0 or 2) or -1 - o (d 1 or 3),
            // on the first axis for d 0 and 1, on the second for d 2 and 3; plus the along coordinate s
            if (d == 0u) {
                dx = L + o - a;
                dy = s - b;
            } else if (d == 1u) {
                dx = -1li - o - a;
                dy = s - b;
            } else if (d == 2u) {
                dx = s - a;
                dy = L + o - b;
            } else {
                dx = s - a;
                dy = -1li - o - b;
            }
            wx = R00 * vget(parts[ix(ROW_VX, j)]) + R10 * vget(parts[ix(ROW_VY, j)]);
            wy = R01 * vget(parts[ix(ROW_VX, j)]) + R11 * vget(parts[ix(ROW_VY, j)]);
        }
    }
    return BondLook(ok, dx, dy, wx, wy);
}

fn is_alive(i: u32) -> bool {
    if (i >= PP.cap) {
        return false;
    }
    return parts[ix(ROW_ALIVE, i)] == 1u;
}

fn cell_of(i: u32) -> u32 {
    return parts[ix(ROW_FACE, i)] * PP.g * PP.g + (parts[ix(ROW_PX, i)] >> 16u) * PP.g + (parts[ix(ROW_PY, i)] >> 16u);
}

// Exact floor(sqrt(x)) for x < 2^62 (digit by digit).
fn isqrt64(x: u64) -> u64 {
    var op = x;
    var res = 0lu;
    var one = 1lu << 62u;
    while (one > op) {
        one = one >> 2u;
    }
    while (one != 0lu) {
        if (op >= res + one) {
            op = op - (res + one);
            res = (res >> 1u) + one;
        } else {
            res = res >> 1u;
        }
        one = one >> 2u;
    }
    return res;
}

// sign(v) * ((|v| * vm) // s), truncating toward zero. s >= 1.
fn scale_v(v: i64, vm: i64, s: u64) -> i64 {
    var a = v;
    if (a < 0li) {
        a = -a;
    }
    let q = i64((u64(a) * u64(vm)) / s);
    if (v < 0li) {
        return -q;
    }
    return q;
}

// Consult 23: a random heading of length ~16384, uniform in angle (two gauss draws, normalised).
fn walk_unit(i: u32) -> vec2<i64> {
    let a = gauss(i, 5001u);
    let b = gauss(i, 5003u);
    let s2 = a * a + b * b;
    if (s2 == 0li) {
        return vec2<i64>(16384li, 0li);
    }
    let s = isqrt64(u64(s2));
    return vec2<i64>(scale_v(a, 16384li, s), scale_v(b, 16384li, s));
}

// A heading as one word (never 0, so 0 can mean 'not drawn yet').
fn walk_pack(h: vec2<i64>) -> u32 {
    return u32(u64(h.x + 32768li)) | (u32(u64(h.y + 32768li)) << 16u);
}

fn walk_unpack(w: u32) -> vec2<i64> {
    return vec2<i64>(u2i(w & 65535u) - 32768li, u2i(w >> 16u) - 32768li);
}

// Workgroup sum of v (all 256 invocations must call it, in uniform control flow).
fn reduce_add(li: u32, v: u64) -> u64 {   // the sum over the workgroup, for thread 0 only: sixteen sums of sixteen, then the sum of those
    wa[li] = v;
    workgroupBarrier();
    var sum = v;
    if (li < 16u) {
        sum = wa[li * 16u];
        for (var k = 1u; k < 16u; k = k + 1u) { sum = sum + wa[li * 16u + k]; }
        wa[li * 16u] = sum;
    }
    workgroupBarrier();
    if (li == 0u) {
        for (var k = 1u; k < 16u; k = k + 1u) { sum = sum + wa[k * 16u]; }
    }
    workgroupBarrier();   // the next sum of the same pass may use the places again
    return sum;
}

fn reduce_two(li: u32, v: vec2<u64>) -> vec2<u64> {   // the sum over the workgroup, for thread 0 only: sixteen sums of sixteen, then the sum of those
    wt[li] = v;
    workgroupBarrier();
    var sum = v;
    if (li < 16u) {
        sum = wt[li * 16u];
        for (var k = 1u; k < 16u; k = k + 1u) { sum = sum + wt[li * 16u + k]; }
        wt[li * 16u] = sum;
    }
    workgroupBarrier();
    if (li == 0u) {
        for (var k = 1u; k < 16u; k = k + 1u) { sum = sum + wt[k * 16u]; }
    }
    workgroupBarrier();   // the next sum of the same pass may use the places again
    return sum;
}

// Inclusive workgroup prefix sum of v, in rows of sixteen: first within the row, then the rows before it (uniform control flow only).
fn scan256(li: u32, v: vec2<u32>) -> vec2<u32> {
    wv[li] = v;
    workgroupBarrier();
    let row = li & 240u;
    var run = v;
    for (var k = row; k < li; k = k + 1u) { run = run + wv[k]; }
    wv2[li] = run;
    workgroupBarrier();
    for (var k = 15u; k < row; k = k + 16u) { run = run + wv2[k]; }
    workgroupBarrier();
    return run;
}

// wc.mutate16 for one child: rows r0..r0+F-1 of parent i -> same rows of child j (columns sum to 65536).
fn mutate_into(i: u32, j: u32, r0: u32, base: u32) {
    var x: array<i64, 64>;
    var s: i64 = 0li;
    var best: i64 = -1li;
    var m: u32 = 0u;
    let ms = u2i(PP.ms16);
    for (var c = 0u; c < PP.f; c += 1u) {
        var y = u2i(parts[ix(r0 + c, i)]) + ((gauss(i, base + 2u * c) * ms) >> 16u);
        if (y < 0li) {
            y = 0li;
        }
        x[c] = y;
        s = s + y;
        if (y > best) {         // strict: the FIRST max wins (np.argmax)
            best = y;
            m = c;
        }
    }
    if (s == 0li) {
        let q = 65536u / PP.f;
        for (var c = 0u; c < PP.f; c += 1u) {
            parts[ix(r0 + c, j)] = q;
        }
        parts[ix(r0, j)] = q + (65536u - PP.f * q);
    } else {
        var tot = 0u;
        for (var c = 0u; c < PP.f; c += 1u) {
            let y = u32((u64(x[c]) * 65536lu) / u64(s));
            parts[ix(r0 + c, j)] = y;
            tot = tot + y;
        }
        parts[ix(r0 + m, j)] = parts[ix(r0 + m, j)] + (65536u - tot);
    }
}

// ------------------------------------------------------------------ 4. ABSORB

// 4a. Every alive particle adds its request to demand[c, cell].
@compute @workgroup_size(256)
fn p_demand(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (!is_alive(i)) {
        return;
    }
    let cell = cell_of(i);
    for (var c = 0u; c < PP.f; c += 1u) {
        let k = c * PP.gg + cell;
        let fv = u64(atomicLoad(&fld[k]));
        let req = req_of(i, c, fv);   // spec BP-1 v1.5 B4: demand is food only (harm is exposure, not in the field)
        if (req != 0lu) {
            atomicAdd(&demand[k], req);
        }
    }
}

// 4b. Grant = request, or the fair share req*fv//D when the cell is over-asked. Energy goes up.
@compute @workgroup_size(256)
fn p_grant(@builtin(global_invocation_id) gid: vec3<u32>,
           @builtin(local_invocation_index) li: u32) {
    let i = slot_id(gid);
    var tot: u64 = 0lu;
    var pz: u64 = 0lu;
    var hl: u64 = 0lu;
    var tu: u64 = 0lu;
    var hs: u64 = 0lu;   // spec BP-1 B3: harm granted (all channels)
    if (is_alive(i)) {
        let cell = cell_of(i);
        let rgr = ROW_A + 2u * PP.f;
        let e0 = u64(parts[ix(ROW_E, i)]);
        var room: u64 = 0lu;
        if (u64(PP.ecap_q) > e0) {
            room = u64(PP.ecap_q) - e0;
        }
        for (var c = 0u; c < PP.f; c += 1u) {
            let k = c * PP.gg + cell;
            let fv = u64(atomicLoad(&fld[k]));
            let req = req_of(i, c, fv);
            let rh = bp_harm(i, c, fv);   // spec BP-1 v1.5 B4: harm exposure, never scaled, never in the demand
            let d = atomicLoad(&demand[k]);
            var gr = req;
            if (d > fv) {
                gr = (req * fv) / d;
            }
            if (PP.ecap_q != 0u && !(CH.tox != 0u && c == 3u)) {   // spec FP1 E1: trim to the room under the cap, channel 0 first; the rest stays put (never for toxin, spec SA M2)
                if (gr > room) {
                    gr = room;
                }
                room = room - gr;
            }
            // the FULL food grant: p_apply takes it out of the field (spec BP-1 v1.5 B4: harm is not in the field)
            parts[ix(rgr + c, i)] = u32(gr);
            hs = hs + rh;
            if (CH.tox != 0u && c == 3u) {   // spec SA M2: toxin is used up and HURTS; ch3 is the last channel
                var loss = gr;
                if (loss > e0 + tot) {
                    loss = e0 + tot;
                }
                hl = loss;
                tu = gr;
                continue;
            }
            var dz: u64 = 0lu;
            if (CH.pf16 != 0u && CH.words != 0u) {   // spec PZ P4: d = (((gr * pf16) >> 16) * s) / 127
                dz = (((gr * u64(CH.pf16)) >> 16u) * sens(i, c)) / 127lu;
            }
            tot = tot + gr - dz;
            pz = pz + dz;
        }
        if (CH.bp != 0u && hs != 0lu) {   // spec BP-1 v1.5 B4: exposure: the creature
            var loss = hs;                // loses hs but never more than it has; the field keeps it
            if (loss > e0 + tot) {
                loss = e0 + tot;
            }
            hl = loss;
        }
        let en = u64(parts[ix(ROW_E, i)]) + tot - hl;
        if (en > M64) {
            atomicOr(&T.overflow, 1lu);
        }
        parts[ix(ROW_E, i)] = u32(en & M64);
    }
    let s = reduce_add(li, tot);
    if (li == 0u) {
        atomicAdd(&T.absorbed, s);
    }
    // The sums below are made only where the dials (the same for every thread) let their numbers be other than 0.
    if (CH.pf16 != 0u && CH.words != 0u) {   // spec PZ P5 (uniform control flow, like the call above)
        let sp = reduce_add(li, pz);
        if (li == 0u && sp != 0lu) {
            atomicAdd(&T.poisoned, sp);
        }
    }
    if (CH.tox != 0u || CH.bp != 0u) {   // spec SA M8 (uniform control flow, like the calls above)
        let sh = reduce_add(li, hl);
        if (li == 0u && sh != 0lu) {
            atomicAdd(&T.harm, sh);
        }
    }
    if (CH.tox != 0u) {
        let su = reduce_add(li, tu);
        if (li == 0u && su != 0lu) {
            atomicAdd(&T.toxused, su);
        }
    }
    if (CH.glog != 0u) {   // F3-lite (spec BP-1 v1.7, report only): food and harm received per guild label
        var gl = 5u;
        if (i < PP.cap) {
            gl = glab[i];
        }
        for (var g = 0u; g < 5u; g += 1u) {
            let fg = reduce_add(li, select(0lu, tot, gl == g));
            let hg = reduce_add(li, select(0lu, hl, gl == g));
            if (li == 0u && fg != 0lu) {
                atomicAdd(&GT[g], fg);
            }
            if (li == 0u && hg != 0lu) {
                atomicAdd(&GT[5u + g], hg);
            }
        }
    }
}

// 4c. Take the grants out of the field; reset demand to zero for the next step.
@compute @workgroup_size(256)
fn p_apply(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (!is_alive(i)) {
        return;
    }
    let cell = cell_of(i);
    let rgr = ROW_A + 2u * PP.f;
    for (var c = 0u; c < PP.f; c += 1u) {
        let k = c * PP.gg + cell;
        let gr = parts[ix(rgr + c, i)];
        if (gr != 0u) {
            atomicSub(&fld[k], gr);
        }
        atomicStore(&demand[k], 0lu);
    }
}

// ------------------------------------------------------------------ 5. WRITE

@compute @workgroup_size(256)
fn p_write(@builtin(global_invocation_id) gid: vec3<u32>,
           @builtin(local_invocation_index) li: u32) {
    let i = slot_id(gid);
    var tot: u64 = 0lu;
    var mk: u64 = 0lu;
    var s1: u64 = 0lu;   // spec TR1: ch1 waste carried this step
    var s3: u64 = 0lu;   // spec TR1: ch3 waste carried this step
    if (is_alive(i)) {
        let cell = cell_of(i);
        let rw = ROW_A + PP.f;
        let e = u64(parts[ix(ROW_E, i)]);
        let amount = (e * u64(PP.wf16)) >> 16u;
        for (var c = 0u; c < PP.f; c += 1u) {
            let wr = (amount * wshare(i, c)) >> 16u;   // spec BP-1 B1 (bp off or UNLINKED: the write recipe, as today)
            var sent: u64 = 0lu;   // spec TR1: share of ch1/ch3 waste carried into the world pool
            if (PS.carry16 != 0u && (c == 1u || c == 3u)) {
                sent = (wr * u64(PS.carry16)) >> 16u;
            }
            let keep = wr - sent;
            if (keep != 0lu) {
                let old = atomicAdd(&fld[c * PP.gg + cell], u32(keep));
                if (u64(old) + keep > M64) {
                    atomicOr(&T.overflow, 1lu);
                }
            }
            if (sent != 0lu) {
                if (c == 1u) { s1 = s1 + sent; } else { s3 = s3 + sent; }
            }
            tot = tot + wr;
        }
        var left = e - tot;
        if (CH.tox != 0u) {   // spec SA M4: the make cost of this step's toxin, destroyed, never below 0
            let wr3 = (amount * u64(parts[ix(rw + 3u, i)])) >> 16u;
            var x = (wr3 * u64(CH.mk16)) >> 16u;
            if (x > left) {
                x = left;
            }
            left = left - x;
            mk = x;
        }
        parts[ix(ROW_E, i)] = u32(left);
    }
    let s = reduce_add(li, tot);
    if (li == 0u) {
        atomicAdd(&T.written, s);
    }
    if (CH.tox != 0u) {
        let sm = reduce_add(li, mk);   // spec SA M8
        if (li == 0u && sm != 0lu) {
            atomicAdd(&T.made, sm);
        }
    }
    if (PS.carry16 != 0u) {
        let sc = reduce_two(li, vec2<u64>(s1, s3));   // spec TR1 (uniform control flow, like the calls above)
        if (li == 0u) {
            atomicAdd(&T.sent1, sc.x);
            atomicAdd(&T.sent3, sc.y);
        }
    }
}

// ------------------------------------------------------------------ 5b. SPEC BOND P3: THE ENERGY FLOW

// One snapshot after p_write: every living slot looks at its own six bonds
// and computes its own energy after the flows; parts is not written here, so all slots read the same copy.
@compute @workgroup_size(256)
fn b_flow(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (i >= PP.cap || !is_alive(i)) {
        return;
    }
    let e = u64(parts[ix(ROW_E, i)]);
    bflow[i * 2u] = u32(e);
    var after = e;
    if (BG.shut == 0u) {   // valves shut: every q is 0, before = after
        for (var k = 0u; k < 6u; k = k + 1u) {
            let j = bond[i * 6u + k];
            if (j == BNONE) {
                continue;
            }
            if (j >= PP.cap || !is_alive(j)) {
                continue;
            }
            // both partners work out the same q from the same snapshot; each writes only its own side
            let ej = u64(parts[ix(ROW_E, j)]);
            let vmin = u64(min(bgene[i * 10u + 1u], bgene[j * 10u + 1u]));   // body gene 1 = the valve
            if (e > ej) {   // 1/8 of the difference when the smaller valve is fully open; the richer gives
                after = after - (((e - ej) * vmin) >> 19u);
            } else {
                after = after + (((ej - e) * vmin) >> 19u);
            }
        }
    }
    bflow[i * 2u + 1u] = u32(after);
}

// A separate pass, so everybody reads the same snapshot of the flows.
@compute @workgroup_size(256)
fn b_flow2(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (i >= PP.cap || !is_alive(i)) {
        return;
    }
    parts[ix(ROW_E, i)] = bflow[i * 2u + 1u];
}

// ------------------------------------------------------------------ 5c. SPEC BOND P4: THE PULL

// One thread per living slot: the spring + damping of every bond, summed. isqrt64 is the exact square root.
@compute @workgroup_size(256)
fn b_pull(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (i >= PP.cap || !is_alive(i)) {
        return;
    }
    let vx = vget(parts[ix(ROW_VX, i)]);
    let vy = vget(parts[ix(ROW_VY, i)]);
    var px = 0li;
    var py = 0li;
    for (var k = 0u; k < 6u; k = k + 1u) {
        let j = bond[i * 6u + k];
        if (j == BNONE) {
            continue;
        }
        if (j >= PP.cap || !is_alive(j)) {   // only a table changed from outside can lead to a dead slot
            continue;
        }
        let bl = bond_look(i, j);
        if (!bl.ok) {
            continue;   // out of reach: no pull (P5 snaps it later)
        }
        var r = 0lu;
        if (bl.dx != 0li || bl.dy != 0li) {
            r = isqrt64(u64(bl.dx * bl.dx + bl.dy * bl.dy));
        }
        if (r != 0lu) {   // spring = T(D * (r - 65536), 4r); 0 when r = 0
            let rr = i64(r);
            px = px + tdiv(bl.dx * (rr - 65536li), 4li * rr);
            py = py + tdiv(bl.dy * (rr - 65536li), 4li * rr);
        }
        px = px + tdiv(bl.wx - vx, 32li);   // damping on the whole speed difference
        py = py + tdiv(bl.wy - vy, 32li);
    }
    // i32 holds it: a spring is at most a quarter of the distance, far below 2^31 for N under 4096
    bpull[i * 2u] = i32(px);
    bpull[i * 2u + 1u] = i32(py);
}

// ------------------------------------------------------------------ 6. MOVE + PAY, 7. DEATH

// spec v0.5 stage S0 senses: slot 0 = a random number (-127..127), the other 63 read 0.
// S1: slot 1 = food slope along u, slot 2 along v. LS1: S2 scramble, noise, const, shift. Since FP1 these are
// the DEFAULT ROWS of the sense table (gpu/senses.py); PP.senses/noise/konst/shift are no longer read here.
// spec FP1 S1: the value of LAYER on square sq: field channel 0..F-1, or 32 = this step's sunlight
// (spec BV2 v2: 34 = the copied forest cover, 35 = the living-creature count per square; 33 'energy' is NOT a
// square value -- b_senses reads parts ROW_E of the creature itself for it)
fn layer_at(layer: u32, sq: u32) -> i64 {
    if (layer == 32u) {
        return u2i(lt[sq]);
    }
    if (layer == 34u) {
        return u2i(trees[sq]);
    }
    if (layer == 35u) {
        return u2i(atomicLoad(&crowd[sq]));
    }
    return u2i(atomicLoad(&fld[layer * PP.gg + sq]));
}

// spec FP1 S2: relative slope = d * scale / (here + floor), cut toward zero, capped +-127
fn rel_sense(d: i64, here: i64, scale: u32, flr: u32) -> i32 {
    var m = (d * u2i(scale)) / (here + u2i(flr));
    if (m > 127li) {
        m = 127li;
    }
    if (m < -127li) {
        m = -127li;
    }
    return i32(m);
}

// spec CH1: gain of channel c = signed byte (c % 4) of genome word c / 4 (gains come first in the genome)
fn gain(i: u32, c: u32) -> i64 {
    let w = gene[i * CH.words + c / 4u];
    return i64(bitcast<i32>(w << (24u - 8u * (c % 4u))) >> 24u);
}

// spec PZ P2: poison sensitivity of channel c = max(signed byte c % 4 of genome word words(F) + c / 4, 0);
// words(F) = (CH.words - 1) / 2 because the genome is gains words, then poison words, then one glue word.
fn sens(i: u32, c: u32) -> u64 {
    let w = gene[i * CH.words + (CH.words - 1u) / 2u + c / 4u];
    let b = bitcast<i32>(w << (24u - 8u * (c % 4u))) >> 24u;
    return u64(max(b, 0));
}

// spec SA M2: what creature i asks from channel c on a square holding fv. Channel 3 with toxin on: the harm
// request (tolerance tau lowers it); every other case: today's absorb-recipe request, unchanged.
fn req_of(i: u32, c: u32, fv: u64) -> u64 {
    if (CH.tox != 0u && c == 3u) {
        let tau = sens(i, 3u);
        return (((((fv * u64(PP.ar16)) >> 16u) * u64(CH.hz16)) >> 16u) * (127lu - tau)) / 127lu;
    }
    return (fv * (u64(parts[ix(ROW_A + c, i)]) * u64(PP.ar16))) >> 32u;
}

// spec BP-1 B1: creature i's write share on channel c /65536 (linked: its absorb weight on the ring source)
fn wshare(i: u32, c: u32) -> u64 {
    if (CH.bp != 0u && CH.link != 0u) {
        return u64(parts[ix(ROW_A + (c + 3u) % 4u, i)]);
    }
    return u64(parts[ix(ROW_A + PP.f + c, i)]);
}

// spec BP-1 B3: the HARM request of creature i on channel c of a square holding fv (0 unless c harms).
// immunity = min(1, make share + eat share); same scale as food; floor at each shift, in this order.
fn bp_harm(i: u32, c: u32, fv: u64) -> u64 {
    if (CH.bp == 0u || ((CH.hmask >> c) & 1u) == 0u) {
        return 0lu;
    }
    var imm = min(65536lu, u64(parts[ix(ROW_A + c, i)]) + wshare(i, c));
    if (CH.noimm != 0u) {
        imm = 0lu;
    }
    return (((((fv * u64(PP.ar16)) >> 16u) * u64(CH.bhz16)) >> 16u) * (65536lu - imm)) >> 16u;
}

// spec SA M6: mutate the chemistry genes of child j in place: gains bytes 0..F-1 (words 0..) and the tolerance
// byte (byte 3 of the first poison word). Each byte: chance cjump16 to be redrawn; else chance cmut16 to step by a
// uniform -csize..+csize (as brain.wgsl copy_mutate: a drawn 0 leaves it as it is); clip -127..127 (tolerance 0..127).
fn mutate_genes(j: u32) {
    let nw = (CH.words - 1u) / 2u;
    let span = 2u * CH.csize + 1u;
    for (var c = 0u; c <= PP.f; c += 1u) {
        var w = c / 4u;
        var sh = 8u * (c % 4u);
        var lo: i32 = -127;
        if (c == PP.f) {
            w = nw;
            sh = 24u;
            lo = 0;
        }
        let wi = j * CH.words + w;
        var b = bitcast<i32>(gene[wi] << (24u - sh)) >> 24u;
        let hj = h3(j, 0x5A5A0000u + 2u * c);
        let hm = h3(j, 0x5A5A0001u + 2u * c);
        if ((hj & 0xffffu) < CH.cjump16) {
            if (c == PP.f) {
                b = i32((hj >> 16u) % 128u);
            } else {
                b = i32((hj >> 16u) % 255u) - 127;
            }
        } else if ((hm & 0xffffu) < CH.cmut16) {
            b = b + i32((hm >> 16u) % span) - i32(CH.csize);
        }
        b = clamp(b, lo, 127);
        gene[wi] = (gene[wi] & ~(0xffu << sh)) | ((bitcast<u32>(b) & 0xffu) << sh);
    }
}

// spec LS1 B1 scrambled control, per row: size kept, sign random per creature, step and salt
fn scramble(v: i32, flags: u32, salt: u32, i: u32) -> i32 {
    if ((flags & 2u) == 0u) {
        return v;
    }
    var s = abs(v);
    if ((h3(i, salt) & 1u) == 1u) {
        s = -s;
    }
    return s;
}

// spec BV2 v2 (job e): the per-square count of LIVING creatures, layer 35. The host clears crowd before this
// dispatch; every living slot adds 1 at cell_of(i) (atomics: the sum never depends on thread order).
@compute @workgroup_size(256)
fn p_crowd(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (i < PP.cap && is_alive(i)) {
        atomicAdd(&crowd[cell_of(i)], 1u);
    }
}

// spec FP1 S1: senses from the TABLE (PP.rows). Every slot < cap: noise and constant rows, other inputs 0;
// the sensing rows only for living creatures. Default rows (gpu/senses.py default_text) = spec v0.6 C1 + LS1, bit for bit.
@compute @workgroup_size(256)
fn b_senses(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (i < PP.cap) {
        // inputs without a table row stay 0: the host clears bx when the table is written (zeroing here was 10 ms a step)
        let alive = is_alive(i);
        var sq = 0u;
        if (alive) {
            sq = cell_of(i);
        }
        for (var k = 0u; k < PP.n_rows; k++) {
            let row = PP.rows[k];
            let slot = row.x & 255u;
            let kind = (row.x >> 8u) & 255u;
            let layer = (row.x >> 16u) & 255u;
            let flags = row.x >> 24u;
            var v: i32 = 0;
            if (kind == 1u) {   // noise (spec LS1 B2; salt 9 = today)
                let r = i32(h3(i, row.z) % 255u) - 127;
                v = (r * i32(row.y)) / 127;   // i32 / cuts toward zero
            } else if (kind == 2u) {   // constant (spec LS1 B4)
                v = bitcast<i32>(row.y);
            } else if (alive) {
                if (kind == 3u || kind == 4u) {   // slope / relative slope along u (dirs 0, 1) or v (dirs 2, 3)
                    let d0 = (flags & 1u) * 2u;
                    let d = layer_at(layer, nbr[sq * 4u + d0]) - layer_at(layer, nbr[sq * 4u + d0 + 1u]);
                    if (kind == 3u) {
                        v = scramble(slope_sense(d, row.y), flags, row.z, i);
                    } else {
                        v = scramble(rel_sense(d, layer_at(layer, sq), row.y, row.z), flags, row.w, i);
                    }
                } else if (kind == 5u) {   // level here
                    v = i32(min(u64(layer_at(layer, sq)) >> row.y, 127lu));
                } else if (kind == 6u) {   // own energy: at_split at the split threshold, capped 127
                    v = i32(min(u64(parts[ix(ROW_E, i)]) * u64(row.y) / u64(PP.split_q), 127lu));
                } else if (kind == 7u) {   // spec BV2 v2 clevel: centred level of the layer (i64 math)
                    var raw = i64(parts[ix(ROW_E, i)]);   // layer 33 energy: the creature's OWN energy
                    if (layer != 33u) {
                        raw = layer_at(layer, sq);
                    }
                    if ((flags & 4u) != 0u) {   // others: the raw layer value minus 1
                        raw = raw - 1li;
                    }
                    var c = (raw - i64(row.y)) * 32li;
                    var lv = c / i64(row.z);   // i64 division cuts toward zero, as level_value
                    if (lv > 127li) {
                        lv = 127li;
                    }
                    if (lv < -127li) {
                        lv = -127li;
                    }
                    lv = lv - i64(bitcast<i32>(row.w));   // centre (w lane: i32 two's complement)
                    if (lv > 127li) {
                        lv = 127li;
                    }
                    if (lv < -127li) {
                        lv = -127li;
                    }
                    v = i32(lv);
                }
            }
            bx[i * 64u + slot] = bitcast<u32>(v);
        }
    }
}

// --------------------------------------------------- 6b. SPEC BV2 v2 V6: THE SCRAMBLED-SENSES CONTROL ARM
// Every LIVING slot i reads its INFORMATIVE rows (slots 1, 2 and 4..19, its own energy row 6 included) from ONE
// donor d = LIST[hash3(SCR_SALT, PS.t, i) % n_alive], the other rows (0 noise, 3 const, 20..63) its own; dead
// slots stay theirs. LIST is the living slots in ascending slot order, built below in the style of the births
// free_list (ranks + block sums + a scatter: a deterministic order, no atomic append). This is NOT the LS1 B1
// sign scramble of the fn scramble() above (the rel 'scramble' key), which stays as it is.
const SCR_SALT: u32 = 0x53435200u;   // spec BV2 v2 V6 donor salt

fn scr_row(r: u32) -> bool {   // the informative rows: 1, 2 and 4..19 (3 = the constant row is not informative)
    return r == 1u || r == 2u || (r >= 4u && r <= 19u);
}

// 6b-1. Ranks of the living slots: scan[i] = (exclusive rank in the block, flag << 31), blocks[b] = its sum.
@compute @workgroup_size(256)
fn sl_local(@builtin(global_invocation_id) gid: vec3<u32>,
            @builtin(local_invocation_index) li: u32) {
    let i = slot_id(gid);
    var fl = vec2<u32>(0u, 0u);
    if (i < PP.cap && is_alive(i)) {
        fl.x = 1u;
    }
    let inc = scan256(li, fl);
    let exc = inc - fl;
    if (i < PP.cap) {
        scan[i] = vec2<u32>(exc.x | (fl.x << 31u), 0u);
    }
    let b = i >> 8u;
    if (li == 255u && b < PP.n_blocks) {
        blocks[b] = vec2<u32>(inc.x, 0u);
    }
}

// 6b-2. ONE workgroup: the block sums become exclusive offsets; blocks[n_blocks].x and slistn[0] = n_alive.
@compute @workgroup_size(256)
fn sl_blocks(@builtin(local_invocation_index) li: u32) {
    let nb = PP.n_blocks;
    let ch = (nb + 255u) / 256u;
    let j0 = li * ch;
    let j1 = min(j0 + ch, nb);
    var acc = vec2<u32>(0u, 0u);
    for (var j = j0; j < j1; j += 1u) {
        acc = acc + blocks[j];
    }
    let inc = scan256(li, acc);
    var run = inc - acc;
    for (var j = j0; j < j1; j += 1u) {
        let v = blocks[j];
        blocks[j] = vec2<u32>(run.x, 0u);
        run = run + v;
    }
    if (li == 255u) {
        blocks[nb] = vec2<u32>(inc.x, 0u);
        slistn[0] = inc.x;
    }
}

// 6b-3. slist[k] = the k-th living slot, lowest first: the donor list of the step.
@compute @workgroup_size(256)
fn sl_scatter(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (i >= PP.cap) {
        return;
    }
    let sc = scan[i].x;
    if ((sc & FLAG) != 0u) {
        let k = (sc & LOW31) + blocks[i >> 8u].x;
        slist[k] = i;
        blist[2u * k] = i;   // the brains' LIST: who thinks this step (the births overwrite it later in the step)
    }
}

// 6b-4. The scratch: X'[i] = the DONOR's informative rows, every other row the slot's own (dead slots too).
// The host then copies sx over bx, so EVERY donor is read from its own UNSCRAMBLED X of this very step.
@compute @workgroup_size(256)
fn b_scr_fill(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (i >= PP.cap) {
        return;
    }
    let na = slistn[0];
    var d = i;
    var take = false;
    if (is_alive(i) && na > 0u) {
        d = slist[hash3(SCR_SALT, PS.t, i) % na];
        take = true;
    }
    let dbase = d * 64u;
    let base = i * 64u;
    for (var r = 0u; r < 64u; r += 1u) {
        var v = bx[base + r];
        if (take && scr_row(r)) {
            v = bx[dbase + r];
        }
        sx[base + r] = v;
    }
}

// spec GLOBE-DIRECTIONS: x / 16384 rounded to the nearest, halves away from zero.
// Written out with the size and the sign: >> on a negative number rounds down.
fn compass_round(x: i32) -> i32 {
    let a = select(x, -x, x < 0);
    let r = (a + 8192) / 16384;
    return select(r, -r, x < 0);
}

fn compass_round64(x: i64) -> i64 {
    let a = select(x, -x, x < 0li);
    let r = (a + 8192li) / 16384li;
    return select(r, -r, x < 0li);
}

// One pair of senses to (east, north) by this square's table row, capped at 127
// on the larger side, cut toward zero, so the direction stays.
fn compass_turn(sq: u32, su: i32, sv: i32) -> vec2<i32> {
    let base = 168u + sq * 4u;
    let j00 = em[base]; let j01 = em[base + 1u];
    let j10 = em[base + 2u]; let j11 = em[base + 3u];
    var east = compass_round(j00 * su + j01 * sv);
    var north = compass_round(j10 * su + j11 * sv);
    let ae = select(east, -east, east < 0);
    let an = select(north, -north, north < 0);
    let m = max(ae, an);
    if (m > 127) {
        east = (east * 127) / m;
        north = (north * 127) / m;
    }
    return vec2<i32>(east, north);
}

// spec GLOBE-DIRECTIONS: after every sense is written (and the scrambled senses and
// the touch sense) and before the brain thinks, each pair is turned in place. Living
// creatures only: a dead slot keeps old numbers and is left alone. It must not run
// twice on the same rows; b_senses and sense() write them afresh at each step.
@compute @workgroup_size(256)
fn c_in(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (!is_alive(i)) { return; }
    let sq = cell_of(i);
    for (var k = 0u; k < PP.n_rows; k++) {
        let row = PP.rows[k];
        let kind = (row.x >> 8u) & 255u;
        let flags = (row.x >> 24u) & 255u;
        if ((kind == 3u || kind == 4u) && (flags & 1u) == 0u) {
            let slot_u = row.x & 255u;
            let slot_v = PP.rows[k + 1u].x & 255u;
            let su = bitcast<i32>(bx[i * 64u + slot_u]);
            let sv = bitcast<i32>(bx[i * 64u + slot_v]);
            let turned = compass_turn(sq, su, sv);
            bx[i * 64u + slot_u] = bitcast<u32>(turned.x);
            bx[i * 64u + slot_v] = bitcast<u32>(turned.y);
        }
    }
    if ((PS.compass & 2u) != 0u) {   // bodies take room: touch slots 20 and 21 are a pair too
        let su = bitcast<i32>(bx[i * 64u + 20u]);
        let sv = bitcast<i32>(bx[i * 64u + 21u]);
        let turned = compass_turn(sq, su, sv);
        bx[i * 64u + 20u] = bitcast<u32>(turned.x);
        bx[i * 64u + 21u] = bitcast<u32>(turned.y);
    }
}

@compute @workgroup_size(256)
fn p_move_death(@builtin(global_invocation_id) gid: vec3<u32>,
                @builtin(local_invocation_index) li: u32) {
    let i = slot_id(gid);
    var paid: u64 = 0lu;
    var tcs: u64 = 0lu;
    var det: u64 = 0lu;
    var dead: u64 = 0lu;
    var upi: i64 = 0li;   // spec BV2 v2 (V11): this slot's upkeep bc_u * h / 4 - 4 * bc_u (report: upu)
    var upu: u64 = 0lu;   // spec BV2 v2 (V11): this slot's reported upkeep bc_u * h / 4
    if (is_alive(i)) {
        let g = PP.g;
        let px = parts[ix(ROW_PX, i)];
        let py = parts[ix(ROW_PY, i)];
        let sq = cell_of(i);
        // channel 0 of the 4 neighbour squares (+u, -u, +v, -v) via the nbr table (crosses cube edges)
        let fxp = u2i(atomicLoad(&fld[nbr[sq * 4u + 0u]]));
        let fxm = u2i(atomicLoad(&fld[nbr[sq * 4u + 1u]]));
        let fyp = u2i(atomicLoad(&fld[nbr[sq * 4u + 2u]]));
        let fym = u2i(atomicLoad(&fld[nbr[sq * 4u + 3u]]));
        let tg = u2i(PP.tg16);
        var tx = ((fxp - fxm) * tg) >> 21u;
        var ty = ((fyp - fym) * tg) >> 21u;
        if (PP.follow != 0u && (fam[i] % 10u) >= PP.follow) {   // spec CT1: a wanderer family feels no pull
            tx = 0li;
            ty = 0li;
        }
        if (PP.brains != 0u && PP.bpull == 0u) {   // spec v0.5 D4: the brain's push replaces the pull up the food slope
            let o0 = i64(bitcast<i32>(bout[i * PP.bo_n]));       // spec BV2 v2: stride 16 for v2
            let o1 = i64(bitcast<i32>(bout[i * PP.bo_n + 1u]));
            if ((PS.compass & 1u) != 0u) {   // spec GLOBE-DIRECTIONS: the push is east and north; back to the face
                let base = 168u + sq * 4u;
                let j00 = i64(em[base]); let j01 = i64(em[base + 1u]);
                let j10 = i64(em[base + 2u]); let j11 = i64(em[base + 3u]);
                let pq = u2i(PP.push_q);
                tx = compass_round64((j11 * o0 - j01 * o1) * pq);
                ty = compass_round64((j00 * o1 - j10 * o0) * pq);
            } else {
                tx = o0 * u2i(PP.push_q);
                ty = o1 * u2i(PP.push_q);
            }
        }
        let wmode = PP.walk >> 24u;
        var wh = vec2<i64>(0li, 0li);
        if (wmode != 0u) {   // consult 23: a blind walk replaces the brain push (bp_on worlds: glab holds 2 * cap words)
            var hw = 0u;
            if (wmode == 1u) {
                hw = glab[PP.cap + i];
            }
            if (hw == 0u) {   // mode 2 every step; mode 1 only at day 0 and on a newborn's first step
                wh = walk_unit(i);
            } else {
                wh = walk_unpack(hw);
            }
            let wq = u2i(PP.walk & 0xFFFFFFu);
            tx = (wh.x * wq) / 16384li;
            ty = (wh.y * wq) / 16384li;
        }
        // spec CH1 PUSH ORDER (fixed; later layers slot in here): smell pull or brain push, + chem push,
        // (+ the bond spring force when bonds exist), THEN the VLIM / vmax clamps, THEN the speed^2 cost.
        if (CH.k != 0u) {
            var sx: i64 = 0li;
            var sy: i64 = 0li;
            for (var c = 0u; c < PP.f; c++) {
                let g = gain(i, c);
                if (g != 0li) {
                    let here = layer_at(c, sq);
                    let ru = rel_sense(layer_at(c, nbr[sq * 4u + 0u]) - layer_at(c, nbr[sq * 4u + 1u]), here, CH.scale, CH.flr);
                    let rv = rel_sense(layer_at(c, nbr[sq * 4u + 2u]) - layer_at(c, nbr[sq * 4u + 3u]), here, CH.scale, CH.flr);
                    sx = sx + g * i64(ru);
                    sy = sy + g * i64(rv);
                }
            }
            var cx = (sx * i64(CH.k)) >> 16u;
            var cy = (sy * i64(CH.k)) >> 16u;
            if (CH.scr != 0u) {   // spec CH1b: size kept, sign random per creature, step and axis
                if (cx < 0li) { cx = -cx; }
                if (cy < 0li) { cy = -cy; }
                if ((h3(i, 4001u) & 1u) == 1u) { cx = -cx; }
                if ((h3(i, 4002u) & 1u) == 1u) { cy = -cy; }
            }
            tx = tx + cx;
            ty = ty + cy;
        }
        let vd = u2i(PP.vd16);
        let nz = u2i(PP.n16);
        var vx = ((vget(parts[ix(ROW_VX, i)]) * vd) >> 16u) + tx + ((gauss(i, 1u) * nz) >> 16u);
        var vy = ((vget(parts[ix(ROW_VY, i)]) * vd) >> 16u) + ty + ((gauss(i, 3u) * nz) >> 16u);
        if (BG.bonds != 0u) {   // spec BOND P4: the pull joins here, before the VLIM clip and the cost of moving
            vx = vx + i64(bpull[i * 2u]);
            vy = vy + i64(bpull[i * 2u + 1u]);
        }
        if (vx > VLIM) {
            vx = VLIM;
        }
        if (vx < -VLIM) {
            vx = -VLIM;
        }
        if (vy > VLIM) {
            vy = VLIM;
        }
        if (vy < -VLIM) {
            vy = -VLIM;
        }
        let vm = u2i(PP.vmax16);
        let s2 = vx * vx + vy * vy;
        if (s2 > vm * vm) {
            let s = isqrt64(u64(s2));
            vx = scale_v(vx, vm, s);
            vy = scale_v(vy, vm, s);
        }
        // spec SPACING A2: with spacing on (BG.pad2 = small moves per step) nobody moves here: the
        // wanted speed W is worked out and paid for as today, the place is unchanged and the speed
        // row holds W; the spacing passes make the way after the deaths, so leftover energy of a
        // dead one lands on the square it stood on. Off (pad2 = 0) this is exactly today's move.
        var nf = parts[ix(ROW_FACE, i)];
        var npx = px;
        var npy = py;
        if (BG.pad2 == 0u) {
            let r = cross(nf, u2i(px) + vx, u2i(py) + vy, vx, vy);
            if (wmode == 1u) {   // the heading turns with the face axes at a cube edge, like the velocity
                let rh = cross(nf, u2i(px) + vx, u2i(py) + vy, wh.x, wh.y);
                glab[PP.cap + i] = walk_pack(vec2<i64>(rh.vu, rh.vv));
            }
            vx = r.vu;
            vy = r.vv;
            npx = u32(r.a);
            npy = u32(r.b);
            nf = r.f;
        }
        parts[ix(ROW_FACE, i)] = nf;
        parts[ix(ROW_PX, i)] = npx;
        parts[ix(ROW_PY, i)] = npy;
        parts[ix(ROW_VX, i)] = vbits(vx);
        parts[ix(ROW_VY, i)] = vbits(vy);
        // pay: basal + move cost on the FINAL velocity
        let s2c = u64(vx * vx + vy * vy);
        var tc: u64 = 0lu;
        if (CH.tox != 0u) {   // spec SA M5: running cost of tolerance, paid like the basal cost
            tc = (((u64(PP.cb_q) * u64(CH.tc16)) >> 16u) * sens(i, 3u)) / 127lu;
        }
        tcs = tc;
        if (PP.bc_u != 0u) {   // spec BV2 v2 (V11): upkeep, paid like the basal cost; h is a multiple of 4
            upi = (u2i(PP.bc_u) * u2i(bhv[i])) / 4li - 4li * u2i(PP.bc_u);
            upu = u64((u2i(PP.bc_u) * u2i(bhv[i])) / 4li);   // the whole brain's upkeep, every payer (report)
        }
        var c64 = i64(u64(PP.cb_q)) + i64((s2c * u64(PP.cm16)) >> 28u) + i64(tc) + upi;
        if (c64 < 0li) {
            c64 = 0li;
        }
        var cost = u64(c64);
        if (BG.on != 0u && BG.test16 != 0u) {   // spec GENES (G5): the test gene d = gene0 * test16 / 65536 cuts this step's cost
            let d = (u64(bgene[i * 10u]) * u64(BG.test16)) >> 16u;
            cost = cost - ((cost * d) >> 16u);
        }
        var e = u64(parts[ix(ROW_E, i)]);
        var pay = cost;
        if (e < pay) {
            pay = e;
        }
        e = e - pay;
        paid = pay;
        if (e < u64(PP.death_q)) {
            // leftover energy -> detritus channel 1 at the NEW cell
            if (e != 0lu) {
                let nc = nf * g * g + (npx >> 16u) * g + (npy >> 16u);
                let old = atomicAdd(&fld[PP.gg + nc], u32(e));
                if (u64(old) + e > M64) {
                    atomicOr(&T.overflow, 1lu);
                }
            }
            det = e;
            dead = 1lu;
            e = 0lu;
            parts[ix(ROW_ALIVE, i)] = 0u;
        }
        parts[ix(ROW_E, i)] = u32(e);
    }
    // nobody pays more than it has, so 256 payments stay below 2^40: the deaths are counted above bit 48 of the same sum
    let s_pd = reduce_two(li, vec2<u64>(paid + (dead << 48u), det));
    if (li == 0u) {
        atomicAdd(&T.metabolism, s_pd.x & 281474976710655lu);
        atomicAdd(&T.deaths, s_pd.x >> 48u);
        atomicAdd(&T.detritus, s_pd.y);
    }
    if (CH.tox != 0u) {
        let s_tc = reduce_add(li, tcs);   // spec SA M5 (report only)
        if (li == 0u && s_tc != 0lu) {
            atomicAdd(&T.tolcost, s_tc);
        }
    }
    if (PP.bc_u != 0u) {
        let s_upu = reduce_add(li, upu);   // spec BV2 v2 (V11): upkeep sum over payers (report only)
        if (li == 0u && s_upu != 0lu) {
            atomicAdd(&T.brainup, s_upu);
        }
    }
    if (CH.glog != 0u) {   // F3-lite (spec BP-1 v1.7, report only): deaths per guild label
        var gl = 5u;
        if (i < PP.cap) {
            gl = glab[i];
        }
        for (var g = 0u; g < 5u; g += 1u) {
            let dg = reduce_add(li, select(0lu, dead, gl == g));
            if (li == 0u && dg != 0lu) {
                atomicAdd(&GT[10u + g], dg);
            }
        }
    }
}

// ------------------------------------------------------------------ 7b. SPEC BOND P5: LETTING GO

// After p_move_death, before births. EVERY slot i < cap, also dead ones, looks at its own six places with
// the new positions; each slot writes only its own places. A bond ends by death when either partner is
// dead, else it snaps when out of reach or farther than 4 squares. Each bond is counted once, only where
// i < j; a dead slot's places all become NONE (it still counts the bonds it ends, so the book holds).
@compute @workgroup_size(256)
fn b_clear(@builtin(global_invocation_id) gid: vec3<u32>,
           @builtin(local_invocation_index) li: u32) {
    let i = slot_id(gid);
    var died: u64 = 0lu;
    var snap: u64 = 0lu;
    if (i < PP.cap) {
        if (!is_alive(i)) {   // P5 1: a dead slot's six places all become NONE
            for (var k = 0u; k < 6u; k = k + 1u) {
                let j = bond[i * 6u + k];
                if (j != BNONE) {
                    bond[i * 6u + k] = BNONE;
                    if (i < j) {
                        died = died + 1lu;
                    }
                }
            }
        } else {
            for (var k = 0u; k < 6u; k = k + 1u) {
                let j = bond[i * 6u + k];
                if (j == BNONE) {
                    continue;
                }
                if (j >= PP.cap || !is_alive(j)) {   // P5 1: either partner dead -> ended by death
                    bond[i * 6u + k] = BNONE;
                    if (i < j) {
                        died = died + 1lu;
                    }
                } else {
                    let bl = bond_look(i, j);   // P5 2: with the NEW positions
                    var end = !bl.ok;   // out of reach: the bond snaps
                    if (!end) {
                        let d2 = bl.dx * bl.dx + bl.dy * bl.dy;
                        let lim = 4li * 65536li;
                        end = d2 > lim * lim;   // farther than 4 squares: snapped
                    }
                    if (end) {
                        bond[i * 6u + k] = BNONE;
                        if (i < j) {
                            snap = snap + 1lu;
                        }
                    }
                }
            }
        }
    }
    let sd = reduce_add(li, died + (snap << 32u));   // at most six each: two counts in one sum
    if (li == 0u && sd != 0lu) {
        atomicAdd(&T.bdied, sd & M64);
        atomicAdd(&T.bsnap, sd >> 32u);
    }
}

// ------------------------------------------------------------------ 8-9. SPLIT FLAGS + BIRTHS (prefix sum)

// 8a. Per-block ranks: scan[i] = (rank among splitters, rank among free slots) inside the block, bit 31 = flag.
@compute @workgroup_size(256)
fn s_local(@builtin(global_invocation_id) gid: vec3<u32>,
           @builtin(local_invocation_index) li: u32) {
    let i = slot_id(gid);
    var fl = vec2<u32>(0u, 0u);
    if (i < PP.cap) {
        let al = parts[ix(ROW_ALIVE, i)];
        if (al == 1u && parts[ix(ROW_E, i)] >= PP.split_q
            && (PP.brains == 0u || PP.bngate != 0u || bitcast<i32>(bout[i * PP.bo_n + 2u]) > 0)) {
            fl.x = 1u;
        }
        if (al == 0u) {
            fl.y = 1u;
        }
    }
    let inc = scan256(li, fl);
    let exc = inc - fl;
    if (i < PP.cap) {
        scan[i] = vec2<u32>(exc.x | (fl.x << 31u), exc.y | (fl.y << 31u));
    }
    let b = i >> 8u;
    if (li == 255u && b < PP.n_blocks) {
        blocks[b] = inc;
    }
}

// 8b. ONE workgroup: block sums -> exclusive block offsets; blocks[n_blocks] = (n_split, n_free).
@compute @workgroup_size(256)
fn s_blocks(@builtin(local_invocation_index) li: u32) {
    let nb = PP.n_blocks;
    let ch = (nb + 255u) / 256u;
    let j0 = li * ch;
    let j1 = min(j0 + ch, nb);
    var acc = vec2<u32>(0u, 0u);
    for (var j = j0; j < j1; j += 1u) {
        acc = acc + blocks[j];
    }
    let inc = scan256(li, acc);
    var run = inc - acc;
    for (var j = j0; j < j1; j += 1u) {
        let v = blocks[j];
        blocks[j] = run;
        run = run + v;
    }
    if (li == 255u) {
        blocks[nb] = inc;
        atomicAdd(&T.n_split, u64(inc.x));
        atomicAdd(&T.n_free, u64(inc.y));
    }
}

// 8c. free_list[k] = the k-th free slot (lowest first).
@compute @workgroup_size(256)
fn s_scatter(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (i >= PP.cap) {
        return;
    }
    let sc = scan[i].y;
    if ((sc & FLAG) != 0u) {
        free_list[(sc & LOW31) + blocks[i >> 8u].y] = i;
    }
}

// 9. The k-th splitter (slot order) fills free_list[k] if k < n_free. Uses ONLY the scan flags (never another
// slot's live alive/e), and a child slot is never a parent, so no two threads touch the same slot.
@compute @workgroup_size(256)
fn s_birth(@builtin(global_invocation_id) gid: vec3<u32>,
           @builtin(local_invocation_index) li: u32) {
    let i = slot_id(gid);
    var born: u64 = 0lu;
    if (i < PP.cap) {
        let sc = scan[i].x;
        if ((sc & FLAG) != 0u) {
            let k = (sc & LOW31) + blocks[i >> 8u].x;
            if (k < blocks[PP.n_blocks].y) {
                let j = free_list[k];
                let e = parts[ix(ROW_E, i)];
                let ce = e >> 1u;
                parts[ix(ROW_E, i)] = e - ce;
                parts[ix(ROW_E, j)] = ce;
                parts[ix(ROW_ALIVE, j)] = 1u;
                fam[j] = fam[i];   // spec LS1 F1: the child joins its parent's family (always)
                if (BG.on != 0u) {   // spec GENES (G3, G4): the child copies the parent's genes with mutation + its label
                    lin[j] = lin[i];
                    for (var g = 0u; g < 10u; g++) {   // the parent's genes, never written; gauss draws from the parent
                        var y = u2i(bgene[i * 10u + g]) + ((gauss(i, 6000u + 2u * g) * u2i(BG.ms16)) >> 16u);
                        if (y < 0li) {
                            y = 0li;
                        }
                        if (y > 65536li) {
                            y = 65536li;
                        }
                        bgene[j * 10u + g] = u32(y);
                    }
                }
                if (BG.bonds != 0u) {   // spec BOND P6: new bonds at birth, after the child's genes are written
                    for (var k = 0u; k < 6u; k = k + 1u) {
                        bond[j * 6u + k] = BNONE;   // a reused slot keeps no old bond
                    }
                    let stay = bgene[j * 10u];   // the CHILD's stay (gene 0), never the parent's
                    if ((h3(i, 6020u) & 65535u) < stay) {   // 0 never stays, 65536 always does
                        var k = 0u;
                        while (k < 6u && bond[i * 6u + k] != BNONE) {
                            k = k + 1u;
                        }
                        if (k < 6u) {   // the child's slot goes into the parent's FIRST empty place
                            bond[i * 6u + k] = j;
                            bond[j * 6u] = i;
                            atomicAdd(&T.bmade, 1lu);
                        } else {
                            atomicAdd(&T.bfull, 1lu);   // wants to stay, parent full: single, counted
                        }
                    }
                }
                if (CH.glog != 0u) {   // F3-lite (spec BP-1 v1.7): the child takes its parent's guild label
                    glab[j] = glab[i];
                }
                if ((PP.walk >> 24u) == 1u) {   // consult 23: a newborn draws its own heading on its first step
                    glab[PP.cap + j] = 0u;
                }
                parts[ix(ROW_VX, j)] = 0u;
                parts[ix(ROW_VY, j)] = 0u;
                let so = u2i(PP.so16);
                let cr = cross(parts[ix(ROW_FACE, i)], u2i(parts[ix(ROW_PX, i)]) + ((gauss(i, 5u) * so) >> 16u),
                               u2i(parts[ix(ROW_PY, i)]) + ((gauss(i, 7u) * so) >> 16u), 0li, 0li);
                parts[ix(ROW_FACE, j)] = cr.f;
                parts[ix(ROW_PX, j)] = u32(cr.a);
                parts[ix(ROW_PY, j)] = u32(cr.b);
                mutate_into(i, j, ROW_A, 16u);
                mutate_into(i, j, ROW_A + PP.f, 144u);
                for (var w = 0u; w < CH.words; w++) {   // spec CH1: the child copies the WHOLE chemistry genome
                    gene[j * CH.words + w] = gene[i * CH.words + w];
                }
                if (CH.words != 0u && (CH.cmut16 != 0u || CH.cjump16 != 0u)) {   // spec SA M6
                    mutate_genes(j);
                }
                if (CH.words != 0u && PP.f > 2u) {   // spec PZ P6: births per family, by the child's gain g2
                    let g2 = gain(j, 2u);
                    if (g2 > 0li) {
                        atomicAdd(&T.births_a, 1lu);
                    } else if (g2 < 0li) {
                        atomicAdd(&T.births_b, 1lu);
                    }
                }
                born = 1lu;
                if (PP.brains != 0u || CH.blog != 0u) {   // spec v0.5 D6 + spec BP-RUN births log
                    blist[2u * k] = j;
                    blist[2u * k + 1u] = i;
                }
            }
        }
    }
    let s = reduce_add(li, born);
    if (li == 0u) {
        atomicAdd(&T.births, s);
    }
}

// ------------------------------------------------------------------ 10. TOTALS

@compute @workgroup_size(256)
fn sum_parts(@builtin(global_invocation_id) gid: vec3<u32>,
             @builtin(local_invocation_index) li: u32) {
    let i = slot_id(gid);
    var ev: u64 = 0lu;
    var al: u64 = 0lu;
    if (is_alive(i)) {
        ev = u64(parts[ix(ROW_E, i)]);
        al = 1lu;
    }
    let s = reduce_add(li, ev + (al << 48u));   // 256 energies stay below 2^40: the living are counted above bit 48
    if (li == 0u) {
        atomicAdd(&T.parts_sum, s & 281474976710655lu);
        atomicAdd(&T.n_alive, s >> 48u);
    }
}

@compute @workgroup_size(256)
fn sum_field(@builtin(global_invocation_id) gid: vec3<u32>,
             @builtin(local_invocation_index) li: u32) {
    let i = gid.y * (PP.cgx * 256u) + gid.x;
    var v: u64 = 0lu;
    if (i < PP.n_cells) {
        v = u64(atomicLoad(&fld[i]));
    }
    let s = reduce_add(li, v);
    if (li == 0u) {
        atomicAdd(&T.field_sum, s);
    }
}

// ------------------------------------------------------------------ test helper

// Rows 0-2 of slot i = gauss(i, stream 1) as int32 bits, isqrt(n_i), (n_i // d_i) & M (spec section 5).
// OVERWRITES the particle state.
@compute @workgroup_size(256)
fn math_check(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (i >= PP.cap) {
        return;
    }
    parts[ix(0u, i)] = vbits(gauss(i, 1u));
    let n = (u64(pcg(i)) << 22u) | u64(i);
    parts[ix(1u, i)] = u32(isqrt64(n));
    let d = u64(pcg(i ^ 0x5bd1e995u) | 1u);
    parts[ix(2u, i)] = u32((n / d) & M64);
}

// ------------------------------------------------------------------ test: cube-edge crossing
// Writes one crossing result per slot; uses only bindings 0 (PP), 3 (parts) and 10 (em).
@compute @workgroup_size(256)
fn cross_check(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (i >= PP.cap) {
        return;
    }
    let f = parts[ix(ROW_FACE, i)];
    let a = vget(parts[ix(ROW_PX, i)]);
    let b = vget(parts[ix(ROW_PY, i)]);
    let vu = vget(parts[ix(ROW_VX, i)]);
    let vv = vget(parts[ix(ROW_VY, i)]);
    let r = cross(f, a, b, vu, vv);
    parts[ix(ROW_FACE, i)] = r.f;
    parts[ix(ROW_PX, i)] = u32(r.a);
    parts[ix(ROW_PY, i)] = u32(r.b);
    parts[ix(ROW_VX, i)] = vbits(r.vu);
    parts[ix(ROW_VY, i)] = vbits(r.vv);
}
