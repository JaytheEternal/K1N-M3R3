import os
import subprocess
import sys
import tempfile
import kin_tmp; kin_tmp.use()
import hashlib
import dataclasses
import numpy as np
import globe_cpu as gc
import globe_gpu as gg
import field_cpu as fc
import savegame
import bp_world

BASE = dict(N=16, F=4, n0=200, capacity=800, seed=3)
FOREST = dict(forests=1, forest_share=0.5, forest_spinup=1.0)
N = BASE["N"]
RESULTS = []


def check(name, ok, msg):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + " | " + str(msg))


def world(**kw):
    return gg.GpuGlobe(gc.GlobeParams(**dict(BASE, **kw)))


def fp(w):
    return hashlib.md5(np.ascontiguousarray(w.get_field()).tobytes()
                       + np.ascontiguousarray(w.get_parts()).tobytes()).hexdigest()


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


def full(w, n):
    for _ in range(n):
        w.step()


def nch(p):
    return int(getattr(p, "F", 4))


def hz16(p):
    return int(p.bp_hz16) if hasattr(p, "bp_hz16") else int(p.hz16)


def harm_channels(p):
    if int(p.sun_split16) > 0:
        return (1, 3)
    return (1, 2, 3)


def imm_of(a, s, noimm):
    return 0 if int(noimm) else min(65536, int(a) + int(s))


def share_of(P, i, c, p):
    if int(p.bp_on) and int(p.bp_link):
        return int(P[7 + ((c + 3) % 4), i])
    return int(P[11 + c, i])


def cell_of(P, i):
    face = int(P[6, i])
    px = int(P[0, i])
    py = int(P[1, i])
    return face * N * N + (px >> 16) * N + (py >> 16)


def expect_step(w, P0, F0):
    p = w.p
    rows = int(P0.shape[1])
    F = nch(p)
    ar = int(p.ar16)
    hz = hz16(p)
    hc = harm_channels(p)
    idx = []
    gr = []
    gh = []
    cells = []
    E0 = []
    for i in range(rows):
        if int(P0[5, i]) != 1:
            continue
        cell = cell_of(P0, i)
        for c in range(F):
            a = int(P0[7 + c, i])
            s = share_of(P0, i, c, p)
            fv = int(F0[c, cell])
            req = (fv * (a * ar)) >> 32
            if int(p.bp_on) and c in hc:
                imm = imm_of(a, s, p.bp_noimm)
                x = ((fv * ar) >> 16) * hz >> 16
                rh = (x * (65536 - imm)) >> 16
            else:
                rh = 0
            gr.append(req)
            gh.append(rh)
        idx.append(i)
        cells.append(cell)
        E0.append(int(P0[4, i]))
    gr = np.array(gr).reshape(len(idx), F)
    gh = np.array(gh).reshape(len(idx), F)
    cells = np.array(cells)
    E0 = np.array(E0, dtype=np.int64)
    dc = {}
    for k in range(len(idx)):
        cl = int(cells[k])
        for c in range(F):
            key = (cl, c)
            if key not in dc:
                dc[key] = [0, 0]
            dc[key][0] += int(gr[k, c])
            dc[key][1] += int(gh[k, c])
    grE = gr.copy()
    ghE = gh.copy()
    for k in range(len(idx)):
        cl = int(cells[k])
        for c in range(F):
            dr, dh = dc[(cl, c)]
            fv = int(F0[c, cl])
            d = dr + dh
            if d > fv:
                grE[k, c] = int(gr[k, c]) * fv // d
                ghE[k, c] = int(gh[k, c]) * fv // d
    tot = grE.sum(axis=1)
    hs = ghE.sum(axis=1)
    loss = np.minimum(hs, E0 + tot)
    Eafter = E0 + tot - loss
    return idx, grE, ghE, tot, hs, loss, Eafter


