# test_viewer_speeds.py - test for spec-SPEEDS.md, written without a window.
# The changed viewer does not exist yet; the SPEC wins over any mismatch.
import kin_tmp
kin_tmp.use()
import argparse
import gc
import os
import sys
import threading
import time
import numpy as np
import viewer

NP = 0
NF = 0

def check(ok, name):
    global NP, NF
    if ok:
        NP = NP + 1
        print("OK   " + name)
    else:
        NF = NF + 1
        print("FAIL " + name)

def make():
    a = argparse.Namespace(world="gpu", painter=None, N=32, F=4, n0=300,
        cap=20000, sun=6000.0, seed=1, pct=99.9, px=2, headless=True,
        menutest=False, frames=1, out="", brains=1, brain_H=16)
    return viewer.Viewer(a)

def count(v):
    old = v.render_frame
    box = [0]
    def f():
        box[0] = box[0] + 1
        return old()
    v.render_frame = f
    return box

def slow(v, d):
    old = v.render_frame
    box = [0]
    def f():
        box[0] = box[0] + 1
        time.sleep(d)
        return old()
    v.render_frame = f
    return box

def start(v):
    v.paused = False
    v.running = True
    t = threading.Thread(target=v.worker)
    t.start()
    return t

def stop(v, t):
    v.running = False
    t.join(10)

def drop(v):
    del v
    gc.collect()

# part 0: fixture
def part0():
    v = make()
    for _ in range(5):
        v.single_step()
    check(v.world.t == 5, "5 single steps give world.t 5")
    img = v.render_frame()
    ok = img is not None
    if ok:
        try:
            size = img.size
            ok = size[0] > 0 and size[1] > 0
        except Exception:
            ok = False
    check(ok, "render_frame gives a picture with a size")
    drop(v)

# part 1: S1 sim speed list, ends, labels, no speed attribute
def part1():
    check(isinstance(viewer.LEVELS, list), "LEVELS is a list")
    check(viewer.LEVELS == [1, 2, 5, 10, 20, 50, 100, None], "LEVELS as in S1")
    check(viewer.PICTURES == [60, 30, 15, 5, 1, None], "PICTURES as in S2")
    dl = viewer.DEFAULT_LEVEL
    check(viewer.LEVELS[dl] == 50, "DEFAULT_LEVEL is the place of 50")
    v = make()
    check(not hasattr(v, "speed"), "viewer has no attribute speed")
    check(v.speed_idx == dl, "speed_idx starts at DEFAULT_LEVEL")
    check(v.rate_cap == 50, "rate_cap is 50 at start")
    check(v.speed_label() == "50/s", "label at start is 50/s")
    if 5 in viewer.LEVELS:
        i = viewer.LEVELS.index(5)
        v.speed_idx = i
        v.rate_cap = 5
        check(v.speed_label() == "5/s", "label of the 5 level is 5/s")
    for _ in range(30):
        v.faster()
    check(v.speed_idx == len(viewer.LEVELS) - 1, "faster stops at the top")
    check(v.rate_cap is None, "top level is full speed")
    check(v.speed_label() == "full speed", "top label is full speed")
    for _ in range(30):
        v.slower()
    check(v.speed_idx == 0, "slower stops at the bottom")
    check(v.rate_cap == viewer.LEVELS[0], "bottom rate_cap is LEVELS[0]")
    check(v.speed_label() == str(viewer.LEVELS[0]) + "/s", "bottom label is n/s")
    drop(v)

# part 2: S2, S3 picture speed and tick rounds
def part2():
    v = make()
    check(v.pic_rate == 30, "pic_rate is 30 at the start")
    v.pic_rate = None
    v.rate_cap = None
    v.paused = False
    t0 = v.world.t
    pics = 0
    for _ in range(20):
        p = v.tick()
        if p is not None:
            pics = pics + 1
    check(v.world.t - t0 == 20, "20 unpaused ticks give exactly 20 steps")
    check(pics == 20, "20 unpaused ticks give 20 pictures")
    v.paused = True
    t1 = v.world.t
    pics = 0
    for _ in range(5):
        p = v.tick()
        if p is not None:
            pics = pics + 1
    check(v.world.t == t1, "paused: 5 ticks give 0 steps")
    check(pics == 5, "paused: 5 ticks give 5 pictures")
    drop(v)

