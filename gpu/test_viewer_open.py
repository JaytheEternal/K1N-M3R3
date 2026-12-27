import argparse
import gc
import os
import sys
import tempfile
import threading
import time

import numpy as np

import kin_tmp
kin_tmp.use()
import full_world
import savegame
import viewer
import painter
import rewind
import memory_need

FAILS = 0

def check(ok, name):
    global FAILS
    if ok:
        print('OK   ' + name)
    else:
        FAILS = FAILS + 1
        print('FAIL ' + name)

def drive(v, done, seconds=60):
    v.running = True
    th = threading.Thread(target=v.worker, daemon=True)
    th.start()
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            if done():
                break
        except Exception:
            pass
        if not th.is_alive():
            break
        time.sleep(0.01)
    v.running = False
    th.join(5)
    try:
        return bool(done())
    except Exception:
        return False

def states_equal(a_state, b_state):
    diff = full_world.same(a_state, b_state)   # the NAMES of the parts that differ: [] = the same world
    if diff:
        print('     differs: ' + ', '.join(diff))
    return diff == []

def worlds_equal(a, b):
    return states_equal(full_world.state(a), full_world.state(b))

def tmp_path(name):
    return os.path.join(tempfile.gettempdir(), name)

def make_viewer():
    a = argparse.Namespace(world='gpu', painter=None, N=16, F=4, n0=50, cap=2000, sun=6000.0, seed=1, pct=99.9, px=1, headless=True, menutest=False, frames=1, out='', brains=0, brain_H=16)
    return viewer.Viewer(a, root=None)

def make_saved(name):
    w = full_world.world()
    full_world.run(w, 60)
    path = tmp_path(name)
    savegame.save(w, path)
    del w
    gc.collect()
    return path

def request_load(v, path, seconds=60):
    old = v.status_msg = ''   # the same file twice gives the same message
    v.pending_load = path
    def done():
        if getattr(v, 'question', None):
            return True
        if v.pending_load is None and v.status_msg != old:
            return True
        return False
    return drive(v, done, seconds=seconds)

def drive_status(v, old, seconds=60):
    def done():
        if getattr(v, 'question', None):
            return True
        if v.status_msg != old:
            return True
        return False
    return drive(v, done, seconds=seconds)

def answer_and_drive(v, path, yes, seconds=60):
    old = v.status_msg = ''
    v.answer(yes)
    if v.status_msg != old and v.pending_load is None:
        return True
    if v.pending_load is not None:
        return drive_status(v, old, seconds=seconds)
    v.pending_load = path
    return drive_status(v, old, seconds=seconds)

def question_text(q):
    if not q:
        return ''
    if isinstance(q, dict):
        t = q.get('text', '')
        return t if isinstance(t, str) else ''
    t = getattr(q, 'text', '')
    return t if isinstance(t, str) else ''

def write_bytes(path, data):
    f = open(path, 'wb')
    try:
        f.write(data)
    finally:
        f.close()

def corrupt_parts(src, dst):
    """The same save with a creatures table that is one row short."""
    with np.load(src) as data:
        arrays = dict((k, np.array(data[k])) for k in data.files)
    arrays['parts'] = arrays['parts'][:-1]
    np.savez(dst, **arrays)
    return dst

def part0():
    w = full_world.world()
    full_world.run(w, 60)
    path = tmp_path('viewer_open_fixture.npz')
    savegame.save(w, path)
    del w
    gc.collect()
    a, hist_a = savegame.load(path)
    b, hist_b = savegame.load(path)
    check(worlds_equal(a, b), 'fixture two loads have same state')
    check(a.t == 60, 'fixture loaded step is 60')
    del a, b, hist_a, hist_b
    gc.collect()
    v = make_viewer()
    check(v.world is not None, 'fixture viewer made')
    t0 = v.world.t
    v.single_step()
    check(v.world.t == t0 + 1, 'fixture viewer steps')
    del v
    gc.collect()

