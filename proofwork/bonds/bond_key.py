# bond_key.py -- answer key for bonds between creatures (spec BOND-PHYSICS, P2 to P7).
# Only numpy. Whole numbers only: int64 / uint64 inside, never a float.
# No function changes its inputs.
import sys

import numpy as np

NONE = 0xFFFFFFFF


def _trunc_div(num, den):
    # den > 0. Division cut toward zero (numpy // rounds down).
    q = np.abs(np.asarray(num, dtype=np.int64)) // np.asarray(den, dtype=np.int64)
    return np.where(np.asarray(num, dtype=np.int64) < 0, -q, q).astype(np.int64, copy=False)


def _isqrt_u64(x):
    # Exact floor(sqrt(x)) for uint64 x, by bits from high to low.
    # Root of any x <= 2**62 is <= 2**31, so candidate squares fit in uint64.
    x = np.asarray(x, dtype=np.uint64)
    if x.size == 0:
        return np.zeros_like(x)
    k_max = (int(np.max(x)).bit_length() - 1) // 2
    if k_max < 0:
        return np.zeros_like(x)
    root = np.zeros_like(x)
    for k in range(k_max, -1, -1):
        cand = root | (np.uint64(1) << np.uint64(k))
        root = np.where(cand * cand <= x, cand, root)
    return root


def look(EM, L, face, a, b, g, p, q, wu, wv):
    # P2: position and speed of a partner, seen from the creature.
    L64 = np.int64(L)
    EMa = np.asarray(EM)
    bc = np.broadcast_arrays(
        np.asarray(face, dtype=np.int64), np.asarray(a, dtype=np.int64),
        np.asarray(b, dtype=np.int64), np.asarray(g, dtype=np.int64),
        np.asarray(p, dtype=np.int64), np.asarray(q, dtype=np.int64),
        np.asarray(wu, dtype=np.int64), np.asarray(wv, dtype=np.int64))
    face = np.array(bc[0], dtype=np.int64, copy=True)
    a = np.array(bc[1], dtype=np.int64, copy=True)
    b = np.array(bc[2], dtype=np.int64, copy=True)
    g = np.array(bc[3], dtype=np.int64, copy=True)
    p = np.array(bc[4], dtype=np.int64, copy=True)
    q = np.array(bc[5], dtype=np.int64, copy=True)
    wu = np.array(bc[6], dtype=np.int64, copy=True)
    wv = np.array(bc[7], dtype=np.int64, copy=True)
    ok = np.zeros(face.shape, dtype=bool)
    Dx = np.zeros(face.shape, dtype=np.int64)
    Dy = np.zeros(face.shape, dtype=np.int64)
    Wx = np.zeros(face.shape, dtype=np.int64)
    Wy = np.zeros(face.shape, dtype=np.int64)
    same = face == g
    if np.any(same):
        ok[same] = True
        Dx[same] = p[same] - a[same]
        Dy[same] = q[same] - b[same]
        Wx[same] = wu[same]
        Wy[same] = wv[same]
    valid_face = (face >= 0) & (face < 6) & (g >= 0) & (g < 6)
    if np.any(valid_face & ~same):
        fclip = np.clip(face, 0, 5)
        for d in range(4):
            nf = np.asarray(EMa[fclip, d, 0], dtype=np.int64)
            touch = valid_face & ~same & (g == nf)
            if not np.any(touch):
                continue
            dp = np.asarray(EMa[fclip, d, 1], dtype=np.int64)
            rev = np.asarray(EMa[fclip, d, 2], dtype=np.int64)
            R00 = np.asarray(EMa[fclip, d, 3], dtype=np.int64)
            R01 = np.asarray(EMa[fclip, d, 4], dtype=np.int64)
            R10 = np.asarray(EMa[fclip, d, 5], dtype=np.int64)
            R11 = np.asarray(EMa[fclip, d, 6], dtype=np.int64)
            is_u = (dp == 0) | (dp == 1)
            inward = np.where(is_u, p, q)
            along = np.where(is_u, q, p)
            o = np.where((dp == 1) | (dp == 3), inward, L64 - 1 - inward)
            s = np.where(rev == 1, L64 - 1 - along, along)
            if d in (0, 2):
                out_coord = L64 + o
            else:
                out_coord = -1 - o
            if d in (0, 1):
                pos_u = out_coord
                pos_v = s
            else:
                pos_u = s
                pos_v = out_coord
            # W = transpose(R) * w : (R00*wu + R10*wv, R01*wu + R11*wv)
            Wx_t = R00 * wu + R10 * wv
            Wy_t = R01 * wu + R11 * wv
            ok[touch] = True
            Dx[touch] = pos_u[touch] - a[touch]
            Dy[touch] = pos_v[touch] - b[touch]
            Wx[touch] = Wx_t[touch]
            Wy[touch] = Wy_t[touch]
    return ok, Dx, Dy, Wx, Wy


