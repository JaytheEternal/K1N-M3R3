"""look.py -- the world look painter (spec LOOK, L1 to L10).

Runs look.wgsl on world.device. A second painter beside painter.py (the data
look); it reads the world only, never changes it. One encoder holds the
stages in order: count, ground, pixels, then (near case only) bonds and
discs, and a resolve pass that turns the atomic keys into colours. Far
square mixes the creatures into the ground colour; near draws bonds and one
disc per creature.
"""
import math
import os
import time

import numpy as np
import wgpu
import clouds as sky
import globe_cpu as gc
import globe_geom as gg
import snap_globe as sg
import bp_terrain
import bond_run
import body_stats
import terrain
import tree_ref as tr
from painter import rgb_of

NEAR = 8.0                                          # spec LOOK L6: from this width of a square on, creatures are discs
AIR = 0.94          # spec QUALITY Q4: the globe of the Quality look is a little smaller
GLASS = 130.0       # spec GLASS G5: from this size of a square on, solids turn into glass (the same number in look.wgsl)
NEAR_QUALITY = 9.0    # spec QUALITY Q5: from here on the body fades in over the speck (body_share in look.wgsl)
FULL_QUALITY = 22.0   # spec QUALITY Q5: from here on the body is fully there, as the near case was
NERVE, GOLD = (178, 96, 255), (255, 214, 110)     # spec GLASS G4, G9; the same numbers stand in look.wgsl
CLOUD = (225, 230, 238)                             # spec CLOUDS D: the dot in the key
FOREST, BOND = (22, 70, 38), (235, 235, 225)        # spec LOOK L4, L8; the same numbers stand in look.wgsl
FRUIT = (255, 170, 40)                              # ripe fruit on a new tree; the same numbers stand in look.wgsl
TREE_FLOOR = 0.22                                   # squares: the shortest a new tree is drawn, so a seedling still shows
TREE_TOP, TREE_BEND = 3.3, 1.6                      # squares: the tallest tree (6, tree_ref.TOP16) as drawn; the smaller the bend, the taller low trees stand


def tree_tall_squares(height16):
    """How tall a new tree stands in the picture, in squares, from its real height
    (tree_ref.HEIGHT: squares * 65536, 0 to 6). A taller tree always stands taller,
    but not in proportion: a settled forest is about 0.8 squares high on average and
    hardly reaches 2.5, so the low heights get most of the room. 0.8 squares are drawn
    as 1.3 and the tallest tree (6) as 3.3, about as tall as the tallest decoration
    tree of the old forest (3.2). TREE_FLOOR keeps a seedling in sight. The same sums
    stand in look.wgsl (tree()). Pure: no graphics card."""
    h = min(max(float(height16) / 65536.0, 0.0), 6.0)
    return max(TREE_FLOOR, TREE_TOP * (1.0 - math.exp(-h / TREE_BEND)) / (1.0 - math.exp(-6.0 / TREE_BEND)))


def tree_crown_squares(height16):
    """The radius of a new tree's crown seen from above, in squares, from its real
    height: 0.42 (the old crown, CROWN in look.wgsl) for a tree 6 squares tall,
    down to 0.45 of that for a seedling, so height shows from afar too and the
    crown never leaves its own square. The same sums stand in look.wgsl. Pure."""
    h = min(max(float(height16) / 65536.0, 0.0), 6.0)
    return 0.42 * (0.45 + 0.55 * h / 6.0)


def fruit_ripe(pot, tw16, u):
    """How ripe a new tree's fruit is, 0 to 1: the fruit pot (tree_ref.POT, in
    quanta) against the size at which it drops, 2 * u * W, where W is the tree's
    own trait (tree_ref.TW, /65536) and u is tree_ref.unit(p). No pot, no fruit;
    a tree whose W is 0 drops whatever it has, so any pot it holds is ripe.
    The same sums stand in look.wgsl (tree()). Pure: no graphics card."""
    if pot <= 0:
        return 0.0
    drop = 2.0 * float(u) * float(tw16) / 65536.0
    if drop <= 0.0:
        return 1.0
    return min(1.0, float(pot) / drop)


def fruit_dots(ripe):
    """How many fruit dots a new tree shows: none with an empty pot, then one
    for the first fruit and up to seven as the pot fills to dropping size.
    The same rule stands in look.wgsl (fruit_count). Pure."""
    if ripe <= 0.0:
        return 0
    return min(7, 1 + int(6.0 * min(1.0, float(ripe))))


