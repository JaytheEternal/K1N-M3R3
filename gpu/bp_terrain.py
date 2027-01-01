# bp_terrain.py -- TR1 lowlands runner (spec TR1 sections 4 and 5).
import argparse
import ctypes
import csv
import dataclasses
import gc as garbage
import json
import os

import numpy as np

import bp_detect as bd
import bp_ladder
import bond_run
import closeup
import clouds
import film
import globe_cpu as gc
import globe_gpu as gg
import savegame
import terrain

WAYS = ("waste", "sun0", "sun2", "own", "broad")
ARMS = dict(low=(False, False), sham=(False, True), food=(True, False), nat=(True, False))
NATURAL = ("nat",)   # arms on the map with natural shapes (spec NATURAL); the others use square blocks
FILM_NAMES = ["waste eaters", "grass eaters", "plains eaters", "eat own waste", "eat everything"]   # spec FILM: the ways() classes
FILM_COLORS = [[255, 45, 45], [60, 110, 255], [255, 225, 0], [240, 120, 180], [0, 235, 255]]
# The earth look (Jay, 12/26): neon creatures on dark, earthy land, and no blue land, which is kept for water. Values of the film's
# ground map: 0 land with both sun foods, 1 lowland, 2 first sun food only, 3 second sun food only.
FILM_LAND = dict(names=["land", "lowland (dark, waste)", "grassland (first food)", "dry plains (second food)"],
                 colors=[[86, 92, 56], [62, 50, 58], [52, 92, 44], [140, 114, 74]])
CLOSE_STEPS = 240
SKIES = dict(off=clouds.OFF, drift=clouds.DRIFT, frozen=clouds.FROZEN)   # spec CLOUDS B1
LIGHT_COLS = ["light", "light_grass", "light_plains", "light_dumped"]   # spec CLOUDS B2: energy that reached the ground that day
FAM_COLS = ["day", "idkind", "side", "rank", "fam", "count", "share"]


def _day_cols():
    cols = ["day", "t", "n", "n_low", "n_land", "e", "e_low", "e_land"]
    for way in WAYS:
        cols += ["n_%s_low" % way, "n_%s_land" % way,
                 "e_%s_low" % way, "e_%s_land" % way]
    cols += ["g1p_low", "g1p_land", "g3p_low", "g3p_land",
             "stock1_low", "stock1_land", "stock3_low", "stock3_land",
             "pool1", "pool3"]
    sides = ["low", "land", "0", "1", "2", "3"]
    for side in sides:
        cols.append("dN_%s_ALL" % side)
        for way in WAYS:
            cols.append("dN_%s_%s" % (side, way))
        cols.append("sq_%s_N" % side)
    for base in ("low", "land"):
        for b in range(4):
            tag = "%s%d" % (base, b)
            cols.append("dN_%s_ALL" % tag)
            for way in WAYS:
                cols.append("dN_%s_%s" % (tag, way))
            cols.append("sq_%s_N" % tag)
    cols += ["gap_new", "gap_old"]
    return cols


DAY_COLS = _day_cols()


def ways(a):
    a = np.asarray(a, dtype=np.int64)
    if a.ndim != 2 or a.shape[0] != 4:
        raise ValueError("ways needs shape (4, n)")
    total = a.sum(axis=0)
    out = np.full(a.shape[1], 4, dtype=np.int64)
    order = np.argsort(-a, axis=0, kind="stable")
    idx = np.arange(a.shape[1])
    top1 = order[0]
    top2 = order[1]
    pair_sum = a[top1, idx] + a[top2, idx]
    is_pair = (((top1 == 0) & (top2 == 1)) | ((top1 == 1) & (top2 == 0))
               | ((top1 == 2) & (top2 == 3)) | ((top1 == 3) & (top2 == 2)))
    own = is_pair & (100 * pair_sum >= 80 * total)
    out[own] = 3
    out[100 * a[2] >= 75 * total] = 2
    out[100 * a[0] >= 75 * total] = 1
    out[100 * (a[1] + a[3]) >= 75 * total] = 0
    out[total == 0] = 4   # no diet at all: broad, never a waste eater
    return out


def gap(fam_low, fam_land):
    lo = np.asarray(fam_low).ravel()
    la = np.asarray(fam_land).ravel()
    if lo.size == 0 or la.size == 0:
        return float("nan")
    ids = np.unique(np.concatenate([lo, la]))

    def shares(arr):
        vals, cnts = np.unique(arr, return_counts=True)
        pos = np.searchsorted(ids, vals)
        sh = np.zeros(ids.shape[0], dtype=np.float64)
        sh[pos] = cnts.astype(np.float64) / float(arr.size)
        return sh
    return float(0.5 * np.abs(shares(lo) - shares(la)).sum())


