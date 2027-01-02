// look.wgsl -- the world look painter (spec LOOK, L1 to L10). Compute only.
// Stages run one after the other in one encoder, in this order:
//   count  -> ground -> pixels -> (near only: bonds, discs) -> resolve
// plus, on refresh paints only, the energy_stats pass. All stage entry points
// share one bind group; flags in the uniform say which buffers are real and
// which case (far / near) this paint is.

const PI = 3.141592653589793;
const NONE = 4294967295u;

struct LP {
  view: u32, N: u32, px: u32, W: u32, H: u32, gx: u32, quality: u32, pad1: u32,
  cx: f32, cy: f32, cz: f32, R: f32, rx: f32, ry: f32, rz: f32, pad2: f32,
  ux: f32, uy: f32, uz: f32, pad3: f32
};

struct Uq {
  x0: f32, y0: f32, sx: f32, sy: f32, sq_px: f32,
  sunx: f32, suny: f32, sunz: f32, dim: f32, forest: f32,
  cap: u32, F: u32, S: u32, NN: u32, mode: u32, far: u32,
  has_bond: u32, has_gene: u32, has_forest: u32, sharing: u32,
  elo: f32, ehi: f32, sqr: f32, brain: f32,
  new_trees: u32, passed: u32, split: f32, day: f32,   // new_trees: 1 = the trees inherit height and fruit (tree_ref.py)
  fruit_drop: f32, pad6: f32, pad7: f32, pad8: f32    // fruit_drop: 2 * u in quanta, the fruit pot's dropping size before the tree's own W
};

@group(0) @binding(0) var<uniform> lp: LP;
@group(0) @binding(1) var<uniform> uq: Uq;
@group(0) @binding(2) var<storage, read> parts: array<u32>;
@group(0) @binding(3) var<storage, read> nq: array<i32>;
@group(0) @binding(4) var<storage, read> frames: array<f32>;
@group(0) @binding(5) var<storage, read> ground_tab: array<u32>;
@group(0) @binding(6) var<storage, read> cover_buf: array<u32>;
@group(0) @binding(7) var<storage, read> bond_buf: array<u32>;
@group(0) @binding(8) var<storage, read> bgene_buf: array<u32>;
@group(0) @binding(9) var<storage, read_write> counts: array<atomic<u32>>;
@group(0) @binding(10) var<storage, read_write> colour: array<u32>;
@group(0) @binding(11) var<storage, read_write> image: array<u32>;
@group(0) @binding(12) var<storage, read_write> keybuf: array<atomic<u32>>;
@group(0) @binding(13) var<storage, read_write> cls: array<u32>;
@group(0) @binding(14) var<storage, read_write> statbuf: array<f32>;
@group(0) @binding(15) var<storage, read_write> glow: array<atomic<u32>>;   // spec QUALITY: 5 a pixel: red, green, blue light, height of a bond, tree

@group(0) @binding(16) var<storage, read_write> mended: array<u32>;   // spec GLASS G9: 2 a slot: who it is, what was seen of it
@group(0) @binding(17) var<storage, read> width_buf: array<u32>;      // brain size per slot, 0 = has not thought yet
@group(0) @binding(18) var<storage, read_write> shown: array<atomic<u32>>;     // spec GLASS G7: 0 to 2 = work groups to start, 3 = how many, from 4 on = the slots in the picture
@group(0) @binding(19) var<storage, read> tree_buf: array<u32>;               // the new trees' table (tree_ref.ROWS by square), read only; a dummy with today's trees

fn frame_row(f: u32, k: u32) -> vec3<f32> {
  let o = f * 9u + k * 3u;
  return vec3(frames[o], frames[o + 1u], frames[o + 2u]);
}

fn square_of(face: u32, pu: u32, pv: u32) -> u32 {
  return face * uq.NN * uq.NN + (pu >> 16u) * uq.NN + (pv >> 16u);
}

fn alive(k: u32) -> bool { return parts[5u * uq.cap + k] == 1u; }

// --- spec LOOK L5: the class of one creature, from its four diet genes. -----
// Exact copy of bp_terrain.ways; ties broken by the lower index.
fn way_class(k: u32) -> u32 {
  var a = vec4<u32>(0u);
  for (var c = 0u; c < 4u; c = c + 1u) {
    a[c] = parts[(7u + c) * uq.cap + k];
  }
  let total = a.x + a.y + a.z + a.w;
  // top two genes by value, ties to the lower index (stable argsort of -a).
  var top1 = 0u;
  if (a.y > a.x) { top1 = 1u; }
  if (a.z > a[top1]) { top1 = 2u; }
  if (a.w > a[top1]) { top1 = 3u; }
  var top2 = 1u;
  if (top1 == 1u) { top2 = 0u; }
  if (0u != top1 && a.x > a[top2]) { top2 = 0u; }
  if (1u != top1 && a.y > a[top2]) { top2 = 1u; }
  if (2u != top1 && a.z > a[top2]) { top2 = 2u; }
  if (3u != top1 && a.w > a[top2]) { top2 = 3u; }
  let pair_sum = a[top1] + a[top2];
  let is_pair = ((top1 == 0u && top2 == 1u) || (top1 == 1u && top2 == 0u)
              || (top1 == 2u && top2 == 3u) || (top1 == 3u && top2 == 2u));
  // spec LOOK L5: same override order as bp_terrain.ways (own, 2, 1, 0, none).
  var cls = 4u;
  if (is_pair && 100u * pair_sum >= 80u * total) { cls = 3u; }
  if (100u * a.z >= 75u * total) { cls = 2u; }
  if (100u * a.x >= 75u * total) { cls = 1u; }
  if (100u * (a.y + a.w) >= 75u * total) { cls = 0u; }
  if (total == 0u) { cls = 4u; }
  return cls;
}

fn cls_of(k: u32) -> u32 {
  if (uq.mode == 1u) { return cls[k]; }
  return way_class(k);
}

fn cls_colour(c: u32) -> vec3<f32> {
  if (uq.mode == 1u) {
    if (c == 0u) { return vec3<f32>(95.0, 105.0, 100.0); }
    if (c == 1u) { return vec3<f32>(255.0, 225.0, 90.0); }
    if (c == 2u) { return vec3<f32>(255.0, 130.0, 40.0); }
    return vec3<f32>(255.0, 60.0, 190.0);
  }
  if (c == 0u) { return vec3<f32>(255.0, 45.0, 45.0); }
  if (c == 1u) { return vec3<f32>(60.0, 110.0, 255.0); }
  if (c == 2u) { return vec3<f32>(255.0, 225.0, 0.0); }
  if (c == 3u) { return vec3<f32>(240.0, 120.0, 180.0); }
  return vec3<f32>(0.0, 235.0, 255.0);
}

// --- spec LOOK L1..L4: ground colour of one square (L6 mix in the far case). -
fn ground_colour(s: u32) -> vec3<f32> {
  let kind = ground_tab[s];
  var col = vec3<f32>(0.0);
  if (kind == 0u) { col = vec3<f32>(86.0, 92.0, 56.0); }
  else if (kind == 1u) { col = vec3<f32>(62.0, 50.0, 58.0); }
  else if (kind == 2u) { col = vec3<f32>(52.0, 92.0, 44.0); }
  else { col = vec3<f32>(140.0, 114.0, 74.0); }
  if (uq.has_forest == 1u && uq.forest > 0.0) {
    // spec LOOK L4: forest cover mixed before the day and night shading.
    let c = f32(cover_buf[s]) / 255.0 * uq.forest;
    col = mix(col, vec3<f32>(22.0, 70.0, 38.0), c);
  }
  if (lp.quality == 1u) { return col; }          // spec QUALITY Q1: the light is added pixel by pixel
  // spec LOOK L3: day and night shading, then dim.
  let n0 = f32(nq[3u * s]) / 32768.0;
  let n1 = f32(nq[3u * s + 1u]) / 32768.0;
  let n2 = f32(nq[3u * s + 2u]) / 32768.0;
  let day = 0.55 + 0.45 * sqrt(max(0.0, n0 * uq.sunx + n1 * uq.suny + n2 * uq.sunz));
  var out = col * day * uq.dim;
  if (uq.far == 1u) {
    // spec LOOK L6: the far case blends the square's creature colours in.
    let base = 1u;
    let n = f32(atomicLoad(&counts[base + s]));
    if (n > 0.0) {
      let mean = vec3<f32>(f32(atomicLoad(&counts[base + uq.S + s])),
                           f32(atomicLoad(&counts[base + 2u * uq.S + s])),
                           f32(atomicLoad(&counts[base + 3u * uq.S + s]))) / n;
      let a = min(0.85, 0.75 * sqrt(n / 12.0));
      out = out * (1.0 - a) + mean * a;
    }
  }
  return out;
}

fn pack_rgb(c: vec3<f32>) -> u32 {
  let r = clamp(round(c.x), 0.0, 255.0);
  let g = clamp(round(c.y), 0.0, 255.0);
  let b = clamp(round(c.z), 0.0, 255.0);
  return u32(r) | (u32(g) << 8u) | (u32(b) << 16u) | (255u << 24u);
}

// --- spec LOOK L7: log(1 + energy) of the living, -1.0 for the dead. ---------
@compute @workgroup_size(256)
fn energy_stats(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let i = gid.y * (nwg.x * 256u) + gid.x;
  if (i >= uq.cap) { return; }
  if (parts[5u * uq.cap + i] == 0u) {
    statbuf[i] = -1.0;
  } else {
    statbuf[i] = log(1.0 + f32(parts[4u * uq.cap + i]));
  }
}

// --- spec LOOK L6: count the creatures of each square and their colours. ----
@compute @workgroup_size(256)
fn count(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let k = gid.y * (nwg.x * 256u) + gid.x;
  if (k >= uq.cap || !alive(k)) { return; }
  let s = square_of(parts[6u * uq.cap + k], parts[k], parts[uq.cap + k]);
  let base = 1u;               // counts[0] is the number of bonds in the picture
  atomicAdd(&counts[base + s], 1u);
  let col = cls_colour(cls_of(k));
  atomicAdd(&counts[base + uq.S + s], u32(col.x));
  atomicAdd(&counts[base + 2u * uq.S + s], u32(col.y));
  atomicAdd(&counts[base + 3u * uq.S + s], u32(col.z));
}

