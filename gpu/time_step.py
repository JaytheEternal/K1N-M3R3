# time_step.py -- how long a step of the world takes on this card, and which part of the step takes it.
#   python -B time_step.py                       before and after the speed work of January 2027, one short table to paste
#   python -B time_step.py --parts               the same, and the time of every part of a step
#   python -B time_step.py --quick               planets of N 64 only
#   python -B time_step.py --old COMMIT          another version to compare with (default: the last one before the speed work)
# The old version is taken out of this repository into a temporary folder, which is removed at the end. Each world runs in a program
# of its own, old and new by turns. At the end of every run the whole world gets a fingerprint: old and new have to give the same one.
# Nothing is written into the repository, and no stored forest is read or written.
import argparse
import hashlib
import io
import json
import os
import shutil
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BEFORE = "31a7665"
WORLDS = (                                                     # name, N, new trees, ties + clouds + same directions + bodies take room
    ("N 64, today's trees", 64, 0, 0), ("N 64, new trees", 64, 1, 0),
    ("N 128, today's trees", 128, 0, 0), ("N 128, new trees", 128, 1, 0),
    ("N 128, new trees, everything on", 128, 1, 1))
CROWD = 390000                                                 # creatures on a planet of N 128; the same number a square on smaller ones


# ---------------------------------------------------------------- one run, in a program of its own

class Parts:
    """Gives every pass of a step its own two clock readings on the card."""

    def __init__(self, wgpu):
        self.wgpu, self.names, self.on, self.label, self.total, self.steps = wgpu, {}, False, [], {}, 0
        adapter_class = type(wgpu.gpu.request_adapter_sync(power_preference="high-performance"))
        ask = adapter_class.request_device_sync

        def request(adapter, **kw):
            kw["required_features"] = list(kw.get("required_features", [])) + ["timestamp-query"]
            self.device = device = ask(adapter, **kw)
            make, encoder = device.create_compute_pipeline, device.create_command_encoder

            def pipeline(**k):
                p = make(**k)
                self.names[id(p)] = (p, k["compute"]["entry_point"])
                return p

            def command_encoder(**k):
                e = encoder(**k)
                begin = e.begin_compute_pass
                e.begin_compute_pass = lambda **kk: Pass(self, begin) if self.on else begin(**kk)
                return e
            device.create_compute_pipeline, device.create_command_encoder = pipeline, command_encoder
            self.query = device.create_query_set(type="timestamp", count=1024)
            self.out = device.create_buffer(size=8192, usage=wgpu.BufferUsage.QUERY_RESOLVE | wgpu.BufferUsage.COPY_SRC)
            return device
        adapter_class.request_device_sync = request

    def read(self):
        """the clock readings of the passes since the last call, as whole numbers of the card's own clock"""
        import numpy as np
        n = len(self.label)
        enc = self.device.create_command_encoder()
        enc.resolve_query_set(self.query, 0, 2 * n, self.out, 0)
        self.device.queue.submit([enc.finish()])
        at = np.frombuffer(self.device.queue.read_buffer(self.out, 0, 16 * n), np.uint64).astype(np.int64).reshape(n, 2)
        label, self.label = self.label, []
        return label, at

    def tick(self):
        """how many of the card's clock ticks make one millisecond: two readings half a second apart"""
        seen = []
        for wait in (0.5, 0.0):
            enc = self.device.create_command_encoder()
            self.label.append("x")
            p = enc.begin_compute_pass(timestamp_writes=dict(query_set=self.query, beginning_of_pass_write_index=0, end_of_pass_write_index=1))
            p.end()
            self.device.queue.submit([enc.finish()])
            seen.append((int(self.read()[1][0, 1]), time.perf_counter()))
            time.sleep(wait)
        return (seen[1][0] - seen[0][0]) / (1000.0 * (seen[1][1] - seen[0][1]))

    def add(self):
        label, at = self.read()
        self.steps += 1
        for name, (a, b) in zip(label, at):
            self.total[name] = self.total.get(name, 0) + int(b - a)


