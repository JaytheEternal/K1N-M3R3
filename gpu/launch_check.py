# launch_check.py -- looks at the computer and the study page before a world loads (no wgpu here).
# Every probe returns None when it cannot tell; that gives a "not checked" note and never stops a run.
import atexit
import datetime
import json
import ntpath
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

CARD_GB = 16.0    # the developer's graphics card; set KINMERE_CARD_GB for another one
ROOM_GB = 8.0     # a world takes 7.2 GB of graphics memory while it loads, so this much must be free
RAM_GB = 3.5
DISK_GB = 3.0
STATUS_URL = "http://127.0.0.1:8888/api/inference/status"   # as in tools/run_batch.py
# the counter of PROJECTS/side_by_side.py: the busiest adapter, in GB
GRAPHICS = ("$g = (Get-Counter '\\GPU Adapter Memory(*)\\Dedicated Usage').CounterSamples | "
            "Measure-Object CookedValue -Maximum; $g.Maximum/1GB")
# the query of PROJECTS/run-batch-rc.ps1
RUNNERS = ("$ErrorActionPreference = 'Stop'; @(Get-CimInstance Win32_Process -Filter \"Name like 'py%'\" | "
           "Where-Object { $_.CommandLine -match 'run_batch\\.py' }).Count")


def _powershell(command):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", command], capture_output=True, text=True,
                       errors="replace", timeout=20)
    return r.stdout.strip() if r.returncode == 0 else None


