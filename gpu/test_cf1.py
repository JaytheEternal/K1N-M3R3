# test_cf1.py -- proof for spec CF1 (colour-by-family + overflow guard). Spec: proofwork/spec-CF1.txt (TEST LIST).
# Run from gpu/:  python -B test_cf1.py   -> last line: CF1 OK
# Deviations from the spec's TEST LIST wording (written down in the spec's PROOF NOTES):
#  - the overflow plant is 2^32 - 5 on the sunniest square (as test_field_globe J1d), not 4.0e9: a 4.0e9 square only
#    gets its tiny sun share per step and never wraps, so that plant could not make the test fail.
#  - test_c3_old_modes: GPU dot frames are not bit-reproducible even with unchanged code (overlapping dots: the GPU
#    picks the winner in arbitrary order). So "identical to the pre-CF1 painter" = SHA-256 of every DETERMINISTIC
#    picture (GPU ground, CPU colour function, CPU reference render) equals the pre-CF1 value, plus GPU dots == CPU
#    reference within the check_painter p3 tolerance.
#  - pre-CF1 values come from proofwork/cf1_reference.py run in `git archive 3fbeee7 gpu` (twice: identical).
import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import kin_tmp; kin_tmp.use()
import time
import traceback

import numpy as np

import globe_colors as gcol
import globe_cpu as gc
import globe_gpu as gq
import painter
import savegame
import snap_globe as sg

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
BANNER = ("FIELD OVERFLOW at step %d: numbers after this step are wrong (a value passed 4,294,967,295). "
          "Start a new world.")

# proofwork/cf1_reference.py in the pre-CF1 tree (3fbeee7), 12/13 9:24 AM; two runs identical.
PRE_CF1 = {
    "brains": {
        "family": "563cdb856023b1ee6ce7657117db4e613e2963cdf7bedb0697515e41670dd691",
        "field": "a735f44b51467f181ac47c1f8966dd77c06b9261da40e1752f09867d515095a8",
        "parts": "d618c65bd47b8053b9d3231c1930235bdcaee6af3b830f5f92c0b6e93cc330c0",
        "t": 300,
    },
    "plain": {
        "cpu_render_map_absolute": "247db1e184abc94ffc3072f729b0b733e92fac3744358e11ed724b63f62c7d0d",
        "cpu_render_net_relative": "ff306d2f1433c12a8a35abf287c69900a58bc6f474a0adee320af92930c9df42",
        "cpu_render_sphere_relative": "29666341659394288a17458dc80a823957417ef9aa1579cabdd6710e1627dfaf",
        "creature_rgb_absolute": "b49ed4334fe4a57fe3fdec8fe84b7b708cdd3022f6a6e8a3d1ce5e7476c4304e"
                                 "1cee1158327d1d0e7201c3e7f615af9ff8ab6a7c72f9e9a39000a5afbd82f86a",
        "creature_rgb_relative": "b49ed4334fe4a57fe3fdec8fe84b7b708cdd3022f6a6e8a3d1ce5e7476c4304e"
                                 "00022851e831abc9ba0af233ca3f117ce120f4c7a30df9ea7a7cc9142db47328",
        "family": "5e07bbe07b5906475c7757368c876f1cac9aba2bc12b850869b2f0258ecc21c4",
        "field": "5617928a6c531f2c1f73156a585835c139a64d407933d656c4f82c85e9978805",
        "ground_map": "9511934bcf516f96cd0320af4ed1ac5e7bbbcfe2ea3dada5896ac20619683d63",
        "ground_net": "3b4646687ce9db2bfcd336b1510a64fd52d0f3dcd9560c694676d6b04e8641b7",
        "ground_sphere": "df5fcb4c3d9246985788d2fa3722171c87767ca3ae6015adcc4ca8d866061df8",
        "parts": "71a68ec462bc1bc8ca2c9892d9a3d3a4fd515c8dca6d583e6e8c931565be446c",
        "t": 300,
    },
}


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def small_params(**kw):
    d = dict(N=32, F=4, n0=3000, capacity=20000, seed=1, sun_total=6000.0)
    d.update(kw)
    return gc.GlobeParams(**d)