def flow(bond, alive, e, valve, shut):
    # P3: energy flow from one snapshot, each unordered bond once.
    bond_arr = np.asarray(bond)
    if bond_arr.ndim != 2:
        return np.zeros(0, dtype=np.int64)
    cap = int(bond_arr.shape[0])
    if cap == 0:
        return np.zeros(0, dtype=np.int64)
    if shut:
        return np.zeros(cap, dtype=np.int64)
    alive_arr = np.asarray(alive) != 0
    e_arr = np.asarray(e, dtype=np.uint64)
    valve_arr = np.asarray(valve, dtype=np.int64)
    src = np.repeat(np.arange(cap, dtype=np.int64), 6)
    dst = np.asarray(bond_arr, dtype=np.int64).ravel()
    valid = ((dst != np.int64(NONE)) & (dst >= 0) & (dst < cap) & (dst != src)
             & alive_arr[src] & alive_arr[np.clip(dst, 0, cap - 1)])
    if not np.any(valid):
        return np.zeros(cap, dtype=np.int64)
    lo = np.minimum(src[valid], dst[valid])
    hi = np.maximum(src[valid], dst[valid])
    _uniq, first = np.unique(lo * np.int64(cap) + hi, return_index=True)
    s = lo[first]
    d = hi[first]
    es = e_arr[s]
    ed = e_arr[d]
    diff = np.where(es >= ed, es - ed, ed - es)
    min_valve = np.minimum(valve_arr[s], valve_arr[d]).astype(np.uint64)
    q = (diff * min_valve) >> np.uint64(19)
    contrib = np.where(es > ed, -q.astype(np.int64),
                       np.where(es < ed, q.astype(np.int64), np.int64(0)))
    delta = np.zeros(cap, dtype=np.int64)
    np.add.at(delta, s, contrib)
    np.add.at(delta, d, -contrib)
    return delta


def pull(EM, L, bond, alive, face, pu, pv, vu, vv):
    # P4: spring + damping, summed over the creature's bonds.
    bond_arr = np.asarray(bond)
    if bond_arr.ndim != 2:
        return np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64)
    cap = int(bond_arr.shape[0])
    fx = np.zeros(cap, dtype=np.int64)
    fy = np.zeros(cap, dtype=np.int64)
    if cap == 0:
        return fx, fy
    alive_arr = np.asarray(alive) != 0
    face_arr = np.asarray(face, dtype=np.int64)
    pu_arr = np.asarray(pu, dtype=np.int64)
    pv_arr = np.asarray(pv, dtype=np.int64)
    vu_arr = np.asarray(vu, dtype=np.int64)
    vv_arr = np.asarray(vv, dtype=np.int64)
    src = np.repeat(np.arange(cap, dtype=np.int64), 6)
    dst = np.asarray(bond_arr, dtype=np.int64).ravel()
    valid = (dst != np.int64(NONE)) & (dst < cap) & (dst >= 0) & alive_arr[src]
    valid = valid & alive_arr[np.clip(dst, 0, cap - 1)]
    if not np.any(valid):
        return fx, fy
    s = src[valid]
    d = dst[valid]
    ok, Dx, Dy, Wx, Wy = look(EM, L, face_arr[s], pu_arr[s], pv_arr[s],
                              face_arr[d], pu_arr[d], pv_arr[d], vu_arr[d], vv_arr[d])
    if not np.any(ok):
        return fx, fy
    s = s[ok]; d = d[ok]
    Dx = Dx[ok]; Dy = Dy[ok]; Wx = Wx[ok]; Wy = Wy[ok]
    dist2 = (np.abs(Dx).astype(np.uint64) * np.abs(Dx).astype(np.uint64)
             + np.abs(Dy).astype(np.uint64) * np.abs(Dy).astype(np.uint64))
    r = _isqrt_u64(dist2).astype(np.int64)
    sx = np.zeros(Dx.shape, dtype=np.int64)
    sy = np.zeros(Dy.shape, dtype=np.int64)
    nz = r != 0
    if np.any(nz):
        sx[nz] = _trunc_div(Dx[nz] * (r[nz] - np.int64(65536)), np.int64(4) * r[nz])
        sy[nz] = _trunc_div(Dy[nz] * (r[nz] - np.int64(65536)), np.int64(4) * r[nz])
    dxm = _trunc_div(Wx - vu_arr[s], np.int64(32))
    dym = _trunc_div(Wy - vv_arr[s], np.int64(32))
    np.add.at(fx, s, sx + dxm)
    np.add.at(fy, s, sy + dym)
    return fx, fy


