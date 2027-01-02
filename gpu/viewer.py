# viewer.py -- Kinmere live viewer (Phase A): tkinter GUI over snap_globe.render.
# Python 3.13; tkinter, PIL (Image, ImageTk), numpy, time, argparse, collections.

import argparse
import collections
import dataclasses
import math
import os
import sys
import threading
import time

import numpy as np
from PIL import Image, ImageTk

import globe_cpu as gc
import globe_geom as gg
import memory_need
import rewind_card
import snap_globe as sg
import body_stats
import clouds
import details
import study
import viewer_style
import frame_meter
import picture_face
import card_face
import bond_run
import bp_terrain
import look
import look_choice
import painter
import readout
import recipe
import saves_folder
import senses
import terrain

# (steps per tick, max real steps per second or None). The first 5 are SLOW levels (Owner 12/9: x1 too fast to watch).
LEVELS = [1, 2, 5, 10, 20, 50, 100, None]           # sim speed in steps per second, None = full speed (spec SPEEDS S1)
DEFAULT_LEVEL = 5                                   # 50/s
PICTURES = [60, 30, 15, 5, 1, None]                 # pictures per second, None = after every step (spec SPEEDS S2)
BEHIND = 0.5                                        # seconds the sim may lag before its clock starts again (S6)
TURN = 4.0                                          # degrees a second the globe turns by itself (Jay, 12/28: slower than 9)
LOOP_MS = 2                                         # the window looks for a new picture this often
SNAP_EVERY = 100                                    # rewind snapshot every 100 steps (spec v0.4 D3)
SNAP_KEEP = 20                                      # keep the last 20 (= 2,000 steps back)
FLY_SECONDS = 1.0                                   # a click on the largest-body sentence flies the camera there in about this long
CLICK_COPIES = 4                                    # picture copies kept for clicks: the one shown, one under the mouse, one a waiting click needs, and a spare
COPY_LOCK = threading.Lock()                         # the window pins a copy while the worker picks one to write over
FOLLOW_TAU = 0.1                                    # following settles in about 0.3 s (three of these), by the clock, not by steps

# ONE key table (spec v0.4.1 D2): the Controls window and --menutest read it. Add a row for every new key.
# (group, key as shown, what it does, the do_key codes it covers)
KEYS = [
    ("Sim", "SPACE", "play / pause", (" ",)),
    ("Sim", "+", "faster", ("+", "=")),
    ("Sim", "-", "slower (down to 1 step/s)", ("-",)),
    ("Sim", "s", "one step (when paused)", ("s",)),
    ("Sim", "b", "rewind 100 steps (press again to go further)", ("b",)),
    ("Sim", "n", "new world", ("n",)),
    ("View", "v", "net / map / sphere", ("v",)),
    ("View", "w", "look: the world / the data (film colours or measuring colours)", ("w",)),
    ("View", "l", "world look: Quality on / off (solid creatures that turn to glass close up, tiny trees, seen from above until you come close; hills, soft edges, the air and the light on a creature are only decoration, and tree height is too unless the world has the new trees, whose height and fruit are real)", ("l",)),
    ("View", "a", "world look: hide / show the creatures and their bonds (they live on)", ("a",)),
    ("View", "x", "world look: colour by way of life / by body size", ("x",)),
    ("View", "c", "data look: creature symbols on / off", ("c",)),
    ("View", "g", "graphs on / off", ("g",)),
    ("View", "h", "data look: hue relative / absolute / family", ("h",)),
    ("View", "d", "ground brightness", ("d",)),
    ("View", "r", "auto-rotate the sphere", ("r",)),
    ("View", "t", "what is happening, in words: on / off", ("t",)),
    ("View", "k", "hide / show the picture (the world runs on)", ("k",)),
    ("View", "i", "fps counter: small / with details / off", ("i",)),
    ("View", "m", "the Details window: every number, in groups (m again or Esc closes it)", ("m",)),
    ("Move", "mouse wheel", "zoom at the mouse", ()),
    ("Move", "[  ]", "zoom out / in (also Page Down / Page Up)",
     ("[", "]", "PageUp", "PageDown", "Prior", "Next")),
    ("Move", "drag", "pan the map / rotate the sphere", ()),
    ("Move", "click", "a card about the creature clicked (Esc, the x, or clicking nothing closes it)", ()),
    ("Move", "f", "follow the card's creature / stop following (also the follow button on the card)", ("f",)),
    ("Move", "arrows", "pan", ("Left", "Right", "Up", "Down")),
    ("Move", "0", "reset zoom and sphere", ("0",)),
    ("File", "Ctrl+S", "save world", ()),
    ("File", "Ctrl+O", "open world", ()),
    ("File", "p", "save picture (to snapshots/)", ("p",)),
    ("File", "q  Esc", "quit (Esc closes the creature card first, while one is open)", ("q", "Escape")),
    ("Help", "F1", "this Controls window (F1 again or Esc closes it)", ("F1",)),
]
GROUPS = ["Sim", "View", "Move", "File", "Help"]
BAR = [("SPACE", "play / pause"), ("+  -", "speed"), ("b", "rewind"), ("n", "new world"),
       ("v", "view"), ("r", "rotation on / off"), ("m", "details"), ("F1", "all controls")]          # the everyday keys under the sim (spec v0.4.1 D3)
GLASS_KEY = [("nucleus", "its shape and colour: the way of life"), ("body", "bigger = more energy"),
             ("arm", "one real bond; wide = more sharing"), ("violet threads", "brain size, one thread for every 4 units; a world without brains has none"),
             ("gold flecks", "it nearly starved and recovered while you watched in this look; they fade within a day"),
             ("bubbles, shine", "only decoration")]      # spec GLASS G4
SYMBOLS = [("circle", "eats food"), ("triangle", "detritus"), ("diamond", "chemicals"),
           ("square", "mixed diet"), ("size", "energy"), ("white tick", "heading"),
           ("centre dot", "gives off (green food, brown detritus, blue chemicals, grey mix)")]
NEW_TREES = "New trees: they inherit height, fruit and seeds"
TREES_HINT = "\nThe forest grows alone for %g days first. That takes a while, but only the first time for these settings."
LOWLANDS_HINT = "Dark lowlands, grassland, dry plains and forests. Creatures can tie bonds.\nBased on the bonding study; a world to watch, not study evidence."
BG = "#1e1e1e"                                       # bottom bars + Controls window background
DIM = "#a0a0a0"                                      # description text
CAP = dict(bg="#3c3c3c", fg="white", font=("TkFixedFont", 8, "bold"), padx=5, relief="raised", bd=1)


def make_world(kind, p):
    return recipe.new("plain", p, kind)   # spec RECIPE: a world that knows its beginning


def own_folder(name, root=None):
    """Kinmere's folder for saves or pictures, made when it is missing. Where Kinmere lies in a place that can't be written to
    (spec START C), it is Documents\\Kinmere instead."""
    root = root or os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    for base in (root, os.path.join(os.path.expanduser("~"), "Documents", "Kinmere")):
        folder = os.path.join(base, name)
        try:
            os.makedirs(folder, exist_ok=True)
            probe = os.path.join(folder, "write-test.tmp")
            with open(probe, "w"):
                pass
            os.remove(probe)
            return folder
        except OSError:
            continue
    return os.path.expanduser("~")


def free_screen(root):
    """(left, top, width, height) of the main screen without the taskbar."""
    try:
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0) and r.right > r.left and r.bottom > r.top:   # SPI_GETWORKAREA
            return r.left, r.top, r.right - r.left, r.bottom - r.top
    except (ImportError, AttributeError, OSError):
        pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()


def split_readout(sentences):
    """(before, largest, after) texts that join to the readout exactly as shown; largest is "" when that
    sentence is absent. Only the largest-body sentence is clickable, so the window needs it apart."""
    for i, text in enumerate(sentences):
        if text.startswith("The largest body has "):
            before, after = " ".join(sentences[:i]), " ".join(sentences[i + 1:])
            return (before + " " if before else "", text, " " + after if after else "")
    return " ".join(sentences), "", ""


def largest_body(body, size):
    """Lowest slot of a largest body of two or more, from body_stats.bodies(), or None. The first slot with
    the greatest size is in a largest body, and its root is that body's lowest slot, so a tie goes to the
    body with the lowest creature slot."""
    size = np.asarray(size)
    if size.size == 0 or int(size.max()) < 2:
        return None
    root = int(np.asarray(body)[int(np.argmax(size))])
    return root if root >= 0 else None


def body_centre(directions):
    """(centre, radius): the unit mean direction of the members and the greatest angle (radians) from it
    to a member, or None for no members. Directions, not x and y, so a body across a cube-face edge or
    the map's left/right edge centres on that edge. A body spread all round the globe has no mean
    direction; then its first member is the centre."""
    d = np.asarray(directions, dtype=np.float64)
    if d.ndim != 2 or d.shape[0] == 0 or d.shape[1] != 3:
        return None
    norms = np.linalg.norm(d, axis=1)
    d = d[norms > 0] / norms[norms > 0, None]
    if d.shape[0] == 0:
        return None
    mean = d.mean(axis=0)
    norm = float(np.linalg.norm(mean))
    centre = mean / norm if norm > 1e-12 else d[0].copy()
    radius = float(np.arccos(np.clip(d @ centre, -1.0, 1.0)).max())
    return centre, radius


NET_PLACE = {3: (0, 1), 0: (1, 1), 1: (2, 1), 2: (3, 1), 4: (1, 0), 5: (1, 2)}   # face -> (column, row) in the net, as snap_globe draws it


def _unit(d):
    d = np.asarray(d, dtype=np.float64)
    norm = float(np.linalg.norm(d))
    return d / norm if norm > 0 else np.array([1.0, 0.0, 0.0])


def net_centre(d):
    """(cx, cy) frame fractions of a direction in the net view: the face it lies on, placed as drawn."""
    d = _unit(d)
    face = int(np.argmax(gg.FRAMES[:, 0] @ d))
    n, eu, ev = gg.FRAMES[face]
    u = (math.atan2(float(d @ eu), float(d @ n)) + math.pi / 4) / (math.pi / 2)
    v = (math.atan2(float(d @ ev), float(d @ n)) + math.pi / 4) / (math.pi / 2)
    col, row = NET_PLACE[face]
    return (col + u) / 4, (row + 1 - v) / 3


def map_centre(d):
    """(cx, cy) frame fractions of a direction in the map view (longitude across, latitude down)."""
    d = _unit(d)
    lon, lat = math.atan2(float(d[1]), float(d[0])), math.asin(max(-1.0, min(1.0, float(d[2]))))
    return (lon + math.pi) / (2 * math.pi), (math.pi / 2 - lat) / math.pi


def sphere_angles(d, sun):
    """(yaw, pitch) in degrees that put a direction in the middle of the sphere. Yaw is measured from
    the sun, as sphere_camera in snap_globe measures it, so it is aimed with the sun as it is now."""
    d, sun = _unit(d), np.asarray(sun, dtype=np.float64)
    sun_az = math.atan2(float(sun[1]), float(sun[0])) if float(np.linalg.norm(sun)) > 0 else 0.0
    yaw = math.degrees(math.atan2(float(d[1]), float(d[0])) - sun_az)
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, float(d[2])))))
    return (yaw + 180.0) % 360.0 - 180.0, pitch


def sphere_direction(yaw, pitch, sun):
    """The ground direction in the middle of the sphere at this yaw and pitch (degrees), with the
    sun as it is now: the inverse of sphere_angles."""
    sun = np.asarray(sun, dtype=np.float64)
    sun_az = math.atan2(float(sun[1]), float(sun[0])) if float(np.linalg.norm(sun)) > 0 else 0.0
    az, el = sun_az + math.radians(float(yaw)), math.radians(float(pitch))
    return np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])


def fly_ease(t):
    """Smoothstep easing of a flight, t from 0 to 1: still at both ends."""
    t = min(1.0, max(0.0, float(t)))
    return t * t * (3 - 2 * t)


def fly_direction(start, centre, s):
    """The ground direction s of the way (0 to 1, already eased) from start to centre, along the
    great circle between them. A flight on the sphere follows this, so the spot it is over does not
    depend on where the sun has got to; the yaw for the picture being drawn is worked out from it
    and that picture's sun. Opposite ends of the globe take any great circle, the same one each time."""
    a, b = _unit(start), _unit(centre)
    s = min(1.0, max(0.0, float(s)))
    dot = max(-1.0, min(1.0, float(a @ b)))
    angle = math.acos(dot)
    if angle < 1e-12:
        return a
    side = b - dot * a
    norm = float(np.linalg.norm(side))
    if norm < 1e-12:                        # centre opposite the start: pick a side to go round
        side = np.cross(a, [0.0, 0.0, 1.0] if abs(float(a[2])) < 0.9 else [1.0, 0.0, 0.0])
        norm = float(np.linalg.norm(side))
    return a * math.cos(s * angle) + (side / norm) * math.sin(s * angle)


def fly_zoom(view, radius, zoom_max):
    """The zoom that fits a body of this angular radius (radians) in the view, with a little room round
    it: never past zoom_max, never below 1. A tiny body is seen as close as zoom_max allows."""
    top, want = max(1.0, float(zoom_max)), 1.25 * max(0.0, float(radius))
    if want <= 0:
        return top
    if view == "sphere":        # the crop's half-height on the disk is asin(1 / zoom)
        zoom = 1.0 / math.sin(min(want, math.pi / 2))
    elif view == "map":         # the crop's half-height is pi / (2 * zoom) of latitude
        zoom = math.pi / (2 * want)
    else:                       # net: the crop is 3 faces tall, so its half-height is 3 * pi / (4 * zoom)
        zoom = 3 * math.pi / (4 * want)
    return min(top, max(1.0, zoom))


def fly_target(view, centre, radius, zoom_max, sun):
    """The camera a flight ends at, as dict(cx, cy, zoom, yaw, pitch); a field the view does not use is
    None. On the sphere the body goes in the middle of the disk (cx = cy = 1/2) by turning yaw and pitch,
    pitch within the drag limit of 89 degrees. In the net and map, _clamp may keep an edge body off the
    exact middle, as it keeps every crop inside the frame."""
    zoom = fly_zoom(view, radius, zoom_max)
    if view == "sphere":
        yaw, pitch = sphere_angles(centre, sun)
        return dict(cx=0.5, cy=0.5, zoom=zoom, yaw=yaw, pitch=max(-89.0, min(89.0, pitch)))
    cx, cy = map_centre(centre) if view == "map" else net_centre(centre)
    return dict(cx=cx, cy=cy, zoom=zoom, yaw=None, pitch=None)


def fly_step(start, target, t, view):
    """The camera t of the way (0 to 1) from start to target, eased at both ends. Start and target are
    dicts as fly_target makes, with None meaning keep the start value. Zoom moves by ratio, and the
    sphere yaw and the map cx take the short way round."""
    t = min(1.0, max(0.0, float(t)))
    s = fly_ease(t)

    def keep(name):
        return start[name] if target[name] is None else target[name]

    yaw0, yaw1 = float(start["yaw"]), float(keep("yaw"))
    dyaw = (yaw1 - yaw0 + 180.0) % 360.0 - 180.0
    cx0, cx1 = float(start["cx"]), float(keep("cx"))
    dcx = (cx1 - cx0 + 0.5) % 1.0 - 0.5 if view == "map" else cx1 - cx0
    cx = cx0 + dcx * s
    if view == "map" and t < 1:
        cx %= 1.0
    zoom0, zoom1 = max(1.0, float(start["zoom"])), max(1.0, float(keep("zoom")))
    out = dict(cx=cx, cy=float(start["cy"]) + (float(keep("cy")) - float(start["cy"])) * s,
               zoom=math.exp((1 - s) * math.log(zoom0) + s * math.log(zoom1)),
               yaw=yaw0 + dyaw * s, pitch=float(start["pitch"]) + (float(keep("pitch")) - float(start["pitch"])) * s)
    if t >= 1:
        out.update(cx=cx1, cy=float(keep("cy")), zoom=zoom1, yaw=yaw0 + dyaw, pitch=float(keep("pitch")))
    elif t <= 0:
        out.update(cx=cx0, cy=float(start["cy"]), zoom=zoom0, yaw=yaw0, pitch=float(start["pitch"]))
    return out


# ------------------------------------------------------------ the creature card

WAY_ONE = ["Waste eater", "Grass eater", "Plains eater",
           "Creature that eats its own waste", "Creature that eats everything"]
# The foods of a lowlands (bp_on) world, in channel order: grass and its waste, plains and its waste.
LOWLAND_FOODS = ["grass", "grass waste", "plains", "plains waste"]
NET_PLACE = {3: (0, 1), 0: (1, 1), 1: (2, 1), 2: (3, 1), 4: (1, 0), 5: (1, 2)}   # face -> (column, row) in the net


def is_click(dx, dy):
    """A click is a press and release less than 4 pixels apart; anything else is a drag."""
    return dx * dx + dy * dy < 16.0


def frame_size(view, N, px):
    """The full frame a view is drawn in, before the zoom crop: (width, height) in frame pixels."""
    if view == "net":
        return 4 * N * px, 3 * N * px
    if view == "map":
        return 4 * N * px, 2 * N * px
    return 3 * N * px, 3 * N * px


def globe_radius(W, quality):
    """The radius the globe is drawn with in a sphere frame W pixels wide. The Quality look
    draws it smaller, to leave room for the air (look.AIR); the other looks use W/2 - 2."""
    return W / 2.0 * look.AIR if quality else W / 2.0 - 2.0


def _frame_point(fx, fy, cx, cy, zoom, W, H, box):
    """A point of the shown picture (fractions fx, fy) as fractions of the full frame."""
    if box is not None:
        x0, y0, x1, y1 = box
        return (x0 + fx * (x1 - x0)) / W, (y0 + fy * (y1 - y0)) / H
    return cx + (fx - 0.5) / zoom, cy + (fy - 0.5) / zoom


def _shown_point(u, v, cx, cy, zoom, W, H, box):
    """A point of the full frame (fractions u, v) as fractions of the shown picture."""
    if box is not None:
        x0, y0, x1, y1 = box
        return (u * W - x0) / (x1 - x0), (v * H - y0) / (y1 - y0)
    return 0.5 + (u - cx) * zoom, 0.5 + (v - cy) * zoom


def picture_direction(view, fx, fy, cx, cy, zoom, yaw, pitch, sun, W, H, N, quality=False, box=None):
    """The ground direction under a point of the shown picture, or None beside the globe or in
    an empty corner of the net. The camera and sun are those of the picture being shown."""
    u, v = _frame_point(fx, fy, cx, cy, zoom, W, H, box)
    if view == "map":
        lon, lat = -math.pi + u * 2 * math.pi, math.pi / 2 - v * math.pi
        return np.array([math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)])
    if view == "net":
        col, row = int(math.floor(u * 4)), int(math.floor(v * 3))
        face = [f for f, place in NET_PLACE.items() if place == (col, row)]
        if not face or not (0.0 <= u < 1.0 and 0.0 <= v < 1.0):
            return None
        a = (u * 4 - col) * N * 65536 - 0.5
        b = (1.0 - (v * 3 - row)) * N * 65536 - 0.5
        return gg.pos_to_dir(face[0], a, b, N * 65536)
    # sphere
    if sun is None:
        return None
    R = globe_radius(W, quality)
    X, Y = (u - 0.5) * W / R, (0.5 - v) * H / R
    if X * X + Y * Y > 1.0:
        return None
    c = sphere_direction(yaw, pitch, sun)
    sun = np.asarray(sun, dtype=np.float64)
    az = math.atan2(float(sun[1]), float(sun[0])) + math.radians(float(yaw))
    r = np.array([-math.sin(az), math.cos(az), 0.0])
    up = np.cross(c, r)
    return _unit(X * r + Y * up + math.sqrt(max(0.0, 1.0 - X * X - Y * Y)) * c)


def direction_picture(view, direction, cx, cy, zoom, yaw, pitch, sun, W, H, N, quality=False, box=None):
    """Where a ground direction falls in the shown picture: (fx, fy) fractions, or None when it
    is on the far side of the globe or outside the picture. The inverse of picture_direction."""
    d = _unit(direction)
    if view == "map":
        u = (math.atan2(float(d[1]), float(d[0])) + math.pi) / (2 * math.pi)
        v = 0.5 - math.asin(max(-1.0, min(1.0, float(d[2])))) / math.pi
    elif view == "net":
        face = int(np.argmax(gg.FRAMES[:, 0] @ d))
        n, eu, ev = (gg.FRAMES[face][i].astype(np.float64) for i in range(3))
        dn = float(d @ n)
        if dn <= 0:
            return None
        u_face = (math.atan2(float(d @ eu), dn) + math.pi / 4) / (math.pi / 2)
        v_bottom = (math.atan2(float(d @ ev), dn) + math.pi / 4) / (math.pi / 2)
        col, row = NET_PLACE[face]
        u, v = (col + u_face) / 4, (row + 1.0 - v_bottom) / 3
    else:
        if sun is None:
            return None
        c = sphere_direction(yaw, pitch, sun)
        if float(d @ c) <= 0:
            return None
        sun = np.asarray(sun, dtype=np.float64)
        az = math.atan2(float(sun[1]), float(sun[0])) + math.radians(float(yaw))
        r = np.array([-math.sin(az), math.cos(az), 0.0])
        up = np.cross(c, r)
        R = globe_radius(W, quality)
        u, v = 0.5 + float(d @ r) * R / W, 0.5 - float(d @ up) * R / H
    fx, fy = _shown_point(u, v, cx, cy, zoom, W, H, box)
    return (fx, fy) if 0.0 <= fx <= 1.0 and 0.0 <= fy <= 1.0 else None


def square_pixels(view, W, H, zoom, px, N, quality=False):
    """Screen pixels one ground square is drawn with, in the shown picture's own scale before
    it is fitted into the window: as sq_px in the painters."""
    if view == "sphere":
        return globe_radius(W, quality) * (math.pi / 2.0) / N * zoom
    return px * zoom


def drawn_radius(energy, elo, ehi, sq_px, look_name, quality=False, shapes=True, way=None):
    """How large a creature is drawn, as a radius in the same pixels sq_px is measured in:
    the painters' own rules (look.wgsl radius_of/body_radius, paint_globe.wgsl symbols/dots)."""
    le = math.log(1.0 + max(0.0, float(energy)))
    t = min(1.0, max(0.0, (le - elo) / (ehi - elo))) if ehi > elo else 0.5
    if look_name == "world":
        if sq_px < (look.NEAR_QUALITY if quality else look.NEAR):
            return 1.0                      # far off, creatures are specks in the ground colour
        r = min(max(0.16 * sq_px * (0.6 + 0.4 * t), 1.0), 1e6 if quality else 20.0)
        if quality:
            grown = (1.4, 1.0, 1.25, 1.05, 1.12)[way] if way is not None and 0 <= way < 5 else 1.0
            r = 1.3 * r * grown
        return r
    if shapes and sq_px >= 12.0:
        return min(24.0, sq_px * 0.20 * (0.5 + 0.5 * t))
    return 0.5                              # a 1x1 dot


def pick_creature(P, direction, tol_per_px, sq_px, look_name, N, quality=False, shapes=True,
                  camera_dir=None, ways=None):
    """The living creature nearest a ground direction, counting only one within its drawn size
    or 8 screen pixels of the click, whichever is larger. tol_per_px is the angle one screen
    pixel spans at the click, and sq_px the drawn size of a square in screen pixels, so the
    tolerance is an angle per creature. On the sphere only the half that can be seen counts
    (camera_dir). A tie goes to the lowest slot. None when nothing counts."""
    alive = np.flatnonzero(np.asarray(P[gc.ROW_ALIVE]) == 1)
    if alive.size == 0 or direction is None:
        return None
    dirs = gg.pos_to_dir(P[gc.ROW_FACE][alive], P[gc.ROW_PU][alive].astype(np.float64) - 0.5,
                         P[gc.ROW_PV][alive].astype(np.float64) - 0.5, N * 65536)
    d = _unit(direction)
    angles = np.arccos(np.clip(dirs @ d, -1.0, 1.0))
    if camera_dir is not None:
        angles = np.where(dirs @ _unit(camera_dir) > 0, angles, np.inf)
    energy = np.asarray(P[gc.ROW_E][alive], dtype=np.float64)
    le = np.log(1.0 + np.maximum(energy, 0.0))
    elo, ehi = (float(np.percentile(le, 5.0)), float(np.percentile(le, 99.0))) if le.size else (0.0, 0.0)
    # Sizes only for creatures close enough to matter: nobody is drawn larger than this, so
    # nobody farther away can count, and the result is the same as sizing everyone.
    if look_name == "world":
        largest = 1.0 if sq_px < (look.NEAR_QUALITY if quality else look.NEAR) else \
            1.3 * 1.4 * max(1.0, 0.16 * sq_px) if quality else min(20.0, max(1.0, 0.16 * sq_px))
    else:
        largest = 24.0 if shapes and sq_px >= 12.0 else 0.5
    near = np.flatnonzero(angles <= max(8.0, largest) * tol_per_px)
    if near.size == 0:
        return None
    radii = np.array([drawn_radius(energy[i], elo, ehi, sq_px, look_name, quality, shapes,
                                   None if ways is None else int(ways[alive[i]])) for i in near])
    counts = near[angles[near] <= np.maximum(8.0, radii) * tol_per_px]
    if counts.size == 0:
        return None
    return int(alive[counts[int(np.argmin(angles[counts]))]])   # first, so a tie is the lowest slot


def _percent(x):
    text = f"{x:.1f}"
    return text[:-2] if text.endswith(".0") else text


def card_lines(data):
    """The card's lines, in plain words, leaving out any line this world has no numbers for."""
    if data.get("dead"):
        return ["It has died."]
    lines = []
    if data.get("way") is not None:
        lines.append(WAY_ONE[data["way"]])
    if data.get("diet"):
        lines.append("Diet: " + ", ".join(f"{name} {_percent(share)} %" for name, share in data["diet"]))
    if data.get("energy_pct") is not None:
        lines.append(f"Energy: {_percent(data['energy_pct'])} % of what it needs to split")
    if data.get("brain") is not None:
        lines.append(f"Brain: {data['brain']} unit" + ("" if data["brain"] == 1 else "s"))
    if data.get("ties") is not None:
        direct, body = data["ties"]
        if direct == 0:
            lines.append("Tied to nobody")
        else:
            lines.append(f"Tied to {direct} creature" + ("" if direct == 1 else "s")
                         + f" directly; {body} in its whole body")
    if data.get("family") is not None:
        lines.append(f"Family: founder {data['family']}")
    return lines


def close_choice(pending_save, saving, worker_alive, closing, failed=False,
                 asked_again=False, answer=None):
    """Whether closing may go ahead, with no window and no card: "close",
    "wait" (a save waits or runs and the worker is alive; the window stays
    and looks again), or "stay" (the save the window was waiting on failed,
    so it stays open and the error box is shown). Asked a second time while
    waiting, answer True closes at once and False goes on waiting -- unless
    the save has ended meanwhile, when No closes too. A dead worker never
    holds the window."""
    if pending_save is None and saving is None:
        if closing and failed:
            return "stay"
        return "close"
    if not worker_alive:
        return "close"
    if asked_again and answer:
        return "close"
    return "wait"


