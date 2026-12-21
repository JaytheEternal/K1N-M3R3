# SPEC G1: THE GLOBE (cube-sphere world) + PLANET SUN, in whole numbers (Kinmere v0.2, part 3)
Written by Claude 2026-12-08 ~11:1x PM EST while the Owner is AFK. Status: v0.2 APPROVED by the Owner 2026-12-09 12:3x AM EST (section 0 A-J as written;
brain format = i8 whole numbers). Python AND .wgsl = local agents (Owner 12/9 4:01 AM; Claude specs + reviews).
v0.2.2 (12/9 4:3x AM): T8 brightest check is per area (light/aq); found by the G2 coder.
v0.2.3 (12/9 4:4x AM): section 8d = field-only GPU harness that judges J1 (field_globe.wgsl) alone.
v0.2.4 (12/9 5:33 AM): section 8e = cross_check entry point + crossing harness that judges J2's cross() alone.
The flat world (M3/M4 files) is NOT changed: it stays as the proven reference. The globe gets its own files.
Same three promises as M3/M4: 1. energy conserved EXACTLY (ledger error 0); 2. same start = bit-identical run;
3. GPU == CPU answer key EXACTLY (np.array_equal on field AND creatures) after every step.

## 0. Design choices (plain English; the Owner decides)
Already decided by the Owner: a TRUE GLOBE (12/8 8:48 PM), size 6 faces x 320 x 320 = 614,400 squares (9:16 PM),
sizes stay SETTINGS so a bigger GPU can turn them up. Proposals below wait for the Owner's OK:
 A. SHAPE = "cube-sphere": a cube blown up into a ball, each of its 6 faces a 320 x 320 grid. The NORTH and SOUTH
    POLES sit in the MIDDLE of the top and bottom faces (not on a seam), the equator runs around the 4 side faces.
    At Earth's size one square is ~830 km^2 (~29 km across).
 B. CORRECTION OF MY EARLIER NUMBER: squares are NOT all the same size. The biggest (face centres) are about 1.4x
    the smallest (middle of each cube edge), not "within ~30%" as I said on 12/8. Near the middle of a cube edge a
    square is squeezed to ~71% width in one direction. The maths below corrects FOOD (light and spreading use each
    square's true area), so no region is secretly richer or poorer.
 C. MOVEMENT is counted in squares (speed limit = 1 square per step everywhere). So in the squeezed squares a
    creature covers up to ~30% less ground per step. Proposal: accept this for v1 (simple, exact); a true-distance
    correction can come later if it matters.
 D. PLANET SUN: light on each square = sun strength x cos(sun height) x square area, so the equator gets the most
    and the poles the least, exactly like Earth (the night half gets none). Computed fresh each step on the GPU in
    whole numbers from small tables: no stamps, any rotation/tilt allowed.
 E. SUN "BEAM" SETTING (the old "spot sun" as a toggle): light = cos^k. k = 1 is Earth-like (default). A big k
    (e.g. 64) squeezes the light into a spot ~7 degrees wide, like today's flat-world sun.
 F. DAY LENGTH (rotation) SETTING, with the Owner's two paces as presets:
    "follow" = day_steps 4300: the sunlit side moves ~0.3 squares/step at the equator (creatures can ride it, like
    the proven flat world); "fast" = day_steps 640: 2 squares/step, faster than creatures can move, so they must
    live through the night on stored energy (strong pressure to evolve). Proposal: default "follow" for the first
    globe test, then try "fast".
 G. SEASONS SETTING: tilt_deg (Earth 23.4) and year_days. Proposal: built in now (it only moves the sun), default
    tilt 0 (endless equinox) for the first test, then 23.4.
 H. LIGHT CEILING REMOVED: total light per step is kept in a 64-bit number, so the ~262k-creature limit found in
    the budget test is gone. Default total light = 4000 (the budget test's value: ~255k creatures expected).
 I. PICTURES: two views for the snapshot tool: an "unfolded box" (the 6 faces in a cross) and a WORLD MAP
    (latitude/longitude, like a classroom map; poles stretched, as on every flat map).
 J. Creature slots default 400,000 (~1.5x the expected population; brains later need memory per slot).

## 1. Files (folder gpu\; flat-world files untouched)
- globe_geom.py (worker): builds ALL geometry ONCE in float64 numpy, then rounds it to integer tables (section 3).
  Every other file uses ONLY the integer tables, so CPU and GPU can never disagree about geometry.
- globe_cpu.py (worker): GlobeParams + CpuGlobe = the integer CPU answer key (field + creatures). Reuses
  world_cpu / field_cpu helpers by IMPORT (pcg, step_key, gauss, mutation, absorb/write rules), never copies them.
- field_globe.wgsl + particles_globe.wgsl (Claude): GPU kernels (section 7).
- globe_gpu.py (worker): GpuGlobe, same interface as CpuGlobe.
- test_globe_geom.py (G1 geometry tests T1-T6, test-writer worker, FROZEN as test_globe_geom.TW.py; section 8a) and
  test_globe.py (G2+ tests T7-T12, FROZEN as test_globe.TW.py): section 8.
- snap_globe.py (worker): net + map pictures (section 9).

## 2. Units and parameters (globe_cpu.py)
Same units as M4: energy quantum Q = 2**20; position/velocity unit = 1/65536 square; A1 = 65536.
`GlobeParams` dataclass: N=320, F=32, Q=2**20, D=0.1, decay=0.001, sun_total=4000.0, sun_beam=1, day_steps=4300,
tilt_deg=0.0, year_days=12, field_init=0.01, seed=1, n0=300000, capacity=400000, and the M4 creature rules with
the M4 defaults: absorb_r=0.5, write_frac=0.01, c_basal=0.01, c_move=0.05, v_damp=0.9, taxis_gain=0.5, noise=0.1,
vmax=1.0, split_at=2.0, e_death=1e-6, e_init=1.0, mut_sigma=0.05, split_sigma=0.5.
Derived: the M4 creature integers exactly as wc.WorldParams derives them (ar16 ... so16, cb_q, death_q, split_q,
e_init_q; same asserts); d16 exactly as fc.FieldParams derives it; dk as fc.FieldParams; S = 6*N*N squares;
L = N*65536 (position range on a face); NROWS = 7 + 3*F; asserts 2 <= N <= 2048, 2 <= F <= 64, 1 <= sun_beam <= 256,
day_steps >= 1, year_days >= 1, 0 <= tilt_deg <= 45.
Square index: sq = f*N*N + x*N + y (face f 0..5, x along the face's u axis, y along v). Field index i = c*S + sq.
Creature rows: 0 pu, 1 pv (0 <= p < L), 2 vu, 3 vv (int32 bits), 4 e, 5 alive, 6 face (0..5) = NEW ROW,
7..7+F-1 a, 7+F.. w, 7+2F.. gr. ROW_A = 7. Rule as M4: a dead slot has e = 0 and is never written except by a birth.

## 3. Geometry (globe_geom.py; float64 ONCE, then integers)
Face frames (right-handed: e_u x e_v = n; z = north pole axis; side faces: u = east, v = north):
  f0 n=(1,0,0)  e_u=(0,1,0)  e_v=(0,0,1)     f1 n=(0,1,0)  e_u=(-1,0,0) e_v=(0,0,1)
  f2 n=(-1,0,0) e_u=(0,-1,0) e_v=(0,0,1)     f3 n=(0,-1,0) e_u=(1,0,0)  e_v=(0,0,1)
  f4 n=(0,0,1)  e_u=(0,1,0)  e_v=(-1,0,0)    f5 n=(0,0,-1) e_u=(0,1,0)  e_v=(1,0,0)
Equiangular grid: boundary angles a_k = k*(pi/2)/N - pi/4 (k = 0..N); square centre angles = (k+0.5)*(pi/2)/N - pi/4.
Point at angles (al, be) on face f: p = n + tan(al)*e_u + tan(be)*e_v, direction = p/|p|.
Areas (unit sphere): C(X,Y) = atan(X*Y/sqrt(1+X*X+Y*Y)); square with X0=tan(a_x), X1=tan(a_{x+1}), Y0, Y1:
  A = C(X1,Y1) - C(X0,Y1) - C(X1,Y0) + C(X0,Y0).   Abar = 4*pi/S (mean area).
SIDES: d = 0 (+u), 1 (-u), 2 (+v), 3 (-v). Outward axis of side d on face f: +e_u, -e_u, +e_v, -e_v.
EDGE MAP (24 entries, built from 3D, not typed by hand): for face f, side d with outward axis a:
  - neighbour face nf = the face whose n equals a;  entry side d' = the side of nf whose outward axis equals n_f;
  - along-edge axis t = the other axis of f (e_v for d in {0,1}, e_u for d in {2,3}); t' = the other axis of nf
    (relative to d'); rev = 1 if t' == -t else 0 (assert t' == +-t);
  - velocity matrix R (2x2, entries -1/0/1): image of f's basis vector b is (b if b is +-t) or (-n_f if b is +-a,
    keeping b's sign); express it in nf's (e_u, e_v) by dot products. Assert det(R) == +1.
CROSSING (positions are integer "points" k in [0, Lr), Lr = L for creatures, Lr = N for squares):
  out on the + side: overflow o = k - Lr;  out on the - side: o = -1 - k   (o >= 0)
  enter nf through side d': the inward coordinate is o (d' is a - side) or Lr-1-o (d' is a + side);
  the along coordinate s becomes s (rev 0) or Lr-1-s (rev 1);  velocity (vu, vv) -> R (vu, vv).
  The inward coordinate is nf's u if d' is 0 or 1, else nf's v; the along coordinate is the other one.
  (Check by hand: f0's +v side -> f4 through f4's -v side, rev 0: f4 sits straight "above" f0.)
  If BOTH coordinates are out of range (only possible in a cube-corner square), cross the u side first, then
  apply the crossing again on the new face (the along coordinate may now be out of range). After at most 2
  crossings the point is in range (assert). SINGLE crossings are exact bijections: stepping back with the rotated
  velocity returns exactly the start. Corner DOUBLE crossings are deterministic and land in range, but need not
  round-trip (grid lines bend at the cube corners; v0.2.1 clarification 12/9).
INTEGER TABLES (the only geometry the sim uses):
  nbr[S,4] (u32): neighbour square in each side direction (CROSSING with Lr = N on the square's own (x, y)).
  rdir[S,4] (u32): the side of nbr that points back (nbr[nbr[s,d], rdir[s,d]] == s).
  Diffusion: for every undirected edge e (computed ONCE, from the lower sq): Le = great-circle length of the shared
  edge, de = great-circle distance between the two centres, Ce = Le/de; Cbar = mean Ce over all edges.
  wself[S,4] (u32) = round(d16 * (Ce/Cbar) * (Abar/A_sq));  assert sum over d <= 65536 for every square.
  win[S,4] (u32) = wself[nbr[s,d], rdir[s,d]]  (what each neighbour sends this square, per unit of its amount).
  Sun: nq[S,3] (i32) = round(32768 * centre direction); aq[S] (u32) = round(4096 * A_sq/Abar).
  Edge map table EM[6,4] = (nf, d', rev, R00, R01, R10, R11) as int32.
  init_q[S] (u32) = round(field_init * Q * A_sq/Abar) (channel 0 start; other channels 0 as M3/M4).
  Diagnostics printed by the builder: area ratio max/min (expect ~1.41), sum of areas / 4pi (expect 1).

## 3a. globe_geom.py interface (G1; these names are FIXED: the tests call them). numpy + math only.
FRAMES: np.int64 array (6, 3, 3): FRAMES[f, 0] = n, FRAMES[f, 1] = e_u, FRAMES[f, 2] = e_v (the section-3 table).
side_axis(f, d) -> np.int64 (3,): +e_u, -e_u, +e_v, -e_v of face f for d = 0, 1, 2, 3.
build_edge_map() -> EM, np.int32 (6, 4, 7): EM[f, d] = (nf, d', rev, R00, R01, R10, R11) by the section-3 rules
  (found by searching FRAMES, never typed by hand). R columns = images of e_u and e_v: (vu', vv') = (R00*vu + R01*vv,
  R10*vu + R11*vv).
cross(EM, f, a, b, vu, vv, Lr) -> (f, a, b, vu, vv) as np.int64 arrays (inputs: array-likes of one shape, copied as
  int64, never modified). Contract: f in 0..5, -Lr <= a, b < 2*Lr. Loop at most 2 times: points with a out of
  [0, Lr) cross the u side (d = 0 if a >= Lr else 1); OTHER points with b out of range cross the v side (d = 2 if
  b >= Lr else 3); each crossing exactly as CROSSING in section 3 (out coordinate k, along coordinate s, overflow o,
  inward = o if d' in {1, 3} else Lr-1-o, along = s if rev == 0 else Lr-1-s, inward goes to u if d' in {0, 1} else
  to v, velocity -> R (vu, vv)). Points in range are unchanged. Assert every output a, b in [0, Lr).
angles(k, Lr) -> float64: (k + 0.5) * (pi/2) / Lr - pi/4   (k may lie outside [0, Lr): the face's grid extended).
pos_to_dir(f, a, b, Lr) -> float64 (..., 3) unit vectors: p = n + tan(angles(a)) e_u + tan(angles(b)) e_v, normalised
  (f may be an array: use FRAMES[f]).
build_geom(N, d16=6554, init_amount=0.01*2**20, verbose=False) -> dict with EXACTLY these keys:
  "N" int, "S" int (= 6*N*N), "EM" (6,4,7) int32, "area" (S,) float64 (unit sphere), "centre" (S,3) float64
  (= pos_to_dir(f, x, y, N) of every square), "Ce" (S,4) float64 (made exactly symmetric: Ce[s,d] = Ce[t, rdir[s,d]]
  copied from the lower index t = nbr[s,d] < s), "nbr" (S,4) uint32, "rdir" (S,4) uint32, "wself" (S,4) uint32,
  "win" (S,4) uint32, "nq" (S,3) int32, "aq" (S,) uint32, "init_q" (S,) uint32, "area_ratio" float (max/min area),
  "area_sum" float (sum of areas / (4*pi)).
  Square order sq = f*N*N + x*N + y everywhere. Rounding = np.rint. Abar = 4*pi/S. Corners of side d of square
  (x, y), in boundary indices i, j (boundary angle = i*(pi/2)/N - pi/4): d0 (x+1,y),(x+1,y+1); d1 (x,y),(x,y+1);
  d2 (x,y+1),(x+1,y+1); d3 (x,y),(x+1,y). Great-circle angle between unit vectors p, q = atan2(|p x q|, p.q).
  nbr = cross with Lr = N of (x+1, y), (x-1, y), (x, y+1), (x, y-1) (velocity 0); rdir = 1, 0, 3, 2 for squares that
  stay on the face, else the entry side d' of the crossing.
  verbose=True prints one line: "geom N=<N> S=<S> area_ratio=<.6f> area_sum=<.12f> wself_max_sum=<int> secs=<.1f>".
  Vectorised numpy throughout: build_geom(320) must take < 60 s.
__main__: argparse --N (default 320): build_geom(N, verbose=True).

## 3b. globe_cpu.py interface (G2; names FIXED). numpy + math; import field_cpu as fc, world_cpu as wc, globe_geom as gg.
GlobeParams (dataclass, section-2 fields and defaults). __post_init__: wp = wc.WorldParams(G=N, F=F, Q=Q, n0=n0,
  capacity=capacity, absorb_r=..., write_frac=..., c_basal=..., c_move=..., v_damp=..., taxis_gain=..., noise=...,
  vmax=..., split_at=..., e_death=..., e_init=..., mut_sigma=..., split_sigma=...) and COPY its derived ar16, wf16,
  tg16, vd16, n16, vmax16, cm16, cb_q, death_q, split_q, e_init_q, ms16, so16 (same values + asserts for free).
  d16 = round(D*65536) (assert 0 <= 4*d16 <= 65536); dk = round(decay*2**32) (assert 0 <= dk < 2**31);
  S = 6*N*N; L = N*65536; NROWS = 7 + 3*F; asserts of section 2 plus sun_total >= 0.
Rows: ROW_PU=0, ROW_PV=1, ROW_VU=2, ROW_VV=3, ROW_E=4, ROW_ALIVE=5, ROW_FACE=6, ROW_A=7; row_w(F)=7+F; row_gr(F)=7+2F.
sun_vector(p, t) -> (sx, sy, sz) Python ints (section 4).
sun_light(p, geom, K, sv) -> np.uint64 (S,): section 4 per square (int64 maths, light 0 where dot <= 0; assert < 2**32).
sun_K(p, geom) -> Python int: denom = int(sum of cb0*aq) with sv0 = (32768, 0, 0) (the t = 0 vector, tilt ignored);
  K = round(p.sun_total * p.Q * 2**27 / denom) (0 when sun_total == 0).
blank_parts(p) -> zeros (NROWS, capacity) uint32.
put_creature(parts, p, slot, face, u, v, e, a, w, vu=0, vv=0): like wc.put_particle plus ROW_FACE = face (gr = 0).
make_initial_parts(p): as wc.make_initial_parts with pu = hash3(s, kinit, 1001) % L, pv = hash3(s, kinit, 1002) % L,
  face = hash3(s, kinit, 1003) % 6 (kinit = fc.step_key(p.seed, M), s = arange(n0)); a, w exactly as M4.
class CpuGlobe(p, geom=None): geom = gg.build_geom(p.N, d16=p.d16, init_amount=p.field_init*p.Q) when None;
  self.geom, self.K = sun_K(p, geom). Field = uint32 (F, S): reset() sets channel 0 = geom["init_q"], others 0,
  parts = make_initial_parts(p), t = 0. Methods exactly as wc.CpuWorld: reset, set_parts, get_parts, set_field,
  get_field, total, n_alive, step. step() = section 5 in order, returning the M4 ledger dict (same 14 keys):
  1 SUN: sv = sun_vector(p, t); light = sun_light(...); channel 0 += light (uint64, overflow check, mask);
    sun_in = int(light.sum()).
  2 DIFFUSE, LOOP OVER CHANNELS (memory): g = field[c] as uint64; out = sum_d (g[:,None]*wself)>>16;
    inn = sum_d (g[nbr]*win)>>16; new = g - out + inn (overflow check, mask).
  3 DECAY: i = arange(F*S).reshape(F, S) (uint64); r = fc.pcg(i ^ key); out = (new*dk + r) >> 32; field = new - out.
  4-9 exactly as wc.CpuWorld.step steps 4-9 (key = fc.step_key(p.seed, t)), with ONLY these changes:
    sq = face*N*N + (pu >> 16)*N + (pv >> 16); k = c*S + sq;
    taxis: tu = ((f0[nbr[sq,0]] - f0[nbr[sq,1]]) * tg16) >> 21, tv = ((f0[nbr[sq,2]] - f0[nbr[sq,3]]) * tg16) >> 21
      (f0 = channel 0 as int64, AFTER steps 4-5 as in M4);
    MOVE: (face, pu, pv, vu1, vv1) = gg.cross(EM, face, pu + vu1, pv + vv1, vu1, vv1, L); store all five
      (velocities as int32 bits); cost uses the final (rotated) velocity (same size);
    DEATH: detritus goes to channel 1 of the creature's NEW square;
    BIRTH: (cf, cu, cv, _, _) = gg.cross(EM, face_i, pu_i + ox, pv_i + oy, 0, 0, L) with ox, oy as M4; the child
      gets face cf, position (cu, cv), velocity 0.
  10 TOTALS + ledger exactly as M4.

## 3c. Why these choices (plain notes for review)
- Diffusion sends from each square in proportion to wself; the receiver recomputes the SAME integer from win, so
  the sum sent always equals the sum received (exact ledger), and the area factor makes the resting state equal
  food PER AREA (not per square).
- A rotation R only swaps/negates velocity components, so speed (and the movement cost) is unchanged by crossing.

## 4. Planet sun (shared helper sun_vector(p, t) in globe_cpu.py; both drivers call it)
spin = 2*pi*(t mod day_steps)/day_steps;  year_steps = year_days*day_steps;
decl = radians(tilt_deg) * sin(2*pi*(t mod year_steps)/year_steps);
s = (cos(decl)*cos(-spin), cos(decl)*sin(-spin), sin(decl))   (the sun's spot moves WEST: the planet spins east);
sq3 = [round(32768*s_x), round(32768*s_y), round(32768*s_z)] as Python ints. Python float64 is used ONLY here,
once per step, and the SAME 3 integers go to the CPU answer key and to the GPU.
Per square (integers, i64): dot = nq.sq3; if dot <= 0: light = 0. Else c = dot >> 15 (cos, 0..32768);
cb = c; repeat sun_beam-1 times: cb = (cb * c) >> 15;  light = (K * cb * aq[sq]) >> 27.
K (u64) is fixed at build time: K = round(sun_total * Q * 2**27 / sum_sq(cb0 * aq)) where cb0 is computed with the
t = 0 sun vector (tilt ignored). The real total varies a little with the sun's position (cube shape); the ledger
counts the real sum (sun_in), so nothing is lost or invented. Assert per-square light < 2**32.

## 5. One world step (exact order; identical CPU and GPU)
1. SUN: channel 0 of every square += light (section 4); sun_in = sum (u64). Overflow check as M3.
2. DIFFUSE (every channel, send-based like M3): new = f - sum_d floor(f*wself[s,d] >> 16)
   + sum_d floor(f[nbr[s,d]]*win[s,d] >> 16). Each sender's 4 parts are computed with the SAME formula by sender
   and receiver, so energy is exact. (Flat M3 is the special case wself = win = d16.)
3. DECAY: exactly M3 (stochastic rounding with pcg(i ^ key), i = field index).
4-9. CREATURES: exactly the M4 steps (demand, grant, apply, write, move+pay, death, split flags, births, sums) with
   these changes only:
   - square of a creature = face*N*N + (pu >> 16)*N + (pv >> 16);
   - taxis gradient uses the channel-0 amounts of nbr[sq,0..3] (+u, -u, +v, -v) in place of the wrapped neighbours;
   - MOVE: new (pu+vu, pv+vv); if out of range, CROSSING (Lr = L) changes face, position AND velocity (rotated by
     R; the stored velocity is the rotated one);
   - BIRTH: the child offset is applied in the parent's face frame, then CROSSING if needed; the child gets the
     parent's (possibly new) face;
   - initial creatures: face = h % 6 then pu, pv from the hash as M4 (squares near edges are slightly smaller, so
     start density varies by ~1.4x: acceptable, the world reshapes it within a few hundred steps).
10. LEDGER: error = total_after - (total_before + sun_in - decay_out - metabolism) == 0 every step.

## 6. Classes (same interface as M4)
CpuGlobe(p) / GpuGlobe(p): step() -> dict with the M4 keys (t, total_before, sun_in, decay_out, metabolism_out,
total_after, error, overflow, absorbed, written, detritus, births, deaths, n_alive); reset(), set_parts/get_parts,
set_field/get_field (field shape (F, S)), total(), n_alive(). Both build tables via globe_geom ONCE (GPU uploads).

## 7. GPU details (Claude: field_globe.wgsl, particles_globe.wgsl)
field_globe.wgsl entry points: sun_planet (one thread per square), diffuse_decay_globe (one thread per field
value; reads nbr/wself/win). particles_globe.wgsl = particles.wgsl with the section-5 changes (cell_of, taxis
via nbr, crossing in p_move_death and s_birth, face row). New bindings: nbr, wself, win, nq, aq, EM tables.
Memory at N=320, F=32, capacity 400k: field 2 x 79 MB, tables ~40 MB, creatures 400k x (7+96) x 4 B = 165 MB.
(Brains later: i8 10k numbers x 400k slots = 4 GB; fits.) Expect the field step ~1.2-1.5x slower than the flat
grid (table lookups); measured in G6.

## 7a. GPU CONTRACT (Owner 12/9 4:01 AM: the LOCAL TEAM writes the WGSL; this fixes what shader and driver agree on)
Templates (proven, read them fully): field.wgsl + field_gpu.py (M3), particles.wgsl + world_gpu.py (M4). Keep their
style: integer maths only (u32/u64/i64; u32 -> i64 via u64), workgroup tree sums + one 64-bit atomic per workgroup,
no early return before a barrier, 2-D dispatch index gid.y*(groups_x*256) + gid.x. Results must equal globe_cpu.py
BIT FOR BIT. Features: shader-int64, shader-int64-atomic-all-ops (as M3/M4).
field_globe.wgsl:
  struct GParams { n, f, s, dk, beam, groups_x, n_vals, sgx: u32 }   (s = S = 6*N*N; n_vals = F*S;
     groups_x = workgroups along x for n_vals; sgx = workgroups along x for S)
  struct GStep { sx: i32, sy: i32, sz: i32, key: u32, k_lo: u32, k_hi: u32, pad0: u32, pad1: u32 }  (K = k_lo | k_hi<<32)
  struct Totals { total, decay, sunin, overflow: atomic<u64> }   (as M3)
  bindings: 0 uniform GParams; 1 uniform GStep; 2 src rw array<u32> (F*S); 3 dst rw array<u32>; 4 nbr read array<u32>
     (S*4, index sq*4+d); 5 wself read array<u32> (S*4); 6 win read array<u32> (S*4); 7 nq read array<i32> (S*3);
     8 aq read array<u32> (S); 9 T rw Totals.
  sun_planet @workgroup_size(256): one thread per square (sq < S, sgx dispatch): section-4 light in i64/u64,
     src[sq] += light (channel 0 = src[0..S)), overflow flag, sunin by workgroup sum.
  diffuse_decay_globe @workgroup_size(256): one thread per value i < n_vals: c = i / S, sq = i - c*S, base = c*S;
     out = sum_d (u64(src[i]) * wself[sq*4+d]) >> 16 (floor PER direction); inn = sum_d (u64(src[base +
     nbr[sq*4+d]]) * win[sq*4+d]) >> 16; nf = u64(src[i]) - out + inn; overflow; decay exactly as M3 (pcg(i ^ key));
     dst[i]; totals as M3.
  hash_check: exactly as M3.
particles_globe.wgsl = particles.wgsl with ONLY these changes:
  rows: ROW_PU 0, ROW_PV 1, ROW_VU 2, ROW_VV 3, ROW_E 4, ROW_ALIVE 5, ROW_FACE 6 (new), ROW_A 7, ROW_W 7+F, ROW_GR 7+2F.
  PParams: same fields, NEW MEANINGS: g = N (face side), gg = S (= 6*N*N squares; field index = c*gg + sq),
     n_cells = F*S, l = N*65536. Field buffer layout = (F, S).
  new bindings: 9 nbr read array<u32> (S*4); 10 em read array<i32> (24*7: em[(f*4+d)*7 + k], k = nf, d', rev, R00,
     R01, R10, R11).
  cell_of(i) = face*N*N + (pu>>16)*N + (pv>>16). Taxis: the 4 neighbours nbr[sq*4+0..3] (+u, -u, +v, -v) of
     channel 0 replace the wrapped x+-1 / y+-1.
  MOVE: a cross() function = gg.cross for ONE point (2 rounds max: u side first, then v side; section 3/3a) replaces
     wrapl; it updates face, pu, pv, vu, vv; store all five.
  BIRTH: child (cf, cu, cv) = cross(parent face, pu+ox, pv+oy, 0, 0); child face row = cf.
  sum_field and every field loop use n_cells = F*S.
globe_gpu.py (driver): class GpuGlobe(p, geom=None) with EXACTLY CpuGlobe's interface and attributes (geom, K),
  built from the SAME pieces: gg.build_geom (same arguments as CpuGlobe), gc.sun_K, gc.sun_vector (Python ints into
  GStep every step), gc.make_initial_parts. One world step = field_globe (sun_planet, diffuse_decay_globe) then the
  particles_globe entry points in the M4 order. Ledger dict = CpuGlobe's 14 keys, same values.
check_globe_wgsl.py: like check_wgsl.py; compiles field_globe.wgsl (3 entry points) and, when it exists,
  particles_globe.wgsl (all its entry points), prints "pipeline <name> OK" each and "COMPILE OK", exit 1 on failure.

## 8. Fixed tests (test_globe.py)
Geometry (G1): T1-T6 in test_globe_geom.py, exact recipe in section 8a.
Field: T7 sum_d wself <= 65536; a uniform-concentration field (amount = round(2**28 * A_sq/Abar), big so the
rounding is negligible) stays uniform (amount/area) within 1e-3 relative after 100 diffusion steps (sun off,
decay 0); T8 sun: total within 2% of sun_total*Q (beam 1) for 8 sun directions incl.
over a cube corner; dark half = 0; brightest square PER AREA (largest light/aq) = the one nearest the sun vector; T9 ledger error 0 for 300
CPU steps with sun + diffusion + decay + creatures crossing seams.
GPU: T10 GPU == CPU bit-exact (field + creatures) every step for 200 steps at N=16, F=4, sun_beam 1 and 8,
day_steps 40 (fast sweep), tilt 23.4, year_days 2; T11 two GPU runs identical; T12 crossing stress: 2,000 creatures
at max speed started in the 8 corner regions: all positions valid after every step.

## 8a. G1 geometry tests (test_globe_geom.py; plain Python 3.13 + numpy, no pytest)
Layout as gpu\test_world.py: check(name, ok, reason=""), one function per part, a PARTS list, every part inside
try/except Exception as e -> "FAIL <part>: <type>: <e>", final "ALL TESTS PASSED" or "FAILS: <n>", sys.exit(0/1).
import globe_geom as gg. Helper geom(N): builds gg.build_geom(N) once per N (cached in a dict). U = 65536.
Abar = 4*pi/S. Great-circle angle between unit vectors p, q = atan2(|p x q|, p.q).
T1 areas (N 16 and 320): abs(area_sum - 1) < 1e-9; all area > 0; abs(area.sum() - 4*pi) < 1e-9*4*pi;
   N = 320: 1.39 < area_ratio < 1.43. Info line "info area_ratio N=<N> <ratio:.6f>".
T2 symmetry (N 16 and 320): all nbr < S; rdir in 0..3; nbr[nbr[s,d], rdir[s,d]] == s for every s, d (vectorised);
   interior squares (1 <= x, y <= N-2, every face): nbr row == (s+N, s-N, s+1, s-1), rdir row == (1, 0, 3, 2).
T3 neighbours (N 16 and 320): each square's 4 nbr are distinct and != s; dist[s,d] = angle(centre[s],
   centre[nbr[s,d]]); 0.5*mean(dist) < dist < 1.6*mean(dist) everywhere. Info line with min/mean and max/mean.
T4 edge map + round trips. EM = gg.build_edge_map(): shape (6,4,7), dtype int32. For every (f, d), with
   (nf, dp, rev, R00, R01, R10, R11) = EM[f, d]: FRAMES[nf,0] == side_axis(f,d); side_axis(nf,dp) == FRAMES[f,0];
   rev in {0,1}; R entries in {-1,0,1}; R00*R11 - R01*R10 == 1; EM[nf,dp,0] == f and EM[nf,dp,1] == d; the 24
   (nf, dp) pairs are all different.
   SINGLE round trips, rng = np.random.default_rng(3), for (Lr, unit) in ((16*U, U), (16, 1)), 20000 points each:
   f in 0..5 and d in 0..3 random; along coordinate s0 in [0, Lr); out coordinate k0 within 3 units of side d's
   edge (d in {0,2}: k0 in [Lr-3*unit, Lr), else k0 in [0, 3*unit)); outward step m with overflow 0..2*unit
   (d in {0,2}: m in [Lr-k0, Lr-k0+2*unit], else m = -(k0+1+j), j in [0, 2*unit]); along step t in [-2*unit, 2*unit];
   keep only points with 0 <= s0+t < Lr. For d in {0,1}: a = k0, b = s0, vu = m, vv = t; for d in {2,3}: a = s0,
   b = k0, vu = t, vv = m. Forward: (f2,a2,b2,u2,v2) = gg.cross(EM, f, a+vu, b+vv, vu, vv, Lr): f2 != f and a2, b2
   in [0, Lr). Back: (f3,a3,b3,u3,v3) = gg.cross(EM, f2, a2-u2, b2-v2, -u2, -v2, Lr): f3 == f, a3 == a, b3 == b,
   u3 == -vu, v3 == -vv for every point.
   DOUBLE crossings (both coordinates out), same rng, 2000 points per (Lr, unit): a = Lr+i or -1-i, b = Lr+j or
   -1-j (each side chosen at random), i, j in [0, 2*unit), velocity 0: outputs in [0, Lr), f2 != f, and a second
   identical call returns identical arrays.
T5 continuation (N 16 and 320, Lr = N*U, rng = np.random.default_rng(5), 5000 points each): f, d random; along s0
   in [2*U, Lr-2*U); k0 within 1 square of side d's edge (d in {0,2}: [Lr-U, Lr), else [0, U)); overflow o in
   [0, U): m = Lr-k0+o (d in {0,2}) or m = -(k0+1+o); along step t in [-U//2, U//2]. Same a, b, vu, vv rule as T4.
   landing = gg.pos_to_dir(f2, a2, b2, Lr) of the forward cross; continuation = gg.pos_to_dir(f, a+vu, b+vv, Lr)
   (the start face's grid extended). angle(landing, continuation) <= 1.5*(pi/2)/N for every point. Info line with
   the max in squares (= max angle / ((pi/2)/N)).
T6 poles + net (N = 16): for every face f, the mean of the centre rows of its 4 middle squares (x, y in {N/2-1,
   N/2}), normalised, equals FRAMES[f,0] within 1e-12 (face 4 = north pole (0,0,1), face 5 = south pole (0,0,-1)).
   EM[f,0] == ((f+1)%4, 1, 0, 1, 0, 0, 1) for f in 0..3 (net middle row f3|f0|f1|f2 wraps around);
   EM[0,2] == (4, 3, 0, 1, 0, 0, 1); EM[0,3] == (5, 2, 0, 1, 0, 0, 1).
T6b tables (N 16 and 320): every key, dtype and shape exactly as section 3a; win == wself[nbr, rdir]; max over s of
   sum_d wself <= 65536; uniform concentration: amount = area/Abar * 2**28 (float64), out = amount * sum_d
   wself/65536, inn = sum_d amount[nbr]*win/65536 (per square): max |inn-out|/amount < 1e-3; all aq in
   [0.8*4096, 1.2*4096]; every nq row norm within 2 of 32768; abs(init_q.sum() - A*S) < 1e-3*A*S with A = 0.01*2**20.

## 8b. G2 CPU tests (test_globe.py parts T7-T9; GPU parts T10-T12 are added in G4). Same layout as 8a.
import globe_geom as gg, globe_cpu as gc, field_cpu as fc, world_cpu as wc. A0 = [65536, 0, 0, 0]; Q = 2**20.
small(**kw) = gc.GlobeParams(**{N: 16, F: 4, n0: 2000, capacity: 4000, sun_total: 30.0, day_steps: 40,
  tilt_deg: 23.4, year_days: 2, seed: 1, **kw}).
quiet(**kw) = small(**{n0: 0, D: 0.0, decay: 0.0, sun_total: 0.0, absorb_r: 0.0, write_frac: 0.0, c_basal: 0.0,
  c_move: 0.0, v_damp: 1.0, taxis_gain: 0.0, noise: 0.0, **kw}).
T7 diffusion: g = gc.CpuGlobe(quiet(N=32, D=0.1)); amount = np.rint(2**28 * area/Abar) as uint32 in channel 0 (others 0);
   100 steps: every ledger error == 0, overflow False, total unchanged; conc = channel0/area: max |conc/mean(conc)
   - 1| < 1e-3. Blob: g = gc.CpuGlobe(quiet(N=16, D=0.1)); channel 0 = 0 except 2**30 in square sq of face 0, x = N-1,
   y = N-1 (a cube corner); 200 steps: total == 2**30 exactly every step, all 6 faces hold some channel-0 amount at
   the end.
T8 sun: g = gc.CpuGlobe(small(N=32, n0=0)); sun_vector checks: sun_vector(p, 0) == (32768, 0, 0) for tilt 0
   (p = small(tilt_deg=0.0)); sun_vector(p0, 10) == (0, -32768, 0) with day_steps 40, tilt 0 (quarter day: the spot
   moved WEST); for tilt 23.4, year_days 2, day_steps 40, t = 20: sz == round(32768*sin(radians(23.4)*sin(2*pi*20/80))).
   8 directions sv = round(32768*unit(d)) for d in (1,0,0), (0,1,0), (0,0,1), (0,0,-1), (1,1,1), (-1,1,-1), (1,1,0),
   (0.8,-0.3,0.52): light = gc.sun_light(p, g.geom, g.K, sv): |sum - 30*Q| <= 0.02*30*Q; light == 0 wherever
   nq.sv <= 0; the square with the largest light/aq (brightness PER AREA; v0.2.2 fix: raw light peaks on big
   face-centre squares, up to 0.42 rad away) has its centre within 1.5 squares (angle 1.5*(pi/2)/N) of unit(d). Same 8 with
   sun_beam = 8 (new CpuGlobe): |sum - 30*Q| <= 0.05*30*Q.
T9 creatures: (a) crossing units, each ONE step of gc.CpuGlobe(quiet()) after put_creature (e = Q, a = w = A0) into
   blank parts (set_parts), L = 16*65536, h = L//2:
     face 0 at (L-100, h) vu = 1000, vv = 0 -> face 1 at (900, h), velocity (1000, 0);
     face 0 at (h, L-50) vu = 0, vv = 200 -> face 4 at (h, 150), velocity (0, 200);
     face 4 at (L-100, h) vu = 1000, vv = 0 -> face 1 at (h, L-901), velocity (0, -1000);
     face 0 at (L-10, L-10) vu = 100, vv = 100 -> on a face != 0, position in range (corner double crossing).
   (b) birth across a seam: quiet(split_sigma=0.5) with one creature at face 0 (L-1, h), e = 3*Q: after one step two
     creatures; the child (the slot that was dead) has the face and position of gg.cross(EM, 0, L-1 + ox, h + oy, 0,
     0, L) with ox = (wc.gauss(np.array([0]), key, 5)*so16) >> 16, oy = (wc.gauss(np.array([0]), key, 7)*so16) >> 16,
     key = fc.step_key(1, 0), so16 = p.so16; the parent keeps e - e//2, the child gets e//2.
   (c) ledger: g = gc.CpuGlobe(small()), 300 steps: every error == 0, overflow False; births > 0 and deaths > 0
     (totals); n_alive > 0 at the end. Info line: final n_alive, total births/deaths, alive count per face.
   (d) determinism: two fresh gc.CpuGlobe(small()) run 50 steps: get_parts and get_field identical, ledgers equal.

## 8c. G4 GPU tests (APPEND to test_globe.py: parts T10a-T12; import globe_gpu as gq ONLY inside these parts)
T10a field only: p = small(n0=0); cpu = gc.CpuGlobe(p); gpu = gq.GpuGlobe(p, geom=cpu.geom); 100 steps: ledgers
   equal and get_field equal every step; on the first mismatch report the step, the ledger keys that differ, and
   the first differing field index (c, sq).
T10 full: for beam in (1, 8): p = small(sun_beam=beam) (day_steps 40, tilt 23.4, year_days 2 come from small);
   same pairing, 200 steps: ledgers equal, get_field equal, get_parts equal every step; on the first mismatch report
   step + first differing parts row and slot (or field index).
T11 determinism: two gq.GpuGlobe(small()) (second with geom=first.geom), 100 steps: parts and field identical.
T12 crossing stress: p = small(n0=0, capacity=2000, sun_total=0.0, decay=0.0, absorb_r=0.0, write_frac=0.0,
   c_basal=0.0, c_move=0.0, v_damp=1.0, taxis_gain=0.0, noise=1.0, split_at=1000.0); P = gc.blank_parts(p);
   L = p.L; for j in range(2000): f = j % 6, c = (j // 6) % 4, k = (j % 50)*1000, u = L-1-k if c in (0, 1) else k,
   v = L-1-k if c in (0, 2) else k, vu = 46000 if c in (0, 1) else -46000, vv = 46000 if c in (0, 2) else -46000;
   gc.put_creature(P, p, j, f, u, v, Q, A0, A0, vu, vv). Both classes from the same P (set_parts), 100 steps: after
   every step, on BOTH: every alive pu, pv < L and face <= 5; and GPU get_parts == CPU get_parts.

## 8d. J1 field-shader harness (test_field_globe.py; v0.2.3 12/9: judges field_globe.wgsl ALONE, before the driver)
Same layout as test_globe.py (check(), PARTS, main with try/except per part, "ALL TESTS PASSED" / "FAILS: n",
exit 0/1). Imports: math, sys, time, numpy, wgpu, field_cpu as fc, globe_cpu as gc. NEVER globe_gpu or test_globe.
class FieldRig(p, geom): the field_gpu.GpuField pattern (same device request: features shader-int64 +
  shader-int64-atomic-all-ops, limits max-buffer-size + max-storage-buffer-binding-size) for field_globe.wgsl.
  S = p.S; n_vals = p.F*S; ng = ceil(n_vals/256); groups_x = min(ng, 65535); groups_y = ceil(ng/groups_x);
  sg = ceil(S/256); sgx = min(sg, 65535); sgy = ceil(sg/sgx).
  Buffers: params (UNIFORM|COPY_DST, 32 B) = uint32 [p.N, p.F, S, p.dk, p.sun_beam, groups_x, n_vals, sgx];
  step (UNIFORM|COPY_DST, 32 B, written before each dispatch); two field buffers (STORAGE|COPY_SRC|COPY_DST,
  4*n_vals B) + self.cur = 0; tables via create_buffer_with_data (STORAGE): nbr, wself, win = geom[...] as uint32
  ravel (S*4 values = 16*S bytes each; binding size too), nq = geom["nq"] as int32 ravel (S*3), aq as uint32 (S); totals (STORAGE|COPY_SRC|COPY_DST, 32 B).
  Pipelines (layout="auto"): sun_planet, diffuse_decay_globe, hash_check. Bind groups for c in (0, 1)
  (src = fields[c], dst = fields[1-c]) with EXACTLY these bindings (the shader must use exactly these):
    sun_planet: 0 params, 1 step, 2 src, 7 nq, 8 aq, 9 totals;
    diffuse_decay_globe: 0 params, 1 step, 2 src, 3 dst, 4 nbr, 5 wself, 6 win, 9 totals;
    hash_check: 0 params, 1 step, 3 dst.
  set_field(arr) -> write np.ascontiguousarray(arr, uint32) into fields[cur]; get_field() -> read fields[cur] as a
  (F, S) uint32 copy.
  step(t, K): sx, sy, sz = gc.sun_vector(p, t); key = fc.step_key(p.seed, t); step bytes =
    np.array([sx, sy, sz], np.int32).tobytes() + np.array([key, K & 0xFFFFFFFF, K >> 32, 0, 0], np.uint32).tobytes();
    encoder: clear_buffer(totals); ONE compute pass: sun_planet (bind group cur) dispatch (sgx, sgy, 1), then
    diffuse_decay_globe (bind group cur) dispatch (groups_x, groups_y, 1); submit; read totals as 4 uint64
    (total, decay, sunin, overflow); cur = 1 - cur; return {"total", "decay", "sunin": ints, "overflow": bool}.
  hash(key): step bytes with sx = sy = sz = 0, key, K = 0; hash_check (bind group cur) dispatch (groups_x,
    groups_y, 1); read fields[1 - cur] -> uint32 (n_vals,).
params(**kw) = gc.GlobeParams(**{"N": 16, "F": 4, "n0": 0, "capacity": 1, "sun_total": 30.0, "sun_beam": 1,
  "day_steps": 40, "tilt_deg": 23.4, "year_days": 2, "seed": 1, **kw}).
run_pair(p, steps, tag): cpu = gc.CpuGlobe(p); rig = FieldRig(p, cpu.geom); rig.set_field(cpu.get_field());
  check(f"{tag} upload", np.array_equal(rig.get_field(), cpu.get_field())); then for t in range(steps): L = cpu.step();
  G = rig.step(t, cpu.K); compare G["sunin"] == L["sun_in"], G["decay"] == L["decay_out"],
  G["total"] == L["total_after"], G["overflow"] == L["overflow"], np.array_equal(rig.get_field(), cpu.get_field()).
  ONE check f"{tag} {steps} steps"; on the first mismatch stop and report the step, each differing key with both
  values, and the first differing field index as (c, sq) with both values. Returns (cpu, rig).
Parts:
 J1a hash: p = params(); cpu = gc.CpuGlobe(p); rig = FieldRig(p, cpu.geom); for key in (0, 12345, 0xDEADBEEF):
   rig.hash(key) == fc.pcg(np.arange(n_vals, dtype=np.uint64) ^ np.uint64(key)).astype(np.uint32) (one check per
   key; report the first differing index and both values).
 J1b field: for beam in (1, 8): run_pair(params(sun_beam=beam), 100, f"J1b beam={beam}").
 J1c odd size: run_pair(params(N=7, F=3, sun_beam=2), 30, "J1c N=7 F=3") (n_vals = 882 is not a multiple of 256:
   tests the tail guards).
 J1d overflow: p = params(); cpu = gc.CpuGlobe(p); rig = FieldRig(p, cpu.geom); f = cpu.get_field();
   light = gc.sun_light(p, cpu.geom, cpu.K, gc.sun_vector(p, 0)); sq0 = int(np.argmax(light));
   f[0, sq0] = 2**32 - 5; cpu.set_field(f); rig.set_field(f); L = cpu.step(); G = rig.step(0, cpu.K):
   checks L["overflow"] is True, G["overflow"] is True, np.array_equal(rig.get_field(), cpu.get_field()).
 J1e diffusion only: p = params(sun_total=0.0, decay=0.0); start = int(CpuGlobe(p).get_field().sum(dtype=uint64));
   run_pair(p, 50, "J1e") plus, every step, G["sunin"] == 0, G["decay"] == 0, G["total"] == start (one extra check).
Expected while field_globe.wgsl is a placeholder: every part fails at FieldRig creation -> "FAILS: 5".

## 8e. J2 crossing harness (test_cross_globe.py; v0.2.4 12/9: judges particles_globe.wgsl's cross() ALONE)
Contract addition (7a): particles_globe.wgsl has ONE more entry point, cross_check @workgroup_size(256), using
EXACTLY bindings 0 (PP), 3 (parts), 10 (em): i = slot_id(gid); if i >= PP.cap return (no barrier in it);
f = parts[ix(ROW_FACE, i)]; a = vget(parts[ix(ROW_PU, i)]); b = vget(parts[ix(ROW_PV, i)]) (positions given as
i32 bits: they may be negative or >= L); vu = vget(parts[ix(ROW_VU, i)]); vv = vget(parts[ix(ROW_VV, i)]);
apply cross() (the SAME function MOVE and BIRTH use); write back face, pu = u32 position, pv, vu = vbits, vv = vbits.
cross() for ONE point = gg.cross/_cross_side: two rounds; in each round: if a < 0 or a >= L cross the u side
(d = 0 if a >= L else 1); ELSE if b < 0 or b >= L cross the v side (d = 2 if b >= L else 3); a crossing reads
em[(f*4+d)*7 + k], k = 0..6 = nf, d', rev, R00, R01, R10, R11, and applies _cross_side exactly (i64 maths).
test_cross_globe.py (layout as test_field_globe.py; imports numpy, wgpu, globe_geom as gg; NOT globe_gpu):
class CrossRig(N, cap, F=2, pgx=None): device as FieldRig; S = 6*N*N; L = N*65536; NROWS = 7 + 3*F;
  pgx = min(ceil(cap/256), 65535) unless given, pgy = ceil(ceil(cap/256)/pgx);
  params (UNIFORM|COPY_DST, 96 B) = 24 uint32: [N, F, cap, S, ceil(cap/256), pgx, F*S, 0, L, then 15 zeros];
  parts (STORAGE|COPY_SRC|COPY_DST, 4*NROWS*cap B); em = gg.build_geom(N)["EM"] as int32 ravel (168 values,
  STORAGE); pipeline layout="auto" entry "cross_check"; bind group 0 params, 3 parts, 10 em.
  run(f, a, b, vu, vv) (int64 arrays of length cap): parts = zeros (NROWS, cap) uint32; rows ROW_FACE = f,
  ROW_PU = a as int32 bits, ROW_PV = b as int32 bits, ROW_VU = vu as int32 bits, ROW_VV = vv as int32 bits
  (x.astype(np.int32).view(np.uint32)); write; dispatch (pgx, pgy, 1); read back -> (face, pu, pv, vu, vv) as
  int64 (positions from uint32, velocities via .view(np.int32)).
points(N, n, seed): rng = np.random.default_rng(seed); L = N*65536; f = rng.integers(0, 6, n); a and b each
  = rng.integers(-3*65536, L + 3*65536, n) (up to 3 squares past an edge: births reach that far); vu, vv =
  rng.integers(-65536, 65537, n); then OVERWRITE the first 6*4*9 = 216 points with every face x every corner x
  9 offset pairs (a, b) in {-1, -65536, -3*65536} for an outside low side, {L, L+65535, L+3*65536-1} for an
  outside high side, combined as (a out, b out) at that corner; vu = 1000, vv = -2000 for these.
Parts:
 J2a compile: compile particles_globe.wgsl and create layout="auto" pipelines for ALL entry points: p_demand,
   p_grant, p_apply, p_write, p_move_death, s_local, s_blocks, s_scatter, s_birth, sum_parts, sum_field,
   math_check, cross_check: ONE check "J2a compile" = all 13 pipelines created; on failure report the first
   entry point that failed and the error message.
 J2b cross N=16: cap = 6000 (not a multiple of 256), points(16, 6000, 1); want = gg.cross(EM, f, a, b, vu, vv, L);
   GPU run == want for all 5 outputs (one check; on mismatch report index, the inputs and both outputs).
 J2c cross N=7: same with points(7, 3000, 2).
 J2d 2-D dispatch: CrossRig(16, 6000, pgx=3) (rows of 3 workgroups, gid.y up to 7) with points(16, 6000, 3).
 J2e in range: every GPU output has 0 <= pu, pv < L and face <= 5 (one check over the results J2b-J2d
   kept in a module-level list; if any of them produced no result, FAIL with "no results").
Expected while particles_globe.wgsl is a placeholder: every part fails -> "FAILS: 5".

## 9. Pictures (snap_globe.py)
--view net: 4N wide x 3N tall; middle row left to right f3 | f0 | f1 | f2 (west to east), f4 (north) above f0,
f5 (south) below f0; every face drawn with u to the right and v UP (these placements follow from section 3: the
shared edges line up with no rotation). --view map: equirectangular 4N x 2N px (lon -180..180, lat 90 at the top):
each pixel's direction -> face/square (numpy, float is fine: pictures only). Colours = SNAP2 contrast stretch (1st..99.9th percentile) of amount/area; creatures = white.

## 10. Work plan (each step = one worker job + Claude review; GPU booked per job)
G1 globe_geom.py + T1-T6 -> G2 globe_cpu.py + T7-T9 -> G3 Claude WGSL (xhigh) -> G4 globe_gpu.py + T10-T12 ->
G5 snap_globe.py (first globe pictures) -> G6 budget rerun on the globe (speed at ~255k creatures).
Cost estimate: ~20-<n>% of a weekly limit in total (G3 and reviews are the expensive parts).
