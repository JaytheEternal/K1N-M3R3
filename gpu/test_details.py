# test_details.py -- the sentence on top, the message line and the groups of the Details window (details.py).
# No window, no world, no card. The last part reads viewer.py: nothing of it may make Details text while closed.

import os

import details

FAILS = 0


def check(name, got, want):
    global FAILS
    if got == want:
        print("OK   " + name)
    else:
        FAILS += 1
        print(f"FAIL {name}\n     got  {got!r}\n     want {want!r}")


DAY = 4300


def top(**k):
    return details.top_line(dict(dict(step=2 * DAY + 2150, day_steps=DAY, paused=False, alive=373623, before=None), **k))


# ---- the sentence
check("running", top(), "It is 12:00 on day 3, and 374,000 creatures are alive.")
check("paused", top(paused=True), "The world is paused at 12:00 on day 3, with 374,000 creatures alive.")
old = dict(step=DAY + 2150, alive=333000)
check("more than a day ago", top(before=old), "It is 12:00 on day 3, and 374,000 creatures are alive, 12 % more than a day ago.")
check("paused, with the change", top(before=old, paused=True),
      "The world is paused at 12:00 on day 3, with 374,000 creatures alive, 12 % more than a day ago.")
check("less", top(alive=900, before=dict(old, alive=1000)), "It is 12:00 on day 3, and 900 creatures are alive, 10 % less than a day ago.")
check("the same", top(alive=1000, before=dict(old, alive=1000)),
      "It is 12:00 on day 3, and 1,000 creatures are alive, about the same as a day ago.")
check("many times as many", top(alive=2300, before=dict(old, alive=1000)),
      "It is 12:00 on day 3, and 2,300 creatures are alive, 2.3 times as many as a day ago.")
check("one", top(alive=1), "It is 12:00 on day 3, and 1 creature is alive.")
check("one, paused", top(alive=1, paused=True), "The world is paused at 12:00 on day 3, with 1 creature alive.")
check("none", top(alive=0, before=old), "It is 12:00 on day 3, and nothing is alive.")
check("none, paused", top(alive=0, paused=True), "The world is paused at 12:00 on day 3, and nothing is alive.")
check("not counted yet: no number is made up", top(alive=None, step=0, paused=True), "The world is paused at 00:00 on day 1.")
check("an older reading that is not older is ignored", top(before=dict(step=2 * DAY + 2150, alive=5)), top())
check("a reading from after a rewind is ignored", top(before=dict(step=9 * DAY, alive=5)), top())
check("an older reading of nobody is ignored", top(before=dict(old, alive=0)), top())
check("last minute of a day", top(step=DAY - 1, alive=5), "It is 23:59 on day 1, and 5 creatures are alive.")
check("no world", details.top_line(None), "No world is open right now.")

# ---- the window title
def title(**k):
    return details.window_title(dict(dict(kind="lowlands", N=64, seed=2, step=2 * DAY,
                                          day_steps=DAY, paused=True, alive=12345), **k))


check("title: kind, size, seed, day, alive, paused", title(),
      "Kinmere: lowlands world, size 64, seed 2, day 3, 12,345 alive, paused")
check("title: running", title(paused=False),
      "Kinmere: lowlands world, size 64, seed 2, day 3, 12,345 alive, running")
check("title: alive not counted yet, no number is made up", title(alive=None, step=0),
      "Kinmere: lowlands world, size 64, seed 2, day 1, paused")
check("title: no world", details.window_title(None), "Kinmere: no world open")
for alive in (None, 0, 1, 5, 373623):
    for paused in (False, True):
        for before in (None, old):
            text = top(alive=alive, paused=paused, before=before)
            if text.count(". ") or not text.endswith("."):
                check("one sentence only", text, "one full stop, at the end")

# ---- the readout row no longer repeats the top line
words = ["Day 3.", "374,000 are alive.", "That is 12 % more than a day ago.", "Grass eaters are 60 % and growing.", "Nobody is tied to another."]
check("readout: the rest after the change", details.rest(words), words[3:])
check("readout: the rest without a change", details.rest(words[:2] + words[3:]), words[3:])
check("readout: nothing alive", details.rest(["Day 3.", "Nothing is alive."]), [])
check("readout: nothing read yet", details.rest([]), [])

# ---- the message line: (text, shown as a problem)
check("no message", details.message("", "", None), ("", False))
check("saved", details.message("", "saved a.kin", None), ("saved a.kin", False))
check("while a save runs it is what is said", details.message("saving a.kin...", "loaded b.kin at step 5", None), ("saving a.kin...", False))
for text in ("SAVE FAILED: OSError: disk full", "LOAD FAILED: x.kin is not a saved Kinmere world. The world that was open is still open.",
             "NEW WORLD FAILED: too big.", "STOPPED: the card was lost", "not saved: the folder for worlds can't be reached",
             "the card could not show its picture; showing it the usual way (x)", "fast picture failed; showing it the plain way"):
    check("a problem: " + text[:24], details.message("", text, None), (text, True))
check("a file name with FAILED in it is no problem", details.message("", "saved at 5: FAILED.kin", None)[1], False)
check("nor is one with FAILED at its start", details.message("saving FAILED_run.kin...", "", None)[1], False)
check("a failed new world stays in sight beside a save", details.message("saving a.kin...", "", "no room"),
      ("NEW WORLD FAILED: no room   saving a.kin...", True))

