"""Where a step's time goes: each pass alone, 20 times, on a real world (the world is spoiled afterwards).
Run: python -B proofwork/step_profile.py <world.npz>"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
import numpy as np
import bp_detect as bd, globe_cpu as gc
w = bd.load(sys.argv[1])
for _ in range(20): w.step()
q = w.device.queue
def sync(): q.read_buffer(w.ptot_buf)
def timed(f, k=20):
    best = 9e9
    for _ in range(3):
        sync(); t = time.perf_counter()
        enc = w.device.create_command_encoder(); cp = enc.begin_compute_pass()
        for _ in range(k): f(cp)
        cp.end(); q.submit([enc.finish()]); sync()
        best = min(best, time.perf_counter() - t)
    return 1000 * best / k
bg = w.bg[w.fld.cur]
def pas(name, one=False):
    def f(cp):
        cp.set_pipeline(w.pipe[name]); cp.set_bind_group(0, bg)
        cp.dispatch_workgroups(1, 1, 1) if one else cp.dispatch_workgroups(w.pgx, w.pgy, 1)
    return f
n = w.n_alive(); print("alive", n, "cap", w.p.capacity)
H = w.brains.get_sizes(np.arange(0, w.p.capacity, 1)); al = w.get_parts()[gc.ROW_ALIVE] == 1
print("brain width: living mean %.1f, empty mean %.1f, empty zero %.2f" % (H[al].mean(), H[~al].mean(), (H[~al] == 0).mean()))
print("empty submit   %.3f ms" % timed(lambda cp: None, 1))
for nm in ("b_senses", "sl_local", "sl_scatter", "p_crowd", "s_local", "sum_parts"): print("%-14s %.3f ms" % (nm, timed(pas(nm))))
w.brains.prepare_think_all(); print("think every    %.3f ms" % timed(w.brains.think_all_pass, 5))
for nm, one in (("sl_local", 0), ("sl_blocks", 1), ("sl_scatter", 0)):
    enc = w.device.create_command_encoder(); cp = enc.begin_compute_pass(); pas(nm, one)(cp); cp.end(); q.submit([enc.finish()])
w.brains.prepare_think_all(n); print("think living   %.3f ms" % timed(w.brains.think_all_pass, 5))
for nm in ("p_demand", "p_grant", "p_apply", "p_write", "p_move_death", "s_scatter", "s_birth"): print("%-14s %.3f ms" % (nm, timed(pas(nm), 5)))
t = time.perf_counter()
for _ in range(20): w.fld.step(w.t, w.K, 0, 0)
sync(); print("field step     %.3f ms" % (50 * (time.perf_counter() - t)))
if w.forest is not None:
    t = time.perf_counter()
    for _ in range(20): w.forest.read_totals()
    print("forest read    %.3f ms" % (50 * (time.perf_counter() - t)))
