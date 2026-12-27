import kin_tmp
kin_tmp.use()
import sys
import numpy as np
import full_world
from full_world import world, run, state, same

FAILURES = []

def check(ok, name):
    if ok:
        print('OK   ' + name)
    else:
        print('FAIL ' + name)
        FAILURES.append(name)

def _count(v):
    if isinstance(v, int):
        return v
    if hasattr(v, '__len__'):
        return len(v)
    return int(v)

def _settings_of(w):
    p = w.p
    if hasattr(p, '__dict__'):
        items = []
        for k in sorted(vars(p).keys()):
            items.append((k, repr(vars(p)[k])))
        return repr(items)
    return repr(p)

def do_bp_hz(w):
    w.set_bp_dials(bp_hz16=16384)

def do_mut_sigma(w):
    w.set_bp_dials(mut_sigma=0.05)

def do_scramble(w):
    w.set_brain_scramble(1)

def do_brain_dials(w):
    w.set_brain_dials(1, 0)

def do_brain_size(w):
    w.set_brain_size(6554, 4096)

def do_brain_walk(w):
    w.set_brain_walk(1, 3000)

def do_bonds_shut(w):
    w.set_bonds(shut=True)

def do_bonds_on(w):
    w.set_bonds()

def do_terrain(w):
    import terrain
    w.set_terrain(terrain.build(w.p, w.geom, w.K, regions=True, sham=False, natural=True), 32768)

def do_bgenes(w):
    w.set_bgenes(5)

SWITCHES = [
    ('bp_hz', (), do_bp_hz),
    ('mut_sigma', (), do_mut_sigma),
    ('brain_scramble', (), do_scramble),
    ('brain_dials', (), do_brain_dials),
    ('brain_size', (), do_brain_size),
    ('brain_walk', (), do_brain_walk),
    ('bonds_shut', (), do_bonds_shut),
    ('bonds_on', (('bonds', False),), do_bonds_on),
    ('terrain', (('land', False),), do_terrain),
    ('bgenes', (('genes', False),), do_bgenes),
]

def _roundtrip(w, label):
    import rewind
    snaps = rewind.Snaps(keep=20, budget=1000000000)
    run(w, 100)
    snaps.take(w)
    s100 = state(w)
    run(w, 30)
    s130 = state(w)
    got = snaps.rewind(w)
    check(got == 100, label + ' rewind returns 100')
    diff = same(s100, state(w))
    check(diff == [], label + ' back at 100 ' + ','.join(diff))
    run(w, 30)
    diff2 = same(s130, state(w))
    check(diff2 == [], label + ' forward to 130 again ' + ','.join(diff2))
    del snaps

def part0():
    w = world()
    run(w, 130)
    s1 = state(w)
    del w
    w = world()
    run(w, 130)
    s2 = state(w)
    del w
    check(same(s1, s2) == [], 'fixture two worlds 130 steps same state')
    w = world()
    run(w, 100)
    births = 0
    deaths = 0
    for _ in range(30):
        r = w.step()
        births += _count(r['births'])
        deaths += _count(r['deaths'])
    check(births > 200, 'fixture more than 200 births in steps 100 to 130')
    check(deaths > 200, 'fixture more than 200 deaths in steps 100 to 130')
    check(np.any(w.bonds() != 0xFFFFFFFF), 'fixture bonds exist')
    del w
    for label, pairs, func in SWITCHES:
        w = world(**dict(pairs))
        run(w, 20)
        base = state(w)
        del w
        w = world(**dict(pairs))
        func(w)
        run(w, 20)
        switched = state(w)
        del w
        check(same(base, switched) != [], 'fixture switch changes world ' + label)

def part1():
    w = world()
    _roundtrip(w, 'part1')
    del w

