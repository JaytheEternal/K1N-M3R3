# bp_detect.py -- detect-first runner (spec BP-1 v1.2 DETECT FIRST: D1 invasion, D2 niche, D3 pick).
# Imports: argparse, dataclasses, json, os, sys, numpy as np, globe_cpu as gc, globe_gpu as gg,
# gate1_run as gr, savegame.
import argparse
import dataclasses
import json
import os
import sys
import tempfile

import numpy as np

import globe_cpu as gc
import globe_gpu as gg
import gate1_run as gr
import savegame

DAY = 4300      # steps per day
EVERY = 179     # steps between CSV rows
G = 4           # guilds; label 4 = generalist

COLS = ["t", "n_alive", "n_g0", "n_g1", "n_g2", "n_g3", "n_gen",
        "b_g0", "b_g1", "b_g2", "b_g3", "b_gen", "invalid"]

# Run order fixes the rng seed of every run: rng = default_rng(1000 + index).
RUNS = ["A0", "A_INV_1", "A_STV_1", "A_INV_2", "A_STV_2", "A_INV_3", "A_STV_3",
        "B02", "B0", "B2", "B_MI_0", "B_MI_2", "B_INV_1", "B_STV_1", "B_INV_3", "B_STV_3"]


# ---------------------------------------------------------------- helpers


def pure_diet(P, i, g):
    """Guild g's pure diet: eat channel g, write channel (g + 1) % 4 (the linked ring)."""
    P[gc.ROW_A:gc.ROW_A + G, i] = 0
    P[gc.ROW_A + g, i] = 65536
    P[gc.ROW_A + G:gc.ROW_A + 2 * G, i] = 0
    P[gc.ROW_A + G + (g + 1) % G, i] = 65536


def guild_label(P, slots):
    """Label of every slot: argmax of the absorb rows if that value is >= 32768, else 4 (generalist)."""
    a = P[gc.ROW_A:gc.ROW_A + G][:, slots]
    mx = a.max(axis=0)
    am = a.argmax(axis=0)
    return np.where(mx >= 32768, am, G)


def set_founders(w, guilds):
    """Give every alive founder, in slot order, a pure diet cycling through the guild list."""
    P = w.get_parts()
    alive = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    for n, i in enumerate(alive):
        pure_diet(P, int(i), guilds[n % len(guilds)])
    w.set_parts(P)


ADD_BRAIN_SALT = 0x41444400   # 'ADD': the key of add_guild newcomers' founder brains (Claude 12/19)


def add_guild(w, g, frac, rng):
    """Revive the k = max(1, round(frac * n_alive)) lowest dead slots as guild g. Returns k."""
    P = w.get_parts()
    alive = P[gc.ROW_ALIVE] == 1
    n = int(alive.sum())
    k = max(1, int(round(frac * n)))
    slots = np.flatnonzero(~alive)[:k]
    for s in slots:
        s = int(s)
        P[gc.ROW_ALIVE, s] = 1
        P[gc.ROW_E, s] = w.p.e_init_q
        P[gc.ROW_FACE, s] = int(rng.integers(0, 6))
        P[gc.ROW_PU, s] = int(rng.integers(0, w.p.L))
        P[gc.ROW_PV, s] = int(rng.integers(0, w.p.L))
        P[gc.ROW_VU, s] = 0
        P[gc.ROW_VV, s] = 0
        P[gc.ROW_A + 2 * G:gc.ROW_A + 3 * G, s] = 0
        pure_diet(P, s, g)
    before = w.total()
    w.set_parts(P)
    rose = w.total() - before
    assert rose == len(slots) * w.p.e_init_q, \
        "add_guild energy check: total rose by %d, want %d" % (rose, len(slots) * w.p.e_init_q)
    if getattr(w, "brains", None) is not None and len(slots):
        # Claude 12/19 (Gemini review Q1): a revived slot kept the dead creature's brain (or an empty width-0
        # row). Newcomers are founders of their guild: fresh random founder brains, memories 0 (spec BV2 v2 V3,
        # Owner choice 2). The key differs per add + guild, so a slot reused from a dead founder does not get
        # that founder's birth brain back.
        w.brains.randomize(slots, key=(gc.BRAIN_KEY ^ ADD_BRAIN_SALT ^ int(g)) & 0xFFFFFFFF)
    if len(slots) < k:   # Claude 12/17: a full world cannot take the newcomers; say so instead of adding fewer
        raise RuntimeError("add_guild: only %d free slots for %d newcomers" % (len(slots), k))
    return k


