// headroom.wgsl -- the largest number of one table, for GpuGlobe.headroom (spec CF1 G2). It only reads the world.
// Two uses: the energies of the living (alive_at = where the alive row starts), or every cell of the field (alive_at = ALL).
const ALL: u32 = 0xffffffffu;
struct Sizes { n: u32, alive_at: u32, value_at: u32, pad: u32 }
@group(0) @binding(0) var<uniform> Z: Sizes;
@group(0) @binding(1) var<storage, read> V: array<u32>;
@group(0) @binding(2) var<storage, read_write> top: atomic<u32>;
var<workgroup> best: atomic<u32>;

@compute @workgroup_size(256)
fn largest(@builtin(workgroup_id) g: vec3<u32>, @builtin(local_invocation_index) li: u32) {
    if (li == 0u) {
        atomicStore(&best, 0u);   // not left to the driver: it held the last call's number
    }
    workgroupBarrier();
    let i = (g.y * 256u + g.x) * 256u + li;
    if (i < Z.n) {
        if (Z.alive_at == ALL || V[Z.alive_at + i] == 1u) {
            atomicMax(&best, V[Z.value_at + i]);
        }
    }
    workgroupBarrier();
    if (li == 0u) {
        atomicMax(&top, atomicLoad(&best));
    }
}
