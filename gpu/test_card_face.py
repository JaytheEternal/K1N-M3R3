# test_card_face.py -- the card shows the picture itself, with stand-ins: fit, a
# picture that no longer matches, another device, release, a small box, failures,
# and the worker calling render_frame() without arguments in the other ways.
# No window, no graphics card. Run: python -B test_card_face.py -> CARD FACE OK
import gc
import random
import types
import weakref

import card_face
import viewer

BAD = []


def check(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


class Queue:
    def __init__(self):
        self.reads = []
        self.submitted = 0

    def write_buffer(self, buf, offset, data):
        pass

    def submit(self, encoders):
        self.submitted += len(encoders)

    def read_buffer(self, buf, offset, size):
        self.reads.append((buf, offset, size))
        return bytes(size)


class Device:
    def __init__(self, name):
        self.name = name
        self.adapter = object()
        self.queue = Queue()
        self.buffers = []

    def create_shader_module(self, code):
        return object()

    def create_bind_group_layout(self, entries):
        return object()

    def create_pipeline_layout(self, bind_group_layouts):
        return object()

    def create_render_pipeline(self, **kw):
        pipe = types.SimpleNamespace(format=kw["fragment"]["targets"][0]["format"])
        pipe.get_bind_group_layout = lambda i: object()
        return pipe

    def create_buffer(self, size, usage):
        buf = types.SimpleNamespace(size=size)
        self.buffers.append(buf)
        return buf

    def create_bind_group(self, layout, entries):
        return object()

    def create_command_encoder(self):
        rp = types.SimpleNamespace(set_pipeline=lambda p: None,
                                   set_bind_group=lambda i, g: None,
                                   draw=lambda n: None, end=lambda: None)
        return types.SimpleNamespace(begin_render_pass=lambda **kw: rp,
                                     finish=lambda: object())


class Context:
    def __init__(self, formats=("bgra8unorm", "bgra8unorm-srgb")):
        self.formats = formats
        self.calls = []

    def _get_capabilities(self, adapter):
        return dict(formats=list(self.formats))

    def configure(self, device=None, format=None):
        self.calls.append(("configure", device.name, format))

    def unconfigure(self):
        self.calls.append(("unconfigure",))

    def set_physical_size(self, w, h):
        self.calls.append(("size", w, h))

    def get_current_texture(self):
        return types.SimpleNamespace(create_view=lambda: object())

    def present(self):
        self.calls.append(("present",))


def fake_wgpu():
    return types.SimpleNamespace(
        ShaderStage=types.SimpleNamespace(FRAGMENT=1),
        BufferBindingType=types.SimpleNamespace(uniform="uniform",
                                                read_only_storage="read-only-storage"),
        PrimitiveTopology=types.SimpleNamespace(triangle_list="triangle-list"),
        BufferUsage=types.SimpleNamespace(UNIFORM=1, COPY_DST=2),
        LoadOp=types.SimpleNamespace(clear="clear"),
        StoreOp=types.SimpleNamespace(store="store"))


class Painter:
    def __init__(self, painted=3):
        self.painted = painted
        self.image_buf = object()
        self.world = types.SimpleNamespace(device=Device("a"))


def main():
    # fit against today's sum, 200 sizes.
    rng = random.Random(14)
    ok = True
    for _ in range(200):
        box_w, box_h = rng.randint(2, 2000), rng.randint(2, 2000)
        W, H = rng.randint(1, 2000), rng.randint(1, 2000)
        sc = min(box_w / W, box_h / H)
        shown = (max(1, int(W * sc)), max(1, int(H * sc)))
        want = ((box_w - shown[0]) // 2, (box_h - shown[1]) // 2, shown[0], shown[1])
        ok = ok and card_face.fit(box_w, box_h, W, H) == want
    check("fit is today's sum for 200 sizes", ok)

    # A picture that doesn't match any more raises; the painter is held weakly.
    painter = Painter()
    pic = card_face.CardPicture(painter, 4, 2)
    check("picture size and info", pic.size == (4, 2) and pic.width == 4 and pic.info == {})
    painter.painted = 4
    try:
        pic.image()
        raised = False
    except RuntimeError:
        raised = True
    check("a picture that doesn't match any more raises", raised)
    ref = weakref.ref(painter)
    del painter
    gc.collect()
    check("the picture holds the painter weakly", ref() is None and not pic.matches())

    # Another device means unconfigure, then configure. Format never -srgb.
    context = Context()
    face = card_face.CardFace({"window": 1}, wgpu_module=fake_wgpu(), context=context)
    check("vsync is off in the window info", face.window_info.get("vsync") is False)
    dev_a, dev_b = Device("a"), Device("b")
    buf = object()
    shown = face.show(dev_a, buf, 100, 50, 200, 200)
    check("show returns the shown size", shown == (200, 100), str(shown))
    check("bgra8unorm chosen, never -srgb", face.format == "bgra8unorm")
    check("present, then 4 bytes read back", context.calls[-1] == ("present",)
          and dev_a.queue.reads[-1][1:] == (0, 4))
    face.show(dev_b, buf, 100, 50, 200, 200)
    kinds = [c[0] for c in context.calls]
    check("another device: unconfigure, then configure",
          kinds[-4:] == ["unconfigure", "configure", "size", "present"], str(context.calls))
    check("another device: configured for it", ("configure", "b", "bgra8unorm") in context.calls)

    # A small box does nothing.
    calls = list(context.calls)
    check("a box smaller than 2x2 does nothing", face.show(dev_b, buf, 100, 50, 1, 200) is None
          and context.calls == calls)

    # release lets go.
    dev_ref = weakref.ref(dev_b)
    face.release()
    check("release unconfigures", context.calls[-1] == ("unconfigure",))
    del dev_b
    gc.collect()
    check("release lets go of the device", dev_ref() is None and face.device is None
          and face.pipeline is None and face.params_buf is None and face.bind_group is None)

    # One failure is skipped, the third in a row changes the way for good; and the
    # worker calls render_frame() without arguments in the other ways.
    v = viewer.Viewer.__new__(viewer.Viewer)
    v.paused, v.was_paused = True, True
    v.rate_cap, v.next_step_t = 50, 0.0
    v.hidden = v.minimized = False
    v.draw_now, v.pic_rate = True, 60
    v.pic_t, v.pic_d = 0.0, 0.0
    v.pic_t0, v.pic_n, v.last_pps = None, 0, 0.0
    v.face_wh = (200, 200)
    v.card_failures, v.card_fallback = 0, False
    v.card_ring = lambda shown, box, place=None: None
    v.make_click_copy = lambda: None
    calls = []

    class FailingFace:
        def __init__(self):
            self.again = 0

        def show(self, *a, **kw):
            raise RuntimeError("no present")

        def configure_again(self):
            self.again += 1
    v.card_face = FailingFace()
    painter = Painter(painted=1)
    frame = card_face.CardPicture(painter, 100, 50)
    v.picture_way = "card"
    v.render_frame = lambda read=True: (calls.append(read), frame)[1]
    check("one failure is skipped", v.tick() is None and v.card_failures == 1
          and v.card_face.again == 1 and not v.card_fallback)
    v.draw_now = True
    check("two failures still skipped", v.tick() is None and v.card_failures == 2
          and not v.card_fallback)
    v.draw_now = True
    check("the third in a row changes the way for good", v.tick() is None
          and v.card_failures == 3 and v.card_fallback)
    check("the worker let go of the window before it asks for the change", v.card_face is None
          and v.picture_way != "card" and v.card_error != "")
    check("the card way renders with read=False", calls == [False, False, False], str(calls))

    calls.clear()
    v.picture_way = "fast"
    plain = types.SimpleNamespace(info={}, size=(100, 50), width=100, height=50)
    v.render_frame = lambda *a, **kw: (calls.append((a, kw)), plain)[1]
    v.draw_now = True
    check("the other ways render and show as before", v.tick() is plain)
    check("render_frame() without arguments in the other ways", calls == [((), {})], str(calls))

    print("CARD FACE OK" if not BAD else "CARD FACE FAIL %s" % BAD)
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
