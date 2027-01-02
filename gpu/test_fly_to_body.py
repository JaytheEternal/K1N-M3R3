# test_fly_to_body.py -- clicking "The largest body has N members." flies the camera to that body.
# The maths and the flight need no window and no graphics card, so they are tested here directly.
# Run: python -B test_fly_to_body.py   -> prints FLY TO BODY OK
import math
import sys
import types

import numpy as np

import globe_geom as gg
import readout
import viewer

BAD = []


def check(name, ok):
    print("OK  " if ok else "FAIL", name, flush=True)
    if not ok:
        BAD.append(name)


def close(a, b, tol=1e-9):
    return abs(float(a) - float(b)) <= tol


def direction(lon_deg, lat_deg):
    lon, lat = math.radians(lon_deg), math.radians(lat_deg)
    return np.array([math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)])


def fake(view="net", **kw):
    """A Viewer with only the camera fields, no world and no window: the flight must work paused."""
    v = viewer.Viewer.__new__(viewer.Viewer)
    v.look_painter = None
    v.world, v.view, v.paused = None, view, True
    v.zoom, v.cx, v.cy, v.yaw, v.pitch = 1.0, 0.5, 0.5, 60.0, 20.0
    v.auto_rotate, v.draw_now, v.current_frame = True, False, None
    v.pending_fly, v.fly_found, v.fly, v.fly_gen = False, None, None, 0
    v.hold_dir, v.picture_sun = None, None
    for name, value in kw.items():
        setattr(v, name, value)
    return v


def found(v, centre, radius, sun=(1.0, 0.0, 0.0)):
    v.request_fly()
    v.fly_found = (v.fly_gen, np.asarray(centre, float), float(radius), np.asarray(sun, float))


