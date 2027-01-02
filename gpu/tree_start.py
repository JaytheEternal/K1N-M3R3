# tree_start.py -- a world with the new trees starts from a forest that has settled (GlobeParams.tree_settle days, step 2 of the tree plan).
# grow() lets the forest grow alone on the card, before step 0, exactly as tree_ref.TreeRef.grow does. settle() is what recipe.new calls:
# it takes a stored copy of the same forest when there is one, and else grows it and stores it.
#
# The mix it starts from is the one every new world starts from: each tree of today's forest (forest_spinup days of it) gets a shape by
# dice, the same chance for every height, fruit, seed and wood store. Nobody picks the winner. All trees tall at the start is ruled out:
# in the long runs (PROJECTS/forests/results.md) such a forest all but died.
import hashlib
import os
import time

import numpy as np
import wgpu

import clouds
import globe_cpu as gc
import tree_ref as tr
import tree_world

HERE = os.path.dirname(os.path.abspath(__file__))
OWN = os.path.join(HERE, "tree-starts")          # stored copies. Not in the repo; safe to delete at any time
SPARE = os.path.join(os.path.expanduser("~"), "Documents", "Kinmere", "tree-starts")   # where Kinmere lies in a place that can't be written to
FOLDER = OWN                                     # where settle() stores by itself; "" = nowhere
KEEP = 8                                         # so many copies stay, the ones used last
BATCH = 50                                       # tree ticks sent to the card at once
RULES = ("tree_start.py", "tree_world.py", "tree_ref.py", "tall_trees.py", "trees.wgsl", "forest_ref.py", "forest_gpu.py", "forest.wgsl",
         "field_globe.wgsl", "globe_gpu.py", "globe_cpu.py", "globe_geom.py", "clouds.py", "field_cpu.py")   # any change in these: no old copy fits
NOT_THE_TREES = ("n0", "capacity", "luck")       # settings that can't touch a forest without creatures. Every other one counts


