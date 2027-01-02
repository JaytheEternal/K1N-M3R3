# test_size_clock.py -- colour by body size without the slowdown: look.SizeClock
# says when the sizes are worked out again (reading the bond table back and
# counting bodies is too slow for every picture). No graphics card, no window;
# importing look.py imports wgpu but creates no device.
# Run: python -B test_size_clock.py -> SIZE CLOCK OK
import types

import numpy as np

import look

BAD = []
NONE = 0xFFFFFFFF


def check(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


def pictures(clock, times_steps):
    """The (time, step) of each working-out over these pictures."""
    return [(now, step) for now, step in times_steps if clock.advance(now, step)]


def main():
    every, settle = look.SizeClock.EVERY, look.SizeClock.SETTLE
    check("the sizes are let lag about a second, and a still world settles sooner",
          every == 1.0 and 0 < settle < every, "every %g s, settle %g s" % (every, settle))

    # A running world at 60 pictures a second and 50 steps a second for
    # three seconds: worked out at the first picture, then about once a
    # second, never for two pictures in a row.
    clock = look.SizeClock()
    made = pictures(clock, [(i / 60.0, int(i * 50 / 60.0)) for i in range(180)])
    gaps = [b[0] - a[0] for a, b in zip(made, made[1:])]
    check("a running world: about one working-out a second, not one a picture",
          made[0] == (0.0, 0) and 3 <= len(made) <= 5 and min(gaps) >= every - 1e-9,
          "%d workings-out in 3 s at 60 pictures a second" % len(made))
    check("the step the sizes are from is the last working-out's",
          clock.step == made[-1][1] and clock.step < 149, "step %d of 149" % clock.step)

    # A slow world, 5 steps a second: the still-world settling must not
    # make it work the sizes out at every step.
    clock = look.SizeClock()
    made = pictures(clock, [(i / 60.0, int(i * 5 / 60.0)) for i in range(181)])
    check("a slow world is not worked out at every step either",
          len(made) <= 5, "%d workings-out in 3 s at 5 steps a second" % len(made))

    # Paused: the first picture is exact, and standing still costs nothing.
    clock = look.SizeClock()
    made = pictures(clock, [(i / 60.0, 40) for i in range(181)])
    check("a paused world: worked out once, then never again while it stands",
          made == [(0.0, 40)], str(made))

    # Stepped by hand while paused: the picture right after the step may
    # still show the old sizes, but a still world is exact within SETTLE.
    clock = look.SizeClock()
    clock.advance(0.0, 40)
    made = pictures(clock, [(0.1 + i / 60.0, 41) for i in range(61)])
    check("one step by hand: exact again within the settling time",
          len(made) == 1 and made[0][1] == 41 and made[0][0] <= 0.1 + settle + 2 / 60.0,
          "worked out at %.2f s" % made[0][0] if made else "never")

    # A rewind, and switching the colour on, work them out at once.
    clock = look.SizeClock()
    clock.advance(0.0, 500)
    check("a rewind is worked out at once", clock.advance(0.1, 400) and clock.step == 400)
    check("and standing there costs nothing more", not clock.advance(0.2, 400))
    clock.forget()
    check("forget() (the colour just switched on) is worked out at once, same step or not",
          clock.advance(0.3, 400) and not clock.advance(0.4, 400))

    # Pictures in the way-of-life colours never ask the clock: a long time
    # there, then size again, is worked out at once because a second passed.
    clock = look.SizeClock()
    clock.advance(0.0, 10)
    check("back to size after a while: worked out at once",
          clock.advance(5.0, 900) and clock.step == 900)

    # The painter itself, on a stand-in card: while the clock says wait,
    # nothing is read back and nothing is written; when it says work them
    # out, the classes are the bodies' classes.
    reads, writes = [], []

    class Queue:
        def read_buffer(self, buf, offset=0, size=None):
            reads.append(size)
            return np.ones(6, np.uint32).tobytes()      # the alive row: six alive

        def write_buffer(self, buf, offset, data):
            writes.append(np.frombuffer(bytes(data), np.uint32).copy())

    bond = np.full((6, 6), NONE, np.uint32)
    bond[0, 0], bond[1, 0] = 1, 0                       # a pair
    bond[2, 0], bond[3, 0], bond[3, 1], bond[4, 0] = 3, 2, 4, 3   # a trio; slot 5 alone
    world = types.SimpleNamespace(t=10, bond_on=True, parts_buf=object(),
                                  device=types.SimpleNamespace(queue=Queue()),
                                  bonds=lambda: bond.copy())
    lp = look.LookPainter.__new__(look.LookPainter)
    lp.world, lp.cap, lp.cls_buf = world, 6, object()
    lp._sized, lp.size_clock, lp.size_step = None, look.SizeClock(), None
    lp._write_sizes(now=0.0)
    check("first picture: sizes read back, counted and written",
          len(reads) == 1 and len(writes) == 1
          and list(writes[-1]) == [1, 1, 2, 2, 2, 0] and lp.size_step == 10,
          "classes %s" % list(writes[-1]))
    world.t = 60                                        # the world ran on, bonds broke
    bond[:] = NONE
    lp._write_sizes(now=0.1)
    check("inside the second: no read-back, no write, the old classes stand",
          len(reads) == 1 and len(writes) == 1 and lp.size_step == 10)
    lp._write_sizes(now=1.0)
    check("a second on: worked out again, everybody alone now",
          len(reads) == 2 and list(writes[-1]) == [0] * 6 and lp.size_step == 60)
    lp._write_sizes(now=5.0)
    check("standing still at that step: nothing more is read back",
          len(reads) == 2 and len(writes) == 2)
    world.t = 61                                        # one step by hand, then still
    lp._write_sizes(now=5.1)
    lp._write_sizes(now=5.1 + look.SizeClock.SETTLE)
    check("a still world catches up exactly, without waiting the second",
          lp.size_step == 61 and len(reads) == 3)

    print("SIZE CLOCK FAILED", len(BAD)) if BAD else print("SIZE CLOCK OK")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
