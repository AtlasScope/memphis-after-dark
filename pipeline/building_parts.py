"""Splits a footprint into level or evenly sloping parts where the lidar shows different roof heights.

Everything works in the building's own frame: u runs along its main direction, v to the left of it.
The roof is cut again and again by straight lines along u or v, always where the cut explains most of
the surface, and neighbours that turn out to lie in one plane are joined again. What sticks out of the
result is plant on the roof: air handlers, lift overruns, tanks and chimneys.
"""
import cv2
import numpy as np
import shapely
from numba import njit

MAX_LEAVES = 48


def frame_of(poly):
    """Direction of most of the outline, in radians from east, between 0 and 90 degrees."""
    p = np.asarray(poly.exterior.coords)
    d = np.diff(p, axis=0)
    l = np.hypot(d[:, 0], d[:, 1])
    a = np.arctan2(d[:, 1], d[:, 0])
    if len(l) == 0 or l.sum() == 0:
        return 0.0
    # Edges a quarter turn apart agree; long edges count for more than their length.
    w = l**1.5
    first = np.angle(np.sum(w * np.exp(4j * a))) / 4
    off = (a - first + np.pi / 4) % (np.pi / 2) - np.pi / 4
    near = np.abs(off) < np.radians(12)
    if near.any():
        first += np.sum(w[near] * off[near]) / np.sum(w[near])
    return float(first % (np.pi / 2))


def rotate(xy, c, ang):
    """East and north to u and v around c."""
    d = np.asarray(xy) - c
    ca, sa = np.cos(ang), np.sin(ang)
    return np.stack([d[:, 0] * ca + d[:, 1] * sa, -d[:, 0] * sa + d[:, 1] * ca], 1)


def unrotate(uv, c, ang):
    uv = np.asarray(uv)
    ca, sa = np.cos(ang), np.sin(ang)
    return np.stack([uv[:, 0] * ca - uv[:, 1] * sa + c[0], uv[:, 0] * sa + uv[:, 1] * ca + c[1]], 1)


@njit(cache=True)
def _moments(z, m):
    """Running sums over a grid, so that a plane can be fitted to any rectangle at once."""
    h, w = z.shape
    s = np.zeros((h + 1, w + 1, 10))
    for y in range(h):
        row = np.zeros(10)
        for x in range(w):
            if m[y, x]:
                v = z[y, x]
                fx, fy = float(x), float(y)
                row[0] += 1
                row[1] += fx
                row[2] += fy
                row[3] += v
                row[4] += fx * fx
                row[5] += fx * fy
                row[6] += fy * fy
                row[7] += fx * v
                row[8] += fy * v
                row[9] += v * v
            for k in range(10):
                s[y + 1, x + 1, k] = s[y, x + 1, k] + row[k]
    return s


@njit(cache=True)
def _plane(q):
    """Best plane through cells with moments q: a + b x + c y and the squared error left over."""
    n = q[0]
    if n < 1:
        return 0.0, 0.0, 0.0, 0.0
    mx, my, mz = q[1] / n, q[2] / n, q[3] / n
    sxx = q[4] - n * mx * mx
    sxy = q[5] - n * mx * my
    syy = q[6] - n * my * my
    sxz = q[7] - n * mx * mz
    syz = q[8] - n * my * mz
    szz = max(q[9] - n * mz * mz, 0.0)
    det = sxx * syy - sxy * sxy
    if n < 6 or det < 1e-6 * (sxx * syy + 1e-9) or sxx < 1e-6 or syy < 1e-6:
        return mz, 0.0, 0.0, szz
    b = (sxz * syy - syz * sxy) / det
    c = (syz * sxx - sxz * sxy) / det
    return mz - b * mx - c * my, b, c, max(szz - b * sxz - c * syz, 0.0)


@njit(cache=True)
def _box(s, x0, x1, y0, y1):
    return s[y1, x1] - s[y0, x1] - s[y1, x0] + s[y0, x0]


