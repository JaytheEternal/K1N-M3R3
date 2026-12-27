"""test_push_notes.py - release due, change list, tidy list and the pre-push notes.
Only throwaway repos and temp folders are used; the real repo is read, never changed."""
import contextlib
import datetime
import io
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "gpu"))
import kin_tmp; kin_tmp.use(in_repo=True)  # noqa: E402
import push_notes as pn  # noqa: E402

failures = []


def check(name, ok, detail=""):
    print(("OK: " if ok else "FAIL: ") + name + ("" if ok else " " + repr(detail)))
    if not ok:
        failures.append(name)


T = tempfile.mkdtemp(prefix="pushnotes-")
os.environ["GIT_CEILING_DIRECTORIES"] = T   # a plain folder under T must not find the real repo
TODAY = datetime.date(2026, 12, 27)     # 6 days after 12/21/2026
SEVEN = datetime.date(2026, 12, 28)     # 7 days after


def cl(n, known=0, head="0.3.6 (next, not released)", last="0.3.5 (12/21/2026)"):
    lines = ["# What changed", "", "## " + head, "", "**The world**"]
    lines += ["- change %d" % i for i in range(n)]
    lines += ["", "**Known problems, to be fixed before release**"]
    lines += ["- problem %d" % i for i in range(known)]
    lines += ["", "## " + last, "", "First release."]
    return "\n".join(lines) + "\n"


# ---- release ----
DUE16 = ('RELEASE DUE: 16 changes wait, last release 0.3.5 was 6 days ago (12/21/2026). '
         'Ask Jay; the "next" part of CHANGELOG.md is the release text.')
check("due: 16 changes at 6 days (exact text)", pn.release_note(cl(16), TODAY) == DUE16, pn.release_note(cl(16), TODAY))
check("not due: 1 change at 6 days", pn.release_note(cl(1), TODAY) is None)
check("due: 1 change at 7 days", (pn.release_note(cl(1), SEVEN) or "").startswith("RELEASE DUE: 1 change waits"))
check("not due: 6 days is short of 7", pn.release_note(cl(3), TODAY) is None)
check("due: 7 days is enough", pn.release_note(cl(3), SEVEN) is not None)
check("not due: 0 changes at 30 days", pn.release_note(cl(0), datetime.date(2027, 1, 20)) is None)
check("due: 10 changes at 6 days", pn.release_note(cl(10), TODAY) is not None)
check("not due: 9 changes at 6 days", pn.release_note(cl(9), TODAY) is None)
check("known problems not counted (9 + 5 known, 6 days)", pn.release_note(cl(9, known=5), TODAY) is None)
check("known problems not counted (1 + 5 known, 7 days counts 1)",
      pn.release_note(cl(1, known=5), SEVEN).startswith("RELEASE DUE: 1 change waits"))
lines, due, reason = pn._release_parts(cl(2), TODAY)
check("reason text when not due", reason == "No release due: 2 changes wait, last release 0.3.5 was 6 days ago (12/21/2026).", reason)
check("not due has no lines", lines == [] and due is False)
check("version not above last", "is not above" in (pn.release_note(cl(16, head="0.3.5 (next, not released)"), TODAY) or ""))
check("bom accepted", pn.release_note("\ufeff" + cl(16), TODAY) == DUE16)
check("today=None works", isinstance(pn.release_note(cl(0), None), (str, type(None))))
check("commits_since accepted", pn.release_note(cl(16), TODAY, commits_since=["x"]) == DUE16)
check("today as datetime works", pn.release_note(cl(16), datetime.datetime(2026, 12, 27, 9, 0)) == DUE16)
for label, text in (("missing", None), ("empty", "  \n"), ("not text", 5),
                    ("no next section", "## 0.3.5 (12/21/2026)\n- a\n"),
                    ("no dated release", "## 0.3.6 (next, not released)\n- a\n"),
                    ("bad date", cl(16, last="0.3.5 (13/45/2026)")),
                    ("future date", cl(16, last="0.3.5 (12/30/2026)"))):
    note = pn.release_note(text, TODAY)
    check("unreadable: " + label, note is not None and note.startswith("RELEASE CHECK:"), note)

# the real CHANGELOG.md in the repo must parse
real = pn._read_changelog(ROOT)
check("real CHANGELOG.md is there", real is not None)
real_lines, _d, _r = pn._release_parts(real, TODAY)
check("real CHANGELOG.md parses", not any("RELEASE CHECK" in x for x in real_lines), real_lines)

# ---- change list ----
note = pn.change_list_note(["gpu/bp_terrain.py"], ["fix"])
check("change list: sim code, no changelog",
      note is not None and note.startswith("CHANGE LIST: gpu/bp_terrain.py changed but CHANGELOG.md did not.")
      and 'Change-list: none' in note, note)
check("change list: tests, checks, reports, tools, docs only -> none",
      pn.change_list_note(["gpu/test_x.py", "gpu/check_y.py", "gpu/z_report.py", "tools/foo.py", "docs.md",
                           "gpu/sub/deep.py"], ["x"]) is None)
