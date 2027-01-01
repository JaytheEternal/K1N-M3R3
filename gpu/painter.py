"""painter.py -- GPU square-colour painter (spec v0.3B, jobs P1 + P2 + P3 + P4).

Runs paint_globe.wgsl on world.device:
  * square_colour: one thread per square, producing globe_colors.square_rgb's
    uint8 colours on the GPU (stretch percentiles computed on the CPU).
  * paint_pixels (P2): one thread per OUTPUT PIXEL, writing the ground
    picture (net / map / sphere views, no creatures) from the colour buffer.
  * diet_stats + paint_dots (P3): 1x1 px creature dots drawn after the ground,
    coloured like globe_colors.creature_rgb (hue from the diet genes, value
    from energy); the diet statistics are computed on the CPU in between.
  * P4: paint() caches the stretch percentiles (lo/hi) and the diet statistics
    (LUT, mx, my, elo, ehi, mode) and recomputes them only on the first call,
    then every `refresh` paint() calls, or when the hue mode changes; between
    refreshes it skips world.get_field() and the diet-stats read-back (the
    stats buffer keeps its values). square_colours() recomputes on every call.
"""
import math
import os

import numpy as np
import wgpu
import globe_geom as gg
import snap_globe as sg


def rgb_of(raw, W, H):
    """The picture as (H, W, 3) bytes from the card's four bytes a pixel. Colour by colour: numpy copies [..., :3] in one go
    pixel by pixel, three to four times as slowly, and the sim waits for it."""
    four = np.frombuffer(raw, np.uint8, W * H * 4).reshape(H, W, 4)
    out = np.empty((H, W, 3), np.uint8)
    for i in range(3):
        out[..., i] = four[..., i]
    return out