// --- spec LOOK L2, L4, L3 (and L6 in the far case): one thread per square. ---
@compute @workgroup_size(256)
fn ground(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let s = gid.y * (nwg.x * 256u) + gid.x;
  if (s >= uq.S) { return; }
  colour[s] = pack_rgb(ground_colour(s));
  if (lp.quality == 1u) {                          // spec QUALITY Q2: the height of this kind of land rides along
    let tall = array<u32, 4>(128u, 0u, 115u, 191u);   // both foods, lowland, grassland, dry plains: the order of ground_tab
    colour[s] = (colour[s] & 0xFFFFFFu) | (tall[min(ground_tab[s], 3u)] << 24u);
  }
}

// --- spec LOOK L1: the square under each pixel, black outside. ---------------
fn dir_to_square(d: vec3<f32>) -> u32 {
  var face = 0u;
  var best = dot(d, frame_row(0u, 0u));
  for (var f = 1u; f < 6u; f = f + 1u) {
    let v = dot(d, frame_row(f, 0u));
    if (v > best) { best = v; face = f; }
  }
  let dn = dot(d, frame_row(face, 0u));
  let du = dot(d, frame_row(face, 1u));
  let dv = dot(d, frame_row(face, 2u));
  let alpha = atan(du / dn);
  let beta = atan(dv / dn);
  let Nf = f32(uq.NN);
  let ui = u32(clamp(floor((alpha + PI / 4.0) / (PI / 2.0) * Nf), 0.0, Nf - 1.0));
  let vi = u32(clamp(floor((beta + PI / 4.0) / (PI / 2.0) * Nf), 0.0, Nf - 1.0));
  return face * uq.NN * uq.NN + ui * uq.NN + vi;
}

// --- spec QUALITY Q1 to Q4: one pixel of the planet, seen in direction d. ---
fn hash3(p: vec3<i32>) -> f32 {
  var h = u32(p.x) * 374761393u + u32(p.y) * 668265263u + u32(p.z) * 2147483647u;
  h = (h ^ (h >> 13u)) * 1274126177u;
  h = h ^ (h >> 16u);
  return f32(h & 0xFFFFu) / 65535.0;
}

fn noise(p: vec3<f32>) -> f32 {
  let b = vec3<i32>(floor(p));
  let f = p - floor(p);
  let w = f * f * (3.0 - 2.0 * f);
  let o = vec2<i32>(0, 1);
  let x00 = mix(hash3(b), hash3(b + o.yxx), w.x);
  let x10 = mix(hash3(b + o.xyx), hash3(b + o.yyx), w.x);
  let x01 = mix(hash3(b + o.xxy), hash3(b + o.yxy), w.x);
  let x11 = mix(hash3(b + o.xyy), hash3(b + o.yyy), w.x);
  return mix(mix(x00, x10, w.y), mix(x01, x11, w.y), w.z);
}

// Ridges and valleys: 0 to 1, fixed to the planet, one unit of p is one square.
fn ridges(p: vec3<f32>) -> f32 {
  let a = 1.0 - abs(2.0 * noise(p * 0.13 + 3.0) - 1.0);
  let b = 1.0 - abs(2.0 * noise(p * 0.31 + 17.0) - 1.0);
  let c = 1.0 - abs(2.0 * noise(p * 0.8 + 41.0) - 1.0);
  return 0.52 * a * a + 0.29 * b * b * (0.4 + 0.6 * a) + 0.12 * c + 0.07 * noise(p * 2.3 + 71.0);
}

// The land at p, flowing smoothly from one square's middle to the next: colour, and in w the height of that kind of land.
var<private> woods: f32;                           // forest cover at the last place land() looked at, 0 to 1

fn land(p: vec3<f32>) -> vec4<f32> {
  let d = normalize(p);
  let face = dir_to_square(d) / (uq.NN * uq.NN);
  let Nf = f32(uq.NN);
  let dn = dot(d, frame_row(face, 0u));
  let at = (atan(vec2<f32>(dot(d, frame_row(face, 1u)), dot(d, frame_row(face, 2u))) / dn) / (PI / 2.0) + 0.5) * Nf - 0.5;
  let c = floor(at);
  let f = at - c;
  let w = f * f * (3.0 - 2.0 * f);
  var sum = vec4<f32>(0.0);
  woods = 0.0;
  for (var k = 0u; k < 4u; k = k + 1u) {
    let o = vec2<f32>(f32(k & 1u), f32(k >> 1u));
    let a = ((c + o + 0.5) / Nf - 0.5) * PI / 2.0;   // the middle of that square; past the edge it lies on the next face
    let q = dir_to_square(normalize(frame_row(face, 0u) + tan(a.x) * frame_row(face, 1u) + tan(a.y) * frame_row(face, 2u)));
    let share = mix(1.0 - w, w, o);
    sum = sum + unpack4x8unorm(colour[q]) * share.x * share.y;
    if (uq.has_forest == 1u) { woods = woods + f32(cover_buf[q]) / 255.0 * share.x * share.y; }
  }
  return sum;
}

// From afar the borders between kinds of land are wide and ragged, close up they are where they are: 0 near, 1 far.
fn haze() -> f32 { return 1.0 - smoothstep(9.0, 26.0, uq.sq_px); }

fn wide_land(p: vec3<f32>) -> vec4<f32> {
  let w = haze();
  if (w <= 0.0) { return land(p); }
  let drift = (vec3<f32>(noise(p * 0.45 + 5.0), noise(p * 0.45 + 71.0), noise(p * 0.45 + 133.0)) - 0.5) * 3.6
            + (vec3<f32>(noise(p * 1.1 + 15.0), noise(p * 1.1 + 81.0), noise(p * 1.1 + 143.0)) - 0.5) * 1.6;
  let c = p + w * drift;
  var sum = land(c) * 0.28;
  var trees_ = woods * 0.28;
  for (var k = 0u; k < 4u; k = k + 1u) {
    let o = vec3<f32>(select(-1.0, 1.0, (k & 1u) == 1u), select(-1.0, 1.0, (k & 2u) == 2u), select(1.0, -1.0, k == 1u || k == 2u));
    sum = sum + land(c + 1.25 * w * o) * 0.18;
    trees_ = trees_ + woods * 0.18;
  }
  woods = trees_;
  return sum;
}

fn height(p: vec3<f32>) -> f32 {
  let base = wide_land(p).w * (1.0 + 0.45 * haze());    // lowlands lie low, dry plains high; from afar the basins are deeper
  let crowns = woods * min(1.0, 2.0 * uq.forest) * (0.1 + 0.42 * noise(p * 2.1 + 9.0));   // Q9: a forest is a raised, rough carpet
  return base + ridges(p) * (0.35 + 0.65 * base) + crowns;
}

fn planet(d: vec3<f32>, rim: f32) -> vec3<f32> {
  let sq = PI / 2.0 / f32(uq.NN);                // one square, as an angle
  let p = d / sq;
  let wob = (vec3<f32>(noise(p * 1.3 + 5.0), noise(p * 1.3 + 71.0), noise(p * 1.3 + 133.0)) - 0.5) * 0.32;
  let here = wide_land(p + wob);
  var col = here.xyz * 255.0 * (1.0 + haze() * 0.5 * (noise(p * 0.21 + 47.0) - 0.5));   // no two plains look quite the same
  let t1 = normalize(cross(d, select(vec3<f32>(0.0, 0.0, 1.0), vec3<f32>(1.0, 0.0, 0.0), abs(d.z) > 0.8)));
  let t2 = cross(d, t1);
  let e = 0.7;
  let h = height(p);
  let up1 = (height(p + e * t1) - h) / e;
  let up2 = (height(p + e * t2) - h) / e;
  let n = normalize(d - mix(1.1, 3.0, haze()) * (up1 * t1 + up2 * t2));
  let sun = vec3<f32>(uq.sunx, uq.suny, uq.sunz);
  let up = dot(d, sun);
  let day = smoothstep(-0.12, 0.3, up);
  let lit = day * (0.1 + 1.1 * max(0.0, dot(n, sun)));
  let sky = 0.75 + 0.5 * dot(n, d) * smoothstep(0.1, 1.1, h);   // valleys see less of the sky
  col = col * (0.62 + 0.5 * h);
  let sunk = haze() * (1.0 - smoothstep(0.05, 0.42, here.w));
  col = mix(col, col * vec3<f32>(0.5, 0.55, 0.68), sunk);        // the floor of a basin lies in shade
  col = mix(col, col * 1.12 + 8.0, smoothstep(1.0, 1.5, h));     // high ridges are paler
  var out = col * (lit * vec3<f32>(1.08, 1.02, 0.94) + (1.0 - 0.6 * day) * sky * vec3<f32>(0.27, 0.32, 0.46));
  if (lp.view == 2u) { out = out * (0.42 + 0.58 * sqrt(rim)); }     // the ball turns away from us towards its edge
  let veil = pow(1.0 - rim, 2.5);
  out = mix(out, vec3<f32>(95.0, 160.0, 255.0), veil * (0.05 + 0.65 * smoothstep(-0.25, 0.4, up)));
  return out * uq.dim;
}

