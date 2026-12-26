# test_fp1e.py -- proof for spec FP1 part E1 (creature energy cap, D10). Run from gpu/:
#     python -B test_fp1e.py        -> last line: FP1E OK 6/6
# TEST LIST: proofwork/spec-FP1.txt 'PART E1 INTERFACE'. E1 (cap off == pre-FP1) is test_fp1s T1 (run here again).
import os
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np
import globe_cpu as gc
import globe_gpu as gq
import savegame
from test_fp1s import PRE_FP1, ref
import field_cpu as fc


def eat_step(w):
    """Field step + eating only (p_demand, p_grant, p_apply): energy and field right after the grants."""
    t = w.t
    w.fld.step(t, w.K)
    w._write_pstep(fc.step_key(w.p.seed, t), t)
    enc = w.device.create_command_encoder()
    enc.clear_buffer(w.ptot_buf)
    cp = enc.begin_compute_pass()
    for name in ("p_demand", "p_grant", "p_apply"):
        cp.set_pipeline(w.pipe[name])
        cp.set_bind_group(0, w.bg[w.fld.cur])
        cp.dispatch_workgroups(w.pgx, w.pgy, 1)
    cp.end()
    w.device.queue.submit([enc.finish()])
    return w.get_parts(), w.get_field()

RESULTS = []


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def ok(name, msg):
    RESULTS.append(name)
    print(f"OK {name} {msg}")


def e1_e2():
    got = ref.fingerprints()
    for name in PRE_FP1:
        if got[name] != PRE_FP1[name]:
            fail(f"E1 cap off: world '{name}' differs from pre-FP1")
    ok("E1", "cap off (default) == pre-FP1 fingerprints (3 worlds)")
    # E2: a brainless world at the Owner world's density (N320: 300k founders, room 400k, sun 4000 -> ~40 per N32
    # world) never blocks births, so nobody nears 4 x split: cap 4 must equal cap 0 byte for byte. (The fp1s 'plain'
    # world is FULL by step 30 -> blocked births pile energy to ~100 x split: the CF1 finding; the cap binds there.)
    kw = dict(N=32, F=4, n0=3000, capacity=4000, seed=1, sun_total=40.0)
    a = gq.GpuGlobe(gc.GlobeParams(**kw))
    b = gq.GpuGlobe(gc.GlobeParams(**dict(kw, energy_cap=4.0)))
    emax = 0
    for k in range(1500):
        a.step()
        b.step()
        if k % 100 == 99:
            emax = max(emax, int(a.get_parts()[gc.ROW_E].max()))
    if not (np.array_equal(a.get_parts(), b.get_parts()) and np.array_equal(a.get_field(), b.get_field())):
        fail("E2 a brainless world at the Owner's density changed with cap 4")
    if emax >= b.ecap_q or a.n_alive() < 1000:
        fail(f"E2 not the inert case (max E {emax / a.p.split_q:.2f} x split, {a.n_alive()} alive)")
    ok("E2", f"brainless world at the Owner's density, 1,500 steps: cap 4 == cap 0 byte for byte "
             f"(max E {emax / a.p.split_q:.2f} x split, {a.n_alive()} alive)")