def remove_writers(w, c):
    """Kill every alive creature that writes channel c (it eats channel c - 1 on the ring).
    remove_writers(w, g) removes guild g - 1, the food source of guild g: on purpose."""
    P = w.get_parts()
    alive = P[gc.ROW_ALIVE] == 1
    kill = alive & (P[gc.ROW_A + (c + 3) % G] > 0)
    P[gc.ROW_ALIVE, kill] = 0
    P[gc.ROW_E, kill] = 0
    w.set_parts(P)
    return int(kill.sum())


def run(w, name, days, outdir):
    """Run days * DAY steps; CSV row at step 0, every EVERY steps and at the end; returns (rows, n_max)."""
    lab = np.full(w.p.capacity, -1, np.int64)
    since = np.zeros(G + 1, np.int64)   # births since the previous row per label (4 = generalist)
    bad = [False]
    rows = []

    def emit():
        P = w.get_parts()
        alive = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
        lab[:] = -1
        if alive.size:
            lab[alive] = guild_label(P, alive)
        counts = [int((lab == g).sum()) for g in range(G + 1)]
        row = dict()
        row["t"] = int(w.t)
        row["n_alive"] = int(alive.size)
        row["invalid"] = 1 if bad[0] else 0
        for g in range(G):
            row["n_g" + str(g)] = counts[g]
            row["b_g" + str(g)] = int(since[g])
        row["n_gen"] = counts[G]
        row["b_gen"] = int(since[G])
        since[:] = 0
        rows.append(row)

    emit()
    n_max = 0
    steps = days * DAY
    for i in range(steps):
        r = w.step()
        n_max = max(n_max, r["n_alive"])
        for child, parent in w.last_births:
            p = int(parent)
            if lab[p] < 0:   # skip a parent the tracker lost
                continue
            since[lab[p]] += 1
            lab[int(child)] = lab[p]
        if r["error"] != 0 or r["overflow"]:   # spec B8: remember the invalid run
            bad[0] = True
        if (i + 1) % EVERY == 0 or i + 1 == steps:
            emit()

    path = os.path.join(outdir, name + ".csv")
    with open(path, "w") as fh:
        fh.write(",".join(COLS) + "\n")
        for row in rows:
            fh.write(",".join(str(row[c]) for c in COLS) + "\n")
    return rows, n_max


def day_rows(rows, t0, d):
    """Rows of day d: end(k) = index of the LAST row with t - t0 <= k * DAY (k >= 1), end(0) = 0 (the first
    row); both ends included, so the row that ends day d - 1 starts day d (Owner 12/17). Reads global DAY."""
    times = [r["t"] - t0 for r in rows]

    def end(k):
        if k <= 0:
            return 0
        i = -1
        for j, dt in enumerate(times):
            if dt <= k * DAY:
                i = j
            else:
                break
        return i

    return rows[end(d - 1):end(d) + 1]


def day_stats(rows, t0, d, g):
    """Per-day numbers of guild g (4 = generalist) on day d: n_start, n_end, nbar, growth, births_d."""
    win = day_rows(rows, t0, d)
    key = "n_g" + str(g) if g < G else "n_gen"
    bkey = "b_g" + str(g) if g < G else "b_gen"
    n_start = win[0][key]
    n_end = win[-1][key]
    nbar = float(np.mean([r[key] for r in win]))
    if nbar == 0:   # Claude 12/17: absent all day = extinct; -inf so "beats the starved control" stays decidable
        return n_start, n_end, nbar, float("-inf"), float("nan")
    growth = (n_end - n_start) / nbar
    births = float(np.sum([r[bkey] for r in win[1:]])) / nbar
    return n_start, n_end, nbar, growth, births


def world_params(version, selftest, capacity=1000000):
    split = 0 if version == "A" else 32768
    # Claude 12/17: the selftest uses the real world with short days (a small globe fills any capacity)
    p = gr.world_params(0, 0, 0, 1, 30.0, 415, 75368, capacity=capacity)
    return dataclasses.replace(p, bp_on=1, bp_link=1, bp_hz16=0, energy_cap=4.0,
                               mut_sigma=0.0, sun_split16=split)


