# test_ch.py - CH-PROOF (Gate 0). Independent proof of the Kinmere chemistry
# forces against the CH spec in the brief. Every expected number below is made by
# this file's OWN integer reference of the push rule (section 3). Nothing here
# imports a push reference from the code under test; chem_world's pack/unpack/
# founder functions are used only as inputs (G8 checks them).
#
# rel_sense (the relative slope used by the push, section 3 of the spec):
#   n = d * scale; den = here + floor; m = n / den CUT TOWARD ZERO
#   (for negative n use -((-n) // den)); then clamp m to -127 .. 127.
# push rule: for each channel c with gain g != 0,
#   ru = rel_sense(f[c][+u] - f[c][-u], f[c][here], scale, floor)
#   rv = rel_sense(f[c][+v] - f[c][-v], f[c][here], scale, floor)
#   sx += g * ru; sy += g * rv;  push = (s * k) >> 16  (i64 >>, floor).
# G3/G4 use chem_scale 64, chem_floor 1024.

import hashlib
import json
import os
import sys
import tempfile
import kin_tmp; kin_tmp.use()

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import globe_cpu as gc
import globe_gpu as gg
import chem_world as cw
import savegame

N = 16
F = 4
SUN = 100.0
SHIFT = 16
REL_MAX = 127
BIG = 1 << 20
HERE_CAP = 1 << 22

CHECKS = []
NOTES = []


def check(name, fn):
    try:
        detail = fn()
        good = True
    except Exception as exc:
        detail = type(exc).__name__ + ': ' + str(exc)
        good = False
    print('CHECK ' + name + ' ' + ('PASS' if good else 'FAIL') + ' ' + detail)
    sys.stdout.flush()
    CHECKS.append(good)
    return good


def note(msg):
    NOTES.append(msg)
    print('NOTE ' + msg)


def raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def as_i32(arr):
    return np.ascontiguousarray(arr).view(np.int32)


def field_parts_sha(w):
    h = hashlib.sha256()
    h.update(np.ascontiguousarray(w.get_field()).tobytes())
    h.update(np.ascontiguousarray(w.get_parts()).tobytes())
    return h.hexdigest()


def params(**kw):
    # GlobeParams keywords come from the brief / fc_fingerprints.json. If one is
    # rejected BY NAME, drop just that one (and NOTE it) so the run still reports.
    base = dict(N=N, F=F, seed=1)
    base.update(kw)
    exc = None
    for _ in range(len(kw) + 2):
        try:
            return gc.GlobeParams(**base)
        except Exception as e:
            exc = e
            msg = str(e)
            pos = msg.find('keyword argument')
            if pos < 0:
                break
            name = msg[pos + 16:].strip().strip("'").strip('"')
            if name not in base:
                break
            del base[name]
            note('GlobeParams rejected keyword ' + name + ', default used: ' + msg)
    raise exc


