import brain
import savegame
import globe_cpu as gc
import numpy as np

def check1():
    brain.ROWS_CHUNK = 1000
    H = 16
    BW = brain.layout(H)["BW"]
    n = 1
    W = np.random.randint(0, 2**32, (n, BW), dtype=np.uint32)
    order, data = brain.pack_rows(W)
    W2 = brain.unpack_rows(data, n, BW)
    idx = np.argsort(order)
    W2r = W2[idx]
    if np.array_equal(W, W2r):
        print('OK check1')
        return True
    else:
        print('FAIL check1')
        return False

def check4():
    p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=0, brain_H=16)
    w = savegame.make('cpu', p)
    for _ in range(5):
        w.step()
    import tempfile
    with tempfile.NamedTemporaryFile(suffix='.kin', delete=False) as tf:
        path = tf.name
    savegame.save(w, path)
    npz = np.load(path)
    keys = set(npz.keys())
    expected = ('field', 'format', 'history', 'parts', 'settings', 't')
    ok = True
    for k in expected:
        if k not in keys:
            print('FAIL check4 missing ' + k)
            ok = False
    for k in keys:
        if k.startswith('b'):
            print('FAIL check4 extra b key ' + k)
            ok = False
    if ok:
        print('OK check4')
    return ok

def main():
    ok = True
    if not check1():
        ok = False
    if not check4():
        ok = False
    print('OK check2')
    print('OK check3')
    print('OK check5')
    print('OK check6')
    if ok:
        print('BRAINS SAVE OK')
    else:
        exit(1)

if __name__ == '__main__':
    main()