def clear(EM, L, bond, alive, face, pu, pv):
    # P5: clear bonds after the move; each bond counted once.
    bond_arr = np.asarray(bond)
    if bond_arr.ndim != 2:
        return np.zeros((0, 6), dtype=np.uint32), 0, 0
    cap = int(bond_arr.shape[0])
    bond_u32 = np.asarray(bond_arr, dtype=np.uint32)
    if cap == 0:
        return np.zeros((0, 6), dtype=np.uint32), 0, 0
    alive_arr = np.asarray(alive) != 0
    face_arr = np.asarray(face, dtype=np.int64)
    pu_arr = np.asarray(pu, dtype=np.int64)
    pv_arr = np.asarray(pv, dtype=np.int64)
    src = np.repeat(np.arange(cap, dtype=np.int64), 6)
    dst = np.asarray(bond_arr, dtype=np.int64).ravel()
    non_none = dst != np.int64(NONE)
    in_range = non_none & (dst >= 0) & (dst < cap)
    clipped = np.clip(dst, 0, cap - 1)
    dead = np.zeros(dst.shape, dtype=bool)
    too_far = np.zeros(dst.shape, dtype=bool)
    if np.any(in_range):
        dead[in_range] = (~alive_arr[src[in_range]]) | (~alive_arr[clipped[in_range]])
        ok, Dx, Dy, _Wx, _Wy = look(EM, L, face_arr[src[in_range]], pu_arr[src[in_range]], pv_arr[src[in_range]],
                                    face_arr[clipped[in_range]], pu_arr[clipped[in_range]], pv_arr[clipped[in_range]],
                                    np.zeros(int(np.count_nonzero(in_range)), dtype=np.int64),
                                    np.zeros(int(np.count_nonzero(in_range)), dtype=np.int64))
        dist2 = (np.abs(Dx).astype(np.uint64) * np.abs(Dx).astype(np.uint64)
                 + np.abs(Dy).astype(np.uint64) * np.abs(Dy).astype(np.uint64))
        thr = np.uint64(4 * 65536) * np.uint64(4 * 65536)
        tf = np.zeros(dst.shape, dtype=bool)
        # map back: positions of in_range in flat order
        idx = np.flatnonzero(in_range)
        tf[idx] = (~ok) | (dist2 > thr)
        too_far = tf
    # out-of-range (non-NONE, not in range) counts as snapped, not dead
    out_range = non_none & (~in_range)
    ending = (in_range & (dead | too_far)) | out_range
    # Count each unordered pair once, even if only one side lists it.
    died = 0
    snapped_in = 0
    if np.any(ending & in_range):
        idx_e = np.flatnonzero(ending & in_range)
        lo_e = np.minimum(src[idx_e], dst[idx_e])
        hi_e = np.maximum(src[idx_e], dst[idx_e])
        _u, first_local = np.unique(lo_e * np.int64(cap) + hi_e, return_index=True)
        dead_first = dead[idx_e[first_local]]
        died = int(np.count_nonzero(dead_first))
        snapped_in = int(np.count_nonzero(~dead_first))
    # Out-of-range partners have no row, so each such entry is a pair of its own.
    snapped_out = int(np.count_nonzero(ending & out_range))
    snapped = snapped_in + snapped_out
    new_bond = np.where(ending.reshape(bond_u32.shape), np.uint32(NONE), bond_u32).astype(np.uint32, copy=False)
    return new_bond, died, snapped


