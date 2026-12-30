# switch_read.py -- reads the four switched days by the rules of switch-day.md. CPU only. python -B PROJECTS/clouds/switch_read.py FIRST_LOOK_FOLDER SWITCH_FOLDER
import json, sys
import numpy as np
first, switch = sys.argv[1:3]


def num(d):
    """(speed under shade / in bright sun, deaths per sun eater per day under shade, the same in bright sun)"""
    (n0, v0), (n1, v1) = d["speed"]
    q = np.array(d["dead"])[1:3].sum((0, 2))
    return v0 / n0 / (v1 / n1), 4300 * q[2] / n0, 4300 * q[4] / n1


def load(folder, name):
    return json.load(open("%s/%s-cday.json" % (folder, name)))


for w in ("mixed", "spec"):
    base = num(load(first, w + "-clear"))[0]
    print("\n%s: speed ratio of the clear world %.3f; gap = ratio minus this, in hundredths" % (w, base))
    rows = [(s, load(first, "%s-%s" % (w, s))) for s in ("clear", "luck", "drift")]
    rows += [("clear, clouds ON", load(switch, w + "-clear-on")), ("drift, clouds OFF", load(switch, w + "-drift-off"))]
    for name, d in rows:
        r, a, b = num(d)
        print("%-18s ratio %.3f  gap %+5.1f  deaths shade %.1f sun %.1f  times %.2f" % (name, r, 100 * (r - base), a, b, a / b), end="")
        print("   by fifths of the day:", " ".join("%+.1f" % (100 * (num(f)[0] - base)) for f in d["fifths"]) if "fifths" in d else "")
