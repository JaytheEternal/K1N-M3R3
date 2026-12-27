"""Run a batch and watch Windows memory (commit) beside it.
python -B proofwork/mem_watch.py --log proofwork/mem.log --one 8 --floor 8 -- <command>
Every 3 s: free commit. When it is under --warn GB, or fell 4 GB since the last note, the biggest programs are written down with
their command lines. A python program STARTED BY THIS COMMAND is stopped when it holds more than --one GB, or is the biggest of
ours while less than --floor GB is free. Programs of others are only written down, never stopped."""
import argparse, ctypes, json, subprocess, sys, time


class Mem(ctypes.Structure):
    _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in
                ("ram", "ram_free", "commit", "commit_free", "virt", "virt_free", "ext")]


def free_gb():
    m = Mem(); m.n = ctypes.sizeof(Mem)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ram_free / 2**30, m.commit_free / 2**30


def programs():
    """[(commit GB, pid, parent, name, command line)], biggest first. PageFileUsage is in KB."""
    ps = "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,PageFileUsage,CommandLine | ConvertTo-Json -Compress"
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, timeout=60)
    rows = json.loads(r.stdout.decode("utf-8", "replace"))
    return sorted(((x["PageFileUsage"] / 2**20, x["ProcessId"], x["ParentProcessId"], x["Name"], x["CommandLine"] or "") for x in rows), reverse=True)


def ours(rows, root):
    kids, more = {root}, True
    while more:
        new = {r[1] for r in rows if r[2] in kids and r[1] not in kids}
        kids |= new; more = bool(new)
    return kids


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--log", required=True); a.add_argument("--one", type=float, default=8.0)
    a.add_argument("--floor", type=float, default=8.0); a.add_argument("--warn", type=float, default=16.0)
    a.add_argument("cmd", nargs=argparse.REMAINDER)
    q = a.parse_args(); cmd = q.cmd[1:] if q.cmd[:1] == ["--"] else q.cmd
    log = open(q.log, "a", encoding="utf-8")

    def say(s):
        log.write(time.strftime("%H:%M:%S ") + s + "\n"); log.flush()

    p = subprocess.Popen(cmd); last, low, looked = free_gb()[1], 1e9, 0.0
    say("start, free commit %.1f GB, pid %d" % (last, p.pid))
    while p.poll() is None:
        time.sleep(3)
        ram, free = free_gb(); low = min(low, free)
        # A look at the programs costs about a second: at most every 9 s while memory is short, every 60 s otherwise.
        if not (last - free > 4 or time.time() - looked > (9 if free < q.warn else 60)):
            continue
        try:
            rows = programs()
        except Exception as e:
            say("could not list programs: %r" % e); continue
        looked = time.time(); mine = ours(rows, p.pid)
        if last - free > 4 or free < q.warn:
            say("free commit %.1f GB, free RAM %.1f GB" % (free, ram))
            for g, pid, par, name, line in rows[:6]:
                say("   %5.1f GB  %d (from %d) %s %s | %s" % (g, pid, par, "OURS " if pid in mine else "other", name, line[:200]))
        last = free
        py = [r for r in rows if r[1] in mine and r[3].lower().startswith("python")]
        if py and (py[0][0] > q.one or (free < q.floor and py[0][0] > 1)):
            subprocess.run(["taskkill", "/PID", str(py[0][1]), "/T", "/F"], capture_output=True)
            say("STOPPED ours: %d with %.1f GB | %s" % (py[0][1], py[0][0], py[0][4][:200]))
    say("end, exit %s, lowest free commit %.1f GB" % (p.returncode, low)); return p.returncode


if __name__ == "__main__":
    sys.exit(main())
