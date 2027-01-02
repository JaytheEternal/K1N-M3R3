// trees.wgsl -- trees that inherit their shape (tree_rules = 1), on the graphics card. Equals tree_ref.py bit for bit.
// Same names and the same order as TreeRef there; the rules are explained there and not again here.
// Once a step: give, total_up. Every 43 steps, before give: choose, ground, (every tree_every ticks: live, shade), settle, rows_up.
// Sums: one 64-bit atomic for each workgroup and number.

struct Params {          // first the words of tree_ref.Numbers.NAMES, in that order
    s: u32, every: u32, k: u32, e0: u32, q0: u32, living32: u32, reserve16: u32, through16: u32,
    grow30: u32, die30: u32, pdie32: u32, use32: u32, spread32: u32, sprout32: u32, keep32: u32, rot32: u32,
    take32: u32, dt32: u32, u: u32, noise_long: u32, noise_short: u32, ground_shade: u32, soil_half: u32,
    split16: u32, terr_on: u32,
    key_luck: u32, key_parent: u32, key_noise: u32,
    sx: i32, sy: i32, sz: i32,
    n: u32, stride: u32, per_square: u32, top_lo: u32, top_hi: u32,
}

struct Totals {
    store: atomic<u64>, captured: atomic<u64>, moved: atomic<u64>, fruit: atomic<u64>, rot: atomic<u64>, living: atomic<u64>,
    births: atomic<u64>, sprouts: atomic<u64>, deaths_soil: atomic<u64>, deaths_debt: atomic<u64>, overflow: atomic<u64>, rows: atomic<u64>,
}

@group(0) @binding(0) var<uniform> P: Params;
@group(0) @binding(1) var<storage, read_write> T: array<u32>;               // tree_ref.ROWS, one after the other
@group(0) @binding(2) var<storage, read_write> caught: array<atomic<u32>>;  // light since the last live pass
@group(0) @binding(3) var<storage, read_write> cover: array<u32>;           // 255 = a tree
@group(0) @binding(4) var<storage, read_write> who: array<u32>;             // scratch of one tick
@group(0) @binding(5) var<storage, read_write> gift: array<u32>;            // scratch of one tick
@group(0) @binding(6) var<storage, read_write> field: array<u32>;
@group(0) @binding(7) var<storage, read> lt: array<u32>;                    // this step's sunlight on each square
@group(0) @binding(8) var<storage, read> tm: array<u32>;                    // the map: bits 0-16 = share of plains food
@group(0) @binding(9) var<storage, read> nbr: array<u32>;
@group(0) @binding(10) var<storage, read> kq: array<u32>;                   // how fast soil comes back
@group(0) @binding(11) var<storage, read> l16: array<u32>;                  // how well a seedling does here: 0 in the dark lowlands
@group(0) @binding(12) var<storage, read> nq: array<i32>;
@group(0) @binding(13) var<storage, read> tab: array<i32>;                  // tall_trees.Tables: axes (54), first (1025), edge (n + 1)
@group(0) @binding(14) var<storage, read_write> sums: Totals;

const SOIL = 0u; const HEIGHT = 1u; const STORE = 2u; const POT = 3u; const SEEDS = 4u; const WOOD = 5u; const HEAP = 6u;
const RECENT = 7u; const AGE = 8u; const TH = 9u; const TF = 10u; const TW = 12u; const BY = 14u;
const NONE = 0xffffffffu;
const TREE = 255u;
const DIES = 1u; const SPROUTS = 2u; const FROM = 3u;
const FULL: u64 = 4294967295lu;
const ONE20: u64 = 1048576lu;
const ONE30: u64 = 1073741824lu;

var<workgroup> part: array<vec4<u64>, 256>;
var<workgroup> pair: array<vec2<u64>, 256>;

fn add_up(li: u32, v: vec4<u64>) -> vec4<u64> {   // the sum over the workgroup, for thread 0 only: sixteen sums of sixteen, then the sum of those
    part[li] = v;
    workgroupBarrier();
    var sum = v;
    if (li < 16u) {
        sum = part[li * 16u];
        for (var k = 1u; k < 16u; k = k + 1u) { sum = sum + part[li * 16u + k]; }
        part[li * 16u] = sum;
    }
    workgroupBarrier();
    if (li == 0u) {
        for (var k = 1u; k < 16u; k = k + 1u) { sum = sum + part[k * 16u]; }
    }
    workgroupBarrier();   // the next sum of the same pass may use the places again
    return sum;
}

