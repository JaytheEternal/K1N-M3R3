# test_safe_save.py -- JOB-019: a save that can't be cut off. No card, no window.
import kin_tmp
kin_tmp.use()

import os
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np

import globe_cpu as gc
import savegame
import viewer

BAD = []


def check(ok, what):
    print(("OK   " if ok else "FAIL ") + what, flush=True)
    if not ok:
        BAD.append(what)


def small_world(seed=3):
    p = gc.GlobeParams(N=8, n0=50, capacity=200, seed=seed, sun_total=25.0)
    return gc.CpuGlobe(p)


def read_bytes(path):
    with open(path, "rb") as fh:
        return fh.read()


def arrays_of(path):
    with np.load(path, allow_pickle=False) as z:
        return dict((k, z[k]) for k in z.files)


def same_arrays(a, b):
    return set(a) == set(b) and all(np.array_equal(a[k], b[k]) for k in a)


def basic_case(folder):
    world = small_world()
    path = os.path.join(folder, "world.kin")
    savegame.save(world, path)
    check(not os.path.exists(path + ".part"), "no .part file is left")
    check(same_arrays(arrays_of(path), savegame.pack(world)),
          "the arrays in the file equal those of pack")
    loaded, _ = savegame.load(path, kind="cpu")
    check(savegame.differences(savegame.pack(world), savegame.pack(loaded)) == [],
          "saved and loaded: differences finds none")
    return path


def failing_write(folder):
    world = small_world()
    path = os.path.join(folder, "world.kin")
    older = read_bytes(path)

    def half(fh, **data):
        fh.write(b"half a save")
        fh.flush()
        raise OSError("no space left on device")

    real = np.savez_compressed
    np.savez_compressed = half
    try:
        try:
            savegame.save(small_world(seed=4), path)
            check(False, "an error halfway through the writing comes out")
        except OSError as e:
            check(str(e) == "no space left on device",
                  "an error halfway through the writing comes out: %s" % e)
        check(read_bytes(path) == older, "the older file is unchanged byte for byte")
        loaded, _ = savegame.load(path, kind="cpu")
        check(loaded is not None, "the older file still loads")
        check(not os.path.exists(path + ".part"), "no .part is left after the error")
        fresh = os.path.join(folder, "fresh.kin")
        try:
            savegame.save(small_world(seed=4), fresh)
        except OSError:
            pass
        check(not os.path.exists(fresh), "with no older file, nothing stands at path")
        check(not os.path.exists(fresh + ".part"), "and no .part is left there either")
    finally:
        np.savez_compressed = real


def failing_replace(folder):
    path = os.path.join(folder, "world.kin")
    older = read_bytes(path)
    real_replace, real_remove = os.replace, os.remove

    def refuse(src, dst):
        raise PermissionError("held open by another program")

    os.replace = refuse
    try:
        try:
            savegame.save(small_world(seed=5), path)
            check(False, "an error from os.replace comes out")
        except PermissionError as e:
            check(str(e) == "held open by another program",
                  "an error from os.replace comes out: %s" % e)
        check(read_bytes(path) == older, "replace refused: the older file is unchanged")
        loaded, _ = savegame.load(path, kind="cpu")
        check(loaded is not None, "replace refused: the older file still loads")
        check(not os.path.exists(path + ".part"), "replace refused: no .part is left")

        def refuse_remove(p):
            raise OSError("cannot delete")

        os.remove = refuse_remove
        try:
            savegame.save(small_world(seed=5), path)
            check(False, "the first error still comes out when deleting fails")
        except PermissionError as e:
            check(str(e) == "held open by another program",
                  "the first error still comes out when deleting fails: %s" % e)
        except OSError as e:
            check(False, "the first error still comes out when deleting fails (got %s)" % e)
    finally:
        os.replace, os.remove = real_replace, real_remove
    if os.path.exists(path + ".part"):
        os.remove(path + ".part")   # the one the refused delete left, ours to tidy


