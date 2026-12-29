# memory_need.py -- how much graphics memory a world needs, and how much this program may still take (viewer 0.3.6, step 1).
# world_bytes counts the tables that globe_gpu, brain, brain_v2, forest_world and painter create; test_memory_need.py compares it
# with the tables of real worlds, so a new table that is not counted here makes that test fail.
import ctypes
import sys

import numpy as np

SPARE = 400_000_000   # room for the picture, for reading tables back and for the driver itself
FOREST_WORDS = 11     # numbers per square: cover and soil twice, seeds, light, four neighbours, the store


def brain_places(limit=2147483644):
    """Most places a brain_v2 world may have: its tables take at most 4 blocks, and one
    block holds floor(limit / (4 * BW)) places, where limit is the smaller of the card's
    max-buffer-size and max-storage-buffer-binding-size (see BrainV2 in brain_v2.py).
    The default limit gives 2,001,380 places."""
    import brain_v2 as b2
    return 4 * (int(limit) // (4 * b2.layout_v2()["BW"]))


def snap_copy_bytes(p, genes=False, bonds=False):
    """Bytes of the card buffers a smooth rewind point copies the large tables into:
    parts, brain memories, and body genes and bonds when they are on. These are the
    viewer's, kept for the next point and freed with the world, so they are counted
    here and not in world_bytes, which counts the world's own tables."""
    cap = int(p.capacity)
    total = 4 * p.NROWS * cap
    if p.brains and p.brain_v2:
        total += 4 * 32 * cap          # brain memories, HMAX words a place
    if genes:
        total += 40 * cap
    if bonds:
        total += 24 * cap
    return total


def world_bytes(p, genes=False, bonds=False):
    """Bytes on the graphics card for a world with these settings (GlobeParams), the picture's own tables included."""
    import chem_world as cw
    import senses
    cap, S, F = int(p.capacity), int(p.S), int(p.F)
    layers = (senses.rows(p)[0][:senses.rows(p)[1], 0] >> 16) & 0xFF
    ground = 8 * F * S + 76 * S + 8 * F * S + 4 * S   # fields twice, maps, requests per square, square colours
    ground += 4 * S * (int(np.any(layers == senses.CROWD)) + int(np.any(layers == senses.TREES)))
    if p.forests:
        ground += FOREST_WORDS * 4 * S
    place = 4 * p.NROWS + 8 + 4 + 4 + 12              # creatures, two lists, families, painter
    if p.chem_k or p.chem_preset or p.tox_on:
        place += 4 * cw.genome_words(F)
    if p.bp_on:
        place += 8
        if not p.brains:
            place += 8                                # births list
    if p.brains and p.brain_v2:
        import brain_v2 as b2
        place += 4 * (b2.layout_v2()["BW"] + b2.I + b2.HMAX + b2.O + 2 + 1) + 4 + 256   # + living list and scratch
    elif p.brains:
        import brain
        place += 4 * (brain.layout(p.brain_H)["BW"] + brain.I + p.brain_H + brain.O + 2)
    if genes or bonds:
        place += 44
    if bonds:
        place += 40
    return 130_000 + ground + cap * place             # and the small fixed tables


class _Guid(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]

    def __init__(self, text):
        h = text.replace("-", "")
        super().__init__(int(h[:8], 16), int(h[8:12], 16), int(h[12:16], 16), (ctypes.c_ubyte * 8)(*bytes.fromhex(h[16:])))


class _Desc(ctypes.Structure):
    _fields_ = [("name", ctypes.c_wchar * 128), ("vendor", ctypes.c_uint32), ("device", ctypes.c_uint32),
                ("sub", ctypes.c_uint32), ("rev", ctypes.c_uint32), ("own", ctypes.c_size_t), ("system", ctypes.c_size_t),
                ("shared", ctypes.c_size_t), ("luid", ctypes.c_uint64)]


class _Info(ctypes.Structure):
    _fields_ = [(k, ctypes.c_uint64) for k in ("budget", "used", "free_reserve", "reserved")]


def cards():
    """[(name, bytes of its own memory, bytes this program may still take)] of every graphics card Windows knows; [] when unknown."""
    rows = []
    if sys.platform != "win32":
        return rows

    def call(obj, index, *types):
        table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *types)(table[index])

    def release(obj):
        call(obj, 2)(obj)

    try:
        fac = ctypes.c_void_p()
        make = ctypes.windll.dxgi.CreateDXGIFactory1
        if make(ctypes.byref(_Guid("770aae78-f26f-4dba-a829-253c83d1b387")), ctypes.byref(fac)):
            return rows
        i = 0
        while True:
            ad = ctypes.c_void_p()
            if call(fac, 12, ctypes.c_uint, ctypes.c_void_p)(fac, i, ctypes.byref(ad)):   # EnumAdapters1
                break
            i += 1
            desc = _Desc()
            call(ad, 8, ctypes.c_void_p)(ad, ctypes.byref(desc))   # GetDesc
            a3 = ctypes.c_void_p()
            iid = _Guid("645967a4-1392-4310-a798-8053ce3e93fd")    # IDXGIAdapter3
            if not call(ad, 0, ctypes.c_void_p, ctypes.c_void_p)(ad, ctypes.byref(iid), ctypes.byref(a3)):
                info = _Info()
                if not call(a3, 14, ctypes.c_uint, ctypes.c_int, ctypes.c_void_p)(a3, 0, 0, ctypes.byref(info)):
                    rows.append((desc.name, int(desc.own), max(0, int(info.budget) - int(info.used))))
                release(a3)
            release(ad)
        release(fac)
    except (OSError, AttributeError):
        pass
    return rows


def card_room(name=None):
    """(bytes this program may still take, card name) from Windows (DXGI video memory budget); (None, None) where unknown.
    name: the adapter wgpu uses; without a match, the card with the most memory of its own."""
    rows = cards()
    if not rows:
        return None, None
    best = max(rows, key=lambda r: (name is not None and r[0] == name, r[1], r[2]))
    return best[2], best[0]


def verdict(need, room, old=0):
    """"fits", "after closing" (only once the world of `old` bytes is closed) or "too big"; an unknown room counts as fits."""
    if room is None or need + SPARE <= room:
        return "fits"
    return "after closing" if need + SPARE <= room + old else "too big"


def size_text(n):
    """1.2 GB, 350 MB."""
    return "%.1f GB" % (n / 1e9) if n >= 1e9 else "%d MB" % max(1, round(n / 1e6))


if __name__ == "__main__":
    print(card_room())
