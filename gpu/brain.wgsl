// brain.wgsl -- Kinmere creature brains (spec v0.5 V5B). Whole-number (i8) recurrent brains, one per creature slot.
// The driver (brain.py) replaces __H__ with the hidden size before compiling. I = 64 sense slots, O = 8 outputs.
// Brain: h' = act(b_h + x.W_in + h.W_hh);  out = act(b_o + h'.W_out);  act(a) = clamp(a >> 9, -127, 127).
// The hidden state h is the brain's memory between steps (kept per slot in HS).
// Per-slot block of BW u32 words (4 signed bytes per word, byte p = bits 8p..8p+7):
//   W_in : word OFF_WIN  + q*H + j  holds W_in[4q + p][j]
//   W_hh : word OFF_WHH  + q*H + j  holds W_hh[4q + p][j]
//   W_out: word OFF_WOUT + q*O + o  holds W_out[4q + p][o]
//   b_h  : word OFF_BH + j (i32),  b_o : word OFF_BO + o (i32)
// Slot s lives in block buffer W<c>, c = s / P.per, at word (s - c * P.per) * BW (up to 4 blocks of <= 2 GB).
// LIST holds pairs: LIST[2k] = the slot (or child), LIST[2k + 1] = the parent (copy_mutate only).

const I: u32 = 64u;
const H: u32 = __H__u;
const O: u32 = 8u;
const SHIFT: u32 = 9u;
const OFF_WIN: u32 = 0u;
const OFF_WHH: u32 = (I / 4u) * H;
const OFF_WOUT: u32 = OFF_WHH + (H / 4u) * H;
const OFF_BH: u32 = OFF_WOUT + (H / 4u) * O;
const OFF_BO: u32 = OFF_BH + H;
const BW: u32 = OFF_BO + O;

struct Params {
    count: u32,    // creatures in LIST
    per: u32,      // slots per block buffer
    key: u32,      // randomness key of this call
    rate16: u32,   // copy_mutate: chance per number, out of 65536
    size: u32,     // copy_mutate: largest change
    seed: u32,     // world seed (randomize)
    pad0: u32,
    fair: u32,     // randomize: size-fair factor 1..256, 256 = unchanged
    rnd: u32,      // spec LS1 B3: 0 = act floors (today), 1 = act rounds to nearest
    pad1: u32,
    pad2: u32,
    pad3: u32,
}

@group(0) @binding(0) var<uniform> P: Params;
@group(0) @binding(1) var<storage, read_write> W0: array<u32>;
@group(0) @binding(2) var<storage, read_write> W1: array<u32>;
@group(0) @binding(3) var<storage, read_write> W2: array<u32>;
@group(0) @binding(4) var<storage, read_write> W3: array<u32>;
@group(0) @binding(5) var<storage, read_write> X: array<u32>;     // senses, row k = LIST[2k]'s (i32)
@group(0) @binding(6) var<storage, read_write> HS: array<u32>;    // hidden state, row = slot (i32)
@group(0) @binding(7) var<storage, read_write> OUT: array<u32>;   // outputs, row k (i32)
@group(0) @binding(8) var<storage, read_write> LIST: array<u32>;

var<workgroup> xi: array<i32, I>;
var<workgroup> hi: array<i32, H>;
var<workgroup> hni: array<i32, H>;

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

fn act(a: i32) -> i32 {
    // spec LS1 B3: rnd 1 adds half a step (256) before the shift = round to nearest; rnd 0 = today
    return clamp((a + select(0, 256, P.rnd == 1u)) >> SHIFT, -127, 127);
}

fn dot4(word: u32, a: i32, b: i32, c: i32, d: i32) -> i32 {
    let w = bitcast<i32>(word);
    return extractBits(w, 0u, 8u) * a + extractBits(w, 8u, 8u) * b
         + extractBits(w, 16u, 8u) * c + extractBits(w, 24u, 8u) * d;
}

fn wget(s: u32, i: u32) -> u32 {
    let c = s / P.per;
    let o = (s - c * P.per) * BW + i;
    switch c {
        case 0u: { return W0[o]; }
        case 1u: { return W1[o]; }
        case 2u: { return W2[o]; }
        default: { return W3[o]; }
    }
}

fn wset(s: u32, i: u32, v: u32) {
    let c = s / P.per;
    let o = (s - c * P.per) * BW + i;
    switch c {
        case 0u: { W0[o] = v; }
        case 1u: { W1[o] = v; }
        case 2u: { W2[o] = v; }
        default: { W3[o] = v; }
    }
}

