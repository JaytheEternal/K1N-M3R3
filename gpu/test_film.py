import kin_tmp
kin_tmp.use()
import tempfile
import os
import sys
import json
import struct
import zlib
import csv
import math
import numpy as np
from PIL import Image
import film
import snap_globe
FAILURES = []
def check(label, ok, detail=''):
    if ok:
        print('PASS: ' + label)
    else:
        FAILURES.append(label)
        msg = 'FAIL: ' + label
        if detail:
            msg += ' - ' + str(detail)[:50]
        print(msg)
    return ok
def parse_bin(path):
    with open(path, 'rb') as f:
        first = f.readline()
        header = json.loads(first.decode('utf-8'))
        total = 6 * int(header['N']) * int(header['N'])
        classes = len(header['names'])
        records = []
        while True:
            raw = f.read(8)
            if len(raw) == 0:
                break
            if len(raw) < 8:
                break
            t, size = struct.unpack('<II', raw)
            data = f.read(size)
            if len(data) < size:
                break
            arr = np.frombuffer(zlib.decompress(data), dtype=np.uint8)
            arr = arr.reshape((classes, total)).copy()
            records.append((t, arr))
    return header, records
def expected_counts(sq, cls, classes, total):
    counts = np.zeros((classes, total), dtype=np.int64)
    for s, c in zip(sq, cls):
        counts[int(c), int(s)] += 1
    return np.minimum(counts, 255).astype(np.uint8)
def try_candidate(func, squares, n):
    points = [(0.0, 0.0), (1.0, 0.5), (-2.0, -0.7)]
    for lon, lat in points:
        d = (math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))
        try:
            value = func(n, lon, lat, d)
        except Exception:
            return None
        if not isinstance(value, (int, np.integer)):
            return None
        if isinstance(value, bool):
            return None
        if not (0 <= int(value) < squares):
            return None
    return func
def make_dir_func(squares, n):
    candidates = []
    candidates.append(lambda N, lon, lat, d: snap_globe.dir_to_square(N, d))
    candidates.append(lambda N, lon, lat, d: snap_globe.dir_to_square(N, np.array(d, dtype=np.float64)))
    candidates.append(lambda N, lon, lat, d: snap_globe.dir_to_square(N, d[0], d[1], d[2]))
    candidates.append(lambda N, lon, lat, d: snap_globe.dir_to_square(d, N))
    candidates.append(lambda N, lon, lat, d: snap_globe.dir_to_square(N, lon, lat))
    candidates.append(lambda N, lon, lat, d: snap_globe.dir_to_square(lon, lat, N))
    for func in candidates:
        found = try_candidate(func, squares, n)
        if found is not None:
            return found
    raise RuntimeError('dir_to_square not found')
def odd_row(t, alive, g0, g1, g2, g3, gen):
    return dict(t=str(t), n_alive=str(alive), n_g0=str(g0), n_g1=str(g1), n_g2=str(g2), n_g3=str(g3), n_gen=str(gen))
