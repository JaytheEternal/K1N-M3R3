"""Offline: size of each part of the hidden-layer sum in founder brains (Step-A settings, H64, gain 0)."""
import sys
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import numpy as np, bg_common as bc
brain = bc.brain
n, H, seed = 2000, 64, 1
d = bc.felt_slopes()
B = bc.twin_table(bc.founder_weights(n, seed), H, seed, 1)
rng = np.random.default_rng(7)
L = B.L
Wb = B.W[:n]
win = Wb[:, L["OFF_WIN"]:L["OFF_WHH"]].view(np.int8).reshape(n, 16, H, 4).transpose(0, 1, 3, 2).reshape(n, 64, H).astype(np.int64)
whh = Wb[:, L["OFF_WHH"]:L["OFF_WOUT"]].view(np.int8).reshape(n, H // 4, H, 4).transpose(0, 1, 3, 2).reshape(n, H, H).astype(np.int64)
bh = Wb[:, L["OFF_BH"]:L["OFF_BO"]].view(np.int32).astype(np.int64)
A = np.arange(n)
def X():
    x = np.zeros((n, 64), np.int64); x[:, 3] = 64
    for c in (1, 2):
        x[:, c] = rng.choice([-1, 1], n) * bc.sense(rng.choice(d, n), 10)
    return x
parts = {"sense (slots 1-2)": [], "const (slot 3)": [], "bias": [], "memory loop": []}
sat = []
for k in range(40):
    x = X()
    h = B.HS[:n].astype(np.int64)
    if k >= 16:
        xs = x.copy(); xs[:, [0, 3]] = 0
        parts["sense (slots 1-2)"].append(np.abs(np.einsum("ni,nih->nh", xs, win)).mean())
        xc = np.zeros_like(x); xc[:, 3] = 64
        parts["const (slot 3)"].append(np.abs(np.einsum("ni,nih->nh", xc, win)).mean())
        parts["bias"].append(np.abs(bh).mean())
        parts["memory loop"].append(np.abs(np.einsum("nk,nkh->nh", h, whh)).mean())
        sat.append((np.abs(h) == 127).mean())
    B.think(A, x)
print("mean |contribution| to a hidden neuron, before the >> 9 (one output unit = 512):")
for k, v in parts.items():
    print("  %-18s %9.0f  (= %6.1f units after >> 9)" % (k, np.mean(v), np.mean(v) / 512))
print("share of memory neurons pinned at +-127: %.1f %%" % (100 * np.mean(sat)))
