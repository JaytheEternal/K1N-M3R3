# test_new_world.py -- new worlds speak plainly: the brain-table room limit, no open world
# lost to a world that cannot be built, and failures said once in plain words.
# No graphics card, no window, no wgpu. Run: python -B test_new_world.py -> NEW WORLD OK
import collections
import dataclasses
import inspect
import threading
import types

import memory_need
import recipe
import viewer

BAD = []
LIMIT = 2001380


def check(name, ok, note=""):
    print("OK  " if ok else "FAIL", name, note, flush=True)
    if not ok:
        BAD.append(name)


def stub(world=None, **kw):
    v = viewer.Viewer.__new__(viewer.Viewer)
    v.world = world
    v.snaps = None
    v.params = recipe.lowlands_params(124)
    v.first_params = v.params
    v.args = types.SimpleNamespace(world="cpu", px=2)
    v.pending = v.pending_save = v.pending_load = v.pending_history = None
    v.pending_rewind, v.pending_flips = False, []
    v.pending_fly, v.pending_card = False, None
    v.question, v.error_box, v.close_first = None, None, False
    v.status_msg, v.rebuild_error, v.last_error = "", None, ""
    v.paused = True
    v.lock = threading.Lock()              # rebuild clears the last picture under it
    for name, value in kw.items():
        setattr(v, name, value)
    return v


def fake_world(N=124, capacity=900000):
    return types.SimpleNamespace(p=dataclasses.replace(recipe.lowlands_params(N),
                                                       capacity=capacity),
                                 t=0, terrain=object(), record=None,
                                 bgene_seed=None, bond_on=True)


