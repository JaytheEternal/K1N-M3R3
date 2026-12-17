// forest_energy.wgsl -- the forest ENERGY pass of the Kinmere sim (job FC-CODE).
// Integer only (u64 allowed). All maths in u64; results written as the LOW 32 bits.
// Never touch channels 2 and up. Only square sq's own values are read or written. Exception (spec BP-1 B0): channel 2 when FE.ss16 != 0.
struct FEParams { S: u32, share16: u32, dq32: u32, smax: u32, ss16: u32, pad0: u32, pad1: u32, pad2: u32 }
struct FETotals { store: atomic<u64>, captured: atomic<u64>, drip: atomic<u64>, dumped: atomic<u64>,
                  overflow: atomic<u64> }
@group(0) @binding(0) var<uniform> FE: FEParams;
@group(0) @binding(1) var<storage, read_write> field: array<u32>;   // channel c of square sq at index c * FE.S + sq
@group(0) @binding(2) var<storage, read> light: array<u32>;         // this step's sunlight per square
@group(0) @binding(3) var<storage, read> cover: array<u32>;         // 0 = bare, 255 = forest
@group(0) @binding(4) var<storage, read_write> store: array<u32>;   // tree store per square
@group(0) @binding(5) var<storage, read_write> T: FETotals;
@compute @workgroup_size(64) fn forest_energy(@builtin(global_invocation_id) gid: vec3<u32>) {
    let sq = gid.x;
    if (sq >= FE.S) { return; }
    let f0 = u64(field[sq]);
    let f1 = u64(field[FE.S + sq]);
    let L = u64(light[sq]);
    let st = u64(store[sq]);
    var cap: u64 = 0lu;
    var drip: u64 = 0lu;
    var dump: u64 = 0lu;
    var st3: u64 = 0lu;
    var f0n: u64 = 0lu;
    var f1n: u64 = 0lu;
    if (cover[sq] == 255u && FE.ss16 != 0u) {
        // spec BP-1 B0: trees capture light from ch0 and ch2 in the sun's shares and drip fruit back the same way
        let f2 = u64(field[2u * FE.S + sq]);
        let sm = u64(FE.smax);
        var room: u64 = 0lu;
        if (st < sm) { room = sm - st; }
        var capt = (L * u64(FE.share16)) >> 16u;
        if (capt > room) { capt = room; }
        let cap2w = (capt * u64(FE.ss16)) >> 16u;
        var cap0 = capt - cap2w;
        var cap2 = cap2w;
        if (cap0 > f0) { cap0 = f0; }
        if (cap2 > f2) { cap2 = f2; }
        cap = cap0 + cap2;
        let st2 = st + cap;
        drip = (st2 * u64(FE.dq32)) >> 32u;
        let d2 = (drip * u64(FE.ss16)) >> 16u;
        st3 = st2 - drip;
        f0n = f0 - cap0 + drip - d2;
        f1n = f1;
        dump = 0lu;
        let f2n = f2 - cap2 + d2;
        if (f2n > 4294967295lu) { atomicOr(&T.overflow, 1lu); }
        field[2u * FE.S + sq] = u32(f2n & 4294967295lu);
    } else if (cover[sq] == 255u) {
        cap = (L * u64(FE.share16)) >> 16u;              // never more than f0
        if (cap > f0) { cap = f0; }
        let sm = u64(FE.smax);
        var room: u64 = 0lu;
        if (st < sm) { room = sm - st; }
        if (cap > room) { cap = room; }
        let st2 = st + cap;
        drip = (st2 * u64(FE.dq32)) >> 32u;
        st3 = st2 - drip;
        f0n = f0 - cap + drip;
        f1n = f1;
        dump = 0lu;
    } else {
        cap = 0lu;
        drip = 0lu;
        dump = st;
        st3 = 0lu;
        f0n = f0;
        f1n = f1 + st;
    }
    if (st3 > 4294967295lu || f0n > 4294967295lu || f1n > 4294967295lu) {
        atomicOr(&T.overflow, 1lu);
    }
    field[sq] = u32(f0n & 4294967295lu);
    field[FE.S + sq] = u32(f1n & 4294967295lu);
    store[sq] = u32(st3 & 4294967295lu);
    atomicAdd(&T.store, st3 & 4294967295lu);             // the value actually stored
    atomicAdd(&T.captured, cap);
    atomicAdd(&T.drip, drip);
    atomicAdd(&T.dumped, dump);
}
