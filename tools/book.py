"""book.py - add or remove OUR line in the shared GPU booking file (keeps its UTF-8 BOM + CRLF).
Usage: python -B tools/book.py add "Claude-Project: Kinmere | <model> | <since, stamp.py> | <end> | <why>"
       python -B tools/book.py del "<unique text from our line>"
       python -B tools/book.py stamp                          (print a since-stamp like '12/15 11:18 PM')
       python -B tools/book.py ensure "<full line>"           (add only if that exact line is absent)
       python -B tools/book.py foreign <WINDOW>               (print other windows' active lines; exit 0 always)
       python -B tools/book.py wait <WINDOW> [--max-min 120] [--poll 30]
            (wait while any foreign line exists; one 'WAIT GPU booked by: <line>' per poll; exit 3 on timeout)
The booking file path comes from env GPU_BOOKING_FILE (tests use a temp file); default = the real shared file.
For runs WITHOUT the job wrapper (plain sim/GPU tests); run-job*.ps1 books by itself. Own line only.
The 'foreign line' rule is the ONE definition shared by run_batch.py and run-review.ps1; it mirrors the job wrapper
(run-job-priority.ps1 Get-ActiveLines): not '#', contains ' | ', not starting with '<WINDOW> |', not IDLE since/idle until."""
import os
import re
import sys
import time

# Shared workspace = the folder two levels above the repo (override: env KINMERE_WORKSPACE).
_WS = os.environ.get("KINMERE_WORKSPACE") or os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DEFAULT_FILE = os.path.join(_WS, "Claude-Handoffs", "GPU-BOOKING.md")


def booking_file():
    return os.environ.get("GPU_BOOKING_FILE") or DEFAULT_FILE


def read_lines():
    t = open(booking_file(), "rb").read().decode("utf-8")
    if t.startswith("\ufeff"):
        t = t[1:]
    return [l for l in t.split("\r\n") if l != ""]


def write_lines(lines):
    open(booking_file(), "wb").write(("\ufeff" + "\r\n".join(lines) + "\r\n").encode("utf-8"))


def add(line):
    lines = read_lines()
    lines.append(line)
    write_lines(lines)
    return lines


def delete(text):
    lines = [l for l in read_lines() if text not in l]
    write_lines(lines)
    return lines


def ensure(line):
    """Add <line> only if that exact line is not already there (idempotent re-assert)."""
    lines = read_lines()
    if line not in lines:
        lines.append(line)
        write_lines(lines)
    return lines


def is_foreign(line, window):
    if line.startswith("#") or " | " not in line:
        return False
    if line.startswith(window + " |"):
        return False
    if re.search(r"IDLE since|idle until", line, re.IGNORECASE):
        return False
    return True


def foreign_lines(window):
    return [l for l in read_lines() if is_foreign(l, window)]


def wait_foreign(window, max_min=120, poll_s=30, out=print, sleep=time.sleep, now=time.time):
    """Block while foreign booking lines exist. True when free, False after max_min minutes."""
    deadline = now() + max_min * 60
    while True:
        busy = foreign_lines(window)
        if not busy:
            return True
        for l in busy:
            out("WAIT GPU booked by: " + l)
        if now() >= deadline:
            return False
        sleep(poll_s)


def stamp():
    """since-stamp in the booking file's own shape, e.g. '12/15 11:18 PM'."""
    t = time.localtime()
    return "%d/%d %d:%02d %s" % (t.tm_mon, t.tm_mday, (t.tm_hour % 12) or 12, t.tm_min,
                                 "AM" if t.tm_hour < 12 else "PM")


def main(argv):
    cmd = argv[1]
    if cmd == "add":
        lines = add(argv[2])
    elif cmd == "del":
        lines = delete(argv[2])
    elif cmd == "ensure":
        lines = ensure(argv[2])
    elif cmd == "stamp":
        print(stamp())
        return 0
    elif cmd == "foreign":
        for l in foreign_lines(argv[2]):
            print(l)
        return 0
    elif cmd == "wait":
        mx, poll = 120, 30
        rest = argv[3:]
        for i, a in enumerate(rest):
            if a == "--max-min":
                mx = float(rest[i + 1])
            elif a == "--poll":
                poll = float(rest[i + 1])
        if wait_foreign(argv[2], mx, poll):
            return 0
        print("GPU STILL BOOKED after %g min - giving up (no line of ours was added)" % mx)
        return 3
    else:
        print("unknown command " + cmd)
        return 2
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
