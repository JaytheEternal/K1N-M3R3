# closeup.py -- spec FILM: record the creatures of one small window step by step, then make a slow film.
# CPU only: numpy, PIL, imageio_ffmpeg. No GPU code; the world is never run here.
import json
import os
import shutil
import struct
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import globe_cpu as gc

FACE_N = 6             # spec FILM: a cube has 6 faces, cube face 0..5
Q = 65536              # spec FILM: one square = 65536
STEP8 = 256            # spec FILM: x and y are stored so that 256 is one square
LAND = (24, 24, 30)    # spec FILM: ground colour of land
LOW = (10, 14, 40)     # spec FILM: ground colour of lowland
EDGE = (60, 66, 90)    # spec FILM: the thin line where land meets lowland
BANNER = (230, 230, 235)   # spec FILM: legend text colour


def _pad_cum(a):
    """spec FILM: cumulative sums with a zero row and column, so a window sum is four corners."""
    cs = np.zeros((a.shape[0], a.shape[1] + 1, a.shape[2] + 1), dtype=np.int64)
    cs[:, 1:, 1:] = a
    return cs.cumsum(axis=1).cumsum(axis=2)


def _windows(N, size):
    """spec FILM: every candidate window, in the order face, u0, v0."""
    u0s = np.arange(0, N - size + 1, 4)
    f, u0, v0 = np.meshgrid(np.arange(FACE_N), u0s, u0s, indexing="ij")
    return f.ravel(), u0.ravel(), v0.ravel()


def pick(P, N, ground, size=24):
    """spec FILM: the window with the most living creatures, ties to the first; cumulative sums,
    no loop over creatures. With ground, only windows with a lowland share of 0.4..0.6; when there
    is none, or ground is None, all windows are candidates."""
    N = int(N)
    m = np.asarray(P[gc.ROW_ALIVE]) == 1   # only the living: a dead slot may hold anything
    face = np.asarray(P[gc.ROW_FACE], dtype=np.int64)[m]
    pu = np.asarray(P[gc.ROW_PU], dtype=np.int64)[m]
    pv = np.asarray(P[gc.ROW_PV], dtype=np.int64)[m]
    cnt = np.zeros((FACE_N, N, N), dtype=np.int64)
    np.add.at(cnt, (face, pu >> 16, pv >> 16), 1)
    cs = _pad_cum(cnt)
    f, u0, v0 = _windows(N, size)
    n = (cs[f, u0 + size, v0 + size] - cs[f, u0, v0 + size]
         - cs[f, u0 + size, v0] + cs[f, u0, v0])
    if ground is not None:
        g = (np.asarray(ground) == 1).astype(np.int64).reshape(FACE_N, N, N)   # 1 is lowland, 2 and up other land
        lc = _pad_cum((g == 1).astype(np.int64))
        low = (lc[f, u0 + size, v0 + size] - lc[f, u0, v0 + size]
               - lc[f, u0 + size, v0] + lc[f, u0, v0])
        share = low / float(size * size)
        keep = (share >= 0.4) & (share <= 0.6)
        if not keep.any():
            keep[:] = True
        n = np.where(keep, n, -1)
    i = int(np.argmax(n))   # spec FILM: ties go to the first candidate
    return int(f[i]), int(u0[i]), int(v0[i])


