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
    v.rebuild = lambda p, close_first=False, kind="plain": built.append(p) or True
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
        v.build = lambda p, world=None, kind="plain": setattr(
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
    v.build = lambda p, world=None, kind="plain": (new, None, None, None)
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

    print("NEW WORLD FAILED", len(BAD)) if BAD else print("NEW WORLD OK")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
