# bp_ladder.py -- D4 hz ladder runner (spec BP-1 v1.4 D4/B7): version B, spin-up mutation OFF, arms SLOW, the hz16 ladder.
# Imports: argparse, dataclasses, json, os, sys, tempfile, numpy as np, globe_cpu as gc, globe_gpu as gg,
# savegame, bp_detect as bd. bd.DAY and bd.EVERY are always read through the module (selftest sets bd.DAY).
import argparse
import dataclasses
import json
import os
import sys
import tempfile

import numpy as np

import globe_cpu as gc
import globe_gpu as gg
import savegame
import bp_detect as bd

# hz16 arms: 0, 1/64, 1/16, 1/4, 1/2 of 65536. MUT = the SLOW mutation of the study arms.
LADDER = [0, 1024, 4096, 16384, 32768]
MUT = 0.005
SCR = "scr16384"   # spec BV2 v2 V8 job (h) [R8]: the scrambled-senses arm, after the ladder (not a rung)
KEYS5 = ("n_g0", "n_g1", "n_g2", "n_g3", "n_gen")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((d for d in (os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))) if os.path.isdir(
    os.path.join(d, "bv2size"))), os.path.dirname(HERE))
# spec BV2 v2 V8 (6): the sense rows recalibrated once from the smoke's brain-era world (runs/bv2-smoke/branch.npz),
# with row 4's centre saved in the file (V10); sense-v9 (pre-brain, centre 19 by hand) is superseded.
CALIB = os.path.normpath(os.path.join(ROOT, "runs", "bv2-v2", "sense-brain", "calib.npz"))
# web of a label (labels 0, 1 = web A = 0; 2, 3 = web B = 1; 4 generalist = no web)
WEB = [0, 0, 1, 1, -1]


# ---------------------------------------------------------------- tracked run


def birth_pairs(w, births):
    """This step's (child, parent) slot pairs: a non-brain world's births log (bp_on worlds; empty when the
    world has no births log), or for a brain world the world's own births list, which the birth kernel writes
    into the brains' LIST buffer (spec v0.5 D6: GpuGlobe.step -> GpuBrainsV2.mutate_listed reads those pairs)."""
    if getattr(w, "brains", None) is None:
        return w.last_births
    n = int(births)
    if n <= 0:
        return np.zeros((0, 2), np.int64)
    raw = w.device.queue.read_buffer(w.brains.LIST, 0, 8 * n)
    return np.frombuffer(raw, np.uint32).reshape(n, 2).astype(np.int64)