def sunniest_square(w):
    light = gc.sun_light(w.p, w.geom, w.K, gc.sun_vector(w.p, w.t))
    return int(np.argmax(light))


def plant_overflow(w):
    """Put 2^32 - 5 on the sunniest square of food 0: the next step's sun add wraps it (as test_field_globe J1d)."""
    f = w.get_field()
    f[0, sunniest_square(w)] = 2 ** 32 - 5
    w.set_field(f)


def unit_sun(w):
    s = np.array(gc.sun_vector(w.p, w.t), np.float64)
    return s / np.linalg.norm(s)


# ------------------------------------------------------------------ dot comparison (check_painter p3 logic)

def dot_xy(w, view, H, W, px):
    """Pixel of every alive creature (slot order) in a frame, as check_painter p3 computes it; front-facing mask."""
    Pp = w.get_parts()
    lv = Pp[gc.ROW_ALIVE] == 1
    N = w.p.N
    pu, pv, cf = Pp[gc.ROW_PU][lv], Pp[gc.ROW_PV][lv], Pp[gc.ROW_FACE][lv].astype(np.int64)
    front = np.ones(pu.size, bool)
    if view == "net":
        cu, cv = (pu >> 16) % N, (pv >> 16) % N
        xx = (np.array([1, 2, 3, 0, 1, 1])[cf] * N + cu) * px + ((pu & 65535) * px >> 16)
        yy = (np.array([1, 1, 1, 1, 0, 2])[cf] * N + N - 1 - cv) * px + (((65535 - (pv & 65535)) * px) >> 16)
    else:
        import globe_geom as gg
        dd = gg.pos_to_dir(cf, pu, pv, N * 65536)
        if view == "map":
            xx = np.floor((np.arctan2(dd[:, 1], dd[:, 0]) + np.pi) / (2 * np.pi) * W).astype(np.int64)
            yy = np.floor((np.pi / 2 - np.arcsin(np.clip(dd[:, 2], -1, 1))) / np.pi * H).astype(np.int64)
        else:
            c, r, u = sg.sphere_camera(w, 100.0, -30.0)
            R = W / 2 - 2
            front = dd @ c > 0
            xx = np.floor(W / 2 + (dd @ r) * R).astype(np.int64)
            yy = np.floor(W / 2 - (dd @ u) * R).astype(np.int64)
    return np.clip(xx, 0, W - 1), np.clip(yy, 0, H - 1), front


def solo_mask(w, view, H, W, px):
    xx, yy, fr = dot_xy(w, view, H, W, px)
    k, cnt = np.unique((yy * W + xx)[fr], return_counts=True)
    solo = np.zeros(H * W, bool)
    solo[k[cnt == 1]] = True
    return solo.reshape(H, W)


def gpu_frame(P, w, view, hue, dots=True, px=3):
    return np.asarray(P.paint(view, px, unit_sun(w), dim=0.5, pct=99.9, yaw=100.0, pitch=-30.0,
                              dots=dots, hue=hue)).astype(np.int64)


def compare_dots(w, P, view, hue, px=3):
    """GPU dots vs the CPU reference render: (dot pixels, position mismatch share, share of single-creature dot
    pixels whose colour is within 10). Same tolerance as check_painter p3."""
    ref = np.asarray(sg.render(w, view, 99.9, px, hue, yaw=100.0, pitch=-30.0, dim=0.5)).astype(np.int64)
    ground = gpu_frame(P, w, view, "relative", dots=False, px=px)
    got = gpu_frame(P, w, view, hue, px=px)
    need(got.shape == ref.shape, f"{view} {hue}: shape {got.shape} vs {ref.shape}")
    rd = (ref != ground).any(-1)
    gd = (got != ground).any(-1)
    n = int(rd.sum())
    miss = int((rd ^ gd).sum()) / max(n, 1)
    both = rd & gd & solo_mask(w, view, *ref.shape[:2], px)
    close = float((np.abs(got[both] - ref[both]).max(-1) <= 10).mean()) if both.any() else 0.0
    return n, miss, close, got, both


