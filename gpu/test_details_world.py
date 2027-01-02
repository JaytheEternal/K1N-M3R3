# test_details_world.py -- looking changes nothing: two equal worlds, one watched through the sentence on top and the
# Details text after every step, the other not, stay the same in every part. On the processor, so it needs no card.

import hashlib

import numpy as np

import details
import globe_cpu as gc
import viewer

STEPS = 60
FAILS = 0


def check(ok, name):
    global FAILS
    print(("OK   " if ok else "FAIL ") + name)
    FAILS += not ok


def make():
    import argparse
    return viewer.Viewer(argparse.Namespace(world="cpu", painter=None, N=16, F=4, n0=200, cap=4000, brains=0, sun=500.0, seed=3, pct=99.9,
                                            px=2, headless=True, menutest=False, frames=1, out="", brain_H=64, brain_gain=0, brain_senses=0,
                                            brain_noise=127, brain_round=0, brain_const=0, sense_shift=10, brain_table="", energy_cap=0.0,
                                            taxis=0.5))


def prints(world):
    """One number for the whole world: a hash over the step, the energy, every creature and all the ground."""
    h = hashlib.sha256()

    for name, x in (("step", world.t), ("energy", world.total()), ("creatures", world.get_parts()), ("ground", world.get_field()),
                    ("spacing", world.spacing), ("touch", -1 if world.touch is None else world.touch)):
        x = np.asarray(x)
        h.update(f"{name}|{x.dtype}|{x.shape}|".encode() + x.tobytes())
    return h.hexdigest()


a, b = make(), make()
check(prints(a.world) == prints(b.world), "both start the same")
seen = set()
for _ in range(STEPS):
    a.single_step()
    b.single_step()
    b.refresh_readout()                     # the worker's own reading, as in the window
    seen.add(details.top_line(b.top_facts()))
    text = dict((n, x) for _, rows in details.groups(b.details_facts("")) for n, x in rows)
L = b.ledger
check(prints(a.world) == prints(b.world),
      f"after {STEPS} steps the watched world is the same, byte for byte")
check(a.world.t == STEPS and prints(a.world) != prints(make().world), "the worlds did change meanwhile (the hash can tell)")
check(len(seen) > 1, "the sentence moved with the world")
alive = int((b.world.get_parts()[gc.ROW_ALIVE] == 1).sum())
check((text["Alive now"], text["Steps so far"], text["Born in the last step"], text["Died in the last step"])
      == (f"{alive:,}", f"{b.world.t:,}", f"{L['births']:,}", f"{L['deaths']:,}"), "the numbers are the world's own")
print("DETAILS WORLD OK" if not FAILS else f"DETAILS WORLD FAILED {FAILS}")
raise SystemExit(1 if FAILS else 0)