def test_recorder():
    n = 4
    total = 6 * n * n
    names = ['alpha', 'beta', 'gamma']
    colors = [[200, 40, 30], [20, 180, 60], [30, 60, 200]]
    inputs = []
    rng = np.random.default_rng(12345)
    for idx in range(3):
        sq = rng.integers(0, total, size=37).astype(np.int64)
        cls = rng.integers(0, 3, size=37).astype(np.int64)
        inputs.append((idx, sq, cls))
    inputs.append((3, np.empty((0,), dtype=np.int64), np.empty((0,), dtype=np.int64)))
    inputs.append((4, np.full(256, 7, dtype=np.int64), np.full(256, 1, dtype=np.int64)))
    inputs.append((5, np.full(255, 8, dtype=np.int64), np.full(255, 2, dtype=np.int64)))
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'rand-film.bin')
        rec = film.Recorder(path, n, names, colors, 24, 0)
        for t, sq, cls in inputs:
            rec.add(t, sq, cls)
        try:
            rec.close()
            rec.close()
            check('recorder close twice', True)
        except Exception as exc:
            check('recorder close twice', False, repr(exc))
        header, records = parse_bin(path)
        ok = header.get('kind') == 'kinmere-film'
        ok = ok and header.get('v') == 1 and header.get('N') == n
        ok = ok and header.get('day') == 24 and header.get('t0') == 0
        ok = ok and header.get('names') == names and header.get('colors') == colors
        ok = ok and header.get('ground') is None
        check('own parse of header', ok, str(header)[:50])
        check('own parse record count and t', len(records) == len(inputs) and all(records[i][0] == inputs[i][0] for i in range(len(inputs))))
        ok = True
        for i in range(len(inputs)):
            exp = expected_counts(inputs[i][1], inputs[i][2], 3, total)
            if records[i][1].dtype != np.uint8 or records[i][1].shape != (3, total):
                ok = False
            if not np.array_equal(records[i][1], exp):
                ok = False
        check('own parse counts per class and square', ok)
        check('own parse empty look is all zero', len(records) > 3 and int(np.sum(records[3][1])) == 0)
        check('own parse 256 clipped to 255', len(records) > 4 and int(records[4][1][1, 7]) == 255)
        check('own parse 255 stored as 255', len(records) > 5 and int(records[5][1][2, 8]) == 255)
        got = list(film.looks(path))
        ok = len(got) == len(records)
        ok = ok and all(got[i][0] == records[i][0] for i in range(len(records)))
        ok = ok and all(np.array_equal(got[i][1], records[i][1]) for i in range(len(records)))
        ok = ok and all(got[i][1].dtype == np.uint8 and got[i][1].shape == (3, total) for i in range(len(records)))
        check('looks matches own parse', ok)
        hd = film.head(path)
        check('head of plain film', hd.get('N') == n and hd.get('ground') is None and hd.get('names') == names)
        ground = np.array([1 if (i % 3 == 0) else 0 for i in range(total)], dtype=np.uint8)
        path2 = os.path.join(tmp, 'ground-film.bin')
        rec2 = film.Recorder(path2, n, names, colors, 24, 0, ground=ground)
        rec2.add(0, np.array([0], dtype=np.int64), np.array([0], dtype=np.int64))
        rec2.close()
        hd2 = film.head(path2)
        ok = hd2.get('ground') is not None and np.array_equal(np.asarray(hd2['ground']), ground)
        check('head returns ground array', ok)
