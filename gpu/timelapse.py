"""Timelapse tool: PNG frames + GIF from a headless run; pair mode for A/B."""
import os
import sys
import argparse
import numpy as np
from PIL import Image, ImageDraw
import globe_cpu as gc
import savegame
import snap_globe as sg
try:
    import imageio_ffmpeg
except ImportError:
    imageio_ffmpeg = None

STRIP = 24

def _caption(t, alive, p):
    return 't=%d  %s  alive=%d  brains=%d' % (t, gc.sim_clock(t, p), alive, p.brains)

def _frame_image(img, text):
    base = img.convert('RGB')
    w = base.width
    out = Image.new('RGB', (w, STRIP + base.height), 'black')
    d = ImageDraw.Draw(out)
    d.text((4, 4), text, fill='white')
    out.paste(base, (0, STRIP))
    return out

def _save_gif(frames, path, fps):
    frames[0].save(path, save_all=True, append_images=frames[1:],
                   duration=1000 // fps, loop=0)

def _even(img):
    if img.width % 2 == 0 and img.height % 2 == 0:
        return img
    w = img.width + img.width % 2
    h = img.height + img.height % 2
    out = Image.new('RGB', (w, h), 'black')
    out.paste(img, (0, 0))
    return out

def _save_mp4(frames, path, fps):
    if imageio_ffmpeg is None:
        print('no mp4 (imageio-ffmpeg not installed)')
        return False
    padded = [_even(f) for f in frames]
    size = (padded[0].width, padded[0].height)
    g = imageio_ffmpeg.write_frames(path, size, fps=fps, codec='libx264',
                                    macro_block_size=2)
    g.send(None)
    for frame in padded:
        g.send(np.asarray(frame.convert('RGB'), dtype=np.uint8).tobytes())
    g.close()
    return True

def run_timelapse(world, steps, every, out_dir, view='map', px=2, pct=99.9, fps=8):
    os.makedirs(out_dir, exist_ok=True)
    start = world.t
    target = start + steps
    rows = []
    frames = []
    csv_rows = []
    while True:
        if every <= 0:
            do_frame = False
        elif world.t == start:
            do_frame = start % every == 0
        else:
            do_frame = world.t % every == 0
        if do_frame:
            t = world.t
            alive = int((world.get_parts()[gc.ROW_ALIVE] == 1).sum())
            img = sg.render(world, view, pct, px)
            text = _caption(t, alive, world.p)
            fi = _frame_image(img, text)
            fp = os.path.join(out_dir, 'frame_%07d.png' % t)
            fi.save(fp)
            frames.append(fi)
            rows.append((t, alive))
            csv_rows.append('%d,%d' % (t, alive))
            print('t=%d alive=%d' % (t, alive))
        if world.t >= target:
            break
        world.step()
    with open(os.path.join(out_dir, 'frames.csv'), 'w') as f:
        f.write('t,alive\n')
        for r in csv_rows:
            f.write(r + '\n')
    if frames:
        _save_gif(frames, os.path.join(out_dir, 'timelapse.gif'), fps)
        print(os.path.join(out_dir, 'timelapse.gif'))
        _save_mp4(frames, os.path.join(out_dir, 'timelapse.mp4'), fps)
    else:
        print('no gif')
    return rows

def make_pair(dir_a, dir_b, out_dir, label_a='baseline', label_b='brains', fps=8):
    import re
    pat = re.compile(r'^frame_(\d{7})\.png$')
    ta = set()
    tb = set()
    for d, s in ((dir_a, ta), (dir_b, tb)):
        for name in os.listdir(d):
            m = pat.match(name)
            if m:
                s.add(int(m.group(1)))
    common = sorted(ta & tb)
    if not common:
        raise ValueError('no common frames')
    os.makedirs(out_dir, exist_ok=True)
    frames = []
    for t in common:
        ia = Image.open(os.path.join(dir_a, 'frame_%07d.png' % t)).convert('RGB')
        ib = Image.open(os.path.join(dir_b, 'frame_%07d.png' % t)).convert('RGB')
        w = ia.width + 8 + ib.width
        h = STRIP + max(ia.height, ib.height)
        out = Image.new('RGB', (w, h), 'black')
        d = ImageDraw.Draw(out)
        d.text((4, 4), label_a, fill='white')
        d.text((ia.width + 12, 4), label_b, fill='white')
        out.paste(ia, (0, STRIP))
        out.paste(ib, (ia.width + 8, STRIP))
        out.save(os.path.join(out_dir, 'pair_%07d.png' % t))
        frames.append(out)
        print('t=%d' % t)
    _save_gif(frames, os.path.join(out_dir, 'pair.gif'), fps)
    print(os.path.join(out_dir, 'pair.gif'))
    _save_mp4(frames, os.path.join(out_dir, 'pair.mp4'), fps)
    return common

def _run_mode(a):
    if a.resume:
        world, _hist = savegame.load(a.resume, 'gpu')
    else:
        p = gc.GlobeParams(N=a.N, F=4, n0=a.n0, capacity=a.cap, seed=a.seed,
                           sun_total=a.sun, brains=a.brains, brain_H=a.brain_H)
        world = savegame.make('gpu', p)
    rows = run_timelapse(world, a.steps, a.every, a.out, view=a.view,
                         px=a.px, fps=a.fps)
    return rows

def _selftest():
    import tempfile
    import kin_tmp; kin_tmp.use()
    import glob as globmod
    tmp = tempfile.mkdtemp(prefix='tl_')
    dir_a = os.path.join(tmp, 'a')
    dir_b = os.path.join(tmp, 'b')
    dir_c = os.path.join(tmp, 'c')
    def mk(brains):
        p = gc.GlobeParams(N=16, F=4, n0=300, capacity=20000, seed=5,
                           sun_total=6000, brains=brains, brain_H=64)
        return savegame.make('gpu', p)
    run_timelapse(mk(0), 40, 10, dir_a, px=2)
    run_timelapse(mk(1), 40, 10, dir_b, px=2)
    pa = sorted(globmod.glob(os.path.join(dir_a, 'frame_*.png')))
    pb = sorted(globmod.glob(os.path.join(dir_b, 'frame_*.png')))
    if len(pa) != 5 or len(pb) != 5:
        raise RuntimeError('expected 5 frames each, got %d/%d' % (len(pa), len(pb)))
    ga = Image.open(os.path.join(dir_a, 'timelapse.gif'))
    if ga.n_frames != 5:
        raise RuntimeError('gif a frames %d' % ga.n_frames)
    make_pair(dir_a, dir_b, dir_c, fps=8)
    pc = sorted(globmod.glob(os.path.join(dir_c, 'pair_*.png')))
    if len(pc) != 5:
        raise RuntimeError('expected 5 pair files, got %d' % len(pc))
    gc_ = Image.open(os.path.join(dir_c, 'pair.gif'))
    if gc_.n_frames != 5:
        raise RuntimeError('pair gif frames %d' % gc_.n_frames)
    wa = Image.open(pa[0]).width
    wb = Image.open(pb[0]).width
    wc = Image.open(pc[0]).width
    if wc != wa + 8 + wb:
        raise RuntimeError('pair width %d != %d + 8 + %d' % (wc, wa, wb))
    if imageio_ffmpeg is not None:
        mp_a = os.path.join(dir_a, 'timelapse.mp4')
        mp_c = os.path.join(dir_c, 'pair.mp4')
        if not os.path.exists(mp_a) or not os.path.exists(mp_c):
            raise RuntimeError('missing mp4 files')
        exp_w = _even(Image.open(pa[0]).convert('RGB')).width
        exp_h = _even(Image.open(pa[0]).convert('RGB')).height
        ra = imageio_ffmpeg.read_frames(mp_a)
        meta = next(ra)
        na = sum(1 for _ in ra)
        got = tuple(meta['size'])
        if got != (exp_w, exp_h):
            raise RuntimeError('timelapse mp4 size %s != %s' % (got, (exp_w, exp_h)))
        if na != 5:
            raise RuntimeError('timelapse mp4 frames %d != 5' % na)
        rc = imageio_ffmpeg.read_frames(mp_c)
        next(rc)
        nc = sum(1 for _ in rc)
        if nc != 5:
            raise RuntimeError('pair mp4 frames %d != 5' % nc)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--pair', nargs=2)
    ap.add_argument('--out')
    ap.add_argument('--labels', nargs=2, default=['baseline', 'brains'])
    ap.add_argument('--steps', type=int)
    ap.add_argument('--every', type=int)
    ap.add_argument('--view', default='map')
    ap.add_argument('--px', type=int, default=2)
    ap.add_argument('--fps', type=int, default=8)
    ap.add_argument('--N', type=int, default=128)
    ap.add_argument('--n0', type=int, default=5)
    ap.add_argument('--cap', type=int, default=450000)
    ap.add_argument('--sun', type=int, default=6000)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--brains', type=int, default=0)
    ap.add_argument('--brain-H', dest='brain_H', type=int, default=64)
    ap.add_argument('--resume')
    a = ap.parse_args()
    try:
        if a.selftest:
            _selftest()
            print('TIMELAPSE SELFTEST OK')
            return
        if a.pair:
            make_pair(a.pair[0], a.pair[1], a.out, label_a=a.labels[0],
                      label_b=a.labels[1], fps=a.fps)
            return
        if a.steps is None or a.every is None or not a.out:
            print('TIMELAPSE FAIL missing --steps/--every/--out')
            sys.exit(1)
        _run_mode(a)
    except ValueError as e:
        print('TIMELAPSE FAIL %s' % e)
        sys.exit(1)

if __name__ == '__main__':
    main()
