# test_study_page.py -- study_page.py and run_check.py on made-up files.  python -B gpu/test_study_page.py
import contextlib
import io
import json
import os
import tempfile
import zipfile

import kin_tmp
import run_check
import study_page

kin_tmp.use()
REAL = study_page.REPO


def write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def quiet(f, *a, **kw):
    """(what f returned or the exit code, what it printed)"""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            got = f(*a, **kw)
        except SystemExit as e:
            got = e.code
    return got, buf.getvalue()


def page(jay="yes", claude="no", notes="12/27: they moved in groups", res="SPOTTED"):
    t = study_page.TEMPLATE.replace("| Jay | ? |", "| Jay | %s |" % jay).replace("| Claude | ? |", "| Claude | %s |" % claude)
    t = t.replace("<!-- the date, then Jay's own words; write this after watching the films -->", notes)
    return t.replace("<!-- write this after the numbers are opened -->", res)


# ---- bets
assert study_page.bets(page()) == dict(jay="yes", claude="no")
assert study_page.bets(study_page.TEMPLATE) == dict(jay=None, claude=None)
for empty in ("", "?", "-", "...", "__", "TBD", "todo", "Pending", "**?**"):
    assert study_page.bets(page(jay=empty))["jay"] is None, empty
assert study_page.bets(page(jay="no bet"))["jay"] == "no bet"
for who, key in (("**Owner**", "jay"), ("The Owner", "jay"), ("claude-heron", "claude"), ("JAY", "jay")):
    assert study_page.bets("**Bets**\n| %s | 60 %% |\n" % who)[key] == "60 %", who
assert study_page.bets("| Jay | 60 % |\n")["jay"] is None                       # no bets part
assert study_page.bets("## Better\n| Jay | 60 % |\n")["jay"] is None            # not the whole word
assert study_page.bets("We bet\n| Jay | 60 % |\n")["jay"] is None               # neither heading nor bold
assert study_page.bets("## Bets\n## Other\n| Jay | 60 % |\n")["jay"] is None    # the part ended
assert study_page.bets("## Bets\n**Other**\n| Jay | 60 % |\n")["jay"] is None
assert study_page.bets("## The bet\n| Jay |\n")["jay"] is None                  # no second cell

# ---- film notes and result
assert study_page.film_notes(page()) == "12/27: they moved in groups"
assert study_page.result(page()) == "SPOTTED"
assert study_page.film_notes(study_page.TEMPLATE) is None and study_page.result(study_page.TEMPLATE) is None
for empty in ("", "TBD", "?", "<!-- later -->", "<!-- a\nb -->\n\n-", "### Film 1\n\npending"):
    assert study_page.film_notes(page(notes=empty)) is None, empty
    assert study_page.result(page(res=empty)) is None, empty
assert study_page.film_notes("# A\n") is None and study_page.result("# A\n") is None
assert study_page.film_notes("## what the owner SAW\n### one\nmoving\n## next\n") == "### one\nmoving"
assert study_page.film_notes("## What Jay saw\n## next\nwords\n") is None
assert study_page.result("## The numbers, opened later\nup\n") == "up"
assert study_page.result("## Early result\nup\n") is None

# ---- the real pages
assert all(study_page.bets(read(os.path.join(REAL, "PROJECTS", "bonding", "stage-0a.md"))).values())
assert study_page.film_notes(read(os.path.join(REAL, "PROJECTS", "bonding", "stage-0.md")))

# ---- a made-up repo
root = tempfile.mkdtemp()
study_page.REPO = run_check.REPO = root
os.chdir(root)
write("a.md", "a\r\nb\r\n")
write("b.md", "a\nb\n")
assert study_page.sha("a.md") == study_page.sha("b.md") and len(study_page.sha("a.md")) == 12

assert "no study page" in study_page.problems_before("none.md")[0]
write("p.md", page())
assert study_page.problems_before("p.md") == []
write("p.md", page(jay="?"))
assert len(study_page.problems_before("p.md")) == 1 and "Jay's bet" in study_page.problems_before("p.md")[0]
write("p.md", page(claude="TBD"))
assert "Claude's bet" in study_page.problems_before("p.md")[0]

# ---- the gate on the numbers
run = os.path.join(root, "runs", "s", "w")
write(run + ".json", "{}")
assert study_page.numbers_open([run, run + "-nothere"]) == []
write(run + ".json", "junk{")
assert "can't be read" in study_page.numbers_open([run])[0]
write(run + ".json", json.dumps(dict(study="PROJECTS/p.md")))
assert "missing or can't be read" in study_page.numbers_open([run])[0]
pg = os.path.join(root, "PROJECTS", "p.md")
write(pg, page(notes=""))
assert "What Jay saw" in study_page.numbers_open([run])[0]
write(run + ".json", json.dumps(dict(study="PROJECTS/p.md", films=False)))
assert study_page.numbers_open([run]) == []
write(run + ".json", json.dumps(dict(study="PROJECTS\\p.md")))
write(pg, page(jay="", claude=""))
assert len(study_page.numbers_open([run])) == 2
code, out = quiet(study_page.require_open, [run])
assert code == 6 and "--open-anyway" in out and "p.md" in out
write(pg, page())
assert quiet(study_page.require_open, [run]) == (None, "")

