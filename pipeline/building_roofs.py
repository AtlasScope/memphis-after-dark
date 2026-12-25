"""Fits houses: a few rectangles, each with a gable, hip, shed or flat roof.

The outline is squared up in the house's own frame and cut into rectangles, the biggest first; a rectangle
that covers two different roofs, such as a tall front and a low rear, is cut where the lidar shows the step.
Every roof is
    height = eave + slope x (distance in from the eaves)
which is linear in the two unknowns once the form is chosen, so all forms are solved and the best one kept.
Finally each wing is run on into the roof beside it as far as the ridge, so that they meet in proper valleys.
"""
import numpy as np
from numba import njit

GABLE_U, GABLE_V, SHED_U0, SHED_U1, SHED_V0, SHED_V1, FLAT = 0, 1, 2, 3, 4, 5, 6
HIP_A, HIP_B = 1, 2


def _cluster(x, w, gap):
    """Merges coordinates closer than gap; long walls decide where the common line lies."""
    o = np.argsort(x)
    x, w = x[o], w[o]
    out = []
    group = [0]
    for i in range(1, len(x)):
        if x[i] - x[group[0]] > gap or x[i] - x[i - 1] > gap * 0.75:
            out.append(group)
            group = []
        group.append(i)
    out.append(group)
    line = []
    for g in out:
        ww = w[g] ** 2 + 1e-6
        line.append(float(np.sum(x[g] * ww) / ww.sum()))
    return line


@njit(cache=True)
def _fill(px, py, us, vs, step):
    """Share of every cell between the lines us and vs that lies inside a polygon, by sampling."""
    nu, nv = len(us) - 1, len(vs) - 1
    out = np.zeros((nv, nu))
    n = len(px) - 1
    for j in range(nv):
        ky = max(2, min(12, int((vs[j + 1] - vs[j]) / step + 0.5)))
        for b in range(ky):
            y = vs[j] + (b + 0.5) / ky * (vs[j + 1] - vs[j])
            cut = np.empty(n)
            c = 0
            for k in range(n):
                y0, y1 = py[k], py[k + 1]
                if (y0 > y) != (y1 > y):
                    cut[c] = px[k] + (y - y0) / (y1 - y0) * (px[k + 1] - px[k])
                    c += 1
            q = np.sort(cut[:c])
            for i in range(nu):
                a = 0.0
                for k in range(0, c - 1, 2):
                    a += max(0.0, min(q[k + 1], us[i + 1]) - max(q[k], us[i]))
                out[j, i] += a / max(us[i + 1] - us[i], 1e-9) / ky
    return out


def rectangles(poly, least=3.5, most=7, gap=1.2):
    """
    Cuts an outline given in u and v into rectangles [u0, v0, u1, v1], the main body first.
    Also returns the share of the outline that is covered and the share of the cover that lies outside.
    """
    p = np.asarray(poly.exterior.coords)
    d = np.diff(p, axis=0)
    l = np.hypot(d[:, 0], d[:, 1])
    mid = (p[1:] + p[:-1]) / 2
    along_v = np.abs(d[:, 0]) < 0.36 * np.abs(d[:, 1])
    along_u = np.abs(d[:, 1]) < 0.36 * np.abs(d[:, 0])
    lo, hi = p.min(0), p.max(0)
    us = _cluster(np.r_[mid[along_v, 0], lo[0], hi[0]], np.r_[l[along_v], 0.3, 0.3], gap)
    vs = _cluster(np.r_[mid[along_u, 1], lo[1], hi[1]], np.r_[l[along_u], 0.3, 0.3], gap)
    # Slanted walls and round bays: without lines of their own the corners would be lost.
    odd = ~(along_u | along_v) & (l > 2.5)
    if odd.any() and len(us) < 14 and len(vs) < 14:
        us = _cluster(np.r_[us, mid[odd, 0]], np.r_[np.full(len(us), 5.0), np.full(odd.sum(), 0.5)], gap)
        vs = _cluster(np.r_[vs, mid[odd, 1]], np.r_[np.full(len(vs), 5.0), np.full(odd.sum(), 0.5)], gap)
    us, vs = np.array(us[:24]), np.array(vs[:24])
    if len(us) < 2 or len(vs) < 2:
        return [], 0.0, 1.0
    size = np.outer(np.diff(vs), np.diff(us))
    fill = _fill(p[:, 0], p[:, 1], us, vs, 0.4) * size
    full = fill > 0.5 * size
    if not full.any():
        return [], 0.0, 1.0
    out = _cover(size, full.copy(), us, vs, least, most)
    got = np.zeros_like(full)
    for a in out:
        got[a[2] : a[3], a[0] : a[1]] = True
    hit = float(fill[got].sum())
    rects = [np.array([us[a[0]], vs[a[2]], us[a[1]], vs[a[3]]]) for a in out]
    return rects, hit / max(poly.area, 1e-6), 1 - hit / max(float(size[got].sum()), 1e-6)


