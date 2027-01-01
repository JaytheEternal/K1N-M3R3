# picture_face.py -- the widget the picture sits in, and how the picture gets there.
# Plain: a Label and a PhotoImage, for every system that isn't Windows.
# Fast, Windows only: a Frame Tk never paints over, and one ImageWin.Dib drawn straight
# to its window. If anything in the fast way raises, it changes to plain for good,
# keeps the picture on screen, and says so once through on_fallback.
# Card: the same Frame, with a child Frame filling it whose window the graphics card
# presents into itself (card_face.CardFace, driven by the worker). Nothing Tk or GDI
# ever draws into that child. If the card way gives up, to_usual() takes the child
# away and the fast or plain way carries on in the same widget.

import sys


def centre(box_w, box_h, w, h):
    """Where a w x h picture's top left corner sits in a box_w x box_h widget, centred
    to the pixel. Clicks use this same sum."""
    return (box_w - w) // 2, (box_h - h) // 2


def black_edges(box_w, box_h, w, h):
    """The rectangles of black around a centred w x h picture in a box_w x box_h
    widget: left, right, top, bottom, the empty ones left out."""
    x, y = centre(box_w, box_h, w, h)
    rects = [(0, 0, x, box_h), (x + w, 0, box_w, box_h),
             (x, 0, x + w, y), (x, y + h, x + w, box_h)]
    return [r for r in rects if r[2] > r[0] and r[3] > r[1]]