def _bin_of(edge):
    edge = np.asarray(edge)
    return np.where(edge <= 3, 0, np.where(edge <= 7, 1, np.where(edge <= 15, 2, 3)))


def day_row(w, terr, old_of_new, day):
    P = w.get_parts()
    alive = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    N = int(w.p.N)
    kind = np.asarray(terr["kind"])
    low_sq = kind == terrain.LOW
    row = dict(day=int(day), t=int(w.t), n=int(alive.size))
    if alive.size:
        sq = ((P[gc.ROW_FACE][alive].astype(np.int64) * N
               + (P[gc.ROW_PU][alive].astype(np.int64) >> 16)) * N
              + (P[gc.ROW_PV][alive].astype(np.int64) >> 16))
        is_low = low_sq[sq]
        is_land = ~is_low
        e_all = P[gc.ROW_E][alive].astype(np.int64)
        a = P[gc.ROW_A:gc.ROW_A + 4][:, alive].astype(np.int64)
        wv = ways(a)
        diet = a.sum(axis=0)
        edge_alive = _bin_of(np.asarray(terr["edge"])[sq])
    else:
        sq = np.zeros(0, dtype=np.int64)
        is_low = np.zeros(0, dtype=bool)
        is_land = np.zeros(0, dtype=bool)
        e_all = np.zeros(0, dtype=np.int64)
        wv = np.zeros(0, dtype=np.int64)
        a = np.zeros((4, 0), dtype=np.int64)
        diet = np.zeros(0, dtype=np.int64)
        edge_alive = np.zeros(0, dtype=np.int64)
    row["n_low"] = int(is_low.sum())
    row["n_land"] = int(is_land.sum())
    row["e"] = int(e_all.sum(dtype=np.int64))
    row["e_low"] = int(e_all[is_low].sum(dtype=np.int64)) if alive.size else 0
    row["e_land"] = int(e_all[is_land].sum(dtype=np.int64)) if alive.size else 0
    for wi, way in enumerate(WAYS):
        m_low = is_low & (wv == wi)
        m_land = is_land & (wv == wi)
        row["n_%s_low" % way] = int(m_low.sum())
        row["n_%s_land" % way] = int(m_land.sum())
        row["e_%s_low" % way] = int(e_all[m_low].sum(dtype=np.int64))
        row["e_%s_land" % way] = int(e_all[m_land].sum(dtype=np.int64))
    g1p = (diet > 0) & (100 * a[1] >= 75 * diet)
    g3p = (diet > 0) & (100 * a[3] >= 75 * diet)
    row["g1p_low"] = int((g1p & is_low).sum())
    row["g1p_land"] = int((g1p & is_land).sum())
    row["g3p_low"] = int((g3p & is_low).sum())
    row["g3p_land"] = int((g3p & is_land).sum())
    F = w.get_field()
    row["stock1_low"] = int(F[1][low_sq].sum(dtype=np.int64))
    row["stock1_land"] = int(F[1][~low_sq].sum(dtype=np.int64))
    row["stock3_low"] = int(F[3][low_sq].sum(dtype=np.int64))
    row["stock3_land"] = int(F[3][~low_sq].sum(dtype=np.int64))
    row["pool1"] = int(w.pool1)
    row["pool3"] = int(w.pool3)
    bin_sq = _bin_of(np.asarray(terr["edge"]))
    side_masks = dict(low=is_low, land=is_land)
    sq_masks = dict(low=low_sq, land=~low_sq)
    for b in range(4):
        side_masks[str(b)] = edge_alive == b
        sq_masks[str(b)] = bin_sq == b
    for base, base_mask, base_sq in (("low", is_low, low_sq), ("land", is_land, ~low_sq)):
        for b in range(4):
            tag = "%s%d" % (base, b)
            side_masks[tag] = base_mask & (edge_alive == b)
            sq_masks[tag] = base_sq & (bin_sq == b)
    for tag in ("low", "land", "0", "1", "2", "3", "low0", "low1", "low2", "low3",
                "land0", "land1", "land2", "land3"):
        mask = side_masks[tag]
        row["dN_%s_ALL" % tag] = int(mask.sum())
        for wi, way in enumerate(WAYS):
            row["dN_%s_%s" % (tag, way)] = int((mask & (wv == wi)).sum())
        row["sq_%s_N" % tag] = int(sq_masks[tag].sum())
    fam_all = w.family()[alive] if alive.size else np.zeros(0, dtype=np.uint32)
    old_map = np.asarray(old_of_new, dtype=np.uint32)
    if alive.size:
        safe = fam_all < old_map.shape[0]
        old_all = np.full(fam_all.shape, gg.NO_FAMILY, dtype=np.uint32)
        old_all[safe] = old_map[fam_all[safe]]
    else:
        old_all = np.zeros(0, dtype=np.uint32)
    keep_new = fam_all != gg.NO_FAMILY
    keep_old = old_all != gg.NO_FAMILY
    row["gap_new"] = gap(fam_all[is_low & keep_new], fam_all[is_land & keep_new])
    row["gap_old"] = gap(old_all[is_low & keep_old], old_all[is_land & keep_old])
    famrows = []
    for idkind, ids_all, keep in (("new", fam_all, keep_new), ("old", old_all, keep_old)):
        for side_name, side_mask in (("low", is_low), ("land", is_land)):
            ids_side = ids_all[side_mask & keep]
            if ids_side.size == 0:
                continue
            vals, cnts = np.unique(ids_side, return_counts=True)
            order = np.lexsort((vals, -cnts))[:10]
            for rank, pos in enumerate(order, start=1):
                famrows.append(dict(day=int(day), idkind=idkind, side=side_name,
                                    rank=int(rank), fam=int(vals[pos]),
                                    count=int(cnts[pos]),
                                    share=float(cnts[pos]) / float(ids_side.size)))
    return row, famrows