@njit(cache=True)
def _cover(size, full, us, vs, least, most):
    """Cuts the filled cells into rectangles, each time the one with the most area."""
    nv, nu = size.shape
    out = np.zeros((most, 4), np.int64)
    n = 0
    while n < most:
        best, pick = 0.0, (0, 0, 0, 0)
        for x0 in range(nu):
            for y0 in range(nv):
                if not full[y0, x0]:
                    continue
                lim = nu
                for y1 in range(y0 + 1, nv + 1):
                    x = x0
                    while x < lim and full[y1 - 1, x]:
                        x += 1
                    lim = x
                    if lim == x0:
                        break
                    w, h = us[lim] - us[x0], vs[y1] - vs[y0]
                    score = w * h * (1.0 if min(w, h) > 1.4 else 0.4)
                    if score > best:
                        best, pick = score, (x0, lim, y0, y1)
        x0, x1, y0, y1 = pick
        if best <= 0 or (n > 0 and (us[x1] - us[x0]) * (vs[y1] - vs[y0]) < least):
            break
        full[y0:y1, x0:x1] = False
        out[n] = (x0, x1, y0, y1)
        n += 1
    return out[:n]


@njit(cache=True)
def inset(kind, hips, u, v, r):
    """Distance in from the eaves of rectangle r = (u0, v0, u1, v1), measured the way the roof rises."""
    if kind == FLAT:
        return 0.0
    if kind == SHED_U0:
        return u - r[0]
    if kind == SHED_U1:
        return r[2] - u
    if kind == SHED_V0:
        return v - r[1]
    if kind == SHED_V1:
        return r[3] - v
    if kind == GABLE_U:
        d = min(v - r[1], r[3] - v)
        if hips & HIP_A:
            d = min(d, u - r[0])
        if hips & HIP_B:
            d = min(d, r[2] - u)
        return d
    d = min(u - r[0], r[2] - u)
    if hips & HIP_A:
        d = min(d, v - r[1])
    if hips & HIP_B:
        d = min(d, r[3] - v)
    return d


@njit(cache=True)
def solve(d, z, w, n, flat, lo, hi):
    """Eave and slope by robust least squares. Returns eave, slope and the mean clipped error."""
    tot = 0.0
    for i in range(n):
        tot += w[i]
    if tot <= 0:
        return 0.0, 0.0, 9.0
    e, s = 0.0, 0.0
    if flat:
        e = np.median(z[:n])
    else:
        dm = 0.0
        for i in range(n):
            dm = max(dm, d[i])
        a = na = b = nb = da = db = 0.0
        for i in range(n):
            if d[i] <= 0.34 * dm:
                a += z[i]
                da += d[i]
                na += 1
            if d[i] >= 0.6 * dm:
                b += z[i]
                db += d[i]
                nb += 1
        if na > 0 and nb > 0 and db / nb - da / na > 0.2:
            s = min(max((b / nb - a / na) / (db / nb - da / na), lo), hi)
            e = a / na - s * da / na
        else:
            s = 0.5 * (lo + min(hi, 0.7))
            m = 0.0
            for i in range(n):
                m += z[i] - s * d[i]
            e = m / n
    for k in range(7):
        scale = max(1.7 - 0.25 * k, 0.45)
        sw = swd = swdd = swz = swdz = 0.0
        for i in range(n):
            t = (z[i] - e - s * d[i]) / scale
            if abs(t) >= 1:
                continue
            q = w[i] * (1 - t * t) ** 2
            sw += q
            swd += q * d[i]
            swdd += q * d[i] * d[i]
            swz += q * z[i]
            swdz += q * d[i] * z[i]
        if sw < 1e-6:
            break
        if flat:
            e = swz / sw
            continue
        det = sw * swdd - swd * swd
        if det < 1e-3 * sw * sw:
            e = swz / sw - s * swd / sw
            continue
        s = min(max((sw * swdz - swd * swz) / det, lo), hi)
        e = (swz - s * swd) / sw
    c = 0.0
    for i in range(n):
        c += w[i] * min(abs(z[i] - e - s * d[i]), 0.9)
    return e, s, c / tot