write(run + ".json", json.dumps(dict(study="PROJECTS/p.md", bets=dict(jay="yes", claude="yes"))))   # a bet changed after the start
assert len(study_page.numbers_open([run])) == 1 and "Claude's bet" in study_page.numbers_open([run])[0]
write(run + ".json", json.dumps(dict(study="PROJECTS/p.md", bets=dict(jay=None, claude="no"))))   # started anyway, written later
assert study_page.numbers_open([run]) == []

argv = ["x", "--open-anyway", "a broken film", "y"]
assert study_page.pop_open_anyway(argv) == "a broken film" and argv == ["x", "y"]
assert study_page.pop_open_anyway(argv) is None and argv == ["x", "y"]
for bad in (["--open-anyway"], ["--open-anyway", "  "], ["--open-anyway", "--other"]):
    assert quiet(study_page.pop_open_anyway, bad)[0] == 2
study_page.note_opened([run], "why\nnot")
study_page.note_opened([run], "again")
noted = read(run + "-opened.txt").splitlines()
assert len(noted) == 2 and noted[0].endswith("UTC, why not") and noted[1].endswith(", again")

# ---- the page CLI says written or missing, never what
write("p.md", page())
code, out = quiet(study_page.main, ["p.md"])
assert code == 0 and out.count("written") == 4 and "SPOTTED" not in out and "groups" not in out
write("p.md", study_page.TEMPLATE)
code, out = quiet(study_page.main, ["p.md"])
assert code == 1 and out.count("missing") == 4
assert quiet(study_page.main, ["none.md"])[0] == 1 and quiet(study_page.main, [])[0] == 2
assert quiet(study_page.main, ["--template"]) == (0, study_page.TEMPLATE)


# ---- run_check
def table(path, head, rows):
    write(path, "".join(",".join(str(v) for v in row) + "\n" for row in [head] + rows))


