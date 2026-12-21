import sys
import numpy as np
import forest_ref as fr
import forest_gpu as fg
import globe_geom as gg

FAILS = []

def check(num, name, ok, detail=""):
    if ok:
        print("OK: check" + str(num) + " " + name)
    else:
        print("FAIL: check" + str(num) + " " + name + " " + str(detail))
        FAILS.append(str(num) + " " + name + " " + str(detail))

def same(rig, cover, soil):
    rc, rs = rig.read()
    good = (rc.dtype == np.uint32 and rs.dtype == np.uint32 and
            np.array_equal(rc, cover) and np.array_equal(rs, soil))
    return good, int((rc != cover).sum() + (rs != soil).sum())

def raises(fn):
    try:
        fn()
        return False
    except ValueError:
        return True

def build_rig(nbr, light):
    try:
        return fg.ForestRig(dev, nbr, light)
    except Exception as e:
        return None

dev = fg.make_device()

# ---- shared small world (S = 6) ----
nbr6 = np.array([[1, 2, 3, 4],
                 [0, 2, 3, 5],
                 [0, 1, 4, 5],
                 [0, 1, 2, 5],
                 [0, 2, 3, 5],
                 [1, 2, 3, 4]], np.int64)
light6 = np.array([2000000, 65536, 65536, 65536, 65536, 30000], np.uint32)
kq6 = np.array([8589935, 6014540, 11166902, 8589935, 8589935, 8589935], np.uint64)

# ---- check 1: device ----
dev_ok = dev is not None
rig1 = build_rig(nbr6, light6) if dev_ok else None
check(1, "device", dev_ok and rig1 is not None,
      "dev is None" if not dev_ok else "rig did not build")

# ---- check 2: ValueError rules ----
nbr_bad6 = nbr6.copy()
nbr_bad6[0, 0] = 6
nbr_badneg = nbr6.copy()
nbr_badneg[0, 0] = -1
light_bad = np.zeros(5, np.uint32)
cover_bad = np.array([0, 7, 255, 255, 255, 255], np.uint32)
soil_bad = np.array([65535, 52429, 65537, 52428, 19660, 19661], np.uint32)
kq_bad = np.array([8589935, 6014540, 11166902, 8589935, 8589935, 2**32], np.uint64)
soil_edge = np.array([65536, 52429, 65535, 52428, 19660, 19661], np.uint32)
kq_edge = np.array([8589935, 6014540, 11166902, 8589935, 8589935, 2**32 - 1], np.uint64)

r2 = build_rig(nbr6, light_bad)
r2b = build_rig(nbr6, light6)
v_light = (r2 is None)
v_nbr6 = build_rig(nbr_bad6, light6) is None
v_neg = build_rig(nbr_badneg, light6) is None

up = None
if r2b is not None:
    r2b.upload(np.zeros(6, np.uint32), np.zeros(6, np.uint32), kq6)
    up = r2b
v_cover = up is not None and raises(lambda: up.upload(cover_bad, np.zeros(6, np.uint32), kq6))
v_soil = up is not None and raises(lambda: up.upload(np.zeros(6, np.uint32), soil_bad, kq6))
v_kq = up is not None and raises(lambda: up.upload(np.zeros(6, np.uint32), np.zeros(6, np.uint32), kq_bad))
no_raise = (up is not None) and (not raises(lambda: up.upload(np.zeros(6, np.uint32), soil_edge, kq_edge))) and (not raises(lambda: up.upload(np.zeros(6, np.uint32), np.zeros(6, np.uint32), kq_edge)))

ok2 = v_light and v_nbr6 and v_neg and v_cover and v_soil and v_kq and no_raise
check(2, "value errors", ok2,
      "light5=" + str(v_light) + " nbr6=" + str(v_nbr6) + " neg=" + str(v_neg) +
      " cover7=" + str(v_cover) + " soil=" + str(v_soil) +
      " kq=" + str(v_kq) + " edgeok=" + str(no_raise))

# ---- check 3: upload then read, no tick ----
c3 = np.array([0, 255, 255, 0, 255, 255], np.uint32)
s3 = np.array([65535, 52429, 60000, 1, 19660, 19661], np.uint32)
k3 = kq6.copy()
rig3a = fg.ForestRig(dev, nbr6, light6)
rig3a.upload(c3, s3, k3)
g3, n3 = same(rig3a, c3, s3)
check(3, "upload read no tick", g3, "differing=" + str(n3))

