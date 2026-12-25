def runs(ring):
    """Runs of equal neighbours in a ring, as (start, length, value), sorted by start."""
    n = len(ring)
    if n == 0:
        return []
    out = []
    i = 0
    while i < n:
        v = ring[i]
        j = i
        while j < n and ring[j] == v:
            j += 1
        out.append((i, j - i, v))
        i = j
    if len(out) > 1 and ring[-1] == ring[0]:
        first, last = out[0], out[-1]
        merged = (last[0], last[1] + first[1], first[2])
        out = [merged] + out[1:-1]
    out.sort(key=lambda r: r[0])
    return out


def unruns(items, n):
    """Rebuild a ring of n cells from a list of runs, in any order."""
    grid = [None] * n
    for start, length, value in items:
        if length < 1:
            raise ValueError("run length below 1")
        if not 0 <= start < n:
            raise ValueError("run start outside 0..n-1")
        for k in range(length):
            idx = (start + k) % n
            if grid[idx] is not None:
                raise ValueError("runs overlap or do not cover every cell")
            grid[idx] = value
    if any(cell is None for cell in grid):
        raise ValueError("runs do not cover every cell exactly once")
    return grid