fn add_two(li: u32, v: vec2<u64>) -> vec2<u64> {   // the sum over the workgroup, for thread 0 only: sixteen sums of sixteen, then the sum of those
    pair[li] = v;
    workgroupBarrier();
    var sum = v;
    if (li < 16u) {
        sum = pair[li * 16u];
        for (var k = 1u; k < 16u; k = k + 1u) { sum = sum + pair[li * 16u + k]; }
        pair[li * 16u] = sum;
    }
    workgroupBarrier();
    if (li == 0u) {
        for (var k = 1u; k < 16u; k = k + 1u) { sum = sum + pair[k * 16u]; }
    }
    workgroupBarrier();   // the next sum of the same pass may use the places again
    return sum;
}

fn pcg(v: u32) -> u32 {
    let s = v * 747796405u + 2891336453u;
    let w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
    return (w >> 22u) ^ w;
}

fn row(r: u32, sq: u32) -> u64 { return u64(T[r * P.s + sq]); }

fn put(r: u32, sq: u32, v: u64) { T[r * P.s + sq] = u32(v & FULL); }

fn split(sq: u32) -> u64 {
    if (P.terr_on != 0u) { return u64(tm[sq] & 0x1ffffu); }
    return u64(P.split16);
}

fn field_add(c: u32, sq: u32, x: u64) {
    let v = u64(field[c * P.s + sq]) + x;
    if (v > FULL) { atomicOr(&sums.overflow, 1lu); }
    field[c * P.s + sq] = u32(v & FULL);
}

fn share_out(c: u32, sq: u32, x: u64) {   // c = 0: food, c = 1: waste; the plains' part goes two channels up
    if (x == 0lu) { return; }
    let b = (x * split(sq)) >> 16u;
    field_add(c, sq, x - b);
    if (b != 0lu) { field_add(c + 2u, sq, b); }
}

fn to_heap(sq: u32, x: u64) -> u64 {   // returns what became waste at once because the heap is full
    let v = row(HEAP, sq) + x;
    put(HEAP, sq, min(v, FULL));
    if (v <= FULL) { return 0lu; }
    share_out(1u, sq, v - FULL);
    return v - FULL;
}

fn fell(sq: u32) -> u64 {
    let x = row(STORE, sq) + row(POT, sq) + row(SEEDS, sq) + row(WOOD, sq) + u64(atomicLoad(&caught[sq]));
    for (var r = HEIGHT; r <= WOOD; r = r + 1u) { put(r, sq, 0lu); }
    put(RECENT, sq, 0lu);
    put(AGE, sq, 0lu);
    atomicStore(&caught[sq], 0u);
    cover[sq] = 0u;
    return to_heap(sq, x);
}

// ---------------------------------------------------------------- every step

@compute @workgroup_size(256)
fn give(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(local_invocation_index) li: u32) {
    let sq = gid.x;
    var count = vec2<u64>(0lu, 0lu);
    var light = 0lu;
    if (sq < P.s) { light = u64(lt[sq]); }
    if (light != 0lu) {   // at night there is nothing to share out
        let tree = cover[sq] == TREE;
        let by = T[BY * P.s + sq];
        var blocked = false;
        if (by != NONE) { blocked = T[HEIGHT * P.s + by] > 0u; }
        var own = 0lu;
        if (tree) {
            own = light >> 1u;
            if (blocked) { own = (light * u64(P.through16)) >> 17u; }
        }
        var away = 0lu;
        if (blocked && (tree || P.ground_shade != 0u)) { away = light >> 1u; }
        let taken = own + away;
        if (taken != 0lu) {
            let c2 = (taken * split(sq)) >> 16u;
            field[sq] = u32((u64(field[sq]) - (taken - c2)) & FULL);
            if (c2 != 0lu) { field[2u * P.s + sq] = u32((u64(field[2u * P.s + sq]) - c2) & FULL); }
        }
        if (own != 0lu) {
            if (u64(atomicAdd(&caught[sq], u32(own))) + own > FULL) { atomicOr(&sums.overflow, 1lu); }
        }
        if (away != 0lu) {
            if (u64(atomicAdd(&caught[by], u32(away))) + away > FULL) { atomicOr(&sums.overflow, 1lu); }
        }
        count = vec2<u64>(taken, away);
    }
    let all = add_two(li, count);
    if (li == 0u && all.x != 0lu) {
        atomicAdd(&sums.captured, all.x);
        atomicAdd(&sums.moved, all.y);
    }
}