# Gables and hips both ways and level (these five decide where to cut), then half hips and the four lean-tos.
FORMS = np.array([(0, 0), (0, 3), (1, 0), (1, 3), (FLAT, 0), (0, 1), (0, 2), (1, 1), (1, 2), (SHED_U0, 0), (SHED_U1, 0), (SHED_V0, 0), (SHED_V1, 0)], np.int64)


@njit(cache=True)
def gather(z, cls, ground, e0, n1, res, px, py, ce, cn, ca, sa):
    """
    Cells of a raster window whose centres lie inside a polygon (east and north), as columns
    u, v, height, class, ground. The window's top left corner is (e0, n1).
    """
    h, w = z.shape
    x0 = max(int((px.min() - e0) / res), 0)
    x1 = min(int((px.max() - e0) / res) + 1, w)
    y0 = max(int((n1 - py.max()) / res), 0)
    y1 = min(int((n1 - py.min()) / res) + 1, h)
    out = np.empty((max(x1 - x0, 0) * max(y1 - y0, 0), 5))
    n = 0
    k = len(px) - 1
    cut = np.empty(k)
    for y in range(y0, y1):
        no = n1 - (y + 0.5) * res
        c = 0
        for i in range(k):
            a, b = py[i], py[i + 1]
            if (a > no) != (b > no):
                cut[c] = px[i] + (no - a) / (b - a) * (px[i + 1] - px[i])
                c += 1
        q = np.sort(cut[:c])
        for i in range(0, c - 1, 2):
            for x in range(max(x0, int(np.ceil((q[i] - e0) / res - 0.5))), min(x1, int(np.floor((q[i + 1] - e0) / res - 0.5)) + 1)):
                v = z[y, x]
                if not (v > -1000 and v < 9000):
                    continue
                de, dn = e0 + (x + 0.5) * res - ce, no - cn
                out[n, 0] = de * ca + dn * sa
                out[n, 1] = -de * sa + dn * ca
                out[n, 2] = v
                out[n, 3] = cls[y, x]
                out[n, 4] = ground[y, x]
                n += 1
    return out[:n]


@njit(cache=True)
def highest(kind, hips, u, v, r, q):
    """As `inset`, for the highest spot of a cell that reaches q to each side: coarse cells hold their highest return."""
    a = inset(kind, hips, u, v, r)
    if q > 0:
        for du in (-q, q):
            for dv in (-q, q):
                a = max(a, inset(kind, hips, u + du, v + dv, r))
    return a


@njit(cache=True)
def choose(u, v, z, w, r, cell, q, quick):
    """Best roof for one rectangle: (cost, kind, hips, eave, slope, cells)."""
    take = np.empty(len(z), np.int64)
    n = 0
    for i in range(len(z)):
        if r[0] <= u[i] <= r[2] and r[1] <= v[i] <= r[3]:
            take[n] = i
            n += 1
    if n < 3:
        return 9.0, FLAT, 0, 0.0, 0.0, n
    most = 140 if quick else 900
    step = n / most if n > most else 1.0
    m = int(n / step)
    uu, vv, zz, ww = np.empty(m), np.empty(m), np.empty(m), np.empty(m)
    for k in range(m):
        i = take[int(k * step)]
        uu[k], vv[k], zz[k], ww[k] = u[i], v[i], z[i], w[i]
    lu, lv = r[2] - r[0], r[3] - r[1]
    best = (9.0, FLAT, 0, 0.0, 0.0, n)
    d = np.zeros(m)
    for f in range(5 if quick else 13):
        kind, hips = FORMS[f, 0], FORMS[f, 1]
        x = 0.0
        if kind <= 1:
            x = 0.0 if hips == 0 else 0.004 if hips == 3 else 0.02
            along, over = (lu, lv) if kind == GABLE_U else (lv, lu)
            # Ridges usually follow the long side; let that settle close calls.
            if along < over:
                x += min(0.03 * (over / along - 1) * 2, 0.04)
            if hips == 3 and along < over * 0.98:
                continue
        elif kind != FLAT:
            x = 0.03
        for i in range(m):
            d[i] = max(highest(kind, hips, uu[i], vv[i], r, q), 0.0)
        e, s, c = solve(d, zz, ww, m, kind == FLAT, 0.06, 1.35)
        if kind != FLAT and s < 0.075:
            c += 0.05
        c += x
        if c < best[0]:
            best = (c, kind, hips, e, s, n)
    return best


