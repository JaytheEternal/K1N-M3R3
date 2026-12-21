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

// P5a: window crop box in full-frame pixels (x0, y0, sx, sy scale).
// P5b: sq_px = screen px per ground square, shapes = symbol flag,
// vmax16 = the world's top speed (16.16), used for the tick length.
struct Wq { x0: f32, y0: f32, sx: f32, sy: f32, sq_px: f32, shapes: u32, vmax16: u32, pad1: u32 };

@group(0) @binding(12) var<uniform> wq: Wq;

// Spec CF1 C3: family id per slot (GpuGlobe.fam_buf); hue mode 2 colours each family with one stable hue.
@group(0) @binding(13) var<storage, read> fam: array<u32>;

// Same PCG as field.wgsl pcg() and field_cpu.pcg (bit for bit).
fn pcg_cf1(v: u32) -> u32 {
  let s = v * 747796405u + 2891336453u;
  let w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
  return (w >> 22u) ^ w;
}

// globe_colors.family_hue: (pcg(f ^ 0x9E3779B9) >> 8) / 2^24, exact in f32.
fn fam_hue(f: u32) -> f32 {
  return f32(pcg_cf1(f ^ 0x9E3779B9u) >> 8u) / 16777216.0;
}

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
  let fxw = wq.x0 + (f32(X) + 0.5) * wq.sx;
  let fyw = wq.y0 + (f32(Y) + 0.5) * wq.sy;
  let BLACK = 0xFF000000u;

  if (q.view == 0u) {
    // net: W = 4*N*px, H = 3*N*px
    let np = q.N * q.px;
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
    if (!ok) { image[i] = BLACK; return; }
    let ui = (Xn % np) / q.px;
    let vi = q.N - 1u - (Yn % np) / q.px;
    image[i] = colour[face * q.N * q.N + ui * q.N + vi];
    return;
  }

  var d = vec3<f32>(0.0);
  if (q.view == 1u) {
    // map: W = 4*N*px, H = 2*N*px
    let lon = -PI + fxw * 2.0 * PI / f32(q.W);
    let lat = PI / 2.0 - fyw * PI / f32(q.H);
    d = vec3(cos(lat) * cos(lon), cos(lat) * sin(lon), sin(lat));
  } else {
    // sphere: W = H = D = 3*N*px
    let D = f32(3u * q.N * q.px);
    let a = (fxw - D / 2.0) / q.R;
    let b = (D / 2.0 - fyw) / q.R;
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

// --- P5b: creature symbols --------------------------------------------------
// in_shape: is (dx, dy) inside the diet group's shape, centred at the origin
// with y pointing up (up = -dy)? 0 circle, 1 triangle, 2 diamond, 3 square.
fn in_shape(shape: u32, dx: f32, dy: f32, r: f32) -> bool {
  let up = -dy;
  if (shape == 0u) { return dx * dx + dy * dy <= r * r; }
  if (shape == 1u) { return (-0.5 * r <= up) && (up <= r) && (abs(dx) <= (r - up) / sqrt(3.0)); }
  if (shape == 2u) { return abs(dx) + abs(dy) <= r; }
  return max(abs(dx), abs(dy)) <= 0.8 * r;
}

// gene_group: which of the three groups dominates the F genes starting at row0
// -- 0 (gene 0), 1 (gene 1), 2 (genes 2..), or 3 (mixed) if no group holds
// more than half. Ties go to the lower group, like the CPU reference.
fn gene_group(row0: u32, k: u32) -> u32 {
  let g0 = parts[row0 * dq.cap + k];
  let g1 = parts[(row0 + 1u) * dq.cap + k];
  var g2 = 0u;
  for (var c = 2u; c < dq.F; c = c + 1u) { g2 = g2 + parts[(row0 + c) * dq.cap + k]; }
  var best = g0; var m = 0u;
  if (g1 > best) { best = g1; m = 1u; }
  if (g2 > best) { best = g2; m = 2u; }
  if (best > 32768u) { return m; }
  return 3u;
}

// seg_dist: distance from p to the segment a-b.
fn seg_dist(p: vec2<f32>, a: vec2<f32>, b: vec2<f32>) -> f32 {
  let v = b - a;
  let ll = dot(v, v);
  var tt = 0.0;
  if (ll > 0.0) { tt = clamp(dot(p - a, v) / ll, 0.0, 1.0); }
  return length(p - (a + tt * v));
}

// frame_pos: full-frame float position of a (possibly fractional) 16.16
// (pu, pv) -- the same maths paint_dots uses for fxf/fyf, so a small
// displacement lands in the right screen direction.
fn frame_pos(view: u32, face: u32, puf: f32, pvf: f32) -> vec2<f32> {
  var pos = vec2<f32>(0.0);
  if (view == 0u) {
    // net: fixed 4x3 layout of the faces
    var ccol = 1u; var crow = 1u;
    if (face == 1u) { ccol = 2u; crow = 1u; }
    else if (face == 2u) { ccol = 3u; crow = 1u; }
    else if (face == 3u) { ccol = 0u; crow = 1u; }
    else if (face == 4u) { ccol = 1u; crow = 0u; }
    else if (face == 5u) { ccol = 1u; crow = 2u; }
    pos.x = f32(ccol * q.N * q.px) + puf * f32(q.px) / 65536.0;
    pos.y = f32(crow * q.N * q.px) + (f32(q.N) * 65536.0 - 1.0 - pvf) * f32(q.px) / 65536.0;
  } else {
    let e1 = frame_row(face, 0u);
    let e2 = frame_row(face, 1u);
    let e3 = frame_row(face, 2u);
    let Lr = f32(q.N) * 65536.0;
    let a1 = (puf + 0.5) * (PI / 2.0) / Lr - PI / 4.0;
    let a2 = (pvf + 0.5) * (PI / 2.0) / Lr - PI / 4.0;
    var dir = e1 + tan(a1) * e2 + tan(a2) * e3;
    dir = dir / length(dir);
    if (view == 1u) {
      // map: equirectangular lon / lat
      let lon = atan2(dir.y, dir.x);
      let lat = asin(clamp(dir.z, -1.0, 1.0));
      pos.x = (lon + PI) / (2.0 * PI) * f32(q.W);
      pos.y = (PI / 2.0 - lat) / PI * f32(q.H);
    } else {
      // sphere: near-side projection
      pos.x = f32(q.W) / 2.0 + dot(dir, vec3(q.rx, q.ry, q.rz)) * q.R;
      pos.y = f32(q.W) / 2.0 - dot(dir, vec3(q.ux, q.uy, q.uz)) * q.R;
    }
  }
  return pos;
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

  var fxf = 0.0;
  var fyf = 0.0;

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
    fxf = f32((ccol * N + cu) * q.px) + f32(pu & 65535u) * f32(q.px) / 65536.0;
    fyf = f32((crow * N + (N - 1u - cv)) * q.px)
        + f32(65535u - (pv & 65535u)) * f32(q.px) / 65536.0;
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
      fxf = (lon + PI) / (2.0 * PI) * f32(q.W);
      fyf = (PI / 2.0 - lat) / PI * f32(q.H);
    } else {
      // sphere: only the near side
      let c = vec3(q.cx, q.cy, q.cz);
      if (dot(dir, c) <= 0.0) { return; }
      let D = f32(q.W);
      fxf = D / 2.0 + dot(dir, vec3(q.rx, q.ry, q.rz)) * q.R;
      fyf = D / 2.0 - dot(dir, vec3(q.ux, q.uy, q.uz)) * q.R;
    }
  }

  let cxf = clamp(fxf, 0.0, f32(q.W) - 0.001);
  let cyf = clamp(fyf, 0.0, f32(q.H) - 0.001);
  let scx = floor((cxf - wq.x0) / wq.sx);
  let scy = floor((cyf - wq.y0) / wq.sy);

  // hue: absolute angle, or rank among the alive (relative to the mean diet)
  var h = 0.0;
  if (dq.mode == 2u) {
    h = fam_hue(fam[k]);
  } else if (dq.mode == 0u) {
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

  // P5b: with shapes on and big enough squares, draw a symbol instead of a dot.
  let s = wq.sq_px;
  if (wq.shapes == 1u && s >= 12.0) {
    let cxs = (cxf - wq.x0) / wq.sx;
    let cys = (cyf - wq.y0) / wq.sy;
    var t = 0.5;
    if (ehi > elo) { t = clamp((le - elo) / (ehi - elo), 0.0, 1.0); }
    let r = min(24.0, s * 0.20 * (0.5 + 0.5 * t));
    let shape = gene_group(7u, k);              // diet genes -> shape
    let outg = gene_group(7u + dq.F, k);        // output genes -> centre dot
    var cr = 128u; var cg = 128u; var cb = 128u;
    if (outg == 0u) { cr = 0u; cg = 190u; cb = 40u; }        // food
    else if (outg == 1u) { cr = 170u; cg = 90u; cb = 20u; } // detritus
    else if (outg == 2u) { cr = 20u; cg = 40u; cb = 190u; } // chemicals
    let fill = r8 | (g8 << 8u) | (b8 << 16u) | (255u << 24u);

    // heading tick: a short white line from the rim, along the velocity
    let vu = f32(bitcast<i32>(parts[2u * dq.cap + k]));
    let vv = f32(bitcast<i32>(parts[3u * dq.cap + k]));
    let sp = sqrt(vu * vu + vv * vv);
    var has_tick = false;
    var L = 0.0;
    var A = vec2<f32>(0.0);
    var B = vec2<f32>(0.0);
    if (sp > 0.0) {
      let ahead = frame_pos(q.view, face, f32(pu) + 0.25 * 65536.0 * vu / sp,
                            f32(pv) + 0.25 * 65536.0 * vv / sp);
      let here = frame_pos(q.view, face, f32(pu), f32(pv));
      let d = (ahead - here) / vec2(wq.sx, wq.sy);
      if (length(d) > 0.0 && abs(d.x) < f32(q.W) / 2.0) {
        let hdir = d / length(d);
        has_tick = true;
        L = max(2.0, r * 0.8 * sp / f32(wq.vmax16));
        A = vec2(cxs, cys) + hdir * (r + 1.0);
        B = vec2(cxs, cys) + hdir * (r + 1.0 + L);
      }
    }

    let ext = i32(ceil(r + L + 3.0));
    if (cxs < -f32(ext) || cys < -f32(ext)
        || cxs > f32(q.W) + f32(ext) || cys > f32(q.H) + f32(ext)) { return; }
    let ix0 = i32(cxs) - ext;
    let ix1 = i32(cxs) + ext;
    let iy0 = i32(cys) - ext;
    let iy1 = i32(cys) + ext;
    for (var iy = iy0; iy <= iy1; iy = iy + 1) {
      for (var ix = ix0; ix <= ix1; ix = ix + 1) {
        if (u32(ix) >= q.W || u32(iy) >= q.H) { continue; }
        let pc = vec2<f32>(f32(ix) + 0.5, f32(iy) + 0.5);
        let dx = pc.x - cxs;
        let dy = pc.y - cys;
        var out8 = 0u;                        // 0 = leave the ground pixel alone
        if (has_tick && seg_dist(pc, A, B) <= 0.75) {
          out8 = 255u | (255u << 8u) | (255u << 16u) | (255u << 24u);   // white tick
        } else if (r >= 5.0 && dx * dx + dy * dy <= (0.3 * r) * (0.3 * r)) {
          out8 = cr | (cg << 8u) | (cb << 16u) | (255u << 24u);         // centre dot
        } else if (in_shape(shape, dx, dy, r)) {
          out8 = fill;                                                  // body
        } else if (r >= 3.0 && in_shape(shape, dx, dy, r + 1.0)) {
          out8 = 255u << 24u;                                           // black outline
        }
        if (out8 != 0u) { image[u32(iy) * q.W + u32(ix)] = out8; }
      }
    }
    return;
  }

  // 1x1 px dot (P5a), unchanged -- only the on-screen case writes.
  if (scx < 0.0 || scy < 0.0 || scx >= f32(q.W) || scy >= f32(q.H)) { return; }
  image[u32(scy) * q.W + u32(scx)] = r8 | (g8 << 8u) | (b8 << 16u) | (255u << 24u);
}