class DayLight:
    """spec CLOUDS B2: the light of a day, added up over its steps: the planet, the grass land, the plains, and what the
    trees could not store. Reads only."""

    def __init__(self, w, terr):
        ground = film_ground(terr)
        self.w, self.grass, self.plains = w, ground == 2, ground == 3   # as FILM_LAND names them
        self.sum = dict.fromkeys(LIGHT_COLS, 0)

    def add(self, r):
        x = self.w.light()
        for name, more in zip(LIGHT_COLS, (r["sun_in"], x[self.grass].sum(dtype=np.uint64), x[self.plains].sum(dtype=np.uint64),
                                           self.w.forest.read_totals()["dumped"] if self.w.forest is not None else 0)):
            self.sum[name] += int(more)

    def take(self):
        out, self.sum = self.sum, dict.fromkeys(LIGHT_COLS, 0)
        return out


def slot_ways(P, alive):
    """spec FILM: the way of life of every slot (dead slots: broad, never drawn)."""
    cls = np.full(P.shape[1], 4, dtype=np.int64)
    cls[alive] = ways(P[gc.ROW_A:gc.ROW_A + 4][:, alive])
    return cls


def film_ground(terr):
    """uint8 (S,): the kind of land of every square, as FILM_LAND names it."""
    split = np.asarray(terr.get("split", np.full(np.size(terr["kind"]), 32768)))
    land = np.where(split == 0, 2, np.where(split == 65536, 3, 0))
    return np.where(np.asarray(terr["kind"]) == terrain.LOW, terrain.LOW, land).astype(np.uint8)


