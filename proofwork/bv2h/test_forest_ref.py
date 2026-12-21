import math
import sys
import numpy as np

import field_cpu as fc
import globe_geom as gg
import forest_ref as fr

FAILURES = []

A16 = 5243
B32 = 4295
S_GROW16 = 52429
S_DIE16 = 19661
P_DIE32 = 85899346
U32 = 10737418
K32 = 8589935
DIS16 = 19661
SEEDS = 12
COVER = 255
TICK_STEPS = 43


def P(v):
    return int(fc.pcg(np.array([v], dtype=np.uint64))[0])


def check(num, name, ok, detail=""):
    if ok:
        print("OK: check" + str(num) + " " + name)
    else:
        print("FAIL: check" + str(num) + " " + name + " " + detail)
        FAILURES.append(name)


def exp_prob(cover, soil, light16, nbr, sq):
    so = int(soil[sq])
    li = int(light16[sq])
    n = 0
    for d in range(4):
        if int(cover[int(nbr[sq, d])]) == 255:
            n += 1
    a = (A16 * so * li) >> 16
    p_spread = (a * n * n) >> 4
    s2 = (so * so) >> 16
    s4 = (s2 * s2) >> 16
    p_sprout = (B32 * s4) >> 16
    pg = min(p_spread + p_sprout, 0xFFFFFFFF)
    if so < S_GROW16:
        pg = 0
    pd = P_DIE32 if so < S_DIE16 else 0
    return (pg, pd)


names = [("TICK_STEPS", TICK_STEPS), ("A16", A16), ("B32", B32),
         ("S_GROW16", S_GROW16), ("S_DIE16", S_DIE16), ("P_DIE32", P_DIE32),
         ("U32", U32), ("K32", K32), ("DIS16", DIS16), ("SEEDS", SEEDS),
         ("COVER", COVER)]
bad = []
for nm, want in names:
    got = getattr(fr, nm, None)
    if got is None or int(got) != want:
        bad.append(nm + " got " + str(got))
check(1, "constants", len(bad) == 0, "mismatch: " + ", ".join(bad))

h = [int(fr.fseed(7)) == P(7 ^ 0xF0E57),
     int(fr.init_key(7, 2)) == P(int(fr.fseed(7)) ^ 0x80000002),
     int(fr.init_key(9, 3)) == P(int(fr.fseed(9)) ^ 0x80000003),
     int(fr.tick_key(7, 5)) == P(int(fr.fseed(7)) ^ 5),
     int(fr.tick_key(7, 1000)) == P(int(fr.fseed(7)) ^ 1000)]
check(2, "hashes", all(h), "failed index: " + str([i for i, v in enumerate(h) if not v]))

# ---- check 3: init_state
cover3, soil3, kq3 = fr.init_state(3, 500)
dt_ok = (cover3.dtype == np.uint32 and soil3.dtype == np.uint32
         and kq3.dtype == np.uint64)
shp_ok = (cover3.shape == (500,) and soil3.shape == (500,) and kq3.shape == (500,))
det3 = ["dtypes " + str([str(cover3.dtype), str(soil3.dtype), str(kq3.dtype)]),
        "shapes " + str([cover3.shape, soil3.shape, kq3.shape])]
soil_ok = True
first_soil = -1
for sq in range(500):
    if int(soil3[sq]) != int(P(sq ^ int(fr.init_key(3, 1))) >> 16):
        soil_ok = False
        if first_soil < 0:
            first_soil = sq
det3.append("soil mismatch first at " + str(first_soil))

hh = [P(sq ^ int(fr.init_key(3, 2))) for sq in range(500)]
want12 = sorted(range(500), key=lambda s: (hh[s], s))[:12]
covset = set(sq for sq in range(500) if int(cover3[sq]) == 255)
wantset = set(want12)
if covset != wantset:
    det3.append("cover set differs; extra " + str(sorted(covset - wantset))
                + " missing " + str(sorted(wantset - covset)))
