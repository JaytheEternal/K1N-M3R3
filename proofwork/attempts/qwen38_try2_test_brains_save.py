import os
import sys
import tempfile

import numpy as np
import brain
import savegame
import globe_cpu as gc

TMP = tempfile.mkdtemp(prefix="brains_save_test_")
MADE = []


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def ok(msg):
    print("OK " + msg)


def tmpname(name):
    path = os.path.join(TMP, name)
    MADE.append(path)
    return path


def set_chunk(value):
    saved = brain.ROWS_CHUNK
    brain.ROWS_CHUNK = value
    return saved


def alive(w):
    return np.flatnonzero(w.get_parts()[gc.ROW_ALIVE] == 1)


def check_roundtrip():
    H = 16
    BW = brain.layout(H)["BW"]
    saved = set_chunk(1000)
    try:
        rng = np.random.default_rng(7)
        for n in (0, 1, 5):
            W = rng.integers(0, 2 ** 32, size=(n, BW), dtype=np.uint32)
            order, data = brain.pack_rows(W)
            U = brain.unpack_rows(data, n, BW)
            if not (U == W[np.asarray(order)]).all():
                fail("roundtrip: unpack != W[order] at n=%d" % n)
            if sorted(np.asarray(order).tolist()) != list(range(n)):
                fail("roundtrip: bad order at n=%d" % n)
        n = 2500
        bases = rng.integers(0, 2 ** 32, size=(3, BW), dtype=np.uint32)
        W = np.repeat(bases, (833, 833, 834), axis=0)
        v = W.view(np.uint8).reshape(n, BW * 4)
        m = max(1, BW * 4 // 100)
        for i in range(n):
            idx = rng.choice(BW * 4, size=m, replace=False)
            v[i, idx] = v[i, idx] + rng.integers(1, 8, size=m)
        order, data = brain.pack_rows(W)
        U = brain.unpack_rows(data, n, BW)
        if not (U == W[np.asarray(order)]).all():
            fail("roundtrip: family unpack != W[order]")
        if sorted(np.asarray(order).tolist()) != list(range(n)):
            fail("roundtrip: family bad order")
        if len(data) >= W.nbytes // 4:
            fail("roundtrip: family data %d bytes is not under 25%% of %d" % (len(data), W.nbytes))
    finally:
        brain.ROWS_CHUNK = saved
    ok("1 pack/unpack round trip")


def check_damaged():
    H = 16
    BW = brain.layout(H)["BW"]
    saved = set_chunk(1000)
    try:
        rng = np.random.default_rng(11)
        n = 500
        W = rng.integers(0, 2 ** 32, size=(n, BW), dtype=np.uint32)
        order, data = brain.pack_rows(W)
        try:
            brain.unpack_rows(data[: len(data) // 2], n, BW)
            fail("damaged: cut-short data accepted")
        except ValueError:
            pass
        try:
            brain.unpack_rows(data + b"\x00", n, BW)
            fail("damaged: extra trailing byte accepted")
        except ValueError:
            pass
        bad = bytearray(data)
        bad[len(bad) // 2] = (bad[len(bad) // 2] + 1) % 256
        try:
            U = brain.unpack_rows(bytes(bad), n, BW)
            if (U == W[np.asarray(order)]).all():
                fail("damaged: changed middle byte not detected")
        except ValueError:
            pass
    finally:
        brain.ROWS_CHUNK = saved
    ok("2 damaged data rejected")


def check_gpu_cpu():
    H = 16
    BW = brain.layout(H)["BW"]
    capacity = 900
    saved = set_chunk(100)
    try:
        g = brain.GpuBrains(H, capacity, 5, per=300)
        c = brain.CpuBrains(H, capacity, 5)
        rng = np.random.default_rng(3)
        slots = np.arange(0, capacity, 3)
        g.randomize(slots, key=9)
        c.randomize(slots, key=9)
        q = rng.permutation(slots)
        Wg, Hg = g.get_rows(q)
        Wc, Hc = c.get_rows(q)
        if not (Wg == Wc).all() or not (Hg == Hc).all():
            fail("gpu/cpu: get_rows differ")
        Sg, Mg = g.get_state()
        if not (Wg == Sg[q]).all() or not (Hg == Mg[q]).all():
            fail("gpu/cpu: get_rows != get_state rows")
        nq = q.size
        WL = rng.integers(0, 2 ** 32, size=(nq, BW), dtype=np.uint32)
        HL = rng.integers(-127, 128, size=(nq, H), dtype=np.int32)
        g.load_rows(q, WL, HL)
        c.load_rows(q, WL, HL)
        Sg, Mg = g.get_state()
        Sc, Mc = c.get_state()
        if not (Sg == Sc).all() or not (Mg == Mc).all():
            fail("gpu/cpu: states differ after load_rows")
        if not (Sg[q] == WL).all() or not (Mg[q] == HL).all():
            fail("gpu/cpu: listed slots do not hold given rows")
        mask = np.zeros(capacity, dtype=bool)
        mask[q] = True
        if not (Sg[~mask] == 0).all() or not (Mg[~mask] == 0).all():
            fail("gpu/cpu: unlisted slots are not zero")
    finally:
        brain.ROWS_CHUNK = saved
    ok("3 gpu/cpu get_rows/load_rows")


def check_nobrains():
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5,
                       sun_total=6000.0, brains=0, brain_H=16)
    w = savegame.make("gpu", p)
    for _ in range(5):
        w.step()
    path = tmpname("nobrain.kin")
    savegame.save(w, path)
    z = np.load(path)
    want = sorted(["field", "format", "history", "parts", "settings", "t"])
    if sorted(z.files) != want:
        fail("no-brains: keys are %r" % (sorted(z.files),))
    if int(z["format"]) != 1:
        fail("no-brains: format is not 1")
    z.close()
    ok("4 brains-off save is format 1")


def check_continue():
    saved = set_chunk(16384)
    try:
        p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5,
                           sun_total=6000.0, brains=1, brain_H=16)
        As = {}
        files = {}
        for kind in ("gpu", "cpu"):
            A = savegame.make(kind, p)
            for _ in range(60):
                A.step()
            B = savegame.make(kind, p)
            for _ in range(30):
                B.step()
            path = tmpname("save_%s.kin" % kind)
            savegame.save(B, path)
            z = np.load(path)
            if int(z["format"]) != 2:
                fail("continue: %s save format is not 2" % kind)
            for k in ("bslots", "bpack", "bmem"):
                if k not in z.files:
                    fail("continue: %s save missing key %s" % (kind, k))
            z.close()
            n_live = alive(B).size
            if n_live == 0:
                fail("test world has no living slots")
            if n_live >= p.capacity:
                pr = B.get_parts()
                row = pr[gc.ROW_ALIVE]
                print("DEBUG kind=%s p.capacity=%r B.t=%r parts_shape=%r dtype=%r"
                      % (kind, p.capacity, B.t, pr.shape, str(pr.dtype)))
                print("DEBUG alive_row sum=%r max=%r min=%r ROW_ALIVE=%r"
                      % (int(row.sum()), int(row.max()), int(row.min()), gc.ROW_ALIVE))
                S = savegame.make(kind, p)
                for s in range(31):
                    if s % 5 == 0:
                        print("DEBUG traj %s t=%d alive=%d" % (kind, s, alive(S).size))
                    S.step()
                fail("test world is full")
            As[kind] = A
            files[kind] = path
        for kind in ("gpu", "cpu"):
            A = As[kind]
            for kind2 in ("gpu", "cpu"):
                C, _hist = savegame.load(files[kind], kind2)
                for _ in range(30):
                    C.step()
                if C.t != A.t:
                    fail("continue: t mismatch (%s->%s)" % (kind, kind2))
                if not (C.get_parts() == A.get_parts()).all():
                    fail("continue: parts mismatch (%s->%s)" % (kind, kind2))
                if not (C.get_field() == A.get_field()).all():
                    fail("continue: field mismatch (%s->%s)" % (kind, kind2))
                la = alive(A)
                lc = alive(C)
                if la.size != lc.size or not (la == lc).all():
                    fail("continue: living slots mismatch (%s->%s)" % (kind, kind2))
                Wa, Ha = A.brains.get_rows(la)
                Wx, Hx = C.brains.get_rows(la)
                if not (Wa == Wx).all() or not (Ha == Hx).all():
                    fail("continue: brain rows mismatch (%s->%s)" % (kind, kind2))
        ok("5 exact continue with brains")
        return files
    finally:
        brain.ROWS_CHUNK = saved


def check_refusal(path, kind):
    z = np.load(path)
    d = {}
    for k in z.files:
        d[k] = z[k]
    z.close()
    d1 = dict(d)
    for k in ("bslots", "bpack", "bmem"):
        del d1[k]
    d1["format"] = np.array(1)
    p1 = tmpname("refusal_a.kin")
    np.savez_compressed(p1, **d1)
    try:
        savegame.load(p1, kind)
        fail("refusal: brainless rewrite (format 1) accepted")
    except ValueError:
        pass
    d2 = dict(d)
    d2["bslots"] = d["bslots"][: d["bslots"].size - 1]
    d2["bmem"] = d["bmem"][: d["bmem"].shape[0] - 1]
    p2 = tmpname("refusal_b.kin")
    np.savez_compressed(p2, **d2)
    try:
        savegame.load(p2, kind)
        fail("refusal: short bslots/bmem accepted")
    except ValueError:
        pass
    ok("6 bad files refused")


def main():
    check_roundtrip()
    check_damaged()
    check_gpu_cpu()
    check_nobrains()
    files = check_continue()
    check_refusal(files["gpu"], "gpu")
    for path in MADE:
        try:
            os.remove(path)
        except OSError:
            pass
    try:
        os.rmdir(TMP)
    except OSError:
        pass
    print("BRAINS SAVE OK")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        print("FAIL unexpected error: %r" % (exc,))
        sys.exit(1)