@njit(cache=True)
def cut(u, v, z, w, r, cell, q, least, cost0, cost1):
    """
    Best straight cut through a rectangle whose halves carry different roofs. Returns (gain, axis, place);
    the gain is in cubic metres of misfit, less a price for the extra piece.
    """
    whole = choose(u, v, z, w, r, cell, q, True)
    area = (r[2] - r[0]) * (r[3] - r[1])
    best = (0.0, 0, 0.0)
    if whole[5] < 12 or area * (whole[0] - (0.12 if cell > 1 else 0.05)) < cost0 + cost1 * area:
        return best
    a, b = r.copy(), r.copy()
    for axis in (0, 1):
        lo, hi = r[axis], r[axis + 2]
        span = hi - lo
        step = max(1.0 if cell > 1 else 0.5, span / 28)
        x = lo + least
        while x <= hi - least + 1e-6:
            a[:] = r
            b[:] = r
            a[axis + 2] = x
            b[axis] = x
            ca = choose(u, v, z, w, a, cell, q, True)
            cb = choose(u, v, z, w, b, cell, q, True)
            if ca[5] >= 4 and cb[5] >= 4:
                sa = (x - lo) / span
                gain = area * (whole[0] - ca[0] * sa - cb[0] * (1 - sa)) - cost0 - cost1 * area
                if gain > best[0]:
                    best = (gain, axis, x)
            x += step
    return best


@njit(cache=True)
def union(u, v, blocks, floor, q=0.0):
    """Highest roof over each point, or cell of half width q. blocks: rows of (u0, v0, u1, v1, kind, hips, eave, slope)."""
    n = len(u)
    z = np.full(n, floor)
    own = np.full(n, -1)
    for i in range(n):
        for k in range(len(blocks)):
            b = blocks[k]
            if b[0] <= u[i] <= b[2] and b[1] <= v[i] <= b[3]:
                t = b[6] + b[7] * highest(int(b[4]), int(b[5]), u[i], v[i], b[:4], q)
                if t > z[i]:
                    z[i] = t
                    own[i] = k
    return z, own


def ridge_height(b):
    if b[4] > 1:
        return b[6] + b[7] * (b[2] - b[0] if b[4] <= SHED_U1 else b[3] - b[1]) * (b[4] != FLAT)
    across, along = (b[3] - b[1], b[2] - b[0]) if b[4] == GABLE_U else (b[2] - b[0], b[3] - b[1])
    # Hips eat into the ridge from their ends; on a short block they meet before it is reached.
    return b[6] + b[7] * min(across / 2, along / 2 if b[5] == 3 else along if b[5] else 1e9)


def error(u, v, z, w, blocks, q=0.0):
    zz, own = union(u, v, blocks, -1e3, q)
    on = own >= 0
    return float((np.minimum(np.abs(z[on] - zz[on]), 0.9) * w[on]).sum() / max(w[on].sum(), 1e-6)) if on.any() else 9.0