@compute @workgroup_size(256)
fn pixels(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let i = gid.y * (nwg.x * 256u) + gid.x;
  if (i >= lp.W * lp.H) { return; }
  let X = i % lp.W;
  let Y = i / lp.W;
  let fxw = uq.x0 + (f32(X) + 0.5) * uq.sx;
  let fyw = uq.y0 + (f32(Y) + 0.5) * uq.sy;
  if (lp.view == 0u) {
    // net: W = 4*N*px, H = 3*N*px
    let np = uq.NN * lp.px;
    let Xn = u32(floor(fxw));
    let Yn = u32(floor(fyw));
    let col = Xn / np;
    let row = Yn / np;
    var face = 0u;
    var ok = false;
    if (col == 0u && row == 1u) { face = 3u; ok = true; }
    else if (col == 1u && row == 1u) { face = 0u; ok = true; }
    else if (col == 2u && row == 1u) { face = 1u; ok = true; }
    else if (col == 3u && row == 1u) { face = 2u; ok = true; }
    else if (col == 1u && row == 0u) { face = 4u; ok = true; }
    else if (col == 1u && row == 2u) { face = 5u; ok = true; }
    if (!ok) { image[i] = 0xFF000000u; return; }
    let ui = (Xn % np) / lp.px;
    let vi = uq.NN - 1u - (Yn % np) / lp.px;
    if (lp.quality == 1u) {
      let a1 = ((fxw - f32(col * np)) / f32(np) - 0.5) * PI / 2.0;
      let a2 = (0.5 - (fyw - f32(row * np)) / f32(np)) * PI / 2.0;
      let d0 = normalize(frame_row(face, 0u) + tan(a1) * frame_row(face, 1u) + tan(a2) * frame_row(face, 2u));
      image[i] = pack_rgb(planet(d0, 1.0));
      return;
    }
    image[i] = colour[face * uq.NN * uq.NN + ui * uq.NN + vi];
    return;
  }
  var d = vec3<f32>(0.0);
  var rim = 1.0;
  if (lp.view == 1u) {
    // map: W = 4*N*px, H = 2*N*px
    let lon = -PI + fxw * 2.0 * PI / f32(lp.W);
    let lat = PI / 2.0 - fyw * PI / f32(lp.H);
    d = vec3(cos(lat) * cos(lon), cos(lat) * sin(lon), sin(lat));
  } else {
    // sphere: W = H = D = 3*N*px
    let D = f32(3u * uq.NN * lp.px);
    let a = (fxw - D / 2.0) / lp.R;
    let b = (D / 2.0 - fyw) / lp.R;
    if (a * a + b * b > 1.0) {
      image[i] = 0xFF000000u;
      if (lp.quality == 1u) {                      // spec QUALITY Q4: air, seen against the black
        let away = sqrt(a * a + b * b);
        let edge = (a * vec3(lp.rx, lp.ry, lp.rz) + b * vec3(lp.ux, lp.uy, lp.uz)) / away;
        let sunny = 0.06 + 0.94 * smoothstep(-0.3, 0.45, dot(edge, vec3<f32>(uq.sunx, uq.suny, uq.sunz)));
        image[i] = pack_rgb(vec3<f32>(95.0, 160.0, 255.0) * 0.6 * sunny * exp(-(away - 1.0) / 0.018) * uq.dim);
      }
      return;
    }
    let z = sqrt(1.0 - a * a - b * b);
    d = a * vec3(lp.rx, lp.ry, lp.rz) + b * vec3(lp.ux, lp.uy, lp.uz)
      + z * vec3(lp.cx, lp.cy, lp.cz);
    rim = z;
  }
  if (lp.quality == 1u) { image[i] = pack_rgb(planet(d, rim)); return; }
  image[i] = colour[dir_to_square(d)];
}

// --- spec LOOK L8: the position of a creature on the full picture. -----------
fn face_pos(face: u32, puf: f32, pvf: f32) -> vec2<f32> {
  var pos = vec2<f32>(0.0);
  if (lp.view == 0u) {
    // net: fixed 4x3 layout of the faces
    var ccol = 1u; var crow = 1u;
    if (face == 1u) { ccol = 2u; crow = 1u; }
    else if (face == 2u) { ccol = 3u; crow = 1u; }
    else if (face == 3u) { ccol = 0u; crow = 1u; }
    else if (face == 4u) { ccol = 1u; crow = 0u; }
    else if (face == 5u) { ccol = 1u; crow = 2u; }
    pos.x = f32(ccol * uq.NN * lp.px) + puf * f32(lp.px) / 65536.0;
    pos.y = f32(crow * uq.NN * lp.px) + (f32(uq.NN) * 65536.0 - 1.0 - pvf) * f32(lp.px) / 65536.0;
  } else {
    let e1 = frame_row(face, 0u);
    let e2 = frame_row(face, 1u);
    let e3 = frame_row(face, 2u);
    let Lr = f32(uq.NN) * 65536.0;
    let a1 = (puf + 0.5) * (PI / 2.0) / Lr - PI / 4.0;
    let a2 = (pvf + 0.5) * (PI / 2.0) / Lr - PI / 4.0;
    var dir = e1 + tan(a1) * e2 + tan(a2) * e3;
    dir = dir / length(dir);
    if (lp.view == 1u) {
      // map: equirectangular lon / lat
      let lon = atan2(dir.y, dir.x);
      let lat = asin(clamp(dir.z, -1.0, 1.0));
      pos.x = (lon + PI) / (2.0 * PI) * f32(lp.W);
      pos.y = (PI / 2.0 - lat) / PI * f32(lp.H);
    } else {
      // sphere: near-side projection
      pos.x = f32(lp.W) / 2.0 + dot(dir, vec3(lp.rx, lp.ry, lp.rz)) * lp.R;
      pos.y = f32(lp.W) / 2.0 - dot(dir, vec3(lp.ux, lp.uy, lp.uz)) * lp.R;
    }
  }
  return pos;
}

fn slot_pos(k: u32) -> vec2<f32> {
  return face_pos(parts[6u * uq.cap + k], f32(parts[k]), f32(parts[uq.cap + k]));
}

fn slot_dir(k: u32) -> vec3<f32> {
  let face = parts[6u * uq.cap + k];
  let e1 = frame_row(face, 0u);
  let e2 = frame_row(face, 1u);
  let e3 = frame_row(face, 2u);
  let Lr = f32(uq.NN) * 65536.0;
  let a1 = (f32(parts[k]) + 0.5) * (PI / 2.0) / Lr - PI / 4.0;
  let a2 = (f32(parts[uq.cap + k]) + 0.5) * (PI / 2.0) / Lr - PI / 4.0;
  var dir = e1 + tan(a1) * e2 + tan(a2) * e3;
  return dir / length(dir);
}

fn seg_dist(p: vec2<f32>, a: vec2<f32>, b: vec2<f32>) -> f32 {
  let v = b - a;
  let ll = dot(v, v);
  var tt = 0.0;
  if (ll > 0.0) { tt = clamp(dot(p - a, v) / ll, 0.0, 1.0); }
  return length(p - (a + tt * v));
}

// A place of the full picture in pixels of the output: the window fills the whole output (spec LOOK L1).
fn on_screen(p: vec2<f32>) -> vec2<f32> {
  return vec2<f32>((p.x - uq.x0) / uq.sx, (p.y - uq.y0) / uq.sy);
}

// The pixels lo .. hi of the output around a box; hi < lo when the box is outside.
fn pixel_box(lo: vec2<f32>, hi: vec2<f32>) -> vec4<i32> {
  let a = clamp(floor(lo), vec2<f32>(0.0), vec2<f32>(f32(lp.W), f32(lp.H)));
  let b = clamp(ceil(hi), vec2<f32>(-1.0), vec2<f32>(f32(lp.W) - 1.0, f32(lp.H) - 1.0));
  return vec4<i32>(i32(a.x), i32(a.y), i32(b.x), i32(b.y));
}

// The pixels of row iy that the line a to b, w wide, can reach: at most a little more than it covers.
fn row_span(a: vec2<f32>, b: vec2<f32>, w: f32, iy: i32, lo: i32, hi: i32) -> vec2<i32> {
  let y = f32(iy) + 0.5;
  let room = w / 2.0 + 1.0;
  var t0 = 0.0;
  var t1 = 1.0;
  let dy = b.y - a.y;
  if (abs(dy) > 1e-3) {
    let p = (y - room - a.y) / dy;
    let q = (y + room - a.y) / dy;
    t0 = clamp(min(p, q), 0.0, 1.0);
    t1 = clamp(max(p, q), 0.0, 1.0);
  }
  let x0 = a.x + t0 * (b.x - a.x);
  let x1 = a.x + t1 * (b.x - a.x);
  return vec2<i32>(max(lo, i32(floor(clamp(min(x0, x1) - room, -2.0, 1e6))) - 1), min(hi, i32(ceil(clamp(max(x0, x1) + room, -2.0, 1e6))) + 1));
}

// Does the line a to b, w wide, touch the picture?
fn touches(a: vec2<f32>, b: vec2<f32>, w: f32) -> bool {
  let lo = vec2<f32>(-w / 2.0);
  let hi = vec2<f32>(f32(lp.W), f32(lp.H)) + w / 2.0;
  let d = b - a;
  var t0 = 0.0;
  var t1 = 1.0;
  for (var k = 0u; k < 2u; k = k + 1u) {
    if (abs(d[k]) < 1e-6) {
      if (a[k] < lo[k] || a[k] > hi[k]) { return false; }
    } else {
      let p = (lo[k] - a[k]) / d[k];
      let q = (hi[k] - a[k]) / d[k];
      t0 = max(t0, min(p, q));
      t1 = min(t1, max(p, q));
    }
  }
  return t0 <= t1;
}

// --- spec LOOK L8: the line from creature i towards creature j. True when a part of it is in the picture.
// Net: it stops at the edge of i's own face. Map: it goes the short way round and leaves the picture at the edge.
fn draw_half(i: u32, j: u32, wdt: f32) -> bool {
  let end = bond_end(i, j);
  if (end.z < 0.5) { return false; }
  let a = on_screen(slot_pos(i));
  let b = on_screen(end.xy);
  if (!touches(a, b, wdt)) { return false; }
  if (glassy() > 0.0) { return true; }             // spec GLASS: then the creatures draw their arms themselves
  let box = pixel_box(min(a, b) - wdt, max(a, b) + wdt);
  for (var iy = box.y; iy <= box.w; iy = iy + 1) {
    let span = row_span(a, b, wdt, iy, box.x, box.z);
    for (var ix = span.x; ix <= span.y; ix = ix + 1) {
      let away = seg_dist(vec2<f32>(f32(ix) + 0.5, f32(iy) + 0.5), a, b);
      if (away <= wdt / 2.0) {
        let at = u32(iy) * lp.W + u32(ix);
        atomicMax(&keybuf[at], 1u);
        if (lp.quality == 1u) { atomicMax(&glow[5u * at + 3u], u32(1000.0 * (1.0 - 2.0 * away / wdt))); }
      }
    }
  }
  return true;
}

