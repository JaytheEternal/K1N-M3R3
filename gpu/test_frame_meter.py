# test_frame_meter.py -- the fps counter's numbers, with made-up picture times, and
# tick() filling step_ms / picture_ms on a stand-in viewer.
# No window, no graphics card. Run: python -B test_frame_meter.py -> FRAME METER OK
import time
import types

import frame_meter
import viewer

BAD = []


def check(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


def steady(rate, seconds=5.0):
    """A meter fed pictures at exactly rate a second, and the time of the last one."""
    m = frame_meter.FrameMeter()
    for i in range(int(rate * seconds) + 1):
        m.shown(i / rate)
    return m, seconds


def main():
    # Steady rates give their own number, give or take 1.
    for rate in (60, 30, 15):
        m, t = steady(rate)
        check("steady %d a second" % rate, abs(m.fps(t) - rate) <= 1, "fps %s" % m.fps(t))
        check("steady %d slowest" % rate, abs(m.slowest(t) - 1000.0 / rate) <= 1,
              "slowest %.1f ms" % m.slowest(t))

    # 60 a second with one 200 ms hole: slowest is 200 for the next 2 seconds,
    # and about 17 after that.
    m = frame_meter.FrameMeter()
    for i in range(61):
        m.shown(i / 60)
    m.shown(1.2)                            # the hole: 200 ms after the picture at 1.0
    check("a 200 ms hole is the slowest", abs(m.slowest(1.2) - 200) <= 1,
          "slowest %.1f ms" % m.slowest(1.2))
    t = 1.2
    while t < 3.19:
        t += 1.0 / 60
        m.shown(t)
    check("the hole still counts just under 2 s later", abs(m.slowest(3.19) - 200) <= 1,
          "slowest %.1f ms" % m.slowest(3.19))
    while t < 3.21:
        t += 1.0 / 60
        m.shown(t)
    check("the hole is forgotten after 2 s", abs(m.slowest(3.21) - 1000.0 / 60) <= 1,
          "slowest %.1f ms" % m.slowest(3.21))

    # Pictures stop: fps is 0 after 1 second, and slowest keeps growing.
    m, t = steady(60, seconds=2.0)
    check("fps falls to 0 when pictures stop", m.fps(t + 1.01) == 0, "fps %s" % m.fps(t + 1.01))
    check("slowest keeps growing while nothing comes",
          m.slowest(t + 1.0) > 900 and m.slowest(t + 2.0) > m.slowest(t + 1.0) + 900,
          "slowest %.0f then %.0f ms" % (m.slowest(t + 1.0), m.slowest(t + 2.0)))

    # None right after the start and after reset().
    m = frame_meter.FrameMeter()
    check("no fps or slowest before the first picture", m.fps(10.0) is None and m.slowest(10.0) is None)
    m.shown(10.0)
    check("no fps in the first second", m.fps(10.5) is None and m.fps(10.99) is None)
    check("fps from one second after the first picture", m.fps(11.0) == 0, "fps %s" % m.fps(11.0))
    m.reset()
    check("reset forgets everything", m.fps(11.5) is None and m.slowest(11.5) is None)
    m.shown(20.0)
    check("no fps in the first second after reset", m.fps(20.5) is None)

    # words and colour at their borders, for goals 60, 30 and None.
    for goal, borders in ((60, ((29, "#ff6b6b"), (30, "#ffd75f"), (53, "#ffd75f"), (54, "#5fd35f"))),
                          (30, ((14, "#ff6b6b"), (15, "#ffd75f"), (26, "#ffd75f"), (27, "#5fd35f"))),
                          (None, ((29, "#ff6b6b"), (30, "#ffd75f"), (53, "#ffd75f"), (54, "#5fd35f")))):
        for fps, want in borders:
            check("colour(%s, %s)" % (fps, goal), frame_meter.colour(fps, goal) == want,
                  frame_meter.colour(fps, goal))
        check("colour(None, %s)" % goal, frame_meter.colour(None, goal) == "#a0a0a0")
    check("words, small line", frame_meter.words(48, 60, 17, 18, 15, 6, False)[0] == "48/60 fps")
    check("words, over the goal shows the goal", frame_meter.words(61, 60, 17, 18, 15, 6, False)[0] == "60/60 fps")
    check("words, no goal", frame_meter.words(48, None, 17, 18, 15, 6, False)[0] == "48 fps")
    check("words, no number yet", frame_meter.words(None, 60, None, 0, 0, 0, True)
          == ["--/60 fps", "paused, picture 0 ms, window 0 ms"])
    check("words, no number and no goal", frame_meter.words(None, None, None, 0, 0, 0, True)[0] == "-- fps")
    check("words, details running", frame_meter.words(48, 60, 17.4, 18.2, 15.0, 6.4, False, steps_s=57.4)
          == ["48/60 fps", "slowest 17 ms", "step 18 ms, picture 15 ms, window 6 ms",
              "world 57 steps a second"],
          str(frame_meter.words(48, 60, 17.4, 18.2, 15.0, 6.4, False, steps_s=57.4)))
    check("words, details paused: no world line", frame_meter.words(48, 60, 17, 18, 15, 6, True, steps_s=57)
          == ["48/60 fps", "slowest 17 ms", "paused, picture 15 ms, window 6 ms"])
    check("words, slowest left out only while None",
          frame_meter.words(0, 30, 1234.6, 18, 15, 6, False)
          == ["0/30 fps", "slowest 1235 ms", "step 18 ms, picture 15 ms, window 6 ms"])

    # A Viewer made with __new__ and stand-ins: tick() fills step_ms and picture_ms,
    # a round that draws nothing leaves picture_ms alone, and a paused round leaves
    # step_ms alone.
    v = viewer.Viewer.__new__(viewer.Viewer)
    check("class defaults", (v.step_ms, v.picture_ms, v.window_ms) == (0.0, 0.0, 0.0)
          and v.fps_mode == "small")
    v.paused, v.was_paused = False, False
    v.rate_cap, v.next_step_t = None, 0.0
    v.hidden = v.minimized = False
    v.draw_now, v.pic_rate = True, 60
    v.pic_t, v.pic_d = 0.0, 0.0
    v.pic_t0, v.pic_n, v.last_pps = None, 0, 0.0
    v.rate_t0, v.rate_n, v.last_sps = None, 0, 0.0
    v.SAMPLES = []

    def step():
        time.sleep(0.002)
        return {"t": 1, "n_alive": 0, "births": 0, "deaths": 0, "sun_in": 0,
                "decay_out": 0, "metabolism_out": 0, "error": 0.0}
    v.world = types.SimpleNamespace(step=step, t=1)
    v.append_ledger = lambda ledger: None
    v.make_click_copy = lambda: None

    def render():
        time.sleep(0.002)
        return types.SimpleNamespace(info={})
    v.render_frame = render
    frame = v.tick()
    check("tick fills step_ms and picture_ms", frame is not None and v.step_ms > 0 and v.picture_ms > 0,
          "step %.2f ms, picture %.2f ms" % (v.step_ms, v.picture_ms))
    picture_ms = v.picture_ms
    frame = v.tick()                        # no picture due yet: pic_t is now, pic_rate 60
    check("a round that draws nothing leaves picture_ms alone",
          frame is None and v.picture_ms == picture_ms)
    step_ms = v.step_ms
    v.paused, v.draw_now = True, True
    frame = v.tick()
    check("a paused round leaves step_ms alone", frame is not None and v.step_ms == step_ms)

    print("FRAME METER OK" if not BAD else "FRAME METER FAIL %s" % BAD)
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