def fmt(x):
    if x is None:
        return "-"
    if isinstance(x, float):
        return "nan" if x != x else "%.6f" % x
    return str(x)

# ---------------------------------------------------------------- runs and verdicts (Claude finished this part 12/17:
# the local agent's API connection dropped after turn 29; everything above is the local agent's)


def new_world(version, guilds, selftest, capacity=1000000):
    w = gg.GpuGlobe(world_params(version, selftest, capacity))
    set_founders(w, guilds)
    return w


def load(path):
    return savegame.load(path)[0]


def run_all(version, outdir, selftest, capacity=1000000):
    """Every run of one version; returns ({name: (rows, t0)}, the INVALID run names, nmax {name: n_max})."""
    os.makedirs(outdir, exist_ok=True)
    res = {}
    saves = {}
    nmax = {}

    def go(name, w, days, save=None):
        t0 = int(w.t)
        rows, nm = run(w, name, days, outdir)
        res[name] = (rows, t0)
        nmax[name] = nm
        if save:
            saves[save] = os.path.join(outdir, save + ".npz")
            savegame.save(w, saves[save])
        print("RUN %s days %d n_end %d n_max %d invalid %d"
              % (name, days, rows[-1]["n_alive"], nm, rows[-1]["invalid"]), flush=True)

    def rng(name):
        return np.random.default_rng(1000 + RUNS.index(name))

    if version == "A":
        go("A0", new_world("A", [0], selftest, capacity), 4, "baseA0")
        base = "baseA0"
        for g in (1, 2, 3):
            w = load(saves[base]); add_guild(w, g, 0.02, rng("A_INV_%d" % g))
            go("A_INV_%d" % g, w, 4, "baseA%d" % g)
            w = load(saves[base]); add_guild(w, g, 0.02, rng("A_STV_%d" % g)); remove_writers(w, g)
            go("A_STV_%d" % g, w, 2)
            base = "baseA%d" % g
    else:
        go("B02", new_world("B", [0, 2], selftest, capacity), 4, "baseB02")
        go("B0", new_world("B", [0], selftest, capacity), 4, "baseB0")
        go("B2", new_world("B", [2], selftest, capacity), 4, "baseB2")
        w = load(saves["baseB2"]); add_guild(w, 0, 0.02, rng("B_MI_0")); go("B_MI_0", w, 2)
        w = load(saves["baseB0"]); add_guild(w, 2, 0.02, rng("B_MI_2")); go("B_MI_2", w, 2)
        w = load(saves["baseB02"]); add_guild(w, 1, 0.02, rng("B_INV_1")); go("B_INV_1", w, 4, "baseB1")
        w = load(saves["baseB02"]); add_guild(w, 1, 0.02, rng("B_STV_1")); remove_writers(w, 1)
        go("B_STV_1", w, 2)
        w = load(saves["baseB1"]); add_guild(w, 3, 0.02, rng("B_INV_3")); go("B_INV_3", w, 4)
        w = load(saves["baseB1"]); add_guild(w, 3, 0.02, rng("B_STV_3")); remove_writers(w, 3)
        go("B_STV_3", w, 2)
    invalid = [n for n, (rows, _) in res.items() if any(r["invalid"] for r in rows)]
    return res, invalid, nmax


def growth(res, name, d, g):
    rows, t0 = res[name]
    return day_stats(rows, t0, d, g)[3]


def births(res, name, d, g):
    rows, t0 = res[name]
    return day_stats(rows, t0, d, g)[4]


