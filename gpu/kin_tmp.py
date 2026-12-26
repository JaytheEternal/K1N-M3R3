# kin_tmp.py - one place that decides where tests and self-tests write temp files, and removes them afterwards.
# Call kin_tmp.use() before the first tempfile call. Every later tempfile.mkdtemp / gettempdir in this process (and in
# the programs it starts) then lands in one folder of its own, which is deleted when the process ends.
#
# Where: the folder in the environment variable KINMERE_TMP, else the folder named on the first line of an untracked
# kin-tmp.local.txt in this file's folder or any folder above it, else the system temp folder.
# KINMERE_KEEP_TMP=1 keeps the files, to look at a failure.
import atexit
import gc
import os
import shutil
import stat
import sys
import tempfile
import time

LOCAL_FILE = "kin-tmp.local.txt"
PREFIX = "kinmere-tmp-"
STALE_SECONDS = 2 * 24 * 3600   # a killed run cannot clean up; a later run removes its folder after two days
_folder = None


def base_dir():
    """The configured parent folder, or None for the system temp folder."""
    path = os.environ.get("KINMERE_TMP", "").strip()
    if path:
        return path
    here = os.path.dirname(os.path.abspath(__file__))
    while True:
        local = os.path.join(here, LOCAL_FILE)
        if os.path.isfile(local):
            with open(local, encoding="utf-8-sig") as fh:
                path = fh.readline().strip()
            if not path:
                raise RuntimeError(local + " is empty: its first line must name a folder")
            return os.path.join(here, path)   # a relative path counts from the file, a full path stays as it is
        parent = os.path.dirname(here)
        if parent == here:
            return None
        here = parent


def _remove(path):
    """Delete a folder of ours. Git marks its object files read-only, which stops a plain rmtree on Windows."""
    def retry(func, name, _error):
        try:
            os.chmod(name, stat.S_IRWXU)
            func(name)
        except OSError:
            pass   # still open somewhere: a later run removes it
    shutil.rmtree(path, **{"onexc" if sys.version_info >= (3, 12) else "onerror": retry})


def _remove_stale(base):
    for name in os.listdir(base):
        path = os.path.join(base, name)
        try:
            if name.startswith(PREFIX) and time.time() - os.path.getmtime(path) > STALE_SECONDS:
                _remove(path)
        except OSError:
            pass   # another run removed it first


def _cleanup(folder, owner):
    if os.getpid() != owner or os.environ.get("KINMERE_KEEP_TMP") == "1":
        return
    gc.collect()   # Windows cannot delete a file that a dropped np.load still holds open
    _remove(folder)


def use(in_repo=False):
    """Send this process's temp files to its own folder; safe to call more than once. Returns the folder.
    in_repo: for small tests that need links or git ownership, which an exFAT drive lacks; uses .kin-tmp/ in the repo."""
    global _folder
    if _folder is None:
        if in_repo:
            base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".kin-tmp")
        else:
            base = base_dir() or tempfile.gettempdir()
        base = os.path.abspath(base)
        # No fallback: a missing drive must stop the test, not quietly fill the system drive.
        os.makedirs(base, exist_ok=True)
        _remove_stale(base)
        _folder = tempfile.mkdtemp(prefix=PREFIX, dir=base)
        atexit.register(_cleanup, _folder, os.getpid())
        tempfile.tempdir = _folder
        for name in ("TMPDIR", "TEMP", "TMP"):
            os.environ[name] = _folder
    return _folder