def grow(w, ticks=None, progress=None):
    """Let the forest of a new world (step 0) grow alone, with this world's own map, light and clouds. It stands on its real squares but the
    ground's food is not touched: what the forest drops or leaves is thrown away, as nobody lives there yet.
    progress(done, all): called now and then; what it raises stops the work and leaves the world useless.
    -> the energy book of these days: had + captured = has + living + fruit + rot, or a RuntimeError."""
    F, fld, q, p = w.forest, w.fld, w.queue, w.p
    n = tr.settle_ticks(p) if ticks is None else ticks
    if w.t != 0 or F.tick_no != 0:
        raise ValueError("a forest settles before the first step only")
    K, c, size = w.K * tr.TICK, fld.cur, 4 * p.F * p.S
    parts = [(fld.step_buf, 48), (F.params, 144)] + [(fld.waves_buf, fld.waves_size)] * bool(p.clouds)
    each = sum(x for _, x in parts)
    told = w.device.create_buffer(size=BATCH * each, usage=wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST)
    fld.cloud_on = 1 if p.clouds else 0
    book = dict(had=F.store_total(), light=0, **{k: 0 for k in tree_world.COUNTS if k not in ("store", "overflow")})
    enc = w.device.create_command_encoder()
    enc.copy_buffer_to_buffer(fld.fields[c], 0, fld.fields[1 - c], 0, size)     # the real ground waits in the other buffer
    q.submit([enc.finish()])
    for start in range(0, n, BATCH):
        ticks_now = range(start, min(start + BATCH, n))
        words, lists = [], []
        for i in ticks_now:
            t = (i - n) * tr.TICK                # counts up to 0: the sun, the seasons and the clouds run on without a jump
            names, sun = ["choose", "ground"], (0, 0, 0)
            if F.tick_no % F.n.every == 0:
                names += ["live"] * (F.tick_no > 0) + ["shade"]
                sun = gc.sun_vector(p, t + F.n.every * tr.TICK // 2)
            words += [fld._step_bytes(*gc.sun_vector(p, t + tr.TICK // 2), 0, K), F.words(sun, more=tr.SETTLING)]
            if p.clouds:
                kq, begin = clouds.words(p.cloud_seed, p.clouds, t, p.day_steps)
                words.append(fld.waves_bytes(kq, begin, p.cloud_strength16))
            lists.append(names + ["settle", "give"])
            F.tick_no += 1
        q.write_buffer(told, 0, b"".join(words))
        enc = w.device.create_command_encoder()
        enc.clear_buffer(fld.totals_buf)
        enc.clear_buffer(F.sums)
        for j, names in enumerate(lists):
            at = j * each
            for buf, x in parts:
                enc.copy_buffer_to_buffer(told, at, buf, 0, x)
                at += x
            enc.clear_buffer(fld.fields[c])      # an empty ground for every tick, so nothing piles up
            cp = enc.begin_compute_pass()
            if p.clouds:
                cp.set_pipeline(fld.pipe_cloud)
                cp.set_bind_group(0, fld.bg_cloud)
                cp.dispatch_workgroups(fld.sgx, fld.sgy, 1)
            cp.set_pipeline(fld.pipe_sun)
            cp.set_bind_group(0, fld.bg_sun[c])
            cp.dispatch_workgroups(fld.sgx, fld.sgy, 1)
            F.passes(cp, c, names)
            cp.end()
        q.submit([enc.finish()])
        _count(w, book)
        if progress is not None:
            progress(ticks_now[-1] + 1, n)
    hand_over(w, c, book)
    enc = w.device.create_command_encoder()
    enc.copy_buffer_to_buffer(fld.fields[1 - c], 0, fld.fields[c], 0, size)
    enc.clear_buffer(fld.light_buf)              # as in any world before its first step
    enc.clear_buffer(fld.totals_buf)
    q.submit([enc.finish()])
    w._cloud_key = None                          # the sky on the card is not the one of step 0
    book["has"] = F.store_total()
    w._total = w._recompute_total()
    if book["had"] + book["captured"] != book["has"] + book["living"] + book["fruit"] + book["rot"]:
        raise RuntimeError("the energy books of the settling forest don't close: %r" % (book,))
    return book


def hand_over(w, c, book):
    """tree_ref.TreeRef.hand_over: the light caught since the last look is paid out, no shadows, the trees' clock at 0."""
    F = w.forest
    if F.tick_no > 0:
        enc = w.device.create_command_encoder()
        enc.clear_buffer(w.fld.totals_buf)
        enc.clear_buffer(F.sums)
        enc.clear_buffer(w.fld.fields[c])
        cp = enc.begin_compute_pass()
        F.passes(cp, c, ["live"])
        cp.end()
        w.queue.submit([enc.finish()])
        _count(w, book)
    w.queue.write_buffer(F.T, 4 * tr.BY * F.S, np.full(F.S, tr.NONE, np.uint32))
    F.tick_no = 0


def _count(w, book):
    d, sun = w.forest.read_totals(), np.frombuffer(w.queue.read_buffer(w.fld.totals_buf), np.uint64)
    if d["overflow"] or sun[3]:
        raise RuntimeError("a number ran over while the forest settled")
    book["light"] += int(sun[2])
    for k in book:
        if k in d:
            book[k] += d[k]


# ---------------------------------------------------------------- stored copies

def fingerprint(w):
    """What decides how this forest grows, as one text: the rules' own files, the settings, the map, the light and the tables it starts from.
    None when a file of the rules can't be read: then nothing is stored and no copy is used."""
    h = hashlib.sha256()
    try:
        for name in RULES:
            with open(os.path.join(HERE, name), "rb") as f:
                h.update(name.encode() + hashlib.sha256(f.read()).digest())
    except OSError:
        return None
    h.update(repr(sorted((k, v) for k, v in gc.settings_of(w.p).items() if k not in NOT_THE_TREES)).encode())
    h.update(repr((w.K, w.fld.terr_on, tr.settle_ticks(w.p))).encode())
    for a in (w.terrain if w.terrain is not None else np.zeros(0, np.uint32), w.light_mult(),
              np.frombuffer(w.queue.read_buffer(w.forest.rig.light), np.uint32)):
        h.update(_digest(a))
    d = w.tree_tables()
    for k in tree_world.STATE:
        h.update(_digest(d[k]))
    return h.hexdigest()


def _digest(a):
    a = np.ascontiguousarray(a)
    return hashlib.sha256(repr((a.dtype.str, a.shape)).encode() + a.tobytes()).digest()


def _seal(key, d):
    return hashlib.sha256(key.encode() + b"".join(_digest(np.asarray(d[k])) for k in tree_world.STATE)).hexdigest()


def read_copy(path, key, S):
    """The tables in this file, or None when it isn't there, isn't whole or isn't this forest."""
    try:
        with np.load(path, allow_pickle=False) as z:
            d = {k: z[k] for k in tree_world.STATE}
            if str(z["key"]) != key or str(z["seal"]) != _seal(key, d):
                return None
        tree_world.check(d, S)
        return dict(d, ttick=int(d["ttick"]))
    except Exception:                            # a damaged file can fail in many ways, and the forest can always be grown again
        return None


def write_copy(path, key, d):
    """Store the tables -> True; False when the disk says no."""
    part = "%s.%d.part" % (path, os.getpid())
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(part, "wb") as f:
            d = dict(d, ttick=np.array(d["ttick"], np.int64))
            np.savez_compressed(f, key=np.array(key), seal=np.array(_seal(key, d)), **d)
        os.replace(part, path)
    except OSError:
        try:
            os.remove(part)
        except OSError:
            pass
        return False
    try:
        old = sorted((x for x in os.scandir(os.path.dirname(path)) if x.name.startswith("forest-") and x.name.endswith(".npz")),
                     key=lambda x: x.stat().st_mtime, reverse=True)
        for x in old[KEEP:]:
            os.remove(x.path)
    except OSError:                              # an old copy too many does no harm
        pass
    return True


def settle(w, folder=None, progress=None):
    """Give a new world (step 0, its map already set) its settled forest. folder: where copies are stored, FOLDER when None; "" = none.
    Kinmere's own folder can lie where nobody may write, as under Program Files; its copies then go to SPARE, and are looked for there too.
    -> dict(days, copy = taken from a stored copy, seconds); None when there is nothing to settle."""
    n = tr.settle_ticks(w.p) if w.p.tree_rules else 0
    if n == 0:
        return None
    t0, folder = time.perf_counter(), FOLDER if folder is None else folder
    key = fingerprint(w) if folder else None
    paths = [os.path.join(x, "forest-%s.npz" % key[:32]) for x in ((OWN, SPARE) if folder == OWN else (folder,))] if key else []
    d = None
    for path in paths:
        d = read_copy(path, key, w.p.S)
        if d is not None:
            break
    if d is not None:
        w.set_tree_tables(d)
        try:
            os.utime(path)                       # used last
        except OSError:
            pass
    else:
        grow(w, progress=progress)
        if key:
            tables = w.tree_tables()
            any(write_copy(path, key, tables) for path in paths)   # the first place that takes it
    return dict(days=n / tr.TICKS_DAY, copy=d is not None, seconds=time.perf_counter() - t0)