def exact_report(w, P0, F0, tot, P1, F1, exp, name, need_hs):
    idx, grE, ghE, totE, hsE, lossE, Eafter = exp
    p = w.p
    bad = 0
    for k, i in enumerate(idx):
        for c in range(nch(p)):
            if int(P1[15 + c, i]) != int(grE[k, c] + ghE[k, c]):
                bad += 1
        if int(P1[4, i]) != int(Eafter[k]):
            bad += 1
    F = nch(p)
    ncell = 6 * N * N
    gsum = np.zeros((F, ncell), dtype=np.int64)
    for k, i in enumerate(idx):
        cl = cell_of(P0, i)
        for c in range(F):
            gsum[c, cl] += int(grE[k, c] + ghE[k, c])
    dbad = int((F1.astype(np.int64) != (F0.astype(np.int64) - gsum)).sum())
    t15 = int(tot[15]) if tot.size > 15 else -1
    t16 = int(tot[16]) if tot.size > 16 else -1
    hs = int(hsE.sum())
    ls = int(lossE.sum())
    nhs = int((hsE > 0).sum())
    nls = int((lossE < hsE).sum())
    ok = (bad == 0 and dbad == 0 and t15 == ls and t16 == hs and ncell > 0)
    if need_hs:
        ok = ok and hs > 0
    msg = ("alive=" + str(len(idx)) + " badrows=" + str(bad) + " fielddiff=" + str(dbad) +
           " tot15=" + str(t15) + "/" + str(ls) + " tot16=" + str(t16) + "/" + str(hs) +
           " nhs=" + str(nhs) + " nloss_lt_hs=" + str(nls))
    check(name, ok, msg)
    return ok


def run_exact(name, kw, n):
    w = world(**kw)
    for _ in range(n):
        w.step()
    P0 = w.get_parts().copy()
    F0, tot = stage(w, ["p_demand", "p_grant", "p_apply"])
    P1 = w.get_parts()
    F1 = w.get_field()
    exp = expect_step(w, P0, F0)
    return exact_report(w, P0, F0, tot, P1, F1, exp, name, True)


def p1():
    okall = True
    for script, tail in (("test_sa.py", "SA PROOF OK"), ("fe_smoke.py", "FE SMOKE OK")):
        r = subprocess.run([sys.executable, "-B", script], cwd=os.path.dirname(os.path.abspath(__file__)),
                           capture_output=True, text=True)
        lines = [l for l in (r.stdout or "").splitlines() if l.strip()]
        last = lines[-1].strip() if lines else ""
        ok = (r.returncode == 0 and last == tail)
        okall = okall and ok
        check("P1-" + script, ok, "rc=" + str(r.returncode) + " last=" + last + " want=" + tail)
    return okall


ARMS = [dict(bp_hz16=16384),
        dict(bp_on=1, bp_hz16=16384, sun_split16=32768),
        dict(bp_on=1, bp_hz16=16384, bp_link=0),
        dict(bp_on=1, bp_hz16=16384, bp_noimm=1)]


def p2():
    okall = True
    for k, base in enumerate(ARMS):
        kw = dict(base)
        kw["bp_on"] = 1
        kw.update(FOREST)
        kw["energy_cap"] = 4
        w = world(**kw)
        eerr = 0
        ovf = 0
        hsum = 0
        tsum = 0
        for _ in range(300):
            r = w.step()
            eerr += int(r["error"])
            if r["overflow"]:
                ovf += 1
            hsum += int(r["harm_out"])
            tsum += int(r["toxused_out"])
        ok = (eerr == 0 and ovf == 0 and hsum > 0 and tsum > 0)
        okall = okall and ok
        check("P2-" + str(k), ok, "err=" + str(eerr) + " ovf=" + str(ovf) +
              " harm=" + str(hsum) + " tox=" + str(tsum))
    return okall


def p3():
    okall = True
    for k, base in enumerate(ARMS):
        for n in (50, 150):
            kw = dict(base)
            kw["bp_on"] = 1
            ok = run_exact("P3-" + str(k) + "-n" + str(n), kw, n)
            okall = okall and ok
    return okall


def edit_slots(P):
    P[8] = 40000
    P[12] = 40000
    for j in (7, 9, 10, 11, 13, 14):
        P[j] = 8512
    return P


