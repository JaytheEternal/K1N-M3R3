"""FP1 OFFLINE PROTOTYPE (Owner idea 12/13: trees and forests as the moving food). NO sim change, no creatures, CPU numpy,
floats (exploration only; the real thing would be integer GPU code with its own spec + proof).

Per ground square of the real cube-sphere grid: trees T (cover 0..1) and soil Sl (0..1). Per day rates:
  grow    T += r  * light * Sl * T * (1 - T)          (light = daily mean sunlight, today's sun: cos(latitude))
  spread  T += c  * Sl * (mean of the 4 neighbours' T) * (1 - T)
  die     T -= m0 * T * max(0, (s_die - Sl) / s_die)   (no soil left -> the forest dies back)
  soil    Sl += -u * T * Sl + k * (1 - Sl)             (trees use soil up; bare ground refills slowly)
  sprout  T += sp * Sl^4 * (1 - T)                     (seeds blown in: rare new growth on RICH bare soil; v2, 12/13 -
          without it one wave sweeps the closed sphere, meets itself and everything dies out: run 1, settings A / C)
  fruit   food rate = T * light (relative; the share of sun the forest turns into fruit is a later setting)
Grow -> exhaust the soil -> die back -> soil recovers -> regrow = an excitable medium: forests should travel as fronts.

Measures per setting: forest cover over time, FRONT SPEED (first arrival time across squares, deg/day), how many
forest episodes a square has in the run (>= 2 = forests come back = moving), and how long an episode lasts.
Pictures: equirectangular maps of T at chosen days -> one PNG strip per setting.
Run: python -B proofwork/fp1_forest_proto.py [--N 64] [--days 30] [--out runs/fp1_forest_proto]
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpu"))
import globe_cpu as gc   # noqa: E402

SETTINGS = {  # c, sp, u, k, m0, s_die, pw, s_grow (per day). Run 1-2 (smooth equations): no fronts. Run 3 (random, any
    # neighbour spreads): rings at first, then speckle. Run 4: hard 2-neighbour rule = nothing starts. Run 5: soft clumping
    # (pw 2): 58-86% cover, episodes 0.7 day = seedlings on spent soil die at once (flicker). Run 6: rest period s_grow 0.8:
    # episodes 5-12 days BUT planet-wide boom-bust (fronts 13-30 deg/day cross the planet faster than soil recovers).
    # (snapshot 14 speckle picture = run 3 'A slow': c=3, sp=1e-4, u=0.5, k=0.1, m0=3, s_die=0.3, pw=1, s_grow=0)
    # Run 7: SLOW fronts + faster soil recovery -> many separate waves (wavelength ~ speed x cycle).
    # Run 8 (Claude Science 09 Q1): is the 8-35% swing start-up only (random start soil) or light-driven synchrony
    # (fix: quenched disorder = a fixed random +-30% on each square's soil refill)? 120 days; swing = cover sd days 60-120.
    "R base": dict(c=8.0, sp=1e-4, u=0.25, k=0.2, m0=2.0, s_die=0.3, pw=2.0, s_grow=0.8),
    "U randsoil": dict(c=8.0, sp=1e-4, u=0.25, k=0.2, m0=2.0, s_die=0.3, pw=2.0, s_grow=0.8, soil0="random"),
    "V disorder": dict(c=8.0, sp=1e-4, u=0.25, k=0.2, m0=2.0, s_die=0.3, pw=2.0, s_grow=0.8, dis=0.3),
    "W both": dict(c=8.0, sp=1e-4, u=0.25, k=0.2, m0=2.0, s_die=0.3, pw=2.0, s_grow=0.8, soil0="random", dis=0.3),
}


def geometry(N):
    w = gc.CpuGlobe(gc.GlobeParams(N=N, F=4, n0=1, capacity=16, seed=1, brains=0))
    g = w.geom
    cen = g["centre"].astype(np.float64)
    cen /= np.linalg.norm(cen, axis=1, keepdims=True)
    return cen, g["nbr"].astype(np.int64)


def light_of(cen):
    lat = np.arcsin(np.clip(cen[:, 2], -1, 1))
    L = np.cos(lat)
    return L / L.mean()


def run(cen, nbr, L, prm, days, dt, seeds, rng_seed=1):
    """v3 (12/13): STOCHASTIC two-state squares (forest / bare), as in forest-fire models. v1-v2 used smooth equations:
    the whole planet sprouted, exhausted its soil and died IN STEP (no fronts). Random per-square events break the step.
      bare -> forest: chance 1 - exp(-dt * (c * Sl * light * forest share of the 4 neighbours + sp * Sl^4))
      forest: Sl -= dt * u * Sl;  forest -> bare: chance 1 - exp(-dt * m0) once Sl < s_die
      bare:   Sl += dt * k * (1 - Sl)"""
    S = len(cen)
    rng = np.random.default_rng(rng_seed)
    F = np.zeros(S, bool)
    Sl = rng.uniform(0.0, 1.0, S) if prm.get("soil0") == "random" else np.ones(S)   # v8 (Claude Science 09 Q1)
    kq = prm["k"] * (1 + prm.get("dis", 0.0) * rng.uniform(-1, 1, S))   # v8: quenched disorder on soil refill
    F[rng.choice(S, seeds, replace=False)] = True
    ticks = int(round(days / dt))
    arrive = np.full(S, np.nan)
    arrive[F] = 0.0
    episodes = F.astype(np.int64)
    ep_len = []
    start_t = np.where(F, 0.0, np.nan)
    cover, snaps = [], {}
    snap_days = [0, days * 0.1, days * 0.25, days * 0.5, days * 0.75, days]
    for i in range(ticks + 1):
        t = i * dt
        for sd in snap_days:
            if sd not in snaps and t >= sd - 1e-9:
                snaps[sd] = F.astype(np.float64)
        if i == ticks:
            break
        share = F[nbr].mean(1)
        share = share ** prm.get("pw", 1.0)   # v5: pw 2 = clumping (1 forest neighbour spreads 4x slower than 2)
        p_grow = 1 - np.exp(-dt * (prm["c"] * Sl * L * share + prm["sp"] * Sl ** 4))
        p_grow = np.where(Sl >= prm.get("s_grow", 0.0), p_grow, 0.0)   # v6: no seedling on spent soil (rest period)
        p_die = np.where(Sl < prm["s_die"], 1 - np.exp(-dt * prm["m0"]), 0.0)
        u = rng.random(S)
        born = ~F & (u < p_grow)
        died = F & (u < p_die)
        Sl = np.where(F, Sl - dt * prm["u"] * Sl, Sl + dt * kq * (1 - Sl))
        F = (F | born) & ~died
        arrive[np.isnan(arrive) & born] = t
        episodes += born
        start_t[born] = t
        ep_len.extend((t - start_t[died]).tolist())
        cover.append(F.mean())
    return dict(cover=np.array(cover), arrive=arrive, episodes=episodes, ep_len=np.array(ep_len), snaps=snaps,
                T=F.astype(np.float64), Sl=Sl)


def front_speed(cen, nbr, arrive):
    """deg/day: for neighbour pairs both reached and arriving at different times, distance / time gap (median)."""
    a = arrive[:, None]
    b = arrive[nbr]
    ok = ~np.isnan(a) & ~np.isnan(b) & (np.abs(b - a) > 1e-9)
    dist = np.degrees(np.arccos(np.clip((cen[:, None, :] * cen[nbr]).sum(-1), -1, 1)))
    v = dist[ok] / np.abs((b - a)[ok])
    return float(np.median(v)) if v.size else float("nan")


def map_image(cen_N, T, N, W=360, H=180):
    import snap_globe as sg
    lon = -np.pi + (np.arange(W) + 0.5)[None, :] * 2 * np.pi / W
    lat = np.pi / 2 - (np.arange(H) + 0.5)[:, None] * np.pi / H
    d = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.broadcast_to(np.sin(lat), (H, W))], -1)
    v = T[sg.dir_to_square(d, N)]
    img = np.zeros((H, W, 3), np.uint8)
    img[..., 0] = (60 + 40 * (1 - v)).astype(np.uint8)        # bare ground: brown
    img[..., 1] = (45 + 150 * v).astype(np.uint8)              # forest: green
    img[..., 2] = (30 + 20 * (1 - v)).astype(np.uint8)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--N", type=int, default=64)
    ap.add_argument("--days", type=float, default=60.0)
    ap.add_argument("--dt", type=float, default=0.01)
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--out", default=os.path.join(HERE, "..", "runs", "fp1_forest_proto"))
    a = ap.parse_args()
    from PIL import Image, ImageDraw
    cen, nbr = geometry(a.N)
    L = light_of(cen)
    os.makedirs(a.out, exist_ok=True)
    sq_deg = 90.0 / a.N
    print(f"grid N{a.N}: {len(cen)} squares, one square ~{sq_deg:.2f} deg; {a.days:g} days, dt {a.dt} day; "
          f"creature drift for comparison: 15 deg / 0.1 day (no brains), 40 (brains)")
    for name, prm in SETTINGS.items():
        r = run(cen, nbr, L, prm, a.days, a.dt, a.seeds)
        cov = r["cover"]
        v = front_speed(cen, nbr, r["arrive"])
        reached = float(np.mean(~np.isnan(r["arrive"])))
        last = r["episodes"][~np.isnan(r["arrive"])]
        multi = float(np.mean(last >= 2)) if last.size else 0.0
        el = r["ep_len"]
        n10 = max(1, len(cov) // 10)
        print(f"{name:14s} cover day {a.days * 0.25:g}/{a.days * 0.5:g}/{a.days:g}: "
              f"{cov[len(cov) // 4 - 1]:.2f}/{cov[len(cov) // 2 - 1]:.2f}/{cov[-1]:.2f}  last-10% cover sd {cov[-n10:].std():.3f} 2nd-half sd {cov[len(cov) // 2:].std():.3f} range {cov[len(cov) // 2:].min():.2f}-{cov[len(cov) // 2:].max():.2f}"
              f" | front {v:6.2f} deg/day | reached {reached:.2f} | squares with >= 2 forest episodes {multi:.2f}"
              f" | episode median {np.median(el) if el.size else float('nan'):.1f} days")
        tiles = [map_image(cen, r["snaps"][d], a.N) for d in sorted(r["snaps"])]
        strip = Image.new("RGB", (360 * 3 + 20, 2 * 180 + 50), (20, 20, 20))
        dr = ImageDraw.Draw(strip)
        for j, (d, im) in enumerate(zip(sorted(r["snaps"]), tiles)):
            x, y = (j % 3) * 370, 20 + (j // 3) * 205
            strip.paste(Image.fromarray(im), (x, y))
            dr.text((x + 4, y - 16), f"day {d:g}", fill=(230, 230, 230))
        dr.text((4, 2 * 205 + 22), f"{name}: {prm}", fill=(200, 200, 200))
        fn = os.path.join(a.out, f"forest_{name.split()[0]}.png")
        strip.save(fn)
    print(f"pictures: {os.path.normpath(a.out)}")


if __name__ == "__main__":
    main()
