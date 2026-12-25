# FC-PROOF: independent proof of the forest ENERGY pass (spec sections 1, 2, 7).
# Own numpy reference of rule 1 below; nothing imported from the code as reference.
import os
import sys
import json
import hashlib
import types
import traceback
import numpy as np
import wgpu

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import globe_cpu as gc
import globe_gpu as gg2
import forest_world as fw
import forest_ref as fr
import forest_gpu as fg
import globe_geom
import savegame

FAILS = []

def fail(name, msg):
    FAILS.append(name)
    print('FAIL ' + name + ': ' + str(msg))

def check(name, cond, msg=''):
    if not cond:
        fail(name, msg)
    return bool(cond)

def caught(fn):
    try:
        fn()
        return None
    except Exception as e:
        return e

def _queue_read(dev, buf, nbytes):
    fn = getattr(dev.queue, 'read_buffer', None)
    if not callable(fn):
        return None
    for args in ((buf, nbytes), (buf, 0, nbytes)):
        try:
            d = fn(*args)
            return bytes(d)[:nbytes]
        except Exception:
            pass
    return None

def _mapped_read(obj, nbytes):
    for m in ('map_sync', 'map_async', 'map'):
        fn = getattr(obj, m, None)
        if not callable(fn):
            continue
        ok = False
        for args in ((0, nbytes), (nbytes,), ()):
            try:
                fn(*args)
                ok = True
                break
            except Exception:
                pass
        if not ok:
            continue
        for args in ((0, nbytes), (nbytes,), ()):
            try:
                d = obj.read_mapped(*args)
                return bytes(d)[:nbytes]
            except Exception:
                pass
    for args in ((0, nbytes), (nbytes,), ()):
        try:
            d = obj.read_mapped(*args)
            return bytes(d)[:nbytes]
        except Exception:
            pass
    return None

def host_read(dev, buf, nbytes):
    d = _queue_read(dev, buf, nbytes)
    if d is not None:
        return d
    d = _mapped_read(buf, nbytes)
    if d is not None:
        return d
    st = dev.create_buffer(size=nbytes, usage=wgpu.BufferUsage.COPY_DST | wgpu.BufferUsage.COPY_SRC)
    ce = dev.create_command_encoder()
    ce.copy_buffer_to_buffer(buf, 0, st, 0, nbytes)
    cb = ce.finish()
    dev.queue.submit([cb])
    try:
        dev.queue.on_submitted_work_done_sync()
    except Exception:
        pass
    d = _mapped_read(st, nbytes)
    if d is not None:
        return d
    raise RuntimeError('host_read: no working buffer read method for ' + str(nbytes) + ' bytes')

def ref_energy(f, lgt, cov, store, share16, dq32, smax):
    # Own numpy reference of rule 1 for one (F, S) u32 field buffer.
    f = f.copy()
    S = int(f.shape[1])
    f0 = f[0].astype(np.int64)
    f1 = f[1].astype(np.int64)
    L = lgt.astype(np.int64)
    st = store.astype(np.int64)
    forest = cov == 255
    room = np.where(st < smax, smax - st, 0)
    capc = np.minimum(np.minimum((L * share16) >> 16, f0), room)
    cap = np.where(forest, capc, 0)
    st2 = st + cap
    drip = np.where(forest, (st2 * dq32) >> 32, 0)
    st3 = np.where(forest, st2 - drip, 0)
    f0n = f0 - cap + drip
    f1n = f1 + st * (~forest)
    dump = st * (~forest)
    over = (st3 > 0xFFFFFFFF) | (f0n > 0xFFFFFFFF) | (f1n > 0xFFFFFFFF)
    f[0] = (f0n & 0xFFFFFFFF).astype(np.uint32)
    f[1] = (f1n & 0xFFFFFFFF).astype(np.uint32)
    newstore = (st3 & 0xFFFFFFFF).astype(np.uint32)
    tot = dict()
    tot['store'] = int((st3 & 0xFFFFFFFF).sum())
    tot['captured'] = int(cap.sum())
    tot['drip'] = int(drip.sum())
    tot['dumped'] = int(dump.sum())
    tot['overflow'] = bool(over.any())
    return f, newstore, tot