class Pass:
    """One compute pass of the sim, cut into one pass for each dispatch."""

    def __init__(self, parts, begin):
        self.parts, self.begin, self.groups = parts, begin, {}

    def set_pipeline(self, p):
        self.p = p

    def set_bind_group(self, i, group, *more):
        self.groups[i] = (group,) + more

    def __getattr__(self, kind):                               # dispatch_workgroups and dispatch_workgroups_indirect
        def dispatch(*a):
            q, i = self.parts, 2 * len(self.parts.label)
            q.label.append(q.names[id(self.p)][1])
            real = self.begin(timestamp_writes=dict(query_set=q.query, beginning_of_pass_write_index=i, end_of_pass_write_index=i + 1))
            real.set_pipeline(self.p)
            for k, g in self.groups.items():
                real.set_bind_group(k, *g)
            getattr(real, kind)(*a)
            real.end()
        return dispatch

    def end(self):
        pass


def run(a):
    """Build the world, warm it up, time it; prints one line of JSON."""
    sys.path.insert(0, a.gpu)
    import numpy as np
    import wgpu
    parts = Parts(wgpu) if a.parts else None
    import dataclasses
    import recipe
    import tree_start
    tree_start.FOLDER = ""
    share = (a.N / 128.0) ** 2
    crowd = 4 * round(a.crowd * share / 4)
    p = recipe.lowlands_params(N=a.N, seed=5, n0=crowd, capacity=a.room or 2 * round(500000 * share / 2))
    p = dataclasses.replace(p, **(dict(tree_rules=1, tree_settle=a.settle) if a.trees else {}),
                            **(dict(clouds=1, cloud_seed=9) if a.all else {}))
    w = recipe.new("lowlands", p)
    if a.all:
        w.set_spacing(4)
        w.set_compass(True)
    for _ in range(a.warm):
        r = w.step()
    lots = []
    for _ in range(a.lots):                                    # step() ends by reading from the card, so the card has finished
        t0 = time.perf_counter()
        for _ in range(a.steps):
            r = w.step()
        lots.append(1000.0 * (time.perf_counter() - t0) / a.steps)
    out = dict(ms=lots, alive=int(r["n_alive"]), card=w.device_name, ok=r["error"] == 0 and not r["overflow"])
    if parts is not None:
        tick = parts.tick()
        parts.on = True
        for _ in range(a.steps):
            r = w.step()
            parts.add()
        parts.on = False
        out["parts"] = {k: v / tick / parts.steps for k, v in parts.total.items()}
    h = hashlib.sha256()
    for x in (w.get_parts(), w.get_field(), w.family(), w.bgenes(), w.bonds(), w.last_outputs()):
        h.update(np.ascontiguousarray(x).tobytes())
    for x in (w.tree_tables() or {}).values():
        h.update(np.ascontiguousarray(x).tobytes())
    h.update(w.brains.get_memories().tobytes())
    h.update(json.dumps({k: int(v) for k, v in r.items() if k != "forest"}, sort_keys=True).encode())
    print("RESULT " + json.dumps(dict(out, world=h.hexdigest()[:16])), flush=True)


# ---------------------------------------------------------------- the comparison

