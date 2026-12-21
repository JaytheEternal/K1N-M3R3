import os
import shutil
import subprocess
import sys
import tempfile

NL = chr(10)
HERE = os.path.dirname(os.path.abspath(__file__))
LINT = os.path.join(HERE, "code_lint.py")
DIRS = []

def ok(name):
    print("OK: " + name)

def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)

def tree():
    d = tempfile.mkdtemp()
    DIRS.append(d)
    return d

def write(base, rel, content):
    full = os.path.join(base, rel)
    d = os.path.dirname(full)
    if not os.path.isdir(d):
        os.makedirs(d)
    f = open(full, "w")
    f.write(content)
    f.close()

def runlint(args):
    cmd = ["python", "-B", LINT] + args
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return p.returncode, p.stdout

def check1():
    d = tree()
    for name in ["a/x.py", "a/x.CC1.py", "a/y.TW.py", "a/z.v2.py"]:
        write(d, name, "V = 1" + NL)
    rc, out = runlint(["--root", d])
    lines = out.splitlines()
    copies = [ln for ln in lines if ln.startswith("COPY ")]
    expect = ["COPY a/x.CC1.py (of a/x.py)", "COPY a/y.TW.py (no base)"]
    if copies != expect:
        fail("check1 copy lines wrong: " + repr(copies))
    for ln in lines:
        if "z.v2" in ln:
            fail("check1 z.v2 mentioned: " + ln)
    if rc != 0:
        fail("check1 exit code " + str(rc))
    ok("check1 copies")

def check2():
    d = tree()
    m = ["import os", "import sys", "from json import dumps as dd", "import numpy as np", "import xml.dom", "print(sys.argv, np, xml)"]
    write(d, "m.py", NL.join(m) + NL)
    write(d, "n.py", NL.join(["import re", "__all__ = ['re']"]) + NL)
    rc, out = runlint(["--root", d])
    lines = out.splitlines()
    imp = [ln for ln in lines if ln.startswith("IMPORT ")]
    expect = ["IMPORT m.py:1 unused os", "IMPORT m.py:3 unused dd"]
    if imp != expect:
        fail("check2 import lines wrong: " + repr(imp))
    for ln in lines:
        if ln.startswith("IMPORT n.py"):
            fail("check2 unexpected IMPORT for n.py: " + ln)
    if rc != 0:
        fail("check2 exit code " + str(rc))
    ok("check2 imports")

def check3():
    d = tree()
    src = ["def used():", "    return 1", "def lonely_helper():", "    return 2", "class Ghost:", "    pass", "def main():", "    return used()"]
    write(d, "p.py", NL.join(src) + NL)
    rc, out = runlint(["--root", d])
    lines = out.splitlines()
    dead = [ln for ln in lines if ln.startswith("DEAD ")]
    expect = ["DEAD p.py:3 def lonely_helper", "DEAD p.py:5 class Ghost"]
    if dead != expect:
        fail("check3 dead lines wrong: " + repr(dead))
    if rc != 0:
        fail("check3 exit code " + str(rc))
    ok("check3 dead")

def check4():
    d = tree()
    write(d, "bad.py", "def (" + NL)
    write(d, "saves/s.CC1.py", "V = 1" + NL)
    write(d, "__pycache__/q.CC1.py", "V = 1" + NL)
    rc, out = runlint(["--root", d])
    lines = out.splitlines()
    found = False
    for ln in lines:
        if ln.startswith("PARSE bad.py"):
            found = True
    if not found:
        fail("check4 no PARSE line for bad.py")
    for ln in lines:
        if "saves/" in ln or "__pycache__" in ln:
            fail("check4 skipped dir mentioned: " + ln)
    if rc != 0:
        fail("check4 exit code " + str(rc))
    ok("check4 parse")

def check5():
    d = tree()
    for name in ["a/x.py", "a/x.CC1.py", "a/y.TW.py", "a/z.v2.py"]:
        write(d, name, "V = 1" + NL)
    m = ["import os", "import sys", "from json import dumps as dd", "import numpy as np", "import xml.dom", "print(sys.argv, np, xml)"]
    write(d, "m.py", NL.join(m) + NL)
    write(d, "n.py", NL.join(["import re", "__all__ = ['re']"]) + NL)
    rc, out = runlint(["--root", d])
    expect = ["COPY a/x.CC1.py (of a/x.py)", "COPY a/y.TW.py (no base)", "IMPORT m.py:1 unused os", "IMPORT m.py:3 unused dd", "CODE LINT: 4 findings"]
    if rc != 0:
        fail("check5 exit code " + str(rc))
    if out.splitlines() != expect:
        fail("check5 output wrong: " + repr(out.splitlines()))
    ok("check5 whole")

def check6():
    p1 = subprocess.run(["python", "-B", LINT], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if p1.returncode != 1:
        fail("check6 exit code without root " + str(p1.returncode))
    if "CODE LINT FAIL" not in p1.stdout:
        fail("check6 no CODE LINT FAIL without root")
    d = tree()
    missing = os.path.join(d, "no-such-folder")
    rc, out = runlint(["--root", missing])
    if rc != 1:
        fail("check6 exit code for missing root " + str(rc))
    if "CODE LINT FAIL" not in out:
        fail("check6 no CODE LINT FAIL for missing root")
    ok("check6 cli")

def check7():
    # added by Claude 12/11 after planted bugs: the proof brief had no __init__.py case (spec: the IMPORT check skips
    # __init__.py files ONLY; the other checks still see them)
    d = tree()
    write(d, "pkg/__init__.py", "import os" + NL + "def lonely_init():" + NL + "    return 1" + NL)
    write(d, "pkg/mod.py", "import os" + NL)
    rc, out = runlint(["--root", d])
    lines = [ln for ln in out.splitlines() if ln.startswith("IMPORT") or ln.startswith("DEAD")]
    want = ["DEAD pkg/__init__.py:2 def lonely_init", "IMPORT pkg/mod.py:1 unused os"]
    if lines != want:
        fail("check7 init lines " + repr(lines) + " != " + repr(want))
    ok("check7 init")

for fn in [check1, check2, check3, check4, check5, check6, check7]:
    fn()
for d in DIRS:
    shutil.rmtree(d, ignore_errors=True)
print("CODE LINT PROOF OK")
