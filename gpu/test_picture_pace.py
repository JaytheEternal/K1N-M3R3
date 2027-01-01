# test_picture_pace.py -- pictures on time: stand-in steps and pictures that take
# real time (busy waiting), run through tick() and rest() as the worker runs them.
# No window, no graphics card. Run: python -B test_picture_pace.py -> PICTURE PACE OK
import time
import types

import viewer

BAD = []


def check(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


def busy(seconds):
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        pass


def run(seconds=2.0, paused=False, rate_cap=10, pic_rate=60, step_s=0.012, picture_s=0.011):
    """A stand-in viewer run for `seconds`: (pictures a second, steps a second,
    share of the time spent stepping)."""
    v = viewer.Viewer.__new__(viewer.Viewer)
    v.paused, v.was_paused = paused, paused
    v.rate_cap, v.next_step_t = rate_cap, 0.0
    v.hidden = v.minimized = False
    v.draw_now, v.pic_rate = True, pic_rate
    v.pic_t, v.pic_d = 0.0, 0.0
    v.pic_t0, v.pic_n, v.last_pps = None, 0, 0.0
    v.rate_t0, v.rate_n, v.last_sps = None, 0, 0.0
    v.SAMPLES = []
    counts = {"steps": 0, "pictures": 0, "step_time": 0.0}

    def step():
        t0 = time.perf_counter()
        busy(step_s)
        counts["steps"] += 1
        counts["step_time"] += time.perf_counter() - t0
        return {"t": counts["steps"]}
    v.world = types.SimpleNamespace(step=step, t=0)
    v.append_ledger = lambda ledger: None
    v.make_click_copy = lambda: None

    def render():
        busy(picture_s)
        return types.SimpleNamespace(info={})
    v.render_frame = render
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < seconds:
        if v.tick() is not None:
            counts["pictures"] += 1
        pause = v.rest()
        if pause > 0:
            time.sleep(pause)
    took = time.perf_counter() - t0
    return counts["pictures"] / took, counts["steps"] / took, counts["step_time"] / took


def main():
    fps, sps, _ = run(paused=True)
    check("paused: 58 to 61 pictures a second", 58 <= fps <= 61, "%.1f fps" % fps)

    fps, sps, _ = run(rate_cap=10)
    check("10 steps a second: at least 57 pictures a second", fps >= 57, "%.1f fps" % fps)
    check("10 steps a second: steps exact", abs(sps - 10) <= 1, "%.1f steps/s" % sps)

    fps, sps, share = run(rate_cap=None, step_s=0.010)
    check("full speed: at least 45 % of the time for steps", share >= 0.45,
          "%.0f %% stepping, %.1f fps, %.1f steps/s" % (100 * share, fps, sps))

    fps, sps, _ = run(paused=True, pic_rate=30)
    check("pic_rate 30: 29 to 31 pictures a second", 29 <= fps <= 31, "%.1f fps" % fps)

    print("PICTURE PACE OK" if not BAD else "PICTURE PACE FAIL %s" % BAD)
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
