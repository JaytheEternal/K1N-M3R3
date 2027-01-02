// Kinmere globe field (SPEC-G1-globe.md 7a). Written by the local team (Qwen4) 12/9.
// Cube-sphere globe food field: the GPU twin of globe_cpu.py steps 1-3 (sun, diffusion, decay).
// Integer math only (u32 / u64 / i64), workgroup tree sums then ONE 64-bit atomic per workgroup,
// 2-D dispatch index i = gid.y * (groups_x * 256u) + gid.x. Results equal globe_cpu.py bit for bit.
// 64-bit rules (particles.wgsl): u32 -> i64 only through u64; i32 -> i64 is fine, i64(x);
// shift amounts are u32; literals 0lu (u64), 0li (i64); no 64-bit builtin functions.

struct GParams {
    n: u32,         // face side N
    f: u32,         // channels F
    s: u32,         // S = 6*N*N squares
    dk: u32,        // decay as a fraction of 2^32 (< 2^31)
    beam: u32,      // sun beam setting k (1..256)
    groups_x: u32,  // workgroups along x for n_vals
    n_vals: u32,    // F*S
    sgx: u32,       // workgroups along x for S
}

struct GStep {
    sx: i32,        // sun vector x (32768-scaled)
    sy: i32,        // sun vector y
    sz: i32,        // sun vector z
    key: u32,       // per-step random key (fc.step_key)
    k_lo: u32,      // low 32 bits of K
    k_hi: u32,      // high 32 bits of K (K = k_lo | k_hi << 32)
    ss16: u32,      // spec BP-1 B0: sun share put on channel 2 /65536
    terr_on: u32,   // spec TR1: 1 = the per-square map tm replaces ss16 and adds sinks
    add1: u32,      // spec TR1: what a sink square adds to channel 1
    add3: u32,      // spec TR1: what a sink square adds to channel 3
    cloud_on: u32,  // spec CLOUDS A5: 1 = the table ct dims the light
    pad3: u32,
}

struct CloudWaves {   // spec CLOUDS A4: the 24 waves of clouds.words() and the sun's strength
    w: array<vec4<i32>, 24>,   // x, y, z = k (turns * 65536 per radius), w = start (0..65535)
    strength: u32,             // /65536
    pad0: u32,
    pad1: u32,
    pad2: u32,
}

struct Totals {
    total: atomic<u64>,     // field sum after the step
    decay: atomic<u64>,     // quanta removed by decay
    sunin: atomic<u64>,     // quanta added by the sun
    overflow: atomic<u64>,  // nonzero if any value went above u32 max
}

@group(0) @binding(0) var<uniform> P: GParams;
@group(0) @binding(1) var<uniform> S: GStep;
@group(0) @binding(2) var<storage, read_write> src: array<u32>;
@group(0) @binding(3) var<storage, read_write> dst: array<u32>;
@group(0) @binding(4) var<storage, read> nbr: array<u32>;     // (S, 4), index sq*4+d
@group(0) @binding(5) var<storage, read> wself: array<u32>;   // (S, 4)
@group(0) @binding(6) var<storage, read> win: array<u32>;     // (S, 4)
@group(0) @binding(7) var<storage, read> nq: array<i32>;      // (S, 3)
@group(0) @binding(8) var<storage, read> aq: array<u32>;      // (S,)
@group(0) @binding(9) var<storage, read_write> T: Totals;
@group(0) @binding(10) var<storage, read_write> lt: array<u32>;   // spec FP1 S3: this step's sunlight per square (senses read it)
@group(0) @binding(11) var<storage, read> lm: array<u32>;         // spec FP1 D9: weather hook, light x lm/65536 (65536 = today)
@group(0) @binding(12) var<storage, read> tm: array<u32>;         // spec TR1: terrain.pack word per square (split bits 0-16, sink bit 17, kind bits 24-31)
@group(0) @binding(13) var<storage, read_write> ct: array<u32>;   // spec CLOUDS A2: shade x strength /65536 per square
@group(0) @binding(14) var<uniform> CW: CloudWaves;               // spec CLOUDS A4: read by cloud_table only
@group(0) @binding(15) var<storage, read> sine: array<i32>;       // spec CLOUDS A4: clouds.SIN, 1024 entries