// What the trees and the heaps hold is counted in two parts, because the table T changes on a tick only: total_up counts the light
// caught since the last live pass, every step; rows_up counts the table, after a tick and whenever the host doesn't know the sum.
@compute @workgroup_size(256)
fn total_up(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(local_invocation_index) li: u32) {
    let sq = gid.x;
    var count = vec2<u64>(0lu, 0lu);
    if (sq < P.s) { count.x = u64(atomicLoad(&caught[sq])); }
    let all = add_two(li, count);
    if (li == 0u && all.x != 0lu) { atomicAdd(&sums.store, all.x); }
}

@compute @workgroup_size(256)
fn rows_up(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(local_invocation_index) li: u32) {
    let sq = gid.x;
    var count = vec2<u64>(0lu, 0lu);
    if (sq < P.s) { count.x = row(STORE, sq) + row(POT, sq) + row(SEEDS, sq) + row(WOOD, sq) + row(HEAP, sq); }
    let all = add_two(li, count);
    if (li == 0u) { atomicAdd(&sums.rows, all.x); }
}

// ---------------------------------------------------------------- every 43 steps

@compute @workgroup_size(256)
fn choose(@builtin(global_invocation_id) gid: vec3<u32>) {
    let sq = gid.x;
    if (sq >= P.s) { return; }
    who[sq] = 0u;
    gift[sq] = 0u;
    let soil = T[SOIL * P.s + sq];
    let luck = u64(pcg(sq ^ P.key_luck));
    if (cover[sq] == TREE) {
        if (soil < P.die30 && luck < u64(P.pdie32)) { who[sq] = DIES; }
        return;
    }
    if (soil < P.grow30) { return; }
    var reach: array<u64, 4>;
    var q: array<u64, 4>;
    var m = 0lu;
    var so_far = 0lu;
    for (var d = 0u; d < 4u; d = d + 1u) {
        q[d] = row(SEEDS, nbr[sq * 4u + d]);
        so_far = so_far + q[d];
        reach[d] = so_far;
        m = m + min((q[d] << 20u) / u64(P.q0), 4194304lu);
    }
    m = min(m, 4194304lu);
    let mm = (m * m) >> 12u;
    let x = (u64(P.spread32) * u64(soil)) >> 30u;
    let p_seed = (((x * u64(l16[sq])) >> 16u) * mm) >> 32u;
    let s2 = (u64(soil) * u64(soil)) >> 30u;
    let p_all = p_seed + ((u64(P.sprout32) * ((s2 * s2) >> 30u)) >> 30u);
    if (luck < p_seed) {
        let at = (u64(pcg(sq ^ P.key_parent) >> 4u) * so_far) >> 28u;
        var d = 0u;
        for (var j = 0u; j < 3u; j = j + 1u) { if (at >= reach[j]) { d = d + 1u; } }
        who[sq] = FROM + d;
        gift[sq] = u32((q[d] * u64(P.take32)) >> 32u);
    } else if (luck < p_all) {
        who[sq] = SPROUTS;
    }
}

@compute @workgroup_size(256)
fn ground(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(local_invocation_index) li: u32) {
    let sq = gid.x;
    var count = vec4<u64>(0lu, 0lu, 0lu, 0lu);
    if (sq < P.s) {
        let soil = row(SOIL, sq);
        if (cover[sq] == TREE) {
            var lately = ONE20;
            if (P.soil_half != 0u) { lately = row(RECENT, sq); }
            let used = (((soil * u64(P.use32)) >> 32u) * (ONE20 + lately)) >> 21u;
            put(SOIL, sq, soil - min(used, soil));
            var gone = 0lu;
            for (var d = 0u; d < 4u; d = d + 1u) {   // the seeds that left for a neighbour's ground
                let b = nbr[sq * 4u + d];
                if (who[b] >= FROM) { if (nbr[b * 4u + who[b] - FROM] == sq) { gone = gone + u64(gift[b]); } }
            }
            put(SEEDS, sq, row(SEEDS, sq) - gone);
        } else {
            put(SOIL, sq, soil + ((u64(kq[sq]) * (ONE30 - soil)) >> 32u));
        }
        let heap = row(HEAP, sq);
        let rot = (heap * u64(P.rot32)) >> 32u;
        put(HEAP, sq, heap - rot);
        share_out(1u, sq, rot);
        count.x = rot;
    }
    let all = add_up(li, count);
    if (li == 0u) { atomicAdd(&sums.rot, all.x); }
}

