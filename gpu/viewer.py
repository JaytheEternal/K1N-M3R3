# viewer.py -- Kinmere live viewer (Phase A): tkinter GUI over snap_globe.render.
# Python 3.13; tkinter, PIL (Image, ImageTk), numpy, time, argparse, collections.

import argparse
import collections
import os
import sys
import threading
import time

import numpy as np
from PIL import Image, ImageTk

import globe_cpu as gc
import snap_globe as sg
import painter

# (steps per tick, max real steps per second or None). The first 5 are SLOW levels (Owner 12/9: x1 too fast to watch).
LEVELS = [(1, 1), (1, 2), (1, 5), (1, 10), (1, 20),
          (1, None), (2, None), (4, None), (8, None), (16, None), (32, None), (64, None)]
DEFAULT_LEVEL = 5                                   # x1, as before


def make_world(kind, p):
    if kind == "gpu":
        import globe_gpu
        return globe_gpu.GpuGlobe(p)
    return gc.CpuGlobe(p)


class Viewer:
    def __init__(self, args, root=None):
        self.args = args
        self.root = root
        self.params = gc.GlobeParams(N=args.N, F=args.F, n0=args.n0,
                                     capacity=args.cap, seed=args.seed,
                                     sun_total=args.sun)
        self.world = make_world(args.world, self.params)
        # Painter selection: explicit --painter, else gpu for a gpu world,
        # cpu otherwise. The gpu painter requires a gpu world.
        self.painter_name = args.painter if args.painter else (
            "gpu" if args.world == "gpu" else "cpu")
        if self.painter_name == "gpu" and args.world != "gpu":
            print("--painter gpu requires --world gpu; using cpu painter",
                  file=sys.stderr)
            self.painter_name = "cpu"
        refresh = 1 if getattr(args, "headless", False) else 30
        self.painter = (painter.GpuPainter(self.world, refresh=refresh)
                        if self.painter_name == "gpu" else None)
        self.last_render_ms = 0.0
        self.step = 0
        self.paused = True       # Owner 12/9: start paused (SPACE starts the sim)
        self.speed_idx = DEFAULT_LEVEL
        self.speed, self.rate_cap = LEVELS[DEFAULT_LEVEL]
        self.last_step_t = 0.0                      # perf_counter time of the last stepping
        self.rate_t0 = time.perf_counter()          # real-rate window start
        self.rate_n = 0                             # steps done in the window
        self.view = "net"
        self.hue = "relative"
        self.show_graphs = True
        self.pct = args.pct
        self.HISTORY = collections.deque(maxlen=3000)
        self.SAMPLES = collections.deque(maxlen=3000)   # (time, steps/s)
        self.ledger = None
        self.last_sps = 0.0
        self.last_draw = 0.0
        self.current_frame = None
        self.photo = None
        self.lock = threading.Lock()
        self.running = True
        self.latest = None
        self.step_once = False
        self.zoom = 1.0          # 1.0 .. 16.0
        self.yaw = sg.SPHERE_YAW        # sphere camera azimuth (degrees)
        self.pitch = sg.SPHERE_PITCH    # sphere camera elevation (degrees)
        self.auto_rotate = True         # slow sphere spin until a click
        self.dim = 0.5                   # ground brightness multiplier
        self.cx = 0.5            # view centre, fraction of the frame width
        self.cy = 0.5            # view centre, fraction of the frame height
        self.shapes = True       # creature symbols when zoomed in (key c)
        self.shown_wh = (1, 1)   # size of the shown picture inside the label
        if args.px:
            self.px = args.px
        else:
            w, h = self.screen_size()
            self.px = max(1, min((w - 560) // (4 * args.N), (h - 200) // (3 * args.N)))

    def screen_size(self):
        if self.args.headless:
            return 1920, 1080
        if self.root is not None:
            return self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        import tkinter as tk
        r = tk.Tk()
        r.withdraw()
        w, h = r.winfo_screenwidth(), r.winfo_screenheight()
        r.destroy()
        return w, h

    def append_ledger(self, L):
        self.step += 1
        self.ledger = L
        self.HISTORY.append((L["t"], L["n_alive"], L["births"], L["deaths"],
                             L["sun_in"], L["decay_out"], L["metabolism_out"],
                             L["error"]))

    def single_step(self):
        self.append_ledger(self.world.step())

    def faster(self):
        if self.speed_idx < len(LEVELS) - 1:
            self.speed_idx += 1
            self.speed, self.rate_cap = LEVELS[self.speed_idx]

    def slower(self):
        if self.speed_idx > 0:
            self.speed_idx -= 1
            self.speed, self.rate_cap = LEVELS[self.speed_idx]

    def speed_label(self):
        return f"{self.rate_cap}/s" if self.rate_cap is not None else f"x{self.speed}"

    def toggle_view(self):
        order = ["net", "map", "sphere"]
        self.view = order[(order.index(self.view) + 1) % len(order)]

    def toggle_hue(self):
        self.hue = "absolute" if self.hue == "relative" else "relative"

    def toggle_graphs(self):
        self.show_graphs = not self.show_graphs

    def render_frame(self):
        """Render one frame; gpu uses painter.GpuPainter, cpu uses sg.render."""
        t0 = time.perf_counter()
        if self.painter_name == "gpu":
            sun = np.array(gc.sun_vector(self.world.p, self.world.t), float)
            n = float(np.linalg.norm(sun))
            if n > 0.0:
                sun = sun / n
            N = self.world.p.N
            px = self.px
            if self.view == "net":
                W, H = 4 * N * px, 3 * N * px
            elif self.view == "map":
                W, H = 4 * N * px, 2 * N * px
            else:  # sphere
                W = H = 3 * N * px
            box = self.crop_box(W, H)
            arr = self.painter.paint(self.view, self.px, sun,
                                     dim=self.dim, pct=self.pct,
                                     yaw=self.yaw, pitch=self.pitch,
                                     dots=True, hue=self.hue,
                                     window=box, shapes=self.shapes)
            frame = Image.fromarray(arr)
            if box is not None:
                frame.info["windowed"] = True
        else:
            frame = sg.render(self.world, self.view, self.pct, self.px,
                               self.hue, yaw=self.yaw, pitch=self.pitch,
                               dim=self.dim)
        self.last_render_ms = (time.perf_counter() - t0) * 1000.0
        return frame

    def tick(self):
        now = time.perf_counter()
        if not self.paused:
            if self.rate_cap is None or now - self.last_step_t >= 1.0 / self.rate_cap:
                if self.rate_cap is None or now - self.last_step_t > 2.0 / self.rate_cap:
                    self.last_step_t = now                  # first step, or fell behind: restart the clock
                else:
                    self.last_step_t += 1.0 / self.rate_cap  # exact average rate (no drift)
                for _ in range(self.speed):
                    self.append_ledger(self.world.step())
                self.rate_n += self.speed
            dt = now - self.rate_t0                 # REAL rate: steps / wall time (stepping + drawing)
            if dt >= (0.5 if self.rate_cap is None else max(0.5, 5.0 / self.rate_cap)):
                self.last_sps = self.rate_n / dt
                self.SAMPLES.append((time.time(), self.last_sps))
                self.rate_t0 = now
                self.rate_n = 0
        else:
            self.rate_t0 = now                      # do not count paused time
            self.rate_n = 0
        frame = self.render_frame()
        self.current_frame = frame
        return frame

    def worker(self):
        """Background render loop: the GUI thread never calls world methods."""
        while self.running:
            if self.step_once:
                self.step_once = False
                self.single_step()
                frame = self.render_frame()
            else:
                frame = self.tick()
            with self.lock:
                self.latest = frame
            if self.paused:
                time.sleep(0.05)

    # ------------------------------------------------------------ zoom / pan

    def _clamp(self):
        """Keep the view centre so the zoomed box stays inside the frame."""
        m = 0.5 / self.zoom
        self.cx = max(m, min(1.0 - m, self.cx))
        self.cy = max(m, min(1.0 - m, self.cy))

    def crop_box(self, W, H):
        """The zoom crop box (x0, y0, x1, y1) in frame pixels, or None at zoom 1."""
        if self.zoom == 1.0:
            return None
        self._clamp()
        cw, ch = W / self.zoom, H / self.zoom
        x0 = int(self.cx * W - cw / 2)
        y0 = int(self.cy * H - ch / 2)
        return (x0, y0, int(x0 + cw), int(y0 + ch))

    def view_of(self, frame):
        """Crop + scale frame to the current zoom/centre; same size as frame."""
        if frame.info.get("windowed"):
            return frame          # GPU already painted the zoomed area
        box = self.crop_box(*frame.size)
        if box is None:
            return frame
        return frame.crop(box).resize(frame.size, Image.NEAREST)

    def zoom_at(self, factor, fx=None, fy=None):
        """Zoom by factor (clamped to 1..16). With fx, fy (fraction 0..1 of the
        shown picture) keep the point under the mouse fixed."""
        old = self.zoom
        new = max(1.0, min(16.0, old * factor))
        if fx is not None and fy is not None and new != old \
                and self.current_frame is not None:
            W, H = self.current_frame.size
            m = 0.5 / old
            cx = max(m, min(1.0 - m, self.cx))
            cy = max(m, min(1.0 - m, self.cy))
            cw0, ch0 = W / old, H / old
            px = cx * W - cw0 / 2 + fx * cw0          # frame point under mouse
            py = cy * H - ch0 / 2 + fy * ch0
            cw1, ch1 = W / new, H / new
            self.cx = (px - fx * cw1 + cw1 / 2) / W   # keep the point under the mouse
            self.cy = (py - fy * ch1 + ch1 / 2) / H
        self.zoom = new
        self._clamp()

    def pan(self, dx, dy):
        """Move the view centre by dx, dy (fractions of the frame), then clamp."""
        self.cx += dx / self.zoom
        self.cy += dy / self.zoom
        self._clamp()

    def reset_view(self):
        self.zoom = 1.0
        self.cx = 0.5
        self.cy = 0.5


# ---------------------------------------------------------------- graphs

def _chart(canvas, x0, y0, w, h, title, series):
    canvas.create_text(x0 + 6, y0 + 2, text=title, fill="white", anchor="nw",
                       font=("TkDefaultFont", 8))
    top = y0 + 14
    bot = y0 + h - 14
    vals = [v for _, data in series for v in data]
    if not vals:
        return
    lo, hi = min(vals), max(vals)
    if hi == lo:
        hi = lo + 1
    pad = (hi - lo) * 0.05
    lo -= pad
    hi += pad
    n = max(len(data) for _, data in series)
    span = max(n - 1, 1)

    def X(i):
        return x0 + w * i / span

    def Y(v):
        return bot - (bot - top) * (v - lo) / (hi - lo)

    for color, data in series:
        pts = []
        for i, v in enumerate(data):
            pts.extend([X(i), Y(v)])
        if len(pts) >= 4:
            canvas.create_line(*pts, fill=color)
    canvas.create_text(x0 + 6, bot + 3, text=f"min {lo:g}", fill="#999999",
                       anchor="nw", font=("TkDefaultFont", 7))
    canvas.create_text(x0 + w - 6, bot + 3, text=f"max {hi:g}", fill="#999999",
                       anchor="ne", font=("TkDefaultFont", 7))


def draw_graphs(canvas, v):
    canvas.delete("all")
    hist = list(v.HISTORY)
    sps = [s[1] for s in list(v.SAMPLES)]
    w = canvas.winfo_width() or 520
    h = canvas.winfo_height() or 600
    sec = h / 4.0
    if hist:
        alive = [row[1] for row in hist]
        births = [row[2] for row in hist]
        deaths = [row[3] for row in hist]
        sun = [row[4] for row in hist]
        decay = [row[5] for row in hist]
        metab = [row[6] for row in hist]
    else:
        alive = births = deaths = sun = decay = metab = []
    _chart(canvas, 6, 0, w - 12, sec, "creatures alive", [("white", alive)])
    _chart(canvas, 6, sec, w - 12, sec, "births (green) vs deaths (red) per step",
           [("green", births), ("red", deaths)])
    _chart(canvas, 6, 2 * sec, w - 12, sec,
           "energy per step: sun in (yellow), decay out (brown), metabolism out (blue)",
           [("yellow", sun), ("brown", decay), ("blue", metab)])
    _chart(canvas, 6, 3 * sec, w - 12, sec, "speed (steps/s)", [("cyan", sps)])


# ---------------------------------------------------------------- gui

def run_gui(v):
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass
    import tkinter as tk
    if v.root is None:
        v.root = tk.Tk()
        if not v.args.px:
            w, h = v.root.winfo_screenwidth(), v.root.winfo_screenheight()
            v.px = max(1, min((w - 560) // (4 * v.args.N),
                              (h - 200) // (3 * v.args.N)))
    root = v.root
    root.title("K1N-M3R3 live viewer")
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    ww = min(int(sw * 0.9), sw)
    hh = min(int(sh * 0.9), sh)
    root.minsize(800, 500)
    root.geometry(f"{ww}x{hh}+{(sw - ww) // 2}+{(sh - hh) // 2}")

    stats = tk.Label(root, text="", anchor="w", font=("TkDefaultFont", 9))
    stats.pack(side="bottom", fill="x")
    help_lbl = tk.Label(
        root, anchor="w", font=("TkDefaultFont", 8),
        text=("keys: SPACE pause/resume | + / = faster, - slower (down to 1 step/s) | s one step (paused) | "
              "v net/map/sphere | h hue relative/absolute | g show/hide graphs | "
              "p save frame | q or Escape quit | "
              "wheel/[ ] zoom | drag/arrows pan | 0 reset | "
              "drag rotates sphere | r auto-rotate | d ground brightness | "
              "c creature symbols"))
    help_lbl.pack(side="bottom", fill="x")
    legend_lbl = tk.Label(
        root, anchor="w", font=("TkDefaultFont", 8),
        text=("symbols (when zoomed in): circle = eats food | triangle = detritus | "
              "diamond = chemicals | square = mixed diet | size = energy | "
              "white tick = heading | centre dot = gives off (green food, brown detritus, "
              "blue chemicals, grey mix)"))
    legend_lbl.pack(side="bottom", fill="x")

    main = tk.Frame(root)
    main.pack(side="top", fill="both", expand=True)

    gcanvas = tk.Canvas(main, background="black", highlightthickness=0)
    pic = tk.Label(main, background="black")

    def refresh_graphs():
        draw_graphs(gcanvas, v)

    def apply_layout(w, h):
        """Graphs right if window is wider than 1.3x height, else below."""
        side = "right" if w > 1.3 * h else "bottom"
        gcanvas.pack_forget()
        pic.pack_forget()
        if v.show_graphs:
            if side == "right":
                gcanvas.configure(width=max(1, int(w * 0.28)), height=1)
                gcanvas.pack(side="right", fill="y")
            else:
                gcanvas.configure(width=1, height=max(1, int(h * 0.30)))
                gcanvas.pack(side="bottom", fill="x")
        pic.pack(side="top", fill="both", expand=True)

    apply_layout(ww, hh)

    def on_configure(e):
        now = time.monotonic()
        if now - on_configure.last[0] < 0.3:
            return
        on_configure.last[0] = now
        apply_layout(e.width or 1, e.height or 1)

    on_configure.last = [0.0]
    root.bind("<Configure>", on_configure)

    def on_close():
        v.running = False
        root.destroy()

    def on_wheel(e):
        sw, sh = v.shown_wh
        lw = pic.winfo_width() or 1
        lh = pic.winfo_height() or 1
        fx = (e.x - (lw - sw) / 2) / sw
        fy = (e.y - (lh - sh) / 2) / sh
        fx = max(0.0, min(1.0, fx))
        fy = max(0.0, min(1.0, fy))
        if e.delta > 0:
            v.zoom_at(1.25, fx, fy)
        elif e.delta < 0:
            v.zoom_at(0.8, fx, fy)

    press = [0, 0]

    def on_press(e):
        press[0] = e.x
        press[1] = e.y
        v.auto_rotate = False

    def on_drag(e):
        dx = e.x - press[0]
        dy = e.y - press[1]
        press[0] = e.x
        press[1] = e.y
        if v.view == "sphere" and v.zoom == 1.0:
            v.yaw -= dx * 0.3
            v.pitch = max(-89.0, min(89.0, v.pitch + dy * 0.3))
            return
        sw, sh = v.shown_wh
        v.pan(-dx / sw, -dy / sh)

    pic.bind("<MouseWheel>", on_wheel)
    pic.bind("<ButtonPress-1>", on_press)
    pic.bind("<B1-Motion>", on_drag)

    v.last_draw = time.monotonic()

    def loop():
        if v.view == "sphere" and v.auto_rotate:
            v.yaw = (v.yaw + 0.3) % 360
        with v.lock:
            frame = v.latest
        if frame is not None:
            v.current_frame = frame
            shown = v.view_of(frame)
            lw = max(pic.winfo_width(), 1)
            lh = max(pic.winfo_height(), 1)
            fw, fh = shown.size
            sc = min(lw / fw, lh / fh)
            shown = shown.resize((max(1, int(fw * sc)), max(1, int(fh * sc))),
                                  Image.NEAREST)
            v.shown_wh = (shown.width, shown.height)
            if v.photo is None or v.photo.width() != shown.width or \
                    v.photo.height() != shown.height:
                v.photo = ImageTk.PhotoImage(shown)
            else:
                v.photo.paste(shown)
            pic.configure(image=v.photo)
        L = v.ledger or {"n_alive": 0, "births": 0, "deaths": 0, "error": 0.0}
        pause = " | PAUSED" if v.paused else ""
        extra = f" | ground x{v.dim:g}" if v.dim != 1.0 else ""
        if v.view == "sphere" and v.auto_rotate:
            extra += " | rotating"
        stats.configure(text=(f"step {v.step} | alive {int(L['n_alive'])} | "
                              f"steps/s {v.last_sps:.1f} | births {int(L['births'])} "
                              f"deaths {int(L['deaths'])} | energy error {L['error']:g} | "
                              f"speed {v.speed_label()}{pause} | zoom x{v.zoom:.1f}{extra} | "
                              f"painter {v.painter_name}"))
        if v.show_graphs and time.monotonic() - v.last_draw >= 0.5:
            v.last_draw = time.monotonic()
            refresh_graphs()
        root.after(33, loop)

    def on_key(e):
        if e.keysym == "Escape":
            on_close()
            return
        k = e.char if e.char else e.keysym
        if k == " ":
            v.paused = not v.paused
        elif k in ("+", "="):
            v.faster()
        elif k == "-":
            v.slower()
        elif k == "s":
            if v.paused:
                v.step_once = True
        elif k == "v":
            v.toggle_view()
        elif k == "h":
            v.toggle_hue()
        elif k == "g":
            v.toggle_graphs()
            apply_layout(root.winfo_width(), root.winfo_height())
        elif k == "p":
            folder = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "..", "snapshots")
            os.makedirs(folder, exist_ok=True)
            v.current_frame.save(os.path.join(folder, f"viewer_{v.step}.png"))
        elif k in ("]", "PageUp"):
            v.zoom_at(1.25)
        elif k in ("[", "PageDown"):
            v.zoom_at(0.8)
        elif k == "Left":
            v.pan(-0.1, 0.0)
        elif k == "Right":
            v.pan(0.1, 0.0)
        elif k == "Up":
            v.pan(0.0, -0.1)
        elif k == "Down":
            v.pan(0.0, 0.1)
        elif k == "0":
            v.reset_view()
            v.yaw = sg.SPHERE_YAW
            v.pitch = sg.SPHERE_PITCH
        elif k == "r":
            v.auto_rotate = not v.auto_rotate
        elif k == "d":
            v.dim = {1.0: 0.5, 0.5: 0.25, 0.25: 1.0}[v.dim]
        elif k == "c":
            v.shapes = not v.shapes
        elif k in ("q", "Escape"):
            on_close()

    root.protocol("WM_DELETE_WINDOW", on_close)
    threading.Thread(target=v.worker, daemon=True).start()
    root.bind_all("<Key>", on_key)
    root.after(1, loop)
    root.mainloop()


# ---------------------------------------------------------------- headless

def run_headless(v, frames):
    if not v.paused:
        print("HEADLESS FAIL viewer did not start paused")
        return 1
    v.paused = False   # the self-test runs the sim
    v.shapes = False   # old picture comparisons are for plain dots
    last = None
    ms = []
    for _ in range(frames):
        last = v.tick()
        ms.append(v.last_render_ms)
    ref = sg.render(v.world, v.view, v.pct, v.px, v.hue,
                    yaw=v.yaw, pitch=v.pitch, dim=v.dim)
    a = np.asarray(last)
    b = np.asarray(ref)
    if a.shape != b.shape:
        print(f"HEADLESS FAIL shape {a.shape} != {b.shape}")
        return 1
    if v.painter_name == "cpu":
        if not np.array_equal(a, b):
            print("HEADLESS FAIL frames differ")
            return 1
    else:
        frac = float(np.any(a != b, axis=-1).mean())
        if frac > 0.02:
            print(f"HEADLESS FAIL painter diff frac={frac:.4f} > 0.02")
            return 1
    if len(v.HISTORY) != frames:
        print("HEADLESS FAIL history length")
        return 1
    if any(row[7] != 0 for row in v.HISTORY):
        print("HEADLESS FAIL energy error nonzero")
        return 1
    # zoom / pan checks
    W, H = last.size
    ok = np.array_equal(np.asarray(v.view_of(last)), np.asarray(last))
    v.zoom_at(2.0)
    box = (W // 4, H // 4, W // 4 + W // 2, H // 4 + H // 2)
    exp = last.crop(box).resize((W, H), Image.NEAREST)
    ok = ok and np.array_equal(np.asarray(v.view_of(last)), np.asarray(exp))
    v.zoom_at(100)
    ok = ok and v.zoom == 16.0
    v.zoom_at(0.0001)
    ok = ok and v.zoom == 1.0
    if not ok:
        print("HEADLESS FAIL zoom")
        return 1
    # (i) gpu window check: zoomed GPU frame equals CPU crop of full frame
    if v.painter_name == "gpu":
        v.reset_view()
        full = v.render_frame()                       # zoom 1, plain dots
        v.zoom, v.cx, v.cy = 4.0, 0.4, 0.55
        win = v.render_frame()                        # GPU-painted zoom window, shapes off
        box = v.crop_box(*full.size)
        exp = full.crop(box).resize(full.size, Image.NEAREST)
        frac = float(np.any(np.asarray(win) != np.asarray(exp), axis=-1).mean())
        # ground only (dots=False for both): must match the stretched crop exactly
        sun = np.array(gc.sun_vector(v.world.p, v.world.t), float)
        sun = sun / float(np.linalg.norm(sun))
        gfull = v.painter.paint(v.view, v.px, sun, dim=v.dim, pct=v.pct,
                                yaw=v.yaw, pitch=v.pitch, dots=False,
                                hue=v.hue, window=None, shapes=False)
        gwin = v.painter.paint(v.view, v.px, sun, dim=v.dim, pct=v.pct,
                               yaw=v.yaw, pitch=v.pitch, dots=False,
                               hue=v.hue, window=box, shapes=False)
        gi = Image.fromarray(gfull)
        gexp = gi.crop(box).resize(gi.size, Image.NEAREST)
        gfrac = float(np.any(np.asarray(gwin) != np.asarray(gexp), axis=-1).mean())
        # dots sit at exact positions in the window, so allow up to 10% with dots on
        if (not win.info.get("windowed") or v.view_of(win) is not win
                or gfrac > 0.0 or frac > 0.10):
            print(f"HEADLESS FAIL gpu window ground={gfrac:.4f} dots={frac:.4f}")
            return 1
        v.shapes = True
        sym = v.render_frame()
        if not np.any(np.asarray(sym) != np.asarray(win)):
            print("HEADLESS FAIL symbols not drawn when zoomed")
            return 1
        v.shapes = False; v.reset_view()
    # (h) pointer check
    W, H = v.current_frame.size
    def under(fx, fy):
        m = 0.5 / v.zoom; cx = max(m, min(1 - m, v.cx)); cy = max(m, min(1 - m, v.cy))
        return ((cx - 0.5 / v.zoom + fx / v.zoom) * W, (cy - 0.5 / v.zoom + fy / v.zoom) * H)
    for fx, fy in ((0.3, 0.6), (0.8, 0.2), (0.5, 0.5)):
        v.zoom, v.cx, v.cy = 2.0, 0.4, 0.55
        a = under(fx, fy); v.zoom_at(1.25, fx, fy); b = under(fx, fy)
        if abs(a[0] - b[0]) > 1 or abs(a[1] - b[1]) > 1:
            print("HEADLESS FAIL zoom pointer"); sys.exit(1)
    v.reset_view()
    # slow-speed check: level 2 = 5 steps/s -> 1.2 s of ticks must make 5..7 steps
    v.paused = False
    v.speed_idx = 2
    v.speed, v.rate_cap = LEVELS[2]
    v.last_step_t = 0.0
    s0 = v.step
    t_end = time.perf_counter() + 1.2
    while time.perf_counter() < t_end:
        v.tick()
    n_slow = v.step - s0
    if not (5 <= n_slow <= 7) or v.speed_label() != "5/s":
        print(f"HEADLESS FAIL slow speed: {n_slow} steps in 1.2 s at {v.speed_label()} (want 5..7 at 5/s)")
        return 1
    v.speed_idx = DEFAULT_LEVEL
    v.speed, v.rate_cap = LEVELS[DEFAULT_LEVEL]
    # background-thread check
    n_before = len(v.HISTORY)
    v.running = True
    th = threading.Thread(target=v.worker, daemon=True)
    th.start()
    time.sleep(2)
    v.running = False
    th.join(timeout=5)
    if th.is_alive():
        print("HEADLESS FAIL thread")
        return 1
    if len(v.HISTORY) <= n_before:
        print("HEADLESS FAIL thread")
        return 1
    os.makedirs(os.path.dirname(v.args.out) or ".", exist_ok=True)
    last.save(v.args.out)
    avg_ms = (sum(ms) / len(ms)) if ms else 0.0
    print(f"HEADLESS OK frames={frames} px={v.px} steps_per_s={v.last_sps:.2f} "
          f"painter={v.painter_name} render_ms={avg_ms:.2f}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Kinmere live viewer (Phase A)")
    ap.add_argument("--world", choices=["cpu", "gpu"], default="gpu")
    ap.add_argument("--painter", choices=["gpu", "cpu"], default=None,
                    help="frame painter backend (default: gpu for gpu world, "
                    "else cpu)")
    ap.add_argument("--N", type=int, default=128)
    ap.add_argument("--F", type=int, default=4)
    ap.add_argument("--n0", type=int, default=5)
    ap.add_argument("--cap", type=int, default=450000)
    ap.add_argument("--sun", type=float, default=6000.0,
                    help="total sunlight (planet total; built-in default 4000)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--pct", type=float, default=99.9)
    ap.add_argument("--px", type=int, default=0)
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--frames", type=int, default=5)
    ap.add_argument("--out", default="snaps/viewer_last.png")
    args = ap.parse_args()

    v = Viewer(args, root=None)
    if args.headless:
        return run_headless(v, args.frames)
    run_gui(v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())