const U32_MAX: u64 = 4294967295lu;

var<workgroup> wsum: array<vec2<u64>, 256>;

fn sum_two(li: u32, v: vec2<u64>) -> vec2<u64> {   // the sum over the workgroup, for thread 0 only: sixteen sums of sixteen, then the sum of those
    wsum[li] = v;
    workgroupBarrier();
    var sum = v;
    if (li < 16u) {
        sum = wsum[li * 16u];
        for (var k = 1u; k < 16u; k = k + 1u) { sum = sum + wsum[li * 16u + k]; }
        wsum[li * 16u] = sum;
    }
    workgroupBarrier();
    if (li == 0u) {
        for (var k = 1u; k < 16u; k = k + 1u) { sum = sum + wsum[k * 16u]; }
    }
    workgroupBarrier();   // the next sum of the same pass may use the places again
    return sum;
}

// PCG hash (Jarzynski & Olano 2020). Same as pcg() in field_cpu.py, bit for bit.
fn pcg(v: u32) -> u32 {
    let s = v * 747796405u + 2891336453u;
    let w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
    return (w >> 22u) ^ w;
}

// 1. SUN (globe_cpu.py sun_light/_cb + step 1): one thread per square, sq < S.
// Integer only: dot in i64, cos^beam in i64, light = (K * cb * aq) >> 27 in u64.
// Channel 0 of the square is src[sq]. Never return early: the tree-sum barrier below
// must be hit by every thread of the workgroup (idle threads add light = 0).
@compute @workgroup_size(256)
fn sun_planet(@builtin(global_invocation_id) gid: vec3<u32>,
              @builtin(local_invocation_index) li: u32) {
    let sq = gid.y * (P.sgx * 256u) + gid.x;
    var light: u64 = 0lu;
    if (sq < P.s) {
        let dot = i64(nq[sq * 3u]) * i64(S.sx)
                + i64(nq[sq * 3u + 1u]) * i64(S.sy)
                + i64(nq[sq * 3u + 2u]) * i64(S.sz);
        if (dot > 0li) {
            let c = dot >> 15u;
            var cb: i64 = c;
            for (var j = 0u; j < P.beam - 1u; j = j + 1u) {
                cb = (cb * c) >> 15u;
            }
            let K = u64(S.k_lo) | (u64(S.k_hi) << 32u);
            light = (K * u64(cb) * u64(aq[sq])) >> 27u;
            light = (light * u64(lm[sq])) >> 16u;   // spec FP1 D9: exact when lm = 65536 (light < 2^48)
            if (S.cloud_on != 0u) {   // spec CLOUDS A5: before lt, the trees and the food split
                light = (light * u64(ct[sq])) >> 16u;
            }
        }
        lt[sq] = u32(min(light, U32_MAX));   // spec FP1 S3 (sense only; the field gets the full value)
        var part: u64 = 0lu;
        var ss = S.ss16;   // spec TR1: with the map on, the split share comes from tm, bit-for-bit the same rule
        if (S.terr_on != 0u) {
            ss = tm[sq] & 0x1ffffu;
        }
        if (ss != 0u) {   // spec BP-1 B0: one sun, its light split between ch0 and ch2
            part = (light * u64(ss)) >> 16u;
        }
        let v = u64(src[sq]) + light - part;
        if (v > U32_MAX) {
            atomicOr(&T.overflow, 1lu);
        }
        src[sq] = u32(v & U32_MAX);
        if (part != 0lu) {
            let k2 = 2u * P.s + sq;
            let v2 = u64(src[k2]) + part;
            if (v2 > U32_MAX) {
                atomicOr(&T.overflow, 1lu);
            }
            src[k2] = u32(v2 & U32_MAX);
        }
        // spec TR1: a square whose map word carries the sink bit adds the waste lands here.
        // light, wsum, T.sunin and lt count only sunlight, never these adds.
        if (S.terr_on != 0u && (tm[sq] & 0x20000u) != 0u) {
            let a1 = u64(src[1u * P.s + sq]) + u64(S.add1);
            if (a1 > U32_MAX) {
                atomicOr(&T.overflow, 1lu);
            }
            src[1u * P.s + sq] = u32(a1 & U32_MAX);
            let a3 = u64(src[3u * P.s + sq]) + u64(S.add3);
            if (a3 > U32_MAX) {
                atomicOr(&T.overflow, 1lu);
            }
            src[3u * P.s + sq] = u32(a3 & U32_MAX);
        }
    }
    let all = sum_two(li, vec2<u64>(light, 0lu));
    if (li == 0u && all.x != 0lu) {
        atomicAdd(&T.sunin, all.x);
    }
}

