# test_readout.py -- the plain-words readout (proofwork/spec-READOUT.md, W1 to W7): every expected text is written by hand.
import copy
import sys

BAD = []
W, G, P, O, E = "Waste eaters", "Grass eaters", "Plains eaters", "Creatures that eat their own waste", "Creatures that eat everything"


def now(ways, step=8600, largest=None, tied=None, shut=False):
    return dict(step=step, day_steps=4300, ways=list(ways), largest=largest, tied=tied, shut=shut)


def same(name, got, want):
    if got != want:
        BAD.append(name)
        print("FAIL", name)
        print("     got   ", got)
        print("     wanted", want)


def main():
    import readout
    f = readout.sentences

    def second(n):
        return f(now([n, 0, 0, 0, 0]))[1]
    for step, day in ((0, 1), (4299, 1), (4300, 2), (8600, 3), (258000, 61)):
        same("W1 step %d" % step, f(now([5, 0, 0, 0, 0], step))[0], "Day %d." % day)
    for n, text in ((1, "1 is"), (2, "2 are"), (999, "999 are"), (1000, "1,000 are"), (1234, "1,230 are"), (1235, "1,240 are"), (1225, "1,230 are"), (9995, "10,000 are"),
                    (9994, "9,990 are"), (373623, "374,000 are"), (372500, "373,000 are"), (373500, "374,000 are"), (999499, "999,000 are"), (999500, "1,000,000 are"), (1004999, "1,000,000 are"),
                    (1005000, "1,010,000 are")):
        same("W2 %d" % n, second(n), text + " alive.")
    same("W2 nothing", f(now([0] * 5, largest=0, tied=0, shut=True), now([4, 0, 0, 0, 0], 0)), ["Day 3.", "Nothing is alive."])

    def third(a, b, gap=4300):
        return f(now([a, 0, 0, 0, 0], 86000), now([b, 0, 0, 0, 0], 86000 - gap))[2]
    for a, b, text in ((105, 100, "5 % more than"), (1049, 1000, "about the same as"), (95, 100, "5 % less than"), (951, 1000, "about the same as"), (100, 100, "about the same as"),
                       (1125, 1000, "13 % more than"), (875, 1000, "13 % less than"), (1124, 1000, "12 % more than"), (199, 100, "99 % more than"), (200, 100, "2.0 times as many as"),
                       (225, 100, "2.3 times as many as"), (1234, 100, "12.3 times as many as"), (1, 100, "99 % less than")):
        same("W3 %d from %d" % (a, b), third(a, b), "That is %s a day ago." % text)
    for gap, text in ((1, "a few hours ago"), (1612, "a few hours ago"), (1613, "half a day ago"), (3224, "half a day ago"), (3225, "a day ago"), (6449, "a day ago"), (6450, "2 days ago"),
                      (10749, "2 days ago"), (10750, "3 days ago"), (43000, "10 days ago")):
        same("W4 gap %d" % gap, third(100, 100, gap), "That is about the same as %s." % text)
    for gap in (0, -4300):
        same("W4 no older world, gap %d" % gap, f(now([100, 0, 0, 0, 0], 86000), now([1, 9, 0, 0, 0], 86000 - gap)), ["Day 21.", "100 are alive.", W + " are all that is left."])
    same("W3 nothing alive before", f(now([60, 40, 0, 0, 0]), now([0] * 5, 4300)), ["Day 3.", "100 are alive.", W + " are 60 %.", G + " are 40 %."])
    same("W5 order and ties", f(now([10, 30, 30, 10, 20])), ["Day 3.", "100 are alive.", G + " are 30 %.", P + " are 30 %.", E + " are 20 %.", W + " are 10 %.", O + " are 10 %."])
    same("W5 rounding", f(now([125, 875, 0, 0, 0]))[2:], [G + " are 88 %.", W + " are 13 %."])
    same("W5 small and large", f(now([4, 996, 0, 0, 0]))[2:], [G + " are over 99 %.", W + " are under 1 %."])
    same("W5 one half percent", f(now([5, 995, 0, 0, 0]))[2:], [G + " are over 99 %.", W + " are 1 %."])
    same("W5 99.4", f(now([6, 994, 0, 0, 0]))[2:], [G + " are 99 %.", W + " are 1 %."])

    def trend(s, s0, n=1000):
        return [t for t in f(now([s, n - s, 0, 0, 0]), now([s0, n - s0, 0, 0, 0], 4300)) if t.startswith(W)][0]
    for s, s0, text in ((80, 70, "8 % and growing"), (80, 71, "8 % and steady"), (70, 80, "7 % and shrinking"), (71, 80, "7 % and steady"), (440, 400, "44 % and growing"), (439, 400, "44 % and steady"),
                        (360, 400, "36 % and shrinking"), (361, 400, "36 % and steady"), (15, 10, "2 % and steady"), (20, 10, "2 % and growing"), (10, 0, "1 % and growing"), (4, 14, "under 1 % and shrinking"),
                        (500, 500, "50 % and steady")):
        same("W5 trend %d from %d" % (s, s0), trend(s, s0), "%s are %s." % (W, text))
    same("W5 W6 all that is left", f(now([0, 50, 0, 0, 0]), now([20, 20, 0, 0, 10], 4300)),
         ["Day 3.", "50 are alive.", "That is about the same as a day ago.", G + " are all that is left.", W + " have died out since a day ago.", E + " have died out since a day ago."])
    same("W6 names", f(now([50, 50, 0, 0, 0]), now([40, 40, 10, 10, 0], 6450))[-2:], [P + " have died out since half a day ago.", O + " have died out since half a day ago."])
    plain = dict(now([0] * 5), ways=None, alive=1234)
    same("W8 no ways of life", f(plain, dict(plain, step=4300, alive=1000)), ["Day 3.", "1,230 are alive.", "That is 23 % more than a day ago."])
    same("W8 nothing left", f(dict(plain, alive=0)), ["Day 3.", "Nothing is alive."])
    base = ["Day 3.", "1,000 are alive.", W + " are all that is left."]
    for tied, largest, shut, text in ((0, 1, False, ["Nobody is tied to another."]), (380, 380, False, ["38 % are tied to others.", "The largest body has 380 members."]),
                                      (1000, 1000, True, ["All are tied to others.", "The largest body has 1,000 members.", "Sharing is off."]), (0, 1, True, ["Nobody is tied to another.", "Sharing is off."]),
                                      (2, 2, False, ["under 1 % are tied to others.", "The largest body has 2 members."]), (998, 5, False, ["over 99 % are tied to others.", "The largest body has 5 members."])):
        text = [t[0].upper() + t[1:] for t in text]
        same("W7 tied %d" % tied, f(now([1000, 0, 0, 0, 0], largest=largest, tied=tied, shut=shut)), base + text)
    same("W7 bonds off, shut says nothing", f(now([1000, 0, 0, 0, 0], shut=True)), base)
    a, b = now([10, 20, 30, 0, 5], largest=6, tied=12), now([10, 20, 3, 4, 5], 100, largest=2, tied=2)
    keep = copy.deepcopy((a, b))
    whole = f(a, b)
    same("the dicts stay as they were", (a, b), keep)
    same("a whole readout", whole, ["Day 3.", "65 are alive.", "That is 55 % more than 2 days ago.", P + " are 46 % and growing.", G + " are 31 % and shrinking.", W + " are 15 % and shrinking.",
                                    E + " are 8 % and shrinking.", O + " have died out since 2 days ago.", "18 % are tied to others.", "The largest body has 6 members."])
    print("READOUT OK" if not BAD else "READOUT FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