@njit(cache=True)
def _split(s, w, h, least, gain0, gain1, limit):
    """Cuts the grid into rectangles; each cut must explain more than gain0 + gain1 x cells."""
    rect = np.zeros((limit, 4), np.int64)
    best = np.zeros((limit, 3))  # gain, axis, place
    rect[0] = (0, w, 0, h)
    n = 1
    fresh = [0]
    while True:
        for i in fresh:
            x0, x1, y0, y1 = rect[i]
            q = _box(s, x0, x1, y0, y1)
            e0 = _plane(q)[3]
            g, ax, at0, at1 = 0.0, 0, 0, 0
            for x in range(x0 + least, x1 - least + 1):
                a = _box(s, x0, x, y0, y1)
                b = q - a
                if a[0] < 6 or b[0] < 6:
                    continue
                d = e0 - _plane(a)[3] - _plane(b)[3]
                if d > g * 1.0005 + 1e-9:
                    g, ax, at0, at1 = d, 0, x, x
                elif ax == 0 and d > g * 0.9995 and x == at1 + 1:
                    at1 = x
            for y in range(y0 + least, y1 - least + 1):
                a = _box(s, x0, x1, y0, y)
                b = q - a
                if a[0] < 6 or b[0] < 6:
                    continue
                d = e0 - _plane(a)[3] - _plane(b)[3]
                if d > g * 1.0005 + 1e-9:
                    g, ax, at0, at1 = d, 1, y, y
                elif ax == 1 and d > g * 0.9995 and y == at1 + 1:
                    at1 = y
            need = gain0 + gain1 * q[0]
            best[i, 0] = g - need
            best[i, 1] = ax
            # Cells on the step itself are masked out, so any place inside that band is equally good: take its middle.
            best[i, 2] = (at0 + at1 + 1) // 2
        k = int(np.argmax(best[:n, 0]))
        if n >= limit or best[k, 0] <= 0:
            break
        x0, x1, y0, y1 = rect[k]
        c = int(best[k, 2])
        if best[k, 1] < 0.5:
            rect[k] = (x0, c, y0, y1)
            rect[n] = (c, x1, y0, y1)
        else:
            rect[k] = (x0, x1, y0, c)
            rect[n] = (x0, x1, c, y1)
        fresh = [k, n]
        n += 1
    return rect[:n]


@njit(cache=True)
def _touch(rect):
    """Length of the border shared by every pair of rectangles, in cells."""
    n = len(rect)
    t = np.zeros((n, n), np.int64)
    for i in range(n):
        for j in range(i + 1, n):
            a, b = rect[i], rect[j]
            if a[1] == b[0] or b[1] == a[0]:
                l = min(a[3], b[3]) - max(a[2], b[2])
            elif a[3] == b[2] or b[3] == a[2]:
                l = min(a[1], b[1]) - max(a[0], b[0])
            else:
                l = 0
            if l > 0:
                t[i, j] = t[j, i] = l
    return t


def _join(s, rect, gain0, gain1, cell):
    """Joins neighbouring rectangles that lie in one plane. Returns a group number for each."""
    n = len(rect)
    q = np.array([_box(s, *r) for r in rect])
    t = _touch(rect)
    group = np.arange(n)
    alive = np.ones(n, bool)
    err = np.array([_plane(v)[3] for v in q])
    pairs = {}

    def rate(i, j):
        joint = q[i] + q[j]
        extra = _plane(joint)[3] - err[i] - err[j]
        # Planes that only agree on average must also meet along the shared border.
        return extra - (gain0 + gain1 * min(joint[0], 4000)) * 0.9

    for i in range(n):
        for j in range(i + 1, n):
            if t[i, j]:
                pairs[(i, j)] = rate(i, j)
    while pairs:
        (i, j), v = min(pairs.items(), key=lambda kv: kv[1])
        if v > 0:
            break
        q[i] = q[i] + q[j]
        err[i] = _plane(q[i])[3]
        alive[j] = False
        group[group == j] = i
        t[i] += t[j]
        t[:, i] += t[:, j]
        t[i, i] = 0
        for key in [k for k in pairs if j in k or i in k]:
            del pairs[key]
        for k in range(n):
            if alive[k] and k != i and t[i, k]:
                pairs[(min(i, k), max(i, k))] = rate(min(i, k), max(i, k))
    return group


