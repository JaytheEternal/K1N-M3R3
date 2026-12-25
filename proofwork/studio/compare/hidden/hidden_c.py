import sys
sys.path.insert(0, sys.argv[1])
from batchlog import summary
bad = []
def t(name, text, **w):
    try: g = summary(text)
    except Exception as e: g = type(e).__name__
    if g != w: bad.append((name, g))
L = "Local agent '%s' finished: exit %s, watcher %s, %d s, turns 3, tool errors 0. Result: D:\\x y.json"
t('empty', '', jobs=[], seconds={}, stopped=None, ok=False)
t('neg', '  JOB b DONE exit -1  \r\nBATCH DONE 1 steps', jobs=[('b', -1)], seconds={}, stopped=None, ok=False)
t('middle', 'SAID JOB b DONE exit 3\nx BATCH STOP at step 1: no\nThe BATCH DONE\n BATCH DONE 0', jobs=[], seconds={}, stopped=None, ok=True)
t('sum', L % ('a', 0, 'ok', 5) + '\n' + L % ('a', -7, 'stalled', 6), jobs=[], seconds={'a': 11}, stopped=None, ok=False)
t('first', 'BATCH STOP at step 12: gate: no OK\nBATCH STOP at step 3: b\nBATCH DONE 1', jobs=[], seconds={}, stopped='gate: no OK', ok=False)
t('two', 'JOB a DONE exit 0\nJOB a DONE exit 5\nBATCH DONE 2', jobs=[('a', 0), ('a', 5)], seconds={}, stopped=None, ok=False)
t('trail', 'JOB a DONE exit 0 extra\nJOB a b DONE exit 0\nBATCH DONE 2', jobs=[], seconds={}, stopped=None, ok=True)
print('HIDDEN C', bad or 'OK')