def unpack(commit):
    """The sim of this commit in a temporary folder."""
    try:
        data = subprocess.run(["git", "-C", os.path.dirname(HERE), "archive", "--format=tar", commit, "gpu"], capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        sys.exit("The old version %s can't be taken out of this repository (%s). Run this in the Kinmere folder that git knows." % (commit, e))
    root = tempfile.mkdtemp(prefix="kin-old-")
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        t.extractall(root, filter="data")
    return root


def child(gpu, world, a, parts):
    name, N, trees, everything = world
    cmd = [sys.executable, "-B", os.path.join(HERE, "time_step.py"), "--gpu", gpu, "--N", str(N), "--trees", str(trees), "--all", str(everything)]
    cmd += ["--warm", str(a.warm), "--steps", str(a.steps), "--lots", str(a.lots), "--settle", str(a.settle), "--crowd", str(a.crowd), "--room", str(a.room)]
    got = subprocess.run(cmd + ["--parts"] * parts, capture_output=True, text=True, encoding="utf-8", errors="replace")
    for line in got.stdout.splitlines():
        if line.startswith("RESULT "):
            return json.loads(line[7:])
    last = [x for x in got.stderr.splitlines() if x.strip()][-1:]
    raise RuntimeError(last[0] if last else "no result")


def compare(a):
    old = unpack(a.old)
    try:
        sides = (("old", os.path.join(old, "gpu")), ("new", HERE))
        worlds = [w for w in WORLDS if not a.quick or w[1] == 64]
        print("Kinmere, one step, in milliseconds: the middle of %d lots of %d steps (fastest to slowest lot)" % (2 * a.lots, a.steps), flush=True)
        all_same, card, details = True, None, []
        for world in worlds:
            got = dict(old=[], new=[])
            try:
                for turn in range(2):
                    for side, gpu in sides[::-1] if turn else sides:
                        got[side].append(child(gpu, world, a, a.parts and turn == 1))
            except RuntimeError as e:
                print("%-32s could not run: %s" % (world[0], e), flush=True)
                continue
            card = got["new"][0]["card"]
            # a run that timed the parts went on for some steps more, so each turn is compared with itself
            same = all(x["world"] == y["world"] and x["ok"] and y["ok"] for x, y in zip(got["old"], got["new"]))
            all_same &= same
            ms = {s: [x for r in got[s] for x in r["ms"]] for s in got}
            mid = {s: statistics.median(ms[s]) for s in ms}
            print("%-32s old %5.2f (%.2f to %.2f)  new %5.2f (%.2f to %.2f)  %+5.1f %%  %d creatures  %s" % (
                world[0], mid["old"], min(ms["old"]), max(ms["old"]), mid["new"], min(ms["new"]), max(ms["new"]),
                100.0 * (mid["new"] / mid["old"] - 1.0), got["new"][0]["alive"], "same world" if same else "NOT THE SAME WORLD"), flush=True)
            if a.parts:
                details.append((world[0], got["old"][1].get("parts", {}), got["new"][1].get("parts", {})))
        for name, x, y in details:
            print("\n%s: what each part takes on the card, old and new" % name)
            for k in sorted(set(x) | set(y), key=lambda k: -max(x.get(k, 0), y.get(k, 0))):
                if max(x.get(k, 0), y.get(k, 0)) >= 0.005:
                    print("  %-20s %6.3f  %6.3f" % (k, x.get(k, 0), y.get(k, 0)))
            print("  %-20s %6.3f  %6.3f" % ("all parts", sum(x.values()), sum(y.values())))
        print("\ncard: %s" % card)
        if card is None:
            print("NOTHING RAN")
            return 1
        print("ALL WORLDS THAT RAN ARE THE SAME" if all_same else "A WORLD CHANGED: don't use the new version")
        return 0 if all_same else 1
    finally:
        shutil.rmtree(old, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="How long a step takes, before and after")
    ap.add_argument("--old", default=BEFORE)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--parts", action="store_true")
    ap.add_argument("--warm", type=int, default=150)
    ap.add_argument("--steps", type=int, default=100)
    ap.add_argument("--lots", type=int, default=5)
    ap.add_argument("--settle", type=float, default=2.0, help="days the new forest grows before the start")
    ap.add_argument("--crowd", type=int, default=CROWD)
    ap.add_argument("--room", type=int, default=0)
    for k in ("--gpu", "--N", "--trees", "--all"):             # one run: used by this program itself
        ap.add_argument(k, type=str if k == "--gpu" else int, default=None)
    a = ap.parse_args()
    return run(a) if a.gpu else compare(a)


if __name__ == "__main__":
    sys.exit(main())
