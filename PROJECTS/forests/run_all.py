# run_all.py -- the 51 runs of spec-FOREST-ALONE.md, part D. Processor only. The same line starts and continues them:
#   python -B run_all.py --out FOLDER --k K --e0 E0 --q0 Q0 --target T
# While it runs, FOLDER/cores.txt holds how many runs go at once. Change the number at any time: 0 = pause, 4 = go on with four.
# A run that is stopped loses at most 10 days: it goes on from its last save. Stopping this program stops its runs too.
#   --kinds main,luck   only these kinds (more can be added later in the same folder)
#   --list      shows the plan and how far each run is, starts nothing
#   --tiny      one try of every kind, seed 1, 20 days, in FOLDER/tiny (types of invade-A from made-up days): checks the machinery only
import argparse
import json
import os
import subprocess
import sys
import threading
import time

sys.dont_write_bytecode = True
import forest_alone as fa                       # sets the thread counts before numpy comes in

SIX, THREE, TWO = (1, 7, 8, 11, 12, 13), (1, 7, 8), (1, 7)
LONG, SHORT, MUT_OFF, ALONE = 1000, 300, 800, 100      # ALONE: days of the common type by itself
MOST = 6                                        # never more than half of the PC's 12 threads


def plan(T, tiny=False):
    """-> list of runs in the spec's order. run = number for the dice: long runs all 0, so the same seed shares its dice
    between main, luck, price ...; the short ones have a number for each kind, so neutral runs have luck of their own."""
    jobs = []

    def add(kind, seeds, days, run=0, tag="", **more):
        for s in seeds:
            jobs.append(dict(name=f"{kind}{tag}-seed{s}", kind=kind, seed=s, days=days, run=run, more=more))
    add("main", SIX, LONG, mutation_off_day=MUT_OFF)
    add("luck", SIX, LONG, mutation_off_day=MUT_OFF, luck=True)
    alone = 10 if tiny else ALONE
    for kind, n, kt in (("invade-A", 1, 1.0), ("invade-B", 3, 1.0), ("invade-half", 6, 0.5), ("invade-double", 8, 2.0)):
        add(kind, THREE, SHORT, n, "-tallrare", mutation=False, rare_day=alone, rare="tall", k_times=kt)
        add(kind, THREE, SHORT, n + 1, "-lowrare", mutation=False, rare_day=alone, rare="low", k_times=kt)
    add("neutral", SIX, SHORT, 5, mutation=False, rare_day=alone, start=f"two:{T}:{T}")
    add("start", TWO, LONG, tag="-low", mutation_off_day=MUT_OFF, start="all:0.5")
    add("start", TWO, LONG, tag="-tall", mutation_off_day=MUT_OFF, start="all:5")
    add("noshade", THREE, LONG, mutation_off_day=MUT_OFF, shade=False)
    add("soilfixed", TWO, LONG, mutation_off_day=MUT_OFF, soil_rule="fixed")
    assert len(jobs) == 51
    if tiny:
        jobs = [dict(j, days=20) for j in jobs if j["seed"] == 1]
    return jobs