# ---- how long a message stays
for text, bad, seconds, want in (("saved a.kin", False, 7.9, False), ("saved a.kin", False, 8, True), ("SAVE FAILED: OSError: disk full", True, 9999, False),
                                 ("saving a.kin...", False, 9999, False), ("saving a.kin... Kinmere closes when it is done", False, 9999, False),
                                 ("loading...", False, 9999, False), ("opening a new world of size 64...", False, 9999, False)):
    check(f"after {seconds} s: {text}", details.over(text, bad, seconds), want)

# ---- Details: the groups, word for word
FACTS = dict(step=12900, clock="day 4 of year 1, 00:00", sun=6000.0, N=128, capacity=450000, headroom=37, alive=373623,
             ledger=dict(births=41, deaths=39, error=0), paused=False, speed=50, steps_s=49.84, pictures_s=59.7, painter="gpu",
             rewind=2000, look="world", colour="way", hue="relative", zoom=2.5, dim=1.0, view="sphere", rotating=True, message="saved a.kin")
check("every group and row", details.groups(FACTS), [
    ("The world", [("Day and time", "day 4 of year 1, 00:00"), ("Steps so far", "12,900"),
                   ("Sunlight setting", "6,000 units of energy a step"), ("Size setting", "128"),
                   ("Most it can hold", "450,000 creatures"), ("Number safety", "the largest number can still grow 37 times")]),
    ("The creatures", [("Alive now", "373,623"), ("Born in the last step", "41"), ("Died in the last step", "39")]),
    ("This computer", [("World", "running"), ("Speed asked for", "50 steps a second"), ("Speed reached", "49.8 steps a second"),
                       ("Pictures", "60 a second"), ("Pictures drawn by", "the graphics card"), ("Rewind can go back", "2,000 steps"),
                       ("Energy error", "0 (all energy is accounted for)")]),
    ("The picture", [("Look", "the world"), ("Colours show", "way of life"), ("Zoom", "2.5 times"), ("Ground brightness", "full"),
                     ("Turns by itself", "yes")]),
    ("Messages", [("Latest", "saved a.kin")])])


def flat(**k):
    return {(group, name): value for group, rows in details.groups(dict(FACTS, **k)) for name, value in rows}


# ---- nothing is lost: each fact of the old bar, changed alone, changes exactly its own row
ONE = [("step", dict(step=12901), "Steps so far"), ("sim clock", dict(clock="day 5 of year 1, 06:00"), "Day and time"),
       ("alive", dict(alive=373624), "Alive now"), ("steps/s", dict(steps_s=12.3), "Speed reached"),
       ("pictures/s", dict(pictures_s=12), "Pictures"), ("picture hidden", dict(pictures_s=None), "Pictures"),
       ("births", dict(ledger=dict(births=42, deaths=39, error=0)), "Born in the last step"),
       ("deaths", dict(ledger=dict(births=41, deaths=40, error=0)), "Died in the last step"),
       ("energy error", dict(ledger=dict(births=41, deaths=39, error=-3)), "Energy error"),
       ("speed", dict(speed=1), "Speed asked for"), ("full speed", dict(speed=None), "Speed asked for"),
       ("PAUSED", dict(paused=True), "World"), ("zoom", dict(zoom=4.0), "Zoom"), ("ground", dict(dim=0.25), "Ground brightness"),
       ("rotating", dict(rotating=False), "Turns by itself"), ("colour by", dict(colour="size"), "Colours show"),
       ("painter", dict(painter="cpu"), "Pictures drawn by"), ("world N", dict(N=64), "Size setting"), ("sun", dict(sun=750.5), "Sunlight setting"),
       ("cap", dict(capacity=60000), "Most it can hold"), ("headroom", dict(headroom=12), "Number safety"),
       ("rewind", dict(rewind=300), "Rewind can go back"), ("rewind off", dict(rewind=None), "Rewind can go back"),
       ("message", dict(message="SAVE FAILED: OSError: disk full"), "Latest")]
base = flat()
for name, change, row in ONE:
    now = flat(**change)
    check("old bar's " + name, [n for (g, n) in base if now.get((g, n)) != base[g, n]], [row])
check("data look and its hue", [flat(look="data", hue="family")["The picture", n] for n in ("Look", "Hue")], ["the data", "family"])
check("one step a second", flat(speed=1)["This computer", "Speed asked for"], "1 step a second")
check("an energy error says so", flat(ledger=dict(births=1, deaths=1, error=-3000))["This computer", "Energy error"], "-3,000 (it should be 0)")
check("a small energy error is not rounded away", flat(ledger=dict(births=1, deaths=1, error=0.25))["This computer", "Energy error"], "0.25 (it should be 0)")
blank = flat(ledger=None, alive=None, headroom=None, message="", view="net")
check("before the first step no number is made up", [blank["The creatures", n] for n in ("Alive now", "Born in the last step", "Died in the last step")]
      + [blank["This computer", "Energy error"]], ["not counted yet"] + ["no step has run yet"] * 3)
check("rows without a fact are left out", [k for k in base if k not in blank],
      [("The world", "Number safety"), ("The picture", "Turns by itself"), ("Messages", "Latest")])

# ---- the window: Details text is made in one place, and only behind the look whether the window is open
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "viewer.py"), encoding="utf-8") as f:
    src = f.read()
check("one place makes the Details text", (src.count("details.groups(v.details_facts("), src.count("def details_facts(")), (1, 1))
check("the window's round asks first whether it is open", "if details_open() or v.tab == \"study\":   # a closed window, and a tab that isn't open, cost this one look\n"
      "                blocks = details_now()" in src, True)

print("DETAILS OK" if not FAILS else f"DETAILS FAILED {FAILS}")
raise SystemExit(1 if FAILS else 0)