def fruit_dot_radius(sq_px, ripe, tall=3.3):
    """The radius of one fruit dot on the screen, in pixels: it grows with the
    square and with ripeness, is never more than 0.06 of the tree's drawn height
    (tall, in squares), so fruit doesn't cover a low tree, and never below 1.2
    pixels. The same sums stand in look.wgsl (fruit_at). Pure."""
    return max(1.2, float(sq_px) * min(0.03 + 0.05 * min(1.0, max(0.0, float(ripe))), 0.06 * float(tall)))


def tree_legend(new_trees, forest_shown):
    """The guide rows about trees in the Quality look, (colour or None, text):
    with today's trees their height is decoration, as it always was; with the
    new trees the height and the fruit are the world's own numbers. Pure."""
    if not new_trees:
        return [(None, "hills and tree height are only for looks")]
    if not forest_shown:
        return [(None, "hills are only for looks; tree height is real (the forest slider is off)")]
    return [(FRUIT, "orange dots: fruit on the tree, more and bigger as it ripens"),
            (None, "hills are only for looks; taller trees really are taller, heights not to scale")]


def tree_slices(sq_px):
    """How many invocations share the rows of one tree: the same rule as in look.wgsl."""
    q = np.float32(sq_px)
    return 32 if q >= 64 else 4 if q >= 24 else 1


def _groups(n, w=256):
    g = (n + w - 1) // w
    gx = min(g, 65535)
    gy = (g + gx - 1) // gx
    return gx, gy


def brain_units(p):
    """spec GLASS: the size of a brain that has not thought yet; 0 = no brains, -1 = not known, because sizes differ in this world."""
    if not getattr(p, "brains", 0):
        return 0.0
    if not getattr(p, "brain_v2", 0):
        return float(p.brain_H)
    return -1.0 if getattr(p, "brain_grow16", 0) else float(p.brain_h0)


def sky_numbers(seed, mode, step, day_steps, opacity):
    """The 100 numbers of the Sky uniform for any step, a fraction of a step too:
    24 waves of (k in turns per radius, start in turns), then full, opacity, cos and
    sin of how far the sky has turned. The same sums as clouds.words(), but with no
    rounding down to clouds.TICK and no rounding to whole 1/65536, so the drawn sky
    glides instead of jumping every TICK steps. Pattern and turned use the same
    time, or the fine puffs would slide against the clouds. A frozen sky uses time
    0, always. Pure: no graphics card. float64 throughout; the caller makes float32."""
    k, start, rate = sky.waves(seed)
    t = 0.0 if mode == sky.FROZEN else float(step) / day_steps    # days
    turned = 2 * math.pi * ((t / sky.TURN_DAYS) % 1.0)
    c, s = math.cos(turned), math.sin(turned)
    k = np.stack([c * k[:, 0] - s * k[:, 1], s * k[:, 0] + c * k[:, 1], k[:, 2]], 1)
    start = (start + rate * t) % 1.0
    full = sky.HI / 100.0 * math.sqrt(sky.WAVES / 2.0)          # where shade is full, in sines of height 1 (LO is 0)
    return np.concatenate([np.column_stack([k, start]).ravel(), [full, opacity, c, s]])


