# test_bv2_ladder.py -- spec BV2 v2 block V8 job (h) bp_ladder BRAIN-ERA OPTIONS [R4], with V3, V5, V6
# [R8, R9]; Track B. Run from gpu/ (or proofwork/bv2h):  python -B test_bv2_ladder.py  -> last line: BV2 LADDER OK
# Short days (bd.DAY = 2 * bd.EVERY, as the selftest does), capacity 200000. The a ZERO run must leave a
# pre-brain file with no "brains" and no "scrambled" key.
import io
import json
import os
import shutil
import sys
import tempfile
import kin_tmp; kin_tmp.use()
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np

import bp_detect as bd
import bp_ladder
import globe_cpu as gc
import savegame

CAP = 200000
LAD = [0, 16384]
KEYS5 = ("n_g0", "n_g1", "n_g2", "n_g3", "n_gen")
DIRS = []


def fail(msg):
    print("FAIL " + msg)
    for d in DIRS:
        shutil.rmtree(d, ignore_errors=True)
    sys.exit(1)


def newdir(tag):
    d = tempfile.mkdtemp(prefix="bvl_" + tag + "_")
    DIRS.append(d)
    return d


def load_json(path):
    with open(path) as fh:
        return json.load(fh)


def run(tag, out=None, **kw):
    """main() (LAD, 1 day, random start) in a fresh temp folder, or in `out`; returns (dir, d4.json)."""
    out = newdir(tag) if out is None else out
    kw.setdefault("start", "random")   # see the note at check a: "seeded" cannot add guilds here
    kw.setdefault("ladder", LAD)
    kw.setdefault("days", 1)
    cap = kw.pop("capacity", CAP)
    bp_ladder.main(out, cap, **kw)
    return out, load_json(os.path.join(out, "d4.json"))




bd.DAY = 2 * bd.EVERY


# --------------------------------------------------- a. ZERO: no --brains, nothing changes
# START: "seeded" is NOT usable here: this world's carrying capacity is ~200000 creatures, so a 200000
# capacity is already full when the seeded spin-up's add_guild (2% newcomers) runs, and add_guild then
# raises "only 0 free slots". "random" (the v1.2 start, no add_guild) runs at that capacity, so a and b
# both use it -- the pre-brain / brain-era comparison of the day-0 shares stays apples to apples.
out_a, a = run("a", brains=False)
if "brains" in a or "scrambled" in a:
    fail("a a pre-brain d4.json has 'brains' or 'scrambled': " + str(sorted(a)))
if a["capacity"] != CAP:
    fail("a capacity is %r, want %d" % (a["capacity"], CAP))
if set(a["day0_shares"]) != set(KEYS5) or len(a["ladder"]) != len(LAD):
    fail("a d4.json keys %s" % sorted(a))
if not os.path.exists(os.path.join(out_a, "branch.npz")):
    fail("a no branch.npz")
print("OK a ZERO: no --brains -> no 'brains' / 'scrambled' key, capacity %d" % CAP)


# --------------------------------------------------------------- b. BRAINS: the brain era runs
out_b = newdir("b")
bp_ladder.main(out_b, CAP, "random", days=1, ladder=LAD, brains=True)
b = load_json(os.path.join(out_b, "d4.json"))
if "day0_low_guilds" in b:   # allowed: the short-day guard tripped, so the arms come from the branch
    if b.get("brains") != 1:
        fail("b the NO STUDY RUN d4.json has brains %r, want 1" % b.get("brains"))
    print("OK b NO STUDY RUN: the short-day guard tripped, that d4.json still has 'brains' 1")
    bp_ladder.main(out_b, CAP, "random", days=1, ladder=LAD, brains=True,
                   branch_from=os.path.join(out_b, "branch.npz"))
    b = load_json(os.path.join(out_b, "d4.json"))
if b.get("brains") != 1:
    fail("b the brain-era d4.json has brains %r, want 1" % b.get("brains"))
if "scrambled" not in b:
    fail("b d4.json has no 'scrambled' arm")
if set(b["scrambled"]) != set(b["ladder"][0]):
    fail("b 'scrambled' keys differ from a ladder entry")
if b["scrambled_invalid"] != bool(b["scrambled"]["invalid"]):
    fail("b scrambled_invalid %r does not match the scrambled arm" % b["scrambled_invalid"])
for n in ("branch.npz", "hz0.csv", "hz16384.csv", "scr16384.csv"):
    if not os.path.exists(os.path.join(out_b, n)):
        fail("b " + n + " is missing")
if "scr16384" in b["invalid"]:
    fail("b the scrambled arm is in the ladder verdicts (invalid)")
print("OK b BRAINS: arms at hz 0 and 16384, the scr16384 arm out of the pick, brains 1")

w, _ = savegame.load(os.path.join(out_b, "branch.npz"))
if w.p.brains != 1 or int(w.p.brain_v2) != 1:
    fail("b the save is not a brain v2 world (%r %r)" % (w.p.brains, w.p.brain_v2))
want = dict(brain_scramble=0, brain_grow16=0, brain_bc16=0, brain_push=0.25, brain_round=1,
            brain_rate16=655, brain_jump=32, brain_h0=16)