def p4():
    okall = True
    for noimm in (0, 1):
        kw = dict(bp_on=1, bp_hz16=16384, bp_link=0, bp_noimm=noimm)
        w = world(**kw)
        for _ in range(100):
            w.step()
        P = w.get_parts()
        edit_slots(P)
        w.set_parts(P)
        P0 = w.get_parts().copy()
        F0, tot = stage(w, ["p_demand", "p_grant", "p_apply"])
        P1 = w.get_parts()
        F1 = w.get_field()
        idx, grE, ghE, tE, hsE, lossE, Eafter = expect_step(w, P0, F0)
        bad = 0
        npos = 0
        for k, i in enumerate(idx):
            g1 = int(P1[16, i]) - int(ghE[k, 1])
            if g1 != int(grE[k, 1]):
                bad += 1
            if int(P1[16, i]) > int(grE[k, 1]):
                npos += 1
        if noimm:
            ok = bad == 0 and int(ghE[:, 1].max()) > 0 and npos > 0
        else:
            ok = bad == 0 and int(ghE[:, 1].sum()) == 0 and npos == 0
        msg = ("badch1=" + str(bad) + " maxgh1=" + str(int(ghE[:, 1].max())) +
               " sumgh1=" + str(int(ghE[:, 1].sum())) + " npos=" + str(npos))
        check("P4-noimm" + str(noimm), ok, msg)
        okall = okall and ok
        ok2 = exact_report(w, P0, F0, tot, P1, F1, expect_step(w, P0, F0),
                           "P4-eq-noimm" + str(noimm), True)
        okall = okall and ok2
    return okall


def p5():
    okall = True
    for link in (1, 0):
        for on in (1, 0):
            w = world(bp_on=on, bp_link=link, bp_hz16=0)
            for _ in range(100):
                w.step()
            stage(w, ["p_demand", "p_grant", "p_apply"])
            P1 = w.get_parts()
            _, tot2 = stage(w, ["p_write"], field_step=False)
            P2 = w.get_parts()
            wf = int(w.p.wf16)
            bad = 0
            wsum = 0
            nalive = 0
            diffrows = 0
            for i in range(int(P1.shape[1])):
                if int(P1[5, i]) != 1:
                    continue
                nalive += 1
                E = int(P1[4, i])
                amt = (E * wf) >> 16
                s = [share_of(P1, i, c, w.p) for c in range(nch(w.p))]
                wr = [(amt * s[c]) >> 16 for c in range(nch(w.p))]
                wsum += sum(wr)
                if int(P2[4, i]) != E - sum(wr):
                    bad += 1
                for j in range(4):
                    if int(P1[11 + j, i]) != int(P1[7 + ((j + 3) % 4), i]):
                        diffrows += 1
            ok = bad == 0 and int(tot2[1]) == wsum
            if on and link:
                ok = ok and diffrows > 0
            check("P5-link" + str(link) + "-on" + str(on), ok,
                  "alive=" + str(nalive) + " bad=" + str(bad) + " wsum=" + str(wsum) +
                  " tot1=" + str(int(tot2[1])) + " ringdiff=" + str(diffrows))
            okall = okall and ok
    return okall


def p6():
    gains = []
    ends = []
    start = []
    for kw in ({}, dict(sun_split16=32768), dict(sun_split16=65536)):
        w = world(**kw)
        Fs = w.get_field().astype(np.int64)
        start.append(Fs.copy())
        w.fld.step(w.t, w.K)
        Fe = w.get_field().astype(np.int64)
        ends.append(Fe.copy())
        g = (Fe - Fs).sum(axis=1)
        gains.append(g)
    A, B, C = gains
    s0 = int((start[0] != start[1]).sum() + (start[0] != start[2]).sum())
    e13 = 0
    for a in range(3):
        for b in range(a + 1, 3):
            for c in (1, 3):
                e13 += int((ends[a][c] != ends[b][c]).sum())
    ok_start = s0 == 0
    ok13 = int(((A[1] != B[1]) | (A[3] != B[3]) | (A[1] != C[1]) | (A[3] != C[3])).sum()) == 0
    tol = 1e-4 * float(A[0])
    d0b = abs((B[0] + B[2]) - (A[0] + A[2]))
    d0c = abs((C[0] + C[2]) - (A[0] + A[2]))
    ok_tol = d0b <= tol and d0c <= tol
    ok_c = int(C[0]) <= 0
    ok_b = int(B[2]) > int(A[2])
    ok = ok_start and ok13 and ok_tol and ok_c and ok_b
    check("P6-split", ok,
          "startdiff=" + str(s0) + " ch13diff=" + str(e13) + " dB=" + str(d0b) +
          " dC=" + str(d0c) + " tol=" + str(tol) + " gA0=" + str(int(A[0])) +
          " gC0=" + str(int(C[0])) + " gB2=" + str(int(B[2])) + " gA2=" + str(int(A[2])))
    wa = world()
    wb = world(sun_split16=32768)
    sa = []
    sb = []
    for _ in range(100):
        sa.append(int(wa.step()["sun_in"]))
        sb.append(int(wb.step()["sun_in"]))
    eq = sa == sb
    nd = sum(1 for x, y in zip(sa, sb) if x != y)
    check("P6-sunin", eq, "mismatches=" + str(nd) + " first=" + str(sa[:3]))
    return ok and eq


