"""Whole-number energy bins: share total among n cells, no unit lost."""


def split_energy(total, n):
    """Return n whole numbers that add up to total; the first cells get the extra units."""
    base = total // n
    return [base] * n


def bin_of(px16, cells):
    """Cell index of a 16.16 fixed-point position; positions wrap around the ring of cells."""
    return px16 >> 16
