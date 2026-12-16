"""SA PROOF (spec SA v2, job SA-PROOF). Independent checks of the Study A toxin options.

Run: python -B test_sa.py   (needs GPU). Prints PASS/FAIL per check; last line "SA PROOF OK" iff all pass.
"""
import sys, os, subprocess, dataclasses
import numpy as np
import gate1_run as gr, savegame, field_cpu as fc

TINY = dict(N=32, n0=400, capacity=30000, sun=375.0)
TOX = dict(tox_on=1, tox_hz16=2048, tox_mk16=65536, tox_tc16=16384)
RESULTS = []

def check(name, ok, detail):
    RESULTS.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name + "  " + detail)
    sys.stdout.flush()

def world(seed=1, k=0, forests=True, **sa):
    p = gr.world_params(0, k, 0, seed, 1.0, 415, 75368, **TINY)
    if not forests:
        p = dataclasses.replace(p, forests=0, forest_spinup=0.0)
    return savegame.make('gpu', dataclasses.replace(p, **sa))

def stage(w, names, field_step=True):
    F0 = None
    if field_step:
        t = w.t
        w.fld.step(t, w.K)
        F0 = w.get_field()
        w._write_pstep(fc.step_key(w.p.seed, t), t)
    enc = w.device.create_command_encoder()
    enc.clear_buffer(w.ptot_buf)
    cp = enc.begin_compute_pass()
    for name in names:
        cp.set_pipeline(w.pipe[name])
        cp.set_bind_group(0, w.bg[w.fld.cur])
        cp.dispatch_workgroups(w.pgx, w.pgy, 1)
    cp.end()
    w.device.queue.submit([enc.finish()])
    return F0, np.frombuffer(w.device.queue.read_buffer(w.ptot_buf), dtype=np.uint64).copy()

# parts layout: w.get_parts() is uint32 shape (rows, capacity): P[row, slot].
def alive_mask(P):
    return P[5] == 1

def gbytes(g, slot, word):
    """the 4 bytes of genome row `slot`, word `word` (0..2), low byte first."""
    v = int(g[slot, word])
    return [(v >> (8 * c)) & 0xFF for c in range(4)]

def signed(b):
    """byte read as signed: >= 128 means value - 256."""
    return b - 256 if b >= 128 else b

def tau_of(g, slot):
    return gbytes(g, slot, 1)[3]

def run_proof(script):
    here = os.path.dirname(os.path.abspath(__file__))
    r = subprocess.run([sys.executable, "-B", script], cwd=here, capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ["<no output>"])[-1]
    return r.returncode, last

def a1():
    ok = True
    for script, want in (("test_ch.py", "CH PROOF OK"), ("test_gate1.py", "G1 PROOF OK"), ("test_pz.py", "PZ PROOF OK")):
        rc, last = run_proof(script)
        if not (rc == 0 and last == want):
            ok = False
            print("  " + script + ": rc=" + str(rc) + " last=" + last)
    check("A1 off = today", ok, "CH/G1/PZ proofs ran")

def a2():
    w = world(**TOX)
    ok = True
    s_h = s_t = s_m = s_tc = 0
    n = 0
    for i in range(300):
        r = w.step()
        n += 1
        if int(r.get("error", 1)) != 0 or bool(r.get("overflow", True)):
            ok = False
        s_h += int(r["harm_out"])
        s_t += int(r["toxused_out"])
        s_m += int(r["made_out"])
        s_tc += int(r["tolcost"])
    check("A2 ledger", ok and n == 300 and s_h > 0 and s_t > 0 and s_m > 0 and s_tc > 0,
          "steps=" + str(n) + " harm=" + str(s_h) + " toxused=" + str(s_t) +
          " made=" + str(s_m) + " tolcost=" + str(s_tc))