// ---- randomize: one thread per (listed slot, word). New random brain, memory 0.
@compute @workgroup_size(64)
fn randomize(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let idx = gid.x + gid.y * nwg.x * 64u;
    if (idx >= P.count * BW) {
        return;
    }
    let k = idx / BW;
    let w = idx % BW;
    let s = LIST[2u * k];
    var word = 0u;
    if (w < OFF_BH) {
        for (var p = 0u; p < 4u; p++) {
            let h = hash3(P.seed ^ P.key, s, w * 4u + p);
            var v = i32(h % 255u) - 127;
            if (w >= OFF_WHH) {
                v = sign(v) * ((abs(v) * i32(P.fair) + 128) >> 8u);
            }
            word = word | ((bitcast<u32>(v) & 0xffu) << (8u * p));
        }
    } else {
        let h = hash3(P.seed ^ P.key ^ 0xb1a5b1a5u, s, w);
        word = bitcast<u32>(i32(h % 129u) - 64);
    }
    wset(s, w, word);
    if (w < H) {
        HS[s * H + w] = 0u;
    }
}

// ---- copy_mutate: one thread per (child, word). Child = parent with small random changes, memory 0.
@compute @workgroup_size(64)
fn copy_mutate(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let idx = gid.x + gid.y * nwg.x * 64u;
    if (idx >= P.count * BW) {
        return;
    }
    let k = idx / BW;
    let w = idx % BW;
    let child = LIST[2u * k];
    let parent = LIST[2u * k + 1u];
    var word = wget(parent, w);
    let span = 2u * P.size + 1u;
    if (w < OFF_BH) {
        var out = 0u;
        for (var p = 0u; p < 4u; p++) {
            var b = extractBits(bitcast<i32>(word), 8u * p, 8u);
            let h = hash3(P.key ^ 0x6d757461u, child, w * 4u + p);
            if ((h & 0xffffu) < P.rate16) {
                b = clamp(b + i32((h >> 16u) % span) - i32(P.size), -127, 127);
            }
            out = out | ((bitcast<u32>(b) & 0xffu) << (8u * p));
        }
        word = out;
    } else {
        var b = bitcast<i32>(word);
        let h = hash3(P.key ^ 0x6d757461u, child, w * 4u);
        if ((h & 0xffffu) < P.rate16) {
            b = clamp(b + i32((h >> 16u) % span) - i32(P.size), -32767, 32767);
        }
        word = bitcast<u32>(b);
    }
    wset(child, w, word);
    if (w < H) {
        HS[child * H + w] = 0u;
    }
}

// ---- think: one workgroup per listed creature. Reads X row k + its memory, writes OUT row k + new memory.
@compute @workgroup_size(__WG__)
fn think(@builtin(workgroup_id) wid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>,
         @builtin(local_invocation_index) j: u32) {
    let k = wid.x + wid.y * nwg.x;
    if (k >= P.count) {
        return;
    }
    let s = select(LIST[2u * k], k, P.pad0 == 1u);   // pad0 = 1: every slot thinks, slot k = row k (world use)
    if (j < I) { xi[j] = bitcast<i32>(X[k * I + j]); }
    if (j < H) { hi[j] = bitcast<i32>(HS[s * H + j]); }
    workgroupBarrier();
    if (j < H) {
        var acc = bitcast<i32>(wget(s, OFF_BH + j));
        for (var q = 0u; q < I / 4u; q++) {
            acc = acc + dot4(wget(s, OFF_WIN + q * H + j), xi[4u * q], xi[4u * q + 1u], xi[4u * q + 2u], xi[4u * q + 3u]);
        }
        for (var q = 0u; q < H / 4u; q++) {
            acc = acc + dot4(wget(s, OFF_WHH + q * H + j), hi[4u * q], hi[4u * q + 1u], hi[4u * q + 2u], hi[4u * q + 3u]);
        }
        hni[j] = act(acc);
    }
    workgroupBarrier();
    if (j < H) { HS[s * H + j] = bitcast<u32>(hni[j]); }
    if (j < O) {
        var acc = bitcast<i32>(wget(s, OFF_BO + j));
        for (var q = 0u; q < H / 4u; q++) {
            acc = acc + dot4(wget(s, OFF_WOUT + q * O + j), hni[4u * q], hni[4u * q + 1u], hni[4u * q + 2u], hni[4u * q + 3u]);
        }
        OUT[k * O + j] = bitcast<u32>(act(acc));
    }
}