def track(w, name, days, outdir, stop=None, look=None):
    """Run days * bd.DAY steps on w, tracking web-majority / web-minority tiles and births into them.
    CSV row at step 0, every bd.EVERY steps and at the end (same rhythm as bd.run). lab/tile/MAJ/MIN/EM/EN
    are computed ONLY at rows (get_parts is slow) and held until the next row; between rows a newborn
    takes its parent's label and tile. Returns the run dict (see module docstring in main). days may be a
    float (steps = int(round(days * bd.DAY))); stop, when given, is called with each non-step-0 row right
    after it is appended, and a True ends the run there (the CSV and run dict are as at a normal end).
    look (spec FILM), when given, is called as look(t, P, alive, sq) with the table every row reads anyway."""
    cap = w.p.capacity
    TPE = w.p.N // 8            # tiles per face edge (p.L = p.N * 65536, so pu >> 19 < TPE)
    NT = 6 * TPE * TPE
    COLS = ["t", "n_alive", "n_g0", "n_g1", "n_g2", "n_g3", "n_gen",
            "births", "harm", "food", "maj_A", "min_A", "maj_B", "min_B",
            "abs_mean", "abs_p10", "abs_p50", "abs_p90",   # abs_*: max absorb share (v1.4 B7)
            "a1_A", "a3_A", "a1_B", "a3_B", "invalid"]   # mean absorb weight on ch1 / ch3 per web (v1.5, report only)
    COLS += (["deaths"] + [k + s for k in ("food_", "harm_", "births_", "deaths_")   # F3-lite (v1.7, report only)
                           for s in ("g0", "g1", "g2", "g3", "gen")] + ["stock1", "stock3"]
             + [k + s for k in ("spd_", "spd2_", "own_")   # consult 23 (report only): mean |v|, mean |v|^2, and the mean
                for s in ("g0", "g1", "g2", "g3", "gen")])   # same-label creatures on a creature's square (itself too)
    lab = np.full(cap, -1, np.int64)
    tile = np.zeros(cap, np.int64)
    CW = [np.zeros(NT, np.int64), np.zeros(NT, np.int64)]
    MAJ = [np.zeros(NT, bool), np.zeros(NT, bool)]
    MIN = [np.zeros(NT, bool), np.zeros(NT, bool)]
    EM = [0, 0]
    EN = [0, 0]
    bmaj = [0, 0]
    bmin = [0, 0]
    expo_maj = [0, 0]
    expo_min = [0, 0]
    births_all = 0
    expo_all = 0
    harm = 0
    food = 0
    n_max = 0
    invalid = False
    rows = []
    acc = [0, 0, 0]   # births, harm, food since the previous CSV row
    absq = [0.0, 0.0, 0.0, 0.0]   # mean, p10, p50, p90 of the max absorb share at the last refresh
    aweb = [float("nan")] * 4     # a1_A, a3_A, a1_B, a3_B at the last refresh (v1.5 report only)
    accd = [0]                          # F3-lite: deaths since the previous row
    accb = np.zeros(5, np.int64)        # F3-lite: births per parent label (0-3 guilds, 4 generalist)
    stock = [0, 0]                      # F3-lite: field stock of channels 1 and 3 at the last refresh

    motion = [[float("nan")] * 5 for _ in range(3)]   # consult 23: spd_, spd2_, own_ per label

    def refresh():
        P = w.get_parts()
        alive = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
        lab[:] = -1
        if alive.size:
            lab[alive] = bd.guild_label(P, alive)
            pu = P[gc.ROW_PU][alive].astype(np.int64)
            pv = P[gc.ROW_PV][alive].astype(np.int64)
            face = P[gc.ROW_FACE][alive].astype(np.int64)
            tile[alive] = face * (TPE * TPE) + (pu >> 19) * TPE + (pv >> 19)
            # absorb rows renormalise to 65536 (mutate16 -> renorm16), so max row / 65536 = max share
            mx = P[gc.ROW_A:gc.ROW_A + bd.G][:, alive].max(axis=0).astype(np.float64) / 65536.0
            absq[0] = float(mx.mean())
            absq[1], absq[2], absq[3] = (float(x) for x in np.percentile(mx, [10, 50, 90]))
            wv = np.array(WEB)[lab[alive]]
            for v in (0, 1):
                m = wv == v
                for j, ch in enumerate((1, 3)):
                    aweb[2 * v + j] = (float(P[gc.ROW_A + ch][alive][m].mean()) / 65536.0
                                       if m.any() else float("nan"))
        else:
            absq[:] = [float("nan")] * 4
            aweb[:] = [float("nan")] * 4
        v2 = ((P[gc.ROW_VU][alive].astype(np.int32) / 65536.0) ** 2
              + (P[gc.ROW_VV][alive].astype(np.int32) / 65536.0) ** 2)
        sq = ((P[gc.ROW_FACE][alive].astype(np.int64) * w.p.N + (P[gc.ROW_PU][alive] >> 16)) * w.p.N
              + (P[gc.ROW_PV][alive] >> 16))
        if look is not None:
            look(int(w.t), P, alive, sq)
        for g in range(5):
            m = lab[alive] == g
            if m.any():
                here = np.bincount(sq[m], minlength=6 * w.p.N * w.p.N)
                motion[0][g] = float(np.sqrt(v2[m]).mean())
                motion[1][g] = float(v2[m].mean())
                motion[2][g] = float(here[sq[m]].mean())
            else:
                motion[0][g] = motion[1][g] = motion[2][g] = float("nan")
        tv = tile[alive]
        lv = lab[alive]
        na = np.bincount(tv, minlength=NT)
        wl = np.array(WEB)[lv]
        for v in (0, 1):
            cwv = np.bincount(tv[wl == v], minlength=NT)
            CW[v][:] = cwv
            MAJ[v] = (na > 0) & (cwv > 0.5 * na)
            MIN[v] = (na > 0) & (cwv < 0.2 * na)
            EM[v] = int(cwv[MAJ[v]].sum())
            EN[v] = int(cwv[MIN[v]].sum())
        w.set_guild_labels(np.where(lab >= 0, lab, 5))   # F3-lite: the GPU sums food / harm / deaths per label
        F = w.get_field()
        stock[0] = int(F[1].astype(np.int64).sum())
        stock[1] = int(F[3].astype(np.int64).sum())

    def emit():
        counts = [int((lab == g).sum()) for g in range(bd.G + 1)]
        row = dict()
        row["t"] = int(w.t)
        row["n_alive"] = sum(counts)
        row["invalid"] = 1 if invalid else 0
        for g in range(bd.G):
            row["n_g%d" % g] = counts[g]
        row["n_gen"] = counts[bd.G]
        row["births"] = acc[0]
        row["harm"] = acc[1]
        row["food"] = acc[2]
        row["maj_A"] = int(MAJ[0].sum())
        row["min_A"] = int(MIN[0].sum())
        row["maj_B"] = int(MAJ[1].sum())
        row["min_B"] = int(MIN[1].sum())
        row["abs_mean"], row["abs_p10"], row["abs_p50"], row["abs_p90"] = ("%.4f" % x for x in absq)
        row["a1_A"], row["a3_A"], row["a1_B"], row["a3_B"] = ("%.4f" % x for x in aweb)
        food_g, harm_g, deaths_g = w.read_guild_totals()
        row["deaths"] = accd[0]
        for g, s in enumerate(("g0", "g1", "g2", "g3", "gen")):
            row["food_" + s] = int(food_g[g])
            row["harm_" + s] = int(harm_g[g])
            row["births_" + s] = int(accb[g])
            row["deaths_" + s] = int(deaths_g[g])
        row["stock1"] = stock[0]
        row["stock3"] = stock[1]
        for k, vals in zip(("spd_", "spd2_", "own_"), motion):
            for g, s in enumerate(("g0", "g1", "g2", "g3", "gen")):
                row[k + s] = "%.4f" % vals[g]
        accd[0] = 0
        accb[:] = 0
        acc[0] = 0
        acc[1] = 0
        acc[2] = 0
        rows.append(row)

    refresh()
    emit()
    steps = int(round(days * bd.DAY))
    for i in range(steps):
        r = w.step()
        births_all += r["births"]
        expo_all += r["n_alive"]
        harm += r["harm_out"]
        food += r["absorbed"]
        acc[0] += r["births"]
        acc[1] += r["harm_out"]
        acc[2] += r["absorbed"]
        accd[0] += r["deaths"]
        n_max = max(n_max, r["n_alive"])
        if r["error"] != 0 or r["overflow"]:   # spec B8
            invalid = True
        for v in (0, 1):
            expo_maj[v] += EM[v]
            expo_min[v] += EN[v]
        lb = birth_pairs(w, r["births"])   # spec BV2 v2 V8 (h): brain worlds have no births log
        if lb.size:
            ch = lb[:, 0]
            pa = lb[:, 1]
            lp = lab[pa]
            okp = lp >= 0
            ch = ch[okp]
            pa = pa[okp]
            lp = lp[okp]
            if ch.size:
                accb += np.bincount(lp, minlength=5)[:5]
                wl = np.array(WEB)[lp]
                tp = tile[pa]
                for v in (0, 1):
                    m = wl == v
                    if m.any():
                        bmaj[v] += int(MAJ[v][tp[m]].sum())
                        bmin[v] += int(MIN[v][tp[m]].sum())
                lab[ch] = lp
                tile[ch] = tile[pa]
        if (i + 1) % bd.EVERY == 0 or i + 1 == steps:
            refresh()
            emit()
            if stop is not None and stop(rows[-1]):
                break

    path = os.path.join(outdir, name + ".csv")
    with open(path, "w") as fh:
        fh.write(",".join(COLS) + "\n")
        for row in rows:
            fh.write(",".join(str(row[c]) for c in COLS) + "\n")
    return dict(rows=rows, bmaj=bmaj, bmin=bmin, expo_maj=expo_maj, expo_min=expo_min,
                births_all=births_all, expo_all=expo_all, harm=harm, food=food,
                n_max=n_max, invalid=invalid)


