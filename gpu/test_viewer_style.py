# test_viewer_style.py -- the two looks of the window and the remembered choice (viewer_style.py). The second half needs a screen, no card.
import json
import os
import sys
import tempfile

import kin_tmp
kin_tmp.use()
import viewer_style as vs

BAD = []


def want(name, ok):
    print("OK  " if ok else "FAIL", name)
    if not ok:
        BAD.append(name)


def remembered():
    folder = tempfile.mkdtemp()
    want("nothing remembered: modern", vs.load(folder) == vs.MODERN)
    for name in (vs.OLD, vs.MODERN):
        want("remembers " + name, vs.save(folder, name) and vs.load(folder) == name)
    for text in ("", "[]", "{", "7", '{"window": 1995}', '{"window": "2005"}', '{"look": "1995"}', "\xff"):
        with open(os.path.join(folder, vs.FILE), "w", encoding="latin-1") as fh:
            fh.write(text)
        want("a broken note %r is modern" % text, vs.load(folder) == vs.MODERN)
    want("a folder that isn't there: no error", not vs.save(os.path.join(folder, "no", "way"), vs.OLD) and vs.load(os.path.join(folder, "no")) == vs.MODERN)
    with open(os.path.join(folder, "start.json"), "w") as fh:
        fh.write('{"look": "quality"}')
    vs.save(folder, vs.OLD)
    with open(os.path.join(folder, "start.json")) as fh:
        want("the note of the opening window is left alone", json.load(fh) == {"look": "quality"})
    want("the note holds the look and nothing else", json.load(open(os.path.join(folder, vs.FILE))) == {"window": "1995"})


def colours():
    want("both themes have the same parts", set(vs.THEMES[vs.MODERN]) == set(vs.THEMES[vs.OLD]))
    want("contrast: black on white is 21", abs(vs.contrast("#000000", "#ffffff") - 21) < 0.01)
    want("mix", vs.mix("#000000", "#ffffff", 0.5) == "#808080" and vs.mix("#102030", "#ffffff", 0) == "#102030")
    for name, t in vs.THEMES.items():
        for ink, under in (("ink", "panel"), ("soft", "panel"), ("ink", "raised"), ("ink", "hover"), ("ink", "field"), ("bad", "panel"), ("warn", "panel"),
                           ("title_ink", "title_bg"), ("on_accent", "accent")):
            want(f"{name}: {ink} can be read on {under}", vs.contrast(t[ink], t[under]) >= 4.5)


def window():
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    box = tk.Frame(root, bg="#1e1e1e")
    box.pack()
    title = tk.Label(box, text="The world", bg="#1e1e1e", fg="white", font=("TkDefaultFont", 11, "bold"))
    title.grid(row=0, column=0, sticky="w")
    plain = tk.Label(box, text="a", bg="#1e1e1e", fg="#a0a0a0", font=("TkDefaultFont", 8))
    plain.grid(row=1, column=0)
    picture = tk.Label(box, bg="black", fg="white")
    picture.grid(row=2, column=0)
    line = tk.Label(box, text="x", bg="#b00000", fg="white")
    line.grid(row=3, column=0)
    bare = tk.Entry(box)
    bare.grid(row=4, column=0)
    menu = tk.Menu(root, tearoff=0)
    before = menu.cget("background")
    skin = vs.Skin(root)
    skin.keep(line)
    skin.dress(root)
    t = vs.THEMES[vs.MODERN]
    want("modern colours", (box.cget("bg"), plain.cget("fg"), title.cget("fg")) == (t["panel"], t["soft"], t["title_ink"]))
    want("the picture and kept lines keep theirs", picture.cget("bg") == "black" and line.cget("bg") == "#b00000")
    want("menus stay the system's own", menu.cget("background") == before)
    told = []
    skin.after_look.append(lambda: told.append(skin.name))
    font = skin.font(8)
    skin.look(vs.OLD)
    o = vs.THEMES[vs.OLD]
    want("1995 colours", (box.cget("bg"), plain.cget("fg"), title.cget("bg"), bare.cget("bg")) == (o["panel"], o["soft"], o["title_bg"], o["field"]))
    want("1995: a field is sunken, a title bar is full width", bare.cget("relief") == "sunken" and "e" in title.grid_info()["sticky"])
    want("one font object changes with the look", skin.font(8) is font and str(plain.cget("font")) == str(font))
    want("the window is told", told == [vs.OLD])
    plain.config(fg="red")
    skin.dress(root)
    want("a colour given later is translated", plain.cget("fg") == o["bad"])
    skin.look(vs.MODERN)
    want("and back, the later colour too", (box.cget("bg"), plain.cget("fg"), title.cget("bg")) == (t["panel"], t["bad"], t["title_bg"]))
    want("the title is as it was", title.grid_info()["sticky"] == "w")
    picks = []
    tabs = vs.Tabs(box, skin, (("watch", "Watch"), ("study", "Study")), picks.append)
    a, b = (p[0] + 5 for p in tabs.places)
    tabs.pick(tabs.at(a))
    want("a click on the open tab does nothing", picks == [])
    tabs.pick(tabs.at(b))
    want("a click on the other tab", picks == ["study"] and tabs.at(9999) is None)
    plain.destroy()
    skin.forget_gone()
    want("a widget that is gone is forgotten", str(plain) not in skin.was)
    root.destroy()


def main():
    remembered()
    colours()
    window()
    print("VIEWER STYLE OK" if not BAD else "VIEWER STYLE FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
