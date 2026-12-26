import kin_tmp
kin_tmp.use()
import tempfile
import json
import zlib
import struct
import csv
import numpy as np
from PIL import Image
import closeup
import globe_cpu as gc

NAMES = ['Alpha', 'Beta']
COLORS = [[255, 0, 0], [0, 255, 0]]
FAILS = []


def report(ok, name, detail):
    if ok:
        print('PASS ' + name)
    else:
        print('FAIL ' + name + ' ' + detail)
        FAILS.append(name)


def run_one(name, func, base):
    try:
        func(base)
    except Exception as exc:
        print('FAIL ' + name + ' ' + repr(exc))
        FAILS.append(name)
    else:
        print('PASS ' + name)


def sq_num(face, u, v, N):
    return (face * N + u) * N + v


def make_P(specs):
    rows = max(gc.ROW_ALIVE, gc.ROW_FACE, gc.ROW_PU, gc.ROW_PV) + 1
    P = np.zeros((rows, len(specs)), dtype=np.uint32)
    for j, spec in enumerate(specs):
        P[gc.ROW_ALIVE, j] = spec[0]
        P[gc.ROW_FACE, j] = spec[1]
        P[gc.ROW_PU, j] = spec[2]
        P[gc.ROW_PV, j] = spec[3]
    return P


def window_share(ground, face, u0, v0, size, N):
    total = 0
    for du in range(size):
        for dv in range(size):
            total = total + int(ground[sq_num(face, u0 + du, v0 + dv, N)])
    return total / float(size * size)


def test_pick_lowland(base):
    N = 32
    size = 24
    ground = np.zeros((6 * N * N,), dtype=np.uint8)
    for u in range(24):
        for v in range(24):
            if u < 12:
                ground[sq_num(1, u, v, N)] = 1
    specs = []
    for k in range(20):
        specs.append((1, 0, 2 * 65536, 2 * 65536))
    for k in range(2):
        specs.append((1, 1, 2 * 65536, 2 * 65536))
    P = make_P(specs)
    assert window_share(ground, 0, 0, 0, size, N) == 0.0
    face, u0, v0 = closeup.pick(P, N, ground, size=size)
    share = window_share(ground, face, u0, v0, size, N)
    assert 0.4 <= share <= 0.6, 'share was ' + repr(share)
    assert (face, u0, v0) != (0, 0, 0), 'picked fullest no-lowland window'


def test_xy_slot_order(base):
    N = 32
    window = (1, 8, 4)
    path = base + '/xy.bin'
    specs = [
        (0, 1, 8 * 65536, 4 * 65536),
        (1, 1, 0, 0),
        (1, 1, (8 + 3) * 65536 + 32768, 4 * 65536),
        (1, 0, (8 + 3) * 65536 + 32768, 4 * 65536),
        (1, 1, 8 * 65536, (4 + 1) * 65536),
    ]
    P = make_P(specs)
    cls = np.array([0, 1, 1, 0, 1], dtype=np.int64)
    rec = closeup.CloseRecorder(path, N, window, NAMES, COLORS, 0, 24, size=24)
    rec.add(10, P, cls)
    rec.close()
    rec.close()
    recs = list(closeup.looks(path))
    assert len(recs) == 1, 'record count ' + repr(len(recs))
    t, slot, x, y, c = recs[0]
    assert t == 10, 't ' + repr(t)
    assert slot.tolist() == [2, 4], 'slots ' + repr(slot.tolist())
    assert x.tolist() == [896, 0], 'x ' + repr(x.tolist())
    assert y.tolist() == [0, 256], 'y ' + repr(y.tolist())
    assert c.tolist() == [1, 1], 'cls ' + repr(c.tolist())


def test_no_mutation(base):
    N = 32
    window = (0, 0, 0)
    path = base + '/mut.bin'
    specs = [
        (1, 0, 1 * 65536, 1 * 65536),
        (1, 0, 2 * 65536, 2 * 65536),
        (0, 0, 3 * 65536, 3 * 65536),
    ]
    P = make_P(specs)
    cls = np.array([0, 1, 0], dtype=np.int64)
    P_before = P.copy()
    cls_before = cls.copy()
    rec = closeup.CloseRecorder(path, N, window, NAMES, COLORS, 0, 24, size=24)
    rec.add(5, P, cls)
    rec.close()
    assert np.array_equal(P, P_before), 'P changed by add'
    assert np.array_equal(cls, cls_before), 'cls changed by add'
    assert P.dtype == P_before.dtype, 'P dtype changed'
    assert cls.dtype == cls_before.dtype, 'cls dtype changed'


