"""Heights of pavement and walks: the ground raster, smoothed only along like surfaces.

A plain blur would mix the gutter with the sidewalk 15 cm above it, so the mean is taken
separately inside and outside the pavement (normalised convolution).
"""
import functools

import cv2
import numpy as np
import rasterio
import shapely
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.windows import Window

from common import GAUGE_ZERO, RAW
from ground_detail import shape

from . import decks, earthworks, grade
from .graph import CLASSES
from .sections import arc, at, normals
from .source import CORE, Raster


def along(e, s, off=0.0):
    """Points `off` metres to the right of the middle of a street at arc lengths s, and the normals there."""
    S, n = arc(e["p"]), normals(e["p"])
    q = np.stack([np.interp(s, S, e["p"][:, 0]), np.interp(s, S, e["p"][:, 1])], 1)
    m = np.stack([np.interp(s, S, n[:, 0]), np.interp(s, S, n[:, 1])], 1)
    m /= np.maximum(np.hypot(*m.T), 1e-9)[:, None]
    return q + m * np.asarray(off)[..., None], m


def settle(z, west, north, step, zero=0.0, raster=None):
    """Lays everything over the surveyed ground that was built since: streets below railways, and the river parks
    (pipeline/ground_detail), unless pipeline/ground.py has marked the raster as done."""
    earthworks.renew(z, west, north, step, zero)
    if raster is None or not shape.settled(raster):
        h, w = z.shape
        z[:] = shape.reshape(z + (GAUGE_ZERO - zero), west + (np.arange(w) + 0.5) * step, north - (np.arange(h) + 0.5) * step) - (GAUGE_ZERO - zero)
    return z


def surveyed(renewed=True):
    """The best ground at any point: 1 m fine downtown, 4 m fine in the city, with the earthworks since the survey,
    30 m fine beyond, where some streets run on."""
    fine = Raster("ground/r0_1m.tif", keep=24)
    wide = Raster("ground/r1_4m.tif", keep=80, fix=functools.partial(earthworks.renew, zero=GAUGE_ZERO) if renewed else None)
    far = Raster("ground/r2_30m.tif", keep=8)
    if renewed:
        fine.fix = functools.partial(settle, zero=GAUGE_ZERO, raster=fine.d)

    def level(p):
        p = np.asarray(p, np.float64)
        a = fine(p[:, 0], p[:, 1])
        for more in (wide, far):
            gap = ~np.isfinite(a)
            if gap.any():
                a[gap] = more(p[gap, 0], p[gap, 1])
        return a - GAUGE_ZERO

    return level


