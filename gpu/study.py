# study.py -- what the Study tab adds beside the planet: the four graphs in numbers people read, and the Details list.
# The words of the Details list come from details.py. This file reads what the worker left ready and never the world's tables.

import bisect
import math

import details
from viewer_style import OLD, mix

# One colour for each thing that is counted, in both looks. The modern ones were checked for colour-blind eyes on the dark
# background; the 1995 ones are the graphs' old colours, a little lighter where they were lost on black.
LINES = {"modern": dict(alive="#9db8ab", born="#8f7be8", died="#e0664f", sun="#c98500", decay="#d55181", living="#3987e5", speed="#199e70"),
         OLD: dict(alive="#ffffff", born="#00c000", died="#ff4040", sun="#ffff00", decay="#c87040", living="#7080ff", speed="#00ffff")}


# ---------------------------------------------------------------- numbers and words

def tidy(x):
    """A number as people write it: 374,210 and 80.9 million, never 8.09e+07."""
    size = abs(x)
    for big, word in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
        if size >= big * 0.99995:
            return _short(x / big) + " " + word
    return _short(x)


def _short(x):
    size = abs(x)
    if size >= 1000:
        return f"{x:,.0f}"
    if x == int(x):
        return f"{int(x)}"
    if size < 0.01:
        return "less than 0.01" if x > 0 else "just below 0"
    text = f"{x:,.1f}" if size >= 10 else f"{x:.2f}"
    return text.rstrip("0").rstrip(".")