class Films:
    """spec FILM: whole-world recording and close-ups of one run. Reads only. The film and the close-ups fail apart:
    an error switches off only its own part, never the run."""

    def __init__(self, w, terr, out, name, start_day, closeups, days=None):
        self.w, self.out, self.name = w, out, name
        self.ground = film_ground(terr)
        self.day0 = int(start_day)
        self.t0 = int(w.t) - self.day0 * bd.DAY
        self.rec = self.close = None
        self.left, self.done, self.errors, self.off = 0, [], [], set()
        self.closeups = self._starts(closeups, days)
        self.guard("film", self._open)

    def _starts(self, closeups, days):
        """dict step count -> day (days count from day 0 of the whole run); one of the last day starts early enough
        to fit. A day outside the run, or one that would overlap the close-up before it, is left out and named."""
        starts, free = {}, 0
        for d in sorted(set(int(x) for x in closeups)):
            at = (d - self.day0) * bd.DAY
            if days is not None:
                steps = int(round(days * bd.DAY))
                if at <= steps:
                    at = min(at, max(0, steps - CLOSE_STEPS + 1))
                else:
                    at = -1
            if at < free:
                print("FILM no close-up of day", d, self.name, flush=True)
                continue
            starts[at] = d
            free = at + CLOSE_STEPS
        return starts

    def guard(self, part, f, *a):
        if part in self.off:
            return
        try:
            f(*a)
        except Exception as e:   # a film must never spoil a run
            self.off.add(part)
            self.errors.append("%s: %r" % (part, e))
            print("FILM OFF", self.name, self.errors[-1], flush=True)

    def _open(self):
        p = self.w.p
        sun = dict(day_steps=int(p.day_steps), year_days=int(p.year_days), tilt_deg=float(p.tilt_deg))
        self.rec = film.Recorder(os.path.join(self.out, self.name + "-film.bin"), int(self.w.p.N), FILM_NAMES,
                                 FILM_COLORS, bd.DAY, self.t0, self.ground, FILM_LAND, sun)

    def look(self, t, P, alive, sq):
        self.guard("film", lambda: self.rec.add(t, sq, ways(P[gc.ROW_A:gc.ROW_A + 4][:, alive])))

    def step(self, count):
        """After step number count of this run: go on with an open close-up, or start the next one."""
        if self.close is not None or count in self.closeups:
            self.guard("close-up", self._step, count)

    def _step(self, count):
        P = self.w.get_parts()
        if self.close is None:
            path = os.path.join(self.out, "%s-close-d%02d.bin" % (self.name, self.closeups[count]))
            win = closeup.pick(P, int(self.w.p.N), self.ground)
            self.close = closeup.CloseRecorder(path, int(self.w.p.N), win, FILM_NAMES, FILM_COLORS, self.t0, bd.DAY,
                                               self.ground, land=FILM_LAND, bonds=self.w.bond_on)
            self.done.append(path)
            self.left = CLOSE_STEPS
        self.close.add(int(self.w.t), P, slot_ways(P, np.flatnonzero(P[gc.ROW_ALIVE] == 1)),
                       bond=self.w.bonds() if self.w.bond_on else None)
        self.left -= 1
        if self.left == 0:
            self.close.close()
            self.close = None

    def stop(self):
        for part, r in (("closing the film", self.rec), ("closing the close-up", self.close)):
            if r is not None:
                self.guard(part, r.close)

    def _pictures(self):
        res = film.make(self.out, self.name)
        self.errors += ["pictures: " + e for e in res["errors"]]   # make never raises: its errors would stay unseen
        print("FILM", self.name, res, flush=True)

    def make(self):
        """The pictures, after the world is saved."""
        if self.rec is not None:
            self.guard("pictures", self._pictures)
        for path in self.done:
            self.guard("movie " + os.path.basename(path), closeup.movie, path, path[:-4] + ".mp4")


def gene_day(w, terr, out, name, day):
    """spec GENES: one small file a day, the living slots with the labels they carried at the day end.
    diet is the four diet rows of each living creature as they are; files from before 1/1/2027 don't have it."""
    P = w.get_parts()
    alive = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    N = int(w.p.N)
    if alive.size:
        sq = ((P[gc.ROW_FACE][alive].astype(np.int64) * N
               + (P[gc.ROW_PU][alive].astype(np.int64) >> 16)) * N
              + (P[gc.ROW_PV][alive].astype(np.int64) >> 16))
        low = (np.asarray(terr["kind"]) == terrain.LOW)[sq].astype(np.uint8)
    else:
        sq = np.zeros(0, dtype=np.int64)
        low = np.zeros(0, dtype=np.uint8)
    np.savez_compressed(os.path.join(out, "%s-genes-d%02d.npz" % (name, int(day))),
                        slot=alive.astype(np.int32),
                        line=w.line()[alive].astype(np.uint32),
                        genes=w.bgenes()[alive].astype(np.uint32),
                        way=ways(P[gc.ROW_A:gc.ROW_A + 4][:, alive]).astype(np.uint8),
                        diet=P[gc.ROW_A:gc.ROW_A + 4][:, alive].astype(np.uint32),
                        low=low, day=np.array(int(day), np.int64), t=np.array(int(w.t), np.int64))
    w.reset_line()


def _watch(w, terr, out, name, start_day, films):
    """spec BONDS: the bond watcher of a run, None when bonds are off."""
    if not w.bond_on:
        return None
    return bond_run.Watch(w, terr, out, name, ways, films, film_ground(terr), FILM_LAND, int(w.t) - int(start_day) * bd.DAY)