def part1():
    path = make_saved('viewer_open_study.npz')
    v = make_viewer()
    try:
        request_load(v, path)
        check(v.status_msg.startswith('loaded'), 'O1 pending_load message loaded')
        check(v.world.bond_on is True, 'O1 bonds on')
        check(v.world.bgene_seed is not None, 'O1 genes on')
        check(v.world.terrain is not None, 'O1 terrain on')
        ref, hist = savegame.load(path)
        check(worlds_equal(v.world, ref), 'O1 state equals savegame.load')
        del ref, hist
        gc.collect()
        start_t = v.world.t
        for i in range(130):
            v.single_step()
        check(v.world.t == start_t + 130, 'O1 130 single steps')
        t_before = v.world.t
        ok_rewind = v.rewind()
        check(ok_rewind is True, 'O1 rewind works')
        check(v.world.t < t_before, 'O1 rewind goes back')
        while v.world.t < t_before:
            v.single_step()
        ref, hist = savegame.load(path)
        full_world.run(ref, 130)
        check(worlds_equal(v.world, ref), 'O1 stepping on after rewind matches straight run')
        del ref, hist
        gc.collect()
    finally:
        del v
        gc.collect()
    v = make_viewer()
    try:
        request_load(v, path)
        v.paused = False
        try:
            v.rate_cap = None   # no limit: every tick steps
        except Exception:
            pass
        try:
            v.speed = 1
        except Exception:
            pass
        t0 = v.world.t
        for i in range(40):
            v.tick()
        check(v.world.t == t0 + 40, 'O9 tick 40 steps')
        ref, hist = savegame.load(path)
        full_world.run(ref, 40)
        check(worlds_equal(v.world, ref), 'O9 tick matches plain run')
        del ref, hist
        gc.collect()
    finally:
        del v
        gc.collect()


