# gate1_capture.py -- Chemistry Gate 1 capture (spec G1, job G1-CAPTURE). A four-panel timelapse of
# the Gate 1 worlds: family A and family B per square, net view, so the Owner can watch the
# families sort and cycle. numpy + PIL only; GPU through savegame / gate1_run / gate1_measures.
import argparse
import dataclasses
import math
import os
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

import gate1_run as gr
import gate1_measures as gm
import savegame
import timelapse

DAY_STEPS = 4300

ARM_SETS = {
    'g1': [('chemistry off', 1, 0, 0, 0), ('k 1024', 1, 1024, 0, 0),
           ('k 4096', 1, 4096, 0, 0), ('k 4096 scrambled', 1, 4096, 1, 0)],
    'pz-full': [('poison off', 1, 0, 0, 0), ('poison 1/16', 1, 0, 0, 4096),
                ('poison 1/4', 1, 0, 0, 16384), ('poison FULL', 1, 0, 0, 65536)],
    'pz-grid': [('poison off | forces off', 1, 0, 0, 0), ('poison off | k 1024', 1, 1024, 0, 0),
                ('poison 1/16 | forces off', 1, 0, 0, 4096), ('poison 1/16 | k 1024', 1, 1024, 0, 4096)],
}


def mixed_share(nA, nB):
    """Share of the ground population living on MIXED squares (tot > 0 and 10*mn >= tot)."""
    nA = np.asarray(nA, np.int64)
    nB = np.asarray(nB, np.int64)
    tot = nA + nB
    mn = np.minimum(nA, nB)
    mixed = (tot > 0) & (10 * mn >= tot)
    s = int(tot[mixed].sum())
    total = int(tot.sum())
    return 0.0 if total == 0 else float(s) / float(total)


def arm_params(preset, k, scr, seed, spinup, poison, world_kw):
    """gr.world_params with poison_f16 set to poison (0 gives world_params' own value)."""
    p = gr.world_params(preset, k, scr, seed, spinup, 415, 75368, **(world_kw or {}))
    return dataclasses.replace(p, poison_f16=poison)


def square_colours(nA, nB, cover, ref):
    """uint8 (S, 3) colour per square from the family A / B creature counts."""
    nA = np.asarray(nA, np.float64)
    nB = np.asarray(nB, np.float64)
    cover = np.asarray(cover, bool)
    col = np.empty((nA.size, 3), np.float64)
    tot = nA + nB
    fb = np.zeros(tot.shape, np.float64)
    np.divide(nB, tot, out=fb, where=tot > 0)
    mix = ((1.0 - fb)[:, None] * np.array([255.0, 140.0, 0.0])
           + fb[:, None] * np.array([0.0, 190.0, 255.0]))
    bright = np.clip(np.log1p(tot) / math.log1p(ref), 0.25, 1.0)
    col[:] = mix * bright[:, None]
    empty = tot <= 0
    col[empty & ~cover] = (35.0, 35.0, 35.0)
    col[empty & cover] = (20.0, 60.0, 25.0)
    occf = (~empty) & cover
    col[occf] = 0.8 * col[occf] + 0.2 * np.array([0.0, 255.0, 0.0])
    return col.astype(np.uint8)


def net_image(colours, N, px):
    """The six faces of N x N squares in the snap_globe 'net' layout, px px per square."""
    colours = np.asarray(colours)
    H, W = 3 * N * px, 4 * N * px
    canvas = np.zeros((H, W, 3), np.uint8)
    place = {3: (0, 1), 0: (1, 1), 1: (2, 1), 2: (3, 1), 4: (1, 0), 5: (1, 2)}
    for face, (col, row) in place.items():
        block = colours[face * N * N:(face + 1) * N * N].reshape(N, N, 3) \
            .transpose(1, 0, 2)[::-1]
        big = np.repeat(np.repeat(block, px, axis=0), px, axis=1)
        canvas[row * N * px:(row * N + N) * px,
               col * N * px:(col + 1) * N * px] = big
    return Image.fromarray(canvas)


