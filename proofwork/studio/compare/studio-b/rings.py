"""rings.py - runs of equal neighbours in a ring.

A ring is a list of whole numbers whose last cell is the neighbour of the
first.  runs(ring) lists the runs of equal neighbours as (start, length,
value); a run may cross from the last cell back to the first and is then one
run starting where it begins.  unruns(items, n) rebuilds the ring from such a
list, in any order, or raises ValueError on bad coverage / bad fields.
"""


def runs(ring):
    """Runs of equal neighbours of a ring, sorted by start."""
    n = len(ring)
    if n == 0:
        return []
    if all(c == ring[0] for c in ring):
        return [(0, n, ring[0])]
    # A run begins exactly at a cell whose ring-predecessor differs from it.
    starts = [i for i in range(n) if ring[i] != ring[(i - 1) % n]]
    out = []
    for s in starts:
        v = ring[s]
        length = 1
        j = (s + 1) % n
        while length < n and ring[j] == v:
            length += 1
            j = (j + 1) % n
        out.append((s, length, v))
    out.sort()
    return out


def unruns(items, n):
    """Rebuild an n-cell ring from a list of (start, length, value) runs."""
    ring = [None] * n
    for run in items:
        start, length, value = run
        if not isinstance(start, int) or not isinstance(length, int):
            raise ValueError("run fields must be integers: %r" % (run,))
        if length < 1:
            raise ValueError("run length below 1: %r" % (run,))
        if not 0 <= start < n:
            raise ValueError("run start outside 0..%d: %r" % (n - 1, run))
        for k in range(length):
            i = (start + k) % n
            if ring[i] is not None:
                raise ValueError("cell %d covered more than once" % i)
            ring[i] = value
    if any(c is None for c in ring):
        raise ValueError("runs do not cover every cell")
    return ring
