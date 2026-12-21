#!/usr/bin/env python3
# track_clusters.py -- do creature CROWDS travel with the daylight (MIGRATION)
# or die at dusk and re-form at dawn (WAVE)?
#
# A "crowd" is a globe square holding at least --crowd living creatures.
# For --frames frames, --every steps apart we record the direction of every
# crowd square plus the sun direction. A crowd in frame k is linked to the
# nearest crowd in frame k+1 if the great-circle angle between them is
# < 3*(pi/2)/N (three square centres), else the track ends; a crowd with no
# predecessor starts a track. Chains of such links are tracks.
#
#   MIGRATION = long tracks drifting at a good fraction of the sun's speed
#   WAVE      = short tracks (crowds dissolve and re-form elsewhere)

import argparse
import math
import os

import numpy as np

import globe_cpu as gc
import globe_geom as gg
import globe_gpu as gq

SCALE = 65536          # fixed point: square centre = index*65536 + 32768


# ---------------------------------------------------------------- helpers

def parse_args():
    ap = argparse.ArgumentParser(description="do creature crowds migrate with the sun?")
    ap.add_argument("--start", type=int, default=15000, help="step to open the window at")
    ap.add_argument("--frames", type=int, default=150, help="frames to sample")
    ap.add_argument("--every", type=int, default=16, help="steps between frames")
    ap.add_argument("--crowd", type=int, default=100, help="crowd = >= this many creatures per square")
    ap.add_argument("--out", default="../reviews/cluster-track.txt", help="report file")
    return ap.parse_args()


def unit(v):
    v = np.asarray(v, dtype=np.float64)
    n = float(np.linalg.norm(v))
    return v / n if n > 0.0 else v


def crowd_dirs(world, p, crowd):
    """(counts, dirs): one unit direction per square holding >= crowd creatures."""
    N = p.N
    P = world.get_parts()
    alive = P[gc.ROW_ALIVE] == 1
    f = P[gc.ROW_FACE][alive].astype(np.int64)
    ui = (P[gc.ROW_PU][alive] >> 16).astype(np.int64)
    vi = (P[gc.ROW_PV][alive] >> 16).astype(np.int64)
    sq = f * (N * N) + ui * N + vi
    counts = np.bincount(sq, minlength=p.S)[:p.S]
    idx = np.flatnonzero(counts >= crowd)
    ff = idx // (N * N)
    uu = (idx // N) % N
    vv = idx % N
    dirs = gg.pos_to_dir(ff, uu * SCALE + 32768, vv * SCALE + 32768, N * SCALE)
    return counts, np.asarray(dirs, dtype=np.float64)


def sun_dir(p, t):
    """Unit sun direction at step t."""
    return unit(np.array(gc.sun_vector(p, t), dtype=np.float64))


def angle_deg(u, v):
    """Angle in degrees between two directions (robust to tiny rounding)."""
    u = unit(u)
    v = unit(v)
    return math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(u, v))))))


def pctl(a, q):
    return float(np.percentile(a, q)) if len(a) else 0.0


def fnum(x, nd=2):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return f"{x:.{nd}f}"


# ---------------------------------------------------------------- main