def beneath(E, rails):
    """Streets under a railway: the survey saw the bank and the bridge on both sides of the opening, never the street.
    Their floor runs straight from the last honest ground before the opening to the first behind it."""
    lines = [shapely.LineString(r["p"]) for r in rails.edges if r["level"] > 0]
    tree = shapely.STRtree(lines)
    todo = {}
    for i, e in E.items():
        if e["level"] > 0:
            continue
        t, h = e["st"][:, 0], e["st"][:, 1]
        bad = np.zeros(len(t), bool)
        if e["level"] < 0:
            bad[:] = True
        else:
            g = shapely.LineString(e["p"])
            for k in tree.query(g, predicate="intersects"):
                for q in shapely.get_parts(shapely.intersection(g, lines[k])):
                    if q.geom_type == "Point":
                        bad |= np.abs(t - shapely.line_locate_point(g, q)) < 9
            if bad.any():  # and the slopes of the bank beside the opening
                low = h[np.abs(t[:, None] - t[bad][None]).min(1) < 45].min()
                while (grow := (np.r_[bad[1:], False] | np.r_[False, bad[:-1]]) & ~bad & (h > low + 1.3)).any():
                    bad |= grow
        if bad.any():
            todo[i] = bad

    def outside(e, end, seen=()):
        """Height and distance of the first honest ground beyond this end; marks what lies between."""
        n = e["next"][end]
        if not n or n[0] not in E or n[0] in seen or E[n[0]]["level"] > 0:
            return None
        f = E[n[0]]
        t = f["st"][:, 0] if n[1] == 0 else f["st"][-1, 0] - f["st"][::-1, 0]
        h = f["st"][:, 1] if n[1] == 0 else f["st"][::-1, 1]
        bad = todo.get(n[0], np.zeros(len(t), bool))
        bad = bad if n[1] == 0 else bad[::-1]
        near = t < 42
        ok = ~bad & (h < h[near].min() + 1.0) & (t > 5)
        if not ok.any():
            on = outside(f, 1 - n[1], (*seen, e["id"]))
            return on and (on[0], on[1] + t[-1], [(n, None), *on[2]])
        k = int(np.argmax(ok))
        return float(h[k]), float(t[k]), [(n, float(t[k]))]

    for i, bad in todo.items():
        e = E[i]
        t, h = e["st"][:, 0], e["st"][:, 1]
        c = np.flatnonzero(np.diff(np.r_[0, bad.astype(int), 0]))
        for a, b in zip(c[::2], c[1::2]):
            x0, y0, x1, y1, past = t[a], None, t[b - 1], None, []
            if a > 0:
                x0, y0 = t[a - 1], h[a - 1]
            elif (o := outside(e, 0)) is not None:
                x0, y0 = t[0] - o[1], o[0]
                past += [(n, far, 0) for n, far in o[2]]
            if b < len(t):
                x1, y1 = t[b], h[b]
            elif (o := outside(e, 1)) is not None:
                x1, y1 = t[-1] + o[1], o[0]
                past += [(n, far, 1) for n, far in o[2]]
            if y0 is None and y1 is None:
                continue
            y0, y1 = y1 if y0 is None else y0, y0 if y1 is None else y1
            floor = lambda s: y0 + (y1 - y0) * (s - x0) / max(x1 - x0, 1)
            e["floor"] = e.get("floor", h.copy())
            e["floor"][a:b] = np.minimum(floor(t[a:b]), h[a:b] + 0.3)
            for (j, m), far, end in past[:2] if len(past) > 1 else past:
                f = E[j]
                if far is None or j == i or j in todo:
                    continue
                s = f["st"][:, 0] if m == 0 else f["st"][-1, 0] - f["st"][:, 0]
                k = s < far
                f["floor"] = f.get("floor", f["st"][:, 1].copy())
                f["floor"][k] = np.minimum(floor(x0 + far - s[k]) if end == 0 else floor(x1 - far + s[k]), f["st"][k, 1] + 0.3)
    for e in E.values():
        if "floor" in e:
            e["bank"] = e["st"][:, 1].copy()
            e["st"][:, 1] = e.pop("floor")


def stations(E, nodes, level, survey, rails=None):
    """Heights of all streets E at passable grades. Sets e["st"]: arc length, height of the middle, rise per metre
    towards the left and the right kerb; e["dh"] of raised ones; e["moved"] where the survey could not be followed."""
    decks.profile(E, nodes, [i for i, e in E.items() if e["level"] > 0], level, survey)
    # Every street asks for three heights a station: put all questions to the ground at once
    flat, ask = [], []
    for e in E.values():
        S = arc(e["p"])[-1]
        t = np.unique(np.r_[np.linspace(0, S, max(2, int(np.ceil(S / 5)) + 1)), arc(e["p"])])
        t = t[np.r_[True, np.diff(t) > 0.3]] if len(t) > 2 else t
        t[-1] = S
        if e["level"] > 0:
            h = np.interp(t, e["dh"][:, 0], e["dh"][:, 1])
            e["st"] = np.column_stack([t, h, np.full(len(t), -e["slope"]), np.full(len(t), e["slope"])])
            continue
        q, m = along(e, t)
        w = [np.maximum(at(e[s], t) - 0.4, 0.5) for s in "LR"]
        flat.append((e, t, w))
        ask += [q, q - m * w[0][:, None], q + m * w[1][:, None]]
    if ask:
        say = np.split(level(np.concatenate(ask)), np.cumsum([len(q) for q in ask])[:-1])
        for n, (e, t, w) in enumerate(flat):
            h, l, r = say[3 * n:3 * n + 3]
            e["st"] = np.column_stack([t, h, np.clip((l - h) / w[0], -0.12, 0.12), np.clip((r - h) / w[1], -0.12, 0.12)])
    if rails is not None:
        beneath(E, rails)
    n = grade.passable(E)
    for e in E.values():
        if "bank" in e:
            e["moved"] = e["st"][:, 1] - e.pop("bank")
            e["st"][:, 2:] = 0.0  # the fall to the side was that of the bank
    return n