fn wood(h: u64) -> u64 { return (u64(P.k) * ((h * h) >> 8u)) >> 24u; }

fn height(w: u64) -> u64 {   // the height this much wood makes
    let x = (w << 32u) / u64(P.k);
    var r = 0lu;
    for (var bit = 524288lu; bit > 0lu; bit = bit >> 1u) {
        let y = r + bit;
        if (y * y <= x) { r = y; }
    }
    return r;
}

fn over_to(a: u64, b: u64) -> u64 {   // a - b, never below 0
    if (a > b) { return a - b; }
    return 0lu;
}

@compute @workgroup_size(256)
fn live(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(local_invocation_index) li: u32) {
    let sq = gid.x;
    var count = vec4<u64>(0lu, 0lu, 0lu, 0lu);
    if (sq < P.s) {
        let e = u64(atomicLoad(&caught[sq]));
        atomicStore(&caught[sq], 0u);
        if (cover[sq] != TREE) {
            count.z = to_heap(sq, e);
        } else {
            var s = row(STORE, sq) + e;                                            // 1 income
            let a = row(RECENT, sq);
            put(RECENT, sq, min(a + (e << 20u) / u64(P.e0) - ((a * u64(P.dt32)) >> 32u), FULL));
            var h = row(HEIGHT, sq);
            let goal = row(TH, sq);
            let cost = (wood(h) * u64(P.living32)) >> 32u;                         // 2 living
            let ok = s >= cost;
            let burn = min(s, cost);
            s = s - burn;
            count.x = burn;
            var f = row(POT, sq);
            var q = row(SEEDS, sq);
            if (ok) {
                var reserve = (wood(h) * u64(P.reserve16)) >> 16u;                 // 3 reserve
                if (e > 0lu && h < goal && s > reserve) {                          // 4 growing, only while it gets light
                    let w = row(WOOD, sq);
                    let room = over_to(wood(goal), w);
                    let grown = min(s - reserve, room);
                    s = s - grown;
                    put(WOOD, sq, w + grown);
                    if (grown == room) { h = goal; } else { h = min(height(w + grown), goal); }
                    put(HEIGHT, sq, h);
                }
                reserve = (wood(h) * u64(P.reserve16)) >> 16u;
                if (h == goal) {                                                   // 5 spare: the pot and the seeds
                    let x = over_to(s, reserve);
                    s = s - x;
                    let pot = (x * row(TF, sq)) >> 16u;
                    f = f + pot;
                    q = q + x - pot;
                }
                if (f >= ((2lu * u64(P.u) * row(TW, sq)) >> 16u)) {                // 6 fruit
                    share_out(0u, sq, f);
                    count.y = f;
                    f = 0lu;
                }
            }
            let keep = (min(q, FULL) * u64(P.keep32)) >> 32u;                      // 7 seeds that fail; more than a number holds goes to the heap
            let heap = q - keep + over_to(s, FULL) + over_to(f, FULL);
            put(STORE, sq, min(s, FULL));
            put(POT, sq, min(f, FULL));
            put(SEEDS, sq, keep);
            count.z = to_heap(sq, heap);
            if (!ok) {
                count.z = count.z + fell(sq);
                count.w = 1lu;
            }
        }
    }
    let all = add_up(li, count);
    if (li == 0u) {
        atomicAdd(&sums.living, all.x);
        atomicAdd(&sums.fruit, all.y);
        atomicAdd(&sums.rot, all.z);
        atomicAdd(&sums.deaths_debt, all.w);
    }
}

fn dot3(v: vec3<i64>, at: u32) -> i64 { return v.x * i64(tab[at]) + v.y * i64(tab[at + 1u]) + v.z * i64(tab[at + 2u]); }