BASE = dict(N=16, F=4, n0=2000, capacity=8000, seed=3, sun_total=6000.0)

def c1():
    # forests off must be bit-identical to the pre-F-c fingerprints.
    with open(os.path.join(HERE, 'fc_fingerprints.json'), 'r') as fh:
        fp = json.load(fh)
    for name in ('plain', 'brains'):
        entry = fp[name]
        w = gg2.GpuGlobe(gc.GlobeParams(**entry['params']))
        for _ in range(int(entry['steps'])):
            w.step()
        h = hashlib.sha256(w.get_field().tobytes() + w.get_parts().tobytes()).hexdigest()
        check('C1-' + name, h == entry['sha256_field_then_parts'],
              'hash ' + h + ' != ' + entry['sha256_field_then_parts'])

def c2():
    # forests on with share 0 must equal forests off, every step.
    kwA = dict(BASE)
    kwA['forests'] = 0
    kwB = dict(BASE)
    kwB['forests'] = 1
    kwB['forest_share'] = 0.0
    wa = gg2.GpuGlobe(gc.GlobeParams(**kwA))
    wb = gg2.GpuGlobe(gc.GlobeParams(**kwB))
    for i in range(430):
        wa.step()
        rb = wb.step()
        if not check('C2-step' + str(i) + '-field',
                     wa.get_field().tobytes() == wb.get_field().tobytes(), 'field bytes differ'):
            return
        if not check('C2-step' + str(i) + '-parts',
                     wa.get_parts().tobytes() == wb.get_parts().tobytes(), 'parts bytes differ'):
            return
        f = rb.get('forest')
        if f is None:
            fail('C2-step' + str(i) + '-dict', 'forest dict missing')
            return
        if not check('C2-step' + str(i) + '-totals',
                     f['captured'] == 0 and f['drip'] == 0 and f['dumped'] == 0,
                     'nonzero totals ' + str(f)):
            return
    check('C2-final', True)
    check('C2-store', int(wb.forest.store_total()) == 0, 'store nonzero with share 0')

