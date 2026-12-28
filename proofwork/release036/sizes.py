"""The real window at several screen sizes, with the New world and Controls panels (docket: the viewer must fit any monitor)."""
import sys, os, argparse; sys.path.insert(0, os.getcwd()); import kin_tmp; kin_tmp.use()
import tkinter as tk, viewer
from PIL import ImageGrab
a = argparse.Namespace(world="gpu", painter=None, N=64, F=4, n0=300, cap=20000, sun=6000.0, seed=1, pct=99.9, px=0, headless=False, menutest=False, frames=1, out="", brains=1, brain_H=64, lowlands=True)
root = tk.Tk(); out = (sys.argv[2] if len(sys.argv) > 2 else ".") + "/"; v = viewer.Viewer(a, root); root.attributes("-topmost", True)
v.view, v.paused, v.quality = "sphere", False, True; v.rate_cap = 100
def grab(w, name):
    root.update_idletasks(); x, y = w.winfo_rootx(), w.winfo_rooty(); ImageGrab.grab((x, y, x + w.winfo_width(), y + w.winfo_height()), all_screens=True).save(out + name)
    print(name, w.winfo_width(), w.winfo_height(), "wants", w.winfo_reqwidth(), w.winfo_reqheight(), "at", x, y, flush=True)
# (name, width, height) of the window's inside; 70 for title and menu and 40 for the taskbar come off the screen's height
ONLY = sys.argv[1:2] == ["laptop"]
S = [("1366x768", 1366, 658), ("1920x1080", 1920, 970), ("tall-1000x1250", 1000, 1250), ("smallest-800x500", 800, 500), ("wide-2540x1000", 2540, 1000)]
if ONLY: S = S[:1] + S[3:4]
def one(i):
    if i == len(S): root.geometry("1366x658+0+0"); root.after(600, panels, 0); return
    root.geometry("%dx%d+0+0" % S[i][1:]); root.after(1500, lambda: (grab(root, S[i][0] + ".png"), one(i + 1)))
def panels(k):
    if ONLY: viewer.free_screen = lambda r, h=(728, 1040)[k > 1]: (0, 0, 1366, h)
    if k == 2: v.running = False; root.destroy(); return
    root.focus_force(); root.event_generate("<Key>", keysym=("n", "F1")[k])
    def look():
        for t in [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]: t.lift(); t.attributes("-topmost", True); t.update(); grab(t, "panel-%d.png" % k); t.destroy()
        panels(k + 1)
    root.after(1200, look)
root.after(5000, one, 0); root.after(60000, root.destroy); viewer.run_gui(v)
