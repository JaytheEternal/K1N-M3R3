# tr1_field_check.py -- TR1 FIELD check (job TR1-FIELD): the per-square map, on and off,
# against ref_tr1.json, a plain numpy sun pass, the forest energy rule and the dark hook.
# Prints "TR1 FIELD OK" only if every part passes. Never touches ref_tr1.json.
import json
import os
import subprocess
import sys

import numpy as np

import globe_cpu as gc
import globe_gpu
import terrain
import tr1_world

HERE = os.path.dirname(os.path.abspath(__file__))
U32MAX = np.uint64(0xFFFFFFFF)

FAILS = 0


def check(name, ok, reason=""):
    global FAILS
    if ok:
        print("PASS " + name)
    else:
        print("FAIL " + name + (": " + reason if reason else ""))
        FAILS += 1


def read_field(fld, index):
    raw = fld.device.queue.read_buffer(fld.fields[index])
    return np.frombuffer(raw, np.uint32).reshape(fld.p.F, fld.p.S).copy()


def run_60(w, tag):
    """60 steps; the reports must equal ref_tr1.json steps, the digest its digest."""
    ref = json.load(open(os.path.join(HERE, "ref_tr1.json")))
    got = [tr1_world.report(w.step()) for _ in range(60)]
    check(tag + " 60 steps == ref steps", got == ref["steps"],
          "first diff at " + str(next((i for i in range(60) if got[i] != ref["steps"][i]), -1)))
    d = tr1_world.digest(tr1_world.snapshot(w))
    check(tag + " digest == ref digest", d == ref["digest"],
          "first diff key " + str(next((k for k in ref["digest"] if d.get(k) != ref["digest"][k]), "?")))


def main():
    p = tr1_world.params()

    # a. OFF: byte for byte today (ref_tr1.json was made with the map never present).
    w = globe_gpu.GpuGlobe(p)
    geom, K = w.geom, w.K
    run_60(w, "a off")

    # b. FLAT: the flat map (split = sun_split16, sink 1, kind 0) must also be today's bits.
    w2 = globe_gpu.GpuGlobe(p)
    fl = terrain.flat(p)
    w2.fld.set_terrain(terrain.pack(fl["split"], fl["sink"], fl["kind"]))
    run_60(w2, "b flat")

    # c. ONE PASS against numpy on the rig alone: sun + map adds, for t = 100 and t = 2500.
    w3 = globe_gpu.GpuGlobe(p)
    w3.fld.forest = None   # only the sun pass is compared
    rng = np.random.default_rng(5)
    base = rng.integers(0, 2 ** 24, (p.F, p.S)).astype(np.uint32)
    m = terrain.build(p, geom, K, regions=True)
    w3.set_light_mult(m["light"])
    w3.fld.set_terrain(terrain.pack(m["split"], m["sink"], m["kind"]))
    mword = terrain.pack(m["split"], m["sink"], m["kind"]).astype(np.uint64)
    sink = (mword >> np.uint64(17)) & np.uint64(1)
    split = m["split"].astype(np.uint64)
    mult = m["light"].astype(np.uint64)
    for t in (100, 2500):
        w3.fld.set_field(base)
        G = w3.fld.step(t, K, 12345, 777)
        got = read_field(w3.fld, 1 - w3.fld.cur)   # the buffer the sun pass wrote, before diffuse
        light = gc.sun_light(p, geom, K, gc.sun_vector(p, t))
        l2 = (light * mult) >> np.uint64(16)
        part = (l2 * split) >> np.uint64(16)
        b64 = base.astype(np.uint64)
        exp = np.stack([
            (b64[0] + l2 - part) & U32MAX,
            (b64[1] + sink * np.uint64(12345)) & U32MAX,
            (b64[2] + part) & U32MAX,
            (b64[3] + sink * np.uint64(777)) & U32MAX,
        ], axis=0).astype(np.uint32)
        if not np.array_equal(got, exp):
            i = int(np.argmax(got != exp))
            check("c numpy t=" + str(t), False,
                  "first diff c=%d sq=%d got=%d want=%d" % (i // p.S, i % p.S, got.flat[i], exp.flat[i]))
        else:
            check("c numpy t=" + str(t), True)
        check("c sunin t=" + str(t), G["sunin"] == int(l2.sum()),
              "sunin %d != light sum %d" % (G["sunin"], int(l2.sum())))
        check("c overflow t=" + str(t), not G["overflow"])

    # d. FOREST: a regions-map world, 200 steps, then one energy pass.
    w4 = globe_gpu.GpuGlobe(p)
    w4.fld.set_terrain(terrain.pack(m["split"], m["sink"], m["kind"]))
    w4.set_light_mult(m["light"])
    for _ in range(200):
        w4.step()
    cov, _soil = w4.forest.cover_soil()
    has = bool(((m["kind"] == 0) & (m["split"] == 0) & (cov == 255)).any())
    check("d kind 0, split 0, cover 255 exists", has)
    before = w4.fld.get_field()
    w4.forest.energy_step(w4.fld.cur)
    after = w4.fld.get_field()
    zero = m["split"] == 0
    full = m["split"] == 65536
    check("d ch2 unchanged where split 0", np.array_equal(after[2][zero], before[2][zero]),
          "n diff " + str(int((after[2][zero] != before[2][zero]).sum())))
    check("d ch0 unchanged where split 65536", np.array_equal(after[0][full], before[0][full]),
          "n diff " + str(int((after[0][full] != before[0][full]).sum())))

    # e. set_dark: 0 under the mask, today's values elsewhere; None restores all.
    mask = rng.random(p.S) < 0.25
    w4.forest.set_dark(mask)
    light = np.frombuffer(w4.forest.device.queue.read_buffer(w4.forest.rig.light), np.uint32).copy()
    exp = np.where(mask, np.uint32(0), w4.forest.light16)
    check("e set_dark(mask)", np.array_equal(light, exp),
          "n diff " + str(int((light != exp).sum())))
    w4.forest.set_dark(None)
    light = np.frombuffer(w4.forest.device.queue.read_buffer(w4.forest.rig.light), np.uint32).copy()
    check("e set_dark(None)", np.array_equal(light, w4.forest.light16),
          "n diff " + str(int((light != w4.forest.light16).sum())))

    # f. the other suites, each as its own subprocess.
    for script in ("forest_world.py --selftest", "forest_gpu.py --selftest", "test_field_globe.py"):
        args = [sys.executable, "-B"] + script.split()
        cp = subprocess.run(args, cwd=HERE, capture_output=True, text=True)
        if cp.returncode != 0:
            tail = (cp.stdout + cp.stderr).strip().splitlines()[-15:]
            check("f " + script, False, "exit %d\n%s" % (cp.returncode, "\n".join(tail)))
        else:
            check("f " + script, True)

    print("TR1 FIELD OK" if FAILS == 0 else "TR1 FIELD FAIL: %d" % FAILS)
    sys.exit(0 if FAILS == 0 else 1)


if __name__ == "__main__":
    main()