# baseline_run.py -- spec v0.5 D1: the recorded NO-BRAIN baseline (default: one sim year at the Owner world).
# Every --log-every steps one CSV row (population, births/deaths, energy error, crowds, gene averages);
# every --save-every steps a .kin save. The sim is exact, so --resume from any save gives the same rows.
#   python -B baseline_run.py                      (Owner world: N=128, sun 6000, room for 450,000, start 5)
#   python -B baseline_run.py --resume FILE.kin    (continue a run from one of its saves)
#   python -B baseline_run.py --selftest           (small world: exact-continue check, prints BASELINE SELFTEST OK)

import argparse
import contextlib
import csv
import os
import time

import numpy as np

import globe_cpu as gc
import savegame

HERE = os.path.dirname(os.path.abspath(__file__))
EATEN_COLUMNS = ["t", "n_alive", "steps", "eaten_q"]   # spec RF1: runs/<name>/eaten.csv
FAMILY_COLUMNS = ["t", "n_alive", "lineages", "top_fid", "top_share", "eff_lineages", "blocked"]   # spec LS1 F4
CROWD = 100                       # a square with >= 100 creatures counts as a crowd (as in track_clusters)


def columns(F, brains=0):
    cols = ["t", "clock", "n_alive", "births", "deaths", "max_abs_error", "sun_in",
            "crowd_squares", "max_on_square"]
    cols += [f"a{c}_mean" for c in range(F)] + [f"a{c}_sd" for c in range(F)]
    cols += [f"w{c}_mean" for c in range(F)]
    if brains:
        cols += ["split_share", "push_mean", "speed_mean"]
    return cols


def snapshot_row(world, acc):
    """One CSV row: the world now + the counts summed since the last row."""
    p = world.p
    P = world.get_parts()
    alive = P[gc.ROW_ALIVE] == 1
    n = int(alive.sum())
    sq = (P[gc.ROW_FACE, alive].astype(np.int64) * p.N * p.N
          + (P[gc.ROW_PU, alive].astype(np.int64) >> 16) * p.N
          + (P[gc.ROW_PV, alive].astype(np.int64) >> 16))
    counts = np.bincount(sq, minlength=p.S) if n else np.zeros(p.S, np.int64)
    a = P[gc.ROW_A:gc.ROW_A + p.F][:, alive].astype(np.float64) / 65536.0
    w = P[gc.row_w(p.F):gc.row_w(p.F) + p.F][:, alive].astype(np.float64) / 65536.0
    row = [world.t, gc.sim_clock(world.t, p), n, acc["births"], acc["deaths"], acc["err"], acc["sun"],
           int((counts >= CROWD).sum()), int(counts.max()) if n else 0]
    row += [f"{x:.5f}" for x in (a.mean(axis=1) if n else np.zeros(p.F))]
    row += [f"{x:.5f}" for x in (a.std(axis=1) if n else np.zeros(p.F))]
    row += [f"{x:.5f}" for x in (w.mean(axis=1) if n else np.zeros(p.F))]
    if p.brains:   # spec v0.5 V5D3: what the brains do, over the ALIVE creatures only
        O = world.last_outputs()
        if O is None or n == 0:
            row += ["0.00000", "0.00000", "0.00000"]
        else:
            Oa = O[alive]
            vu = P[gc.ROW_VU, alive].view(np.int32).astype(np.float64)
            vv = P[gc.ROW_VV, alive].view(np.int32).astype(np.float64)
            push = np.sqrt(Oa[:, 0].astype(np.float64) ** 2 + Oa[:, 1].astype(np.float64) ** 2)
            row += [f"{int((Oa[:, 2] > 0).sum()) / n:.5f}",
                    f"{float(push.mean()) * p.brain_push / 127.0:.5f}",
                    f"{float(np.sqrt(vu ** 2 + vv ** 2).mean()) / 65536.0:.5f}"]
    return row


def family_row(world, blocked):
    """Spec LS1 F4: one family.csv row: surviving families, the biggest one, effective number of families,
    and the blocked births (splitters that found no free slot) summed since the previous row."""
    alive = world.get_parts()[gc.ROW_ALIVE] == 1
    f = world.family()[alive]
    n = int(f.size)
    if n == 0:
        return [world.t, 0, 0, -1, "0.000000", "0.000", blocked]
    c = np.bincount(f)
    return [world.t, n, int((c > 0).sum()), int(np.argmax(c)), f"{c.max() / n:.6f}",
            f"{1.0 / ((c[c > 0] / n) ** 2).sum():.3f}", blocked]