vals_ok = all(int(v) in (0, 255) for v in cover3)
det3.append("cover values must be 0 or 255")
if not vals_ok:
    det3.append("other values present")

cv5, sv5, kv5 = fr.init_state(3, 500, seeds=5)
five = set(sq for sq in range(500) if int(cv5[sq]) == 255)
if five != set(want12[:5]):
    det3.append("seeds=5 set differs")
check(3, "init", dt_ok and shp_ok and soil_ok and vals_ok and covset == wantset
      and five == set(want12[:5]), " | ".join(det3))

xkq = []
neg = 0
pos = 0
firstx = -1
for sq in range(500):
    x = 2 * (int(P(sq ^ int(fr.init_key(3, 3))) >> 16)) - 65535
    if x < 0:
        neg += 1
    if x > 0:
        pos += 1
    if int(kq3[sq]) != K32 + ((K32 * DIS16 * x) >> 32):
        xkq.append(sq)
    if len(xkq) < 1 and firstx < 0:
        firstx = sq
check(3, "kq32", len(xkq) == 0 and neg > 0 and pos > 0,
      "first bad " + str(firstx) + " bad count " + str(len(xkq))
      + " neg " + str(neg) + " pos " + str(pos))

# ---- check 4: light16
centre = np.array([[1, 0, 0], [0, 0, 2], [0, 3, 0], [1, 0, 1],
                   [-2, 1, -2]], dtype=np.float64)
cosl = []
for i in range(centre.shape[0]):
    x, y, z = centre[i][0], centre[i][1], centre[i][2]
    norm = math.sqrt(x * x + y * y + z * z)
    cz = z / norm
    cosl.append(math.sqrt(max(0.0, 1.0 - cz * cz)))
mean = sum(cosl) / len(cosl)
want4 = [round(c / mean * 65536) for c in cosl]
L4 = fr.light16(centre)
det4 = ["dtype " + str(L4.dtype)]
L4ok = L4.dtype == np.uint32
if not L4ok or L4.shape != (5,):
    det4.append("shape " + str(L4.shape))
else:
    got4 = [int(v) for v in L4]
    if got4 != want4:
        det4.append("got " + str(got4) + " want " + str(want4))
L4b = fr.light16(centre * 5.0)
if [int(v) for v in L4b] != want4 or L4b.dtype != np.uint32:
    det4.append("scaled got " + str([int(v) for v in L4b]) + " dtype " + str(L4b.dtype))
check(4, "light", L4ok and [int(v) for v in L4] == want4
      and [int(v) for v in L4b] == want4, " | ".join(det4))

# ---- check 5: probabilities, hand world
nbr5 = np.array([[1, 2, 3, 4], [0, 2, 3, 5], [0, 1, 4, 5],
                 [0, 1, 2, 5], [0, 2, 3, 5], [1, 2, 3, 4]], np.int64)
cover5 = np.array([0, 255, 255, 255, 7, 255], np.uint32)
soil5 = np.array([65535, 52429, 60000, 52428, 19660, 19661], np.uint32)
light5 = np.array([2000000, 65536, 65536, 65536, 65536, 30000], np.uint32)
pg5, pd5 = fr.probabilities(cover5, soil5, light5, nbr5)
det5 = ["pg dtype " + str(pg5.dtype), "pd dtype " + str(pd5.dtype)]
ok5 = pg5.dtype == np.uint64 and pd5.dtype == np.uint64
for sq in range(6):
    got = (int(pg5[sq]), int(pd5[sq]))
    want = exp_prob(cover5, soil5, light5, nbr5, sq)
    if got != want:
        ok5 = False
        det5.append("sq " + str(sq) + " got " + str(got) + " want " + str(want))
if int(pg5[0]) != 0xFFFFFFFF:
    ok5 = False
    det5.append("pg0 " + str(int(pg5[0])))
