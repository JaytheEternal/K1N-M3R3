# film.py -- the FILM tool: records how many creatures of each class stand on each square, then
# turns the recording into a film, a picture strip and a list of odd moments. CPU only: numpy, PIL, imageio_ffmpeg.
# spec FILM: NAME-film.bin, line 1 is a JSON object in UTF-8, then records '<II' = (t, number of bytes).
import base64
import json
import os
import struct
import types
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import globe_cpu as gc
import snap_globe as sg

MAP_TOP = 40                       # spec FILM: the map starts at row 40; the top 40 rows are the legend band
CLIP = 255                         # spec FILM: counts above 255 are stored as 255
GROUPS = ("g0", "g1", "g2", "g3", "gen", "alive")    # spec FILM: the order odd moments are looked at in
NEED = dict(alive=1.15)            # spec FILM: the ratio a hit needs; every other group needs 2.0
SHARE_FLOOR = 0.02                 # spec FILM: a hit needs max(a, b) >= 0.02 * n_alive
THROTTLE = 1.0                     # spec FILM: one entry per (group, up) per this many days
SLOT = 190                         # spec FILM: legend slot width in pixels; 5 slots fit in W = 1024
BANNER = (230, 230, 235)           # spec FILM: text colour on the black legend band
EDGE = (150, 160, 200)             # spec FILM: the lowland outline colour


def _zlib6(data):
    """spec FILM: record bodies and the ground map are zlib level 6 of raw bytes."""
    return zlib.compress(data, 6)


def _b64(data):
    """spec FILM: the ground map travels as zlib of a uint8 array, then base64 text."""
    return base64.b64encode(_zlib6(data)).decode("ascii")


def _unzlib(blob):
    """spec FILM: a record body is zlib of a uint8 array."""
    return zlib.decompress(blob)


class Recorder(object):
    """spec FILM: writes line 1, then one record per add(t, sq, cls), flushing after each."""

    def __init__(self, path, N, names, colors, day, t0, ground=None, land=None, sun=None):
        """land: dict(names, colors), one per value of ground, for the earth look; sun: dict(day_steps, year_days,
        tilt_deg) shades the night side. Without land the plain look is drawn."""
        self.path = path
        self.N = int(N)
        self.S = 6 * self.N * self.N
        self.names = [str(n) for n in names]
        self.C = len(self.names)
        self.colors = [[int(v) for v in c] for c in colors]
        self.day = int(day)
        self.t0 = int(t0)
        if ground is not None:
            ground = np.asarray(ground, dtype=np.uint8)
            if ground.size != self.S:
                raise ValueError("ground must have %d squares" % self.S)
        self.ground = None if ground is None else ground
        self.head = dict(kind="kinmere-film", v=1, N=self.N, day=self.day, t0=self.t0,
                         names=self.names, colors=self.colors,
                         ground=None if self.ground is None else _b64(self.ground.tobytes()))
        if land is not None:
            self.head["land"] = land
        if sun is not None:
            self.head["sun"] = sun
        self.fh = open(path, "wb")
        self.fh.write((json.dumps(self.head) + "\n").encode("utf-8"))
        self.fh.flush()
        self.closed = False

    def add(self, t, sq, cls):
        """spec FILM: count sq with cls by bincount, write one record and flush. Writes nothing on a bad value."""
        sq = np.asarray(sq, dtype=np.int64).ravel()
        cls = np.asarray(cls, dtype=np.int64).ravel()
        if sq.size != cls.size:
            raise ValueError("sq and cls must have the same length")
        if sq.size and (int(sq.min()) < 0 or int(sq.max()) > self.S - 1):
            raise ValueError("sq outside 0..%d" % (self.S - 1))
        if cls.size and (int(cls.min()) < 0 or int(cls.max()) > self.C - 1):
            raise ValueError("cls outside 0..%d" % (self.C - 1))
        bin = np.minimum(np.bincount(cls * self.S + sq, minlength=self.C * self.S), CLIP)
        bin = bin.astype(np.uint8).reshape(self.C, self.S)
        blob = _zlib6(bin.tobytes())
        self.fh.write(struct.pack("<II", int(t), len(blob)))
        self.fh.write(blob)
        self.fh.flush()

    def close(self):
        """spec FILM: close() can be called twice."""
        if not self.closed:
            self.closed = True
            self.fh.close()