def fit(uv, z, w, rects, cell, q=0.0, most=8, detail=1.0):
    """
    Fits all rectangles of a house. uv, z, w: measured cells with weights; z in metres. q: see `highest`.
    Returns rows (u0, v0, u1, v1, kind, hips, eave, slope), biggest first, and the mean clipped error.
    """
    u, v = uv[:, 0].copy(), uv[:, 1].copy()
    z, w = z.astype(np.float64), w.astype(np.float64)
    coarse = cell > 1
    cost0, cost1 = (7.0, 0.035) if coarse else (2.6 / detail, 0.02 / detail)
    least = 2.8 if coarse else 1.7
    # Cut where the surface asks for it.
    todo = [np.asarray(r, float) for r in rects]
    pieces = []
    while todo:
        r = todo.pop(0)
        area = (r[2] - r[0]) * (r[3] - r[1])
        if area > (45 if coarse else 22) and len(pieces) + len(todo) + 1 < most:
            gain, axis, x = cut(u, v, z, w, r, cell, q, least, cost0, cost1)
            if gain > 0:
                a, b = r.copy(), r.copy()
                a[axis + 2] = b[axis] = x
                todo[:0] = [a, b]
                continue
        pieces.append(r)
    pieces.sort(key=lambda r: -(r[2] - r[0]) * (r[3] - r[1]))
    blocks, seen = [], []
    for r in pieces:
        c, kind, hips, e, s, n = choose(u, v, z, w, r, cell, q, False)
        blocks.append(np.r_[r, kind, hips, e, s])
        seen.append(n)
    if max(seen) < 5:
        return None, 9.0
    body = blocks[int(np.argmax([(b[2] - b[0]) * (b[3] - b[1]) * (n >= 5) for b, n in zip(blocks, seen)]))]
    for b, n in zip(blocks, seen):
        if n < 5 and b is not body:
            # Hardly measured, for instance under a tree: the same pitch and eaves as the body.
            wide = b[2] - b[0] > b[3] - b[1]
            b[4:] = [GABLE_U if wide else GABLE_V, 0, body[6], body[7]] if body[4] <= 1 else [FLAT, 0, body[6], 0]
    for b in blocks:
        if b is not body and SHED_U0 <= b[4] <= SHED_V1 and not _leans(b, blocks):
            # A lean-to needs something to lean on: a roof that rises into the open air is a misread one.
            c, kind, hips, e, s, n = choose(u, v, z, w, b[:4].copy(), cell, q, True)
            b[4:] = [kind, hips, e, s]
    _level(blocks)
    blocks = [np.array(b) for b in blocks]
    _run_on(u, v, z, w, blocks, q)
    out = np.array(blocks)
    return out, error(u, v, z, w, out, q)


def _leans(b, blocks):
    """Whether the high edge of a lean-to meets a wall or a roof that is about as high there."""
    axis, side = {SHED_U0: (0, 1), SHED_U1: (0, -1), SHED_V0: (1, 1), SHED_V1: (1, -1)}[int(b[4])]
    others = np.array([o for o in blocks if o is not b])
    if not len(others):
        return False
    along = np.array([0.2, 0.5, 0.8]) * (b[3 - axis] - b[1 - axis]) + b[1 - axis]
    edge = np.full(3, b[axis + 2] + 0.35 if side > 0 else b[axis] - 0.35)
    u, v = (edge, along) if axis == 0 else (along, edge)
    return (union(u, v, others, -1e3)[0] > ridge_height(b) - 0.9).sum() >= 2


def _touching(a, b, pad=0.3):
    """Axis and side on which b lies against a: (axis, side of a), or None."""
    ou = min(a[2], b[2]) - max(a[0], b[0])
    ov = min(a[3], b[3]) - max(a[1], b[1])
    if ov > 0.8 and abs(a[2] - b[0]) < pad:
        return 0, 1
    if ov > 0.8 and abs(a[0] - b[2]) < pad:
        return 0, -1
    if ou > 0.8 and abs(a[3] - b[1]) < pad:
        return 1, 1
    if ou > 0.8 and abs(a[1] - b[3]) < pad:
        return 1, -1
    return None


def _level(blocks):
    """Eaves and pitches of touching pieces that differ by a hand were built as one."""
    for i in range(1, len(blocks)):
        for j in range(i):
            a, b = blocks[j], blocks[i]
            if a[4] > 1 or b[4] > 1 or _touching(a, b) is None:
                continue
            if abs(a[6] - b[6]) < 0.35:
                b[6] = a[6]
                if abs(a[7] - b[7]) < 0.09:
                    b[7] = a[7]
                break


