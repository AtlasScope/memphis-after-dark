"""Where people sit, lean and stand and look: found in the models that draw the benches, so that nobody sits in the air.

Seats are flat things 36 to 66 cm above what lies round them and no wider than a bench, railings are thin things about a
metre high. Which way somebody sits follows from the back of the bench, from a table in front of it, or, where there is
neither, from what the place looks at. A few places are written down by hand, each with its reason.
"""
import warnings

import numpy as np
import shapely
from scipy.ndimage import distance_transform_edt, gaussian_filter, grey_opening, label

from common import GAUGE_ZERO

warnings.filterwarnings("ignore", "All-NaN")  # at the rim of a zone there is nothing to compare with
AREAS = ["beale", "arena", "main", "southmain", "river", "bridge", "mudisland", "north", "medical", "overton", "square", "cooper", "crosstown", "stax", "graceland"]
WHAT = ["bench", "table", "rail", "view", "lawn", "quiet", "fish", "busk", "watch"]
CELL = 0.1
# West, south, east, north, area, and the way one looks there (degrees), all from the plans of the places
ZONES = [
    (594, -672, 966, -522, "beale", 180),
    (470, -760, 530, -700, "arena", 0),
    (-300, -1010, -190, -820, "river", 285),
    (-480, -1240, -390, -1000, "river", 285),
    (-60, -640, 20, -560, "river", 220),
    (80, -430, 180, -370, "river", 320),
    (-640, -1390, -590, -1345, "river", 285),
    (500, 195, 565, 260, "main", 285),
    (400, 250, 470, 330, "main", 285),
    (690, 55, 812, 172, "main", 0),
    (720, 440, 850, 510, "main", 0),
    (430, -30, 500, 30, "main", 285),
    (690, 480, 725, 515, "main", 0),
]


def corridor():
    """Beale Street from front to front between Second and Fourth, with Handy Park."""
    middle = shapely.LineString([(592, -558), (640, -573), (700, -592.5), (742, -604.5), (780, -610.5), (900, -625), (958, -632)])
    return shapely.union_all([middle.buffer(10.5, cap_style="flat"), shapely.Polygon([(770, -548), (803, -552), (801, -606), (768, -606)]), shapely.Polygon([(746, -596), (760, -600), (757, -628), (742, -626)])])


def local(cells, p, reach):
    """Direction of a thing at a place, how much longer than wide it is there, and its width."""
    q = cells[(np.abs(cells - p) < reach).all(1)]
    q = q[np.hypot(*(q - p).T) < reach]
    if len(q) < 4:
        return None
    m = q.mean(0)
    w, v = np.linalg.eigh(np.cov((q - m).T) + 1e-6 * np.eye(2))
    along = v[:, 1]
    across = np.array([-along[1], along[0]])
    s = (q - m) @ across
    return along, across, float(np.sqrt(w[1] / w[0])), float(np.ptp(s)) + CELL, m


def heading(d):
    return float(np.degrees(np.arctan2(d[0], d[1])) % 360)


def way(degrees):
    a = np.radians(degrees)
    return np.array([np.sin(a), np.cos(a)])


def read(top, ground, west, south):
    """Heights over the surroundings: benches, tables and rails stand out, floors, steps and slopes do not."""
    t = np.where(np.isfinite(top), top, ground)
    base = grey_opening(t, size=(15, 15))
    return t, base, t - gaussian_filter(base, 2)