def _drive(w, terr, old_of_new, days, out, track_name, start_day, write_initial, films=None, watch=None, clock=None, light=None):
    os.makedirs(out, exist_ok=True)
    fh = open(os.path.join(out, track_name + "-days.csv"), "w", newline="")
    ffh = open(os.path.join(out, track_name + "-fams.csv"), "w", newline="")
    wr = csv.DictWriter(fh, DAY_COLS + (LIGHT_COLS if light is not None else []))
    fwr = csv.DictWriter(ffh, FAM_COLS)
    wr.writeheader()
    fwr.writeheader()
    fh.flush()
    ffh.flush()
    count = [0]
    steps = int(round(days * bd.DAY))
    next_day = [int(start_day) + 1]
    if write_initial:
        row, famrows = day_row(w, terr, old_of_new, int(start_day))
        wr.writerow(row)
        for fr in famrows:
            fwr.writerow(fr)
        fh.flush()
        ffh.flush()
        if w.bgene_seed is not None:   # spec GENES: the labels of the start, before any step runs
            gene_day(w, terr, out, track_name, int(start_day))
    orig_step = w.step

    def wrapped_step():
        if watch is not None:   # spec BONDS: who is alive just before a step that ends in a table row
            watch.before(count[0] + 1, last=count[0] + 1 == steps)
        if clock is None:
            r = orig_step()
        else:   # the speed log: two clock readings around the step, nothing in the world
            clock.start()
            r = orig_step()
            clock.stop()
        count[0] += 1
        if watch is not None:
            watch.after(r)
        if light is not None:
            light.add(r)
        if count[0] % bd.DAY == 0:
            row, famrows = day_row(w, terr, old_of_new, next_day[0])
            if light is not None:
                row.update(light.take())
            wr.writerow(row)
            for fr in famrows:
                fwr.writerow(fr)
            fh.flush()
            ffh.flush()
            if clock is not None:
                clock.day()
            if w.bgene_seed is not None:   # spec GENES: the same day number as the row it follows
                gene_day(w, terr, out, track_name, next_day[0])
            next_day[0] += 1
        if films is not None:
            films.step(count[0])
        return r

    def look(t, P, alive, sq):
        if watch is not None:   # a broken bond table stops the run
            watch.look(t, P)
        if films is not None:
            films.look(t, P, alive, sq)

    if films is not None:
        films.step(0)
    w.step = wrapped_step
    try:
        result = bp_ladder.track(w, track_name, days, out, look=look if films is not None or watch is not None else None)
    finally:
        if films is not None:
            films.stop()
        if watch is not None:
            watch.close()
        try:
            del w.step
        finally:
            fh.close()
            ffh.close()
    return result


def _note(w, doc, clock, extra, info):
    """What the run's .json says besides the world: the study page it belongs to (extra) and its speed (clock)."""
    if extra:
        doc.update(extra)
    if clock is not None:
        doc["speed"] = clock.done(bd.DAY)
    if info is not None:   # for the speed log, read before the world is dropped
        info.update(card=str(getattr(w, "device_name", "")), squares=int(w.p.N), genes=int(w.bgene_seed is not None),
                    brains="v2" if w.p.brains and w.p.brain_v2 else "v1" if w.p.brains else "off")