def main():
    # Only that sentence is split out, and the words join back to the readout exactly.
    now = dict(step=8600, day_steps=4300, ways=[1000, 0, 0, 0, 0], largest=380, tied=380, shut=True)
    sentences = readout.sentences(now)
    before, link, after = viewer.split_readout(sentences)
    check("the largest-body sentence alone is the link",
          link == "The largest body has 380 members." and before + link + after == " ".join(sentences)
          and after == " Sharing is off." and "380" not in before)
    plain = readout.sentences(dict(now, largest=None, tied=None, shut=False))
    check("no largest-body sentence, no link",
          viewer.split_readout(plain) == (" ".join(plain), "", "") and viewer.split_readout([]) == ("", "", ""))

    # The largest body, ties to the lowest creature slot, and no body of two or more.
    body = np.array([0, 0, 2, 2, 4, -1])
    size = np.array([2, 2, 2, 2, 1, 0])
    keep = (body.copy(), size.copy())
    check("a tie goes to the lowest slot", viewer.largest_body(body, size) == 0)
    check("the largest body wins over a lower slot",
          viewer.largest_body([0, 0, 2, 2, 2], [2, 2, 3, 3, 3]) == 2)
    check("no body of two or more is None, not an error",
          viewer.largest_body([0, 1, -1], [1, 1, 0]) is None and viewer.largest_body([], []) is None)
    check("largest_body leaves its inputs alone",
          np.array_equal(body, keep[0]) and np.array_equal(size, keep[1]))

    # Centres are mean directions, so edges do not pull them to the wrong side of the globe.
    dirs = np.array([direction(179, 0), direction(-179, 0)])
    keep = dirs.copy()
    centre, radius = viewer.body_centre(dirs)
    check("a body across the map edge centres on the edge",
          close(abs(math.degrees(math.atan2(centre[1], centre[0]))), 180.0, 1e-6)
          and close(radius, math.radians(1), 1e-9) and np.array_equal(dirs, keep))
    edge = gg.pos_to_dir([0, 1], [64 * 65536 - 32768, 32768], [32 * 65536, 32 * 65536], 64 * 65536)
    centre, radius = viewer.body_centre(edge)
    check("a body across a cube-face edge centres on the edge",
          close(math.degrees(math.atan2(centre[1], centre[0])), 45.0, 0.01) and radius < 0.02)
    check("no members, no centre", viewer.body_centre([]) is None and viewer.body_centre([[0, 0, 0]]) is None)
    centre, radius = viewer.body_centre([[1, 0, 0], [-1, 0, 0]])
    check("a body all round the globe centres on a member",
          np.allclose(centre, [1, 0, 0]) and close(radius, math.pi))

    # Where a direction sits in each view.
    places = {0: (0.375, 0.5), 1: (0.625, 0.5), 2: (0.875, 0.5),
              3: (0.125, 0.5), 4: (0.375, 1 / 6), 5: (0.375, 5 / 6)}
    check("net centres of the six faces",
          all(np.allclose(viewer.net_centre(gg.FRAMES[f, 0]), places[f]) for f in range(6)))
    check("the net edge between faces 0 and 1 is continuous",
          np.allclose(viewer.net_centre(direction(45, 0)), (0.5, 0.5)))
    check("map centres", np.allclose(viewer.map_centre([1, 0, 0]), (0.5, 0.5))
          and np.allclose(viewer.map_centre([0, 1, 0]), (0.75, 0.5))
          and np.allclose(viewer.map_centre([-1, 0, 0]), (1.0, 0.5))
          and np.allclose(viewer.map_centre([0, 0, 1]), (0.5, 0.0)))

    # Sphere yaw is measured from the sun as it is now.
    check("sphere angles from the sun",
          np.allclose(viewer.sphere_angles(direction(30, 20), [1, 0, 0]), (30, 20))
          and np.allclose(viewer.sphere_angles([1, 0, 0], [0, 1, 0]), (-90, 0))
          and np.allclose(viewer.sphere_angles(direction(170, 0), direction(-170, 0)), (-20, 0)))
    d, sun = direction(-123, 41), direction(77, -5)
    yaw, pitch = viewer.sphere_angles(d, sun)
    az = math.atan2(sun[1], sun[0]) + math.radians(yaw)
    aimed = [math.cos(math.radians(pitch)) * math.cos(az),
             math.cos(math.radians(pitch)) * math.sin(az), math.sin(math.radians(pitch))]
    check("sphere angles aim the camera at the body", np.allclose(aimed, d))
    check("sphere direction undoes sphere angles",
          np.allclose(viewer.sphere_direction(yaw, pitch, sun), d)
          and np.allclose(viewer.sphere_direction(30, 20, [1, 0, 0]), direction(30, 20)))
    check("a flight direction follows the great circle, even from opposite the body",
          np.allclose(viewer.fly_direction(direction(0, 0), direction(90, 0), 0.5), direction(45, 0))
          and np.allclose(viewer.fly_direction(direction(0, 0), direction(180, 0), 1.0), direction(180, 0))
          and close(float(np.linalg.norm(viewer.fly_direction(direction(0, 0), direction(180, 0), 0.5))), 1.0)
          and np.allclose(viewer.fly_direction(direction(10, 20), direction(10, 20), 0.5), direction(10, 20)))

    # Zoom fits the body, with room round it, and never passes zoom_max.
    check("fly zoom fits each view",
          close(viewer.fly_zoom("map", 0.1, 100), math.pi / 0.25)
          and close(viewer.fly_zoom("net", 0.1, 100), 3 * math.pi / 0.5)
          and close(viewer.fly_zoom("sphere", 0.1, 100), 1 / math.sin(0.125)))
    check("fly zoom is capped and floored",
          viewer.fly_zoom("net", 0.0, 16) == 16 and viewer.fly_zoom("map", 1e-9, 16) == 16
          and all(viewer.fly_zoom(view, 10, 16) == 1 for view in ("net", "map", "sphere"))
          and viewer.fly_zoom("map", 0.2, 100) < viewer.fly_zoom("map", 0.1, 100))
    target = viewer.fly_target("sphere", direction(30, 89.5), 0.1, 16, [1, 0, 0])
    check("a sphere target is centred, pitch within the drag limit",
          target["cx"] == target["cy"] == 0.5 and target["pitch"] == 89.0 and target["zoom"] <= 16)
    check("a net target leaves yaw and pitch alone",
          viewer.fly_target("net", [1, 0, 0], 0.1, 16, [1, 0, 0])["yaw"] is None)

    # One step of a flight: eased, zoom by ratio, the short way round.
    start = dict(cx=0.1, cy=0.2, zoom=2.0, yaw=350.0, pitch=0.0)
    goal = dict(cx=0.5, cy=0.5, zoom=8.0, yaw=10.0, pitch=20.0)
    keep = (dict(start), dict(goal))
    mid = viewer.fly_step(start, goal, 0.5, "sphere")
    check("a flight eases and zooms by ratio",
          viewer.fly_step(start, goal, 0, "sphere") == start
          and close(mid["yaw"], 360.0) and close(mid["zoom"], 4.0) and close(mid["cy"], 0.35)
          and close(viewer.fly_step(start, goal, 1, "sphere")["yaw"], 370.0)
          and viewer.fly_step(start, goal, 2, "sphere")["zoom"] == 8.0
          and (start, goal) == keep)
    check("sphere yaw turns the short way back",
          close(viewer.fly_step(dict(start, yaw=10.0), dict(goal, yaw=350.0), 0.5, "sphere")["yaw"], 0.0))
    across = viewer.fly_step(dict(start, cx=0.95), dict(goal, cx=0.05), 0.5, "map")
    check("map cx crosses the edge the short way, net cx does not wrap",
          close(across["cx"], 0.0) and close(viewer.fly_step(dict(start, cx=0.95), dict(goal, cx=0.05), 1, "map")["cx"], 0.05)
          and close(viewer.fly_step(dict(start, cx=0.95), dict(goal, cx=0.05), 0.5, "net")["cx"], 0.5))
    zooms = [viewer.fly_step(dict(start, zoom=1.0), dict(goal, zoom=16.0), t / 20, "net")["zoom"] for t in range(21)]
    check("zoom never passes the target", max(zooms) <= 16.0 and zooms == sorted(zooms))

    # A whole flight on the sphere, while paused, and no following afterwards.
    v = fake("sphere", yaw=350.0, pitch=0.0)
    found(v, direction(10, 20), 0.0)
    check("a paused sphere flight starts where the camera is",
          v.advance_fly(100.0) and v.yaw == 350.0 and v.zoom == 1.0 and not v.auto_rotate)
    v.advance_fly(100.5)
    check("half way there in half a second", close(v.yaw, 360.0) and close(v.pitch, 10.0) and close(v.zoom, 4.0))
    v.advance_fly(101.0)
    landed = (v.cx, v.cy, v.zoom, v.yaw % 360, v.pitch)
    check("it lands on the body in about a second, as close as zoom_max allows",
          np.allclose(landed, (0.5, 0.5, 16.0, 10.0, 20.0)) and v.fly is None)
    check("it does not follow the body afterwards",
          not v.advance_fly(102.0) and np.allclose((v.cx, v.cy, v.zoom, v.yaw % 360, v.pitch), landed)
          and np.allclose(v.hold_dir, direction(10, 20)))

    # A flight on the sphere while the world runs: the sun moves every step, so the yaw must be
    # aimed with each picture's sun. 60 steps of flight, then 300 steps holding the landing spot.
    centre = direction(60, 20)
    start_dir = direction(0, 0)
    v = fake("sphere", yaw=0.0, pitch=0.0)
    found(v, centre, 0.0, sun=direction(0, 0))
    worst = 0.0
    for step in range(61):                  # the sun turns half a degree a step, 30 degrees in the flight
        sun = direction(0.5 * step, 0)
        v.advance_fly(step / 60.0, sun)
        spot = viewer.fly_direction(start_dir, centre, viewer.fly_ease(step / 60.0))
        aimed = viewer.sphere_direction(v.yaw, v.pitch, sun)
        worst = max(worst, math.degrees(math.acos(max(-1.0, min(1.0, float(aimed @ spot))))))
    check("a sphere flight stays on target while the sun moves 60 steps",
          worst < 1e-6 and v.fly is None and np.allclose(v.hold_dir, centre) and close(v.zoom, 16.0))
    worst = 0.0
    for step in range(61, 361):             # 300 more steps, another 150 degrees of sun
        sun = direction(0.5 * step, 0)
        v.advance_fly(step / 60.0, sun)
        aimed = viewer.sphere_direction(v.yaw, v.pitch, sun)
        worst = max(worst, math.degrees(math.acos(max(-1.0, min(1.0, float(aimed @ centre))))))
    check("after landing the spot stays in the middle for 300 more steps",
          worst < 1e-6 and v.fly is None and np.allclose(v.hold_dir, centre)
          and close(v.zoom, 16.0) and (v.cx, v.cy) == (0.5, 0.5) and not v.auto_rotate)

    # With auto-rotate off the globe holds still always, not only after a flight: no flight,
    # the sun moving 60 steps and then 300 more, the ground in the middle stays in the middle.
    ground = direction(25, 15)
    v = fake("sphere", yaw=25.0, pitch=15.0, picture_sun=direction(0, 0))
    v.set_auto_rotate(False)
    worst = 0.0
    for step in range(361):
        sun = direction(0.5 * step, 0)
        v.picture_sun = sun
        v.advance_fly(step / 60.0, sun)
        aimed = viewer.sphere_direction(v.yaw, v.pitch, sun)
        worst = max(worst, math.degrees(math.acos(max(-1.0, min(1.0, float(aimed @ ground))))))
    check("auto-rotate off, no flight: the ground stays in the middle for 60 and 300 more steps",
          worst < 1e-6 and np.allclose(v.hold_dir, ground) and v.fly is None)

    # Zooming towards the mouse, away from the middle, keeps the place under the mouse under
    # it (the same frame point), keeps the hold, and then nothing slides.
    v = fake("sphere", yaw=25.0, pitch=15.0, zoom=2.0, picture_sun=direction(0, 0),
             current_frame=types.SimpleNamespace(size=(300, 300)))
    v.set_auto_rotate(False)
    fx, fy = 0.75, 0.25
    def frame_point(v):
        return (v.cx + (fx - 0.5) / v.zoom, v.cy + (fy - 0.5) / v.zoom)
    before = frame_point(v)
    v.zoom_at(2.0, fx, fy)
    zoomed = frame_point(v)
    v.zoom_at(0.5, fx, fy)
    check("zoom in and out towards the mouse keeps the ground under it and the hold",
          np.allclose(before, zoomed) and np.allclose(before, frame_point(v))
          and np.allclose(v.hold_dir, ground) and close(v.zoom, 2.0))
    held = (v.cx, v.cy, v.zoom)
    for step in range(1, 61):
        sun = direction(0.5 * step, 0)
        v.picture_sun = sun
        v.advance_fly(step / 60.0, sun)
    check("after zooming towards the mouse, nothing slides",
          (v.cx, v.cy, v.zoom) == held
          and np.allclose(viewer.sphere_direction(v.yaw, v.pitch, direction(30, 0)), ground))

    # After a drag, the new ground is held; the pan keys move the crop and then it holds too.
    v = fake("sphere", yaw=25.0, pitch=15.0, zoom=2.0, picture_sun=direction(0, 0))
    v.set_auto_rotate(False)
    v.turn(40, -20)
    dragged = viewer.sphere_direction(v.yaw, v.pitch, direction(0, 0))
    v.pan(0.1, -0.1)
    crop = (v.cx, v.cy)
    for step in range(1, 61):
        sun = direction(0.5 * step, 0)
        v.picture_sun = sun
        v.advance_fly(step / 60.0, sun)
    check("after a drag and a pan, the new ground is held",
          np.allclose(v.hold_dir, dragged) and (v.cx, v.cy) == crop
          and np.allclose(viewer.sphere_direction(v.yaw, v.pitch, direction(30, 0)), dragged))

    # After a flight and then a zoom, the body's spot is still held.
    v = fake("sphere", yaw=0.0, pitch=0.0, current_frame=types.SimpleNamespace(size=(300, 300)))
    found(v, centre, 0.0, sun=direction(0, 0))
    v.advance_fly(0.0, direction(0, 0))
    v.advance_fly(1.0, direction(30, 0))
    v.picture_sun = direction(30, 0)
    v.zoom_at(0.5, 0.75, 0.25)
    crop = (v.cx, v.cy, v.zoom)
    for step in range(61, 121):
        sun = direction(0.5 * step, 0)
        v.picture_sun = sun
        v.advance_fly(step / 60.0, sun)
    check("after a flight and then a zoom, the body's spot is still held",
          np.allclose(v.hold_dir, centre) and (v.cx, v.cy, v.zoom) == crop
          and np.allclose(viewer.sphere_direction(v.yaw, v.pitch, direction(60, 0)), centre))

    # Turning auto-rotate off, then on, never makes the picture jump; while it is on, yaw
    # changes exactly as before (the window loop adds TURN degrees a second, and advance_fly
    # does not aim the camera).
    v = fake("sphere", yaw=25.0, pitch=15.0, picture_sun=direction(0, 0))
    yaw0 = v.yaw
    for step in range(1, 61):
        sun = direction(0.5 * step, 0)
        v.picture_sun = sun
        v.advance_fly(step / 60.0, sun)
        v.yaw = (v.yaw + viewer.TURN / 60.0) % 360
    check("auto-rotate on: yaw changes exactly as before, with no hold",
          close(v.yaw, yaw0 + viewer.TURN) and v.hold_dir is None)
    v.set_auto_rotate(False)
    off_yaw, off_pitch = v.yaw, v.pitch
    off_ground = viewer.sphere_direction(off_yaw, off_pitch, direction(30, 0))
    v.advance_fly(2.0, direction(60, 0))
    check("turning auto-rotate off holds the ground in the middle, without a jump",
          close(off_yaw, yaw0 + viewer.TURN) and np.allclose(v.hold_dir, off_ground)
          and np.allclose(viewer.sphere_direction(v.yaw, v.pitch, direction(60, 0)), off_ground))
    on_yaw, on_pitch = v.yaw, v.pitch
    v.set_auto_rotate(True)
    check("turning auto-rotate on starts turning from there, without a jump",
          (v.yaw, v.pitch) == (on_yaw, on_pitch) and v.hold_dir is None)

    # Reset goes to the usual starting view for the sun at that moment, then holds there;
    # leaving the sphere and coming back shows the same ground as before.
    v = fake("sphere", yaw=25.0, pitch=15.0, zoom=4.0, cx=0.6, cy=0.4,
             picture_sun=direction(30, 0))
    v.set_auto_rotate(False)
    v.reset_camera()
    start_ground = viewer.sphere_direction(viewer.sg.SPHERE_YAW, viewer.sg.SPHERE_PITCH, direction(30, 0))
    v.advance_fly(1.0, direction(60, 0))
    check("reset goes to the starting view for the sun then, and holds there",
          (v.zoom, v.cx, v.cy) == (1.0, 0.5, 0.5) and np.allclose(v.hold_dir, start_ground)
          and np.allclose(viewer.sphere_direction(v.yaw, v.pitch, direction(60, 0)), start_ground))
    v.toggle_view()
    v.toggle_view()
    v.toggle_view()
    v.advance_fly(2.0, direction(90, 0))
    check("leaving the sphere and coming back shows the same ground",
          v.view == "sphere" and np.allclose(v.hold_dir, start_ground)
          and np.allclose(viewer.sphere_direction(v.yaw, v.pitch, direction(90, 0)), start_ground))

    # The CPU painter path also gets the picture's sun, and aims with it.
    v = fake("sphere", yaw=0.0, pitch=0.0, painter_name="cpu", pct=50, px=1, hue="way",
             dims={"world": 1.0, "data": 0.5}, look="data",
             world=types.SimpleNamespace(p=types.SimpleNamespace(N=64), t=7))
    v.set_auto_rotate(False, sun=direction(0, 0))
    v.hold_dir = centre
    seen = {}
    render, sun_vector = viewer.sg.render, viewer.gc.sun_vector
    viewer.sg.render = lambda *a, **k: seen.update(k) or "frame"
    viewer.gc.sun_vector = lambda p, t: direction(30, 0)
    try:
        frame = v.render_frame()
    finally:
        viewer.sg.render, viewer.gc.sun_vector = render, sun_vector
    check("the CPU painter path sets picture_sun and aims with it",
          frame == "frame" and np.allclose(v.picture_sun, direction(30, 0))
          and np.allclose(viewer.sphere_direction(seen["yaw"], seen["pitch"], direction(30, 0)), centre))

    v = fake("net")
    found(v, [1, 0, 0], 0.1)
    v.advance_fly(0.0)
    v.advance_fly(1.0)
    check("a net flight lands centred at zoom_max",
          np.allclose((v.cx, v.cy, v.zoom), (0.375, 0.5, 16.0)) and v.yaw == 60.0 and v.pitch == 20.0)
    v = fake("map")
    found(v, [-1, 0, 0], 0.01)
    v.advance_fly(0.0)
    v.advance_fly(1.0)
    check("a map-edge body lands as central as the crop allows",
          close(v.cx, 1 - 0.5 / 16) and close(v.cy, 0.5) and close(v.zoom, 16.0))

    # Dragging, the wheel and the other camera keys stop a flight; a stale find is dropped.
    for name, act in (("pan", lambda v: v.pan(0.1, 0.0)), ("zoom", lambda v: v.zoom_at(1.25)),
                      ("turn", lambda v: v.turn(10, 0)), ("reset", lambda v: v.reset_view())):
        v = fake("sphere", yaw=350.0, pitch=0.0)
        found(v, direction(10, 20), 0.0)
        v.advance_fly(0.0)
        v.advance_fly(0.2)
        act(v)
        check(name + " stops the flight", v.fly is None and not v.advance_fly(0.4))
    v = fake()
    v.request_fly()
    stale = (v.fly_gen, np.array([1.0, 0, 0]), 0.0, np.array([1.0, 0, 0]))
    v.cancel_fly()
    v.fly_found = stale
    check("a cancelled request never starts a flight",
          not v.advance_fly(0.0) and (v.cx, v.cy, v.zoom) == (0.5, 0.5, 1.0) and not v.pending_fly)
    v = fake()
    v.world = object()                      # a click must not read the world in the window thread
    v.request_fly()
    check("a click only leaves a request", v.pending_fly and v.fly is None)
    v = fake("net")
    found(v, [1, 0, 0], 0.1)
    v.advance_fly(0.0)
    v.view = "map"
    check("changing view stops the flight", not v.advance_fly(0.2) and v.fly is None)

    # A rewind cancels a flight: this fails if the cancel_fly() line in rewind() is removed.
    import collections
    v = fake("sphere", yaw=0.0, pitch=0.0)
    found(v, direction(60, 20), 0.0, sun=direction(0, 0))
    v.advance_fly(0.0, direction(0, 0))
    v.advance_fly(0.2, direction(6, 0))
    v.picture_sun = direction(6, 0)         # the sun of the picture being shown, as the worker left it
    v.rewind_on = True
    v.world = types.SimpleNamespace()
    v.snaps = types.SimpleNamespace(rewind=lambda world: 10)
    v.HISTORY, v.readings = collections.deque(), collections.deque()
    v.next_reading, v.next_snap, v.status_msg, v.step = 0.0, 0, "", 0
    ground = viewer.sphere_direction(v.yaw, v.pitch, direction(6, 0))
    check("a rewind cancels a flight and keeps the ground although the sun jumps",
          v.fly is not None and v.rewind() and v.fly is None and v.paused
          and np.allclose(v.hold_dir, ground)
          and not v.advance_fly(0.4, direction(120, 0))
          and np.allclose(viewer.sphere_direction(v.yaw, v.pitch, direction(120, 0)), ground))

    # The worker finds the body: a tie, across a cube-face edge, read-only.
    cap = 20
    rows = max(viewer.gc.ROW_ALIVE, viewer.gc.ROW_FACE, viewer.gc.ROW_PU, viewer.gc.ROW_PV) + 1
    parts = np.zeros((rows, cap), np.uint32)
    parts[viewer.gc.ROW_ALIVE, :13] = 1
    parts[viewer.gc.ROW_PV, :] = 32 * 65536
    for slot in (3, 4, 5):                  # across the edge between faces 0 and 1
        parts[viewer.gc.ROW_FACE, slot] = 0 if slot < 5 else 1
        parts[viewer.gc.ROW_PU, slot] = 64 * 65536 - 32768 if slot < 5 else 32768
    bond = np.full((cap, 6), 0xFFFFFFFF, np.uint32)
    for i, j in ((0, 1), (3, 4), (4, 5), (10, 11), (11, 12)):
        bond[i, np.flatnonzero(bond[i] == 0xFFFFFFFF)[0]] = j
        bond[j, np.flatnonzero(bond[j] == 0xFFFFFFFF)[0]] = i
    keep = (parts.copy(), bond.copy())
    world = types.SimpleNamespace(bond_on=True, p=types.SimpleNamespace(N=64), t=0,
                                  get_parts=lambda: parts, bonds=lambda: bond)
    sun_vector = viewer.gc.sun_vector
    viewer.gc.sun_vector = lambda p, t: np.array([0.0, 1.0, 0.0])
    try:
        v = fake("net", world=world)
        centre, radius, sun = v.find_largest_body()
        check("the worker finds the tied largest body with the lowest slot, across the edge",
              close(math.degrees(math.atan2(centre[1], centre[0])), 45.0, 0.5)   # two members one side of the edge, one the other
              and radius < 0.03
              and np.allclose(sun, [0, 1, 0])
              and np.array_equal(parts, keep[0]) and np.array_equal(bond, keep[1]))
        v.request_fly()
        v.run_fly_request(v.fly_gen)
        v.advance_fly(0.0)
        v.advance_fly(1.0)
        check("request, worker and flight land on that body",
              close(v.cx, 0.5, 0.01) and close(v.cy, 0.5, 1e-6) and v.fly is None)
        bond[:] = 0xFFFFFFFF
        check("no body of two or more: the worker finds nothing and gives no error",
              v.find_largest_body() is None)
        world.bond_on = False
        check("a world without bonds finds nothing", v.find_largest_body() is None)
    finally:
        viewer.gc.sun_vector = sun_vector
    check("no world finds nothing", fake(world=None).find_largest_body() is None)

    print("FLY TO BODY OK" if not BAD else "FLY TO BODY FAILED %d" % len(BAD))
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
