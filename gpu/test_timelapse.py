import os
import shutil
import subprocess
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np
import globe_cpu as gc
import savegame
import snap_globe as sg
import timelapse as tl
from PIL import Image


def ok(n, name):
    print('OK: check%d %s' % (n, name))


def fail(n, reason):
    print('FAIL: check%d %s' % (n, reason))
    sys.exit(1)


def alive_of(w):
    parts = w.get_parts()
    return int((parts[gc.ROW_ALIVE] == 1).sum())


def png_list(d, prefix):
    names = [f for f in os.listdir(d)
             if f.startswith(prefix) and f.endswith('.png')]
    return sorted(names)


def png_size(path):
    with Image.open(path) as im:
        return im.size


def gif_frames(d, name):
    p = os.path.join(d, name)
    if not os.path.exists(p):
        return -1
    with Image.open(p) as im:
        return im.n_frames


def make_world(brains):
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=20000,
                       seed=5, sun_total=6000.0,
                       brains=brains, brain_H=16)
    return savegame.make('gpu', p)


def csv_lines(path):
    with open(path) as fh:
        return [l for l in fh.read().splitlines() if l != '']


def main():
    tmp = tempfile.mkdtemp()
    try:
        dirs = []
        for name in ('c1', 'c4', 'c5', 'c6a', 'c6b', 'c6p', 'c6p2'):
            d = os.path.join(tmp, name)
            os.makedirs(d, exist_ok=True)
            dirs.append(d)
        out1, out2, out3, outA, outB, outP, outP2 = dirs

        # check 1: frames
        w = make_world(1)
        tw = make_world(1)
        res = tl.run_timelapse(w, 40, 10, out1)
        exp_t = [0, 10, 20, 30, 40]
        got_t = [int(r[0]) for r in res]
        if got_t != exp_t:
            fail(1, 'returned t %r != %r' % (got_t, exp_t))
        exp_files = ['frame_%07d.png' % t for t in exp_t]
        got_files = png_list(out1, '')
        if got_files != exp_files:
            fail(1, 'png files %r != %r' % (got_files, exp_files))
        if int(w.t) != 40:
            fail(1, 'w.t %r != 40' % (w.t,))
        twin = [(0, alive_of(tw))]
        for _i in range(40):
            tw.step()
            if int(tw.t) % 10 == 0:
                twin.append((int(tw.t), alive_of(tw)))
        if [t for t, _a in twin] != exp_t:
            fail(1, 'twin t sequence %r' % (twin,))
        got_alive = [int(r[1]) for r in res]
        twin_alive = [a for _t, a in twin]
        if got_alive != twin_alive:
            fail(1, 'alive %r != twin %r' % (got_alive, twin_alive))
        got_csv = csv_lines(os.path.join(out1, 'frames.csv'))
        exp_csv = ['t,alive']
        exp_csv = exp_csv + [str(t) + ',' + str(a)
                             for t, a in zip(got_t, got_alive)]
        if got_csv != exp_csv:
            fail(1, 'frames.csv %r != %r' % (got_csv, exp_csv))
        ok(1, 'frames')

        # check 2: no effect on the sim
        if not np.array_equal(w.get_parts(), tw.get_parts()):
            fail(2, 'parts differ')
        if not np.array_equal(w.get_field(), tw.get_field()):
            fail(2, 'field differs')
        ok(2, 'no sim effect')

        # check 3: sizes
        img = sg.render(tw, 'map', 99.9, 2)
        rw, rh = img.size
        for name in exp_files:
            size = png_size(os.path.join(out1, name))
            if size != (rw, rh + 24):
                fail(3, name + ' %r != %r' % (size, (rw, rh + 24)))
        if gif_frames(out1, 'timelapse.gif') != 5:
            fail(3, 'gif n_frames != 5')
        ok(3, 'sizes')

        # check 4: start not a multiple
        w2 = make_world(1)
        for _i in range(5):
            w2.step()
        res2 = tl.run_timelapse(w2, 20, 10, out2)
        got2 = [int(r[0]) for r in res2]
        if got2 != [10, 20]:
            fail(4, 't %r != [10, 20]' % (got2,))
        if int(w2.t) != 25:
            fail(4, 'w.t %r != 25' % (w2.t,))
        ok(4, 'start not multiple')

        # check 5: no frames
        w3 = make_world(1)
        for _i in range(5):
            w3.step()
        res3 = tl.run_timelapse(w3, 3, 10, out3)
        if len(res3) != 0:
            fail(5, 'expected [] got %r' % (res3,))
        if os.path.exists(os.path.join(out3, 'timelapse.gif')):
            fail(5, 'gif exists with no frames')
        got_csv = csv_lines(os.path.join(out3, 'frames.csv'))
        if got_csv != ['t,alive']:
            fail(5, 'csv %r != header only' % (got_csv,))
        ok(5, 'no frames')

        # check 6: pair
        wa = make_world(0)
        ra = tl.run_timelapse(wa, 20, 10, outA)
        if [int(r[0]) for r in ra] != [0, 10, 20]:
            fail(6, 'A frames %r' % (ra,))
        wb = make_world(1)
        for _i in range(10):
            wb.step()
        rb = tl.run_timelapse(wb, 20, 10, outB)
        if [int(r[0]) for r in rb] != [10, 20, 30]:
            fail(6, 'B frames %r' % (rb,))
        rp = tl.make_pair(outA, outB, outP)
        if [int(x) for x in rp] != [10, 20]:
            fail(6, 'pair t %r != [10, 20]' % (rp,))
        exp_pair_files = ['pair_%07d.png' % t for t in (10, 20)]
        if png_list(outP, 'pair_') != exp_pair_files:
            fail(6, 'pair files %r != %r'
                 % (png_list(outP, 'pair_'), exp_pair_files))
        sA = png_size(os.path.join(outA, 'frame_0000010.png'))
        sB = png_size(os.path.join(outB, 'frame_0000010.png'))
        exp_pair_size = (sA[0] + 8 + sB[0], 24 + max(sA[1], sB[1]))
        for name in exp_pair_files:
            size = png_size(os.path.join(outP, name))
            if size != exp_pair_size:
                fail(6, name + ' %r != %r' % (size, exp_pair_size))
        if gif_frames(outP, 'pair.gif') != 2:
            fail(6, 'pair.gif n_frames != 2')
        try:
            tl.make_pair(outA, out3, outP2)
            fail(6, 'no ValueError for disjoint folders')
        except ValueError:
            pass
        ok(6, 'pair')

        # check 7: CLI
        here = os.path.dirname(os.path.abspath(__file__))
        try:
            r1 = subprocess.run(
                [sys.executable, '-B', 'timelapse.py', '--pair', outA, out3],
                capture_output=True, text=True, cwd=here, timeout=600)
        except BaseException as exc:
            fail(7, 'pair CLI run failed: %r' % (exc,))
        o1 = (r1.stdout or '') + (r1.stderr or '')
        if r1.returncode != 1 or 'TIMELAPSE FAIL' not in o1:
            fail(7, 'pair CLI rc=%r out=%r' % (r1.returncode, o1[:300]))
        try:
            r2 = subprocess.run(
                [sys.executable, '-B', 'timelapse.py'],
                capture_output=True, text=True, cwd=here, timeout=600)
        except BaseException as exc:
            fail(7, 'run CLI run failed: %r' % (exc,))
        o2 = (r2.stdout or '') + (r2.stderr or '')
        if r2.returncode != 1 or 'TIMELAPSE FAIL' not in o2:
            fail(7, 'run CLI rc=%r out=%r' % (r2.returncode, o2[:300]))
        ok(7, 'CLI')

        # check 8: mp4
        try:
            import imageio_ffmpeg
        except BaseException as exc:
            fail(8, 'imageio_ffmpeg import failed: %r' % (exc,))
        pw, ph = png_size(os.path.join(out1, 'frame_0000000.png'))
        exp_mp4_size = (pw + pw % 2, ph + ph % 2)
        mp4 = os.path.join(out1, 'timelapse.mp4')
        if not os.path.exists(mp4):
            fail(8, 'missing timelapse.mp4')
        try:
            it = imageio_ffmpeg.read_frames(mp4)
            meta = next(it)
            n = sum(1 for _ in it)
        except BaseException as exc:
            fail(8, 'read_frames(timelapse) failed: %r' % (exc,))
        if n != 5:
            fail(8, 'timelapse.mp4 n=%r != 5' % (n,))
        if tuple(meta['size']) != exp_mp4_size:
            fail(8, 'timelapse.mp4 size %r != %r'
                 % (meta['size'], exp_mp4_size))
        pmp4 = os.path.join(outP, 'pair.mp4')
        if not os.path.exists(pmp4):
            fail(8, 'missing pair.mp4')
        try:
            it = imageio_ffmpeg.read_frames(pmp4)
            meta = next(it)
            n = sum(1 for _ in it)
        except BaseException as exc:
            fail(8, 'read_frames(pair) failed: %r' % (exc,))
        if n != 2:
            fail(8, 'pair.mp4 n=%r != 2' % (n,))
        mps = [f for f in os.listdir(out3) if f.endswith('.mp4')]
        if mps:
            fail(8, 'unexpected mp4 in no-frame folder %r' % (mps,))
        ok(8, 'mp4')

        # check 9 (added by Claude 12/11 after planted bugs: 3 spec gaps in the proof brief)
        # 9a the picture sits UNDER the 24 px strip, pixel for pixel (sizes alone allowed a strip at the bottom)
        f40 = np.asarray(Image.open(os.path.join(out1, 'frame_0000040.png')).convert('RGB'))
        if not np.array_equal(f40[24:], np.asarray(img.convert('RGB'))):
            fail(9, 'frame t 40 below the strip != the twin render at t 40')
        # 9b pair height uses the TALLER frame (A at px 2 vs C at px 3; equal heights hid a max/min swap)
        outC = os.path.join(tmp, 'c9c')
        outPC = os.path.join(tmp, 'c9p')
        wc = make_world(1)
        tl.run_timelapse(wc, 10, 10, outC, px=3)
        rpc = tl.make_pair(outA, outC, outPC)
        if [int(x) for x in rpc] != [0, 10]:
            fail(9, 'px3 pair t %r != [0, 10]' % (rpc,))
        sA = png_size(os.path.join(outA, 'frame_0000000.png'))
        sC = png_size(os.path.join(outC, 'frame_0000000.png'))
        if sA[1] == sC[1]:
            fail(9, 'test setup: px 2 and px 3 frames have equal heights %r %r' % (sA, sC))
        exp = (sA[0] + 8 + sC[0], 24 + max(sA[1], sC[1]))
        got = png_size(os.path.join(outPC, 'pair_0000000.png'))
        if got != exp:
            fail(9, 'px3 pair size %r != %r' % (got, exp))
        # 9c odd frames are PADDED for the mp4 (N=15 sphere px 1 = 45 x 69), never cropped or resized
        import imageio_ffmpeg
        outO = os.path.join(tmp, 'c9o')
        po = gc.GlobeParams(N=15, F=4, n0=300, capacity=20000, seed=5, sun_total=6000.0, brains=0, brain_H=16)
        wo = savegame.make('gpu', po)
        tl.run_timelapse(wo, 4, 2, outO, view='sphere', px=1)
        so = png_size(os.path.join(outO, 'frame_0000000.png'))
        if so[0] % 2 == 0 and so[1] % 2 == 0:
            fail(9, 'test setup: sphere N=15 frame %r is not odd' % (so,))
        r = imageio_ffmpeg.read_frames(os.path.join(outO, 'timelapse.mp4'))
        meta = next(r)
        n = sum(1 for _ in r)
        exp = (so[0] + so[0] % 2, so[1] + so[1] % 2)
        if tuple(meta['size']) != exp or n != 3:
            fail(9, 'odd mp4 size %r n %d != %r n 3' % (meta['size'], n, exp))
        ok(9, 'strip on top, taller pair height, odd pad')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('TIMELAPSE PROOF OK')


if __name__ == '__main__':
    main()