def main():
    a = parse_args()
    p = gc.GlobeParams(N=64, F=4, n0=5000, capacity=200000, seed=1)
    w = gq.GpuGlobe(p)

    out = []

    def say(s=""):
        print(s)
        out.append(s)

    say(f"== track_clusters: N={p.N} F={p.F} crowd>={a.crowd} frames={a.frames} "
        f"every={a.every} start={a.start} ==")
    say(f"device: {w.device_name}")

    # ---- step to --start, recording crowd-square counts at the milestones
    marks = sorted({k for k in (1000, 5000, 10000, a.start) if 0 <= k <= a.start})
    say("")
    say("crowd squares by step:")
    for k in marks:
        while w.t < k:
            w.step()
        counts, _ = crowd_dirs(w, p, a.crowd)
        say(f"  t={k:>7d}: {int((counts >= a.crowd).sum()):4d} crowds")

    # ---- sample the window
    frame_dirs = []
    frame_sun = []
    for k in range(a.frames):
        _, dirs = crowd_dirs(w, p, a.crowd)
        frame_dirs.append(dirs)
        frame_sun.append(sun_dir(p, w.t))
        for _ in range(a.every):
            w.step()

    say("")
    sizes = [len(d) for d in frame_dirs]
    say(f"crowds per frame: min={min(sizes)} median={int(np.median(sizes))} "
        f"max={max(sizes)} (frames with >=1 crowd: {sum(1 for s in sizes if s)})")

    # ---- link each frame to the next (nearest crowd within 3 square centres)
    thr = 3.0 * (math.pi / 2) / p.N
    next_of = []
    for k in range(a.frames - 1):
        A, B = frame_dirs[k], frame_dirs[k + 1]
        if len(A) == 0 or len(B) == 0:
            next_of.append(np.full(len(A), -1, dtype=np.int64))
            continue
        dot = A @ B.T
        ang = np.arccos(np.clip(dot, -1.0, 1.0))
        j = ang.argmin(axis=1)
        i = ang.argmin(axis=0)
        keep = (ang[np.arange(len(A)), j] < thr) & (i[j] == np.arange(len(A)))
        next_of.append(np.where(keep, j, -1).astype(np.int64))

    # ---- tracks: a crowd with no predecessor starts a track
    pred_flag = [np.zeros(len(frame_dirs[k]), dtype=bool) for k in range(a.frames)]
    for k in range(1, a.frames):
        for s in np.flatnonzero(next_of[k - 1] >= 0):
            pred_flag[k][int(next_of[k - 1][s])] = True

    starts = [(k, j) for k in range(a.frames) for j in range(len(frame_dirs[k]))
              if k == 0 or not pred_flag[k][j]]

    chains = []
    for (k0, j0) in starts:
        k, j = k0, j0
        path = []
        while True:
            path.append((k, j))
            if k < a.frames - 1 and next_of[k][j] >= 0:
                nxt = int(next_of[k][j])   # index into frame k+1
                k += 1
                j = nxt
            else:
                break
        chains.append(path)

    say("")
    life = [(len(c) - 1) * a.every for c in chains]
    window = (a.frames - 1) * a.every
    say(f"tracks: {len(chains)}   window = {window} steps")
    if life:
        say(f"track lifetime (steps): median={int(np.median(life))} "
            f"p90={int(pctl(life, 90))} max={max(life)}")
    else:
        say("track lifetime (steps): no tracks")

    long = [c for c in chains if len(c) >= 10]
    say(f"long tracks (>=10 frames): {len(long)}")

    speeds = []
    for c in long:
        d0 = frame_dirs[c[0][0]][c[0][1]]
        d1 = frame_dirs[c[-1][0]][c[-1][1]]
        span = (len(c) - 1) * a.every
        speeds.append(angle_deg(d0, d1) / span * 100.0)
    mean_speed = float(np.mean(speeds)) if speeds else float("nan")

    sun_span = (angle_deg(frame_sun[0], frame_sun[-1]) / window * 100.0
                if window > 0 else float("nan"))

    say(f"mean angular speed of long tracks: {fnum(mean_speed)} deg / 100 steps")
    say(f"sun angular speed over the window: {fnum(sun_span)} deg / 100 steps")
    say(f"long-track speed / sun speed:      {fnum(mean_speed / sun_span if sun_span else float('nan'))}")

    dots0, dots1 = [], []
    for c in chains:
        k0, j0 = c[0]
        kE, jE = c[-1]
        dots0.append(float(np.dot(frame_dirs[k0][j0], frame_sun[k0])))
        dots1.append(float(np.dot(frame_dirs[kE][jE], frame_sun[kE])))
    say(f"mean dot(crowd, sun) at track START: {fnum(float(np.mean(dots0)) if dots0 else float('nan'), 3)}"
        f"   at track END: {fnum(float(np.mean(dots1)) if dots1 else float('nan'), 3)}")

    # ---- bookkeeping check
    total = sum(len(d) for d in frame_dirs)
    linked = sum(len(c) for c in chains)
    say(f"bookkeeping: crowd-frames {total} == {linked} "
        f"{'OK' if total == linked else 'MISMATCH'}")

    # ---- verdict
    p90 = pctl(life, 90)
    long_frac = p90 / window if window > 0 else 0.0
    ratio = (mean_speed / sun_span
             if speeds and not math.isnan(sun_span) and sun_span > 0 else float("nan"))
    if long_frac >= 0.25 and not math.isnan(ratio) and ratio >= 0.5:
        verdict = "MIGRATION"
    elif long_frac < 0.25:
        verdict = "WAVE"
    else:
        verdict = "MIXED"
    say(f"long-track fraction (p90 lifetime / window): {fnum(long_frac, 3)}")
    say("")
    say(f"VERDICT: {verdict}")

    # ---- write the report
    d = os.path.dirname(os.path.abspath(a.out))
    if d:
        os.makedirs(d, exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
