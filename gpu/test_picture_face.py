# test_picture_face.py -- the picture widget: the plain way with a stand-in for tk,
# the sums for centring and for the black edges, and the change from fast to plain
# when the fast way raises. No window, no graphics card.
# Run: python -B test_picture_face.py -> PICTURE FACE OK
import types

import picture_face

BAD = []


def check(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


class Widget:
    def __init__(self, parent=None, **kw):
        self.master, self.kw = parent, kw   # master, as real Tk calls it
        self.bindings = {}
        self.configured = {}
        self.placed = None
        self.manager = ""
        self.w, self.h = 100, 80

    def bind(self, event, handler, add=None):
        self.bindings.setdefault(event, []).append(handler)

    def configure(self, **kw):
        self.configured.update(kw)

    def place(self, **kw):
        self.placed, self.manager = kw, "place"

    def place_forget(self):
        self.manager = ""

    def pack(self, **kw):
        self.manager = "pack"

    def pack_forget(self):
        self.manager = ""

    def winfo_width(self):
        return self.w

    def winfo_height(self):
        return self.h

    def winfo_id(self):
        return 1234

    def winfo_manager(self):
        return self.manager

    def lift(self):
        self.lifted = True

    def destroy(self):
        self.destroyed = True
        self.manager = "" 


class Photo:
    def __init__(self, image):
        self.image = image

    def width(self):
        return self.image.width

    def height(self):
        return self.image.height

    def paste(self, image):
        self.image = image


def fake_tk():
    return types.SimpleNamespace(Label=Widget, Frame=Widget)


def image(w, h):
    return types.SimpleNamespace(width=w, height=h, size=(w, h))


def main():
    # The sums.
    check("centre, even", picture_face.centre(100, 80, 60, 40) == (20, 20))
    check("centre, odd keeps (w - shown) // 2", picture_face.centre(101, 81, 60, 40) == (20, 20))
    check("centre, full size", picture_face.centre(60, 40, 60, 40) == (0, 0))
    check("black edges", picture_face.black_edges(100, 80, 60, 40)
          == [(0, 0, 20, 80), (80, 0, 100, 80), (20, 0, 80, 20), (20, 60, 80, 80)],
          str(picture_face.black_edges(100, 80, 60, 40)))
    check("black edges, full size: none", picture_face.black_edges(60, 40, 60, 40) == [])
    check("black edges, one way full", picture_face.black_edges(100, 40, 60, 40)
          == [(0, 0, 20, 40), (80, 0, 100, 40)])

    # The plain way with a stand-in for tk.
    face = picture_face.PictureFace(object(), tk=fake_tk(), platform="linux",
                                    photo_factory=Photo)
    check("plain off Windows", face.way == "plain")
    seen = []
    face.bind("<ButtonPress-1>", lambda e: seen.append(e))
    face.show(image(60, 40))
    check("plain shows the picture", face.widget.configured.get("image") is face.photo
          and face.photo.image.size == (60, 40))
    face.show(image(60, 40))
    check("plain pastes the same size", face.widget.configured.get("image") is face.photo)
    face.show(image(50, 30))
    check("plain makes a new photo for a new size", face.photo.image.size == (50, 30))
    face.words("Picture hidden. The world runs on.")
    check("plain words", face.widget.configured.get("image") == ""
          and face.widget.configured.get("text") == "Picture hidden. The world runs on.")
    face.show(image(50, 30))
    check("plain picture again after words", face.widget.configured.get("text") == "")

    # The fast way, with a stand-in ImageWin, and its change to plain when it raises.
    drawn = []

    class Dib:
        fail = False

        def __init__(self, mode, size):
            if Dib.fail:
                raise RuntimeError("no dib")
            self.mode, self.size = mode, size

        def paste(self, im, box=None):
            if Dib.fail:
                raise RuntimeError("no paste")
            self.pasted = im

        def draw(self, handle, box):
            if Dib.fail:
                raise RuntimeError("no draw")
            drawn.append((handle, box))
    imagewin = types.SimpleNamespace(Dib=Dib, HWND=lambda wid: ("hwnd", wid))
    said = []
    face = picture_face.PictureFace(object(), tk=fake_tk(), platform="win32",
                                    imagewin=imagewin, photo_factory=Photo,
                                    on_fallback=lambda: said.append(True))
    check("fast on Windows", face.way == "fast" and face.widget.kw.get("background") == "")
    face.bind("<ButtonPress-1>", lambda e: seen.append(e))
    widget = face.widget
    face.show(image(60, 40))
    check("fast draws centred", drawn[-1] == (("hwnd", 1234), (20, 20, 80, 60)), str(drawn))
    check("fast paints the black edges", ("hwnd", 1234) and len(drawn) == 5, str(drawn))
    drawn.clear()
    face.show(image(60, 40))
    check("fast edges only when something changed", drawn == [(("hwnd", 1234), (20, 20, 80, 60))],
          str(drawn))
    face.widget.w, face.widget.h = 120, 90
    drawn.clear()
    face._configure(None)
    check("fast redraws on Configure, edges and all", len(drawn) == 5
          and drawn[-1] == (("hwnd", 1234), (30, 25, 90, 65)), str(drawn))
    face.words("Picture hidden. The world runs on.")
    check("fast words are a child label", face.words_label is not None
          and face.words_label.master is widget and face.words_label.manager == "place")
    face.show(image(60, 40))
    check("fast words go when a picture shows", face.words_label.manager == "")

    Dib.fail = True
    face.show(image(70, 50))
    check("fast raises: plain for good", face.way == "plain")
    check("fast raises: said once", said == [True])
    check("fast raises: the widget is the same", face.widget is widget)
    check("fast raises: the picture is kept", face.label is not None
          and face.label.configured.get("image") is face.photo
          and face.photo.image.size == (70, 50))
    check("fast raises: mouse bindings kept", "<ButtonPress-1>" in face.label.bindings
          and "<ButtonPress-1>" in widget.bindings)
    face.show(image(70, 50))
    check("plain after the fall back, still said once", face.way == "plain" and said == [True])

    # The third way, and both ways back.
    parent = object()
    exposed = []
    face = picture_face.PictureFace(parent, tk=fake_tk(), platform="linux",
                                    photo_factory=Photo, forced="card",
                                    on_expose=lambda: exposed.append(True))
    check("card way forced", face.way == "card" and face.surface is not None
          and face.surface.master is face.widget and face.surface.kw.get("background") == "")
    face.bind("<ButtonPress-1>", lambda e: seen.append(e))
    check("card surface carries the bindings", "<ButtonPress-1>" in face.surface.bindings)
    check("card surface expose is reported", "<Expose>" in face.surface.bindings)
    face.words("Picture hidden. The world runs on.")
    check("card words are a sibling over the widget", face.words_label.master is parent
          and face.words_label.placed.get("in_") is face.widget
          and getattr(face.words_label, "lifted", False))
    face.hide_words()
    check("card words hide", face.words_label.manager == "")
    first = face.words_label
    face.words("Picture hidden. The world runs on.")
    check("hidden a second time: the same label", face.words_label is first and first.manager == "place")
    surface = face.surface
    check("card back to plain off Windows", face.to_usual() == "plain" and face.surface is None
          and getattr(surface, "destroyed", False) and face.label is not None)
    face.show(image(60, 40))
    check("plain shows after the card way", face.label.configured.get("image") is face.photo)

    class Dib2:
        def __init__(self, mode, size):
            self.size = size

        def paste(self, im, box=None):
            pass

        def draw(self, handle, box):
            drawn.append((handle, box))
    face = picture_face.PictureFace(object(), tk=fake_tk(), platform="win32",
                                    imagewin=types.SimpleNamespace(
                                        Dib=Dib2, HWND=lambda wid: ("hwnd", wid)),
                                    photo_factory=Photo, forced="card")
    check("card way on Windows", face.way == "card")
    check("card back to fast on Windows", face.to_usual() == "fast" and face.surface is None)
    drawn.clear()
    face.show(image(60, 40))
    check("fast shows after the card way", drawn and drawn[-1][1] == (20, 20, 80, 60), str(drawn))

    print("PICTURE FACE OK" if not BAD else "PICTURE FACE FAIL %s" % BAD)
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