_WORLD_2000 = {}


def world_2000():
    """One N32 GPU world stepped 2,000 steps (shared by the C3 tests; test_c3_follows_family restores the family ids)."""
    if "w" not in _WORLD_2000:
        w = gq.GpuGlobe(small_params())
        for _ in range(2000):
            w.step()
        _WORLD_2000["w"] = w
        _WORLD_2000["P"] = painter.GpuPainter(w)
    return _WORLD_2000["w"], _WORLD_2000["P"]


def load_reference():
    path = os.path.join(ROOT, "proofwork", "cf1_reference.py")
    spec = importlib.util.spec_from_file_location("cf1_reference", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_FP = {}


def fingerprints():
    if "fp" not in _FP:
        _FP["fp"] = load_reference().fingerprints()
    return _FP["fp"]


def viewer_args(world="gpu", **kw):
    a = dict(N=32, F=4, n0=3000, cap=20000, seed=1, sun=6000.0, world=world,
             painter="gpu" if world == "gpu" else "cpu", headless=True, px=2, pct=99.9, brains=0,
             menutest=False, frames=1, out="")
    a.update(kw)
    return argparse.Namespace(**a)


# ------------------------------------------------------------------ C: colour by family

def test_c1_stable():
    h = gcol.family_hue(np.array([7, 7, 123456, 0, 449999], np.uint32))
    need(h.dtype == np.float64, f"dtype {h.dtype}")
    need(h[0] == h[1], "same family, different hue")
    need(((h >= 0.0) & (h < 1.0)).all(), f"hue out of [0,1): {h}")
    need((h.astype(np.float32).astype(np.float64) == h).all(), "hue not exact in f32")
    need(len(set(h[1:].tolist())) == 4, f"different families collide: {h}")
    h2 = gcol.family_hue(np.array([7, 123456], np.uint32))
    need(h2[0] == h[0] and h2[1] == h[2], "hue depends on the other ids in the call")


def test_c1_spread():
    h = gcol.family_hue(np.arange(10000, dtype=np.uint32))
    counts = np.histogram(h, bins=10, range=(0.0, 1.0))[0]
    need(((counts >= 850) & (counts <= 1150)).all(), f"clumped hues: bins {counts.tolist()}")


def test_c2_errors():
    w = gc.CpuGlobe(small_params(brains=0))
    try:
        gcol.creature_rgb(w.get_parts(), w.p.F, mode="family")
    except ValueError as e:
        need(str(e) == "family mode needs family ids", f"wrong words: {e}")
    else:
        raise Fail("family mode without family ids did not raise")
    empty = np.zeros_like(w.get_parts())
    try:
        gcol.creature_rgb(empty, w.p.F, mode="family")
    except ValueError:
        pass
    else:
        raise Fail("empty world: family mode without family ids did not raise")
    fam = np.arange(w.p.capacity, dtype=np.uint32)
    idx, rgb = gcol.creature_rgb(w.get_parts(), w.p.F, mode="family", family=fam)
    need(idx.size > 0 and rgb.shape == (idx.size, 3), "family mode with ids drew nothing")


def test_c3_gpu_eq_cpu():
    w, P = world_2000()
    fam = w.family()
    alive = w.get_parts()[gc.ROW_ALIVE] == 1
    need(int((fam[alive] != np.flatnonzero(alive)).sum()) > 100,
         "world too young: family ids still equal slot ids (test could not tell them apart)")
    for view in ("net", "map", "sphere"):
        n, miss, close, _, _ = compare_dots(w, P, view, "family")
        need(n > 100 and miss <= 0.03, f"{view}: dot positions differ ({miss * 100:.2f}% of {n})")
        need(close >= 0.99, f"{view}: family colours GPU vs CPU within 10 for only {close * 100:.1f}%")


def test_c3_follows_family():
    w, P = world_2000()
    fam0 = w.family()
    try:
        alive = np.flatnonzero(w.get_parts()[gc.ROW_ALIVE] == 1)
        fam1 = fam0.copy()
        fam1[alive] = fam0[alive][::-1]                       # planted: every alive slot gets another family
        moved = alive[fam1[alive] != fam0[alive]]
        need(moved.size > 0.9 * alive.size, "the swap changed too few family ids")
        _, _, _, before, both0 = compare_dots(w, P, "net", "family")
        w.set_family(fam1)
        n, miss, close, after, both1 = compare_dots(w, P, "net", "family")
        need(close >= 0.99, f"after the swap GPU colours no longer match the CPU reference ({close * 100:.1f}%)")
        same = both0 & both1
        changed = float((np.abs(after[same] - before[same]).max(-1) > 10).mean())
        need(changed >= 0.5, f"only {changed * 100:.1f}% of dots changed colour when their family changed")
    finally:
        w.set_family(fam0)


def test_c3_old_modes():
    fp = fingerprints()["plain"]
    for k, want in PRE_CF1["plain"].items():
        if k.startswith(("ground_", "cpu_render_", "creature_rgb_")):
            need(fp.get(k) == want, f"{k} differs from the pre-CF1 painter")
    w, P = world_2000()
    for view, hue in (("net", "relative"), ("map", "absolute"), ("sphere", "relative"), ("net", "absolute")):
        n, miss, close, _, _ = compare_dots(w, P, view, hue)
        need(n > 100 and miss <= 0.03, f"{view} {hue}: dot positions differ ({miss * 100:.2f}%)")
        need(close >= 0.99, f"{view} {hue}: colours within 10 for only {close * 100:.1f}%")


def test_c5_cycle():
    import viewer
    v = viewer.Viewer(viewer_args("gpu"))
    seen = []
    for _ in range(3):
        v.toggle_hue()
        seen.append(v.hue)
    need(seen == ["absolute", "family", "relative"], f"GPU cycle {seen}")
    vc = viewer.Viewer(viewer_args("cpu", N=16, n0=200, cap=4000))
    need(not vc.has_family(), "CPU world claims family ids")
    seen = []
    for _ in range(3):
        vc.toggle_hue()
        seen.append(vc.hue)
    need(seen == ["absolute", "relative", "absolute"], f"CPU cycle {seen} (family must be skipped)")
    vc.hue = "family"                                        # a new world without families falls back to relative
    need(vc.rebuild(vc.params) and vc.hue == "relative", f"CPU rebuild kept hue {vc.hue}")


# ------------------------------------------------------------------ G: overflow guard

def test_g1_latch():
    w = gq.GpuGlobe(small_params())
    for _ in range(5):
        w.step()
    need(w.overflow_at is None, f"false alarm before the plant: {w.overflow_at}")
    plant_overflow(w)
    t_plant = w.t
    L = w.step()
    need(L["overflow"] is True or L["overflow"] == 1, "the plant did not overflow (test could not fail)")
    need(w.overflow_at == t_plant, f"overflow_at {w.overflow_at} != {t_plant}")
    plant_overflow(w)
    w.step()                                                 # a second overflow must NOT move the latch
    for _ in range(3):
        w.step()
    need(w.overflow_at == t_plant, f"latch moved to {w.overflow_at}")
    w.reset()
    need(w.overflow_at is None, f"reset kept overflow_at {w.overflow_at}")
    d = tempfile.mkdtemp(prefix="kin_cf1_")
    try:                                                     # a load = reset, so it clears the latch too
        plant_overflow(w)
        w.step()
        need(w.overflow_at is not None, "second plant did not latch")
        path = os.path.join(d, "w.kin")
        savegame.save(w, path)
        w2, _ = savegame.load(path, "gpu")
        need(w2.overflow_at is None, f"a loaded world starts with overflow_at {w2.overflow_at}")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_g1_clean():
    w = gq.GpuGlobe(small_params())
    for _ in range(200):
        L = w.step()
        need(not L["overflow"], f"overflow flag at step {L['t']} in a normal world")
    need(w.overflow_at is None, f"false alarm: overflow_at {w.overflow_at}")


def test_g2_headroom():
    w = gq.GpuGlobe(small_params())
    for _ in range(10):
        w.step()
    P = w.get_parts()
    alive = P[gc.ROW_ALIVE] == 1
    f = w.get_field()
    f[:] = 0
    f[1, 5] = 2 ** 31
    w.set_field(f)
    emax = int(P[gc.ROW_E][alive].max())
    need(emax < 2 ** 31, "energies too large for the field plant")
    need(w.headroom() == 2.0, f"field max 2^31 -> headroom {w.headroom()} (want 2.0)")
    f[:] = 0
    w.set_field(f)
    P2 = P.copy()
    first = int(np.flatnonzero(alive)[0])
    P2[gc.ROW_E, first] = 2 ** 30                            # planted: energy is the largest number
    w.set_parts(P2)
    need(w.headroom() == 4.0, f"energy max 2^30, empty field -> headroom {w.headroom()} (want 4.0)")
    P3 = P2.copy()
    P3[gc.ROW_E, :] = 0
    P3[gc.ROW_ALIVE, :] = 0
    P3[gc.ROW_E, first] = 2 ** 31                            # a DEAD slot's energy must not count
    w.set_parts(P3)
    need(w.headroom() == float(2 ** 32), f"empty world -> headroom {w.headroom()} (want 2^32)")


def test_g3_banner():
    import viewer
    v = viewer.Viewer(viewer_args("gpu"))
    need(v.overflow_banner() == "", "banner before any overflow")
    v.paused = False
    v.rate_cap = None                                       # full speed: one step per tick (spec SPEEDS S3)
    for _ in range(10):
        v.tick()
    need(v.step == 10 and not v.paused, f"normal tick: step {v.step}, paused {v.paused}")
    need(v.headroom_text().startswith("headroom x"), f"GPU info line headroom: {v.headroom_text()!r}")
    plant_overflow(v.world)
    t_plant = v.world.t
    v.tick()
    need(v.paused, "viewer did not pause on the overflow")
    need(v.step == t_plant + 1, f"viewer stepped on after the overflow: step {v.step}, overflow at {t_plant}")
    need(v.overflow_banner() == BANNER % t_plant, f"banner text: {v.overflow_banner()!r}")
    v.tick()
    need(v.step == t_plant + 1, "a paused tick stepped")
    need(v.rebuild(v.params), f"new world failed: {v.rebuild_error}")
    need(v.overflow_banner() == "", "banner survived a new world")
    # CPU world: no latch in the world, the viewer keeps its own (overflow_cpu)
    vc = viewer.Viewer(viewer_args("cpu", N=16, n0=200, cap=4000))
    need(vc.headroom_text() == "", "CPU world shows headroom")
    plant_overflow(vc.world)
    vc.paused = False
    vc.single_step()
    need(vc.paused and vc.overflow_banner() == BANNER % 0, f"CPU banner: {vc.overflow_banner()!r}")
    need(vc.rebuild(vc.params) and vc.overflow_banner() == "", "CPU banner survived a new world")


def run_baseline(args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, "-B", "baseline_run.py"] + args, cwd=HERE, capture_output=True,
                          text=True, timeout=600, env=env)