def c3():
    # ledger: 1000 steps, share 0.5, spinup 5.0; totals reconcile; C10 moves; C11 cap.
    # SPEC: sun_total 100.0 here only; 6000 is 64x real sunlight per square on
    # this small globe and overflows FIELD even with forests off.
    kw = dict(BASE)
    kw['sun_total'] = 100.0
    kw['forests'] = 1
    kw['forest_share'] = 0.5
    kw['forest_spinup'] = 5.0
    w = gg2.GpuGlobe(gc.GlobeParams(**kw))
    sum_cap = 0
    sum_drip = 0
    sum_dump = 0
    bad_err = -1
    bad_ovf = -1
    prev_cov = None
    lost_at = -1
    store_hi_at = -1
    ovi = dict()
    first_bad = -1
    diag = dict()
    for t in range(1000):
        r = w.step()
        if r['error'] != 0 and bad_err < 0:
            bad_err = t
        if r['overflow'] and bad_ovf < 0:
            bad_ovf = t
            ovi['error'] = r['error']
            ovi['forest'] = str(r['forest'])
            ovi['store_max'] = int(w.forest.get_store().max())
            ovi['store_sum'] = int(w.forest.store_total())
            ovi['field_max'] = int(np.frombuffer(w.get_field().tobytes(), dtype=np.uint32).max())
        f = r['forest']
        sum_cap += f['captured']
        sum_drip += f['drip']
        sum_dump += f['dumped']
        if store_hi_at < 0 and f['store'] > 2**28:
            store_hi_at = t
        if first_bad < 0 and (r['overflow'] or r['error'] != 0 or f['overflow']):
            first_bad = t
            diag['step'] = t
            diag['error'] = r['error']
            diag['overflow'] = r['overflow']
            diag['forest'] = str(f)
            diag['store_max'] = int(w.forest.get_store().max())
            diag['store_sum'] = int(w.forest.store_total())
            diag['field_max'] = int(np.frombuffer(w.get_field().tobytes(), dtype=np.uint32).max())
            diag['total_before'] = r.get('total_before')
            diag['total_after'] = r.get('total_after')
            diag['detritus'] = r.get('detritus')
            diag['sun_in'] = r.get('sun_in')
            diag['n_alive'] = r.get('n_alive')
            diag['births'] = r.get('births')
            diag['deaths'] = r.get('deaths')
            diag['n_split'] = r.get('n_split')
            diag['absorbed'] = r.get('absorbed')
            diag['metabolism_out'] = r.get('metabolism_out')
            diag['decay_out'] = r.get('decay_out')
            diag['written'] = r.get('written')
            diag['t'] = r.get('t')
        if t % 43 == 0 and t < 600:
            print('C3 ck t=' + str(t) + ' f=' + str(f)
                  + ' store_sum=' + str(int(w.forest.store_total()))
                  + ' store_max=' + str(int(w.forest.get_store().max()))
                  + ' field_max=' + str(int(np.frombuffer(w.get_field().tobytes(), dtype=np.uint32).max())))
        if t % 43 == 0:
            cov, soil = w.forest.cover_soil()
            cs = int(cov.sum())
            if prev_cov is not None and np.any((prev_cov == 255) & (cov == 0)):
                lost_at = t
            prev_cov = cov.copy()
    check('C3-error', bad_err < 0, 'error nonzero at step ' + str(bad_err))
    check('C3-overflow', bad_ovf < 0, 'overflow at step ' + str(bad_ovf))
    if bad_ovf >= 0:
        print('C3 diagnostic: ' + str(ovi))
    if store_hi_at >= 0:
        print('C3 diagnostic: first per-step store addition above 2**28 at step ' + str(store_hi_at))
    if first_bad >= 0:
        print('C3 first anomaly: ' + str(diag))
    total = w.total()
    fb = np.frombuffer(w.get_field().tobytes(), dtype=np.uint32)
    field_sum = int(fb.astype(np.int64).sum())
    pa = w.get_parts()
    if hasattr(pa, 'dtype') and hasattr(pa, 'shape'):
        arr = np.asarray(pa)
    else:
        arr = np.frombuffer(pa.tobytes(), dtype=np.uint32)
        S = len(fb) // 4
        arr = arr.reshape(S, len(arr) // S)
    row_e = getattr(gg2, 'ROW_E', 4)
    row_a = getattr(gg2, 'ROW_ALIVE', 5)
    if arr.ndim == 2 and arr.shape[0] == 6 and arr.shape[1] != 6:
        arr = arr.T
    if arr.ndim == 2 and arr.shape[1] == 6:
        # (S, 6): rows are squares, columns are parts.
        mask = arr[:, row_a] == 1
        liv = arr[mask, row_e]
    elif arr.ndim == 2:
        # (n_parts, n_creatures): rows are parts, columns are creatures.
        mask = arr[row_a, :] == 1
        liv = arr[row_e, mask]
    else:
        liv = arr.ravel()
    living = int(liv.astype(np.int64).sum())
    store_total = w.forest.store_total()
    check('C3-total', total == field_sum + living + store_total,
          'total ' + str(total) + ' vs sum ' + str(field_sum + living + store_total)
          + ' (field ' + str(field_sum) + ' living ' + str(living) + ' store ' + str(store_total) + ')')
    check('C11-storecap', int(w.forest.get_store().max()) <= 2**30,
          'store value above 2**30: ' + str(int(w.forest.get_store().max())))
    print('C10 note: any step with dumped > 0: ' + str(sum_dump > 0)
          + ' (total dumped ' + str(sum_dump) + '); cover lost at step ' + str(lost_at))
    check('C10-captured', sum_cap > 0, 'no captured over the run')
    check('C10-drip', sum_drip > 0, 'no drip over the run')
    check('C10-store', store_total > 0, 'store empty at end')

def make_fld(dev, S, F):
    usage = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST
    fld = types.SimpleNamespace()
    fld.fields = [dev.create_buffer(size=4 * F * S, usage=usage) for _ in range(2)]
    fld.light_buf = dev.create_buffer(size=4 * S, usage=usage)
    fld.terr_buf = dev.create_buffer(size=4 * S, usage=usage)   # spec TR1: the map, off
    fld.terr_on = 0
    return fld

def c4_setup(device, share=0.5, smax=2**30, seed=1):
    geom = globe_geom.build_geom(8)
    S = int(geom['S'])
    p = types.SimpleNamespace(S=S, F=4, seed=seed, day_steps=4300,
                              forest_share=share, forest_spinup=0.0)
    if smax != 2**30:
        p.forest_store_max = smax
    fld = make_fld(device, S, 4)
    w = fw.ForestWorld(device, p, geom, fld)
    w.reset()
    return device, geom, S, p, fld, w

def c4():
    # exact rule check, standalone, two passes with fresh random data.
    device = fg.make_device()
    device, geom, S, p, fld, w = c4_setup(device)
    rng = np.random.default_rng(101)
    F = 4
    for c in (0, 1):
        f = rng.integers(0, 2**31, size=(F, S), dtype=np.uint32)
        lgt = rng.integers(0, 2**24, size=S, dtype=np.uint32)
        cov = rng.integers(0, 2, size=S, dtype=np.uint32) * 255
        store = rng.integers(0, 2**31, size=S, dtype=np.uint32)
        cover0, soil, kq = fr.init_state(1, S)
        w.rig.upload(cov, soil, kq)
        w.set_store(store)
        device.queue.write_buffer(fld.fields[c], 0, f.tobytes())
        device.queue.write_buffer(fld.fields[1 - c], 0, f.tobytes())
        device.queue.write_buffer(fld.light_buf, 0, lgt.tobytes())
        ref_f, ref_store, ref_tot = ref_energy(f.copy(), lgt, cov, store,
                                               w.share16, w.dq32, 2**30)
        res = w.energy_step(c)
        gpu_f = np.frombuffer(host_read(device, fld.fields[c], 4 * F * S),
                              dtype=np.uint32).reshape(F, S)
        gpu_store = w.get_store()
        check('C4-field-c' + str(c), np.array_equal(gpu_f, ref_f), 'field buffer mismatch')
        check('C4-store-c' + str(c), np.array_equal(gpu_store, ref_store), 'store mismatch')
        check('C4-unchan-c' + str(c), np.array_equal(gpu_f[2:], f[2:]), 'channels 2-3 touched')
        for k in ('store', 'captured', 'drip', 'dumped'):
            check('C4-tot-' + k + '-c' + str(c), res[k] == ref_tot[k],
                  str(res) + ' vs ' + str(ref_tot))
        check('C4-ovf-c' + str(c), res['overflow'] == ref_tot['overflow'],
              'overflow flag ' + str(res['overflow']) + ' vs ' + str(ref_tot['overflow']))

def c5():
    # edge values of the rule, standalone.
    device = fg.make_device()
    geom = globe_geom.build_geom(8)
    S = int(geom['S'])
    fld = make_fld(device, S, 4)
    cover0, soil, kq = fr.init_state(1, S)
    F = 4
    worlds = dict()
    for share in (0.5, 1.0):
        p = types.SimpleNamespace(S=S, F=4, seed=1, day_steps=4300,
                                  forest_share=share, forest_spinup=0.0)
        w = fw.ForestWorld(device, p, geom, fld)
        w.reset()
        worlds[share] = w

    def run(sq, f0, f1, L, cover, st, share):
        w = worlds[share]
        f = np.zeros((F, S), dtype=np.uint32)
        lgt = np.zeros(S, dtype=np.uint32)
        cov = np.zeros(S, dtype=np.uint32)
        stt = np.zeros(S, dtype=np.uint32)
        f[0, sq] = f0
        f[1, sq] = f1
        lgt[sq] = L
        cov[sq] = cover
        stt[sq] = st
        w.rig.upload(cov, soil, kq)
        w.set_store(stt)
        device.queue.write_buffer(fld.fields[0], 0, f.tobytes())
        device.queue.write_buffer(fld.fields[1], 0, f.tobytes())
        device.queue.write_buffer(fld.light_buf, 0, lgt.tobytes())
        s16 = round(share * 65536)
        ref_f, ref_store, ref_tot = ref_energy(f, lgt, cov, stt, s16, w.dq32, 2**30)
        res = w.energy_step(0)
        gpu_f = np.frombuffer(host_read(device, fld.fields[0], 4 * F * S),
                              dtype=np.uint32).reshape(F, S)
        gpu_st = w.get_store()
        check('C5-field', np.array_equal(gpu_f, ref_f), 'field mismatch')
        check('C5-store', np.array_equal(gpu_st, ref_store), 'store mismatch')
        for k in ('store', 'captured', 'drip', 'dumped'):
            check('C5-tot-' + k, res[k] == ref_tot[k], str(res) + ' vs ' + str(ref_tot))
        check('C5-ovf', res['overflow'] == ref_tot['overflow'], 'overflow flag mismatch')
        return res, gpu_f, gpu_st

    # cap limited by f0: f0 = 5, huge light, share 1 -> cap 5, f0n = drip = 0.
    res, gf, gs = run(5, 5, 0, 2**24 - 1, 255, 0, 1.0)
    check('C5-f0cap', res['captured'] == 5 and int(gf[0, 5]) == 0 and res['drip'] == 0,
          'captured ' + str(res['captured']) + ' f0n ' + str(int(gf[0, 5])))
    # share 1.0 -> cap == L when f0 >= L.
    res, gf, gs = run(6, 1000, 0, 1000, 255, 0, 1.0)
    check('C5-capL', res['captured'] == 1000 and int(gf[0, 6]) == 0,
          'captured ' + str(res['captured']))
    # dq32 = 249707: st2 = 17200 drips 0; st2 = 17201 drips 1.
    res, gf, gs = run(7, 10**6, 0, 17200, 255, 0, 1.0)
    check('C5-drip0', res['drip'] == 0 and int(gs[7]) == 17200,
          'drip ' + str(res['drip']) + ' st3 ' + str(int(gs[7])))
    res, gf, gs = run(8, 10**6, 0, 17200, 255, 1, 1.0)
    check('C5-drip1', res['drip'] == 1 and int(gs[8]) == 17200,
          'drip ' + str(res['drip']) + ' st3 ' + str(int(gs[8])))
    # V2 overflow via channel 1: cover 0, st = 1000, f1 = 0xFFFFFFF0.
    res, gf, gs = run(9, 7, 0xFFFFFFF0, 12345, 0, 1000, 0.5)
    check('C5-ovfV2', res['overflow'] is True and int(gf[1, 9]) == 984
          and int(gs[9]) == 0 and res['dumped'] == 1000,
          'ovf ' + str(res['overflow']) + ' ch1 ' + str(int(gf[1, 9]))
          + ' store ' + str(int(gs[9])) + ' dumped ' + str(res['dumped']))

def forest_cmp(label, world, n_ticks):
    # SPEC reference: ONE exact call, then compare the arrays.
    cov, soil = world.forest.cover_soil()
    geom = world.geom
    S = int(geom['S'])
    seed = 3
    c0, s0, kq = fr.init_state(seed, S)
    nbr = np.asarray(geom['nbr'], np.int64)
    l16 = fr.light16(geom['centre'])
    rc, rs, _ = fr.run(c0, s0, l16, kq, nbr, seed, 0, n_ticks)
    print(label + ' world cover sum ' + str(int(cov.sum())) + '/' + str(len(cov))
          + ' ref cover sum ' + str(int(rc.sum())) + '/' + str(len(rc)))
    return cov, soil, rc, rs

def c6():
    # after 431 steps (spinup 0) world cover/soil equal the reference after 11 ticks.
    kw = dict(BASE)
    kw['forests'] = 1
    w = gg2.GpuGlobe(gc.GlobeParams(**kw))
    for _ in range(431):
        w.step()
    cov, soil, rc, rs = forest_cmp('C6', w, 11)
    check('C6-cover', np.array_equal(cov, rc), 'cover differs after 11 ticks')
    check('C6-soil', np.array_equal(soil, rs), 'soil differs after 11 ticks')

def c7():
    # spinup 0.5 -> 50 ticks at construction, 51 after 43 more steps.
    kw = dict(BASE)
    kw['forests'] = 1
    kw['forest_spinup'] = 0.5
    w = gg2.GpuGlobe(gc.GlobeParams(**kw))
    cov, soil, rc, rs = forest_cmp('C7-init', w, 50)
    check('C7-init-cover', np.array_equal(cov, rc), 'cover differs after spin-up')
    check('C7-init-soil', np.array_equal(soil, rs), 'soil differs after spin-up')
    check('C7-init-store', int(w.forest.store_total()) == 0, 'store nonzero after spin-up')
    for _ in range(43):
        w.step()
    cov, soil, rc, rs = forest_cmp('C7-43', w, 51)
    check('C7-43-cover', np.array_equal(cov, rc), 'cover differs after 1 more tick')
    check('C7-43-soil', np.array_equal(soil, rs), 'soil differs after 1 more tick')

def c8():
    # own stream (D4): different creatures, identical forest layer after 430 steps.
    kwA = dict(BASE)
    kwA['forests'] = 1
    kwA['taxis_gain'] = 0.5
    kwB = dict(BASE)
    kwB['forests'] = 1
    kwB['n0'] = 500
    kwB['taxis_gain'] = 0.0
    wa = gg2.GpuGlobe(gc.GlobeParams(**kwA))
    wb = gg2.GpuGlobe(gc.GlobeParams(**kwB))
    for _ in range(430):
        wa.step()
        wb.step()
    ca, sa = wa.forest.cover_soil()
    cb, sb = wb.forest.cover_soil()
    check('C8-cover', np.array_equal(ca, cb), 'cover differs between worlds')
    check('C8-soil', np.array_equal(sa, sb), 'soil differs between worlds')

def c9():
    # GPU-only guards and params validation.
    def mk(**over):
        kw = dict(BASE)
        kw.update(over)
        return lambda: gc.GlobeParams(**kw)
    check('C9-forests2', caught(mk(forests=2)) is not None, 'forests=2 did not raise')
    check('C9-share', caught(mk(forest_share=1.5)) is not None, 'forest_share 1.5 did not raise')
    check('C9-spin', caught(mk(forest_spinup=-1)) is not None, 'forest_spinup -1 did not raise')
    e = caught(lambda: gc.CpuGlobe(gc.GlobeParams(**dict(BASE, forests=1))))
    check('C9-cpu', isinstance(e, ValueError), 'CpuGlobe(forests=1) gave ' + repr(e))
    path = os.path.join(HERE, 'test_fc_tmp_save.json')

    def save_it():
        w = gg2.GpuGlobe(gc.GlobeParams(**dict(BASE, forests=1)))
        savegame.save(w, path)

    e = caught(save_it)
    check('C9-save', e is None, 'savegame.save of a forests world raised ' + repr(e) + ' (spec FE-a saves them)')
    if os.path.exists(path):
        os.remove(path)

def c11():
    # store cap smax = 1000, standalone.
    device = fg.make_device()
    geom = globe_geom.build_geom(8)
    S = int(geom['S'])
    fld = make_fld(device, S, 4)
    cover0, soil, kq = fr.init_state(1, S)
    F = 4
    p = types.SimpleNamespace(S=S, F=4, seed=1, day_steps=4300,
                              forest_share=1.0, forest_spinup=0.0, forest_store_max=1000)
    w = fw.ForestWorld(device, p, geom, fld)
    w.reset()
    s16 = 65536
    sq = 7
    expect_cap = {990: 10, 1000: 0, 5000: 0, 0: 500}
    expect_st3 = {990: 1000, 1000: 1000, 5000: 5000, 0: 500}
    for st in (990, 1000, 5000, 0):
        f = np.zeros((F, S), dtype=np.uint32)
        lgt = np.zeros(S, dtype=np.uint32)
        cov = np.zeros(S, dtype=np.uint32)
        stt = np.zeros(S, dtype=np.uint32)
        f[0, sq] = 10**6
        lgt[sq] = 500
        cov[sq] = 255
        stt[sq] = st
        w.rig.upload(cov, soil, kq)
        w.set_store(stt)
        device.queue.write_buffer(fld.fields[0], 0, f.tobytes())
        device.queue.write_buffer(fld.fields[1], 0, f.tobytes())
        device.queue.write_buffer(fld.light_buf, 0, lgt.tobytes())
        ref_f, ref_store, ref_tot = ref_energy(f, lgt, cov, stt, s16, w.dq32, 1000)
        res = w.energy_step(0)
        gpu_f = np.frombuffer(host_read(device, fld.fields[0], 4 * F * S),
                              dtype=np.uint32).reshape(F, S)
        gpu_st = w.get_store()
        check('C11-field-st' + str(st), np.array_equal(gpu_f, ref_f), 'field mismatch')
        check('C11-store-st' + str(st), np.array_equal(gpu_st, ref_store), 'store mismatch')
        check('C11-cap-st' + str(st), res['captured'] == expect_cap[st]
              and res['drip'] == 0 and res['overflow'] is False,
              'captured ' + str(res['captured']) + ' drip ' + str(res['drip']))
        check('C11-st3-st' + str(st), int(gpu_st[sq]) == expect_st3[st],
              'stored ' + str(int(gpu_st[sq])) + ' vs ' + str(expect_st3[st]))
    # bad smax values raise ValueError.
    def make_p(smax):
        return types.SimpleNamespace(S=S, F=4, seed=1, day_steps=4300,
                                     forest_share=0.5, forest_spinup=0.0,
                                     forest_store_max=smax)
    e = caught(lambda: fw.ForestWorld(device, make_p(0), geom, fld))
    check('C11-sm0', isinstance(e, ValueError), 'smax 0 gave ' + repr(e))
    e = caught(lambda: fw.ForestWorld(device, make_p(2**31 + 1), geom, fld))
    check('C11-smax', isinstance(e, ValueError), 'smax 2**31+1 gave ' + repr(e))
    e = caught(lambda: gc.GlobeParams(**dict(BASE, forest_store_max=0)))
    check('C11-gp', e is not None, 'GlobeParams(forest_store_max=0) did not raise')

def c12():
    # world-level overflow: the world flag must include the forest pass overflow.
    w = gg2.GpuGlobe(gc.GlobeParams(**dict(BASE, sun_total=100.0, forests=1)))
    cov, soil = w.forest.cover_soil()
    sq = int(np.flatnonzero(cov == 0)[0])
    store = np.zeros(w.forest.S, np.uint32)
    store[sq] = 1000
    w.forest.set_store(store)
    f = w.get_field().copy()
    shape = f.shape
    f = f.reshape(4, -1)
    f[1, sq] = 0xFFFFFFF0
    w.set_field(f.reshape(shape))
    L = w.step()
    check('C12-forest-ovf', L['forest']['overflow'] is True,
          'forest overflow flag not set: ' + str(L))
    check('C12-world-ovf', L['overflow'] is True,
          'world overflow flag not set: ' + str(L))

def probe_readback():
    # Try every plausible readback strategy on a tiny buffer and report.
    dev = fg.make_device()
    usage = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST
    buf = dev.create_buffer(size=64, usage=usage)
    dev.queue.write_buffer(buf, 0, np.arange(16, dtype=np.uint32).tobytes())
    d = _queue_read(dev, buf, 64)
    print('probe: direct queue_read: ' + repr(d))
    if d is not None:
        return
    d = _mapped_read(buf, 64)
    print('probe: direct mapped: ' + repr(d))
    if d is not None:
        return
    st = dev.create_buffer(size=64, usage=wgpu.BufferUsage.COPY_DST | wgpu.BufferUsage.COPY_SRC)
    try:
        ce = dev.create_command_encoder()
        ce.copy_buffer_to_buffer(buf, 0, st, 0, 64)
        cb = ce.finish()
        dev.queue.submit([cb])
        try:
            dev.queue.on_submitted_work_done_sync()
        except Exception:
            pass
        d = _mapped_read(st, 64)
        print('probe: staged mapped: ' + repr(d))
        if d is not None:
            return
    except Exception as e:
        print('probe: staged path ERR ' + repr(e))
    print('probe: FAILED')

def main():
    try:
        probe_readback()
    except Exception:
        traceback.print_exc()
    try:
        c1()
        c2()
        c3()
        c4()
        c5()
        c6()
        c7()
        c8()
        c9()
        c11()
        c12()
    except Exception as e:
        traceback.print_exc()
        fail('EXCEPTION', e)
    if FAILS:
        print('FC PROOF FAILED: ' + ', '.join(FAILS[:8]))
        sys.exit(1)
    print('FC PROOF OK')

if __name__ == '__main__':
    main()
