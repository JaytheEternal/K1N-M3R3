# tr1_carry_check.py -- TR1 CARRY check (job TR1-CARRY): terrain off is byte for byte today, the pool
# ledger is exact with the map on, the carry is the same for real and sham maps, and a terrain save
# continues exactly. Prints "TR1 CARRY OK" only if every part passes. Never touches ref_tr1.json.
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

import globe_cpu as gc
import globe_gpu
import savegame
import terrain
import tr1_world

HERE = os.path.dirname(os.path.abspath(__file__))

FAILS = 0


def check(name, ok, reason=""):
    global FAILS
    if ok:
        print("PASS " + name)
    else:
        print("FAIL " + name + (": " + reason if reason else ""))
        FAILS += 1


def first_diff(got, ref):
    for i in range(min(len(got), len(ref))):
        if got[i] != ref[i]:
            return i
    return -1


def run_60(w, tag):
    """60 steps; the reports must equal ref_tr1.json steps, the digest its digest."""
    ref = json.load(open(os.path.join(HERE, "ref_tr1.json")))
    got = [tr1_world.report(w.step()) for _ in range(60)]
    check(tag + " 60 steps == ref steps", got == ref["steps"],
          "first diff at " + str(first_diff(got, ref["steps"])))
    d = tr1_world.digest(tr1_world.snapshot(w))
    check(tag + " digest == ref digest", d == ref["digest"],
          "first diff key " + str(next((k for k in ref["digest"] if d.get(k) != ref["digest"][k]), "?")))


def carry_world(p, geom, K, terr, carry16=32768):
    w = globe_gpu.GpuGlobe(p)
    w.set_terrain(terr, carry16)
    return w


def main():
    p = tr1_world.params()
    w = globe_gpu.GpuGlobe(p)
    geom, K = w.geom, w.K

    # a. OFF: byte for byte today (the map was never present), with today's keys only.
    run_60(w, "a off")
    r = w.step()
    check("a off keeps today's keys only",
          not any(k in r for k in ("sent1", "sent3", "pool1", "pool3")))
    del w

    # b. LEDGER: real, sham and region maps; 500 steps, error 0 and no overflow every step.
    maps = [("real", terrain.build(p, geom, K)),
            ("sham", terrain.build(p, geom, K, sham=True)),
            ("regions", terrain.build(p, geom, K, regions=True))]
    for tag, terr in maps:
        wb = carry_world(p, geom, K, terr, 32768)
        ok_err = True
        ok_ov = False
        sent_any = 0
        sent3_any = 0
        for _ in range(500):
            r = wb.step()
            ok_err = ok_err and r["error"] == 0
            ok_ov = ok_ov or r["overflow"]
            sent_any = sent_any or r["sent1"] > 0
            sent3_any = sent3_any or r["sent3"] > 0
        check("b ledger " + tag + " error 0 every step", ok_err)
        check("b ledger " + tag + " overflow never", not ok_ov)
        check("b ledger " + tag + " sent1 > 0 on some step", sent_any)
        check("b ledger " + tag + " sent3 > 0 on some step", sent3_any)

    # c. SAME TOTAL: a real and a sham world, one step each from the same start, carry16 32768.
    real = terrain.build(p, geom, K)
    sham = terrain.build(p, geom, K, sham=True)
    w1 = carry_world(p, geom, K, real, 32768)
    w2 = carry_world(p, geom, K, sham, 32768)
    r1 = w1.step()
    r2 = w2.step()
    check("c same sent1 real vs sham", r1["sent1"] == r2["sent1"])
    check("c same sent3 real vs sham", r1["sent3"] == r2["sent3"])

    # d. SAVE: a real-map world, 100 steps, save, load, 100 more: exact continue vs 200 unbroken steps.
    path = os.path.join(tempfile.gettempdir(), "kin_tr1_carry.npz")
    wa = carry_world(p, geom, K, real, 32768)
    for _ in range(100):
        wa.step()
    check("d at the save at least one pool above 0", wa.pool1 > 0 or wa.pool3 > 0)
    savegame.save(wa, path)
    wb2, hist = savegame.load(path, "gpu")
    for _ in range(100):
        wb2.step()
    ref200 = carry_world(p, geom, K, real, 32768)
    for _ in range(200):
        ref200.step()
    da = tr1_world.digest(tr1_world.snapshot(wb2))
    db = tr1_world.digest(tr1_world.snapshot(ref200))
    check("d digest equal to 200 unbroken steps", da == db,
          "first diff key " + str(next((k for k in db if da.get(k) != db[k]), "?")))
    check("d pool1 equal", wb2.pool1 == ref200.pool1)
    check("d pool3 equal", wb2.pool3 == ref200.pool3)
    for key in savegame.TERRAIN_KEYS:
        with np.load(path, allow_pickle=False) as z:
            payload = dict((k, z[k]) for k in z.files)
        del payload[key]
        broken = path + ".broken"
        with open(broken, "wb") as fh:
            np.savez(fh, **payload)
        try:
            savegame.load(broken, "gpu")
            check("d incomplete terrain refused (" + key + ")", False)
        except ValueError:
            check("d incomplete terrain refused (" + key + ")", True)
        os.remove(broken)

    # e. REFUSED: carry16 too big, no sink, bp_on 0.
    try:
        carry_world(p, geom, K, real, 65537)
        check("e carry16 65537 refused", False)
    except ValueError:
        check("e carry16 65537 refused", True)
    try:
        bad = dict(real)
        bad["sink"] = np.zeros(p.S, dtype=np.uint32)
        carry_world(p, geom, K, bad, 32768)
        check("e all-zero sink refused", False)
    except ValueError:
        check("e all-zero sink refused", True)
    try:
        carry_world(tr1_world.params(bp_on=0), geom, K, real, 32768)
        check("e bp_on 0 refused", False)
    except ValueError:
        check("e bp_on 0 refused", True)

    # f. the two existing checks, as subprocesses, must still pass.
    for script in ("savegame.py", "tr1_field_check.py"):
        done = subprocess.run([sys.executable, "-B", script], cwd=HERE, capture_output=True, text=True)
        if done.returncode != 0:
            tail = (done.stderr or done.stdout).splitlines()[-15:]
            for line in tail:
                print(line)
            check("f " + script + " exits 0", False)
        else:
            check("f " + script + " exits 0", True)

    print("TR1 CARRY OK" if FAILS == 0 else "TR1 CARRY FAILED (%d)" % FAILS)
    return 0 if FAILS == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