def verdicts(version, res):
    """D1 + D2 rows per guild of one version; returns (table rows, {guild: passes})."""
    out = []
    passes = {}
    added = (1, 2, 3) if version == "A" else (1, 3)
    for g in added:
        inv, stv = "%s_INV_%d" % (version, g), "%s_STV_%d" % (version, g)
        g1, g2, s2 = growth(res, inv, 1, g), growth(res, inv, 2, g), growth(res, stv, 2, g)
        d1 = bool(g2 > 0 and g2 > s2)   # nan compares False: no growth number = FAIL
        last = res[inv][0][-1]
        share = last["n_g%d" % g] / last["n_alive"] if last["n_alive"] else 0.0
        rare = (births(res, inv, 1, g) + births(res, inv, 2, g)) / 2
        common = (births(res, inv, 3, g) + births(res, inv, 4, g)) / 2
        if share < 0.10:
            d2 = "no test"
        else:
            d2 = "PASS" if (d1 and rare > common) else "FAIL"
        passes[g] = d1 and d2 == "PASS"
        out.append(dict(version=version, guild=g, growth_1=g1, growth_2=g2, starved_growth_2=s2, rare=rare,
                        common=common, share_end=share, D1="PASS" if d1 else "FAIL", D2=d2))
    if version == "A":
        passes[0] = True
        out.insert(0, dict(version="A", guild=0, D1="base", D2="base"))
    else:
        last = res["B02"][0][-1]
        n = last["n_alive"]
        sh0 = last["n_g0"] / n if n else 0.0
        sh2 = last["n_g2"] / n if n else 0.0
        mi0, mi2 = growth(res, "B_MI_0", 2, 0), growth(res, "B_MI_2", 2, 2)
        ok = bool(sh0 >= 0.20 and sh2 >= 0.20 and mi0 > 0 and mi2 > 0)
        passes[0] = passes[2] = ok
        for g, sh, mi in ((0, sh0, mi0), (2, sh2, mi2)):
            out.insert(0 if g == 0 else 1, dict(version="B", guild=g, share_day4_B02=sh, mutual_invasion_growth_2=mi,
                                                D1="PASS" if ok else "FAIL", D2="sun-guild rule"))
    return out, passes


def pick(passB, invalid):
    if invalid:
        return "INVALID RUN " + " ".join(invalid)
    if passB is None:
        return "NO PICK (version B not run)"
    if all(passB.get(g) for g in (0, 1, 2, 3)):
        return "B"
    if passB.get(0) and passB.get(2) and (passB.get(1) or passB.get(3)):
        return "B-shallow"
    return "A"


def main_run(versions, outdir, selftest, capacity=1000000):
    table, invalid, passB = [], [], None
    nmax = {}
    for v in versions:
        res, bad, nm = run_all(v, os.path.join(outdir, v), selftest, capacity)
        invalid += bad
        nmax.update(nm)
        rows, passes = verdicts(v, res)
        table += rows
        if v == "B":
            passB = passes
    d3 = pick(passB, invalid)
    cap_reached = [n for n, m in nmax.items() if m >= capacity]
    keys = ["version", "guild", "growth_1", "growth_2", "starved_growth_2", "rare", "common", "share_end", "D1", "D2"]
    print(" | ".join(keys))
    for r in table:
        print(" | ".join(fmt(r.get(k)) for k in keys)
              + ("" if "share_day4_B02" not in r else "  (B02 day-4 share %s, mutual invasion growth_2 %s)"
                 % (fmt(r["share_day4_B02"]), fmt(r["mutual_invasion_growth_2"]))))
    with open(os.path.join(outdir, "detect.json"), "w") as fh:
        json.dump(dict(table=table, invalid=invalid, D3=d3, DAY=DAY, EVERY=EVERY,
                       capacity=capacity, cap_reached=cap_reached), fh, indent=1,
                  default=lambda x: None if x != x else x)
    if cap_reached:
        print("CAPACITY REACHED " + " ".join(cap_reached), flush=True)
    print("BP DETECT DONE " + d3, flush=True)
    return d3, invalid


def main():
    global DAY
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join("..", "runs", "bp-detect"))
    ap.add_argument("--version", default="both", choices=["A", "B", "both"])
    ap.add_argument("--capacity", type=int, default=1000000)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    versions = ["A", "B"] if a.version == "both" else [a.version]
    if a.selftest:
        DAY = 4 * EVERY   # each day holds 5 rows
        import kin_tmp; kin_tmp.use()
        out = tempfile.mkdtemp(prefix="bpdetect_")
        d3, invalid = main_run(["A", "B"], out, True, a.capacity)
        need = [os.path.join(out, "detect.json")] + [os.path.join(out, n[0], n + ".csv") for n in RUNS]
        missing = [p for p in need if not os.path.exists(p)]
        if missing or invalid:
            print("SELFTEST FAIL missing %s invalid %s" % (missing, invalid))
            sys.exit(1)
        print("BP DETECT SELFTEST OK")
        return
    os.makedirs(a.out, exist_ok=True)
    main_run(versions, a.out, False, a.capacity)