def head(path):
    """spec FILM: the dict of line 1, with ground turned back into a uint8 array or None."""
    with open(path, "rb") as fh:
        line = fh.readline()
    hd = json.loads(line.decode("utf-8"))
    text = hd.get("ground")
    hd["ground"] = None if text is None else np.frombuffer(_unzlib(base64.b64decode(text)),
                                                           dtype=np.uint8)
    return hd


def looks(path):
    """spec FILM: a generator of (t, uint8 (C, S)); a last record that is cut short is left out."""
    hd = head(path)
    C = len(hd["names"])
    S = 6 * int(hd["N"]) * int(hd["N"])
    with open(path, "rb") as fh:
        fh.readline()
        while True:
            raw = fh.read(8)
            if len(raw) < 8:
                return
            t, size = struct.unpack("<II", raw)
            blob = fh.read(size)
            if len(blob) < size:
                return   # spec FILM: the cut short record is left out, not an error
            yield int(t), np.frombuffer(_unzlib(blob), dtype=np.uint8).reshape(C, S)


_PIX = dict()


def pixels(N, W):
    """spec FILM: the square under each pixel as int64 (W // 2, W), kept in a dict so a film does it once."""
    key = (int(N), int(W))
    if key in _PIX:
        return _PIX[key]
    x, y = np.meshgrid(np.arange(W, dtype=np.float64), np.arange(W // 2, dtype=np.float64))
    lon = -np.pi + (x + 0.5) * 2.0 * np.pi / W
    lat = np.pi / 2.0 - (y + 0.5) * np.pi / (W / 2)
    d = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)
    out = np.asarray(sg.dir_to_square(d, N), dtype=np.int64)
    _PIX[key] = out
    return out


def picture(t, counts, hd, W=1024):
    """spec FILM: a PIL RGB image W wide and W // 2 + 40 high: a legend band over the map."""
    N = int(hd["N"])
    S = 6 * N * N
    C = len(hd["names"])
    H = W // 2 + MAP_TOP
    counts = np.asarray(counts, dtype=np.int64)
    n = counts.sum(0)   # spec FILM: the creatures on a square, summed over classes, int64
    if hd.get("land") is not None and hd.get("ground") is not None:
        out = Image.new("RGB", (W, H), (0, 0, 0))
        out.paste(Image.fromarray(_earth(t, counts, n, hd, W)), (0, MAP_TOP))
        _legend(out, hd, counts, n.sum(), t, W)
        return out
    total = np.zeros((S, 3), dtype=np.float64)
    for c in range(C):
        total += counts[c][:, None] * np.asarray(hd["colors"][c], dtype=np.float64)
    live = n > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        mean = total / np.maximum(n[:, None], 1)
    factor = 0.25 + 0.75 * np.minimum(1.0, np.sqrt(np.maximum(n, 0) / 16.0))
    ground = hd.get("ground")
    ground = np.zeros(S, dtype=np.uint8) if ground is None else np.asarray(ground, dtype=np.uint8)[:S]
    sqmap = pixels(N, W)   # spec FILM: the square under each map pixel
    low = (ground[sqmap] == 1).reshape(W // 2, W)   # spec FILM: lowland per map pixel
    rgb = np.where(live[:, None], mean * factor[:, None],
                   np.where((ground == 1)[:, None], np.array([10, 14, 40], dtype=np.float64),
                            np.array([24, 24, 30], dtype=np.float64)))
    rgb = rgb[sqmap].reshape(W // 2, W, 3)
    img = np.rint(rgb).astype(np.uint8)
    edge = np.zeros((W // 2, W), dtype=bool)   # spec FILM: the lowland outline, one pixel wide
    edge[:, :-1] = low[:, :-1] != low[:, 1:]
    edge[:-1, :] |= low[:-1, :] != low[1:, :]
    if edge.any():
        blend = np.rint((img.astype(np.float64) + np.array(EDGE, dtype=np.float64)) / 2.0)
        img = np.where(edge[:, :, None], blend.astype(np.uint8), img)
    out = Image.new("RGB", (W, H), (0, 0, 0))
    out.paste(Image.fromarray(img), (0, MAP_TOP))
    _legend(out, hd, counts, n.sum(), t, W)
    return out


def _shade(t, hd, W):
    """(W // 2, W, 1): 1 under the sun down to 0.55 at night; 1 everywhere without a sun in the header."""
    sun = hd.get("sun")
    if sun is None:
        return np.ones((W // 2, W, 1))
    lon = -np.pi + (np.arange(W) + 0.5) * 2.0 * np.pi / W   # the same directions as pixels()
    lat = np.pi / 2.0 - (np.arange(W // 2) + 0.5) * np.pi / (W / 2)
    s = np.array(gc.sun_vector(types.SimpleNamespace(**sun), int(t)), dtype=np.float64) / 32768.0
    up = np.cos(lat)[:, None] * (np.cos(lon) * s[0] + np.sin(lon) * s[1])[None, :] + np.sin(lat)[:, None] * s[2]
    return (0.55 + 0.45 * np.sqrt(np.clip(up, 0.0, 1.0)))[:, :, None]


def _earth(t, counts, n, hd, W):
    """The earth look (Jay, 12/26): the land in its own colours, day and night, and the creatures over it, denser where
    there are more of them. The land always shows through."""
    sqmap = pixels(int(hd["N"]), W)
    land = np.asarray(hd["land"]["colors"], dtype=np.float64)[np.asarray(hd["ground"], dtype=np.int64)]
    mix = (counts.T @ np.asarray(hd["colors"], dtype=np.float64)) / np.maximum(n, 1)[:, None]
    a = np.minimum(0.85, 0.75 * np.sqrt(n / 12.0))[:, None]
    under = land[sqmap].reshape(W // 2, W, 3) * _shade(t, hd, W)
    a, mix = a[sqmap].reshape(W // 2, W, 1), mix[sqmap].reshape(W // 2, W, 3)
    return np.rint(under * (1.0 - a) + mix * a).astype(np.uint8)


def _legend(out, hd, counts, total, t, W):
    """spec FILM: the top 40 rows: day and creature count, then one legend item per class."""
    d = ImageDraw.Draw(out)
    font = ImageFont.load_default(size=16)
    day = (int(t) - int(hd["t0"])) / float(hd["day"])
    d.text((8, 4), "day %.2f  creatures %d" % (day, int(total)), fill=BANNER, font=font)
    land = hd.get("land")
    if land is not None and hd.get("ground") is not None:   # the kinds of land that are on this map, right of the day
        x = 330
        for v in np.unique(np.asarray(hd["ground"])):
            d.rectangle([x, 7, x + 11, 18], fill=tuple(int(c) for c in land["colors"][int(v)]))
            d.text((x + 16, 4), land["names"][int(v)], fill=BANNER, font=font)
            x += 40 + int(d.textlength(land["names"][int(v)], font=font))
    x = 8
    for c in range(len(hd["names"])):
        share = int(round(100.0 * float(counts[c].sum()) / float(total))) if total else 0
        box = MAP_TOP - 20
        d.rectangle([x, box, x + 11, box + 11], fill=tuple(int(v) for v in hd["colors"][c]))
        d.text((x + 16, box), "%s %d%%" % (hd["names"][c], share), fill=BANNER, font=font)
        x += SLOT


def _ffmpeg_out(path, size, fps):
    """spec FILM: write_frames gives a generator; send(None) once, then one frame per send."""
    import imageio_ffmpeg
    g = imageio_ffmpeg.write_frames(path, size, fps=fps, codec="libx264", macro_block_size=2)
    g.send(None)
    return g


def movie(path, out, fps=24, W=1024):
    """spec FILM: one frame per look, sent one by one; returns the number of frames."""
    hd = head(path)
    g = _ffmpeg_out(out, (int(W), W // 2 + MAP_TOP), fps)
    frames = 0
    try:
        for t, counts in looks(path):
            g.send(np.asarray(picture(t, counts, hd, W), dtype=np.uint8).tobytes())
            frames += 1
    finally:
        g.close()
    return frames


def strip(path, out, W=480, cols=4):
    """spec FILM: for day k = 0, 1, 2, ... the first look with t >= t0 + k * day, in a grid."""
    hd = head(path)
    day = int(hd["day"])
    t0 = int(hd["t0"])
    W = int(W)
    cols = int(cols)
    h1 = max(1, int(round((1024 // 2 + MAP_TOP) * W / 1024.0)))   # the shape of picture(W=1024)
    picks = list()
    k = None   # the next day to show; a run that goes on starts at its own first day
    for t, counts in looks(path):
        if k is None:
            k = max(0, (t - t0) // day)
        if t >= t0 + k * day:   # spec FILM: this look is the first one of that day
            picks.append((int(t), counts))
            k += 1
    if not picks:
        return 0
    tiles = list()
    for t, counts in picks:
        big = picture(t, counts, hd, W=1024)
        tiles.append(big.resize((W, h1), Image.LANCZOS))
    rows = (len(tiles) + cols - 1) // cols
    grid = Image.new("RGB", (cols * W, rows * h1), (0, 0, 0))
    for i, tile in enumerate(tiles):
        grid.paste(tile, ((i % cols) * W, (i // cols) * h1))
    grid.save(out)
    return len(tiles)


def _num(row, name):
    """spec FILM: csv.DictReader values are text, so read them as floats."""
    return float(row[name])


def way_rows(path):
    """spec FILM: the csv-like rows of the film's own classes, one per look (columns t, n_alive, n_<class name>)."""
    names = head(path)["names"]
    rows = list()
    for t, counts in looks(path):
        n = counts.sum(axis=1, dtype=np.int64)
        rows.append(dict([("t", t), ("n_alive", int(n.sum()))] + [("n_" + k, int(v)) for k, v in zip(names, n)]))
    return rows


def odd(rows, t0, day, groups=GROUPS):
    """spec FILM: the odd moments: a group that jumps by need in a day, one entry per (group, up)."""
    t0 = float(t0)
    day = float(day)
    last = dict()
    out = list()
    for i in range(24, len(rows)):   # spec FILM: 24 rows a day, so row i - 24 is one day earlier
        t = _num(rows[i], "t")
        now = (t - t0) / day
        al = _num(rows[i], "n_alive")
        for group in groups:
            a = _num(rows[i - 24], "n_" + group)
            b = _num(rows[i], "n_" + group)
            top = max(a, b)
            need = NEED.get(group, 2.0)
            if top < SHARE_FLOOR * al or top <= 0.0:
                continue
            if not (b >= need * a or a >= need * b):
                continue
            up = b > a
            ago = last.get((group, up))
            if ago is None or now - ago > THROTTLE:   # spec FILM: one entry per day per (group, up)
                out.append(dict(day=round(now, 2), t=int(t), group=group, up=bool(up),
                                before=a, after=b, alive=al))
            last[(group, up)] = now   # spec FILM: remember now even when no entry was added
    return out


def make(folder, name, fps=24):
    """spec FILM: film, strip and odd pictures from folder/name-film.bin and folder/name.csv."""
    bin_path = os.path.join(folder, name + "-film.bin")
    csv_path = os.path.join(folder, name + ".csv")
    res = dict(frames=0, strip=0, odd=0, errors=list())
    try:
        hd = head(bin_path)
    except Exception as e:   # spec FILM: make never raises
        res["errors"].append("head: %s: %s" % (type(e).__name__, e))
        return res
    try:
        res["frames"] = movie(bin_path, os.path.join(folder, name + "-film.mp4"), fps=fps)
    except Exception as e:
        res["errors"].append("movie: %s: %s" % (type(e).__name__, e))
    try:
        res["strip"] = strip(bin_path, os.path.join(folder, name + "-strip.png"))
    except Exception as e:
        res["errors"].append("strip: %s: %s" % (type(e).__name__, e))
    if not os.path.isfile(csv_path):
        return res   # spec FILM: a missing csv only skips the odd part
    try:
        import csv
        with open(csv_path, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        entries = odd(rows, hd["t0"], hd["day"])
        entries += odd(way_rows(bin_path), hd["t0"], hd["day"], hd["names"])   # the ways of life the film shows
        entries.sort(key=lambda e: e["t"])
        with open(os.path.join(folder, name + "-odd.json"), "w", encoding="utf-8") as fh:
            json.dump(entries, fh, indent=1)
        shots = dict()
        todo = sorted(range(len(entries)), key=lambda k: entries[k]["t"])
        for t, counts in looks(bin_path):   # spec FILM: the last look with t <= the entry's t
            while todo and entries[todo[0]]["t"] < t:
                todo.pop(0)
            for k in todo:
                shots[k] = (int(t), counts)
        for k, entry in enumerate(entries):
            shot = shots.get(k)
            if shot is not None:
                picture(shot[0], shot[1], hd).save(
                    os.path.join(folder, name + "-odd-%d.png" % (k + 1)))
        res["odd"] = len(entries)
    except Exception as e:
        res["errors"].append("odd: %s: %s" % (type(e).__name__, e))
    return res


def _check(label, ok):
    """spec FILM: one line per selftest check."""
    print("%s %s" % ("PASS" if ok else "FAIL", label))
    return ok


def _selftest():
    """spec FILM: checks a..h on N = 16, 5 classes, 49 looks 100 steps apart, day 2400."""
    import tempfile
    import kin_tmp
    kin_tmp.use()
    good = True
    N, C, day, t0 = 16, 5, 2400, 1000
    S = 6 * N * N
    rng = np.random.default_rng(1)
    names = ["alpha", "beta", "gamma", "delta", "eps"]
    colors = [[255, 60, 60], [60, 255, 120], [80, 120, 255], [255, 220, 60], [200, 60, 220]]
    ground = (rng.random(S) < 0.5).astype(np.uint8)
    tmp = tempfile.mkdtemp(prefix="film_")
    bin_path = os.path.join(tmp, "w-film.bin")
    times = [t0 + 100 * i for i in range(49)]
    raw = list()
    for i in range(49):
        counts = np.zeros((C, S), dtype=np.uint16)
        k = int(rng.integers(0, 30))
        if k:
            sq = rng.choice(S, size=k, replace=False)
            for s, c in zip(sq, rng.integers(0, C, size=k)):
                counts[c][s] = min(300, int(counts[c][s]) + 1)
        raw.append(counts)
    raw[3][0][7] = 300   # spec FILM: 300 creatures go in, and 255 comes out
    raw[3][1][9] = 0
    raw[7] = np.zeros((C, S), dtype=np.uint16)   # spec FILM: a look with no creatures
    want = [np.minimum(r, 255).astype(np.uint8) for r in raw]
    def _pairs(i):
        """spec FILM: one sq entry per creature, so a square with 300 gets 300 entries."""
        sqs = list()
        clss = list()
        for c in range(C):
            for s in np.nonzero(raw[i][c])[0]:
                v = int(raw[i][c][s])
                if v > 255:   # spec FILM: more than 255 in a square are stored as 255
                    sqs.extend([int(s)] * v)
                    clss.extend([c] * v)
                else:
                    sqs.append(int(s))
                    clss.append(c)
        return sqs, clss

    rec = Recorder(bin_path, N, names, colors, day, t0, ground)
    for i, t in enumerate(times):
        sqs, clss = _pairs(i)
        rec.add(t, np.array(sqs, dtype=np.int64), np.array(clss, dtype=np.int64))
    rec.close()
    got = list(looks(bin_path))
    good &= _check("a: looks gives back the 49 counts",
                   len(got) == 49 and all(np.array_equal(a[1], b) for a, b in zip(got, want)))
    good &= _check("a: 300 creatures read back as 255", got[3][1][0][7] == 255)
    good &= _check("a: the empty look reads back as all zero", not got[7][1].any())
    cut = os.path.join(tmp, "w-cut-film.bin")
    data = open(bin_path, "rb").read()
    with open(cut, "wb") as fh:
        fh.write(data[:-10])
    good &= _check("b: a cut short last record gives 48 looks", len(list(looks(cut))) == 48)
    bad = os.path.join(tmp, "w-bad-film.bin")
    same = os.path.join(tmp, "w-same-film.bin")
    with open(same, "wb") as fh:
        fh.write(data)
    rec = Recorder(bad, N, names, colors, day, t0, ground)
    for i, t in enumerate(times[:5]):
        sqs, clss = _pairs(i)
        rec.add(t, np.array(sqs, dtype=np.int64), np.array(clss, dtype=np.int64))
    raised = [False, False]
    for which in (0, 1):
        try:
            if which == 0:
                rec.add(9999999, np.array([S], dtype=np.int64), np.array([0], dtype=np.int64))
            else:
                rec.add(8888888, np.array([1], dtype=np.int64), np.array([C], dtype=np.int64))
        except ValueError:
            raised[which] = True
    rec.close()
    good &= _check("c: bad sq and bad cls raise ValueError", raised[0] and raised[1])
    back = list(looks(bad))
    good &= _check("c: the file still reads as before",
                   len(back) == 5 and all(np.array_equal(a[1], b) for a, b in zip(back, want[:5])) and
                   len(list(looks(same))) == 49)
    mp4 = os.path.join(tmp, "w-film.mp4")
    good &= _check("d: movie returns 49 frames", movie(bin_path, mp4) == 49)
    import imageio_ffmpeg
    reader = imageio_ffmpeg.read_frames(mp4)
    meta = next(reader)
    nread = sum(1 for _ in reader)
    good &= _check("d: the mp4 reads back 49 frames of 1024 x 552",
                   nread == 49 and tuple(meta["size"]) == (1024, 552))
    png = os.path.join(tmp, "w-strip.png")
    h1 = (1024 // 2 + 40) * 480 // 1024 + 1
    good &= _check("e: strip gives 3 pictures for days 0, 1, 2", strip(bin_path, png) == 3)
    size = Image.open(png).size
    good &= _check("e: the strip is 1920 wide and one row tall", size[0] == 1920 and 0 < size[1] <= h1)
    rows = list()
    for i in range(35):
        rows.append(dict(t=str(t0 + 100 * i), n_alive="1000", n_g0="100",
                         n_g1="100" if i < 24 else "250",
                         n_g2="100", n_g3="100", n_gen="100"))
    hits = odd(rows, t0, day)
    good &= _check("f: g1 100 to 250 of 1000 gives exactly one entry, up True",
                   len(hits) == 1 and hits[0]["group"] == "g1" and hits[0]["up"] is True and
                   hits[0]["before"] == 100.0 and hits[0]["after"] == 250.0 and
                   hits[0]["alive"] == 1000.0 and hits[0]["t"] == t0 + 2400)
    hd = head(bin_path)
    px = pixels(N, 1024)
    gm = np.asarray(hd["ground"])[px].reshape(512, 1024)   # spec FILM: lowland per map pixel
    away = (gm == 1) & (np.roll(gm, -1, 1) == gm) & (np.roll(gm, -1, 0) == gm)
    y, x = divmod(int(np.argmax(away.ravel())), 1024)
    sq = int(px[y, x])
    pic = picture(t0, np.zeros((C, S), dtype=np.uint8), hd)
    good &= _check("g: picture is 1024 x 552", pic.size == (1024, 552))
    blank = np.asarray(pic)[MAP_TOP + y, x]
    good &= _check("g: an empty lowland square away from the outline is (10, 14, 40)",
                   gm[y, x] == 1 and list(blank) == [10, 14, 40])
    one = np.zeros((C, S), dtype=np.uint8)
    one[0][sq] = 16
    filled = np.asarray(picture(t0, one, hd))[MAP_TOP + y, x]
    good &= _check("g: a square with 16 of class 0 has exactly colour 0", list(filled) == colors[0])
    folder = os.path.join(tmp, "mk")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "no-csv-film.bin"), "wb") as fh:
        fh.write(data)
    res = make(folder, "no-csv")
    good &= _check("h: a missing csv gives errors [] and odd 0",
                   res["errors"] == list() and res["odd"] == 0 and res["frames"] == 49 and
                   res["strip"] == 3 and os.path.isfile(os.path.join(folder, "no-csv-film.mp4")) and
                   os.path.isfile(os.path.join(folder, "no-csv-strip.png")))
    print("FILM SELFTEST OK" if good else "FILM SELFTEST FAIL")


def main():
    """spec FILM: make FOLDER NAME prints the dict of make; --selftest runs the selftest."""
    import sys
    argv = sys.argv[1:]
    if argv[:1] == ["--selftest"]:
        _selftest()
    elif len(argv) == 3 and argv[0] == "make":
        print(make(argv[1], argv[2]))
    else:
        print("usage: film.py make FOLDER NAME | film.py --selftest")


if __name__ == "__main__":
    main()
