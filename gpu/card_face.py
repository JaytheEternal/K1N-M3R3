# card_face.py -- the picture stays on the card, and the card shows it itself.
# CardPicture is a picture that is still in the painter's image_buf; CardFace owns the
# wgpu canvas context on the picture widget and presents that buffer straight to it.
# wgpu is imported inside the class, not at the top, so the processor version still
# opens without it.

import weakref


class CardPicture:
    """A picture on the card, like a PIL picture: .size, .width, .height, .info.
    The painter is held weakly, so a closed world's painter is not kept alive by a
    picture of it. image() reads the picture back; it is right only while this is
    the painter's last picture."""

    def __init__(self, painter, W, H):
        self._painter = weakref.ref(painter)
        self.number = painter.painted
        self.width, self.height = W, H
        self.info = {}

    @property
    def size(self):
        return self.width, self.height

    def painter(self):
        return self._painter()

    def matches(self):
        painter = self._painter()
        return painter is not None and painter.painted == self.number

    def image(self):
        """The PIL RGB picture, read back from the card. Worker thread only."""
        painter = self._painter()
        if painter is None or painter.painted != self.number:
            raise RuntimeError("that picture is no longer the painter's last picture")
        import numpy as np
        from PIL import Image
        raw = painter.world.device.queue.read_buffer(
            painter.image_buf, 0, self.width * self.height * 4)
        four = np.frombuffer(raw, np.uint8, self.width * self.height * 4)
        four = four.reshape(self.height, self.width, 4)
        out = np.empty((self.height, self.width, 3), np.uint8)
        for i in range(3):
            out[..., i] = four[..., i]
        return Image.fromarray(out)


def fit(box_w, box_h, W, H):
    """Where a W x H picture goes in a box_w x box_h widget, and how big it is shown:
    (x, y, shown_w, shown_h). The same sum loop used for the PIL picture."""
    sc = min(box_w / W, box_h / H)
    shown_w, shown_h = max(1, int(W * sc)), max(1, int(H * sc))
    return (box_w - shown_w) // 2, (box_h - shown_h) // 2, shown_w, shown_h


SHADER = """
struct Params {
    W: i32, H: i32, shown_w: i32, shown_h: i32,
    off_x: i32, off_y: i32, ring_on: i32, pad: i32,
    ring_x: f32, ring_y: f32, ring_r: f32, pad2: f32,
}
@group(0) @binding(0) var<uniform> P: Params;
@group(0) @binding(1) var<storage, read> PIX: array<u32>;

@vertex
fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4<f32> {
    var xy = array<vec2<f32>, 3>(vec2(-1.0, -1.0), vec2(3.0, -1.0), vec2(-1.0, 3.0));
    return vec4<f32>(xy[i], 0.0, 1.0);
}

@fragment
fn fs(@builtin(position) pos: vec4<f32>) -> @location(0) vec4<f32> {
    let q = vec2<i32>(floor(pos.xy));
    let local = q - vec2<i32>(P.off_x, P.off_y);
    var colour = vec4<f32>(0.0, 0.0, 0.0, 1.0);
    if (local.x >= 0 && local.y >= 0 && local.x < P.shown_w && local.y < P.shown_h) {
        let sx = i32(floor((f32(local.x) + 0.5) * f32(P.W) / f32(P.shown_w)));
        let sy = i32(floor((f32(local.y) + 0.5) * f32(P.H) / f32(P.shown_h)));
        colour = unpack4x8unorm(PIX[sy * P.W + sx]);
        colour.a = 1.0;
    }
    if (P.ring_on != 0) {
        let d = distance(pos.xy, vec2<f32>(P.ring_x, P.ring_y));
        if (d >= P.ring_r - 4.0 && d <= P.ring_r + 2.0) {
            colour = vec4<f32>(0.0, 0.0, 0.0, 1.0);
        }
        if (d >= P.ring_r - 2.0 && d <= P.ring_r) {
            colour = vec4<f32>(0.0, 229.0 / 255.0, 1.0, 1.0);
        }
    }
    return colour;
}
"""