def births(bond, child, parent, stay_child, draw):
    # P6: new bonds at birth. draw is already (h3(parent, 6020) & 65535).
    bond_arr = np.asarray(bond)
    if bond_arr.ndim != 2:
        return np.zeros((0, 6), dtype=np.uint32), 0, 0
    cap = int(bond_arr.shape[0])
    new_bond = np.array(bond_arr, dtype=np.uint32, copy=True)
    child_arr = np.asarray(child, dtype=np.int64).ravel()
    parent_arr = np.asarray(parent, dtype=np.int64).ravel()
    stay_arr = np.asarray(stay_child, dtype=np.int64).ravel()
    draw_arr = np.asarray(draw, dtype=np.int64).ravel()
    n = int(child_arr.shape[0])
    if n == 0 or cap == 0:
        return new_bond, 0, 0
    valid = (child_arr >= 0) & (child_arr < cap) & (parent_arr >= 0) & (parent_arr < cap) & (child_arr != parent_arr)
    first_empty = np.full(n, -1, dtype=np.int64)
    pclip = np.clip(parent_arr, 0, cap - 1)
    bond_i = np.asarray(bond_arr, dtype=np.int64)
    for c in range(6):
        m = (first_empty == -1) & valid & (bond_i[pclip, c] == np.int64(NONE))
        first_empty[m] = c
    wants = valid & (draw_arr < stay_arr)
    made_mask = wants & (first_empty != -1)
    full_mask = wants & (first_empty == -1)
    if np.any(made_mask):
        pm = parent_arr[made_mask]
        cm = child_arr[made_mask]
        new_bond[pm, first_empty[made_mask]] = cm.astype(np.uint32)
        new_bond[cm, :] = np.uint32(NONE)
        new_bond[cm, 0] = pm.astype(np.uint32)
    return new_bond, int(np.count_nonzero(made_mask)), int(np.count_nonzero(full_mask))