def test_manual_parse(base):
    N = 32
    window = (0, 0, 0)
    path = base + '/parse.bin'
    specs1 = [
        (1, 0, 1 * 65536, 2 * 65536),
        (1, 0, 3 * 65536, 1 * 65536),
        (1, 0, 31 * 65536, 1 * 65536),
    ]
    specs2 = [
        (1, 0, 4 * 65536, 5 * 65536),
        (0, 0, 6 * 65536, 6 * 65536),
    ]
    P1 = make_P(specs1)
    cls1 = np.array([0, 1, 1], dtype=np.int64)
    P2 = make_P(specs2)
    cls2 = np.array([1, 0], dtype=np.int64)
    rec = closeup.CloseRecorder(path, N, window, NAMES, COLORS, 7, 24, size=24)
    rec.add(100, P1, cls1)
    rec.add(101, P2, cls2)
    rec.close()
    with open(path, 'rb') as fh:
        data = fh.read()
    nl = data.find(bytes([10]))
    assert nl > 0, 'no header newline'
    header = json.loads(data[:nl].decode('utf-8'))
    offset = nl + 1
    manual = []
    while offset < len(data):
        assert offset + 8 <= len(data), 'short record header'
        t_val, nbytes = struct.unpack_from('<II', data, offset)
        offset = offset + 8
        assert offset + nbytes <= len(data), 'short record payload'
        payload = data[offset:offset + nbytes]
        offset = offset + nbytes
        raw = zlib.decompress(payload)
        assert len(raw) % 9 == 0, 'bad decompressed length ' + repr(len(raw))
        n = len(raw) // 9
        slot = np.frombuffer(raw[:4 * n], dtype='<u4')
        x = np.frombuffer(raw[4 * n:6 * n], dtype='<u2')
        y = np.frombuffer(raw[6 * n:8 * n], dtype='<u2')
        c = np.frombuffer(raw[8 * n:9 * n], dtype='u1')
        manual.append((t_val, slot, x, y, c))
    assert len(manual) == 2, 'manual records ' + repr(len(manual))
    assert header['kind'] == 'kinmere-closeup', 'kind ' + repr(header)
    assert header['v'] == 1, 'v ' + repr(header)
    assert header['N'] == N and header['size'] == 24, 'header size ' + repr(header)
    assert header['face'] == 0 and header['u0'] == 0 and header['v0'] == 0
    assert header['t0'] == 7 and header['day'] == 24, 'header time ' + repr(header)
    assert header['names'] == NAMES and header['colors'] == COLORS
    assert header['ground'] is None, 'ground not null ' + repr(header)
    hd = closeup.head(path)
    assert hd == header, 'head differs from manual header'
    recs = list(closeup.looks(path))
    assert len(recs) == len(manual), 'looks count differs'
    for got, want in zip(recs, manual):
        assert got[0] == want[0], 't differs ' + repr(got) + ' ' + repr(want)
        assert np.array_equal(got[1], want[1]), 'slot differs'
        assert np.array_equal(got[2], want[2]), 'x differs'
        assert np.array_equal(got[3], want[3]), 'y differs'
        assert np.array_equal(got[4], want[4]), 'cls differs'


def test_dead_and_other_face(base):
    N = 32
    window = (0, 0, 0)
    path = base + '/filter.bin'
    specs = [
        (0, 0, 1 * 65536, 1 * 65536),
        (1, 1, 1 * 65536, 1 * 65536),
        (1, 0, 1 * 65536, 1 * 65536),
        (1, 2, 2 * 65536, 2 * 65536),
        (0, 1, 3 * 65536, 3 * 65536),
    ]
    P = make_P(specs)
    cls = np.array([0, 1, 1, 0, 1], dtype=np.int64)
    rec = closeup.CloseRecorder(path, N, window, NAMES, COLORS, 0, 24, size=24)
    rec.add(3, P, cls)
    rec.close()
    recs = list(closeup.looks(path))
    assert len(recs) == 1, 'record count ' + repr(len(recs))
    assert recs[0][1].tolist() == [2], 'slots ' + repr(recs[0][1].tolist())
    assert recs[0][2].tolist() == [256], 'x ' + repr(recs[0][2].tolist())
    assert recs[0][3].tolist() == [256], 'y ' + repr(recs[0][3].tolist())


def ground_value(face, u, v):
    if (u * 7 + v * 3 + face * 5) % 3 == 0:
        return 1
    return 0


