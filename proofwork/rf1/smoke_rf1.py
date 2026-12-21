# smoke_rf1.py - Claude, 12/12: the CODE job's check for spec RF1 (NOT the proof). Run from gpu/:
#   python -B ../proofwork/rf1/smoke_rf1.py  -> RF1 SMOKE OK
import csv, os, shutil, sys, tempfile
sys.path.insert(0, os.getcwd())
import globe_cpu as gc
import savegame
import baseline_run as br

p = gc.GlobeParams(N=16, F=4, n0=300, capacity=60000, seed=5, sun_total=600.0, brains=1, brain_H=16)
d = tempfile.mkdtemp(prefix='kin_rf1_')
try:
    br.run(savegame.make('gpu', p), 50, os.path.join(d, 'log.csv'), os.path.join(d, 'saves'), 25, 1000, quiet=True)
    path = os.path.join(d, 'eaten.csv')
    if not os.path.exists(path):
        print('FAIL eaten.csv not written next to log.csv'); sys.exit(1)
    rows = list(csv.reader(open(path, newline='')))
    w = savegame.make('gpu', p); sums = []; e = 0
    for t in range(1, 51):
        e += int(w.step()['absorbed'])
        if t % 25 == 0:
            sums.append([str(t), str(int((w.get_parts()[gc.ROW_ALIVE] == 1).sum())), '25', str(e)]); e = 0
    want = [['t', 'n_alive', 'steps', 'eaten_q']] + sums
    if rows != want:
        print('FAIL eaten.csv', rows, 'want', want); sys.exit(1)
    log = list(csv.reader(open(os.path.join(d, 'log.csv'), newline='')))
    if log[0] != br.columns(4, 1):
        print('FAIL log.csv header changed'); sys.exit(1)
finally:
    shutil.rmtree(d, ignore_errors=True)
r = os.popen(sys.executable + ' -B baseline_run.py --selftest').read().strip().splitlines()
if not r or not r[-1].startswith('BASELINE SELFTEST OK'):
    print('FAIL baseline selftest:', r[-1:] if r else 'no output'); sys.exit(1)
print('RF1 SMOKE OK')
