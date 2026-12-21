// brain_probe.wgsl -- Kinmere BRAIN COST PROBE (Claude, 12/8 EST). Fake random-weight brains, one per creature,
// to MEASURE what brains cost on this GPU. This is NOT the real brain design.
// The driver replaces the 4 tokens __I__ __H__ __O__ __PK__ with plain integers before compiling.
//   PK = weights packed per u32 word: 1 = f32, 2 = f16 (unpack2x16float), 4 = i8 (exact integer maths).
//   Limits: I <= 64, H <= 64, O <= 64, and I, H divisible by PK.
//
// Brain = one recurrent layer:  h' = act(b_h + x.W_in + h.W_hh);   out = act(b_o + h'.W_out)
//   float modes (PK 1, 2): values f32, act(a) = tanh(clamp(a, -15, 15))
//   int mode    (PK 4)   : values i32, act(a) = clamp(a >> SHIFT, -127, 127)   (arithmetic shift)
//
// Per-creature weight block, in u32 words (creature c of a chunk starts at word c*BW):
//   W_in : word OFF_WIN  + q*H + j  holds W_in[q*PK + p][j]   (p = 0..PK-1, p = 0 in the LOWEST bits)
//   W_hh : word OFF_WHH  + q*H + j  holds W_hh[q*PK + p][j]
//   W_out: word OFF_WOUT + q*O + o  holds W_out[q*PK + p][o]
//   b_h  : word OFF_BH + j          (f32 bits; i32 in int mode)
//   b_o  : word OFF_BO + o          (f32 bits; i32 in int mode)
//   zero padding from BW_RAW up to BW (a multiple of 64 words = 256 bytes).
// Packing: f16 -> p=0 is bits 0..15, p=1 is bits 16..31.  i8 -> p is bits 8p..8p+7 (two's complement).
// Inputs X (n_total*I), hidden HS (n_total*H), outputs OUT (n_total*O): global, f32 bits or i32, row = creature.

const I: u32 = __I__u;
const H: u32 = __H__u;
const O: u32 = __O__u;
const PK: u32 = __PK__u;
const SHIFT: u32 = 9u;
const WSCALE: f32 = 0.15;

const OFF_WIN: u32 = 0u;
const OFF_WHH: u32 = (I / PK) * H;
const OFF_WOUT: u32 = OFF_WHH + (H / PK) * H;
const OFF_BH: u32 = OFF_WOUT + (H / PK) * O;
const OFF_BO: u32 = OFF_BH + H;
const BW_RAW: u32 = OFF_BO + O;
const BW: u32 = ((BW_RAW + 63u) / 64u) * 64u;

struct Params {
    n_chunk: u32,   // creatures in this chunk            (brain_step_*, init_brain)
    base: u32,      // global index of the chunk's first creature
    seed: u32,
    n_words: u32,   // words to fill                       (init_brain, init_inputs)
}

@group(0) @binding(0) var<uniform> P: Params;
@group(0) @binding(1) var<storage, read_write> W: array<u32>;    // this chunk's weight blocks
@group(0) @binding(2) var<storage, read_write> X: array<u32>;    // inputs (global)
@group(0) @binding(3) var<storage, read_write> HS: array<u32>;   // hidden state (global)
@group(0) @binding(4) var<storage, read_write> OUT: array<u32>;  // outputs (global)

var<workgroup> xs: array<f32, 64>;
var<workgroup> hs: array<f32, 64>;
var<workgroup> hn: array<f32, 64>;
var<workgroup> xi: array<i32, 64>;
var<workgroup> hi: array<i32, 64>;
var<workgroup> hni: array<i32, 64>;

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

// uniform in [-1, 1), exact in f32 (24-bit integer times a power of two)
fn unitf(h: u32) -> f32 {
    return f32(h >> 8u) * (1.0 / 8388608.0) - 1.0;
}

fn act_f(a: f32) -> f32 {
    return tanh(clamp(a, -15.0, 15.0));
}

fn act_i(a: i32) -> i32 {
    return clamp(a >> SHIFT, -127, 127);
}

// sum of the 4 signed bytes of `word` times a, b, c, d (byte 0 = lowest bits)
fn dot4(word: u32, a: i32, b: i32, c: i32, d: i32) -> i32 {
    let w = bitcast<i32>(word);
    return extractBits(w, 0u, 8u) * a + extractBits(w, 8u, 8u) * b
         + extractBits(w, 16u, 8u) * c + extractBits(w, 24u, 8u) * d;
}

// ---- layout_info: OUT[0..7] = BW, OFF_WIN, OFF_WHH, OFF_WOUT, OFF_BH, OFF_BO, BW_RAW (driver cross-checks)
@compute @workgroup_size(1)
fn layout_info() {
    OUT[0] = BW;
    OUT[1] = OFF_WIN;
    OUT[2] = OFF_WHH;
    OUT[3] = OFF_WOUT;
    OUT[4] = OFF_BH;
    OUT[5] = OFF_BO;
    OUT[6] = BW_RAW;
}

