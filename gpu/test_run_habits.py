# test_run_habits.py -- a small study run from the command line with everything that runs by itself: the launch check, the
# speed log, the after-run check and the closed numbers. The world must come out as it does without them.
# Prints RUN HABITS OK only if all pass.
# It makes real (small) worlds on the graphics card: book the card, and have no local model loaded.
import csv
import gc as gc_mod
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout
import kin_tmp; kin_tmp.use()

import numpy as np

import bp_detect as bd
import bp_terrain
import gene_report
import globe_gpu
import launch_check
import savegame
import study_page
import tr1_world

bd.DAY = bd.EVERY = 20   # short days: this test is about what stands around the run
bp_terrain.CLOSE_STEPS = 10
root = tempfile.mkdtemp(prefix="habits_")   # a stand-in for the repo
study_page.REPO = root
import run_check
run_check.REPO = root
out = os.path.join(root, "runs", "t")
os.makedirs(out)
page = os.path.join(root, "page.md")
# whatever else runs on this computer does not matter here
launch_check.free_ram_gb = lambda: 32.0
launch_check.graphics_used_gb = lambda: 0.0
launch_check.local_model = lambda: False
launch_check.system_drive_problems = lambda *a: None
launch_check.disk_free_gb = lambda p: 100.0

start = os.path.join(root, "start.npz")
w = globe_gpu.GpuGlobe(tr1_world.params())
for _ in range(20):
    w.step()
savegame.save(w, start)
w = None
gc_mod.collect()


def cli(f, *args):
    """(printed text, exit code, error or None) of a main() with these arguments."""
    old, sys.argv, buf, code = sys.argv, ["x"] + [str(a) for a in args], io.StringIO(), None
    try:
        with redirect_stdout(buf):
            f()
    except SystemExit as e:
        code = e.code
    except Exception as e:
        code = e
    finally:
        sys.argv = old
    return buf.getvalue(), code


BASE = ("--start", start, "--arm", "nat", "--days", 2, "--out", out, "--genes", 5, "--bonds", "free", "--closeups", "1")

# 1. No bets: nothing starts.
text, code = cli(bp_terrain.main, *BASE, "--name", "a")
assert code == 4 and "NOT STARTED" in text and "--study" in text, (code, text)
open(page, "w").write(study_page.TEMPLATE)
text, code = cli(bp_terrain.main, *BASE, "--name", "a", "--study", page)
assert code == 4 and "Jay's bet" in text and "Claude's bet" in text, (code, text)
assert os.listdir(out) == [], os.listdir(out)
print("OK 1 refused without bets")

# 2. With bets: it runs, and the world, the tables and the genes are those of a run without any of this.
filled = study_page.TEMPLATE.replace("| Jay | ?", "| Jay | 60 %").replace("| Claude | ?", "| Claude | 75 %")
open(page, "w").write(filled)
text, code = cli(bp_terrain.main, *BASE, "--name", "a", "--study", page)
assert code is None and "LAUNCH CHECK a: OK" in text and "AFTER-RUN CHECK a: OK" in text, text
assert "SPEED a:" in text and "Next: Jay watches the films first" in text, text
plain = os.path.join(root, "plain")
bp_terrain.run(start, "nat", 2, plain, "a", closeups=(1,), genes=5, bonds="free")
with np.load(os.path.join(out, "a-world.npz"), allow_pickle=True) as x, np.load(os.path.join(plain, "a-world.npz"), allow_pickle=True) as y:
    assert sorted(x.files) == sorted(y.files) and len(x.files) > 10
    for k in x.files:
        assert x[k].dtype == y[k].dtype and np.array_equal(x[k], y[k]), k
for end in (".csv", "-days.csv", "-fams.csv", "-bodies.csv", "-film.bin", "-bodies-film.bin", "-close-d01.bin"):
    with open(os.path.join(out, "a" + end), "rb") as f, open(os.path.join(plain, "a" + end), "rb") as g:
        assert f.read() == g.read(), end
print("OK 2 the same world")

# 3. What it wrote down.
doc = json.load(open(os.path.join(out, "a.json")))
assert doc["study"] == "page.md" and doc["bets"] == dict(jay="60 %", claude="75 %") and doc["speed"]["steps"] == 2 * bd.DAY, doc
rows = list(csv.DictReader(open(os.path.join(root, "runs", "speed-log.csv"))))
assert len(rows) == 1 and rows[0]["run"] == "a" and rows[0]["bonds"] == "free" and rows[0]["days"] == "2", rows
assert rows[0]["brains"] == "v2" and rows[0]["together"] == "0" and float(rows[0]["ms_step"]) > 0, rows
assert os.listdir(os.path.join(root, "runs", ".live")) == []
print("OK 3 records")

# 4. The numbers stay closed until Jay's notes are there, and when a bet was changed afterwards.
READ = (os.path.join(out, "a"), "--idle", "1-9", "--first", 1, "--last", 2)
text, code = cli(gene_report.main, *READ)
assert code == 6 and "GENE REPORT" not in text, (code, text)
seen = filled.replace("## Result", "They move together.\n\n## Result")
open(page, "w").write(seen.replace("60 %", "90 %"))
text, code = cli(gene_report.main, *READ)
assert code == 6 and "changed since" in text, (code, text)
open(page, "w").write(seen)
text, code = cli(gene_report.main, *READ)
assert code is None and "GENE REPORT" in text, (code, text)
print("OK 4 closed numbers")

# 5. Going on with a run: the same study without asking again; failing pictures still get a speed row and a check.
bp_terrain.film.movie = None
text, code = cli(bp_terrain.main, "--extend", "a", "--days", 1, "--out", out)
assert isinstance(code, TypeError), code   # the bodies film stops the program, after the world and the .json are saved
assert "LAUNCH CHECK a-x: OK" in text and "SPEED a-x:" in text and "the run stopped: TypeError" in text, text
assert "AFTER-RUN CHECK a-x:" in text and "missing: a-x-film.mp4" in text, (code, text)
assert json.load(open(os.path.join(out, "a-x.json")))["study"] == "page.md"
print("OK 5 extend, failed pictures")
print("RUN HABITS OK")