def run(start, arm, days, out, name, films=True, closeups=(), genes=None, test16=0, bonds=None, clock=None, extra=None, info=None):
    if arm not in ARMS:
        raise ValueError("unknown arm %r" % (arm,))
    os.makedirs(out, exist_ok=True)
    w = bd.load(start)
    w.set_bp_dials(bp_hz16=0, mut_sigma=bp_ladder.MUT)
    w.set_brain_size(0, 0)
    regions, sham = ARMS[arm]
    terr = terrain.build(w.p, w.geom, w.K, regions=regions, sham=sham,
                         natural=arm in NATURAL)
    w.set_terrain(terr, 32768)
    P = w.get_parts()
    alive = np.flatnonzero(P[gc.ROW_ALIVE] == 1)
    old_ids = w.family()
    old_of_new = np.full(w.p.capacity, gg.NO_FAMILY, dtype=np.uint32)
    old_of_new[alive] = old_ids[alive]
    new_fam = np.full(w.p.capacity, gg.NO_FAMILY, dtype=np.uint32)
    new_fam[alive] = alive.astype(np.uint32)
    w.set_family(new_fam)
    if genes is not None:   # spec GENES: the body genes are switched on here, nothing else changes
        w.set_bgenes(genes, test16=test16)
    if bonds is not None:   # spec BONDS: "free" or "shut" valves; everybody starts single
        if bonds not in ("free", "shut"):
            raise ValueError("bonds must be 'free' or 'shut', not %r" % (bonds,))
        w.set_bonds(shut=bonds == "shut")
    np.savez_compressed(os.path.join(out, name + "-fam.npz"), old_of_new=old_of_new)
    fl = Films(w, terr, out, name, 0, closeups, days) if films else None
    wt = _watch(w, terr, out, name, 0, films)
    result = _drive(w, terr, old_of_new, days, out, name, 0, True, fl, wt, clock)
    savegame.save(w, os.path.join(out, name + "-world.npz"))
    doc = dict(name=name, arm=arm, start=os.path.basename(str(start)),
               days=days, invalid=int(bool(result["invalid"])),
               n_max=int(result["n_max"]))
    if genes is not None:   # spec GENES: which genes the world ran with, and the test gene
        doc["gene_seed"] = int(genes)
        doc["test16"] = int(test16)
    if bonds is not None:
        doc["bonds"] = bonds
    _note(w, doc, clock, extra, info)
    with open(os.path.join(out, name + ".json"), "w") as fh:
        json.dump(doc, fh, indent=1)
    for part in (fl, wt):   # they hold the world too: let go first, or the clean-up can't free it
        if part is not None:
            part.w = None
    del w
    garbage.collect()
    if fl is not None:
        fl.make()
        if info is not None:
            info["errors"] = list(fl.errors)
            info["closeups"] = [int(p[:-4].rsplit("-d", 1)[1]) for p in fl.done]
    if wt is not None:
        wt.make()
    return doc


def carry_on(source, name, days, out, sky="off", cloud_seed=1, luck=0, **kw):
    """spec CLOUDS B1: a finished run (source = its folder and name) goes on under a new name, with a sky and a luck of its own.
    The days are counted on from the finished run."""
    if sky not in SKIES:
        raise ValueError("sky must be one of %s, not %r" % (", ".join(SKIES), sky))
    folder, first = os.path.split(source)
    return extend(folder, first, days, new=dict(out=out, name=name, sky=sky, cloud_seed=int(cloud_seed), luck=int(luck)), **kw)