def part2():
    import rewind
    snaps = rewind.Snaps(keep=20, budget=1000000000)
    w = world()
    run(w, 40)
    snaps.take(w)
    s40 = state(w)
    run(w, 40)
    snaps.take(w)
    s80 = state(w)
    run(w, 40)
    snaps.take(w)
    s120 = state(w)
    run(w, 20)
    send = state(w)
    got = snaps.rewind(w)
    check(got == 120, 'part2 first rewind returns 120')
    diff = same(s120, state(w))
    check(diff == [], 'part2 back at 120 ' + ','.join(diff))
    got = snaps.rewind(w)
    check(got == 80, 'part2 second rewind returns 80')
    diff = same(s80, state(w))
    check(diff == [], 'part2 back at 80 ' + ','.join(diff))
    run(w, 60)
    diff = same(send, state(w))
    check(diff == [], 'part2 forward to end again ' + ','.join(diff))
    del w
    del snaps
    snaps2 = rewind.Snaps(keep=20, budget=1000000000)
    w = world()
    run(w, 20)
    before = state(w)
    got = snaps2.rewind(w)
    check(got is None, 'part2 rewind with nothing older returns None')
    diff = same(before, state(w))
    check(diff == [], 'part2 empty rewind leaves world unchanged ' + ','.join(diff))
    del w
    del snaps2

def part3():
    import rewind
    refs = []
    w = world()
    run(w, 130)
    refs.append(state(w))
    del w
    w = world(bonds=False)
    run(w, 130)
    refs.append(state(w))
    del w
    w = world(genes=False)
    run(w, 130)
    refs.append(state(w))
    del w
    w = world(land=False)
    run(w, 130)
    refs.append(state(w))
    del w
    for label, pairs, func in SWITCHES:
        if pairs == (('land', False),):
            ref = refs[3]
        elif pairs == (('bonds', False),):
            ref = refs[1]
        elif pairs == (('genes', False),):
            ref = refs[2]
        else:
            ref = refs[0]
        snaps = rewind.Snaps(keep=20, budget=1000000000)
        w = world(**dict(pairs))
        run(w, 100)
        snaps.take(w)
        saved = state(w)
        saved_settings = _settings_of(w)
        run(w, 10)
        func(w)
        run(w, 20)
        got = snaps.rewind(w)
        check(got == 100, 'part3 ' + label + ' rewind returns 100')
        check(_settings_of(w) == saved_settings, 'part3 ' + label + ' settings back at 100')
        diff = same(saved, state(w))
        check(diff == [], 'part3 ' + label + ' back at 100 ' + ','.join(diff))
        run(w, 30)
        diff2 = same(ref, state(w))
        check(diff2 == [], 'part3 ' + label + ' forward 30 matches never flipped ' + ','.join(diff2))
        del w
        del snaps
    for label, pairs, func in SWITCHES:
        snaps = rewind.Snaps(keep=20, budget=1000000000)
        w = world(**dict(pairs))
        func(w)
        run(w, 100)
        snaps.take(w)
        saved = state(w)
        saved_settings = _settings_of(w)
        run(w, 30)
        got = snaps.rewind(w)
        check(got == 100, 'part3 ' + label + ' preflipped rewind returns 100')
        check(_settings_of(w) == saved_settings, 'part3 ' + label + ' preflipped settings stay flipped')
        diff = same(saved, state(w))
        check(diff == [], 'part3 ' + label + ' preflipped back at 100 ' + ','.join(diff))
        del w
        del snaps

def part4():
    import globe_cpu
    import globe_gpu
    w = world(land=False)
    _roundtrip(w, 'part4 land False')
    del w
    w = world(genes=False)
    _roundtrip(w, 'part4 genes False')
    del w
    p = globe_cpu.GlobeParams(N=16, F=4, n0=300, capacity=20000, seed=5, sun_total=2000.0, brains=1, brain_H=16)
    w = globe_gpu.GpuGlobe(p)
    _roundtrip(w, 'part4 old brain')
    del w
    p = globe_cpu.GlobeParams(N=16, F=4, n0=300, capacity=20000, seed=5, sun_total=2000.0, brains=0, brain_H=16)
    w = globe_gpu.GpuGlobe(p)
    _roundtrip(w, 'part4 no brains')
    del w