def frame_panel(world, label, px):
    """(PIL image, info): one net-view frame of the world plus a 20 px caption strip."""
    N = world.p.N
    P = world.get_parts()
    idx, sq = gm.alive_squares(P, N)
    lin = gm.lineage(world.genes(), idx)
    S = 6 * N * N
    nA = np.bincount(sq[lin == 1], minlength=S)
    nB = np.bincount(sq[lin == -1], minlength=S)
    cover = np.asarray(world.forest.cover_soil()[0]) != 0
    tot = nA + nB
    pos = tot > 0
    if int(np.count_nonzero(pos)) == 0:
        ref = 1.0
    else:
        ref = float(np.percentile(tot[pos], 95))
        ref = max(ref, 1.0)
    na = int(nA.sum())
    nb = int(nB.sum())
    share = nb / (na + nb) if na + nb > 0 else 0.0
    img = net_image(square_colours(nA, nB, cover, ref), N, px)
    out = Image.new('RGB', (img.width, 20 + img.height), 'black')
    out.paste(img, (0, 20))
    d = ImageDraw.Draw(out)
    d.text((4, 4), '%s  day %.2f  alive %d  A %d  B %d  B share %.2f'
           % (label, world.t / DAY_STEPS, int(idx.size), na, nb, share), fill='white')
    info = dict(t=int(world.t), alive=int(idx.size), A=na, B=nb, share=float(share),
                mixed=mixed_share(nA, nB))
    return out, info


def run_arm(label, preset, k, scr, seed, days, every, px, folder,
            spinup=30.0, world_kw=None, poison=0):
    """One arm: capture a frame every `every` steps into folder; returns the info list."""
    p = arm_params(preset, k, scr, seed, spinup, poison, world_kw)
    world = savegame.make('gpu', p)
    steps = int(round(days * DAY_STEPS))
    infos = []
    while True:
        if world.t > 0 and world.t % every == 0:
            img, info = frame_panel(world, label, px)
            img.save(os.path.join(folder, 'frame_%07d.png' % world.t))
            infos.append(info)
            print('%s  t %d  share %.2f  mixed %.2f' % (label, info['t'], info['share'],
                                                         info['mixed']), flush=True)
        if world.t == steps:
            break
        world.step()
    del world
    return infos


def write_info(folder, infos):
    """folder/info.csv: header 't,alive,A,B,share,mixed' then one line per info dict; returns the path."""
    path = os.path.join(folder, 'info.csv')
    with open(path, 'w') as f:
        f.write('t,alive,A,B,share,mixed\n')
        for info in infos:
            f.write('%d,%d,%d,%d,%.6f,%.6f\n'
                    % (info['t'], info['alive'], info['A'], info['B'],
                       info['share'], info['mixed']))
    return path