for k, v in want.items():
    if getattr(w.p, k) != v:
        fail("b the save has %s %r, want %r" % (k, getattr(w.p, k), v))
if w.p.brain_table != bp_ladder.brain_params(
        bd.world_params("B", False, CAP), 16).brain_table:
    fail("b the save's brain_table is not the calib table with centre 19")
if w.p.capacity != CAP:
    fail("b the save's capacity is %r, want %d" % (w.p.capacity, CAP))
alive = np.flatnonzero(w.get_parts()[gc.ROW_ALIVE] == 1)
if alive.size == 0:
    fail("b the saved branch has no living creatures")
sizes = w.brains.get_sizes(alive)
if sizes.size != alive.size or any(int(x) != 16 for x in sizes):
    fail("b widths are %r, want all 16" % (sorted(set(int(x) for x in sizes))))
print("OK b SAVE: brain v2, F5 fixed H16, no size step / upkeep, calib table, widths all 16")


# --------------------------------------------------------- c. the capacity of a --branch rerun
out_c, c = run("c", branch_from=os.path.join(out_b, "branch.npz"), capacity=999999, brains=True)
if c["capacity"] != CAP:
    fail("c a --branch rerun wrote capacity %r, want the save's %d" % (c["capacity"], CAP))
print("OK c BRANCH CAPACITY: the rerun keeps the saved world's capacity %d" % CAP)
try:
    run("c2", branch_from=os.path.join(out_b, "branch.npz"), brains=False)
    fail("c a brain save ran with --brains off")
except ValueError:
    print("OK c BRANCH MODE: --brains off on a brain save is refused")


# ---------------------------------------------------------- d. day-0 shares vs a pre-brain run
buf = io.StringIO()
with redirect_stdout(buf):
    out_d, d = run("d", branch_from=os.path.join(out_b, "branch.npz"), brains=True,
                   prebrain=os.path.join(out_a, "d4.json"))
if d.get("day0_shares_prebrain") != a["day0_shares"]:
    fail("d day0_shares_prebrain %r does not match a's day0_shares" % d.get("day0_shares_prebrain"))
line = [ln for ln in buf.getvalue().splitlines() if ln.startswith("DAY0 SHARES")]
if len(line) != 1:
    fail("d the DAY0 SHARES line was printed %d times" % len(line))
if "brain-era" not in line[0] or "pre-brain" not in line[0] or "n_g0 " not in line[0]:
    fail("d the DAY0 SHARES line reads %r" % line[0])
print("OK d PREBRAIN: day0_shares_prebrain = the pre-brain shares, one DAY0 SHARES line printed")


# --------------------------------------------------------------- e. REFUSE: V5 caps --brains
out_e = newdir("e")
try:
    bp_ladder.main(out_e, 2000000, "seeded", days=1, ladder=LAD, brains=True)
    fail("e --brains accepted capacity 2000000")
except ValueError:
    if os.listdir(out_e):
        fail("e the refusal left files behind: %r" % os.listdir(out_e))
    print("OK e REFUSE: --brains with capacity 2000000 raises before any world is made")


# ------------------------------------------- f. add_guild newcomers get fresh founder brains (Gemini Q1)
import brain_v2
import globe_gpu as gg
w = gg.GpuGlobe(bp_ladder.brain_params(bd.world_params("B", False, CAP), 16))
bd.set_founders(w, [0, 2])
for _ in range(40):
    w.step()
before = w.get_parts()[gc.ROW_ALIVE] == 1
bd.add_guild(w, 1, 0.02, np.random.default_rng(2001))
new = np.flatnonzero((w.get_parts()[gc.ROW_ALIVE] == 1) & ~before)
if new.size == 0:
    fail("f add_guild added nobody")
W, HS = w.brains.get_rows(new)
L = brain_v2.layout_v2()
if np.any(W[:, L["OFF_H"]] != 16):
    fail("f newcomer widths %r, want all 16" % sorted(set(int(x) for x in W[:, L["OFF_H"]])))
if not W[:, :L["OFF_WHH"]].any(axis=1).all() or HS.any():
    fail("f a newcomer has an empty W_in or a non-zero memory")
del w
print("OK f ADD_GUILD: %d newcomers, all width 16 with fresh weights and memory 0" % new.size)


# ------------------------------------------------- g. sense-table layer checks (Gemini 1 and 2)
import senses
p = gc.GlobeParams(N=16, F=4, n0=200, capacity=1000, seed=3, sun_total=6000.0, brains=1, brain_v2=1,
                   brain_table="0 noise size=127; 8 clevel crowd others=1 med=1 div=1")
w = gg.GpuGlobe(p)
if not w.use_crowd:
    fail("g a crowd row with flags set did not switch the crowd pass on")
del w
try:
    senses.parse("1 rel_u energy scale=32 floor=1", 4)
    fail("g 'energy' was accepted on rel_u")
except ValueError:
    pass
print("OK g LAYERS: flags do not hide crowd; 'energy' only with clevel")


for tmp in DIRS:
    shutil.rmtree(tmp, ignore_errors=True)
print("BV2 LADDER OK")
