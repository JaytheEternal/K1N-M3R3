// spacing.wgsl -- spec SPACING part B: bodies that take up room, on the graphics card.
// The slow answer key is spacing.py; every number here must match it. Whole numbers only (i64 / u64), no float.
//
// Neighbours: bins half a square wide (32768), counted, prefix-summed and scattered afresh for every small
// move, so no bin has a fixed number of places and nobody in a crowd is left out. A creature looks in at most the
// 5 x 5 bins around its own (two bodies never touch from a square away). Near an edge those bin places are
// carried over the cube edge with cross(); near a corner two of them can land on the same bin, so the bins
// found are kept once each and no pair is counted twice. Everybody moves, then everybody looks at the
// scattered snapshot (the records), and each creature writes only itself.
//
// Passes per step (spacing_gpu.py lines them up): sp_init, then for each small move k = 0..n-1:
// sp_move, sp_count, sp_bin_local, sp_bin_blocks, sp_scatter, sp_shove; then sp_finish.

struct SParams {
    cap: u32,         // particle slots
    side: u32,        // bins per face side = 2 * N
    nbins: u32,       // 6 * side * side
    l: u32,           // position range L = N * 65536
    vmax: u32,        // speed limit vmax16
    t: u32,           // the running step, before it is raised at the end of step()
    small: u32,       // small moves per step, 1..16
    r16: u32,         // body radius at one unit of energy, 0..10923
    k: u32,           // which small move this is, 0..small-1
    pgx: u32,         // slot workgroups along x (2-D dispatch, as particles_globe.wgsl)
    bin_blocks: u32,  // ceil(nbins / 256)
    bin_gx: u32,      // bin workgroups along x
    pad0: u32, pad1: u32, pad2: u32, pad3: u32,
}

@group(0) @binding(0) var<uniform> SP: SParams;
@group(0) @binding(1) var<storage, read_write> parts: array<u32>;   // (NROWS, cap) row-major, as particles_globe.wgsl
@group(0) @binding(2) var<storage, read> em: array<i32>;            // edge map (6, 4, 7), as particles_globe.wgsl
@group(0) @binding(3) var<storage, read_write> state: array<i64>;   // per slot: W x, W y, A x, A y, touch x, touch y
@group(0) @binding(4) var<storage, read_write> touch: array<i32>;   // per slot: tu, tv, press (spec A7)
@group(0) @binding(5) var<storage, read_write> stamp: array<u32>;   // step + 1 of the last spacing pass that held this slot, else 0
@group(0) @binding(6) var<storage, read_write> rad: array<u32>;     // body radius per slot, fixed through the step (spec A1)
@group(0) @binding(7) var<storage, read_write> counts: array<atomic<u32>>;   // living creatures per bin
@group(0) @binding(8) var<storage, read_write> offsets: array<u32>;          // first record of a bin, within its block
@group(0) @binding(9) var<storage, read_write> blocks: array<u32>;           // first record of a block of 256 bins
@group(0) @binding(10) var<storage, read_write> cursor: array<atomic<u32>>;  // scatter place within a bin
@group(0) @binding(11) var<storage, read_write> records: array<u32>;         // snapshot: slot, face, a, b, energy, radius
@group(0) @binding(12) var<storage, read_write> rmax: atomic<u32>;           // largest radius alive in this step

const ROW_PX: u32 = 0u;
const ROW_PY: u32 = 1u;
const ROW_VX: u32 = 2u;
const ROW_VY: u32 = 3u;
const ROW_E: u32 = 4u;
const ROW_ALIVE: u32 = 5u;
const ROW_FACE: u32 = 6u;
const SMAX: i64 = 16384li;          // most a creature is shoved after one small move: a quarter of a square
const TOP: i64 = 2147483647li;      // most that press can hold

var<workgroup> wscan: array<u32, 256>;
var<workgroup> wscan2: array<u32, 256>;

fn ix(r: u32, i: u32) -> u32 {
    return r * SP.cap + i;
}

fn slot_id(gid: vec3<u32>) -> u32 {
    return gid.y * (SP.pgx * 256u) + gid.x;
}

