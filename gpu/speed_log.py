# speed_log.py -- how long a world step takes, kept in a CSV, and a plain line when it changes.
# No wgpu here: only clock readings and files, nothing in the world is touched.
import csv
import datetime
import os
import subprocess
import time

import numpy as np

SWITCHES = ("squares", "arm", "brains", "genes", "bonds", "films", "together")
COLS = ("date", "version", "run") + SWITCHES + ("days", "steps", "ms_step", "ms_all", "card")


class Clock:
    """start() and stop() around every world step, day() after every whole day, then done(steps in a day).
    each_day: called with nothing at the end of every day, outside the timed part."""

    def __init__(self, each_day=None, timer=time.perf_counter):
        self.each_day, self.days = each_day, 0
        self.timer = timer
        self.times = []   # seconds, one per step
        self.first = self.last = self.t0 = None
        self.ms_step = self.ms_all = None

    def start(self):
        self.t0 = self.timer()
        if self.first is None:
            self.first = self.t0

    def stop(self):
        self.last = self.timer()
        self.times.append(self.last - self.t0)

    def day(self):
        self.days += 1
        if self.each_day is not None:
            try:
                self.each_day()
            except Exception:   # a side job must never stop a running world
                self.each_day = None

    def done(self, day_steps):
        """dict(steps, ms_step, ms_all); the times are None when no step was timed."""
        n = len(self.times)
        if n:
            days = n // day_steps
            if days:   # median over whole days: one slow day (another program) does not move it
                each = np.array(self.times[:days * day_steps]).reshape(days, day_steps).mean(axis=1)
            else:
                each = np.array(self.times)
            self.ms_step = float(np.median(each)) * 1000.0
            self.ms_all = (self.last - self.first) * 1000.0 / n
        return dict(steps=n, ms_step=self.ms_step and round(self.ms_step, 3), ms_all=self.ms_all and round(self.ms_all, 3))


def code_version(root):
    """'abc1234', 'abc1234+changes' when tracked code in gpu/ differs from HEAD, or 'unknown'."""
    try:
        def git(*args):
            return subprocess.run(["git", "-C", root] + list(args), capture_output=True, encoding="utf-8",
                                  errors="replace", timeout=20, check=True).stdout.strip()
        head = git("rev-parse", "--short=7", "HEAD")
        changed = git("diff", "--name-only", "HEAD", "--", "gpu").splitlines()
        if any(not os.path.basename(p).startswith("test_") for p in changed):
            head += "+changes"
        return head or "unknown"
    except Exception:
        return "unknown"


def _other(path):
    """Where rows go when the file has other columns."""
    return os.path.splitext(path)[0] + ".new.csv"


def _header(path):
    try:
        with open(path, encoding="utf-8-sig", newline="", errors="replace") as fh:
            return next(csv.reader(fh), None)
    except FileNotFoundError:
        return None


def log(path, row):
    """Append one row; returns the file written."""
    head = _header(path)
    if head is not None and tuple(head) != COLS:
        print("SPEED LOG: %s has other columns, writing to %s" % (os.path.basename(path), os.path.basename(_other(path))))
        path = _other(path)
        head = _header(path)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, COLS, extrasaction="ignore")
        if head is None:
            wr.writeheader()
        wr.writerow(row)
    return path


def _number(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if 0 < v < float("inf") else None


def _rows(path):
    """Earlier rows that can be read; rows with junk are left out."""
    rows = []
    for p in (path, _other(path)):
        try:
            with open(p, encoding="utf-8-sig", newline="", errors="replace") as fh:
                for r in csv.DictReader(fh):
                    if _number(r.get("ms_step")) and r.get("card") is not None \
                            and all(r.get(k) is not None for k in SWITCHES):
                        rows.append(r)
        except (OSError, csv.Error):
            pass
    return rows


def _text(x):
    return "" if x is None else str(x)


def _usual(rows):
    return float(np.median([_number(r["ms_step"]) for r in rows[-5:]]))


def verdict(path, row, slower=1.15):
    """One line about this row against earlier ones. Call it before log()."""
    name = _text(row.get("run"))
    ms = _number(row.get("ms_step"))
    if ms is None:
        return "SPEED %s: no step was timed" % name
    rows = [r for r in _rows(path) if r["card"] == _text(row.get("card"))]
    differ = [[k for k in SWITCHES if r[k] != _text(row.get(k))] for r in rows]
    same = [r for r, d in zip(rows, differ) if not d]
    if same:
        usual = _usual(same)
        if usual / slower <= ms <= usual * slower:
            return "SPEED %s: %.1f ms a step, as usual (%.1f)" % (name, ms, usual)
        versions = [r.get("version") or "unknown" for r in same[-5:]]
        common = max(reversed(versions), key=versions.count)
        return "SPEED %s: %s, %.1f ms a step against %.1f usually (%+.0f %%); version %s, usually %s" % (
            name, "SLOWER" if ms > usual else "faster", ms, usual, (ms / usual - 1) * 100,
            _text(row.get("version")) or "unknown", common)
    line = "SPEED %s: %.1f ms a step, first run with these switches" % (name, ms)
    near = [(r, d[0]) for r, d in zip(rows, differ) if len(d) == 1]
    if near:   # against the latest kind of run that differs in one switch only
        last, key = near[-1]
        group = [r for r, k in near if k == key and r[key] == last[key]]
        line += "; %s %s instead of %s: %+.0f %%" % (key, _text(row.get(key)), last[key], (ms / _usual(group) - 1) * 100)
    return line


def finish(path, row):
    """Say how fast the run was and keep the row. Never raises."""
    try:
        line = verdict(path, row)
        log(path, row)
        print(line, flush=True)
    except Exception as err:
        print("SPEED LOG FAILED: %s: %s" % (type(err).__name__, err), flush=True)


def now():
    """The date column."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