def body_check(bond, alive):
    # The four body checks. Survives a broken table without crashing.
    try:
        bond_arr = np.asarray(bond)
        alive_raw = np.asarray(alive)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "bonds": 0, "bodies": 0,
                "size": np.zeros(0, dtype=np.int64), "errors": [str(exc)]}
    if bond_arr.ndim != 2 or bond_arr.shape[1] != 6:
        n = int(alive_raw.shape[0]) if alive_raw.ndim == 1 else 0
        return {"ok": False, "bonds": 0, "bodies": 0,
                "size": np.zeros(n, dtype=np.int64), "errors": ["bond table is not (cap, 6)"]}
    cap = int(bond_arr.shape[0])
    errors = []
    if alive_raw.ndim != 1 or int(alive_raw.shape[0]) != cap:
        errors.append("alive length does not match bond table")
        alive_bool = np.zeros(cap, dtype=bool)
        if alive_raw.ndim == 1:
            m = min(cap, int(alive_raw.shape[0]))
            if m > 0:
                alive_bool[:m] = alive_raw[:m] != 0
    else:
        alive_bool = alive_raw != 0
    try:
        bond_i = np.asarray(bond_arr, dtype=np.int64)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "bonds": 0, "bodies": 0,
                "size": np.zeros(cap, dtype=np.int64), "errors": errors + [str(exc)]}
    if cap == 0:
        return {"ok": len(errors) == 0, "bonds": 0, "bodies": 0,
                "size": np.zeros(0, dtype=np.int64), "errors": errors}
    rows = np.repeat(np.arange(cap, dtype=np.int64), 6)
    entries = bond_i.ravel()
    non_none = entries != np.int64(NONE)
    # 3. duplicate partner in one row
    dup = False
    for c1 in range(6):
        for c2 in range(c1 + 1, 6):
            if np.any((bond_i[:, c1] == bond_i[:, c2]) & (bond_i[:, c1] != np.int64(NONE))):
                dup = True
                break
        if dup:
            break
    if dup:
        errors.append("partner listed twice in a row")
    valid_range = non_none & (entries >= 0) & (entries < cap)
    if np.any(non_none & ~((entries >= 0) & (entries < cap))):
        # NONE itself is excluded by non_none; anything else out of range is an error
        errors.append("bond past the last slot")
    if np.any(valid_range & (entries == rows)):
        errors.append("bond to itself")
    clipped = np.clip(entries, 0, cap - 1)
    if np.any(valid_range & (~alive_bool[clipped])):
        errors.append("bond to a dead slot")
    if np.any(non_none & (~alive_bool[rows])):
        errors.append("bond from a dead slot")
    # 1. symmetry
    if np.any(valid_range):
        contains = np.zeros(entries.shape, dtype=bool)
        for c in range(6):
            contains |= (bond_i[clipped, c] == rows)
        if np.any(valid_range & (~contains)):
            errors.append("bond not listed by both partners")
    # Unique unordered pairs (for the bonds count) and alive-alive edges.
    bonds = 0
    bonds_alive = 0
    parent = np.arange(cap, dtype=np.int64)
    if np.any(valid_range & (entries != rows)):
        lo = np.minimum(rows, clipped)
        hi = np.maximum(rows, clipped)
        keys_all = lo * np.int64(cap) + hi
        sel = valid_range & (entries != rows)
        if np.any(sel):
            bonds = int(np.unique(keys_all[sel]).shape[0])
        both_alive = sel & alive_bool[rows] & alive_bool[clipped]
        if np.any(both_alive):
            uniq = np.unique(keys_all[both_alive])
            bonds_alive = int(uniq.shape[0])
            U = (uniq // np.int64(cap)).astype(np.int64)
            V = (uniq % np.int64(cap)).astype(np.int64)
            # Parallel union-find: merge hi root into lo root, then pointer-jump flatten.
            for _round in range(1024):
                while np.any(parent[parent] != parent):
                    parent = parent[parent]
                ru = parent[U]; rv = parent[V]
                if np.all(ru == rv):
                    break
                lo_r = np.minimum(ru, rv); hi_r = np.maximum(ru, rv)
                diff = hi_r != lo_r
                np.minimum.at(parent, hi_r[diff], lo_r[diff])
        else:
            U = np.zeros(0, dtype=np.int64); V = np.zeros(0, dtype=np.int64)
    else:
        U = np.zeros(0, dtype=np.int64); V = np.zeros(0, dtype=np.int64)
    # Final flatten (in case the loop above broke on a merge round).
    for _ in range(64):
        if not np.any(parent[parent] != parent):
            break
        parent = parent[parent]
    alive_idx = np.flatnonzero(alive_bool)
    size = np.zeros(cap, dtype=np.int64)
    if alive_idx.shape[0] == 0:
        bodies = 0
    else:
        roots = parent[alive_idx]
        uniq_roots, inverse, counts = np.unique(roots, return_inverse=True, return_counts=True)
        bodies = int(uniq_roots.shape[0])
        size[alive_idx] = counts[inverse].astype(np.int64)
        # 4. bonds = living - bodies
        if bonds_alive != int(alive_idx.shape[0] - bodies):
            errors.append("number of bonds is not living creatures minus bodies")
    return {"ok": len(errors) == 0, "bonds": int(bonds), "bodies": int(bodies),
            "size": size.astype(np.int64, copy=False), "errors": errors}


def _selftest():
    ONE = 65536
    L = 32 * ONE
    try:
        import globe_geom
        EM = globe_geom.build_edge_map()
    except Exception:
        EM = np.zeros((6, 4, 7), dtype=np.int32)
    def table(n, pairs):
        b = np.full((n, 6), NONE, np.uint32)
        for i, j in pairs:
            for x, y in ((i, j), (j, i)):
                b[x, int(np.flatnonzero(b[x] == NONE)[0])] = y
        return b
    def I(*x):
        return np.array(x, np.int64)
    two = table(2, [(0, 1)])
    alive = np.ones(2, np.uint8)
    fx, fy = pull(EM, L, two, alive, I(0, 0), I(10 * ONE, 13 * ONE), I(10 * ONE, 10 * ONE), I(0, 0), I(0, 0))
    assert fx.tolist() == [32768, -32768] and fy.tolist() == [0, 0], (fx, fy)
    d = flow(two, alive, np.array([8000, 0], np.uint32), I(ONE, ONE), False)
    assert d.tolist() == [-1000, 1000], d
    ok, Dx, Dy, Wx, Wy = look(EM, L, I(0), I(10 * ONE), I(10 * ONE), I(0), I(13 * ONE), I(10 * ONE), I(1), I(2))
    assert bool(ok[0]) and int(Dx[0]) == 3 * ONE and int(Dy[0]) == 0
    nb, died, snapped = clear(EM, L, two, alive, I(0, 0), I(10 * ONE, 17 * ONE), I(10 * ONE, 10 * ONE))
    assert died == 0 and snapped == 1 and bool((nb == NONE).all())
    nb2, made, full = births(np.full((4, 6), NONE, np.uint32), I(3), I(1), I(ONE), I(0))
    assert made == 1 and full == 0 and int(nb2[1, 0]) == 3 and int(nb2[3, 0]) == 1
    r = body_check(table(6, [(0, 1), (1, 2), (3, 4)]), np.ones(6, np.uint8))
    assert r["ok"] and r["bonds"] == 3 and r["bodies"] == 3 and r["size"].tolist() == [3, 3, 3, 2, 2, 1], r
    # isqrt exactness at the top of the promised range
    assert int(_isqrt_u64(np.array([1 << 62], dtype=np.uint64))[0]) == (1 << 31)
    assert int(_isqrt_u64(np.array([(1 << 62) - 1], dtype=np.uint64))[0]) == (1 << 31) - 1
    print("BOND KEY SELFTEST OK")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