// How far the creatures have turned from solids into glass at this zoom, 0 to 1 (spec GLASS G5).
fn glassy() -> f32 { return select(0.0, smoothstep(130.0, 200.0, uq.sq_px), lp.quality == 1u); }

// Where the line from i to j ends on the full picture; z = 0 when there is none to draw.
fn bond_end(i: u32, j: u32) -> vec3<f32> {
  let start = slot_pos(i);
  var to = slot_pos(j);
  if (lp.view == 0u) {
    let face = parts[6u * uq.cap + i];
    let d = slot_dir(j);
    let dn = dot(d, frame_row(face, 0u));
    if (dn <= 0.0) { return vec3<f32>(0.0); }
    let S = f32(uq.NN * lp.px);
    let fu = (atan(dot(d, frame_row(face, 1u)) / dn) / (PI / 2.0) + 0.5) * S;
    let fv = (atan(dot(d, frame_row(face, 2u)) / dn) / (PI / 2.0) + 0.5) * S;
    let corner = face_pos(face, 0.0, f32(uq.NN) * 65536.0 - 1.0);   // the face's own box on the net
    to = corner + vec2<f32>(fu, S - fv);
    var tmax = 1.0;
    if (to.x > corner.x + S) { tmax = min(tmax, (corner.x + S - start.x) / (to.x - start.x)); }
    if (to.x < corner.x) { tmax = min(tmax, (corner.x - start.x) / (to.x - start.x)); }
    if (to.y > corner.y + S) { tmax = min(tmax, (corner.y + S - start.y) / (to.y - start.y)); }
    if (to.y < corner.y) { tmax = min(tmax, (corner.y - start.y) / (to.y - start.y)); }
    to = start + max(tmax, 0.0) * (to - start);
  } else if (lp.view == 1u) {
    let W = f32(lp.W);
    if (to.x - start.x > W / 2.0) { to.x = to.x - W; }
    else if (start.x - to.x > W / 2.0) { to.x = to.x + W; }
  } else {
    let c = vec3(lp.cx, lp.cy, lp.cz);
    if (dot(slot_dir(i), c) <= 0.0 || dot(slot_dir(j), c) <= 0.0) { return vec3<f32>(0.0); }
  }
  return vec3<f32>(to, 1.0);
}

fn bond_width(i: u32, j: u32) -> f32 {
  var v = 0.0;
  if (uq.sharing == 1u) { v = f32(min(bgene_buf[i * 10u + 1u], bgene_buf[j * 10u + 1u])) / 65535.0; }
  return clamp(uq.sq_px * (0.03 + 0.09 * v), 1.0, select(8.0, 1e6, lp.quality == 1u));
}

// --- spec LOOK L8: one thread per slot; every bond once (partner > slot). ----
@compute @workgroup_size(256)
fn bonds(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let i = gid.y * (nwg.x * 256u) + gid.x;
  if (i >= uq.cap || uq.has_bond == 0u || !alive(i)) { return; }
  for (var e = 0u; e < 6u; e = e + 1u) {
    let j = bond_buf[i * 6u + e];
    if (j == NONE || j <= i || j >= uq.cap || !alive(j)) { continue; }
    let wdt = bond_width(i, j);
    let one = draw_half(i, j, wdt);
    let two = draw_half(j, i, wdt);
    if (one || two) { atomicAdd(&counts[0u], 1u); }
  }
}

// The radius of creature k in pixels of the output (spec LOOK L7).
fn radius_of(k: u32) -> f32 {
  let le = log(1.0 + f32(parts[4u * uq.cap + k]));
  var t = 0.5;
  if (uq.ehi > uq.elo) { t = clamp((le - uq.elo) / (uq.ehi - uq.elo), 0.0, 1.0); }
  return clamp(0.16 * uq.sq_px * (0.6 + 0.4 * t), 1.0, select(20.0, 1e6, lp.quality == 1u));
}

// --- spec QUALITY Q6: the solid of a creature. 0 pyramid (waste eaters), 1 ball (grass), 2 double pyramid (plains),
// 3 ring (own waste), 4 cube (everything): the shapes of the older key, always by way of life.
fn grown(shape: u32) -> f32 {                      // so that all five cover about as much of the screen
  let g = array<f32, 5>(1.4, 1.0, 1.25, 1.05, 1.12);
  return g[shape];
}

fn body_radius(k: u32) -> f32 {
  return 1.3 * radius_of(k) * grown(way_class(k));
}

// Which way the creature moves on the screen (y up), length 1.
fn heading(k: u32) -> vec2<f32> {
  let face = parts[6u * uq.cap + k];
  let v = vec2<f32>(f32(bitcast<i32>(parts[2u * uq.cap + k])), f32(bitcast<i32>(parts[3u * uq.cap + k])));
  let l = length(v);
  if (l < 1.0) { return vec2<f32>(0.0, 1.0); }
  let step = v / l * 6000.0;                       // a tenth of a square ahead
  let a = on_screen(slot_pos(k));
  let b = on_screen(face_pos(face, f32(parts[k]) + step.x, f32(parts[uq.cap + k]) + step.y));
  let d = vec2<f32>(b.x - a.x, a.y - b.y);
  let m = length(d);
  return select(vec2<f32>(0.0, 1.0), d / max(m, 1e-9), m > 1e-6);
}

var<private> thick: f32;       // how much of the body lies behind the pixel, 0 to about 2
// The surface at o (y up, 1 = body radius): normal, and in w how near an edge it is (0 to 1); w = -1 beside the body.
fn solid(shape: u32, o: vec2<f32>, dir: vec2<f32>) -> vec4<f32> {
  let miss = vec4<f32>(0.0, 0.0, 0.0, -1.0);
  let away = length(o);
  if (away > 1.0) { return miss; }
  if (shape == 1u) { thick = 2.0 * sqrt(1.0 - away * away); return vec4<f32>(o, sqrt(1.0 - away * away), 0.0); }
  if (shape == 3u) {
    let q = (away - 0.69) / 0.31;
    if (abs(q) > 1.0) { return miss; }
    thick = 1.2 * sqrt(1.0 - q * q);
    return vec4<f32>(o / away * q, sqrt(1.0 - q * q), 0.0);
  }
  // Body axes on the screen: x along the way it moves, leaning towards the viewer, then rolled so that several faces show.
  let ex = vec3<f32>(dir * 0.88, 0.47);
  let e0 = vec3<f32>(-dir.y, dir.x, 0.0);
  let e1 = cross(ex, e0);
  let ey = e0 * 0.87 + e1 * 0.5;
  let ez = cross(ex, ey);
  var near = 9.0;
  var next = 9.0;
  var back = -9.0;
  var n = vec3<f32>(0.0);
  let faces = select(select(8u, 6u, shape == 4u), 4u, shape == 0u);
  for (var f = 0u; f < faces; f = f + 1u) {
    var b = vec3<f32>(0.0);
    var far_out = 0.577;
    if (shape == 4u) {
      b[f / 2u] = select(-1.0, 1.0, (f & 1u) == 1u);
    } else if (shape == 2u) {
      b = vec3<f32>(select(-1.0, 1.0, (f & 1u) == 1u), select(-1.0, 1.0, (f & 2u) == 2u), select(-1.0, 1.0, (f & 4u) == 4u)) * 0.57735;
    } else {
      far_out = 0.3333;                             // the tip points along x
      if (f == 0u) { b = vec3<f32>(-1.0, 0.0, 0.0); }
      else if (f == 1u) { b = vec3<f32>(0.3333, 0.9428, 0.0); }
      else if (f == 2u) { b = vec3<f32>(0.3333, -0.4714, 0.8165); }
      else { b = vec3<f32>(0.3333, -0.4714, -0.8165); }
    }
    let m = ex * b.x + ey * b.y + ez * b.z;
    let room = far_out - dot(m.xy, o);
    if (abs(m.z) < 1e-5) { if (room < 0.0) { return miss; } continue; }
    let z = room / m.z;
    if (m.z > 0.0) {
      if (z < near) { next = near; near = z; n = m; } else if (z < next) { next = z; }
    } else if (z > back) { back = z; }
  }
  if (near < back) { return miss; }
  thick = near - back;
  return vec4<f32>(n, 1.0 - smoothstep(0.0, 0.16, min(next - near, near - back)));
}

// --- spec GLASS: one outline round the body and its arms, and one arm for every real bond. ---------------------------
struct Limbs { at: vec2<f32>, dir: vec2<f32>, r: f32, g: f32, n: u32, to: array<vec2<f32>, 6>, w: array<f32, 6>, other: array<u32, 6> };
var<private> limbs: Limbs;
var<private> along: f32;        // of the arm nearest to the last pixel: how far out it is, 0 = here, 1 = at the partner
var<private> arm: u32;          // its number, 9 = none

fn read_limbs(k: u32) {
  limbs.at = on_screen(slot_pos(k));
  let h = heading(k);
  limbs.dir = vec2<f32>(h.x, -h.y);
  limbs.r = 1.3 * radius_of(k);
  limbs.g = glassy();
  limbs.n = 0u;
  if (uq.has_bond == 0u) { return; }
  for (var e = 0u; e < 6u; e = e + 1u) {
    let j = bond_buf[k * 6u + e];
    if (j == NONE || j >= uq.cap || !alive(j)) { continue; }
    let end = bond_end(k, j);
    if (end.z < 0.5) { continue; }
    limbs.to[limbs.n] = on_screen(end.xy);
    limbs.w[limbs.n] = 0.5 * bond_width(k, j);
    limbs.other[limbs.n] = j;
    limbs.n = limbs.n + 1u;
  }
}