def extend(out, name, days_more, films=True, closeups=(), clock=None, extra=None, info=None, new=None):
    """new (spec CLOUDS B1, from carry_on): where to write, the new name, the sky, its seed and the luck."""
    if new is None:
        os.makedirs(out, exist_ok=True)
    world_path = os.path.join(out, name + "-world.npz")
    with open(os.path.join(out, name + ".json")) as fh:
        base = json.load(fh)
    arm = base["arm"]
    if arm not in ARMS:
        raise ValueError("unknown arm %r" % (arm,))
    regions, sham = ARMS[arm]
    w = bd.load(world_path)
    if new is not None:
        w.p = dataclasses.replace(w.p, luck=new["luck"])
        w.set_clouds(SKIES[new["sky"]], seed=new["cloud_seed"])
    with np.load(os.path.join(out, name + "-fam.npz")) as z:
        old_of_new = np.array(z["old_of_new"])
    terr = terrain.build(w.p, w.geom, w.K, regions=regions, sham=sham,
                         natural=arm in NATURAL)
    saved = getattr(w, "terrain", None)
    ok = saved is not None
    if ok:
        split, sink, kind_saved = terrain.unpack(saved)
        ok = (np.array_equal(np.asarray(terr["light"], dtype=np.uint32),
                             np.asarray(w.light_mult(), dtype=np.uint32))
              and np.array_equal(np.asarray(terr["split"]), np.asarray(split))
              and np.array_equal(np.asarray(terr["sink"]), np.asarray(sink))
              and np.array_equal(np.asarray(terr["kind"]), np.asarray(kind_saved)))
    if not ok:
        del w
        garbage.collect()
        raise ValueError("saved terrain does not match rebuilt terrain")
    start_day = int(base.get("days", 0))
    days_path = os.path.join(out, name + "-days.csv")
    if os.path.exists(days_path):
        with open(days_path, newline="") as fh:
            rows = list(csv.DictReader(fh))
        if rows:
            start_day = int(rows[-1]["day"])
    track_name = name + "-x"
    light = None
    if new is not None:
        out, track_name = new["out"], new["name"]
        os.makedirs(out, exist_ok=True)
        np.savez_compressed(os.path.join(out, track_name + "-fam.npz"), old_of_new=old_of_new)   # so that it can be extended itself
        light = DayLight(w, terr)
    fl = Films(w, terr, out, track_name, start_day, closeups, days_more) if films else None
    wt = _watch(w, terr, out, track_name, start_day, films)
    result = _drive(w, terr, old_of_new, days_more, out, track_name,
                    start_day, False, fl, wt, clock, light)
    savegame.save(w, os.path.join(out, track_name + "-world.npz"))
    doc = dict(name=track_name, arm=arm, start=os.path.basename(world_path),
               days=days_more, invalid=int(bool(result["invalid"])),
               n_max=int(result["n_max"]))
    if w.bond_on:   # spec BONDS: taken from the save
        doc["bonds"] = "shut" if w.bond_shut else "free"
    if new is not None:
        doc.update(start_day=start_day, clouds=new["sky"], cloud_seed=new["cloud_seed"], cloud_strength16=int(w.p.cloud_strength16),
                   luck=new["luck"])
        if w.bgene_seed is not None:
            doc["gene_seed"] = int(w.bgene_seed)
    _note(w, doc, clock, extra, info)
    with open(os.path.join(out, track_name + ".json"), "w") as fh:
        json.dump(doc, fh, indent=1)
    for part in (fl, wt):   # they hold the world too: let go first, or the clean-up can't free it
        if part is not None:
            part.w = None
    del w
    garbage.collect()
    if fl is not None:
        fl.make()
        if info is not None:
            info["errors"] = list(fl.errors)
            info["closeups"] = [int(p[:-4].rsplit("-d", 1)[1]) for p in fl.done]
    if wt is not None:
        wt.make()
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default=None)
    ap.add_argument("--arm", default=None, choices=list(ARMS))
    ap.add_argument("--days", type=int, default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default=None)
    ap.add_argument("--extend", default=None)
    ap.add_argument("--from", dest="source", default=None, metavar="FOLDER/RUN", help="spec CLOUDS: go on from a finished run under a new --name")
    ap.add_argument("--clouds", default=None, choices=list(SKIES), help="spec CLOUDS: the sky of a --from run (absent = off)")
    ap.add_argument("--cloud-seed", type=int, default=None, help="spec CLOUDS: which sky (absent = 1)")
    ap.add_argument("--luck", type=int, default=None, help="spec CLOUDS: other dice for the creatures of a --from run (absent = 0)")
    ap.add_argument("--no-film", action="store_true")
    ap.add_argument("--closeups", default="", help="days with a close-up film, such as 1,8,16 (0 = the start)")
    ap.add_argument("--genes", type=int, default=None, help="spec GENES: the seed of the body genes (absent = off)")
    ap.add_argument("--test-gene", type=float, default=0.0, help="spec GENES: gene 0 makes a step up to this many percent cheaper (stage 0a: 10)")
    ap.add_argument("--bonds", default=None, choices=["free", "shut"], help="spec BONDS: bonds on, with free or shut valves (needs --genes)")
    ap.add_argument("--study", default=None, help="the study page (.md) with both bets, written before the run")
    ap.add_argument("--no-bets", default=None, metavar="WHY", help="instead of --study: why this run needs no bets")
    ap.add_argument("--start-anyway", default=None, metavar="WHY", help="start although the launch check says no")
    a = ap.parse_args()
    kw = dict(films=not a.no_film, closeups=[int(x) for x in a.closeups.split(",") if x.strip()])
    if a.genes is not None:   # spec GENES: the test gene belongs to a world with genes
        if not 0 <= a.genes < 2 ** 32:
            ap.error("--genes must be 0..2**32-1")
        if not 0.0 <= a.test_gene <= 100.0:
            ap.error("--test-gene must be 0..100")
        kw["genes"] = a.genes
        kw["test16"] = int(round(a.test_gene / 100.0 * 65536))
    elif a.test_gene != 0.0:
        ap.error("--test-gene needs --genes")
    if a.extend is not None and a.bonds is not None:
        ap.error("--extend takes the bonds from the save: no --bonds")
    if a.bonds is not None:
        if a.genes is None or a.test_gene != 0.0:
            ap.error("--bonds needs --genes, and no --test-gene")
        kw["bonds"] = a.bonds
    if os.name == "nt":
        ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(0x80000001))
    if a.source is None and (a.clouds is not None or a.cloud_seed is not None or a.luck is not None):
        ap.error("--clouds, --cloud-seed and --luck need --from")
    if a.source is not None:
        if a.start or a.arm or a.extend or a.bonds or a.genes is not None or a.test_gene != 0.0 or not a.name:
            ap.error("--from takes the world as it is: it needs --name, and no --start, --arm, --extend, --bonds, --genes or --test-gene")
        for seed in (a.cloud_seed, a.luck):
            if seed is not None and not 0 <= seed < 2 ** 32:
                ap.error("--cloud-seed and --luck must be 0..2**32-1")
        if os.path.exists(os.path.join(a.out, a.name + ".json")):
            print("SKIP", a.name, flush=True)
            return
        import lean_load
        lean_load.lean_loading()   # a study world needs 5 GB of memory without it
        _checked(a, a.name, kw, lambda kw: carry_on(a.source, a.name, a.days if a.days is not None else 16, a.out, sky=a.clouds or "off",
                                                    cloud_seed=1 if a.cloud_seed is None else a.cloud_seed, luck=a.luck or 0, **kw))
        return
    if a.extend is not None:
        if a.genes is not None or a.test_gene != 0.0:   # spec GENES: an extending world takes its genes from the save
            ap.error("--extend takes the genes from the save: no --genes and no --test-gene")
        if os.path.exists(os.path.join(a.out, a.extend + "-x.json")):
            print("SKIP", a.extend, flush=True)
            return
        _checked(a, a.extend + "-x", kw, lambda kw: extend(a.out, a.extend, a.days if a.days is not None else 8, **kw))
        return
    if not a.start or not a.arm or not a.name:
        ap.error("run needs --start, --arm and --name")
    if os.path.exists(os.path.join(a.out, a.name + ".json")):
        print("SKIP", a.name, flush=True)
        return
    _checked(a, a.name, kw, lambda kw: run(a.start, a.arm, a.days if a.days is not None else 16, a.out, a.name, **kw))