# ---------------------------------------------------------------- measures and verdicts


def mean_key(key, rs):
    vals = [r[key] for r in rs]
    return float(np.mean(vals)) if vals else float("nan")


def ratio(a, b):
    return a / b if b else float("nan")


def measures(s):
    """The D4 measures of one tracked run: rate, gap, day-4 shares / cons, mean_n, harm_ratio."""
    rows = s["rows"]
    t0 = rows[0]["t"]
    d4 = bd.day_rows(rows, t0, 4)
    rate = ratio(s["births_all"], s["expo_all"])
    den_m = s["expo_maj"][0] + s["expo_maj"][1]
    den_n = s["expo_min"][0] + s["expo_min"][1]
    if den_m == 0 or den_n == 0:
        gap = float("nan")
    else:
        gap = ((s["bmaj"][0] + s["bmaj"][1]) / den_m
               - (s["bmin"][0] + s["bmin"][1]) / den_n)
    gw = [ratio(s["bmaj"][v], s["expo_maj"][v]) - ratio(s["bmin"][v], s["expo_min"][v]) for v in (0, 1)]
    na = mean_key("n_alive", d4)
    g0 = mean_key("n_g0", d4)
    g1 = mean_key("n_g1", d4)
    g2 = mean_key("n_g2", d4)
    g3 = mean_key("n_g3", d4)
    return dict(rate=rate, gap=gap, gap_A=gw[0], gap_B=gw[1],   # gap_A/B: v1.5 report only
                share_A=ratio(g0 + g1, na), share_B=ratio(g2 + g3, na),
                cons_A=ratio(g1, g0 + g1), cons_B=ratio(g3, g2 + g3),
                mean_n=mean_key("n_alive", rows[1:]), harm_ratio=ratio(s["harm"], s["food"]))