class PictureFace:
    """Owns the picture widget. `widget` is what is packed, bound, measured, and used
    for place(in_=...); it never changes, even when the fast way gives up, so mouse
    bindings and the panels placed over it keep working. `way` is "fast" or "plain"."""

    def __init__(self, parent, tk=None, platform=None, imagewin=None,
                 photo_factory=None, on_fallback=None, forced=None, on_expose=None):
        if tk is None:
            import tkinter as tk
        self.tk = tk
        self.parent = parent
        self.on_expose = on_expose
        self.surface = None                 # card way: the child Frame the card presents into
        self.on_fallback = on_fallback
        self.photo_factory = photo_factory
        self.bindings = []                  # (event, handler) the window asked for
        self.photo = None                   # plain way: the PhotoImage on screen
        self.label = None                   # plain way inside a fast frame, after a fall back
        self.words_label = None             # the "Picture hidden" line, only while hidden
        self.dib = None                     # fast way: the Dib, made again when the size changes
        self.black = None                   # fast way: a 1x1 black Dib for the edges
        self.last = None                    # the last picture shown, for Expose / Configure
        self.edges_for = None               # (widget size, picture size) the edges were painted for
        self.said = False                   # the fall back has been said once
        platform = sys.platform if platform is None else platform
        self.platform = platform
        self.imagewin = imagewin
        if forced == "card":
            self.way = "card"
            self.widget = tk.Frame(parent, background="")
            self._make_surface()
            return
        if forced == "plain":
            self.way = "plain"
            self.widget = tk.Label(parent, background="black")
            return
        if platform.startswith("win") or forced == "fast":
            if self.imagewin is None:
                try:
                    from PIL import ImageWin
                    self.imagewin = ImageWin
                except Exception:
                    self.imagewin = None
            if self.imagewin is not None:
                self.way = "fast"
                # background="" so that Tk never paints over what the Dib draws
                self.widget = tk.Frame(parent, background="")
                self.widget.bind("<Expose>", self._expose, add="+")
                self.widget.bind("<Configure>", self._configure, add="+")
                return
        self.way = "plain"
        self.widget = tk.Label(parent, background="black")

    def bind(self, event, handler):
        """A mouse binding on the picture. Kept, so a fall back to plain can put it on
        the label that then covers the frame."""
        self.bindings.append((event, handler))
        self.widget.bind(event, handler, add="+")
        for child in (self.label, self.words_label, self.surface):
            if child is not None:
                child.bind(event, handler, add="+")

    def _bind_children(self, child):
        for event, handler in self.bindings:
            child.bind(event, handler, add="+")

    def show(self, image):
        """A PIL RGB picture, centred, black around it."""
        self.last = image
        self.hide_words()
        if self.way == "fast":
            try:
                self._show_fast(image)
                return
            except Exception:
                self._fall_back()
        self._show_plain(image)

    def words(self, text):
        """The "Picture hidden" line in place of a picture."""
        if self.way == "card":
            # A sibling of the widget, placed over all of it and lifted: nothing Tk
            # draws into the surface itself.
            if self.words_label is None or self.words_label.parent is not self.parent:
                self.words_label = self.tk.Label(self.parent, text=text, background="black",
                                                 foreground="#a0a0a0")
                self._bind_children(self.words_label)
            else:
                self.words_label.configure(text=text)
            self.words_label.place(in_=self.widget, x=0, y=0, relwidth=1.0, relheight=1.0)
            self.words_label.lift()
            return
        if self.way == "fast":
            try:
                if self.words_label is None:
                    self.words_label = self.tk.Label(self.widget, text=text, background="black",
                                                     foreground="#a0a0a0")
                    self._bind_children(self.words_label)
                else:
                    self.words_label.configure(text=text)
                # over the whole widget: Tk never clears the last picture under a Frame without a background
                self.words_label.place(x=0, y=0, relwidth=1.0, relheight=1.0)
                self.edges_for = None       # the next picture paints its edges again
                return
            except Exception:
                self._fall_back()
        target = self.label if self.label is not None else self.widget
        target.configure(image="", text=text, fg="#a0a0a0")

    def hide_words(self):
        if self.words_label is not None:
            self.words_label.place_forget()

    _hide_words = hide_words

    def _make_surface(self):
        self.surface = self.tk.Frame(self.widget, background="")
        self._bind_children(self.surface)
        self.surface.place(x=0, y=0, relwidth=1.0, relheight=1.0)
        if self.on_expose is not None:
            self.surface.bind("<Expose>", lambda e: self.on_expose(), add="+")

    def to_usual(self):
        """The card way gave up: the child Frame goes, and the fast way (Windows) or
        the plain way carries on in the same widget, bindings and panels untouched."""
        if self.way != "card":
            return self.way
        self.hide_words()
        if self.surface is not None:
            self.surface.destroy()
            self.surface = None
        if self.words_label is not None and self.words_label.parent is self.parent:
            self.words_label.destroy()
            self.words_label = None
        if self.platform.startswith("win"):
            if self.imagewin is None:
                try:
                    from PIL import ImageWin
                    self.imagewin = ImageWin
                except Exception:
                    self.imagewin = None
            if self.imagewin is not None:
                self.way = "fast"
                self.dib = self.black = None
                self.edges_for = None
                self.widget.bind("<Expose>", self._expose, add="+")
                self.widget.bind("<Configure>", self._configure, add="+")
                return self.way
        self.way = "plain"
        if self.label is None:
            self.label = self.tk.Label(self.widget, background="black")
            self._bind_children(self.label)
            self.label.place(x=0, y=0, relwidth=1.0, relheight=1.0)
        return self.way

    def _photo(self, image):
        if self.photo_factory is not None:
            return self.photo_factory(image)
        from PIL import ImageTk
        return ImageTk.PhotoImage(image)

    def _show_plain(self, image):
        target = self.label if self.label is not None else self.widget
        if self.photo is None or self.photo.width() != image.width \
                or self.photo.height() != image.height:
            self.photo = self._photo(image)
        else:
            self.photo.paste(image)
        target.configure(image=self.photo, text="")

    def _show_fast(self, image, edges=False):
        box_w = max(self.widget.winfo_width(), 1)
        box_h = max(self.widget.winfo_height(), 1)
        if self.dib is None or self.dib.size != image.size:
            self.dib = self.imagewin.Dib("RGB", image.size)
        self.dib.paste(image, (0, 0, image.width, image.height))
        handle = self.imagewin.HWND(self.widget.winfo_id())
        if edges or self.edges_for != ((box_w, box_h), image.size):
            if self.black is None:
                from PIL import Image
                self.black = self.imagewin.Dib("RGB", (1, 1))
                self.black.paste(Image.new("RGB", (1, 1)), (0, 0, 1, 1))
            for rect in black_edges(box_w, box_h, image.width, image.height):
                self.black.draw(handle, rect)
            self.edges_for = ((box_w, box_h), image.size)
        x, y = centre(box_w, box_h, image.width, image.height)
        self.dib.draw(handle, (x, y, x + image.width, y + image.height))

    def _redraw(self):
        """Expose / Configure: the last picture again at once, edges and all."""
        if self.way != "fast" or self.last is None or self.words_label is not None \
                and self.words_label.winfo_manager():
            return
        try:
            self._show_fast(self.last, edges=True)
        except Exception:
            self._fall_back()
            if self.last is not None:
                self._show_plain(self.last)

    def _expose(self, event):
        self._redraw()

    def _configure(self, event):
        self._redraw()

    def _fall_back(self):
        """The fast way raised: plain for good, the picture kept, said once. The widget
        stays the same Frame, with a Label filling it, so bindings and the panels
        placed over it are untouched."""
        if self.way == "plain":
            return
        self.way = "plain"
        self.dib = self.black = None
        if self.label is None:
            self.label = self.tk.Label(self.widget, background="black")
            self._bind_children(self.label)
            self.label.place(x=0, y=0, relwidth=1.0, relheight=1.0)
        if not self.said:
            self.said = True
            if self.on_fallback is not None:
                self.on_fallback()