class GpuPainter:
    def __init__(self, world, refresh=30):
        """refresh: how many paint() calls between recomputations of the
        stretch percentiles and the diet statistics (P4 caching)."""
        self.world = world
        self.refresh = max(1, int(refresh))
        self.painted = 0                    # one more at every paint: a picture on the card is right only while it is the last
        self._calls = 0          # paint() calls so far (P4 refresh counter)
        self._bounds_cache = None  # cached (lo_food, hi_food, lo_det, hi_det, lo_chem, hi_chem)
        self._bounds_pct = None  # pct the cached bounds were computed with
        self._dots = None        # cached (mode, gx, gy) as returned by _diet_stats
        self._dots_hue = None    # hue mode the cached dots stats were computed with
        d = world.device
        S = world.p.S
        cap = world.p.capacity

        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paint_globe.wgsl")
        with open(path, "r") as f:
            module = d.create_shader_module(code=f.read())

        # explicit bind group layout: 0 uniform params, 1..3 read-only storage
        # (field, nq, aq), 4 read-write storage (colour), 5 uniform Q,
        # 6 read-write storage (image), 7 read-only storage (frames),
        # 8 read-only storage (parts), 9 read-only storage (diet stats),
        # 10 read-write storage (xyl), 11 uniform (dots params), 12 uniform
        # (window crop: x0, y0, sx, sy, sq_px, shapes, vmax16).
        def ent(b, bt):
            return {"binding": b, "visibility": wgpu.ShaderStage.COMPUTE,
                    "buffer": {"type": bt}}
        bgl = d.create_bind_group_layout(entries=[
            ent(0, wgpu.BufferBindingType.uniform),
            ent(1, wgpu.BufferBindingType.read_only_storage),
            ent(2, wgpu.BufferBindingType.read_only_storage),
            ent(3, wgpu.BufferBindingType.read_only_storage),
            ent(4, wgpu.BufferBindingType.storage),
            ent(5, wgpu.BufferBindingType.uniform),
            ent(6, wgpu.BufferBindingType.storage),
            ent(7, wgpu.BufferBindingType.read_only_storage),
            ent(8, wgpu.BufferBindingType.read_only_storage),
            ent(9, wgpu.BufferBindingType.read_only_storage),
            ent(10, wgpu.BufferBindingType.storage),
            ent(11, wgpu.BufferBindingType.uniform),
            ent(12, wgpu.BufferBindingType.uniform),
            ent(13, wgpu.BufferBindingType.read_only_storage),   # spec CF1 C3: family ids
        ])
        self.bgl = bgl
        pl = d.create_pipeline_layout(bind_group_layouts=[bgl])
        self.pipe = d.create_compute_pipeline(
            layout=pl, compute={"module": module, "entry_point": "square_colour"})
        self.pipe_pixels = d.create_compute_pipeline(
            layout=pl, compute={"module": module, "entry_point": "paint_pixels"})
        self.pipe_dots = d.create_compute_pipeline(
            layout=pl, compute={"module": module, "entry_point": "paint_dots"})
        self.pipe_stats = d.create_compute_pipeline(
            layout=pl, compute={"module": module, "entry_point": "diet_stats"})

        self.param_buf = d.create_buffer(size=64, usage=(wgpu.BufferUsage.UNIFORM
                                                         | wgpu.BufferUsage.COPY_DST))
        self.colour_buf = d.create_buffer(size=4 * S, usage=(wgpu.BufferUsage.STORAGE
                                                             | wgpu.BufferUsage.COPY_SRC))
        self.q_buf = d.create_buffer(size=80, usage=(wgpu.BufferUsage.UNIFORM
                                                     | wgpu.BufferUsage.COPY_DST))
        frames = gg.FRAMES.astype(np.float32).ravel()
        self.frames_buf = d.create_buffer_with_data(
            data=frames, usage=wgpu.BufferUsage.STORAGE)
        self.frames_size = 4 * frames.size

        # P3 buffers: parts (the world's, read-only here), diet stats, xyl.
        cap = world.p.capacity
        self.cap = cap
        self.xyl_size = 12 * cap
        self.stats_size = 4 * (4 + 1024)
        self.dq_size = 16
        self.stats_buf = d.create_buffer(
            size=self.stats_size, usage=(wgpu.BufferUsage.STORAGE
                                         | wgpu.BufferUsage.COPY_DST))
        self.xyl_buf = d.create_buffer(
            size=self.xyl_size,
            usage=(wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC))
        self.dq_buf = d.create_buffer(size=self.dq_size, usage=(wgpu.BufferUsage.UNIFORM
                                                                | wgpu.BufferUsage.COPY_DST))
        self.wq_buf = d.create_buffer(size=32, usage=(wgpu.BufferUsage.UNIFORM
                                                      | wgpu.BufferUsage.COPY_DST))

        self._img_px = 0
        self.image_buf = None
        self.image_size = 0
        self._ensure_image(1)          # build the image buffer + bind groups now

    @staticmethod
    def _bounds(x, pct):
        """lo/hi for one stretch channel; hi <= lo makes the shader output 0."""
        p1 = float(np.percentile(x, 1.0))
        pP = float(np.percentile(x, pct))
        return p1, pP

    def _make_groups(self):
        """(Re)build the two bind groups (one per field buffer A/B)."""
        world = self.world
        p = world.p
        S = p.S
        fld = world.fld

        def e(b, buf, size):
            return {"binding": b, "resource": {"buffer": buf, "offset": 0, "size": size}}
        # spec CF1 C3/C4: GPU worlds always carry family ids (LS1); a world without them binds a 4-byte dummy
        fam_buf = getattr(world, "fam_buf", None)
        fam_size = getattr(world, "fam_size", 4)
        if fam_buf is None:
            fam_buf = world.device.create_buffer(size=4, usage=wgpu.BufferUsage.STORAGE)
        self.has_family = hasattr(world, "fam_buf")
        self.bind_groups = []
        for c in range(2):
            self.bind_groups.append(world.device.create_bind_group(layout=self.bgl, entries=[
                e(0, self.param_buf, 64),
                e(1, fld.fields[c], 4 * p.F * S),
                e(2, fld.nq_buf, 12 * S),
                e(3, fld.aq_buf, 4 * S),
                e(4, self.colour_buf, 4 * S),
                e(5, self.q_buf, 80),
                e(6, self.image_buf, self.image_size),
                e(7, self.frames_buf, self.frames_size),
                e(8, world.parts_buf, world.parts_size),
                e(9, self.stats_buf, self.stats_size),
                e(10, self.xyl_buf, self.xyl_size),
                e(11, self.dq_buf, self.dq_size),
                e(12, self.wq_buf, 32),
                e(13, fam_buf, fam_size),
            ]))

    def _ensure_image(self, px):
        """Image buffer sized for the largest view (4N*px x 3N*px); recreate
        only when px grows."""
        if self.image_buf is not None and px <= self._img_px:
            return
        N = self.world.p.N
        size = 4 * (4 * N * px) * (3 * N * px)
        self.image_buf = self.world.device.create_buffer(
            size=size, usage=(wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC))
        self.image_size = size
        self._img_px = px
        self._make_groups()

    def _compute_bounds(self, pct):
        """CPU stretch percentiles (P1 math); stores the result in
        _bounds_cache/_bounds_pct for paint()'s refresh logic and returns
        (lo_food, hi_food, lo_det, hi_det, lo_chem, hi_chem)."""
        world = self.world
        p = world.p
        field = world.get_field()                    # (F, S) uint32
        fd = field.astype(np.float64)
        aq = np.asarray(world.geom["aq"], np.float64)
        aq = np.where(aq == 0.0, 1.0, aq)            # guard; aq is positive in practice

        lo_food, hi_food = self._bounds(fd[0] / aq, pct)
        lo_det, hi_det = self._bounds(fd[1] / aq, pct)
        if p.F > 2:
            lo_chem, hi_chem = self._bounds(fd[2:].sum(0) / aq, pct)
        else:
            lo_chem = hi_chem = 0.0

        self._bounds_cache = (lo_food, hi_food, lo_det, hi_det, lo_chem, hi_chem)
        self._bounds_pct = pct
        return self._bounds_cache

    def _write_params(self, sun_dir, dim=1.0, pct=99.9, bounds=None):
        """Write the 64-byte P params exactly as P1 did, using the given
        cached bounds (or computing + caching them when bounds is None);
        returns the square_colour dispatch (gx, gy)."""
        world = self.world
        p = world.p
        S = p.S
        if bounds is None:
            bounds = self._compute_bounds(pct)
        lo_food, hi_food, lo_det, hi_det, lo_chem, hi_chem = bounds

        sd = np.asarray(sun_dir, np.float64).ravel()
        sd /= np.linalg.norm(sd)

        groups = (S + 255) // 256
        gx = min(groups, 65535)
        gy = (groups + gx - 1) // gx

        head = np.array([S, p.F, gx, 0], np.uint32).tobytes()
        body = np.array([sd[0], sd[1], sd[2], dim,
                         lo_food, hi_food, lo_det, hi_det,
                         lo_chem, hi_chem, 0.0, 0.0], np.float32).tobytes()
        world.device.queue.write_buffer(self.param_buf, 0, np.frombuffer(head + body, np.uint8))
        return gx, gy

    def square_colours(self, sun_dir, dim=1.0, pct=99.9):
        world = self.world
        S = world.p.S
        gx, gy = self._write_params(sun_dir, dim, pct)

        enc = world.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe)
        cp.set_bind_group(0, self.bind_groups[world.fld.cur])
        cp.dispatch_workgroups(gx, gy, 1)
        cp.end()
        world.device.queue.submit([enc.finish()])

        raw = world.device.queue.read_buffer(self.colour_buf)
        packed = np.frombuffer(raw, dtype=np.uint32).copy()
        rgb = packed.view(np.uint8).reshape(S, 4)[:, :3].copy()
        return rgb

    def _diet_stats(self, hue):
        """Dispatch diet_stats, read xyl back, and compute the population
        statistics (energy percentiles, mean diet angle, hue LUT) on the CPU.
        Returns (mode, gx, gy) for the paint_dots dispatch."""
        world = self.world
        p = world.p
        cap = self.cap

        groups = (cap + 255) // 256
        gx = min(groups, 65535)
        gy = (groups + gx - 1) // gx
        mode = {"relative": 1, "absolute": 0, "family": 2}[hue]   # spec CF1 C4
        if mode == 2 and not self.has_family:
            raise ValueError("family mode needs family ids")

        world.device.queue.write_buffer(
            self.dq_buf, 0, np.array([cap, p.F, mode, gx], np.uint32))

        enc = world.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe_stats)
        cp.set_bind_group(0, self.bind_groups[world.fld.cur])
        cp.dispatch_workgroups(gx, gy, 1)
        cp.end()
        world.device.queue.submit([enc.finish()])

        raw = world.device.queue.read_buffer(self.xyl_buf)
        xyl = np.frombuffer(raw, dtype=np.float32).reshape(cap, 3).copy()
        le = xyl[:, 2]                                  # dead slots are -1.0
        idx = np.flatnonzero(le >= 0.0)
        n = int(idx.size)

        st = np.zeros(4 + 1024, np.float32)
        if n > 0:
            E = le[idx].astype(np.float64)
            elo = float(np.percentile(E, 5.0))
            ehi = float(np.percentile(E, 99.0))
            xx = xyl[idx, 0].astype(np.float64)
            yy = xyl[idx, 1].astype(np.float64)
            mx = float(xx.mean())
            my = float(yy.mean())
            if mode == 1 and mx == 0.0 and my == 0.0:
                mode = 0                                # degenerate -> absolute
            st[0], st[1], st[2], st[3] = mx, my, elo, ehi
            if mode == 1:
                d = np.arctan2(xx * my - yy * mx, xx * mx + yy * my)
                ds = np.sort(d)
                ks = np.rint(np.arange(1024) * (n - 1) / 1023.0).astype(np.int64)
                st[4:] = ds[np.minimum(ks, n - 1)].astype(np.float32)

        world.device.queue.write_buffer(
            self.stats_buf, 0, st.astype(np.float32).tobytes())

        return mode, gx, gy

    def paint(self, view, px, sun_dir, dim=1.0, pct=99.9, yaw=None, pitch=None,
              dots=False, hue="relative", window=None, shapes=False, read=True):
        """GPU picture: dispatch square_colour then paint_pixels in one command
        encoder; with dots=True also the 1x1 px creature dots (a second encoder,
        after the CPU stats); return (H, W, 3) uint8.
        window=(x0, y0, x1, y1) shows only that full-frame crop box, magnified
        into the full-size output; window=None means (0, 0, W, H).
        shapes=True draws each creature as a symbol (diet shape, energy size,
        white heading tick, output-gene centre dot) when one ground square is
        at least 6 screen px wide; otherwise the 1x1 px dots are drawn as in P5a."""
        world = self.world
        p = world.p
        N = p.N
        S = p.S

        self._ensure_image(px)

        if view == "net":
            W, H, v = 4 * N * px, 3 * N * px, 0
        elif view == "map":
            W, H, v = 4 * N * px, 2 * N * px, 1
        elif view == "sphere":
            W = H = 3 * N * px
            v = 2
        else:
            raise ValueError(f"unknown view {view!r}")

        x0, y0, x1, y1 = (0, 0, W, H) if window is None else window
        if view == "sphere":
            sq_px = (W / 2.0 - 2.0) * (math.pi / 2.0) / N * W / (x1 - x0)
        else:  # net / map
            sq_px = px * W / (x1 - x0)
        wbody = np.array([x0, y0, (x1 - x0) / W, (y1 - y0) / H, sq_px],
                         np.float32).tobytes()
        world.device.queue.write_buffer(self.wq_buf, 0, np.frombuffer(
            wbody + np.array([1 if shapes else 0, int(p.vmax16), 0], np.uint32).tobytes(),
            np.uint8))

        self._calls += 1          # P4 refresh counter: recompute the stretch
        # percentiles on the first paint() call, then every `refresh` calls,
        # or when pct changes; otherwise reuse _bounds_cache.
        if (self._calls == 1 or self._calls % self.refresh == 0
                or pct != self._bounds_pct or self._bounds_cache is None):
            bounds = self._compute_bounds(pct)
        else:
            bounds = self._bounds_cache

        # square_colour dispatch (as P1)
        gx, gy = self._write_params(sun_dir, dim, pct, bounds=bounds)

        # paint_pixels dispatch from W*H
        gi = (W * H + 255) // 256
        gxi = min(gi, 65535)
        gyi = (gi + gxi - 1) // gxi

        if view == "sphere":
            c, r, u = sg.sphere_camera(world, yaw, pitch)
            cx, cy, cz = (float(x) for x in c)
            rx, ry, rz = (float(x) for x in r)
            ux, uy, uz = (float(x) for x in u)
            R = float(W) / 2.0 - 2.0
        else:
            cx = cy = cz = rx = ry = rz = ux = uy = uz = 0.0
            R = 0.0

        head = np.array([v, N, px, W, H, gxi, 0, 0], np.uint32).tobytes()
        body = np.array([cx, cy, cz, R, rx, ry, rz, 0.0,
                         ux, uy, uz, 0.0], np.float32).tobytes()
        world.device.queue.write_buffer(self.q_buf, 0, np.frombuffer(head + body, np.uint8))

        enc = world.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipe)
        cp.set_bind_group(0, self.bind_groups[world.fld.cur])
        cp.dispatch_workgroups(gx, gy, 1)
        cp.set_pipeline(self.pipe_pixels)
        cp.set_bind_group(0, self.bind_groups[world.fld.cur])
        cp.dispatch_workgroups(gxi, gyi, 1)
        cp.end()
        world.device.queue.submit([enc.finish()])

        if dots:
            # diet stats on the GPU + population statistics on the CPU ...
            # (P4: cached per hue mode; recomputed on the first call, every
            # `refresh` calls, or when the hue mode changes -- between
            # refreshes the stats buffer keeps its values.)
            if (self._calls == 1 or self._calls % self.refresh == 0
                    or hue != self._dots_hue or self._dots is None):
                mode, sgx, sgy = self._diet_stats(hue)
                self._dots = (mode, sgx, sgy)
                self._dots_hue = hue
            else:
                mode, sgx, sgy = self._dots
            # ... then the dots, in their own encoder (never dimmed).
            world.device.queue.write_buffer(
                self.dq_buf, 0, np.array([self.cap, p.F, mode, sgx], np.uint32))
            enc = world.device.create_command_encoder()
            cp = enc.begin_compute_pass()
            cp.set_pipeline(self.pipe_dots)
            cp.set_bind_group(0, self.bind_groups[world.fld.cur])
            cp.dispatch_workgroups(sgx, sgy, 1)
            cp.end()
            world.device.queue.submit([enc.finish()])

        self.painted += 1
        if not read:                        # the picture stays in image_buf, for the card to show itself
            return W, H
        nbytes = W * H * 4
        try:
            raw = world.device.queue.read_buffer(self.image_buf,
                                                 wgpu.Range(offset=0, size=nbytes))
        except Exception:
            raw = world.device.queue.read_buffer(self.image_buf)[:nbytes]
        return rgb_of(raw, W, H)