def _run_on(u, v, z, w, blocks, q):
    """Extends each ridge into the roof it runs against, if the result is closer to what was measured."""
    for i, b in enumerate(blocks):
        if b[4] > 1:
            continue
        axis = 0 if b[4] == GABLE_U else 1  # the ridge runs along this axis
        for side in (-1, 1):
            reach = None
            for j, o in enumerate(blocks):
                if j == i:
                    continue
                t = _touching(b, o)
                if t is None or t != (axis, side):
                    continue
                across = o[4] <= 1 and (0 if o[4] == GABLE_U else 1) != axis
                # Only into a roof that is wide enough to take the whole gable, or nearly.
                other = 1 - axis
                shared = min(b[other + 2], o[other + 2]) - max(b[other], o[other])
                if shared < 0.7 * (b[other + 2] - b[other]):
                    continue
                if across:
                    reach = (o[axis] + o[axis + 2]) / 2
                    tidy = b[6] >= o[6] - 0.6 and ridge_height(b) <= ridge_height(o) + 0.35
                elif o[4] in (FLAT, SHED_U0, SHED_U1, SHED_V0, SHED_V1):
                    continue
                else:
                    # Ridge against ridge: a lower roof dies into the gable wall of the higher one.
                    if ridge_height(b) > ridge_height(o) + 0.2:
                        continue
                    reach = o[axis] + 0.4 if side > 0 else o[axis + 2] - 0.4
                    tidy = True
                break
            if reach is None:
                continue
            t = b.copy()
            t[axis + 2 if side > 0 else axis] = reach
            t[5] = int(t[5]) & ~(HIP_B if side > 0 else HIP_A)
            before = np.array(blocks)
            after = before.copy()
            after[i] = t
            near = (u >= min(b[0], t[0])) & (u <= max(b[2], t[2])) & (v >= min(b[1], t[1])) & (v <= max(b[3], t[3]))
            if near.sum() < 4:
                e0 = e1 = 0.0
            else:
                e0, e1 = error(u[near], v[near], z[near], w[near], before, q), error(u[near], v[near], z[near], w[near], after, q)
            if e1 <= e0 + (0.05 if tidy else -0.03):
                blocks[i] = b = t


def cross_gables(uv, z, w, blocks, cell, q=0.0, most=2):
    """Adds gables and dormers that the outline does not show but the surface does."""
    out = [b for b in blocks]
    u, v = uv[:, 0], uv[:, 1]
    tries = 0
    while tries < most:
        tries += 1
        zz, own = union(u, v, np.array(out), -1e3, q)
        up = z - zz
        best = None
        for body in out[:3]:
            if body[4] > 1 or (body[2] - body[0]) * (body[3] - body[1]) < 40:
                continue
            axis = 1 if body[4] == GABLE_U else 0  # across the ridge
            along = 1 - axis
            mid = (body[axis] + body[axis + 2]) / 2
            for side in (-1, 1):
                half = (uv[:, axis] - mid) * side > 0
                half &= (u >= body[0]) & (u <= body[2]) & (v >= body[1]) & (v <= body[3])
                hit = half & (up > 0.4) & (up < 4.5) & (w > 0.5)
                if hit.sum() * cell * cell < 5:
                    continue
                lo, hi = body[along], body[along + 2]
                bins = np.arange(lo, hi + 1, 1.0)
                if len(bins) < 4:
                    continue
                hist = np.histogram(uv[hit, along], bins)[0] * cell * cell
                run = hist > 0.9
                a = 0
                spans = []
                while a < len(run):
                    if run[a]:
                        b = a
                        while b + 1 < len(run) and (run[b + 1] or (b + 2 < len(run) and run[b + 2])):
                            b += 1
                        spans.append((hist[a : b + 1].sum(), bins[a], bins[b + 1]))
                        a = b + 1
                    else:
                        a += 1
                for got, a, b in spans:
                    if got < 5 or b - a < 2.4 or b - a > 0.8 * (hi - lo):
                        continue
                    r = np.zeros(4)
                    r[along], r[along + 2] = a, b
                    r[axis], r[axis + 2] = (mid, body[axis + 2]) if side > 0 else (body[axis], mid)
                    c = (u >= r[0]) & (u <= r[2]) & (v >= r[1]) & (v <= r[3])
                    if c.sum() < 8:
                        continue
                    kind = GABLE_V if axis == 1 else GABLE_U
                    pick = None
                    for hips in (0, HIP_B if side > 0 else HIP_A):
                        d = np.array([max(highest(kind, hips, x, y, r, q), 0.0) for x, y in zip(u[c], v[c])])
                        e, s, cost = solve(d, z[c], w[c], len(d), False, 0.15, 1.35)
                        if pick is None or cost + (0.004 if hips else 0) < pick[0]:
                            pick = (cost, hips, e, s)
                    if pick[3] < 0.16:
                        continue
                    new = np.r_[r, kind, pick[1], pick[2], pick[3]]
                    if ridge_height(new) > ridge_height(body) + 0.6:
                        continue
                    z1, _ = union(u[c], v[c], np.array([*out, new]), -1e3, q)
                    gain = ((np.minimum(np.abs(up[c]), 0.9) - np.minimum(np.abs(z[c] - z1), 0.9)) * w[c]).sum() * cell * cell
                    if best is None or gain > best[0]:
                        best = (gain, new)
        if best is None or best[0] < (3.5 if cell < 1 else 8):
            break
        out.append(best[1])
    return np.array(out)



