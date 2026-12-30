# switch_day.py -- PROJECTS/clouds/switch-day.md: day 33 of a finished first-look world with the clouds switched on or off, followed as cloud_day.py does.
# Reads the saved world, never writes it. Needs the graphics card. Run from gpu/: python -B ../PROJECTS/clouds/switch_day.py RUN on|off|same FROM OUT
import json, os, sys, zipfile
import numpy as np
sys.path.insert(0, os.getcwd())
import cloud_count as cc, cloud_day, clouds, lean_load, savegame

SEED, FIFTHS, LOOKS = 1, 5, 43      # 5 x 43 looks of 20 steps = one day


class Rows:
    """The rows of an uncompressed .npy table, read from the file when asked for: neither the table nor a memory map of it fills the memory."""
    def __init__(self, path):
        m = np.load(path, mmap_mode="r")
        assert m.ndim == 2 and m.dtype == np.uint32 and m.flags.c_contiguous
        self.path, self.shape, self.ndim, self.start, self.dtype = path, m.shape, 2, m.offset, m.dtype

    def astype(self, dtype, **k):
        assert dtype == np.uint32
        return self

    def __getitem__(self, rows):
        rows = np.asarray(rows)
        assert np.array_equal(rows, np.arange(rows[0], rows[0] + rows.size)), "the rows are not in order"
        n = self.shape[1]
        return np.fromfile(self.path, np.uint32, rows.size * n, offset=self.start + int(rows[0]) * n * 4).reshape(rows.size, n)


def brains_from_disk(save, out):
    """The brain table (1.5 GB) is unpacked to a file and read from there piece by piece, not held in memory. Same bytes; the file is made again each time."""
    with zipfile.ZipFile(save) as z:      # checks the bytes while it unpacks
        z.extract("bw2.npy", out)
    path, box = os.path.join(out, "bw2.npy"), np.lib.npyio.NpzFile
    take = box.__getitem__
    box.__getitem__ = lambda self, key: Rows(path) if key == "bw2" else take(self, key)


def main():
    run, way, src, out = sys.argv[1:5]
    assert way in ("on", "off", "same")      # same: nothing switched, must repeat the first look's own day 33 exactly
    os.makedirs(out, exist_ok=True)
    lean_load.lean_loading()
    brains_from_disk(os.path.join(src, run + "-world.npz"), out)
    w = savegame.load(os.path.join(src, run + "-world.npz"))[0]
    assert way == "same" or int(w.p.clouds) == (0 if way == "on" else 1), "the world already has this sky"
    sky = int(w.p.clouds) if way == "same" else int(way == "on")
    if way == "same":
        want = np.asarray(w.cloud_table())
    elif way == "on":
        w.set_clouds(1, SEED, clouds.STRENGTH16)
        want = np.asarray(clouds.table(w.geom["nq"], SEED, 1, int(w.t), w.p.day_steps, clouds.STRENGTH16))
    else:
        w.set_clouds(0)
        want = np.full(w.p.S, 65536)
    assert np.array_equal(np.asarray(w.cloud_table()).astype(np.int64), want.astype(np.int64)), "the card's sky is not the one asked for"
    parts = [cloud_day.follow(w, SEED, LOOKS) for _ in range(FIFTHS)]
    assert all(q["clouds"] == sky for q in parts)
    s = sum(np.array(q["speed"]) for q in parts)
    doc = dict(run=run, switched=way, t0=parts[0]["t0"], looks=FIFTHS * LOOKS, sky_seed=SEED, deaths=sum(q["deaths"] for q in parts),
               dead=sum(np.array(q["dead"]) for q in parts).tolist(), places=cc.PLACES, kinds=cc.KINDS, ways=parts[0]["ways"], speed=s.tolist(),
               shade_over_sun=float(s[0, 1] / s[0, 0] / (s[1, 1] / s[1, 0])), fifths=parts)
    if way == "same":
        old = json.load(open(os.path.join(src, run + "-cday.json")))
        assert old["dead"] == doc["dead"] and np.allclose(old["speed"], doc["speed"], rtol=1e-12, atol=0), "day 33 is not repeated"
    with open(os.path.join(out, "%s-%s-cday.json" % (run, way)), "w") as fh:
        json.dump(doc, fh)
    print("DONE", run, way, "deaths", doc["deaths"])      # the result itself is read later, all four together


if __name__ == "__main__":
    main()