def _checked(a, name, kw, go):
    """A run from the command line: the launch check, the run, the speed log, the after-run check. None of them touches
    the world, and only the launch check can stop a run (before the world loads)."""
    import kin_tmp
    import launch_check
    import run_check
    import speed_log
    import study_page
    root = study_page.REPO
    kin_tmp.use()   # temp files go where this PC wants them
    bonds, arm = a.bonds or "off", a.arm
    first = a.source if a.source is not None else a.extend and os.path.join(a.out, a.extend)
    if first:   # both stand in the first run's .json
        try:
            with open(first + ".json", encoding="utf-8") as fh:
                base = json.load(fh)
        except OSError:
            raise SystemExit("no %s.json to go on from" % first)
        except ValueError:
            raise SystemExit("%s.json can't be read" % first)
        bonds, arm = base.get("bonds", "off"), base.get("arm")
        if a.extend and a.study is None and a.no_bets is None:   # a longer run belongs to the same study
            a.study, a.no_bets = base.get("study"), base.get("no_bets")
            a.study = a.study and os.path.join(root, a.study)
    study = os.path.abspath(a.study) if a.study else None
    live = launch_check.Live(launch_check.live_dir(root), name, bonds)   # before the check: two starts at once see each other
    launch_check.gate(a.out, name, study, a.no_bets, bonds, root, force=a.start_anyway)
    extra = dict(films=bool(kw["films"]))
    if study:
        try:
            page = os.path.relpath(study, root)
        except ValueError:   # a page on another drive, started anyway
            page = study
        extra.update(study=page.replace(os.sep, "/"), study_sha=study_page.sha(study),
                     bets=study_page.bets_of(study))
    if a.no_bets:
        extra["no_bets"] = a.no_bets
    if a.start_anyway:
        extra["start_anyway"] = a.start_anyway
    version = speed_log.code_version(root)   # before the run: the code may change while it goes
    clock, info = speed_log.Clock(live.poll), dict(errors=[], closeups=[])
    try:
        go(dict(kw, clock=clock, extra=extra, info=info))
    except Exception as e:
        info["errors"].append("the run stopped: %s: %s" % (type(e).__name__, e))
        raise
    finally:
        live.close()
        if "card" in info:   # the days are finished, even if a picture failed after them
            speed_log.finish(os.path.join(root, "runs", "speed-log.csv"), dict(
                info, **clock.done(bd.DAY), date=speed_log.now(), version=version, run=name, arm=arm, bonds=bonds,
                films=int(kw["films"]), together=live.max_others, days=clock.days))
        run_check.report(a.out, name, films=kw["films"], closeups=info["closeups"], run_errors=info["errors"])


if __name__ == "__main__":
    main()