@njit(cache=True)
def _weld(B, n, group, r, kind, was):
    """
    One roof of the given kind over rectangle r in place of the blocks in `group`: (mean miss, 90th percentile, hips, eave, slope),
    judged only where the group is seen under the open sky.
    """
    nu, nv = max(int((r[2] - r[0]) / 0.6), 3), max(int((r[3] - r[1]) / 0.6), 3)
    u, v, z = np.empty(nu * nv), np.empty(nu * nv), np.empty(nu * nv)
    m = 0
    for i in range(nu):
        for j in range(nv):
            x, y = r[0] + (i + 0.5) / nu * (r[2] - r[0]), r[1] + (j + 0.5) / nv * (r[3] - r[1])
            own = rest = -1e3
            for k in range(n):
                b = B[k]
                if b[0] <= x <= b[2] and b[1] <= y <= b[3]:
                    h = b[6] + b[7] * inset(int(b[4]), int(b[5]), x, y, b[:4])
                    if group[k]:
                        own = max(own, h)
                    else:
                        rest = max(rest, h)
            if own > -999 and own > rest + 0.02:
                u[m], v[m], z[m] = x, y, own
                m += 1
    best = (9.0, 9.0, 0, 0.0, 0.0)
    if m < 4:
        return best
    d = np.empty(m)
    miss = np.empty(m)
    for hips in range(4 if kind <= GABLE_V else 1):
        for i in range(m):
            d[i] = inset(kind, hips, u[i], v[i], r)
        dm, zm = d.mean(), z[:m].mean()
        var = ((d - dm) ** 2).mean()
        slope = min(max(((d - dm) * (z[:m] - zm)).mean() / var, 0.06), 1.6) if kind != FLAT and var > 1e-6 else 0.0
        eave = zm - slope * dm
        for i in range(m):
            miss[i] = abs(z[i] - eave - slope * d[i])
        e = miss.mean()
        if e + (0.02 if hips != was else 0.0) < best[0]:
            best = (e, np.percentile(miss, 90), hips, eave, slope)
    return best


@njit(cache=True)
def _beside(s, m, c):
    """Which side of m strip s lies on along axis c: -1, 1 or 0."""
    a = 1 - c
    size = s[a + 2] - s[a]
    if m[c + 2] - m[c] < s[c + 2] - s[c] or min(s[a + 2], m[a + 2]) - max(s[a], m[a]) < 0.7 * size:
        return 0
    far = abs(s[c] - m[c + 2]) < 0.45 or m[c] < s[c] < m[c + 2] < s[c + 2]
    near = abs(s[c + 2] - m[c]) < 0.45 or s[c] < m[c] < s[c + 2] < m[c + 2]
    return 0 if far == near else 1 if far else -1