class CloseRecorder(object):
    """spec FILM: line 1 is JSON in UTF-8 plus a newline, then one record per add, flushed after
    every record."""

    def __init__(self, path, N, window, names, colors, t0, day, ground=None, size=24, land=None, bonds=False):
        self.path = path
        self.N = int(N)
        self.size = int(size)
        self.face = int(window[0])
        self.u0 = int(window[1])
        self.v0 = int(window[2])
        self.names = [str(n) for n in names]
        self.C = len(self.names)
        self.colors = [[int(v) for v in c] for c in colors]
        self.t0 = int(t0)
        self.day = int(day)
        self.ground = None if ground is None else np.asarray(ground, dtype=np.uint8)
        if self.ground is not None and self.ground.size != FACE_N * self.N * self.N:
            raise ValueError("ground must have %d squares" % (FACE_N * self.N * self.N))
        if self.ground is None:
            gwin = None
        else:
            gwin = (self.ground.reshape(FACE_N, self.N, self.N)[
                self.face, self.u0:self.u0 + self.size,
                self.v0:self.v0 + self.size])
        self.head = dict(kind="kinmere-closeup", v=1, N=self.N, size=self.size,
                        face=self.face, u0=self.u0, v0=self.v0, t0=self.t0, day=self.day,
                        names=self.names, colors=self.colors,
                        ground=None if gwin is None else gwin.tolist())
        if land is not None:
            self.head["land"] = land   # dict(names, colors), one per value of ground
        self.bonds = bool(bonds)
        if self.bonds:   # spec BONDS: every record also holds the bonds between creatures of the window
            self.head["bonds"] = 1
        self.fh = open(path, "wb")
        self.fh.write((json.dumps(self.head) + "\n").encode("utf-8"))
        self.fh.flush()
        self.closed = False

    def add(self, t, P, cls, bond=None):
        """spec FILM: the living creatures of the window in slot order, lowest first. A cls outside
        0..C-1 of a creature in the window raises ValueError and writes nothing."""
        cls = np.asarray(cls, dtype=np.int64).ravel()
        pu = np.asarray(P[gc.ROW_PU], dtype=np.int64)
        pv = np.asarray(P[gc.ROW_PV], dtype=np.int64)
        face = np.asarray(P[gc.ROW_FACE], dtype=np.int64)
        alive = np.asarray(P[gc.ROW_ALIVE]) == 1
        u = pu >> 16
        v = pv >> 16
        inw = (alive & (face == self.face)
               & (u >= self.u0) & (u < self.u0 + self.size)
               & (v >= self.v0) & (v < self.v0 + self.size))
        idx = np.flatnonzero(inw)
        if idx.size and (int(cls[idx].min()) < 0 or int(cls[idx].max()) > self.C - 1):
            raise ValueError("cls outside 0..%d" % (self.C - 1))
        slot = idx.astype(np.uint32)
        x = ((pu - self.u0 * Q) >> 8)[idx].astype(np.uint16)
        y = ((pv - self.v0 * Q) >> 8)[idx].astype(np.uint16)
        cc = cls[idx].astype(np.uint8)
        raw = slot.tobytes() + x.tobytes() + y.tobytes() + cc.tobytes()
        if self.bonds:   # spec BONDS: n first, at the end the pairs as places in this record, each bond once
            raw = struct.pack("<I", idx.size) + raw
            if bond is not None and idx.size:
                b = np.asarray(bond)[idx].astype(np.int64)   # NONE is past the last slot, so it is never found
                at = np.minimum(np.searchsorted(idx, b), idx.size - 1)
                i, k = np.nonzero((idx[at] == b) & (b > idx[:, None]))
                raw += np.stack([i, at[i, k]], 1).astype("<u4").tobytes()
        blob = zlib.compress(raw, 6)
        self.fh.write(struct.pack("<II", int(t), len(blob)))
        self.fh.write(blob)
        self.fh.flush()

    def close(self):
        """spec FILM: close() can be called twice."""
        if not self.closed:
            self.closed = True
            self.fh.close()


def head(path):
    """spec FILM: the dict of line 1."""
    with open(path, "rb") as fh:
        line = fh.readline()
    return json.loads(line.decode("utf-8"))


def looks(path):
    """spec FILM: a generator of (t, slot, x, y, cls) as numpy arrays, and a sixth value in files recorded
    with bonds: the bonds as pairs of places in this record (spec BONDS). A last record that is cut short is left out without an error."""
    with open(path, "rb") as fh:
        tied = bool(json.loads(fh.readline().decode("utf-8")).get("bonds"))
        while True:
            raw = fh.read(8)
            if len(raw) < 8:
                return
            t, size = struct.unpack("<II", raw)
            blob = fh.read(size)
            if len(blob) < size:
                return   # spec FILM: cut short, left out
            data = zlib.decompress(blob)
            if tied:   # spec BONDS: a sixth value, the bonds as pairs of places in this record
                n = struct.unpack("<I", data[:4])[0]
                bonds = (np.frombuffer(data, dtype="<u4", offset=4 + 9 * n).reshape(-1, 2).astype(np.int64),)
                data = data[4:4 + 9 * n]
            else:
                n = len(data) // 9
                bonds = ()
            slot = np.frombuffer(data, dtype=np.uint32, count=n, offset=0)
            x = np.frombuffer(data, dtype=np.uint16, count=n, offset=4 * n)
            y = np.frombuffer(data, dtype=np.uint16, count=n, offset=6 * n)
            cls = np.frombuffer(data, dtype=np.uint8, count=n, offset=8 * n)
            yield (int(t), slot, x, y, cls) + bonds