check("change list: changelog among changes -> none",
      pn.change_list_note(["gpu/bp.py", "CHANGELOG.md"], ["x"]) is None)
check("change list: README alone", pn.change_list_note(["README.md"], ["x"]) is not None)
check("change list: wgsl", pn.change_list_note(["gpu/brain.wgsl"], ["x"]) is not None)
check("change list: windows path", pn.change_list_note(["gpu\\bp.py"], ["x"]) is not None)
check("change list: opt-out line (any case)", pn.change_list_note(["gpu/bp.py"], ["body\n\nChange-list: NONE\n"]) is None)
check("change list: opt-out must be its own line",
      pn.change_list_note(["gpu/bp.py"], ["Change-list: none please"]) is not None)
many = pn.change_list_note(["gpu/a%d.py" % i for i in range(7)], [])
check("change list: names 5 and says more", many is not None and "gpu/a4.py and 2 more changed" in many
      and "gpu/a5.py" not in many, many)
check("change list: None inputs", pn.change_list_note(None, None) is None)

# ---- git helpers ----
def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def new_repo(name):
    path = os.path.join(T, name)
    os.makedirs(path)
    git(path, "init", "-q")
    git(path, "symbolic-ref", "HEAD", "refs/heads/main")
    git(path, "config", "user.name", "Test")
    git(path, "config", "user.email", "test@example.invalid")
    git(path, "config", "commit.gpgsign", "false")
    with open(os.path.join(path, ".gitignore"), "w", encoding="utf-8") as f:
        f.write("ignored.log\n")
    with open(os.path.join(path, "a.txt"), "w", encoding="utf-8") as f:
        f.write("a\n")
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "first")
    return path


def commit_file(repo, name, msg="change"):
    with open(os.path.join(repo, name), "w", encoding="utf-8") as f:
        f.write(msg + "\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", msg)
    return git(repo, "rev-parse", "HEAD")


# ---- tidy ----
repo = new_repo("tidy")
head = git(repo, "rev-parse", "HEAD")
git(repo, "update-ref", "refs/remotes/origin/main", head)
git(repo, "branch", "done")                                  # merged: same commit as main
git(repo, "update-ref", "refs/remotes/origin/old-done", head)  # merged remote branch
git(repo, "checkout", "-q", "-b", "open")
commit_file(repo, "b.txt", "open work")                      # not merged
git(repo, "checkout", "-q", "main")
git(repo, "worktree", "add", "-q", "--detach", os.path.join(T, "wt-extra"))
with open(os.path.join(repo, "scratch.txt"), "w", encoding="utf-8") as f:
    f.write("x\n")
with open(os.path.join(repo, "ignored.log"), "w", encoding="utf-8") as f:
    f.write("x\n")
os.makedirs(os.path.join(repo, "runs", "side-by-side"))
os.makedirs(os.path.join(repo, "PROJECTS", "fast-look"))
os.makedirs(os.path.join(repo, "PROJECTS", "x-stop"))
os.makedirs(os.path.join(repo, ".kin-tmp", "old"), exist_ok=True)
os.makedirs(os.path.join(repo, "gpu"), exist_ok=True)
with open(os.path.join(repo, "gpu", "t.TW.py"), "w", encoding="utf-8") as f:
    f.write("x\n")

lines = pn.tidy_list(repo)
text = "\n".join(lines)
check("tidy: merged local branch listed", "  local branch done" in lines, lines)
check("tidy: merged remote branch listed", "  remote branch origin/old-done" in lines, lines)
check("tidy: unmerged branch not listed", "  local branch open" not in lines, lines)
check("tidy: main not listed", "  local branch main" not in lines and "  remote branch origin/main" not in lines)
check("tidy: extra worktree listed", any(l.startswith("  ") and "wt-extra" in l for l in lines), lines)
check("tidy: untracked listed", "  scratch.txt" in lines, lines)
check("tidy: ignored file not listed", "  ignored.log" not in lines)
check("tidy: leftovers listed", "  runs/side-by-side" in lines and "  PROJECTS/fast-look" in lines
      and "  PROJECTS/x-stop" in lines and "  .kin-tmp/old" in lines, lines)
check("tidy: gpu TW file is not a leftover", not any("t.TW.py" in l for l in lines[lines.index("Known leftovers:"):]), lines)
check("tidy: says listed only", "listed only; look before deleting" in text)
check("tidy: files still there", os.path.exists(os.path.join(repo, "scratch.txt"))
      and os.path.exists(os.path.join(repo, "runs", "side-by-side")))
note = pn.tidy_note(repo)
check("tidy_note: one TIDY line with counts", note is not None and note.startswith("TIDY: ") and "\n" not in note
      and "merged branches" in note and "untracked files" in note, note)