class SkyClock:
    """The step the drawn sky is shown at, following the world's step evenly by the
    clock. The world does 0 to 9 steps between two pictures, by turns, so the bare
    step would move the clouds in small jerks. This predicts sky + rate * dt, where
    rate is the world's speed over the last second, then takes back a part of the
    error: at a steady speed there is no lasting lag, and a speed change is taken up
    within about a second. Worker thread only; the time and the step are arguments,
    so it can be tested without a window or a card."""

    TAU = 0.3          # seconds: how fast the correction takes up an error
    WINDOW = 1.0       # seconds the world's speed is measured over
    AHEAD = 3.0        # steps the sky may be ahead of the world, or as many as the world did since the last picture
    SETTLE = 0.8       # seconds: a paused sky settles on the step within this

    def __init__(self):
        self.sky = None         # the step shown, a float; None = take the world's at once
        self.rate = 0.0         # steps a second, as measured
        self.past = []          # (clock time, step) of the pictures it is measured from
        self.t = None           # clock time of the last picture
        self.step = None        # the world's step at the last picture
        self.key = None         # (world, seed, mode) of the last picture
        self.pause_t = None     # clock time the pause began, and the sky then
        self.pause_sky = None
        self._shown = None      # the sky step of the last picture

    def reset(self):
        """The next picture takes the world's step at once, with no glide."""
        self.sky = None

    def advance(self, now, step, paused=False, key=None):
        """The sky step for this picture. now: clock seconds; step: the world's step.
        It jumps at once (no glide) on the first picture, after reset(), when key
        changes (another world, seed, or clouds switched on or off), when the world
        goes backwards (a rewind), or after more than a second without a picture."""
        step = float(step)
        if (self.sky is None or key != self.key or step < self.step
                or now - self.t > 1.0):
            self.sky, self.rate, self.past = step, 0.0, [(now, step)]
            self.pause_t = None
        elif paused:
            if self.pause_t is None:
                self.pause_t, self.pause_sky = now, self.sky
            if step != self.step:                   # one step by hand moves it by one
                self.pause_sky += step - self.step
            x = min(1.0, (now - self.pause_t) / self.SETTLE)
            ease = x * x * (3.0 - 2.0 * x)          # smoothstep: no visible jump at either end
            self.sky = self.pause_sky + (step - self.pause_sky) * ease
            if x >= 1.0:
                self.sky = step                     # settled, exactly, within a second
            self.rate, self.past = 0.0, [(now, step)]
        else:
            self.pause_t = None
            dt = max(0.0, now - self.t)
            self.past.append((now, step))
            while len(self.past) > 2 and now - self.past[1][0] >= self.WINDOW:
                self.past.pop(0)
            t0, step0 = self.past[0]
            if now > t0:
                self.rate = (step - step0) / (now - t0)
            pred = self.sky + self.rate * dt
            self.sky = pred + (1.0 - math.exp(-dt / self.TAU)) * (step - pred)
            # Hardly ahead: a sky that ran on after the world slowed down could not go back,
            # and would stand still until the world caught up. Behind: at most 43 steps, or a
            # quarter of a second of its speed if that is more. Never backwards.
            self.sky = min(self.sky, step + max(self.AHEAD, step - self.step))
            self.sky = max(self.sky, step - max(43.0, 0.25 * self.rate), self._shown)
        self.t, self.step, self.key = float(now), step, key
        self._shown = self.sky
        return self.sky


class SizeClock:
    """When the body sizes behind colour "size" are worked out again.

    Working them out reads the bond table back from the card and counts the
    bodies on the processor, which is far too slow to do for every picture.
    While the world runs they are worked out at most once a second, so the
    colours can lag a little; the guide says so while it runs. A
    world that stands still (paused, or stepped by hand) catches up within
    SETTLE seconds, and the first picture, a rewind and forget() (the colour
    was just switched on) work them out at once. The time and the step are
    arguments, so it can be tested without a window or a card."""

    EVERY = 1.0         # seconds between workings-out while the world runs
    SETTLE = 0.25       # a step that stands this long is worked out exactly

    def __init__(self):
        self.step = None        # the step the sizes on the card were made from
        self.at = None          # clock time they were made
        self.seen = None        # the step of the last size-colour picture
        self.since = None       # clock time that step was first seen
        self.due = True         # work them out at the next picture, whatever

    def forget(self):
        """The next size-colour picture works the sizes out at once."""
        self.due = True

    def advance(self, now, step):
        """True when the caller must work the sizes out for this picture; that
        working-out is recorded here, so the caller must really do it."""
        step = int(step)
        if step != self.seen:
            self.seen, self.since = step, now
        if (self.due or self.step is None or step < self.step
                or (step != self.step and (now - self.at >= self.EVERY
                                           or now - self.since >= self.SETTLE))):
            self.step, self.at, self.due = step, now, False
            return True
        return False


