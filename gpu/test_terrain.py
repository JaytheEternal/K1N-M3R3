import json
import sys
import numpy as np
import globe_cpu as gc
import globe_gpu
import terrain
import savegame
import tr1_world


def load_ref():
    fh = open('ref_tr1.json')
    try:
        data = json.load(fh)
    finally:
        fh.close()
    return data


def strip_new(rep):
    out = {}
    for k, v in rep.items():
        if k not in ('sent1', 'sent3', 'pool1', 'pool3'):
            out[k] = v
    return out


def find_decay(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if 'decay' in str(k).lower() and isinstance(v, (int, np.integer)):
                return int(v)
        for v in obj.values():
            got = find_decay(v)
            if got is not None:
                return got
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            got = find_decay(v)
            if got is not None:
                return got
    return None


def check_step(r):
    if int(r['error']) != 0:
        raise AssertionError('error not zero')
    if r['overflow']:
        raise AssertionError('overflow true')


def part1():
    ref = load_ref()
    p = tr1_world.params()
    w = globe_gpu.GpuGlobe(p)
    reports = []
    last_r = None
    for i in range(60):
        r = w.step()
        check_step(r)
        for key in ('sent1', 'sent3', 'pool1', 'pool3'):
            if key in r:
                raise AssertionError('new key present in OFF world')
        reports.append(tr1_world.report(r))
        last_r = r
    digest = tr1_world.digest(tr1_world.snapshot(w))
    if reports != ref['steps']:
        raise AssertionError('OFF steps differ from ref')
    if digest != ref['digest']:
        raise AssertionError('OFF digest differs from ref')
    print('OK 1 OFF steps', len(reports), 'n_alive', int(last_r['n_alive']), 'sun_in', int(last_r['sun_in']), 'digest_match', True)


def part2():
    ref = load_ref()
    p = tr1_world.params()
    w = globe_gpu.GpuGlobe(p)
    w.set_terrain(terrain.flat(p), 0)
    reports = []
    last_r = None
    for i in range(60):
        r = w.step()
        check_step(r)
        if int(w.pool1) != 0 or int(w.pool3) != 0:
            raise AssertionError('flat pools not zero')
        if 'pool1' in r and int(r['pool1']) != 0:
            raise AssertionError('flat report pool1 not zero')
        if 'pool3' in r and int(r['pool3']) != 0:
            raise AssertionError('flat report pool3 not zero')
        reports.append(strip_new(tr1_world.report(r)))
        last_r = r
    digest = tr1_world.digest(tr1_world.snapshot(w))
    if reports != ref['steps']:
        raise AssertionError('FLAT reports differ from ref')
    if digest != ref['digest']:
        raise AssertionError('FLAT digest differs from ref')
    print('OK 2 FLAT steps', len(reports), 'n_alive', int(last_r['n_alive']), 'pool1', int(w.pool1), 'pool3', int(w.pool3), 'digest_match', True)


def part3():
    arms = []
    for name in ('real', 'sham', 'regions'):
        p = tr1_world.params()
        w = globe_gpu.GpuGlobe(p)
        if name == 'real':
            terr = terrain.build(p, w.geom, w.K)
        elif name == 'sham':
            terr = terrain.build(p, w.geom, w.K, sham=True)
        else:
            terr = terrain.build(p, w.geom, w.K, regions=True)
        w.set_terrain(terr, 32768)
        r = None
        for i in range(500):
            r = w.step()
            check_step(r)
        if int(w.pool1) <= 0 or int(w.pool3) <= 0:
            raise AssertionError('ledger pools not above zero at end')
        arms.append((name, int(w.pool1), int(w.pool3), int(r['n_alive']), int(r['sent1']), int(r['sent3'])))
    print('OK 3 LEDGER arms', arms)


def part4():
    p = tr1_world.params()
    w = globe_gpu.GpuGlobe(p)
    terr = terrain.build(p, w.geom, w.K, regions=True)
    w.set_terrain(terr, 32768)
    for i in range(100):
        r = w.step()
        if int(r['error']) != 0 or r['overflow']:
            print('part4 warmup bad step', i, r)
            raise AssertionError('warmup error or overflow')
    parts = w.get_parts()
    parts[gc.ROW_ALIVE, :] = 0
    parts[gc.ROW_E, :] = 0
    w.set_parts(parts)
    n_sink = int(terr['n_sink'])
    if n_sink <= 0:
        raise AssertionError('n_sink not positive')
    pool1_before = 1000003 + 3 * n_sink
    pool3_before = 2000003 + 3 * n_sink
    w.pool1 = pool1_before
    w.pool3 = pool3_before
    add1 = pool1_before // n_sink
    add3 = pool3_before // n_sink
    rem1 = pool1_before - add1 * n_sink
    rem3 = pool3_before - add3 * n_sink
    f0 = w.get_field()
    f0_total = int(np.sum(f0, dtype=np.uint64))
    store_before = int(np.sum(w.forest.get_store(), dtype=np.uint64))
    t_before = w.t
    sunlight = np.asarray(gc.sun_light(p, w.geom, w.K, gc.sun_vector(p, t_before)), dtype=np.uint64)
    light_map = np.asarray(terr['light'], dtype=np.uint64)
    expected = (sunlight * light_map) >> np.uint64(16)
    if int(np.max(expected)) > 4294967295:
        raise AssertionError('expected light above uint32')
    sun_in_expected = int(np.sum(expected, dtype=np.uint64))
    r = w.step()
    if r['overflow']:
        raise AssertionError('final overflow true')
    if int(r['n_alive']) != 0:
        raise AssertionError('creatures still alive after kill')
    if int(r['written']) != 0:
        raise AssertionError('waste written with no creatures')
    if int(r['sun_in']) != sun_in_expected:
        raise AssertionError('sun_in differs from sum of light')
    if int(w.pool1) != rem1 or int(w.pool3) != rem3:
        raise AssertionError('pool remainder mismatch')
    if 'pool1' in r and int(r['pool1']) != rem1:
        raise AssertionError('report pool1 remainder mismatch')
    if 'pool3' in r and int(r['pool3']) != rem3:
        raise AssertionError('report pool3 remainder mismatch')
    got_light = np.asarray(w.light(), dtype=np.uint32)
    if not np.array_equal(got_light, expected.astype(np.uint32)):
        raise AssertionError('w.light differs from sunlight times terr light')
    f_after_total = int(np.sum(w.get_field(), dtype=np.uint64))
    store_after = int(np.sum(w.forest.get_store(), dtype=np.uint64))
    decay_out = find_decay(r)
    if decay_out is None:
        keys = list(r.keys())
        forest_keys = []
        if isinstance(r.get('forest'), dict):
            forest_keys = list(r['forest'].keys())
        raise AssertionError('decay_out not found keys ' + str(keys) + ' forest ' + str(forest_keys))
    lhs = f_after_total + decay_out + (store_after - store_before)
    rhs = f0_total + sun_in_expected + add1 * n_sink + add3 * n_sink
    if lhs != rhs:
        raise AssertionError('one-step ledger mismatch lhs rhs')
    print('OK 4 ONE STEP sun_in', sun_in_expected, 'add1', add1, 'add3', add3, 'decay_out', decay_out, 'f0', f0_total, 'f_after', f_after_total, 'store_delta', store_after - store_before, 'rem1', rem1, 'rem3', rem3)


def part5():
    def run_diet(target):
        p = tr1_world.params()
        w = globe_gpu.GpuGlobe(p)
        terr = terrain.build(p, w.geom, w.K)
        w.set_terrain(terr, 32768)
        for i in range(50):
            r0 = w.step()
            check_step(r0)
        parts = w.get_parts()
        alive = parts[gc.ROW_ALIVE] != 0
        if not np.any(alive):
            raise AssertionError('no living creatures to retune diet')
        for c in range(4):
            value = 65536 if c == target else 0
            parts[gc.ROW_A + c, alive] = value
        w.set_parts(parts)
        r = w.step()
        check_step(r)
        return r

    r0 = run_diet(0)
    if not int(r0['sent1']) > 0 or int(r0['sent3']) != 0:
        raise AssertionError('pure ch0 diet sent wrong')
    written = int(r0['written'])
    n_alive = int(r0['n_alive'])
    sent1 = int(r0['sent1'])
    if not (written // 2 - n_alive <= sent1 <= written // 2):
        raise AssertionError('pure ch0 sent1 outside half bound')
    r2 = run_diet(2)
    if not int(r2['sent3']) > 0 or int(r2['sent1']) != 0:
        raise AssertionError('pure ch2 diet sent wrong')
    r1 = run_diet(1)
    if int(r1['sent1']) != 0 or int(r1['sent3']) != 0:
        raise AssertionError('pure ch1 diet sent not zero')
    r3 = run_diet(3)
    if int(r3['sent1']) != 0 or int(r3['sent3']) != 0:
        raise AssertionError('pure ch3 diet sent not zero')
    print('OK 5 WASTE ch0 sent1', int(r0['sent1']), 'written', written, 'n_alive', n_alive, 'ch2 sent3', int(r2['sent3']), 'ch1', int(r1['sent1']), int(r1['sent3']), 'ch3', int(r3['sent1']), int(r3['sent3']))


def main():
    failures = []
    for num, fn in ((1, part1), (2, part2), (3, part3), (4, part4), (5, part5)):
        try:
            fn()
        except Exception as exc:
            print('FAIL', num, type(exc).__name__, exc)
            failures.append(num)
    if failures:
        print('FAILED parts', failures)
        sys.exit(1)
    print('TERRAIN OK')


if __name__ == '__main__':
    main()