# the current branch is never listed
git(repo, "checkout", "-q", "done")
check("tidy: current branch not listed", "  local branch done" not in pn.tidy_list(repo))
git(repo, "checkout", "-q", "main")

# no origin/main: no branch list, no crash
bare = new_repo("noremote")
check("tidy: no origin/main, no branch rows",
      not any(l.startswith("  ") and "branch" in l for l in pn.tidy_list(bare)))

# a folder that is not a repo
plain = os.path.join(T, "plain")
os.makedirs(plain)
check("tidy: not a repo -> none rows", pn.tidy_note(plain) is None)
check("tidy: not a repo -> lines, no crash", isinstance(pn.tidy_list(plain), list))

# clean repo: no note
clean = new_repo("clean")
git(clean, "update-ref", "refs/remotes/origin/main", "HEAD")
check("tidy_note: clean repo -> None", pn.tidy_note(clean) is None)

# git missing: no crash, a plain line
old_path = os.environ["PATH"]
empty_dir = os.path.join(T, "nogit")
os.makedirs(empty_dir)
os.environ["PATH"] = empty_dir
try:
    check("git missing: tidy_list says so", pn.tidy_list(repo) == ["TIDY: git not found, nothing listed."])
    check("git missing: tidy_note None", pn.tidy_note(repo) is None)
    check("git missing: change list still works", pn.change_list_note(["gpu/x.py"], []) is not None)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = pn.main(["--tidy"], repo=repo)
    check("git missing: main still exits 0", rc == 0)
finally:
    os.environ["PATH"] = old_path

# ---- pre-push ----
push = new_repo("push")
with open(os.path.join(push, "CHANGELOG.md"), "w", encoding="utf-8") as f:
    f.write(cl(0))   # not due: nothing printed from release
git(push, "add", "-A")
git(push, "commit", "-q", "-m", "changelog")
git(push, "update-ref", "refs/remotes/origin/main", "HEAD")
base = git(push, "rev-parse", "HEAD")
os.makedirs(os.path.join(push, "gpu"), exist_ok=True)
sim_sha = commit_file(push, "gpu/bp_x.py", "sim change")


def run_push(stdin, root=push):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = pn.main([], stdin_text=stdin, repo=root)
    return rc, out.getvalue()


zero = "0" * 40
rc, out = run_push("refs/heads/main %s refs/heads/main %s\n" % (sim_sha, base))
check("pre-push: main push prints change list", rc == 0 and "CHANGE LIST: gpu/bp_x.py" in out, out)
rc, out = run_push("refs/heads/main %s refs/heads/main %s\n" % (sim_sha, zero))
check("pre-push: new remote main compares with origin/main", "CHANGE LIST: gpu/bp_x.py" in out, out)
rc, out = run_push("refs/heads/feat %s refs/heads/feat %s\n" % (sim_sha, base))
check("pre-push: other branch prints nothing", rc == 0 and out == "", out)
rc, out = run_push("refs/heads/main %s refs/heads/main %s\n" % (zero, base))
check("pre-push: deleting main prints nothing", rc == 0 and out == "", out)
rc, out = run_push("")
check("pre-push: no stdin prints nothing", rc == 0 and out == "")
rc, out = run_push("junk line\n")
check("pre-push: junk stdin prints nothing, exit 0", rc == 0 and out == "")
rc, out = run_push("refs/heads/main deadbeef refs/heads/main %s\n" % base)
check("pre-push: unknown commit still exits 0", rc == 0)
optout = commit_file(push, "gpu/bp_y.py", "quiet\n\nChange-list: none")
rc, out = run_push("refs/heads/main %s refs/heads/main %s\n" % (optout, sim_sha))
check("pre-push: opt-out in commit message", "CHANGE LIST" not in out, out)

# main() with broken input never raises
with contextlib.redirect_stdout(io.StringIO()) as buf:
    rc = pn.main(["--tidy"], repo=os.path.join(T, "does-not-exist"))
check("main: missing folder exits 0, no git message", rc == 0 and "git not found" not in buf.getvalue())
with contextlib.redirect_stdout(io.StringIO()) as buf:
    rc = pn.main(["--release"], repo=os.path.join(T, "does-not-exist"))
check("main: --release without changelog exits 0 and says so", rc == 0 and "RELEASE CHECK" in buf.getvalue())

out = io.StringIO()
with contextlib.redirect_stdout(out):
    pn.main(["--release"], repo=ROOT)
check("--release on the real repo prints something", out.getvalue().strip() != "", out.getvalue())

# the CLI runs and exits 0
proc = subprocess.run([sys.executable, "-B", os.path.join(HERE, "push_notes.py"), "--release"],
                      capture_output=True, text=True, timeout=10)
check("CLI --release exits 0", proc.returncode == 0, proc.stderr)

try:
    import shutil
    shutil.rmtree(T, ignore_errors=True)
except Exception:
    pass

if failures:
    print("FAILED: %d" % len(failures))
    sys.exit(1)
print("PUSH NOTES OK")