# part 3: S4 drawing limits the picture, not the sim
def part3():
    v = make()
    v.pic_rate = 5
    v.rate_cap = None
    box = count(v)
    t0 = v.world.t
    th = start(v)
    time.sleep(3.0)
    stop(v, th)
    pics = box[0]
    steps = v.world.t - t0
    check(12 <= pics <= 18, "pic_rate 5, full speed, 3 s: " + str(pics) + " pictures")
    check(steps > 60, "more than 60 steps: " + str(steps))
    drop(v)
    v = make()
    v.pic_rate = 60
    v.rate_cap = None
    box = slow(v, 0.2)
    t0 = v.world.t
    th = start(v)
    time.sleep(3.0)
    stop(v, th)
    check(box[0] <= 9, "slow 0.2 s picture, pic_rate 60: " + str(box[0]) + " pictures, at most 9")
    check(v.world.t - t0 > 20, "steps go on with a slow picture: " + str(v.world.t - t0))
    drop(v)

# part 4: S5 hidden, minimized, at once events
def hidden_case(v, fieldname):
    box = count(v)
    setattr(v, fieldname, True)
    t0 = v.world.t
    th = start(v)
    time.sleep(2.0)
    stop(v, th)
    steps = v.world.t - t0
    check(steps > 0, fieldname + ": the sim runs while hidden (" + str(steps) + " steps)")
    check(box[0] == 0, fieldname + ": no pictures are drawn while hidden")
    check(v.tick() is None, fieldname + ": tick gives None while hidden")
    setattr(v, fieldname, False)
    check(v.tick() is not None, fieldname + ": the next tick draws at once")

def part4():
    v = make()
    hidden_case(v, "hidden")
    drop(v)
    v = make()
    hidden_case(v, "minimized")
    drop(v)
    v = make()
    for _ in range(130):
        v.single_step()
    v.pic_rate = 1
    v.rate_cap = None
    def at_once(name, event):
        v.tick()                      # draws, or has just drawn
        ok = v.tick() is None         # so nothing is due now: 1 picture per second
        event()
        check(ok and v.tick() is not None, name + " brings a picture at once")
    at_once("a single step", v.single_step)
    at_once("a rewind", v.rewind)
    v.paused = False
    def pause():
        v.paused = True
    at_once("pausing", pause)
    drop(v)

# part 5: S6 average sim speed, no burst after a pause
def part5():
    for mode in ("normal", "hidden", "slow"):
        v = make()
        v.rate_cap = 20
        if mode == "hidden":
            v.hidden = True
        if mode == "slow":
            v.pic_rate = 5
            slow(v, 0.1)
        t0 = v.world.t
        th = start(v)
        time.sleep(3.0)
        stop(v, th)
        steps = v.world.t - t0
        check(56 <= steps <= 64, "rate_cap 20, 3 s, " + mode + ": " + str(steps) + " steps")
        drop(v)
    v = make()
    v.rate_cap = 20
    th = start(v)
    time.sleep(1.0)
    v.paused = True
    time.sleep(1.0)
    t0 = v.world.t
    v.paused = False
    time.sleep(1.0)
    steps = v.world.t - t0
    check(steps <= 24, "no burst after a 1 s pause: " + str(steps) + " steps")
    stop(v, th)
    drop(v)

    v = make()
    v.rate_cap = 1
    th = start(v)
    time.sleep(0.3)
    t0 = v.world.t
    v.rate_cap = 100
    time.sleep(0.4)
    steps = v.world.t - t0
    stop(v, th)
    check(steps >= 25, "a faster speed counts at once: " + str(steps) + " steps in 0.4 s")
    drop(v)

# part 6: S7 a command is taken within one step and one picture
def part6():
    path = "speeds_save_test.bin"
    v = make()
    v.rate_cap = None
    slow(v, 0.2)
    th = start(v)
    t0 = time.time()
    v.pending_save = path
    done = False
    while time.time() - t0 < 1.0:
        if v.pending_save is None:
            done = True
            break
        time.sleep(0.05)
    check(done, "pending_save is taken within 1 second")
    stop(v, th)
    if os.path.exists(path):
        os.remove(path)
    drop(v)