def rel_sense(d, here, scale, flr):
    # exact relative-slope rule of the spec (i64 arithmetic, cut toward zero)
    n = d * scale
    den = here + flr
    if n >= 0:
        m = n // den
    else:
        m = -((-n) // den)
    if m > REL_MAX:
        m = REL_MAX
    if m < -REL_MAX:
        m = -REL_MAX
    return m


def ref_push(field, nbr, sq, gains, k, scale, flr):
    # own integer reference of section 3: the chem push only
    sx = 0
    sy = 0
    for c in range(F):
        g = int(gains[c])
        if g == 0:
            continue
        here = int(field[c, sq])
        ru = rel_sense(int(field[c, nbr[sq * 4 + 0]]) - int(field[c, nbr[sq * 4 + 1]]),
                       here, scale, flr)
        rv = rel_sense(int(field[c, nbr[sq * 4 + 2]]) - int(field[c, nbr[sq * 4 + 3]]),
                       here, scale, flr)
        sx += g * ru
        sy += g * rv
    return (sx * k) >> SHIFT, (sy * k) >> SHIFT


PRESET_GAIN = 37
FULL = 65536
HALF = 2048


def preset_rows(parts, n0, is_a_list):
    # section 1 apply_preset, written by hand (G2 world B, G8)
    for s in range(n0):
        a = bool(is_a_list[s])
        for c in range(F):
            if c == 0:
                val = FULL - 2 * HALF
            elif c == 2 or c == 3:
                val = HALF
            else:
                val = 0
            parts[7 + c, s] = np.uint32(val)
            if a and c == 2:
                parts[7 + F + c, s] = np.uint32(FULL)
            elif (not a) and c == 3:
                parts[7 + F + c, s] = np.uint32(FULL)
            else:
                parts[7 + F + c, s] = np.uint32(0)
    return parts


def founder_a_flag(n0, preset):
    if preset == 1:
        return [(s % 2 == 0) for s in range(n0)]
    if preset == 2:
        return [True] * n0
    if preset == 3:
        return [False] * n0
    return [True] * n0


def make_world(**kw):
    return gg.GpuGlobe(params(**kw))


def place(w, face, row, col):
    # creature 0 to the centre of square (face,row,col), velocity 0, alive
    parts = np.array(w.get_parts(), copy=True)
    sq = face * N * N + row * N + col
    parts[0, 0] = np.uint32((col << 16) + 32768)
    parts[1, 0] = np.uint32((row << 16) + 32768)
    parts[6, 0] = np.uint32(face)
    parts[2, 0] = np.uint32(0)
    parts[3, 0] = np.uint32(0)
    parts[5, 0] = np.uint32(1)
    if int(parts[4, 0]) <= 0:
        parts[4, 0] = np.uint32(1024)
    w.set_parts(parts)
    return sq


def g1():
    with open(os.path.join(HERE, 'fc_fingerprints.json'), 'r') as fh:
        data = json.load(fh)
    bad = []
    done = []
    for key in ('plain', 'brains'):
        entry = data[key]
        w = gg.GpuGlobe(gc.GlobeParams(**entry['params']))
        want = entry['sha256_field_then_parts']
        for _ in range(int(entry['steps'])):
            w.step()
        got = field_parts_sha(w)
        done.append(key + ':' + str(entry['steps']))
        if got != want:
            bad.append(key + ' want ' + want[:12] + ' got ' + got[:12])
    if bad:
        raise ValueError('; '.join(bad))
    return 'sha256(field)+sha256(parts) equal for ' + ','.join(done)


def g2():
    n0 = 500
    cap = 2000
    common = dict(N=N, F=F, n0=n0, capacity=cap, seed=7, sun_total=SUN,
                  mut_sigma=0.0, D=0.0, decay=0.0, taxis_gain=0.0, noise=0.0,
                  brains=0, chem_k=0)
    wa = make_world(**dict(common, chem_preset=1, chem_preset_gain=PRESET_GAIN))
    wb = make_world(**dict(common, chem_preset=0))
    pa = np.array(wa.get_parts(), copy=True)
    pb = np.array(wb.get_parts(), copy=True)
    is_a = founder_a_flag(n0, 1)
    want = preset_rows(np.zeros((7 + 2 * F, cap), dtype=np.uint32), n0, is_a)
    bad = []
    for r in range(2 * F):
        got = pa[7 + r, :8].astype(np.int64)
        exp = want[7 + r, :8].astype(np.int64)
        nd = int(np.count_nonzero(got != exp))
        if nd:
            bad.append('row ' + str(7 + r) + ' diff ' + str(nd) + ' of 8, got ' +
                       str([int(x) for x in got[:4]]) + ' want ' + str([int(x) for x in exp[:4]]))
    if bad:
        raise ValueError('preset rows not as spec: ' + ' | '.join(bad[:4]))
    preset_rows(pb, n0, is_a)
    wb.set_parts(pb)
    for _ in range(200):
        wa.step()
        wb.step()
    fa = np.ascontiguousarray(wa.get_field())
    fb = np.ascontiguousarray(wb.get_field())
    if not np.array_equal(fa, fb):
        diff = int(np.count_nonzero(fa != fb))
        raise ValueError('field differs after 200 steps (' + str(diff) + ' cells)')
    if field_parts_sha(wa) != field_parts_sha(wb):
        raise ValueError('parts differ after 200 steps')
    return 'preset 1 (k 0, mut 0) == hand-set preset rows, 200 steps identical'


G3_BASE = dict(N=N, F=F, n0=1, capacity=64, seed=11, sun_total=SUN, D=0.0,
               decay=0.0, taxis_gain=0.0, noise=0.0, brains=0, mut_sigma=0.0,
               chem_scale=64, chem_floor=1024)


def write_gains(w, gains):
    # slot 0 = the creature: zero all gains, then write ours into slot 0
    g = np.array(w.genes(), copy=True)
    g[:] = 0
    g[0] = gains
    w.set_genes(g)


def one_step_world(gains, chem_k, face, row, col, brains=0, brain_push=0.0,
                   b2=4096, b3=8192, du=0, dv=0, brain_H=None, scramble=0,
                   seed=None):
    kw = dict(G3_BASE)
    kw.update(chem_k=chem_k, brains=brains, brain_push=brain_push)
    if brain_H is not None:
        kw['brain_H'] = brain_H
    kw['chem_scramble'] = scramble
    if seed is not None:
        kw['seed'] = seed
    w = make_world(**kw)
    # flat, indexed exactly the way the shader does: nbr[sq * 4 + j]
    nbr = np.asarray(w.geom['nbr']).reshape(-1)
    sq = place(w, face, row, col)
    if chem_k != 0:
        # chemistry off (chem_k 0): gains are unreadable and the push is zero
        write_gains(w, gains)
    field = np.array(w.get_field(), copy=True)
    field[2, sq] = np.uint32(b2)
    field[3, sq] = np.uint32(b3)
    seen = set()
    offs = (du, -du // 2, dv, 0)
    for j, a in enumerate(offs):
        n = int(nbr[sq * 4 + j])
        if n == sq or n in seen:
            continue
        seen.add(n)
        v2 = b2 + a
        v3 = b3 + a
        if 0 <= v2 < 4294967296:
            field[2, n] = np.uint32(v2)
        if 0 <= v3 < 4294967296:
            field[3, n] = np.uint32(v3)
    w.set_field(field)
    before = np.array(w.get_field(), copy=True)
    w.step()
    after = np.array(w.get_field(), copy=True)
    counts = []
    for c in range(F):
        n = int(np.count_nonzero(before[c] != after[c]))
        if n:
            counts.append('ch' + str(c) + ':' + str(n))
    for c in (2, 3):
        where = np.nonzero(before[c] != after[c])[0]
        if where.size and not bool(np.all(where == sq)):
            raise ValueError('chem channel ' + str(c) + ' changed away from own square (' +
                             ' '.join(counts) + ')')
    note('one step changed ' + ' '.join(counts) + ', own square ch1/2/3 before/after ' +
         str([int(before[1, sq]), int(after[1, sq]), int(before[2, sq]),
              int(after[2, sq]), int(before[3, sq]), int(after[3, sq])]))
    parts = np.array(w.get_parts(), copy=True)
    vx = int(as_i32(parts[2])[0])
    vy = int(as_i32(parts[3])[0])
    alive = int(parts[5, 0])
    return vx, vy, alive, after, nbr, sq


def g3():
    scale = G3_BASE['chem_scale']
    flr = G3_BASE['chem_floor']
    cases = [
        ('ch2p64', 64, 0, 3, 8, 8, 800, 300),
        ('ch2m64', -64, 0, 3, 8, 8, 800, 300),
        ('ch3p100', 0, 100, 3, 8, 8, 1200, -500),
        ('mixed', 50, -70, 3, 8, 8, 900, 400),
        ('sat127', 64, 0, 3, 8, 8, 16 * BIG, 0),
        ('edge', 64, 0, 0, 0, 0, 800, 300),
    ]
    bad = []
    for name, g2, g3v, face, row, col, du, dv in cases:
        gains = np.array([0, 0, g2, g3v], dtype=np.int32)
        vx, vy, alive, field, nbr, sq = one_step_world(
            gains, 4096, face, row, col, du=du, dv=dv)
        if alive == 0:
            bad.append(name + ': creature dead after one step')
            continue
        cx, cy = ref_push(field, nbr, sq, gains, 4096, scale, flr)
        note(name + ' ref push (' + str(cx) + ', ' + str(cy) +
             ') actual vx vy (' + str(vx) + ', ' + str(vy) + ')')
        if cx == 0 and cy == 0:
            bad.append(name + ': reference push is zero: test setup proves nothing')
            continue
        if vx != cx or vy != cy:
            bad.append(name + ': vx ' + str(vx) + ' want ' + str(cx) +
                       ' vy ' + str(vy) + ' want ' + str(cy))
    vx, vy, alive, field, nbr, sq = one_step_world(
        np.array([0, 0, 64, 0], dtype=np.int32), 0, 3, 8, 8, du=800, dv=300)
    if vx != 0 or vy != 0:
        bad.append('k0control: vx ' + str(vx) + ' vy ' + str(vy) + ' want 0 0')
    if bad:
        raise ValueError('; '.join(bad))
    return '6 exact push cases (incl. rel_sense 127, mixed signs and cube edge) + k0 control'


def g4():
    scale = G3_BASE['chem_scale']
    flr = G3_BASE['chem_floor']
    bad = []
    for g2 in (64, -64):
        gains = np.array([0, 0, g2, 0], dtype=np.int32)
        out = {}
        for k in (0, 4096):
            vx, vy, alive, field, nbr, sq = one_step_world(
                gains, k, 3, 8, 8, brains=1, brain_push=0.01, brain_H=16,
                du=800, dv=300)
            out[k] = (vx, vy)
            if alive == 0:
                bad.append('gain ' + str(g2) + ' k ' + str(k) + ': dead')
        cx, cy = ref_push(field, nbr, sq, gains, 4096, scale, flr)
        note('g4 gain ' + str(g2) + ' ref push (' + str(cx) + ', ' + str(cy) + ')')
        if cx == 0 and cy == 0:
            bad.append('gain ' + str(g2) +
                       ': reference push is zero: test setup proves nothing')
            continue
        dvx = out[4096][0] - out[0][0]
        dvy = out[4096][1] - out[0][1]
        if dvx != cx or dvy != cy:
            bad.append('gain ' + str(g2) + ': dvx ' + str(dvx) + ' want ' +
                       str(cx) + ' dvy ' + str(dvy) + ' want ' + str(cy))
        if out[0][0] == 0 and out[0][1] == 0:
            note('brain push was zero for gain ' + str(g2))
    if bad:
        raise ValueError('; '.join(bad))
    return 'brain push identical, chem push is exactly the difference (gain +-64)'


def n_births(st):
    b = st['births']
    if isinstance(b, (list, tuple, np.ndarray)):
        return len(b)
    return int(b)


def g5():
    common = dict(N=N, F=F, n0=2000, capacity=8000, seed=23, sun_total=SUN,
                  D=0.0, decay=0.0, taxis_gain=0.0, noise=0.0, brains=0,
                  mut_sigma=0.0)
    steps = 500
    wk = make_world(**dict(common, chem_k=65536))
    w0 = make_world(**dict(common, chem_k=0))
    bad = []
    for i in range(steps):
        st = wk.step()
        w0.step()
        if int(st['error']) != 0:
            bad.append('step ' + str(i) + ' error ' + str(st['error']))
            break
        if bool(st['overflow']):
            bad.append('step ' + str(i) + ' overflow')
            break
    if bad:
        raise ValueError('; '.join(bad[:3]))
    pa = np.array(wk.get_parts(), copy=True)
    pb = np.array(w0.get_parts(), copy=True)
    nd = int(np.count_nonzero(as_i32(pa[2]) != as_i32(pb[2]))) + \
         int(np.count_nonzero(as_i32(pa[3]) != as_i32(pb[3])))
    if nd == 0:
        raise ValueError('no velocity differs: chem push not real')
    return str(steps) + ' steps, error 0, no overflow, ' + str(nd) + ' velocity words differ vs chem_k 0'


def g6():
    n0 = 2000
    cap = 8000
    gw = cw.genome_words(F)
    w = make_world(N=N, F=F, n0=n0, capacity=cap, seed=31, sun_total=SUN,
                   D=0.0, decay=0.0, taxis_gain=0.0, noise=0.0, brains=0,
                   mut_sigma=0.0, chem_k=4096)
    g = np.array(w.genome(), copy=True)
    if g.ndim == 1:
        g = g.reshape(-1, gw)
    if g.shape[0] < n0:
        raise ValueError('genome has ' + str(g.shape[0]) + ' rows, need ' + str(n0))
    for s in range(n0):
        g[s, gw - 2] = np.uint32(0xA5000000 + s)
        g[s, gw - 1] = np.uint32(0xA5100000 + s)
    w.set_genome(g)
    g0 = np.array(w.genome(), copy=True)
    if g0.ndim == 1:
        g0 = g0.reshape(-1, gw)
    if int(g0[0, gw - 1]) != int(0xA5100000):
        raise ValueError('set_genome did not stick')
    born = 0
    for i in range(300):
        st = w.step()
        born += n_births(st)
    if born <= 0:
        raise ValueError('no births in 300 steps')
    g1 = np.array(w.genome(), copy=True)
    if g1.ndim == 1:
        g1 = g1.reshape(-1, gw)
    fam = np.array(w.family(), copy=True)
    parts = np.array(w.get_parts(), copy=True)
    alive = np.ascontiguousarray(parts[5]) != 0
    bad = []
    checked = 0
    for j in np.nonzero(alive)[0]:
        j = int(j)
        f = int(fam[j])
        if j >= g1.shape[0] or f >= g0.shape[0]:
            bad.append('slot ' + str(j) + ' family ' + str(f) + ' out of range')
            continue
        if not np.array_equal(g1[j], g0[f]):
            bad.append('slot ' + str(j) + ' (family ' + str(f) + ') genome differs')
        checked += 1
        if len(bad) > 3:
            break
    if bad:
        raise ValueError('; '.join(bad))
    return str(born) + ' births, all ' + str(int(alive.sum())) + ' live genomes (gains + reserved) == founder row 0'


GUARD_BASE = dict(N=N, F=F, n0=1, capacity=4, seed=5, sun_total=SUN)


def g7():
    bad = []

    def want_raise(label, fn):
        if not raises(fn):
            bad.append(label + ' did not raise')

    want_raise('CpuGlobe chem_k 1', lambda: gc.CpuGlobe(
        gc.GlobeParams(**dict(GUARD_BASE, chem_k=1))))
    want_raise('CpuGlobe chem_preset 1', lambda: gc.CpuGlobe(
        gc.GlobeParams(**dict(GUARD_BASE, chem_preset=1, mut_sigma=0.0))))
    want_raise('GlobeParams preset+mut', lambda: gc.GlobeParams(
        **dict(GUARD_BASE, chem_preset=1, mut_sigma=0.05)))
    want_raise('GlobeParams chem_floor 0', lambda: gc.GlobeParams(
        **dict(GUARD_BASE, chem_floor=0)))
    want_raise('pack 128', lambda: cw.pack(np.array([[128, 0, 0, 0]], dtype=np.int32)))
    want_raise('pack -128', lambda: cw.pack(np.array([[-128, 0, 0, 0]], dtype=np.int32)))

    def save_k1():
        p = gc.GlobeParams(**dict(GUARD_BASE, chem_k=1))
        w = gg.GpuGlobe(p)
        path = os.path.join(tempfile.gettempdir(), 'ch_proof_save.bin')
        try:
            savegame.save(w, path)
        finally:
            if os.path.exists(path):
                os.remove(path)

    try:
        save_k1()
        bad.append('savegame chem_k 1: no exception (expected ValueError chemistry)')
    except ValueError as exc:
        if 'chemistry' not in str(exc):
            bad.append('savegame chem_k 1: ValueError but no chemistry in message: ' + str(exc))
    except Exception as exc:
        bad.append('savegame chem_k 1: ' + type(exc).__name__ + ': ' + str(exc))
    if bad:
        raise ValueError('; '.join(bad))
    return '6 guards raise (incl. savegame on a chem_k 1 world)'


def g8():
    bad = []
    vals = list(range(-127, 128))
    for width in (F, 8):
        for v in vals:
            g = np.full((16, width), v, dtype=np.int32)
            if not np.array_equal(cw.unpack(cw.pack(g), width), g):
                bad.append('F ' + str(width) + ' value ' + str(v) + ' full row')
                break
        for c in range(width):
            for v in vals:
                g = np.zeros((16, width), dtype=np.int32)
                g[:, c] = v
                if not np.array_equal(cw.unpack(cw.pack(g), width), g):
                    bad.append('F ' + str(width) + ' byte ' + str(c) + ' value ' + str(v))
                    break
            if bad:
                break
        if bad:
            break
    if cw.words(F) != 1 or cw.words(8) != 2:
        bad.append('words(4)/words(8) != 1/2')
    if cw.genome_words(4) != 3 or cw.genome_words(8) != 5:
        bad.append('genome_words(4)/genome_words(8) != 3/5')
    if bad:
        raise ValueError('; '.join(bad[:4]))

    p0 = params(N=N, F=F, seed=42, n0=64, capacity=256, sun_total=SUN,
                mut_sigma=0.0)
    fg = cw.founder_gains(p0)
    if np.any(fg[:, 0] != 0) or np.any(fg[:, 1] != 0):
        bad.append('founder_gains ch0/ch1 not 0')
    fw = cw.founder_genome(p0)
    if fw.shape != (64, cw.genome_words(F)):
        bad.append('founder_genome shape ' + str(fw.shape))
    elif np.any(fw[:, cw.words(F):] != 0):
        bad.append('founder_genome reserved words not 0')
    elif not np.array_equal(fw[:, :cw.words(F)], cw.pack(fg)):
        bad.append('founder_genome gains words != pack(founder_gains)')

    for preset in (1, 2, 3):
        pp = params(N=N, F=F, seed=42, n0=64, capacity=256, sun_total=SUN,
                    mut_sigma=0.0, chem_preset=preset, chem_preset_gain=PRESET_GAIN)
        gains = cw.founder_gains(pp)
        for s in range(64):
            if preset == 1:
                want = PRESET_GAIN if s % 2 == 0 else -PRESET_GAIN
            elif preset == 2:
                want = PRESET_GAIN
            else:
                want = -PRESET_GAIN
            for c in range(F):
                got = int(gains[s, c])
                exp = want if c == 2 else 0
                if got != exp:
                    bad.append('preset ' + str(preset) + ' founder ' + str(s) +
                               ' ch ' + str(c) + ' ' + str(got) + ' want ' + str(exp))
                    break
            if bad:
                break
        parts = np.array(gc.make_initial_parts(p0), copy=True)
        cw.apply_preset(parts, pp)
        want_rows = preset_rows(np.zeros((7 + 2 * F, parts.shape[1]), dtype=np.uint32),
                                64, founder_a_flag(64, preset))
        for r in range(2 * F):
            if not np.array_equal(np.array(parts[7 + r]), want_rows[7 + r]):
                bad.append('preset ' + str(preset) + ' apply_preset row ' + str(7 + r))
                break
        if bad:
            break
    if bad:
        raise ValueError('; '.join(bad[:4]))
    return 'pack/unpack all -127..127 every byte (F 4 and 8), founders, presets 1/2/3, genomes'


def g9():
    # G9: chem_scramble 1 keeps the push SIZE and randomises each sign per axis
    scale = G3_BASE['chem_scale']
    flr = G3_BASE['chem_floor']
    gains = np.array([0, 0, 64, 0], dtype=np.int32)
    bad = []
    seeds = list(range(101, 125))
    xflips = []
    yflips = []
    for s in seeds:
        vx, vy, alive, field, nbr, sq = one_step_world(
            gains, 4096, 3, 8, 8, du=800, dv=300, scramble=0, seed=s)
        if alive == 0:
            bad.append('seed ' + str(s) + ' scramble 0: creature dead')
            continue
        cx, cy = ref_push(field, nbr, sq, gains, 4096, scale, flr)
        if cx == 0 and cy == 0:
            bad.append('seed ' + str(s) + ': reference push is zero')
            continue
        vx, vy, alive, field, nbr, sq = one_step_world(
            gains, 4096, 3, 8, 8, du=800, dv=300, scramble=1, seed=s)
        if alive == 0:
            bad.append('seed ' + str(s) + ' scramble 1: creature dead')
            continue
        if abs(vx) != abs(cx):
            bad.append('seed ' + str(s) + ': |vx| ' + str(vx) + ' want ' + str(abs(cx)))
        if abs(vy) != abs(cy):
            bad.append('seed ' + str(s) + ': |vy| ' + str(vy) + ' want ' + str(abs(cy)))
        xflips.append('1' if vx == -cx else '0')
        yflips.append('1' if vy == -cy else '0')
    nx = xflips.count('1')
    ny = yflips.count('1')
    if not (4 <= nx <= 20):
        bad.append('x flips ' + str(nx) + ' outside 4..20')
    if not (4 <= ny <= 20):
        bad.append('y flips ' + str(ny) + ' outside 4..20')
    if ''.join(xflips) == ''.join(yflips):
        bad.append('x and y flip patterns identical (axes not independent)')
    note('G9 x flips ' + ''.join(xflips) + ' y flips ' + ''.join(yflips))
    if bad:
        raise ValueError('; '.join(bad[:4]))
    return '24 seeds: size kept exactly, x flips ' + str(nx) + ', y flips ' + str(ny)


def g10():
    common = dict(N=N, F=F, n0=2000, capacity=8000, seed=23, sun_total=SUN,
                  D=0.0, decay=0.0, taxis_gain=0.0, noise=0.0, brains=0,
                  mut_sigma=0.0)
    steps = 300
    wk = make_world(**dict(common, chem_k=65536, chem_scramble=1))
    w0 = make_world(**dict(common, chem_k=65536))
    bad = []
    for i in range(steps):
        st = wk.step()
        w0.step()
        if int(st['error']) != 0:
            bad.append('step ' + str(i) + ' error ' + str(st['error']))
            break
        if bool(st['overflow']):
            bad.append('step ' + str(i) + ' overflow')
            break
    if bad:
        raise ValueError('; '.join(bad[:3]))
    pa = np.array(wk.get_parts(), copy=True)
    pb = np.array(w0.get_parts(), copy=True)
    nd = int(np.count_nonzero(as_i32(pa[2]) != as_i32(pb[2]))) + \
         int(np.count_nonzero(as_i32(pa[3]) != as_i32(pb[3])))
    if nd == 0:
        raise ValueError('no velocity differs from chem_scramble 0 run')
    return (str(steps) + ' steps, error 0, no overflow, ' + str(nd) +
            ' velocity words differ vs chem_scramble 0')


def g11():
    bad = []

    def expect(label, kinds, fn, msg_needle=None):
        try:
            fn()
        except Exception as exc:
            name = type(exc).__name__
            if name not in kinds:
                bad.append(label + ': ' + name + ': ' + str(exc))
                return
            if msg_needle is not None and msg_needle not in str(exc):
                bad.append(label + ': ' + name + ' but no ' + msg_needle + ' in message: ' +
                           str(exc))
            return
        bad.append(label + ' did not raise (expected ' + '/'.join(kinds) + ')')

    expect('GlobeParams chem_scramble 2', ['AssertionError', 'ValueError'], lambda: gc.GlobeParams(
        **dict(GUARD_BASE, chem_scramble=2)))
    expect('CpuGlobe chem_scramble 1', ['ValueError'], lambda: gc.CpuGlobe(
        gc.GlobeParams(**dict(GUARD_BASE, chem_scramble=1))))

    def save_scr():
        p = gc.GlobeParams(**dict(GUARD_BASE, chem_scramble=1))
        w = gg.GpuGlobe(p)
        path = os.path.join(tempfile.gettempdir(), 'ch_proof_save_scr.bin')
        try:
            savegame.save(w, path)
        finally:
            if os.path.exists(path):
                os.remove(path)

    expect('savegame chem_scramble 1 world', ['ValueError'], save_scr, 'chemistry')
    if bad:
        raise ValueError('; '.join(bad))
    return '3 guards: chem_scramble 2 rejected, CpuGlobe 1 rejected, save refuses with chemistry'


def main():
    print('CH PROOF start N ' + str(N) + ' F ' + str(F))
    sys.stdout.flush()
    check('G1', g1)
    check('G2', g2)
    check('G3', g3)
    check('G4', g4)
    check('G5', g5)
    check('G6', g6)
    check('G7', g7)
    check('G8', g8)
    check('G9', g9)
    check('G10', g10)
    check('G11', g11)
    if len(CHECKS) == 11 and all(CHECKS):
        print('CH PROOF OK')
    else:
        print('CH PROOF FAILED ' + str(CHECKS.count(False)) + ' of ' + str(len(CHECKS)) + ' checks')
        sys.exit(1)


if __name__ == '__main__':
    main()
