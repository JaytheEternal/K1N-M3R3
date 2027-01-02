# look_choice.py -- the opening window (proofwork/spec-START.md, part D): try both looks on this PC, recommend one, let the person choose.
import json
import os
import time

WISH = 30          # pictures a second a moving planet needs
SHARE = 0.6        # at most this much of the time may go into pictures; the rest is for the world


def measure(v, steps=300, pictures=8):
    """Runs the new world a little and times it: dict(step, off, on) in ms for one step and one picture of each look."""
    w = v.world
    for _ in range(steps):
        w.step()
    t0 = time.perf_counter()
    for _ in range(20):
        w.step()
    out = dict(step=(time.perf_counter() - t0) * 1000 / 20)
    keep = v.quality
    for q in (False, True):
        v.quality = q
        v.render_frame()                                  # the first picture also prepares the card
        took = []
        for _ in range(pictures):
            t0 = time.perf_counter()
            v.render_frame()
            took.append((time.perf_counter() - t0) * 1000)
        out["on" if q else "off"] = sorted(took)[pictures // 2]
    v.quality = keep
    return out


def advice(ms):
    """True when the Quality look is recommended: WISH pictures a second then leave the world enough time."""
    return ms["on"] * WISH <= SHARE * 1000


def words(card, own, ms):
    """What the window says about this PC."""
    first = "Your graphics card is %s" % " ".join(card.split()) if card else "Your graphics card did not give its name"
    first += ", with %d GB of memory." % round(own / 2 ** 30) if own else "."
    return [first, "On this PC a picture takes %.0f ms in the Quality look and %.0f ms in the Performance look." % (ms["on"], ms["off"]),
            "Recommended: %s look." % ("Quality" if advice(ms) else "Performance")]


WARNING = "This may run slowly on this PC. You can change the look at any time with key L."


def load(folder):
    """The remembered choice: "quality", "performance" or None (ask)."""
    try:
        with open(os.path.join(folder, "start.json"), encoding="utf-8") as fh:
            got = json.load(fh)
        return got["look"] if isinstance(got, dict) and got.get("look") in ("quality", "performance") else None
    except (OSError, ValueError):
        return None


def save(folder, look):
    try:
        with open(os.path.join(folder, "start.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(look=look), fh)
    except OSError:
        pass                                              # then Kinmere asks again next time


def ask(lines, good, on_open=None, dress=None):
    """The window. (quality, remember), or None when it was closed. on_open(root, controls) lets a test press the buttons.
    dress(root) paints it in the look of the viewer's window (viewer_style.py)."""
    import tkinter as tk
    bg, dim = "#1e1e1e", "#a0a0a0"
    root = tk.Tk()
    root.title("Kinmere")
    root.configure(bg=bg, padx=26, pady=20)
    root.resizable(False, False)
    for k, text in enumerate(lines):
        tk.Label(root, text=text, bg=bg, fg="white" if k == len(lines) - 1 else dim, justify="left", wraplength=520,
                 font=("TkDefaultFont", 12, "bold") if k == len(lines) - 1 else ("TkDefaultFont", 10)).pack(anchor="w", pady=(0, 6))
    pick = tk.StringVar(root, "quality")                  # Kinmere opens in the Quality look unless the person decides otherwise
    keep = tk.BooleanVar(root, False)
    warn = tk.Label(root, text="", bg=bg, fg="#ffb050", justify="left", wraplength=520)
    done = []

    def show():
        warn.config(text=WARNING if pick.get() == "quality" and not good else "")

    if not good:
        pick.set("performance")
    for value, name, what in (("quality", "Quality", "a lit planet with hills and air, creatures as solid shapes"),
                              ("performance", "Performance", "flat land and simple discs, the fastest")):
        tip = "   (recommended)" if (value == "quality") == good else ""
        tk.Radiobutton(root, text="%s%s: %s" % (name, tip, what), value=value, variable=pick, command=show, bg=bg, fg="white", selectcolor="#3c3c3c",
                       activebackground=bg, activeforeground="white", font=("TkDefaultFont", 11)).pack(anchor="w", pady=2)
    warn.pack(anchor="w", pady=(4, 0))
    tk.Checkbutton(root, text="Don't ask again", variable=keep, bg=bg, fg=dim, selectcolor="#3c3c3c", activebackground=bg,
                   activeforeground="white").pack(anchor="w", pady=(8, 8))

    def start(*_):
        done.append((pick.get() == "quality", keep.get()))
        root.destroy()

    tk.Button(root, text="Start", command=start, width=14, font=("TkDefaultFont", 11)).pack(anchor="e")
    root.bind("<Return>", start)
    painted = dress(root) if dress else None              # kept until the window closes, and its fonts with it
    root.update_idletasks()
    root.geometry("+%d+%d" % ((root.winfo_screenwidth() - root.winfo_reqwidth()) // 2, (root.winfo_screenheight() - root.winfo_reqheight()) // 3))
    root.lift()
    root.focus_force()
    if on_open:
        root.after(50, lambda: on_open(root, dict(pick=pick, keep=keep, warn=warn, show=show, start=start)))
    root.mainloop()
    return done[0] if done else None