# part 7: S8 real steps and pictures per second
def part7():
    v = make()
    v.rate_cap = 20
    v.pic_rate = 5
    th = start(v)
    time.sleep(3.0)
    stop(v, th)
    sps = v.last_sps
    pps = v.last_pps
    check(18 <= sps <= 22, "last_sps between 18 and 22: " + str(sps))
    check(4 <= pps <= 6, "last_pps between 4 and 6: " + str(pps))
    drop(v)

# part 8: S9 nothing the viewer sets changes the world
def snap(v):
    st = v.world.brains.get_state()
    return (v.world.get_parts(), v.world.get_field(), st[0], st[1])

def same(a, b):
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if not np.array_equal(x, y):
            return False
    return True

def finish(v, n):
    while v.world.t < n:
        v.single_step()

def part8():
    base = make()
    for _ in range(60):
        base.world.step()
    b = snap(base)
    drop(base)
    v = make()
    v.pic_rate = None
    v.rate_cap = None
    v.paused = False
    for _ in range(60):
        v.tick()
    check(v.world.t == 60, "tick mode: 60 steps done")
    check(same(b, snap(v)), "tick mode gives the same parts, field, brains")
    drop(v)
    v = make()
    v.pic_rate = 30
    v.rate_cap = 20
    th = start(v)
    end = time.time() + 30.0
    while v.world.t < 55 and time.time() < end:
        time.sleep(0.05)
    stop(v, th)
    finish(v, 60)
    check(v.world.t == 60, "worker pic_rate 30 mode: 60 steps done")
    check(same(b, snap(v)), "worker pic_rate 30 gives the same parts, field, brains")
    drop(v)
    v = make()
    v.pic_rate = 30
    v.hidden = True
    v.rate_cap = 20
    th = start(v)
    time.sleep(2.0)
    stop(v, th)
    finish(v, 60)
    check(v.world.t == 60, "hidden worker mode: 60 steps done")
    check(same(b, snap(v)), "hidden worker gives the same parts, field, brains")
    drop(v)

# part 9: S10 the window lists key K
def part9():
    found = False
    for row in viewer.KEYS:
        if row[1].lower() == "k":
            found = True
    check(found, "KEYS has a row with key K")

# part 10: S11 an error pauses the world with one message, then runs on
def part10():
    v = make()
    old = v.world.step
    def boom():
        raise RuntimeError("boom")
    v.world.step = boom
    th = start(v)
    time.sleep(0.6)
    check(th.is_alive() and v.running, "the worker stays alive after an error")
    check(v.paused, "the world is paused after an error")
    check(str(v.status_msg).startswith("STOPPED: "), "status_msg starts with STOPPED: ")
    v.world.step = old
    v.paused = False
    t0 = v.world.t
    time.sleep(0.6)
    check(v.world.t > t0, "put back and unpaused: it runs on")
    stop(v, th)
    drop(v)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", action="store_true")
    opts = ap.parse_args()
    if opts.fixture:
        try:
            part0()
        except Exception as e:
            check(False, "part 0 raised: " + str(e))
        if NF == 0:
            print("FIXTURE OK")
            sys.exit(0)
        print("FIXTURE FAILED")
        sys.exit(1)
    parts = [("part 1 S1", part1), ("part 2 S2 S3", part2), ("part 3 S4", part3),
        ("part 4 S5", part4), ("part 5 S6", part5), ("part 6 S7", part6),
        ("part 7 S8", part7), ("part 8 S9", part8), ("part 9 S10", part9),
        ("part 10 S11", part10)]
    for name, fn in parts:
        try:
            fn()
        except Exception as e:
            check(False, name + " raised: " + str(e))
        gc.collect()
    if NF == 0:
        print("VIEWER SPEEDS OK")
        sys.exit(0)
    print("VIEWER SPEEDS FAILED " + str(NF))
    sys.exit(1)

if __name__ == "__main__":
    main()