// How far p is outside the skin, in pixels (negative inside); body and arms flow into each other. Leaves in slope the way out.
var<private> slope: vec2<f32>;
fn skin(p: vec2<f32>) -> f32 {
  let q = p - limbs.at;
  let u = vec2<f32>(dot(q, limbs.dir), dot(q, vec2<f32>(-limbs.dir.y, limbs.dir.x)));
  let turn = atan2(u.y, u.x);
  let wave = 1.0 + 0.035 * cos(3.0 * turn + 0.7) + 0.02 * cos(5.0 * turn);
  var d = length(u * vec2<f32>(0.9, 1.08)) - limbs.r * wave;      // a little longer along the way it moves
  slope = q / max(length(q), 1e-4);
  let soft = 0.75 * limbs.r;
  var best = 1e9;
  arm = 9u;
  along = 0.0;
  for (var e = 0u; e < limbs.n; e = e + 1u) {
    let v = limbs.to[e] - limbs.at;
    let t = clamp(dot(q, v) / max(dot(v, v), 1e-6), 0.0, 1.0);
    if (t > 0.5) { continue; }                     // the other half is the partner's
    let off = q - t * v;
    let da = length(off) - limbs.w[e];
    if (da < best) { best = da; arm = e; along = t; }
    let h = max(soft - abs(d - da), 0.0) / soft;
    slope = mix(slope, off / max(length(off), 1e-4), select(0.5 * h, 1.0 - 0.5 * h, da < d));
    d = min(d, da) - h * h * soft * 0.25;
  }
  return d;
}

// A violet thread from the middle outwards; x along it, y beside it, both in body radii. How bright it is at this pixel.
fn thread(u: vec2<f32>, id: i32, n: i32, ends: f32) -> f32 {
  if (u.x < 0.2 || u.x > ends) { return 0.0; }
  let s = hash3(vec3<i32>(id, n, 41));
  let sway = 0.05 * sin(7.0 * u.x + 6.2832 * s) + 0.02 * sin(17.0 * u.x + 40.0 * s);
  let fade = smoothstep(0.2, 0.32, u.x) * (1.0 - smoothstep(0.65 * ends, ends, u.x));
  let fork = 0.3 * max(0.0, u.x - (0.5 + 0.12 * s));             // it splits in two further out
  let y = abs(u.y - sway * smoothstep(0.2, 0.5, u.x));
  let a = abs(y - fork) / 0.018;
  return fade * (exp(-a * a) + 0.3 * exp(-0.06 * a * a));
}

fn brain_of(k: u32) -> f32 {
  if (uq.brain == 0.0) { return 0.0; }             // a world without brains
  let h = select(0u, width_buf[k % arrayLength(&width_buf)], arrayLength(&width_buf) >= uq.cap);
  return select(f32(h), uq.brain, h == 0u);
}

fn over(below: vec3<f32>, light: vec3<f32>, much: f32) -> vec3<f32> { return below * (1.0 - much) + light * much; }

// The creature in its own colour over what lies behind it (spec GLASS G1 to G4, G9).
fn glass_colour(k: u32, p: vec2<f32>, behind: vec3<f32>) -> vec3<f32> {
  let d = skin(p);
  let r = limbs.r;
  let e = arm;
  let far_ = along;
  let out_ = slope;
  let q = p - limbs.at;
  let away = length(q) / r;
  let id = i32(k);
  var own = cls_colour(cls_of(k));
  if (e < 9u) {                                    // half way the arm has the mean of both colours
    own = mix(own, cls_colour(cls_of(limbs.other[e])), far_ * smoothstep(0.9, 1.6, away));
  }
  let line = 0.05 * r;
  let depth = clamp(-d / r, 0.0, 1.0);
  let u = vec2<f32>(dot(q, limbs.dir), dot(q, vec2<f32>(-limbs.dir.y, limbs.dir.x))) / r;
  let shape = way_class(k);
  var col = over(behind * mix(vec3<f32>(1.0), 0.35 + 0.65 * own / 255.0, 0.7), own * 0.6, 0.3 - 0.12 * smoothstep(0.0, 0.7, depth));   // clear, thinnest to look through in the middle
  let halo = (away - 0.35) / 0.3;
  col = over(col, own * 0.7, 0.24 * exp(-max(halo, 0.0) * max(halo, 0.0) * 3.0) * (1.0 - smoothstep(1.0, 1.3, away)));     // light round the nucleus

  let violet = vec3<f32>(178.0, 96.0, 255.0);
  let brain = brain_of(k);
  if (brain > 0.0) {                               // one thread for every four units of brain
    var bright = 0.0;
    let n = i32(clamp(round(brain / 4.0), 1.0, 16.0));
    if (away < 0.9) {
      for (var t = 0; t < n; t = t + 1) {
        let a = 6.2832 * (f32(t) + 0.7 * hash3(vec3<i32>(id, t, 43))) / f32(n);
        let c = vec2<f32>(cos(a), sin(a));
        bright = max(bright, thread(vec2<f32>(dot(u, c), c.x * u.y - c.y * u.x), id, t, 0.7 + 0.18 * hash3(vec3<i32>(id, t, 47))));
      }
    }
    col = over(col, violet + 50.0 * bright, 0.85 * min(bright, 1.0));
    let core = away / 0.46;
    col = col + violet * 0.3 * exp(-core * core * core * core);
  }

  // a soft nucleus with the outline of its diet
  let o = q / (r * grown(shape) * mix(1.0, 0.44, limbs.g));
  let hit = solid(shape, vec2<f32>(o.x, -o.y), vec2<f32>(limbs.dir.x, -limbs.dir.y));
  if (hit.w >= 0.0) {
    let sun = normalize(vec3<f32>(-0.5, 0.6, 0.65));
    let body = own * (0.58 + 0.44 * max(0.0, dot(hit.xyz, sun))) + 24.0;
    let edge = smoothstep(0.0, 0.22, thick);
    var soft = over(col, body, edge * (0.42 + 0.4 * (1.0 - exp(-1.6 * thick))));
    soft = soft + (own * 0.3 + 25.0) * 0.9 * hit.w * edge;                                             // folds
    let mid = length(o + vec2<f32>(0.14, 0.18)) / 0.42;
    soft = soft + (own * 0.25 + 45.0) * exp(-mid * mid);
    let gleam = max(0.0, dot(hit.xyz, normalize(sun + vec3<f32>(0.0, 0.0, 1.0))));
    let lit = own * (0.36 + 0.74 * max(0.0, dot(hit.xyz, sun))) + 120.0 * pow(gleam, 40.0) + 55.0 * hit.w;
    col = mix(lit, soft, limbs.g);
  }

  for (var b = 0; b < 8 && away < 1.0; b = b + 1) {      // bubbles
    let turn = 6.2832 * hash3(vec3<i32>(id, b, 1));
    let c = vec2<f32>(cos(turn), sin(turn)) * (0.55 + 0.28 * hash3(vec3<i32>(id, b, 2)));
    let s = length(u - c) / (0.025 + 0.045 * hash3(vec3<i32>(id, b, 3)));
    if (s < 1.0) { col = over(col, own * 0.7 + 80.0, 0.08 + 0.4 * s * s * s); }
  }

  let gold = min(1.0, 3.0 * f32(mended[2u * k + 1u] & 0xFFFFu) / max(uq.day, 1.0));
  if (gold > 0.0) {                                // came close to starving and recovered: a gold scar along one side
    let at = 6.2832 * hash3(vec3<i32>(id, 0, 53));
    let c = vec2<f32>(cos(at), sin(at));
    let s = vec2<f32>(dot(u, c), c.x * u.y - c.y * u.x);
    if (s.x > 0.3) {
      let seam = (s.x - 0.74 + 0.25 * s.y * s.y) / 0.13;
      col = over(col, vec3<f32>(255.0, 176.0, 40.0), gold * 0.3 * exp(-seam * seam - 5.0 * s.y * s.y));
      for (var b = 0; b < 26; b = b + 1) {
        let y = 1.1 * (hash3(vec3<i32>(id, b, 59)) - 0.5);
        let x = 0.74 - 0.25 * y * y + 0.24 * (hash3(vec3<i32>(id, b, 61)) - 0.5);
        let f = length(s - vec2<f32>(x, y)) / (0.014 + 0.018 * hash3(vec3<i32>(id, b, 67)));
        if (f < 3.0) { col = over(col, vec3<f32>(255.0, 214.0, 110.0), gold * min(1.0, 1.3 * exp(-f * f) + 0.25 * exp(-0.6 * f * f))); }
      }
    }
  }

  let lamp = max(0.0, dot(out_, normalize(vec2<f32>(-0.55, -0.8))));
  let mid = (d + 1.2 * line) / line;
  col = over(col, own * 0.75 + 70.0 + 110.0 * lamp, (0.45 + 0.5 * lamp) * exp(-mid * mid * 1.6));          // the skin
  let mid2 = (d + 3.4 * line) / (0.7 * line);
  col = over(col, own * 0.8 + 20.0, 0.25 * exp(-mid2 * mid2));
  let cover = smoothstep(0.7, -0.7, d);
  if (limbs.g < 1.0) {                             // on the way from solid to glass: a white tube and a solid body
    let tube = select(behind, vec3<f32>(215.0, 215.0, 205.0), e < 9u && away > 0.6);
    let o = q / (r * grown(shape));
    let hit = solid(shape, vec2<f32>(o.x, -o.y), vec2<f32>(limbs.dir.x, -limbs.dir.y));
    var was = tube;
    if (hit.w >= 0.0) {
      was = own * (0.3 + 0.66 * max(0.0, dot(hit.xyz, normalize(vec3<f32>(-0.5, 0.6, 0.65))))) + 38.0 * hit.w;
    }
    col = mix(was, col, limbs.g);
  }
  return mix(behind, col, cover);
}

