// paint_globe.wgsl -- per-square background colours (spec v0.3B, job P1).
// Matches globe_colors.square_rgb; percentiles (lo/hi per channel) are
// supplied by painter.py on the CPU; this entry point does the stretches.

struct P {
  S: u32, F: u32, gx: u32, pad0: u32,
  sx: f32, sy: f32, sz: f32, dim: f32,
  lo_food: f32, hi_food: f32, lo_det: f32, hi_det: f32,
  lo_chem: f32, hi_chem: f32, pad1: f32, pad2: f32
};

struct Q {
  view: u32, N: u32, px: u32, W: u32, H: u32, gx: u32, pad0: u32, pad1: u32,
  cx: f32, cy: f32, cz: f32, R: f32, rx: f32, ry: f32, rz: f32, pad2: f32,
  ux: f32, uy: f32, uz: f32, pad3: f32
};

@group(0) @binding(0) var<uniform> pr: P;
@group(0) @binding(1) var<storage, read> field: array<u32>;
@group(0) @binding(2) var<storage, read> nq: array<i32>;
@group(0) @binding(3) var<storage, read> aq: array<u32>;
@group(0) @binding(4) var<storage, read_write> colour: array<u32>;
@group(0) @binding(5) var<uniform> q: Q;
@group(0) @binding(6) var<storage, read_write> image: array<u32>;
@group(0) @binding(7) var<storage, read> frames: array<f32>;

// --- P3: creature dots -----------------------------------------------------
// 8  parts (row r of slot k at r*cap + k), 9  stats [mx,my,elo,ehi,LUT(1024)],
// 10 xyl (3 floats per slot), 11 dots params.
struct Dq { cap: u32, F: u32, mode: u32, gxd: u32 };

@group(0) @binding(8) var<storage, read> parts: array<u32>;
@group(0) @binding(9) var<storage, read> stats: array<f32>;
@group(0) @binding(10) var<storage, read_write> xyl: array<f32>;
@group(0) @binding(11) var<uniform> dq: Dq;

fn stretch(x: f32, lo: f32, hi: f32) -> f32 {
  if (hi <= lo) { return 0.0; }
  return clamp((x - lo) / (hi - lo), 0.0, 1.0);
}

@compute @workgroup_size(256)
fn square_colour(@builtin(global_invocation_id) gid: vec3<u32>) {
  let s = gid.y * (pr.gx * 256u) + gid.x;
  if (s >= pr.S) { return; }

  // sun dot with the square normal (normal is nq * 32768 as int32)
  let n0 = f32(nq[3u * s]) / 32768.0;
  let n1 = f32(nq[3u * s + 1u]) / 32768.0;
  let n2 = f32(nq[3u * s + 2u]) / 32768.0;
  let t = clamp(n0 * pr.sx + n1 * pr.sy + n2 * pr.sz, 0.0, 1.0);

  var r = 12.0 + 40.0 * t;
  var g = 16.0 + 40.0 * t;
  var b = 40.0 + 28.0 * t;

  let a = f32(aq[s]);
  if a > 0.0 {
    let food = stretch(f32(field[s]) / a, pr.lo_food, pr.hi_food);
    r += food * 0.0;   g += food * 190.0;   b += food * 40.0;
    let det = stretch(f32(field[pr.S + s]) / a, pr.lo_det, pr.hi_det);
    r += det * 170.0;  g += det * 90.0;   b += det * 20.0;
    if (pr.F > 2u) {
      var chem = 0.0;
      for (var c = 2u; c < pr.F; c = c + 1u) { chem += f32(field[c * pr.S + s]); }
      let ch = stretch(chem / a, pr.lo_chem, pr.hi_chem);
      r += ch * 20.0;  g += ch * 40.0;   b += ch * 190.0;
    }
  }

  // clip to 0..255, floor (astype uint8), then scale by dim and floor again
  r = floor(clamp(r, 0.0, 255.0));
  g = floor(clamp(g, 0.0, 255.0));
  b = floor(clamp(b, 0.0, 255.0));
  r = floor(r * pr.dim);
  g = floor(g * pr.dim);
  b = floor(b * pr.dim);

  colour[s] = u32(r) | (u32(g) << 8u) | (u32(b) << 16u) | (255u << 24u);
}

// --- P2: per-pixel ground picture (no creatures) -----------------------------

const PI = 3.141592653589793;

// gg.FRAMES as float32, 54 values: frame f, row k, xyz at f*9 + k*3
fn frame_row(f: u32, k: u32) -> vec3<f32> {
  let o = f * 9u + k * 3u;
  return vec3(frames[o], frames[o + 1u], frames[o + 2u]);
}