def picture(t, slot, x, y, cls, hd, px=30, bonds=()):
    """spec FILM: one picture of one record, size*px wide and size*px+40 high; the window starts
    at row 40, u goes right, v goes down."""
    size = int(hd["size"])
    w = size * px
    h = w + 40
    img = Image.new("RGB", (w, h), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    g = hd.get("ground")
    g = None if g is None else np.asarray(g, dtype=np.int64)
    land = hd.get("land") if g is not None else None
    if g is not None and land is None:
        g = (g == 1).astype(np.int64)   # the plain look knows lowland and land only
    edge = EDGE if land is None else tuple(int(0.75 * c) for c in land["colors"][1])
    for u in range(size):
        for v in range(size):
            c = LOW if (g is not None and g[u, v] == 1) else LAND
            if land is not None:
                c = tuple(int(k) for k in land["colors"][int(g[u, v])])
            x0 = u * px   # u goes right, v goes down, as for the creatures
            y0 = 40 + v * px
            draw.rectangle((x0, y0, x0 + px - 1, y0 + px - 1), fill=c)
    if g is not None:
        for u in range(size):
            for v in range(size):
                a = int(g[u, v])
                if v + 1 < size and int(g[u, v + 1]) != a:
                    y1 = 40 + (v + 1) * px - 1
                    draw.line((u * px, y1, (u + 1) * px - 1, y1), fill=edge)
                if u + 1 < size and int(g[u + 1, v]) != a:
                    x1 = (u + 1) * px - 1
                    draw.line((x1, 40 + v * px, x1, 40 + (v + 1) * px - 1), fill=edge)
    x = np.asarray(x, dtype=np.int64).ravel()
    y = np.asarray(y, dtype=np.int64).ravel()
    cls = np.asarray(cls, dtype=np.int64).ravel()
    slot = np.asarray(slot, dtype=np.int64).ravel()
    colors = hd["colors"]
    for i, j in np.asarray(bonds, dtype=np.int64).reshape(-1, 2).tolist():   # spec BONDS: a light line, under the creatures
        draw.line([(int(x[k] * px // STEP8), 40 + int(y[k] * px // STEP8)) for k in (i, j)], fill=(255, 255, 255), width=2)
    for i in np.argsort(slot, kind="stable"):   # spec FILM: drawn in slot order
        cx = int(x[i] * px // STEP8)
        cy = 40 + int(y[i] * px // STEP8)
        col = tuple(int(v) for v in colors[int(cls[i])])
        draw.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=col, outline=None if land is None else (20, 20, 20))
    font = ImageFont.load_default(size=16)
    dayv = (int(t) - int(hd["t0"])) / float(int(hd["day"]))
    draw.text((4, 4), "day %.3f  step %d" % (dayv, int(t)), font=font, fill=BANNER)
    xx = 4
    for name, col in zip(hd["names"], colors):
        draw.rectangle((xx, 22, xx + 11, 33), fill=tuple(int(v) for v in col))
        draw.text((xx + 16, 22), name, font=font, fill=BANNER)
        xx += 16 + int(draw.textlength(name, font=font)) + 10
    return img


def movie(path, out, fps=24, px=30):
    """spec FILM: one frame per record, sent one by one; never keep all pictures in memory."""
    import imageio_ffmpeg
    hd = head(path)
    size = int(hd["size"])
    gen = imageio_ffmpeg.write_frames(out, (size * px, size * px + 40), fps=fps,
                                      codec="libx264", macro_block_size=2)
    gen.send(None)
    n = 0
    try:
        for t, slot, x, y, cls, *bonds in looks(path):
            gen.send(np.asarray(picture(t, slot, x, y, cls, hd, px=px, bonds=bonds[0] if bonds else ())))
            n += 1
    finally:
        gen.close()
    return n


_OK = [True]


def _check(name, ok):
    """spec FILM: one line per check."""
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        _OK[0] = False


def selftest():
    """spec FILM: checks a..f; prints CLOSEUP SELFTEST OK only if all passed."""
    import kin_tmp
    kin_tmp.use()
    import tempfile

    N = 32
    SIZE = 24
    NS = 6000
    C = 5
    rows = max(gc.ROW_ALIVE, gc.ROW_FACE, gc.ROW_PU, gc.ROW_PV) + 1
    rng = np.random.default_rng(1)
    P = np.zeros((rows, NS), dtype=np.uint32)
    P[gc.ROW_ALIVE] = (rng.random(NS) < (5000.0 / NS)).astype(np.uint32)
    cls0 = rng.integers(0, C, NS).astype(np.int64)
    P[gc.ROW_FACE] = rng.integers(0, FACE_N, NS).astype(np.uint32)
    P[gc.ROW_PU] = rng.integers(0, N * Q, NS).astype(np.uint32)
    P[gc.ROW_PV] = rng.integers(0, N * Q, NS).astype(np.uint32)
    blocks = rng.integers(0, 2, FACE_N * (N // 8) * (N // 8)).astype(np.uint8)
    ground = np.repeat(np.repeat(blocks.reshape(FACE_N, N // 8, N // 8), 8, axis=1),
                       8, axis=2).reshape(-1)
    # 12 steps in which the creatures move a little
    states = [P.copy()]
    cur = P.copy()
    for _ in range(11):
        m = cur[gc.ROW_ALIVE] == 1
        du = rng.integers(-3 * Q, 3 * Q + 1, NS).astype(np.int64)
        dv = rng.integers(-3 * Q, 3 * Q + 1, NS).astype(np.int64)
        u = np.clip(cur[gc.ROW_PU].astype(np.int64) + du, 0, N * Q - 1)
        v = np.clip(cur[gc.ROW_PV].astype(np.int64) + dv, 0, N * Q - 1)
        cur[gc.ROW_PU] = np.where(m, u, cur[gc.ROW_PU]).astype(np.uint32)
        cur[gc.ROW_PV] = np.where(m, v, cur[gc.ROW_PV]).astype(np.uint32)
        states.append(cur.copy())

    # a. pick equals a plain slow search, with an 8 x 8 block ground map and with ground None
    def slow(P, N, ground, size):
        us = P[gc.ROW_PU].astype(np.int64) >> 16
        vs = P[gc.ROW_PV].astype(np.int64) >> 16
        fs = P[gc.ROW_FACE].astype(np.int64)
        al = P[gc.ROW_ALIVE] == 1
        gg = None if ground is None else ground.reshape(FACE_N, N, N)
        best = (0, 0, 0)
        bestn = -1
        for face in range(FACE_N):
            for bu in range(0, N - size + 1, 4):
                for bv in range(0, N - size + 1, 4):
                    if gg is not None:
                        sh = float(np.count_nonzero(
                            gg[face, bu:bu + size, bv:bv + size] == 1)) / float(size * size)
                        if not (0.4 <= sh <= 0.6):
                            continue
                    m = al & (fs == face) & (us >= bu) & (us < bu + size) \
                        & (vs >= bv) & (vs < bv + size)
                    n = int(np.count_nonzero(m))
                    if n > bestn:
                        bestn = n
                        best = (face, bu, bv)
        return best

    ok = True
    for gr in (ground, None):
        ok = ok and pick(P, N, gr, SIZE) == slow(P, N, gr, SIZE)
    _check("a. pick matches the slow search", ok)

    w = pick(P, N, ground, SIZE)
    face_, u0, v0 = w
    names = ["c%d" % i for i in range(C)]
    colors = [[200, 60, 60], [60, 160, 220], [80, 200, 120], [230, 200, 80], [180, 100, 220]]
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, "close.bin")
    rec = CloseRecorder(path, N, w, names, colors, 1000, 500, ground=ground, size=SIZE)
    for i, st in enumerate(states):
        rec.add(1000 + 500 * i, st, cls0)
    rec.close()

    # b. looks gives back exactly slot, x, y, cls of the creatures in the window
    def expect(st):
        us = st[gc.ROW_PU].astype(np.int64)
        vs = st[gc.ROW_PV].astype(np.int64)
        fs = st[gc.ROW_FACE].astype(np.int64)
        idx = np.flatnonzero((st[gc.ROW_ALIVE] == 1) & (fs == face_)
                             & (us >> 16 >= u0) & (us >> 16 < u0 + SIZE)
                             & (vs >> 16 >= v0) & (vs >> 16 < v0 + SIZE))
        return (idx.astype(np.uint32),
                ((us - u0 * Q) >> 8)[idx].astype(np.uint16),
                ((vs - v0 * Q) >> 8)[idx].astype(np.uint16),
                cls0[idx].astype(np.uint8))

    ok = True
    it = looks(path)
    for i, st in enumerate(states):
        e = expect(st)
        got = next(it)
        ok = ok and int(got[0]) == 1000 + 500 * i
        ok = ok and all(np.array_equal(np.asarray(got[k + 1]), np.asarray(e[k]))
                        for k in range(4))
    _check("b. looks matches the window", ok)

    # c. a creature exactly on u0 is inside, one exactly on u0 + SIZE is outside; same for v
    pe = np.zeros((rows, 3), dtype=np.uint32)
    pe[gc.ROW_ALIVE] = np.array([1, 1, 1], dtype=np.uint32)
    pe[gc.ROW_FACE] = np.array([face_, face_, face_], dtype=np.uint32)
    pe[gc.ROW_PU] = np.array([u0 * Q, (u0 + SIZE) * Q, u0 * Q + 20], dtype=np.uint32)
    pe[gc.ROW_PV] = np.array([v0 * Q + 20, v0 * Q + 20, (v0 + SIZE) * Q + 20],
                             dtype=np.uint32)
    p2 = os.path.join(tmp, "edge.bin")
    r2 = CloseRecorder(p2, N, w, names, colors, 0, 1, ground=None, size=SIZE)
    r2.add(7, pe, np.array([3, 3, 3], dtype=np.int64))
    r2.close()
    got = next(looks(p2))
    ok = (int(got[0]) == 7 and got[1].tolist() == [0] and got[2].tolist() == [0]
          and got[3].tolist() == [0] and got[4].tolist() == [3])
    _check("c. edges: inside at u0/v0, outside at u0+SIZE/v0+SIZE", ok)

    # d. cutting the last 5 bytes off a copy leaves 11 records, no error
    bad = os.path.join(tmp, "cut.bin")
    shutil.copyfile(path, bad)
    with open(bad, "rb+") as fh:
        fh.seek(0, 2)
        fh.truncate(fh.tell() - 5)
    ok = sum(1 for _ in looks(bad)) == 11
    _check("d. cut record left out", ok)

    # e. a bad cls inside the window raises ValueError and writes nothing; outside does not
    st = states[0]
    us = st[gc.ROW_PU].astype(np.int64) >> 16
    vs = st[gc.ROW_PV].astype(np.int64) >> 16
    fs = st[gc.ROW_FACE].astype(np.int64)
    al = st[gc.ROW_ALIVE] == 1
    inw = al & (fs == face_) & (us >= u0) & (us < u0 + SIZE) & (vs >= v0) & (vs < v0 + SIZE)
    p3 = os.path.join(tmp, "cls.bin")
    r3 = CloseRecorder(p3, N, w, names, colors, 0, 1, ground=None, size=SIZE)
    r3.add(1, st, cls0)
    cb = cls0.copy()
    cb[int(np.flatnonzero(inw)[0])] = 99
    try:
        r3.add(2, st, cb)
        raised = False
    except ValueError:
        raised = True
    ok = raised and sum(1 for _ in looks(p3)) == 1
    cb = cls0.copy()
    cb[int(np.flatnonzero(al & ~inw)[0])] = 99
    try:
        r3.add(3, st, cb)
        ok = ok and sum(1 for _ in looks(p3)) == 2
    except ValueError:
        ok = False
    r3.close()
    _check("e. bad cls inside raises, outside does not", ok)

    # f. movie has 12 frames of 720 x 760; the middle creature's centre pixel has its colour
    import imageio_ffmpeg
    out = os.path.join(tmp, "close.mp4")
    n = movie(path, out, fps=24)
    frames = 0
    shape_ok = False
    for item in imageio_ffmpeg.read_frames(out):
        if isinstance(item, dict):
            meta = item
            continue
        frames += 1
        if len(item) == 720 * 760 * 3:
            shape_ok = True
    size_ok = shape_ok and meta.get("size") in ((720, 760), (760, 720))
    hd = head(path)
    img = picture(1000, np.array([7]), np.array([12 * 256]), np.array([12 * 256]),
                  np.array([2]), hd)
    ok = (n == 12 and frames == 12 and size_ok
          and img.size == (720, 760) and img.getpixel((360, 400)) == tuple(colors[2]))
    _check("f. movie frames and picture centre", ok)

    if _OK[0]:
        print("CLOSEUP SELFTEST OK")
    return 0


def main(argv):
    if len(argv) == 2 and argv[1] == "--selftest":
        return selftest()
    if len(argv) == 3 and argv[1] == "make":
        out = os.path.splitext(argv[2])[0] + ".mp4"
        n = movie(argv[2], out)
        print("%d frames -> %s" % (n, out))
        return 0
    print("usage: python -B closeup.py make FILE.bin | python -B closeup.py --selftest")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
