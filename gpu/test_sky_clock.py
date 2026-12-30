# test_sky_clock.py -- the drawn clouds glide (JOB-010 part A): look.sky_numbers and
# look.SkyClock. No graphics card, no window; importing look.py imports wgpu but
# creates no device. Run: python -B test_sky_clock.py -> SKY CLOCK OK
import math
import random

import numpy as np

import clouds
import look

BAD = []
DAY = 4300                    # steps in a day


def check(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


def old_numbers(seed, mode, step, opacity):
    """The numbers as _ready_clouds made them before JOB-010: rounded down to TICK,
    and to whole 1/65536."""
    k, start = clouds.words(seed, mode, int(step), DAY)
    turned = 0.0 if mode == clouds.FROZEN else 2 * math.pi * ((int(step) // clouds.TICK * clouds.TICK / DAY / clouds.TURN_DAYS) % 1.0)
    full = clouds.HI / 100.0 * math.sqrt(clouds.WAVES / 2.0)
    return np.concatenate([np.column_stack([k, start]).ravel() / 65536.0,
                           [full, opacity, math.cos(turned), math.sin(turned)]])


def old_numbers_for_card(seed, mode, step, day_steps, opacity):
    """The same, called as look.sky_numbers is: test_cloud_look.py paints with it."""
    assert day_steps == DAY
    return old_numbers(seed, mode, step, opacity)


def near(a, b):
    """Largest difference, the starts (every fourth number) going round from 1 to 0."""
    d = np.abs(a - b)
    d[3:96:4] = np.minimum(d[3:96:4], 1.0 - d[3:96:4])
    return float(d.max())


def part_numbers():
    worst = 0.0
    for seed in (1, 5, 12345):
        for step in (0, 43, 4300, 9030, 1000001 * 43):
            new = look.sky_numbers(seed, clouds.DRIFT, step, DAY, 0.5)
            check("100 numbers, seed %d step %d" % (seed, step), new.shape == (100,))
            worst = max(worst, near(new, old_numbers(seed, clouds.DRIFT, step, 0.5)))
    check("at whole ticks the new numbers are the old within 1/65536", worst <= 1.0 / 65536,
          "largest difference %.3g of 1/65536" % (worst * 65536))
    # a fraction of a step lies between its neighbours
    a = look.sky_numbers(5, clouds.DRIFT, 100, DAY, 0.5)
    b = look.sky_numbers(5, clouds.DRIFT, 100.5, DAY, 0.5)
    c = look.sky_numbers(5, clouds.DRIFT, 101, DAY, 0.5)
    c[3:96:4] = a[3:96:4] + (c[3:96:4] - a[3:96:4] + 0.5) % 1.0 - 0.5      # a start that goes round from 1 to 0
    check("half a step is halfway", near(b, (a + c) / 2) < 1e-6, "%.3g" % near(b, (a + c) / 2))
    frozen = [look.sky_numbers(5, clouds.FROZEN, step, DAY, 0.5) for step in (0, 1, 4300, 10 ** 7)]
    check("frozen: the same numbers at every step",
          all(np.array_equal(frozen[0], f) for f in frozen[1:]))
    check("frozen is time 0", np.array_equal(frozen[0], look.sky_numbers(5, clouds.DRIFT, 0, DAY, 0.5)))


def turned_of(numbers):
    return math.atan2(numbers[99], numbers[98])


def part_even():
    """Step by step over 200 steps the sky turns by the same small angle each time."""
    for name, fn in (("new", lambda s: look.sky_numbers(5, clouds.DRIFT, s, DAY, 0.5)),
                     ("old", lambda s: old_numbers(5, clouds.DRIFT, s, 0.5))):
        angles = [turned_of(fn(s)) for s in range(201)]
        steps = [(angles[i + 1] - angles[i] + math.pi) % (2 * math.pi) - math.pi for i in range(200)]
        want = 2 * math.pi / DAY / clouds.TURN_DAYS
        err = max(abs(x - want) for x in steps)
        print("     %s: one step turns %.6f degrees, largest error %.3g degrees"
              % (name, math.degrees(want), math.degrees(err)))
        if name == "new":
            check("the sky moves by the same small angle each step", err < 1e-9)
        else:
            check("the old way fails this (stands still, then jumps)", err > 0.5 * math.degrees(2 * math.pi * clouds.TICK / DAY / clouds.TURN_DAYS) * math.pi / 180)


def run_clock(speed, seed=7, pictures=600):
    """600 pictures with uneven gaps at a speed (steps a second, or a function of
    the clock). Returns (gaps, bare steps, sky steps, largest distance)."""
    rng = random.Random(seed)
    clock = look.SkyClock()
    now, step = 0.0, 0.0
    gaps, bare, sky, far = [], [], [], 0.0
    last_bare = last_sky = clock.advance(now, 0)
    for _ in range(pictures):
        dt = rng.uniform(0.015, 0.120)
        now += dt
        step += (speed(now) if callable(speed) else speed) * dt
        shown = clock.advance(now, int(step))
        if now > 1.0:               # the first second is the clock learning the speed
            gaps.append(dt)
            bare.append(int(step) - last_bare)
            sky.append(shown - last_sky)
        far = max(far, abs(shown - int(step)))
        last_bare, last_sky = int(step), shown
    return gaps, bare, sky, far


def uneven(gaps, moves, speed):
    """How far each picture's movement is from an even one, in steps."""
    return [abs(m - speed * dt) for dt, m in zip(gaps, moves)]


def part_clock():
    for speed in (0, 5, 50, 1000):
        gaps, bare, sky, far = run_clock(speed)
        if speed:
            b, s = uneven(gaps, bare, speed), uneven(gaps, sky, speed)
            print("     %4d steps/s: movement off even, largest/typical: bare %.2f/%.2f steps, sky %.2f/%.2f steps; farthest from the step %.1f"
                  % (speed, max(b), float(np.median(b)), max(s), float(np.median(s)), far))
            if speed == 50:
                rms = lambda x: float(np.sqrt(np.mean(np.square(x))))
                check("at 50 steps/s the sky is at most a fifth as uneven as the bare step",
                      float(np.median(s)) <= float(np.median(b)) / 5,
                      "typical %.2f of %.2f, rms %.2f of %.2f, largest %.2f of %.2f"
                      % (np.median(s), np.median(b), rms(s), rms(b), max(s), max(b)))
        else:
            check("at 0 steps/s the sky stands still", all(m == 0 for m in sky))
        check("never backwards at %d steps/s" % speed, all(m >= 0 for m in sky))
        check("never far from the step at %d steps/s" % speed,
              far <= max(43.0, 0.25 * speed), "farthest %.1f steps" % far)
    # a speed that changes from 5 to 50 and back
    speed = lambda t: 5 if t < 10 else 50 if t < 25 else 5
    gaps, bare, sky, far = run_clock(speed)
    check("speed 5 to 50 and back: never backwards, never far",
          all(m >= 0 for m in sky) and far <= 43.0, "farthest %.1f steps" % far)
    now, off = 1.0, {"bare": [], "sky": []}         # about: the gaps start with the first picture after one second
    for dt, m, n in zip(gaps, bare, sky):
        now += dt
        off["bare"].append(abs(m - speed(now) * dt))
        off["sky"].append(abs(n - speed(now) * dt))
    print("     5 to 50 and back: movement off even, largest/typical: bare %.2f/%.2f steps, sky %.2f/%.2f steps"
          % (max(off["bare"]), np.median(off["bare"]), max(off["sky"]), np.median(off["sky"])))
    # a sharp drop: the sky must not run ahead and then stand still while the world catches up
    clock, rng = look.SkyClock(), random.Random(7)
    now, step, last, ahead, still, longest = 0.0, 0.0, clock.advance(0.0, 0), 0.0, 0.0, 0.0
    while now < 30.0:
        dt = rng.uniform(0.015, 0.120)
        now += dt
        step += (1000 if now < 10 else 5) * dt
        shown = clock.advance(now, int(step))
        ahead = max(ahead, shown - int(step))
        still = still + dt if shown == last else 0.0
        longest, last = max(longest, still), shown
    check("from 1,000 to 5 steps/s: the sky neither runs ahead nor stands still", ahead <= 3.0 and longest < 1.5,
          "ahead %.1f steps, still for %.1f s" % (ahead, longest))
    # steady speed: no lasting lag (the last hundred pictures sit on the step)
    clock = look.SkyClock()
    now, step, shown = 0.0, 0.0, clock.advance(0.0, 0)
    rng = random.Random(3)
    lags = []
    for i in range(600):
        dt = rng.uniform(0.015, 0.120)
        now += dt
        step += 50 * dt
        shown = clock.advance(now, int(step))
        if i >= 500:
            lags.append(shown - int(step))
    check("steady speed: no lasting lag", abs(float(np.mean(lags))) < 0.5,
          "mean lag %.2f steps" % float(np.mean(lags)))


def part_rules():
    # paused: settles on exactly the step within a second, then stays still
    clock = look.SkyClock()
    clock.advance(0.0, 1000)
    shown = clock.advance(0.05, 1040)               # running, sky behind the step
    still = [clock.advance(0.05 + 0.1 * i, 1040, paused=True) for i in range(1, 16)]
    check("paused: no visible jump", abs(still[0] - shown) < 2.0, "first paused move %.2f steps" % (still[0] - shown))
    check("paused: settles on exactly the step within a second", still[9] == 1040.0, "at 1.0 s: %r" % still[9])
    check("paused: then stays still", all(s == 1040.0 for s in still[9:]))
    # one step by hand moves it by one
    check("one step by hand moves the sky by one",
          clock.advance(2.0, 1041, paused=True) == 1041.0)
    clock2 = look.SkyClock()
    clock2.advance(0.0, 500)
    clock2.advance(0.05, 510)
    before = clock2.advance(0.1, 510, paused=True)
    after = clock2.advance(0.2, 511, paused=True)
    check("one step by hand while settling moves it by about one",
          0.5 < after - before < 1.5, "moved %.2f steps" % (after - before))
    # each case that must jump at once
    def jumps(name, **kw):
        c = look.SkyClock()
        c.advance(0.0, 1000, key=("world", 1, 1))
        c.advance(0.05, 1010, key=("world", 1, 1))
        check("jumps at once: " + name, c.advance(**kw) == kw["step"])
    jumps("a rewind (the step goes backwards)", now=0.1, step=900, key=("world", 1, 1))
    jumps("a new or loaded world", now=0.1, step=5, key=("other", 1, 1))
    jumps("clouds switched on or off", now=0.1, step=1020, key=("world", 1, 0))
    jumps("another seed", now=0.1, step=1020, key=("world", 2, 1))
    jumps("more than a second without a picture", now=1.2, step=1060, key=("world", 1, 1))
    c = look.SkyClock()
    c.advance(0.0, 1000)
    c.advance(0.05, 1010)
    c.reset()                                       # the picture shown again after being hidden
    check("jumps at once: shown again after being hidden", c.advance(0.1, 1012) == 1012.0)
    check("the first picture takes the world's step", look.SkyClock().advance(3.0, 77) == 77.0)


def part_million():
    clock = look.SkyClock()
    now, step, shown = 0.0, 0.0, clock.advance(0.0, 0)
    rng = random.Random(11)
    while step < 1000000:
        dt = rng.uniform(0.015, 0.120)
        now += dt
        step += 1000 * dt
        shown = clock.advance(now, int(step))
    check("a million steps on: no drift", abs(shown - step) < 2.0,
          "sky %.1f, step %.1f" % (shown, step))
    a = look.sky_numbers(5, clouds.DRIFT, 1000000, DAY, 0.5)
    b = look.sky_numbers(5, clouds.DRIFT, 1000000 + DAY * 4, DAY, 0.5)   # one whole turn later
    same = np.delete(a, np.arange(3, 96, 4)), np.delete(b, np.arange(3, 96, 4))
    check("the wave directions a whole turn later are the same",
          float(np.abs(same[0] - same[1]).max()) < 1e-9, "%.3g" % float(np.abs(same[0] - same[1]).max()))


def main():
    part_numbers()
    part_even()
    part_clock()
    part_rules()
    part_million()
    print("SKY CLOCK OK" if not BAD else "SKY CLOCK FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