# ---- check 4: hand world, one tick ----
w4 = [("a", np.array([0, 255, 255, 255, 0, 255], np.uint32), np.array([65535, 52429, 60000, 52428, 19660, 19661], np.uint32)),
      ("b", np.array([0, 0, 0, 0, 0, 0], np.uint32), np.array([65536, 52429, 52428, 0, 65535, 60000], np.uint32)),
      ("c", np.array([255, 255, 255, 255, 255, 255], np.uint32), np.array([0, 19660, 19661, 65536, 1, 30000], np.uint32))]
ok4 = True
det4 = ""
for tag, cov, soi in w4:
    rig4 = fg.ForestRig(dev, nbr6, light6)
    rig4.upload(cov, soi, kq6)
    ec, es = fr.tick(cov, soi, light6, kq6, nbr6, 3, 11)
    rig4.tick(3, 11)
    g, n = same(rig4, ec, es)
    if not g:
        ok4 = False
        det4 = det4 + tag + ":diff=" + str(n) + " "
check(4, "one tick hand world", ok4, det4)

# ---- check 5: random world S = 3000, 50 ticks ----
S5 = 3000
rng = np.random.default_rng(8)
nbr5 = rng.integers(0, S5, size=(S5, 4))
cover5 = np.where(rng.random(S5) < 0.5, 255, 0).astype(np.uint32)
soil5 = rng.integers(0, 65537, S5).astype(np.uint32)
light5 = rng.integers(30000, 100000, S5).astype(np.uint32)
kq5 = fr.init_state(6, S5)[2]

rig5 = fg.ForestRig(dev, nbr5, light5)
rig5.upload(cover5, soil5, kq5)
cur5 = [cover5.copy(), soil5.copy()]
ok5 = True
det5 = ""
b = d = kf = kb = 0
for t in range(50):
    prev = cur5[0]
    rig5.tick(6, t)
    ec, es = fr.tick(cur5[0], cur5[1], light5, kq5, nbr5, 6, t)
    g, n = same(rig5, ec, es)
    if not g:
        ok5 = False
        det5 = "tick " + str(t) + " differing=" + str(n)
        break
    b = b + int(((prev == 0) & (ec == 255)).sum())
    d = d + int(((prev == 255) & (ec == 0)).sum())
    kf = kf + int(((prev == 255) & (ec == 255)).sum())
    kb = kb + int(((prev == 0) & (ec == 0)).sum())
    cur5 = [ec, es]
counts_ok = (b >= 1 and d >= 1 and kf >= 1 and kb >= 1)
ok5 = ok5 and counts_ok
det5b = det5 + " births=" + str(b) + " deaths=" + str(d) + " keptforest=" + str(kf) + " keptbare=" + str(kb)
check(5, "random world 50 ticks", ok5, det5b)

# ---- check 6: globe ----
geom = gg.build_geom(32)
S = geom["S"]
nbr_g = geom["nbr"].astype(np.int64).reshape(S, 4)
light_g = fr.light16(geom["centre"])
gc6, gs6, gk6 = fr.init_state(1, S)
rig6 = fg.ForestRig(dev, nbr_g, light_g)
rig6.upload(gc6, gs6, gk6)
cur6 = [gc6.copy(), gs6.copy()]
ok6 = True
det6 = ""
for t in range(1000):
    rig6.tick(1, t)
    ec, es = fr.tick(cur6[0], cur6[1], light_g, gk6, nbr_g, 1, t)
    cur6 = [ec, es]
    if t in (0, 9, 99, 999):
        g, n = same(rig6, cur6[0], cur6[1])
        if not g:
            ok6 = False
            det6 = det6 + "t" + str(t) + ":diff=" + str(n) + " "
check(6, "globe 1000 ticks", ok6, det6 if det6 else "mismatch at t 0, 9, 99 or 999")

# ---- check 7: run ----
gc7, gs7, gk7 = fr.init_state(1, S)
rig7 = fg.ForestRig(dev, nbr_g, light_g)
rig7.upload(gc7, gs7, gk7)
rig7.run(1, 5, 20)
ref7 = fr.init_state(1, S)
for t in range(5, 25):
    ref7 = fr.tick(ref7[0], ref7[1], light_g, gk7, nbr_g, 1, t)
g7, n7 = same(rig7, ref7[0], ref7[1])

rig7b = fg.ForestRig(dev, nbr_g, light_g)
rig7b.upload(*fr.init_state(1, S))
rig7b.run(1, 6, 20)
rcb, rsb = rig7b.read()
diffb = int((rcb != rig7.read()[0]).sum())

rig7c = fg.ForestRig(dev, nbr_g, light_g)
rig7c.upload(*fr.init_state(1, S))
rig7c.run(2, 5, 20)
dcc = int((rig7c.read()[0] != rig7.read()[0]).sum())
ok7 = g7 and diffb > 0 and dcc > 0
check(7, "run 20 ticks", ok7, "runmatch=" + str(g7) + " ndiff=" + str(n7) +
      " diffseedt=" + str(diffb) + " diffseed2=" + str(dcc))