def test_pixels():
    n = 16
    width = 64
    total = 6 * n * n
    got = film.pixels(n, width)
    check('pixels shape and dtype', got.shape == (width // 2, width) and got.dtype == np.int64)
    func = make_dir_func(total, n)
    expected = np.zeros((width // 2, width), dtype=np.int64)
    for y in range(width // 2):
        for x in range(width):
            lon = -math.pi + (x + 0.5) * 2.0 * math.pi / width
            lat = math.pi / 2.0 - (y + 0.5) * math.pi / (width / 2.0)
            d = (math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))
            expected[y, x] = int(func(n, lon, lat, d))
    check('pixels all values in range', bool(np.all(expected >= 0) and np.all(expected < total)))
    check('pixels matches dir_to_square loop', np.array_equal(got, expected))
def find_first(pix, target):
    for y in range(pix.shape[0]):
        for x in range(pix.shape[1]):
            if int(pix[y, x]) == target:
                return (y, x)
    return None
def test_picture():
    n = 4
    total = 6 * n * n
    names = ['alpha', 'beta', 'gamma']
    colors = [[200, 40, 30], [20, 180, 60], [30, 60, 200]]
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'pic-film.bin')
        rec = film.Recorder(path, n, names, colors, 24, 0)
        rec.add(0, np.empty((0,), dtype=np.int64), np.empty((0,), dtype=np.int64))
        rec.close()
        hd = film.head(path)
        width = 256
        pix = film.pixels(n, width)
        pos_a = find_first(pix, 5)
        pos_b = find_first(pix, 6)
        pos_c = find_first(pix, 7)
        check('picture target squares are mapped', pos_a is not None and pos_b is not None and pos_c is not None)
        counts = np.zeros((3, total), dtype=np.int64)
        counts[1, 5] = 4
        counts[0, 6] = 8
        counts[1, 6] = 8
        img = film.picture(0, counts, hd, W=width)
        check('picture size and mode', img.size == (width, width // 2 + 40) and img.mode == 'RGB')
        if pos_a is not None:
            got_a = img.getpixel((pos_a[1], 40 + pos_a[0]))
            exp_a = tuple(round(colors[1][k] * 0.625) for k in range(3))
            ok = all(abs(int(got_a[k]) - int(exp_a[k])) <= 1 for k in range(3))
            check('picture class1 only with 4', ok, str(got_a) + ' want ' + str(exp_a))
        if pos_b is not None:
            got_b = img.getpixel((pos_b[1], 40 + pos_b[0]))
            exp_b = tuple(round((colors[0][k] + colors[1][k]) / 2.0) for k in range(3))
            ok = all(abs(int(got_b[k]) - int(exp_b[k])) <= 1 for k in range(3))
            check('picture two classes 8 each mean', ok, str(got_b) + ' want ' + str(exp_b))
        if pos_c is not None:
            got_c = img.getpixel((pos_c[1], 40 + pos_c[0]))
            check('picture empty land colour', got_c == (24, 24, 30), str(got_c))
def test_odd():
    rows = []
    for t in range(25):
        rows.append(odd_row(t, 1000, 100 if t < 24 else 200, 0, 0, 0, 0))
    res = film.odd(rows, 0, 24)
    want = dict(day=1.0, t=24, group='g0', up=True, before=100, after=200, alive=1000)
    check('odd doubling over 24 rows is hit', len(res) == 1 and res[0] == want, str(res)[:60])
    rows = []
    for t in range(25):
        rows.append(odd_row(t, 1000, 100 if t < 24 else 190, 0, 0, 0, 0))
    check('odd growth by 1.9 is not hit', film.odd(rows, 0, 24) == [])
    rows = []
    for t in range(25):
        rows.append(odd_row(t, 1000, 5 if t < 24 else 10, 0, 0, 0, 0))
    check('odd group below 2 percent never hit', film.odd(rows, 0, 24) == [])
    rows = []
    for t in range(25):
        rows.append(odd_row(t, 1000, 300 if t < 24 else 100, 0, 0, 0, 0))
    res = film.odd(rows, 0, 24)
    want = dict(day=1.0, t=24, group='g0', up=False, before=300, after=100, alive=1000)
    check('odd fall 300 to 100 up False', len(res) == 1 and res[0] == want, str(res)[:60])
    rows = []
    for t in range(73):
        if t < 24:
            g0 = 100
        elif t < 48:
            g0 = 200
        elif t < 72:
            g0 = 400
        else:
            g0 = 800
        rows.append(odd_row(t, 1000, g0, 0, 0, 0, 0))
    res = film.odd(rows, 0, 24)
    want = dict(day=1.0, t=24, group='g0', up=True, before=100, after=200, alive=1000)
    check('odd 3 day growth gives one entry', len(res) == 1 and res[0] == want, str(res)[:60])
    rows = []
    for t in range(25):
        rows.append(odd_row(t, 1000 if t < 24 else 1150, 0, 0, 0, 0, 0))
    res = film.odd(rows, 0, 24)
    want = dict(day=1.0, t=24, group='alive', up=True, before=1000, after=1150, alive=1150)
    check('odd alive growth by 1.15 is hit', len(res) == 1 and res[0] == want, str(res)[:60])
    rows = []
    for t in range(25):
        rows.append(odd_row(t, 1000 if t < 24 else 1140, 0, 0, 0, 0, 0))
    check('odd alive growth by 1.14 is not hit', film.odd(rows, 0, 24) == [])
    rows = []
    for t in range(25):
        rows.append(odd_row(t, 0, 0, 0, 0, 0, 0))
    try:
        res = film.odd(rows, 0, 24)
        check('odd all zero no entry no error', res == [])
    except Exception as exc:
        check('odd all zero no entry no error', False, repr(exc))
def test_make_csv():
    names = ['alpha', 'beta']
    colors = [[255, 0, 0], [0, 255, 0]]
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'test-film.bin')
        rec = film.Recorder(path, 4, names, colors, 24, 0)
        rec.add(0, np.array([0, 1, 2], dtype=np.int64), np.array([0, 1, 0], dtype=np.int64))
        rec.add(24, np.array([3, 4], dtype=np.int64), np.array([1, 0], dtype=np.int64))
        rec.close()
        csv_path = os.path.join(tmp, 'test.csv')
        fields = ['t', 'n_alive', 'n_g0', 'n_g1', 'n_g2', 'n_g3', 'n_gen']
        with open(csv_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for t in range(25):
                writer.writerow(odd_row(t, 1000, 100 if t < 24 else 200, 0, 0, 0, 0))
        with open(csv_path, newline='') as f:
            rows_read = list(csv.DictReader(f))
        expected = film.odd(rows_read, 0, 24)
        check('make csv odd setup has one entry', len(expected) == 1, str(expected)[:60])
        result = film.make(tmp, 'test')
        check('make returns odd count', isinstance(result, dict) and result.get('odd') == len(expected), str(result)[:60])
        with open(os.path.join(tmp, 'test-odd.json'), encoding='utf-8') as f:
            loaded = json.load(f)
        check('make odd json matches film.odd', loaded == expected, str(loaded)[:60])
        files = []
        for fn in os.listdir(tmp):
            if fn.startswith('test-odd-') and fn.endswith('.png'):
                files.append(fn)
        ok = len(files) == len(expected)
        for fn in files:
            if not os.path.isfile(os.path.join(tmp, fn)):
                ok = False
            if os.path.getsize(os.path.join(tmp, fn)) <= 0:
                ok = False
        check('make one picture per odd entry', ok, str(sorted(files)))
        ok = True
        for fn in files:
            try:
                im = Image.open(os.path.join(tmp, fn))
                im.load()
            except Exception:
                ok = False
        check('make odd pictures open', ok)
def test_make_broken():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'broken-film.bin')
        rec = film.Recorder(path, 4, ['alpha'], [[255, 0, 0]], 24, 0)
        rec.close()
        try:
            result = film.make(tmp, 'broken')
            check('make broken film does not raise', isinstance(result, dict) and 'errors' in result and 'frames' in result, str(result)[:60])
        except Exception as exc:
            check('make broken film does not raise', False, repr(exc))
def test_inputs_unchanged():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, 'keep-film.bin')
        rec = film.Recorder(path, 4, ['alpha', 'beta'], [[255, 0, 0], [0, 255, 0]], 24, 0)
        sq = np.array([0, 1, 2, 2, 3], dtype=np.int64)
        cls = np.array([0, 1, 1, 1, 0], dtype=np.int64)
        sq0 = sq.copy()
        cls0 = cls.copy()
        rec.add(0, sq, cls)
        check('add leaves first inputs unchanged', np.array_equal(sq, sq0) and np.array_equal(cls, cls0))
        sq2 = np.array([5, 5], dtype=np.int64)
        cls2 = np.array([1, 1], dtype=np.int64)
        sq20 = sq2.copy()
        cls20 = cls2.copy()
        rec.add(1, sq2, cls2)
        check('add leaves second inputs unchanged', np.array_equal(sq2, sq20) and np.array_equal(cls2, cls20))
        rec.close()
        check('add inputs still unchanged after close', np.array_equal(sq, sq0) and np.array_equal(cls, cls0))
def main():
    sections = [test_recorder, test_pixels, test_picture, test_odd, test_make_csv, test_make_broken, test_inputs_unchanged]
    for fn in sections:
        try:
            fn()
        except Exception as exc:
            check(fn.__name__ + ' raised', False, repr(exc))
    if FAILURES:
        sys.exit(1)
    print('FILM TEST OK')
if __name__ == '__main__':
    main()
