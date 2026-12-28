"""run_log.py - the one place where our tools log a local-model run (Jay 12/28: every local run is logged, by itself).

Two shared tables, both outside this repo in <workspace>/DSH Outputs/local-agent and used by every project on this PC:
  runs.csv         worker jobs; written by coder-bench/prompts/run-local-agent.ps1, stop-job.ps1 and add_row() here
  review-runs.csv  single questions and reviews; written by coder-bench/prompts/tools/review_log.py
Their columns are fixed. add_row() refuses a table whose header differs, and it only ever appends.

A new tool that asks a local model something: call add_row_safe() once per run. If it is started by a batch step,
tools/run_batch.py also checks after every model step that a row arrived and writes a plain one when the tool forgot.
Never logs prompt text or keys. Tests: set REVIEW_LOG_DIR (the variable review_log.py uses too) to a scratch folder.
"""
import csv
import io
import os
import time

FIELDS = ["when_est", "label", "role", "model", "exit", "watcher", "secs", "turns", "in_new", "in_cached",
          "out_tokens", "tool_errors", "subtype", "test_cmd", "notes"]
MUTEX = "Local\\run-local-agent-runs-csv"   # the name run-local-agent.ps1 and stop-job.ps1 hold while they append
WAIT_MS = 30000


def log_dir():
    chosen = os.environ.get("REVIEW_LOG_DIR")
    if chosen:
        return chosen
    tail = os.path.join("DSH Outputs", "local-agent")
    if os.environ.get("KINMERE_WORKSPACE"):
        return os.path.join(os.environ["KINMERE_WORKSPACE"], tail)
    # The nearest folder above that has the shared log: a second work copy lies deeper than the main one.
    at = first = os.path.dirname(os.path.abspath(__file__))
    while os.path.dirname(at) != at:
        at = os.path.dirname(at)
        if os.path.isdir(os.path.join(at, tail)):
            return os.path.join(at, tail)
    return os.path.join(first, "..", "..", "..", tail)   # not there: add_row() says so


def runs_path():
    return os.path.join(log_dir(), "runs.csv")


class Locked:
    """Hold the named Windows mutex the PowerShell writers use, so two rows never collide."""

    def __enter__(self):
        self.handle = None
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            k = self.k = ctypes.WinDLL("kernel32", use_last_error=True)
            k.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
            k.CreateMutexW.restype = wintypes.HANDLE
            k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
            k.WaitForSingleObject.restype = wintypes.DWORD
            k.ReleaseMutex.argtypes = k.CloseHandle.argtypes = [wintypes.HANDLE]
            handle = k.CreateMutexW(None, False, MUTEX)
            if not handle:
                raise OSError("no log lock (Windows error %d)" % ctypes.get_last_error())
            if k.WaitForSingleObject(handle, WAIT_MS) not in (0, 0x80):   # got it, or its last owner died
                k.CloseHandle(handle)
                raise TimeoutError("the run log stayed locked for %d s" % (WAIT_MS // 1000))
            self.handle = handle
        return self

    def __exit__(self, *exc):
        if self.handle:
            self.k.ReleaseMutex(self.handle)
            self.k.CloseHandle(self.handle)


def add_row(label, role, model, exit_code, secs, notes="", **more):
    """Append one row to runs.csv. more: any other column of FIELDS; a value nobody measured stays empty."""
    row = dict.fromkeys(FIELDS, "")
    row.update(more, when_est=time.strftime("%Y-%m-%d %H:%M"), label=label, role=role, model=model,
               exit=exit_code, secs=int(secs), notes=notes)
    unknown = sorted(set(row) - set(FIELDS))
    if unknown:
        raise ValueError("no such column: " + ", ".join(unknown))
    row = dict((k, "" if v is None else " ".join(str(v).split())) for k, v in row.items())
    path = runs_path()
    if os.environ.get("REVIEW_LOG_DIR"):
        os.makedirs(log_dir(), exist_ok=True)
    elif not os.path.isdir(log_dir()):   # never start a second table in the wrong place
        raise FileNotFoundError("no shared log folder at " + log_dir())
    with Locked():
        new = not os.path.isfile(path) or os.path.getsize(path) == 0
        lead = b""
        if new:
            lead = b"\xef\xbb\xbf"   # like the PowerShell writers: UTF-8 with its mark, every cell in quotes
        else:
            with open(path, encoding="utf-8-sig", newline="") as f:
                header = next(csv.reader(f), [])
            if header != FIELDS:
                raise ValueError("runs.csv has other columns than expected; nothing written")
            with open(path, "rb") as f:
                f.seek(-1, os.SEEK_END)
                if f.read(1) != b"\n":
                    lead = b"\r\n"
        buf = io.StringIO()
        writer = csv.DictWriter(buf, FIELDS, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
        if new:
            writer.writeheader()
        writer.writerow(row)
        with open(path, "ab") as f:
            f.write(lead + buf.getvalue().encode("utf-8"))


def add_row_safe(label, *args, **kw):
    """For the tools: a logging problem must never lose a finished run. Says what happened; True = logged."""
    try:
        add_row(label, *args, **kw)
    except Exception as err:
        print("RUN LOG FAILED %s: %s: %s" % (label, type(err).__name__, err))
        return False
    print("RUN LOG %s" % label)
    return True


def sizes():
    """Bytes in both tables. They only grow, so a larger number later means a new row."""
    return [os.path.getsize(p) if os.path.isfile(p) else 0
            for p in (runs_path(), os.path.join(log_dir(), "review-runs.csv"))]


def has_row(label, before):
    """Did this step leave a row since sizes() gave `before`? Looks for the label (a review: its prompt file name)."""
    for path, start, column in ((runs_path(), before[0], "label"),
                                (os.path.join(log_dir(), "review-runs.csv"), before[1], "prompt")):
        if not os.path.isfile(path) or os.path.getsize(path) <= start:
            continue
        with open(path, encoding="utf-8-sig", newline="") as f:
            fields = next(csv.reader(f), [])
        with open(path, "rb") as f:
            f.seek(start)
            text = f.read().decode("utf-8", "replace").lstrip("\ufeff")
        if any(r.get(column) == label for r in csv.DictReader(io.StringIO(text, newline=""), fields)):
            return True
    return False