def harm_expected(w, P0, P1, F0, G0):
    """expected g / loss per alive creature, from the HARM rule (G0 = genome at step start)."""
    N = w.p.N
    ar16 = w.p.ar16
    hz = w.p.tox_hz16
    F3 = F0[3].astype(np.int64)
    idx = np.nonzero(alive_mask(P0))[0]
    face = P0[6, idx].astype(np.int64)
    px = (P0[0, idx].astype(np.int64) >> 16)
    py = (P0[1, idx].astype(np.int64) >> 16)
    cell = face * N * N + px * N + py
    E0 = P0[4, idx].astype(np.int64)
    D = np.zeros(6 * N * N, dtype=np.int64)
    r_all = []
    for j, i in enumerate(idx):
        X = (int(F3[cell[j]]) * ar16) >> 16
        tau = int(tau_of(G0, i))
        r = max((((X * hz) >> 16) * (127 - tau)) // 127, 0)
        r_all.append(r)
        D[cell[j]] += r
    g = []
    loss = []
    grsum = []
    for j, i in enumerate(idx):
        c = cell[j]
        f = int(F3[c])
        r = r_all[j]
        g.append(r if D[c] <= f else (r * f) // D[c])
        gr = P1[15:18, i].astype(np.int64)
        grsum.append(int(gr[0]) + int(gr[1]) + int(gr[2]))
        loss.append(min(g[j], int(E0[j]) + grsum[j]))
    return idx, cell, g, loss, grsum, E0

def a3():
    any_g = False
    for n in (50, 150, 300):
        w = world(forests=False, **TOX)
        for _ in range(n):
            w.step()
        P0 = w.get_parts()
        G0 = w.genome()
        F0, tot = stage(w, ["p_demand", "p_grant", "p_apply"])
        P1 = w.get_parts()
        F1 = w.get_field()
        idx, cell, g, loss, grsum, E0 = harm_expected(w, P0, P1, F0, G0)
        ok = True
        ng = nl = 0
        for j, i in enumerate(idx):
            if g[j] > 0:
                ng += 1
            if loss[j] < g[j]:
                nl += 1
            if int(P1[18, i]) != g[j]:
                ok = False
            if int(P1[4, i]) != E0[j] + grsum[j] - loss[j]:
                ok = False
        sloss = sum(loss)
        stox = sum(g)
        if sloss != int(tot[15]) or stox != int(tot[16]):
            ok = False
        percell = np.zeros(6 * w.p.N * w.p.N, dtype=np.int64)
        for j in range(len(idx)):
            percell[cell[j]] += g[j]
        bad = np.any(F1[3].astype(np.int64) != F0[3].astype(np.int64) - percell)
        if bad:
            ok = False
        if ng > 0:
            any_g = True
        check("A3 exact harm n=" + str(n), ok, "alive=" + str(len(idx)) + " g>0:" + str(ng) + " loss<g:" + str(nl) +
              " tot15=" + str(tot[15]) + "/" + str(sloss) + " tot16=" + str(tot[16]) + "/" + str(stox) +
              " fieldok=" + str(not bad))
    check("A3 some g>0", any_g, "at least one n had g>0 creatures")

def a3b():
    w = world(forests=False, **TOX)
    for _ in range(150):
        w.step()
    P = w.get_parts()
    idx = np.nonzero(alive_mask(P))[0]
    P[4, idx] = 1
    for r in (7, 8, 9):
        P[r, idx] = 0
    w.set_parts(P)
    P0 = w.get_parts()
    G0 = w.genome()
    F0, tot = stage(w, ["p_demand", "p_grant", "p_apply"])
    P1 = w.get_parts()
    F1 = w.get_field()
    idx, cell, g, loss, grsum, E0 = harm_expected(w, P0, P1, F0, G0)
    ok = True
    nl = 0
    for j, i in enumerate(idx):
        if int(P1[18, i]) != g[j]:
            ok = False
        if int(P1[4, i]) != E0[j] + grsum[j] - loss[j]:
            ok = False
        if loss[j] < g[j]:
            nl += 1
    sloss = sum(loss)
    stox = sum(g)
    if sloss != int(tot[15]) or stox != int(tot[16]):
        ok = False
    percell = np.zeros(6 * w.p.N * w.p.N, dtype=np.int64)
    for j in range(len(idx)):
        percell[cell[j]] += g[j]
    bad = np.any(F1[3].astype(np.int64) != F0[3].astype(np.int64) - percell)
    if bad:
        ok = False
    ok = ok and nl > 100
    check("A3b harm cap", ok, "alive=" + str(len(idx)) + " loss<g:" + str(nl) +
          " tot15=" + str(tot[15]) + "/" + str(sloss) + " tot16=" + str(tot[16]) + "/" + str(stox) +
          " fieldok=" + str(not bad))

def set_tau(Gc, val):
    """set byte 3 (tau) of word 1 of every slot, keeping bytes 0..2."""
    for s in range(Gc.shape[0]):
        Gc[s, 1] = np.uint32((int(Gc[s, 1]) & 0x00FFFFFF) | ((val << 24) & 0xFFFFFFFF))

def a4():
    w = world(forests=False, **TOX)
    for _ in range(150):
        w.step()
    G = w.genome()
    Gc = G.copy()
    set_tau(Gc, 127)
    w.set_genome(Gc)
    P = w.get_parts()
    F0, tot = stage(w, ["p_demand", "p_grant", "p_apply"])
    N = w.p.N
    idx = np.nonzero(alive_mask(P))[0]
    ssum = 0
    for i in idx:
        cc = int(P[6, i]) * N * N + (int(P[0, i]) >> 16) * N + (int(P[1, i]) >> 16)
        ssum += int(F0[3][cc])
    check("A4 used up / tolerant", int(tot[15]) == 0 and int(tot[16]) == 0 and ssum > 0,
          "tot15=" + str(tot[15]) + " tot16=" + str(tot[16]) + " F0sum=" + str(ssum) + " alive=" + str(len(idx)))

def make_expected(w, P):
    wf16 = w.p.wf16
    idx = np.nonzero(alive_mask(P))[0]
    out = []
    for i in idx:
        E = int(P[4, i])
        amount = (E * wf16) >> 16
        wr = [((amount * int(P[11 + c, i])) >> 16) for c in range(4)]
        left = E - sum(wr)
        extra = min((wr[3] * w.p.tox_mk16) >> 16, left)
        out.append((i, sum(wr), left, extra, left - extra))
    return idx, out

def a5_body(w, label):
    P1 = w.get_parts()
    idx, out = make_expected(w, P1)
    _, tot2 = stage(w, ["p_write"], field_step=False)
    P2 = w.get_parts()
    ok = True
    for i, wr_sum, left, extra, after in out:
        if int(P2[4, i]) != after:
            ok = False
    s_extra = sum(x[3] for x in out)
    s_wr = sum(x[1] for x in out)
    if s_extra != int(tot2[17]):
        ok = False
    if s_wr != int(tot2[1]):
        ok = False
    check("A5 make cost " + label, ok, "alive=" + str(len(idx)) + " tot17=" + str(tot2[17]) +
          "/" + str(s_extra) + " tot1=" + str(tot2[1]) + "/" + str(s_wr))

def a5():
    w = world(forests=False, **TOX)
    for _ in range(150):
        w.step()
    stage(w, ["p_demand", "p_grant", "p_apply"])
    a5_body(w, "mk=" + str(w.p.tox_mk16))
    sa0 = dict(TOX)
    sa0["tox_mk16"] = 0
    w2 = world(forests=False, **sa0)
    for _ in range(150):
        w2.step()
    stage(w2, ["p_demand", "p_grant", "p_apply"])
    a5_body(w2, "mk=0")

def a6():
    w = world(**TOX)
    for _ in range(100):
        w.step()
    cost = ((w.p.cb_q * 16384) >> 16)
    ok = True
    nsteps = 0
    for i in range(20):
        P0 = w.get_parts()
        G0 = w.genome()
        r = w.step()
        nsteps += 1
        want = 0
        for j in np.nonzero(alive_mask(P0))[0]:
            want += cost * tau_of(G0, j) // 127
        if int(r["tolcost"]) != want:
            ok = False
            print("  step " + str(i) + ": tolcost=" + str(r["tolcost"]) + " want " + str(want))
    P0 = w.get_parts()
    G0 = w.genome()
    r = w.step()
    last_tc = int(r["tolcost"])
    G = w.genome()
    Gc = G.copy()
    set_tau(Gc, 0)
    w.set_genome(Gc)
    w.get_parts()
    r = w.step()
    ok = ok and int(r["tolcost"]) == 0
    check("A6 tolerance cost", ok, "checked " + str(nsteps) + " steps, cb_q=" + str(w.p.cb_q) +
          ", last normal tolcost=" + str(last_tc) + ", tau=0 step tolcost=" + str(r["tolcost"]))

def a6b():
    wa = world(**TOX)
    wb = world(**TOX)
    for _ in range(100):
        wa.step()
        wb.step()
    Ga = wa.genome().copy()
    set_tau(Ga, 0)
    wa.set_genome(Ga)
    Gb = wb.genome().copy()
    set_tau(Gb, 127)
    wb.set_genome(Gb)
    Pa0 = wa.get_parts()
    Pb0 = wb.get_parts()
    same0 = np.array_equal(Pa0, Pb0)
    stage(wa, ["p_move_death"], field_step=False)
    stage(wb, ["p_move_death"], field_step=False)
    Pa1 = wa.get_parts()
    Pb1 = wb.get_parts()
    TC = (int(wa.p.cb_q) * 16384) >> 16
    ncmp = 0
    ndiff = 0
    for i in np.nonzero((Pa1[5] == 1) & (Pb1[5] == 1))[0]:
        ncmp += 1
        if int(Pa1[4, i]) - int(Pb1[4, i]) != TC:
            ndiff += 1
    ok = bool(same0) and ncmp >= 1000 and ndiff == 0
    check("A6b tolerance paid", ok, "identical=" + str(bool(same0)) + " compared=" + str(ncmp) +
          " differ=" + str(ndiff) + " TC=" + str(TC))

BASE_G = np.zeros((30000, 3), dtype=np.uint32)
BASE_G[:, 1] = 0x40332211
BASE_G[:, 2] = 0x12345678

def a7_phase(w, need_children, check_children):
    """run steps, collecting children; check_children(w, G1, kids) -> ok."""
    nchildren = 0
    steps = 0
    while nchildren < need_children and steps < 800:
        w.set_genome(BASE_G.copy())
        P0 = w.get_parts()
        r = w.step()
        steps += 1
        P1 = w.get_parts()
        G1 = w.genome()
        kids = np.nonzero(alive_mask(P1) & ~alive_mask(P0))[0]
        if not check_children(w, G1, kids):
            return False, nchildren, steps
        nchildren += len(kids)
    return True, nchildren, steps

def a7():
    base = dict(tox_on=1, tox_hz16=0, tox_mk16=0, tox_tc16=0)
    seen = set()
    tseen = set()
    def chk1(w, G1, kids):
        ok = True
        for i in kids:
            b0 = gbytes(G1, i, 0)
            b1 = gbytes(G1, i, 1)
            tseen.add(tau_of(G1, i))
            for c in range(4):
                v = signed(b0[c])
                seen.add(v)
                if not (-4 <= v <= 4):
                    ok = False
            if b1[0] != 0x11 or b1[1] != 0x22 or b1[2] != 0x33:
                ok = False
            if not (60 <= b1[3] <= 68):
                ok = False
            if int(G1[i, 2]) != 0x12345678:
                ok = False
        return ok
    ok, n, s = a7_phase(world(seed=7, **base, chem_mut16=65536, chem_size=4, chem_jump16=0), 150, chk1)
    check("A7a mutate step", ok and n >= 150 and set(range(-4, 5)) <= seen and len(tseen) >= 5,
          "children=" + str(n) + " steps=" + str(s) + " seen=" + str(sorted(seen)) +
          " taus=" + str(sorted(tseen)))
    def chk2(w, G1, kids):
        for i in kids:
            for word in range(3):
                if int(G1[i, word]) != int(BASE_G[i, word]):
                    return False
        return True
    ok, n2, s2 = a7_phase(world(seed=8, **base, chem_mut16=0, chem_size=4, chem_jump16=0), 50, chk2)
    check("A7b no mutation", ok and n2 >= 50, "children=" + str(n2) + " steps=" + str(s2) + " genome==base for all")
    seen3 = set()
    tseen3 = set()
    def chk3(w, G1, kids):
        ok = True
        for i in kids:
            b0 = gbytes(G1, i, 0)
            b1 = gbytes(G1, i, 1)
            tseen3.add(tau_of(G1, i))
            for c in range(4):
                v = signed(b0[c])
                seen3.add(v)
                if not (-127 <= v <= 127):
                    ok = False
            if not (0 <= b1[3] <= 127):
                ok = False
            if b1[0] != 0x11 or b1[1] != 0x22 or b1[2] != 0x33:
                ok = False
            if int(G1[i, 2]) != 0x12345678:
                ok = False
        return ok
    ok, n3, s3 = a7_phase(world(seed=9, **base, chem_mut16=0, chem_size=4, chem_jump16=65536), 50, chk3)
    check("A7c jump", ok and n3 >= 50 and len(seen3) > 40 and len(tseen3) > 20,
          "children=" + str(n3) + " steps=" + str(s3) + " distinct gains values=" + str(len(seen3)) +
          " distinct taus=" + str(len(tseen3)))

def a7d():
    base = dict(tox_on=1, tox_hz16=0, tox_mk16=0, tox_tc16=0)
    totbytes = 0
    changed = 0
    nkids = 0
    def chk4(w, G1, kids):
        nonlocal totbytes, changed, nkids
        ok = True
        for i in kids:
            b0 = gbytes(G1, i, 0)
            b1 = gbytes(G1, i, 1)
            if int(G1[i, 2]) != 0x12345678:
                ok = False
            if b1[0] != 0x11 or b1[1] != 0x22 or b1[2] != 0x33:
                ok = False
            n = sum(1 for v in b0 if v != 0)
            if b1[3] != 64:
                n += 1
            totbytes += 5
            changed += n
            nkids += 1
        return ok
    ok, n, s = a7_phase(world(seed=10, **base, chem_mut16=6554, chem_size=4, chem_jump16=0), 150, chk4)
    share = (changed / totbytes) if totbytes else 0.0
    check("A7d partial chance", ok and nkids >= 150 and 0.03 <= share <= 0.20,
          "children=" + str(nkids) + " bytes=" + str(totbytes) + " changed=" + str(changed) +
          " share=" + str(round(share, 4)))

def a8():
    w = world(**TOX)
    P = w.get_parts()
    for s in range(P.shape[1]):
        P[11, s] = (int(P[11, s]) + int(P[14, s])) & 0xFFFFFFFF
        P[14, s] = 0
    w.set_parts(P)
    ok = True
    bad = 0
    for i in range(300):
        r = w.step()
        if int(r["made_out"]) != 0 or int(r["error"]) != 0:
            bad += 1
            ok = False
    check("A8 nobody makes toxin", ok, "bad steps=" + str(bad) + "/300 (made_out==0 and error==0 every step)")

def a9():
    w = world(tox_on=1, tox_hz16=0, tox_mk16=65536, tox_tc16=16384)
    ok = True
    s_m = s_tc = 0
    bad = 0
    for i in range(300):
        r = w.step()
        s_m += int(r["made_out"])
        s_tc += int(r["tolcost"])
        if int(r["harm_out"]) != 0 or int(r["toxused_out"]) != 0 or int(r["error"]) != 0:
            bad += 1
            ok = False
    check("A9 harmless toxin", ok and s_m > 0 and s_tc > 0,
          "bad=" + str(bad) + "/300 made=" + str(s_m) + " tolcost=" + str(s_tc))

def main():
    for fn in (a1, a2, a3, a3b, a4, a5, a6, a6b, a7, a7d, a8, a9):
        try:
            fn()
        except Exception as e:
            check(fn.__name__, False, "EXCEPTION: " + repr(e))
    allok = all(ok for _, ok in RESULTS)
    print("SA PROOF OK" if allok else "SA PROOF FAILED")
    sys.exit(0 if allok else 1)

if __name__ == "__main__":
    main()