def test_header_ground(base):
    N = 32
    window = (2, 4, 8)
    size = 24
    ground = np.zeros((6 * N * N,), dtype=np.uint8)
    for face in range(6):
        for u in range(N):
            for v in range(N):
                ground[sq_num(face, u, v, N)] = ground_value(face, u, v)
    path = base + '/ground.bin'
    P = make_P([(1, 2, 5 * 65536, 9 * 65536)])
    cls = np.array([1], dtype=np.int64)
    rec = closeup.CloseRecorder(
        path, N, window, NAMES, COLORS, 0, 24, ground=ground, size=size)
    rec.add(1, P, cls)
    rec.close()
    hd = closeup.head(path)
    assert hd['face'] == 2 and hd['u0'] == 4 and hd['v0'] == 8
    assert hd['size'] == 24 and hd['N'] == N, 'header dims ' + repr(hd)
    got = hd['ground']
    assert isinstance(got, list) and len(got) == size, 'ground rows'
    for i in range(size):
        assert isinstance(got[i], list) and len(got[i]) == size, 'ground cols'
        for j in range(size):
            want = ground_value(2, 4 + i, 8 + j)
            assert got[i][j] == want, 'ground at ' + repr((i, j))
            assert got[i][j] in (0, 1), 'ground value ' + repr(got[i][j])


def test_movie(base):
    N = 32
    window = (0, 0, 0)
    path = base + '/movie.bin'
    out = base + '/movie.mp4'
    P1 = make_P([
        (0, 0, 1 * 65536, 1 * 65536),
        (1, 0, 2 * 65536, 2 * 65536),
    ])
    cls1 = np.array([0, 1], dtype=np.int64)
    P2 = make_P([(0, 0, 1 * 65536, 1 * 65536)])
    cls2 = np.array([0], dtype=np.int64)
    rec = closeup.CloseRecorder(path, N, window, NAMES, COLORS, 0, 24, size=24)
    rec.add(0, P1, cls1)
    rec.add(1, P2, cls2)
    rec.close()
    hd = closeup.head(path)
    recs = list(closeup.looks(path))
    assert len(recs) == 2, 'record count ' + repr(len(recs))
    img = closeup.picture(recs[0][0], recs[0][1], recs[0][2], recs[0][3],
                          recs[0][4], hd, px=30)
    assert img.size == (720, 760), 'picture size ' + repr(img.size)
    assert img.mode == 'RGB', 'picture mode ' + repr(img.mode)
    empty_img = closeup.picture(recs[1][0], recs[1][1], recs[1][2],
                                recs[1][3], recs[1][4], hd, px=30)
    assert empty_img.size == (720, 760), 'empty picture size'
    captured_wh = []
    captured_frames = []
    def fake_write(fpath, wh, **kw):
        captured_wh.append(wh)
        while True:
            sent = yield
            if sent is None:
                continue
            if hasattr(sent, 'shape'):
                captured_frames.append(('array', tuple(sent.shape)))
            elif isinstance(sent, (bytes, bytearray)):
                captured_frames.append(('bytes', len(sent)))
            else:
                captured_frames.append(('other', type(sent).__name__))
    patched_mod = None
    patched_closeup = False
    orig_mod = None
    orig_closeup_fn = None
    try:
        import imageio_ffmpeg
        patched_mod = imageio_ffmpeg
        orig_mod = imageio_ffmpeg.write_frames
        imageio_ffmpeg.write_frames = fake_write
    except Exception:
        patched_mod = None
    if hasattr(closeup, 'write_frames'):
        patched_closeup = True
        orig_closeup_fn = closeup.write_frames
        closeup.write_frames = fake_write
    try:
        nframes = closeup.movie(path, out, fps=24, px=30)
    finally:
        if patched_mod is not None and orig_mod is not None:
            patched_mod.write_frames = orig_mod
        if patched_closeup:
            closeup.write_frames = orig_closeup_fn
    assert nframes == 2, 'frame count ' + repr(nframes)
    if captured_frames:
        assert captured_wh == [(720, 760)], 'movie wh ' + repr(captured_wh)
        assert len(captured_frames) == 2, 'captured frames ' + repr(captured_frames)
        for kind, value in captured_frames:
            if kind == 'array':
                assert value == (760, 720, 3), 'frame shape ' + repr(value)
            elif kind == 'bytes':
                assert value == 720 * 760 * 3, 'frame bytes ' + repr(value)
            else:
                assert False, 'frame kind ' + repr(kind)
    else:
        with open(out, 'rb') as fh:
            assert len(fh.read()) > 0, 'movie file empty'


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as base:
        run_one('pick-lowland', test_pick_lowland, base)
        run_one('xy-slot-order', test_xy_slot_order, base)
        run_one('no-mutation', test_no_mutation, base)
        run_one('manual-parse', test_manual_parse, base)
        run_one('dead-other-face', test_dead_and_other_face, base)
        run_one('header-ground', test_header_ground, base)
        run_one('movie', test_movie, base)
    if not FAILS:
        print('CLOSEUP TEST OK')
    else:
        print('CLOSEUP TEST FAILED ' + repr(FAILS))