// ---- init_brain: one thread per word of this chunk (P.n_words = P.n_chunk * BW)
@compute @workgroup_size(256)
fn init_brain(@builtin(global_invocation_id) gid: vec3<u32>,
              @builtin(num_workgroups) nwg: vec3<u32>) {
    let idx = gid.x + gid.y * nwg.x * 256u;
    if (idx >= P.n_words) {
        return;
    }
    let c = P.base + idx / BW;     // global creature
    let wi = idx % BW;             // word inside its block
    var word = 0u;
    if (wi < OFF_BH) {
        let h = hash3(P.seed, c, wi);
        if (PK == 1u) {
            word = bitcast<u32>(unitf(h) * WSCALE);
        } else if (PK == 2u) {
            word = pack2x16float(vec2<f32>(unitf(h), unitf(mix32(h ^ 0x9e3779b9u))) * WSCALE);
        } else {
            var w = 0u;
            for (var p = 0u; p < 4u; p++) {
                let hp = mix32(h + p * 0x9e3779b9u);
                let v = i32(hp % 255u) - 127;
                w = w | ((bitcast<u32>(v) & 0xffu) << (8u * p));
            }
            word = w;
        }
    } else if (wi < BW_RAW) {
        let h = hash3(P.seed ^ 0xb1a5b1a5u, c, wi);
        if (PK == 4u) {
            word = bitcast<u32>(i32(h % 129u) - 64);
        } else {
            word = bitcast<u32>(unitf(h) * 0.1);
        }
    }
    W[idx] = word;
}

// ---- init_inputs: one thread per input word (P.n_words = n_total * I)
@compute @workgroup_size(256)
fn init_inputs(@builtin(global_invocation_id) gid: vec3<u32>,
               @builtin(num_workgroups) nwg: vec3<u32>) {
    let idx = gid.x + gid.y * nwg.x * 256u;
    if (idx >= P.n_words) {
        return;
    }
    let h = hash3(P.seed ^ 0x01234567u, idx, 7u);
    if (PK == 4u) {
        X[idx] = bitcast<u32>(i32(h % 255u) - 127);
    } else {
        X[idx] = bitcast<u32>(unitf(h));
    }
}

// ---- brain_step_float (PK 1 or 2): one workgroup of 64 threads per creature; thread j = hidden unit j / output j
@compute @workgroup_size(64)
fn brain_step_float(@builtin(workgroup_id) wid: vec3<u32>,
                    @builtin(num_workgroups) nwg: vec3<u32>,
                    @builtin(local_invocation_index) j: u32) {
    let c = wid.x + wid.y * nwg.x;
    if (c >= P.n_chunk) {
        return;                                   // whole workgroup leaves together (uniform)
    }
    let g = P.base + c;
    let wb = c * BW;
    if (j < I) { xs[j] = bitcast<f32>(X[g * I + j]); }
    if (j < H) { hs[j] = bitcast<f32>(HS[g * H + j]); }
    workgroupBarrier();
    if (j < H) {
        var acc = bitcast<f32>(W[wb + OFF_BH + j]);
        for (var q = 0u; q < I / PK; q++) {
            let word = W[wb + OFF_WIN + q * H + j];
            if (PK == 1u) {
                acc = acc + bitcast<f32>(word) * xs[q];
            } else {
                let v = unpack2x16float(word);
                acc = acc + v.x * xs[2u * q] + v.y * xs[2u * q + 1u];
            }
        }
        for (var q = 0u; q < H / PK; q++) {
            let word = W[wb + OFF_WHH + q * H + j];
            if (PK == 1u) {
                acc = acc + bitcast<f32>(word) * hs[q];
            } else {
                let v = unpack2x16float(word);
                acc = acc + v.x * hs[2u * q] + v.y * hs[2u * q + 1u];
            }
        }
        hn[j] = act_f(acc);
    }
    workgroupBarrier();
    if (j < H) { HS[g * H + j] = bitcast<u32>(hn[j]); }
    if (j < O) {
        var acc = bitcast<f32>(W[wb + OFF_BO + j]);
        for (var q = 0u; q < H / PK; q++) {
            let word = W[wb + OFF_WOUT + q * O + j];
            if (PK == 1u) {
                acc = acc + bitcast<f32>(word) * hn[q];
            } else {
                let v = unpack2x16float(word);
                acc = acc + v.x * hn[2u * q] + v.y * hn[2u * q + 1u];
            }
        }
        OUT[g * O + j] = bitcast<u32>(act_f(acc));
    }
}

// ---- brain_step_int (PK 4): exact integer brain, same shape
@compute @workgroup_size(64)
fn brain_step_int(@builtin(workgroup_id) wid: vec3<u32>,
                  @builtin(num_workgroups) nwg: vec3<u32>,
                  @builtin(local_invocation_index) j: u32) {
    let c = wid.x + wid.y * nwg.x;
    if (c >= P.n_chunk) {
        return;
    }
    let g = P.base + c;
    let wb = c * BW;
    if (j < I) { xi[j] = bitcast<i32>(X[g * I + j]); }
    if (j < H) { hi[j] = bitcast<i32>(HS[g * H + j]); }
    workgroupBarrier();
    if (j < H) {
        var acc = bitcast<i32>(W[wb + OFF_BH + j]);
        for (var q = 0u; q < I / PK; q++) {
            let word = W[wb + OFF_WIN + q * H + j];
            acc = acc + dot4(word, xi[4u * q], xi[4u * q + 1u], xi[4u * q + 2u], xi[4u * q + 3u]);
        }
        for (var q = 0u; q < H / PK; q++) {
            let word = W[wb + OFF_WHH + q * H + j];
            acc = acc + dot4(word, hi[4u * q], hi[4u * q + 1u], hi[4u * q + 2u], hi[4u * q + 3u]);
        }
        hni[j] = act_i(acc);
    }
    workgroupBarrier();
    if (j < H) { HS[g * H + j] = bitcast<u32>(hni[j]); }
    if (j < O) {
        var acc = bitcast<i32>(W[wb + OFF_BO + j]);
        for (var q = 0u; q < H / PK; q++) {
            let word = W[wb + OFF_WOUT + q * O + j];
            acc = acc + dot4(word, hni[4u * q], hni[4u * q + 1u], hni[4u * q + 2u], hni[4u * q + 3u]);
        }
        OUT[g * O + j] = bitcast<u32>(act_i(acc));
    }
}
