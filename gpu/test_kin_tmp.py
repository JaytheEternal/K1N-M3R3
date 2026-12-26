# test_kin_tmp.py - kin_tmp.py puts temp files in the chosen folder and deletes only its own. No GPU.
# Run from gpu/:  python -B test_kin_tmp.py   -> last line: KIN TMP OK
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name)
    fails += not ok


def child(code, folder, cwd=None, **env):
    """Run code in a fresh Python with kin_tmp loaded from folder; returns (exit code, output)."""
    e = {k: v for k, v in os.environ.items() if k not in ("KINMERE_TMP", "KINMERE_KEEP_TMP")}
    e.update(env)
    code = "import os, stat, sys, tempfile; sys.path.insert(0, %r); import kin_tmp\n" % folder + code
    r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, env=e, cwd=cwd)
    return r.returncode, r.stdout.strip()


root = tempfile.mkdtemp(prefix="kin-tmp-test-", dir=os.path.dirname(HERE) if os.name == "nt" else None)
try:
    base = os.path.join(root, "base")
    for name in ("kinmere-tmp-old", "kinmere-tmp-new", "someone-else"):
        os.makedirs(os.path.join(base, name))
    for name in ("kinmere-tmp-old", "someone-else"):
        os.utime(os.path.join(base, name), (10 ** 9, 10 ** 9))

    make = ("d = kin_tmp.use(); assert kin_tmp.use() == d\np = os.path.join(tempfile.mkdtemp(), 'x')\n"
            "open(p, 'w').close(); os.chmod(p, stat.S_IREAD); print(p)")
    code, out = child(make, HERE, KINMERE_TMP=base)
    check("1 files go under KINMERE_TMP", code == 0 and out.startswith(os.path.join(base, "kinmere-tmp-")))
    left = sorted(os.listdir(base))
    check("2 own files (read-only too) and old folders go, all else stays", left == ["kinmere-tmp-new", "someone-else"])

    code, out = child(make, HERE, KINMERE_TMP=base, KINMERE_KEEP_TMP="1")
    check("3 KINMERE_KEEP_TMP=1 keeps the files", code == 0 and os.path.exists(out))
    if os.path.exists(out):
        os.chmod(out, 0o700)

    # a copy below a folder with the local file, relative path, and a program that changes folder before it ends
    copy = os.path.join(root, "repo", "gpu")
    os.makedirs(copy)
    shutil.copy(os.path.join(HERE, "kin_tmp.py"), copy)
    local = os.path.join(root, "repo", "kin-tmp.local.txt")
    with open(local, "w", encoding="utf-8") as fh:
        fh.write("scratch\n")
    code, out = child("print(kin_tmp.use()); os.chdir(os.path.dirname(sys.executable))", copy, cwd=root)
    want = os.path.join(root, "repo", "scratch")
    check("4 local file: relative path, clean after chdir",
          code == 0 and os.path.dirname(out) == want and os.listdir(want) == [])
    with open(local, "w", encoding="utf-8") as fh:
        fh.write("\n")
    check("5 empty local file stops the run", child("kin_tmp.use()", copy)[0] != 0)
    code, out = child("print(kin_tmp.use(in_repo=True))", copy)
    want = os.path.join(root, "repo", ".kin-tmp")
    check("6 in_repo uses .kin-tmp", code == 0 and os.path.dirname(out) == want and os.listdir(want) == [])
finally:
    shutil.rmtree(root, ignore_errors=True)
print("KIN TMP OK" if not fails else "KIN TMP FAILED %d" % fails)
sys.exit(1 if fails else 0)