// --- spec GLASS G9: watch every creature for a narrow escape. Reads the world, writes only the painter's own notes.
// Notes of a slot: who it is (its genes); then bit 31 = was nearly out of energy, bit 30 = has been seen climbing since, low half = gold left, in steps.
@compute @workgroup_size(256)
fn mend(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let k = gid.y * (nwg.x * 256u) + gid.x;
  if (k >= uq.cap) { return; }
  if (!alive(k)) { mended[2u * k] = 0u; mended[2u * k + 1u] = 0u; return; }
  var who = 2166136261u;
  for (var c = 0u; c < 2u * uq.F; c = c + 1u) { who = (who ^ parts[(7u + c) * uq.cap + k]) * 16777619u; }
  if (uq.has_gene == 1u) { for (var c = 0u; c < 10u; c = c + 1u) { who = (who ^ bgene_buf[10u * k + c]) * 16777619u; } }
  var note = mended[2u * k + 1u];
  if (mended[2u * k] != who) { note = 0u; }        // another creature lives in this slot now
  let e = f32(parts[4u * uq.cap + k]) / uq.split;
  var gold = note & 0xFFFFu;
  gold = gold - min(gold, uq.passed);
  var seen = note & 0xC0000000u;
  if (e < 0.03) { seen = 0x80000000u; gold = 0u; }
  else if (seen == 0x80000000u && e < 0.25) { seen = 0xC0000000u; }
  else if (seen == 0xC0000000u && e >= 0.25) { seen = 0u; gold = min(u32(uq.day), 65535u); }
  else if (seen == 0x80000000u) { seen = 0u; }     // from nothing to plenty at once: that is a newborn, not an escape
  mended[2u * k] = who;
  mended[2u * k + 1u] = seen | gold;
}

// --- spec GLASS G7: only creatures that reach into the picture are drawn. First they are listed, then counted into work groups;
// each gets ROWS invocations, which share its rows. The order in the list does not matter: all marks are maxima or sums.
const ROWS = 32u;
@compute @workgroup_size(256)
fn list_shown(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let k = gid.y * (nwg.x * 256u) + gid.x;
  if (k >= uq.cap || !alive(k)) { return; }
  if (lp.view == 2u && dot(slot_dir(k), vec3(lp.cx, lp.cy, lp.cz)) <= 0.0) { return; }
  read_limbs(k);
  let room = 1.7 * body_radius(k);                 // the light it gives off reaches furthest
  var lo = limbs.at - room;
  var hi = limbs.at + room;
  for (var e = 0u; e < limbs.n; e = e + 1u) {
    let m = 0.5 * (limbs.at + limbs.to[e]);
    lo = min(lo, m - limbs.w[e] - 1.0);
    hi = max(hi, m + limbs.w[e] + 1.0);
  }
  if (any(hi < vec2<f32>(0.0)) || lo.x > f32(lp.W) || lo.y > f32(lp.H)) { return; }
  atomicStore(&shown[4u + atomicAdd(&shown[3], 1u)], k);
}

@compute @workgroup_size(1)
fn count_shown() {
  let n = (atomicLoad(&shown[3]) * ROWS + 255u) / 256u;
  let wide = min(n, 65535u);
  atomicStore(&shown[0], wide);
  atomicStore(&shown[1], select(1u, (n + 65534u) / 65535u, n > 65535u));
  atomicStore(&shown[2], 1u);
}

// Every creature marks the pixels inside its skin; bodies lie over arms, higher slots over lower ones. The second time round
// (glass_below) the second creature of each pixel is found: it shows through the first.
@compute @workgroup_size(256)
fn glass(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) { mark(gid, nwg, false); }
@compute @workgroup_size(256)
fn glass_below(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) { mark(gid, nwg, true); }

fn mark_row(k: u32, iy: i32, x0: i32, x1: i32, below: bool) {
  for (var ix = x0; ix <= x1; ix = ix + 1) {
    let p = vec2<f32>(f32(ix) + 0.5, f32(iy) + 0.5);
    let at = u32(iy) * lp.W + u32(ix);
    let key = 2u + k + select(0u, uq.cap, distance(p, limbs.at) < 1.1 * limbs.r);
    let top = atomicLoad(&keybuf[at]);
    if (below) {
      if (key >= top || key <= atomicLoad(&keybuf[lp.W * lp.H + at])) { continue; }
    } else if (key <= top) { continue; }           // somebody in front is already there: no need to work out the skin
    if (skin(p) < 0.7) {
      if (below) { atomicMax(&keybuf[lp.W * lp.H + at], key); } else { atomicMax(&keybuf[at], key); }
    }
  }
}

fn mark(gid: vec3<u32>, nwg: vec3<u32>, below: bool) {
  let i = gid.y * (nwg.x * 256u) + gid.x;
  if (i / ROWS >= atomicLoad(&shown[3])) { return; }
  let k = atomicLoad(&shown[4u + i / ROWS]);
  read_limbs(k);
  let room = 1.75 * limbs.r;                       // beyond this an arm has its own width, see skin()
  let box = pixel_box(limbs.at - room, limbs.at + room);
  for (var iy = box.y + i32(i % ROWS); iy <= box.w; iy = iy + i32(ROWS)) {
    let half = sqrt(max(0.0, room * room - (f32(iy) + 0.5 - limbs.at.y) * (f32(iy) + 0.5 - limbs.at.y)));
    mark_row(k, iy, max(box.x, i32(floor(limbs.at.x - half))), min(box.z, i32(ceil(limbs.at.x + half))), below);
  }
  for (var e = 0u; e < limbs.n; e = e + 1u) {      // the arms, a row at a time, no wider than they are
    let m = 0.5 * (limbs.at + limbs.to[e]);
    let w = 2.0 * limbs.w[e] + 3.0 + select(0.0, 0.4 * limbs.r, limbs.n > 1u);       // a web hangs between arms that lie close together
    let abox = pixel_box(min(limbs.at, m) - w, max(limbs.at, m) + w);
    for (var iy = abox.y + i32(i % ROWS); iy <= abox.w; iy = iy + i32(ROWS)) {
      let span = row_span(limbs.at, m, w, iy, abox.x, abox.z);
      mark_row(k, iy, span.x, span.y, below);
    }
  }
}

// --- spec QUALITY Q9: tiny moss trees that tower over the creatures. With today's trees place, height and form are decoration; how
// many there are is the forest's cover: a square has a tree with that chance. With the new trees (uq.new_trees) a covered square
// holds one tree and its height, its crown and its fruit are the world's own numbers, read from tree_buf on the card: nothing is
// read back and looking changes nothing. Place and form stay decoration.
// Q10: from afar a tree is seen from above, a crown inside its own square, so that a forest looks as large as it is. Closer in the tree
// rises out of its crown, and the crown fades.
struct Tree { there: bool, foot: vec2<f32>, up: vec2<f32>, tall: f32, face: f32, day: f32,
              mid: vec2<f32>, du: vec2<f32>, dv: vec2<f32>,   // the crown's middle, and one square along each side, on the screen
              crown: f32, ripe: f32 };               // crown radius in squares; fruit ripeness 0 to 1 (new trees; 0 with today's)

const CROWN = 0.42;                                // radius of a crown in squares; its middle is at most 0.06 beside the square's
const FRUIT = vec3<f32>(255.0, 170.0, 40.0);       // ripe fruit; the same numbers stand in look.py

fn risen() -> f32 { return smoothstep(36.0, 110.0, uq.sq_px); }          // 0 seen from above, 1 at full height
fn crown_shows() -> f32 { return smoothstep(15.0, 24.0, uq.sq_px) * (1.0 - smoothstep(0.5, 1.0, risen())); }

fn tree(s: u32) -> Tree {
  var t: Tree;
  t.there = false;
  let c = f32(cover_buf[s]) / 255.0;
  let id = vec3<i32>(i32(s), 0, 7);
  if (c <= 0.04 + 0.9 * hash3(id)) { return t; }
  let NN = uq.NN;
  let face = s / (NN * NN);
  var pu = (f32((s / NN) % NN) + 0.1 + 0.8 * hash3(id + 11)) * 65536.0;
  var pv = (f32(s % NN) + 0.1 + 0.8 * hash3(id + 23)) * 65536.0;
  let up_ = risen();
  if (up_ < 1.0) {
    let mu = (f32((s / NN) % NN) + 0.5) * 65536.0;
    let mv = (f32(s % NN) + 0.5) * 65536.0;
    t.du = on_screen(face_pos(face, mu + 32000.0, mv)) - on_screen(face_pos(face, mu - 32000.0, mv));
    t.dv = on_screen(face_pos(face, mu, mv + 32000.0)) - on_screen(face_pos(face, mu, mv - 32000.0));
    if (max(length(t.du), length(t.dv)) > 3.0 * uq.sq_px) {     // the flat map tears squares apart at its poles and its seam
      t.du = vec2<f32>(uq.sq_px, 0.0);
      t.dv = vec2<f32>(0.0, -uq.sq_px);
    }
    let cu = mu + 0.12 * (hash3(id + 11) - 0.5) * 65536.0;
    let cv = mv + 0.12 * (hash3(id + 23) - 0.5) * 65536.0;
    t.mid = on_screen(face_pos(face, cu, cv));
    pu = mix(cu, pu, up_);                         // the foot moves from the middle of the crown to its own place
    pv = mix(cv, pv, up_);
  }
  let Lr = f32(NN) * 65536.0;
  let d = normalize(frame_row(face, 0u) + tan(pu * (PI / 2.0) / Lr - PI / 4.0) * frame_row(face, 1u) + tan(pv * (PI / 2.0) / Lr - PI / 4.0) * frame_row(face, 2u));
  t.foot = on_screen(face_pos(face, pu, pv));
  var lean = vec2<f32>(0.12 * (hash3(id + 61) - 0.5), -1.0);    // seen from the side, so that a tree has a height on the screen
  if (lp.view == 2u) {
    if (dot(d, vec3(lp.cx, lp.cy, lp.cz)) <= 0.0) { return t; }
    lean = lean + 0.5 * vec2<f32>(dot(d, vec3(lp.rx, lp.ry, lp.rz)), -dot(d, vec3(lp.ux, lp.uy, lp.uz)));
  }
  t.up = normalize(lean);
  t.crown = CROWN;
  t.ripe = 0.0;
  if (uq.new_trees == 1u) {
    // The world's own numbers (tree_ref.ROWS: height row 1 in squares * 65536, 0 to 6; fruit pot row 3 in quanta;
    // W row 12, /65536). The same sums as look.tree_tall_squares, tree_crown_squares and fruit_ripe: drawn height
    // rises with real height, most of it in the low trees, with a floor so a seedling shows; the crown grows with height too; ripe is
    // the pot against its dropping size, 2 * u * W.
    let h = clamp(f32(tree_buf[uq.S + s]) / 65536.0, 0.0, 6.0);
    t.tall = uq.sq_px * max(0.22, 3.3 * (1.0 - exp(-h / 1.6)) / (1.0 - exp(-6.0 / 1.6))) * up_;
    t.crown = CROWN * (0.45 + 0.55 * h / 6.0);
    let pot = f32(tree_buf[3u * uq.S + s]);
    let drop = uq.fruit_drop * f32(tree_buf[12u * uq.S + s]) / 65536.0;
    if (pot > 0.0) { t.ripe = select(1.0, min(1.0, pot / drop), drop > 0.0); }
  } else {
    t.tall = uq.sq_px * (1.7 + 1.5 * hash3(id + 37)) * up_;
  }
  t.face = hash3(id + 71);
  t.day = smoothstep(-0.12, 0.3, dot(d, vec3<f32>(uq.sunx, uq.suny, uq.sunz)));
  t.there = true;
  return t;
}

