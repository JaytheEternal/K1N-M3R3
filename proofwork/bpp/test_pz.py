# test_pz.py -- the proof of the poison option (spec PZ v1, job PZ-PROOF).
# Independent of the code it checks: every expected number below is recomputed from the rule in the brief.
# Run it with: python -B test_pz.py  (needs the GPU). One line per check; the last line is "PZ PROOF OK".
import dataclasses
import os
import subprocess
import sys

import numpy as np

import gate1_run as gr
import savegame

HERE = os.path.dirname(os.path.abspath(__file__))
TINY = dict(N=32, n0=400, capacity=30000, sun=375.0)
F = 4                 # the rule as checked: 4 channels, so genome word 1 = the poison sensitivity word
ALIVE = 5             # parts row of the alive flag
GRANT = 15            # parts row of the FIRST grant (grant rows are 15..18 when F = 4)
POISON_WORD = 1       # genome word of the poison sensitivity (gains words first, then poison, then glue)
GAIN_WORD = 0
GAIN_BYTE = 2         # family label comes from byte 2 of genome word 0 (channel 2 = gain g2)


def world(preset, poison, seed=1, k=0):
    """A fresh tiny GPU world: mut_sigma 0, forests on, 1-day forest spin-up, poison share = poison."""
    p = gr.world_params(preset, k, 0, seed, 1.0, 415, 75368, **TINY)
    p = dataclasses.replace(p, poison_f16=poison)
    return savegame.make('gpu', p)


def signed_byte(word_value, c):
    """Byte c of a uint32 genome word as a Python int in -128..127 (values >= 128 mean value - 256)."""
    b = (int(word_value) >> (8 * c)) & 0xFF
    return b - 256 if b >= 128 else b


def sensitivity(word_value):
    """[max(s_c, 0) for c in range(F)] from one poison sensitivity word, as Python ints."""
    return [max(signed_byte(word_value, c), 0) for c in range(F)]


def d_destroyed(grant, poison, s):
    """d = (((gr * poison) >> 16) * s) // 127 with gr a Python int and s the effective sensitivity."""
    return ((int(grant) * int(poison)) >> 16) * s // 127


def check(tag, ok, detail):
    """Print one line per check and return it."""
    print(("PASS " if ok else "FAIL ") + tag + ": " + detail)
    return bool(ok)


def ledger_run(preset, poison, steps, tail):
    """Step a fresh world; return (sum poison_out, bad steps, first bad step, mean n_alive over the last
    `tail` steps, number of steps run)."""
    w = world(preset, poison)
    pz = bad = 0
    alive, first_bad = [], None
    for _ in range(steps):
        r = w.step()
        pz += int(r["poison_out"])
        if int(r["error"]) != 0 or bool(r["overflow"]):
            bad += 1
            if first_bad is None:
                first_bad = ("step " + str(int(r["t"])) + " error " + str(int(r["error"]))
                             + " overflow " + str(bool(r["overflow"])))
        alive.append(int(r["n_alive"]))
    window = alive[len(alive) - tail:] if len(alive) else []
    mean = float(np.mean(window)) if window else float("nan")
    return pz, bad, first_bad, mean, len(alive)


ok = True