@njit(cache=True)
def _tidy(B, n, front):
    porch = False
    group = np.zeros(len(B), np.bool_)
    side = np.zeros((2, len(B)), np.int64)
    while n > 1:
        found, bj = 1.0, -1
        gone = np.zeros(len(B), np.bool_)
        put = np.zeros(8)
        for j in range(n):
            m = B[j]
            side[:] = 0
            for c in range(2):
                a = 1 - c
                for k in range(n):
                    s = B[k]
                    w, l = s[c + 2] - s[c], s[a + 2] - s[a]
                    if k == j or w > 2.7 or l < 1.3 * w:
                        continue
                    t = _beside(s, m, c)
                    if t == 0:
                        continue
                    spare = m[a + 2] - m[a] - (min(s[a + 2], m[a + 2]) - max(s[a], m[a]))  # where the outline does not follow
                    if spare <= max(1.6, (0.4 if w < 1.35 else 0.22) * (m[a + 2] - m[a])):
                        side[c, k] = t
            # Strips alone, in pairs and all together: with one of two aisles gone a gable would be lopsided.
            for first in range(-1, n):
                for second in range(max(first, 0), n if first >= 0 else 1):
                    group[:] = False
                    group[j] = True
                    r = m[:4].copy()
                    wide, many = 0.0, 0
                    for k in range(n):
                        if first >= 0 and k != first and k != second:
                            continue
                        for c in range(2):
                            t = side[c, k]
                            if t == 0:
                                continue
                            s = B[k]
                            group[k] = True
                            many += 1
                            wide = max(wide, s[c + 2] - s[c])
                            if t > 0:
                                r[c + 2] = max(r[c + 2], s[c + 2])
                            else:
                                r[c] = min(r[c], s[c])
                    if many < (2 if first < 0 or first != second else 1):
                        continue
                    e, high, hips, eave, slope = _weld(B, n, group, r, int(m[4]), int(m[5]))
                    x, y = (0.34, 0.9) if wide < 1.35 else (0.2, 0.5) if first >= 0 else (0.25, 0.6)
                    if e < x and high < y and e / x - 0.1 * many < found:
                        found, bj = e / x - 0.1 * many, j
                        gone[:] = group
                        gone[j] = False
                        put[:4] = r
                        put[4], put[5], put[6], put[7] = m[4], hips, eave, slope
        if bj < 0:
            break
        for k in range(n):
            c = front & 1
            if gone[k] and front >= 0 and B[k][c + 2] - B[k][c] > 1.35 and B[k][3 - c] - B[k][1 - c] > 0.35 * (put[3 - c] - put[1 - c]):
                porch |= _beside(B[k], B[bj], c) == (1 if front < 2 else -1)
        B[bj] = put
        k = 0
        for q in range(n):
            if not gone[q]:
                B[k] = B[q].copy()
                k += 1
        n = k
    # A lean-to that goes on below a gable takes its slope and starts at its eaves.
    for k in range(n):
        s = B[k]
        if not (SHED_U0 <= s[4] <= SHED_V1):
            continue
        c = 0 if s[4] <= SHED_U1 else 1
        w = s[c + 2] - s[c]
        for j in range(n):
            m = B[j]
            if j == k or m[4] != (GABLE_V if c == 0 else GABLE_U) or w > 0.6 * (m[c + 2] - m[c]):
                continue
            t = _beside(s, m, c)
            if t == 0 or (t < 0) != (s[4] in (SHED_U0, SHED_V0)) or abs((s[c] - m[c + 2]) if t > 0 else (s[c + 2] - m[c])) > 0.45:
                continue
            if abs(s[6] + s[7] * w / 2 - (m[6] - m[7] * w / 2)) < 0.4:
                s[6], s[7] = m[6] - m[7] * w, m[7]
                break
    # What lies wholly under other roofs is never seen.
    k = n - 1
    while k >= 0 and n > 1:
        s = B[k]
        hidden = True
        for i in range(25):
            x, y = s[0] + (i % 5 + 0.5) / 5 * (s[2] - s[0]), s[1] + (i // 5 + 0.5) / 5 * (s[3] - s[1])
            z = s[6] + s[7] * inset(int(s[4]), int(s[5]), x, y, s[:4]) - 0.01
            over = False
            for j in range(n):
                b = B[j]
                if j != k and b[0] <= x <= b[2] and b[1] <= y <= b[3] and b[6] + b[7] * inset(int(b[4]), int(b[5]), x, y, b[:4]) > z:
                    over = True
                    break
            if not over:
                hidden = False
                break
        if hidden:
            B[k : n - 1] = B[k + 1 : n].copy()
            n -= 1
        k -= 1
    return n, porch


def tidy(blocks, front=-1):
    """
    Outlines have small steps, and every step made a strip with a roof of its own. Strips that continue the roof beside them
    become part of that roof: one gable instead of a gable with two lean-tos. Also tells whether one of them was as deep as a
    porch and lay on the front side: then the porch is under the main roof.
    """
    B = np.array(blocks, float)
    n, porch = _tidy(B, len(B), front)
    return B[:n], bool(porch)
