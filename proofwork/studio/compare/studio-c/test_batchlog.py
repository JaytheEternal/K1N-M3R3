from batchlog import summary
T = ("JOB a-1 DONE exit 0\r\n"
     "Local agent 'a-1' finished: exit 0, watcher ok, 507 s, turns 31, tool errors 8. Result: x.json\r\n"
     "BATCH DONE 1 steps, 0 review failures\r\n")
assert summary(T) == dict(jobs=[('a-1', 0)], seconds={'a-1': 507}, stopped=None, ok=True)
assert summary("BATCH STOP at step 2: exit 3")['stopped'] == 'exit 3'
print('LOG OK')