for i, w in ((3, 0), (4, 0)):
    if int(pg5[i]) != w:
        ok5 = False
        det5.append("pg" + str(i) + " " + str(int(pg5[i])))
for i in (1, 2):
    if not int(pg5[i]) > 0:
        ok5 = False
        det5.append("pg" + str(i) + " not > 0: " + str(int(pg5[i])))
if int(pd5[4]) != 85899346:
    ok5 = False
    det5.append("pd4 " + str(int(pd5[4])))
if int(pd5[5]) != 0:
    ok5 = False
    det5.append("pd5 " + str(int(pd5[5])))
if int(pd5[0]) != 0:
    ok5 = False
    det5.append("pd0 " + str(int(pd5[0])))
check(5, "probabilities", ok5, " | ".join(det5))
print("pg5 " + str([int(v) for v in pg5]) + " pd5 " + str([int(v) for v in pd5]))


# ---- check 6: one tick, random world
def build_world(S, seed_init):
    rng = np.random.default_rng(5)
    nbr = rng.integers(0, S, size=(S, 4))
    cover = np.where(rng.random(S) < 0.5, 255, 0).astype(np.uint32)
    soil = rng.integers(0, 65537, S).astype(np.uint32)
    soil[0] = 65536
    soil[1] = 0
    light = rng.integers(30000, 100000, S).astype(np.uint32)
    kq = fr.init_state(seed_init, S)[2]
    return nbr, cover, soil, light, kq


S6 = 3000
nbr6, cover6, soil6, light6, kq6 = build_world(S6, 4)
c6 = np.array(cover6)
s6 = np.array(soil6)
nc6, ns6 = fr.tick(cover6, soil6, light6, kq6, nbr6, 4, 17)
key6 = int(fr.tick_key(4, 17))
det6 = ["nc dtype " + str(nc6.dtype), "ns dtype " + str(ns6.dtype)]
unchanged = np.array_equal(cover6, c6) and np.array_equal(soil6, s6)
if not unchanged:
    det6.append("inputs modified")
born_n = 0
died_n = 0
keptf = 0
keptb = 0
bad6 = []
first6 = -1
for sq in range(S6):
    oc = int(c6[sq])
    os = int(s6[sq])
    r = P(sq ^ key6)
    g, d = exp_prob(c6, s6, light6, nbr6, sq)
    born = oc == 0 and r < g
    died = oc == 255 and r < d
    if born:
        born_n += 1
    if died:
        died_n += 1
    if oc == 255 and not died:
        keptf += 1
    if oc == 0 and not born:
        keptb += 1
    nsoil = os - ((U32 * os) >> 32) if oc == 255 else os + ((int(kq6[sq]) * (65536 - os)) >> 32)
    ncover = 255 if (oc == 255 and not died) or born else 0
    if int(nc6[sq]) != ncover or int(ns6[sq]) != nsoil:
        bad6.append(sq)
        if first6 < 0:
            first6 = sq
if len(bad6):
    det6.append(str(len(bad6)) + " mismatches first at " + str(first6))
det6.append("born " + str(born_n) + " died " + str(died_n)
            + " keptF " + str(keptf) + " keptB " + str(keptb))
ok6 = unchanged and nc6.dtype == np.uint32 and ns6.dtype == np.uint32 and len(bad6) == 0
ok6 = ok6 and born_n >= 5 and died_n >= 3 and keptf >= 5 and keptb >= 5
check(6, "one_tick", ok6, " | ".join(det6))

# ---- check 7: run vs hand ticks
c1, s1, sh = fr.run(cover6, soil6, light6, kq6, nbr6, 4, 9, 5)
hc = np.array(cover6)
hs = np.array(soil6)
hsh = []
det7 = []
for t in range(9, 14):
    hc, hs = fr.tick(hc, hs, light6, kq6, nbr6, 4, t)
    hsh.append(float((hc == 255).mean()))
ok7 = np.array_equal(c1, hc) and np.array_equal(s1, hs)
if not np.array_equal(c1, hc):
    det7.append("cover differs, diffs " + str(int((c1 != hc).sum())))