def main():
    # 6. The limit, and the room filled in.
    check("the brain-table limit is 2,001,380 places with the default",
          memory_need.brain_places() == LIMIT, "%d" % memory_need.brain_places())
    v = stub(fake_world())
    for n in (176, 180):
        q = recipe.lowlands_params(n)
        capped, lowered = viewer.capped_params(v, q)
        check("the room filled in for N %d is unchanged" % n,
              not lowered and capped.capacity == q.capacity, "%d places" % q.capacity)
    for n in (184, 200, 512):
        q = recipe.lowlands_params(n)
        capped, lowered = viewer.capped_params(v, q)
        check("the room filled in for N %d is lowered to the limit" % n,
              lowered and capped.capacity == LIMIT,
              "%d lowered to %d" % (q.capacity, capped.capacity))
    plain = dataclasses.replace(recipe.lowlands_params(200), brains=0, brain_v2=0)
    capped, lowered = viewer.capped_params(v, plain)
    check("plain worlds without brains are not touched",
          not lowered and capped.capacity == plain.capacity and v.brain_room(plain) is None)
    q, err = viewer.params_from_text(v, "200", "1000", "2,441,406", "6000", "7",
                                     kind="lowlands")
    check("a larger room typed by hand is refused with the limit",
          q is None and err is not None and "2,001,380" in err, str(err))

    # 7. Too much room: refused before any question, the open world untouched.
    keep = fake_world()
    v = stub(keep)
    v.request_new_world(dataclasses.replace(recipe.lowlands_params(200),
                                            capacity=2441406), "lowlands")
    check("while it is being built the line says opening, at once",
          v.status_msg == "opening a new world of size 200...", v.status_msg)
    v.run_pending()
    check("N 200 with too much room is refused, no question, same open world",
          v.world is keep and v.question is None and "2,001,380" in v.status_msg
          and v.error_box is not None and "still open" in v.error_box["text"],
          v.status_msg)
    # Room for 900,000 goes on as before.
    v = stub(keep)
    built = []
    v.rebuild = lambda p, close_first=False, kind="plain", switches=(): built.append(p) or True
    v.request_new_world(dataclasses.replace(recipe.lowlands_params(200),
                                            capacity=900000), "lowlands")
    v.run_pending()
    check("N 200 with room for 900,000 goes on as before",
          len(built) == 1 and "ready and paused" in v.status_msg
          and "SPACE" in v.status_msg, v.status_msg)

    # 8. A build that fails for another reason, with and without close_first.
    for close in (False, True):
        keep = fake_world()
        v = stub(keep)
        small = fake_world(32, 1000)
        v.build = lambda p, world=None, kind="plain", switches=(): setattr(
            v, "rebuild_error", "AssertionError: brain table needs more than 4 blocks") or None
        v.drop_world = lambda: setattr(v, "world", None)
        v.open_small = lambda err: setattr(v, "world", small) or True
        v.after_swap = lambda p: None
        wish = (dataclasses.replace(recipe.lowlands_params(200), capacity=900000),
                "lowlands")
        v.pending = wish
        if close:
            v.close_first = wish
        v.run_pending()
        box = v.error_box["text"] if v.error_box else ""
        check("a build that fails %s close_first: one plain message, right world named"
              % ("with" if close else "without"),
              "AssertionError" not in box and "AssertionError" not in v.status_msg
              and ("small new world" in box if close else "still open" in box)
              and v.world is (small if close else keep), box.replace("\n", " "))

    # 9. After a failure, a world that opens well leaves no failure text.
    keep = fake_world()
    v = stub(keep)
    v.request_new_world(dataclasses.replace(recipe.lowlands_params(200),
                                            capacity=2441406), "lowlands")
    v.run_pending()
    v.error_box = None                     # the window showed it
    new = fake_world(200, 900000)
    v.build = lambda p, world=None, kind="plain", switches=(): (new, None, None, None)
    v.after_swap = lambda p: setattr(v, "paused", True)
    v.request_new_world(dataclasses.replace(recipe.lowlands_params(200),
                                            capacity=900000), "lowlands")
    v.run_pending()
    check("after a failure, a world that opens well: no old failure text anywhere",
          v.world is new and "FAILED" not in v.status_msg and not v.rebuild_error
          and not v.last_error and "ready and paused" in v.status_msg
          and "SPACE" in v.status_msg, v.status_msg)

    # Two that a review found: a No must not leave "opening..." on screen, and a failure must not borrow the reason of an older one.
    for kind, busy in (("new", "opening a new world of size 200..."), ("load", "loading...")):
        v = stub(fake_world(), status_msg=busy, question=dict(text="?", yes=(kind, "x")))
        v.answer(False)
        check("a No to closing the open world (%s): the line no longer says it is busy" % kind,
              "..." not in v.status_msg and v.pending is None and v.pending_load is None, v.status_msg)
    v = stub(fake_world(), open_failure=("an old reason", True))

    def boom(*a, **k):
        raise RuntimeError("a new reason")
    v.build = boom
    v.request_new_world(dataclasses.replace(recipe.lowlands_params(64)), "lowlands")
    v.run_pending()
    said = v.status_msg + (v.error_box or {}).get("text", "")
    check("an unexpected error is told with its own reason", v.error_box is not None and "new reason" in said.lower()
          and "old reason" not in said and "still open" in said, v.status_msg)

    # 10. The message box is asked for once per failure, from the window thread only.
    keep = fake_world()
    v = stub(keep)
    v.request_new_world(dataclasses.replace(recipe.lowlands_params(200),
                                            capacity=2441406), "lowlands")
    th = threading.Thread(target=v.run_pending)   # the worker asks; it does not open
    th.start()
    th.join(timeout=5)
    box, v.error_box = v.error_box, None          # the window takes it, once
    check("the message box is asked for once per failure",
          box is not None and v.error_box is None)
    src = inspect.getsource(viewer.run_gui)
    check("only the window thread opens the message box",
          "messagebox.showerror" in src
          and "showerror" not in inspect.getsource(viewer.Viewer.run_pending)
          and "showerror" not in inspect.getsource(viewer.Viewer.open_failed))

    # 11. The New world window starts with the compass, drifting clouds and
    # (lowlands) the new trees ticked. Only the window says so: the settings
    # themselves, saved worlds and script worlds start as they always did.
    v = stub(fake_world())
    q, err = viewer.params_from_text(v, "32", "62", "62,500", "375", "7", kind="lowlands")
    check("without the window's choices the settings start as before",
          err is None and q.tree_rules == 0 and q.clouds == viewer.clouds.OFF)
    q2, err = viewer.params_from_text(v, "32", "62", "62,500", "375", "7",
                                      kind="lowlands", trees=True, clouds_on=True)
    check("ticked: new trees, and drifting clouds in the settings from step 0",
          err is None and q2.tree_rules == 1 and q2.clouds == viewer.clouds.DRIFT
          and q2.cloud_seed == 7 and q2.cloud_strength16 == viewer.clouds.STRENGTH16)
    q3, err = viewer.params_from_text(v, "32", "62", "62,500", "375", "7",
                                      kind="lowlands", clouds_on=False)
    check("unticked clouds: off from step 0", err is None and q3.clouds == viewer.clouds.OFF)
    v.first_params = dataclasses.replace(recipe.lowlands_params(32), brains=0, brain_v2=0,
                                         clouds=viewer.clouds.DRIFT, cloud_seed=9,
                                         cloud_strength16=123)
    off, _ = viewer.params_from_text(v, "32", "62", "62,500", "375", "7", clouds_on=False)
    on, _ = viewer.params_from_text(v, "32", "62", "62,500", "375", "7", clouds_on=True)
    check("a sky the settings already carry is kept, on or off",
          off.clouds == viewer.clouds.OFF and (off.cloud_seed, off.cloud_strength16) == (9, 123)
          and on.clouds == viewer.clouds.DRIFT and (on.cloud_seed, on.cloud_strength16) == (9, 123))
    low = recipe.lowlands_params(32)
    check("the compass can start on a lowlands world, and only where it can be had",
          viewer.compass_can(low, True) and not viewer.compass_can(low, False)
          and not viewer.compass_can(dataclasses.replace(low, brain_v2=0), True)
          and not viewer.compass_can(dataclasses.replace(low, brain_walk=1), True))

    # The ticked compass reaches the worker, and is thrown on at step 0,
    # before the first rewind point. Bodies take room is not touched.
    v = stub(fake_world())
    got = []
    v.rebuild = lambda p, close_first=False, kind="plain", switches=(): got.append(switches) or True
    v.request_new_world(recipe.lowlands_params(32), "lowlands", ("compass",))
    v.run_pending()
    check("the window's switches reach the worker", got == [("compass",)], str(got))
    order, fake = [], fake_world(32, 1000)
    kept = recipe.new, recipe.switches, recipe.flip, viewer.rewind_card.CardHistory
    try:
        recipe.new = lambda kind, p, device, progress=None: order.append("new") or fake
        recipe.switches = lambda w: [dict(key="compass", name="compass", on=False),
                                     dict(key="spacing", name="spacing", on=False)]
        recipe.flip = lambda w, key, on: order.append((key, on)) or True

        class FakeHistory:
            on = True

            def take(self, w):
                order.append("snapshot")
        viewer.rewind_card.CardHistory = lambda keep: FakeHistory()
        v = stub(fake_world(), painter_name="cpu", painter=None, look_painter=None,
                 rewind_on=True)
        built = v.build(fake.p, kind="lowlands", switches=("compass",))
        check("the compass is on before the first rewind point, spacing untouched",
              built is not None and built[0] is fake
              and order == ["new", ("compass", True), "snapshot"], str(order))
        order.clear()
        v.build(fake.p, world=fake, switches=("compass",))   # a load: handed in, never switched
        check("a world handed in (a save) gets no switches thrown",
              order == ["snapshot"], str(order))
    finally:
        recipe.new, recipe.switches, recipe.flip, viewer.rewind_card.CardHistory = kept

    # Colour by body size: while the world runs the guide says that the sizes lag, in
    # words that stay the same when they catch up (a line that comes and goes blinks).
    v = stub(fake_world(), look="world", colour="size", creatures=True,
             quality=False, forest=0.5)
    v.world.t, v.world.bond_on, v.world.terrain, v.paused = 9000, False, None, False
    v.world.p = dataclasses.replace(v.world.p, clouds=0)
    v.look_painter = types.SimpleNamespace(far=False, glassy=False, size_step=8500)
    rows = v.legend()
    check("running: the guide says the sizes are counted about once a second",
          any("once a second" in text for _c, text in rows), str(rows))
    v.look_painter.size_step = 9000
    check("the same guide when they have just caught up", v.legend() == rows)
    v.paused = True
    check("paused: no lag note",
          not any("once a second" in text for _c, text in v.legend()))
    v.paused = False
    v.colour, v.look_painter.size_step = "way", 8500
    check("colour by way of life carries no size note",
          not any("once a second" in text for _c, text in v.legend()))

    # The window title names the world and where it has got to.
    v.world.record = dict(start=dict(kind="lowlands"))
    v.world.p = dataclasses.replace(v.world.p, N=64, seed=2, day_steps=4300)
    v.step, v.paused = 8600, True
    v.ledger, v.readings = dict(n_alive=12345), collections.deque()
    check("the window title", v.window_title() ==
          "Kinmere: lowlands world, size 64, seed 2, day 3, 12,345 alive, paused",
          v.window_title())

    print("NEW WORLD FAILED", len(BAD)) if BAD else print("NEW WORLD OK")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