def ge(a, b):
    """a >= b with a nan on either side = False (that P FAILS)."""
    if a != a or b != b:
        return False
    return a >= b


def verdict(m, z):
    """P1, P2, P3 of one hz16 arm against z = the measures of hz16 0."""
    p1 = ge(m["gap"] - z["gap"], 0.05 * z["rate"])
    p2 = (ge(m["share_A"], 0.20) and ge(m["share_B"], 0.20)
          and ge(m["cons_A"], 0.5 * z["cons_A"]) and ge(m["cons_B"], 0.5 * z["cons_B"])
          and ge(m["mean_n"], 0.70 * z["mean_n"]))
    p3 = ge(m["harm_ratio"], 0.10)
    return p1, p2, p3


# ---------------------------------------------------------------- the brain era (spec BV2 v2 V8 job (h))


def brain_params(p, brain_h0=16):
    """The brain-era settings [R9] of one bp world: brains 1, brain_v2 1 (I 64), F5's FIXED H16 (no size step,
    no upkeep), the V4 birth counts (job (d)) and the calib table with the cover row's centre read from the calib
    file (spec V10: round(bank mean of row 4), saved by bv2_sense at every recalibration). senses is imported
    HERE: a pre-brain run must not need it."""
    import brain_v2
    import senses
    assert brain_v2.I == 64, "brain_v2.I is %d, want 64 (spec BV2 v2)" % int(brain_v2.I)
    assert p.taxis_gain == 0, "the bp world's taxis_gain is %s, want 0" % bd.fmt(p.taxis_gain)
    assert p.chem_k == 0, "the bp world's chem_k is %d, want 0" % int(p.chem_k)
    cal = np.load(CALIB)
    cal = dict((k, int(cal[k])) for k in cal.files)
    assert "cover_centre" in cal, "%s has no cover_centre (spec V10): recalibrate with bv2_sense" % CALIB
    return dataclasses.replace(p, brains=1, brain_v2=1, brain_h0=int(brain_h0), brain_round=1,
                               brain_push=0.25, brain_rate16=655, brain_size=4, brain_jump16=655,
                               brain_jump=32, brain_grow16=0, brain_bc16=0,
                               brain_table=senses.bv2_table(cal, cal["cover_centre"]))


