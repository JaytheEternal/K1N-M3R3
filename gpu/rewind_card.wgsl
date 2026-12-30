// rewind_card.wgsl -- old brains copied on the card, and written back (JOB-009).
// Bindings: 0 params, 1-4 brain blocks W0-W3, 5 LIST, 6 rows, 7 slots.
// One thread per child copies its whole row.
struct Params {
    count: u32,        // children in this pass
    first: u32,        // first child in LIST (record) 
    per: u32,          // rows in one brain block
    bw: u32,           // words in one brain row
    start: u32,        // first row in the chunk
    pad0: u32,
    pad1: u32,
    pad2: u32,
}
@group(0) @binding(0) var<uniform> P: Params;
@group(0) @binding(1) var<storage, read_write> W0: array<u32>;
@group(0) @binding(2) var<storage, read_write> W1: array<u32>;
@group(0) @binding(3) var<storage, read_write> W2: array<u32>;
@group(0) @binding(4) var<storage, read_write> W3: array<u32>;
@group(0) @binding(5) var<storage, read_write> LIST: array<u32>;
@group(0) @binding(6) var<storage, read_write> ROWS: array<u32>;
@group(0) @binding(7) var<storage, read_write> SLOTS: array<u32>;

fn wget(s: u32, i: u32) -> u32 {
    let c = s / P.per;
    let o = (s - c * P.per) * P.bw + i;
    switch c {
        case 0u: { return W0[o]; }
        case 1u: { return W1[o]; }
        case 2u: { return W2[o]; }
        default: { return W3[o]; }
    }
}

fn wset(s: u32, i: u32, v: u32) {
    let c = s / P.per;
    let o = (s - c * P.per) * P.bw + i;
    switch c {
        case 0u: { W0[o] = v; }
        case 1u: { W1[o] = v; }
        case 2u: { W2[o] = v; }
        default: { W3[o] = v; }
    }
}

@compute @workgroup_size(64)
fn record_rows(@builtin(global_invocation_id) gid: vec3<u32>) {
    let k = gid.x + gid.y * 65535u * 64u;
    if (k >= P.count) { return; }
    let slot = LIST[(P.first + k) * 2u];
    SLOTS[P.start + k] = slot;
    for (var i = 0u; i < P.bw; i++) {
        ROWS[(P.start + k) * P.bw + i] = wget(slot, i);
    }
}

@compute @workgroup_size(64)
fn restore_rows(@builtin(global_invocation_id) gid: vec3<u32>) {
    let k = gid.x + gid.y * 65535u * 64u;
    if (k >= P.count) { return; }
    let slot = SLOTS[P.start + k];
    for (var i = 0u; i < P.bw; i++) {
        wset(slot, i, ROWS[(P.start + k) * P.bw + i]);
    }
}
