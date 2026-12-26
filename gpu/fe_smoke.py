# fe_smoke.py -- smoke test for spec FE-a (job FE-A): forest state in save files.
import hashlib
import os
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np

import globe_cpu as gc
import globe_gpu as gg
import savegame

BASE = dict(N=16, F=4, n0=200, capacity=800, seed=3)
FOREST = dict(forests=1, forest_share=0.5, forest_spinup=1.0)
PATH = os.path.join(tempfile.gettempdir(), "fe_smoke.kin")


def params(**kw):
    return gc.GlobeParams(**dict(BASE, **kw))


def make_world(**kw):
    w = gg.GpuGlobe(params(**kw))
    w.reset()
    return w


def run_to(w, n):
    while w.t < n:
        w.step()


def fingerprint(w):
    h = hashlib.md5()
    h.update(np.ascontiguousarray(w.get_field()).tobytes())
    h.update(np.ascontiguousarray(w.get_parts()).tobytes())
    if w.chem_on:
        h.update(np.ascontiguousarray(w.genome()).tobytes())
    return h.hexdigest()


def state(w):
    cover, soil = w.forest.cover_soil()
    return (w.get_field(), w.get_parts(), w.forest.get_store(), cover, soil, w.forest.tick_no)


def eq_state(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if i == 5:
            if x != y:
                return ["tick_no"]
        elif not np.array_equal(x, y):
            return ["field", "parts", "store", "cover", "soil"][i]
    return []


def check_1():
    cases = [(dict(), "13dad52322219492c9e0f2dfd0aa0584"),
             (dict(chem_k=1024), "ebcb316daeca9807d79d1088c4ce62df"),
             (dict(**FOREST), "0cb27a72523b28d76f2df0a7dd55a1ab"),
             (dict(tox_on=1, tox_hz16=2048, tox_mk16=65536, tox_tc16=16384),
              "13b9c9b575e8aeb1dcd56903382da3dd")]
    ok = True
    for kw, want in cases:
        w = make_world(**kw)
        run_to(w, 100)
        got = fingerprint(w)
        if got != want:
            ok = False
            print(f"FAIL check_1 {kw}: got {got}, want {want}")
        else:
            print(f"ok   check_1 {list(kw)} {got}")
    return ok, ""


def check_2():
    ok = True
    detail = ""
    for A in (430, 451):
        ref = make_world(**FOREST)
        run_to(ref, A)
        savegame.save(ref, PATH)
        b, _ = savegame.load(PATH, "gpu")
        if b.t != A or b._total != ref._total:
            ok = False
            detail += f"A={A}: after load t={b.t} want {A}, total {b._total} want {ref._total}; "
            continue
        run_to(ref, A + 129)
        run_to(b, A + 129)
        bad = eq_state(state(b), state(ref))
        if bad:
            ok = False
            detail += f"A={A}: differs in {bad}; "
        else:
            print(f"ok   check_2 A={A} exact continue")
    return ok, detail


def check_3():
    ref = make_world(**FOREST)
    run_to(ref, 430)
    c = make_world(**FOREST)
    c.set_field(ref.get_field())
    c.set_parts(ref.get_parts())
    c.t = 430
    run_to(ref, 559)
    run_to(c, 559)
    if np.array_equal(c.get_field(), ref.get_field()) and np.array_equal(
            c.forest.get_store(), ref.forest.get_store()):
        return False, "no forest restore changed nothing: the test cannot fail"
    return True, ""


def check_4():
    w = make_world()
    run_to(w, 30)
    savegame.save(w, PATH)
    with np.load(PATH) as z:
        if any(k in z.files for k in savegame.FOREST_KEYS):
            return False, "a plain save holds forest keys"
    if savegame._selftest() != 0:
        return False, "savegame._selftest() failed"
    return True, ""


def check_5():
    ok = True
    detail = ""
    FPATH = os.path.join(tempfile.gettempdir(), "fe_forest.kin")
    PPATH = os.path.join(tempfile.gettempdir(), "fe_plain.kin")
    BAD = os.path.join(tempfile.gettempdir(), "fe_bad.kin")
    fw = make_world(**FOREST)
    run_to(fw, 50)
    savegame.save(fw, FPATH)
    pw = make_world()
    run_to(pw, 30)
    savegame.save(pw, PPATH)
    cases = [
        ("a", lambda d: [d.pop(k) for k in ("fcover", "fsoil", "fstore", "ftick")]),
        ("b", lambda d: d.update(fcover=d["fcover"][:-1])),
        ("c", lambda d: d.update(fcover=np.zeros(params().S, np.uint32))),
    ]
    for name, mutate in cases:
        with np.load(PPATH if name == "c" else FPATH) as z:
            d = dict(z)
        mutate(d)
        with open(BAD, "wb") as fh:
            np.savez_compressed(fh, **d)
        try:
            savegame.load(BAD, "gpu")
            ok = False
            detail += f"case {name} was accepted; "
        except ValueError:
            print(f"ok   check_5 case {name} refused")
    try:
        savegame.load(FPATH, "cpu")
        ok = False
        detail += "case d (cpu with forests) was accepted; "
    except ValueError:
        print("ok   check_5 case d refused")
    z = np.zeros(params().S, np.uint32)
    try:
        make_world().set_forest_state(z, z, z, 0)
        ok = False
        detail += "case e was accepted; "
    except ValueError:
        print("ok   check_5 case e refused")
    return ok, detail


def main():
    results = [("check_1 known fingerprints", check_1()),
               ("check_2 exact continue", check_2()),
               ("check_3 the check can fail", check_3()),
               ("check_4 forests off unchanged", check_4()),
               ("check_5 bad files refused", check_5())]
    all_ok = True
    for name, (ok, detail) in results:
        all_ok = all_ok and ok
        status = "PASS" if ok else "FAIL"
        print(f"{status} {name}" + (f" -- {detail.strip()}" if detail.strip() else ""))
    if all_ok:
        print("FE SMOKE OK")
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
