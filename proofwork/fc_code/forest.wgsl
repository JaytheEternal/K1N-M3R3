struct FParams { S: u32, key: u32, pad0: u32, pad1: u32 }
@group(0) @binding(0) var<uniform> FP: FParams;
@group(0) @binding(1) var<storage, read> cover_in: array<u32>;
@group(0) @binding(2) var<storage, read> soil_in: array<u32>;
@group(0) @binding(3) var<storage, read> kq: array<u32>;
@group(0) @binding(4) var<storage, read> light: array<u32>;
@group(0) @binding(5) var<storage, read> nbr: array<u32>;          // 4 per square: nbr[4u * sq + d]
@group(0) @binding(6) var<storage, read_write> cover_out: array<u32>;
@group(0) @binding(7) var<storage, read_write> soil_out: array<u32>;
const COVER: u32 = 255u;
const A16: u64 = 5243lu;
const B32: u64 = 4295lu;
const S_GROW16: u64 = 52429lu;
const S_DIE16: u64 = 19661lu;
const P_DIE32: u64 = 85899346lu;
const U32: u64 = 10737418lu;
const M32: u64 = 0xFFFFFFFFlu;
fn pcg(v: u32) -> u32 {
    let s = v * 747796405u + 2891336453u;
    let w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
    return (w >> 22u) ^ w;
}
@compute @workgroup_size(64)
fn forest_tick(@builtin(global_invocation_id) gid: vec3<u32>) {
    let sq = gid.x;
    if (sq >= FP.S) { return; }
    let ci = cover_in[sq];
    let si = soil_in[sq];
    var n: u32 = 0u;
    for (var d: u32 = 0u; d < 4u; d = d + 1u) {
        if (cover_in[nbr[4u * sq + d]] == COVER) { n = n + 1u; }
    }
    let lu = u64(light[sq]);
    let su = u64(si);
    let a = (A16 * su * lu) >> 16u;
    let p_spread = (a * u64(n) * u64(n)) >> 4u;
    let s2 = (su * su) >> 16u;
    let s4 = (s2 * s2) >> 16u;
    let p_sprout = (B32 * s4) >> 16u;
    var p_grow: u64 = p_spread + p_sprout;
    if (p_grow > M32) { p_grow = M32; }
    if (su < S_GROW16) { p_grow = 0lu; }
    var p_die: u64 = 0lu;
    if (su < S_DIE16) { p_die = P_DIE32; }
    let r: u64 = u64(pcg(sq ^ FP.key));
    let born = (ci == 0u) & (r < p_grow);
    let died = (ci == COVER) & (r < p_die);
    var so: u64 = su;
    if (ci == COVER) {
        so = su - ((U32 * su) >> 32u);
    } else {
        so = su + ((u64(kq[sq]) * (65536lu - su)) >> 32u);
    }
    var co: u32 = 0u;
    if ((ci == COVER && !died) || born) { co = COVER; }
    cover_out[sq] = co;
    soil_out[sq] = u32(so);
}