def part5():
    import rewind
    snaps = rewind.Snaps(keep=20, budget=1000000000)
    w = world()
    for _ in range(4):
        run(w, 25)
        snaps.take(w)
    taken = state(w)
    del w
    del snaps
    w = world()
    run(w, 100)
    plain = state(w)
    del w
    check(same(taken, plain) == [], 'part5 taking snapshots changes nothing')
    snaps = rewind.Snaps(keep=20, budget=1000000000)
    check(getattr(snaps, 'on', None) is True, 'part5 on is True at start')
    w = world()
    run(w, 50)
    snaps.take(w)
    check(len(snaps) == 1, 'part5 one snapshot before switch off')
    before = state(w)
    snaps.switch(w, False)
    check(len(snaps) == 0, 'part5 switch off drops snapshots')
    check(w.undo is None, 'part5 switch off undo is None')
    check(snaps.reach(w) == 0, 'part5 switch off reach is 0')
    diff = same(before, state(w))
    check(diff == [], 'part5 switch off leaves world unchanged ' + ','.join(diff))
    snaps.take(w)
    check(len(snaps) == 0, 'part5 take does nothing while off')
    s50 = state(w)
    snaps.switch(w, True)
    check(len(snaps) == 1, 'part5 switch on takes one snapshot at once')
    run(w, 30)
    s80 = state(w)
    got = snaps.rewind(w)
    check(got == 50, 'part5 rewind after switch on returns 50')
    diff = same(s50, state(w))
    check(diff == [], 'part5 back at 50 after switch on ' + ','.join(diff))
    run(w, 30)
    diff = same(s80, state(w))
    check(diff == [], 'part5 forward to 80 again ' + ','.join(diff))
    del w
    del snaps

def part6():
    import rewind
    snaps = rewind.Snaps(keep=3, budget=1000000000)
    w = world()
    maxlen = 0
    for _ in range(5):
        run(w, 10)
        snaps.take(w)
        if len(snaps) > maxlen:
            maxlen = len(snaps)
    check(maxlen <= 3, 'part6 keep 3 never holds more than 3')
    check(len(snaps) == 3, 'part6 keep 3 holds 3')
    check(snaps.reach(w) == w.t - snaps.items[0].t, 'part6 reach is now minus oldest t')
    del w
    del snaps
    snaps = rewind.Snaps(keep=20, budget=1)
    w = world()
    run(w, 10)
    snaps.take(w)
    run(w, 10)
    snaps.take(w)
    check(len(snaps) == 1, 'part6 budget 1 keeps only newest')
    check(snaps.items[0].t == w.t, 'part6 budget 1 newest is current step')
    del w
    del snaps
    snaps = rewind.Snaps(keep=20, budget=1000000000)
    w = world()
    run(w, 20)
    snaps.take(w)
    n1 = snaps.nbytes()
    snaps.take(w)
    n2 = snaps.nbytes()
    check(n2 < 1.2 * n1, 'part6 second take at same step shares most bytes')
    del w
    del snaps
    snaps = rewind.Snaps(keep=20, budget=1000000000)
    w = world()
    run(w, 20)
    snaps.take(w)
    n1 = snaps.nbytes()
    run(w, 30)
    snaps.take(w)
    n2 = snaps.nbytes()
    check(n2 > n1, 'part6 nbytes grows after births and a new take')
    del w
    del snaps

def part7():
    import rewind
    snaps = rewind.Snaps(keep=20, budget=1000000000)
    w = world()
    run(w, 10)
    snaps.take(w)
    asked = []
    original = w.brains.get_rows_fast
    def wrapped(slots, *args, **kwargs):
        for s in slots:
            asked.append(int(s))
        return original(slots, *args, **kwargs)
    w.brains.get_rows_fast = wrapped
    expected = set()
    for _ in range(60):
        r = w.step()
        for s in w.brains.listed_children(r['births']):
            expected.add(int(s))
    check(len(expected) > 0, 'part7 newborn slots were seen')
    check(len(asked) == len(set(asked)), 'part7 no slot asked for twice')
    check(set(asked) == expected, 'part7 asked slots are exactly newborn slots')
    del w
    del snaps

def _guard(func, label):
    try:
        func()
    except Exception as e:
        check(False, label + ' raised ' + type(e).__name__ + ': ' + str(e))

def main():
    if '--fixture' in sys.argv:
        _guard(part0, 'part0')
        if FAILURES:
            print('FIXTURE FAILED ' + str(len(FAILURES)))
            sys.exit(1)
        print('FIXTURE OK')
        sys.exit(0)
    _guard(part0, 'part0')
    _guard(part1, 'part1')
    _guard(part2, 'part2')
    _guard(part3, 'part3')
    _guard(part4, 'part4')
    _guard(part5, 'part5')
    _guard(part6, 'part6')
    _guard(part7, 'part7')
    if FAILURES:
        print('REWIND FULL FAILED ' + str(len(FAILURES)))
        sys.exit(1)
    print('REWIND FULL OK')
    sys.exit(0)

main()
