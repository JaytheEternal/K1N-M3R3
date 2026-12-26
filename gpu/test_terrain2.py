import os
import sys
import tempfile
import kin_tmp; kin_tmp.use()
import json
import numpy as np
import globe_cpu as gc
import globe_gpu
import terrain
import savegame
import tr1_world

CARRY16 = 32768


def make_world(terr, carry16=CARRY16):
    p = tr1_world.params()
    w = globe_gpu.GpuGlobe(p)
    if terr is not None:
        w.set_terrain(terr, carry16)
    return w


def geom_and_K():
    base = globe_gpu.GpuGlobe(tr1_world.params())
    return base.geom, base.K


def run_steps(w, n):
    last = None
    for _ in range(n):
        r = w.step()
        if r['error'] != 0:
            raise AssertionError('error not zero')
        if r['overflow']:
            raise AssertionError('overflow')
        last = r
    return last


def read_tree_light(w):
    buf = w.device.queue.read_buffer(w.forest.rig.light)
    return np.array(np.frombuffer(buf, dtype=np.uint32), dtype=np.uint32)


def test6():
    p = tr1_world.params()
    geom, K = geom_and_K()
    terr = terrain.build(p, geom, K)
    w = make_world(terr)
    low = terr['kind'] == 1
    land = terr['kind'] == 0
    if not np.any(low):
        raise AssertionError('no lowland squares')
    if not np.any(land):
        raise AssertionError('no land squares')
    n_low = int(np.count_nonzero(low))
    n_land = int(np.count_nonzero(land))
    for i in range(1, 2001):
        r = w.step()
        if r['error'] != 0:
            raise AssertionError('error not zero at step ' + str(i))
        if r['overflow']:
            raise AssertionError('overflow at step ' + str(i))
        if i in (1, 1000, 2000):
            got = w.light()
            if np.any(got[low] != 0):
                raise AssertionError('light on lowland at step ' + str(i))
            tree_light = read_tree_light(w)
            if np.any(tree_light[low] != 0):
                raise AssertionError('tree light on lowland at step ' + str(i))
            light16 = np.asarray(w.forest.light16, dtype=np.uint32)
            if not np.array_equal(tree_light[land], light16[land]):
                raise AssertionError('tree light differs from light16 on land at step ' + str(i))
    return (n_low, n_land, 2000)


def run_part(n, fn):
    try:
        nums = fn()
    except Exception as exc:
        print('FAIL', n, exc)
        return False
    print('OK', n, nums)
    return True


def _placeholder():
    pass


def test7():
    p = tr1_world.params()
    geom, K = geom_and_K()
    terr = terrain.build(p, geom, K, regions=True)
    w = make_world(terr)
    run_steps(w, 300)
    before = np.array(w.get_field(), dtype=np.uint32)
    w.forest.energy_step(w.fld.cur)
    after = np.array(w.get_field(), dtype=np.uint32)
    split = terr['split']
    mask0 = split == 0
    mask_full = split == 65536
    if not np.any(mask0):
        raise AssertionError('no split 0 squares')
    if not np.any(mask_full):
        raise AssertionError('no split 65536 squares')
    if not np.array_equal(before[2][mask0], after[2][mask0]):
        raise AssertionError('channel 2 changed on split 0 squares')
    if not np.array_equal(before[0][mask_full], after[0][mask_full]):
        raise AssertionError('channel 0 changed on split 65536 squares')
    store = np.asarray(w.forest.get_store(), dtype=np.uint32)
    n0 = int(np.count_nonzero(store[mask0] > 0))
    nfull = int(np.count_nonzero(store[mask_full] > 0))
    if n0 == 0:
        raise AssertionError('no forest square with store above 0 on split 0 squares')
    if nfull == 0:
        raise AssertionError('no forest square with store above 0 on split 65536 squares')
    return (int(np.count_nonzero(mask0)), int(np.count_nonzero(mask_full)), n0, nfull)


def test8():
    p = tr1_world.params()
    geom, K = geom_and_K()
    terr_real = terrain.build(p, geom, K)
    terr_sham = terrain.build(p, geom, K, sham=True)
    w_real = make_world(terr_real)
    w_sham = make_world(terr_sham)
    r_real = w_real.step()
    r_sham = w_sham.step()
    if r_real['error'] != 0 or r_sham['error'] != 0:
        raise AssertionError('error not zero on first step')
    if r_real['overflow'] or r_sham['overflow']:
        raise AssertionError('overflow on first step')
    if r_real['sent1'] != r_sham['sent1']:
        raise AssertionError('sent1 differs on first step')
    if r_real['sent3'] != r_sham['sent3']:
        raise AssertionError('sent3 differs on first step')
    first_sent1 = r_real['sent1']
    first_sent3 = r_real['sent3']
    r_real = w_real.step()
    r_sham = w_sham.step()
    if r_real['error'] != 0 or r_sham['error'] != 0:
        raise AssertionError('error not zero on second step')
    f_real = np.array(w_real.get_field(), dtype=np.uint32)
    f_sham = np.array(w_sham.get_field(), dtype=np.uint32)
    if np.array_equal(f_real, f_sham):
        raise AssertionError('fields identical after second step')
    ndiff = int(np.count_nonzero(f_real != f_sham))
    return (first_sent1, first_sent3, ndiff)


def test9():
    p = tr1_world.params()
    geom, K = geom_and_K()
    terr = terrain.build(p, geom, K)
    w_ref = make_world(terr)
    run_steps(w_ref, 200)
    digest_ref = tr1_world.digest(tr1_world.snapshot(w_ref))
    pools_ref = (int(w_ref.pool1), int(w_ref.pool3))
    w = make_world(terr)
    run_steps(w, 100)
    pool_sum_at_save = int(w.pool1) + int(w.pool3)
    if pool_sum_at_save <= 0:
        raise AssertionError('pool1 plus pool3 not above 0 at save')
    fd, path = tempfile.mkstemp(prefix='terrain2_', suffix='.save')
    os.close(fd)
    try:
        savegame.save(w, path)
        w_loaded = savegame.load(path)[0]
        run_steps(w_loaded, 100)
        digest_loaded = tr1_world.digest(tr1_world.snapshot(w_loaded))
        pools_loaded = (int(w_loaded.pool1), int(w_loaded.pool3))
    finally:
        if os.path.exists(path):
            os.remove(path)
    if digest_loaded != digest_ref:
        raise AssertionError('digest differs after save and load')
    if pools_loaded != pools_ref:
        raise AssertionError('pools differ after save and load')
    return (pool_sum_at_save, pools_ref[0], pools_ref[1])


def main():
    ok = True
    if not run_part(6, test6):
        ok = False
    if not run_part(7, test7):
        ok = False
    if not run_part(8, test8):
        ok = False
    if not run_part(9, test9):
        ok = False
    if not ok:
        sys.exit(1)
    print('TERRAIN2 OK')


if __name__ == '__main__':
    main()