// dir -> square: face with the largest dot(d, frame row 0), first wins ties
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
  let Nf = f32(q.N);
  let ui = u32(clamp(floor((alpha + PI / 4.0) / (PI / 2.0) * Nf), 0.0, Nf - 1.0));
  let vi = u32(clamp(floor((beta + PI / 4.0) / (PI / 2.0) * Nf), 0.0, Nf - 1.0));
  return face * q.N * q.N + ui * q.N + vi;
}

@compute @workgroup_size(256)
fn paint_pixels(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.y * (q.gx * 256u) + gid.x;
  if (i >= q.W * q.H) { return; }
  let X = i % q.W;
  let Y = i / q.W;
  let BLACK = 0xFF000000u;

  if (q.view == 0u) {
    // net: W = 4*N*px, H = 3*N*px
    let np = q.N * q.px;
    let col = X / np;
    let row = Y / np;
    var face = 0u;
    var ok = false;
    if (col == 0u && row == 1u) { face = 3u; ok = true; }
    else if (col == 1u && row == 1u) { face = 0u; ok = true; }
    else if (col == 2u && row == 1u) { face = 1u; ok = true; }
    else if (col == 3u && row == 1u) { face = 2u; ok = true; }
    else if (col == 1u && row == 0u) { face = 4u; ok = true; }
    else if (col == 1u && row == 2u) { face = 5u; ok = true; }
    if (!ok) { image[i] = BLACK; return; }
    let ui = (X % np) / q.px;
    let vi = q.N - 1u - (Y % np) / q.px;
    image[i] = colour[face * q.N * q.N + ui * q.N + vi];
    return;
  }

  var d = vec3<f32>(0.0);
  if (q.view == 1u) {
    // map: W = 4*N*px, H = 2*N*px
    let lon = -PI + (f32(X) + 0.5) * 2.0 * PI / f32(q.W);
    let lat = PI / 2.0 - (f32(Y) + 0.5) * PI / f32(q.H);
    d = vec3(cos(lat) * cos(lon), cos(lat) * sin(lon), sin(lat));
  } else {
    // sphere: W = H = D = 3*N*px
    let D = f32(3u * q.N * q.px);
    let a = (f32(X) + 0.5 - D / 2.0) / q.R;
    let b = (D / 2.0 - (f32(Y) + 0.5)) / q.R;
    if (a * a + b * b > 1.0) { image[i] = BLACK; return; }
    let z = sqrt(1.0 - a * a - b * b);
    d = a * vec3(q.rx, q.ry, q.rz) + b * vec3(q.ux, q.uy, q.uz) + z * vec3(q.cx, q.cy, q.cz);
  }
  image[i] = colour[dir_to_square(d)];
}

// --- P3: diet statistics and creature dots ---------------------------------

// one thread per slot: (xx, yy) of the diet vector, and log(1+E); dead slots
// get log-energy -1.0 so the CPU can tell them apart.
@compute @workgroup_size(256)
fn diet_stats(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.y * (dq.gxd * 256u) + gid.x;
  if (i >= dq.cap) { return; }
  let o = i * 3u;

  if (parts[5u * dq.cap + i] == 0u) {        // row 5 = ALIVE
    xyl[o + 2u] = -1.0;
    return;
  }

  var xx = 0.0;
  var yy = 0.0;
  for (var c = 0u; c < dq.F; c = c + 1u) {
    let a = f32(bitcast<i32>(parts[(7u + c) * dq.cap + i]));
    let ang = f32(c) * 2.0 * PI / f32(dq.F);
    xx += cos(ang) * a;
    yy += sin(ang) * a;
  }
  xyl[o] = xx;
  xyl[o + 1u] = yy;
  xyl[o + 2u] = log(1.0 + f32(parts[4u * dq.cap + i]));   // row 4 = E
}

// HSV -> RGB (6 sectors), matching globe_colors._hsv_to_rgb.
fn hsv_rgb(h: f32, s: f32, v: f32) -> vec3<f32> {
  let hh = h - floor(h);
  let fi = floor(hh * 6.0);
  let i = min(u32(fi), 5u) % 6u;
  let f = hh * 6.0 - fi;
  let p = v * (1.0 - s);
  let q = v * (1.0 - s * f);
  let t = v * (1.0 - s * (1.0 - f));
  var r = v; var g = t; var b = p;
  if (i == 1u) { r = q; g = v; b = p; }
  else if (i == 2u) { r = p; g = v; b = t; }
  else if (i == 3u) { r = p; g = q; b = v; }
  else if (i == 4u) { r = t; g = p; b = v; }
  else if (i == 5u) { r = v; g = p; b = q; }
  return vec3(r, g, b);
}