# ---------------------------------------------------------------- main


def seeded_spinup(out, capacity, seed=1, brains=False, brain_h0=16,
                  add_stock=None, wait_days=4, spin_days=4):
    """Spec BP-1 v1.4 B7 (Owner pick 12/17, CS consult 14): the detect-first B web with mutation OFF (mut_sigma 0),
    hz 0: founders g0 + g2, 4 days; add g1 at 2%, 4 days; add g3 at 2%, then the 4-day spin-up counted from that
    last add. Each arm turns mutation SLOW on at day 0 (main). F4 (v1.6): seed sets the world seed and the add_guild
    placements (2001 / 2003 + 1000 * (seed - 1)); seed 1 is the registered D4 run, unchanged. Spec BV2 v2 V8 (h):
    brains builds this world from brain_params (recipe mutation stays OFF, as today). Consult 22 Q3b: add_stock S
    adds each consumer once its food channel stock reaches S (seed02 waits on stock1, seed1 on stock3), capped at
    wait_days, instead of after a fixed 4 days; None is today exactly, spin_days still sets the last track."""
    p = dataclasses.replace(bd.world_params("B", False, capacity), mut_sigma=0.0, seed=seed)
    if brains:
        p = brain_params(p, brain_h0)
    k = 1000 * (seed - 1)
    w = gg.GpuGlobe(p)
    bd.set_founders(w, [0, 2])

    def add_line(g, ch, last):
        """One ADD line (consult 22 Q3b): the threshold fired, or the wait_days cap."""
        value = last["stock%d" % ch]
        if value >= add_stock:
            tag = "(threshold %s)" % (add_stock,)
        else:
            tag = "(wait_days cap)"
        return "ADD g%d at t %d stock%d %d %s" % (g, w.t, ch, value, tag)

    if add_stock is None:
        track(w, "seed02", 4, out)
        bd.add_guild(w, 1, 0.02, np.random.default_rng(2001 + k))
        track(w, "seed1", 4, out)
        bd.add_guild(w, 3, 0.02, np.random.default_rng(2003 + k))
    else:
        s = track(w, "seed02", wait_days, out, stop=lambda r: r["stock1"] >= add_stock)
        bd.add_guild(w, 1, 0.02, np.random.default_rng(2001 + k))
        print(add_line(1, 1, s["rows"][-1]), flush=True)
        s = track(w, "seed1", wait_days, out, stop=lambda r: r["stock3"] >= add_stock)
        bd.add_guild(w, 3, 0.02, np.random.default_rng(2003 + k))
        print(add_line(3, 3, s["rows"][-1]), flush=True)
    return w, track(w, "spinup", spin_days, out)


def day0_shares(w):
    """Guild + generalist shares of the alive creatures of a day-0 world (v1.5 --branch rerun).
    Spec BV2 v2 V3 [N3]: the labels come from the recipes, so brains do not change them."""
    P = w.get_parts()
    alive = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    lab = bd.guild_label(P, alive)
    n = alive.size
    return dict((k, (int((lab == g).sum()) / n if n else 0.0)) for g, k in enumerate(KEYS5))


