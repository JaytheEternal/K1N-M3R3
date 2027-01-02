// brain_v2.wgsl -- Kinmere creature brains, brain v2 (spec BV2 V11). One whole-number (i8) recurrent brain per slot,
// with a per-creature active width h in {4, 8, ..., HMAX} kept in the row's own OFF_H word.
// The driver (brain_v2.py, class GpuBrainsV2) binds these; I = 64 senses, O = 16 outputs, R = 8 reflex rows.
// a_j = clamp((b_h[j] + x.W_in + m.W_hh + r) >> 9, -127, 127);  m' = a_j, or m + (a - m) >> leak when leak > 0;
// q_o = b_o[o] + m'.W_out (+ rmul * x.W_r for o < 8);  out_o = clamp((q_o + r) >> 9, -127, 127);  r = 256 if rnd.
// Birth (spec BV2 v2 V11), two dispatches over the (child, parent) pairs of LIST:
//   copy_rows: one thread per (pair, word) -- the child row is the parent row, the child memory is 0.
//   birth:     one thread per child -- size step (grow 4 incoming-only units or shrink 4), then the fixed
//              pool draws (small first, then jumps) over the ACTIVE pool, then the active b_h and all b_o.
// One row of BW u32 words per slot (4 signed bytes per word, byte p = bits 8p..8p+7):
//   W_in : word OFF_WIN  + q*HMAX + j  holds W_in[4q + p][j]     (q < I/4,  j < HMAX)
//   W_hh : word OFF_WHH  + q*HMAX + j  holds W_hh[4q + p][j]     (q < HMAX/4, j < HMAX)
//   W_out: word OFF_WOUT + q*O    + o  holds W_out[4q + p][o]    (q < HMAX/4, o < O)
//   W_r  : word OFF_WR   + q*R    + r  holds W_r[4q + p][r]      (q < I/4,  r < R)
//   b_h  : word OFF_BH + j (i32);  b_o : word OFF_BO + o (i32);  h: word OFF_H (u32, the active width)
// Slot s lives in block buffer W<c>, c = s / P.per, at word (s - c * P.per) * BW (up to 4 blocks).
// LIST holds pairs: LIST[2k] = the slot (or child), LIST[2k + 1] = the parent. HV holds one u32 per slot = its h.
// P.mode = 1: every slot thinks and slot k is row k of X and OUT (the world's upkeep path).

const I: u32 = 64u;
const HMAX: u32 = 32u;
const HMIN: u32 = 4u;
const O: u32 = 16u;
const R: u32 = 8u;
const SHIFT: u32 = 9u;
const OFF_WIN: u32 = 0u;
const OFF_WHH: u32 = (I / 4u) * HMAX;                  // 512
const OFF_WOUT: u32 = OFF_WHH + (HMAX / 4u) * HMAX;   // 768
const OFF_WR: u32 = OFF_WOUT + (HMAX / 4u) * O;       // 896
const OFF_BH: u32 = OFF_WR + (I / 4u) * R;            // 1024
const OFF_BO: u32 = OFF_BH + HMAX;                    // 1056
const OFF_H: u32 = OFF_BO + O;                        // 1072
const BW: u32 = OFF_H + 1u;                           // 1073

// founders (kind found): one salt per weight block, in the order of BLOCKS in brain_v2.py
const S_WIN: u32 = 0xF0D50000u;
const S_WHH: u32 = 0xF0D50001u;
const S_WOUT: u32 = 0xF0D50002u;
const S_WR: u32 = 0xF0D50003u;
const S_BH: u32 = 0xF0D50004u;
const S_BO: u32 = 0xF0D50005u;

// birth (spec BV2 v2 V11): the V4 draw salts, the size salts and the bias salts of _mutate_block
const S_PICK: u32 = 0x42500000u;
const S_STEP: u32 = 0x42530000u;
const S_JPICK: u32 = 0x424A0000u;
const S_JSTEP: u32 = 0x424B0000u;
const S_GROW: u32 = 0x535A4700u;
const S_SHRINK: u32 = 0x535A5300u;
const S_NEW: u32 = 0x535A4E00u;
const S_MUT_BH: u32 = 0x6D750004u;
const S_MUT_BO: u32 = 0x6D750005u;
const TESTED: u32 = 2816u;