def test_g4_exit():
    name = "_test_cf1_g4"
    d = tempfile.mkdtemp(prefix="kin_cf1_")
    try:
        w = gq.GpuGlobe(small_params(N=16, n0=300, capacity=4000))
        for _ in range(20):
            w.step()
        plant_overflow(w)
        path = os.path.join(d, "planted.kin")
        savegame.save(w, path)
        r = run_baseline(["--resume", path, "--steps", "60", "--log-every", "10", "--name", name])
        need(r.returncode == 5, f"exit {r.returncode} (want 5); stderr: {r.stderr[-300:]}")
        need(f"OVERFLOW at step 20; stopping (spec CF1 G4)" in r.stdout.splitlines(),
             f"missing exact line; stdout: {r.stdout[-300:]}")
        log = os.path.join(ROOT, "runs", name, "log.csv")
        need(os.path.exists(log), "no log file")
        with open(log) as fh:
            rows = fh.read().strip().splitlines()
        need(len(rows) == 1, f"log rows after the overflow: {len(rows) - 1} (want header only)")
        shutil.rmtree(os.path.join(ROOT, "runs", name), ignore_errors=True)
        shutil.rmtree(os.path.join(ROOT, "saves", name), ignore_errors=True)
        r = run_baseline(["--N", "16", "--n0", "300", "--cap", "4000", "--steps", "30", "--log-every", "10",
                          "--name", name])                   # clean run: exit 0, rows written, headroom printed
        need(r.returncode == 0, f"clean run exit {r.returncode}; {r.stderr[-300:]}")
        last = r.stdout.strip().splitlines()[-1]
        # the same world in-process (deterministic sim): the printed number must be ITS headroom. (Small worlds
        # have little headroom: this N16 world is near x33 at step 30 and overflows near step 393 - CF1 finding.)
        q = gq.GpuGlobe(small_params(N=16, n0=300, capacity=4000))
        for _ in range(30):
            q.step()
        need(last == f"headroom x{round(q.headroom())}", f"end-of-run line {last!r} vs x{round(q.headroom())}")
        with open(log) as fh:
            need(len(fh.read().strip().splitlines()) == 4, "clean run did not write 3 log rows")
    finally:
        shutil.rmtree(d, ignore_errors=True)
        shutil.rmtree(os.path.join(ROOT, "runs", name), ignore_errors=True)
        shutil.rmtree(os.path.join(ROOT, "saves", name), ignore_errors=True)