def prebrain_shares(path):
    """The day0_shares of a pre-brain d4.json (--prebrain, spec BV2 v2 V3)."""
    with open(path) as fh:
        return json.load(fh)["day0_shares"]


def share_line(label, shares):
    """One "label g0 .. g1 .. g2 .. g3 .. gen .." half of the DAY0 SHARES line (bd.fmt = %.6f floats)."""
    return label + " " + " ".join("%s %s" % (k, bd.fmt(shares.get(k, 0.0))) for k in KEYS5)


def main(out, capacity, start="seeded", branch_from=None, seed=1, ladder=None, days=4,
         brains=False, prebrain=None, brain_h0=16, add_stock=None):
    global LADDER
    if ladder is not None:   # F4 (v1.6): run only these rungs (hz 0 must be one: verdicts compare with it)
        LADDER = list(ladder)
    if brains and capacity > 1000000:   # spec BV2 v2 V5: refuse before any GPU work
        raise ValueError("--brains needs capacity <= 1000000, not %d (spec BV2 v2 V5)" % int(capacity))
    os.makedirs(out, exist_ok=True)
    if branch_from is not None:   # spec v1.5: rerun the ladder from an existing day-0 save (same branch)
        w0 = bd.load(branch_from)   # the brain mode AND the capacity come from the save, not from the CLI
        if bool(w0.p.brain_v2) != bool(brains):
            raise ValueError("%s is a %sbrain world, but --brains is %s (the save decides)"
                             % (branch_from, "" if w0.p.brain_v2 else "pre-", bool(brains)))
        shares0 = day0_shares(w0)
        saved = int(w0.p.capacity)
        del w0
        arms(out, saved, start, branch_from, shares0, None, 0, None, days=days,
             brains=brains, prebrain=prebrain)
        return
    if start == "seeded":
        w, s = seeded_spinup(out, capacity, seed, brains, brain_h0, add_stock=add_stock)
    else:
        p = dataclasses.replace(bd.world_params("B", False, capacity), mut_sigma=MUT)
        if brains:
            p = brain_params(p, brain_h0)
        w = gg.GpuGlobe(p)   # v1.2: no set_founders, the founders keep the random recipes the world gives them
        s = track(w, "spinup", 4, out)
    s1 = s
    spin_days = 4
    last = s["rows"][-1]
    n = last["n_alive"]
    consumers = ratio(last["n_g1"] + last["n_g3"], n)
    if start == "seeded":
        low = [g for g in range(4) if ratio(last["n_g%d" % g], n) < 0.02]
        if low:   # v1.3 day-0 guard: NO STUDY RUN, report, Owner decides
            savegame.save(w, os.path.join(out, "branch.npz"))
            doc = dict(start=start, capacity=capacity, day0_low_guilds=low,
                       day0_shares=dict((k, last[k] / n if n else 0.0) for k in KEYS5))
            if prebrain is not None:   # spec BV2 v2 V3 [N3]
                doc["day0_shares_prebrain"] = prebrain_shares(prebrain)
                print("DAY0 SHARES " + share_line("brain-era", doc["day0_shares"]) + " | "
                      + share_line("pre-brain", doc["day0_shares_prebrain"]), flush=True)
            if brains:
                doc["brains"] = 1
            with open(os.path.join(out, "d4.json"), "w") as fh:
                json.dump(doc, fh, indent=1)
            print("BP D4 DONE NO STUDY RUN day-0 guilds below 2%%: %s" % low, flush=True)
            return
    elif consumers < 0.02:
        s = track(w, "spinup2", 4, out)   # the same world goes on
        spin_days = 8
        last = s["rows"][-1]
        n = last["n_alive"]
    shares = dict((k, last[k] / n if n else 0.0) for k in KEYS5)
    branch = os.path.join(out, "branch.npz")
    savegame.save(w, branch)
    del w
    arms(out, capacity, start, branch, shares, s1, spin_days, s, days=days,
         brains=brains, prebrain=prebrain)