// spec CLOUDS: the cloud table -- clouds.shade() then clouds.table() in whole numbers, no float, no sin.
@compute @workgroup_size(256)
fn cloud_table(@builtin(global_invocation_id) gid: vec3<u32>) {
    let sq = gid.y * (P.sgx * 256u) + gid.x;
    if (sq < P.s) {
        var total: i32 = 0;
        for (var i = 0u; i < 24u; i = i + 1u) {
            let kw = CW.w[i];
            let dot = i64(nq[sq * 3u]) * i64(kw.x)
                    + i64(nq[sq * 3u + 1u]) * i64(kw.y)
                    + i64(nq[sq * 3u + 2u]) * i64(kw.z);
            let turn = (dot >> 15u) + i64(kw.w);
            total += sine[u32((turn & 65535li) >> 6u)];
        }
        let x0 = i32(clamp(total, 0, 28378) << 16) / 28378;
        var x: u64 = u64(x0);
        x = (((x * x) >> 16u) * (196608lu - 2lu * x)) >> 16u;   // x reaches 65536: x * x is 2^32, so u64
        let shade: u64 = 65536lu - ((39322lu * x) >> 16u);      // 39322 = 65536 - clouds.THRU16
        ct[sq] = u32((shade * u64(CW.strength)) >> 16u);
    }
}

// 2+3. DIFFUSE (gather, send-based, every channel) then DECAY with stochastic rounding
// (globe_cpu.py step() steps 2-3, exactly as field.wgsl diffuse_decay). One thread per
// field value i < n_vals; i = c*S + sq. Writes the next field to dst and adds the
// totals (workgroup tree sum, then one 64-bit atomic per workgroup).
@compute @workgroup_size(256)
fn diffuse_decay_globe(@builtin(global_invocation_id) gid: vec3<u32>,
                       @builtin(local_invocation_index) li: u32) {
    let i = gid.y * (P.groups_x * 256u) + gid.x;
    var keep: u64 = 0lu;
    var outq: u64 = 0lu;
    if (i < P.n_vals) {
        let c = i / P.s;
        let sq = i - c * P.s;
        let base = c * P.s;
        let g0 = u64(src[i]);
        var fout: u64 = 0lu;
        var fin: u64 = 0lu;
        for (var d = 0u; d < 4u; d = d + 1u) {
            fout = fout + ((g0 * u64(wself[sq * 4u + d])) >> 16u);
            fin = fin + ((u64(src[base + nbr[sq * 4u + d]]) * u64(win[sq * 4u + d])) >> 16u);
        }
        let nf = g0 - fout + fin;
        if (nf > U32_MAX) {
            atomicOr(&T.overflow, 1lu);
        }
        let nf32 = nf & U32_MAX;
        let rnd = pcg(i ^ S.key);
        outq = (nf32 * u64(P.dk) + u64(rnd)) >> 32u;
        keep = nf32 - outq;
        dst[i] = u32(keep);
    }
    let all = sum_two(li, vec2<u64>(keep, outq));
    if (li == 0u) {
        atomicAdd(&T.total, all.x);
        atomicAdd(&T.decay, all.y);
    }
}

// Test helper: dst[i] = pcg(i ^ key), so the CPU can check the GPU hash bit for bit.
@compute @workgroup_size(256)
fn hash_check(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = gid.y * (P.groups_x * 256u) + gid.x;
    if (i < P.n_vals) {
        dst[i] = pcg(i ^ S.key);
    }
}