class LookPainter:
    def __init__(self, world, refresh=30):
        """refresh: how many paint() calls between energy percentile
        read-backs (spec LOOK L7, as painter.py's refresh)."""
        self.world = world
        self.refresh = max(1, int(refresh))
        self.bonds_drawn = 0
        self.painted = 0                    # one more at every paint: a picture on the card is right only while it is the last
        self.far = True                             # was the last picture the far case (L6)?
        self.glassy = False                         # did the last picture show glass (spec GLASS G5)?
        self._calls = 0
        self._sized = None                          # (alive row, bond table) the body sizes on the card were made from
        self.size_clock = SizeClock()               # when they are worked out again (not every picture: too slow)
        self.size_step = None                       # the step they were made from, for the guide; None = not yet
        self._elo = self._ehi = None                # not read yet
        d = world.device
        p = world.p
        S, cap = p.S, p.capacity
        self.S, self.cap = S, cap

        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "look.wgsl")
        with open(path, "r") as f:
            module = d.create_shader_module(code=f.read())

        def ent(b, bt):
            return {"binding": b, "visibility": wgpu.ShaderStage.COMPUTE,
                    "buffer": {"type": bt}}

        bgl = d.create_bind_group_layout(entries=[
            ent(0, wgpu.BufferBindingType.uniform),
            ent(1, wgpu.BufferBindingType.uniform),
            ent(2, wgpu.BufferBindingType.read_only_storage),
            ent(3, wgpu.BufferBindingType.read_only_storage),
            ent(4, wgpu.BufferBindingType.read_only_storage),
            ent(5, wgpu.BufferBindingType.read_only_storage),
            ent(6, wgpu.BufferBindingType.read_only_storage),
            ent(7, wgpu.BufferBindingType.read_only_storage),
            ent(8, wgpu.BufferBindingType.read_only_storage),
            ent(9, wgpu.BufferBindingType.storage),
            ent(10, wgpu.BufferBindingType.storage),
            ent(11, wgpu.BufferBindingType.storage),
            ent(12, wgpu.BufferBindingType.storage),
            ent(13, wgpu.BufferBindingType.storage),
            ent(14, wgpu.BufferBindingType.storage),
            ent(15, wgpu.BufferBindingType.storage),
            ent(16, wgpu.BufferBindingType.storage),
            ent(17, wgpu.BufferBindingType.read_only_storage),
            ent(18, wgpu.BufferBindingType.storage),
            ent(19, wgpu.BufferBindingType.read_only_storage),
        ])
        self.bgl = bgl
        pl = d.create_pipeline_layout(bind_group_layouts=[bgl])
        self.pipes = {}
        for name in ("energy_stats", "count", "ground", "pixels",
                     "bonds", "discs", "resolve", "shine", "trees", "mend",
                     "list_shown", "count_shown", "glass", "glass_below", "shine_shown", "finish"):
            self.pipes[name] = d.create_compute_pipeline(
                layout=pl, compute={"module": module, "entry_point": name})

        self._cloud_pipe = self._cloud_bg = self._cloud_image = None        # spec CLOUDS D: made for the first picture with clouds
        st = wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC | wgpu.BufferUsage.COPY_DST
        self.lp_buf = d.create_buffer(size=80, usage=(wgpu.BufferUsage.UNIFORM
                                                       | wgpu.BufferUsage.COPY_DST))
        self.uq_buf = d.create_buffer(size=128, usage=(wgpu.BufferUsage.UNIFORM
                                                       | wgpu.BufferUsage.COPY_DST))
        self.count_size = 4 * (4 * S + 1)          # bond counter, then count and colour sums of the squares (L6)
        self.counts_buf = d.create_buffer(size=self.count_size, usage=st)
        self.colour_buf = d.create_buffer(size=4 * S, usage=st)
        self.cls_buf = d.create_buffer(size=4 * cap, usage=st)
        self.stat_buf = d.create_buffer(size=4 * cap, usage=st)
        self.mended_buf = d.create_buffer(size=8 * cap, usage=st)       # spec GLASS G9: the painter's notes on narrow escapes
        self._seen_t = None                         # the step of the last picture
        self.shown_buf = d.create_buffer(size=16 + 4 * cap, usage=st)       # spec GLASS G7: who is in the picture
        self.start_buf = d.create_buffer(size=12, usage=wgpu.BufferUsage.INDIRECT | wgpu.BufferUsage.COPY_DST)
        self.keybuf = None                          # one u32 per pixel, near case only
        self._key_px = 0
        self.glow_buf = None                        # spec QUALITY: five u32 per pixel, made for the first Quality picture
        self._glow_px = 0
        self.image_buf = None
        self.image_size = 0
        self._img_px = 0
        frames = gg.FRAMES.astype(np.float32).ravel()
        self.frames_buf = d.create_buffer_with_data(data=frames, usage=wgpu.BufferUsage.STORAGE)
        self.frames_size = 4 * frames.size
        self._dummy = d.create_buffer(size=16, usage=wgpu.BufferUsage.STORAGE)
        self._dummy_rw = d.create_buffer(size=16, usage=wgpu.BufferUsage.STORAGE)
        self._ground_buf = self._dummy
        self._bg = None
        self._bg_key = None
        self._terr_obj = object()   # sentinel: no ground table built yet
        self._ensure_image(1)

    def _make_group(self, world):
        def e(b, buf, size):
            return {"binding": b, "resource": {"buffer": buf, "offset": 0, "size": size}}

        p = world.p
        forest = getattr(world, "forest", None)
        cover = forest.rig.cover[forest.rig.cur] if forest is not None else self._dummy
        trees = self._tree_table(world)     # the new trees' own table, read on the card; nothing is read back
        # spec LOOK L2: the ground table is built on the CPU from the map and
        # rebuilt whenever the map object changes.
        if world.terrain is not self._terr_obj:
            self._terr_obj = world.terrain
            if world.terrain is None:
                kinds = np.zeros(p.S, np.uint8)
            else:
                split, sink, kind = terrain.unpack(world.terrain)
                kinds = bp_terrain.film_ground(dict(kind=kind, split=split)).astype(np.uint8)
            self._ground_buf = self.world.device.create_buffer_with_data(
                data=kinds.astype(np.uint32), usage=wgpu.BufferUsage.STORAGE)
        self._bg = world.device.create_bind_group(layout=self.bgl, entries=[
            e(0, self.lp_buf, 80),
            e(1, self.uq_buf, 128),
            e(2, world.parts_buf, world.parts_size),
            e(3, world.fld.nq_buf, 12 * p.S),
            e(4, self.frames_buf, self.frames_size),
            e(5, self._ground_buf, 4 * p.S),
            e(6, cover, 4 * p.S if forest is not None else 16),
            e(7, world.bond_buf, 24 * p.capacity if world.bond_on else 16),
            e(8, world.bgene_buf, 40 * p.capacity if world.bgene_seed is not None else 16),
            e(9, self.counts_buf, self.count_size),
            e(10, self.colour_buf, 4 * p.S),
            e(11, self.image_buf, self.image_size),
            e(12, self.keybuf if self.keybuf is not None else self._dummy_rw,
              self.keybuf.size if self.keybuf is not None else 16),
            e(13, self.cls_buf, 4 * p.capacity),
            e(14, self.stat_buf, 4 * p.capacity),
            e(15, self.glow_buf if self.glow_buf is not None else self._dummy_rw,
              self.glow_buf.size if self.glow_buf is not None else 16),
            e(16, self.mended_buf, 8 * p.capacity),
            e(17, self._widths(world), 4 * p.capacity if self._widths(world) is not self._dummy else 16),
            e(18, self.shown_buf, 16 + 4 * p.capacity),
            e(19, trees, 4 * len(tr.ROWS) * p.S if trees is not self._dummy else 16),
        ])

    def _tree_table(self, world):
        """The new trees' table on the card (tree_world.TreeWorld.T, tree_ref.ROWS
        by square), or the dummy in a world with today's trees or none. The
        painter only reads it, in look.wgsl; looking never changes the world."""
        forest = getattr(world, "forest", None)
        if forest is not None and getattr(world.p, "tree_rules", 0) and hasattr(forest, "T"):
            return forest.T
        return self._dummy

    def _widths(self, world):
        """spec GLASS: the size of every brain, where brains can differ (brain v2)."""
        b = getattr(world, "brains", None)
        return b.HV if b is not None and getattr(world.p, "brain_v2", 0) else self._dummy

    def _ensure_image(self, px):
        """Image buffer sized for the largest view (4N*px x 3N*px)."""
        if self.image_buf is not None and px <= self._img_px:
            return
        N = self.world.p.N
        self.image_size = 4 * (4 * N * px) * (3 * N * px)
        self.image_buf = self.world.device.create_buffer(
            size=self.image_size,
            usage=(wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_SRC
                   | wgpu.BufferUsage.COPY_DST))
        self._img_px = px
        self._make_group(self.world)

    def _ensure_key(self, px, far):
        """Key buffer: one u32 per pixel, only in the near case (spec LOOK L7)."""
        if far:
            return
        if self.keybuf is None or px > self._key_px:
            self.keybuf = self.world.device.create_buffer(
                size=2 * self.image_size,   # the picture buffer was made first; twice, for the creature on top and the one below it
                usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST)
            self._key_px = self._img_px
            self._make_group(self.world)

    def _ensure_glow(self):
        """spec QUALITY: the light buffer, as large as the picture buffer times five."""
        if self.glow_buf is None or self._img_px > self._glow_px:
            self.glow_buf = self.world.device.create_buffer(
                size=5 * self.image_size, usage=wgpu.BufferUsage.STORAGE | wgpu.BufferUsage.COPY_DST)
            self._glow_px = self._img_px
            self._make_group(self.world)

    def _refresh_energy(self):
        """spec LOOK L7: 5th and 99th percentile of log(1 + energy) of the
        living, read back once in a while (as painter.py does)."""
        world = self.world
        gx, gy = _groups(self.cap)
        enc = world.device.create_command_encoder()
        cp = enc.begin_compute_pass()
        cp.set_pipeline(self.pipes["energy_stats"])
        cp.set_bind_group(0, self._bg)
        cp.dispatch_workgroups(gx, gy, 1)
        cp.end()
        world.device.queue.submit([enc.finish()])
        le = np.frombuffer(world.device.queue.read_buffer(self.stat_buf), np.float32).copy()
        living = le[le >= 0.0].astype(np.float64)
        if living.size:
            self._elo, self._ehi = (float(np.percentile(living, 5.0)),
                                    float(np.percentile(living, 99.0)))
        else:
            self._elo, self._ehi = 0.0, 0.0

    def forget_sizes(self):
        """Work the body sizes out at the next size-colour picture, however
        soon: the colour was just switched on, or the world went back."""
        self.size_clock.forget()

    def _write_sizes(self, now=None):
        """spec LOOK L5: colour "size" classes from the bond table, uploaded
        as one u32 per slot. Without bonds everybody is alone. Reading the
        table back and counting the bodies is too slow for every picture, so
        SizeClock says when: about once a second while the world runs, and
        exactly once it stands still. Between workings-out the classes on
        the card stay, and size_step says which step they are from."""
        world = self.world
        if not self.size_clock.advance(time.monotonic() if now is None else now, world.t):
            return
        self.size_step = int(world.t)
        row = np.frombuffer(world.device.queue.read_buffer(world.parts_buf, 4 * gc.ROW_ALIVE * self.cap, 4 * self.cap), np.uint32)
        bond = world.bonds() if world.bond_on else None
        same = self._sized is not None and np.array_equal(row, self._sized[0]) and (
            bond is self._sized[1] if bond is None or self._sized[1] is None else np.array_equal(bond, self._sized[1]))
        if same:                                    # nothing moved: the classes on the card still hold
            return
        self._sized = (row, bond)
        alive = row == 1
        if bond is not None:
            _, size = body_stats.bodies(bond, row)
        else:
            size = np.where(alive, 1, 0)
        cls = np.searchsorted(np.array(bond_run.SIZES), size, side="right") - 1
        cls = np.where(alive, cls, 0)
        world.device.queue.write_buffer(self.cls_buf, 0, cls.astype(np.uint32))

    def _ready_clouds(self, opacity, sky_step):
        """spec CLOUDS D: the sky at sky_step, from the same waves as the sim. Reads the settings only."""
        d, p = self.world.device, self.world.p
        if self._cloud_pipe is None:
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloud_look.wgsl")
            with open(path, "r") as f:
                module = d.create_shader_module(code=f.read())
            self._cloud_pipe = d.create_compute_pipeline(layout="auto", compute={"module": module, "entry_point": "clouds"})
            self._sky_buf = d.create_buffer(size=16 * sky.WAVES + 16, usage=wgpu.BufferUsage.UNIFORM | wgpu.BufferUsage.COPY_DST)
        if self._cloud_image is not self.image_buf:
            self._cloud_image = self.image_buf
            self._cloud_bg = d.create_bind_group(layout=self._cloud_pipe.get_bind_group_layout(0), entries=[
                {"binding": b, "resource": {"buffer": buf, "offset": 0, "size": size}} for b, buf, size in (
                    (0, self.lp_buf, 80), (1, self.uq_buf, 128), (2, self.frames_buf, self.frames_size), (3, self._sky_buf, self._sky_buf.size),
                    (4, self.image_buf, self.image_size))])
        words = sky_numbers(p.cloud_seed, p.clouds, sky_step, p.day_steps, opacity)
        d.queue.write_buffer(self._sky_buf, 0, words.astype(np.float32).tobytes())

    def paint(self, view, px, sun_dir, dim=1.0, yaw=None, pitch=None, window=None,
              colour="way", forest=0.5, bonds=True, quality=False, creatures=True, clouds=0.0, sky_step=None, read=True):
        """(H, W, 3) uint8 picture of the world look (spec LOOK L1). creatures False: only the land, no creatures and no bonds.
        clouds (spec CLOUDS D): how strongly the clouds of a world that has them are drawn, 0 to 1.
        sky_step: the step the drawn sky is shown at, a fraction allowed; None means the world's
        own step, exactly, so the picture depends on the world only."""
        world = self.world
        p = world.p
        N, S, cap = p.N, p.S, p.capacity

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
            sq_px = (W / 2.0 * AIR if quality else W / 2.0 - 2.0) * (math.pi / 2.0) / N * W / (x1 - x0)
        else:  # net / map
            sq_px = px * W / (x1 - x0)
        self.far = far = sq_px < (NEAR_QUALITY if quality else NEAR)

        self._ensure_image(px)
        self._ensure_key(px, far)
        if quality:
            self._ensure_glow()
        self._sync_group(world)

        mode = 1 if colour == "size" else 0
        if mode == 1 and creatures:     # hidden creatures need no sizes worked out
            self._write_sizes()

        self._calls += 1

        sd = np.asarray(sun_dir, np.float64).ravel()
        sd /= np.linalg.norm(sd)
        if view == "sphere":
            c, r, u = sg.sphere_camera(world, yaw, pitch)
            cx, cy, cz = (float(x) for x in c)
            rx, ry, rz = (float(x) for x in r)
            ux, uy, uz = (float(x) for x in u)
            R = float(W) / 2.0 * AIR if quality else float(W) / 2.0 - 2.0   # spec QUALITY Q4: room for the air around the globe
        else:
            cx = cy = cz = rx = ry = rz = ux = uy = uz = 0.0
            R = 0.0
        gxi, gyi = _groups(W * H)
        head = np.array([v, N, px, W, H, gxi, 1 if quality else 0, 0], np.uint32).tobytes()
        body = np.array([cx, cy, cz, R, rx, ry, rz, 0.0,
                         ux, uy, uz, 0.0], np.float32).tobytes()
        world.device.queue.write_buffer(self.lp_buf, 0,
                                        np.frombuffer(head + body, np.uint8))
        uq_head = np.array([x0, y0, (x1 - x0) / W, (y1 - y0) / H, sq_px,
                            float(sd[0]), float(sd[1]), float(sd[2]), float(dim),
                            float(forest)], np.float32).tobytes()
        uq_tail = np.array([cap, p.F, S, N, mode, 1 if far else 0,
                            1 if (world.bond_on and bonds) else 0,
                            1 if world.bgene_seed is not None else 0,
                            1 if world.forest is not None else 0,
                            1 if world.bgene_seed is not None and not world.bond_shut else 0], np.uint32).tobytes()
        new_trees = 1 if self._tree_table(world) is not self._dummy else 0
        if not far and (self._elo is None or self._calls % self.refresh == 0):   # the shader needs the sizes first
            world.device.queue.write_buffer(self.uq_buf, 0, np.frombuffer(uq_head + uq_tail + bytes(48), np.uint8))
            self._refresh_energy()
        now = int(world.t)
        if self._seen_t is not None and now < self._seen_t:         # the world went back in time: forget what was seen
            enc0 = world.device.create_command_encoder(); enc0.clear_buffer(self.mended_buf); world.device.queue.submit([enc0.finish()])
            self._seen_t = None
        passed = 0 if self._seen_t is None else now - self._seen_t
        # new_trees and the fruit's dropping size (2 * u quanta, fruit_ripe) ride at the end of the uniform
        uq_end = (np.array([self._elo or 0.0, self._ehi or 0.0, sq_px, brain_units(p)], np.float32).tobytes()
                  + np.array([new_trees, passed], np.uint32).tobytes() + np.array([p.split_q, p.day_steps], np.float32).tobytes()
                  + np.array([2.0 * tr.unit(p) if new_trees else 0.0, 0.0, 0.0, 0.0], np.float32).tobytes())
        world.device.queue.write_buffer(self.uq_buf, 0,
                                        np.frombuffer(uq_head + uq_tail + uq_end, np.uint8))

        cloudy = clouds > 0 and bool(getattr(p, "clouds", 0))
        if cloudy:
            self._ready_clouds(float(clouds), self.world.t if sky_step is None else sky_step)
        enc = world.device.create_command_encoder()
        enc.clear_buffer(self.counts_buf)
        if self.keybuf is not None:
            enc.clear_buffer(self.keybuf)
        if quality:
            enc.clear_buffer(self.glow_buf, 0, 20 * W * H)
        glass = self.glassy = quality and not far and sq_px > GLASS and creatures       # spec GLASS G5
        if glass:
            enc.clear_buffer(self.shown_buf, 0, 16)
        cp = enc.begin_compute_pass()
        if far and not quality and creatures:
            self._dispatch(enc, cp, "count", _groups(cap))
        self._dispatch(enc, cp, "ground", _groups(S))
        self._dispatch(enc, cp, "pixels", _groups(W * H))
        if quality and now != self._seen_t:
            self._dispatch(enc, cp, "mend", _groups(cap))
            self._seen_t = now
        if not far and creatures:
            self._dispatch(enc, cp, "bonds", _groups(cap))
            if glass:
                self._dispatch(enc, cp, "list_shown", _groups(cap))
                self._dispatch(enc, cp, "count_shown", (1, 1))
                cp.end()
                enc.copy_buffer_to_buffer(self.shown_buf, 0, self.start_buf, 0, 12)
                cp = enc.begin_compute_pass()
                self._dispatch(enc, cp, "glass")
                self._dispatch(enc, cp, "glass_below")
            else:
                self._dispatch(enc, cp, "discs", _groups(cap * (4 if quality else 1)))      # as many as in look.wgsl
            if not quality:
                self._dispatch(enc, cp, "resolve", _groups(W * H))
        if quality:
            if glass:
                self._dispatch(enc, cp, "shine_shown")
            elif creatures:
                self._dispatch(enc, cp, "shine", _groups(cap))
            if sq_px >= 16.0 and world.forest is not None and forest > 0:   # trees still start at 16, as before the blend
                self._dispatch(enc, cp, "trees", _groups(S * tree_slices(sq_px)))
            self._dispatch(enc, cp, "finish", _groups(W * H))
        if cloudy:
            cp.set_pipeline(self._cloud_pipe)
            cp.set_bind_group(0, self._cloud_bg)
            cp.dispatch_workgroups(*_groups(W * H), 1)
        cp.end()
        world.device.queue.submit([enc.finish()])

        if far:
            self.bonds_drawn = 0
        else:
            self.bonds_drawn = int(np.frombuffer(
                world.device.queue.read_buffer(self.counts_buf, 0, 4), np.uint32)[0])

        self.painted += 1
        if not read:                        # the picture stays in image_buf, for the card to show itself
            return W, H
        nbytes = W * H * 4
        raw = world.device.queue.read_buffer(self.image_buf, 0, nbytes)
        return rgb_of(raw, W, H)

    def _sync_group(self, world):
        """Rebuild the bind group when a buffer was replaced (genes / bonds
        switched on) or the current forest cover changed."""
        forest = getattr(world, "forest", None)
        key = (world.bond_buf, world.bgene_buf, world.bond_on, world.bgene_seed is None,
               forest.rig.cover[forest.rig.cur] if forest is not None else None, world.terrain,
               self._tree_table(world))
        if self._bg_key is None or any(a is not b for a, b in zip(key, self._bg_key)):
            self._bg_key = key
            self._make_group(world)

    def _dispatch(self, enc, cp, name, grid=None):
        """grid None: as many groups as count_shown worked out."""
        cp.set_pipeline(self.pipes[name])
        cp.set_bind_group(0, self._bg)
        if grid is None:
            cp.dispatch_workgroups_indirect(self.start_buf, 0)
        else:
            cp.dispatch_workgroups(*grid, 1)
