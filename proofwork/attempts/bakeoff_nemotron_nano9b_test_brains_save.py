import numpy as np
from brain import Brain, savegame, gc
from tempfile import TemporaryDirectory

# Test setup
p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=6000.0, brains=1, brain_H=16)
w = savegame.make('cpu', p)

# Test 1: pack/unpack round trip
brain.ROWS_CHUNK = 1000
rows = [0, 1, 5] + [np.random.randint(0, 1000) for _ in range(2500)]
W = brain.CpuBrains(16, capacity=60000, seed=5).get_state()[0]
packed = brain.pack_rows(W[rows])
unpacked, order = brain.unpack_rows(packed, len(rows), 16)
assert len(packed) < len(W) * 0.25, 'Data too large'
assert np.array_equal(unpacked, W[order]), 'Unpack mismatch'
sorted_order = sorted(order)
assert sorted_order == list(range(len(rows))), 'Order mismatch'
print('PASS 1')

# Test 2: damaged data
for i in [0, len(packed)//2, len(packed)//2 + 1]:
    corrupted = packed[:i] + b'￿' + packed[i+1:]
    try:
        brain.unpack_rows(corrupted, len(rows), 16)
        print(f'FAIL 2: {i} byte corruption didn\"t fail')
        exit(1)
    except ValueError:
        print('PASS 2')

# Test 3: GPU vs CPU
p_gpu = p.copy()
p_gpu.brains = 1
w_gpu = savegame.make('gpu', p_gpu)
w_cpu = savegame.make('cpu', p)
slots = list(range(w_gpu.get_parts().shape[0]))
np.random.shuffle(slots)

for cls in [Brain.GpuBrains, Brain.CpuBrains]:
    b = cls(16, capacity=900, seed=5, per=300)
    b.randomize(slots, key=5)
    g_rows = b.get_rows(slots)
    g_state = b.get_state()
    assert np.array_equal(g_rows, g_state[0][slots]), 'Get_rows mismatch'
    assert np.array_equal(g_state[1][slots], b.get_state()[1][slots]), 'HS mismatch'
    save_path = TemporaryDirectory().name + '/save.kin'
    savegame.save(w_gpu if cls == Brain.GpuBrains else w_cpu, save_path)
    loaded = savegame.load(save_path, 'gpu' if cls == Brain.GpuBrains else 'cpu')
    w2, hist = loaded
    assert w2.t == w_gpu.t if cls == Brain.GpuBrains else w_cpu.t, 'Step mismatch'
    assert np.array_equal(w2.get_parts(), w_gpu.get_parts() if cls == Brain.GpuBrains else w_cpu.get_parts()), 'Parts mismatch'
    assert np.array_equal(w2.get_field(), w_gpu.get_field() if cls == Brain.GpuBrains else w_cpu.get_field()), 'Field mismatch'
    assert np.array_equal(w2.brains[slots], g_rows), 'BSlots mismatch'
    print('PASS 3')

# Test 4: Brains-off save
p.brains = 0
w = savegame.make('cpu', p)
for _ in range(5): w.step()
savegame.save(w, 'save_no_brains.kin')
loaded = savegame.load('save_no_brains.kin', 'cpu')
assert loaded[0].brains == 0, 'Brain data present'
assert loaded[1]['format'] == 1, 'Wrong format'
print('PASS 4')

# Test 5: Exact continue
w_a = savegame.make('cpu', p)
for _ in range(40): w_a.step()
w_b = savegame.make('cpu', p)
for _ in range(10): w_b.step()
savegame.save(w_b, 'save_continue.kin')
loaded = savegame.load('save_continue.kin', 'cpu')
w2, hist = loaded
assert w2.t == 10, 'Step count mismatch'
assert np.array_equal(w2.get_parts(), w_a.get_parts()[10:]), 'Parts mismatch'
assert len(w2.get_field()) < w_a.capacity, 'World full'
loaded = savegame.load('save_continue.kin', 'gpu')
w2g, hist = loaded
assert np.array_equal(w2.get_rows([i for i in range(len(slots))]), w2g.get_rows([i for i in range(len(slots))])), 'GPU/CPU row mismatch'
print('PASS 5')

# Test 6: Refusals
a = np.load('save_continue.kin', mmap_mode='r')
d = dict(a)
d['format'] = 1
d['bslots'] = []
d['bmem'] = []
try:
    np.savez_compressed('bad.save', **d)
except ValueError:
    print('PASS 6a')
except:
    print(f'FAIL 6a: {e}')
exit(1)
ad['bslots'] = d['bslots'][:-1]
ad['bmem'] = d['bmem'][:-1]
try:
    np.savez_compressed('bad.save', **d)
except ValueError:
    print('PASS 6b')
except:
    print(f'FAIL 6b: {e}')
exit(1)
print('BRAINS SAVE OK')