# ---- check 8: independent rigs ----
rigA = fg.ForestRig(dev, nbr_g, light_g)
rigA.upload(*fr.init_state(1, S))
rigB = fg.ForestRig(dev, nbr_g, light_g)
upB = fr.init_state(2, S)
rigB.upload(*upB)
refA = fr.init_state(1, S)
for t in range(10):
    rigA.tick(1, t)
    refA = fr.tick(refA[0], refA[1], light_g, gk6, nbr_g, 1, t)
ga, na = same(rigA, refA[0], refA[1])
gb, nb = same(rigB, upB[0], upB[1])
check(8, "independent rigs", ga and gb,
      "A match=" + str(ga) + " diff=" + str(na) + " B match=" + str(gb) + " diff=" + str(nb))

# ---- check 9: knife edge ----
import field_cpu as fc
S9 = 4000
rng9 = np.random.default_rng(9)
nbr9 = rng9.integers(0, S9, size=(S9, 4))
cover9 = np.where(rng9.random(S9) < 0.5, 255, 0).astype(np.uint32)
soil9 = rng9.integers(52429, 65537, S9).astype(np.uint32)
light9 = np.full(S9, 65536, np.uint32)
kq9 = fr.init_state(5, S9)[2]
tk9 = int(fr.tick_key(5, 0))
r9 = [int(fc.pcg(np.array([sq ^ tk9], dtype=np.uint64))[0]) for sq in range(S9)]

for sq in range(S9):
    if cover9[sq] == 255:
        if sq % 3 == 0:
            soil9[sq] = 19661
        elif sq % 3 == 1:
            soil9[sq] = 19660
for sq in range(S9):
    if cover9[sq] == 0:
        if sq % 5 == 0:
            soil9[sq] = 52429
            light9[sq] = np.uint32(4000000)
        elif sq % 5 == 1:
            soil9[sq] = 52428
            light9[sq] = np.uint32(4000000)

def pgrow_at(sq, L):
    lv = light9.copy()
    lv[sq] = np.uint32(L)
    pair = fr.probabilities(cover9, soil9, lv, nbr9)
    return pair[0][sq]

knife = {}
for sq in range(S9):
    if cover9[sq] == 0 and sq % 5 in (2, 3, 4):
        hasf = any(int(cover9[nbr9[sq, d]]) == 255 for d in range(4))
        if hasf and pgrow_at(sq, 4000000) > r9[sq]:
            lo = 1
            hi = 4000000
            while lo < hi:
                mid = (lo + hi) // 2
                if pgrow_at(sq, mid) > r9[sq]:
                    hi = mid
                else:
                    lo = mid + 1
            L1 = lo
            knife[sq] = L1
            if sq % 5 == 2:
                light9[sq] = np.uint32(L1)
            elif sq % 5 == 3:
                light9[sq] = np.uint32(L1 - 1)

rig9 = fg.ForestRig(dev, nbr9, light9)
rig9.upload(cover9, soil9, kq9)
rig9.tick(5, 0)
want9 = fr.tick(cover9, soil9, light9, kq9, nbr9, 5, 0)
g9, n9 = same(rig9, *want9)

k2 = [sq for sq in knife if sq % 5 == 2]
k3 = [sq for sq in knife if sq % 5 == 3]
c2 = sum(1 for sq in k2 if want9[0][sq] == 255)
c3 = sum(1 for sq in k3 if want9[0][sq] == 0)
d19660 = [sq for sq in range(S9) if cover9[sq] == 255 and sq % 3 == 1 and soil9[sq] == 19660]
died = sum(1 for sq in d19660 if want9[0][sq] == 0)
s52429 = [sq for sq in range(S9) if cover9[sq] == 0 and sq % 5 == 0 and soil9[sq] == 52429]
bornb = sum(1 for sq in s52429 if want9[0][sq] == 255)
deg9 = (c2 >= 20 and c3 >= 20 and died >= 5 and bornb >= 5)
ok9 = g9 and deg9
det9 = ("match=" + str(g9) + " diff=" + str(n9) +
        " born2=" + str(c2) + " of" + str(len(k2)) +
        " notborn3=" + str(c3) + " of" + str(len(k3)) +
        " died19660=" + str(died) + " of" + str(len(d19660)) +
        " born52429=" + str(bornb) + " of" + str(len(s52429)))
check(9, "knife edge", ok9, det9)

if FAILS:
    print("FAILED " + str(len(FAILS)))
    for f in FAILS:
        print("  " + f)
    sys.exit(1)
print("FB PROOF OK")