def unveil(E):
    """The map calls a street below a railway a tunnel. Once its floor is known it is drawn like any other street;
    only drives below houses stay hidden."""
    for e in E.values():
        if e["level"] < 0 and CLASSES[e["cls"]][1] >= 2:
            e["level"] = 0


class Lift:
    """What the even grades of `stations` changed, for any point on a street or beside it."""

    def __init__(self, E):
        self.all = [e for e in E.values() if e["level"] is not None and e["level"] <= 0]
        self.changed = np.array([e.get("moved") is not None for e in self.all], bool)
        if self.changed.any():
            lines = np.array([shapely.LineString(e["p"]) for e in self.all], dtype=object)
            self.lines, self.tree, self.some = lines, shapely.STRtree(lines), shapely.STRtree(lines[self.changed])
            self.half = np.array([max(e["L"][:, 1].max(), e["R"][:, 1].max()) for e in self.all])

    def __call__(self, p):
        out = np.zeros(len(p))
        if not self.changed.any() or not len(p):
            return out
        g = shapely.points(np.asarray(p, np.float64)[:, :2])
        i = np.unique(self.some.query(g, predicate="dwithin", distance=self.half.max() + 8)[0])
        if not len(i):
            return out
        (a, j), d = self.tree.query_nearest(g[i], return_distance=True, all_matches=False)
        for k in np.unique(j[self.changed[j]]):
            m = j == k
            e, q = self.all[k], i[a[m]]
            s = shapely.line_locate_point(self.lines[k], g[q])
            out[q] = np.interp(s, e["st"][:, 0], e["moved"]) * np.clip((self.half[k] + 8 - d[m]) / 5, 0, 1)
        return out


def cuts(E, least=0.8):
    """Underpasses that the ground raster still fills with the bank above them: outline and floor of the street. Drives in a
    real tunnel, below a street or a house, are none: the ground above them stays closed."""
    out = []
    for e in E.values():
        v = e.get("moved")
        if v is None or e["level"] > 0 or v.min() > -least or e["level"] < 0 and CLASSES[e["cls"]][1] < 2:
            continue
        k = np.flatnonzero(v < -0.15)
        a, b = max(k[0] - 1, 0), min(k[-1] + 1, len(v) - 1)
        t = e["st"][a:b + 1, 0]
        if len(t) < 2:
            continue
        L, R = at(e["L"], t) + 2.6, at(e["R"], t) + 2.6  # with the walks on both sides
        q, _ = along(e, t)
        l, r = along(e, t, -L)[0], along(e, t, R)[0]
        out.append(dict(name=e["tags"].get("name", ""), way=e["way"], outline=np.vstack([l, r[::-1]]).round(2).tolist(), floor=np.column_stack([q, e["st"][a:b + 1, 1]]).round(2).tolist(), most=round(float(-v.min()), 1)))
    return out


def blur(v, w, sigma):
    a = cv2.GaussianBlur(v * w, (0, 0), sigma, borderType=cv2.BORDER_REPLICATE)
    b = cv2.GaussianBlur(w, (0, 0), sigma, borderType=cv2.BORDER_REPLICATE)
    return a, b


def carve(z, e0, n1, step, places):
    """Opens the underpasses `places` (from `cuts`) in a ground raster, scene heights, first row in the north. The bank
    begins a cell behind the abutments, so that no slope of the terrain stands in front of them."""
    for c in places:
        g = shapely.buffer(shapely.make_valid(shapely.Polygon(c["outline"])), 0.9 * step, join_style="mitre")
        x0, y0, x1, y1 = g.bounds
        a, b = max(int((x0 - e0) / step), 0), min(int((x1 - e0) / step) + 2, z.shape[1])
        i, j = max(int((n1 - y1) / step), 0), min(int((n1 - y0) / step) + 2, z.shape[0])
        if a >= b or i >= j:
            continue
        x, y = np.meshgrid(e0 + (np.arange(a, b) + 0.5) * step, n1 - (np.arange(i, j) + 0.5) * step)
        inside = shapely.contains_xy(g, x, y)
        f = np.array(c["floor"])
        line = shapely.LineString(f[:, :2])
        s = shapely.line_locate_point(line, shapely.points(x[inside], y[inside]))
        floor = np.interp(s, arc(f[:, :2]), f[:, 2])
        z[i:j, a:b][inside] = np.minimum(z[i:j, a:b][inside], floor)
    return z