def entry(hz16, m, r, z):
    """One ladder entry of d4.json: the measures, P1-P3 against z (the hz 0 measures) and the raw sums."""
    p1, p2, p3 = verdict(m, z)
    return dict(hz16=hz16, rate=m["rate"], gap=m["gap"], share_A=m["share_A"],
                share_B=m["share_B"], cons_A=m["cons_A"], cons_B=m["cons_B"],
                mean_n=m["mean_n"], harm_ratio=m["harm_ratio"], gap_A=m["gap_A"], gap_B=m["gap_B"],
                n_max=r["n_max"], invalid=bool(r["invalid"]),
                P1="PASS" if p1 else "FAIL", P2="PASS" if p2 else "FAIL",
                P3="PASS" if p3 else "FAIL",
                bmaj=r["bmaj"], bmin=r["bmin"],
                expo_maj=r["expo_maj"], expo_min=r["expo_min"])


def arms(out, capacity, start, branch, shares, s1, spin_days, s, days=4,
         brains=False, prebrain=None):
    """The hz16 ladder from the day-0 save branch; s1 / s = the spin-up runs (None when rerun from a save).
    capacity = the SAVED world's capacity (spec BV2 v2 V8 (5)): cap_reached and the "capacity" key use it.
    brains adds the scrambled arm SCR after the ladder ([R8]: not a rung, out of the hz_mid pick and of
    invalid; it IS counted in cap_reached)."""
    ms = {}
    runs = {}
    for hz16 in LADDER:
        w = bd.load(branch)
        w.set_bp_dials(bp_hz16=hz16, mut_sigma=MUT)   # v1.4 B7: arms mutate SLOW from day 0; no other dial changes
        r = track(w, "hz%d" % hz16, days, out)
        del w
        ms[hz16] = measures(r)
        runs["hz%d" % hz16] = r
    if brains:   # [R8]: the same branch, hz16 16384 whatever the ladder holds, then the scramble ON
        w = bd.load(branch)
        w.set_bp_dials(bp_hz16=16384, mut_sigma=MUT)
        w.set_brain_scramble(1)
        r = track(w, SCR, days, out)
        del w
        ms[SCR] = measures(r)
        runs[SCR] = r
    if s1 is not None:
        runs["spinup"] = s1
    if spin_days == 8:
        runs["spinup2"] = s

    z = ms[0]
    ladder = [entry(hz16, ms[hz16], runs["hz%d" % hz16], z) for hz16 in LADDER]
    scr = None if not brains else entry(16384, ms[SCR], runs[SCR], z)

    study = ["hz%d" % hz16 for hz16 in LADDER]   # SCR stays out: the scrambled arm decides nothing
    if s1 is not None:
        study.append("spinup")
    if spin_days == 8:
        study.append("spinup2")
    invalid = [name for name in study if runs[name]["invalid"]]
    cap_reached = [name for name in study + ([SCR] if brains else []) if runs[name]["n_max"] >= capacity]
    hz_mid = None
    if not invalid:
        for hz16, e in zip(LADDER, ladder):
            if hz16 > 0 and e["P1"] == "PASS" and e["P2"] == "PASS" and e["P3"] == "PASS":
                hz_mid = hz16
                break

    doc = dict(start=start, capacity=capacity, branch=branch, spin_days=spin_days, days=days,
               day0_shares=shares, ladder=ladder, hz_mid=hz_mid, cap_reached=cap_reached,
               invalid=invalid)
    if brains:
        doc["brains"] = 1
        doc["scrambled"] = scr
        doc["scrambled_invalid"] = bool(runs[SCR]["invalid"])   # its own flag, not a rung's invalid
    if prebrain is not None:   # spec BV2 v2 V3 [N3]: day-0 shares, brain era vs pre-brain
        doc["day0_shares_prebrain"] = prebrain_shares(prebrain)
    with open(os.path.join(out, "d4.json"), "w") as fh:
        json.dump(doc, fh, indent=1, default=lambda x: None if x != x else x)
    if prebrain is not None:
        print("DAY0 SHARES " + share_line("brain-era", shares) + " | "
              + share_line("pre-brain", doc["day0_shares_prebrain"]), flush=True)
    for e in ladder:
        print("hz16 %d rate %s gap %s share_A %s share_B %s cons_A %s cons_B %s mean_n %s "
              "harm_ratio %s n_max %d invalid %d P1 %s P2 %s P3 %s"
              % (e["hz16"], bd.fmt(e["rate"]), bd.fmt(e["gap"]), bd.fmt(e["share_A"]),
                 bd.fmt(e["share_B"]), bd.fmt(e["cons_A"]), bd.fmt(e["cons_B"]),
                 bd.fmt(e["mean_n"]), bd.fmt(e["harm_ratio"]), e["n_max"], e["invalid"],
                 e["P1"], e["P2"], e["P3"]), flush=True)
    if cap_reached:
        print("CAPACITY REACHED " + " ".join(cap_reached), flush=True)
    print("BP D4 DONE " + ("hz_mid %d/65536" % hz_mid if hz_mid is not None else "NO PICK"), flush=True)