fn tree_slices() -> u32 {                          // the same rule as in look.py
  return select(select(1u, 4u, uq.sq_px >= 24.0), 32u, uq.sq_px >= 64.0);
}

// Half the width of the fronds at height y (0 foot, 1 tip): tiers, each wide below and narrow above, with ragged ends.
fn fronds(t: Tree, y: f32) -> f32 {
  if (y < 0.2 || y > 1.0) { return 0.0; }
  let n = 5.0 + floor(3.0 * t.face);
  let f = fract((y - 0.2) / 0.8 * n);
  return t.tall * (0.03 + 0.24 * (1.0 - y)) * (1.0 - 0.62 * f);
}

// p seen from the tree: x across, y from the foot (0) to the tip (1).
fn tree_at(t: Tree, p: vec2<f32>) -> vec2<f32> {
  let q = p - t.foot;
  return vec2<f32>(dot(q, vec2<f32>(-t.up.y, t.up.x)), dot(q, t.up) / t.tall);
}

// 1 in the fronds, 2 on the stem, 0 beside the tree.
fn tree_part(t: Tree, q: vec2<f32>) -> u32 {
  if (t.tall < 1.0) { return 0u; }
  if (q.y < 0.0 || q.y > 1.0) { return 0u; }
  let droop = q.y + 0.22 * abs(q.x) / t.tall;      // the fronds hang down at their ends
  if (abs(q.x) < fronds(t, droop) * (0.86 + 0.14 * cos(q.x / t.tall * 190.0))) { return 1u; }
  if (abs(q.x) < max(0.5, t.tall * 0.03 * (1.15 - q.y))) { return 2u; }
  return 0u;
}

// How many fruit dots a new tree shows, and whether p is on one of them, standing up:
// none with an empty pot, then one for the first fruit and up to seven as the pot fills
// to dropping size; the dots grow with ripeness. Place is decoration, as the tree's is.
// The same rules as look.fruit_dots and fruit_dot_radius.
fn fruit_count(t: Tree) -> u32 {
  if (t.ripe <= 0.0) { return 0u; }
  return min(7u, 1u + u32(6.0 * min(1.0, t.ripe)));
}

fn fruit_at(t: Tree, p: vec2<f32>) -> bool {
  if (t.ripe <= 0.0 || t.tall < 8.0) { return false; }
  let q = tree_at(t, p);
  let r = max(1.2, min(uq.sq_px * (0.03 + 0.05 * t.ripe), 0.06 * t.tall));
  let seed = i32(t.face * 997.0);
  for (var k = 0u; k < 7u; k = k + 1u) {
    if (k >= fruit_count(t)) { break; }
    let id = vec3<i32>(seed + i32(k) * 7, 3, 91);
    let y = 0.32 + 0.58 * hash3(id);
    let x = (hash3(id + 13) - 0.5) * 1.5 * fronds(t, y);
    if (length(vec2<f32>(q.x - x, (q.y - y) * t.tall)) <= r) { return true; }
  }
  return false;
}

// The same fruit seen from above, in the crown: c is crown_at's answer (squares from the middle).
fn fruit_in_crown(t: Tree, c: vec3<f32>) -> bool {
  if (t.ripe <= 0.0) { return false; }
  let r = min(0.05 + 0.05 * t.ripe, 0.2 * t.crown);   // a small crown gets smaller dots
  let seed = i32(t.face * 997.0);
  for (var k = 0u; k < 7u; k = k + 1u) {
    if (k >= fruit_count(t)) { break; }
    let id = vec3<i32>(seed + i32(k) * 7, 5, 57);
    let ang = hash3(id) * 2.0 * PI;
    let at = vec2<f32>(cos(ang), sin(ang)) * (t.crown * 0.72 * sqrt(hash3(id + 13)));
    if (distance(c.xy, at) <= r) { return true; }
  }
  return false;
}

// p in the crown seen from above: x, y in squares from its middle, z = 0 in the middle to 1 at the ragged edge; more than 1 is beside it.
fn crown_at(t: Tree, p: vec2<f32>) -> vec3<f32> {
  let det = t.du.x * t.dv.y - t.du.y * t.dv.x;
  if (abs(det) < 1.0) { return vec3<f32>(0.0, 0.0, 9.0); }       // the edge of the globe: nothing left to see
  let q = p - t.mid;
  let e = vec2<f32>(q.x * t.dv.y - q.y * t.dv.x, q.y * t.du.x - q.x * t.du.y) / det;
  let points = 7.0 + floor(4.0 * t.face);
  let edge = t.crown * (0.86 + 0.14 * cos(points * atan2(e.y, e.x + 1e-6) + 40.0 * t.face));
  return vec3<f32>(e, length(e) / edge);
}

fn crown_colour(t: Tree, p: vec2<f32>) -> vec3<f32> {
  let c = crown_at(t, p);
  let light = t.day * vec3<f32>(1.05, 1.02, 0.95) + (1.0 - 0.6 * t.day) * vec3<f32>(0.32, 0.38, 0.52);
  if (fruit_in_crown(t, c)) { return FRUIT * light * (0.8 + 0.4 * t.ripe); }
  let green = mix(vec3<f32>(38.0, 108.0, 66.0), vec3<f32>(88.0, 132.0, 58.0), t.face);
  let f = fract(3.0 * min(c.z, 0.999));            // three tiers, each throws a shadow on the one below it
  let q = p - t.mid;
  let side_ = dot(q / max(length(q), 1.0), vec2<f32>(-0.6, -0.8)) * min(1.0, c.z);
  return green * light * (1.1 - 0.4 * c.z) * (0.75 + 0.35 * f) * (1.0 + 0.3 * side_);
}

@compute @workgroup_size(256)
fn trees(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  // Large trees are shared out: each invocation draws every `slices`-th row of one tree, else a few would do all the work.
  let i = gid.y * (nwg.x * 256u) + gid.x;
  let slices = tree_slices();
  let s = i / slices;
  if (s >= uq.S) { return; }
  let t = tree(s);
  if (!t.there) { return; }
  if (crown_shows() > 0.0) {
    let reach = 0.5 * (abs(t.du) + abs(t.dv));
    let b = pixel_box(t.mid - reach, t.mid + reach);
    for (var iy = b.y + i32(i % slices); iy <= b.w; iy = iy + i32(slices)) {
      for (var ix = b.x; ix <= b.z; ix = ix + 1) {
        if (crown_at(t, vec2<f32>(f32(ix) + 0.5, f32(iy) + 0.5)).z <= 1.0) {
          atomicMax(&glow[5u * (u32(iy) * lp.W + u32(ix)) + 4u], (1u << 19u) | s);      // under every standing tree
        }
      }
    }
  }
  if (t.tall < 1.0) { return; }
  let top = t.foot + t.up * t.tall;
  let wide = vec2<f32>(0.28 * t.tall + 0.09 * uq.sq_px, 0.1 * t.tall);   // the extra room is for fruit dots at the fronds' edge
  let box = pixel_box(min(t.foot, top) - wide, max(t.foot, top) + wide);
  let front = u32(clamp(t.foot.y / f32(lp.H) * 2048.0 + 1024.0, 1.0, 8190.0));   // the nearer foot stands in front
  for (var iy = box.y + i32(i % slices); iy <= box.w; iy = iy + i32(slices)) {
    for (var ix = box.x; ix <= box.z; ix = ix + 1) {
      let at = vec2<f32>(f32(ix) + 0.5, f32(iy) + 0.5);
      if (tree_part(t, tree_at(t, at)) > 0u || fruit_at(t, at)) {
        atomicMax(&glow[5u * (u32(iy) * lp.W + u32(ix)) + 4u], (front << 19u) | s);
      }
    }
  }
}

fn tree_colour(t: Tree, p: vec2<f32>) -> vec3<f32> {
  let light = t.day * vec3<f32>(1.05, 1.02, 0.95) + (1.0 - 0.6 * t.day) * vec3<f32>(0.32, 0.38, 0.52);
  let q = tree_at(t, p);
  if (fruit_at(t, p)) { return FRUIT * light * (0.8 + 0.4 * t.ripe); }
  let shade = 0.35 + 0.75 * clamp(q.y, 0.0, 1.0);  // dark at the foot, light at the tip
  if (tree_part(t, q) == 2u) { return vec3<f32>(132.0, 106.0, 70.0) * light * shade; }
  let y = q.y + 0.22 * abs(q.x) / t.tall;
  let side_ = clamp(q.x / max(fronds(t, y), 1.0), -1.0, 1.0);
  let n = 5.0 + floor(3.0 * t.face);
  let f = fract((y - 0.2) / 0.8 * n);              // each tier throws a shadow on the one below it
  let green = mix(vec3<f32>(38.0, 108.0, 66.0), vec3<f32>(88.0, 132.0, 58.0), t.face);
  let rib = 0.88 + 0.12 * cos((q.x / t.tall * 8.0 + y * 6.0) * 24.0);
  return green * light * shade * (0.75 - 0.35 * side_) * (1.25 - 0.75 * f * f) * rib * 1.7;
}