def p7():
    okall = True
    d = tempfile.mkdtemp()
    path = os.path.join(d, "bp.sv")
    S = world(bp_on=1, bp_hz16=0, sun_split16=32768, energy_cap=4, **FOREST)
    for _ in range(100):
        S.step()
    savegame.save(S, path)
    X = savegame.load(path)[0]
    for _ in range(50):
        X.step()
    for _ in range(50):
        S.step()
    eq = fp(X) == fp(S)
    check("P7a-roundtrip", eq, "fpX=" + fp(X)[:16] + " fpS=" + fp(S)[:16])
    okall = okall and eq
    X1 = savegame.load(path)[0]
    r1 = bp_world.branch(X1, bp_link=0, bp_hz16=16384)
    X1 = r1 if r1 is not None else X1
    P = X1.get_parts()
    bad = 0
    for i in range(int(P.shape[1])):
        if int(P[5, i]) != 1:
            continue
        for j in range(4):
            if int(P[11 + j, i]) != int(P[7 + ((j + 3) % 4), i]):
                bad += 1
    check("P7d-branchlink", bad == 0, "mismatched=" + str(bad))
    okall = okall and (bad == 0)
    X2 = savegame.load(path)[0]
    r2 = bp_world.branch(X2, bp_link=0, bp_hz16=16384)
    X2 = r2 if r2 is not None else X2
    e1 = 0
    o1 = 0
    for _ in range(100):
        r = X1.step()
        e1 += int(r["error"])
        if r["overflow"]:
            o1 += 1
    for _ in range(100):
        r = X2.step()
        e2 = int(r["error"])
        e1 += e2
        if r["overflow"]:
            o1 += 1
    eqb = fp(X1) == fp(X2)
    check("P7b-branchsame", eqb and e1 == 0 and o1 == 0,
          "err=" + str(e1) + " ovf=" + str(o1) + " fp1=" + fp(X1)[:16] + " fp2=" + fp(X2)[:16])
    okall = okall and (eqb and e1 == 0 and o1 == 0)
    X3 = savegame.load(path)[0]
    r3 = bp_world.branch(X3, bp_hz16=16384)
    X3 = r3 if r3 is not None else X3
    for _ in range(100):
        X3.step()
    ne = fp(X3) != fp(X1)
    check("P7c-branchdiff", ne, "fp3=" + fp(X3)[:16] + " fp1=" + fp(X1)[:16])
    okall = okall and ne
    return okall


def p8():
    w = world(bp_on=1, bp_hz16=16384, sun_split16=65536, energy_cap=4, **FOREST)
    eerr = 0
    ovf = 0
    bad = 0
    mx = 0
    q = int(w.ecap_q)
    for s in range(300):
        r = w.step()
        eerr += int(r["error"])
        if r["overflow"]:
            ovf += 1
        if (s + 1) % 50 == 0:
            P = w.get_parts()
            m = 0
            for i in range(int(P.shape[1])):
                if int(P[5, i]) == 1:
                    m = max(m, int(P[4, i]))
            mx = max(mx, m)
            if m > q:
                bad += 1
    ok = eerr == 0 and ovf == 0 and bad == 0
    check("P8-cap", ok, "err=" + str(eerr) + " ovf=" + str(ovf) + " capviol=" + str(bad) +
          " max=" + str(mx) + "/" + str(q))
    return ok


def main():
    ok = True
    ok = p1() and ok
    ok = p2() and ok
    ok = p3() and ok
    ok = p4() and ok
    ok = p5() and ok
    ok = p6() and ok
    ok = p7() and ok
    ok = p8() and ok
    print("BP PROOF OK" if ok else "BP PROOF FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