def free_ram_gb():
    try:
        if os.name == "nt":
            import ctypes

            class Mem(ctypes.Structure):   # as in proofwork/guard_run.py
                _fields_ = [("n", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
                    (k, ctypes.c_uint64) for k in ("total", "free", "tpage", "fpage", "tvirt", "fvirt", "ext")]
            m = Mem()
            m.n = ctypes.sizeof(m)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return None
            return m.free / 2 ** 30
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / 2 ** 20
    except Exception:
        pass
    return None


def graphics_used_gb():
    if os.name != "nt":
        return None
    try:
        return float(_powershell(GRAPHICS).replace(",", "."))   # some locales print a decimal comma
    except Exception:
        return None


def _runner_running():
    """True / False, or None when the processes cannot be listed."""
    try:
        if os.name == "nt":
            return int(_powershell(RUNNERS)) > 0
        for pid in os.listdir("/proc"):
            if pid.isdigit() and int(pid) != os.getpid():
                try:
                    with open("/proc/%s/cmdline" % pid, "rb") as fh:
                        words = fh.read().split(b"\0")
                except OSError:
                    continue   # ended meanwhile, or not ours to read
                if any(os.path.basename(w) == b"run_batch.py" for w in words):
                    return True
        return False
    except Exception:
        return None


def _server_model():
    """The model the local server has loaded, False for none, None when it answers but cannot be understood.
    The key is only sent to the server: never printed or kept."""
    try:
        headers = dict(Authorization="Bearer " + str(os.environ.get("UNSLOTH_API_KEY")))
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(urllib.request.Request(STATUS_URL, headers=headers), timeout=3) as resp:
            reply = json.loads(resp.read().decode("utf-8", errors="replace"))
        return str(reply.get("model_identifier") or "") or False
    except urllib.error.HTTPError:   # it is there but refused (no key?)
        return None
    except (urllib.error.URLError, OSError):   # not answering
        return False
    except Exception:
        return None


def local_model():
    """What is running (text), False for nothing, None when it cannot tell."""
    runner = _runner_running()
    if runner:
        return "a batch runner is running"
    model = _server_model()
    if model:
        return "the local server has %s loaded" % model
    return None if runner is None or model is None else False


def disk_free_gb(path):
    try:
        path = os.path.abspath(path)
        while not os.path.exists(path) and os.path.dirname(path) != path:
            path = os.path.dirname(path)   # the out folder may not be made yet
        return shutil.disk_usage(path).free / 2 ** 30
    except Exception:
        return None


def drive_problems(out, temp, root, system_drive):
    """Windows full paths in, refusal text or None out: a repo kept off the system drive must not fill it."""
    def drive(p):
        return ntpath.splitdrive(p)[0].lower()
    system = system_drive.rstrip("\\/").lower()
    if drive(root) == system:
        return None
    bad = [what for what, p in (("the out folder", out), ("the temp folder", temp)) if drive(p) == system]
    if not bad:
        return None
    return "%s on the system drive %s but the repo is not; put it on the repo's drive" % (
        " and ".join(bad) + (" are" if len(bad) > 1 else " is"), system.upper())


def system_drive_problems(out, temp, root):
    if os.name != "nt":
        return None
    return drive_problems(os.path.abspath(out), os.path.abspath(temp), os.path.abspath(root),
                          os.environ.get("SystemDrive", "C:"))


def alive(pid):
    """Is this process running. When unsure, yes."""
    if os.name == "nt":   # never os.kill here: on Windows it ends the process
        import ctypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = ctypes.c_void_p
        k.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
        k.CloseHandle.argtypes = [ctypes.c_void_p]
        h = k.OpenProcess(0x1000, False, pid)   # query limited information
        if not h:
            return ctypes.get_last_error() == 5   # access denied: it is there
        code = ctypes.c_uint32()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return not ok or code.value == 259   # still active
    try:
        os.kill(pid, 0)
    except (ProcessLookupError, OverflowError):
        return False
    except OSError:
        return True
    return True


def live_dir(root):
    return os.path.join(root, "runs", ".live")


class Live:
    """Marks this run as running (when given a name) and counts the others. folder: live_dir(root)."""

    def __init__(self, folder, name=None, bonds=None):
        self.folder, self.path, self.max_others = folder, None, 0
        if name is None:
            return
        try:
            os.makedirs(folder, exist_ok=True)
            self.path = os.path.join(folder, "%d.json" % os.getpid())
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump(dict(name=name, pid=os.getpid(), bonds=bonds,
                               start=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")), fh)
            atexit.register(self.close)
        except OSError as err:
            print("not marked as running: %s" % type(err).__name__)
        self.poll()

    def others(self):
        """The markers of other live runs; markers of ended runs are deleted."""
        found = []
        try:
            names = os.listdir(self.folder)
        except OSError:
            return found
        for n in names:
            stem, end = os.path.splitext(n)
            if end != ".json" or not stem.isdecimal() or int(stem) == os.getpid():
                continue
            path = os.path.join(self.folder, n)
            try:
                if not alive(int(stem)):
                    os.remove(path)
                    continue
                with open(path, encoding="utf-8") as fh:
                    mark = json.load(fh)
            except FileNotFoundError:
                continue
            except (OSError, ValueError):
                mark = {}   # half written: the run still counts
            found.append(mark if isinstance(mark, dict) else {})
        return found

    def poll(self):
        """Call once a day of the run."""
        self.max_others = max(self.max_others, len(self.others()))
        return self.max_others

    def close(self):
        if self.path:
            try:
                os.remove(self.path)
            except OSError:
                pass
            self.path = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def live_runs(root):
    try:
        if not os.path.isdir(live_dir(root)):
            return []
        os.listdir(live_dir(root))
        return Live(live_dir(root)).others()
    except Exception:
        return None


def _bonded(bonds):
    return bonds not in (None, False, "", "off", "none")


def check(out, name, study, no_bets, bonds, root):
    """(refusals, notes) for a run that wants to start. Never raises."""
    refusals, notes = [], []

    def ask(what, probe, *args):
        try:
            return probe(*args)
        except Exception as err:
            notes.append("not checked: %s (%s)" % (what, type(err).__name__))
            return None

    def look(what, probe, *args):
        """ask(), for probes where None means unknown."""
        had = len(notes)
        value = ask(what, probe, *args)
        if value is None and len(notes) == had:
            notes.append("not checked: " + what)
        return value

    if study:
        def page():
            import study_page
            return study_page.problems_before(study)
        refusals += ask("the study page", page) or []
    elif not no_bets:
        refusals.append('add --study PAGE (a page with both bets; python -B gpu/study_page.py --template), '
                        'or --no-bets "why"')

    ram = look("free memory", free_ram_gb)
    if ram is not None and ram < RAM_GB:
        refusals.append("only %.1f GB of memory free, a run needs %.1f" % (ram, RAM_GB))

    used = look("graphics memory", graphics_used_gb)
    if used is not None:
        try:
            card = float(os.environ.get("KINMERE_CARD_GB") or CARD_GB)
        except ValueError:
            card = CARD_GB
            notes.append("KINMERE_CARD_GB is not a number, using %g" % CARD_GB)
        if used > card - ROOM_GB:
            refusals.append("%.1f GB of graphics memory in use, at most %.1f for one more world (card of %g GB)"
                            % (used, card - ROOM_GB, card))

    model = look("local models", local_model)
    if model:
        refusals.append("a local model is running: %s" % model)

    others = look("other runs", live_runs, root)
    if others:
        who = ", ".join(str(m.get("name") or "?") for m in others)
        if _bonded(bonds) or any(_bonded(m.get("bonds")) for m in others):
            refusals.append("another run is going (%s) and bond runs go one at a time" % who)
        elif len(others) >= 2:
            refusals.append("%d runs are already going (%s)" % (len(others), who))

    drive = ask("drives", lambda: system_drive_problems(out, tempfile.gettempdir(), root))
    if drive:
        refusals.append(drive)

    disk = look("free disk space", disk_free_gb, out)
    if disk is not None and disk < DISK_GB:
        refusals.append("only %.1f GB free on the out drive, a run needs %g" % (disk, DISK_GB))

    def waiting():
        import run_check
        try:
            skip = os.path.relpath(study, root).replace(os.sep, "/") if study else None   # this study is still going
        except ValueError:   # a page on another drive
            skip = None
        return run_check.unfiled(root, skip)
    notes += ask("results not written up", waiting) or []
    return refusals, notes


def gate(out, name, study, no_bets, bonds, root, force=None):
    """Print the check and stop with exit code 4 on a refusal. force: a reason to start anyway."""
    refusals, notes = check(out, name, study, no_bets, bonds, root)
    if refusals and not force:
        print("LAUNCH CHECK %s: NOT STARTED (--start-anyway \"why\" skips this)" % name)
    elif refusals:
        print("LAUNCH CHECK %s: OK, forced (%s), although:" % (name, force))
    else:
        print("LAUNCH CHECK %s: OK" % name)
    for line in refusals + notes:
        print("  " + line)
    sys.stdout.flush()
    if refusals and not force:
        raise SystemExit(4)
    return refusals, notes
