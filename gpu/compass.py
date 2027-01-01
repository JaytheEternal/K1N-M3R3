# compass.py -- creatures sense and push in east and north (spec GLOBE-DIRECTIONS).
# The table and its plain numpy twins. Numpy only; the shader does the same sums.
import numpy as np

import globe_geom as gg

SCALE = 16384


def table(geom):
    """(S, 4) int32: rint(J * 16384) per square, in the order J00, J01, J10, J11
    (J00 = Tu.east, J01 = Tv.east, J10 = Tu.north, J11 = Tv.north), squares in sq
    order, sq = f*N*N + x*N + y. J is divided by sqrt(det J), so det J = 1 and the
    way back is [[J11, -J01], [-J10, J00]]: one table serves both ways."""
    N = geom["N"]
    f, x, y = np.indices((6, N, N)).reshape(3, -1)
    X, Y = np.tan(gg.angles(x, N)), np.tan(gg.angles(y, N))
    d = geom["centre"]
    eu, ev = gg.FRAMES[f, 1].astype(float), gg.FRAMES[f, 2].astype(float)
    east = np.stack([-d[:, 1], d[:, 0], np.zeros(len(d))], 1) \
        / np.hypot(d[:, 0], d[:, 1])[:, None]
    north = np.cross(d, east)
    tu = (1 + X * X)[:, None] * (eu - d * (d * eu).sum(1)[:, None])
    tv = (1 + Y * Y)[:, None] * (ev - d * (d * ev).sum(1)[:, None])
    j00, j01 = (tu * east).sum(1), (tv * east).sum(1)
    j10, j11 = (tu * north).sum(1), (tv * north).sum(1)
    root = np.sqrt(j00 * j11 - j01 * j10)
    J = np.stack([j00, j01, j10, j11], 1) / root[:, None]
    return np.rint(J * SCALE).astype(np.int32)


def _round_div(values, divisor):
    """values / divisor rounded to the nearest, halves away from zero (integers)."""
    v = np.asarray(values, np.int64)
    sign = np.where(v < 0, -1, 1)
    return sign * ((np.abs(v) + divisor // 2) // divisor)


def turn_in(J, su, sv):
    """A pair of senses (su, sv) to (east, north): J00*su + J01*sv and
    J10*su + J11*sv, each / 16384 rounded to the nearest, halves away from zero.
    Then, if the larger size of the two is above 127, both become value * 127 / m,
    cut toward zero, so the direction stays. J is one square's (4,) row, or an
    (..., 4) array broadcast against su and sv."""
    J = np.asarray(J, np.int64)
    east = _round_div(J[..., 0] * np.asarray(su, np.int64)
                      + J[..., 1] * np.asarray(sv, np.int64), SCALE)
    north = _round_div(J[..., 2] * np.asarray(su, np.int64)
                       + J[..., 3] * np.asarray(sv, np.int64), SCALE)
    m = np.maximum(np.abs(east), np.abs(north))
    over = m > 127
    if np.any(over):
        east = np.where(over, np.trunc(east * 127 / np.maximum(m, 1)).astype(np.int64), east)
        north = np.where(over, np.trunc(north * 127 / np.maximum(m, 1)).astype(np.int64), north)
    return east, north


def push_out(J, o0, o1, push_q):
    """The brain's push (o0, o1), east and north, back to the face's (tx, ty):
    tx = (J11*o0 - J01*o1) * push_q, ty = (J00*o1 - J10*o0) * push_q, in int64,
    each / 16384 rounded to the nearest, halves away from zero, once."""
    J = np.asarray(J, np.int64)
    tx = (J[..., 3] * np.asarray(o0, np.int64)
          - J[..., 1] * np.asarray(o1, np.int64)) * np.int64(push_q)
    ty = (J[..., 0] * np.asarray(o1, np.int64)
          - J[..., 2] * np.asarray(o0, np.int64)) * np.int64(push_q)
    return _round_div(tx, SCALE), _round_div(ty, SCALE)
