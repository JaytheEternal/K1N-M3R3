// Kinmere field core (M3, spec specs\SPEC-M3-field-gpu.md). Written by Claude 2026-12-08. Workers: NEVER edit.
// Energy = whole-number quanta: u32 per cell, sums in u64. Field index i = c*G*G + x*G + y. Torus (wraps).
// Everything is integer math, so results do not depend on thread order: exact energy, bit-identical runs.

struct Params {
    g: u32,         // grid side G
    f: u32,         // channels F
    w: u32,         // sun stamp side W = 2R+1
    r: u32,         // sun stamp radius R
    d16: u32,       // diffusion D as a fraction of 65536 (4*d16 <= 65536)
    dk: u32,        // decay as a fraction of 2^32 (< 2^31)
    groups_x: u32,  // workgroups along x in the 2-D dispatch
    n_cells: u32,   // F*G*G
}

struct Step {
    ix0: u32,       // sun cell x
    iy0: u32,       // sun cell y
    phase: u32,     // sun sub-cell phase (selects the stamp)
    key: u32,       // per-step random key
}

struct Totals {
    total: atomic<u64>,     // field sum after the step
    decay: atomic<u64>,     // quanta removed by decay
    sunin: atomic<u64>,     // quanta added by the sun
    overflow: atomic<u64>,  // nonzero if any cell went above u32 max
}

@group(0) @binding(0) var<uniform> P: Params;
@group(0) @binding(1) var<uniform> S: Step;
@group(0) @binding(2) var<storage, read_write> src: array<u32>;
@group(0) @binding(3) var<storage, read_write> dst: array<u32>;
@group(0) @binding(4) var<storage, read> stamps: array<u32>;
@group(0) @binding(5) var<storage, read_write> T: Totals;

const U32_MAX: u64 = 4294967295lu;

var<workgroup> wsum: array<u64, 256>;
var<workgroup> wout: array<u64, 256>;

// PCG hash (Jarzynski & Olano 2020). Same as pcg() in field_cpu.py, bit for bit.
fn pcg(v: u32) -> u32 {
    let s = v * 747796405u + 2891336453u;
    let w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
    return (w >> 22u) ^ w;
}

// Quanta a cell sends to EACH of its 4 neighbours: floor(f * d16 / 65536).
fn flow(f: u32) -> u64 {
    return (u64(f) * u64(P.d16)) >> 16u;
}

// 1. SUN: add this step's integer stamp (sums exactly to S_q) to channel 0 around the sun cell.
// One thread per stamp entry; W <= G, so every thread touches a different cell (no races).
@compute @workgroup_size(64)
fn sun_add(@builtin(global_invocation_id) gid: vec3<u32>) {
    let k = gid.x;
    if (k >= P.w * P.w) {
        return;
    }
    let dx = k / P.w;
    let dy = k - dx * P.w;
    let x = (S.ix0 + P.g - P.r + dx) % P.g;
    let y = (S.iy0 + P.g - P.r + dy) % P.g;
    let i = x * P.g + y;
    let add = stamps[S.phase * P.w * P.w + k];
    let v = u64(src[i]) + u64(add);
    if (v > U32_MAX) {
        atomicOr(&T.overflow, 1lu);
    }
    src[i] = u32(v & U32_MAX);
    atomicAdd(&T.sunin, u64(add));
}

// 2+3. DIFFUSE (gather: each cell reads its neighbours' flows) then DECAY with stochastic rounding.
// Writes the next field to dst and adds the totals (workgroup tree sum, then one 64-bit atomic per workgroup).
@compute @workgroup_size(256)
fn diffuse_decay(@builtin(global_invocation_id) gid: vec3<u32>,
                 @builtin(local_invocation_index) li: u32) {
    let i = gid.y * (P.groups_x * 256u) + gid.x;
    var keep: u64 = 0lu;
    var out: u64 = 0lu;
    if (i < P.n_cells) {
        let gg = P.g * P.g;
        let c = i / gg;
        let rem = i - c * gg;
        let x = rem / P.g;
        let y = rem - x * P.g;
        let base = c * gg;
        let xm = (x + P.g - 1u) % P.g;
        let xp = (x + 1u) % P.g;
        let ym = (y + P.g - 1u) % P.g;
        let yp = (y + 1u) % P.g;
        let f0 = src[i];
        let inflow = flow(src[base + xm * P.g + y]) + flow(src[base + xp * P.g + y])
                   + flow(src[base + x * P.g + ym]) + flow(src[base + x * P.g + yp]);
        let nf = u64(f0) - 4lu * flow(f0) + inflow;
        if (nf > U32_MAX) {
            atomicOr(&T.overflow, 1lu);
        }
        let nf32 = nf & U32_MAX;
        let rnd = pcg(i ^ S.key);
        out = (nf32 * u64(P.dk) + u64(rnd)) >> 32u;
        keep = nf32 - out;
        dst[i] = u32(keep);
    }
    wsum[li] = keep;
    wout[li] = out;
    workgroupBarrier();
    for (var s = 128u; s > 0u; s = s >> 1u) {
        if (li < s) {
            wsum[li] = wsum[li] + wsum[li + s];
            wout[li] = wout[li] + wout[li + s];
        }
        workgroupBarrier();
    }
    if (li == 0u) {
        atomicAdd(&T.total, wsum[0]);
        atomicAdd(&T.decay, wout[0]);
    }
}

// Test helper: dst[i] = pcg(i ^ key), so the CPU can check the GPU hash bit for bit.
@compute @workgroup_size(256)
fn hash_check(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = gid.y * (P.groups_x * 256u) + gid.x;
    if (i < P.n_cells) {
        dst[i] = pcg(i ^ S.key);
    }
}
