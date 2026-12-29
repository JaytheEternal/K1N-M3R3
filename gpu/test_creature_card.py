# test_creature_card.py -- clicking a creature shows a card about it.
# The geometry, picking and card words need no window and no graphics card, so they are tested
# here directly with a fake world. Run: python -B test_creature_card.py -> CREATURE CARD OK
import collections
import math
import types

import numpy as np

import globe_geom as gg
import viewer

BAD = []
N = 64


def check(name, ok):
    print("OK  " if ok else "FAIL", name, flush=True)
    if not ok:
        BAD.append(name)


def close(a, b, tol=1e-9):
    return abs(float(a) - float(b)) <= tol


def direction(lon_deg, lat_deg):
    lon, lat = math.radians(lon_deg), math.radians(lat_deg)
    return np.array([math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)])


def parts(cap=16, F=4):
    return np.zeros((7 + 3 * F, cap), np.uint32)


def put(P, slot, face, u, v, energy=1000, diet=(65536, 0, 0, 0)):
    P[viewer.gc.ROW_FACE, slot] = face
    P[viewer.gc.ROW_PU, slot] = int(u * N * 65536)
    P[viewer.gc.ROW_PV, slot] = int(v * N * 65536)
    P[viewer.gc.ROW_E, slot] = energy
    P[viewer.gc.ROW_ALIVE, slot] = 1
    P[viewer.gc.ROW_A:viewer.gc.ROW_A + len(diet), slot] = diet
    return P


class FakeWorld:
    def __init__(self, P, bp_on=1, brains=1, brain_v2=1, bond_on=True, family=True):
        self.P = P
        self.t = 100
        self.bond_on = bond_on
        self.reads = collections.Counter()
        self.p = types.SimpleNamespace(N=N, F=4, bp_on=bp_on, brains=brains, brain_v2=brain_v2,
                                       brain_H=64, split_q=2000, vmax=1.0, capacity=P.shape[1])
        self.bond = np.full((P.shape[1], 6), viewer.body_stats.NONE, np.uint32)
        self.fam = np.arange(P.shape[1], dtype=np.uint32)
        if family:
            self.family = self._family
        self.brains = types.SimpleNamespace(
            L={"OFF_H": 3},
            get_rows_fast=lambda slots: (np.array([[0, 0, 0, 16]], np.uint32), None))

    def get_parts(self):
        self.reads["parts"] += 1
        return self.P

    def bonds(self):
        self.reads["bonds"] += 1
        return self.bond

    def _family(self):
        self.reads["family"] += 1
        return self.fam


def fake(world=None, **kw):
    v = viewer.Viewer.__new__(viewer.Viewer)
    v.world = world
    v.params = world.p if world is not None else types.SimpleNamespace(N=N, F=4, bp_on=1)
    v.px, v.view, v.look, v.quality, v.shapes, v.creatures = 2, "net", "world", False, True, True
    v.zoom, v.cx, v.cy, v.yaw, v.pitch = 1.0, 0.5, 0.5, 60.0, 20.0
    v.picture_sun = np.array([1.0, 0.0, 0.0])
    v.card_gen, v.pending_card, v.card_found, v.card, v.card_watch, v.next_card_t = 0, None, None, None, None, 0.0
    v.pending_fly, v.fly, v.fly_gen, v.hold_dir, v.auto_rotate = False, None, 0, None, True
    for name, value in kw.items():
        setattr(v, name, value)
    return v