def run(world, steps_to, log_path, save_dir, log_every, save_every, quiet=False):
    """Step world until world.t == steps_to, appending rows to log_path and saves to save_dir."""
    p = world.p
    os.makedirs(save_dir, exist_ok=True)
    new_file = not os.path.exists(log_path)
    eat_path = os.path.join(os.path.dirname(log_path), "eaten.csv")   # spec RF1
    eat_new = not os.path.exists(eat_path)
    has_fam = hasattr(world, "family")   # spec LS1 F4: GPU worlds only (CPU worlds: no family.csv)
    fam_path = os.path.join(os.path.dirname(log_path), "family.csv")
    fam_new = has_fam and not os.path.exists(fam_path)
    eaten = 0
    blocked = 0
    t_last = world.t
    acc = {"births": 0, "deaths": 0, "err": 0, "sun": 0}
    t0 = time.time()
    with open(log_path, "a", newline="") as fh, open(eat_path, "a", newline="") as fe,             (open(fam_path, "a", newline="") if has_fam else contextlib.nullcontext()) as ff:
        out = csv.writer(fh)
        eout = csv.writer(fe)
        fout = csv.writer(ff) if has_fam else None
        if new_file:
            out.writerow(columns(p.F, p.brains))
        if eat_new:
            eout.writerow(EATEN_COLUMNS)
        if fam_new:
            fout.writerow(FAMILY_COLUMNS)
            ff.flush()
        while world.t < steps_to:
            L = world.step()
            if L["overflow"]:   # spec CF1 G4: never run on past a wrapped number (log rows so far are already flushed)
                print(f"OVERFLOW at step {L['t']}; stopping (spec CF1 G4)", flush=True)
                raise SystemExit(5)
            acc["births"] += int(L["births"])
            acc["deaths"] += int(L["deaths"])
            acc["err"] = max(acc["err"], abs(int(L["error"])))
            acc["sun"] += int(L["sun_in"])
            eaten += int(L["absorbed"])
            if has_fam:
                blocked += max(0, int(L["n_split"]) - int(L["n_free"]))
            if world.t % log_every == 0:
                row = snapshot_row(world, acc)
                out.writerow(row)
                fh.flush()
                eout.writerow([world.t, row[2], world.t - t_last, eaten])
                fe.flush()
                eaten = 0
                t_last = world.t
                acc = {"births": 0, "deaths": 0, "err": 0, "sun": 0}
                if has_fam:
                    fout.writerow(family_row(world, blocked))
                    ff.flush()
                    blocked = 0
                if not quiet:
                    print(f"step {world.t} ({row[1]}) alive {row[2]} err {row[5]}", flush=True)
            if world.t % save_every == 0:
                savegame.save(world, os.path.join(save_dir, f"baseline_step{world.t:06d}.kin"))
        if world.t % save_every != 0:   # spec v0.5 V5D3: always save the final step too
            savegame.save(world, os.path.join(save_dir, f"baseline_step{world.t:06d}.kin"))
    return time.time() - t0