class Viewer:
    step_ms = picture_ms = window_ms = 0.0   # smoothed ms for a step, a picture, putting it on screen;
    # class defaults, because several tests build a Viewer with __new__ and never run __init__
    fps_mode = "small"                       # the fps counter: "small", "details" or "off" (key i)
    picture_way = "plain"                    # "card", "fast" or "plain": how the picture reaches the screen
    card_face = None                         # card_face.CardFace while the card way is in use; worker only
    face_wh = (1, 1)                         # the picture box the window last reported, for the worker
    pending_shot = None                      # key p in the card way: the path, done by run_pending
    card_failures = 0                        # card show failures in a row; three means the usual way for good
    card_error = ""                          # why the card way was given up
    card_fallback = False                    # the worker asks loop (Tk's thread) to change the way
    saving = None                            # path being written now, else None (pending_save waits)
    closing = False                          # close asked while a save waits or runs: close when it is done
    save_failed = False                      # the last save failed, so a waiting close stays instead
    close_box_open = False                   # the close-anyway box is open: never two at a time

    def __init__(self, args, root=None):
        self.args = args
        self.root = root
        self.params = gc.GlobeParams(N=args.N, F=args.F, n0=args.n0,
                                     capacity=args.cap, seed=args.seed,
                                     sun_total=args.sun,
                                     brains=getattr(args, "brains", 0),
                                     brain_H=getattr(args, "brain_H", 64),
                                     brain_gain=getattr(args, "brain_gain", 0),
                                     brain_senses=getattr(args, "brain_senses", 0),
                                     brain_noise=getattr(args, "brain_noise", 127),   # spec LS1 P1
                                     brain_round=getattr(args, "brain_round", 0),
                                     brain_const=getattr(args, "brain_const", 0),
                                     sense_shift=getattr(args, "sense_shift", 10),
                                     taxis_gain=getattr(args, "taxis", 0.5),   # food smell toggle (Owner 12/13)
                                     brain_table=getattr(args, "brain_table", ""),   # spec FP1 S1
                                     energy_cap=getattr(args, "energy_cap", 0.0))   # spec FP1 E1
        self.first_params = self.params   # spec OPEN O5: the settings the viewer starts with, for a small world
        first = "lowlands" if getattr(args, "lowlands", False) else "plain"   # spec START B: Kinmere.exe opens a lowlands world
        if first == "lowlands":
            self.params = recipe.lowlands_params(args.N, args.seed)
        self.world = recipe.new(first, self.params, args.world)
        # Painter selection: explicit --painter, else gpu for a gpu world,
        # cpu otherwise. The gpu painter requires a gpu world.
        self.painter_name = args.painter if args.painter else (
            "gpu" if args.world == "gpu" else "cpu")
        if self.painter_name == "gpu" and args.world != "gpu":
            print("--painter gpu requires --world gpu; using cpu painter",
                  file=sys.stderr)
            self.painter_name = "cpu"
        refresh = 1 if getattr(args, "headless", False) else 30
        self.painter = (painter.GpuPainter(self.world, refresh=refresh)
                        if self.painter_name == "gpu" else None)
        self.look_painter = look.LookPainter(self.world, refresh=refresh) if self.painter_name == "gpu" else None
        self.look = "world" if self.look_painter else "data"   # spec LOOK L11: the world look needs a GPU world
        self.colour = "way"                         # of the world look: "way" of life or body "size"
        self.forest = 0.5                           # how strongly forests cover the ground, 0 to 1
        self.clouds = 0.5                           # spec CLOUDS D: how strongly clouds are drawn, 0 to 1; only the picture
        self.sky_clock = look.SkyClock()            # the step the drawn sky is shown at; worker thread only
        self.last_render_ms = 0.0
        self.step = 0
        self.paused = True       # Owner 12/9: start paused (SPACE starts the sim)
        self.speed_idx = DEFAULT_LEVEL
        self.rate_cap = LEVELS[DEFAULT_LEVEL]
        self.next_step_t = 0.0                      # perf_counter time the next step is due
        self.rate_t0 = None                         # real-rate window: time of its first step, None = starts with the next one
        self.rate_n = 0                             # steps since then
        self.pic_rate = 60                          # spec SPEEDS S2: one of PICTURES
        self.fps_mode = "small"                     # the fps counter: "small", "details" or "off" (key i)
        self.step_ms = self.picture_ms = self.window_ms = 0.0
        self.hidden = self.minimized = False        # spec SPEEDS S5: no picture is drawn while one of them is True
        self.draw_now = True                        # a picture is due at once, whatever pic_rate says
        self.was_paused = True
        self.pic_t, self.pic_d = 0.0, 0.0           # when the last picture began, and how long it took
        self.pic_t0, self.pic_n, self.last_pps = None, 0, 0.0   # the same window for pictures
        self.view = "net"
        self.hue = "relative"
        self.overflow_cpu = None   # spec CF1 G3 (CPU worlds have no overflow_at)
        self._headroom = None
        self.show_graphs = True
        self.pct = args.pct
        self.HISTORY = collections.deque(maxlen=3000)
        self.SAMPLES = collections.deque(maxlen=3000)   # (time, steps/s)
        self.ledger = None
        self.last_sps = 0.0
        self.last_draw = 0.0
        self.current_frame = None
        self.picture_way = "plain"
        self.card_face = None
        self.face_wh = (1, 1)
        self.pending_shot = None
        self.card_failures = 0
        self.card_fallback = False
        self.lock = threading.Lock()
        self.running = True
        self.pending = None          # (GlobeParams, kind, switches to start on) of a requested new world (worker builds it)
        self.rebuild_error = None    # message of the last failed rebuild, else None
        self.rebuilds = 0            # successful rebuilds so far
        self.pending_save = None     # path the worker should save to (spec v0.4 V4B)
        self.saving = None           # path being written now, else None
        self.closing = False         # close asked while a save waits or runs
        self.save_failed = False     # the last save failed
        self.close_box_open = False  # the close-anyway box is open
        self.pending_load = None     # path the worker should load from
        self.status_msg = ""         # last save / load result, shown in the message line
        self.snaps = rewind_card.CardHistory(keep=SNAP_KEEP)   # rewind points, on the graphics card when they fit
        self.pending_rewind = False  # set by key b; the worker rewinds
        self.pending_history = None  # spec OPEN O7: True / False the worker switches rewind history to (None: none)
        self.pending_fly = False     # a click on the largest-body sentence: the worker finds that body
        self.fly_found = None        # (generation, centre, radius, sun) the worker found, for the window to take up
        self.fly = None              # the flight in progress: dict(start, target, view, t0, centre, start_dir), else None
        self.hold_dir = None         # ground direction the sphere camera points at, held while auto-rotate is off
        self.picture_sun = None      # sun of the picture being drawn, passed by the worker to the camera
        self.fly_gen = 0             # a cancel or a newer click makes an older find stale
        self.card_gen = 0            # a newer click or a close makes an older card answer stale
        self.pending_card = None     # a click on the picture: the worker finds the creature
        self.card_found = None       # (generation, card data or None) the worker found, for the window
        self.card = None             # the open creature card's data, else None
        self.card_watch = None       # worker only: the creature an open card stays with
        self.next_card_t = 0.0       # when the card may next be read again
        self.follow = False          # the camera follows the card's creature (key f); off for each new card
        self.follow_dir = None       # smoothed ground direction the following camera points at
        self.follow_t = None         # clock time of the last following aim, for smoothing by time
        self.click_copies = []       # viewer-owned copies of rows 0..6, one for each recent picture
        self.click_epoch = 0         # a rewind or a new world makes older copies gone
        self.shown_frame = None      # the picture on screen, and the camera it is shown with
        self.shown_cam = None
        self.rewind_on = True        # spec OPEN O7: the Sim menu check mark, True at the start
        self.question = None         # spec OPEN O4: dict(text=..., yes=<request>) of a yes / no box
        self.error_box = None        # a failure the window must show once, as messagebox.showerror
        self.turn_t = None           # clock time and sun azimuth of the last picture, for the even turn
        self.turn_sun_az = None
        self.cam_lock = threading.Lock()   # yaw is written by the window's drag and the worker's turn
        self.close_first = False     # spec OPEN O5: the open world may be dropped before the new one is built
        self.pending_flips = []      # spec RECIPE B4: (switch, on) the worker throws, in this order
        self.quality = False         # spec QUALITY Q7: key l
        self._low = None             # (map, has it lowlands?) for the guide
        self.creatures = True        # key a: False = the world look shows only the land
        self.paint_ms = {}           # Quality on or off -> how long one picture of the world look takes, smoothed
        self.show_readout = True     # spec RECIPE B7: key t
        self.readings = collections.deque(maxlen=400)   # what the readout was made from, oldest first
        self.readout = []            # its sentences
        self.before = None           # the older reading they compare with; the top line uses it too
        self.next_reading = 0.0
        self.last_error = ""         # spec OPEN O3: the last error of a step or a picture, and when it came
        self.error_t = 0.0
        self.next_snap = 0
        self.take_snap()
        self.latest = None
        self.step_once = False
        self.zoom = 1.0          # 1.0 .. zoom_max()
        self.yaw = sg.SPHERE_YAW        # sphere camera azimuth (degrees)
        self.pitch = sg.SPHERE_PITCH    # sphere camera elevation (degrees)
        self.auto_rotate = True         # slow sphere spin until a click
        self.dims = {"world": 1.0, "data": 0.5}   # ground brightness of each look (spec LOOK L11)
        self.cx = 0.5            # view centre, fraction of the frame width
        self.cy = 0.5            # view centre, fraction of the frame height
        self.shapes = True       # creature symbols when zoomed in (key c)
        self.shown_wh = (1, 1)   # size of the shown picture inside the label
        self.screen_wh = (1920, 1080)
        if args.px:
            self.px = args.px
        else:
            w, h = self.screen_size()
            self.screen_wh = (w, h)
            self.px = max(1, min((w - 560) // (4 * args.N), (h - 200) // (3 * args.N)))

    def screen_size(self):
        if self.args.headless:
            return 1920, 1080
        if self.root is not None:
            return self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        import tkinter as tk
        r = tk.Tk()
        r.withdraw()
        w, h = r.winfo_screenwidth(), r.winfo_screenheight()
        r.destroy()
        return w, h

    def append_ledger(self, L):
        if self.world.t >= self.next_snap or getattr(self.snaps, "need_fresh", False):
            self.take_snap()
        self.step += 1
        self.ledger = L
        if L.get("overflow"):   # spec CF1 G3: stop at once, show the banner
            self.paused = True
            if self.overflow_cpu is None and not hasattr(self.world, "overflow_at"):
                self.overflow_cpu = int(L["t"])
        self.HISTORY.append((L["t"], L["n_alive"], L["births"], L["deaths"],
                             L["sun_in"], L["decay_out"], L["metabolism_out"],
                             L["error"]))
        self.refresh_headroom()

    def single_step(self):
        self.append_ledger(self.world.step())
        self.draw_now = True

    def faster(self):
        if self.speed_idx < len(LEVELS) - 1:
            self.speed_idx += 1
            self.rate_cap = LEVELS[self.speed_idx]

    def slower(self):
        if self.speed_idx > 0:
            self.speed_idx -= 1
            self.rate_cap = LEVELS[self.speed_idx]

    def speed_label(self):
        return f"{self.rate_cap}/s" if self.rate_cap is not None else "full speed"

    def validate(self, p):
        """Error message for nonsense values, or None (spec v0.3E D3)."""
        if p.N < 2:
            return "N must be at least 2"
        if p.n0 < 1:
            return "start must be at least 1"
        if not (p.n0 <= p.capacity <= 16000000):
            return "cap must be between start and 16,000,000"
        if p.sun_total < 0:
            return "sun must be 0 or more"
        return None

    def request_new_world(self, p, kind="plain", switches=()):
        """Ask the worker thread to replace the world with one built from p (safe from the GUI).
        switches: switches of the new world to throw on at step 0, before its first step and
        before its first rewind point, so it starts with them on and going back keeps them.
        The message line says so at once, before the work starts."""
        self.status_msg = f"opening a new world of size {p.N}..."
        self.pending = (p, kind, tuple(switches))

    def brain_room(self, p):
        """Most places a world with these settings may have, or None when the brain tables
        set no limit: it counts for settings with brains and brain_v2 only. The open world's
        device limits are used when there is a device."""
        if not (getattr(p, "brains", 0) and getattr(p, "brain_v2", 0)):
            return None
        device = getattr(self.world, "device", None) if self.world is not None else None
        limits = getattr(device, "limits", None)
        if limits:
            try:
                limit = min(limits["max-buffer-size"], limits["max-storage-buffer-binding-size"])
                return memory_need.brain_places(limit)
            except (KeyError, TypeError, ValueError):
                pass
        return memory_need.brain_places()

    def world_now_text(self, small=False):
        if small:
            return "A small new world is open instead."
        if self.world is not None:
            return "The world that was open is still open."
        return "No world is open now."

    def open_failed(self, headline, reason, prefix, small=False):
        """A new world or a load failed: one plain message line, and one message box the
        window shows (error_box, as question does it; the worker never opens it)."""
        reason = plain_sentence(reason)
        now = self.world_now_text(small)
        self.status_msg = f"{prefix}: {reason}. {now}" if not reason.endswith(".") \
            else f"{prefix}: {reason} {now}"
        self.error_box = dict(text=f"{headline}\n\n{reason}.\n\n{now}" if not reason.endswith(".")
                              else f"{headline}\n\n{reason}\n\n{now}")
        self.rebuild_error = None
        return False

    def device_name(self):
        """spec OPEN O4: the adapter this world draws on, so the room is read from the right card."""
        return getattr(self.world, "device_name", None) if self.world is not None else None

    def open_bytes(self):
        """spec OPEN O4: graphics memory the open world already holds; 0 when no world is open."""
        if self.world is None:
            return 0
        return memory_need.world_bytes(self.world.p, self.world.bgene_seed is not None, self.world.bond_on)

    def check_room(self, p, genes, bonds, close_first):
        """spec OPEN O4: (verdict, need, room) for a world of p with these genes and bonds: 'fits',
        'after closing' or 'too big'; an unknown room is 'fits'. CPU worlds always fit, and with
        close_first the open world is already gone, so it fits too."""
        if self.args.world != "gpu":
            return "fits", 0, None
        need = memory_need.world_bytes(p, genes, bonds)
        room, _name = memory_need.card_room(self.device_name())
        if close_first:
            return "fits", need, room
        held = self.snaps.card_bytes() if self.snaps is not None and room is not None else 0
        verdict = memory_need.verdict(need, room, self.open_bytes())
        if held and verdict != "fits":     # the rewind history never keeps a world out: it goes, and starts again at the next step
            room += held
            verdict = memory_need.verdict(need, room, self.open_bytes())
            if verdict == "fits":
                self.snaps.clear()
                self.world.undo = None
                self.next_snap = self.world.t
        return verdict, need, room

    def too_big_text(self, need, room):
        """spec OPEN O4: one plain line saying how much it needs and how much there would be with the open world closed."""
        room = max(0, room + self.open_bytes() - memory_need.SPARE)
        return ("LOAD FAILED: this world needs %s of graphics memory, and this card has room for %s"
                % (need_text(need), need_text(room)))

    def ask(self, text, request):
        """spec OPEN O4: the window shows the text as a yes / no box; `request` is the same work for a yes."""
        self.question = dict(text=text, yes=request)

    def answer(self, yes):
        """spec OPEN O4: a yes sets question to None and sends the same request again, now with close_first; a No
        changes nothing."""
        q = self.question
        self.question = None
        if q and not yes:
            self.status_msg = "the open world stays open"   # no longer "opening..." or "loading..."
        if not q or not yes:
            return
        kind, what = q["yes"]
        self.close_first = what           # it belongs to this request only, see take_close
        if kind == "load":
            self.pending_load = what
        else:
            self.pending = what

    def take_close(self, what):
        """Worker thread only. May the open world be closed first for this request (a path or settings)? A yes counts
        once, and only for the request it was given to: another command can come in between."""
        if self.close_first is True or self.close_first is what:
            self.close_first = False
            return True
        return False

    def release_card(self):
        """Worker thread only: let the card context go of the open world's device, so
        its memory comes back when the world is closed, replaced or rebuilt."""
        if getattr(self, "card_face", None) is not None:
            try:
                self.card_face.release()
            except Exception:
                pass                        # a failure here never pauses the world

    def end_card_way(self):
        """Worker thread only: the card way ends for good. The window's own part is let go too, before Tk
        takes the window away."""
        self.release_card()
        self.card_face = None

    def drop_world(self):
        """spec OPEN O5: the open world, its picture and its snapshots are dropped and gc frees the memory.
        An unfinished rewind point belongs to that world and is dropped with it; its copy
        buffers on the card are freed."""
        import gc as pygc
        self.release_card()
        if self.snaps is not None:
            self.snaps.clear()
        self.world, self.painter, self.look_painter, self.snaps = None, None, None, None
        self.current_frame = None
        with self.lock:
            self.latest = None
        pygc.collect()

    def build(self, p, world=None, kind="plain", switches=()):
        """spec OPEN O2: everything that can fail, before the old world is dropped: the world, its picture
        and a NEW Snap ring with its first snapshot. On error the text goes to self.rebuild_error.
        switches are thrown on a world built here (never on one handed in, as a load is), at step 0
        and before the first snapshot: the record writes them down, so a rerun and a rewind agree."""
        self.rebuild_error = None
        try:
            if world is None:
                err = self.validate(p)
                if err is not None:
                    raise ValueError(err)
                world = recipe.new(kind, p, self.args.world, progress=self.forest_grows)
                offered = [s["key"] for s in recipe.switches(world)]
                for key in switches:
                    if key in offered:      # a switch this world cannot have is left alone
                        recipe.flip(world, key, True)
            pnt = (painter.GpuPainter(world, refresh=self.painter.refresh if self.painter else 1)
                   if self.painter_name == "gpu" else None)
            seen = (look.LookPainter(world, refresh=self.look_painter.refresh if self.look_painter else 1)
                    if self.painter_name == "gpu" else None)
            snaps = rewind_card.CardHistory(keep=SNAP_KEEP)
            snaps.on = self.rewind_on      # spec OPEN O7: the switch stays as it was set
            snaps.take(world)
        except Exception as e:
            self.rebuild_error = plain_error(e)
            return None
        return world, pnt, seen, snaps

    def forest_grows(self, done, ticks):
        """A new world with the new trees lets its forest settle first (tree_start.py): the message line counts the days."""
        if not getattr(self, "running", True):
            raise RuntimeError("Kinmere closes")
        self.status_msg = f"its forest grows up first: day {done // 100} of {ticks // 100}. Only the first time for these settings"

    def after_swap(self, p):
        """spec OPEN B2: the fields of a freshly swapped world, set once the new one is in place."""
        if not self.args.px:
            w, h = self.screen_wh
            self.px = max(1, min((w - 560) // (4 * p.N), (h - 200) // (3 * p.N)))
        self.step = 0
        self.overflow_cpu = None           # spec CF1 G3: a new world starts with no overflow ...
        self._headroom = None              # ... and a fresh headroom reading
        if self.hue == "family" and not self.has_family():
            self.hue = "relative"          # spec CF1 C5: family hue needs family ids
        self.ledger = None
        self.HISTORY.clear()
        self.SAMPLES.clear()
        self.last_sps = 0.0
        self.rate_t0 = None
        self.draw_now = True
        self.paused = True                 # a new world starts paused at step 0
        self.step_once = False
        self.forget_readings()
        self.free_click_copies()            # its capacity may differ: the buffers go
        self.close_card()                   # opening another world closes the card
        self.reset_view()
        self.new_view()
        self.next_snap = self.world.t + SNAP_EVERY   # its first snapshot was taken while it was built
        self.rebuild_error = None
        self.rebuilds += 1
        self.refresh_headroom(force=True)

    def open_small(self, err):
        """spec OPEN O5: the world asked for could not be built; the settings the viewer starts with open
        instead, and the message says so."""
        built = self.build(self.first_params)
        if built is None:
            return False
        self.release_card()
        if self.snaps is not None:
            self.snaps.clear()             # its copy buffers on the card go with the old world
        self.world, self.painter, self.look_painter, self.snaps = built
        self.current_frame = None
        with self.lock:
            self.latest = None
        self.paint_ms = {}
        self.params = self.first_params
        self.after_swap(self.first_params)
        self.rebuild_error = None
        self.status_msg = f"LOAD FAILED: {err}. A small new world is open instead"
        return True

    def rebuild(self, p, world=None, close_first=False, kind="plain", switches=()):
        """Worker thread only. Build a new world from p, then swap world, painter and snapshots at once.
        spec OPEN O2: on any error the open world stays the same object, unchanged, and the message goes to
        self.rebuild_error."""
        import gc as pygc
        self.open_failure = (None, False)
        if close_first:
            self.drop_world()              # spec OPEN O5: closed first, so its memory comes back
        built = self.build(p, world, kind, switches)
        if built is None:
            pygc.collect()                 # spec OPEN O5b: nothing half built stays referenced
            err = self.rebuild_error
            small = False
            if close_first:
                small = self.open_small(err)   # spec OPEN O5: the old world is gone, so a small one opens
                if not small:
                    self.rebuild_error = err   # not even that: say why the world asked for failed
            self.open_failure = (err, small)   # the caller says it plainly, once
            return False
        self.release_card()
        if self.snaps is not None:
            self.snaps.clear()             # its copy buffers on the card go with the old world
        self.world, self.painter, self.look_painter, self.snaps = built
        self.current_frame = None
        with self.lock:
            self.latest = None
        self.paint_ms = {}
        self.params = p
        pygc.collect()                     # spec OPEN O5b: the old world's memory comes back at once
        self.after_swap(p)
        return True

    def save_world(self, path):
        """Worker thread only. Save the world + graph history to path (spec v0.4 V4B).
        A save reads the world itself, never a rewind point, so an unfinished one simply goes on."""
        import savegame
        try:
            savegame.save(self.world, path, list(self.HISTORY))
            self.save_failed = False
            self.status_msg = f"saved {os.path.basename(path)}"
            return True
        except Exception as e:
            self.save_failed = True
            self.status_msg = f"SAVE FAILED: {type(e).__name__}: {e}"
            self.error_box = dict(text=f"This world was not saved.\n\n{path}\n{type(e).__name__}: {e}\n\n"
                                       "It is still open here, so you can save it again, also in another folder.")
            return False

    def load_failed(self, err, close_first=False):
        """spec OPEN O2: one plain line for a load that failed. With close_first the open world is gone
        already, so the small world of spec OPEN O5 opens instead and the message says so."""
        import gc as pygc
        self.rebuild_error = err
        pygc.collect()                     # spec OPEN O5b: nothing half built stays referenced
        small = bool(close_first and self.open_small(err))
        self.open_failed("That world could not be loaded.", err, "LOAD FAILED", small=small)

    def load_world(self, path, close_first=False):
        """Worker thread only. Load a saved world: check the file, check the room, close the old world,
        load it, rebuild. spec OPEN O2: a file that cannot be read never costs the open world."""
        import gc as pygc
        import savegame
        try:
            info = savegame.peek(path)     # spec OPEN O5: settings and format, never the big tables
        except Exception as e:
            return self.open_failed("That world could not be loaded.",
                                    f"{os.path.basename(path)} is not a saved Kinmere world",
                                    "LOAD FAILED")
        room_limit = self.brain_room(info["p"])
        if room_limit is not None and info["p"].capacity > room_limit:
            return self.open_failed(
                "That world could not be loaded.",
                f"it has room for {info['p'].capacity:,} creatures, and the brain tables "
                f"hold at most {room_limit:,} places", "LOAD FAILED")
        verdict, need, room = self.check_room(info["p"], info["genes"], info["bonds"], close_first)
        if verdict == "after closing":     # spec OPEN O4: the window shows it as a yes / no box
            self.ask("Both worlds do not fit together on this card: this world needs %s. Close the open "
                     "world first? Everything since its last save is lost." % need_text(need), ("load", path))
            return False
        if verdict == "too big":           # spec OPEN O4: nothing starts, the line says how much of each
            return self.open_failed("That world could not be loaded.",
                                    self.too_big_text(need, room).split(": ", 1)[1], "LOAD FAILED")
        if close_first:
            self.drop_world()              # spec OPEN O5: the old world is gone before anything else starts
        try:
            world, hist = savegame.load(path, self.args.world)
        except Exception as e:
            self.load_failed(plain_error(e), close_first)
            return False
        if not self.rebuild(world.p, world, close_first):
            del world                      # spec OPEN O5b: the last reference to what was half built
            pygc.collect()
            err, small = getattr(self, "open_failure", (self.rebuild_error, False))
            return self.open_failed("That world could not be loaded.", err, "LOAD FAILED",
                                    small=small)
        self.step = world.t
        self.HISTORY.extend(hist)
        self.refresh_headroom(force=True)
        self.last_error = ""               # old failure messages are gone
        self.rebuild_error = None
        self.status_msg = f"loaded {os.path.basename(path)} at step {world.t}"
        return True

    def take_snap(self):
        """Keep a rewind point of the world as it is now, taken at this moment and put away
        over the next rounds of the worker, so the picture does not hitch every 100 steps.
        Without room on the card for the copy buffers, the point is taken the old way.
        spec OPEN O7: with the rewind history off no snapshot is taken and no old brains are read."""
        if not self.rewind_on:
            return
        room = True
        need = self.snaps.copy_bytes(self.world)   # 0 once the copy buffers are there
        if need:
            free, _name = memory_need.card_room(self.device_name())
            room = free is None or need + memory_need.SPARE <= free
        self.snaps.take_smooth(self.world, room=room)
        self.next_snap = self.world.t + SNAP_EVERY

    def toggle_rewind(self):
        """spec OPEN O7: the switch itself runs in the worker thread, like the other commands."""
        self.rewind_on = not self.rewind_on
        self.pending_history = self.rewind_on

    def apply_history(self, on):
        """Worker thread only. spec OPEN O7: off drops the history, on starts a new one; the world stays."""
        self.rewind_on = bool(on)
        self.snaps.switch(self.world, self.rewind_on)
        self.status_msg = "rewind history on" if self.rewind_on else "rewind history off"
        if self.rewind_on:
            self.next_snap = self.world.t + SNAP_EVERY

    @property
    def status_msg(self):
        """The last message. Each one is counted, so that the same words said again are shown again."""
        return self._status_msg

    @status_msg.setter
    def status_msg(self, text):
        self._status_msg = text
        self.status_n = getattr(self, "status_n", 0) + 1

    def rewind_reach(self):
        """spec OPEN O7: how many steps rewind can go back now, or None while it is off."""
        if not self.rewind_on:
            return None
        w, snaps = self.world, self.snaps   # the worker may be between two worlds
        return int(snaps.reach(w)) if w is not None and snaps is not None else 0

    def rewind(self):
        """Worker thread only. Go back to the newest snapshot older than now (spec v0.4 D4-D6)."""
        if not self.rewind_on:   # spec OPEN O7
            self.status_msg = "rewind is off (Sim menu)"
            return False
        t = self.snaps.rewind(self.world)
        if t is not None:
            self.free_click_copies()        # copies of pictures from before the rewind are gone
            self.turn_t = None              # the sun jumped: the turn goes on from here
            if self.look_painter is not None:
                self.look_painter.forget_sizes()   # body sizes of the world before the rewind are gone too
        if t is None:
            self.status_msg = "nothing older to rewind to"
            return False
        self.step = t
        self.draw_now = True
        while self.HISTORY and self.HISTORY[-1][0] >= t:
            self.HISTORY.pop()
        while self.readings and self.readings[-1]["step"] > t:   # spec RECIPE B7
            self.readings.pop()
        self.next_reading = 0.0
        self.next_snap = t + SNAP_EVERY
        self.paused = True
        self.cancel_fly()                   # the flight was aimed at the world before the rewind
        self.close_card()                   # and a rewind closes the creature card
        self.refresh_headroom(force=True)
        self.status_msg = f"rewound to step {t}"
        return True

    # ------------------------------------------------------------ switches and the readout (spec RECIPE)

    def flip(self, key, on):
        """Worker thread only: throw one of the world's switches (B4)."""
        if recipe.flip(self.world, key, on):
            name = [s["name"] for s in recipe.switches(self.world) if s["key"] == key][0]
            self.status_msg = "%s: %s from step %d on" % (name, "on" if on else "off", self.world.t)
            self.next_reading, self.draw_now = 0.0, True

    def forget_readings(self):
        self.readings.clear()
        self.before = None
        self.readout, self.next_reading = [], 0.0

    def read_world(self):
        """Worker thread only: the numbers of the readout, read off the world (B7). Changes nothing in it."""
        w = self.world
        P = w.get_parts()
        alive = P[gc.ROW_ALIVE] == 1
        out = dict(step=int(w.t), day_steps=int(w.p.day_steps), alive=int(alive.sum()), ways=None, largest=None, tied=None, shut=False)
        if w.p.bp_on:                               # ways of life are defined for the four foods of the study worlds
            out["ways"] = [int(n) for n in np.bincount(bp_terrain.ways(P[gc.ROW_A:gc.ROW_A + 4][:, alive]), minlength=5)]
        if getattr(w, "bond_on", False):
            bond = w.bonds()
            _, size = body_stats.bodies(bond, P[gc.ROW_ALIVE])
            out.update(largest=int(size[alive].max(initial=0)), tied=int((bond[alive] != bond_run.NONE).any(axis=1).sum()), shut=bool(w.bond_shut))
        return out

    def refresh_readout(self):
        """Worker thread only: a new reading when one is due (B7)."""
        t0 = time.perf_counter()
        if not (self.show_readout or getattr(self, "also_read", False)) or t0 < self.next_reading:   # also_read: the other tab shows it
            return
        if self.readings and self.readings[-1]["step"] == self.world.t and self.readings[-1]["shut"] == bool(getattr(self.world, "bond_shut", False)):
            self.next_reading = t0 + 0.2            # a paused world: nothing new to read
            return
        now = self.read_world()
        while self.readings and self.readings[-1]["step"] >= now["step"]:
            self.readings.pop()
        day = now["day_steps"]
        # A new world fills up within its first quarter day: "318 times as many as this morning" would say nothing.
        told = [x for x in self.readings if 4 * x["step"] >= day]
        old = [x for x in told if now["step"] - x["step"] >= day][-1:] or [x for x in told[:1] if 8 * (now["step"] - x["step"]) >= day]
        self.readings.append(now)
        self.before = old[0] if old else None
        self.readout = readout.sentences(now, self.before)
        t1 = time.perf_counter()
        self.next_reading = t1 + max(2.0, 50.0 * (t1 - t0))

    def request_fly(self):
        """Window thread: leave a request to fly to the largest body. Only the worker may read the
        world, so nothing is looked up here. A flight stops following."""
        self.stop_follow()
        self.fly_gen = getattr(self, "fly_gen", 0) + 1
        self.pending_fly = True

    def hold_ground(self, sun=None):
        """Hold the ground the sphere camera points at now. Yaw and pitch are correct for the
        picture being shown, so they are read with that picture's sun; with no picture yet, the
        ground is taken from yaw and pitch at the next picture. Zoom, cx and cy are not part of
        the hold, so zooming towards the mouse keeps working."""
        if sun is None:
            sun = getattr(self, "picture_sun", None)
        self.hold_dir = sphere_direction(self.yaw, self.pitch, sun) if sun is not None else None
        return self.hold_dir

    def aim_hold(self, sun):
        """Sphere, auto-rotate off: point yaw and pitch at the held ground, aimed with this
        picture's sun, so the ground does not slide as the sun moves."""
        if self.view != "sphere" or getattr(self, "auto_rotate", False) or sun is None:
            return
        if getattr(self, "hold_dir", None) is None:
            self.hold_ground(sun)
        yaw, pitch = sphere_angles(self.hold_dir, sun)
        self.yaw, self.pitch = yaw, max(-89.0, min(89.0, pitch))

    def _cam_lock(self):
        lock = getattr(self, "cam_lock", None)
        if lock is None:
            lock = self.cam_lock = threading.Lock()
        return lock

    def aim_turn(self, now, sun):
        """Sphere, auto-rotate on: the ground in the middle turns at exactly TURN degrees a
        second by the clock, whatever the world's speed, paused or not. Yaw is measured from
        the sun and the sun moves with every step, so the yaw for this picture is worked out
        from the last picture's ground azimuth (its sun, and the yaw as it is now, so a drag
        in between counts) less TURN times the clock time since that picture (at most 0.25 s),
        and this picture's sun. The azimuth goes down, as it mostly did before. Pitch is kept.
        Worker thread only, where a picture is painted. The drag and this both hold cam_lock
        while they read and write yaw, so no drag is lost to a yaw worked out from an older
        value: a drag that lands while the worker is working waits, then counts in full."""
        if sun is None:
            return
        sun = np.asarray(sun, dtype=np.float64)
        sun_az = math.degrees(math.atan2(float(sun[1]), float(sun[0]))) \
            if float(np.linalg.norm(sun)) > 0 else 0.0
        with self._cam_lock():
            if self.view == "sphere" and getattr(self, "auto_rotate", False) \
                    and getattr(self, "fly", None) is None and not getattr(self, "follow", False) \
                    and getattr(self, "turn_sun_az", None) is not None:
                # turn_t None: the turn (re)starts here, so no time is taken off yet, but the
                # ground still holds where it was under the last picture's sun: no jump.
                dt = 0.0 if getattr(self, "turn_t", None) is None \
                    else min(0.25, max(0.0, float(now) - self.turn_t))
                ground_az = self.turn_sun_az + self.yaw - TURN * dt
                self.yaw = (ground_az - sun_az + 180.0) % 360.0 - 180.0
            self.turn_t = float(now)
            self.turn_sun_az = sun_az

    def new_view(self):
        """Another world is open: with auto-rotate on the globe starts at the usual view for that world's own sun.
        Going on from the old world's ground could open it on its night side."""
        if getattr(self, "sky_clock", None) is not None:
            self.sky_clock.reset()                  # and its sky at its own step
        with self._cam_lock():
            self.turn_t = self.turn_sun_az = None
            if getattr(self, "auto_rotate", False):
                self.yaw, self.pitch = sg.SPHERE_YAW, sg.SPHERE_PITCH

    def set_auto_rotate(self, on, sun=None):
        """Turn auto-rotate on or off without the picture jumping. Off holds the ground in the
        middle at that moment; on stops any flight, lets go of the hold, and starts turning
        from the yaw as it is, with the sun as before."""
        if on:
            self.stop_follow()              # auto-rotate on stops following
            self.cancel_fly()
            self.auto_rotate = True
            self.hold_dir = None
            self.turn_t = None       # the turn goes on from where the globe is, with no jump
        else:
            self.auto_rotate = False
            if getattr(self, "fly", None) is None:
                self.hold_ground(sun)

    def cancel_fly(self):
        """Stop a flight, a request not yet answered and a find not yet taken up: the user has
        the camera. The ground hold stays, and stopping a flight holds wherever the camera was
        left, so dragging, zooming, panning, changing view or rewinding do not let the ground
        slide afterwards."""
        flying = getattr(self, "fly", None) is not None
        self.fly_gen = getattr(self, "fly_gen", 0) + 1
        self.pending_fly = False
        self.fly_found = None
        self.fly = None
        if flying and not getattr(self, "auto_rotate", False) \
                and getattr(self, "picture_sun", None) is not None:
            self.hold_ground()

    # ------------------------------------------------------------ the creature card

    def request_card(self, request):
        """Window thread: leave a click for the worker to answer, as request_fly does. Only the
        worker may read the world, so nothing is looked up here. A click on another creature
        stops following, and following starts off for each new card."""
        self.stop_follow()
        old = getattr(self, "pending_card", None)
        if old is not None:
            self._unpin_copy(old.get("copy"))   # superseded before the worker got to it
        self.card_gen = getattr(self, "card_gen", 0) + 1
        self.pending_card = dict(request, gen=self.card_gen)
        return self.card_gen

    def close_card(self):
        """Close the card and drop any answer still on its way. With no card open and no click
        waiting, the card feature reads nothing from the world. Closing stops following."""
        self.stop_follow()
        old = getattr(self, "pending_card", None)
        if old is not None:
            self._unpin_copy(old.get("copy"))
        self.card_gen = getattr(self, "card_gen", 0) + 1
        self.pending_card = None
        self.card_found = None
        self.card = None
        self.card_watch = None

    def take_card(self):
        """Window thread: take up the worker's answer, unless a newer click or a close has made
        it stale. An answer of None is a click that found nothing, and closes the card."""
        found = getattr(self, "card_found", None)
        if found is None:
            return False
        self.card_found = None
        if found[0] != getattr(self, "card_gen", 0):
            return False                    # an old answer, dropped
        self.card = found[1]
        if not self.card or self.card.get("dead"):
            self.stop_follow()              # it has died: following stops, the camera holds
        return True

    # ------------------------------------------------------------ picture copies for clicks

    def _unpin_copy(self, entry):
        if entry is not None:
            with COPY_LOCK:
                entry["refs"] = max(0, entry.get("refs", 0) - 1)

    def free_click_copies(self):
        """Drop the viewer-owned picture copies and their buffers: another world opens (its
        capacity may differ), or a rewind makes the copies' places wrong. A copy a waiting
        click holds is then gone, and that click searches the present world instead."""
        for entry in getattr(self, "click_copies", []):
            with COPY_LOCK:
                entry["gone"] = True
            buf = entry.get("buf")
            if buf is not None and hasattr(buf, "destroy"):
                buf.destroy()
        self.click_copies = []
        self.click_epoch = getattr(self, "click_epoch", 0) + 1

    def make_click_copy(self):
        """Worker thread only, right after a picture is painted and before the next step: copy
        rows 0 to 6 (pu, pv, vu, vv, energy, alive, face) so a click can search the places the
        creatures had in that picture. On a graphics-card world the copy stays on the card, in
        a viewer-owned buffer, and is read back only when a click needs it; on a processor
        world it is a normal array copy. No copies while the creatures or the picture are
        hidden. Each picture has its own entry, and the oldest copy gives up its buffer for the
        new one, never the copy of the picture on screen or one a press or a waiting click holds
        (refs). If all are taken, this picture gets none and a click on it searches the present
        world."""
        if not getattr(self, "creatures", True) or getattr(self, "hidden", False) \
                or getattr(self, "minimized", False) or self.world is None:
            return None
        w, cap = self.world, self.params.capacity
        pool = getattr(self, "click_copies", None)
        if pool is None:
            pool = self.click_copies = []
        entry = dict(buf=None, array=None, cap=cap, refs=0, gone=False)
        if len(pool) >= CLICK_COPIES:
            with COPY_LOCK:                 # the window may be pinning one at this moment
                frame = getattr(self, "shown_frame", None)
                on_screen = frame.info.get("click_copy") if frame is not None else None
                old = next((i for i, e in enumerate(pool) if e["refs"] == 0 and e is not on_screen), None)
                if old is None:
                    return None             # every copy is held by a waiting click or press
                old = pool.pop(old)
                old["gone"] = True          # its picture has no copy from here on
            if old["cap"] == cap:
                entry["buf"], entry["array"] = old["buf"], old["array"]
        pool.append(entry)                  # the oldest comes first
        if getattr(w, "parts_buf", None) is not None and getattr(w, "device", None) is not None:
            if entry.get("buf") is None:
                import wgpu
                entry["buf"] = w.device.create_buffer(
                    size=7 * cap * 4,
                    usage=wgpu.BufferUsage.COPY_DST | wgpu.BufferUsage.COPY_SRC)
            enc = w.device.create_command_encoder()
            enc.copy_buffer_to_buffer(w.parts_buf, 0, entry["buf"], 0, 7 * cap * 4)
            w.device.queue.submit([enc.finish()])   # reads parts_buf; never writes to it
        else:
            P = w.get_parts()
            if entry.get("array") is None or entry["array"].shape != (7, cap):
                entry["array"] = np.empty((7, cap), np.uint32)
            np.copyto(entry["array"], P[:7])
        entry.update(step=int(w.t), epoch=getattr(self, "click_epoch", 0), world=id(w))
        return entry

    def read_click_copy(self, entry):
        """Worker thread only: the copied rows 0 to 6 as an array, or None if the copy is gone
        (freed for a new world or a rewind, or from another world)."""
        if entry is None or entry.get("gone") or entry.get("epoch") != getattr(self, "click_epoch", 0) \
                or self.world is None or entry.get("world") != id(self.world):
            return None
        if entry.get("buf") is not None:
            raw = self.world.device.queue.read_buffer(entry["buf"], 0, 7 * entry["cap"] * 4)
            return np.frombuffer(raw, np.uint32).reshape(7, entry["cap"]).copy()
        if entry.get("array") is not None:
            return entry["array"].copy()
        return None

    def shown_snapshot(self):
        """Window thread: the picture on screen when the mouse button goes down, with the
        camera and sun it is shown with, and its copy pinned so newer pictures cannot
        overwrite it while the button is held or the click waits."""
        frame, cam = getattr(self, "shown_frame", None), getattr(self, "shown_cam", None)
        if frame is None or cam is None:
            return None
        copy = frame.info.get("click_copy")
        with COPY_LOCK:
            if copy is not None and copy["gone"]:
                copy = None                 # written over already: the present world is searched
            if copy is not None:
                copy["refs"] += 1
        return dict(cam, copy=copy, shown_wh=self.shown_wh)

    # ------------------------------------------------------------ following

    def stop_follow(self):
        """Stop following; the camera stays where it is, holding that ground on the sphere."""
        if getattr(self, "follow", False) and getattr(self, "follow_dir", None) is not None \
                and getattr(self, "view", None) == "sphere":
            self.hold_dir = self.follow_dir
        self.follow = False
        self.follow_t = None

    def toggle_follow(self):
        """Key f and the card's follow button: follow the card's creature, or stop. Following
        turns auto-rotate off and stops any flight; with no living card it does nothing."""
        if getattr(self, "follow", False):
            self.stop_follow()
            return False
        card = getattr(self, "card", None)
        if not card or card.get("dead"):
            return False
        self.cancel_fly()
        self.auto_rotate = False
        N, px = self.params.N, self.px
        W, H = frame_size(self.view, N, px)
        centre = picture_direction(self.view, 0.5, 0.5, self.cx, self.cy, self.zoom,
                                   self.yaw, self.pitch, getattr(self, "picture_sun", None),
                                   W, H, N, self.look == "world" and self.quality,
                                   self.crop_box(W, H))
        self.follow_dir = _unit(centre) if centre is not None else _unit(card["dir"])
        self.follow, self.follow_t = True, None
        self.draw_now = True
        return True

    def aim_follow(self, place, sun, now=None):
        """Worker thread only, before painting: aim the camera at the card creature's place in
        the very picture being painted, smoothed by clock time so jitter settles in about
        0.3 seconds. The smoothed direction is never allowed to lag so far behind that the
        creature leaves the picture, however fast the world runs. The map's left/right edge
        is crossed the short way, because the smoothing is over directions on the globe; on
        the net a jump between faces is fine. Death stops following and holds the ground."""
        if not getattr(self, "follow", False):
            return False
        if place is None or place.get("dead") or place.get("dir") is None:
            self.stop_follow()
            return False
        now = time.monotonic() if now is None else float(now)
        target = _unit(place["dir"])
        if getattr(self, "follow_dir", None) is None or getattr(self, "follow_t", None) is None:
            self.follow_dir = target if self.follow_dir is None else self.follow_dir
        else:
            dt = max(0.0, now - self.follow_t)
            alpha = 1.0 - math.exp(-dt / FOLLOW_TAU)
            self.follow_dir = _unit((1.0 - alpha) * self.follow_dir + alpha * target)
        self.follow_t = now
        aim, camera, at = self.follow_dir, None, None
        best_camera, best = self.follow_camera(target, target, sun)
        for t in (0.0, 0.25, 0.5, 0.75):    # the least pull that keeps it near the middle
            aim = _unit((1.0 - t) * self.follow_dir + t * target)
            camera, at = self.follow_camera(aim, target, sun)
            if best is None or (at is not None and abs(at[0] - best[0]) <= 0.25
                                and abs(at[1] - best[1]) <= 0.25):
                break
        else:
            aim, camera = target, best_camera
        self.follow_dir = aim               # set once, at the end: the window reads these too
        if self.view == "sphere":
            self.yaw, self.pitch = camera
            self.hold_dir = aim
        else:
            self.cx, self.cy = camera
        return True

    def follow_camera(self, aim, target, sun):
        """The camera that puts the ground direction aim in the middle, (yaw, pitch) on the sphere
        and else (cx, cy), kept inside the frame, and where target then falls in the picture as
        fractions, or None when it is outside. Changes nothing."""
        W, H = frame_size(self.view, self.params.N, self.px)
        quality = self.look == "world" and self.quality
        yaw, pitch, cx, cy = self.yaw, self.pitch, self.cx, self.cy
        if self.view == "sphere":
            yaw, pitch = sphere_angles(aim, sun)
            pitch = max(-89.0, min(89.0, pitch))
        else:
            half = 0.5 / self.zoom
            whole = direction_picture(self.view, aim, 0.5, 0.5, 1.0, yaw, pitch, sun, W, H, self.params.N)
            if whole is not None:           # None only by rounding, on the very edge of the frame
                cx, cy = (max(half, min(1.0 - half, c)) for c in whole)
        at = direction_picture(self.view, target, cx, cy, self.zoom, yaw, pitch, sun, W, H,
                               self.params.N, quality)
        return ((yaw, pitch) if self.view == "sphere" else (cx, cy)), at

    def click_card(self, fx, fy, shown_wh, shown=None):
        """Window thread: a click at fractions fx, fy of the shown picture. The picture that
        counts is the one on screen when the mouse button went down (shown, from
        shown_snapshot): its camera and sun turn the click into a direction, and its copy of
        rows 0 to 6 is what the worker searches, however far the world and camera have moved
        since. Beside the globe finds nothing and closes the card; hidden creatures (key a)
        mean a click does nothing at all."""
        if not getattr(self, "creatures", True):
            if shown is not None:
                self._unpin_copy(shown.get("copy"))
            return False
        cam = shown or {}
        view = cam.get("view", self.view)
        cx, cy, zoom = cam.get("cx", self.cx), cam.get("cy", self.cy), cam.get("zoom", self.zoom)
        yaw, pitch = cam.get("yaw", self.yaw), cam.get("pitch", self.pitch)
        look_name = cam.get("look", self.look)
        quality = look_name == "world" and cam.get("quality", self.quality)
        shapes = cam.get("shapes", self.shapes)
        N, px = self.params.N, cam.get("px", self.px)
        W, H = frame_size(view, N, px)
        box = cam.get("box", self.crop_box(W, H) if shown is None else None)
        sun = cam.get("sun", getattr(self, "picture_sun", None))
        direction = picture_direction(view, fx, fy, cx, cy, zoom, yaw, pitch, sun, W, H, N,
                                      quality, box)
        if direction is None:
            if shown is not None:
                self._unpin_copy(shown.get("copy"))
            self.close_card()
            return True
        shown_w, shown_h = max(1, shown_wh[0]), max(1, shown_wh[1])
        steps = []
        for dfx, dfy in ((1.0 / shown_w, 0.0), (0.0, 1.0 / shown_h)):
            near = picture_direction(view, fx + dfx, fy + dfy, cx, cy, zoom, yaw, pitch, sun,
                                     W, H, N, quality, box)
            if near is not None:
                steps.append(math.acos(max(-1.0, min(1.0, float(direction @ near)))))
        tol_per_px = max(steps) if steps else 1.0 / shown_w
        sq_px = square_pixels(view, W, H, zoom, px, N, quality) * shown_w / W
        copy = cam.get("copy")
        self.request_card(dict(direction=direction, tol_per_px=tol_per_px, sq_px=sq_px,
                               look_name=look_name, quality=quality, shapes=shapes,
                               copy=copy,
                               camera_dir=sphere_direction(yaw, pitch, sun)
                               if view == "sphere" and sun is not None else None))
        return True

    def card_place(self):
        """Worker thread only: where the card's creature is for the picture being drawn, or None
        with no card open. Only that one creature's face, pu, pv and alive words are read: from
        parts_buf on a graphics-card world, never get_parts; on a processor world, from what
        get_parts gives. A dead creature's place says so, so the ring drops at once."""
        watch = getattr(self, "card_watch", None)
        if watch is None:
            return None
        if watch.get("gen") != getattr(self, "card_gen", 0):
            self.card_watch = None          # left over from a closed card: read nothing
            return None
        w, slot = self.world, int(watch["slot"])
        if w is None:
            return None
        if getattr(w, "parts_buf", None) is not None and getattr(w, "device", None) is not None:
            cap = self.params.capacity
            word = {}
            for row in (gc.ROW_FACE, gc.ROW_PU, gc.ROW_PV, gc.ROW_ALIVE):
                raw = w.device.queue.read_buffer(w.parts_buf, (row * cap + slot) * 4, 4)
                word[row] = int(np.frombuffer(raw, np.uint32)[0])
            face, pu, pv, alive = word[gc.ROW_FACE], word[gc.ROW_PU], word[gc.ROW_PV], word[gc.ROW_ALIVE]
        else:
            P = w.get_parts()
            face, pu, pv, alive = (int(P[gc.ROW_FACE, slot]), int(P[gc.ROW_PU, slot]),
                                   int(P[gc.ROW_PV, slot]), int(P[gc.ROW_ALIVE, slot]))
        if alive != 1:
            return dict(gen=watch["gen"], slot=slot, dead=True, dir=None, step=int(w.t))
        return dict(gen=watch["gen"], slot=slot, dead=False, step=int(w.t),
                    dir=gg.pos_to_dir(face, pu - 0.5, pv - 0.5, self.params.N * 65536))

    def card_ring(self, shown_wh, label_wh, place=None):
        """Where the ring round the card's creature goes in the picture label: (x, y, radius)
        in label pixels, or None while it is dead, on the far side, or outside the picture.
        place is the creature's place handed over with the shown picture, so the ring is never
        drawn from one step on a picture from another. The window draws it over the finished
        picture; the painters never see it."""
        card = getattr(self, "card", None)
        if not card or card.get("dead") or not getattr(self, "creatures", True) \
                or place is None or place.get("dead") or place.get("dir") is None \
                or place.get("gen") != getattr(self, "card_gen", 0) \
                or place.get("slot") != card.get("slot"):
            return None
        N, px = self.params.N, self.px
        W, H = frame_size(self.view, N, px)
        quality = self.look == "world" and self.quality
        at = direction_picture(self.view, place["dir"], self.cx, self.cy, self.zoom,
                               self.yaw, self.pitch, getattr(self, "picture_sun", None),
                               W, H, N, quality, self.crop_box(W, H))
        if at is None:
            return None
        shown_w, shown_h = shown_wh
        sq_px = square_pixels(self.view, W, H, self.zoom, px, N, quality) * shown_w / W
        radius = drawn_radius(card.get("energy", 0), card.get("elo", 0.0), card.get("ehi", 0.0),
                              sq_px, self.look, quality, self.shapes, card.get("way"))
        return ((label_wh[0] - shown_w) / 2 + at[0] * shown_w,
                (label_wh[1] - shown_h) / 2 + at[1] * shown_h,
                max(9.0, radius + 6.0))

    def read_card(self, P, slot, prev=None):
        """Worker thread only: what the world records about one creature, read off the parts P
        and the world's own tables. Changes nothing in the world. prev is the last reading of
        the same card, for telling whether the slot is still the same creature."""
        w, p = self.world, self.params
        slot = int(slot)
        if slot < 0 or slot >= P.shape[1] or P[gc.ROW_ALIVE, slot] != 1:
            return dict(slot=slot, dead=True, dir=None if prev is None else prev.get("dir"),
                        family=None if prev is None else prev.get("family"), step=int(w.t),
                        lines=card_lines(dict(dead=True)))
        direction = gg.pos_to_dir(P[gc.ROW_FACE, slot], float(P[gc.ROW_PU, slot]) - 0.5,
                                  float(P[gc.ROW_PV, slot]) - 0.5, p.N * 65536)
        family = None
        if hasattr(w, "family"):
            fam = int(w.family()[slot])
            family = None if fam == 0xFFFFFFFF else fam
        if prev is not None:
            steps = int(w.t) - int(prev.get("step", w.t))
            moved = math.acos(max(-1.0, min(1.0, float(direction @ _unit(prev["dir"]))))) \
                if prev.get("dir") is not None else 0.0
            if (family is not None and prev.get("family") is not None and family != prev["family"]) \
                    or (steps > 0 and moved > p.vmax * math.sqrt(4.0 / 3.0) * (math.pi / 2.0) / p.N * steps + 1e-12):
                # A square near a face's corner is up to sqrt(4/3) times (pi/2)/N long on the
                # globe, measured diagonally, so full speed there covers that much more angle.
                # The slot is alive again, but it is not the same creature: its family changed,
                # or it is farther away than it could have moved between the two readings.
                return dict(slot=slot, dead=True, dir=prev.get("dir"), family=prev.get("family"),
                            step=int(w.t), lines=card_lines(dict(dead=True)))
        data = dict(slot=slot, dead=False, dir=direction, family=family, step=int(w.t),
                    way=None, diet=None, energy=int(P[gc.ROW_E, slot]), energy_pct=None,
                    brain=None, ties=None)
        if getattr(p, "bp_on", 0) == 1 and p.F == 4:
            data["way"] = int(bp_terrain.ways(P[gc.ROW_A:gc.ROW_A + 4, slot:slot + 1])[0])
        diet = np.asarray(P[gc.ROW_A:gc.ROW_A + p.F, slot], dtype=np.float64)
        if diet.size and diet.sum() > 0:
            names = LOWLAND_FOODS if getattr(p, "bp_on", 0) == 1 and p.F == 4 \
                else [f"food {i + 1}" for i in range(p.F)]
            order = sorted(range(p.F), key=lambda i: (-diet[i], i))
            data["diet"] = [(names[i], 100.0 * diet[i] / diet.sum()) for i in order]
        if getattr(p, "split_q", 0):
            data["energy_pct"] = 100.0 * data["energy"] / p.split_q
        if getattr(p, "brains", 0):
            if getattr(p, "brain_v2", 0):
                brains = getattr(w, "brains", None)
                if brains is not None and hasattr(brains, "get_rows_fast"):
                    try:
                        rows, _ = brains.get_rows_fast([slot])   # one row, not get_sizes' big tables
                        data["brain"] = int(rows[0][brains.L["OFF_H"]])
                    except Exception:
                        data["brain"] = None
            else:
                data["brain"] = int(p.brain_H)
        if getattr(w, "bond_on", False):
            bond = w.bonds()
            alive = np.asarray(P[gc.ROW_ALIVE]) == 1
            direct = {int(j) for j in bond[slot] if int(j) != body_stats.NONE
                      and int(j) != slot and int(j) < alive.size and alive[int(j)]}
            _, size = body_stats.bodies(bond, P[gc.ROW_ALIVE])
            data["ties"] = (len(direct), int(size[slot]))
        le = np.log(1.0 + np.maximum(np.asarray(P[gc.ROW_E][np.asarray(P[gc.ROW_ALIVE]) == 1],
                                               dtype=np.float64), 0.0))
        data["elo"], data["ehi"] = (float(np.percentile(le, 5.0)), float(np.percentile(le, 99.0))) \
            if le.size else (0.0, 0.0)
        data["lines"] = card_lines(data)
        return data

    def run_card_request(self, request):
        """Worker thread only: answer a click, unless it was superseded while looking. The
        search is over the copy of the picture that was on screen when the button went down;
        if that copy is gone, the present world is searched as before. A slot found in the
        copy must still be the same creature now (alive, and not farther away than it could
        have moved since that picture), or the card says it has died."""
        t0 = time.perf_counter()
        try:
            w = self.world
            if w is None:
                if request["gen"] == getattr(self, "card_gen", 0):
                    self.card_watch, self.card_found = None, (request["gen"], None)
                return
            copied = self.read_click_copy(request.get("copy"))
            P = w.get_parts()
            if copied is not None:
                slot = pick_creature(copied, request["direction"], request["tol_per_px"],
                                     request["sq_px"], request["look_name"], self.params.N,
                                     request["quality"], request["shapes"],
                                     request["camera_dir"], None)
                if slot is None:
                    data = None
                else:
                    was = gg.pos_to_dir(copied[gc.ROW_FACE, slot],
                                        float(copied[gc.ROW_PU, slot]) - 0.5,
                                        float(copied[gc.ROW_PV, slot]) - 0.5,
                                        self.params.N * 65536)
                    prev = dict(slot=slot, family=None, dir=was,
                                step=int(request["copy"]["step"]))
                    data = self.read_card(P, slot, prev=prev)
            else:
                ways = bp_terrain.ways(P[gc.ROW_A:gc.ROW_A + 4]) \
                    if getattr(self.params, "bp_on", 0) == 1 and self.params.F == 4 else None
                slot = pick_creature(P, request["direction"], request["tol_per_px"],
                                     request["sq_px"], request["look_name"], self.params.N,
                                     request["quality"], request["shapes"],
                                     request["camera_dir"], ways)
                data = None if slot is None else self.read_card(P, slot)
            if request["gen"] != getattr(self, "card_gen", 0):
                return                      # a newer click or a close came first: drop this answer
            self.card_watch = None if data is None or data["dead"] else dict(
                gen=request["gen"], slot=slot, family=data["family"], dir=data["dir"],
                step=data["step"])
            self.card_found = (request["gen"], data)
            self.next_card_t = time.perf_counter() + max(1.0, 50.0 * (time.perf_counter() - t0))
        finally:
            self._unpin_copy(request.get("copy"))

    def refresh_card(self):
        """Worker thread only: keep an open card with its creature, about once a second and
        slower when a reading is costly, as refresh_readout slows down. No card, no reading."""
        watch = getattr(self, "card_watch", None)
        if watch is not None and watch.get("gen") != getattr(self, "card_gen", 0):
            self.card_watch = None          # left over from a card that closed while it was stored
            return
        if watch is None or getattr(self, "pending_card", None) is not None or self.world is None:
            return
        now = time.perf_counter()
        if now < getattr(self, "next_card_t", 0.0):
            return
        if int(self.world.t) == int(watch["step"]):
            self.next_card_t = now + 0.5    # a paused world: nothing new to read
            return
        t0 = now
        data = self.read_card(self.world.get_parts(), watch["slot"], prev=watch)
        if watch["gen"] != getattr(self, "card_gen", 0):
            return                          # closed or replaced while reading
        if data["dead"]:
            self.card_watch = None          # it has died: the card says so and stops updating
        else:
            self.card_watch = dict(watch, family=data["family"], dir=data["dir"], step=data["step"])
        self.card_found = (watch["gen"], data)
        self.next_card_t = time.perf_counter() + max(1.0, 50.0 * (time.perf_counter() - t0))

    def find_largest_body(self):
        """Worker thread only: (centre, radius, sun) of the largest body as it is now, or None if no body
        has two or more members. It reads the world as read_world does and changes nothing in it."""
        w = self.world
        if w is None or not getattr(w, "bond_on", False):
            return None
        P, bond = w.get_parts(), w.bonds()
        body, size = body_stats.bodies(bond, P[gc.ROW_ALIVE])
        slot = largest_body(body, size)
        if slot is None:
            return None
        members = np.flatnonzero(body == slot)
        dirs = gg.pos_to_dir(P[gc.ROW_FACE][members], P[gc.ROW_PU][members], P[gc.ROW_PV][members],
                             w.p.N * 65536)
        found = body_centre(dirs)
        if found is None:
            return None
        centre, radius = found
        return centre, radius, np.array(gc.sun_vector(w.p, w.t), dtype=np.float64)

    def run_fly_request(self, generation):
        """Worker thread only: answer a click, unless it was cancelled or superseded while looking."""
        found = self.find_largest_body()
        if found is not None and generation == getattr(self, "fly_gen", 0):
            self.fly_found = (generation,) + found

    def alive_now(self):
        """The number alive: the last step's, or for a world that has not run yet the last reading's. None before both."""
        L, seen = self.ledger, self.readings
        if L:
            return int(L["n_alive"])
        try:
            return int(seen[-1]["alive"])
        except IndexError:                  # no reading yet, or the worker threw them away this very moment
            return None

    def top_facts(self):
        """Window thread: what the sentence on top is made from (details.top_line), or None while no world is open."""
        w = self.world
        if w is None:
            return None
        return dict(step=self.step, day_steps=int(w.p.day_steps), paused=self.paused, alive=self.alive_now(), before=self.before)

    def title_facts(self):
        """Window thread: what the window title is made from (details.window_title), or None
        while no world is open. Numbers already to hand only: nothing of the world is read."""
        w = self.world
        if w is None:
            return None
        record = getattr(w, "record", None)
        kind = ((record or {}).get("start") or {}).get("kind") or \
            ("lowlands" if getattr(w, "terrain", None) is not None else "plain")
        return dict(kind=kind, N=w.p.N, seed=w.p.seed, step=self.step,
                    day_steps=int(w.p.day_steps), paused=self.paused, alive=self.alive_now())

    def window_title(self):
        return details.window_title(self.title_facts())

    def details_facts(self, message):
        """Window thread, and only while the Details window is open: what it shows (details.groups). It reads what the
        worker left ready and never the world's tables."""
        w, L, h = self.world, self.ledger, self._headroom
        p = self.params
        return dict(step=self.step, clock=gc.sim_clock(self.step, getattr(w, "p", p)), sun=p.sun_total, N=p.N, capacity=p.capacity,
                    headroom=h[1] if h else None, alive=self.alive_now(),
                    ledger=dict(births=int(L["births"]), deaths=int(L["deaths"]), error=L["error"]) if L else None,   # the error is never rounded
                    paused=self.paused, speed=self.rate_cap, steps_s=self.last_sps,
                    pictures_s=None if self.hidden or self.minimized else self.last_pps, painter=self.painter_name,
                    rewind=self.rewind_reach(), look=self.look, colour=self.colour, hue=self.hue, zoom=self.zoom, dim=self.dim,
                    view=self.view, rotating=self.auto_rotate, message=message)

    def toggle_view(self):
        self.cancel_fly()                   # changing view stops a flight; the held ground is kept for the return
        order = ["net", "map", "sphere"]
        self.view = order[(order.index(self.view) + 1) % len(order)]

    @property
    def dim(self):
        """Ground brightness of the look that is on."""
        return self.dims[self.look]

    @dim.setter
    def dim(self, x):
        self.dims[self.look] = x

    def toggle_look(self):
        """Key w (spec LOOK L11): the world in film colours, or the older data look. CPU worlds have only the data look."""
        self.look = "world" if self.look == "data" and self.look_painter else "data"
        self.draw_now = True

    def toggle_quality(self):
        if self.look_painter:                       # like the world look: only on GPU worlds
            self.quality = not self.quality
        self.draw_now = True

    def toggle_creatures(self):
        if self.look_painter:                       # like the world look: only on GPU worlds
            self.creatures = not self.creatures
        self.draw_now = True

    def cost_text(self):
        """What the Quality switch costs on this PC, as far as it has been seen (spec QUALITY Q7)."""
        return ",  ".join("%s %.0f ms a picture" % (name, self.paint_ms[q]) for q, name in ((True, "on"), (False, "off")) if q in self.paint_ms)

    def colour_to(self, name):
        """Colour by "way" of life or by body "size". Switching to size works
        the sizes out at once for the first picture, however soon after the
        last working-out: they are only let lag while they stay on."""
        self.colour = name
        if name == "size" and self.look_painter is not None:
            self.look_painter.forget_sizes()
        self.draw_now = True

    def toggle_colour(self):
        self.colour_to("size" if self.colour == "way" else "way")

    def turn(self, dx, dy):
        """Drag the sphere by dx, dy screen pixels (spec LOOK L12): it always turns, more slowly the closer you look.
        Dragging stops a flight, and the camera then holds wherever the user leaves it."""
        self.stop_follow()
        self.cancel_fly()
        with self._cam_lock():       # the worker's even turn must not write over this drag
            self.yaw -= dx * 0.3 / self.zoom
            self.pitch = max(-89.0, min(89.0, self.pitch + dy * 0.3 / self.zoom))
        if not getattr(self, "auto_rotate", False):
            self.hold_ground()

    def legend(self):
        """The guide under the picture (spec LOOK L11): (colour or None, text) for what the picture shows now."""
        if self.look == "data":
            return [(None, "symbols (when zoomed in):   " + "   \u00b7   ".join(f"{a} = {b}" for a, b in SYMBOLS))]
        w, lp = self.world, self.look_painter        # read once: the worker drops them while another world opens
        if w is None or lp is None:
            return []
        if not self.creatures:
            rows = [(None, "creatures are hidden (key A shows them)")]
        elif self.colour == "way":
            rows = list(zip(bp_terrain.FILM_COLORS, bp_terrain.FILM_NAMES))
        else:
            rows = [(c, "alone" if n == "alone" else "group of two" if n == "pair" else "group of " + n)
                    for c, n in zip(bond_run.SIZE_COLORS, bond_run.SIZE_NAMES)]
            size_step = getattr(lp, "size_step", None)
            if size_step is not None and size_step != int(w.t):   # worked out about once a second, not every picture
                rows.append((None, "colours show body sizes from step {:,} (they catch up about once a second)".format(size_step)))
            if self.quality and not lp.far:         # the shapes still tell the way of life
                rows.append((None, "shape:  " + "   ".join("%s %s" % (self.sign(n), n) for n in bp_terrain.FILM_NAMES)))
        if self.quality and lp.glassy:              # spec GLASS G4, G9
            if look.brain_units(w.p) != 0:
                rows.append((look.NERVE, "threads: brain size"))
            rows.append((look.GOLD, "flecks: nearly starved, then recovered"))
        if getattr(w, "bond_on", False) and self.creatures:
            if lp.far:
                rows.append((look.BOND, "bonds are not drawn from this far: zoom in"))
            else:
                rows.append((look.BOND, "bond (sharing is off)" if w.bond_shut else "bond: wide = more sharing"))
        if getattr(w, "terrain", None) is not None:
            rows += list(zip(bp_terrain.FILM_LAND["colors"], bp_terrain.FILM_LAND["names"]))
        if getattr(w, "forest", None) is not None and self.forest > 0:
            rows.append((look.FOREST, "forest"))
        if getattr(w.p, "clouds", 0):
            rows.append((look.CLOUD, self.cloud_words(w)))
        if self.creatures and not lp.far:
            rows.append((None, "bigger creature = more energy"))
        low = getattr(w, "terrain", None) is not None and self.lowlands_here(w)
        rows.append((None, "dark ground = night or lowland" if low else "dark ground = night"))
        if self.quality:
            shown = getattr(w, "forest", None) is not None and self.forest > 0
            rows += look.tree_legend(bool(getattr(w.p, "tree_rules", 0)), shown)
        return rows

    def cloud_words(self, w):
        """spec CLOUDS D: the sky of a world, and whether this picture shows it."""
        words = "clouds: " + ("off", "drifting", "frozen")[w.p.clouds]
        return words + ", clouds not shown" if w.p.clouds and not (self.clouds > 0 and self.look == "world") else words

    def lowlands_here(self, w):
        """Has this world any lowlands? Looked up once for each map."""
        if self._low is None or self._low[0] is not w.terrain:
            self._low = (w.terrain, bool((terrain.unpack(w.terrain)[2] == terrain.LOW).any()))
        return self._low[1]

    def key_picture(self, frame):
        """The picture with a strip under it that holds the guide, the day and the step, for a picture that leaves Kinmere."""
        from PIL import ImageDraw, ImageFont
        font, W, pad = ImageFont.load_default(13), frame.width, 8
        w, t = self.world, self.step                 # read once: the worker drops the world while another one opens
        words = list(self.legend())
        if w is not None and hasattr(w, "set_clouds") and not any(text.startswith("clouds:") for _, text in words):
            words.append((None, self.cloud_words(w)))
        words.append((None, "step %s" % format(t, ",") if w is None else "day %.1f, step %s" % (t / w.p.day_steps, format(t, ","))))
        x, y, line, spots = pad, pad, 20, []
        for c, text in words:
            wide = int(font.getlength(text)) + (16 if c is not None else 0) + 16
            if x > pad and x + wide > W:
                x, y = pad, y + line
            spots.append((x, y, c, text))
            x += wide
        out = Image.new("RGB", (W, frame.height + y + line + pad), BG)
        out.paste(frame, (0, 0))
        d = ImageDraw.Draw(out)
        for x, y, c, text in spots:
            y += frame.height
            if c is not None:
                d.ellipse((x, y + 3, x + 10, y + 13), fill=tuple(int(q) for q in c))
                x += 16
            d.text((x, y), text, fill=(200, 200, 200), font=font)
        return out

    def sign(self, text):
        """The sign in front of a name in the guide: in the Quality look, close up, the outline of that creature's body (spec QUALITY Q6)."""
        lp = self.look_painter
        if self.look == "world" and self.quality and lp is not None and not lp.far and text in bp_terrain.FILM_NAMES:
            return "\u25b2\u25cf\u25c6\u25ef\u25a0"[bp_terrain.FILM_NAMES.index(text)]
        return "\u25cf"

    def has_family(self):
        return hasattr(self.world, "family")   # spec CF1 C5: GPU worlds carry family ids (LS1)

    def toggle_hue(self):
        order = ["relative", "absolute", "family"]   # spec CF1 C5
        h = order[(order.index(self.hue) + 1) % 3]
        if h == "family" and not self.has_family():
            h = "relative"
        self.hue = h

    def overflow_banner(self):
        """Spec CF1 G3: exact banner text while the world has overflowed, else empty."""
        t = getattr(self.world, "overflow_at", None)
        if t is None:
            t = self.overflow_cpu
        if t is None:
            return ""
        return ("FIELD OVERFLOW at step %d: numbers after this step are wrong (a value passed 4,294,967,295). "
                "Start a new world." % t)

    def refresh_headroom(self, force=False):
        """Worker thread only (it reads the GPU): re-read world.headroom() at most once a second (spec CF1 G3)."""
        if not hasattr(self.world, "headroom"):
            self._headroom = None
            return
        now = time.monotonic()
        if force or self._headroom is None or now - self._headroom[0] >= 1.0:
            self._headroom = (now, round(self.world.headroom()))

    def headroom_text(self):
        """Spec CF1 G3: 'headroom x<N>' from the last worker reading; empty for worlds without headroom()."""
        h = self._headroom
        return "" if h is None else "headroom x%d" % h[1]

    def toggle_graphs(self):
        self.show_graphs = not self.show_graphs

    def render_frame(self, read=True):
        """Render one frame; gpu uses painter.GpuPainter, cpu uses sg.render. Worker thread only:
        on both painter paths it passes this picture's sun to the camera first, so a flight on
        the sphere, and the ground hold with auto-rotate off, aim with the sun of the picture
        being drawn, not the sun at the click."""
        t0 = time.perf_counter()
        sun = np.array(gc.sun_vector(self.world.p, self.world.t), float)
        n = float(np.linalg.norm(sun))
        if n > 0.0:
            sun = sun / n
        self.picture_sun = sun
        place = self.card_place()           # one reading, before painting: camera and ring alike
        p = self.world.p
        clock = self.sky_clock = getattr(self, "sky_clock", None) or look.SkyClock()     # stand-in viewers of the tests have none
        sky_step = clock.advance(time.monotonic(), self.world.t, paused=self.paused,
                                 key=(id(self.world), getattr(p, "cloud_seed", None), getattr(p, "clouds", 0)))
        if getattr(self, "follow", False):
            self.aim_turn(time.monotonic(), sun)   # no turn while following; keep the baseline fresh
            self.aim_follow(place, sun)
        else:
            self.advance_fly(time.monotonic(), sun, draw=False, paint=True)
        box = None
        cam = dict(view=self.view, cx=self.cx, cy=self.cy, zoom=self.zoom, yaw=self.yaw, pitch=self.pitch,
                   look=self.look, quality=getattr(self, "quality", False),
                   shapes=getattr(self, "shapes", True), px=self.px, sun=sun,
                   step=int(self.world.t))          # read before painting: the window may move the camera meanwhile
        if self.painter_name == "gpu":
            N = self.world.p.N
            px = self.px
            if self.view == "net":
                W, H = 4 * N * px, 3 * N * px
            elif self.view == "map":
                W, H = 4 * N * px, 2 * N * px
            else:  # sphere
                W = H = 3 * N * px
            box = self.crop_box(W, H)
            look_now = self.look                    # read once: the window may switch it while this picture is drawn
            painter_now = self.look_painter if look_now == "world" else self.painter
            if look_now == "world":                 # spec LOOK
                fine = self.quality
                t1 = time.perf_counter()
                arr = self.look_painter.paint(self.view, px, sun, dim=self.dims["world"], yaw=self.yaw, pitch=self.pitch, window=box,
                                              colour=self.colour, forest=self.forest, quality=fine, creatures=self.creatures, clouds=self.clouds, sky_step=sky_step,
                                              read=read)
                took = (time.perf_counter() - t1) * 1000.0
                self.paint_ms[fine] = 0.9 * self.paint_ms.get(fine, took) + 0.1 * took
            else:
                arr = self.painter.paint(self.view, self.px, sun,
                                         dim=self.dims["data"], pct=self.pct,
                                         yaw=self.yaw, pitch=self.pitch,
                                         dots=True, hue=self.hue,
                                         window=box, shapes=self.shapes, read=read)
            frame = (card_face.CardPicture(painter_now, arr[0], arr[1]) if not read
                     else Image.fromarray(arr))
            if box is not None:
                frame.info["windowed"] = True
        else:
            frame = sg.render(self.world, self.view, self.pct, self.px,
                               self.hue, yaw=self.yaw, pitch=self.pitch,
                               dim=self.dim)
        self.last_render_ms = (time.perf_counter() - t0) * 1000.0
        if hasattr(frame, "info"):
            frame.info["card_place"] = place    # handed over together with its picture
            frame.info["sun"] = sun
            frame.info["step"] = int(self.world.t)
            cam["box"] = box if frame.info.get("windowed") else None
            frame.info["cam"] = cam
        return frame

    def tick(self):
        """One round of the worker (spec SPEEDS S3): one step if one is due, then a picture if one is due. Returns the
        picture, or None when none was drawn."""
        now = time.perf_counter()
        stepped, paused = False, self.paused
        if self.rate_cap is not None:               # a new, faster speed counts at once, not after the old waiting time
            self.next_step_t = min(self.next_step_t, now + 1.0 / self.rate_cap)
        if paused:
            self.rate_t0 = None                     # do not count paused time
            self.next_step_t = now
            if not self.was_paused:
                self.draw_now = True
        elif self.rate_cap is None or now >= self.next_step_t:
            if self.rate_cap is not None:
                late = now - self.next_step_t > max(BEHIND, 2.0 / self.rate_cap)
                self.next_step_t = (now if late else self.next_step_t) + 1.0 / self.rate_cap   # exact average, no burst (S6)
            t_step = time.perf_counter()
            ledger = self.world.step()
            took = (time.perf_counter() - t_step) * 1000.0
            self.step_ms = took if not self.step_ms else 0.9 * self.step_ms + 0.1 * took
            self.append_ledger(ledger)
            stepped = True
            self.count_step(time.perf_counter())
        self.was_paused = paused                    # as it was before the step: an overflow pauses the world in it
        if self.hidden or self.minimized:
            self.draw_now, self.pic_t0, self.last_pps = True, None, 0.0
            if getattr(self, "sky_clock", None) is not None:
                self.sky_clock.reset()                  # shown again: the sky takes the world's step at once
            return None
        now = time.perf_counter()
        due = self.picture_due()
        if not (self.draw_now or now >= due or (self.pic_rate is None and (stepped or self.paused))):
            return None
        early = self.draw_now and now < due         # a draw_now picture that comes early keeps pic_t = now
        self.draw_now = False                       # before drawing: a wish that comes in while drawing stays
        # No drift: a picture starting less than half an interval after it was due counts as started on time.
        self.pic_t = due if not early and self.pic_rate is not None \
            and now - due < 0.5 / self.pic_rate else now
        if getattr(self, "picture_way", "plain") == "card":
            frame = self.render_frame(read=False)
        else:
            frame = self.render_frame()     # without arguments: tests put their own here
        frame.info["click_copy"] = self.make_click_copy()   # right after painting, before the next step
        if getattr(self, "picture_way", "plain") == "card" and not self.show_card(frame):
            self.pic_d = time.perf_counter() - now
            took = self.pic_d * 1000.0
            self.picture_ms = took if not self.picture_ms else 0.9 * self.picture_ms + 0.1 * took
            return None                     # that picture is skipped; the world is not paused
        self.pic_d = time.perf_counter() - now
        took = self.pic_d * 1000.0
        self.picture_ms = took if not self.picture_ms else 0.9 * self.picture_ms + 0.1 * took
        self.count_picture(now)
        self.current_frame = frame
        return frame

    def show_card(self, frame):
        """Worker thread only: the card shows the picture itself, right after painting.
        window_ms is the time of show alone. One or two failures skip that picture and
        configure again; three in a row set a flag for loop to change the way for good.
        A failure here never pauses the world. True when the picture was shown."""
        box_w, box_h = self.face_wh
        x, y, shown_w, shown_h = card_face.fit(box_w, box_h, frame.width, frame.height)
        t_show = time.perf_counter()
        try:
            painter = frame.painter()
            ring = self.card_ring((shown_w, shown_h), (box_w, box_h), frame.info.get("card_place"))
            shown = self.card_face.show(painter.world.device, painter.image_buf,
                                        frame.width, frame.height, box_w, box_h, ring=ring)
        except Exception as e:
            self.card_failures = getattr(self, "card_failures", 0) + 1
            if self.card_failures >= 3:
                self.card_error = plain_error(e)
                print("the card could not show its picture:", repr(e), file=sys.stderr, flush=True)
                self.end_card_way()         # first let go of the window, then ask for it to be changed
                self.picture_way = "usual"  # the next picture is read back; loop says which way it goes
                self.card_fallback = True   # Tk is touched by loop only: the worker just sets a flag
            else:
                try:
                    self.card_face.configure_again()
                except Exception:
                    pass
            return False
        self.card_failures = 0
        took = (time.perf_counter() - t_show) * 1000.0
        self.window_ms = took if not self.window_ms else 0.9 * self.window_ms + 0.1 * took
        frame.info["shown_wh"] = shown if shown is not None else (shown_w, shown_h)
        return True

    def picture_due(self):
        """When the next picture may begin (spec SPEEDS S4); never by the clock with 'every step'.
        Keeping about half the time for the world (2 * pic_d) counts only while the world is
        running and behind: full speed, or more than one step interval late. Otherwise a
        picture is due 1 / pic_rate after the last one, however long it took."""
        if self.pic_rate is None:
            return float("inf")
        behind = not self.paused and (self.rate_cap is None
                                      or time.perf_counter() - self.next_step_t > 1.0 / self.rate_cap)
        return self.pic_t + max(1.0 / self.pic_rate, 2.0 * self.pic_d if behind else 0.0)

    def count_step(self, now):
        """spec SPEEDS S8: the real steps per second, from step to step."""
        if self.rate_t0 is None:
            self.rate_t0, self.rate_n = now, 0
            return
        self.rate_n += 1
        dt = now - self.rate_t0
        if dt >= (0.5 if self.rate_cap is None else max(0.5, 5.0 / self.rate_cap)):
            self.last_sps = self.rate_n / dt
            self.SAMPLES.append((time.time(), self.last_sps))
            self.rate_t0, self.rate_n = now, 0

    def count_picture(self, now):
        """spec SPEEDS S8: the real pictures per second, from picture to picture."""
        if self.pic_t0 is None:
            self.pic_t0, self.pic_n = now, 0
            return
        self.pic_n += 1
        if now - self.pic_t0 >= max(0.5, 5.0 / (self.pic_rate or 60)):
            self.last_pps = self.pic_n / (now - self.pic_t0)
            self.pic_t0, self.pic_n = now, 0

    def rest(self):
        """How long the worker may sleep: until the next step or picture, at most 0.05 s so that commands never wait."""
        wait = [0.05]
        if not self.paused:
            wait.append(0.0 if self.rate_cap is None else self.next_step_t - time.perf_counter())
        if not (self.hidden or self.minimized):
            if self.draw_now:
                return 0.0
            wait.append(0.01 if self.pic_rate is None and self.paused else self.picture_due() - time.perf_counter())
        return max(0.0, min(wait))

    def stopped(self, e):
        """spec OPEN O3: pause the world and say why. The same error again and again is said once."""
        text = "STOPPED: " + plain_error(e)
        if text != self.last_error:
            self.last_error = text
            self.status_msg = text
        self.error_t = time.monotonic()
        self.paused = True

    def run_pending(self):
        """Worker thread only: the window's commands, each in its own try (spec OPEN O3), in the order they
        are set."""
        if getattr(self, "pending_shot", None) is not None:
            path, self.pending_shot = self.pending_shot, None
            self.guard(self.save_shot, path)   # key p in the card way, before the next step
        if getattr(self, "pending_fly", False):   # answered on the world it was clicked in; a new world or a rewind after it cancels the flight
            self.pending_fly = False
            self.guard(self.run_fly_request, getattr(self, "fly_gen", 0))
        if getattr(self, "pending_card", None) is not None:
            request, self.pending_card = self.pending_card, None
            self.guard(self.run_card_request, request)
        if self.pending is not None and not getattr(self, "closing", False):
            wish, self.pending = self.pending, None
            p, kind, switches = wish if len(wish) == 3 else (*wish, ())
            close = self.take_close(wish)
            room_limit = self.brain_room(p)    # checked before anything is asked or closed:
            if room_limit is not None and p.capacity > room_limit:   # it never costs the open world
                self.open_failed(
                    "The new world could not be opened.",
                    f"it has room for {p.capacity:,} creatures, and the brain tables "
                    f"hold at most {room_limit:,} places", "NEW WORLD FAILED")
                return
            has = recipe.LOWLANDS if kind == "lowlands" else dict(genes=False, bonds=False)
            verdict, need, room = self.check_room(p, close_first=close, **has)
            if verdict == "after closing":     # spec OPEN O4: a new world may close the old one first
                self.ask("Both worlds do not fit together on this card: the new world needs %s. Close the "
                         "open world first? Everything since its last save is lost." % need_text(need),
                         ("new", wish))
                return
            if verdict == "too big":
                self.open_failed("The new world could not be opened.",
                                 self.too_big_text(need, room).split(": ", 1)[1],
                                 "NEW WORLD FAILED")
                return
            self.status_msg = f"opening a new world of size {p.N}..."
            if self.guard(lambda: self.rebuild(p, close_first=close, kind=kind, switches=switches)):
                self.last_error = ""           # old failure messages are gone
                self.rebuild_error = None
                self.status_msg = (f"new world of size {p.N} is ready and paused; "
                                   "press SPACE to start it")
            else:
                err, small = getattr(self, "open_failure", (None, False))
                err = err or self.last_error.replace("STOPPED: ", "", 1)   # an error outside build(): guard kept it
                if err:
                    self.open_failed("The new world could not be opened.", err,
                                     "NEW WORLD FAILED", small=small)
        if self.pending_save is not None:
            self.saving = path = self.pending_save   # set before pending_save clears: no moment with neither
            self.pending_save = None
            try:
                self.guard(self.save_world, path)
            finally:
                self.saving = None   # after save_world has set its message
        if self.pending_load is not None and not getattr(self, "closing", False):
            path, self.pending_load = self.pending_load, None
            self.guard(self.load_world, path, self.take_close(path))
        if self.pending_rewind and not getattr(self, "closing", False):
            self.pending_rewind = False
            self.guard(self.rewind)
        while self.pending_flips:
            self.guard(self.flip, *self.pending_flips.pop(0))
        if self.pending_history is not None:   # spec OPEN O7: the switch runs here, like the other commands
            on, self.pending_history = self.pending_history, None
            self.guard(self.apply_history, on)

    def save_shot(self, path):
        """Worker thread only: key p in the card way. The current picture read back if
        it still matches, else a fresh one painted and read; then the key strip and
        the save, while paused, hidden or running."""
        if self.world is None:
            self.status_msg = "no world is open, so there is no picture to save"
            return
        frame = self.current_frame
        if frame is not None and hasattr(frame, "matches") and frame.matches():
            picture = frame.image()
        elif frame is not None and not hasattr(frame, "matches"):
            picture = frame
        else:
            picture = self.render_frame()
        self.key_picture(picture).save(path)
        self.status_msg = f"saved {os.path.basename(path)}"

    def guard(self, fn, *a):
        """Worker thread only: one command under a try, so an error never ends the thread (spec OPEN O3)."""
        try:
            return fn(*a)
        except Exception as e:
            self.stopped(e)
            return None

    def worker(self):
        """Background render loop: the GUI thread never calls world methods."""
        try:
            self._worker()
        finally:
            self.end_card_way()             # on its way out, so the window can close

    def _worker(self):
        while self.running:
            self.guard(self.run_pending)
            if self.snaps is not None:
                self.guard(self.snaps.work, 0.004)   # put away a piece of the newest point
            if self.world is None:            # not even a small world could be opened: the message stays, a new try is possible
                time.sleep(0.05)
                continue
            if self.paused and self.last_error and time.monotonic() - self.error_t < 1.0:
                time.sleep(0.05)              # spec OPEN O3: after an error a paused world is drawn once a second at most
                continue
            try:
                if self.step_once:
                    self.step_once = False
                    self.single_step()
                frame = self.tick()
                self.refresh_readout()
                self.refresh_card()
                if frame is not None or not self.paused:
                    self.last_error = ""
                if frame is not None:
                    with self.lock:
                        self.latest = frame
            except Exception as e:            # spec OPEN O3: the picture never dies silently
                self.stopped(e)
            pause = self.rest()
            if pause > 0.0:
                time.sleep(pause)

    # ------------------------------------------------------------ zoom / pan

    def zoom_max(self):
        """spec GLASS G6: the closest zoom grows with the world, so that a creature can always be seen close up."""
        w = self.world
        return 16.0 if w is None else max(16.0, 0.6 * w.p.N)

    def _clamp(self):
        """Keep the view centre so the zoomed box stays inside the frame, and the zoom within its limit (a new world may be smaller)."""
        self.zoom = min(self.zoom, self.zoom_max())
        m = 0.5 / self.zoom
        self.cx = max(m, min(1.0 - m, self.cx))
        self.cy = max(m, min(1.0 - m, self.cy))

    def crop_box(self, W, H):
        """The zoom crop box (x0, y0, x1, y1) in frame pixels, or None at zoom 1."""
        if self.zoom == 1.0:
            return None
        self._clamp()
        cw, ch = W / self.zoom, H / self.zoom
        if self.zoom > 16.0:                       # so close that whole pixels would make the picture jump and stretch
            x0, y0 = self.cx * W - cw / 2, self.cy * H - ch / 2
            return (x0, y0, x0 + cw, y0 + ch)
        x0 = int(self.cx * W - cw / 2)
        y0 = int(self.cy * H - ch / 2)
        return (x0, y0, int(x0 + cw), int(y0 + ch))

    def view_of(self, frame):
        """Crop + scale frame to the current zoom/centre; same size as frame."""
        if frame.info.get("windowed"):
            return frame          # GPU already painted the zoomed area
        box = self.crop_box(*frame.size)
        if box is None:
            return frame
        return frame.crop(box).resize(frame.size, Image.NEAREST)

    def zoom_at(self, factor, fx=None, fy=None):
        """Zoom by factor (clamped to 1..zoom_max). With fx, fy (fraction 0..1 of the
        shown picture) keep the point under the mouse fixed."""
        self.cancel_fly()
        old = self.zoom
        new = max(1.0, min(self.zoom_max(), old * factor))
        if fx is not None and fy is not None and new != old \
                and self.current_frame is not None:
            W, H = self.current_frame.size
            m = 0.5 / old
            cx = max(m, min(1.0 - m, self.cx))
            cy = max(m, min(1.0 - m, self.cy))
            cw0, ch0 = W / old, H / old
            px = cx * W - cw0 / 2 + fx * cw0          # frame point under mouse
            py = cy * H - ch0 / 2 + fy * ch0
            cw1, ch1 = W / new, H / new
            self.cx = (px - fx * cw1 + cw1 / 2) / W   # keep the point under the mouse
            self.cy = (py - fy * ch1 + ch1 / 2) / H
        self.zoom = new
        self._clamp()

    def pan(self, dx, dy):
        """Move the view centre by dx, dy (fractions of the frame), then clamp. Panning (a
        drag, or an arrow key) stops following."""
        self.stop_follow()
        self.cancel_fly()
        self.cx += dx / self.zoom
        self.cy += dy / self.zoom
        self._clamp()

    def reset_view(self):
        self.cancel_fly()
        self.zoom = 1.0
        self.cx = 0.5
        self.cy = 0.5

    def reset_camera(self, sun=None):
        """Key 0: the usual starting view for the sun at that moment, then hold there if
        auto-rotate is off. It stops following."""
        self.stop_follow()
        self.reset_view()
        self.yaw = sg.SPHERE_YAW
        self.pitch = sg.SPHERE_PITCH
        if getattr(self, "auto_rotate", False):
            self.hold_dir = None
        else:
            self.hold_ground(sun)

    def start_fly(self, found, now, sun=None):
        """Begin the flight to a body the worker found, from the camera as it is now. On the sphere
        the flight is over the ground, from the direction in the middle now to the body's centre;
        sun is the sun of the picture being drawn, for working out that starting direction."""
        self.stop_follow()                  # a flight stops following
        centre, radius, found_sun = found
        if sun is None:
            sun = found_sun
        self._clamp()
        start = dict(cx=self.cx, cy=self.cy, zoom=max(1.0, self.zoom), yaw=self.yaw,
                     pitch=max(-89.0, min(89.0, self.pitch)))
        self.fly = dict(start=start, target=fly_target(self.view, centre, radius, self.zoom_max(), sun),
                        view=self.view, t0=float(now), centre=_unit(centre),
                        start_dir=sphere_direction(start["yaw"], start["pitch"], sun))
        if self.view == "sphere":
            self.hold_dir = _unit(centre)   # the spot the flight lands on, held from then on
        self.auto_rotate = False            # else the sphere keeps turning away after the flight lands
        self.draw_now = True
        return True

    def advance_fly(self, now, sun=None, draw=True, paint=False):
        """Move the camera along its flight, or hold its ground in the sphere with auto-rotate
        off. Called by the window loop with the last picture's sun, and by the worker before
        drawing a picture with that picture's sun, so the drawn picture is aimed with its own
        sun all through a flight and while holding, and v.yaw and v.pitch stay correct for the
        picture being shown. True while flying. It works while paused: it only moves the camera
        and asks for a picture. With auto-rotate on, the worker's call (paint=True) aims the
        even turn with this picture's sun; the window's call does not turn the globe."""
        found = getattr(self, "fly_found", None)
        if found is not None:
            self.fly_found = None
            if found[0] == getattr(self, "fly_gen", 0):
                self.start_fly(found[1:], now, sun)
        fly = getattr(self, "fly", None)
        if fly is None:
            if paint:
                self.aim_turn(now, sun)     # the even turn, aimed with this picture's sun
            self.aim_hold(sun)
            return False
        if self.view != fly["view"] or getattr(self, "auto_rotate", False):
            # the view changed under the flight (the menu sets it directly), or auto-rotate was
            # turned back on: the user has the camera
            self.cancel_fly()
            if getattr(self, "auto_rotate", False):
                self.hold_dir = None
            return False
        t = (float(now) - fly["t0"]) / FLY_SECONDS
        cam = fly_step(fly["start"], fly["target"], t, fly["view"])
        self.cx, self.cy, self.zoom = cam["cx"], cam["cy"], cam["zoom"]
        self.yaw, self.pitch = cam["yaw"], cam["pitch"]
        if fly["view"] == "sphere" and sun is not None:
            spot = fly_direction(fly["start_dir"], fly["centre"], fly_ease(t))
            yaw, pitch = sphere_angles(spot, sun)
            self.yaw, self.pitch = yaw, max(-89.0, min(89.0, pitch))
        self._clamp()                       # an edge body as central as the crop allows; never past zoom_max
        if draw:
            self.draw_now = True
        if t >= 1:
            self.fly = None                 # hold_dir already holds the landing spot on the sphere
        return True


# ---------------------------------------------------------------- new world panel values

FOUNDER_STEPS = 1000                        # founder slider positions 0..1000 (Owner OK 12/13: founder slider)
FOUNDER_PICKS = (5, 1000, 25000, 300000)    # quick picks; the user chooses, these are only shortcuts
FOUNDER_HINT = "Few founders: one lineage's story. Many: selection among variety."


def founder_from_slider(pos, cap):
    """Log-scale founder slider: position 0..FOUNDER_STEPS -> start creatures 1..cap (never more than the room)."""
    cap = max(1, int(cap))
    pos = min(max(int(pos), 0), FOUNDER_STEPS)
    n = int(round(10 ** (pos / FOUNDER_STEPS * np.log10(cap)))) if cap > 1 else 1
    return min(max(n, 1), cap)


def slider_from_founder(n, cap):
    """Inverse of founder_from_slider: start creatures -> nearest slider position (clamped to 1..cap)."""
    cap = max(1, int(cap))
    n = min(max(int(n), 1), cap)
    return 0 if cap == 1 else int(round(np.log10(n) / np.log10(cap) * FOUNDER_STEPS))


SMELL_PICKS = (("Off", 0.0), ("Gentle", 0.1), ("Today", 0.5))   # food smell quick picks (Owner toggle 12/13)
SMELL_MAX = 8.0


def smell_text(t, brains=0):
    """One line for the new-world panel: what the food smell setting means. With brains on the brain's push
    REPLACES the smell pull (spec v0.5 D4), so the setting does nothing there (Claude Science 05, checked 12/13)."""
    if brains:
        return f"food smell {t:g}: no effect while brains are on (brains replace the built-in pull)"
    if t == 0:
        return "food smell OFF: no built-in survival instinct (food finding must evolve)"
    return f"food smell {t:g}" + (" (today's default)" if t == 0.5 else "")


def base_params(v, kind):
    """The settings a new world of this kind starts from: the open world's, or when that is of the other kind the usual ones."""
    record = getattr(v.world, "record", None)
    open_kind = ((record or {}).get("start") or {}).get("kind") or ("lowlands" if getattr(v.world, "terrain", None) is not None else "plain")
    if kind == open_kind:
        return v.params
    return recipe.lowlands_params() if kind == "lowlands" else v.first_params


def compass_can(p, gpu=True):
    """Could a new world with these settings start with the compass on? The
    same asking as recipe.switches, before the world exists: the graphics
    card, second-generation brains, no blind walk, sense pairs that pair."""
    if not gpu or not (getattr(p, "brains", 0) and getattr(p, "brain_v2", 0)) \
            or getattr(p, "brain_walk", 0):
        return False
    try:
        senses.check_pairs(p)
    except ValueError:
        return False
    return True


def params_from_text(v, N, start, cap, sun, seed, smell=None, kind="plain", trees=False, clouds_on=None):
    """New-world panel texts -> (GlobeParams, None), or (None, error message). Commas are allowed.
    smell = the food smell (taxis_gain) text; None keeps the current world's value.
    trees = a lowlands world starts with the trees that inherit their shape.
    clouds_on = drifting clouds from the first step, in the settings themselves, so a
    new forest settles under that sky; None keeps the settings as they were."""
    try:
        p = recipe.lowlands_params() if kind == "lowlands" else base_params(v, kind)
        room = int(cap.replace(",", ""))
        room += room % 2                            # a world on the graphics card needs an even number of places
        p = dataclasses.replace(p, N=int(N.replace(",", "")), n0=int(start.replace(",", "")),
                                capacity=room,
                                sun_total=float(sun.replace(",", "")),
                                seed=int(seed.replace(",", "")))
        if smell is not None and kind == "plain":
            t = float(smell.replace(",", ""))
            if not 0.0 <= t <= SMELL_MAX:
                return None, f"food smell must be 0 (off) to {SMELL_MAX:g}"
            p = dataclasses.replace(p, taxis_gain=t)
        if kind == "lowlands" and not (16 <= p.N <= 512 and p.N % 4 == 0):
            return None, "a lowlands planet needs N from 16 to 512, in steps of 4"
    except ValueError:
        return None, "N, start, cap and seed must be whole numbers, sun and food smell numbers"
    except AssertionError:
        return None, "N must be at least 2, start at least 1, cap between start and 16,000,000, sun 0 or more"
    err = v.validate(p)
    if err:
        return None, err
    if trees and kind == "lowlands":
        import tree_ref
        p = dataclasses.replace(p, tree_rules=1)
        try:
            tree_ref.Numbers(p)
        except ValueError as e:
            return None, str(e)
    if clouds_on is not None:
        if clouds_on:
            # the sky a world would get from the World menu switch (recipe.flip):
            # its own seed and strength if it has them, else the world's seed
            p = dataclasses.replace(p, clouds=clouds.DRIFT) if p.cloud_strength16 else \
                dataclasses.replace(p, clouds=clouds.DRIFT, cloud_seed=p.seed,
                                    cloud_strength16=clouds.STRENGTH16)
        else:
            p = dataclasses.replace(p, clouds=clouds.OFF)   # seed and strength stay, for switching on later
    room_limit = v.brain_room(p) if hasattr(v, "brain_room") else None
    if room_limit is not None and p.capacity > room_limit:
        return None, (f"cap is more than {room_limit:,} places, "
                      "the most the brain tables hold")
    return p, None


def need_text(n):
    """spec OPEN O4: the size of a world in plain words, always in GB so both numbers read alike."""
    return "about %.*f GB" % (1 if n >= 1e9 else 2, n / 1e9)


def plain_error(e):
    """An error as one line. The sim's own ValueErrors are plain sentences already; others get their kind in front."""
    return str(e) if type(e) is ValueError else f"{type(e).__name__}: {e}"


def plain_sentence(text):
    """An error as a plain sentence for the user: no "AssertionError:" in front of it."""
    text = str(text).strip()
    for kind in ("AssertionError: ", "ValueError: ", "RuntimeError: ", "MemoryError: "):
        if text.startswith(kind):
            text = text[len(kind):]
            break
    return text[:1].upper() + text[1:] if text else "It could not be opened"


def capped_params(v, q):
    """The settings with the room filled in no more than the brain tables hold, and whether
    it had to be lowered. Plain worlds without brains are not touched."""
    room_limit = v.brain_room(q) if hasattr(v, "brain_room") else None
    if room_limit is None or q.capacity <= room_limit:
        return q, False
    return dataclasses.replace(q, capacity=room_limit), True


def need_line(q, v, kind="plain"):
    """spec OPEN O8: the New world window says the real need from world_bytes, and the free room when it is
    known."""
    need = memory_need.world_bytes(q, **(recipe.LOWLANDS if kind == "lowlands" else {}))
    free, _name = memory_need.card_room(v.device_name())
    line = "graphics memory " + need_text(need)
    if free is not None:
        line += " of %s free" % need_text(free)
    return line


# ---------------------------------------------------------------- gui

def run_gui(v):
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass
    import tkinter as tk
    from tkinter import messagebox   # spec OPEN O4: the question of a tight card as a yes / no box
    if v.root is None:
        v.root = tk.Tk()
        if not v.args.px:
            w, h = v.root.winfo_screenwidth(), v.root.winfo_screenheight()
            v.px = max(1, min((w - 560) // (4 * v.args.N),
                              (h - 200) // (3 * v.args.N)))
    root = v.root
    root.title(v.window_title())
    look_folder = None if getattr(v.args, "menutest", False) else own_folder("saves")   # the self-test remembers nothing
    skin = viewer_style.Skin(root, viewer_style.load(look_folder) if look_folder else viewer_style.MODERN)
    x0, y0, sw, sh = free_screen(root)
    title = 70                                       # title bar and menu come on top of the size asked for
    ww, hh = int(sw * 0.9), min(int(sh * 0.95), sh - title)
    root.minsize(min(800, sw), min(500, sh - title))
    root.geometry(f"{ww}x{hh}+{x0 + (sw - ww) // 2}+{y0 + max(0, sh - title - hh) // 2}")

    keybar = tk.Frame(root, bg=BG)                   # everyday keys as key-caps (spec v0.4.1 D3)
    for shown, what in BAR:
        tk.Label(keybar, text=shown, **CAP).pack(side="left", padx=(12, 4), pady=2)
        tk.Label(keybar, text=what, bg=BG, fg=DIM, font=("TkDefaultFont", 8)).pack(side="left")
    keybar.pack(side="bottom", fill="x")
    legend_lbl = tk.Frame(root, bg=BG, padx=12)      # what the colours mean, and the forest slider (spec LOOK L11)
    legend_lbl.pack(side="bottom", fill="x")
    fbar = tk.Frame(legend_lbl, bg=BG)
    tk.Label(fbar, text="Forests", bg=BG, fg="white", font=("TkDefaultFont", 8)).pack(side="left")
    fvar = tk.IntVar(root, value=round(100 * v.forest))

    def set_forest(x):
        loop.words_due = True
        v.forest = float(x) / 100.0
        v.draw_now = True
    tk.Scale(fbar, from_=0, to=100, orient="horizontal", showvalue=0, length=140, variable=fvar, bg=BG, highlightthickness=0,
             command=set_forest).pack(side="left", padx=(6, 0))
    cbar = tk.Frame(legend_lbl, bg=BG)               # the same for clouds (spec CLOUDS D)
    tk.Label(cbar, text="Clouds", bg=BG, fg="white", font=("TkDefaultFont", 8)).pack(side="left")
    cvar = tk.IntVar(root, value=round(100 * v.clouds))

    def set_clouds(x):
        loop.words_due = True
        v.clouds = float(x) / 100.0
        v.draw_now = True
    tk.Scale(cbar, from_=0, to=100, orient="horizontal", showvalue=0, length=140, variable=cvar, bg=BG, highlightthickness=0,
             command=set_clouds).pack(side="left", padx=(6, 0))
    names = tk.Frame(legend_lbl, bg=BG)
    names.pack(side="left", fill="x")

    small, big = skin.font(8), skin.signs

    def show_legend():
        """Draws the guide again only when it or the window's width changed; the slider is there when forests can be seen."""
        w = v.world
        if w is None:
            return
        rows = [(c, text, v.sign(text)) for c, text in v.legend()]
        bars = ((fbar, v.look == "world" and getattr(w, "forest", None) is not None), (cbar, v.look == "world" and bool(getattr(w.p, "clouds", 0))))
        room = max(300, root.winfo_width() - 24 - sum(bar.winfo_reqwidth() + 12 for bar, there in bars if there))
        if (rows, room) != show_legend.rows:
            show_legend.rows = (rows, room)
            for old in names.winfo_children():
                old.destroy()
            for c, text, sign in sorted(rows, key=lambda r: r[0] is None):      # colours above, plain words below
                wide = small.measure(text) + 14 + (0 if c is None else big.measure(sign) + 6)
                if not names.winfo_children() or (c is None) != plain or used + wide > room:   # a full line goes on in the next one
                    line, plain, used = tk.Frame(names, bg=BG), c is None, 0
                    line.pack(side="top", anchor="w")
                used += wide
                if c is not None:
                    tk.Label(line, text=sign, bg=skin.t["sign_bg"], fg="#%02x%02x%02x" % tuple(int(q) for q in c),
                             font=big).pack(side="left")
                tk.Label(line, text=text, bg=BG, fg=DIM, font=("TkDefaultFont", 8)).pack(side="left", padx=(0, 10))
            skin.forget_gone()
            skin.dress(names)
        for bar, there in bars:
            if there and not bar.winfo_manager():
                bar.pack(side="right", before=names)
            elif not there and bar.winfo_manager():
                bar.pack_forget()
    show_legend.rows = None

    topbar = tk.Frame(root, bg=BG)                   # one plain sentence, and the button of the Details window
    topbar.pack(side="top", fill="x")
    tabs = viewer_style.Tabs(topbar, skin, (("watch", "Watch"), ("study", "Study")), lambda name: set_tab(name))
    tabs.widget.pack(side="left", padx=(12, 4), pady=(6, 0), anchor="s")
    details_btn = tk.Button(topbar, text="Details", command=lambda: act("m"), takefocus=0, bg="#3c3c3c", fg="white",
                            activebackground="#505050", activeforeground="white", bd=1, padx=10, font=("TkDefaultFont", 10))
    details_btn.pack(side="right", padx=12, pady=6)
    top_says = tk.Label(topbar, text="", anchor="w", justify="left", bg=BG, fg="white", font=("TkDefaultFont", 13))
    top_says.pack(side="left", fill="x", expand=True, padx=(12, 0), pady=6)
    notice = tk.Label(root, text="", anchor="w", justify="left", fg="white", padx=12, pady=4,
                      font=("TkDefaultFont", 11))    # "saved", a failed save and the like (packed only while there is one)
    main = tk.Frame(root)
    main.pack(side="top", fill="both", expand=True)
    # The readout is a Text, not a Label, so that one sentence of it can be a link: only the
    # largest-body sentence is underlined, shows a hand and answers a click. The words are unchanged.
    says = tk.Text(root, height=1, wrap="word", bg=BG, fg="white", padx=12, pady=6, relief="flat",
                   borderwidth=0, highlightthickness=0, takefocus=0, cursor="arrow",
                   font=("TkDefaultFont", 11), insertwidth=0, selectbackground=BG,
                   selectforeground="white", inactiveselectbackground=BG)
    says.tag_configure("largest", underline=True)

    def on_largest(e):
        v.request_fly()                     # the worker finds the body; the window only leaves the request
        return "break"

    def on_says_wheel(e):
        v.cancel_fly()                      # the wheel stops a flight; only over the picture does it zoom
        return "break"

    says.tag_bind("largest", "<Button-1>", on_largest)
    says.tag_bind("largest", "<Enter>", lambda e: says.configure(cursor="hand2"))
    says.tag_bind("largest", "<Leave>", lambda e: says.configure(cursor="arrow"))
    says.bind("<MouseWheel>", on_says_wheel)
    says.configure(state="disabled")

    def show_says():
        """The readout above the picture (spec RECIPE B7), without what the sentence on top says already."""
        before, link, after = split_readout(details.rest(v.readout)) if v.show_readout else ("", "", "")
        text = before + link + after
        if text and not says.winfo_manager():
            says.pack(side="top", fill="x", before=main)
        if (text, root.winfo_width()) != show_says.shown:
            changed = text != show_says.shown[0]
            show_says.shown = (text, root.winfo_width())
            if changed:
                says.configure(state="normal")
                says.delete("1.0", "end")
                if before:
                    says.insert("end", before)
                if link:
                    says.insert("end", link, "largest")
                if after:
                    says.insert("end", after)
                says.configure(state="disabled", cursor="arrow")
            if text:
                says.update_idletasks()     # the wrap must settle before the lines can be counted
                try:
                    lines = says.count("1.0", "end-1c", "displaylines")
                except tk.TclError:
                    lines = 0
                if isinstance(lines, tuple):
                    lines = lines[0] if lines else 0
                says.configure(height=max(1, (lines or 0) + 1))
        if not text and says.winfo_manager():
            says.pack_forget()
    show_says.shown = ("", 0)

    def message_now():
        return details.message(saving_text(), v.status_msg, v.rebuild_error)   # the save is read once: it may end at any moment

    def show_top():
        """The sentence on top, and under it the last message. Nothing is touched while nothing changed.
        The window title follows the world too, looked at once a second and set only when it changed,
        so a running world never makes the title bar churn."""
        text, wide = details.top_line(v.top_facts()), root.winfo_width()
        said, bad = message_now()
        now = time.monotonic()
        if now - show_top.title_t >= 1.0:
            show_top.title_t = now
            title = v.window_title()
            if title != show_top.title:
                show_top.title = title
                root.title(title)
        if (said, bad, v.status_n) != show_top.news:
            show_top.news, show_top.since = (said, bad, v.status_n), now
        if details.over(said, bad, now - show_top.since):
            said = ""                       # good news goes by itself; Details keeps it under Latest
        if (text, said, bad, wide) == show_top.shown:
            return
        show_top.shown = (text, said, bad, wide)
        top_says.configure(text=text, wraplength=max(200, wide - details_btn.winfo_reqwidth() - tabs.widget.winfo_reqwidth() - 72))
        if said:
            notice.configure(text=said, bg="#b00000" if bad else "#2f4f3a", wraplength=max(200, wide - 30))
            if not notice.winfo_manager():
                notice.pack(side="top", fill="x", after=topbar)
        elif notice.winfo_manager():
            notice.pack_forget()
    show_top.shown = show_top.news = None
    show_top.since = 0.0
    show_top.title, show_top.title_t = None, 0.0

    details_win = [None]   # the Details window, one at a time; while it is closed none of its text is made
    details_cells = {}     # (group, name) -> the label of its value
    details_names = [None]

    def toggle_details():
        """Key m, the button, View -> Details: open or close it. The world runs on meanwhile."""
        if details_open():
            details_win[0].destroy()
            details_win[0] = None
            return
        top = tk.Toplevel(root, background=BG)
        top.withdraw()                      # shown once it is filled and in its place
        top.title("Details")
        top.transient(root)
        top.resizable(False, False)
        details_win[0], details_names[0] = top, None
        show_details()

    def details_open():
        return details_win[0] is not None and bool(details_win[0].winfo_exists())

    def details_now():
        """The words of every detail. Made only for what shows them: the Details window and the Study tab."""
        return details.groups(v.details_facts(message_now()[0]))

    def show_details(blocks=None):
        """Only while the window is open. Labels are made anew only when the list of names changes."""
        top = details_win[0]
        if blocks is None:
            blocks = details_now()
        names_now = [(group, [name for name, _ in rows]) for group, rows in blocks]
        if names_now != details_names[0]:
            first, details_names[0] = details_names[0] is None, names_now
            details_cells.clear()
            for old in top.winfo_children():
                old.destroy()
            frames = []
            for group, rows in blocks:
                f = tk.Frame(top, bg=BG)
                tk.Label(f, text=group, bg=BG, fg="white", font=("TkDefaultFont", 11, "bold"), anchor="w").grid(
                    row=0, column=0, columnspan=2, sticky="w", padx=14, pady=(8, 2))
                for row, (name, _) in enumerate(rows, 1):
                    tk.Label(f, text=name, bg=BG, fg=DIM, anchor="w").grid(row=row, column=0, sticky="nw", padx=(14, 12), pady=1)
                    cell = tk.Label(f, text="", bg=BG, fg="white", anchor="w", justify="left", wraplength=300)
                    cell.grid(row=row, column=1, sticky="w", padx=(0, 14), pady=1)
                    details_cells[group, name] = cell
                f.grid_columnconfigure(0, minsize=170)
                f.grid_columnconfigure(1, minsize=330)   # so that a changing number never moves the window's edge
                frames.append(f)
            skin.dress(top)
            top.update_idletasks()
            two = sum(f.winfo_reqheight() for f in frames) + 60 > free_screen(root)[3]   # a low screen gets two columns
            for i, f in enumerate(frames):
                col = int(two and i >= 2)
                f.grid(row=i - 2 * col, column=col, sticky="nw", pady=(0, 6))
            top.update_idletasks()
            if first:   # at the right, under the message line, so that "saved" or a failed save stays in sight
                x = root.winfo_rootx() + root.winfo_width() - top.winfo_reqwidth() - 24
                y = root.winfo_rooty() + topbar.winfo_height() + notice.winfo_reqheight() + 12
            else:
                x, y = top.winfo_x(), top.winfo_y()
            left, above, wide, high = free_screen(root)
            mx, my = (root.winfo_rootx() + root.winfo_width() // 2, root.winfo_rooty()) if first else (x + top.winfo_reqwidth() // 2, y)
            if not (left <= mx < left + wide and above <= my < above + high):
                left, above, wide, high = x, y, 9999, 9999      # on another screen: Details stays there
            fit = (max(left, min(x, left + wide - top.winfo_reqwidth())), max(above, min(y, above + high - top.winfo_reqheight() - 40)))
            if first or fit != (x, y):          # 40: the window's own title bar; a window the user moved stays put
                top.geometry("+%d+%d" % fit)
            if first:
                top.deiconify()
        for group, rows in blocks:
            for name, value in rows:
                if details_cells[group, name].cget("text") != value:
                    details_cells[group, name].configure(text=value)
    banner = tk.Label(root, text="", anchor="w", bg="#b00000", fg="white", padx=12, pady=4,
                      font=("TkDefaultFont", 10, "bold"))   # spec CF1 G3 (packed only after an overflow)

    gcanvas = tk.Canvas(main, background="black", highlightthickness=0)
    forced_way = os.environ.get("KINMERE_PICTURE") or None
    if forced_way not in ("card", "fast", "plain"):
        forced_way = None
    if forced_way is None and sys.platform.startswith("win") and v.painter_name == "gpu":
        forced_way = "card"                 # Windows, a card world and the card painter
    face = picture_face.PictureFace(
        main, tk=tk, forced=forced_way,
        on_expose=lambda: setattr(v, "draw_now", True),
        on_fallback=lambda: setattr(v, "status_msg", "fast picture failed; showing it the plain way"))
    pic = face.widget                       # packed, bound, measured, and placed over, as before
    v.picture_way = face.way
    if face.way == "card":
        root.update_idletasks()             # the surface needs its real window before the context
        if sys.platform.startswith("win"):
            window_info = {"window": face.surface.winfo_id()}
        else:
            import ctypes
            libx11 = ctypes.CDLL("libX11.so.6")
            libx11.XOpenDisplay.restype = ctypes.c_void_p
            window_info = {"window": face.surface.winfo_id(), "platform": "x11",
                           "display": libx11.XOpenDisplay(None)}
        v.card_face = card_face.CardFace(window_info)   # constructor here; its methods in the worker
    card_panel = tk.Frame(main, bg=BG, bd=1, relief="solid")   # placed over a corner of the picture; not inside it, or each new picture paints over it
    card_text = tk.Label(card_panel, text="", anchor="nw", justify="left", bg=BG, fg="white",
                         font=("TkDefaultFont", 10), padx=8, pady=6)
    card_text.pack(side="left", anchor="n")
    card_side = tk.Frame(card_panel, bg=BG)
    card_side.pack(side="right", anchor="n")
    tk.Button(card_side, text="x", command=v.close_card, bg=BG, fg="white", bd=0,
              activebackground=BG, activeforeground="white", padx=4).pack(anchor="e")
    follow_btn = tk.Button(card_side, text="follow: off", command=v.toggle_follow, bg=BG,
                           fg="white", bd=0, activebackground=BG, activeforeground="white", padx=4)
    follow_btn.pack(anchor="e")
    card_panel.place_forget()
    study_list = study.DetailsList(main, skin)   # the Study tab's numbers, beside the picture
    fps_panel = tk.Frame(main, bg=BG, bd=0)   # a tight dark plate over the picture's top right corner
    fps_line = tk.Label(fps_panel, text="", anchor="e", justify="right", bg=BG, fg=DIM,
                        font=("TkDefaultFont", 10, "bold"), padx=2, pady=2)
    fps_line.pack(side="top", anchor="e")
    fps_rest = tk.Label(fps_panel, text="", anchor="e", justify="right", bg=BG, fg=DIM,
                        font=("TkDefaultFont", 9), padx=2, pady=2)
    fps_rest.pack(side="top", anchor="e")
    fps_panel.place_forget()
    meter = frame_meter.FrameMeter()        # pictures that reached the screen; the window thread only

    def refresh_graphs():
        study.draw(gcanvas, v, skin)

    def apply_layout(w, h):
        """Graphs right if window is wider than 1.3x height, else below. The Study tab has the Details list at the left."""
        side = "right" if w > 1.3 * h else "bottom"
        gap = skin.t["gap"]
        for widget in (study_list.frame, gcanvas, pic):
            widget.pack_forget()
        if v.tab == "study":
            study_list.size(max(250, min(340, int(w * 0.25))))
            study_list.frame.pack(side="left", fill="y", padx=(0, gap))
        if v.show_graphs:
            if side == "right":
                gcanvas.configure(width=max(1, int(w * 0.28)), height=1)
                gcanvas.pack(side="right", fill="y", padx=(gap, 0))
            else:
                gcanvas.configure(width=1, height=max(1, int(h * 0.30)))
                gcanvas.pack(side="bottom", fill="x", pady=(gap, 0))
        pic.pack(side="top", fill="both", expand=True)

    # Two tabs over one window: Watch is the planet with the sentence on top, Study has the numbers, the readout and the
    # graphs around it. Keys g and t switch the graphs and the readout of the tab that is open; each tab remembers its own.
    shows = {"watch": dict(graphs=False, says=False), "study": dict(graphs=True, says=True)}

    def set_tab(name):
        if name == v.tab:
            return
        shows[v.tab] = dict(graphs=v.show_graphs, says=v.show_readout)
        open_tab(name)
        loop.words_due, v.last_draw = True, 0.0   # words and graphs at once
        if name == "study":
            study_list.show(details_now())
        apply_layout(root.winfo_width(), root.winfo_height())

    def open_tab(name):
        other = shows["study" if name == "watch" else "watch"]
        v.tab, v.show_graphs, v.show_readout, v.also_read = name, shows[name]["graphs"], shows[name]["says"], other["says"]
        tabs.show(name)

    open_tab("watch")
    apply_layout(ww, hh)

    def on_configure(e):
        """The window changed size (the widgets inside it report here too, and are left out): lay it out once it rests."""
        if e.widget is root and (e.width, e.height) != on_configure.size:
            on_configure.size = (e.width, e.height)
            if on_configure.job is not None:
                root.after_cancel(on_configure.job)
            on_configure.job = root.after(150, lambda: apply_layout(*on_configure.size))

    on_configure.size, on_configure.job = None, None
    root.bind("<Configure>", on_configure)

    panel = [None]

    def open_new_world():
        if getattr(v, "closing", False):
            return
        if panel[0] is not None and panel[0].winfo_exists():
            panel[0].lift()
            return
        top = tk.Toplevel(root)
        panel[0] = top
        top.title("New world")
        top.transient(root)
        there = v.args.world == "gpu"
        kind = tk.StringVar(top, value="lowlands" if there else "plain")
        kbox = tk.Frame(top)
        kbox.grid(row=0, column=0, columnspan=2, sticky="w", padx=6, pady=(6, 2))
        p = base_params(v, kind.get())
        fields = [("N (globe size)", p.N), ("start creatures", p.n0),
                  ("cap (most creatures)", p.capacity), ("sun (total sunlight)", f"{p.sun_total:g}"),
                  ("seed", p.seed + 1)]
        ents = []
        for i, (name, val) in enumerate(fields):
            tk.Label(top, text=name, anchor="w").grid(row=i + 1, column=0, sticky="w", padx=6, pady=2)
            ent = tk.Entry(top, width=14)
            ent.insert(0, str(val))
            ent.grid(row=i + 1, column=1, padx=6, pady=2)
            ents.append(ent)
        # founder slider (Owner OK 12/13): log scale 1..cap + quick picks; kept in step with the 'start creatures' box
        fbox = tk.Frame(top)
        fbox.grid(row=6, column=0, columnspan=2, sticky="we", padx=6, pady=(6, 0))
        tk.Label(fbox, text="founders (log scale)", anchor="w").pack(anchor="w")
        syncing = [False]

        def room():
            try:
                return max(1, int(ents[2].get().replace(",", "")))
            except ValueError:
                return max(1, v.params.capacity)

        def put_start(n, from_slider=False):
            syncing[0] = from_slider   # a slider move must not snap the slider back to the rounded count
            ents[1].delete(0, "end")
            ents[1].insert(0, f"{n:,}")
            syncing[0] = False
            update_info()

        fpos = tk.IntVar(top, value=0)

        def on_slide(*_):   # a variable trace runs at once (a Scale command would run later, from the event loop)
            if not syncing[0]:
                put_start(founder_from_slider(fpos.get(), room()), from_slider=True)

        scale = tk.Scale(fbox, from_=0, to=FOUNDER_STEPS, orient="horizontal", showvalue=0, length=280, variable=fpos)
        fpos.trace_add("write", on_slide)
        scale.pack(fill="x")
        picks = tk.Frame(fbox)
        picks.pack(anchor="w")
        pick_btns = []
        for n in FOUNDER_PICKS:
            b = tk.Button(picks, text=f"{n:,}", width=8, command=lambda n=n: (put_start(min(n, room())), sync_slider()))
            b.pack(side="left", padx=2)
            pick_btns.append(b)
        tk.Label(fbox, text=FOUNDER_HINT, anchor="w", fg="gray40").pack(anchor="w")

        def sync_slider(*_):
            if syncing[0]:
                return
            try:
                n = int(ents[1].get().replace(",", ""))
            except ValueError:
                return
            syncing[0] = True
            fpos.set(slider_from_founder(n, room()))
            syncing[0] = False
        v.founder_scale, v.founder_entry, v.founder_room = scale, ents[1], ents[2]   # for the menu self-test
        v.founder_picks = pick_btns
        # food smell toggle (Owner 12/13): the built-in pull toward food = today's only survival instinct
        sbox = tk.Frame(top)
        sbox.grid(row=7, column=0, columnspan=2, sticky="we", padx=6, pady=(6, 0))
        tk.Label(sbox, text="food smell (built-in instinct)", anchor="w").pack(side="left")
        smell_ent = tk.Entry(sbox, width=6)
        smell_ent.insert(0, f"{p.taxis_gain:g}")
        smell_ent.pack(side="left", padx=4)
        smell_btns = []

        def put_smell(t):
            smell_ent.delete(0, "end")
            smell_ent.insert(0, f"{t:g}")
            update_info()
        for label, t in SMELL_PICKS:
            b = tk.Button(sbox, text=label, width=7, command=lambda t=t: put_smell(t))
            b.pack(side="left", padx=2)
            smell_btns.append(b)
        ents.append(smell_ent)   # params_from_text reads it as its 6th text
        v.smell_entry, v.smell_picks = smell_ent, smell_btns   # for the menu self-test
        # A new world starts with these on; untick any of them before Create to start
        # without it. Only this window says so: saved worlds and script worlds are as they were.
        trees = tk.IntVar(top, value=1)
        tbox = tk.Checkbutton(top, text=NEW_TREES, variable=trees, command=lambda: update_info(), anchor="w")
        v.trees_var = trees   # for the menu self-test
        switch_box = tk.Frame(top)
        switch_box.grid(row=8, column=0, columnspan=2, sticky="w", padx=6, pady=(6, 0))
        compass_var = tk.IntVar(top, value=1)
        compass_box = tk.Checkbutton(switch_box, text="Same directions everywhere (east and north)",
                                     variable=compass_var, command=lambda: update_info(), anchor="w")
        compass_box.pack(anchor="w")
        clouds_var = tk.IntVar(top, value=1)
        clouds_box = tk.Checkbutton(switch_box, text="Drifting clouds",
                                    variable=clouds_var, command=lambda: update_info(), anchor="w")
        clouds_box.pack(anchor="w")
        v.compass_var, v.clouds_var = compass_var, clouds_var   # for the menu self-test
        v.compass_box, v.clouds_box = compass_box, clouds_box
        info = tk.Label(top, text="", anchor="w", justify="left")
        info.grid(row=9, column=0, columnspan=2, sticky="w", padx=6)

        def panel_params():
            return params_from_text(v, *[ent.get() for ent in ents], kind=kind.get(), trees=trees.get(),
                                    clouds_on=bool(clouds_var.get()) if there else None)

        def update_info(*_):
            q, err = panel_params()
            # A choice this kind of world cannot have is greyed, never silently dropped:
            # the compass needs second-generation brains, drifting clouds the graphics card.
            compass_box.configure(state="normal" if not err and compass_can(q, there) else "disabled")
            clouds_box.configure(state="normal" if there else "disabled")
            hint = ""
            if not err and lowered[0]:
                hint = ("\nroom lowered to {:,} places: the brain tables hold at most "
                        "that many".format(q.capacity))
            info.configure(text=err if err else need_line(q, v, kind.get()) + hint + "\n" + (LOWLANDS_HINT + (TREES_HINT % q.tree_settle if q.tree_rules else "") if kind.get() == "lowlands" else
                                                                           smell_text(q.taxis_gain, q.brains)),
                           fg="red" if err else "black")

        def create(*_):
            if getattr(v, "closing", False):        # the window only waits for a save now
                return "break"
            rescale()                               # Return pressed while still in the N box
            q, err = panel_params()
            if err:
                update_info()
                return "break"
            switches = ("compass",) if compass_var.get() and compass_can(q, there) else ()
            v.request_new_world(q, kind.get(), switches)
            top.destroy()
            return "break"

        filled = [p.N]
        lowered = [False]                  # the room filled in had to come down to the brain limit

        def fill(q):
            filled[0] = q.N
            q, lowered[0] = capped_params(v, q)
            for ent, text in zip(ents, (q.N, q.n0, q.capacity, f"{q.sun_total:g}", ents[4].get())):
                ent.delete(0, "end")
                ent.insert(0, str(text))
            update_info()

        def show_row():
            """Food smell is for plain worlds, the new trees are for lowlands: they share one row."""
            plain = kind.get() == "plain"
            (sbox.grid if plain else sbox.grid_remove)()
            if plain:
                tbox.grid_remove()
            else:
                tbox.grid(row=7, column=0, columnspan=2, sticky="w", padx=6, pady=(6, 0))

        def set_kind():
            """The boxes take on what fits this kind; food smell is a part of plain worlds only."""
            q = base_params(v, kind.get())
            smell_ent.delete(0, "end")
            smell_ent.insert(0, f"{q.taxis_gain:g}")
            fill(q)
            show_row()

        def rescale(*_):
            """A lowlands planet of another size: the same sunlight, founders and room per square. Only when N itself was
            changed, so that numbers typed into the other boxes stay."""
            try:
                n = int(ents[0].get().replace(",", ""))
            except ValueError:
                return
            if kind.get() == "lowlands" and 16 <= n <= 512 and n % 4 == 0 and n != filled[0]:
                fill(recipe.lowlands_params(n))
        ents[0].bind("<FocusOut>", rescale)
        for name, text in (("lowlands", "Lowlands with bonds"), ("plain", "Plain world")):
            tk.Radiobutton(kbox, text=text, variable=kind, value=name, command=set_kind,
                           state="normal" if there or name == "plain" else "disabled").pack(side="left")
        v.kind_var, v.set_kind, v.rescale = kind, set_kind, rescale   # for the menu self-test

        def cancel(*_):
            top.destroy()
            return "break"

        for ent in ents:
            ent.bind("<KeyRelease>", update_info)
        for k in (1, 2):   # start / cap text -> slider on ANY change (typed, pasted or set by code)
            tv = tk.StringVar(top, value=ents[k].get())
            ents[k].configure(textvariable=tv)
            tv.trace_add("write", sync_slider)
            ents[k]._kin_var = tv
        btns = tk.Frame(top)
        btns.grid(row=10, column=0, columnspan=2, pady=6)
        tk.Button(btns, text="Create", width=10, command=create).pack(side="left", padx=4)
        tk.Button(btns, text="Cancel", width=10, command=cancel).pack(side="left", padx=4)
        top.bind("<Return>", create)
        top.bind("<Escape>", cancel)
        show_row()
        update_info()
        sync_slider()
        ents[0].focus_set()

    def close_now():
        if not v.running:                   # a second click while the first one waits below
            return
        v.running = False
        worker_thread = getattr(v, "worker_thread", None)
        if worker_thread is not None:
            end = time.monotonic() + 0.5    # wait at most 0.5 s; it releases the card on its way out
            while worker_thread.is_alive() and time.monotonic() < end:
                root.update()               # showing a picture may need the window thread
                time.sleep(0.005)
        root.destroy()

    def on_close():
        if not v.running:
            return
        worker_thread = getattr(v, "worker_thread", None)
        alive = worker_thread is not None and worker_thread.is_alive()
        choice = close_choice(v.pending_save, getattr(v, "saving", None), alive,
                              getattr(v, "closing", False), getattr(v, "save_failed", False))
        if choice == "close":
            close_now()
            return
        if choice == "stay":                # the save failed: stay open, the error box is loop's to show
            v.closing = False
            return
        if not v.closing:                   # first ask: wait for the save, loop looks each time round
            v.closing = True                # saving_text() says so in the message line
            loop.words_due = True
            return
        if getattr(v, "close_box_open", False):
            return                          # never two boxes at a time
        v.close_box_open = True
        try:
            yes = messagebox.askyesno(
                "Kinmere",
                "A world is still being saved. Close anyway? "
                "This save will be lost; older saves stay.", parent=root)
        finally:
            v.close_box_open = False
        worker_thread = getattr(v, "worker_thread", None)
        alive = worker_thread is not None and worker_thread.is_alive()
        choice = close_choice(v.pending_save, getattr(v, "saving", None), alive,
                              v.closing, getattr(v, "save_failed", False),
                              asked_again=True, answer=yes)
        if choice == "close":
            close_now()                     # yes, or the save ended while the box was open
        elif choice == "stay":
            v.closing = False
        # "wait": No, and the save still runs; loop goes on looking

    def on_wheel(e):
        loop.words_due = True               # the words at once after a click
        v.cancel_fly()                      # the wheel stops a flight and the user has the camera
        sw, sh = v.shown_wh
        lw = pic.winfo_width() or 1
        lh = pic.winfo_height() or 1
        fx = (e.x - (lw - sw) / 2) / sw
        fy = (e.y - (lh - sh) / 2) / sh
        fx = max(0.0, min(1.0, fx))
        fy = max(0.0, min(1.0, fy))
        if getattr(v, "follow", False):
            fx, fy = 0.5, 0.5               # the wheel zooms around the creature, and keeps following
        if e.delta > 0:
            v.zoom_at(1.25, fx, fy)
        elif e.delta < 0:
            v.zoom_at(0.8, fx, fy)

    press = [0, 0]                          # two items only: --menutest sets press[:] = [0, 0]
    dragging = [False]                      # whether the press has become a drag
    press_shown = [None]                    # the picture on screen when the button went down

    def on_press(e):
        loop.words_due = True
        v.cancel_fly()                      # grabbing the picture stops a flight
        press[0], press[1], dragging[0] = e.x, e.y, False
        if press_shown[0] is not None and press_shown[0][0] is not None:
            v._unpin_copy(press_shown[0][0].get("copy"))
        press_shown[0] = v.shown_snapshot()   # that picture counts, however late the release
        sw, sh = v.shown_wh
        lw, lh = pic.winfo_width() or 1, pic.winfo_height() or 1
        press_shown[0] = (press_shown[0], (e.x - (lw - sw) / 2) / sw,
                          (e.y - (lh - sh) / 2) / sh, v.shown_wh)
        if not getattr(v, "follow", False):
            v.set_auto_rotate(False)        # and holds the ground wherever the user leaves it

    def on_drag(e):
        if not dragging[0] and is_click(e.x - press[0], e.y - press[1]):
            return                          # not yet a drag: it may still be a click
        if not dragging[0] and press_shown[0] is not None and press_shown[0][0] is not None:
            v._unpin_copy(press_shown[0][0].get("copy"))
            press_shown[0] = None
        v.stop_follow()                     # a drag stops following
        v.cancel_fly()                      # dragging stops a flight and the user has the camera
        dx, dy = e.x - press[0], e.y - press[1]
        press[0], press[1], dragging[0] = e.x, e.y, True
        if v.view == "sphere":
            v.turn(dx, dy)
            return
        sw, sh = v.shown_wh
        v.pan(-dx / sw, -dy / sh)

    def on_release(e):
        if dragging[0] or not is_click(e.x - press[0], e.y - press[1]):
            return                          # it was a drag, exactly as now
        shown, fx, fy, shown_wh = press_shown[0] or (None, None, None, v.shown_wh)
        press_shown[0] = None
        if fx is None:
            sw, sh = v.shown_wh
            lw, lh = pic.winfo_width() or 1, pic.winfo_height() or 1
            fx, fy = (e.x - (lw - sw) / 2) / sw, (e.y - (lh - sh) / 2) / sh
        if 0.0 <= fx <= 1.0 and 0.0 <= fy <= 1.0:
            v.click_card(fx, fy, shown_wh, shown)
        elif shown is not None:
            v._unpin_copy(shown.get("copy"))

    face.bind("<MouseWheel>", on_wheel)   # kept by the face, so a fall back to plain keeps it
    face.bind("<ButtonPress-1>", on_press)   # kept by the face, so a fall back to plain keeps it
    face.bind("<B1-Motion>", on_drag)   # kept by the face, so a fall back to plain keeps it
    face.bind("<ButtonRelease-1>", on_release)   # kept by the face, so a fall back to plain keeps it

    v.last_draw = time.monotonic()

    def saving_text():
        """The message line while a save waits or runs, whatever else would write there."""
        path = v.pending_save or getattr(v, "saving", None)   # in this order: the worker sets saving before it clears the other
        if not path:
            return ""
        text = f"saving {os.path.basename(path)}..."
        if getattr(v, "closing", False):
            text += " Kinmere closes when it is done"
        return text

    def one_box(box, *a, **k):
        """A box of loop's, marked as open: loop goes on inside a box, and must neither open another nor close the window."""
        v.close_box_open = True
        try:
            return box(*a, **k)
        finally:
            v.close_box_open = False

    def loop():
        now_r = time.monotonic()
        if getattr(v, "closing", False) and v.running and not getattr(v, "close_box_open", False):
            worker_thread = getattr(v, "worker_thread", None)
            alive = worker_thread is not None and worker_thread.is_alive()
            choice = close_choice(v.pending_save, getattr(v, "saving", None), alive,
                                  True, getattr(v, "save_failed", False))
            if choice == "close":
                close_now()                 # the save is done: close as today, by the same code
                return
            if choice == "stay":            # the save failed: stay open; the error box shows below
                v.closing = False
                loop.words_due = True
        flying = v.advance_fly(now_r, v.picture_sun)   # a click on the largest-body sentence, landing in about a second
        # the globe's even turn is aimed by the worker where a picture is painted, not here
        v.take_card()                       # the worker's answer to a click, or a card update
        with v.lock:
            frame = v.latest
        v.minimized = root.state() == "iconic"
        if v.rebuilds != loop.rebuilds:     # another world opened: its first pictures are no stall
            loop.rebuilds = v.rebuilds
            meter.reset()
        if v.hidden or v.minimized:         # no picture is shown: no panel, and the count starts again
            meter.reset()
        if v.card_fallback:                 # three card failures in a row: the usual way for good
            v.card_fallback = False
            face.to_usual()
            v.picture_way = face.way
            v.status_msg = "the card could not show its picture; showing it the usual way (%s)" % v.card_error
            v.draw_now = True
        lw = max(pic.winfo_width(), 1)
        lh = max(pic.winfo_height(), 1)
        v.face_wh = (lw, lh)                # the box the worker shows the next picture in
        card = v.card
        card_key = None if not card else (card.get("slot"), card.get("dead"), card.get("step"),
                                          None if card.get("dir") is None else tuple(card["dir"]))
        shape = (v.hidden, lw, lh, v.zoom, v.cx, v.cy, v.view, v.look, v.quality,
                 v.shapes, v.creatures, card_key)
        shape_same = shape == loop.shape    # compared before loop.frame is overwritten below
        drawn = new_picture = False
        if v.hidden:
            if not shape_same:
                face.words("Picture hidden. The world runs on.")
                drawn = True
        elif face.way == "card":
            # The worker already showed it: no view_of, no resize, no PIL, no face.show.
            # loop may use only .size and .info of the picture.
            if frame is not None and frame is not loop.frame:
                drawn = new_picture = True
                loop.frame = frame
                face.hide_words()
                v.shown_wh = frame.info.get("shown_wh") or v.shown_wh
                v.shown_frame = frame
                if frame.info.get("windowed") and frame.info.get("cam"):
                    v.shown_cam = frame.info["cam"]
                else:
                    v.shown_cam = dict(frame.info.get("cam") or {}, cx=v.cx, cy=v.cy, zoom=v.zoom,
                                       box=v.crop_box(*frame.size))
                if not v.minimized:
                    meter.shown(time.perf_counter())
            elif not shape_same:
                # Zoom, size, camera or card changed without a new picture: paint again,
                # once per change, instead of drawing the old picture here.
                v.draw_now = True
                drawn = True
        elif frame is not None and not hasattr(frame, "matches") \
                and (frame is not loop.frame or not shape_same):   # a picture left on the card can't be drawn here; spec SPEEDS S10: only when new
            drawn = True
            new_picture = frame is not loop.frame   # the same frame again (zoom, resize, card) is no new picture
            loop.frame = frame
            t_win = time.perf_counter()
            shown = v.view_of(frame)
            fw, fh = shown.size
            sc = min(lw / fw, lh / fh)
            want = (max(1, int(fw * sc)), max(1, int(fh * sc)))
            if want != shown.size:          # no resize when the picture already has the right size
                shown = shown.resize(want, Image.NEAREST)
            v.shown_wh = (shown.width, shown.height)
            v.shown_frame = frame           # the picture on screen, for a click's press
            if frame.info.get("windowed") and frame.info.get("cam"):
                v.shown_cam = frame.info["cam"]   # painted with that camera already
            else:
                # painted whole, then cropped here with the centre and zoom of this moment
                v.shown_cam = dict(frame.info.get("cam") or {}, cx=v.cx, cy=v.cy, zoom=v.zoom,
                                   box=v.crop_box(*frame.size))
            ring = v.card_ring(v.shown_wh, (lw, lh), frame.info.get("card_place"))
            if ring is not None:
                if shown is frame:
                    shown = shown.copy()    # the ring is drawn over the picture, never into the frame
                from PIL import ImageDraw
                x, y, r = ring[0] - (lw - shown.width) / 2, ring[1] - (lh - shown.height) / 2, ring[2]
                pen = ImageDraw.Draw(shown)       # cyan between black edges: bonds and rims are white already
                for grow, colour, width in ((2, "black", 6), (0, "#00e5ff", 2)):
                    pen.ellipse((x - r - grow, y - r - grow, x + r + grow, y + r + grow), outline=colour, width=width)
            face.show(shown)
            if new_picture and not v.minimized:   # a picture that was not on screen before is there now
                took = (time.perf_counter() - t_win) * 1000.0
                v.window_ms = took if not v.window_ms else 0.9 * v.window_ms + 0.1 * took
                meter.shown(time.perf_counter())
        loop.shape = shape
        words_due = loop.words_due or now_r - loop.words_t >= 0.1   # the words at most 10 times a second
        graphs_due = v.show_graphs and now_r - v.last_draw >= 0.5
        if not drawn and shape_same and not words_due and not graphs_due:
            # no new picture and the shape is the same: this look costs next to nothing
            root.after(max(1, int(LOOP_MS - (time.monotonic() - now_r) * 1000.0)), loop)
            return
        if v.fps_mode != "off" and not v.hidden and not v.minimized and frame is not None:
            fps_panel.place(in_=pic, anchor="ne",
                            x=max(0, (lw + v.shown_wh[0]) // 2 - 6),
                            y=max(0, (lh - v.shown_wh[1]) // 2 + 6))
            fps_panel.lift()
        else:
            fps_panel.place_forget()
        if v.card and not v.hidden:
            text = "\n".join(v.card.get("lines") or [])
            if card_text.cget("text") != text:
                card_text.configure(text=text)
            follow_text = "follow: on" if getattr(v, "follow", False) else "follow: off"
            if follow_btn.cget("text") != follow_text:
                follow_btn.configure(text=follow_text)
            card_panel.place(in_=pic, x=max(0, (lw - v.shown_wh[0]) // 2 + 8),
                             y=max(0, (lh - v.shown_wh[1]) // 2 + 8))
            card_panel.lift()
        else:
            card_panel.place_forget()
        if graphs_due and not new_picture:  # graphs every 0.5 s, never in a new picture's round
            v.last_draw = now_r
            refresh_graphs()
        if words_due:
            loop.words_t, loop.words_due = now_r, False
            if v.fps_mode != "off" and not v.hidden and not v.minimized and frame is not None:
                now_f = time.perf_counter()
                fps_now = meter.fps(now_f)
                lines = frame_meter.words(fps_now, v.pic_rate, meter.slowest(now_f), v.step_ms,
                                          v.picture_ms, v.window_ms, v.paused, steps_s=v.last_sps)
                shown_text = (v.fps_mode, lines[0],
                              "\n".join(lines[1:]) if v.fps_mode == "details" else "",
                              frame_meter.colour(fps_now, v.pic_rate))
                if shown_text != loop.fps_text:   # and only if it differs
                    loop.fps_text = shown_text
                    fps_line.configure(text=shown_text[1], fg=shown_text[3])
                    fps_rest.configure(text=shown_text[2])
                    if v.fps_mode == "details":
                        if not fps_rest.winfo_manager():
                            fps_rest.pack(side="top", anchor="e")
                    elif fps_rest.winfo_manager():
                        fps_rest.pack_forget()
            show_top()
            if details_open() or v.tab == "study":   # a closed window, and a tab that isn't open, cost this one look
                blocks = details_now()               # made once, however many places show it
                if details_open():
                    show_details(blocks)
                if v.tab == "study":
                    study_list.show(blocks)
            free = not getattr(v, "close_box_open", False)   # never two boxes at a time
            q = v.question if free else None       # spec OPEN O4: a yes / no box, asked once per question
            if q:
                yes = one_box(messagebox.askyesno, "Kinmere", q.get("text", ""), parent=root)
                v.answer(yes)
            box = getattr(v, "error_box", None) if free else None   # a failure, shown once per failure, from here
            if box:
                v.error_box = None
                one_box(messagebox.showerror, "Kinmere", box.get("text", ""), parent=root)
            btxt = v.overflow_banner()          # spec CF1 G3: red banner while the world has overflowed
            if btxt:
                if banner.cget("text") != btxt:
                    banner.configure(text=btxt)
                if not banner.winfo_manager():
                    banner.pack(side="top", fill="x", before=main)
            elif banner.winfo_manager():
                banner.pack_forget()
            show_legend()
            show_says()                         # the menus are not touched here: Windows rebuilds an open menu that changes, and it flashes
        spent = (time.monotonic() - now_r) * 1000.0      # the work above counts as waiting, else every second picture is never shown
        root.after(max(1, int(LOOP_MS - spent)), loop)

    loop.shape = loop.frame = None
    loop.rebuilds, loop.fps_text = v.rebuilds, None
    loop.words_t, loop.words_due = 0.0, True   # the words are due at once, then at most 10 times a second

    def on_key(e):
        where = e.widget.winfo_toplevel()
        if where is not root and where is not details_win[0]:
            return
        loop.words_due = True               # the words at once after a key
        if e.keysym == "Escape":
            if where is details_win[0]:
                toggle_details()
            elif v.card or v.pending_card is not None:
                v.close_card()              # Escape closes the card, then Details; without either it still quits
            elif details_open():
                toggle_details()
            else:
                on_close()
            return
        do_key(e.char.lower() if e.char else e.keysym)      # Caps Lock and Shift change nothing

    def do_key(k):
        """One action per key; the menu bar calls this too (spec v0.3E D6)."""
        if k == " ":
            v.paused = not v.paused
        elif k in ("+", "="):
            v.faster()
        elif k == "-":
            v.slower()
        elif k == "s":
            if v.paused:
                v.step_once = True
        elif k == "v":
            v.toggle_view()
        elif k == "h":
            v.toggle_hue()
        elif k == "g":
            v.toggle_graphs()
            apply_layout(root.winfo_width(), root.winfo_height())
        elif k == "p":
            folder = own_folder("snapshots")
            path = os.path.join(folder, f"viewer_{v.step}.png")
            if face.way == "card":
                v.pending_shot = path       # done by the worker, before the next step
            elif v.current_frame is not None:   # none for a moment after another world opened
                v.key_picture(v.current_frame).save(path)
        elif k in ("]", "PageUp", "Prior"):
            v.zoom_at(1.25)
        elif k in ("[", "PageDown", "Next"):
            v.zoom_at(0.8)
        elif k == "Left":
            v.pan(-0.1, 0.0)
        elif k == "Right":
            v.pan(0.1, 0.0)
        elif k == "Up":
            v.pan(0.0, -0.1)
        elif k == "Down":
            v.pan(0.0, 0.1)
        elif k == "0":
            v.reset_camera()
        elif k == "r":
            v.set_auto_rotate(not v.auto_rotate)
        elif k == "f":
            v.toggle_follow()
        elif k == "d":
            v.dim = {1.0: 0.5, 0.5: 0.25, 0.25: 1.0}[v.dim]
        elif k == "w":
            v.toggle_look()
        elif k == "l":
            v.toggle_quality()
        elif k == "a":
            v.toggle_creatures()
        elif k == "x":
            v.toggle_colour()
        elif k == "c":
            v.shapes = not v.shapes
        elif k == "t":
            v.show_readout = not v.show_readout
            v.next_reading = 0.0
        elif k == "k":
            v.hidden = not v.hidden
        elif k == "i":
            v.fps_mode = {"small": "details", "details": "off", "off": "small"}[v.fps_mode]
        elif k == "m":
            toggle_details()
        elif k == "n":
            open_new_world()
            if panel[0] is not None and panel[0].winfo_exists():
                skin.follow(panel[0])
        elif k == "b":
            if not getattr(v, "closing", False):
                v.pending_rewind = True
        elif k == "F1":
            open_controls()
        elif k == "Escape" and (v.card or v.pending_card is not None):
            v.close_card()
        elif k in ("q", "Escape"):
            on_close()

    # ---- save / open (spec v0.4 D2)
    def saves_dir(saving):
        """Where the Save and Open windows start: this PC's own choice (saves_folder.py), else the saves folder.
        None when that choice can't be reached and the user doesn't want the saves folder either."""
        def ask(want, old):
            return messagebox.askyesno("Kinmere", f"Your folder for worlds can't be reached:\n{want}\n\n"
                                       f"Is its drive connected?\n\n{'Save in' if saving else 'Open from'} this folder instead?\n{old}", parent=root)
        return saves_folder.pick(lambda: own_folder("saves"), ask, saving=saving)

    def save_dialog():
        if getattr(v, "closing", False):
            return
        from tkinter import filedialog
        folder = saves_dir(saving=True)
        if folder is None:
            v.status_msg = "not saved: the folder for worlds can't be reached"
            return
        p = v.params
        path = filedialog.asksaveasfilename(
            parent=root, initialdir=folder, defaultextension=".kin",
            initialfile=f"world_N{p.N}_seed{p.seed}_step{v.step}.kin",
            filetypes=[("Kinmere world", "*.kin")])
        if path and not v.closing:
            v.save_failed = False
            v.status_msg = f"saving {os.path.basename(path)}..."
            v.pending_save = path

    def open_dialog(folder=None):
        if getattr(v, "closing", False):
            return
        from tkinter import filedialog
        folder = folder or saves_dir(saving=False)
        if folder is None:
            return
        path = filedialog.askopenfilename(   # spec OPEN O6: .kin and .npz together
            parent=root, initialdir=folder,
            filetypes=[("Kinmere worlds", "*.kin *.npz"), ("All files", "*.*")])
        if path and not v.closing:
            v.status_msg = "loading..."
            v.pending_load = path

    root.bind_all("<Control-s>", lambda e: save_dialog())
    root.bind_all("<Control-o>", lambda e: open_dialog())

    # ---- menu bar (spec v0.3E D6): every item does the same as its key
    menubar = tk.Menu(root)
    mvars = {"paused": tk.BooleanVar(), "speed": tk.IntVar(), "view": tk.StringVar(),
             "shapes": tk.BooleanVar(), "graphs": tk.BooleanVar(), "rotate": tk.BooleanVar(),
             "hue": tk.StringVar(), "dim": tk.DoubleVar(), "bars": tk.BooleanVar(value=True),
             "quality": tk.BooleanVar(), "bare": tk.BooleanVar(), "look": tk.StringVar(), "colour": tk.StringVar(), "forest": tk.IntVar(), "clouds": tk.IntVar(),
             "readout": tk.BooleanVar(), "hidden": tk.BooleanVar(), "pictures": tk.IntVar(), "fps": tk.StringVar(),
             "rewind": tk.BooleanVar(), "details": tk.BooleanVar(), "tab": tk.StringVar(), "old": tk.BooleanVar()}   # spec OPEN O7: the Keep rewind history check mark

    def sync_switches():
        """The World menu (spec RECIPE B4, B6): one line per switch of the open world, made anew when the list changes."""
        w = v.world
        if w is None:
            return
        rows = [(s["key"], s["name"]) for s in recipe.switches(w)]
        about = recipe.words(getattr(w, "record", None))
        if (rows, about) != sync_switches.shown:
            sync_switches.shown = (rows, about)
            world_menu.delete(0, "end")
            for key, name in rows:
                world_menu.add_checkbutton(label=name, variable=switch_vars.setdefault(key, tk.BooleanVar(root)),
                                           command=lambda key=key: (setattr(loop, "words_due", True), v.pending_flips.append((key, switch_vars[key].get()))))
            if not rows:
                world_menu.add_command(label="This world has no switches", state="disabled")
            world_menu.add_separator()
            world_menu.add_command(label=about, state="disabled")
        if not v.pending_flips:
            for s in recipe.switches(w):
                switch_vars[s["key"]].set(s["on"])
    sync_switches.shown = None
    switch_vars = {}
    world_menu = tk.Menu(menubar, tearoff=0)

    def sync_skies():
        """View -> Clouds in the picture: the percentages only set how strongly clouds are drawn,
        so when the world itself has none the submenu says so first. Made anew only when that
        line changes, as sync_switches does for the World menu."""
        w = v.world
        if w is None:
            return
        mode = getattr(w.p, "clouds", 0)
        if mode:                                    # drifting or frozen: no line (a frozen world lists no switch either)
            line = None
        elif any(s["key"] == "clouds" for s in recipe.switches(w)):
            line = "Drifting clouds are off in this world: turn them on"
        else:
            line = "This world has no clouds"
        if line == sync_skies.shown:
            return
        sync_skies.shown = line
        skies.delete(0, "end")
        if line is not None:
            if line.startswith("Drifting"):
                skies.add_command(label=line, command=lambda: (setattr(loop, "words_due", True), v.pending_flips.append(("clouds", True))))
            else:
                skies.add_command(label=line, state="disabled")
            skies.add_separator()
        for k_ in (0, 25, 50, 75, 100):
            skies.add_radiobutton(label=f"{k_}%", variable=mvars["clouds"], value=k_, command=menu_clouds)
    sync_skies.shown = False                    # not None: the first sync makes the percentages

    def sync_menu():
        mvars["paused"].set(v.paused)
        mvars["rewind"].set(v.rewind_on)   # spec OPEN O7
        mvars["speed"].set(v.speed_idx)
        mvars["pictures"].set(PICTURES.index(v.pic_rate))
        mvars["hidden"].set(v.hidden)
        mvars["fps"].set(v.fps_mode)
        mvars["readout"].set(v.show_readout)
        mvars["details"].set(details_open())
        mvars["tab"].set(v.tab)
        mvars["old"].set(skin.name == viewer_style.OLD)
        sync_switches()
        sync_skies()
        mvars["look"].set(v.look)
        mvars["quality"].set(v.quality)
        mvars["bare"].set(not v.creatures)
        cost = "L     " + v.cost_text()
        if view_menu.entrycget("Quality look", "accelerator") != cost:
            view_menu.entryconfigure("Quality look", accelerator=cost)
        mvars["colour"].set(v.colour)
        mvars["forest"].set(round(100 * v.forest))
        mvars["clouds"].set(round(100 * v.clouds))
        gpu_ok = "normal" if v.painter_name == "gpu" else "disabled"
        for name in ("World look", "Quality look", "Hide creatures"):
            if view_menu.entrycget(name, "state") != gpu_ok:
                view_menu.entryconfigure(name, state=gpu_ok)
        mvars["view"].set(v.view)
        mvars["shapes"].set(v.shapes)
        mvars["graphs"].set(v.show_graphs)
        mvars["rotate"].set(v.auto_rotate)
        mvars["hue"].set(v.hue)
        mvars["dim"].set(v.dim)
        fam_ok = "normal" if v.has_family() else "disabled"   # spec CF1 C5: greyed on CPU worlds
        if view_menu.entrycget("Family hue", "state") != fam_ok:
            view_menu.entryconfigure("Family hue", state=fam_ok)

    def act(k):
        loop.words_due = True               # the words at once after a menu choice
        do_key(k)
        sync_menu()

    def set_old():
        """View -> 1995 look: the other look at once, and again at the next start."""
        name = viewer_style.OLD if mvars["old"].get() else viewer_style.MODERN
        skin.look(name)
        if look_folder and not viewer_style.save(look_folder, name):
            v.status_msg = "the look is changed, but it could not be remembered for the next start"

    def new_look():
        """After skin.look: what is measured or drawn by hand is made anew."""
        show_legend.rows, show_says.shown, show_top.shown = None, ("", 0), None
        details_names[0] = study_list.names = []
        loop.words_due, v.last_draw = True, 0.0
        apply_layout(root.winfo_width(), root.winfo_height())
    skin.after_look.append(new_look)

    def set_fps():
        loop.words_due = True
        v.fps_mode = mvars["fps"].get()

    def set_speed():
        loop.words_due = True
        v.speed_idx = mvars["speed"].get()
        v.rate_cap = LEVELS[v.speed_idx]

    def set_pictures():
        loop.words_due = True
        v.pic_rate = PICTURES[mvars["pictures"].get()]

    def set_look():
        loop.words_due = True
        v.look = mvars["look"].get()
        v.draw_now = True

    def set_colour():
        loop.words_due = True
        v.colour_to(mvars["colour"].get())

    def menu_forest():
        loop.words_due = True
        fvar.set(mvars["forest"].get())
        set_forest(fvar.get())

    def menu_clouds():
        loop.words_due = True
        cvar.set(mvars["clouds"].get())
        set_clouds(cvar.get())

    def set_view():
        loop.words_due = True
        if mvars["view"].get() != v.view:
            v.cancel_fly()                  # changing view stops a flight; the held ground is kept for the return
        v.view = mvars["view"].get()

    def set_dim():
        loop.words_due = True
        v.dim = mvars["dim"].get()

    def set_hue():
        loop.words_due = True
        h = mvars["hue"].get()
        if h == "family" and not v.has_family():
            h = "relative"
        v.hue = h
        sync_menu()

    def set_bars():
        """View -> Show bottom bars (spec v0.4.1 D4): hide / show the keys bar and the symbols guide."""
        loop.words_due = True
        if mvars["bars"].get():
            keybar.pack(side="bottom", fill="x", before=topbar)
            legend_lbl.pack(side="bottom", fill="x", after=keybar)
        else:
            keybar.pack_forget()
            legend_lbl.pack_forget()

    def set_history():
        """Sim -> Keep rewind history (spec OPEN O7): the switch itself runs in the worker thread."""
        loop.words_due = True
        v.toggle_rewind()
        sync_menu()

    controls = [None]      # the Controls window (spec v0.4.1 D1), one at a time

    def open_controls():
        """Help -> Controls... / F1: every key in groups + the symbols guide. F1 again or Esc closes it."""
        if controls[0] is not None and controls[0].winfo_exists():
            controls[0].destroy()
            controls[0] = None
            return
        top = tk.Toplevel(root, background=BG)
        top.title("Controls")
        top.transient(root)
        controls[0] = top
        blocks = [(group, [(shown, what, True) for g, shown, what, codes in KEYS if g == group]) for group in GROUPS]
        blocks.append(("Glassy creatures (Quality look, close up)", [(a, b, False) for a, b in GLASS_KEY]))
        blocks.append(("Symbols (data look, when zoomed in)", [(a, b, False) for a, b in SYMBOLS]))
        room_x, room = free_screen(root)[2:]
        room, wrap = room - 60, min(460, max(200, room_x // 2 - 200))      # the title bar comes on top; two columns must fit
        frames = []
        for title, lines in blocks:
            f = tk.Frame(top, bg=BG)
            tk.Label(f, text=title, bg=BG, fg="white", font=("TkDefaultFont", 10, "bold"), anchor="w").grid(
                row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(8, 2))
            for row, (shown, what, key) in enumerate(lines, 1):
                cap = tk.Label(f, text=shown, **CAP) if key else tk.Label(f, text=shown, bg=BG, fg="white", anchor="e")
                cap.grid(row=row, column=0, sticky="e", padx=(18, 6), pady=1)
                tk.Label(f, text=what, bg=BG, fg=DIM, anchor="w", justify="left", wraplength=wrap).grid(row=row, column=1, sticky="w", padx=(0, 14))
            frames.append(f)
        skin.dress(top)
        top.update_idletasks()
        left = max(f.grid_bbox(0, 1)[2] for f in frames)
        for f in frames:
            f.grid_columnconfigure(0, minsize=left)
            f.grid_columnconfigure(1, weight=1)
        top.update_idletasks()
        tall = [f.winfo_reqheight() for f in frames]
        cols = [frames]
        if sum(tall) > room:                             # two columns, as even as the groups allow
            cut = min(range(1, len(tall)), key=lambda i: max(sum(tall[:i]), sum(tall[i:])))
            cols = [frames[:cut], frames[cut:]]
        for col, stack in enumerate(cols):
            high = 0
            for f in stack:
                f.grid(row=0, column=col, sticky="new", pady=(high, 8))
                high += f.winfo_reqheight()
        top.bind("<F1>", lambda e: open_controls())
        top.bind("<Escape>", lambda e: open_controls())

    m = tk.Menu(menubar, tearoff=0)
    m.add_command(label="New world...", accelerator="N", command=lambda: act("n"))
    m.add_command(label="Open world...", accelerator="Ctrl+O", command=open_dialog)
    if saves_folder.chosen():   # worlds saved before this PC chose another folder
        m.add_command(label="Open world from Kinmere's own folder...", command=lambda: open_dialog(own_folder("saves")))
    m.add_command(label="Save world...", accelerator="Ctrl+S", command=save_dialog)
    m.add_command(label="Save picture", accelerator="P", command=lambda: act("p"))
    m.add_separator()
    m.add_command(label="Quit", accelerator="Q", command=on_close)
    menubar.add_cascade(label="File", menu=m)
    m = tk.Menu(menubar, tearoff=0)
    m.add_checkbutton(label="Paused", accelerator="Space", variable=mvars["paused"],
                      command=lambda: act(" "))
    m.add_command(label="Faster", accelerator="+", command=lambda: act("+"))
    m.add_command(label="Slower", accelerator="-", command=lambda: act("-"))
    m.add_command(label="One step (when paused)", accelerator="S", command=lambda: act("s"))
    m.add_command(label="Rewind 100 steps", accelerator="B", command=lambda: act("b"))
    m.add_checkbutton(label="Keep rewind history", variable=mvars["rewind"], command=set_history)
    m.add_separator()
    for i, cap_ in enumerate(LEVELS):
        m.add_radiobutton(label=(f"World speed: {cap_} step a second" if cap_ == 1 else
                                 f"World speed: {cap_} steps a second") if cap_
                          else "World speed: as fast as it can",
                          variable=mvars["speed"], value=i, command=set_speed)
    menubar.add_cascade(label="Sim", menu=m)
    menubar.add_cascade(label="World", menu=world_menu)
    m = tk.Menu(menubar, tearoff=0)
    for name, text in (("watch", "Watch tab"), ("study", "Study tab")):
        m.add_radiobutton(label=text, variable=mvars["tab"], value=name, command=lambda name=name: (set_tab(name), sync_menu()))
    m.add_separator()
    for name in ("net", "map", "sphere"):
        m.add_radiobutton(label=name.capitalize(), accelerator="V", variable=mvars["view"],
                          value=name, command=set_view)
    m.add_separator()
    for name in ("world", "data"):                   # spec LOOK L11
        m.add_radiobutton(label=name.capitalize() + " look", accelerator="W", variable=mvars["look"], value=name, command=set_look)
    m.add_checkbutton(label="Quality look", accelerator="L", variable=mvars["quality"], command=lambda: act("l"))
    m.add_checkbutton(label="Hide creatures", accelerator="A", variable=mvars["bare"], command=lambda: act("a"))
    for name, text in (("way", "Colour by way of life"), ("size", "Colour by body size")):
        m.add_radiobutton(label=text, accelerator="X", variable=mvars["colour"], value=name, command=set_colour)
    woods = tk.Menu(m, tearoff=0)
    for k_ in (0, 25, 50, 75, 100):
        woods.add_radiobutton(label=f"{k_}%", variable=mvars["forest"], value=k_, command=menu_forest)
    m.add_cascade(label="Forests", menu=woods)
    skies = tk.Menu(m, tearoff=0)                     # how clouds are drawn; sync_skies fills it, and says when the world has none
    m.add_cascade(label="Clouds in the picture", menu=skies)
    m.add_separator()
    m.add_checkbutton(label="Creature symbols", accelerator="C", variable=mvars["shapes"],
                      command=lambda: act("c"))
    m.add_checkbutton(label="Graphs", accelerator="G", variable=mvars["graphs"],
                      command=lambda: act("g"))
    m.add_checkbutton(label="Auto-rotate (sphere)", accelerator="R", variable=mvars["rotate"],
                      command=lambda: act("r"))
    for h_ in ("relative", "absolute", "family"):   # spec CF1 C5: 3 radio items, H cycles them
        m.add_radiobutton(label=f"{h_.capitalize()} hue", accelerator="H", variable=mvars["hue"],
                          value=h_, command=set_hue)
    m.add_separator()
    for d_ in (1.0, 0.5, 0.25):
        m.add_radiobutton(label=f"Ground brightness x{d_:g}", accelerator="D",
                          variable=mvars["dim"], value=d_, command=set_dim)
    m.add_command(label="Reset zoom", accelerator="0", command=lambda: act("0"))
    m.add_separator()
    pics = tk.Menu(m, tearoff=0)
    for i, label in enumerate(("60 fps, smoothest", "30 fps", "15 fps", "5 fps", "1 fps",
                               "One picture after every step")):
        pics.add_radiobutton(label=label, variable=mvars["pictures"], value=i, command=set_pictures)
    pics.add_separator()
    pics.add_command(label="Changes only the picture. World speed is in the Sim menu.", state="disabled")
    m.add_cascade(label="Picture smoothness (fps)", menu=pics)
    fps_menu = tk.Menu(m, tearoff=0)
    for label, mode in (("Small", "small"), ("With details", "details"), ("Off", "off")):
        fps_menu.add_radiobutton(label=label, variable=mvars["fps"], value=mode, command=set_fps)
    m.add_cascade(label="FPS counter", menu=fps_menu, accelerator="I")
    m.add_checkbutton(label="Readout", accelerator="T", variable=mvars["readout"], command=lambda: act("t"))
    m.add_checkbutton(label="Details", accelerator="M", variable=mvars["details"], command=lambda: act("m"))
    m.add_checkbutton(label="Hide picture", accelerator="K", variable=mvars["hidden"], command=lambda: act("k"))
    m.add_checkbutton(label="Show bottom bars", variable=mvars["bars"], command=set_bars)
    m.add_separator()
    m.add_checkbutton(label="1995 look", variable=mvars["old"], command=set_old)
    menubar.add_cascade(label="View", menu=m)
    view_menu = m
    m = tk.Menu(menubar, tearoff=0)
    m.add_command(label="Controls...", accelerator="F1", command=open_controls)
    menubar.add_cascade(label="Help", menu=m)
    for i in range(menubar.index("end") + 1):      # brought up to date just before they open, never while they are open
        root.nametowidget(menubar.entrycget(i, "menu")).configure(postcommand=sync_menu)
    root.config(menu=menubar)
    sync_menu()
    skin.keep(pic, gcanvas, notice, banner, fps_panel)   # the picture, the graphs, and lines whose colour says something
    skin.part("desk", main)
    skin.part("bar", keybar, legend_lbl, topbar)
    skin.part("well", top_says)
    skin.dress(root)

    def menu_test():
        """--menutest: click every menu item by code and check the viewer state (window hidden)."""
        def click(top_label, label):
            menubar.nametowidget(menubar.entrycget(top_label, "menu")).invoke(label)
        fails = []

        def want(name, cond):
            if not cond:
                fails.append(name)
        p0 = v.paused
        click("Sim", "Paused"); want("paused", v.paused != p0 and mvars["paused"].get() == v.paused)
        click("Sim", "Paused"); want("paused back", v.paused == p0)
        i0 = v.speed_idx
        click("Sim", "Faster"); want("faster", v.speed_idx == i0 + 1)
        click("Sim", "Slower"); want("slower", v.speed_idx == i0)
        click("Sim", "World speed: 5 steps a second"); want("speed radio", v.speed_idx == 2 and v.rate_cap == 5)
        click("View", "Map"); want("view map", v.view == "map")
        click("View", "Sphere"); want("view sphere", v.view == "sphere")
        click("View", "Net"); want("view net", v.view == "net")
        g_w = gcanvas.cget("width"), gcanvas.cget("height")
        names.event_generate("<Configure>", width=40, height=20)
        time.sleep(0.2); root.update()
        want("the graphs keep their size when a small widget changes", (gcanvas.cget("width"), gcanvas.cget("height")) == g_w)
        s0 = v.shapes
        click("View", "Creature symbols"); want("symbols", v.shapes != s0 and mvars["shapes"].get() == v.shapes)
        g0 = v.show_graphs
        click("View", "Hide picture"); want("hidden", v.hidden and mvars["hidden"].get())
        click("View", "Hide picture"); want("shown again", not v.hidden)
        pics.invoke(3); want("pictures 5/s", v.pic_rate == 5); pics.invoke(1); want("pictures 30/s", v.pic_rate == 30)
        pic_labels = []
        for i in range(pics.index("end") + 1):
            try:
                pic_labels.append(pics.entrycget(i, "label"))
            except tk.TclError:                  # a separator has no label
                pic_labels.append(None)
        want("picture smoothness words", pic_labels == ["60 fps, smoothest", "30 fps", "15 fps", "5 fps", "1 fps",
             "One picture after every step", None,
             "Changes only the picture. World speed is in the Sim menu."]
             and pics.entrycget("end", "state") == "disabled"
             and view_menu.entrycget("Picture smoothness (fps)", "label") == "Picture smoothness (fps)")
        want("the picture face owns the picture widget", face.widget is pic and face.way in ("card", "fast", "plain"))
        v.fps_mode = "small"; sync_menu()
        fps_menu.invoke("With details"); want("fps counter submenu details", v.fps_mode == "details" and mvars["fps"].get() == "details")
        fps_menu.invoke("Off"); want("fps counter submenu off", v.fps_mode == "off" and mvars["fps"].get() == "off")
        fps_menu.invoke("Small"); want("fps counter submenu small", v.fps_mode == "small" and mvars["fps"].get() == "small")
        do_key("i"); sync_menu(); want("key i to details", v.fps_mode == "details" and mvars["fps"].get() == "details")
        do_key("i"); sync_menu(); want("key i to off", v.fps_mode == "off" and mvars["fps"].get() == "off")
        do_key("i"); sync_menu(); want("key i back to small", v.fps_mode == "small" and mvars["fps"].get() == "small")
        click("View", "Data look"); want("data look", v.look == "data"); want("symbols guide", v.legend()[0][0] is None)
        click("View", "Colour by body size"); want("colour by size", v.colour == "size")
        do_key("x"); want("key x", v.colour == "way")
        if v.painter_name == "gpu":
            click("View", "World look"); want("world look", v.look == "world" and len(v.legend()) >= 5)
            do_key("w"); want("key w", v.look == "data"); do_key("w"); want("key w back", v.look == "world")
            def drawn(q):                             # wait until the worker has drawn a picture with Quality on / off
                for _ in range(100):
                    if q in v.paint_ms:
                        return
                    v.draw_now = True
                    root.update()
                    time.sleep(0.05)
            v.paint_ms.clear()
            click("View", "Quality look"); drawn(True); want("quality look", v.quality and mvars["quality"].get() and True in v.paint_ms)
            v.paint_ms.pop(False, None); do_key("l"); drawn(False); sync_menu(); want("key l", not v.quality)
            click("View", "Hide creatures"); want("creatures hidden", not v.creatures and mvars["bare"].get() and "hidden" in v.legend()[0][1])
            do_key("a"); want("key a", v.creatures and "hidden" not in v.legend()[0][1])
            if face.way == "card":                    # only the worker may read the card: through key p's own way
                import tempfile
                with tempfile.TemporaryDirectory() as folder:
                    path = os.path.join(folder, "shot.png")
                    v.pending_shot, t_end = path, time.time() + 20
                    while v.status_msg != "saved shot.png" and time.time() < t_end:
                        root.update(); time.sleep(0.01)
                    with Image.open(path) as saved:
                        want("key p saves the card's picture", saved.width == v.current_frame.width and saved.height > v.current_frame.height + 20)
                pixels = Image.new("RGB", v.current_frame.size)
            else:
                pixels = v.current_frame
            shot = v.key_picture(pixels); want("a saved picture carries its key", shot.width == pixels.width and shot.height > pixels.height + 20)
            kept, v.world = v.world, None
            try:
                want("a picture can be saved while another world opens", v.key_picture(pixels).height > pixels.height)
            finally:
                v.world = kept
            want("the cost beside the switch", "on " in view_menu.entrycget("Quality look", "accelerator") and "off " in view_menu.entrycget("Quality look", "accelerator"))
        else:
            do_key("w"); want("no world look without a GPU world", v.look == "data")
        woods.invoke(4); want("forests 100%", v.forest == 1.0 and fvar.get() == 100); woods.invoke(2); want("forests 50%", v.forest == 0.5)
        def sky_labels():
            out = []
            for i in range(skies.index("end") + 1):
                try:
                    out.append(skies.entrycget(i, "label"))
                except tk.TclError:                  # a separator has no label
                    out.append(None)
            return out
        skies.invoke("0%"); want("clouds hidden", v.clouds == 0.0 and cvar.get() == 0); skies.invoke("50%"); want("clouds 50%", v.clouds == 0.5)
        if hasattr(v.world, "set_clouds"):          # the submenu says when the world itself has no clouds
            kept_p = v.world.p
            for sky_, word in enumerate(("off", "drifting", "frozen")):
                v.world.set_clouds(sky_, 1); sync_menu()
                labels = sky_labels()
                if sky_ == 0 and any(s["key"] == "clouds" for s in recipe.switches(v.world)):
                    want("clouds menu: off line first", labels[:2] == ["Drifting clouds are off in this world: turn them on", None]
                         and labels[2:] == ["0%", "25%", "50%", "75%", "100%"])
                    v.pending_flips.clear()
                    skies.invoke("25%")
                    want("clouds menu: a percentage turns nothing on", v.clouds == 0.25 and not v.pending_flips)
                    skies.invoke(labels[0])
                    want("clouds menu: the line leaves one flip waiting", v.pending_flips == [("clouds", True)])
                    v.pending_flips.clear()         # the test changes no world
                    skies.invoke("50%")
                elif sky_ == 0:
                    want("clouds menu: no clouds line greyed", labels[:2] == ["This world has no clouds", None]
                         and skies.entrycget(0, "state") == "disabled" and labels[2:] == ["0%", "25%", "50%", "75%", "100%"])
                else:
                    want("clouds menu: no line when " + word, labels == ["0%", "25%", "50%", "75%", "100%"])
            v.world.p = kept_p; sync_menu()         # seed and strength as well
        if v.painter_name == "gpu" and hasattr(v.world, "set_clouds"):       # spec CLOUDS D: the key and the slider follow the world
            kept_look, kept_p, v.look = v.look, v.world.p, "world"
            for sky_, word in enumerate(("off", "drifting", "frozen")):
                v.world.set_clouds(sky_, 1); show_legend()
                says_ = [text for _, text in v.legend() if text.startswith("clouds")]
                want("key: clouds " + word, says_ == (["clouds: " + word] if sky_ else []) and v.cloud_words(v.world) == "clouds: " + word
                     and bool(cbar.winfo_manager()) == bool(sky_))
            v.clouds = 0.0; want("key: clouds not shown", any(text == "clouds: frozen, clouds not shown" for _, text in v.legend())); v.clouds = 0.5
            v.world.p, v.look = kept_p, kept_look; show_legend()             # seed and strength as well
        v.view, v.zoom, y0, c0 = "sphere", 10.0, v.yaw, v.cx
        press[:] = [0, 0]; on_drag(argparse.Namespace(x=20, y=0))
        want("a zoomed sphere turns", abs(v.yaw - y0 + 0.6) < 1e-9 and v.cx == c0)
        v.view = "net"; v.reset_view(); v.yaw = y0
        click("Sim", "World speed: as fast as it can"); want("full speed", v.rate_cap is None and v.speed_label() == "full speed")
        click("View", "Graphs"); want("graphs", v.show_graphs != g0)
        r0 = v.auto_rotate
        click("View", "Auto-rotate (sphere)"); want("rotate", v.auto_rotate != r0)
        click("View", "Absolute hue"); want("hue absolute", v.hue == "absolute" and mvars["hue"].get() == "absolute")
        click("View", "Relative hue"); want("hue relative", v.hue == "relative")
        fstate = view_menu.entrycget("Family hue", "state")
        click("View", "Family hue")   # spec CF1 C5: works on GPU worlds, greyed (no effect) on CPU worlds
        if v.has_family():
            want("family hue item", fstate == "normal" and v.hue == "family")
        else:
            want("family hue greyed on a CPU world", fstate == "disabled" and v.hue == "relative")
        v.hue = "relative"; sync_menu()
        seen = []
        for _ in range(3 if v.has_family() else 2):   # CPU worlds skip family: a 2-step cycle
            do_key("h"); sync_menu(); seen.append(v.hue)
        want(f"H cycles the hues {seen}", mvars["hue"].get() == "relative"
             and seen == (["absolute", "family", "relative"] if v.has_family() else ["absolute", "relative"]))
        if v.has_family():
            do_key("h"); do_key("h"); sync_menu()
            want("family hue reaches the menu", mvars["hue"].get() == "family")
            do_key("h"); sync_menu()
        click("View", "Ground brightness x0.25"); want("ground", v.dim == 0.25)
        v.zoom = 4.0
        click("View", "Reset zoom"); want("reset zoom", v.zoom == 1.0)
        do_key("c"); sync_menu(); want("key sync", mvars["shapes"].get() == v.shapes)
        fm = menubar.nametowidget(menubar.entrycget("File", "menu"))
        want("file menu items", fm.index("Open world...") is not None and fm.index("Save world...") is not None)
        click("File", "New world..."); want("new world panel", panel[0] is not None and panel[0].winfo_exists())
        if v.args.world == "gpu":                   # spec RECIPE B6: lowlands first, then the plain world of the tests below
            boxes = [e for e in panel[0].winfo_children() if isinstance(e, tk.Entry)]
            want("the panel opens with lowlands", v.kind_var.get() == "lowlands" and not v.smell_entry.master.winfo_manager())
            boxes[0].delete(0, "end")
            boxes[0].insert(0, "32")
            v.rescale()
            boxes[3].delete(0, "end")
            boxes[3].insert(0, "500")
            v.rescale()
            want("a sun typed by hand stays", boxes[3].get() == "500")
            boxes[3].delete(0, "end")
            boxes[3].insert(0, "375")
            want("a planet of 32 takes its share", [e.get() for e in boxes[:4]] == ["32", "62", "62500", "375"])
            q, err = params_from_text(v, *[e.get() for e in boxes[:5]], "0", kind="lowlands")
            want("lowlands settings from the boxes", err is None and q == recipe.lowlands_params(32, seed=q.seed) and str(q.seed) == boxes[4].get())
            want("the new trees start ticked, and can be unticked", v.trees_var.get() == 1 and q.tree_rules == 0 and params_from_text(
                v, *[e.get() for e in boxes[:5]], "0", kind="lowlands", trees=True)[0] == dataclasses.replace(q, tree_rules=1))
            want("the compass and drifting clouds start ticked", v.compass_var.get() == 1 and v.clouds_var.get() == 1
                 and str(v.compass_box.cget("state")) == "normal" and str(v.clouds_box.cget("state")) == "normal"
                 and compass_can(q, True))
            want("drifting clouds reach the settings, and unticking takes them out", params_from_text(
                v, *[e.get() for e in boxes[:5]], "0", kind="lowlands", clouds_on=True)[0] ==
                dataclasses.replace(q, clouds=clouds.DRIFT, cloud_seed=q.seed, cloud_strength16=clouds.STRENGTH16)
                and params_from_text(v, *[e.get() for e in boxes[:5]], "0", kind="lowlands", clouds_on=False)[0].clouds == clouds.OFF
                and q.clouds == clouds.OFF)   # the settings themselves still start with clouds off
            want("the memory line counts genes and bonds", need_text(memory_need.world_bytes(q, True, True)) in need_line(q, v, "lowlands"))
            want("an odd room gets one place more", params_from_text(v, "32", "5", "1001", "10", "1")[0].capacity == 1002)
            want("too small for lowlands", params_from_text(v, "8", "5", "100", "10", "1", kind="lowlands")[0] is None)
            v.kind_var.set("plain")
            v.set_kind()
            want("a plain world greys the compass, which it cannot have",
                 str(v.compass_box.cget("state")) == "disabled" and str(v.clouds_box.cget("state")) == "normal")
        ends = menubar.nametowidget(menubar.entrycget("World", "menu"))
        want("the World menu lists the switches", [ends.entrycget(i, "label") for i in range(len(recipe.switches(v.world)))] ==
             [x["name"] for x in recipe.switches(v.world)] and ends.entrycget("end", "label") == recipe.words(v.world.record))
        said = v.show_readout
        click("View", "Readout"); want("readout off", v.show_readout != said and mvars["readout"].get() == v.show_readout)
        click("View", "Readout"); want("readout on again", v.show_readout == said)
        if panel[0] is not None and panel[0].winfo_exists():   # founder slider (Owner OK 12/13)
            def start_now():
                root.update()
                return int(v.founder_entry.get().replace(",", ""))
            room_now = int(v.founder_room.get().replace(",", ""))
            want("founder slider opens at the world's start count", v.founder_scale.get() == slider_from_founder(
                v.params.n0, room_now))
            v.founder_scale.set(FOUNDER_STEPS)
            want("founder slider top = the world's room", start_now() == room_now)
            v.founder_scale.set(0)
            want("founder slider bottom = 1 founder", start_now() == 1)
            v.founder_scale.set(FOUNDER_STEPS // 2)
            mid = start_now()
            want("founder slider middle is log scale (about sqrt(room))", abs(mid - room_now ** 0.5) <= 0.02 * room_now ** 0.5 + 1)
            v.founder_entry.delete(0, "end")
            v.founder_entry.insert(0, "25,000")
            root.update()
            want("typing a start count moves the slider", v.founder_scale.get() == slider_from_founder(25000, room_now))
            v.founder_room.delete(0, "end")
            v.founder_room.insert(0, "1000")
            v.founder_scale.set(0)
            v.founder_scale.set(FOUNDER_STEPS)
            want("slider never picks more founders than the room", start_now() == 1000)
            v.founder_scale.set(1)   # positions 0 and 1 both mean 1 founder in a 1,000 room: the slider must stay put
            start_now()
            want("slider stays where it is put (no snap back)", v.founder_scale.get() == 1)
            v.founder_picks[0].invoke()
            want("quick pick 5 sets 5 founders and moves the slider", start_now() == 5
                 and v.founder_scale.get() == slider_from_founder(5, 1000))
            v.founder_picks[-1].invoke()
            want("quick pick 300,000 in a 1,000-room world gives the whole room", start_now() == 1000)
            # food smell toggle (Owner 12/13)
            want("smell box opens at the world's smell", v.smell_entry.get() == f"{v.params.taxis_gain:g}")
            v.smell_picks[0].invoke(); root.update()
            want("smell Off button writes 0", v.smell_entry.get() == "0")
            v.smell_picks[1].invoke(); root.update()
            want("smell Gentle button writes 0.1", v.smell_entry.get() == "0.1")
            v.smell_picks[0].invoke(); root.update()
            q_off, e_off = params_from_text(v, "64", "5", "450,000", "6000", "7", v.smell_entry.get())
            want("the panel's smell reaches the new world's settings", e_off is None and q_off.taxis_gain == 0.0)
            v.smell_picks[2].invoke(); root.update()
            want("smell Today button writes 0.5", v.smell_entry.get() == "0.5")
            panel[0].destroy()
        # spec v0.4.1 proof 1: every key in KEYS changes something (quit and picture-save are skipped)
        def state():
            return (v.paused, v.speed_idx, v.hidden, v.step_once, v.step, v.view, v.hue, v.show_graphs, v.dim, v.look, v.quality, v.creatures, v.colour,
                    v.auto_rotate, v.shapes, v.show_readout, v.fps_mode, v.zoom, v.cx, v.cy, v.yaw, v.pending_rewind, v.status_msg,
                    getattr(v, "follow", False),
                    panel[0] is not None and panel[0].winfo_exists(),
                    controls[0] is not None and controls[0].winfo_exists(), details_open())
        for g, shown, what, codes in KEYS:
            for code in codes:
                if code in ("w", "l", "a") and v.painter_name != "gpu":   # there is only one look without a GPU world
                    continue
                if code in ("p", "q", "Escape"):
                    continue
                v.paused = True
                if code == "f":             # following needs a living card to turn on
                    v.card = dict(slot=0, dead=False, dir=np.array([1.0, 0.0, 0.0]), lines=[])
                    v.follow = False
                v.zoom, v.cx, v.cy = 4.0, 0.5, 0.5
                v.speed_idx = DEFAULT_LEVEL           # room to go faster and slower
                time.sleep(0.15)                      # let the worker settle
                s0 = state()
                do_key(code)
                want(f"key {code!r} does something", state() != s0)
                v.paused = True
                if panel[0] is not None and panel[0].winfo_exists():
                    panel[0].destroy()
                if controls[0] is not None and controls[0].winfo_exists():
                    open_controls()
                if details_open():
                    toggle_details()
        # proof 2: every key do_key handles has a row in KEYS, and every KEYS code is handled
        import inspect, re
        src = inspect.getsource(do_key)
        handled = set(re.findall(r'k == "([^"]+)"', src))
        for grp in re.findall(r'k in \(([^)]*)\)', src):
            handled |= set(re.findall(r'"([^"]+)"', grp))
        tabled = {c for g, s, w, codes in KEYS for c in codes}
        want(f"keys missing from KEYS {sorted(handled - tabled)}", not (handled - tabled))
        want(f"KEYS codes do_key ignores {sorted(tabled - handled)}", not (tabled - handled))
        # proof 3: Help -> Controls... shows every group, key, description and symbol; clicking again closes it
        click("Help", "Controls...")
        top = controls[0]
        want("controls window opens", top is not None and top.winfo_exists())
        if top is not None and top.winfo_exists():
            texts = {w.cget("text") for f in top.winfo_children() for w in f.winfo_children() if isinstance(w, tk.Label)}
            top.update_idletasks()
            space = free_screen(root)[2:]
            want("controls window fits the screen", top.winfo_reqwidth() <= space[0] and top.winfo_reqheight() <= space[1])
            need = set(GROUPS) | {"Symbols (data look, when zoomed in)"}
            need |= {s for g, s, w, c in KEYS} | {w for g, s, w, c in KEYS}
            need |= {a for a, b in SYMBOLS + GLASS_KEY} | {b for a, b in SYMBOLS + GLASS_KEY}
            want(f"controls window misses {sorted(need - texts)}", not (need - texts))
        click("Help", "Controls...")
        want("controls window closes", controls[0] is None)
        # spec v0.4.1 proof 4: Show bottom bars off hides both bars (status stays); on puts them back in order
        click("View", "Show bottom bars")
        root.update_idletasks()
        want("bars hidden", not keybar.winfo_manager() and not legend_lbl.winfo_manager()
             and topbar.winfo_manager() == "pack")
        click("View", "Show bottom bars")
        root.update_idletasks()
        order = root.pack_slaves()
        want("bars back in order", keybar.winfo_manager() == "pack" and legend_lbl.winfo_manager() == "pack"
             and order.index(keybar) < order.index(legend_lbl) < order.index(topbar) < order.index(main))
        # the sentence on top, the message line and the Details window
        v.paused = True
        show_top()
        want("the sentence on top", top_says.cget("text") == details.top_line(v.top_facts()) and "paused" in top_says.cget("text"))
        show_top.title_t -= 2.0; show_top()   # the title is looked at once a second
        want("the window title names the world, its day and that it is paused",
             root.title() == v.window_title() and "day" in root.title() and root.title().endswith("paused"))
        kept_msg, kept_facts, made = v.status_msg, v.details_facts, []
        v.status_msg = "SAVE FAILED: OSError: disk full"; show_top()
        want("a failed save is shown, in red", notice.winfo_manager() == "pack" and notice.cget("text") == v.status_msg and notice.cget("bg") == "#b00000")
        v.status_msg = "saved a.kin"; show_top()
        want("a save is shown, not in red", notice.cget("text") == "saved a.kin" and notice.cget("bg") != "#b00000")
        show_top.since -= details.GOOD_NEWS_S; show_top()
        want("good news goes by itself", not notice.winfo_manager() and message_now()[0] == "saved a.kin")
        v.status_msg = "saved a.kin"; show_top()
        want("the same news again is shown again", notice.winfo_manager() == "pack")
        v.status_msg = "SAVE FAILED: OSError: disk full"; show_top(); show_top.since -= 3600; show_top()
        want("a failure stays", notice.winfo_manager() == "pack" and notice.cget("text") == v.status_msg)
        v.status_msg = "saved a.kin"; show_top()
        v.details_facts = lambda text: made.append(1) or kept_facts(text)
        for _ in range(3):
            loop.words_due = True; time.sleep(0.02); root.update()
        want("a closed Details window makes no text", not details_open() and not made)
        details_btn.invoke()
        want("the button opens Details", details_open() and mvars["details"].get() and len(made) == 1)
        shown_now = {(g_, n_): cell.cget("text") for (g_, n_), cell in details_cells.items()}
        want("Details shows every row", shown_now == {(g_, n_): x_ for g_, rows_ in details.groups(kept_facts("saved a.kin")) for n_, x_ in rows_})
        v.zoom = 7.5; loop.words_due = True; time.sleep(0.02); root.update()
        want("Details follows the viewer", details_cells["The picture", "Zoom"].cget("text") == "7.5 times")
        v.view = "sphere"; show_details()
        want("Details gains a row on the globe", ("The picture", "Turns by itself") in details_cells)
        want("Details fits the screen", details_win[0].winfo_reqheight() <= free_screen(root)[3] and details_win[0].winfo_reqwidth() <= free_screen(root)[2])
        click("View", "Details"); want("the menu closes Details", not details_open() and not mvars["details"].get())
        v.close_card()                      # an open card would be closed first
        do_key("m"); on_key(argparse.Namespace(widget=root, keysym="Escape", char=""))
        want("Escape in the viewer closes Details, not Kinmere", not details_open() and not v.closing)
        v.details_facts, v.status_msg = kept_facts, ""; v.view = "net"; v.reset_view(); show_top()
        want("no message, no message line", not notice.winfo_manager())
        v.status_msg = kept_msg
        want("the creature card lies on the picture, not inside it", card_panel.master is main)
        import tabs_check
        tabs_check.run(want, v=v, root=root, main=main, pic=pic, face=face, tabs=tabs, skin=skin, shows=shows, mvars=mvars, click=click,
                       do_key=do_key, study_list=study_list, gcanvas=gcanvas, details_now=details_now, says=says, topbar=topbar,
                       refresh_graphs=refresh_graphs, show_says=show_says, panel=panel, set_tab=set_tab, loop=loop)
        v.menutest_ok = not fails
        print("MENUTEST OK" if not fails else f"MENUTEST FAIL {fails}")
        on_close()

    if getattr(v.args, "menutest", False):
        root.withdraw()
        root.after(500, menu_test)

    root.protocol("WM_DELETE_WINDOW", on_close)
    v.worker_thread = threading.Thread(target=v.worker, daemon=True)
    v.worker_thread.start()
    root.bind_all("<Key>", on_key)
    root.after(1, loop)
    timer_raised = False                    # Windows: after(2) only means 2 ms with the timer raised
    if sys.platform.startswith("win"):
        try:
            import ctypes
            timer_raised = ctypes.windll.winmm.timeBeginPeriod(1) == 0
        except Exception:
            timer_raised = False            # never fatal
    try:
        root.mainloop()
    finally:
        if timer_raised:                    # also when the window closes through an error
            try:
                ctypes.windll.winmm.timeEndPeriod(1)
            except Exception:
                pass


# ---------------------------------------------------------------- headless

def run_headless(v, frames):
    if not v.paused:
        print("HEADLESS FAIL viewer did not start paused")
        return 1
    q = v.world.p   # sim clock check (spec v0.5 D11): 1 day = 4,300 steps, 1 year = 12 days
    for t, want in ((0, "day 1 of year 1, 00:00"), (2150, "day 1 of year 1, 12:00"),
                    (4299, "day 1 of year 1, 23:59"), (4300 * 13 + 1075, "day 2 of year 2, 06:00")):
        if gc.sim_clock(t, q) != want:
            print(f"HEADLESS FAIL clock {t}: {gc.sim_clock(t, q)!r} != {want!r}")
            return 1
    v.paused = False   # the self-test runs the sim
    v.rate_cap = v.pic_rate = None   # a step and a picture on every tick
    v.shapes = False   # old picture comparisons are for plain dots
    v.look = "data"    # spec LOOK L11: these checks compare the data look with the CPU drawing
    last = None
    ms = []
    for _ in range(frames):
        last = v.tick()
        ms.append(v.last_render_ms)
    ref = sg.render(v.world, v.view, v.pct, v.px, v.hue,
                    yaw=v.yaw, pitch=v.pitch, dim=v.dim)
    a = np.asarray(last)
    b = np.asarray(ref)
    if a.shape != b.shape:
        print(f"HEADLESS FAIL shape {a.shape} != {b.shape}")
        return 1
    if v.painter_name == "cpu":
        if not np.array_equal(a, b):
            print("HEADLESS FAIL frames differ")
            return 1
    else:
        frac = float(np.any(a != b, axis=-1).mean())
        if frac > 0.02:
            print(f"HEADLESS FAIL painter diff frac={frac:.4f} > 0.02")
            return 1
    if len(v.HISTORY) != frames:
        print("HEADLESS FAIL history length")
        return 1
    if any(row[7] != 0 for row in v.HISTORY):
        print("HEADLESS FAIL energy error nonzero")
        return 1
    # zoom / pan checks
    W, H = last.size
    ok = np.array_equal(np.asarray(v.view_of(last)), np.asarray(last))
    v.zoom_at(2.0)
    box = (W // 4, H // 4, W // 4 + W // 2, H // 4 + H // 2)
    exp = last.crop(box).resize((W, H), Image.NEAREST)
    ok = ok and np.array_equal(np.asarray(v.view_of(last)), np.asarray(exp))
    v.zoom_at(1000)
    ok = ok and v.zoom == v.zoom_max() >= 16.0
    v.zoom_at(0.0001)
    ok = ok and v.zoom == 1.0
    if not ok:
        print("HEADLESS FAIL zoom")
        return 1
    # (i) gpu window check: zoomed GPU frame equals CPU crop of full frame
    if v.painter_name == "gpu":
        v.reset_view()
        full = v.render_frame()                       # zoom 1, plain dots
        v.zoom, v.cx, v.cy = 4.0, 0.4, 0.55
        win = v.render_frame()                        # GPU-painted zoom window, shapes off
        box = v.crop_box(*full.size)
        exp = full.crop(box).resize(full.size, Image.NEAREST)
        frac = float(np.any(np.asarray(win) != np.asarray(exp), axis=-1).mean())
        # ground only (dots=False for both): must match the stretched crop exactly
        sun = np.array(gc.sun_vector(v.world.p, v.world.t), float)
        sun = sun / float(np.linalg.norm(sun))
        gfull = v.painter.paint(v.view, v.px, sun, dim=v.dim, pct=v.pct,
                                yaw=v.yaw, pitch=v.pitch, dots=False,
                                hue=v.hue, window=None, shapes=False)
        gwin = v.painter.paint(v.view, v.px, sun, dim=v.dim, pct=v.pct,
                               yaw=v.yaw, pitch=v.pitch, dots=False,
                               hue=v.hue, window=box, shapes=False)
        gi = Image.fromarray(gfull)
        gexp = gi.crop(box).resize(gi.size, Image.NEAREST)
        gfrac = float(np.any(np.asarray(gwin) != np.asarray(gexp), axis=-1).mean())
        # dots sit at exact positions in the window, so allow up to 10% with dots on
        if (not win.info.get("windowed") or v.view_of(win) is not win
                or gfrac > 0.0 or frac > 0.10):
            print(f"HEADLESS FAIL gpu window ground={gfrac:.4f} dots={frac:.4f}")
            return 1
        # symbols need squares of more than 8 pixels, so look closer than x4; a new world may hold only five creatures,
        # so look everywhere until one is in the window
        seen, v.zoom = False, 8.0
        for k in range(64):
            v.cx, v.cy = (k % 8 + 0.5) / 8, (k // 8 + 0.5) / 8
            v.shapes = False
            dots = np.asarray(v.render_frame())
            v.shapes = True
            seen = bool(np.any(np.asarray(v.render_frame()) != dots))
            if seen:
                break
        if not seen:
            print("HEADLESS FAIL symbols not drawn when zoomed")
            return 1
        v.shapes = False; v.reset_view()
    # (h) pointer check
    W, H = v.current_frame.size
    def under(fx, fy):
        m = 0.5 / v.zoom; cx = max(m, min(1 - m, v.cx)); cy = max(m, min(1 - m, v.cy))
        return ((cx - 0.5 / v.zoom + fx / v.zoom) * W, (cy - 0.5 / v.zoom + fy / v.zoom) * H)
    for fx, fy in ((0.3, 0.6), (0.8, 0.2), (0.5, 0.5)):
        v.zoom, v.cx, v.cy = 2.0, 0.4, 0.55
        a = under(fx, fy); v.zoom_at(1.25, fx, fy); b = under(fx, fy)
        if abs(a[0] - b[0]) > 1 or abs(a[1] - b[1]) > 1:
            print("HEADLESS FAIL zoom pointer"); sys.exit(1)
    v.reset_view()
    # slow-speed check: level 2 = 5 steps/s -> 1.2 s of ticks must make 5..7 steps
    v.paused = False
    v.speed_idx = 2
    v.rate_cap, v.hidden = LEVELS[2], True   # the sim clock alone (a CPU world with brains is too slow for it)
    v.next_step_t = 0.0
    s0 = v.step
    t_end = time.perf_counter() + 1.2
    while time.perf_counter() < t_end:
        v.tick()
    n_slow = v.step - s0
    if not (5 <= n_slow <= 7) or v.speed_label() != "5/s":
        print(f"HEADLESS FAIL slow speed: {n_slow} steps in 1.2 s at {v.speed_label()} (want 5..7 at 5/s)")
        return 1
    v.speed_idx = DEFAULT_LEVEL
    v.rate_cap, v.pic_rate, v.hidden = LEVELS[DEFAULT_LEVEL], 30, False
    # background-thread check
    n_before = len(v.HISTORY)
    v.running = True
    th = threading.Thread(target=v.worker, daemon=True)
    th.start()
    time.sleep(2)
    v.running = False
    th.join(timeout=5)
    if th.is_alive():
        print("HEADLESS FAIL thread")
        return 1
    if len(v.HISTORY) <= n_before:
        print("HEADLESS FAIL thread")
        return 1
    # auto-rotate smoothness (Owner 12/9): paused + sphere + auto-rotate must give >= 25 new pictures per second
    v.paused, v.view, v.auto_rotate = True, "sphere", True
    v.running = True
    th = threading.Thread(target=v.worker, daemon=True)
    th.start()
    n_new, last_f = 0, None
    t_end = time.perf_counter() + 1.0
    while time.perf_counter() < t_end:
        with v.lock:
            f = v.latest
        if f is not last_f:
            n_new += 1
            last_f = f
        time.sleep(0.002)
    v.running = False
    th.join(timeout=5)
    v.view = "net"
    if v.painter_name == "gpu" and n_new < 25:
        print(f"HEADLESS FAIL auto-rotate pictures {n_new}/s (want >= 25)")
        return 1
    # rebuild check (spec v0.3E V3G1): a small world, a bad value, then the real worker-thread path
    p0 = v.params
    small = gc.GlobeParams(N=16, F=p0.F, n0=50, capacity=1000, seed=p0.seed + 1,
                           sun_total=p0.sun_total)
    if (not v.rebuild(small) or v.world.p.N != 16 or v.step != 0 or len(v.HISTORY) != 0
            or not v.paused or v.rebuilds != 1):
        print("HEADLESS FAIL rebuild")
        return 1
    keep = v.world
    bad = gc.GlobeParams(N=16, F=p0.F, n0=0, capacity=1000, seed=p0.seed,
                         sun_total=p0.sun_total)
    if v.rebuild(bad) or v.world is not keep or not v.rebuild_error:
        print("HEADLESS FAIL rebuild accepted a bad value or lost the old world")
        return 1
    v.request_new_world(p0)
    v.running = True
    th = threading.Thread(target=v.worker, daemon=True)
    th.start()
    t_end = time.time() + 60
    while v.rebuilds < 2 and time.time() < t_end:
        time.sleep(0.05)
    v.running = False
    th.join(timeout=5)
    if v.rebuilds != 2 or v.world.p.N != p0.N or v.step != 0:
        print("HEADLESS FAIL rebuild through the worker thread")
        return 1
    if v.painter_name == "gpu" and v.painter.world is not v.world:
        print("HEADLESS FAIL painter not rebuilt")
        return 1
    v.render_frame()
    # new-world panel values (spec v0.3E D3)
    q, err = params_from_text(v, "64", "5", "450,000", "6000", "7")
    if err or (q.N, q.n0, q.capacity, q.sun_total, q.seed, q.F) != (64, 5, 450000, 6000.0, 7, v.params.F):
        print(f"HEADLESS FAIL panel values {err}")
        return 1
    for bad in (("abc", "5", "10", "1", "1"), ("1", "5", "10", "1", "1"), ("8", "0", "10", "1", "1"),
                ("8", "50", "10", "1", "1"), ("8", "5", "20,000,000", "1", "1"), ("8", "5", "10", "-1", "1")):
        if params_from_text(v, *bad)[1] is None:
            print(f"HEADLESS FAIL panel accepted {bad}")
            return 1
    # food smell toggle (Owner 12/13): the 6th panel text sets taxis_gain; 5 texts keep the world's value
    q, err = params_from_text(v, "64", "5", "450,000", "6000", "7", "0")
    if err or q.taxis_gain != 0.0:
        print(f"HEADLESS FAIL smell off from the panel {err}")
        return 1
    q, err = params_from_text(v, "64", "5", "450,000", "6000", "7")
    if err or q.taxis_gain != v.params.taxis_gain:
        print("HEADLESS FAIL panel without a smell text must keep the world's smell")
        return 1
    for bad in ("-0.1", "abc", "9"):
        if params_from_text(v, "64", "5", "450,000", "6000", "7", bad)[1] is None:
            print(f"HEADLESS FAIL panel accepted food smell {bad}")
            return 1
    if "OFF" not in smell_text(0.0) or "default" not in smell_text(0.5) or "no effect" not in smell_text(0.5, 1):
        print("HEADLESS FAIL smell text")
        return 1
    if "GB" not in need_line(p0, v):
        print("HEADLESS FAIL memory text")
        return 1
    # new worlds speak plainly: the brain-table room limit, the opening line, one error box
    if memory_need.brain_places() != 2001380:
        print("HEADLESS FAIL brain-table limit")
        return 1
    q, err = params_from_text(v, "200", "1000", "2,441,406", "6000", "7", kind="lowlands")
    if q is not None or not err or "2,001,380" not in err:
        print(f"HEADLESS FAIL panel accepted too much room {err}")
        return 1
    capped, lowered = capped_params(v, recipe.lowlands_params(200))
    if not lowered or capped.capacity != 2001380:
        print("HEADLESS FAIL room filled in not lowered to the brain limit")
        return 1
    v.request_new_world(capped, "lowlands")
    if v.status_msg != "opening a new world of size 200...":
        print(f"HEADLESS FAIL opening line {v.status_msg}")
        return 1
    v.pending = None
    v.open_failed("The new world could not be opened.",
                  "AssertionError: brain table needs more than 4 blocks", "NEW WORLD FAILED")
    if not v.error_box or "AssertionError" in v.error_box["text"] or "AssertionError" in v.status_msg:
        print("HEADLESS FAIL failure not said plainly once")
        return 1
    v.error_box = None
    v.status_msg = ""
    # save / load check (spec v0.4 V4B): through the worker thread, exact state back, bad file refused
    import tempfile
    import kin_tmp; kin_tmp.use()
    spath = os.path.join(tempfile.gettempdir(), "kin_viewer_selftest.kin")

    def through_worker(attr, path):
        v.status_msg = ""
        v.paused = True
        setattr(v, attr, path)
        v.running = True
        th = threading.Thread(target=v.worker, daemon=True)
        th.start()
        t_end = time.time() + 60
        while not v.status_msg and time.time() < t_end:
            time.sleep(0.05)
        v.running = False
        th.join(timeout=5)
        return v.status_msg

    v.paused = True
    for _ in range(3):
        v.single_step()
    t0, parts0, field0, n_hist0 = v.world.t, v.world.get_parts(), v.world.get_field(), len(v.HISTORY)
    msg = through_worker("pending_save", spath)
    if not msg.startswith("saved"):
        print(f"HEADLESS FAIL save: {msg}")
        return 1
    for _ in range(5):
        v.single_step()
    msg = through_worker("pending_load", spath)
    if (not msg.startswith("loaded") or v.world.t != t0 or v.step != t0 or len(v.HISTORY) != n_hist0
            or not np.array_equal(v.world.get_parts(), parts0)
            or not np.array_equal(v.world.get_field(), field0) or not v.paused):
        print(f"HEADLESS FAIL load: {msg}")
        return 1
    keep = v.world
    bad = spath + ".bad"
    with open(bad, "wb") as fh:
        fh.write(b"not a save file")
    msg = through_worker("pending_load", bad)
    if not msg.startswith("LOAD FAILED") or v.world is not keep:
        print(f"HEADLESS FAIL bad file: {msg}")
        return 1
    # rewind check (spec v0.4 V4C): rewind then replay gives EXACTLY the same state (the sim is exact)
    v.paused = True
    t_start = v.world.t
    while v.world.t < t_start + 2 * SNAP_EVERY + 7:
        v.single_step()
    tA, partsA, fieldA = v.world.t, v.world.get_parts(), v.world.get_field()
    if not v.rewind() or v.world.t != t_start + 2 * SNAP_EVERY or not v.paused:
        print(f"HEADLESS FAIL rewind 1: at step {v.world.t}")
        return 1
    if not v.rewind() or v.world.t != t_start + SNAP_EVERY or v.step != v.world.t \
            or (v.HISTORY and v.HISTORY[-1][0] >= v.world.t):
        print(f"HEADLESS FAIL rewind 2: at step {v.world.t}")
        return 1
    while v.world.t < tA:
        v.single_step()
    if not (np.array_equal(v.world.get_parts(), partsA) and np.array_equal(v.world.get_field(), fieldA)):
        print("HEADLESS FAIL rewind replay is not exact")
        return 1
    v.pending_rewind = True                       # the key path: through the worker thread
    v.running = True
    th = threading.Thread(target=v.worker, daemon=True)
    th.start()
    t_end = time.time() + 30
    while v.pending_rewind and time.time() < t_end:
        time.sleep(0.05)
    time.sleep(0.2)
    v.running = False
    th.join(timeout=5)
    if v.world.t >= tA:
        print("HEADLESS FAIL rewind through the worker thread")
        return 1
    os.makedirs(os.path.dirname(v.args.out) or ".", exist_ok=True)
    last.save(v.args.out)
    avg_ms = (sum(ms) / len(ms)) if ms else 0.0
    print(f"HEADLESS OK frames={frames} px={v.px} steps_per_s={v.last_sps:.2f} "
          f"painter={v.painter_name} render_ms={avg_ms:.2f}")
    return 0


def choose_look(v):
    """spec START D: the remembered look, or the opening window with a recommendation. False when that window was closed."""
    v.quality = v.look_painter is not None
    folder = own_folder("saves")
    known = look_choice.load(folder)
    if known is None and v.quality:
        ms = look_choice.measure(v)
        name = v.device_name() or ""
        own = [r[1] for r in memory_need.cards() if " ".join(r[0].lower().split()) == " ".join(name.lower().split())]
        got = look_choice.ask(look_choice.words(name, own[0] if own else None, ms), look_choice.advice(ms),
                              dress=lambda root: viewer_style.dress_start(root, folder))
        if got is None:
            return False
        v.quality = got[0]
        if got[1]:
            look_choice.save(folder, "quality" if got[0] else "performance")
    elif known is not None:
        v.quality = v.quality and known == "quality"
    return True


def main(argv=None, lowlands=False):
    """lowlands (spec START B): a lowlands world of 64 instead of --N, on the turning globe and already running."""
    ap = argparse.ArgumentParser(description="Kinmere live viewer (Phase A)")
    ap.add_argument("--world", choices=["cpu", "gpu"], default="gpu")
    ap.add_argument("--painter", choices=["gpu", "cpu"], default=None,
                    help="frame painter backend (default: gpu for gpu world, "
                    "else cpu)")
    ap.add_argument("--N", type=int, default=128)
    ap.add_argument("--F", type=int, default=4)
    ap.add_argument("--n0", type=int, default=5)
    ap.add_argument("--cap", type=int, default=450000)
    ap.add_argument("--brains", type=int, default=1, choices=[0, 1],
                    help="1 = every creature has a brain (default since the v0.5 impact study, "
                    "runs/IMPACT-STUDY.md); 0 = the v0.4 world (the control group)")
    ap.add_argument("--brain-H", type=int, default=64, dest="brain_H",
                    help="hidden neurons per brain (memory size)")
    ap.add_argument("--brain-gain", type=int, default=0, dest="brain_gain",
                    help="size-fair wiring of new brains: loop gain x100 (0 = off; 90 = every size starts near 0.9; spec v0.6 F1)")
    ap.add_argument("--brain-senses", type=int, default=0, choices=(0, 1, 2), dest="brain_senses",
                    help="senses ladder stage: 0 = S0 random number only, 1 = S1 + food slope, 2 = S1 with a random "
                    "sign (scrambled control) (GPU worlds only; spec v0.6 C1, LS1 B1)")
    ap.add_argument("--brain-noise", type=int, default=127, dest="brain_noise",
                    help="size of the slot-0 random number 0..127 (127 = today; GPU only; spec LS1 B2)")
    ap.add_argument("--brain-round", type=int, default=0, choices=(0, 1), dest="brain_round",
                    help="brain activations: 0 = floor (today), 1 = round to nearest (GPU only; spec LS1 B3)")
    ap.add_argument("--brain-const", type=int, default=0, dest="brain_const",
                    help="constant input in sense slot 3, 0..127 (0 = today; GPU only; spec LS1 B4)")
    ap.add_argument("--sense-shift", type=int, default=10, dest="sense_shift",
                    help="slope sense = |slope| >> shift (10 = today; GPU only; spec LS1 B5)")
    ap.add_argument("--brain-table", default="", dest="brain_table",
                    help="sense table rows, e.g. \"0 noise size=127; 1 slope_u food; 2 slope_v food\" "
                    "(empty = from the sense settings above; GPU only; spec FP1 S1, gpu/senses.py)")
    ap.add_argument("--energy-cap", type=float, default=0.0, dest="energy_cap",
                    help="most energy a creature can hold, x split_at (0 = no cap = today; 4 = spec FP1 D10; GPU only)")
    ap.add_argument("--taxis", type=float, default=0.5, dest="taxis",
                    help="food smell = the built-in pull toward food (world option taxis_gain): 0 = off (no built-in "
                    "survival instinct), 0.5 = today's default; NO effect with brains on, the brain push replaces it (Owner toggle 12/13)")
    ap.add_argument("--sun", type=float, default=6000.0,
                    help="total sunlight (planet total; built-in default 4000)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--pct", type=float, default=99.9)
    ap.add_argument("--px", type=int, default=0)
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--menutest", action="store_true",
                    help="self-test: click every menu item by code, print MENUTEST OK/FAIL")
    ap.add_argument("--frames", type=int, default=5)
    ap.add_argument("--out", default="snaps/viewer_last.png")
    args = ap.parse_args(argv)
    args.lowlands = lowlands
    if lowlands:
        args.N = 64
    v = Viewer(args, root=None)
    if lowlands:
        v.view, v.paused = "sphere", False
        v.speed_idx = LEVELS.index(100)
        v.rate_cap = LEVELS[v.speed_idx]
        if not choose_look(v):
            return 0
    if args.headless:
        return run_headless(v, args.frames)
    run_gui(v)
    return 0 if getattr(v, "menutest_ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())