fn bin_gid(gid: vec3<u32>) -> u32 {
    return gid.y * (SP.bin_gx * 256u) + gid.x;
}

fn u2i(x: u32) -> i64 {
    return i64(u64(x));
}

fn vget(bits: u32) -> i64 {
    return i64(bitcast<i32>(bits));
}

fn vbits(v: i64) -> u32 {
    return bitcast<u32>(i32(v));
}

fn iabs(x: i64) -> i64 {
    if (x < 0li) {
        return -x;
    }
    return x;
}

fn is_alive(i: u32) -> bool {
    if (i >= SP.cap) {
        return false;
    }
    return parts[ix(ROW_ALIVE, i)] == 1u;
}

fn bin_of(f: u32, a: u32, b: u32) -> u32 {
    return (f * SP.side + (a >> 15u)) * SP.side + (b >> 15u);
}

// Exact floor(sqrt(x)) for x < 2^62 (digit by digit), as particles_globe.wgsl.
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

// The same for the distances between neighbours: nearly all fit 32 bits, which is several times faster.
fn isqrt_near(x: u64) -> u32 {
    if (x > 4294967295lu) {
        return u32(isqrt64(x));
    }
    var op = u32(x);
    if (op == 0u) {
        return 0u;
    }
    var res = 0u;
    var one = 1u << (firstLeadingBit(op) & 30u);
    while (one != 0u) {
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

// sign(v) * ((|v| * vm) // s), truncating toward zero. s >= 1. As particles_globe.wgsl.
fn scale_v(v: i64, vm: i64, s: u64) -> i64 {
    let q = i64((u64(iabs(v)) * u64(vm)) / s);
    if (v < 0li) {
        return -q;
    }
    return q;
}

// floor(e * 65536 / all) for e <= all < 2^33, all >= 1: a quick guess in floating point, then put right in whole
// numbers, so the answer is exact whatever the guess was.
fn share16(e: u64, all: u64) -> u32 {
    let n = e << 16u;
    var q = min(u32(f32(u32(e >> 1u)) / f32(max(u32(all >> 1u), 1u)) * 65536.0), 65536u);
    for (var round = 0u; round < 2u && u64(q) * all > n; round = round + 1u) { q = q - 1u; }
    for (var round = 0u; round < 2u && u64(q + 1u) * all <= n; round = round + 1u) { q = q + 1u; }
    if (u64(q) * all > n || u64(q + 1u) * all <= n) { return u32(n / all); }   // the guess was farther off: the long way
    return q;
}

// the shove on one axis: this long, and away from the other creature
fn toward(d: i64, long: u32) -> i64 {
    if (d > 0li) {
        return -u2i(long);
    }
    return u2i(long);
}

// spacing.py limit(): the vector (x, y), shortened to `most` if it is longer. The 2^30 step comes first,
// or the squares pass 2^63 in a huge pile.
fn limit_vec(x0: i64, y0: i64, most: i64) -> vec2<i64> {
    var x = x0;
    var y = y0;
    if (max(iabs(x), iabs(y)) >= 1073741824li) {
        x = x / 65536li;
        y = y / 65536li;
    }
    let s2 = x * x + y * y;
    if (s2 > most * most) {   // the root is worked out only for a vector that is too long; s2 is then at least 1, and so is s
        let s = isqrt64(u64(s2));
        x = scale_v(x, most, s);
        y = scale_v(y, most, s);
    }
    return vec2<i64>(x, y);
}

// spacing.py press held at 2^31 - 1 after every small move (spec A7).
fn press_add(press: i32, pr: i64) -> i32 {
    var p = i64(press) + pr;
    if (p > TOP) {
        p = TOP;
    }
    return i32(p);
}

// One cube-edge crossing for a single point, as particles_globe.wgsl cross() / cross_side().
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
    var k: i64;
    var s: i64;
    if (d == 2u) || (d == 3u) {
        k = b;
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
    if (dp == 0) || (dp == 1) {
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

fn cross(f0: u32, a0: i64, b0: i64, vu0: i64, vv0: i64) -> CrossOut {
    let L = u2i(SP.l);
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

// Move slot i by (mx, my) in its starting axes: place, wanted speed W, way made A and touch all turn
// with the axes at a cube edge (spec A8). A has the move added before it turns; touch is turned as it
// stands (the shove pass adds its S to touch before calling this, as spacing.py go() does).
fn go(i: u32, mx: i64, my: i64) {
    let f = parts[ix(ROW_FACE, i)];
    let x = u2i(parts[ix(ROW_PX, i)]) + mx;
    let y = u2i(parts[ix(ROW_PY, i)]) + my;
    let base = i * 6u;
    let L = u2i(SP.l);
    if (x >= 0li && x < L && y >= 0li && y < L) {   // no cube edge in the way: nothing turns
        parts[ix(ROW_PX, i)] = u32(x);
        parts[ix(ROW_PY, i)] = u32(y);
        state[base + 2u] = state[base + 2u] + mx;
        state[base + 3u] = state[base + 3u] + my;
        return;
    }
    let rw = cross(f, x, y, state[base + 0u], state[base + 1u]);
    let ra = cross(f, x, y, state[base + 2u] + mx, state[base + 3u] + my);
    let rt = cross(f, x, y, state[base + 4u], state[base + 5u]);
    parts[ix(ROW_FACE, i)] = rw.f;
    parts[ix(ROW_PX, i)] = u32(rw.a);
    parts[ix(ROW_PY, i)] = u32(rw.b);
    state[base + 0u] = rw.vu;
    state[base + 1u] = rw.vv;
    state[base + 2u] = ra.vu;
    state[base + 3u] = ra.vv;
    state[base + 4u] = rt.vu;
    state[base + 5u] = rt.vv;
}

// Where creature j stands in creature i's axes (spec A8, as bond_look): ok = false when the faces do
// not touch; dx, dy = j's place minus i's. j comes from the scattered snapshot record.
struct Seen { ok: bool, dx: i64, dy: i64 }

fn seen(f: u32, a: i64, b: i64, g: u32, jx: i64, jy: i64) -> Seen {
    if (g == f) {
        return Seen(true, jx - a, jy - b);
    }
    let L = u2i(SP.l);
    var d = 0u;
    var found = false;
    for (var dd = 0u; dd < 4u; dd = dd + 1u) {
        if (!found && u32(em[(f * 4u + dd) * 7u]) == g) {
            d = dd;
            found = true;
        }
    }
    if (!found) {
        return Seen(false, 0li, 0li);
    }
    let base = (f * 4u + d) * 7u;
    let dp = em[base + 1u];
    let rev = em[base + 2u];
    var inward = jx;
    var along = jy;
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
    if (d == 0u) {
        return Seen(true, L + o - a, s - b);
    } else if (d == 1u) {
        return Seen(true, -1li - o - a, s - b);
    } else if (d == 2u) {
        return Seen(true, s - a, L + o - b);
    }
    return Seen(true, s - a, -1li - o - b);
}

// floor(x / 32768) for the small x of a bin reach (WGSL's / cuts toward zero, which is not floor).
fn floor_div32(x: i64) -> i64 {
    if (x >= 0li) {
        return x / 32768li;
    }
    return -((-x + 32767li) / 32768li);
}

// Inclusive workgroup prefix sum of v, in rows of sixteen: first within the row, then the rows before it.
fn scan256(li: u32, v: u32) -> u32 {
    wscan[li] = v;
    workgroupBarrier();
    let row = li & 240u;
    var run = v;
    for (var k = row; k < li; k = k + 1u) { run = run + wscan[k]; }
    wscan2[li] = run;
    workgroupBarrier();
    for (var k = 15u; k < row; k = k + 16u) { run = run + wscan2[k]; }
    workgroupBarrier();
    return run;
}

// Once per step, after p_move_death: W is the wanted speed it left in the speed row, A and touch start
// at 0, the radius is fixed from the energy after paying (spec A1). The dead hold touch 0.
@compute @workgroup_size(256)
fn sp_init(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (i >= SP.cap) {
        return;
    }
    let base = i * 6u;
    touch[i * 3u + 0u] = 0;
    touch[i * 3u + 1u] = 0;
    touch[i * 3u + 2u] = 0;
    stamp[i] = 0u;
    if (is_alive(i)) {
        state[base + 0u] = vget(parts[ix(ROW_VX, i)]);
        state[base + 1u] = vget(parts[ix(ROW_VY, i)]);
        let e = u64(parts[ix(ROW_E, i)]);
        rad[i] = min(isqrt_near((e * u64(SP.r16) * u64(SP.r16)) >> 20u), 32767u);
        atomicMax(&rmax, rad[i]);
    } else {
        state[base + 0u] = 0li;
        state[base + 1u] = 0li;
        rad[i] = 0u;
    }
    state[base + 2u] = 0li;
    state[base + 3u] = 0li;
    state[base + 4u] = 0li;
    state[base + 5u] = 0li;
}

// Spec A3: everybody moves by T(W (k+1), n) - T(W k, n) on both axes, at once. WGSL's / on i64 cuts
// toward zero, which is T.
@compute @workgroup_size(256)
fn sp_move(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (!is_alive(i)) {
        return;
    }
    let base = i * 6u;
    let wx = state[base + 0u];
    let wy = state[base + 1u];
    if (max(iabs(wx), iabs(wy)) < 134217728li) {   // 2^27: times 16 still fits 32 bits, where dividing is much faster
        let n = i32(SP.small);
        let k = i32(SP.k);
        let x = i32(wx);
        let y = i32(wy);
        go(i, i64((x * (k + 1)) / n - (x * k) / n), i64((y * (k + 1)) / n - (y * k) / n));
        return;
    }
    let n = u2i(SP.small);
    let k = u2i(SP.k);
    let mx = (wx * (k + 1li)) / n - (wx * k) / n;
    let my = (wy * (k + 1li)) / n - (wy * k) / n;
    go(i, mx, my);
}

@compute @workgroup_size(256)
fn sp_count(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (!is_alive(i)) {
        return;
    }
    let bin = bin_of(parts[ix(ROW_FACE, i)], parts[ix(ROW_PX, i)], parts[ix(ROW_PY, i)]);
    atomicAdd(&counts[bin], 1u);
}

// Prefix sum of the bin counts, a block of 256 bins at a time: offsets holds each bin's first record
// within its block, blocks each block's count for now.
@compute @workgroup_size(256)
fn sp_bin_local(@builtin(global_invocation_id) gid: vec3<u32>,
                @builtin(local_invocation_index) li: u32) {
    let bin = bin_gid(gid);
    var v = 0u;
    if (bin < SP.nbins) {
        v = atomicLoad(&counts[bin]);
    }
    let inc = scan256(li, v);
    if (bin < SP.nbins) {
        offsets[bin] = inc - v;
    }
    let b = bin >> 8u;
    if (li == 255u && b < SP.bin_blocks) {
        blocks[b] = inc;
    }
}

// ONE workgroup: the block counts become exclusive block offsets.
@compute @workgroup_size(256)
fn sp_bin_blocks(@builtin(local_invocation_index) li: u32) {
    let nb = SP.bin_blocks;
    let ch = (nb + 255u) / 256u;
    let j0 = li * ch;
    let j1 = min(j0 + ch, nb);
    var acc = 0u;
    for (var j = j0; j < j1; j = j + 1u) {
        acc = acc + blocks[j];
    }
    let inc = scan256(li, acc);
    var run = inc - acc;
    for (var j = j0; j < j1; j = j + 1u) {
        let v = blocks[j];
        blocks[j] = run;
        run = run + v;
    }
    if (li == 255u) {
        blocks[nb] = inc;
    }
}

// The snapshot everybody looks at: one record per living creature, in its bin's stretch of records.
// The order inside a bin does not matter: every sum is over whole numbers.
@compute @workgroup_size(256)
fn sp_scatter(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (!is_alive(i)) {
        return;
    }
    let f = parts[ix(ROW_FACE, i)];
    let a = parts[ix(ROW_PX, i)];
    let b = parts[ix(ROW_PY, i)];
    let bin = bin_of(f, a, b);
    let pos = offsets[bin] + blocks[bin >> 8u] + atomicAdd(&cursor[bin], 1u);
    let base = pos * 6u;
    records[base + 0u] = i;
    records[base + 1u] = f;
    records[base + 2u] = a;
    records[base + 3u] = b;
    records[base + 4u] = parts[ix(ROW_E, i)];
    records[base + 5u] = rad[i];
}

// Spec A4 + A5: from the snapshot, sum the shove of every neighbour, limit it, feel it, then move by it.
// Reads come only from the records and this slot's own state; only this slot is written.
@compute @workgroup_size(256)
fn sp_shove(@builtin(global_invocation_id) gid: vec3<u32>) {
    // Worked through in the order of the records, not of the slots: neighbours in a bin then read the
    // same memory at the same time, which is much faster. Each living creature has exactly one record.
    let me = slot_id(gid);
    if (me >= blocks[SP.bin_blocks]) {
        return;
    }
    let own = me * 6u;   // this creature's own numbers, as everybody else sees them
    let i = records[own + 0u];
    let f = records[own + 1u];
    let px = records[own + 2u];
    let py = records[own + 3u];
    let a = u2i(px);
    let b = u2i(py);
    let a32 = bitcast<i32>(px);
    let b32 = bitcast<i32>(py);
    let ei = u64(records[own + 4u]);
    let ri = u2i(records[own + 5u]);
    let bx = u2i(px >> 15u);
    let by = u2i(py >> 15u);
    let side = u2i(SP.side);
    // No neighbour is farther than ri + the largest radius alive, so only the bins that reach
    // covers are looked in: 5 x 5 for the largest bodies, fewer for ordinary ones.
    let reach = ri + u2i(atomicLoad(&rmax));
    let lox = floor_div32(u2i(px & 32767u) - reach);
    let hix = floor_div32(u2i(px & 32767u) + reach);
    let loy = floor_div32(u2i(py & 32767u) - reach);
    let hiy = floor_div32(u2i(py & 32767u) + reach);
    let interior = bx + lox >= 0li && bx + hix < side && by + loy >= 0li && by + hiy < side;
    var cand: array<u32, 25>;
    var ncand = 0u;
    for (var dbx = lox; dbx <= hix; dbx = dbx + 1li) {
        for (var dby = loy; dby <= hiy; dby = dby + 1li) {
            var bin: u32;
            if (interior) {
                bin = (f * SP.side + u32(bx + dbx)) * SP.side + u32(by + dby);
            } else {
                // The bin place carried over the edge: its first point, crossed. A bin that lies across
                // an edge lands whole on the next face (the half-square grid lines up on both sides),
                // and a corner bin can land on a bin already found, so each bin is kept once.
                let r = cross(f, (bx + dbx) * 32768li, (by + dby) * 32768li, 0li, 0li);
                bin = bin_of(r.f, u32(r.a), u32(r.b));
            }
            var seen_bin = false;
            for (var c = 0u; !interior && c < ncand; c = c + 1u) {
                if (cand[c] == bin) {
                    seen_bin = true;
                }
            }
            if (!seen_bin) {
                cand[ncand] = bin;
                ncand = ncand + 1u;
            }
        }
    }
    var sx = 0li;
    var sy = 0li;
    var pr = 0li;
    for (var c = 0u; c < ncand; c = c + 1u) {
        let bin = cand[c];
        let start = offsets[bin] + blocks[bin >> 8u];
        let end = start + atomicLoad(&counts[bin]);
        for (var pos = start; pos < end; pos = pos + 1u) {
            let base = pos * 6u;
            let j = records[base + 0u];
            if (j == i) {
                continue;
            }
            // Most of those in the bins are out of touch: told apart in 32 bits, before any 64-bit sum.
            // rr is at most 65534, so a neighbour that is rr or more away on one axis never touches.
            let rr = i32(records[own + 5u] + records[base + 5u]);
            let g = records[base + 1u];
            var nx = 0;
            var ny = 0;
            if (g == f) {
                nx = bitcast<i32>(records[base + 2u]) - a32;
                ny = bitcast<i32>(records[base + 3u]) - b32;
            } else {
                let s = seen(f, a, b, g, u2i(records[base + 2u]), u2i(records[base + 3u]));
                if (!s.ok || iabs(s.dx) > 65534li || iabs(s.dy) > 65534li) {
                    continue;
                }
                nx = i32(s.dx);
                ny = i32(s.dy);
            }
            if (abs(nx) >= rr || abs(ny) >= rr) {
                continue;
            }
            let ux = u32(abs(nx));
            let uy = u32(abs(ny));
            let d2 = u64(ux * ux) + u64(uy * uy);
            if (d2 >= u64(u32(rr) * u32(rr))) {
                continue;
            }
            var dx = i64(nx);
            var dy = i64(ny);
            var d = isqrt_near(d2);
            if (d == 0u) {
                // The very same spot: D points from the lower slot to the higher one, on the second
                // axis instead of the first when (slot i + slot j + t + k) is odd (spec A4).
                let sign = select(-1li, 1li, i < j);
                if (((i + j + SP.t + SP.k) & 1u) == 1u) {
                    dy = sign;
                } else {
                    dx = sign;
                }
                d = 1u;
            }
            let gap = u32(max(rr - i32(d), 0));
            // The distance was tested first; only now divide. The two energies are added in u64.
            let ej = u64(records[base + 4u]);
            let give = u64(gap) * u64(share16(ej, ei + ej));   // below 2^32, as gap is at most 65534 and the share 65536
            // (dx * give) / (131072 * d), cut toward zero: first by 2^17, then by d. |dx| is below 2^16, so after the
            // first cut the number fits 32 bits, where dividing is much faster; two cuts give the same as one.
            sx = sx + toward(dx, u32((u64(iabs(dx)) * give) >> 17u) / d);
            sy = sy + toward(dy, u32((u64(iabs(dy)) * give) >> 17u) / d);
            pr = pr + i64(give >> 17u);
        }
    }
    let lim = limit_vec(sx, sy, SMAX);
    let base = i * 6u;
    state[base + 4u] = state[base + 4u] + lim.x;
    state[base + 5u] = state[base + 5u] + lim.y;
    touch[i * 3u + 2u] = press_add(touch[i * 3u + 2u], pr);
    go(i, lim.x, lim.y);
}

// Spec A6 + A7: the speed really had, shortened to vmax16; touch as it stands at the end of the step.
@compute @workgroup_size(256)
fn sp_finish(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = slot_id(gid);
    if (!is_alive(i)) {
        return;
    }
    let base = i * 6u;
    let v = limit_vec(state[base + 2u], state[base + 3u], u2i(SP.vmax));
    parts[ix(ROW_VX, i)] = vbits(v.x);
    parts[ix(ROW_VY, i)] = vbits(v.y);
    touch[i * 3u + 0u] = i32(state[base + 4u]);
    touch[i * 3u + 1u] = i32(state[base + 5u]);
    stamp[i] = SP.t + 1u;
}

// The two guards ref_spacing.npz cannot hold, alone (spec B5 check 2): limit_vec's 2^30 step and
// press held at 2^31 - 1. The test puts (x, y, press to add) in state[0..2] and press in touch[2],
// with vmax as the limit's `most`; the answers land in touch[0..2]. One invocation only.
@compute @workgroup_size(256)
fn sp_test_guards(@builtin(global_invocation_id) gid: vec3<u32>) {
    if (gid.x != 0u || gid.y != 0u) {
        return;
    }
    let lim = limit_vec(state[0u], state[1u], u2i(SP.vmax));
    touch[0u] = i32(lim.x);
    touch[1u] = i32(lim.y);
    touch[2u] = press_add(touch[2u], state[2u]);
}