def zipped(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("a.npy", "abcdefgh")


def make(name, folder=None, days=2, genes=True, bonds=True, films=True, closeups=(1,), start=0, **doc):
    """The files a good run leaves."""
    folder = os.path.join(root, "runs", folder or name)
    stem = os.path.join(folder, name)
    ext = name.endswith("-x")
    d = dict(name=name, days=days, invalid=0, **doc)
    if genes and not ext:
        d["gene_seed"] = 3
    if bonds:
        d["bonds"] = "free"
    write(stem + ".json", json.dumps(d))
    table(stem + ".csv", ["t", "invalid"], [[1, 0], [2, 0]])
    day_list = list(range(start + 1 if ext else 0, start + days + 1))
    table(stem + "-days.csv", ["day"], [[n] for n in day_list])
    ends = ["-fams.csv"]
    npz = ["-world.npz"] + ([] if ext else ["-fam.npz"])
    if genes:
        npz += ["-genes-d%02d.npz" % n for n in day_list]
    if films:
        ends += ["-film.bin", "-film.mp4", "-strip.png", "-odd.json"]
        ends += ["-close-d%02d%s" % (c, e) for c in closeups for e in (".bin", ".mp4")]
    if bonds:
        ends += ["-bodies.csv"] + (["-bodies-film.bin", "-bodies-film.mp4", "-bodies-strip.png"] if films else [])
    for end in ends:
        write(stem + end, "x")
    for end in npz:
        zipped(stem + end)
    return folder, ends + npz


folder, ends = make("good")
assert run_check.check(folder, "good", closeups=[1]) == []
for end in ends:   # every file that should be there is missed when gone, and when empty
    path = os.path.join(folder, "good" + end)
    with open(path, "rb") as fh:
        keep = fh.read()
    os.remove(path)
    assert run_check.check(folder, "good", closeups=[1]) == ["missing: good" + end], end
    write(path, "")
    assert run_check.check(folder, "good", closeups=[1]) == ["empty: good" + end], end
    with open(path, "wb") as fh:
        fh.write(keep)
for end in (".json", ".csv", "-days.csv"):
    path = os.path.join(folder, "good" + end)
    keep = read(path)
    os.remove(path)
    assert "missing: good" + end in run_check.check(folder, "good"), end
    write(path, keep)

stem = os.path.join(folder, "good")
write(stem + "-world.npz", "not a zip")
assert "can't be opened: good-world.npz" in run_check.check(folder, "good")[0]
zipped(stem + "-world.npz")
with open(stem + "-world.npz", "rb") as fh:
    broken = fh.read().replace(b"abcdefgh", b"abcdefgX")
with open(stem + "-world.npz", "wb") as fh:
    fh.write(broken)
assert run_check.check(folder, "good") == ["damaged: good-world.npz (a.npy)"]

folder, _ = make("bad")
stem = os.path.join(folder, "bad")
write(stem + ".json", json.dumps(dict(days=2, invalid=1)))
assert run_check.check(folder, "bad") == ["bad.json says the run is invalid"]
write(stem + ".json", "[1]")
assert run_check.check(folder, "bad") == ["can't be read: bad.json"]
make("bad")
table(stem + ".csv", ["invalid"], [[0], [1]])
assert "not all 0" in run_check.check(folder, "bad")[0]
table(stem + ".csv", ["invalid"], [])
assert run_check.check(folder, "bad") == ["no rows: bad.csv"]
make("bad")
for wrong in ([0, 2], [0, 1], [0, 1, 2, 3], []):
    table(stem + "-days.csv", ["day"], [[n] for n in wrong])
    assert run_check.check(folder, "bad") == ["bad-days.csv: days missing or out of order"], wrong
make("bad")
assert run_check.check(folder, "bad", closeups=[2]) == ["missing: bad-close-d02.bin", "missing: bad-close-d02.mp4"]
assert run_check.check(folder, "bad", run_errors=["film: broke"]) == ["film: broke"]

folder, _ = make("plain", genes=False, bonds=False, films=False)
assert run_check.check(folder, "plain", films=False, closeups=[1]) == []
assert run_check.check(folder, "plain") != []
folder, _ = make("nofilm", films=False)
write(os.path.join(folder, "nofilm.json"), json.dumps(dict(days=2, invalid=0, films=False, bonds="free", gene_seed=1)))
assert run_check.check(folder, "nofilm") == []

# an extension: only the later days; genes and the last day come from the run it goes on from
folder, _ = make("w")
make("w-x", folder="w", start=2)
assert run_check.check(folder, "w-x", closeups=[1]) == []
os.remove(os.path.join(folder, "w-x-genes-d03.npz"))
assert run_check.check(folder, "w-x") == ["missing: w-x-genes-d03.npz"]
table(os.path.join(folder, "w-x-days.csv"), ["day"], [[4], [5]])
assert "w-x-days.csv: days missing or out of order" in run_check.check(folder, "w-x")

# a bold note between the heading and the table does not hide the bets; a bold heading of another part ends them
table_text = "| Jay | yes | |\n| Claude | no | |\n"
assert study_page.bets("## Bets\n**Setup:** 16 days.\n" + table_text) == dict(jay="yes", claude="no")
assert study_page.bets("## Bets\n**The runs**\n" + table_text) == dict(jay=None, claude=None)

folder, _ = make("good")
outside = tempfile.mkdtemp()
assert "results are outside runs/ and the big-data folder" in run_check.check(outside, "good")
assert run_check.check(None, None) != []   # never raises

# ---- the report and its Next line
EDGES = "CUBE EDGES: not checked (KeyError)"   # the worlds here are made up, so the edge check can only say that
folder, _ = make("r", study="PROJECTS/p.md")
for text, line in ((page(notes=""), "Next: Jay watches the films first, then write down what was seen in PROJECTS/p.md"),
                   (page(res=""), "Next: write the result in PROJECTS/p.md"), (page(), None)):
    write(pg, text)
    got, out = quiet(run_check.report, folder, "r", closeups=[1])
    assert got == [] and out.splitlines() == ["AFTER-RUN CHECK r: OK", EDGES] + ([line] if line else [])
    assert read(os.path.join(folder, "r-check.txt")) == "AFTER-RUN CHECK r: OK\n" + EDGES + "\n"
folder = os.path.join(root, "runs", "good")
got, out = quiet(run_check.report, folder, "good", closeups=[3])
assert len(got) == 2 and out.startswith("AFTER-RUN CHECK good: 2 problem(s)\n") and "Next:" not in out
assert read(os.path.join(folder, "good-check.txt")) == out

assert quiet(run_check.main, [os.path.join(folder, "good"), "--closeups", "1"])[0] == 0
assert quiet(run_check.main, [os.path.join(folder, "good"), "--closeups", "1,8"])[0] == 1
assert quiet(run_check.main, [os.path.join(root, "runs", "plain", "plain"), "--no-film"])[0] == 0

# ---- unfiled
os.remove(run + ".json")   # the gate's run has a study too
write(pg, page(res=""))
write(os.path.join(root, "runs", "junk.json"), "{{{")
write(os.path.join(root, "runs", "list.json"), "[1, 2]")
write(os.path.join(root, "runs", "big.json"), json.dumps(dict(study="PROJECTS/p.md", pad="x" * 300000)))
assert run_check.unfiled(root) == ["no result yet in PROJECTS/p.md (runs: r)"]
assert quiet(run_check.main, ["--unfiled"])[1] == "no result yet in PROJECTS/p.md (runs: r)\n"
os.remove(pg)
assert run_check.unfiled(root) == ["no result yet in PROJECTS/p.md (runs: r)"]
write(pg, page())
assert run_check.unfiled(root) == []
assert run_check.unfiled(os.path.join(root, "nothing")) == []

os.chdir(REAL)   # Windows cannot remove the folder we stand in
print("STUDY PAGE OK")