struct Params {
    count: u32,     // slots in LIST
    per: u32,       // slots per block buffer
    key: u32,       // randomness key of this call
    rate16: u32,    // copy_mutate: chance per number, out of 65536
    size: u32,      // copy_mutate: largest change
    seed: u32,      // world seed
    mode: u32,      // 0 = listed slots (LIST pairs), 1 = every slot (slot k = row k), 2 = listed slots, row = slot
    fair: u32,      // randomize: size-fair factor 1..256, 256 = unchanged
    rnd: u32,       // 0 = act floors, 1 = act rounds to nearest
    leak: u32,      // 0 = no leak, else m2 = m + (a - m) shifted right by leak (rnd 1 rounds)
    rmul: u32,      // reflex gain, 0 = no reflex term
    h0: u32,        // randomize: founder width (4..HMAX)
    r0: u32,        // randomize: reflex step, W_r in -r0..r0
    grow16: u32,    // copy_mutate: chance of growing, out of 65536
    jump16: u32,    // copy_mutate: chance of a jump draw, out of 65536
    jump: u32,      // copy_mutate: largest jump
    nref: u32,      // spec SPACING C3: direct rows of the pool: 18, or 21 with touch
    pad0: u32,
    pad1: u32,
    pad2: u32,
}

@group(0) @binding(0) var<uniform> P: Params;
@group(0) @binding(1) var<storage, read_write> W0: array<u32>;
@group(0) @binding(2) var<storage, read_write> W1: array<u32>;
@group(0) @binding(3) var<storage, read_write> W2: array<u32>;
@group(0) @binding(4) var<storage, read_write> W3: array<u32>;
@group(0) @binding(5) var<storage, read_write> X: array<u32>;     // senses, row k (i32)
@group(0) @binding(6) var<storage, read_write> HS: array<u32>;    // memories, row = slot (i32)
@group(0) @binding(7) var<storage, read_write> OUT: array<u32>;   // outputs, row k (i32)
@group(0) @binding(8) var<storage, read_write> LIST: array<u32>;
@group(0) @binding(9) var<storage, read_write> HV: array<u32>;    // one u32 per slot: the active width h

var<workgroup> xi: array<i32, I>;
var<workgroup> hi: array<i32, HMAX>;
var<workgroup> hni: array<i32, HMAX>;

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