@njit(cache=True)
def robust_plane(x, y, z, flat, turns=12):
    """Plane through points, blind to what stands on it. Weights fall to zero 0.35 m away."""
    n = len(z)
    zs = np.sort(z)
    med = zs[int(n * 0.42)]
    a, b, c = med, 0.0, 0.0
    mx, my = x.mean(), y.mean()
    for k in range(turns):
        scale = max(1.2 * (1 - k / (turns - 2)), 0.35)
        s = np.zeros((3, 3))
        r = np.zeros(3)
        for i in range(n):
            d = z[i] - (a + b * (x[i] - mx) + c * (y[i] - my))
            if d > 0:
                d *= 1.35  # things stand on roofs; little hangs below them
            t = d / scale
            if abs(t) >= 1:
                continue
            w = (1 - t * t) ** 2
            v1, v2 = x[i] - mx, y[i] - my
            s[0, 0] += w
            s[0, 1] += w * v1
            s[0, 2] += w * v2
            s[1, 1] += w * v1 * v1
            s[1, 2] += w * v1 * v2
            s[2, 2] += w * v2 * v2
            r[0] += w * z[i]
            r[1] += w * v1 * z[i]
            r[2] += w * v2 * z[i]
        if s[0, 0] < 3:
            break
        if flat:
            a = r[0] / s[0, 0]
            continue
        s[1, 0], s[2, 0], s[2, 1] = s[0, 1], s[0, 2], s[1, 2]
        s[1, 1] += 1e-3 + 0.02 * s[0, 0]
        s[2, 2] += 1e-3 + 0.02 * s[0, 0]
        v = np.linalg.solve(s, r)
        a, b, c = v[0], v[1], v[2]
    return a - b * mx - c * my, b, c


class Grid:
    """Heights, classes and the outline of one building on a grid turned to its own directions."""

    def __init__(self, poly, sample, cell, ang=None, pad=2.0):
        self.ang = frame_of(poly) if ang is None else ang
        p = np.asarray(poly.exterior.coords)
        self.c = np.array(poly.centroid.coords[0])
        uv = rotate(p, self.c, self.ang)
        lo, hi = uv.min(0) - pad, uv.max(0) + pad
        self.cell = cell
        self.u0, self.v0 = lo
        self.w, self.h = [int(np.ceil(x / cell)) for x in (hi - lo)]
        gu, gv = np.meshgrid(self.u0 + (np.arange(self.w) + 0.5) * cell, self.v0 + (np.arange(self.h) + 0.5) * cell)
        self.gu, self.gv = gu, gv
        en = unrotate(np.stack([gu.ravel(), gv.ravel()], 1), self.c, self.ang)
        self.en = en
        self.sample = sample
        z, cls, ground = sample(en[:, 0], en[:, 1])
        self.z = z.reshape(self.h, self.w).astype(np.float64)
        self.cls = cls.reshape(self.h, self.w)
        self.ground = ground.reshape(self.h, self.w).astype(np.float64)
        self.poly = shapely.transform(poly, lambda q: rotate(q, self.c, self.ang))
        self.inside = self.raster(self.poly)

    def raster(self, poly, value=1):
        """Cells whose centre lies in a polygon given in u and v."""
        out = np.zeros((self.h, self.w), np.uint8)
        k = 256.0 / self.cell
        for g in getattr(poly, "geoms", [poly]):
            if g.geom_type != "Polygon" or g.is_empty:
                continue
            rings = [np.round((np.asarray(r.coords) - (self.u0, self.v0)) * k - 128).astype(np.int32) for r in [g.exterior, *g.interiors]]
            cv2.fillPoly(out, rings, value, lineType=cv2.LINE_8, shift=8)
        return out

    def world(self, poly):
        return shapely.transform(poly, lambda q: unrotate(q, self.c, self.ang))


