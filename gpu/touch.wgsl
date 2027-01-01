// touch.wgsl -- spec SPACING C1, C2, C5, C5b: one new compute pass that writes what every creature
// feels (touch) into rows 20 to 22 of the brains' inputs. Whole numbers only; i64 needs no enable.
struct TParams {
    cap: u32,          // particle slots
    t: u32,            // the running step
    mode: u32,         // 0 = nobody feels; 1 = own touch; 2 = one random living slot's touch
    stamp: u32,        // which touch table a slot holds; 0 = never
    full0: u32, full1: u32, full2: u32,   // most each axis can hold, so the touch scales to -127..127
    pgx: u32,          // slot workgroups along x, as in spacing.wgsl
}

@group(0) @binding(0) var<uniform> TP: TParams;
@group(0) @binding(1) var<storage, read_write> parts: array<u32>;      // (NROWS, cap) row-major; parts[5*cap+i] == 1 is alive
@group(0) @binding(2) var<storage, read_write> bx: array<u32>;   // brains' inputs: 64 words a slot, rows 20..22 are the touch
@group(0) @binding(3) var<storage, read_write> touch: array<i32>;      // per slot: tu, tv, press (as spec SPACING)
@group(0) @binding(4) var<storage, read_write> stamp: array<u32>;      // which touch table this slot holds; 0 = never
@group(0) @binding(5) var<storage, read_write> slist: array<u32>;      // the living slots, lowest first
@group(0) @binding(6) var<storage, read_write> slistn: array<u32>;     // slistn[0] = how many are in slist

const ROW_TOUCH0: u32 = 20u;   // spec SPACING C5b: the touch lands in rows 20, 21, 22 of bx
const ROW_ALIVE: u32 = 5u;

fn mix32(x: u32) -> u32 {
    var z: u32 = x;
    z = z ^ (z >> 16u);
    z = z * 0x7feb352du;
    z = z ^ (z >> 15u);
    z = z * 0x846ca68bu;
    z = z ^ (z >> 16u);
    return z;
}

fn hash3(a: u32, b: u32, c: u32) -> u32 {
    return mix32(a ^ mix32(b ^ mix32(c)));
}

fn slot_id(gid: vec3<u32>) -> u32 {
    return gid.y * (TP.pgx * 256u) + gid.x;
}

// spec SPACING C5: one axis of the touch, scaled to -127..127 in i64 (/ cuts toward zero).
fn scaled(j: u32, full: u32) -> i32 {
    var q: i64 = i64(touch[j]) * 127li / i64(full);
    if q > 127li { q = 127li; }
    if q < -127li { q = -127li; }
    return i32(q);
}

@compute @workgroup_size(256)
fn b_touch(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i: u32 = slot_id(gid);
    if i >= TP.cap { return; }
    var v: vec3<i32> = vec3<i32>(0, 0, 0);
    if parts[ROW_ALIVE * TP.cap + i] == 1u && TP.mode != 0u {
        var d: u32 = i;
        if TP.mode == 2u && slistn[0] > 0u {
            let h: u32 = hash3(0x54434800u, TP.t, i);
            d = slist[h % slistn[0]];
        }
        if TP.stamp != 0u && stamp[d] == TP.stamp {
            v.x = scaled(3 * d + 0u, TP.full0);
            v.y = scaled(3 * d + 1u, TP.full1);
            v.z = scaled(3 * d + 2u, TP.full2);
        }
    }
    bx[64u * i + ROW_TOUCH0 + 0u] = bitcast<u32>(v.x);
    bx[64u * i + ROW_TOUCH0 + 1u] = bitcast<u32>(v.y);
    bx[64u * i + ROW_TOUCH0 + 2u] = bitcast<u32>(v.z);
}