class CardFace:
    """Owns the wgpu canvas context. All its methods run in the worker thread,
    except the constructor, which only remembers the window info."""

    def __init__(self, window_info, wgpu_module=None, context=None):
        self.window_info = dict(window_info)
        self.window_info["vsync"] = False   # the worker never waits for the screen
        self._wgpu = wgpu_module
        self.context = context
        self.device = None
        self.format = None
        self.pipeline = None
        self.layout = None
        self.params_buf = None
        self.bind_group = None
        self.buf = None
        self.box = None
        self.configured = False

    def _wgpu_mod(self):
        if self._wgpu is None:
            import wgpu
            self._wgpu = wgpu
        return self._wgpu

    def _context(self):
        if self.context is None:
            self.context = self._wgpu_mod().gpu.get_canvas_context(self.window_info)
        return self.context

    def _pick_format(self, device):
        """bgra8unorm if the window offers it, else rgba8unorm. Never a -srgb one:
        the colours would come out too light."""
        offered = []
        context = self._context()
        try:
            offered = list(context.get_capabilities(device.adapter).formats)
        except Exception:
            offered = []
        if not offered:
            try:
                offered = [context.get_preferred_format(device.adapter)]
            except Exception:
                offered = []
        offered = [str(f).replace("-srgb", "") for f in offered]
        if "bgra8unorm" in offered:
            return "bgra8unorm"
        return "rgba8unorm"

    def _configure(self, device):
        wgpu = self._wgpu_mod()
        context = self._context()
        self.format = self._pick_format(device)
        context.configure(device=device, format=self.format)
        self.configured = True
        self.box = None                     # the size is set again below
        shader = device.create_shader_module(code=SHADER)
        layout = self.layout = device.create_bind_group_layout(entries=[
            {"binding": 0, "visibility": wgpu.ShaderStage.FRAGMENT,
             "buffer": {"type": wgpu.BufferBindingType.uniform}},
            {"binding": 1, "visibility": wgpu.ShaderStage.FRAGMENT,
             "buffer": {"type": wgpu.BufferBindingType.read_only_storage}},
        ])
        self.pipeline = device.create_render_pipeline(
            layout=device.create_pipeline_layout(bind_group_layouts=[layout]),
            vertex={"module": shader, "entry_point": "vs"},
            fragment={"module": shader, "entry_point": "fs",
                      "targets": [{"format": self.format}]},
            primitive={"topology": wgpu.PrimitiveTopology.triangle_list})
        self.params_buf = device.create_buffer(
            size=48, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        self.bind_group = None
        self.buf = None

    def configure_again(self):
        """After a failure: unconfigure, so the next show configures again."""
        if self.context is not None and self.configured:
            try:
                self.context.unconfigure()
            except Exception:
                pass
        self.configured = False
        self.box = None

    def release(self):
        """Unconfigure and let go of the device, the pipeline and the buffers, so
        that a closed world's memory comes back."""
        self.configure_again()
        self.device = None
        self.pipeline = None
        self.layout = None
        self.params_buf = None
        self.bind_group = None
        self.buf = None
        self.format = None

    def show(self, device, buf, W, H, box_w, box_h, ring=None):
        """Present buf (W x H, four bytes a pixel, red in the lowest byte) centred
        in a box_w x box_h widget, black outside it, with the creature ring over it.
        Returns the shown size, or None for a box smaller than 2 x 2."""
        if box_w < 2 or box_h < 2:
            return None
        wgpu = self._wgpu_mod()
        if device is not self.device:
            # Each world has its own device: unconfigure, configure again, and make
            # a new pipeline and buffers.
            self.configure_again()
            self.device = device
            self._configure(device)
        elif not self.configured:
            self._configure(device)
        context = self._context()
        if self.box != (box_w, box_h):
            context.set_physical_size(box_w, box_h)
            self.box = (box_w, box_h)
        if buf is not self.buf:
            self.buf = buf
            self.bind_group = device.create_bind_group(
                layout=self.layout,
                entries=[
                    {"binding": 0, "resource": {"buffer": self.params_buf}},
                    {"binding": 1, "resource": {"buffer": buf}},
                ])
        x, y, shown_w, shown_h = fit(box_w, box_h, W, H)
        import struct
        ring_x, ring_y, ring_r = ring if ring is not None else (0.0, 0.0, 0.0)
        device.queue.write_buffer(self.params_buf, 0, struct.pack(
            "<8i3f f".replace(" ", ""), W, H, shown_w, shown_h, x, y,
            1 if ring is not None else 0, 0, ring_x, ring_y, ring_r, 0.0))
        texture = context.get_current_texture()
        enc = device.create_command_encoder()
        rp = enc.begin_render_pass(color_attachments=[{
            "view": texture.create_view(),
            "load_op": wgpu.LoadOp.clear,
            "clear_value": (0.0, 0.0, 0.0, 1.0),
            "store_op": wgpu.StoreOp.store,
        }])
        rp.set_pipeline(self.pipeline)
        rp.set_bind_group(0, self.bind_group)
        rp.draw(3)
        rp.end()
        device.queue.submit([enc.finish()])
        context.present()
        # Wait until the card is done, so the time of a picture stays honest, steps
        # aren't blamed for pictures, and no queue builds up.
        device.queue.read_buffer(buf, 0, 4)
        return shown_w, shown_h
