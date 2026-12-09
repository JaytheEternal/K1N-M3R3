import os, sys
import numpy as np

try:
    import nk_cpu as nk
    from PIL import Image
except BaseException as e:
    print("FAIL import: " + repr(e))
    sys.exit(1)

fails = []


def check(name, ok):
    if ok:
        print("PASS " + name)
    else:
        print("FAIL " + name)
        fails.append(name)


def run_part(fn, label):
    try:
        fn()
    except BaseException as e:
        check(label + " crashed: " + repr(e), False)


U = np.full(4, 0.25)


def small(**kw):
    d = dict(G=32, n0=200, capacity=800)
    d.update(kw)
    return nk.Params(**d)


ZERO = dict(sun_S=0.0, D=0.0, decay=0.0, absorb_r=0.0, write_frac=0.0,
            c_basal=0.0, c_move=0.0, noise=0.0, taxis_gain=0.0)


def quiet(**kw):
    d = dict(ZERO)
    d.update(kw)
    return small(n0=0, **d)


def rel_err(L):
    return abs(L["error"]) / max(1.0, L["total_after"])


def part_ledger():
    wd = nk.World(small(), seed=1)
    worst = 0.0
    for _ in range(200):
        L = wd.step()
        worst = max(worst, rel_err(L))
    check("ledger keys", set(L) >= {"t", "total_before", "sun_in", "decay_out",
                                    "metabolism_out", "total_after", "error"})
    check("ledger 200 steps", worst <= 1e-9)
    check("ledger total", abs(L["total_after"] - wd.total_energy())
          <= 1e-9 * max(1.0, wd.total_energy()))
    check("t counts", wd.t == 200)


def part_nonneg():
    wd = nk.World(small(), seed=2)
    fmin = float("inf")
    emin = float("inf")
    for _ in range(200):
        wd.step()
        fmin = min(fmin, wd.field.min())
        emin = min(emin, wd.e.min())
    check("field nonneg", fmin >= 0)
    check("energy nonneg", emin >= 0)


def part_diffuse():
    rng = np.random.default_rng(3)
    f = rng.random((4, 32, 32))
    keep = f.copy()
    g = nk.diffuse(f, 0.25)
    check("diffuse sum", abs(g.sum() - f.sum()) <= 1e-12 * f.sum())
    check("diffuse nonneg", g.min() >= 0)
    check("diffuse input unchanged", np.array_equal(f, keep))
    f0 = np.zeros((1, 8, 8))
    f0[0, 0, 0] = 1.0
    g0 = nk.diffuse(f0, 0.25)
    check("diffuse spike", g0[0, 0, 0] == 0.0
          and abs(g0[0, 1, 0] - 0.25) < 1e-15
          and abs(g0[0, 7, 0] - 0.25) < 1e-15
          and abs(g0[0, 0, 7] - 0.25) < 1e-15)


def part_sun():
    s = nk.sun_weights(32, 10.5, 20.5, 4.0)
    check("sun shape", s.shape == (32, 32))
    check("sun sum", abs(s.sum() - 1) <= 1e-12)
    check("sun peak", tuple(int(i) for i in np.unravel_index(s.argmax(), s.shape)) == (10, 20))
    s2 = nk.sun_weights(32, 0.5, 0.5, 4.0)
    check("sun wraps", abs(s2[31, 0] - s2[1, 0]) <= 1e-15 and abs(s2[0, 31] - s2[0, 1]) <= 1e-15)
    wd = nk.World(quiet(sun_S=200.0), seed=1)
    before = wd.field.sum()
    L = wd.step()
    check("sun adds S", abs(wd.field.sum() - before - 200.0) <= 1e-9 * wd.field.sum())
    check("sun_in", L["sun_in"] == 200.0)


def part_decay():
    wd = nk.World(quiet(decay=0.01), seed=1)
    start = wd.total_energy()
    for _ in range(10):
        wd.step()
    check("decay rate", abs(wd.total_energy() - start * 0.99 ** 10) <= 1e-9 * start)


def part_overdraw():
    wd = nk.World(quiet(absorb_r=1.0, field_init=1e-6), seed=1)
    idx = [wd.add_particle(5.5, 5.5, 1.0, U, U) for _ in range(100)]
    check("slots", idx == list(range(100)))
    worst = 0.0
    fmin = float("inf")
    for _ in range(5):
        L = wd.step()
        worst = max(worst, rel_err(L))
        fmin = min(fmin, wd.field.min())
    check("overdraw nonneg", fmin >= 0)
    check("overdraw ledger", worst <= 1e-9)


def part_death():
    wd = nk.World(quiet(), seed=1)
    i = wd.add_particle(3.5, 4.5, 1e-7, U, U)
    before = wd.field[1, 3, 4]
    L = wd.step()
    check("died", wd.n_alive() == 0)
    check("dead e zero", wd.e[i] == 0.0)
    check("detritus", abs(wd.field[1, 3, 4] - before - 1e-7) <= 1e-15)
    check("death ledger", rel_err(L) <= 1e-9)