def test_g_same_world():
    fp = fingerprints()
    for name in ("plain", "brains"):
        for k in ("t", "parts", "field", "family"):
            need(fp[name][k] == PRE_CF1[name][k], f"{name} world: {k} differs from the pre-CF1 code after 300 steps")


TESTS = [test_c1_stable, test_c1_spread, test_c2_errors, test_c3_gpu_eq_cpu, test_c3_follows_family,
         test_c3_old_modes, test_c5_cycle, test_g1_latch, test_g1_clean, test_g2_headroom, test_g3_banner,
         test_g4_exit, test_g_same_world]


def main():
    only = set(sys.argv[1:])
    bad = 0
    t0 = time.time()
    for fn in TESTS:
        if only and fn.__name__ not in only:
            continue
        t1 = time.time()
        try:
            fn()
            print(f"OK {fn.__name__} ({time.time() - t1:.1f} s)", flush=True)
        except Fail as e:
            bad += 1
            print(f"FAIL: {fn.__name__} {e}", flush=True)
        except Exception as e:
            bad += 1
            tb = traceback.format_exc().strip().splitlines()
            print(f"FAIL: {fn.__name__} exception {type(e).__name__}: {e} | {' / '.join(x.strip() for x in tb[-4:])}",
                  flush=True)
    print(f"total {time.time() - t0:.1f} s")
    if bad:
        print(f"{bad} test(s) FAILED")
        return 1
    print("CF1 OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
