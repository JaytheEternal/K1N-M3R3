# pack_viewer.py -- build the folder people download (proofwork/spec-START.md, part C). Windows only.
#   python -B tools/pack_viewer.py NEW_FOLDER        NEW_FOLDER must not exist yet; nothing is ever deleted
# In it: Kinmere.exe, python (this Python with only numpy, wgpu, pillow and what they need, licence texts included), gpu, README, LICENSE, CHANGELOG.
import importlib.metadata as md
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEED = ("numpy", "wgpu", "pillow")
DROP = {"site-packages", "test", "idlelib", "ensurepip", "turtledemo", "__pycache__", "pydoc_data", "lib2to3"}
TOP_DROP = {"doc", "include", "libs", "scripts", "share"}
PRIVATE = ("direct_url.json", "RECORD", "INSTALLER", "REQUESTED")   # say where and how it was installed on the building PC
CSC = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Microsoft.NET", "Framework64", "v4.0.30319", "csc.exe")


def copy_python(out):
    base = sys.base_prefix

    def skip(folder, names):
        return [n for n in names if n in DROP or n.endswith((".pdb", ".pyc")) or (folder == base and n.lower() in TOP_DROP)]
    shutil.copytree(base, out, ignore=skip)


def copy_packages(site):
    todo, done = list(NEED), {}
    while todo:
        name = todo.pop().lower().replace("_", "-")
        if name in done:
            continue
        dist = md.distribution(name)
        done[name] = dist.version
        for r in dist.requires or []:
            other = re.match(r"[A-Za-z0-9_.-]+", r).group(0)
            if "extra" in r.partition(";")[2]:
                continue
            try:
                md.distribution(other)
                todo.append(other)
            except md.PackageNotFoundError:
                if ";" not in r:
                    raise   # needed on every system, so it must be here
        for f in dist.files or []:
            rel = str(f).replace("\\", "/")
            if rel.startswith("..") or "__pycache__" in rel or "/tests/" in rel or os.path.basename(rel) in PRIVATE:
                continue
            src = str(f.locate())
            if os.path.isfile(src):
                dst = os.path.join(site, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
    return done


def size(folder):
    return sum(os.path.getsize(os.path.join(a, f)) for a, _, files in os.walk(folder) for f in files)


def leaks(out):
    """Files that hold this PC's user name or home folder."""
    home = os.path.expanduser("~")
    marks = [m.encode(c) for m in (home, home.replace("\\", "/"), home.replace("\\", "\\\\")) for c in ("utf-8", "utf-16-le")]
    found = []
    for a, _, files in os.walk(out):
        for f in files:
            with open(os.path.join(a, f), "rb") as fh:
                data = fh.read().lower()
            if any(m.lower() in data for m in marks):
                found.append(os.path.relpath(os.path.join(a, f), out))
    return found


def main():
    if len(sys.argv) != 2:
        print("python -B tools/pack_viewer.py NEW_FOLDER")
        return 2
    out = os.path.abspath(sys.argv[1])
    if os.path.exists(out):
        print("STOP:", out, "exists already; name a new folder")
        return 1
    copy_python(os.path.join(out, "python"))
    packages = copy_packages(os.path.join(out, "python", "Lib", "site-packages"))
    gpu = os.path.join(out, "gpu")
    os.makedirs(gpu)
    tracked = subprocess.run(["git", "-C", ROOT, "ls-files", "gpu"], capture_output=True, text=True, check=True).stdout.split("\n")
    for rel in tracked:   # only what the repository holds
        name = os.path.basename(rel)
        if rel.count("/") == 1 and name.endswith((".py", ".wgsl", ".json")) and not name.startswith("test_"):
            shutil.copy2(os.path.join(ROOT, rel), gpu)
    for name in ("README.md", "LICENSE", "CHANGELOG.md"):
        shutil.copy2(os.path.join(ROOT, name), out)
    subprocess.run([CSC, "/nologo", "/target:winexe", "/platform:x64", "/optimize+", "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll",
                    "/out:" + os.path.join(out, "Kinmere.exe"), os.path.join(ROOT, "tools", "starter", "Kinmere.cs")], check=True)
    bad = leaks(out)
    print("packages:", ", ".join("%s %s" % kv for kv in sorted(packages.items())))
    print("%.0f MB in %s" % (size(out) / 1e6, out))
    for f in bad:
        print("HOLDS THIS PC'S HOME FOLDER:", f)
    print("PACK OK" if not bad else "PACK FAILED")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