def selftest(capacity, start="seeded"):
    bd.DAY = 2 * bd.EVERY   # short days; bd.DAY is read through the module everywhere
    import kin_tmp; kin_tmp.use()
    out = tempfile.mkdtemp(prefix="bpd4_")
    main(out, capacity, start)
    need = [os.path.join(out, "spinup.csv"), os.path.join(out, "branch.npz"), os.path.join(out, "d4.json")]
    need += [os.path.join(out, "hz%d.csv" % h) for h in LADDER]
    missing = [q for q in need if not os.path.exists(q)]
    bad = ["d4.json unreadable"]
    try:
        with open(os.path.join(out, "d4.json")) as fh:
            bad = json.load(fh).get("invalid", [])
    except Exception:
        pass
    if missing or bad:
        print("BP D4 SELFTEST FAIL missing %s invalid %s" % (missing, bad))
        sys.exit(1)
    print("BP D4 SELFTEST OK")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join("..", "runs", "bp-d4"))
    ap.add_argument("--capacity", type=int, default=1000000)
    ap.add_argument("--start", default="seeded", choices=["seeded", "random"])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--branch", default=None, help="v1.5: run only the ladder from this day-0 save")
    ap.add_argument("--seed", type=int, default=1, help="F4 (v1.6): world seed of the seeded spin-up (1 = registered run)")
    ap.add_argument("--ladder", default=None, help="F4 (v1.6): comma list of hz16 rungs, e.g. 0,16384")
    ap.add_argument("--days", type=int, default=4, help="F3-lite (v1.7): days per arm (4 = registered)")
    ap.add_argument("--brains", action="store_true", help="spec BV2 v2 V8 (h): run the brain era")
    ap.add_argument("--prebrain", default=None,
                    help="spec BV2 v2 V3: a pre-brain d4.json; report the day-0 shares beside it")
    ap.add_argument("--brain-h0", type=int, default=16,
                    help="spec BV2 v2 V6 / V11 F5: the founders' width, the only value F5 uses")
    ap.add_argument("--add-stock", type=float, default=None,
                    help="consult 22 Q3b: add each consumer once its channel stock >= this "
                         "(None = after 4 days)")
    a = ap.parse_args()
    lad = None if a.ladder is None else [int(x) for x in a.ladder.split(",")]
    if lad is not None and lad[0] != 0:
        ap.error("--ladder must start with 0 (verdicts compare with hz 0)")
    if a.selftest:
        selftest(a.capacity, a.start)
    else:
        main(a.out, a.capacity, a.start, a.branch, a.seed, lad, a.days,
             brains=a.brains, prebrain=a.prebrain, brain_h0=a.brain_h0, add_stock=a.add_stock)