"""Evolvability test (runs/brain_rework/EVOLVABILITY.md). Offline CPU prototypes of brain rework designs; no gpu/ code.
  python -B proofwork/bg_evo.py [--n 2000] [--m 200] [--kids 20]
Each design is scored by V / L (standing variation of the food response per unit loudness), C (consistency) and M
(response change per birth, common random inputs). 'today' is asserted equal to CpuBrains.think.
"""
import argparse
import os

import numpy as np

import bg_common as bc
brain = bc.brain
I, O, SHIFT = brain.I, brain.O, brain.SHIFT
H, SEED, NOISE, CONST = 64, 1, 0, 64


class Proto:
    """CpuBrains.think plus optional reflex (W_r, >> 8) and leaky memory (h += (new - h) >> 2)."""
    def __init__(self, W, Wr, reflex, leak, rnd=1):
        self.W, self.Wr, self.reflex, self.leak = W, Wr, reflex, leak
        self.L = brain.layout(H)
        self.r = 256 if rnd == 1 else 0
        self.HS = np.zeros((W.shape[0], H), np.int32)

    def think(self, slots, X):
        L = self.L
        slots = np.asarray(slots, np.int64)
        n = slots.size
        Wb = self.W[slots]
        x = np.asarray(X, np.int64).reshape(n, I)
        h = self.HS[slots].astype(np.int64)
        win = Wb[:, L["OFF_WIN"]:L["OFF_WHH"]].view(np.int8).reshape(n, I // 4, H, 4).transpose(0, 1, 3, 2).reshape(n, I, H).astype(np.int64)
        whh = Wb[:, L["OFF_WHH"]:L["OFF_WOUT"]].view(np.int8).reshape(n, H // 4, H, 4).transpose(0, 1, 3, 2).reshape(n, H, H).astype(np.int64)
        wout = Wb[:, L["OFF_WOUT"]:L["OFF_BH"]].view(np.int8).reshape(n, H // 4, O, 4).transpose(0, 1, 3, 2).reshape(n, H, O).astype(np.int64)
        bh = Wb[:, L["OFF_BH"]:L["OFF_BO"]].view(np.int32).astype(np.int64)
        bo = Wb[:, L["OFF_BO"]:L["BW"]].view(np.int32).astype(np.int64)
        hn = np.clip((bh + np.einsum("ni,nih->nh", x, win) + np.einsum("nk,nkh->nh", h, whh) + self.r) >> SHIFT, -127, 127)
        if self.leak:
            hn = h + ((hn - h) >> 2)
        pre = (bo + np.einsum("nk,nko->no", hn, wout) + self.r) >> SHIFT
        if self.reflex:
            pre = pre + (np.einsum("ni,nio->no", x, self.Wr[slots].astype(np.int64)) >> 8)
        self.HS[slots] = hn.astype(np.int32)
        return np.clip(pre, -127, 127).astype(np.int32)


def twin(W, Wr, reflex, leak):
    return Proto(np.concatenate([W, W]), np.concatenate([Wr, Wr]), reflex, leak)


def mutate(W, Wr, big, rng, key):
    """Children of parents W / Wr: today's mutation (CpuBrains.copy_mutate, p 655/65536, +-4) + optional big steps."""
    m = W.shape[0]
    B = brain.CpuBrains(H, 2 * m, SEED, gain100=0)
    B.W[:m] = W
    B.copy_mutate(np.arange(m, 2 * m), np.arange(m), key, 655, 4)
    Wc = B.W[m:].copy()
    nb = B.L["OFF_BH"]
    Wrc = Wr.astype(np.int64).copy()
    hit = rng.random(Wrc.shape) < 655 / 65536.0
    Wrc = np.where(hit, np.clip(Wrc + rng.integers(-4, 5, Wrc.shape), -127, 127), Wrc)
    if big:
        b8 = Wc[:, :nb].view(np.int8).astype(np.int64)
        hb = rng.random(b8.shape) < 0.01
        b8 = np.where(hb, np.clip(b8 + rng.integers(-32, 33, b8.shape), -127, 127), b8)
        Wc[:, :nb] = np.ascontiguousarray(b8.astype(np.int8)).view(np.uint32)
        hr = rng.random(Wrc.shape) < 0.01
        Wrc = np.where(hr, np.clip(Wrc + rng.integers(-32, 33, Wrc.shape), -127, 127), Wrc)
    return Wc, Wrc.astype(np.int8)


def quiz(W, Wr, reflex, leak, shift, dsamp, seed_inputs, trials=24):
    """Per brain: mean r, sd of r over trials, loudness. Same seed_inputs -> same input stream (common random numbers)."""
    n = W.shape[0]
    B = twin(W, Wr, reflex, leak)
    rng = np.random.default_rng(seed_inputs)
    A_, T_ = np.arange(n), np.arange(n, 2 * n)

    def inputs():
        X = np.zeros((n, I), np.int64)
        r0 = rng.integers(-127, 128, n)                       # same draws as bg_common.responses (slot 0 noise)
        X[:, 0] = np.trunc(r0 * NOISE / 127.0).astype(np.int64)
        X[:, 3] = CONST
        for c in (1, 2):
            X[:, c] = rng.choice([-1, 1], n) * bc.sense(rng.choice(dsamp, n), shift)
        return X
    loud = np.zeros(n)
    for _ in range(16):
        o = B.think(A_, inputs())
        loud += (np.abs(o[:, 0]) + np.abs(o[:, 1])) / 2.0
    loud /= 16
    diffs, svals = np.zeros((trials, n)), np.zeros((trials, n))
    for k in range(trials):
        axis = 1 + (k % 2)
        B.HS[T_] = B.HS[A_]
        X = inputs()
        s = bc.sense(rng.choice(dsamp, n), shift)
        sg = 1 if (k // 2) % 2 == 0 else -1
        Xp, Xm = X.copy(), X.copy()
        Xp[:, axis] = sg * s
        Xm[:, axis] = -sg * s
        oa = B.think(A_, Xp)[:, axis - 1].astype(np.int64)
        ot = B.think(T_, Xm)[:, axis - 1].astype(np.int64)
        diffs[k] = sg * (oa - ot) / 2.0
        svals[k] = s
    ps = np.where(svals > 0, diffs / np.maximum(svals, 1), 0.0)
    cs = np.where(ps.std(0) > 0, np.abs(ps.mean(0)) / np.maximum(ps.std(0), 1e-9), np.inf)
    quiz.last_cs = cs
    return diffs.mean(0), diffs.std(0), loud


def selfcheck(W, dsamp):
    """'today' prototype == CpuBrains.think, and the bg_common quiz gives the same r (checks that can fail)."""
    n = 300
    P = Proto(W[:n].copy(), np.zeros((n, I, O), np.int8), False, False)
    B = brain.CpuBrains(H, n, SEED, gain100=0, rnd=1)
    B.W[:] = W[:n]
    rng = np.random.default_rng(3)
    for _ in range(5):
        X = rng.integers(-127, 128, (n, I))
        assert np.array_equal(P.think(np.arange(n), X), B.think(np.arange(n), X)), "prototype differs from CpuBrains"
    r1, _, _ = quiz(W[:n], np.zeros((n, I, O), np.int8), False, False, 10, dsamp, 99)
    r2, _ = bc.responses(bc.twin_table(W[:n], H, SEED, 1), n, dsamp, NOISE, CONST, 10, np.random.default_rng(99))
    assert np.allclose(r1, r2), "quiz differs from bg_common.responses"
    # the options must actually act (a planted no-op would pass the equality checks above)
    Wr1 = np.random.default_rng(5).integers(-32, 33, (n, I, O)).astype(np.int8)
    P0 = Proto(W[:n].copy(), Wr1, False, False)
    Pl = Proto(W[:n].copy(), Wr1, False, True)
    Pr = Proto(W[:n].copy(), Wr1, True, False)
    outs = [[], [], []]
    for _ in range(3):
        X = rng.integers(-127, 128, (n, I))
        for k, Pk in enumerate((P0, Pl, Pr)):
            outs[k].append(Pk.think(np.arange(n), X))
    assert not np.array_equal(outs[0], outs[1]), "leak changes nothing"
    assert not np.array_equal(outs[0], outs[2]), "reflex changes nothing"
    print("SELFCHECK OK: today == CpuBrains.think; quiz == bg_common.responses; leak and reflex both act")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--m", type=int, default=200)
    ap.add_argument("--kids", type=int, default=20)
    a = ap.parse_args()
    dsamp = bc.felt_slopes()
    W = bc.founder_weights(a.n, SEED)
    Wr = np.random.default_rng(42).integers(-32, 33, (a.n, I, O)).astype(np.int8)
    selfcheck(W, dsamp)
    designs = [("today", False, False, False, 10), ("tune", False, False, False, 8), ("reflex", True, False, False, 10),
               ("leak", False, True, False, 10), ("reflex+leak", True, True, False, 10),
               ("reflex+leak+big", True, True, True, 10)]
    rows = []
    for name, rf, lk, big, sh in designs:
        r, sd, loud = quiz(W, Wr, rf, lk, sh, dsamp, 1001)
        quiz.last_cs_founders = quiz.last_cs
        C = np.where(sd > 0, np.abs(r) / np.maximum(sd, 1e-9), np.inf)
        V, L = float(r.std()), float(loud.mean())
        par = np.repeat(np.arange(a.m), a.kids)
        Wc, Wrc = mutate(W[par], Wr[par], big, np.random.default_rng(7), 0x5EED)
        rp, _, _ = quiz(W[par], Wr[par], rf, lk, sh, dsamp, 2002)
        rc, _, _ = quiz(Wc, Wrc, rf, lk, sh, dsamp, 2002)
        M = float(np.abs(rc - rp).mean())
        cs = quiz.last_cs_founders
        rows.append((name, V, L, V / L, float(np.median(C[np.isfinite(C)])), M, float(np.median(cs[np.isfinite(cs)]))))
        print("%-16s V %6.2f  L %6.1f  V/L %.4f  C %5.2f  M %6.3f  C_s %5.2f" % rows[-1], flush=True)
    base = rows[0][3]
    ok = [r_ for r_ in rows if r_[4] >= 2 and r_[5] >= 0.3 and r_[3] >= 2 * base]
    pick = max(ok, key=lambda r_: r_[3])[0] if ok else None
    lines = ["", "## Result (bg_evo.py, %d founders, M on %d x %d)" % (a.n, a.m, a.kids), "",
             "| design | V | L | V/L | V/L vs today | C median | M | C_s (added, not in the rule) |", "|---|---|---|---|---|---|---|---|"]
    for r_ in rows:
        lines.append("| %s | %.2f | %.1f | %.4f | %.2fx | %.2f | %.3f | %.2f |" % (r_[0], r_[1], r_[2], r_[3], r_[3] / base, r_[4], r_[5], r_[6]))
    if pick:
        lines.append("\nPICK by the read rule: **%s**" % pick)
    elif not any(r_[4] >= 2 for r_ in rows):
        lines.append("\nNO PICK: no design reaches C >= 2 (read-rule break; leak strength is the next question)")
    else:
        lines.append("\nNO PICK: no design with C >= 2 and M >= 0.3 reaches 2x today's V/L (brain design is not the bottleneck)")
    text = "\n".join(lines) + "\n"
    print(text)
    out = os.path.normpath(os.path.join(bc.HERE, "..", "runs", "brain_rework", "EVOLVABILITY.md"))
    with open(out, "a", encoding="utf-8") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()
