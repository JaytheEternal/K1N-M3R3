# viewer_style.py -- how the viewer's window looks: the modern look, the 1995 look, the tab strip, and the remembered choice.
# It only paints widgets that viewer.py has made. No world, no card, no numbers. Standard library only.
#
# How it works: viewer.py goes on giving its widgets the same few colours and fonts as always. Skin.dress() walks over the
# widgets, remembers what each one was given, and puts the colour of the look that is on in its place. So a widget added to
# viewer.py later, by anybody, gets both looks without a line here. A widget that must keep its own colours: Skin.keep(widget).

import json
import os

MODERN, OLD = "modern", "1995"
FILE = "window-look.json"      # in the saves folder, beside start.json (look_choice.py), which is left alone

THEMES = {
    MODERN: dict(desk="#0d1113", panel="#1b2226", raised="#2b363c", hover="#3a464c", field="#0d1113", line="#3a464c",
                 ink="#eff4f5", soft="#b6c3c8", bad="#ff9c8f", warn="#ffb050", accent="#86d6c6", on_accent="#06221c",
                 title_bg="#1b2226", title_ink="#86d6c6", sign_bg="#1b2226", trough="#0d1113", handle="#86d6c6",
                 families=("Segoe UI", "Noto Sans", "DejaVu Sans"), mono=("Consolas", "DejaVu Sans Mono"),
                 sizes={8: 9, 9: 9, 10: 10, 11: 11, 12: 12, 13: 14}, gap=6,
                 button=dict(relief="flat", bd=0), entry=dict(relief="flat", bd=3, highlightthickness=1),
                 cap=dict(relief="flat", bd=1), bar=dict(relief="flat", bd=0), well=dict(relief="flat", bd=0),
                 box=dict(relief="solid", bd=1), scale=dict(sliderrelief="flat", bd=0, width=10)),
    OLD: dict(desk="#008080", panel="#c0c0c0", raised="#c0c0c0", hover="#d0d0d0", field="#ffffff", line="#808080",
              ink="#000000", soft="#303030", bad="#a00000", warn="#803000", accent="#000080", on_accent="#ffffff",
              title_bg="#000080", title_ink="#ffffff", sign_bg="#000000", trough="#a8a8a8", handle="#c0c0c0",
              families=("Microsoft Sans Serif", "MS Sans Serif", "Liberation Sans", "Arial", "Helvetica"),
              mono=("Courier New", "Liberation Mono", "Courier"),
              sizes={8: 8, 9: 8, 10: 9, 11: 10, 12: 10, 13: 11}, gap=6,
              button=dict(relief="raised", bd=2), entry=dict(relief="sunken", bd=2, highlightthickness=0),
              cap=dict(relief="raised", bd=2), bar=dict(relief="raised", bd=2), well=dict(relief="sunken", bd=2),
              box=dict(relief="raised", bd=2), scale=dict(sliderrelief="raised", bd=2, width=12)),
}

# What viewer.py and look_choice.py write on their widgets -> the part of a theme it stands for.
SURFACES = {"#1e1e1e": "panel", "#3c3c3c": "raised", "#505050": "hover"}
INKS = {"white": "ink", "#ffffff": "ink", "black": "ink", "#000000": "ink", "#a0a0a0": "soft", "gray40": "soft",
        "red": "bad", "#ffb050": "warn"}
COLOURS = ("background", "foreground", "activebackground", "activeforeground", "highlightbackground", "highlightcolor",
           "selectbackground", "selectforeground", "inactiveselectbackground", "selectcolor", "troughcolor",
           "insertbackground", "disabledforeground")
SHAPES = ("relief", "borderwidth", "highlightthickness", "sliderrelief", "width")


# ---------------------------------------------------------------- the remembered choice