def _reach(m, r):
    return cv2.erode(m, np.ones((2 * r + 1, 2 * r + 1), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0)


def open_roof(z, m, size):
    """The roof without anything smaller than `size` cells standing on it."""
    k = np.ones((size, size), np.uint8)
    lo = cv2.erode(np.where(m > 0, z, 1e4).astype(np.float32), k, borderType=cv2.BORDER_CONSTANT, borderValue=1e4)
    return cv2.dilate(np.where(lo > 5e3, -1e4, lo).astype(np.float32), k, borderType=cv2.BORDER_CONSTANT, borderValue=-1e4)


def cut(g, tall=2.2, least_m=2.4, detail=1.0):
    """
    Parts of a building on Grid g. Returns [dict(poly (u, v), a, b, c, area)], the height being a + b u + c v,
    or an empty list when nothing stands inside the outline.
    """
    cell = g.cell
    m = g.inside.copy()
    use = m.astype(bool) & np.isfinite(g.z) & (g.cls != 5)
    if use.sum() < 0.35 * m.sum():
        use = m.astype(bool) & np.isfinite(g.z)
    if use.sum() < 12:
        return []
    z = np.where(use, g.z, 0.0)
    # Fill holes left by trees with the nearest measured roof, so that they neither cut nor bend anything.
    if (m.astype(bool) & ~use).any():
        _, lab = cv2.distanceTransformWithLabels((~use).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
        look = np.zeros(lab.max() + 1)
        look[lab[use]] = z[use]
        z = np.where(use, z, look[lab])
    n = max(3, int(round(3.4 / cell)) | 1)
    core = _reach(m, 1) if cell < 0.8 else m
    if core.sum() < 24:
        core = m
    smooth = open_roof(z, m, n).astype(np.float64)
    smooth = np.where(smooth < -5e3, z, smooth)
    # Cells on a step belong to neither side.
    k3 = np.ones((3, 3), np.uint8)
    hi = cv2.dilate(np.where(m > 0, smooth, -1e4).astype(np.float32), k3)
    lo = cv2.erode(np.where(m > 0, smooth, 1e4).astype(np.float32), k3)
    calm = (core > 0) & (hi - lo < (1.3 if cell < 0.8 else 2.6))
    if calm.sum() < 0.3 * core.sum():
        calm = core > 0
    ref = float(np.median(smooth[calm]))
    s = _moments(smooth - ref, calm.astype(np.uint8))
    k = (0.5 / cell) ** 2
    gain0, gain1 = 17.0 * k / detail, 0.0035
    rect = _split(s, g.w, g.h, max(2, int(round(least_m / cell))), gain0, gain1, MAX_LEAVES)
    group = _join(s, rect, gain0, gain1, cell)
    # Lines close to a corner of the outline belong on it.
    corners = np.concatenate([np.asarray(r.coords) for r in [g.poly.exterior, *g.poly.interiors]])

    def snap(v, axis, o):
        x = o + v * cell
        d = np.abs(corners[:, axis] - x)
        i = int(np.argmin(d))
        return float(corners[i, axis]) if d[i] < max(0.75, 0.8 * cell) else x

    big = 1e4
    us = {int(x): snap(x, 0, g.u0) for x in np.unique(rect[:, :2])}
    vs = {int(y): snap(y, 1, g.v0) for y in np.unique(rect[:, 2:])}
    us[0], us[g.w] = -big, big
    vs[0], vs[g.h] = -big, big
    parts = []
    for i in np.unique(group):
        boxes = [shapely.box(us[int(r[0])], vs[int(r[2])], us[int(r[1])], vs[int(r[3])]) for r in rect[group == i] if us[int(r[1])] > us[int(r[0])] and vs[int(r[3])] > vs[int(r[2])]]
        if not boxes:
            continue
        shape = shapely.union_all(boxes) if len(boxes) > 1 else boxes[0]
        shape = shape.intersection(g.poly)
        for p in getattr(shape, "geoms", [shape]):
            if p.geom_type == "Polygon" and p.area > 0.5:
                parts.append(dict(poly=p, area=p.area))
    return measure(g, parts, z, use, tall)


def measure(g, parts, z, use, tall):
    """Fits the height of every part and drops those that are open ground."""
    out = []
    for p in parts:
        r = g.raster(p["poly"]).astype(bool)
        inner = _reach(r.astype(np.uint8), 1).astype(bool)
        c = inner if inner.sum() >= 12 else r
        c = c & use if (c & use).sum() >= 6 else c
        if c.sum() < 3:
            p["small"] = True
            out.append(p)
            continue
        x, y, h = g.gu[c], g.gv[c], z[c]
        if len(h) > 6000:
            q = np.linspace(0, len(h) - 1, 6000).astype(int)
            x, y, h = x[q], y[q], h[q]
        a, b, cc = robust_plane(x, y, h, True)
        e_flat = np.abs(h - a)
        a1, b1, c1 = robust_plane(x, y, h, False)
        e_tilt = np.abs(h - (a1 + b1 * x + c1 * y))
        span = abs(b1) * np.ptp(x) + abs(c1) * np.ptp(y)
        # A tilt must be worth it: more than a hand of rise, and clearly closer to the measured surface.
        if span > 0.35 and np.minimum(e_tilt, 0.6).mean() < np.minimum(e_flat, 0.6).mean() - 0.03:
            # Slopes along one axis only, unless both matter.
            if abs(b1) * np.ptp(x) < 0.25 * span:
                b1 = 0.0
            if abs(c1) * np.ptp(y) < 0.25 * span:
                c1 = 0.0
            if b1 == 0.0 or c1 == 0.0:
                rest = h - b1 * x - c1 * y
                near = np.abs(rest - np.median(rest)) < 0.5
                a1 = float(np.median(rest[near])) if near.any() else float(np.median(rest))
            p.update(a=a1, b=b1, c=c1)
        else:
            p.update(a=a, b=0.0, c=0.0)
        # A plane laid across the foot of a tower climbs far above anything measured there.
        q = np.asarray(p["poly"].exterior.coords)
        t = p["a"] + p["b"] * q[:, 0] + p["c"] * q[:, 1]
        if np.hypot(p["b"], p["c"]) > 1.5 or t.max() > np.percentile(h, 96) + 1.0 or t.min() < np.percentile(h, 4) - 1.6:
            p.update(a=a, b=0.0, c=0.0)
        p["rough"] = float(np.median(np.abs(h - p["a"] - p["b"] * x - p["c"] * y)))
        p["leaf"] = float((g.cls[r] == 5).mean())
        p["ground"] = float(np.median(g.ground[c]))
        ce = np.asarray(p["poly"].representative_point().coords[0])
        p["h"] = p["a"] + p["b"] * ce[0] + p["c"] * ce[1] - p["ground"]
        out.append(p)
    out = [p for p in tidy(out) if not p.get("small") and p["h"] >= tall]
    # A piece that is ragged all over and stands above its calm neighbours is the crown of a tree that hangs over the roof.
    # So is one that the survey calls leaves for a good part: from above some crowns are as smooth as a dome.
    leaf = lambda p: p.get("leaf", 0)
    calm = [p for p in out if p.get("rough", 0) < 0.6 and leaf(p) <= 0.3] or [p for p in out if p.get("rough", 0) < 0.6]
    if calm:
        calm.sort(key=lambda p: p["h"])
        size = np.cumsum([p["area"] for p in calm])
        usual = calm[int(np.searchsorted(size, size[-1] / 2))]["h"]
        for p in out:
            if not usual + 2.5 < p["h"] < 32:
                continue
            ragged = 0.0 if leaf(p) >= 0.5 or leaf(p) > 0.3 and p["area"] < 45 else 0.3 if leaf(p) > 0.3 else 1.0
            if leaf(p) <= 0.08:
                # Without leaves it is a stage house, a tent roof or a monitor, unless it is a scrap in the middle of leaves.
                if p.get("rough", 0) < 1 or p["poly"].area > 60:
                    continue
                green = leaves_beside(g, p["poly"])
                ragged = 1.0 if green >= 0.25 else 2.0 if green >= 0.18 else 99.0
            if p.get("rough", 0) >= ragged:
                q = max(calm, key=lambda q: p["poly"].intersection(q["poly"].buffer(0.05)).length + q["area"] * 1e-4)
                p.update(_under(p, q), h=q["h"], ground=q["ground"], crown=True)
    return out


def leaves_beside(g, poly, reach=5.0):
    """Share of leaves in the ring around a piece, outside the walls as well."""
    ring = poly.buffer(reach).difference(poly.buffer(0.3))
    b = ring.bounds
    x, y = (o.ravel() for o in np.meshgrid(np.arange(b[0], b[2], g.cell), np.arange(b[1], b[3], g.cell)))
    on = shapely.contains_xy(ring, x, y)
    en = unrotate(np.stack([x[on], y[on]], 1), g.c, g.ang)
    return float((g.sample(en[:, 0], en[:, 1])[1] == 5).mean()) if len(en) else 0.0


def _under(p, q):
    """The roof of part q carried on below the crown p: its plane, or a level where that would climb or fall out of its range."""
    if not (q["b"] or q["c"]):
        return dict(a=q["a"], b=0.0, c=0.0)
    at = lambda o: q["a"] + q["b"] * np.asarray(o)[:, 0] + q["c"] * np.asarray(o)[:, 1]
    own = at(q["poly"].exterior.coords)
    here = at(p["poly"].exterior.coords)
    if here.max() < own.max() + 0.3 and here.min() > own.min() - 0.3:
        return dict(a=q["a"], b=q["b"], c=q["c"])
    edge = p["poly"].buffer(0.05).intersection(q["poly"])
    meet = at((edge if not edge.is_empty else q["poly"]).representative_point().coords)
    return dict(a=float(np.clip(meet[0], own.min(), own.max())), b=0.0, c=0.0)


def _width(p):
    """Mean width of a long shape: twice its area over its outline."""
    return 2 * p.area / max(p.length, 1e-6)


def tidy(parts):
    """Slivers and crumbs join the neighbour they share the longest border with."""
    parts = list(parts)
    while len(parts) > 1:
        pick = None
        for i, p in enumerate(parts):
            w = _width(p["poly"])
            crumb = p.get("small") or w < 0.85 or (w < 1.25 and p["area"] < 25)
            near = p["area"] < 14
            if (crumb or near) and (pick is None or p["area"] < pick[0]):
                best, longest = None, 0.35
                for j, q in enumerate(parts):
                    if j == i or q.get("small") and not p.get("small"):
                        continue
                    l = p["poly"].intersection(q["poly"].buffer(0.02)).length / 2 if p["poly"].distance(q["poly"]) < 0.02 else 0
                    if l <= longest:
                        continue
                    if not crumb:
                        x = p["poly"].centroid
                        dh = abs((p["a"] + p["b"] * x.x + p["c"] * x.y) - (q["a"] + q["b"] * x.x + q["c"] * x.y))
                        if dh > 0.8:
                            continue
                    best, longest = j, l
                if best is not None:
                    pick = (p["area"], i, best)
                elif crumb:
                    pick = (p["area"], i, None)
        if pick is None:
            break
        _, i, j = pick
        p = parts[i]
        if j is not None:
            u = shapely.union_all([p["poly"], parts[j]["poly"]], grid_size=0.01)
            if u.geom_type == "MultiPolygon":
                u = max(u.geoms, key=lambda g: g.area)
            parts[j] = dict(parts[j], poly=u, area=u.area)
        del parts[i]
    return parts


def borrowed(g, parts):
    """
    Gives back what belongs to others: strips of a taller neighbour that the outline cuts into, and crowns of trees over a
    roof. Each joins the part it shares the longest border with. Returns the parts that stay.
    """
    level = lambda p, x: p["a"] + p["b"] * x.x + p["c"] * x.y
    parts = sorted(parts, key=lambda p: -level(p, p["poly"].centroid))
    k = 0
    while k < len(parts) and len(parts) > 1:
        q, x = parts[k]["poly"], parts[k]["poly"].centroid
        beside = [(q.buffer(0.1).intersection(o["poly"]).area, j) for j, o in enumerate(parts) if j != k and o["poly"].distance(q) < 0.05]
        top = level(parts[k], x)
        up = top - max(level(parts[j], x) for _, j in beside) if beside else 0
        foreign = False
        if up > 2.5:
            on = g.raster(q).astype(bool)
            foreign = on.any() and (g.cls[on] == 5).mean() > 0.5
        if up > 3 and not foreign and _width(q) < 3.4:
            out = g.raster(q.buffer(2.2).difference(g.poly.buffer(0.3))).astype(bool) & np.isfinite(g.z)
            roof = g.cls[out] == 6
            foreign = out.sum() * g.cell**2 > 0.4 * np.sqrt(q.area) and roof.mean() > 0.5 and np.median(g.z[out][roof]) > top - 2.5
        if foreign:
            j = max(beside)[1]
            u = shapely.union_all([q, parts[j]["poly"]], grid_size=0.01)
            if u.geom_type == "MultiPolygon":
                u = max(u.geoms, key=lambda v: v.area)
            parts[j] = dict(parts[j], poly=u, area=u.area)
            del parts[k]
        else:
            k += 1
    return parts


def surface(g, parts, below=np.nan):
    """Height of the finished parts on the grid."""
    out = np.full((g.h, g.w), below)
    for p in parts:
        r = g.raster(p["poly"]).astype(bool)
        top = p["a"] + p["b"] * g.gu[r] + p["c"] * g.gv[r]
        out[r] = np.where(np.isnan(out[r]), top, np.maximum(out[r], top))
    return out


def rooftop(g, top, least=0.6, most=40, pitched=False):
    """
    Boxes and drums standing on a roof whose height on the grid is `top`:
    [dict(u, v, hu, hv, h, round, base, size, taper)], the largest first.
    """
    m = np.isfinite(top)
    rise = np.where(m & np.isfinite(g.z) & (g.cls != 5), g.z - np.where(m, top, 0), 0)
    rim = _reach(m.astype(np.uint8), max(1, int(round(0.75 / g.cell))))
    up = ((rise > least) & (rise < 45)).astype(np.uint8)
    # Parapets hug the rim: only what reaches the middle of the roof counts.
    n, lab, stat, _ = cv2.connectedComponentsWithStats(up & rim, connectivity=4)
    out = []
    for i in range(1, n):
        x, y, w, h, a = stat[i]
        if a * g.cell**2 < 0.9:
            continue
        c = lab[y : y + h, x : x + w] == i
        r = rise[y : y + h, x : x + w][c]
        z = top[y : y + h, x : x + w][c]
        hgt = float(np.percentile(r, 80))
        full = a / (w * h)
        # A ragged cluster of ducts is drawn smaller than its bounding box, with the same volume.
        k = np.sqrt(min(1.0, full / 0.86))
        cu = g.u0 + (x + w / 2) * g.cell
        cv = g.v0 + (y + h / 2) * g.cell
        if pitched and (a * g.cell**2 > 30 or hgt < 0.8):
            continue
        drum = 0.68 < full < 0.9 and 0.8 < w / h < 1.25 and w * g.cell > 2.4 and _round(c)
        taper = float((r > 0.6 * r.max()).mean())
        # How ragged its top is: machines and penthouses are level, crowns of trees are not.
        core = cv2.erode(c.astype(np.uint8), np.ones((3, 3), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
        rough = float(np.subtract(*np.percentile(r[core[c]], [75, 25]))) if core.sum() > 5 else 0.0
        out.append(dict(u=cu, v=cv, hu=w * g.cell / 2 * k, hv=h * g.cell / 2 * k, h=hgt, peak=float(r.max()), round=bool(drum), base=float(np.median(z)), size=float(a * g.cell**2 * hgt), taper=taper, rough=rough, leaf=_leaves(g, lab == i, (x, y, w, h)) if hgt > 1.5 else 0.0))
    out.sort(key=lambda q: -q["size"])
    return out[:most]


def _leaves(g, c, at):
    """Share of tree in the two metres round a thing. The survey gives the edge of a crown to the roof below it."""
    r = max(1, int(round(2.0 / g.cell)))
    x, y, w, h = at
    cut = np.s_[max(0, y - r) : y + h + r, max(0, x - r) : x + w + r]
    c = c[cut].astype(np.uint8)
    ring = (cv2.dilate(c, np.ones((2 * r + 1, 2 * r + 1), np.uint8)) > 0) & (c == 0)
    return float((g.cls[cut][ring] == 5).mean()) if ring.any() else 0.0


def _round(c):
    """Whether a blob fills a disc rather than a square: its corners are empty, its middle is full."""
    h, w = c.shape
    y, x = np.mgrid[0:h, 0:w]
    r = np.hypot((x + 0.5 - w / 2) / (w / 2), (y + 0.5 - h / 2) / (h / 2))
    out, core = c[r > 1.08], c[r < 0.92]
    return bool(len(out) and len(core) and out.mean() < 0.25 and core.mean() > 0.9)


def parapets(g, parts):
    """Height of the wall that runs above each level roof, measured along its outer edges."""
    edge = g.poly.boundary
    for p in parts:
        p["lip"] = 0.0
        if p["b"] or p["c"] or p["area"] < 40:
            continue
        b = p["poly"].boundary.intersection(edge.buffer(0.3))
        if b.is_empty or b.length < 4:
            continue
        q = np.arange(0.5, b.length, 0.6)
        pts = np.array([b.interpolate(t).coords[0] for t in q[:400]])
        x = ((pts[:, 0] - g.u0) / g.cell).astype(int)
        y = ((pts[:, 1] - g.v0) / g.cell).astype(int)
        best = np.full(len(pts), -1e3)
        r = max(1, int(round(0.8 / g.cell)))
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                yy, xx = np.clip(y + dy, 0, g.h - 1), np.clip(x + dx, 0, g.w - 1)
                v = g.z[yy, xx] - p["a"]
                ok = np.isfinite(v) & (v < 2.6) & (g.cls[yy, xx] != 5)
                best = np.where(ok, np.maximum(best, v), best)
        best = best[best > -0.6]
        if len(best) > 5:
            lip = float(np.percentile(best, 55))
            p["lip"] = lip if lip > 0.22 else 0.0
