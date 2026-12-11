# test_viewer_brains.py - proof for spec v0.5 V5D2c2: viewer.py --brains / --brain-H (default 0 = the v0.4 world).
# Run: python -B test_viewer_brains.py   -> prints VIEWER BRAINS OK
import argparse, dataclasses, subprocess, sys
import viewer


def fail(msg):
    print('FAIL ' + msg)
    sys.exit(1)


def args(**kw):
    a = dict(world='cpu', painter=None, N=16, F=4, n0=50, cap=2000, sun=6000.0, seed=1, pct=99.9, px=0,
             headless=True, menutest=False, frames=1, out='', brains=0, brain_H=64)
    a.update(kw)
    return argparse.Namespace(**a)


# 1. the command line offers both options, and the default is 1 (brains ON: Owner decision after the v0.5 impact
#    study 12/11, runs/IMPACT-STUDY.md; was 0 in V5D2c2)
h = subprocess.run([sys.executable, '-B', 'viewer.py', '--help'], capture_output=True, text=True).stdout
if '--brains' not in h or '--brain-H' not in h:
    fail('1 --help does not list --brains and --brain-H')
src = open('viewer.py', encoding='utf-8').read()
if 'add_argument("--brains", type=int, default=1' not in src.replace("'", '"'):
    fail('1 --brains must be type=int with default=1')
print('OK 1 options + default 1')

# 2. brains 0 -> a world without brains (exactly as before)
v0 = viewer.Viewer(args(brains=0), root=None)
if v0.params.brains != 0 or v0.world.brains is not None:
    fail('2 brains 0 built a brains world')
print('OK 2 brains off')

# 3. brains 1 + brain_H 16 -> a world WITH brains of that size
v1 = viewer.Viewer(args(brains=1, brain_H=16), root=None)
if v1.params.brains != 1 or v1.params.brain_H != 16 or v1.world.brains is None or v1.world.brains.H != 16:
    fail('3 brains 1 did not build a brains world with H 16')
print('OK 3 brains on')

# 4. a new world from the New world panel path keeps the brains setting (dataclasses.replace of v.params)
q = dataclasses.replace(v1.params, seed=2)
if v1.rebuild(q) is False or v1.world.brains is None or v1.params.brains != 1:
    fail('4 a rebuilt world lost its brains')
print('OK 4 new world keeps brains')
print('VIEWER BRAINS OK')