# ---------------------------------------------------------------- Z1: poison 0 is today
for name, want in (("test_ch.py", "CH PROOF OK"), ("test_gate1.py", "G1 PROOF OK")):
    proc = subprocess.run([sys.executable, "-B", name], cwd=HERE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
    last = lines[-1] if lines else "<no output>"
    good = proc.returncode == 0 and last == want
    ok &= check("Z1 " + name, good,
                "rc=" + str(proc.returncode) + " last line=" + repr(last))

w = world(1, 0)
g = w.genome()
nz = int(np.count_nonzero(g[:, POISON_WORD]))
ok &= check("Z1 world(1,0) genome word 1", nz == 0 and g.shape == (w.p.capacity, 3),
            "nonzero " + str(nz) + " of " + str(g.shape[0]) + " slots, shape " + str(g.shape))

# ---------------------------------------------------------------- Z2: the ledger stays whole
w = world(1, 65536)
pz = 0
tail_pz = 0
bad = 0
first = ""
for step in range(300):
    r = w.step()
    pz += int(r["poison_out"])
    if step >= 200:
        tail_pz += int(r["poison_out"])
    if int(r["error"]) != 0 or bool(r["overflow"]):
        bad += 1
        if not first:
            first = "step " + str(step) + " error " + str(int(r["error"])) + " overflow " + str(bool(r["overflow"]))
ok &= check("Z2 ledger", bad == 0 and tail_pz > 0,
            "bad steps " + str(bad) + (" (" + first + ")" if bad else "")
            + ", poison_out over steps 201-300 = " + str(tail_pz)
            + ", over all 300 = " + str(pz))

# ---------------------------------------------------------------- Z3: the arithmetic, slot by slot
w = world(1, 16384)
poison = 16384
bad_step = -1
detail = ""
sums = 0
for step in range(50):
    P0 = w.get_parts()
    alive0 = P0[ALIVE] == 1
    G0 = w.genome()                       # genes BEFORE the step: a birth may reuse a dead slot's genes
    r = w.step()
    P = w.get_parts()                     # the grant rows are never overwritten by a birth
    got = int(r["poison_out"])
    exp = 0
    mismatch = -1
    for i in np.flatnonzero(alive0):
        s = sensitivity(G0[i, POISON_WORD])
        for c in range(F):
            exp += d_destroyed(P[GRANT + c, i], poison, s[c])
    if exp != got:
        if bad_step < 0:
            bad_step = step
            i = int(np.flatnonzero(alive0)[0])
            detail = ("step " + str(step) + " expected " + str(exp) + " got " + str(got)
                      + "; slot " + str(i) + " s " + str(sensitivity(G0[i, POISON_WORD]))
                      + " gr " + [int(P[GRANT + c, i]) for c in range(F)]
                      + " word1 " + str(int(G0[i, POISON_WORD])))
        break
    sums += got
ok &= check("Z3 exact arithmetic", bad_step < 0,
            "mismatch at " + (str(bad_step) if bad_step >= 0 else "no step") + ", poison_out total "
            + str(sums) + ("" if bad_step < 0 else " -- " + detail))

# ---------------------------------------------------------------- Z4: the founders' trail
w = world(1, 4096)
g = w.genome()[:int(w.p.n0)]
bad_a = bad_b = bad_g = 0
for i in range(int(w.p.n0)):
    s = sensitivity(g[i, POISON_WORD])
    g2 = signed_byte(g[i, GAIN_WORD], GAIN_BYTE)
    even = (i % 2) == 0
    want = [0, 0, 0, 127] if even else [0, 0, 127, 0]
    if s != want:
        if even:
            bad_a += 1
        else:
            bad_b += 1
    if (g2 > 0) != even or (g2 < 0) != (not even):
        bad_g += 1
ok &= check("Z4 founders", bad_a == 0 and bad_b == 0 and bad_g == 0,
            "A slots wrong " + str(bad_a) + ", B slots wrong " + str(bad_b) + ", g2 wrong "
            + str(bad_g) + "; first four s "
            + str([sensitivity(g[i, POISON_WORD]) for i in range(4)]))

# ---------------------------------------------------------------- Z5: negative control, A only
pz, bad, first_bad, _mean, _n = ledger_run(2, 65536, 300, 150)
ok &= check("Z5 A-only world(2,65536)", pz == 0 and bad == 0,
            "poison_out sum " + str(pz) + ", bad steps " + str(bad)
            + ("" if not first_bad else " first: " + first_bad))

# ---------------------------------------------------------------- Z6: negative control, B only
pz, bad, first_bad, _mean, _n = ledger_run(3, 65536, 300, 150)
ok &= check("Z6 B-only world(3,65536)", pz == 0 and bad == 0,
            "poison_out sum " + str(pz) + ", bad steps " + str(bad)
            + ("" if not first_bad else " first: " + first_bad))

# ---------------------------------------------------------------- Z7: births per family
w = world(1, 0)
pz, ba, bb, births, bad = 0, 0, 0, 0, 0
mism = 0
first = ""
for step in range(300):
    r = w.step()
    ba += int(r["births_a"])
    bb += int(r["births_b"])
    births += int(r["births"])
    if int(r["births_a"]) + int(r["births_b"]) != int(r["births"]):
        mism += 1
        if not first:
            first = ("step " + str(step) + " a/b/births " + str(int(r["births_a"])) + "/"
                     + str(int(r["births_b"])) + "/" + str(int(r["births"])))
ok &= check("Z7 births per family", mism == 0 and ba > 0 and bb > 0,
            "births_a " + str(ba) + " births_b " + str(bb) + " births " + str(births)
            + ", mismatching steps " + str(mism) + ("" if mism == 0 else " first: " + first))

# ---------------------------------------------------------------- Z8: poison bites
pz_p, bad_p, _fb, mean_p, n_p = ledger_run(1, 65536, 2000, 500)   # steps 1501-2000 of the run
pz_o, bad_o, _fb, mean_o, n_o = ledger_run(1, 0, 2000, 500)
ok &= check("Z8 poison bites", pz_p > 0 and mean_p < mean_o,
            "poisoned poison_out " + str(pz_p) + " clean " + str(pz_o)
            + ", mean n_alive steps 1501-2000 poisoned " + ("%.2f" % mean_p)
            + " clean " + ("%.2f" % mean_o)
            + " (steps run " + str(n_p) + " and " + str(n_o) + ")")

if ok:
    print("PZ PROOF OK")
else:
    sys.exit(1)