def grid(folders, out_dir, fps):
    """Four folders -> common frames pasted 2 x 2 with 6 px gaps; returns the frame count."""
    import re
    pat = re.compile(r'^frame_(\d{7})\.png$')
    common = None
    for d in folders:
        s = set()
        for name in os.listdir(d):
            m = pat.match(name)
            if m:
                s.add(int(m.group(1)))
        common = s if common is None else (common & s)
    common = sorted(common) if common else []
    if not common:
        raise ValueError('no frame is common')
    os.makedirs(out_dir, exist_ok=True)
    frames = []
    for t in common:
        ims = [Image.open(os.path.join(d, 'frame_%07d.png' % t)).convert('RGB')
               for d in folders]
        w, h = ims[0].width, ims[0].height
        out = Image.new('RGB', (2 * w + 6, 2 * h + 6), 'black')
        out.paste(ims[0], (0, 0))
        out.paste(ims[1], (w + 6, 0))
        out.paste(ims[2], (0, h + 6))
        out.paste(ims[3], (w + 6, h + 6))
        out.save(os.path.join(out_dir, 'grid_%07d.png' % t))
        frames.append(out)
    timelapse._save_gif(frames, os.path.join(out_dir, 'families.gif'), fps)
    timelapse._save_mp4(frames, os.path.join(out_dir, 'families.mp4'), fps)
    return len(common)


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok = ok and bool(cond)
        print('%s: %s' % (name, 'PASS' if cond else 'FAIL'), flush=True)

    # C1 square_colours, the worked example
    nA = np.array([0, 0, 10, 0, 5, 1])
    nB = np.array([0, 0, 0, 10, 5, 0])
    cover = np.array([False, True, False, False, True, False])
    col = square_colours(nA, nB, cover, 10.0)
    want = np.array([[35, 35, 35], [20, 60, 25], [255, 140, 0],
                     [0, 190, 255], [102, 183, 102], [73, 40, 0]], np.uint8)
    check('C1 square_colours', col.shape == (6, 3) and col.dtype == np.uint8
          and np.array_equal(col, want))

    # C2 net_image, the face 0 / square 0 placement
    N, px = 2, 3
    colours = np.zeros((6 * N * N, 3), np.uint8)
    colours[0] = (255, 0, 0)
    img = net_image(colours, N, px)
    arr = np.asarray(img)
    ok2 = img.size == (4 * N * px, 3 * N * px)
    block = arr[9:12, 6:9]   # face 0 at (col 1, row 1); square 0 at y 6+3..6+5, x 6+0..6+2
    ok2 = ok2 and (block == (255, 0, 0)).all() and tuple(arr[0, 0]) == (0, 0, 0)
    check('C2 net_image', ok2)

    # C3 a tiny GPU world: frame_panel
    TINY = dict(N=32, n0=400, capacity=30000, sun=375.0)
    p = gr.world_params(1, 4096, 0, 1, 1.0, 415, 75368, **TINY)
    world = savegame.make('gpu', p)
    for _ in range(179):
        world.step()
    im, info = frame_panel(world, 'test', 1)
    idx, sq = gm.alive_squares(world.get_parts(), world.p.N)
    lin = gm.lineage(world.genes(), idx)
    c3 = im.size == (128, 20 + 96)
    c3 = c3 and info['A'] + info['B'] == info['alive'] - int(np.count_nonzero(lin == 0))
    c3 = c3 and 0.0 <= info['share'] <= 1.0
    S = 6 * world.p.N * world.p.N
    nA3 = np.bincount(sq[lin == 1], minlength=S)
    nB3 = np.bincount(sq[lin == -1], minlength=S)
    c3 = c3 and abs(info['mixed'] - mixed_share(nA3, nB3)) < 1e-12
    c3 = c3 and info['mixed'] < 1.0
    check('C3 frame_panel', c3)
    del world

    # C4 run_arm + grid on the tiny world
    import kin_tmp; kin_tmp.use()
    tmp = tempfile.mkdtemp(prefix='g1cap_')
    folders = []
    for i, (k, scr) in enumerate([(0, 0), (1024, 0), (4096, 0), (4096, 1)]):
        folder = os.path.join(tmp, 'arm%d' % i)
        os.makedirs(folder, exist_ok=True)
        run_arm('arm%d' % i, 1, k, scr, 2, 0.1, 179, 1, folder,
                spinup=1.0, world_kw=TINY)
        folders.append(folder)
    names = sorted(name for name in os.listdir(folders[0]))
    c4 = names == ['frame_0000179.png', 'frame_0000358.png']
    for i in range(1, 4):
        c4 = c4 and sorted(os.listdir(folders[i])) == names
    n = grid(folders, os.path.join(tmp, 'out'), 6)
    c4 = c4 and n == 2
    c4 = c4 and os.path.exists(os.path.join(tmp, 'out', 'families.gif'))
    check('C4 run_arm + grid', c4)

    # C5 mixed_share, the worked example
    nA5 = np.array([0, 10, 5, 9, 0])
    nB5 = np.array([0, 0, 5, 1, 3])
    c5 = abs(mixed_share(nA5, nB5) - 20 / 33) < 1e-12
    c5 = c5 and mixed_share(np.zeros(4, np.int64), np.zeros(4, np.int64)) == 0.0
    c5 = c5 and mixed_share(np.array([3]), np.array([1])) == 1.0
    c5 = c5 and mixed_share(np.array([19]), np.array([1])) == 0.0
    check('C5 mixed_share', c5)

    # C6 ARM_SETS + arm_params
    want = {
        'g1': [('chemistry off', 1, 0, 0, 0), ('k 1024', 1, 1024, 0, 0),
               ('k 4096', 1, 4096, 0, 0), ('k 4096 scrambled', 1, 4096, 1, 0)],
        'pz-full': [('poison off', 1, 0, 0, 0), ('poison 1/16', 1, 0, 0, 4096),
                    ('poison 1/4', 1, 0, 0, 16384), ('poison FULL', 1, 0, 0, 65536)],
        'pz-grid': [('poison off | forces off', 1, 0, 0, 0), ('poison off | k 1024', 1, 1024, 0, 0),
                    ('poison 1/16 | forces off', 1, 0, 0, 4096), ('poison 1/16 | k 1024', 1, 1024, 0, 4096)],
    }
    c6 = sorted(ARM_SETS) == ['g1', 'pz-full', 'pz-grid']
    c6 = c6 and all(ARM_SETS[key] == want[key] for key in want)
    c6 = c6 and arm_params(1, 4096, 0, 2, 30.0, 0, None) == gr.world_params(1, 4096, 0, 2, 30.0, 415, 75368)
    q = arm_params(1, 0, 0, 1, 1.0, 65536, TINY)
    c6 = c6 and q.poison_f16 == 65536
    c6 = c6 and dataclasses.replace(q, poison_f16=0) == gr.world_params(1, 0, 0, 1, 1.0, 415, 75368, **TINY)
    check('C6 ARM_SETS + arm_params', c6)

    # C7 a tiny poisoned run + write_info
    folder = os.path.join(tmp, 'pz')
    os.makedirs(folder, exist_ok=True)
    infos = run_arm('poison', 1, 0, 0, 1, 0.05, 179, 1, folder,
                    spinup=1.0, world_kw=TINY, poison=65536)
    c7 = len(infos) == 1 and infos[0]['t'] == 179
    c7 = c7 and 0.0 <= infos[0]['mixed'] <= 1.0
    c7 = c7 and os.path.exists(os.path.join(folder, 'frame_0000179.png'))
    path = write_info(folder, infos)
    with open(path) as f:
        lines = f.read().splitlines()
    c7 = c7 and len(lines) == 2 and lines[0] == 't,alive,A,B,share,mixed'
    folder0 = os.path.join(tmp, 'pz0')
    os.makedirs(folder0, exist_ok=True)
    infos0 = run_arm('nopoison', 1, 0, 0, 1, 0.05, 179, 1, folder0,
                     spinup=1.0, world_kw=TINY, poison=0)
    c7 = c7 and (infos[0]['A'], infos[0]['B']) != (infos0[0]['A'], infos0[0]['B'])
    check('C7 run_arm + write_info', c7)

    if ok:
        print('G1 CAPTURE SELFTEST OK', flush=True)
        return 0
    return 1


def main(argv):
    ap = argparse.ArgumentParser(description='Chemistry Gate 1 capture (GPU)')
    ap.add_argument('--out', default='../snapshots/g1-capture')
    ap.add_argument('--seed', type=int, default=2)
    ap.add_argument('--days', type=float, default=2.0)
    ap.add_argument('--every', type=int, default=179)
    ap.add_argument('--px', type=int, default=1)
    ap.add_argument('--fps', type=int, default=6)
    ap.add_argument('--set', default='g1', choices=['g1', 'pz-full', 'pz-grid'])
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args(argv)
    if args.selftest:
        return _selftest()
    out = args.out
    os.makedirs(out, exist_ok=True)
    arms = ARM_SETS[args.set]
    folders = []
    for i, (label, preset, k, scr, poison) in enumerate(arms):
        folder = os.path.join(out, 'arm%d' % i)
        os.makedirs(folder, exist_ok=True)
        infos = run_arm(label, preset, k, scr, args.seed, args.days, args.every,
                        args.px, folder, poison=poison)
        write_info(folder, infos)
        folders.append(folder)
    n = grid(folders, out, args.fps)
    print('CAPTURE DONE %s %d frames' % (os.path.join(out, 'families.gif'), n), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