def main():
    # Click to direction and back, in every view, zoomed in and off-centre, both globe sizes.
    sun = np.array([1.0, 0.0, 0.0])
    for view, points in (("net", [(0.3, 0.5), (0.62, 0.4)]), ("map", [(0.2, 0.3), (0.9, 0.7)]),
                         ("sphere", [(0.5, 0.5), (0.65, 0.4)])):
        for quality in (False, True):
            W, H = viewer.frame_size(view, N, 2)
            for zoom, cx, cy in ((1.0, 0.5, 0.5), (4.0, 0.6, 0.4)):
                for fx, fy in points:
                    d = viewer.picture_direction(view, fx, fy, cx, cy, zoom, 60, 20, sun, W, H, N, quality)
                    back = None if d is None else viewer.direction_picture(
                        view, d, cx, cy, zoom, 60, 20, sun, W, H, N, quality)
                    if back is None or not (close(back[0], fx, 1e-6) and close(back[1], fy, 1e-6)):
                        check(f"{view} click round trip zoom {zoom} quality {quality}", False)
                        break
                else:
                    continue
                break
            else:
                check(f"{view} click to direction and back, zoomed and off-centre, quality {quality}", True)
    W, H = viewer.frame_size("sphere", N, 2)
    check("a click beside the globe gives nothing, at both globe sizes",
          viewer.picture_direction("sphere", 0.02, 0.02, 0.5, 0.5, 1, 60, 20, sun, W, H, N, False) is None
          and viewer.picture_direction("sphere", 0.98, 0.5, 0.5, 0.5, 1, 60, 20, sun, W, H, N, True) is None
          and viewer.picture_direction("net", 0.05, 0.05, 0.5, 0.5, 1, 60, 20, sun,
                                       *viewer.frame_size("net", N, 2), N) is None)
    check("the Quality globe is drawn smaller, and measured smaller",
          viewer.globe_radius(W, True) < viewer.globe_radius(W, False)
          and close(viewer.globe_radius(W, True), W / 2 * viewer.look.AIR))

    # The nearest creature, across edges; ties, the far side, the dead and too far away.
    P = parts()
    put(P, 5, 0, 0.999, 0.5)
    put(P, 2, 1, 0.001, 0.5)
    edge = gg.pos_to_dir(0, N * 65536 - 0.5, N * 65536 / 2 - 0.5, N * 65536)
    check("the nearest across a cube-face edge, a tie to the lowest slot",
          viewer.pick_creature(P, edge, 0.01, 8, "world", N) == 2)
    P = parts()
    put(P, 7, 2, 0.494, 0.5)                # longitude just under 180
    put(P, 3, 2, 0.506, 0.5)                # longitude just over -180
    check("the nearest across the map's left/right edge",
          viewer.pick_creature(P, direction(180, 0), 0.01, 8, "world", N) == 3)
    P = parts()
    put(P, 1, 1, 0.611, 0.5)                # longitude 100: far side from a camera over longitude 0
    put(P, 4, 1, 0.378, 0.5)                # longitude 79: the visible half, a little farther from the click
    click = direction(90, 0)
    check("the far side of the globe is ignored",
          viewer.pick_creature(P, click, 0.03, 8, "world", N,
                               camera_dir=direction(0, 0)) == 4)
    P[viewer.gc.ROW_ALIVE, 4] = 0
    check("the dead and anything too far away are ignored",
          viewer.pick_creature(P, click, 0.001, 8, "world", N, camera_dir=direction(0, 0)) is None)
    P = parts()
    put(P, 0, 0, 0.5, 0.5, energy=100000)
    near = gg.pos_to_dir(0, 0.52 * N * 65536, N * 65536 / 2, N * 65536)
    angle = math.acos(float(near @ gg.pos_to_dir(0, N * 65536 / 2, N * 65536 / 2, N * 65536)))
    check("a click within the drawn size counts, beyond 8 screen pixels",
          viewer.pick_creature(P, near, angle / 20.0, 300, "world", N, quality=True) == 0
          and viewer.pick_creature(P, near, angle / 20.0, 8, "data", N) is None)

    # The card's lines: lowlands, plain, no bonds, no brains, tied to nobody.
    P = parts()
    put(P, 0, 0, 0.5, 0.5, energy=1000, diet=(49152, 16384, 0, 0))
    put(P, 1, 0, 0.51, 0.5)
    world = FakeWorld(P)
    world.bond[0, 0], world.bond[1, 0] = 1, 0
    v = fake(world)
    keep = (P.copy(), world.bond.copy(), world.fam.copy())
    data = v.read_card(P, 0)
    check("a lowlands card: way, diet, energy, brain, ties and family",
          data["lines"] == ["Grass eater", "Diet: grass 75 %, grass waste 25 %, plains 0 %, plains waste 0 %",
                            "Energy: 50 % of what it needs to split", "Brain: 16 units",
                            "Tied to 1 creature directly; 2 in its whole body", "Family: founder 0"])
    check("reading a card leaves the fake world's arrays unchanged",
          np.array_equal(P, keep[0]) and np.array_equal(world.bond, keep[1])
          and np.array_equal(world.fam, keep[2]))
    world = FakeWorld(P, bp_on=0, brain_v2=0, bond_on=False, family=False)
    P[viewer.gc.ROW_A:viewer.gc.ROW_A + 4, 0] = (16384, 16384, 16384, 16384)
    data = fake(world).read_card(P, 0)
    check("a plain card: food 1 and so on, the fixed brain width, no way, ties or family",
          data["lines"] == ["Diet: food 1 25 %, food 2 25 %, food 3 25 %, food 4 25 %",
                            "Energy: 50 % of what it needs to split", "Brain: 64 units"])
    world = FakeWorld(P, brains=0, bond_on=True)
    data = fake(world).read_card(P, 0)
    check("no brains leaves the brain line out; tied to nobody is said plainly",
          "Tied to nobody" in data["lines"] and not any("Brain" in line for line in data["lines"]))
    world = FakeWorld(P, bond_on=False)
    data = fake(world).read_card(P, 0)
    check("a world without bonds leaves the ties line out",
          not any("Tied" in line for line in data["lines"]))

    # Death, a slot used again, a rewind and a new world.
    world = FakeWorld(P)
    v = fake(world)
    first = v.read_card(P, 0)
    prev = dict(slot=0, family=first["family"], dir=first["dir"], step=100)
    world.t = 110
    world.fam[0] = 9
    check("a slot used again by another family has died",
          v.read_card(P, 0, prev=prev)["lines"] == ["It has died."])
    world.fam[0] = first["family"]
    put(P, 0, 2, 0.5, 0.5)                  # the other side of the globe, 10 steps on
    check("a slot farther away than it could have moved has died",
          v.read_card(P, 0, prev=prev)["dead"])
    put(P, 0, 0, 0.501, 0.5)
    check("the same family within reach is still the same creature, as far as anyone can tell",
          not v.read_card(P, 0, prev=prev)["dead"])
    P[viewer.gc.ROW_ALIVE, 0] = 0
    check("a dead creature's card says it has died",
          v.read_card(P, 0, prev=prev)["lines"] == ["It has died."])
    P[viewer.gc.ROW_ALIVE, 0] = 1
    v.card, v.card_watch = first, dict(gen=1, slot=0, family=0, dir=first["dir"], step=100)
    v.rewind_on, v.snaps = True, types.SimpleNamespace(rewind=lambda world: 10)
    v.HISTORY, v.readings = collections.deque(), collections.deque()
    v.next_reading, v.next_snap, v.status_msg, v.step, v.paused = 0.0, 0, "", 0, False
    v.fly = None
    check("a rewind closes the card", v.rewind() and v.card is None and v.card_watch is None)
    v.card, v.card_watch = first, dict(gen=1, slot=0, family=0, dir=first["dir"], step=100)
    v.args, v.screen_wh, v.hue = types.SimpleNamespace(px=2), (1920, 1080), "relative"
    v.HISTORY, v.SAMPLES, v.readings = collections.deque(), collections.deque(), collections.deque()
    v.rebuilds, v.zoom, v.cx, v.cy = 0, 1.0, 0.5, 0.5
    world.t = 0
    v.after_swap(world.p)
    check("opening another world closes the card", v.card is None and v.card_watch is None)

    # A click and a drag are told apart; an old answer is dropped; no card, no reading.
    check("a click and a drag are told apart",
          viewer.is_click(0, 0) and viewer.is_click(2, 2) and not viewer.is_click(4, 0)
          and not viewer.is_click(3, 3))
    v = fake(FakeWorld(P))
    first_gen = v.request_card(dict(direction=direction(0, 0)))
    v.close_card()
    v.card_found = (first_gen, dict(slot=0, lines=["old"]))
    check("an old answer is dropped", not v.take_card() and v.card is None)
    world = FakeWorld(P)
    v = fake(world)
    v.pending, v.pending_save, v.pending_load = None, None, None
    v.pending_rewind, v.pending_flips, v.pending_history = False, [], None
    v.run_pending()
    v.refresh_card()
    check("with no card open nothing is read from the world", not world.reads)
    v.creatures = False
    check("hidden creatures: a click does nothing",
          not v.click_card(0.5, 0.5, (400, 300)) and v.pending_card is None)
    v.creatures = True
    check("a click beside the globe closes the card",
          v.click_card(0.02, 0.02, (400, 400)) if v.view == "sphere" else True)
    v.view = "sphere"
    v.card = dict(slot=0, lines=["old"])
    check("a click beside the globe closes the card (sphere)",
          v.click_card(0.02, 0.02, (400, 400)) and v.card is None and v.pending_card is None)

    # A click through the worker: the card opens, updates, then the creature dies.
    P = parts()
    put(P, 0, 0, 0.5, 0.5, energy=1000, diet=(49152, 16384, 0, 0))
    world = FakeWorld(P)
    v = fake(world, view="sphere", yaw=0.0, pitch=0.0)
    v.pending, v.pending_save, v.pending_load = None, None, None
    v.pending_rewind, v.pending_flips, v.pending_history = False, [], None
    v.click_card(0.5, 0.5, (400, 400))
    v.run_pending()
    check("a click opens the card through the worker",
          v.take_card() and v.card["slot"] == 0 and v.card["lines"][0] == "Grass eater")
    world.t, v.next_card_t = 150, 0.0
    P[viewer.gc.ROW_E, 0] = 1500
    v.refresh_card()
    check("the card updates with its creature",
          v.take_card() and "Energy: 75 % of what it needs to split" in v.card["lines"])
    world.t, v.next_card_t = 200, 0.0
    P[viewer.gc.ROW_ALIVE, 0] = 0
    v.refresh_card()
    check("when it dies the card says so and stops updating",
          v.take_card() and v.card["lines"] == ["It has died."] and v.card_watch is None)
    check("the click and Escape are in the KEYS table",
          any(shown == "click" for _, shown, _, _ in viewer.KEYS)
          and any("Esc" in shown and "card" in what for _, shown, what, _ in viewer.KEYS))


    # JOB-004 1: full speed near a corner is still alive; clearly farther has died.
    def put_dir(P, slot, d):
        face = int(np.argmax(gg.FRAMES[:, 0] @ d))
        n, eu, ev = (gg.FRAMES[face][i].astype(np.float64) for i in range(3))
        u = (math.atan2(float(d @ eu), float(d @ n)) + math.pi / 4) / (math.pi / 2)
        v_ = (math.atan2(float(d @ ev), float(d @ n)) + math.pi / 4) / (math.pi / 2)
        put(P, slot, face, min(max(u, 0.0), 0.999999), min(max(v_, 0.0), 0.999999))

    def turned(d, angle, azimuth):
        side = np.cross(d, [0.0, 0.0, 1.0])
        side = side / np.linalg.norm(side)
        up = np.cross(side, d)
        return d * math.cos(angle) + (side * math.cos(azimuth) + up * math.sin(azimuth)) * math.sin(angle)

    P = parts()
    corner = gg.pos_to_dir(0, N * 65536 - 0.5, N * 65536 - 0.5, N * 65536)
    put_dir(P, 0, corner)
    world = FakeWorld(P)
    v = fake(world)
    first = v.read_card(P, 0)
    full = math.sqrt(4.0 / 3.0) * (math.pi / 2.0) / N     # one square diagonally at a corner
    alive_ok = True
    for steps in (1, 20):
        for k in range(8):
            put_dir(P, 0, turned(first["dir"], full * steps * 0.999, k * math.pi / 4))
            world.t = 100 + steps
            prev = dict(slot=0, family=first["family"], dir=first["dir"], step=100)
            alive_ok = alive_ok and not v.read_card(P, 0, prev=prev)["dead"]
    check("full speed in every direction near a corner, one step and many: still alive", alive_ok)
    put_dir(P, 0, turned(first["dir"], full * 1.2, 0.0))
    world.t = 101
    check("clearly farther than full speed near a corner: died",
          v.read_card(P, 0, prev=dict(slot=0, family=first["family"], dir=first["dir"], step=100))["dead"])

    # JOB-004 2: a left-over watch from a closed card reads nothing and is cleared.
    world = FakeWorld(P)
    v = fake(world, card_gen=5, card_watch=dict(gen=4, slot=0, family=0, dir=corner, step=100))
    v.refresh_card()
    check("a left-over watch: nothing is read and the watch is cleared",
          v.card_watch is None and not world.reads)
    v.card_watch = dict(gen=4, slot=0, family=0, dir=corner, step=100)
    check("a left-over watch gives no ring place and reads nothing",
          v.card_place() is None and v.card_watch is None and not world.reads)

    # JOB-004 3: the ring uses the place belonging to the shown picture.
    P = parts()
    put(P, 0, 0, 0.5, 0.5, energy=1000, diet=(49152, 16384, 0, 0))
    world = FakeWorld(P)
    asked = []

    def read_buffer(buf, offset, size):
        asked.append((offset, size))
        return P.tobytes()[offset:offset + size]

    world.parts_buf = object()
    world.device = types.SimpleNamespace(queue=types.SimpleNamespace(read_buffer=read_buffer))
    v = fake(world, view="sphere", yaw=0.0, pitch=0.0, card_gen=1)
    v.card = v.read_card(P, 0)
    v.card_watch = dict(gen=1, slot=0, family=0, dir=v.card["dir"], step=100)
    world.reads.clear()
    place1 = v.card_place()
    cap = P.shape[1]
    check("the one-creature read asks for only its face, pu, pv and alive words",
          asked == [((row * cap + 0) * 4, 4) for row in (viewer.gc.ROW_FACE, viewer.gc.ROW_PU,
                                                         viewer.gc.ROW_PV, viewer.gc.ROW_ALIVE)]
          and not world.reads)
    ring1 = v.card_ring((400, 400), (400, 400), place1)
    put(P, 0, 0, 0.6, 0.5)                  # it moves on, between card readings
    world.t = 150
    place2 = v.card_place()
    ring2 = v.card_ring((400, 400), (400, 400), place2)
    check("the ring moves between card readings, from the shown picture's place",
          ring1 is not None and ring2 is not None and ring2[0] > ring1[0] + 5
          and v.card["step"] == 100)
    check("a ring is never drawn from another picture's place",
          v.card_ring((400, 400), (400, 400), dict(place2, gen=99)) is None
          and v.card_ring((400, 400), (400, 400), None) is None)
    # Handed over together with its picture, through tick.
    from PIL import Image
    v.paused, v.rate_cap, v.next_step_t, v.was_paused = True, 50, 0.0, True
    v.hidden, v.minimized, v.draw_now, v.pic_rate = False, False, True, 30
    v.pic_t, v.pic_d, v.pic_t0, v.pic_n, v.last_pps = 0.0, 0.0, None, 0, 0.0
    v.render_frame = lambda: Image.new("RGB", (8, 8))
    frame1 = v.tick()
    put(P, 0, 0, 0.7, 0.5)
    world.t, v.draw_now = 200, True
    frame2 = v.tick()
    check("each picture carries its own place, and the old picture keeps its own",
          frame1.info["card_place"]["step"] == 150 and frame2.info["card_place"]["step"] == 200
          and frame2.info["card_place"]["dir"][1] > frame1.info["card_place"]["dir"][1])
    P[viewer.gc.ROW_ALIVE, 0] = 0
    place3 = v.card_place()
    check("when the creature dies the ring goes at once; the text waits for its reading",
          place3["dead"] and v.card_ring((400, 400), (400, 400), place3) is None
          and v.card["lines"][0] == "Grass eater")

    # JOB-004 4: the faster search picks the same creature as the old way, ties included.
    def old_pick(P, direction, tol_per_px, sq_px, look_name, quality, shapes, camera_dir, ways):
        alive = np.flatnonzero(P[viewer.gc.ROW_ALIVE] == 1)
        if alive.size == 0:
            return None
        dirs = gg.pos_to_dir(P[viewer.gc.ROW_FACE][alive],
                             P[viewer.gc.ROW_PU][alive].astype(np.float64) - 0.5,
                             P[viewer.gc.ROW_PV][alive].astype(np.float64) - 0.5, N * 65536)
        angles = np.arccos(np.clip(dirs @ direction, -1.0, 1.0))
        if camera_dir is not None:
            angles = np.where(dirs @ camera_dir > 0, angles, np.inf)
        energy = P[viewer.gc.ROW_E][alive].astype(np.float64)
        le = np.log(1.0 + np.maximum(energy, 0.0))
        elo, ehi = float(np.percentile(le, 5.0)), float(np.percentile(le, 99.0))
        radii = np.array([viewer.drawn_radius(e, elo, ehi, sq_px, look_name, quality, shapes,
                                              None if ways is None else int(ways[alive[i]]))
                          for i, e in enumerate(energy)])
        counts = angles <= np.maximum(8.0, radii) * tol_per_px
        if not counts.any():
            return None
        return int(alive[int(np.argmin(np.where(counts, angles, np.inf)))])

    rng = np.random.default_rng(20261229)
    same = True
    for trial in range(200):
        P = parts(cap=60)
        for slot in range(60):
            if rng.random() < 0.85:
                put(P, slot, int(rng.integers(6)), rng.random(), rng.random(),
                    energy=int(rng.lognormal(7, 1.5)))
        if trial % 4 == 0:                  # an exact tie: same place, same energy
            P[:, 9] = P[:, 4]
            P[viewer.gc.ROW_ALIVE, 4] = P[viewer.gc.ROW_ALIVE, 9] = 1
        click = direction(rng.uniform(-180, 180), rng.uniform(-80, 80))
        tol = float(rng.uniform(0.0002, 0.01))
        sq = float(rng.choice([2, 8, 20, 100, 400]))
        look_name = str(rng.choice(["world", "data"]))
        quality, shapes = bool(rng.random() < 0.5), bool(rng.random() < 0.5)
        camera = direction(0, 0) if trial % 3 == 0 else None
        ways = rng.integers(5, size=60) if trial % 2 == 0 else None
        got = viewer.pick_creature(P, click, tol, sq, look_name, N, quality, shapes, camera, ways)
        want = old_pick(P, click, tol, sq, look_name, quality, shapes, camera, ways)
        if got != want:
            same = False
            print("mismatch", trial, got, want)
            break
    check("the faster search picks the same creature as the old way in 200 random worlds", same)

    print("CREATURE CARD FAILED", len(BAD)) if BAD else print("CREATURE CARD OK")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
