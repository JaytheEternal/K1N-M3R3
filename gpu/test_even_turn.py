# test_even_turn.py -- with auto-rotate on, the ground in the middle of the sphere turns at
# exactly TURN degrees a second by the clock, whatever the world's speed.
# No graphics card, no window, no wgpu. Run: python -B test_even_turn.py -> EVEN TURN OK
import math
import random
import threading
import time

import numpy as np

import viewer

BAD = []
DAY = 4300                    # steps in a day: the sun moves 360/DAY degrees a step


def check(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


def sun(step):
    a = math.radians(step * 360.0 / DAY)
    return np.array([math.cos(a), math.sin(a), 0.3])


def ground_az(v, step):
    """Azimuth of the ground in the middle: sun azimuth + yaw, degrees."""
    return step * 360.0 / DAY + v.yaw


def stub(**kw):
    v = viewer.Viewer.__new__(viewer.Viewer)
    v.view, v.yaw, v.pitch, v.zoom = "sphere", 60.0, 20.0, 1.0
    v.auto_rotate, v.fly, v.follow = True, None, False
    v.hold_dir, v.picture_sun = None, sun(0)
    v.turn_t, v.turn_sun_az, v.cam_lock = None, None, threading.Lock()
    v.card = v.card_watch = v.pending_card = v.card_found = None
    v.card_gen, v.fly_gen, v.pending_fly, v.fly_found = 0, 0, False, None
    v.cx = v.cy = 0.5
    for name, value in kw.items():
        setattr(v, name, value)
    return v


def run(v, gaps_steps, t0=1000.0, step0=0):
    """Paint pictures: (clock gap, world steps) each. Returns [(t, ground azimuth)]."""
    t, step, out = t0, step0, []
    v.aim_turn(t, sun(step))
    out.append((t, ground_az(v, step)))
    for gap, steps in gaps_steps:
        t += gap
        step += steps
        v.aim_turn(t, sun(step))
        out.append((t, ground_az(v, step)))
    return out


def even(out):
    """Largest error from TURN degrees a second down, degrees (azimuth unwrapped)."""
    t0, az0 = out[0]
    return max(abs(((az - az0 + 180.0) % 360.0 - 180.0) + viewer.TURN * (t - t0)
                   if abs(viewer.TURN * (t - t0)) < 180.0 else
                   ((az - az0 + viewer.TURN * (t - t0) + 180.0) % 360.0 - 180.0))
               for t, az in out)


def main():
    rng = random.Random(7)
    # 1. 300 pictures, uneven gaps, 0 to 9 steps between them.
    gaps = [(rng.uniform(0.015, 0.120), rng.randint(0, 9)) for _ in range(300)]
    out = run(stub(), gaps)
    check("300 uneven pictures: the ground follows TURN by the clock",
          even(out) < 0.001, "largest error %.6f degrees" % even(out))
    # The old rule: the window added TURN by the clock to yaw, the sun added its own.
    yaw, step, old = 60.0, 0, [(1000.0, 60.0)]
    t = 1000.0
    for gap, steps in gaps:
        t += gap
        step += steps
        yaw = (yaw + viewer.TURN * min(0.1, gap)) % 360
        old.append((t, step * 360.0 / DAY + yaw))
    check("the old rule fails this by far", even(old) > 5.0,
          "largest error %.1f degrees" % even(old))

    # 2. The same speed at every world speed, paused and full speed.
    for speed in (0, 5, 50, 100, 5000):
        gaps = [(1.0 / 30.0, round(speed / 30.0)) for _ in range(300)]
        out = run(stub(), gaps)
        check("the same turn at %s steps a second" % ("full speed" if speed == 5000 else speed),
              even(out) < 0.001, "largest error %.6f degrees" % even(out))

    # 3. No jump: each case, the ground moves by no more than the turn itself.
    out_t = [0.0]

    def no_jump(name, act, pitch=20.0):
        v = stub(pitch=pitch)
        out = run(v, [(0.05, 3)] * 10)
        t, step = out[-1][0], 30
        before = ground_az(v, step)
        out_t[0] = t
        act(v)
        after_act = ground_az(v, step)
        v.aim_turn(t + 0.05, sun(step + 3))
        moved = abs((ground_az(v, step + 3) - before + 180.0) % 360.0 - 180.0)
        check("no jump: " + name, moved <= viewer.TURN * 0.05 + 0.001
              or abs(after_act - before) > 0.001 and moved <= abs(after_act - before) + viewer.TURN * 0.05 + 0.001,
              "moved %.4f degrees" % moved)
        return v

    no_jump("zooming", lambda v: setattr(v, "zoom", 4.0))
    no_jump("a flight, then auto-rotate on again",
            lambda v: (setattr(v, "auto_rotate", False), v.aim_turn(out_t[0], sun(30)),
                       v.set_auto_rotate(True)))
    no_jump("following, then auto-rotate on again",
            lambda v: (setattr(v, "auto_rotate", False), setattr(v, "follow", True),
                       v.aim_turn(out_t[0], sun(30)), setattr(v, "follow", False),
                       v.set_auto_rotate(True)))
    no_jump("a rewind", lambda v: setattr(v, "turn_t", None))
    v = stub(yaw=200.0)
    run(v, [(0.05, 2)] * 20, step0=1500)
    v.new_view()
    v.aim_turn(3000.0, sun(0))
    check("a new or loaded world starts at the usual view for its own sun, not the old world's",
          abs(v.yaw - viewer.sg.SPHERE_YAW) < 1e-9 and v.pitch == viewer.sg.SPHERE_PITCH, "yaw %.1f" % v.yaw)
    v = stub(yaw=200.0, pitch=5.0, auto_rotate=False)
    v.new_view()
    check("with auto-rotate off a new world leaves the camera alone", v.yaw == 200.0 and v.pitch == 5.0)
    no_jump("a view change and back",
            lambda v: (setattr(v, "view", "net"), v.aim_turn(out_t[0], sun(30)),
                       setattr(v, "view", "sphere")))
    no_jump("hiding the picture for 5 seconds",
            lambda v: v.aim_turn(2005.0, sun(30)))
    no_jump("turning auto-rotate off and on",
            lambda v: (v.set_auto_rotate(False), v.set_auto_rotate(True)))
    for pitch in (89.0, -89.0):
        v = no_jump("pitch %g" % pitch, lambda v: None, pitch=pitch)
        check("the turn keeps pitch %g" % pitch, v.pitch == pitch)
    v = stub(yaw=179.0)
    out = run(v, [(0.05, 0)] * 100)
    check("across azimuth 180 the turn stays even", even(out) < 0.001,
          "largest error %.6f degrees" % even(out))

    # A drag between pictures counts in full, and keeps its pitch.
    v = stub()
    out = run(v, [(0.05, 3)] * 10)
    before = ground_az(v, 30)
    v.turn(100, 50)                       # drag: yaw -30 degrees, pitch +15
    v.aim_turn(out[-1][0] + 0.05, sun(33))
    check("a drag between pictures counts in full",
          abs((ground_az(v, 33) - before) - (-30.0 - viewer.TURN * 0.05)) < 0.001
          and abs(v.pitch - 35.0) < 1e-9,
          "ground moved %.4f degrees, pitch %.1f" % (ground_az(v, 33) - before, v.pitch))

    # 4. A drag that lands while the worker is working out the yaw is not lost:
    # both hold cam_lock, so the drag waits and then counts in full.
    v = stub()
    run(v, [(0.05, 3)] * 10)
    yaw_before = v.yaw
    done = []
    with v.cam_lock:                      # the worker is in aim_turn, holding the lock
        th = threading.Thread(target=lambda: (v.turn(100, 0), done.append(True)))
        th.start()
        time.sleep(0.05)
        waited = not done and v.yaw == yaw_before
    th.join(timeout=5)
    check("a drag landing while the worker works out the yaw waits, then counts",
          waited and done and abs(v.yaw - (yaw_before - 30.0)) < 1e-9)

    # 5. 2,000 pictures: no drift.
    gaps = [(rng.uniform(0.015, 0.120), rng.randint(0, 9)) for _ in range(2000)]
    out = run(stub(), gaps)
    check("2,000 pictures: no drift", even(out) < 0.001,
          "largest error %.6f degrees" % even(out))

    print("EVEN TURN FAILED", len(BAD)) if BAD else print("EVEN TURN OK")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