def load(folder):
    """The look Kinmere was closed with: MODERN unless the file says 1995. Never an error: a missing or broken file is MODERN."""
    try:
        with open(os.path.join(folder, FILE), encoding="utf-8") as fh:
            got = json.load(fh)
        return OLD if isinstance(got, dict) and got.get("window") == OLD else MODERN
    except (OSError, ValueError, TypeError):
        return MODERN


def save(folder, name):
    """Remembers the look. True when it is written; a folder that can't be written to only means it is not remembered.
    Written beside its name first and put in place whole, so a cut-off write never leaves half a note."""
    part = None
    try:
        part = os.path.join(folder, FILE + ".part")
        with open(part, "w", encoding="utf-8") as fh:
            json.dump(dict(window=name), fh)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(part, os.path.join(folder, FILE))
        return True
    except (OSError, TypeError):
        if part:
            try:
                os.remove(part)
            except OSError:
                pass
        return False


# ---------------------------------------------------------------- colours

def mix(a, b, part):
    """Colour a with b shining through: part 0 is a, 1 is b. Both "#rrggbb"."""
    x, y = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#%02x%02x%02x" % tuple(round(p + (q - p) * part) for p, q in zip(x, y))


def contrast(a, b):
    """How far two colours stand apart for the eye (WCAG): 4.5 is enough for small text."""
    def light(c):
        parts = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b_ = (p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    hi, lo = sorted((light(a), light(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


# ---------------------------------------------------------------- painting the widgets

class Skin:
    """The look of one window and everything that opens from it."""

    def __init__(self, root, name=MODERN):
        import tkinter as tk
        import tkinter.font as tkfont
        self.tk, self.tkfont, self.root = tk, tkfont, root
        self.name = name if name in THEMES else MODERN
        self.have = {f.lower() for f in tkfont.families(root)}
        self.signs = tkfont.Font(root, family=self._family(MODERN, "families"), size=10)   # the guide's signs, as big in both looks
        self.fonts = {}                     # (size, bold, mono) -> a font that changes with the look
        self.kept, self.parts = set(), {}   # widget paths that keep their colours; widget path -> its part ("bar", "desk"...)
        self.was = {}                       # widget path -> {option: (as it was given, as it was painted)}
        self.after_look = []                # called after the look changed
        probe = tk.Label(root)              # the system's own colours, for widgets that were given none
        self.system = {str(probe.cget(o)).lower() for o in ("background", "activebackground", "highlightbackground")}
        probe.destroy()

    @property
    def t(self):
        return THEMES[self.name]

    def font(self, size=9, bold=False, mono=False):
        key = (size, bool(bold), bool(mono))
        if key not in self.fonts:
            self.fonts[key] = self.tkfont.Font(self.root, **self._font_of(*key))
        return self.fonts[key]

    def _family(self, look, kind):
        names = THEMES[look][kind]
        return next((f for f in names if f.lower() in self.have), names[-1])

    def _font_of(self, size, bold, mono):
        return dict(family=self._family(self.name, "mono" if mono else "families"), size=self.t["sizes"].get(size, size), weight="bold" if bold else "normal")

    def keep(self, *widgets):
        """These, and all inside them, are never painted."""
        self.kept.update(str(w) for w in widgets)

    def part(self, name, *widgets):
        """What a widget is: "desk" (behind everything), "bar", "well" (a sunken line of text), "title"."""
        for w in widgets:
            self.parts[str(w)] = name

    def look(self, name):
        """Changes the look of everything that is open."""
        self.name = name
        for key, font in self.fonts.items():
            font.configure(**self._font_of(*key))
        self.dress(self.root)
        for call in self.after_look:
            call()

    def dress(self, top):
        """Paints a widget and all inside it. Cheap to call again: an option that is right already is not touched."""
        if str(top) in self.kept or top.winfo_class() == "Menu":    # menus stay the system's own
            return
        self._paint(top)
        for w in top.winfo_children():
            self.dress(w)

    def follow(self, top):
        """dress(), and again after every key and click in this window: its own code may colour a line anew ("red", "black")."""
        self.dress(top)
        if getattr(top, "_kin_followed", False):    # asked again for the same window: one set of binds is enough
            return
        top._kin_followed = True
        waiting = [False]

        def again():
            waiting[0] = False
            if top.winfo_exists():
                self.dress(top)

        def soon(_):
            if not waiting[0]:
                waiting[0] = True
                top.after_idle(again)
        for event in ("<KeyRelease>", "<ButtonRelease>", "<FocusOut>"):
            top.bind(event, soon, add="+")

    def forget_gone(self):
        """Lets go of widgets that are no longer there."""
        for path in [p for p in self.was if not self.root.tk.call("winfo", "exists", p)]:
            del self.was[path]

    # ---- one widget

    def _paint(self, w):
        path, kind = str(w), w.winfo_class()
        had = self.was.get(path, {})
        given, now = {}, {}
        for key, spec in w.configure().items():
            if len(spec) == 2 or key not in COLOURS + SHAPES + ("font",):
                continue
            cur = str(spec[4])
            old = had.get(key)
            given[key], now[key] = (old[0] if old is not None and old[1] == cur else cur), cur
        if given.get("background") == "black":      # the picture's own black, and the words on it
            return
        want = self._wanted(kind, self.parts.get(path), given)
        change = {k: v for k, v in want.items() if k in now and str(v) != now[k]}
        if change:
            w.configure(**change)
        self.was[path] = {k: (given[k], str(w.cget(k)) if k in change else now[k]) for k in given}
        if self._is_title(kind, self.parts.get(path), given) and w.winfo_manager() == "grid":
            w.grid_configure(sticky="we" if self.name == OLD else "w")

    def _is_title(self, kind, part, given):
        return part == "title" or (kind == "Label" and given.get("background") == "#1e1e1e" and given.get("foreground") == "white"
                                   and given.get("font") in ("TkDefaultFont 11 bold", "TkDefaultFont 10 bold"))

    def _surface(self, colour):
        low = colour.lower()
        return self.t[SURFACES[low]] if low in SURFACES else self.t["panel"] if low in self.system else None

    def _wanted(self, kind, part, given):
        t, out = self.t, {}
        for key in ("background", "activebackground", "highlightbackground", "inactiveselectbackground", "selectbackground"):
            if key in given:
                got = self._surface(given[key])
                if got:
                    out[key] = got
        for key in ("foreground", "activeforeground", "selectforeground"):
            if key in given:
                name = INKS.get(given[key].lower()) or ("ink" if given[key].lower().startswith("system") else None)
                if name:
                    out[key] = t[name]
        if "font" in given:
            got = self._font_for(given["font"])
            if got is not None:
                out["font"] = str(got)
        key_cap = kind == "Label" and given.get("background") == "#3c3c3c"
        if kind == "Button":
            out.update(t["button"], highlightthickness=0, disabledforeground=mix(t["panel"], t["ink"], 0.45))
            out.update(background=t["raised"], activebackground=t["hover"])
        elif key_cap:
            out.update(t["cap"])
        elif kind == "Entry":
            out.update(t["entry"], background=t["field"], insertbackground=t["ink"], highlightbackground=t["line"], highlightcolor=t["accent"],
                       selectbackground=t["accent"], selectforeground=t["on_accent"])
        elif kind == "Scale":
            out.update(t["scale"], troughcolor=t["trough"], activebackground=t["ink"] if self.name == MODERN else t["hover"],
                       background=t["handle"], highlightthickness=0)
        elif kind in ("Radiobutton", "Checkbutton"):
            out.update(selectcolor=t["field"], activebackground=t["panel"], activeforeground=t["ink"], highlightthickness=0,
                       disabledforeground=mix(t["panel"], t["ink"], 0.45))
        elif kind == "Frame" and given.get("relief") == "solid":
            out.update(t["box"])
        if part == "desk":
            out["background"] = t["desk"]
        elif part in ("bar", "well"):
            out.update(t[part])
        if self._is_title(kind, part, given):
            out.update(background=t["title_bg"], foreground=t["title_ink"])
        if "bd" in out:
            out["borderwidth"] = out.pop("bd")
        return out

    def _font_for(self, given):
        """The look's font for one of viewer.py's fonts ("TkDefaultFont 11 bold"), or None to leave it."""
        bits = given.split()
        if not bits or bits[0] not in ("TkDefaultFont", "TkTextFont", "TkFixedFont"):
            return None
        size = int(bits[1]) if len(bits) > 1 and bits[1].isdigit() else 9
        return self.font(size, "bold" in bits, bits[0] == "TkFixedFont")


def dress_start(root, folder):
    """The opening window (look_choice.py) in the remembered look."""
    skin = Skin(root, load(folder))
    skin.dress(root)
    return skin


# ---------------------------------------------------------------- the tabs

class Tabs:
    """The strip of tabs. names: [(name, words)]. on_pick(name) is called for a click on a tab that is not open."""

    def __init__(self, parent, skin, names, on_pick):
        self.skin, self.names, self.on_pick = skin, list(names), on_pick
        self.now, self.over = self.names[0][0], None
        self.places = []                    # (left, right, name)
        self.widget = skin.tk.Canvas(parent, highlightthickness=0, bd=0, takefocus=0, cursor="hand2")
        skin.keep(self.widget)
        self.widget.bind("<Button-1>", lambda e: self.pick(self.at(e.x)))
        self.widget.bind("<Motion>", lambda e: self._hover(self.at(e.x)))
        self.widget.bind("<Leave>", lambda e: self._hover(None))
        skin.after_look.append(self.draw)
        self.draw()

    def at(self, x):
        return next((name for a, b, name in self.places if a <= x < b), None)

    def pick(self, name):
        if name is not None and name != self.now:
            self.on_pick(name)

    def show(self, name):
        self.now = name
        self.draw()

    def _hover(self, name):
        if name != self.over:
            self.over = name
            self.draw()

    def draw(self):
        c, t, font = self.widget, self.skin.t, self.skin.font(11, True)
        old = self.skin.name == OLD
        high = font.metrics("linespace") + (12 if old else 14)
        c.delete("all")
        self.places, x = [], 2
        for name, words in self.names:
            wide = font.measure(words) + (28 if old else 36)
            self.places.append((x, x + wide, name))
            x += wide + (0 if old else 4)
        c.configure(width=x + 2, height=high, background=t["panel"])
        for a, b, name in self.places:
            words, on = dict(self.names)[name], name == self.now
            if old:                         # a card's tab: white edge above and left, dark edge right; the open one stands higher
                top = 0 if on else 3
                c.create_polygon(a, high, a, top + 3, a + 3, top, b - 4, top, b - 1, top + 3, b - 1, high, fill=t["panel"], outline="")
                c.create_line(a, high, a, top + 3, a + 3, top, b - 3, top, fill="#ffffff")
                c.create_line(b - 3, top + 1, b - 1, top + 3, b - 1, high, fill="#000000")
                c.create_line(b - 2, top + 3, b - 2, high, fill="#808080")
                if not on:
                    c.create_line(a, high - 1, b, high - 1, fill="#ffffff")
                ink = t["ink"]
            else:
                fill = t["accent"] if on else t["hover"] if name == self.over else t["raised"]
                r = 6
                c.create_polygon(a + r, 0, b - r, 0, b, 0, b, r, b, high - r, b, high, b - r, high, a + r, high, a, high, a, high - r,
                                 a, r, a, 0, smooth=True, fill=fill, outline="")
                ink = t["on_accent"] if on else t["ink"]
            c.create_text((a + b) // 2, high // 2 + (1 if old and not on else 0), text=words, font=font, fill=ink)