def e3():
    tmp = tempfile.mkdtemp()
    a = gq.GpuGlobe(gc.GlobeParams(N=32, F=4, n0=3000, capacity=40000, seed=5, sun_total=6000.0, brains=1,
                                   brain_H=16))
    for _ in range(400):
        a.step()
    path = os.path.join(tmp, "e3.kin")
    savegame.save(a, path)
    b, _ = savegame.load(path, "gpu")
    c, _ = savegame.load(path, "gpu")
    c.ecap_q = 4 * c.p.split_q
    c._write_pparams()
    P0 = b.get_parts()
    Pb, Fb = eat_step(b)
    Pc, Fc = eat_step(c)
    F, rgr = b.p.F, gc.ROW_A + 2 * b.p.F
    alive = P0[gc.ROW_ALIVE] == 1
    room = np.maximum(np.int64(c.ecap_q) - P0[gc.ROW_E].astype(np.int64), 0)
    gb = Pb[rgr:rgr + F].astype(np.int64)
    want = np.zeros_like(gb)
    for ch in range(F):
        want[ch] = np.minimum(gb[ch], room)
        room = room - want[ch]
    want[:, ~alive] = gb[:, ~alive]
    gc_ = Pc[rgr:rgr + F].astype(np.int64)
    if not np.array_equal(gc_[:, alive], want[:, alive]):
        fail(f"E3 capped grants != greedy trim of uncapped grants ({int((gc_ != want).sum())} values differ)")
    if not np.array_equal(Pc[gc.ROW_E].astype(np.int64)[alive],
                          P0[gc.ROW_E].astype(np.int64)[alive] + want[:, alive].sum(axis=0)):
        fail("E3 capped energy != start energy + trimmed grants")
    trimmed = int((gb - want)[:, alive].sum())
    held = Fc.astype(np.int64) - Fb.astype(np.int64)
    if int(held.sum()) != trimmed or held.min() < 0:
        fail(f"E3 field: {int(held.sum())} extra left in the ground, {trimmed} trimmed")
    if trimmed == 0 or int((gb != want)[:, alive].any(axis=0).sum()) < 100:
        fail("E3 the cap trimmed (almost) nobody: the check would be weak")
    under = alive & (P0[gc.ROW_E].astype(np.int64) <= c.ecap_q)   # the cap was switched on mid-run: some start above
    over = alive & ~under
    if int(Pc[gc.ROW_E][under].max()) > c.ecap_q or int(gc_[:, over].sum()) != 0 or over.sum() == 0:
        fail("E3 a creature at/under the cap ended above it, or one already above it still ate (or none above)")
    ok("E3", f"capped grants == greedy trim per creature ({int((gb != want)[:, alive].any(axis=0).sum())} trimmed), "
             f"energy exact, the {trimmed} trimmed quanta stay in the field square by square")


def e4():
    w = gq.GpuGlobe(gc.GlobeParams(N=32, F=4, n0=3000, capacity=40000, seed=6, sun_total=6000.0, brains=1,
                                   brain_H=16, energy_cap=4.0))
    top = 0
    for _ in range(2400):
        L = w.step()
        if L["error"] != 0 or L.get("overflow"):
            fail(f"E4 step {w.t}: ledger error {L['error']} / overflow {L.get('overflow')}")
        if w.t % 100 == 0:
            m = int(w.get_parts()[gc.ROW_E].max())
            if m > w.ecap_q:
                fail(f"E4 step {w.t}: a creature holds {m} > cap {w.ecap_q}")
            top = max(top, m)
    if top < 0.9 * w.ecap_q:
        fail(f"E4 nobody came near the cap (max {top / w.p.split_q:.2f} x split): the check would be weak")
    ok("E4", f"brain world 2,400 steps with cap 4: max E {top / w.p.split_q:.2f} x split <= 4, ledger 0, no overflow")


def e5_e6():
    tmp = tempfile.mkdtemp()
    w = gq.GpuGlobe(gc.GlobeParams(N=16, F=4, n0=300, capacity=3000, seed=2, energy_cap=4.0))
    path = os.path.join(tmp, "e5.kin")
    savegame.save(w, path)
    w2, _ = savegame.load(path, "gpu")
    if w2.p.energy_cap != 4.0 or w2.ecap_q != w.ecap_q:
        fail("E5 energy_cap lost in a save")
    ok("E5", "save/load keeps energy_cap")
    try:
        gc.CpuGlobe(gc.GlobeParams(N=16, F=4, n0=10, capacity=100, energy_cap=4.0))
        fail("E6 the CPU world accepted an energy cap")
    except ValueError:
        pass
    for bad in (0.5, 65.0, -1.0):
        try:
            gq.GpuGlobe(gc.GlobeParams(N=16, F=4, n0=10, capacity=100, energy_cap=bad))
            fail(f"E6 energy_cap {bad} accepted")
        except ValueError:
            pass
    ok("E6", "CpuGlobe refuses a cap; caps 0.5 / 65 / -1 refused")


if __name__ == "__main__":
    e5_e6()
    e3()
    e1_e2()
    e4()
    print(f"FP1E OK {len(RESULTS)}/6")