fn square(v: vec3<i64>) -> u32 {   // tall_trees.Tables.square: the square under this point
    var face = 0u;
    var den = dot3(v, 0u);
    for (var f = 1u; f < 6u; f = f + 1u) {
        let d = dot3(v, f * 9u);
        if (d > den) { den = d; face = f; }
    }
    var cell = face;
    for (var i = 1u; i < 3u; i = i + 1u) {
        let r = i32(((dot3(v, face * 9u + i * 3u) + den) << 15u) / den);
        var c = u32(tab[54u + u32(r >> 6u)]);
        if (c + 1u < P.n) { if (r >= tab[1079u + c + 1u]) { c = c + 1u; } }
        cell = cell * P.n + c;
    }
    return cell;
}

fn limit(h16: u32) -> i64 {
    let a = i64((u64(h16) * u64(P.per_square)) >> 16u);
    return 2li * a + ((a * a) >> 30u);
}

@compute @workgroup_size(256)
fn shade(@builtin(global_invocation_id) gid: vec3<u32>) {
    let sq = gid.x;
    if (sq >= P.s) { return; }
    let q = vec3<i64>(i64(nq[sq * 3u]), i64(nq[sq * 3u + 1u]), i64(nq[sq * 3u + 2u]));
    let s = vec3<i64>(i64(P.sx), i64(P.sy), i64(P.sz));
    var by = NONE;
    if (q.x * s.x + q.y * s.y + q.z * s.z > 0li) {
        let top = i64(u64(P.top_lo) | (u64(P.top_hi) << 32u));
        let base = q.x * q.x + q.y * q.y + q.z * q.z - limit(T[HEIGHT * P.s + sq]);
        for (var j = 1u; j <= 48u; j = j + 1u) {
            let far = i64(u64(j * P.stride));
            let v = vec3<i64>(q.x + ((s.x * far) >> 15u), q.y + ((s.y * far) >> 15u), q.z + ((s.z * far) >> 15u));
            let rise = v.x * v.x + v.y * v.y + v.z * v.z - base;
            if (rise >= top) { break; }
            let b = square(v);
            if (b != sq) {
                let high = limit(T[HEIGHT * P.s + b]);                 // 0: no tree, and that never stops a ray
                if (high > 0li && rise < high) { by = b; break; }
            }
        }
    }
    T[BY * P.s + sq] = by;
}

fn noise(g: u32, trait_no: u32) -> i64 {   // tree_ref.normal17
    var n = 0li;
    for (var j = 1u; j <= 6u; j = j + 1u) {
        let d = pcg(g ^ (0x9E3779B9u * (6u * trait_no + j)));
        n = n + i64(u64((d & 0xffffu) + (d >> 16u)));
    }
    return 2li * n - 786420li;
}

@compute @workgroup_size(256)
fn settle(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(local_invocation_index) li: u32) {
    let sq = gid.x;
    var count = vec4<u64>(0lu, 0lu, 0lu, 0lu);
    if (sq < P.s) {
        let w = who[sq];
        if (cover[sq] == TREE) {
            let age = T[AGE * P.s + sq];
            T[AGE * P.s + sq] = min(age, 0xfffffffeu) + 1u;
            if (w == DIES) {
                count.z = 1lu;
                count.w = fell(sq);
            }
        }
        if (w >= SPROUTS) {
            count.x = 1lu;
            var parent = sq;
            if (w == SPROUTS) { count.y = 1lu; } else { parent = nbr[sq * 4u + w - FROM]; }
            let g = pcg(sq ^ P.key_noise);
            for (var j = 0u; j < 5u; j = j + 1u) {   // H, F, C, W, Z: a parent is a tree, so nobody writes its traits now
                let long = j == 0u || j == 4u;
                var x = i64(row(TH + j, parent));
                if (w >= FROM) {
                    var size = i64(u64(P.noise_short));
                    if (long) { size = i64(u64(P.noise_long)); }
                    x = x + ((noise(g, j) * size + 268435456li) >> 29u);
                }
                var top = 65536li;
                if (long) { top = 393216li; }
                if (x < 0li) { x = -x; }
                if (x > top) { x = 2li * top - x; }
                T[(TH + j) * P.s + sq] = u32(u64(x));
            }
            cover[sq] = TREE;
            put(RECENT, sq, ONE20);
            T[STORE * P.s + sq] = gift[sq];
        }
    }
    let all = add_up(li, count);
    if (li == 0u) {
        atomicAdd(&sums.births, all.x);
        atomicAdd(&sums.sprouts, all.y);
        atomicAdd(&sums.deaths_soil, all.z);
        atomicAdd(&sums.rot, all.w);
    }
}
