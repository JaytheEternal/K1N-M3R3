// cloud_look.wgsl -- clouds in the picture (spec CLOUDS D): the last layer, over ground, trees and creatures. Runs only when a world
// has clouds and they are shown. The pattern is the sim's own (clouds.words: 24 waves), worked out for every pixel instead of every square.

const PI = 3.141592653589793;

struct LP {                                        // the same as in look.wgsl
  view: u32, N: u32, px: u32, W: u32, H: u32, gx: u32, quality: u32, pad1: u32,
  cx: f32, cy: f32, cz: f32, R: f32, rx: f32, ry: f32, rz: f32, pad2: f32,
  ux: f32, uy: f32, uz: f32, pad3: f32
};
struct Uq {                                        // the first ten words of the one in look.wgsl
  x0: f32, y0: f32, sx: f32, sy: f32, sq_px: f32,
  sunx: f32, suny: f32, sunz: f32, dim: f32, forest: f32
};
struct Sky {
  w: array<vec4<f32>, 24>,                         // turns per globe radius, start in turns
  full: f32, opacity: f32, c: f32, s: f32          // the wave sum where shade is full; how strongly clouds are drawn; how far the sky has turned
};

@group(0) @binding(0) var<uniform> lp: LP;
@group(0) @binding(1) var<uniform> uq: Uq;
@group(0) @binding(2) var<storage, read> frames: array<f32>;
@group(0) @binding(3) var<uniform> sky: Sky;
@group(0) @binding(4) var<storage, read_write> image: array<u32>;

fn frame_row(f: u32, k: u32) -> vec3<f32> {
  let o = 9u * f + 3u * k;
  return vec3<f32>(frames[o], frames[o + 1u], frames[o + 2u]);
}

fn hash3(p: vec3<i32>) -> f32 {
  var h = bitcast<u32>(p.x) * 0x8da6b343u ^ bitcast<u32>(p.y) * 0xd8163841u ^ bitcast<u32>(p.z) * 0xcb1ab31fu;
  h = (h ^ (h >> 13u)) * 0x5bd1e995u;
  return f32((h ^ (h >> 15u)) & 0xFFFFu) / 65535.0;
}

fn noise(p: vec3<f32>) -> f32 {
  let i = vec3<i32>(floor(p));
  let g = fract(p);
  let t = g * g * (3.0 - 2.0 * g);
  let a = mix(mix(hash3(i), hash3(i + vec3<i32>(1, 0, 0)), t.x), mix(hash3(i + vec3<i32>(0, 1, 0)), hash3(i + vec3<i32>(1, 1, 0)), t.x), t.y);
  let b = mix(mix(hash3(i + vec3<i32>(0, 0, 1)), hash3(i + vec3<i32>(1, 0, 1)), t.x),
              mix(hash3(i + vec3<i32>(0, 1, 1)), hash3(i + vec3<i32>(1, 1, 1)), t.x), t.y);
  return mix(a, b, t.z);
}

// Where on the globe a pixel looks: xyz = direction, w = how squarely (1 = the middle of the ball); w < 0 = no ground here. As pixels() in look.wgsl.
fn looks_at(X: u32, Y: u32) -> vec4<f32> {
  let fx = uq.x0 + (f32(X) + 0.5) * uq.sx;
  let fy = uq.y0 + (f32(Y) + 0.5) * uq.sy;
  let none = vec4<f32>(0.0, 0.0, 0.0, -1.0);
  if (lp.view == 0u) {
    if (fx < 0.0 || fy < 0.0) { return none; }       // left of or above the net
    let np = lp.N * lp.px;
    let col = u32(floor(fx)) / np;
    let row = u32(floor(fy)) / np;
    var face = 9u;
    if (row == 1u && col < 4u) { face = (col + 3u) % 4u; }
    else if (col == 1u && row == 0u) { face = 4u; }
    else if (col == 1u && row == 2u) { face = 5u; }
    if (face == 9u) { return none; }
    let a1 = ((fx - f32(col * np)) / f32(np) - 0.5) * PI / 2.0;
    let a2 = (0.5 - (fy - f32(row * np)) / f32(np)) * PI / 2.0;
    return vec4<f32>(normalize(frame_row(face, 0u) + tan(a1) * frame_row(face, 1u) + tan(a2) * frame_row(face, 2u)), 1.0);
  }
  if (lp.view == 1u) {
    let lon = -PI + fx * 2.0 * PI / f32(lp.W);
    let lat = PI / 2.0 - fy * PI / f32(lp.H);
    return vec4<f32>(cos(lat) * cos(lon), cos(lat) * sin(lon), sin(lat), 1.0);
  }
  let D = f32(3u * lp.N * lp.px);
  let a = (fx - D / 2.0) / lp.R;
  let b = (D / 2.0 - fy) / lp.R;
  if (a * a + b * b > 1.0) { return none; }
  let z = sqrt(1.0 - a * a - b * b);
  return vec4<f32>(a * vec3<f32>(lp.rx, lp.ry, lp.rz) + b * vec3<f32>(lp.ux, lp.uy, lp.uz) + z * vec3<f32>(lp.cx, lp.cy, lp.cz), z);
}

@compute @workgroup_size(256)
fn clouds(@builtin(global_invocation_id) gid: vec3<u32>, @builtin(num_workgroups) nwg: vec3<u32>) {
  let i = gid.y * (nwg.x * 256u) + gid.x;
  if (i >= lp.W * lp.H) { return; }
  let at = looks_at(i % lp.W, i / lp.W);
  if (at.w < 0.0) { return; }
  let d = at.xyz;
  var total = 0.0;
  for (var k = 0u; k < 24u; k = k + 1u) {
    total = total + sin(2.0 * PI * fract(dot(d, sky.w[k].xyz) + sky.w[k].w));
  }
  let raw = clamp(total / sky.full, 0.0, 1.0);
  if (raw <= 0.0) { return; }
  // puffs travel with the sky; they move the edge of a cloud, not its middle
  let q = vec3<f32>(sky.c * d.x + sky.s * d.y, sky.c * d.y - sky.s * d.x, d.z);
  let puff = noise(q * 17.0) * 0.6 + noise(q * 41.0) * 0.4;
  let x = clamp(raw + (puff - 0.5) * 1.6 * raw * (1.0 - raw), 0.0, 1.0);
  let thick = x * x * (3.0 - 2.0 * x);                                   // the sim's own soft edge
  let up = dot(d, vec3<f32>(uq.sunx, uq.suny, uq.sunz));
  let day = smoothstep(-0.12, 0.3, up);
  var white = mix(vec3<f32>(52.0, 60.0, 82.0), vec3<f32>(236.0, 240.0, 246.0) * (0.86 + 0.14 * puff), day);
  if (lp.view == 2u) { white = white * (0.55 + 0.45 * sqrt(at.w)); }
  let much = thick * sky.opacity * mix(0.95, 0.5, smoothstep(10.0, 40.0, uq.sq_px));     // close up creatures come first
  let was = image[i];
  let below = vec3<f32>(f32(was & 255u), f32((was >> 8u) & 255u), f32((was >> 16u) & 255u));
  let c = vec3<u32>(clamp(mix(below, white * uq.dim, much), vec3<f32>(0.0), vec3<f32>(255.0)) + 0.5);
  image[i] = c.x | (c.y << 8u) | (c.z << 16u) | (255u << 24u);
}