// One 1x1 px dot per ALIVE slot, drawn after the ground (never dimmed).
@compute @workgroup_size(256)
fn paint_dots(@builtin(global_invocation_id) gid: vec3<u32>) {
  let k = gid.y * (dq.gxd * 256u) + gid.x;
  if (k >= dq.cap) { return; }
  if (parts[5u * dq.cap + k] == 0u) { return; }

  let o = k * 3u;
  let xx = xyl[o];
  let yy = xyl[o + 1u];
  let le = xyl[o + 2u];

  let N = q.N;
  let face = min(parts[6u * dq.cap + k], 5u);      // row 6 = FACE
  let pu = parts[k];                              // row 0 = PU
  let pv = parts[dq.cap + k];                     // row 1 = PV

  var fx = -1;
  var fy = -1;

  if (q.view == 0u) {
    // net: fixed 4x3 layout of the faces
    var ccol = 1u; var crow = 1u;
    if (face == 1u) { ccol = 2u; crow = 1u; }
    else if (face == 2u) { ccol = 3u; crow = 1u; }
    else if (face == 3u) { ccol = 0u; crow = 1u; }
    else if (face == 4u) { ccol = 1u; crow = 0u; }
    else if (face == 5u) { ccol = 1u; crow = 2u; }
    let cu = (pu >> 16u) % N;
    let cv = (pv >> 16u) % N;
    fx = i32((ccol * N + cu) * q.px) + i32(((pu & 65535u) * q.px) >> 16u);
    fy = i32((crow * N + (N - 1u - cv)) * q.px)
       + i32(((65535u - (pv & 65535u)) * q.px) >> 16u);
  } else {
    let e1 = frame_row(face, 0u);
    let e2 = frame_row(face, 1u);
    let e3 = frame_row(face, 2u);
    let Lr = f32(N) * 65536.0;
    let a1 = (f32(pu) + 0.5) * (PI / 2.0) / Lr - PI / 4.0;
    let a2 = (f32(pv) + 0.5) * (PI / 2.0) / Lr - PI / 4.0;
    var dir = e1 + tan(a1) * e2 + tan(a2) * e3;
    dir = dir / length(dir);

    if (q.view == 1u) {
      // map: equirectangular lon / lat
      let lon = atan2(dir.y, dir.x);
      let lat = asin(clamp(dir.z, -1.0, 1.0));
      fx = i32(floor((lon + PI) / (2.0 * PI) * f32(q.W)));
      fy = i32(floor((PI / 2.0 - lat) / PI * f32(q.H)));
    } else {
      // sphere: only the near side
      let c = vec3(q.cx, q.cy, q.cz);
      if (dot(dir, c) <= 0.0) { return; }
      let D = f32(q.W);
      fx = i32(floor(D / 2.0 + dot(dir, vec3(q.rx, q.ry, q.rz)) * q.R));
      fy = i32(floor(D / 2.0 - dot(dir, vec3(q.ux, q.uy, q.uz)) * q.R));
    }
  }

  fx = clamp(fx, 0, i32(q.W) - 1);
  fy = clamp(fy, 0, i32(q.H) - 1);

  // hue: absolute angle, or rank among the alive (relative to the mean diet)
  var h = 0.0;
  if (dq.mode == 0u) {
    h = atan2(yy, xx) / (2.0 * PI);
    h = h - floor(h);
  } else {
    let mx = stats[0];
    let my = stats[1];
    let d = atan2(xx * my - yy * mx, xx * mx + yy * my);
    var lo = 0u;
    var hi = 1024u;
    while (lo < hi) {
      let mid = (lo + hi) / 2u;
      if (stats[4u + mid] < d) { lo = mid + 1u; } else { hi = mid; }
    }
    h = 0.85 * f32(min(lo, 1023u)) / 1023.0;
  }

  let sat = 0.85;
  let elo = stats[2];
  let ehi = stats[3];
  var val = 0.75;
  if (ehi > elo) {
    val = 0.45 + 0.55 * clamp((le - elo) / (ehi - elo), 0.0, 1.0);
  }

  let rgb = hsv_rgb(h, sat, val);
  let r8 = u32(floor(clamp(rgb.x * 255.0, 0.0, 255.0)));
  let g8 = u32(floor(clamp(rgb.y * 255.0, 0.0, 255.0)));
  let b8 = u32(floor(clamp(rgb.z * 255.0, 0.0, 255.0)));
  image[u32(fy) * q.W + u32(fx)] = r8 | (g8 << 8u) | (b8 << 16u) | (255u << 24u);
}