if not np.array_equal(s1, hs):
    det7.append("soil differs, diffs " + str(int((s1 != hs).sum())))
if not isinstance(sh, list):
    ok7 = False
    det7.append("shares type " + str(type(sh)))
elif len(sh) != 5:
    ok7 = False
    det7.append("shares len " + str(len(sh)))
else:
    for i in range(5):
        if sh[i] != hsh[i]:
            ok7 = False
            det7.append("share " + str(i) + " " + str(sh[i]) + " vs " + str(hsh[i]))
c2, s2, sh2 = fr.run(cover6, soil6, light6, kq6, nbr6, 4, 10, 5)
if np.array_equal(c2, c1):
    ok7 = False
    det7.append("run t0=10 gives same cover")
check(7, "run", ok7, " | ".join(det7) + " hand shares " + str(hsh))

# ---- check 8: globe behaviour
geom = gg.build_geom(32)
S8 = int(geom["S"])
nbr8 = geom["nbr"].astype(np.int64).reshape(S8, 4)
L8 = fr.light16(geom["centre"])
cov8, soil8, kq8 = fr.init_state(1, S8)
ep8 = np.zeros(S8, dtype=np.int64)
ep8 = np.where(cov8 == 255, 1, 0).astype(np.int64)
shares8 = []
viol_soil = 0
viol_val = 0
firstv = -1
cur = np.array(cov8)
cursoil = np.array(soil8)
for t in range(6000):
    nxt_c, nxt_s = fr.tick(cur, cursoil, L8, kq8, nbr8, 1, t)
    newf = (nxt_c == 255) & (cur != 255)
    ep8 += newf.astype(np.int64)
    if int(nxt_s.max()) > 65536:
        viol_soil += 1
        if firstv < 0:
            firstv = t
    if not ((nxt_c == 0) | (nxt_c == 255)).all():
        viol_val += 1
    cur = np.array(nxt_c)
    cursoil = np.array(nxt_s)
    if t >= 3000:
        shares8.append(float((nxt_c == 255).mean()))
ok8 = viol_soil == 0 and viol_val == 0
det8 = ["S " + str(S8), "soil violations " + str(viol_soil) + " first " + str(firstv),
        "value violations " + str(viol_val)]
mn = min(shares8)
mx = max(shares8)
mean_ep = float((ep8 >= 2).mean())
if not (mn >= 0.05 and mx <= 0.60):
    ok8 = False
    det8.append("share range " + str(mn) + ".." + str(mx))
if mean_ep < 0.20:
    ok8 = False
    det8.append("mean episodes " + str(mean_ep))
print("check8 shares min " + str(mn) + " max " + str(mx) + " mean(ep>=2) " + str(mean_ep))
check(8, "globe", ok8, " | ".join(det8))

# ---- check 9: repeat
cA, sA, shA = fr.run(*fr.init_state(1, S8)[:2], L8, kq8, nbr8, 1, 0, 200)
cB, sB, shB = fr.run(*fr.init_state(1, S8)[:2], L8, kq8, nbr8, 1, 0, 200)
ok9 = np.array_equal(cA, cB) and np.array_equal(sA, sB)
if not ok9:
    det9 = ["repeat cover diffs " + str(int((cA != cB).sum()))
            + " soil diffs " + str(int((sA != sB).sum()))]
else:
    det9 = ["repeat deterministic"]
cov2, soil2, kq2 = fr.init_state(2, S8)
cC, sC, shC = fr.run(*fr.init_state(2, S8)[:2], L8, kq2, nbr8, 2, 0, 200)
if np.array_equal(cC, cA):
    ok9 = False
    det9.append("seed 2 gave same cover")
check(9, "repeat", ok9, " | ".join(det9))

# ---- summary
if len(FAILURES):
    print("FAILED " + str(len(FAILURES)))
    sys.exit(1)
print("FA PROOF OK")
