# Check a bob --out *.obj: is each bond socket's mating face where the traits say? (numpy only)
# Usage: python check_sockets.py creature.obj size guild sockets
import sys
import numpy as np

path, size, guild, S = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
lobes = [3, 2, 5, 4][guild]
R = 0.65 + 0.55 * size
verts, used, cur = [], set(), None
for line in open(path):
    if line.startswith("v "):
        verts.append([float(x) for x in line.split()[1:4]])
    elif line[:2] in ("o ", "g "):
        cur = line.split()[1]
    elif line.startswith("f ") and cur == "socket":
        used.update(int(t.split("/")[0]) - 1 for t in line.split()[1:])
V = np.array(verts)[sorted(used)]
if np.ptp(V[:, 1]) < np.ptp(V[:, 2]):      # exported Y-up: turn back to Z-up
    V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
worst = 0.0
for k in range(S):
    a = 90 + 360 * k / S
    t = np.radians(a)
    rim = R * (1 + 0.045 * np.cos(lobes * t) + 0.02 * np.sin(2 * t + np.radians(40)))
    want = (rim + 0.11) * np.array([np.cos(t), np.sin(t), 0])
    d = V @ np.array([np.cos(t), np.sin(t), 0])
    side = V @ np.array([-np.sin(t), np.cos(t), 0])
    mine = (d > 0) & (np.abs(side) < 0.13)
    face = V[mine & (d > d[mine].max() - 1e-4)]
    got = np.unique(face.round(6), axis=0).mean(0)
    err = np.linalg.norm(got - want)
    worst = max(worst, err)
    print("socket %d at %5.1f deg: face verts %d, centre off by %.6f" % (k, a, len(face), err))
print("worst error %.6f units = %.4f px at 1024 px" % (worst, worst * 1024 / 4.5))