if __name__ == "__main__" and "--rescore" not in sys.argv:
    main()


# ---------------------------------------------------------------- spec BP-1 v1.2 D1 (Owner 12/17 after CS consult 12)

def read_rows(path):
    import csv
    with open(path) as fh:
        return [dict((k, int(v)) for k, v in r.items()) for r in csv.DictReader(fh)]


def day_mean(rows, d, key):
    """Mean of key over the rows of day d: day d starts at the row where day d - 1 ends (Owner 12/17)."""
    t0 = rows[0]["t"]
    w = [r[key] for r in day_rows(rows, t0, d)]
    return float(np.mean(w)) if w else 0.0


def d1_v12(inv, stv, g):
    """(a) end of day 1 >= 2 x start; (b) day-2 mean >= 0.5 x day-1 mean; (c) day-2 mean >= 3 x STV day-2 mean
    (or STV extinct on day 2). stv None = sun-guild mutual invasion (a) and (b) only."""
    k = "n_g%d" % g
    t0 = inv[0]["t"]
    end1 = [r for r in inv if r["t"] - t0 <= DAY][-1][k]
    a = end1 / inv[0][k] if inv[0][k] else 0.0
    m1, m2 = day_mean(inv, 1, k), day_mean(inv, 2, k)
    b = m2 / m1 if m1 else 0.0
    out = dict(a_day1_x=a, b_day2_over_day1=b)
    ok = a >= 2.0 and b >= 0.5
    if stv is not None:
        s2 = day_mean(stv, 2, k)
        out["c_inv_over_starved"] = (m2 / s2) if s2 else float("inf")
        ok = ok and (s2 == 0 or m2 >= 3.0 * s2)
    out["D1"] = "PASS" if ok else "FAIL"
    return out


def rescore(outdir):
    """Rescore detect.json with the v1.2 D1 (and v1.2 sun-guild mutual invasion); D2 and shares as before."""
    path = os.path.join(outdir, "detect.json")
    with open(path) as fh:
        det = json.load(fh)
    R = lambda v, n: read_rows(os.path.join(outdir, v, n + ".csv"))
    passB = {}
    for row in det["table"]:
        v, g = row["version"], row["guild"]
        if v == "A" and g == 0:
            continue
        if v == "B" and g in (0, 2):
            mi = d1_v12(R("B", "B_MI_%d" % g), None, g)
            row.update(("mi_" + k, x) for k, x in mi.items())
            row["D1"] = "PASS" if (row["share_day4_B02"] >= 0.20 and mi["D1"] == "PASS") else "FAIL"
            passB[g] = row["D1"] == "PASS"
            continue
        r = d1_v12(R(v, "%s_INV_%d" % (v, g)), R(v, "%s_STV_%d" % (v, g)), g)
        row.update(r)
        if row["share_end"] < 0.10:
            row["D2"] = "no test"
        else:
            row["D2"] = "PASS" if (r["D1"] == "PASS" and row["rare"] > row["common"]) else "FAIL"
        if v == "B":
            passB[g] = r["D1"] == "PASS" and row["D2"] == "PASS"
    det["D3_v11"] = det.get("D3")
    det["D3"] = pick(passB, det.get("invalid", []))
    det["D1_rule"] = "v1.2 (Owner 12/17, CS consult 12): day-1 doubling, day-2 mean >= half day-1 mean, >= 3x starved"
    with open(path, "w") as fh:
        json.dump(det, fh, indent=1)
    for row in det["table"]:
        print(row["version"], row["guild"], {k: (round(x, 3) if isinstance(x, float) else x) for k, x in row.items()
                                             if k[:2] in ("a_", "b_", "c_", "mi", "D1", "D2", "sh")})
    print("BP DETECT RESCORED v1.2 D3 " + det["D3"])


if __name__ == "__main__" and "--rescore" in sys.argv:
    rescore(sys.argv[sys.argv.index("--rescore") + 1])