fn is_reflex(i: u32) -> bool {
    return i == 1u || i == 2u || (i >= 4u && i <= P.nref + 1u);   // spec SPACING C3: 4..19 at nref 18, 4..22 at 21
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

// ---- randomize: one thread per (listed slot, word). A founder of width h0 in the top-left, everything else 0.
@compute @workgroup_size(64)
fn randomize(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let idx = gid.x + gid.y * nwg.x * 64u;
    if (idx >= P.count * BW) {
        return;
    }
    let k = idx / BW;
    let w = idx % BW;
    let s = LIST[2u * k];
    let h0 = P.h0;
    let base = P.seed ^ P.key;                               // spec: hash3((seed ^ key) ^ salt, s, idx)
    var word = 0u;
    if (w < OFF_WIN + (I / 4u) * HMAX) {                     // W_in: hash index i * h0 + j
        let q = (w - OFF_WIN) / HMAX;
        let j = (w - OFF_WIN) % HMAX;
        if (j < h0) {
            for (var p = 0u; p < 4u; p++) {
                let hh = hash3(base ^ S_WIN, s, (4u * q + p) * h0 + j);
                let v = i32(hh % 255u) - 127;
                word = word | ((bitcast<u32>(v) & 0xffu) << (8u * p));
            }
        }
    } else if (w < OFF_WOUT) {                               // W_hh: index k * h0 + j, size fair scaled
        let q = (w - OFF_WHH) / HMAX;
        let j = (w - OFF_WHH) % HMAX;
        if (j < h0) {
            for (var p = 0u; p < 4u; p++) {
                if (4u * q + p >= h0) { continue; }                // rows k >= h0 stay 0
                let hh = hash3(base ^ S_WHH, s, (4u * q + p) * h0 + j);
                var v = i32(hh % 255u) - 127;
                v = sign(v) * ((abs(v) * i32(P.fair) + 128) >> 8u);
                word = word | ((bitcast<u32>(v) & 0xffu) << (8u * p));
            }
        }
    } else if (w < OFF_WR) {                                 // W_out: index k * O + o, size fair scaled
        let q = (w - OFF_WOUT) / O;
        let o = (w - OFF_WOUT) % O;
        for (var p = 0u; p < 4u; p++) {
            if (4u * q + p >= h0) { continue; }                    // rows k >= h0 stay 0
            let hh = hash3(base ^ S_WOUT, s, (4u * q + p) * O + o);
            var v = i32(hh % 255u) - 127;
            v = sign(v) * ((abs(v) * i32(P.fair) + 128) >> 8u);
            word = word | ((bitcast<u32>(v) & 0xffu) << (8u * p));
        }
    } else if (w < OFF_BH) {                                 // W_r: reflex rows only, step r0
        let q = (w - OFF_WR) / R;
        let r = (w - OFF_WR) % R;
        for (var p = 0u; p < 4u; p++) {
            let i = 4u * q + p;
            var v = 0;
            if (is_reflex(i)) {
                v = i32(hash3(base ^ S_WR, s, i * R + r) % (2u * P.r0 + 1u)) - i32(P.r0);
            }
            word = word | ((bitcast<u32>(v) & 0xffu) << (8u * p));
        }
    } else if (w < OFF_BO) {                                 // b_h: only j < h0 gets a value
        let j = w - OFF_BH;
        if (j < h0) {
            word = bitcast<u32>(i32(hash3(base ^ S_BH, s, j) % 129u) - 64);
        }
    } else if (w < OFF_H) {                                  // b_o: all O outputs
        let o = w - OFF_BO;
        word = bitcast<u32>(i32(hash3(base ^ S_BO, s, o) % 129u) - 64);
    } else {                                                 // h: the founder width
        word = h0;
    }
    wset(s, w, word);
    if (w < HMAX) {
        HS[s * HMAX + w] = 0u;                               // a founder memory is 0
    }
}

// The same word, for a brain whose block c and first word b are already known.
fn wrow(c: u32, b: u32, i: u32) -> u32 {
    switch c {
        case 0u: { return W0[b + i]; }
        case 1u: { return W1[b + i]; }
        case 2u: { return W2[b + i]; }
        default: { return W3[b + i]; }
    }
}

// ---- think: one workgroup of 32 threads per slot, one for each place of the widest brain.
// Inner loops stop at h, so an h=16 slot does h=16 work. Four senses that are all 0 add 0 whatever their weights
// are, so those weights are not read: most of the 64 sense slots have no row in the sense table.
@compute @workgroup_size(32)
fn think(@builtin(workgroup_id) wid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>,
         @builtin(local_invocation_index) j: u32) {
    let k = wid.x + wid.y * nwg.x;
    if (k >= P.count) {
        return;
    }
    let s = select(LIST[2u * k], k, P.mode == 1u);
    let row = select(k, s, P.mode == 2u);                    // mode 2: the k-th LIVING slot; X and OUT stay per slot
    let c = s / P.per;
    let b = (s - c * P.per) * BW;
    let h = i32(wrow(c, b, OFF_H));
    xi[j] = bitcast<i32>(X[row * I + j]);
    xi[HMAX + j] = bitcast<i32>(X[row * I + HMAX + j]);
    hi[j] = bitcast<i32>(HS[s * HMAX + j]);
    if (j == 0u) {
        HV[s] = bitcast<u32>(h);                             // the world upkeep step reads h back
    }
    workgroupBarrier();
    let r = select(0, 256, P.rnd == 1u);
    {
        var m2 = 0;
        if (i32(j) < h) {
            var acc = bitcast<i32>(wrow(c, b, OFF_BH + j));
            for (var q = 0u; q < I / 4u; q++) {
                let x = vec4<i32>(xi[4u * q], xi[4u * q + 1u], xi[4u * q + 2u], xi[4u * q + 3u]);
                if ((x.x | x.y | x.z | x.w) != 0) {
                    acc = acc + dot4(wrow(c, b, OFF_WIN + q * HMAX + j), x.x, x.y, x.z, x.w);
                }
            }
            for (var q = 0u; q < u32(h / 4); q++) {
                acc = acc + dot4(wrow(c, b, OFF_WHH + q * HMAX + j), hi[4u * q], hi[4u * q + 1u],
                                 hi[4u * q + 2u], hi[4u * q + 3u]);
            }
            let a = clamp((acc + r) >> SHIFT, -127, 127);
            m2 = a;
            if (P.leak != 0u) {
                if (P.rnd == 1u) {
                    m2 = hi[j] + (((a - hi[j]) + i32(1u << (P.leak - 1u))) >> P.leak);
                } else {
                    m2 = hi[j] + ((a - hi[j]) >> P.leak);
                }
            }
        }
        hni[j] = m2;
    }
    workgroupBarrier();
    HS[s * HMAX + j] = bitcast<u32>(hni[j]);
    if (j < O) {
        var acc = bitcast<i32>(wrow(c, b, OFF_BO + j));
        for (var q = 0u; q < u32(h / 4); q++) {
            acc = acc + dot4(wrow(c, b, OFF_WOUT + q * O + j), hni[4u * q], hni[4u * q + 1u],
                             hni[4u * q + 2u], hni[4u * q + 3u]);
        }
        if (j < 8u && P.rmul != 0u) {
            for (var q = 0u; q < I / 4u; q++) {
                let x = vec4<i32>(xi[4u * q], xi[4u * q + 1u], xi[4u * q + 2u], xi[4u * q + 3u]);
                if ((x.x | x.y | x.z | x.w) != 0) {
                    acc = acc + i32(P.rmul) * dot4(wrow(c, b, OFF_WR + q * R + j), x.x, x.y, x.z, x.w);
                }
            }
        }
        OUT[row * O + j] = bitcast<u32>(clamp((acc + r) >> SHIFT, -127, 127));
    }
}

// ---- birth helpers. The flat order of an h-wide brain (pool_size(h) weights):
//   p < 64*h -> W_in[p/h][p%h];  next h*h -> W_hh[p'/h][p'%h];  next h*16 -> W_out[p''/16][p''%16];
//   last P.nref*8 -> W_r rows (spec SPACING C3: nref = 18 direct rows, or 21 with touch).  A word holds 4
//   consecutive ROWS, so the byte of a weight sits at (row % 4) * 8 while the WORD walks along the columns.
fn birth_count(rate16: u32) -> u32 {
    return (rate16 * TESTED + 32768u) >> 16u;
}

fn ref_row(k: u32) -> u32 {
    return select(k + 2u, k + 1u, k < 2u);         // spec SPACING C3: pool order 1, 2, then 4..P.nref + 1
}

fn set_byte(s: u32, w: u32, sh: u32, v: i32) {
    let cur = wget(s, w);
    wset(s, w, (cur & ~(0xffu << sh)) | ((bitcast<u32>(v) & 0xffu) << sh));
}

fn pool_word(h: u32, p: u32) -> u32 {
    let n_in = I * h;
    if (p < n_in) {
        return OFF_WIN + (p / h / 4u) * HMAX + (p % h);
    }
    let p1 = p - n_in;
    if (p1 < h * h) {
        return OFF_WHH + (p1 / h / 4u) * HMAX + (p1 % h);
    }
    let p2 = p1 - h * h;
    if (p2 < h * O) {
        return OFF_WOUT + (p2 / O / 4u) * O + (p2 % O);
    }
    let p3 = p2 - h * O;
    return OFF_WR + (ref_row(p3 / R) / 4u) * R + (p3 % R);
}

fn pool_shift(h: u32, p: u32) -> u32 {
    let n_in = I * h;
    if (p < n_in) {
        return ((p / h) % 4u) * 8u;
    }
    let p1 = p - n_in;
    if (p1 < h * h) {
        return ((p1 / h) % 4u) * 8u;
    }
    let p2 = p1 - h * h;
    if (p2 < h * O) {
        return ((p2 / O) % 4u) * 8u;
    }
    let p3 = p2 - h * O;
    return (ref_row(p3 / R) % 4u) * 8u;
}

fn pool_add(s: u32, h: u32, p: u32, d: i32) {
    let w = pool_word(h, p);
    let sh = pool_shift(h, p);
    let cur = wget(s, w);
    var b = (cur >> sh) & 0xffu;
    var v = i32(b);
    if (b >= 128u) {
        v = v - 256;
    }
    set_byte(s, w, sh, clamp(v + d, -127, 127));
}

// ---- copy_rows: one thread per (pair, word): the child word is the parent word, the child memory is 0.
@compute @workgroup_size(64)
fn copy_rows(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let idx = gid.x + gid.y * nwg.x * 64u;
    if (idx >= P.count * BW) {
        return;
    }
    let k = idx / BW;
    let w = idx % BW;
    let ch = LIST[2u * k];
    let pa = LIST[2u * k + 1u];
    wset(ch, w, wget(pa, w));
    if (w < HMAX) {
        HS[ch * HMAX + w] = 0u;
    }
}

// ---- birth: one thread per child, serial inside the thread; c = the child slot.
@compute @workgroup_size(64)
fn birth(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
    let idx = gid.x + gid.y * nwg.x * 64u;
    if (idx >= P.count) {
        return;
    }
    let s = LIST[2u * idx];
    let c = LIST[2u * idx];
    let key = P.key;
    let base_new = P.seed ^ key;
    var h = i32(wget(s, OFF_H));
    let up = (hash3(key ^ S_GROW, c, 0u) & 0xffffu) < P.grow16;
    let down = (hash3(key ^ S_SHRINK, c, 0u) & 0xffffu) < P.grow16;

    // 1. SIZE STEP
    if (up && !down && h < i32(HMAX)) {
        for (var i = 0u; i < I; i++) {                     // W_in of the new units j = h..h+3
            for (var t = 0u; t < 4u; t++) {
                let v = i32(hash3(base_new ^ (S_NEW + 0u), c, i * 4u + t) % 255u) - 127;
                set_byte(s, OFF_WIN + (i / 4u) * HMAX + (u32(h) + t), (i % 4u) * 8u, v);
            }
        }
        for (var k = 0u; k < u32(h); k++) {                // W_hh rows k < h, new columns h..h+3, size fair
            for (var t = 0u; t < 4u; t++) {
                var v = i32(hash3(base_new ^ (S_NEW + 1u), c, k * 4u + t) % 255u) - 127;
                v = sign(v) * ((abs(v) * i32(P.fair) + 128) >> 8u);
                set_byte(s, OFF_WHH + (k / 4u) * HMAX + (u32(h) + t), (k % 4u) * 8u, v);
            }
        }
        for (var t = 0u; t < 4u; t++) {                    // b_h of the new units; W_out rows stay 0
            wset(s, OFF_BH + u32(h) + t, bitcast<u32>(i32(hash3(base_new ^ (S_NEW + 2u), c, t) % 129u) - 64));
        }
        h = h + 4;
    } else if (down && !up && h > i32(HMIN)) {
        let hn = u32(h) - 4u;
        for (var i = 0u; i < I; i++) {                     // W_in columns hn..h-1
            for (var t = 0u; t < 4u; t++) {
                set_byte(s, OFF_WIN + (i / 4u) * HMAX + hn + t, (i % 4u) * 8u, 0);
            }
        }
        for (var k = hn; k < u32(h); k++) {                // W_hh rows hn..h-1, all their columns
            for (var j = 0u; j < u32(h); j++) {
                set_byte(s, OFF_WHH + (k / 4u) * HMAX + j, (k % 4u) * 8u, 0);
            }
        }
        for (var j = hn; j < u32(h); j++) {                // W_hh columns hn..h-1 of the kept rows
            for (var k = 0u; k < hn; k++) {
                set_byte(s, OFF_WHH + (k / 4u) * HMAX + j, (k % 4u) * 8u, 0);
            }
        }
        for (var k = 0u; k < 4u; k++) {                    // W_out rows hn..h-1 and b_h of those units
            for (var o = 0u; o < O; o++) {
                set_byte(s, OFF_WOUT + ((hn + k) / 4u) * O + o, ((hn + k) % 4u) * 8u, 0);
            }
            wset(s, OFF_BH + hn + k, 0u);
        }
        h = i32(hn);
    }

    // 2. DRAWS over the active pool of size P = pool_size(h), small draws first then the jumps
    let ph = u32(h);
    let pool = I * ph + ph * ph + ph * O + P.nref * R;   // spec SPACING C3: the pool ends with the nref W_r rows
    for (var kind = 0u; kind < 2u; kind++) {
        var pick = S_PICK;
        var step = S_STEP;
        var half = P.size;
        var cnt = birth_count(P.rate16);
        if (kind == 1u) {
            pick = S_JPICK;
            step = S_JSTEP;
            half = P.jump;
            cnt = birth_count(P.jump16);
        }
        for (var k = 0u; k < cnt; k++) {
            let pos = hash3(key ^ pick, c, k) % pool;
            let g = hash3(key ^ step, c, k);
            pool_add(s, ph, pos, i32(g % (2u * half + 1u)) - i32(half));
        }
    }

    // 3. BIAS STEP: the active b_h, then all b_o
    for (var j = 0u; j < ph; j++) {
        let g = hash3(key ^ S_MUT_BH, c, j);
        if ((g & 0xffffu) < P.rate16) {
            let v = bitcast<i32>(wget(s, OFF_BH + j));
            let d = i32((g >> 16u) % (2u * P.size + 1u)) - i32(P.size);
            wset(s, OFF_BH + j, bitcast<u32>(clamp(v + d, -32767, 32767)));
        }
    }
    for (var o = 0u; o < O; o++) {
        let g = hash3(key ^ S_MUT_BO, c, o);
        if ((g & 0xffffu) < P.rate16) {
            let v = bitcast<i32>(wget(s, OFF_BO + o));
            let d = i32((g >> 16u) % (2u * P.size + 1u)) - i32(P.size);
            wset(s, OFF_BO + o, bitcast<u32>(clamp(v + d, -32767, 32767)));
        }
    }

    // 4. the new width; the memories stay 0 (copy_rows cleared them)
    wset(s, OFF_H, ph);
}