def ticks(lo, hi, most=4):
    """Round numbers from lo to hi for the lines across a graph: steps of 1, 2, 2.5 or 5 (and ten times that...)."""
    span = hi - lo
    if span <= 0:
        return [lo]
    power = math.floor(math.log10(span)) - 2
    while True:                             # the smallest round step that gives few enough lines
        for k in (1, 2, 2.5, 5):
            s = k * 10 ** power if power >= 0 else k / 10 ** -power
            if span / s <= most:
                first = -(-lo // s)
                return [round(i * s, 12) for i in range(int(first), int(first) + most + 2) if lo - s * 1e-9 <= i * s <= hi + s * 1e-9]
        power += 1


def span_of(rows):
    """(bottom, top) of a graph: from 0, unless everything lies so high that from 0 it would look flat."""
    lo, hi = min(min(r) for r in rows), max(max(r) for r in rows)
    if lo >= 0 and lo < 0.5 * hi or lo == hi == 0:
        lo = 0
    pad = (hi - lo) * 0.06 or max(abs(hi) * 0.02, 1)
    return (lo if lo == 0 else lo - pad), hi + pad


def squeeze(row, cols):
    """A long row as (middle, lowest, highest) of at most cols pieces in order, so that no peak is lost and a line stays cheap."""
    n = len(row)
    if n <= cols:
        return row, row, row
    cuts = [n * i // cols for i in range(cols + 1)]
    parts = [row[a:b] for a, b in zip(cuts, cuts[1:])]
    return [sum(p) / len(p) for p in parts], [min(p) for p in parts], [max(p) for p in parts]


def _hours(part):
    """A stretch of the world's time in words; part 1.0 is one day."""
    if part >= 1.95:
        return f"last {part:.0f} days"
    hours = round(part * 24)
    return f"last {hours} hours" if hours > 1 else "last hour"


def titles(rows, day_steps, sps):
    """The four graphs' sentences, each a finding made from the numbers in the graph and nothing else."""
    if not rows:
        return ["No step has run yet"] * 3 + [_speed_title(sps)]
    alive = rows[-1][1]
    first = "Nothing is alive" if alive == 0 else "1 creature is alive" if alive == 1 else f"{alive:,} creatures are alive"
    born, died = sum(r[2] for r in rows), sum(r[3] for r in rows)
    second = ("Nobody was born or died" if born == died == 0 else "Births and deaths are about even" if abs(born - died) <= 0.01 * (born + died)
              else "More creatures were born than died" if born > died else "More creatures died than were born")
    got, gone = sum(r[4] for r in rows), sum(r[5] + r[6] for r in rows)
    third = ("No energy moves" if got == gone == 0 else "Energy in and out are about even" if abs(got - gone) <= 0.01 * (got + gone)
             else "The world is storing energy" if got > gone else "The world is losing energy")
    return [first, second, third, _speed_title(sps)]


def _speed_title(sps):
    return f"{tidy(sps[-1][1])} steps a second" if sps else "Speed: not measured yet"


def facts(v):
    """What the graphs show, read once from the viewer: a list of graphs (see draw)."""
    rows, sps = list(v.HISTORY), list(v.SAMPLES)
    p = getattr(v.world, "p", None) or v.params
    day, unit = int(getattr(p, "day_steps", 0) or 4300), float(getattr(p, "Q", 1) or 1)
    t = [r[0] for r in rows]
    when = _hours((t[-1] - t[0]) / day) if t else ""
    pick = lambda i, by=1.0: [r[i] / by for r in rows]      # noqa: E731
    says = titles(rows, day, sps)
    return [dict(title=says[0], about="creatures alive, " + when, x=t, clock=day, lines=[("alive", "alive", pick(1))]),
            dict(title=says[1], about="births and deaths in each step", x=t, clock=day, lines=[("born", "born", pick(2)), ("died", "died", pick(3))]),
            dict(title=says[2], about="energy in each step, in units", x=t, clock=day,
                 lines=[("sun", "sunlight in", pick(4, unit)), ("decay", "rotting out", pick(5, unit)), ("living", "living costs out", pick(6, unit))]),
            dict(title=says[3], about="speed of the world, steps a second", x=[s[0] for s in sps], clock=None, lines=[("speed", "speed", [s[1] for s in sps])])]


def time_marks(x, clock, most):
    """[(place 0..1, words)] under a graph. clock: steps in a day of the world, or None for seconds of the real clock."""
    if len(x) < 2 or x[-1] <= x[0]:
        return []
    out, n = [], len(x) - 1
    if clock:
        for hours in (1, 2, 3, 6, 12, 24, 48, 120, 240, 480, 960):
            step = clock * hours / 24
            if (x[-1] - x[0]) / step <= most:
                break
        k = -(-x[0] // step)
        while k * step <= x[-1]:
            at = round(k * step)
            day, word = details.clock(at, clock)
            out.append((min(1.0, bisect.bisect_left(x, at) / n), word if hours < 24 and word != "00:00" else f"day {day}"))
            k += 1
        return out
    for seconds, one in ((10, "s"), (30, "s"), (60, "min"), (300, "min"), (600, "min"), (1800, "min"), (3600, "h"), (14400, "h"), (43200, "h")):
        if (x[-1] - x[0]) / seconds <= most:
            break
    k = 0
    while x[-1] - k * seconds >= x[0]:
        ago = k * seconds
        word = "now" if k == 0 else f"{ago // {'s': 1, 'min': 60, 'h': 3600}[one]} {one} ago"
        out.append((min(1.0, bisect.bisect_left(x, x[-1] - ago) / n), word))
        k += 1
    return out


# ---------------------------------------------------------------- drawing

def grid_of(w, h):
    """(columns, rows) for the four graphs in this much room."""
    return (4, 1) if w > 3.2 * h else (2, 2) if w > 1.1 * h else (1, 4)


def draw(canvas, v, skin):
    """The four graphs. Nothing is drawn again while nothing changed, so a paused world costs nothing."""
    w, h = canvas.winfo_width(), canvas.winfo_height()
    if w <= 1 or h <= 1:                    # a window that isn't on the screen has no size yet
        w, h = 520, 600
    rows, sps = v.HISTORY, v.SAMPLES
    try:
        key = (w, h, skin.name, len(rows), rows[-1] if rows else None, len(sps), sps[-1] if sps else None, id(v.world))
    except IndexError:                      # the worker emptied a row this very moment: next time
        return
    if getattr(canvas, "kin_drawn", None) == key:
        return
    canvas.kin_drawn = key
    canvas.delete("all")
    canvas.configure(background=skin.t["desk"])
    cols, lines = grid_of(w, h)
    gap = skin.t["gap"]
    wide, high = (w - gap * (cols - 1)) / cols, (h - gap * (lines - 1)) / lines
    low = skin.font(11, True).metrics("linespace") + 8 * skin.font(8).metrics("linespace")
    if high < low:                          # no room for a graph that can be read: keep its size and let the four scroll
        high, wide = low, (w - bar_of(canvas).winfo_reqwidth() - gap * (cols - 1)) / cols
    slide(canvas, skin, round(lines * (high + gap) - gap), h)
    for i, graph in enumerate(facts(v)):
        draw_one(canvas, skin, round(i % cols * (wide + gap)), round(i // cols * (high + gap)), int(wide), int(high), graph)


def bar_of(canvas):
    """The graphs' scroll bar, made the first time it is asked for."""
    if getattr(canvas, "kin_bar", None) is None:
        from tkinter import Scrollbar
        canvas.kin_bar = Scrollbar(canvas, command=canvas.yview)
        canvas.configure(yscrollcommand=canvas.kin_bar.set)
        canvas.bind("<MouseWheel>", lambda e: canvas.kin_bar.winfo_manager() and canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
    return canvas.kin_bar


def slide(canvas, skin, need, have):
    """The scroll bar is there only when the graphs are higher than their place."""
    canvas.configure(scrollregion=(0, 0, 1, max(need, have)), yscrollincrement=40)
    bar = bar_of(canvas)
    if need > have:
        if not bar.winfo_manager():
            skin.dress(bar)
            bar.place(relx=1, rely=0, relheight=1, anchor="ne")
    elif bar.winfo_manager():
        bar.place_forget()
        canvas.yview_moveto(0)


def _cut(font, text, room):
    """The text, or as much of it as fits."""
    if font.measure(text) <= room:
        return text
    while text and font.measure(text + "...") > room:
        text = text[:-1]
    return text.rstrip() + "..." if text else ""


def draw_one(c, skin, x0, y0, w, h, graph):
    t, old, colours = skin.t, skin.name == OLD, LINES[skin.name]
    head, small = skin.font(10 if old else 11, True), skin.font(8)
    hh, sh = head.metrics("linespace"), small.metrics("linespace")
    pad = 8
    c.create_rectangle(x0, y0, x0 + w - 1, y0 + h - 1, fill=t["panel"], outline=t["panel"] if not old else "#000000")
    if old:                                 # a little window of its own: raised edge, blue title
        c.create_line(x0, y0 + h - 2, x0, y0, x0 + w - 1, y0, fill="#ffffff")
        c.create_rectangle(x0 + 3, y0 + 3, x0 + w - 4, y0 + hh + 6, fill=t["title_bg"], outline="")
        c.create_text(x0 + pad, y0 + 5, text=_cut(head, graph["title"], w - 2 * pad), fill=t["title_ink"], anchor="nw", font=head)
        y = y0 + hh + 10
    else:
        c.create_text(x0 + pad, y0 + 6, text=_cut(head, graph["title"], w - 2 * pad), fill=t["ink"], anchor="nw", font=head)
        y = y0 + 6 + hh
    c.create_text(x0 + pad, y, text=_cut(small, graph["about"], w - 2 * pad), fill=t["soft"], anchor="nw", font=small)
    y += sh
    data = [(key, name, row) for key, name, row in graph["lines"] if row]
    if not data:
        c.create_text(x0 + w // 2, (y + y0 + h) // 2, text="nothing to show yet", fill=t["soft"], font=small)
        return
    if len(data) > 1:                       # which line is which, and its newest number
        x = x0 + pad
        for key, name, row in data:
            words = f"{name} {tidy(row[-1])}"
            wide = 16 + small.measure(words)
            if x > x0 + pad and x + wide > x0 + w - pad:
                x, y = x0 + pad, y + sh
            if old:
                c.create_rectangle(x, y + sh // 2 - 4, x + 10, y + sh // 2 + 4, fill=colours[key], outline="#000000")
            else:
                c.create_line(x, y + sh // 2 + 1, x + 11, y + sh // 2 + 1, fill=colours[key], width=3)
            c.create_text(x + 15, y, text=words, fill=t["ink"], anchor="nw", font=small)
            x += wide + 10
        y += sh
    top, foot = y + 6, y0 + h - 5
    lowest, highest = min(min(r) for _, _, r in data), max(max(r) for _, _, r in data)
    c.create_text(x0 + pad, foot, text=_cut(small, f"lowest {tidy(lowest)}, highest {tidy(highest)}", w - 2 * pad), fill=t["soft"], anchor="sw", font=small)
    bottom = foot - sh - 2
    marks = bottom - sh - top > 30          # a very low graph leaves the clock out
    if marks:
        bottom -= sh + 2
    if bottom - top < 8:
        return
    lo, hi = span_of([r for _, _, r in data])
    steps = ticks(lo, hi, 4 if bottom - top > 70 else 2)
    left = x0 + pad + max([small.measure(tidy(s)) for s in steps] or [0]) + 6
    right = x0 + w - pad - 2
    if right - left < 20:
        left = x0 + pad
    plot, rule = ("#000000", "#006000") if old else (t["panel"], t["line"])
    if old:
        c.create_rectangle(left - 1, top - 2, right + 1, bottom + 1, fill=plot, outline="#808080")
        c.create_line(left - 1, bottom + 1, right + 1, bottom + 1, right + 1, top - 2, fill="#ffffff")

    def up(value):
        return bottom - (bottom - top) * (value - lo) / (hi - lo)
    for s in steps:
        c.create_line(left, up(s), right, up(s), fill=rule)
        if left > x0 + pad:
            c.create_text(left - 5, up(s), text=tidy(s), fill=t["soft"], anchor="e", font=small)
    if marks:
        full = -1000
        for at, words in time_marks(graph["x"], graph["clock"], max(1, (right - left) // 75)) if graph["clock"] else \
                reversed(time_marks(graph["x"], None, max(1, (right - left) // 75))):
            x, half = left + (right - left) * at, small.measure(words) / 2
            mid = min(max(x, left + half), right - half)
            if mid - half > full + 6:
                c.create_line(x, bottom, x, bottom + 3, fill=t["soft"])
                c.create_text(mid, bottom + 3, text=words, fill=t["soft"], anchor="n", font=small)
                full = mid + half
    drawn = []
    for key, _, row in data:
        middle, low, high = squeeze(row, max(20, int(right - left) // 2))
        n = max(len(middle) - 1, 1)
        xs = [left + (right - left) * i / n for i in range(len(middle))]
        drawn.append((colours[key], xs, middle, low, high))
    for colour, xs, middle, low, high in drawn:         # the spread behind, all of it before any line
        if low is not middle and len(xs) > 1:
            shape = [q for x, v_ in zip(xs, high) for q in (x, up(v_))] + [q for x, v_ in zip(reversed(xs), reversed(low)) for q in (x, up(v_))]
            c.create_polygon(*shape, fill=mix(plot, colour, 0.3), outline="")
    for colour, xs, middle, low, high in drawn:
        if len(xs) > 1:
            c.create_line(*[q for x, v_ in zip(xs, middle) for q in (x, up(v_))], fill=colour, width=1 if old else 2)
        else:
            c.create_oval(right - 3, up(middle[0]) - 3, right + 3, up(middle[0]) + 3, fill=colour, outline="")


# ---------------------------------------------------------------- the Details list

class DetailsList:
    """The groups of the Details window, standing beside the planet. show() costs a look at each value, and touches only what changed."""

    def __init__(self, parent, skin, width=330):
        tk = skin.tk
        self.tk, self.skin, self.width = tk, skin, width
        self.frame = tk.Frame(parent, bg="#1e1e1e", bd=1, relief="solid")
        self.frame.pack_propagate(False)
        self.view = tk.Canvas(self.frame, highlightthickness=0, bd=0, background="#1e1e1e")
        self.bar = tk.Scrollbar(self.frame, command=self.view.yview)
        self.view.configure(yscrollcommand=self.bar.set)
        self.view.pack(side="left", fill="both", expand=True)
        self.page = tk.Frame(self.view, bg="#1e1e1e")
        self.view.create_window(0, 0, window=self.page, anchor="nw")
        self.names, self.cells, self.room = None, {}, None
        self.view.bind("<Configure>", lambda e: self.fit())

    def size(self, width):
        """How wide the list may be in this window."""
        if width != self.width or self.frame.cget("width") != width:
            self.width = width
            self.frame.configure(width=width)
            self.names = None               # the lines break elsewhere

    def show(self, blocks):
        names = [(group, [name for name, _ in rows]) for group, rows in blocks]
        if names != self.names:
            self.names = names
            self.cells.clear()
            for old in self.page.winfo_children():
                old.destroy()
            tk, row = self.tk, 0
            left = int(self.width * 0.38)
            for group, rows in blocks:
                head = tk.Label(self.page, text=group, bg="#1e1e1e", fg="white", font=("TkDefaultFont", 11, "bold"), anchor="w")
                head.grid(row=row, column=0, columnspan=2, sticky="w", padx=10, pady=(8, 2))
                row += 1
                for name, _ in rows:
                    tk.Label(self.page, text=name, bg="#1e1e1e", fg="#a0a0a0", anchor="w", justify="left", wraplength=left - 12).grid(
                        row=row, column=0, sticky="nw", padx=(10, 4), pady=1)
                    cell = tk.Label(self.page, text="", bg="#1e1e1e", fg="white", anchor="w", justify="left", wraplength=self.width - left - 44)
                    cell.grid(row=row, column=1, sticky="nw", pady=1)
                    self.cells[group, name] = cell
                    row += 1
            self.page.grid_columnconfigure(0, minsize=left)
            self.page.grid_columnconfigure(1, minsize=self.width - left - 34)
            for w in [self.view, self.page] + self.page.winfo_children():
                w.bind("<MouseWheel>", lambda e: self.wheel(e.delta))
            self.skin.dress(self.frame)
            self.room = None
        changed = False
        for group, rows in blocks:
            for name, value in rows:
                if self.cells[group, name].cget("text") != value:
                    self.cells[group, name].configure(text=value)
                    changed = True
        if changed or self.room is None:
            self.fit()

    def fit(self):
        """The scroll bar is there only when the list is higher than its place."""
        need, have = self.page.winfo_reqheight(), self.view.winfo_height()
        if (need, have) == self.room:
            return
        self.room = (need, have)
        self.view.configure(scrollregion=(0, 0, 1, max(need, have)))
        if need > have > 1:
            if not self.bar.winfo_manager():
                self.bar.pack(side="right", fill="y", before=self.view)
        elif self.bar.winfo_manager():
            self.bar.pack_forget()
            self.view.yview_moveto(0)

    def wheel(self, delta):
        if self.bar.winfo_manager():
            self.view.yview_scroll(-1 if delta > 0 else 1, "units")