def part_split():
    wd = nk.World(quiet(), seed=1)
    wd.add_particle(10.5, 10.5, 3.0, U, U)
    L = wd.step()
    check("split count", wd.n_alive() == 2)
    check("child slot", bool(wd.alive[1]))
    check("split halves", abs(wd.e[0] - 1.5) <= 1e-12 and abs(wd.e[1] - 1.5) <= 1e-12)
    check("child a simplex", wd.a[1].min() >= 0 and abs(wd.a[1].sum() - 1) <= 1e-12)
    check("split ledger", rel_err(L) <= 1e-9)


def part_full():
    wd = nk.World(small(n0=50, capacity=50, e_init=5.0), seed=1)
    L = wd.step()
    check("full no growth", wd.n_alive() == 50)
    check("full ledger", rel_err(L) <= 1e-9)


def part_simplex():
    rng = np.random.default_rng(10)
    v = U.copy()
    ok = True
    for _ in range(1000):
        v = nk.mutate(v, 0.05, rng)
        ok = ok and v.min() >= 0 and abs(v.sum() - 1) <= 1e-12
    check("mutate simplex", ok)
    check("mutate moves", not np.allclose(v, U))
    check("mutate zero", np.allclose(nk.mutate(np.zeros(4), 0.0, rng), U))


def part_wrap():
    wd = nk.World(small(noise=1.0), seed=4)
    for _ in range(200):
        wd.step()
    m = wd.alive
    check("wrap", ((wd.px[m] >= 0) & (wd.px[m] < 32) &
                   (wd.py[m] >= 0) & (wd.py[m] < 32)).all())


def part_determinism():
    a1 = nk.World(small(), seed=7)
    a2 = nk.World(small(), seed=7)
    for _ in range(50):
        a1.step()
        a2.step()
    check("same field", np.array_equal(a1.field, a2.field))
    check("same energy", np.array_equal(a1.e, a2.e))
    check("same pos", np.array_equal(a1.px, a2.px))


def part_png():
    os.makedirs("_t", exist_ok=True)
    p = os.path.join("_t", "frame.png")
    wd = nk.World(small(), seed=1)
    wd.step()
    nk.save_png(wd, p)
    im = Image.open(p)
    check("png size", im.size == (32, 32))
    check("png rgb", im.mode == "RGB")


def part_default_world():
    wd = nk.World(nk.Params(), seed=1)
    worst = 0.0
    for _ in range(20):
        worst = max(worst, rel_err(wd.step()))
    check("default ledger", worst <= 1e-9)
    check("default alive", wd.n_alive() > 0)


def part_velocity():
    wd = nk.World(quiet(), seed=1)
    i = wd.add_particle(10.5, 10.5, 1.0, U, U)
    wd.vx[i] = 0.5
    wd.vy[i] = -0.2
    wd.step()
    check("velocity kept", abs(wd.vx[i] - 0.45) <= 1e-12 and abs(wd.vy[i] + 0.18) <= 1e-12)
    check("moved by velocity", abs(wd.px[i] - 10.95) <= 1e-12 and abs(wd.py[i] - 10.32) <= 1e-12)


def part_png_orientation():
    os.makedirs("_t", exist_ok=True)
    wd = nk.World(quiet(field_init=0.0), seed=1)
    wd.field[0] = np.arange(32, dtype=float)[:, None] * np.ones((1, 32))
    wd.add_particle(5.5, 20.5, 1.0, U, U)
    p = os.path.join("_t", "orient.png")
    nk.save_png(wd, p)
    im = Image.open(p).convert("RGB")
    check("png x across", im.getpixel((31, 2))[0] == 255 and im.getpixel((0, 2))[0] == 0)
    check("png particle at x,y", im.getpixel((5, 20)) == (255, 255, 255))
    check("png particle not swapped", im.getpixel((20, 5)) != (255, 255, 255))


def part_wrap_edge():
    wd = nk.World(quiet(), seed=1)
    i = wd.add_particle(0.0, 0.0, 1.0, U, U)
    wd.vx[i] = -1e-17
    wd.step()
    check("edge below G", 0.0 <= wd.px[i] < 32.0)


PARTS = [("ledger", part_ledger), ("nonneg", part_nonneg), ("diffuse", part_diffuse),
         ("sun", part_sun), ("decay", part_decay), ("overdraw", part_overdraw),
         ("death", part_death), ("split", part_split), ("full", part_full),
         ("simplex", part_simplex), ("wrap", part_wrap), ("determinism", part_determinism),
         ("png", part_png), ("default_world", part_default_world),
         ("velocity", part_velocity), ("png_orientation", part_png_orientation),
         ("wrap_edge", part_wrap_edge)]


def main():
    for label, fn in PARTS:
        run_part(fn, label)
    if fails:
        print("FAILS: " + str(len(fails)))
        sys.exit(1)
    print("ALL TESTS PASSED")
    sys.exit(0)


main()