def lines_of(out, name):
    with open(os.path.join(out, name, "days.jsonl"), encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def types_A(out, jobs, tiny):
    """The spec's rule: the 10 % and 90 % points of H in the main runs, mean of days 600 to 800. Worked out once, then kept."""
    path = os.path.join(out, "types-invade-A.json")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    first, last = (10, 20) if tiny else (600, 800)
    H = [d["globe"]["H"] for j in jobs if j["kind"] == "main" for d in lines_of(out, j["name"]) if first <= d["day"] <= last]
    lo, hi = (sum(h[p] for h in H) / len(H) for p in ("p10", "p90"))
    d = dict(p10=lo, p90=hi, low=lo, tall=hi, moved=False)
    if hi - lo < 1:
        mid = (lo + hi) / 2
        d.update(low=max(mid - 0.75, 0.0), tall=min(mid + 0.75, 6.0), moved=True)
    fa.write_text(path, json.dumps(d, indent=1) + "\n")
    return d


def pair(k):
    """Claude-Null's rule (answer 47): among heights 0 to 5, the low and tall pair whose smaller advantage when rare is the largest"""
    import csv
    sums = {}
    with open(os.path.join(fa.HERE, "income.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if float(r["through"]) == 0.5:
                sums.setdefault((int(r["others"]), int(r["own"])), []).append(float(r["income"]))
    inc = {x: sum(v) / len(v) for x, v in sums.items()}
    best = max((min(inc[a, b] - inc[a, a] - k * (b * b - a * a), k * (b * b - a * a) - inc[b, b] + inc[b, a]), a, b)
               for a in range(6) for b in range(a + 1, 6))
    return dict(low=float(best[1]), tall=float(best[2]))


def config(job, out, jobs, price, tiny):
    m = dict(job["more"])
    k = price["k"] * m.pop("k_times", 1.0)
    rare = m.pop("rare", None)
    if rare:
        T = price["target"]
        t = types_A(out, jobs, tiny) if job["kind"] == "invade-A" else dict(low=T / 2, tall=3 * T / 2)
        if job["kind"] in ("invade-half", "invade-double"):
            t = pair(k)
        other = "low" if rare == "tall" else "tall"
        m["start"] = f"two:{t[rare]}:{t[other]}"
    return fa.settings(job["seed"], job["run"], k, price["e0"], price["q0"], **m)


# ------------------------------------------------------------------ one run, in a process of its own

def child(out, text):
    """Ends at once when the parent is gone: the pipe to it closes."""
    def watch():
        sys.stdin.buffer.read()
        os._exit(9)
    threading.Thread(target=watch, daemon=True).start()
    fa.low_priority()
    d, a = json.loads(text), time.time()
    if d["forest"] is not None:
        fa.forest400(out, d["forest"], fa.Globe())
    else:
        w = fa.run(out, d["name"], d["cfg"], d["days"])
        fa.write_text(os.path.join(out, d["name"], "done.json"), json.dumps(dict(day=w.t // fa.TICKS_DAY, last_part_seconds=round(time.time() - a),
                      energy_book=w.energy_book(), wood_book=w.wood_book(), light_book=w.worst_light)) + "\n")
    sys.stdout.flush()
    os._exit(0)                                 # the watching thread still hangs on the pipe


def lock(out):
    f = open(os.path.join(out, "lock"), "a+")
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("These runs are going already in another window.")
    return f


def cores(out, start):
    path = os.path.join(out, "cores.txt")
    if not os.path.isfile(path):
        fa.write_text(path, f"{start}\n")
    try:
        with open(path, encoding="utf-8-sig") as f:
            return max(0, min(MOST, int(f.read().split()[0])))
    except (ValueError, IndexError, OSError):
        return None                             # half-written or nonsense: leave things as they are


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--out")
    for n in ("k", "e0", "q0", "target"):
        ap.add_argument("--" + n, type=float)
    ap.add_argument("--cores", type=int, default=4, help="how many at the start; later cores.txt counts")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--tiny", action="store_true")
    ap.add_argument("--kinds")
    ap.add_argument("--child")
    o = ap.parse_args()
    out = fa.out_folder(o.out)
    if o.child:
        return child(out, o.child)
    if o.tiny:
        out = fa.out_folder(os.path.join(out, "tiny"))
    price = {n: getattr(o, n) for n in ("k", "e0", "q0", "target")}
    if None in price.values():
        sys.exit("Give --k, --e0, --q0 and --target.")
    jobs = plan(price["target"], o.tiny)
    if o.kinds:
        kinds = o.kinds.split(",")
        if set(kinds) - {j["kind"] for j in jobs}:
            sys.exit("--kinds: unknown kind")
        if "invade-A" in kinds and "main" not in kinds:
            sys.exit("--kinds: invade-A needs main beside it (finished runs are not made again)")
        jobs = [j for j in jobs if j["kind"] in kinds]
    done = lambda j: os.path.isfile(os.path.join(out, j["name"], "done.json"))
    if o.list:
        for j in jobs:
            try:
                day = lines_of(out, j["name"])[-1]["day"]
            except (OSError, IndexError, ValueError):
                day = None
            print(f"{j['name']:24} {'done' if done(j) else 'waits' if day is None else f'day {day:.0f}'} of {j['days']}")
        return
    keep = lock(out)
    f_price, text = os.path.join(out, "price.json"), json.dumps(price, sort_keys=True) + "\n"
    if os.path.isfile(f_price):
        with open(f_price, encoding="utf-8") as f:
            if f.read() != text:
                sys.exit("This folder holds runs with another price: give another --out.")
    else:
        fa.write_text(f_price, text)

    def say(x):
        x = time.strftime("%m/%d %H:%M:%S ") + x
        print(x, flush=True)
        with open(os.path.join(out, "log.txt"), "a", encoding="utf-8") as f:
            f.write(x + "\n")

    forests = [dict(name=f"forest400-seed{s}", forest=s) for s in dict.fromkeys(j["seed"] for j in jobs)]
    there = lambda s: os.path.isfile(os.path.join(out, f"forest400-seed{s}.npz"))
    going, failed, want = [], set(), cores(out, o.cores)
    if want is None:                            # cores.txt holds no number
        want = max(0, min(MOST, o.cores))
    say(f"start: {sum(map(done, jobs))} of {len(jobs)} done, {want} at once, price {text.strip()}")
    while True:
        for g in going[:]:
            code = g["p"].poll()
            if code is not None:
                going.remove(g)
                g["log"].close()
                if code:
                    failed.add(g["name"])
                say(f"{g['name']}: {'FAILED, see ' + g['name'] + '.txt' if code else 'done'} after {time.time() - g['t']:.0f} s")
        new = cores(out, o.cores)
        if new is not None and new != want:
            say(f"{new} at once" if new else "paused")
            want = new
        while len(going) > want:                # the youngest goes first: it loses at most 10 days
            g = going.pop()
            g["p"].kill()
            g["p"].wait()
            g["log"].close()
            say(f"{g['name']}: set aside")
        busy = {g["name"] for g in going} | failed
        open_ = [f for f in forests if not there(f["forest"])] + [j for j in jobs if not done(j)]
        if not going and all(j["name"] in failed for j in open_):
            break
        mains = all(done(j) for j in jobs if j["kind"] == "main")
        for j in open_:
            if len(going) >= want:
                break
            if j["name"] in busy or ("kind" in j and (not there(j["seed"]) or (j["kind"] == "invade-A" and not mains))):
                continue
            d = dict(name=j["name"], forest=j.get("forest"))
            if "kind" in j:
                d.update(cfg=config(j, out, jobs, price, o.tiny), days=j["days"])
            log = open(os.path.join(out, j["name"] + ".txt"), "a", encoding="utf-8")
            p = subprocess.Popen([sys.executable, "-B", os.path.abspath(__file__), "--out", out, "--child", json.dumps(d)],
                                 stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT)
            going.append(dict(name=j["name"], p=p, t=time.time(), log=log))
            busy.add(j["name"])
        if not going and want and all(j["name"] in busy or j.get("kind") == "invade-A" or not there(j.get("seed", j.get("forest"))) for j in open_):
            break                               # only runs are left that wait for a failed one
        time.sleep(1 if o.tiny else 5)
    left = [j["name"] for j in jobs if not done(j)]
    say(f"ALL DONE: {len(jobs)} runs" if not left else f"STOPPED with {len(left)} not done: {', '.join(left)}")
    keep.close()
    sys.exit(bool(left))


if __name__ == "__main__":
    main()
