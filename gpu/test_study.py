# test_study.py -- the numbers, sentences and scales of the Study tab's graphs (study.py). No window, no world, no card.
import collections
import sys
import types

import study as st

BAD = []


def check(name, got, want):
    ok = got == want
    print("OK  " if ok else "FAIL", name, "" if ok else f"\n     got  {got!r}\n     want {want!r}")
    if not ok:
        BAD.append(name)


# ---- numbers
for x, text in ((0, "0"), (7, "7"), (374210, "374,210"), (80882300, "80.9 million"), (-80882300, "-80.9 million"), (1e6, "1 million"), (999960, "1 million"),
                (2.5e9, "2.5 billion"), (3e12, "3 trillion"), (12.34, "12.3"), (3.5, "3.5"), (0.25, "0.25"), (0.001, "less than 0.01"), (999.96, "1,000"),
                (-0.001, "just below 0"), (100.0, "100")):
    check(f"tidy {x}", st.tidy(x), text)
bad = [x for e in range(-6, 15) for x in (1.2345678 * 10.0 ** e, -9.99999 * 10.0 ** e) if "e" in st.tidy(x).replace("less than", "").replace("below", "")
       .replace("trillion", "")]
check("never 8e+07", bad, [])

# ---- scales
check("ticks", st.ticks(0, 19100), [0, 5000, 10000, 15000])
check("ticks of a flat row", st.ticks(5, 5), [5])
off = []
for lo, hi in ((0, 1), (0, 3), (-7, 12), (0, 8.09e7), (330000, 374000), (0.001, 0.0042), (0, 1e13)):
    got = st.ticks(lo, hi)
    if not (2 <= len(got) <= 5 and all(lo - 1e-6 * (hi - lo) <= g <= hi + 1e-6 * (hi - lo) for g in got)):
        off.append((lo, hi, got))
check("two to five lines, all inside", off, [])
check("a graph starts at 0", st.span_of([[10, 100]])[0], 0)
check("but a high flat row fills its graph", st.span_of([[900, 1000]])[0] > 850, True)
check("a row of zeros has room", st.span_of([[0, 0]])[1] > 0, True)
mid, low, high = st.squeeze([0] * 500 + [99] + [0] * 499, 50)
check("no peak is lost", (len(mid), max(high), min(low)), (50, 99, 0))
check("a short row is left alone", st.squeeze([1, 2], 50)[0], [1, 2])

# ---- sentences
Q = 1000
rows = lambda *r: [(i, *x) for i, x in enumerate(r)]      # noqa: E731
check("empty", st.titles([], 4300, []), ["No step has run yet"] * 3 + ["Speed: not measured yet"])
check("growing", st.titles(rows((10, 5, 1, 900, 10, 20), (14, 5, 1, 900, 10, 20)), 4300, [(0, 12.34)]),
      ["14 creatures are alive", "More creatures were born than died", "The world is storing energy", "12.3 steps a second"])
check("shrinking", st.titles(rows((1, 0, 9, 10, 500, 20)), 4300, [(0, 1)])[:3],
      ["1 creature is alive", "More creatures died than were born", "The world is losing energy"])
check("even", st.titles(rows((0, 100, 101, 100, 50, 51)), 4300, [])[:3], ["Nothing is alive", "Births and deaths are about even", "Energy in and out are about even"])
check("nothing", st.titles(rows((0, 0, 0, 0, 0, 0)), 4300, [])[1:3], ["Nobody was born or died", "No energy moves"])

# ---- what the graphs get from the viewer
v = types.SimpleNamespace(HISTORY=collections.deque(rows((10, 5, 1, 900, 10, 20), (14, 6, 2, 800, 30, 40))), SAMPLES=collections.deque([(0.0, 50.0), (1.0, 60.0)]),
                          world=types.SimpleNamespace(p=types.SimpleNamespace(day_steps=4300, Q=Q)), params=None)
got = st.facts(v)
check("four graphs, seven lines", [[k for k, _, _ in g["lines"]] for g in got], [["alive"], ["born", "died"], ["sun", "decay", "living"], ["speed"]])
check("counts as they are", [r for g in got[:2] for _, _, r in g["lines"]], [[10, 14], [5, 6], [1, 2]])
check("energy in units", [r for _, _, r in got[2]["lines"]], [[0.9, 0.8], [0.01, 0.03], [0.02, 0.04]])
check("every line has a colour in both looks", all(k in c for c in st.LINES.values() for g in got for k, _, _ in g["lines"]), True)

# ---- time
x = list(range(0, 3000))
check("hours of the world", [w for _, w in st.time_marks(x, 4300, 4)], ["day 1", "06:00", "12:00"])
check("seconds ago", [w for _, w in st.time_marks([float(i) for i in range(21)], None, 4)], ["now", "10 s ago", "20 s ago"])
check("one point has no time", st.time_marks([5], 4300, 4), [])
check("places", (st.grid_of(400, 900), st.grid_of(1400, 300), st.grid_of(900, 500)), ((1, 4), (4, 1), (2, 2)))

print("STUDY OK" if not BAD else "STUDY FAILED %d" % len(BAD))
sys.exit(1 if BAD else 0)