def killed_case(folder):
    path = os.path.join(folder, "world.kin")
    older = read_bytes(path)
    signal = os.path.join(folder, "begun")
    code = (
        "import os, sys, time\n"
        "sys.path.insert(0, %r)\n"
        "import numpy as np\n"
        "real = np.savez_compressed\n"
        "def slow(fh, **data):\n"
        "    fh.write(b'first bytes')\n"
        "    fh.flush()\n"
        "    open(%r, 'w').close()\n"
        "    time.sleep(60)\n"
        "np.savez_compressed = slow\n"
        "import globe_cpu as gc, savegame\n"
        "p = gc.GlobeParams(N=8, n0=50, capacity=200, seed=9, sun_total=25.0)\n"
        "savegame.save(gc.CpuGlobe(p), %r)\n"
        % (os.path.dirname(os.path.abspath(__file__)), signal, path))
    proc = subprocess.Popen([sys.executable, "-B", "-c", code])
    try:
        end = time.time() + 30
        while not os.path.exists(signal) and time.time() < end:
            time.sleep(0.02)
        check(os.path.exists(signal), "the second program began its save")
        check(read_bytes(path) == older,
              "seen from inside the writing, path is still the old file")
    finally:
        proc.kill()
        proc.wait()
    check(read_bytes(path) == older, "killed halfway: the older file is unchanged")
    loaded, _ = savegame.load(path, kind="cpu")
    check(loaded is not None, "killed halfway: the older file still loads")
    savegame.save(small_world(seed=6), path)
    check(not os.path.exists(path + ".part"), "the next save of that name works, .part gone")
    loaded, _ = savegame.load(path, kind="cpu")
    check(savegame.differences(savegame.pack(small_world(seed=6)),
                               savegame.pack(loaded)) == [],
          "and what it saved is the new world")


def viewer_case():
    v = viewer.Viewer.__new__(viewer.Viewer)
    v.pending_save = "somewhere/world.kin"
    v.saving = None
    v.closing = False
    v.save_failed = False
    v.status_msg = ""
    v.HISTORY = []
    v.pending = None
    v.pending_load = None
    v.pending_rewind = False
    v.pending_flips = []
    v.pending_history = None
    v.world = small_world()
    seen = []
    stop = threading.Event()

    def watch():
        while not stop.is_set():
            seen.append((v.pending_save, v.saving, v.status_msg))
            time.sleep(0.001)

    real_save = savegame.save

    def slow_save(world, path, history=()):
        time.sleep(0.3)
        return real_save(world, path, history)

    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "world.kin")
        v.pending_save = path
        savegame.save = slow_save
        watcher = threading.Thread(target=watch)
        try:
            watcher.start()
            v.run_pending()
        finally:
            stop.set()
            watcher.join()
            savegame.save = real_save
        check(os.path.exists(path), "the stand-in viewer's save landed")
    gaps = [row for row in seen
            if row[0] is None and row[1] is None
            and not row[2].startswith("saved ")]
    check(not gaps, "saving or pending_save set at every moment to the message (%d looks)"
          % len(seen))
    check(v.saving is None and v.pending_save is None, "both fields clear afterwards")
    check(v.status_msg == "saved world.kin", "the message says saved NAME: %s" % v.status_msg)

    c = viewer.close_choice
    check(c(None, None, True, False) == "close", "close_choice: no save closes")
    check(c("w.kin", None, True, False) == "wait", "close_choice: waiting waits")
    check(c(None, "w.kin", True, False) == "wait", "close_choice: running waits")
    check(c(None, "w.kin", True, True) == "wait", "close_choice: running, closing set, waits")
    check(c(None, None, True, True, failed=False) == "close",
          "close_choice: done while closing closes")
    check(c(None, None, True, True, failed=True) == "stay",
          "close_choice: failed while closing stays")
    check(c(None, "w.kin", False, True) == "close",
          "close_choice: worker thread dead closes")
    check(c("w.kin", None, False, False) == "close",
          "close_choice: waiting but worker dead closes")
    check(c(None, "w.kin", True, True, asked_again=True, answer=True) == "close",
          "close_choice: asked twice, yes closes at once")
    check(c(None, "w.kin", True, True, asked_again=True, answer=False) == "wait",
          "close_choice: asked twice, no goes on waiting")
    check(c(None, None, True, True, failed=False, asked_again=True, answer=False) == "close",
          "close_choice: done while the box is open, no still closes")
    check(c(None, None, True, True, failed=True, asked_again=True, answer=False) == "stay",
          "close_choice: failed while the box is open, no stays")
    check(c(None, None, True, False, failed=True) == "close",
          "close_choice: an old failure does not hold a later close")


def main():
    with tempfile.TemporaryDirectory() as folder:
        basic_case(folder)
        failing_write(folder)
        failing_replace(folder)
        killed_case(folder)
    viewer_case()
    print("SAFE SAVE " + ("FAIL %s" % BAD if BAD else "OK"), flush=True)
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