class Heights:
    """Scene heights (metres above the gauge zero) of the core from the 1 m ground."""

    def __init__(self, pavement, buildings=None, box=CORE, lift=None):
        self.lift = lift or (lambda p: 0.0)
        with rasterio.open(RAW / "ground/r0_1m.tif") as d:
            c0, r0 = max(int(box[0] - 20 - d.bounds.left), 0), max(int(d.bounds.top - box[3] - 20), 0)
            c1, r1 = min(int(box[2] + 20 - d.bounds.left), d.width), min(int(d.bounds.top - box[1] + 20), d.height)
            self.g = d.read(1, window=Window(c0, r0, c1 - c0, r1 - r0)).astype(np.float32) - GAUGE_ZERO
            self.x0, self.y1 = d.bounds.left + c0, d.bounds.top - r0
            settle(self.g, self.x0, self.y1, 1.0, raster=d)
        self.g = np.nan_to_num(self.g, nan=float(np.nanmedian(self.g)))
        h, w = self.g.shape
        tr = from_origin(self.x0, self.y1, 1, 1)
        m = rasterize([(p, 1) for p in pavement], out_shape=(h, w), transform=tr, dtype=np.uint8, all_touched=False)
        inner = cv2.erode(m, np.ones((3, 3), np.uint8)).astype(np.float32) * 0.98 + m * 0.02
        outer = 1 - cv2.dilate(m, np.ones((2, 2), np.uint8)).astype(np.float32)
        if buildings is not None:
            outer *= 1 - rasterize([(p, 1) for p in buildings], out_shape=(h, w), transform=tr, dtype=np.uint8) * 0.999
        # Walks below a railway know nothing of the bank that stands beside them
        under = shapely.intersection(earthworks.openings(0.5), shapely.box(self.x0, self.y1 - h, self.x0 + w, self.y1))
        if not under.is_empty:
            near = cv2.dilate(rasterize([(under, 1)], out_shape=(h, w), transform=tr, dtype=np.uint8), np.ones((17, 17), np.uint8)) > 0
            outer[near & (self.g > cv2.erode(self.g, np.ones((13, 13), np.uint8)) + 1.2)] = 0
        self.road = self.field(inner, 1.6, 6.0)
        self.walk = self.field(outer + 1e-5, 1.3, 5.0)

    def field(self, w, s0, s1):
        a, b = blur(self.g, w, s0)
        c, d = blur(self.g, w, s1)
        e, f = blur(self.g, np.ones_like(w), 2.0)
        k = 0.02
        # near data wins; where there is none within reach the wider mean takes over, then the raw ground
        return (a + k * (c + 0.002 * e) / (d + 0.002)) / (b + k)

    def at(self, a, p):
        p = np.asarray(p, np.float64)
        c = np.clip(p[:, 0] - self.x0 - 0.5, 0, a.shape[1] - 1.001)
        r = np.clip(self.y1 - p[:, 1] - 0.5, 0, a.shape[0] - 1.001)
        i, j = r.astype(int), c.astype(int)
        u, v = r - i, c - j
        return (a[i, j] * (1 - v) + a[i, j + 1] * v) * (1 - u) + (a[i + 1, j] * (1 - v) + a[i + 1, j + 1] * v) * u

    def pavement(self, p):
        return self.at(self.road, p) + self.lift(p)

    def beside(self, p):
        return self.at(self.walk, p) + self.lift(p)

    def ground(self, p):
        return self.at(self.g, p)


class CityHeights:
    """The same three questions answered from the 4 m ground outside the core."""

    def __init__(self, lift=None):
        self.ground = surveyed()
        self.lift = lift or (lambda p: 0.0)

    def pavement(self, p):
        return self.ground(p) + self.lift(p)

    beside = pavement