def make_broken_files(saved):
    out = []
    p = tmp_path('viewer_open_text.npz')
    write_bytes(p, b'not a saved world')
    out.append(p)
    p = tmp_path('viewer_open_empty.npz')
    write_bytes(p, b'')
    out.append(p)
    p = tmp_path('viewer_open_other.npz')
    np.savez(p, other=np.array([1, 2, 3]), extra=np.array([4]))
    out.append(p)
    corrupt_parts(saved, tmp_path('viewer_open_wrongsize.npz'))
    out.append(tmp_path('viewer_open_wrongsize.npz'))
    data = open(saved, 'rb').read()
    p = tmp_path('viewer_open_cut.npz')
    write_bytes(p, data[:len(data) // 2])
    out.append(p)
    return out

def check_broken_keeps(v, old, path, label):
    before = full_world.state(old)
    request_load(v, path)
    check(v.status_msg.startswith('LOAD FAILED: '), label + ' LOAD FAILED')
    check(v.world is old, label + ' old world object kept')
    check(v.world.t == old.t, label + ' old step unchanged')
    try:
        check(states_equal(before, full_world.state(v.world)), label + ' old state unchanged')
    except Exception:
        check(False, label + ' old state unchanged')
    t0 = v.world.t
    v.single_step()
    check(v.world.t == t0 + 1, label + ' single step still works')

def part2():
    saved = make_saved('viewer_open_broken_src.npz')
    broken = make_broken_files(saved)
    v = make_viewer()
    try:
        old = v.world
        for i in range(len(broken)):
            check_broken_keeps(v, old, broken[i], 'O2 broken ' + str(i))
        orig_painter = painter.GpuPainter
        def bad_painter(*args, **kwargs):
            raise RuntimeError('painter boom')
        painter.GpuPainter = bad_painter
        try:
            check_broken_keeps(v, old, saved, 'O2 painter raises')
        finally:
            painter.GpuPainter = orig_painter
        orig_take = rewind.Snaps.take
        def bad_take(self, world):
            raise RuntimeError('snap boom')
        rewind.Snaps.take = bad_take
        try:
            check_broken_keeps(v, old, saved, 'O2 snap raises')
        finally:
            rewind.Snaps.take = orig_take
    finally:
        del v
        gc.collect()

def part3():
    v = make_viewer()
    try:
        orig_step = v.world.step
        def bad_step(*args, **kwargs):
            raise RuntimeError('step boom')
        v.world.step = bad_step
        v.paused = False
        ok = drive(v, lambda: v.paused and v.status_msg.startswith('STOPPED: '), seconds=15)
        check(ok, 'O3 step error pauses worker')
        check(v.paused is True, 'O3 step error paused')
        check(v.status_msg.startswith('STOPPED: '), 'O3 step error STOPPED message')
        check('step boom' in v.status_msg, 'O3 step error text in message')
        v.world.step = orig_step
        v.paused = False
        t0 = v.world.t
        ok = drive(v, lambda: v.world.t > t0, seconds=15)
        check(ok, 'O3 runs on after step restored')
        orig_render = v.render_frame
        def bad_render(*args, **kwargs):
            raise RuntimeError('render boom')
        v.render_frame = bad_render
        v.paused = False
        ok = drive(v, lambda: v.paused and v.status_msg.startswith('STOPPED: '), seconds=15)
        check(ok, 'O3 render error pauses worker')
        check(v.status_msg.startswith('STOPPED: '), 'O3 render error STOPPED message')
        check('render boom' in v.status_msg, 'O3 render error text in message')
        v.render_frame = orig_render
        v.paused = False
        t0 = v.world.t
        ok = drive(v, lambda: v.world.t > t0, seconds=15)
        check(ok, 'O3 runs on after render restored')
    finally:
        del v
        gc.collect()


def part4():
    saved = make_saved('viewer_open_room.npz')
    orig_room = memory_need.card_room
    v = make_viewer()
    try:
        old = v.world
        memory_need.card_room = lambda name=None: (0, 'test card')
        request_load(v, saved)
        check(v.status_msg.startswith('LOAD FAILED: '), 'O4 no room LOAD FAILED')
        check(v.status_msg.count('GB') >= 2, 'O4 no room both numbers in message')
        check(not getattr(v, 'question', None), 'O4 no room no question')
        check(v.world is old, 'O4 no room old world kept')
        have = memory_need.world_bytes(v.world.p, v.world.bgene_seed is not None, v.world.bond_on)
        q = savegame.peek(saved)
        need = memory_need.world_bytes(q['p'], q['genes'], q['bonds'])
        room_val = next(x for x in range(need - have, 2 * need + 10 ** 9, have // 4)   # the least room at which closing helps
                        if memory_need.verdict(need, x, have) == 'after closing')
        memory_need.card_room = lambda name=None: (room_val, 'test card')
        before = full_world.state(old)
        request_load(v, saved)
        check(bool(getattr(v, 'question', None)), 'O4 tight room asks question')
        check(len(question_text(getattr(v, 'question', None))) > 0, 'O4 question has text')
        check(v.world is old, 'O4 tight room old world untouched')
        check(states_equal(before, full_world.state(v.world)), 'O4 tight room old state untouched')
        v.answer(False)
        check(v.world is old, 'O4 answer no changes nothing')
        request_load(v, saved)
        check(bool(getattr(v, 'question', None)), 'O4 second request asks again')
        orig_load = savegame.load
        saw = []
        def wrapped(*a, **k):
            saw.append(v.world is None)
            return orig_load(*a, **k)
        savegame.load = wrapped
        try:
            answer_and_drive(v, saved, True)
        finally:
            savegame.load = orig_load
        check(len(saw) > 0 and saw[0] is True, 'O5 old world gone before new built')
        check(v.world is not old, 'O5 yes opens new world')
        check(v.status_msg.startswith('loaded'), 'O5 yes message loaded')
        memory_need.card_room = lambda name=None: (None, 'test card')
        old2 = v.world
        request_load(v, saved)
        check(v.world is not old2, 'O4 unknown room opens')
        check(v.status_msg.startswith('loaded'), 'O4 unknown room loaded')
        v.close_first = True
        old3 = v.world
        broken = tmp_path('viewer_open_close_broken.npz')
        write_bytes(broken, b'broken')
        request_load(v, broken)
        check(v.world is old3, 'O5 broken file with close_first keeps old')
        check(v.status_msg.startswith('LOAD FAILED: '), 'O5 broken close_first LOAD FAILED')
        v.close_first = False
        v.close_first = True
        orig_load2 = savegame.load
        def raising_load(*a, **k):
            raise RuntimeError('load boom')
        savegame.load = raising_load
        try:
            request_load(v, saved)
        finally:
            savegame.load = orig_load2
        check(v.world is not None and v.world is not old3, 'O5 failed build opens small world')
        check('small' in v.status_msg.lower(), 'O5 failed build says small world')
        v.close_first = False
    finally:
        memory_need.card_room = orig_room
        del v
        gc.collect()


def part5():
    saved = make_saved('viewer_open_hist.npz')
    v = make_viewer()
    try:
        v.pending_history = False
        drive(v, lambda: len(v.snaps) == 0 and v.world.undo is None, seconds=10)
        check(len(v.snaps) == 0, 'O7 history off no snaps')
        check(v.world.undo is None, 'O7 history off undo None')
        for i in range(150):
            v.single_step()
        check(len(v.snaps) == 0, 'O7 history off stepping takes no snapshot')
        res = v.rewind()
        check(res is False, 'O7 rewind off returns False')
        check('rewind is off' in v.status_msg, 'O7 rewind off message')
        request_load(v, saved)
        check(v.rewind_on is False, 'O7 stays off after opening')
        check(len(v.snaps) == 0, 'O7 stays off no snaps after opening')
        check(v.world.undo is None, 'O7 stays off undo None after opening')
        v.pending_history = True
        drive(v, lambda: len(v.snaps) >= 1, seconds=10)
        check(len(v.snaps) == 1, 'O7 history on takes one snapshot at once')
    finally:
        del v
        gc.collect()

def part5b():
    saved = make_saved('viewer_open_mem.npz')
    v = make_viewer()
    skipped = False
    try:
        request_load(v, saved)
        first = memory_need.card_room()
        if first is None or first[0] is None:
            print('SKIP O5b card_room None')
            return
        readings = [first[0]]
        for i in range(5):
            request_load(v, saved)
            r = memory_need.card_room()
            if r is None or r[0] is None:
                print('SKIP O5b card_room None')
                skipped = True
                break
            readings.append(r[0])
        if skipped:
            return
        orig_take = rewind.Snaps.take
        def bad_take(self, world):
            raise RuntimeError('snap boom')
        rewind.Snaps.take = bad_take
        try:
            for i in range(5):
                request_load(v, saved)
                r = memory_need.card_room()
                if r is None or r[0] is None:
                    print('SKIP O5b card_room None')
                    skipped = True
                    break
                readings.append(r[0])
        finally:
            rewind.Snaps.take = orig_take
        if skipped:
            return
        wb = memory_need.world_bytes(v.world.p, v.world.bgene_seed is not None, v.world.bond_on)
        check(readings[-1] >= readings[0] - wb // 2, 'O5b memory does not fall by half a world')
    finally:
        del v
        gc.collect()


def peek_fields(info):
    return info['p'], info['genes'], info['bonds']

def part6():
    w = full_world.world()
    full_world.run(w, 60)
    saved = tmp_path('viewer_open_peek.npz')
    savegame.save(w, saved)
    src_n = getattr(w.p, 'N', None)
    del w
    gc.collect()
    p, genes, bonds = peek_fields(savegame.peek(saved))
    check(genes is True, 'peek study world genes on')
    check(bonds is True, 'peek study world bonds on')
    check(p is not None and (src_n is None or getattr(p, 'N', None) == src_n), 'peek study world settings')
    w2 = full_world.world(genes=False)
    full_world.run(w2, 10)
    saved2 = tmp_path('viewer_open_peek_nogenes.npz')
    savegame.save(w2, saved2)
    del w2
    gc.collect()
    p2, genes2, bonds2 = peek_fields(savegame.peek(saved2))
    check(genes2 is False, 'peek no-genes world genes off')
    broken = make_broken_files(saved)
    for i in range(len(broken)):
        if i == 3:
            continue
        try:
            savegame.peek(broken[i])
            check(False, 'peek broken ' + str(i) + ' raises ValueError')
        except ValueError:
            check(True, 'peek broken ' + str(i) + ' raises ValueError')
        except Exception:
            check(False, 'peek broken ' + str(i) + ' raises ValueError')
    bad_parts = corrupt_parts(saved, tmp_path('viewer_open_badparts.npz'))
    try:
        p3, genes3, bonds3 = peek_fields(savegame.peek(bad_parts))
        check(genes3 is True, 'peek broken parts table still peeks genes')
    except Exception:
        check(False, 'peek broken parts table still peeks genes')

def run_part(fn, label):
    global FAILS
    try:
        fn()
    except Exception as e:
        FAILS = FAILS + 1
        print('FAIL ' + label + ' raised ' + type(e).__name__ + ' ' + str(e))
    gc.collect()

def main():
    if '--fixture' in sys.argv:
        run_part(part0, 'fixture')
        if FAILS == 0:
            print('FIXTURE OK')
            return 0
        print('FIXTURE FAILED')
        return 1
    run_part(part0, 'part 0')
    run_part(part1, 'part 1')
    run_part(part2, 'part 2')
    run_part(part3, 'part 3')
    run_part(part4, 'part 4')
    run_part(part5, 'part 5')
    run_part(part5b, 'part 5b')
    run_part(part6, 'part 6')
    if FAILS == 0:
        print('VIEWER OPEN OK')
        return 0
    print('VIEWER OPEN FAILED ' + str(FAILS))
    return 1

if __name__ == '__main__':
    sys.exit(main())