// --- spec QUALITY Q5, Q6: the light a creature gives off, added up pixel by pixel. ---
@compute @workgroup_size(256)
fn shine(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let k = gid.y * (nwg.x * 256u) + gid.x;
  if (k >= uq.cap || !alive(k)) { return; }
  if (lp.view == 2u && dot(slot_dir(k), vec3(lp.cx, lp.cy, lp.cz)) <= 0.0) { return; }
  give_light(k, 0, 1);
}
@compute @workgroup_size(256)
fn shine_shown(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let i = gid.y * (nwg.x * 256u) + gid.x;
  if (i / ROWS >= atomicLoad(&shown[3])) { return; }
  give_light(atomicLoad(&shown[4u + i / ROWS]), i32(i % ROWS), i32(ROWS));
}

// The share of the body in the picture, 0 for a speck and 1 for a solid body
// (spec QUALITY Q5): smoothstep between the same two numbers as NEAR_QUALITY
// and FULL_QUALITY in look.py. The Performance look is always the body case.
fn body_share() -> f32 {
  return select(1.0, smoothstep(9.0, 22.0, uq.sq_px), lp.quality == 1u);
}

fn give_light(k: u32, first: i32, every: i32) {
  let p = on_screen(slot_pos(k));
  let m = body_share();
  let speck = clamp(0.1 * uq.sq_px, 0.55, 1.2);   // far: a speck
  var core = speck;
  var power = 0.75;
  var reach = 2.0 * speck;
  if (m >= 1.0) {                                  // today's near path, exactly
    core = body_radius(k); power = 0.15; reach = 1.6 * core;
  } else if (m > 0.0) {                            // between: reach and power go over with m
    let body = body_radius(k);
    core = mix(speck, body, m);
    power = mix(0.75, 0.15, m);
    reach = mix(2.0 * speck, 1.6 * body, m);
  }
  let col = cls_colour(cls_of(k)) / 255.0;
  let box = pixel_box(p - reach, p + reach);
  for (var iy = box.y + first; iy <= box.w; iy = iy + every) {
    for (var ix = box.x; ix <= box.z; ix = ix + 1) {
      let q = distance(vec2<f32>(f32(ix) + 0.5, f32(iy) + 0.5), p) / reach;
      if (q >= 1.0) { continue; }
      let light = vec3<u32>(4096.0 * power * (1.0 - q * q) * (1.0 - q * q) * col);
      let at = 5u * (u32(iy) * lp.W + u32(ix));
      atomicAdd(&glow[at], light.x);
      atomicAdd(&glow[at + 1u], light.y);
      atomicAdd(&glow[at + 2u], light.z);
    }
  }
}

// --- spec QUALITY Q5, Q6: light, tubes and balls over the planet. ---
@compute @workgroup_size(256)
fn finish(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let i = gid.y * (nwg.x * 256u) + gid.x;
  if (i >= lp.W * lp.H) { return; }
  let was = image[i];
  var col = vec3<f32>(f32(was & 255u), f32((was >> 8u) & 255u), f32((was >> 16u) & 255u));
  let light = vec3<f32>(f32(atomicLoad(&glow[5u * i])), f32(atomicLoad(&glow[5u * i + 1u])), f32(atomicLoad(&glow[5u * i + 2u]))) / 4096.0;
  let m = body_share();
  let top = max(light.x, max(light.y, light.z));
  if (top > 0.0 && !(lp.view == 0u && was == 0xFF000000u)) {   // no light on the empty corners of the net
    var a = 1.0 - exp(-1.6 * top);
    if (lp.view == 2u && m < 1.0) {                // specks fade a little towards the edge of the ball, day and night alike; less as the body comes in
      let c = (vec2<f32>(uq.x0 + (f32(i % lp.W) + 0.5) * uq.sx, uq.y0 + (f32(i / lp.W) + 0.5) * uq.sy) - f32(lp.W) / 2.0) / lp.R;
      let fade = 0.45 + 0.55 * sqrt(sqrt(max(0.0, 1.0 - dot(c, c))));
      a = a * select(fade, mix(fade, 1.0, m), m > 0.0);
    }
    let strength = select(select(0.78, mix(0.78, 0.7, m), m > 0.0), 0.7, m >= 1.0);
    col = mix(col, light / top * 255.0, strength * a);
  }
  if (uq.far == 0u) {
    let key = atomicLoad(&keybuf[i]);
    var over = col;
    var has_over = false;
    if (key == 1u) {
      let q = 1.0 - f32(atomicLoad(&glow[5u * i + 3u])) / 1000.0;
      over = vec3<f32>(235.0, 235.0, 225.0) * (0.5 + 0.5 * sqrt(max(0.0, 1.0 - q * q)));
      has_over = true;
    } else if (key > 1u && glassy() > 0.0) {
      let here = vec2<f32>(f32(i % lp.W) + 0.5, f32(i / lp.W) + 0.5);
      let under = atomicLoad(&keybuf[lp.W * lp.H + i]);
      if (under > 1u) {
        let j = (under - 2u) % uq.cap;
        read_limbs(j);
        col = glass_colour(j, here, col);
      }
      let k = (key - 2u) % uq.cap;
      read_limbs(k);
      col = glass_colour(k, here, col);
    } else if (key > 1u) {
      let k = key - 2u;
      let r = body_radius(k);
      let o = (vec2<f32>(f32(i % lp.W) + 0.5, f32(i / lp.W) + 0.5) - on_screen(slot_pos(k))) / r;
      let hit = solid(way_class(k), vec2<f32>(o.x, -o.y), heading(k));
      let sun = normalize(vec3<f32>(-0.5, 0.6, 0.65));
      over = cls_colour(cls_of(k)) * (0.3 + 0.66 * max(0.0, dot(hit.xyz, sun)));
      if (r >= 4.0) {
        let gleam = max(0.0, dot(hit.xyz, normalize(sun + vec3<f32>(0.0, 0.0, 1.0))));
        over = over + vec3<f32>(120.0) * pow(gleam, 40.0) + vec3<f32>(38.0) * max(0.0, hit.w);
      }
      has_over = true;
    }
    if (has_over) {                                // a bond or a body over the light, with strength m
      col = select(mix(col, over, m), over, m >= 1.0);
    }
    let who = atomicLoad(&glow[5u * i + 4u]);
    if (who > 0u && !(lp.view == 0u && was == 0xFF000000u)) {
      let t = tree(who & 0x7FFFFu);
      let here = vec2<f32>(f32(i % lp.W) + 0.5, f32(i / lp.W) + 0.5);
      // See-through where it would hide a creature or a bond, only as far as that is
      // visible: 0.92 while it is still a speck, 0.18 once the body is fully there.
      let hides = select(0.92, select(mix(0.92, 0.18, m), 0.18, m >= 1.0), key > 0u);
      if (tree_part(t, tree_at(t, here)) > 0u || fruit_at(t, here)) {
        col = mix(col, tree_colour(t, here) * uq.dim, hides * min(1.0, 2.0 * uq.forest));
      } else {
        col = mix(col, crown_colour(t, here) * uq.dim, hides * min(1.0, 2.0 * uq.forest) * crown_shows());
      }
    }
  }
  image[i] = pack_rgb(col);
}

// --- spec LOOK L7: one filled disc per creature, higher slot wins. ----------
@compute @workgroup_size(256)
fn discs(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let fine = lp.quality == 1u;
  let slices = select(1u, 4u, fine);               // Quality: four invocations share the rows of one body (look.py starts as many)
  let i = gid.y * (nwg.x * 256u) + gid.x;
  let k = i / slices;
  if (k >= uq.cap || !alive(k)) { return; }
  if (lp.view == 2u && dot(slot_dir(k), vec3(lp.cx, lp.cy, lp.cz)) <= 0.0) { return; }
  let p = on_screen(slot_pos(k));
  let r = select(radius_of(k), body_radius(k), fine);
  let shape = way_class(k);
  var dir = vec2<f32>(0.0, 1.0);
  if (fine) { dir = heading(k); }
  let box = pixel_box(p - r, p + r);
  if (box.x > box.z) { return; }
  for (var iy = box.y + i32(i % slices); iy <= box.w; iy = iy + i32(slices)) {
    for (var ix = box.x; ix <= box.z; ix = ix + 1) {
      let at = vec2<f32>(f32(ix) + 0.5, f32(iy) + 0.5);
      if (distance(at, p) <= r && (!fine || solid(shape, vec2<f32>(at.x - p.x, p.y - at.y) / r, dir).w >= 0.0)) {
        atomicMax(&keybuf[u32(iy) * lp.W + u32(ix)], 2u + k);
      }
    }
  }
}

// --- spec LOOK L8, L7: turn each pixel's key into a colour. -----------------
@compute @workgroup_size(256)
fn resolve(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let i = gid.y * (nwg.x * 256u) + gid.x;
  if (i >= lp.W * lp.H) { return; }
  let key = atomicLoad(&keybuf[i]);
  if (key == 0u) { return; }
  if (key == 1u) {
    image[i] = 235u | (235u << 8u) | (225u << 16u) | (255u << 24u);
    return;
  }
  let k = key - 2u;
  let r = radius_of(k);
  let d = distance(vec2<f32>(f32(i % lp.W) + 0.5, f32(i / lp.W) + 0.5), on_screen(slot_pos(k)));
  var col = cls_colour(cls_of(k));
  if (r >= 4.0 && d > r - 1.0) { col = col * 0.6; }   // darker rim from radius 4 on
  image[i] = pack_rgb(col);
}
