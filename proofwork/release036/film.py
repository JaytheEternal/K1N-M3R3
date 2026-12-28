"""The 0.3.6 film: 20 seconds in one take, drawn by the viewer's own painter (Quality look, as start.py opens it), from the start.py
world. python film.py stills | film   Camera: a direction on the globe and a zoom; the world steps slower the closer we are."""
import os, sys, time, subprocess; sys.path.insert(0, os.getcwd()); import kin_tmp; kin_tmp.use()
import numpy as np, globe_cpu as gc, look, savegame; from PIL import Image
OUT = "F:/Kinmere-data/release036"; STILLS = sys.argv[1] == "stills"; FPS = 30
P = __import__("globe_geom").pos_to_dir; N = 64
sqdir = lambda q: P(q // N**2, q // N % N, q % N, N)
w = savegame.load(OUT + "/start.kin")[0]; lp = look.LookPainter(w, refresh=30); assert w.t == 28600
az = lambda v: np.degrees(np.arctan2(v[1], v[0])); la = lambda v: np.degrees(np.arcsin(v[2]))
T1 = sqdir(10021)
FA = np.load(OUT + "/grove.npz")["falls"]; T3 = min((sqdir(int(r[1])) for r in FA if r[0] == 29326), key=lambda c: -c @ T1)
END = [float(x) for x in (sys.argv[2].split(",") if len(sys.argv) > 2 else (la(T3) + .3, az(T3) + .9))]
sun0 = np.array(gc.sun_vector(w.p, 28600), float); side = np.sign((az(sun0) - az(T1) + 180) % 360 - 180)
# (second, step, lat, lon, log2 zoom)
Z = np.log2; K = [(0, 28600, 24, az(T1) + 78 * side, Z(.52)), (3.6, 28840, 18, az(T1) + 32 * side, Z(.56)), (7.6, 29012, la(T1), az(T1), Z(8)),
     (10.6, 29102, la(T1), az(T1), Z(9.5)), (13.0, 29320, la(T3), az(T3), Z(9)), (15.2, 29386, la(T3), az(T3), Z(10.5)), (20, 29386, *END, Z(25))]
K = np.array(K, float)
def at(s):   # smooth through the keys (monotone cubic), so that nothing ever jumps or swings past a key
    x, y = K[:, 0], K[:, 1:]; h = np.diff(x)[:, None]; m = np.diff(y, axis=0) / h; d = np.zeros_like(y)
    same = m[:-1] * m[1:] > 0; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    with np.errstate(all="ignore"): d[1:-1] = np.where(same, (w1 + w2) / (w1 / m[:-1] + w2 / m[1:]), 0)
    d[0, 0], d[0, 2], d[-1] = m[0, 0], m[0, 2], m[-1] * .5
    i = min(max(np.searchsorted(x, s, "right") - 1, 0), len(x) - 2); H = x[i + 1] - x[i]; u = (s - x[i]) / H
    return (2*u**3 - 3*u**2 + 1) * y[i] + (u**3 - 2*u**2 + u) * H * d[i] + (3*u**2 - 2*u**3) * y[i + 1] + (u**3 - u**2) * H * d[i + 1]
def paint(lat, lon, lz, creatures=True):
    sun = np.array(gc.sun_vector(w.p, w.t), float); sun /= np.linalg.norm(sun); D = 1920; a = D / 2 ** lz
    im = lp.paint("sphere", 10, sun, dim=1.0, yaw=lon - az(sun), pitch=lat, window=(D/2 - a/2, D/2 - a/2, D/2 + a/2, D/2 + a/2), quality=True, forest=.5, creatures=creatures)
    return np.ascontiguousarray(im[420:1500])
frames = [440, 456, 480, 500, 520, 540, 560, 599] if STILLS else range(20 * FPS)
if not STILLS:
    import imageio_ffmpeg
    ff = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT + "/kinmere-0.3.6-film-3.mp4"], stdin=subprocess.PIPE)
t0 = time.time(); prev = None; F = w.forest
for k in frames:
    st, lat, lon, lz = at(k / FPS)
    for a, b, s0 in ((228, 318, 29012), (390, 456, 29320)):   # around the bursts: exactly one step a picture
        if a <= k < b: st = s0 + k - a
    if k >= 456: st = 29386   # paused, as with the space bar: this close, one step moves a creature a sixth of the picture's height
    while w.t < int(st):
        L = w.step(); assert L["error"] == 0 and not L["overflow"]
        if w.t in (29024, 29026) and STILLS: Image.fromarray(paint(la(T1), az(T1), 3, False)).save(OUT + "/bare-%d.png" % w.t)
    im = paint(lat, lon, lz)
    if STILLS: Image.fromarray(im).save(OUT + "/still-%03d.png" % k); print(k, "step", w.t, "zoom %.1f" % 2 ** lz, flush=True)
    else: ff.stdin.write(im.tobytes())
if not STILLS: ff.stdin.close(); print("encoder", ff.wait())
if STILLS:   # where are large bodies near the end of the film? (for the last close-up)
    X = w.get_parts(); a = np.flatnonzero(X[gc.ROW_ALIVE] == 1); f = X[gc.ROW_FACE][a].astype(int)
    q = (f * N + (X[gc.ROW_PU][a] >> 16)) * N + (X[gc.ROW_PV][a] >> 16); C = sqdir(np.arange(6 * N * N)); n = np.bincount(q, minlength=6 * N * N)
    near = np.flatnonzero(C @ T1 > np.cos(5 * np.pi / 2 / N)); print("crowded squares near:", [(int(s), int(n[s]), round(float(la(C[s])), 1), round(float(az(C[s])), 1)) for s in near[np.argsort(-n[near])][:14]])
    S = [Image.open(OUT + "/still-%03d.png" % k).resize((640, 360)) for k in frames] + [Image.open(OUT + "/bare-%d.png" % t).resize((640, 360)) for t in (29024, 29026)]
    sh = Image.new("RGB", (640 * 4, 360 * 4)); [sh.paste(s, (i % 4 * 640, i // 4 * 360)) for i, s in enumerate(S)]; sh.save(OUT + "/sheet.png")
print("FILM DONE %.0f s" % (time.time() - t0))