def selftest():
    """Exact continue: 300 steps straight == 150 steps, save, load, 150 more (same CSV rows)."""
    import shutil
    import tempfile
    import kin_tmp; kin_tmp.use()
    d = tempfile.mkdtemp(prefix="kin_baseline_")
    try:
        p = gc.GlobeParams(N=32, F=4, n0=5000, capacity=20000, seed=1, sun_total=4000.0)
        wA = savegame.make("gpu", p)
        run(wA, 300, os.path.join(d, "A.csv"), os.path.join(d, "A"), 50, 150, quiet=True)
        wB, _ = savegame.load(os.path.join(d, "A", "baseline_step000150.kin"), "gpu")
        run(wB, 300, os.path.join(d, "B.csv"), os.path.join(d, "B"), 50, 150, quiet=True)
        with open(os.path.join(d, "A.csv")) as fa, open(os.path.join(d, "B.csv")) as fb:
            ra, rb = list(csv.reader(fa)), list(csv.reader(fb))
        if len(ra) != 7 or [r[0] for r in ra[1:]] != ["50", "100", "150", "200", "250", "300"]:
            print(f"BASELINE SELFTEST FAIL rows {[r[0] for r in ra]}")
            return 1
        if ra[4:] != rb[1:]:
            print("BASELINE SELFTEST FAIL continue from the step-150 save is not exact")
            return 1
        if any(int(r[5]) != 0 for r in ra[1:]):
            print("BASELINE SELFTEST FAIL energy error")
            return 1
        if not (int(ra[-1][2]) > 0 and float(ra[-1][9]) > 0):
            print("BASELINE SELFTEST FAIL empty world or gene columns")
            return 1
        # ---- spec v0.5 V5D3: brains block, in a fresh temp folder ----
        db = tempfile.mkdtemp(prefix="kin_brains_")
        try:
            qb = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5,
                                sun_total=6000.0, brains=1, brain_H=16)
            wa = savegame.make("gpu", qb)
            run(wa, 100, os.path.join(db, "A.csv"), os.path.join(db, "A"), 25, 40, quiet=True)
            saves = sorted(os.listdir(os.path.join(db, "A")))
            if saves != ["baseline_step000040.kin", "baseline_step000080.kin", "baseline_step000100.kin"]:
                print(f"BASELINE SELFTEST FAIL brains saves {saves}")
                return 1
            with open(os.path.join(db, "A.csv")) as fa:
                bra = list(csv.reader(fa))
            if bra[0][-3:] != ["split_share", "push_mean", "speed_mean"]:
                print(f"BASELINE SELFTEST FAIL brains header {bra[0][-3:]}")
                return 1
            wb, _ = savegame.load(os.path.join(db, "A", "baseline_step000040.kin"), "gpu")
            run(wb, 100, os.path.join(db, "B.csv"), os.path.join(db, "B"), 25, 40, quiet=True)
            with open(os.path.join(db, "B.csv")) as fb:
                brb = list(csv.reader(fb))
            at = {r[0]: r for r in bra[1:]}
            bt = {r[0]: r for r in brb[1:]}
            if [r[0] for r in brb[1:]] != ["50", "75", "100"]:
                print(f"BASELINE SELFTEST FAIL brains rows {[r[0] for r in brb[1:]]}")
                return 1
            for t in ("50", "75", "100"):
                ra_t, rb_t = at.get(t), bt.get(t)
                if ra_t is None or rb_t is None:
                    print(f"BASELINE SELFTEST FAIL brains missing row t {t}")
                    return 1
                # B's first row (t=50) sums only the steps since the save (41..50), while A's row
                # sums the steps since its last log (26..50). births/deaths/sun_in are window sums,
                # so they necessarily differ there; every other column must match exactly.
                if t == "50":
                    same = all(x == y for i, (x, y) in enumerate(zip(ra_t, rb_t)) if i not in (3, 4, 6))
                else:
                    same = ra_t == rb_t
                if not same:
                    print(f"BASELINE SELFTEST FAIL brains rows differ at t {t}")
                    print(f"  A: {ra_t}")
                    print(f"  B: {rb_t}")
                    return 1
        finally:
            shutil.rmtree(db, ignore_errors=True)
        print(f"BASELINE SELFTEST OK rows={len(ra) - 1} alive={ra[-1][2]} clock='{ra[-1][1]}'")
        return 0
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--N", type=int, default=128)
    ap.add_argument("--n0", type=int, default=5)
    ap.add_argument("--cap", type=int, default=450000)
    ap.add_argument("--sun", type=float, default=6000.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--steps", type=int, default=0, help="stop at this step (default: one sim year)")
    ap.add_argument("--log-every", type=int, default=100)
    ap.add_argument("--save-every", type=int, default=10000)
    ap.add_argument("--brains", type=int, default=0, choices=(0, 1))
    ap.add_argument("--brain-H", type=int, default=64, dest="brain_H")
    ap.add_argument("--brain-gain", type=int, default=0, dest="brain_gain",
                    help="size-fair wiring of new brains: loop gain x100 (0 = off; 90 = every size starts near 0.9; spec v0.6 F1)")
    ap.add_argument("--brain-senses", type=int, default=0, choices=(0, 1, 2), dest="brain_senses",
                    help="senses ladder stage: 0 = S0 random number only, 1 = S1 + food slope, 2 = S1 with a random "
                    "sign (scrambled control) (GPU worlds only; spec v0.6 C1, LS1 B1)")
    ap.add_argument("--brain-noise", type=int, default=127, dest="brain_noise",
                    help="size of the slot-0 random number 0..127 (127 = today; GPU only; spec LS1 B2)")
    ap.add_argument("--brain-round", type=int, default=0, choices=(0, 1), dest="brain_round",
                    help="brain activations: 0 = floor (today), 1 = round to nearest (GPU only; spec LS1 B3)")
    ap.add_argument("--brain-const", type=int, default=0, dest="brain_const",
                    help="constant input in sense slot 3, 0..127 (0 = today; GPU only; spec LS1 B4)")
    ap.add_argument("--sense-shift", type=int, default=10, dest="sense_shift",
                    help="slope sense = |slope| >> shift (10 = today; GPU only; spec LS1 B5)")
    ap.add_argument("--brain-table", default="", dest="brain_table",
                    help="sense table rows, e.g. \"0 noise size=127; 1 slope_u food; 2 slope_v food\" "
                    "(empty = from the sense settings above; GPU only; spec FP1 S1, gpu/senses.py)")
    ap.add_argument("--energy-cap", type=float, default=0.0, dest="energy_cap",
                    help="most energy a creature can hold, x split_at (0 = no cap = today; 4 = spec FP1 D10; GPU only)")
    ap.add_argument("--forests", type=int, default=0, choices=(0, 1),
                    help="1 = forests on (spec FC); 0 = today; GPU only")
    ap.add_argument("--forest-share", type=float, default=0.5, dest="forest_share",
                    help="share of sunlight forest squares bank (spec FC D2)")
    ap.add_argument("--forest-spinup", type=float, default=0.0, dest="forest_spinup",
                    help="days of forest-only growth before step 0 (spec FC F5)")
    ap.add_argument("--chem-k", type=int, default=0, dest="chem_k",
                    help="chemistry force strength, 0 = off (spec CH1; GPU only)")
    ap.add_argument("--chem-scale", type=int, default=64, dest="chem_scale",
                    help="rel_sense scale (spec CH1; GPU only)")
    ap.add_argument("--chem-floor", type=int, default=1024, dest="chem_floor",
                    help="rel_sense floor (spec CH1; GPU only)")
    ap.add_argument("--chem-preset", type=int, default=0, choices=(0, 1, 2, 3), dest="chem_preset",
                    help="0 none, 1 A+B founders, 2 all A, 3 all B (spec CH1; GPU only)")
    ap.add_argument("--chem-gain", type=int, default=64, dest="chem_preset_gain",
                    help="preset gain size G (spec CH1; GPU only)")
    ap.add_argument("--chem-scramble", type=int, default=0, choices=(0, 1), dest="chem_scramble",
                    help="1 = chemistry push with a random sign per creature, step and axis (control; spec CH1b; GPU only)")
    ap.add_argument("--taxis", type=float, default=0.5, dest="taxis",
                    help="food smell = the built-in pull toward food (world option taxis_gain): 0 = off (no built-in "
                    "survival instinct), 0.5 = today's default; NO effect with brains on, the brain push replaces it (Owner toggle 12/13)")
    ap.add_argument("--name", default="")
    ap.add_argument("--resume", default="")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    name = a.name if a.name else ("baseline_y1" if a.brains == 0 else "brains_y1")
    if a.selftest:
        return selftest()
    if a.resume:
        world, _ = savegame.load(a.resume, "gpu")
    else:
        p = gc.GlobeParams(N=a.N, F=4, n0=a.n0, capacity=a.cap, seed=a.seed, sun_total=a.sun,
                           brains=a.brains, brain_H=a.brain_H, brain_gain=a.brain_gain, brain_senses=a.brain_senses,
                           brain_noise=a.brain_noise, brain_round=a.brain_round, brain_const=a.brain_const,
                           sense_shift=a.sense_shift, taxis_gain=a.taxis,
                           brain_table=a.brain_table, energy_cap=a.energy_cap, forests=a.forests, forest_share=a.forest_share, forest_spinup=a.forest_spinup, chem_k=a.chem_k, chem_scale=a.chem_scale, chem_floor=a.chem_floor, chem_preset=a.chem_preset, chem_preset_gain=a.chem_preset_gain, chem_scramble=a.chem_scramble)
        world = savegame.make("gpu", p)
    steps_to = a.steps if a.steps else world.p.day_steps * world.p.year_days
    root = os.path.normpath(os.path.join(HERE, ".."))
    log_path = os.path.join(root, "runs", name, "log.csv")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    save_dir = os.path.join(root, "saves", name)
    secs = run(world, steps_to, log_path, save_dir, a.log_every, a.save_every)
    print(f"BASELINE DONE step {world.t} ({gc.sim_clock(world.t, world.p)}) in {secs:.0f} s -> {log_path}")
    if hasattr(world, "headroom"):   # spec CF1 G4 (GPU worlds)
        print(f"headroom x{round(world.headroom())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