def seats(top, ground, zone, rng):
    west, south, _, _, area, look = zone
    t, base, h = read(top, ground, west, south)
    rows, cols = h.shape
    out = []

    def at(m, p):
        c, r = int((p[0] - west) / CELL), int((p[1] - south) / CELL)
        return m[r, c] if 0 <= r < rows and 0 <= c < cols else np.nan

    flat = (h > 0.36) & (h < 0.66)
    names, n = label(flat, np.ones((3, 3)))
    r, c = np.nonzero(names)
    order = np.argsort(names[r, c], kind="stable")
    r, c = r[order], c[order]
    cut = np.flatnonzero(np.diff(np.r_[0, names[r, c], n + 1]))
    for a, b in zip(cut[:-1], cut[1:]):
        if b - a < 10:
            continue
        cells = np.column_stack([west + (c[a:b] + 0.5) * CELL, south + (r[a:b] + 0.5) * CELL])
        high = h[r[a:b], c[a:b]]
        inside = distance_transform_edt(np.pad(names[r[a:b].min():r[a:b].max() + 1, c[a:b].min():c[a:b].max() + 1] == names[r[a], c[a]], 1))
        deep = inside[r[a:b] - r[a:b].min() + 1, c[a:b] - c[a:b].min() + 1]
        left = np.ones(len(cells), bool)
        while left.any():
            k = np.flatnonzero(left)[np.argmax(deep[left] + 1e-3 * (cells[left] @ way(look + 90)))]
            p = cells[k]
            left &= np.hypot(*(cells - p).T) > 0.72
            s = local(cells, p, 0.62)
            if s is None or deep[k] < 1.2:
                continue
            along, across, long, wide, mid = s
            if not 0.22 <= wide <= 0.95 or np.std(high[np.hypot(*(cells - p).T) < 0.3]) > 0.045:
                continue
            p = p + across * ((mid - p) @ across)
            best, value = None, -9
            for d in (across, -across) if long > 1.35 else (across, -across, along, -along):
                near = np.array([at(h, p + d * x) for x in (wide / 2 + 0.12, wide / 2 + 0.25, wide / 2 + 0.4, wide / 2 + 0.55)])
                back = np.array([at(h, p - d * x + np.array([-d[1], d[0]]) * y) for x in (0.12, wide / 2, wide / 2 + 0.1, wide / 2 + 0.2) for y in (-0.15, 0, 0.15)])
                table = np.nanmax(np.r_[near[1:], -1])
                room = np.nanmax(near[:2]) < 0.3
                v = 2.5 * (np.nanmax(back) > h.dtype.type(0.7)) + 1.8 * (0.66 < table < 0.86) + (0.6 if room else -2.5) + 0.4 * float(d @ way(look)) - 4 * (table > 0.9)
                if v > value:
                    best, value, front = d, v, table
            if value < 0:
                continue
            kind = "table" if 0.66 < front < 0.86 else "bench"
            seat = float(np.median(high[np.hypot(*(cells - p).T) < 0.25]) + at(gaussian_filter(base, 0), p))
            out.append([area, kind, p[0], p[1], seat - 0.45, heading(best)])
    # Railings: thin, about a metre high, straight for more than a metre and a half
    thin = (h > 0.92) & (h < 1.2)
    names, n = label(thin, np.ones((3, 3)))
    r, c = np.nonzero(thin)
    cells = np.column_stack([west + (c + 0.5) * CELL, south + (r + 0.5) * CELL])
    left = np.ones(len(cells), bool)
    left[rng.random(len(cells)) > 0.5] = False
    while left.any():
        k = np.flatnonzero(left)[0]
        p = cells[k]
        left &= np.hypot(*(cells - p).T) > 1.7
        s = local(cells, p, 1.1)
        if s is None or s[2] < 5 or s[3] > 0.4 or np.ptp((cells[np.hypot(*(cells - p).T) < 1.1] - p) @ s[0]) < 1.6:
            continue
        d = s[1] if s[1] @ way(look) > 0 else -s[1]
        if d @ way(look) < 0.35:
            continue
        stand = p - d * 0.47
        side = np.array([-d[1], d[0]])
        around_ = [at(h, stand - d * x + side * y) for x in (0, 0.25, 0.5, 0.8) for y in (-0.3, 0, 0.3)]
        if np.nanmax(around_) > 0.25 or abs(at(t, p) - at(t, stand) - 1.05) > 0.14:
            continue
        out.append([area, "rail", stand[0], stand[1], float(at(t, stand)), heading(d)])
    return out


def crossing():
    """Places at the railing of Big River Crossing, on the side away from the trains: people lean there and watch the river."""
    from models.bridges import lines as L

    k = L.resample(L.crossing(), 1.0)
    c, right = k[:, 0], k[:, 1]
    out = (right - c) * [1, 0, 1]
    half = np.linalg.norm(out, axis=1)
    out = out / half[:, None]
    rows = []
    for i in range(70, len(c) - 60, 23):
        p = c[i] + out[i] * (half[i] - 0.40)
        rows.append(["bridge", "rail", p[0], -p[2], float(p[1]) + 0.02, heading((out[i][0], -out[i][2]))])
    return rows


# Area, kind, east, north, heading in degrees. Heights come from the ground.
BY_HAND = [
    # Visitors stand in the court of the Lorraine Motel and look up at the gallery and its wreath
    *[("southmain", "quiet", e, n, h) for e, n, h in ((191.0, -1163.4, 82), (192.6, -1160.2, 95), (189.6, -1168.8, 70), (193.8, -1156.5, 118), (188.2, -1173.8, 58), (190.4, -1158.0, 104), (187.6, -1178.4, 48))],
    ("southmain", "quiet", 193.8, -1034.6, 262),  # before the wall of I AM A MAN
    ("southmain", "quiet", 194.6, -1030.2, 246),
    # Somebody fishes from the cobblestones. Two points of the slope for each of them: in between, the river says where
    ("river", "fish", 278.4, -158.0, 300),
    ("river", "fish", 240.3, -136.0, 300),
    ("river", "fish", 230.2, -261.8, 306),
    ("river", "fish", 191.3, -233.5, 306),
]


def looking(walks, solid, ground):
    """People who stop beside a path above the river and look west, and those who sit in the grass."""
    out, rng = [], np.random.default_rng(1129)
    for w in walks:
        if w["kind"] != 1:
            continue
        g = w["g"]
        if g.length < 12 or not (-700 < g.centroid.x < 330 and -1560 < g.centroid.y < -380):
            continue
        for s in np.arange(4 + 6 * rng.random(), g.length - 3, 8.5):
            p = np.array(g.interpolate(s).coords[0])
            q = np.array(g.interpolate(s + 1).coords[0])
            d = (q - p) / max(np.hypot(*(q - p)), 1e-6)
            side = np.array([-d[1], d[0]])
            look = way(288)
            if abs(side @ look) < 0.45:
                continue
            side = side * np.sign(side @ look)
            for kind, far in (("view", w["w"] / 2 + 0.9 + 0.7 * rng.random()), ("lawn", w["w"] / 2 + 2.5 + 6 * rng.random())):
                at = p + side * far
                if solid(at, 0.8) or any(o is not w and o["g"].distance(shapely.Point(at)) < o["w"] / 2 + 0.7 for o in walks if o["kind"] in (1, 0) and o["g"].distance(g) < 12):
                    continue
                e = np.array([at + (0.8, 0), at - (0.8, 0), at + (0, 0.8), at - (0, 0.8)])
                z = ground(e[:, 0], e[:, 1])
                if np.ptp(z) > (0.35 if kind == "view" else 0.5) or np.isnan(z).any():
                    continue
                out.append(["river", kind, at[0], at[1], float(np.mean(z)) - GAUGE_ZERO, 288 + 40 * (rng.random() - 0.5)])
    return out
