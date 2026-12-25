"""Edges of the Cobblestone Landing: street walls, the overlook of 2025 at Union Avenue, stairs, mooring rings.

The stones themselves are ground (code 8 of the ground map). Wall lines, stairs and the walk come from OpenStreetMap, heights
from the lidar of 2017, the overlook's outline from the picture of June 2025, taken half a year before it opened. The lines of the walls are in ground_detail/quay_walls.py.
"""
from .bluff import offset
from .kit import *
from .play import stand
import quay  # noqa: E402
import quay_walls  # noqa: E402

WALL, LIP, COPING, STRIP = (150, 141, 125), (164, 156, 141), (158, 150, 135), (150, 143, 130)  # old concrete, streaked by the rain
ASHLAR, ASHLAR_LOW, ASHLAR_CAP = (128, 128, 125), (146, 145, 141), (168, 165, 158)  # grey stone of the overlook of 2025
RAIL = (44, 62, 54)
IRON = (62, 46, 38)
BOARD = (134, 100, 72)
LEVEL = 73.05  # NAVD88, floor of the overlook
RIM = (335.9, -113.3), 9.6  # centre and radius of its outer edge
# Stairs down the wall: top, foot, scene height of the top. Two at the overlook, two arms of one stair further south.
STAIR, STAIR_TOP = (263.66, -245.91), 71.45
FLIGHTS = [
    ((334.2, -104.9), (334.6, -95.4), LEVEL - NAVD),
    ((328.2, -118.2), (322.2, -125.7), LEVEL - NAVD),
    ((263.0, -247.15), (259.8, -253.15), STAIR_TOP - NAVD),
    ((264.32, -244.67), (267.52, -238.67), STAIR_TOP - NAVD),
]


def street_wall(b, f, site, line, levels, lift=0.14, face=2.5):
    """Concrete wall below the street with its coping and iron rail.

    levels: street and foot heights along the line. It stands a metre before the true face, because the terrain needs that
    much to come down; a strip of walk behind the coping covers the start of its slope."""
    p = shapely.get_coordinates(shapely.segmentize(shapely.LineString(line), 3.6))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    top, foot = [v - NAVD for v in levels(s)]
    foot = foot - 0.6
    edge, back, walk = offset(p, face), offset(p, 0.6), offset(p, -1.3)
    lip = offset(p, face + 0.10)
    high = top + lift
    P = lambda a, i, y: site.p(*a[i], y)
    for i in range(len(p) - 1):
        j = i + 1
        tone = np.array(WALL) * (0.97 + 0.05 * ((i * 7) % 3))
        quad(b, [P(edge, i, foot[i]), P(edge, j, foot[j]), P(edge, j, high[j] - 0.16), P(edge, i, high[i] - 0.16)], uv=[(s[i], foot[i]), (s[j], foot[j]), (s[j], top[j]), (s[i], top[i])], color=tone, mat=CONCRETE, ao=(0.95, 0.95, 0.55, 0.55))
        quad(b, [P(lip, i, high[i] - 0.16), P(lip, j, high[j] - 0.16), P(lip, j, high[j]), P(lip, i, high[i])], color=LIP, mat=CONCRETE)
        quad(b, [P(lip, i, high[i]), P(lip, j, high[j]), P(back, j, high[j]), P(back, i, high[i])], uv=[(s[i], 0), (s[j], 0), (s[j], 2.0), (s[i], 2.0)], color=COPING, mat=CONCRETE)
        quad(b, [P(back, i, high[i]), P(back, j, high[j]), P(back, j, top[j]), P(back, i, top[i])], color=COPING, mat=CONCRETE)
        quad(b, [P(back, i, top[i] + 0.03), P(back, j, top[j] + 0.03), P(walk, j, top[j] + 0.03), P(walk, i, top[i] + 0.03)], uv=[(s[i], 2.0), (s[j], 2.0), (s[j], 3.9), (s[i], 3.9)], color=STRIP, mat=CONCRETE)
    iron(b, f, site, offset(p, face - 0.12), high)


def iron(b, f, site, line, ys, h=1.07):
    """Green iron rail: posts and top rail that carry from afar, bars that show close by."""
    q = [np.array(site.p(*p, y)) for p, y in zip(line, ys)]
    kw = dict(color=RAIL, mat=PAINT)
    for a, c in zip(q, q[1:]):
        b.beam(a + [0, h, 0], c + [0, h, 0], 0.055, 0.055, **kw)
        f.beam(a + [0, 0.12, 0], c + [0, 0.12, 0], 0.035, 0.035, **kw)
        n = max(1, int(round(np.linalg.norm(c - a) / 0.15)))
        for k in range(n):
            m = a + (c - a) * (k + 0.5) / n
            f.beam(m + [0, 0.12, 0], m + [0, h, 0], 0.016, 0.016, up=(1, 0, 0), **kw)
        f.beam(a, a + [0, h, 0], 0.06, 0.06, up=(1, 0, 0), **kw)


def facing(b, site, a, c, poly, way, color, mat=STONE, first=2.0, **kw):
    """Part of an upright wall that runs from a to c. poly: outline in metres along it and scene height; first: uv.x at a."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = (c - a) / np.linalg.norm(c - a)
    for g in shapely.get_parts(shapely.constrained_delaunay_triangles(poly)) if len(poly.exterior.coords) > 5 else [poly]:
        q = shapely.get_coordinates(g.exterior)[:-1]
        toward(b, [site.p(*(a + d * s), y) for s, y in q], way, uv=[(s + first, y) for s, y in q], color=color, mat=mat, **kw)


def masonry(b, site, a, c, foot, top, way, split=1.15):
    """Grey stone in courses: large sawn blocks at the foot, small rough ones above. top: height at a and at c."""
    L = float(np.linalg.norm(np.subtract(c, a)))
    whole = shapely.Polygon([(0, foot - 0.7), (L, foot - 0.7), (L, top[1]), (0, top[0])])
    low = shapely.intersection(whole, shapely.box(-1, foot - 1, L + 1, foot + split))
    for part, color, first in ((low, ASHLAR_LOW, 2.0), (shapely.difference(whole, low), ASHLAR, ROCKY + 2.0)):
        for g in shapely.get_parts(part):
            if g.geom_type == "Polygon" and g.area > 0.01:
                facing(b, site, a, c, g, way, color, first=first)


def flight(b, f, site, top, foot, width, y1, y0=None, rest=0.0, stone=False):
    """Stairs down the wall with a rail on either side. rest: length of a landing half way; stone: between walls of grey ashlar."""
    top, foot = np.array(top, float), np.array(foot, float)
    y0 = ground(foot) - 0.02 if y0 is None else y0
    d = (foot - top) / np.linalg.norm(foot - top)
    s = np.array([d[1], -d[0]])
    mid, ym = (top + foot) / 2, (y0 + y1) / 2
    legs = [(top, mid - d * rest / 2, y1, ym), (mid + d * rest / 2, foot, ym, y0)] if rest else [(top, foot, y1, y0)]
    r = lambda p: site.ring([p])[0]
    for a, c, h1, h0 in legs:
        stairs(b, r(c), r(a), h0 - site.y, h1 - site.y, width, color=STRIP, mat=CONCRETE)
    if rest:
        ring = [mid - d * rest / 2 - s * width / 2, mid + d * rest / 2 - s * width / 2, mid + d * rest / 2 + s * width / 2, mid - d * rest / 2 + s * width / 2]
        slab(b, site.ring(ring), y0 - 0.5 - site.y, ym - site.y, color=STRIP, mat=CONCRETE)
    runs = [leg for k, leg in enumerate(legs) for leg in ([leg, (mid - d * rest / 2, mid + d * rest / 2, ym, ym)] if rest and k == 0 else [leg])]
    for e in (-1, 1):
        way = np.array([s[0] * e, 0, -s[1] * e])
        for a, c, h1, h0 in runs:
            o, i = s * e * (width / 2 + 0.24), s * e * width / 2
            iron(b, f, site, [a + (o + i) / 2, c + (o + i) / 2], [h1 + 0.14, h0 + 0.14], 0.95)
            if stone:
                masonry(b, site, a + o, c + o, y0, (h1 + 0.14, h0 + 0.14), way)
            else:
                L = float(np.linalg.norm(c - a))
                facing(b, site, a + o, c + o, shapely.Polygon([(0, y0 - 0.6), (L, y0 - 0.6), (L, h0 + 0.14), (0, h1 + 0.14)]), way, WALL, mat=CONCRETE)
            toward(b, [site.p(*(a + i), h1 - 0.2), site.p(*(c + i), h0 - 0.2), site.p(*(c + i), h0 + 0.14), site.p(*(a + i), h1 + 0.14)], -way, color=ASHLAR if stone else WALL, mat=STONE if stone else CONCRETE)
            toward(b, [site.p(*(a + i), h1 + 0.14), site.p(*(c + i), h0 + 0.14), site.p(*(c + o), h0 + 0.14), site.p(*(a + o), h1 + 0.14)], (0, 1, 0), color=ASHLAR_CAP if stone else COPING, mat=STONE if stone else CONCRETE)
        p, q = foot + s * e * width / 2, foot + s * e * (width / 2 + 0.24)
        toward(b, [site.p(*p, y0 - 0.6), site.p(*q, y0 - 0.6), site.p(*q, y0 + 0.14), site.p(*p, y0 + 0.14)], (d[0], 0, -d[1]), color=ASHLAR_LOW if stone else WALL, mat=STONE if stone else CONCRETE)


def pipe_rail(b, f, site, line, ys):
    """Two green pipes on posts, as they run along the ramps."""
    q = [np.array(site.p(*p, y)) for p, y in zip(line, ys)]
    for h, r in ((0.96, 0.030), (0.52, 0.024)):
        (b if h > 0.9 else f).tube([p + (0, h, 0) for p in q], r, sides=6, caps=False, color=RAIL, mat=PAINT)
    way = shapely.LineString(line)
    n = max(2, int(round(way.length / 2.3)))
    at_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.asarray(line), axis=0), axis=1))]
    for t in np.linspace(0.1, way.length - 0.1, n):
        p = way.interpolate(t)
        a = np.array(site.p(p.x, p.y, np.interp(t, at_, ys)))
        f.beam(a - (0, 0.1, 0), a + (0, 0.96, 0), 0.05, 0.05, up=(1, 0, 0), color=RAIL, mat=PAINT)


def ramps(b, f, site):
    """Broad steps opposite Monroe Avenue and the ramps to both sides of them, each with a kerb and a rail towards the river."""
    for edge, side in ((quay.NORTH_EDGE, 1), (quay.SOUTH_EDGE, -1)):
        p = shapely.get_coordinates(shapely.segmentize(shapely.LineString(edge), 2.4))
        inner = offset(p, 0.9 * side)  # a step into the ramp
        y = np.maximum(ground(inner), ground(p)) + 0.05
        a, c = offset(p, 0.04 * side), offset(p, -0.26 * side)
        out = offset(p, -1.0 * side) - p
        for i in range(len(p) - 1):
            j = i + 1
            way = np.array([out[i][0], 0, -out[i][1]])
            low = [ground(c[k]) - 0.5 for k in (i, j)]
            toward(b, [site.p(*c[i], low[0]), site.p(*c[j], low[1]), site.p(*c[j], y[j] + 0.20), site.p(*c[i], y[i] + 0.20)], way, uv=[(i * 2.4, 0), (j * 2.4, 0), (j * 2.4, 1), (i * 2.4, 1)], color=WALL, mat=CONCRETE)
            toward(b, [site.p(*a[i], y[i] - 0.2), site.p(*a[j], y[j] - 0.2), site.p(*a[j], y[j] + 0.20), site.p(*a[i], y[i] + 0.20)], -way, color=LIP, mat=CONCRETE)
            toward(b, [site.p(*a[i], y[i] + 0.20), site.p(*a[j], y[j] + 0.20), site.p(*c[j], y[j] + 0.20), site.p(*c[i], y[i] + 0.20)], (0, 1, 0), color=COPING, mat=CONCRETE)
        pipe_rail(b, f, site, (a + c) / 2, y + 0.20)
    top, foot, width = quay.STEPS
    top, foot = np.array(top), np.array(foot)
    d = (foot - top) / np.linalg.norm(foot - top)
    s = np.array([d[1], -d[0]])
    y1, y0 = ground(top - d * 1.2) + 0.05, ground(foot + d * 0.4) + 0.03
    r = lambda p: site.ring([p])[0]
    stairs(b, r(foot), r(top), y0 - site.y, y1 - site.y, width, color=STRIP, mat=CONCRETE)
    for e in (-1, 1):
        way = np.array([s[0] * e, 0, -s[1] * e])
        i, o = s * e * width / 2, s * e * (width / 2 + 0.32)
        for u, w in ((o, way), (i, -way)):
            toward(b, [site.p(*(top + u), y1 - 1.6), site.p(*(foot + u), y0 - 0.9), site.p(*(foot + u), y0 + 0.24), site.p(*(top + u), y1 + 0.24)], w, color=WALL, mat=CONCRETE)
        toward(b, [site.p(*(top + i), y1 + 0.24), site.p(*(foot + i), y0 + 0.24), site.p(*(foot + o), y0 + 0.24), site.p(*(top + o), y1 + 0.24)], (0, 1, 0), color=COPING, mat=CONCRETE)
        toward(b, [site.p(*(foot + i), y0 - 0.6), site.p(*(foot + o), y0 - 0.6), site.p(*(foot + o), y0 + 0.24), site.p(*(foot + i), y0 + 0.24)], (d[0], 0, -d[1]), color=WALL, mat=CONCRETE)
        pipe_rail(b, f, site, [top + (i + o) / 2, foot + (i + o) / 2], [y1 + 0.24, y0 + 0.24])


def panel(b, site, e, n, y, turn):
    """Slanted board of the kind that tells the history of a place."""
    m = MeshBuilder("panel")
    for x in (-0.36, 0.36):
        m.beam((x, 0, 0.05), (x, 0.86, 0.05), 0.05, 0.05, up=(1, 0, 0), color=(40, 42, 44), mat=PAINT)
    c, w = np.array([0, 0.92, 0.0]), np.array([0, 0.36, -0.42])
    w = w / np.linalg.norm(w) * 0.32
    x = np.array([0.55, 0, 0])
    quad(m, [c - x + w * -1, c + x - w, c + x + w, c - x + w], both=True, color=(70, 78, 78), mat=PAINT)
    up_ = np.cross(2 * x, 2 * w)
    up_ = up_ / np.linalg.norm(up_) * 0.004
    quad(m, [c - x * 0.94 - w * 0.9 + up_, c + x * 0.94 - w * 0.9 + up_, c + x * 0.94 + w * 0.9 + up_, c - x * 0.94 + w * 0.9 + up_], color=(206, 196, 170), mat=PAINT)
    quad(m, [c - x * 0.88 - w * 0.1 + up_ * 2, c + x * 0.1 - w * 0.1 + up_ * 2, c + x * 0.1 + w * 0.8 + up_ * 2, c - x * 0.88 + w * 0.8 + up_ * 2], color=(112, 104, 90), mat=PAINT)
    for k in range(5):
        h = 0.62 - 0.26 * k
        quad(m, [c + x * 0.2 + w * (h - 0.06) + up_ * 2, c + x * (0.86 - 0.1 * (k % 2)) + w * (h - 0.06) + up_ * 2, c + x * (0.86 - 0.1 * (k % 2)) + w * h + up_ * 2, c + x * 0.2 + w * h + up_ * 2], color=(74, 68, 60), mat=PAINT)
    place(b, m, e, n, y, turn, site)


def overlook(b, f, site):
    """Round terrace at the end of Union Avenue."""
    (e0, n0), R = RIM
    y = LEVEL - NAVD
    arc = lambda r, a0=258.0, a1=346.0, n=22: [(e0 + r * np.sin(np.radians(a)), n0 + r * np.cos(np.radians(a))) for a in np.linspace(a0, a1, n)]
    a0, a1 = 240.0, 346.0
    ring = arc(R, a0, a1) + [(338.2, -105.4), (331.8, -120.6)]
    b.prism(shapely.Polygon(site.ring(ring)).buffer(-0.02), y - 0.3 - site.y, y - site.y, color=(150, 146, 138), mat=CONCRETE)
    foot = float(np.median(ground(arc(R + 1.2, a0 + 10, a1 - 10))))
    for p, q in zip(arc(R, a0, a1), arc(R, a0, a1)[1:]):
        m = np.add(p, q) / 2 - (e0, n0)
        masonry(b, site, p, q, foot, (y, y), (m[0], 0, -m[1]))
    # Steel door of the store under the terrace
    p = np.array([e0 + R * np.sin(np.radians(253)), n0 + R * np.cos(np.radians(253))])
    x, h, z = site.p(*p, foot)
    b.box((x, h + 1.05, z), (0.12, 2.15, 1.0), yaw=np.radians(253 - 90), color=(84, 88, 90), mat=PAINT)
    # Bands in the floor that run out from the middle, as the joints of the terrace do
    for a in np.arange(250, 345, 11.875):
        d = np.array([np.sin(np.radians(a)), np.cos(np.radians(a))])
        s = np.array([d[1], -d[0]]) * 0.09
        p, q = np.array([e0, n0]) + d * 4.3, np.array([e0, n0]) + d * (R - 0.6)
        quad(b, [site.p(*(p + s), y + 0.006), site.p(*(q + s), y + 0.006), site.p(*(q - s), y + 0.006), site.p(*(p - s), y + 0.006)][::-1], color=(120, 112, 100), mat=CONCRETE)
    # Low parapet with the rail on it
    out, inn = arc(R, a0, a1), arc(R - 0.34, a0, a1)
    for i in range(len(out) - 1):
        o0, o1, i0, i1 = out[i], out[i + 1], inn[i], inn[i + 1]
        quad(b, [site.p(*o0, y), site.p(*o1, y), site.p(*o1, y + 0.42), site.p(*o0, y + 0.42)][::-1], color=ASHLAR, mat=STONE, uv=[(3 + i, 5), (3 + i, 5.8), (2 + i, 5.8), (2 + i, 5)])
        quad(b, [site.p(*i0, y), site.p(*i1, y), site.p(*i1, y + 0.42), site.p(*i0, y + 0.42)], color=ASHLAR, mat=STONE)
        quad(b, [site.p(*o0, y + 0.42), site.p(*o1, y + 0.42), site.p(*i1, y + 0.42), site.p(*i0, y + 0.42)][::-1], color=ASHLAR_CAP, mat=STONE)
    iron(b, f, site, arc(R - 0.17, a0, a1, 14), np.full(14, y + 0.42), 0.68)
    # Curved bench with a planted bed behind it, boards across
    seat = arc(5.6, 262, 338, 15)
    for (p, q) in zip(seat, seat[1:]):
        p, q = np.array(p), np.array(q)
        c = (p + q) / 2
        d = q - p
        head = np.arctan2(d[0], d[1])
        x, h, z = site.p(*c, y)
        b.box((x, h + 0.2, z), (0.46, 0.40, np.linalg.norm(d) + 0.04), yaw=head, color=(188, 180, 164), mat=CONCRETE)
        for k in range(5):
            o = np.array([np.sin(head), np.cos(head)]) * np.linalg.norm(d) * ((k + 0.5) / 5 - 0.5)
            x, h, z = site.p(*(c + o), y)
            f.box((x, h + 0.43, z), (0.52, 0.045, 0.115), yaw=head, color=np.array(BOARD) * (0.92 + 0.05 * (k % 3)), mat=PAINT)
        x, h, z = site.p(*c, y)
        b.box((x, h + 0.05, z), (0.3, 0.03, np.linalg.norm(d)), yaw=head, color=(255, 206, 150), mat=LAMP, light=0.5, prog=WITH_LAMPS)
    bed = arc(5.2, 262, 338, 12) + arc(3.6, 264, 336, 10)[::-1]
    slab(b, site.ring(bed), y - 0.1 - site.y, y + 0.30 - site.y, color=(84, 66, 50), mat=MATTE)
    for a, turn in ((272, 272), (292, 292), (330, 330)):
        p = (e0 + (R - 1.0) * np.sin(np.radians(a)), n0 + (R - 1.0) * np.cos(np.radians(a)))
        panel(b, site, *p, y, turn)


def rings(f, site, count=112):
    """Iron mooring rings in their old rows on the bank; the steamers are gone, the rings are still there."""
    rng = np.random.default_rng(1859)
    line = shapely.LineString([(371.0, 0.0), (334.0, -112.0), (297.0, -189.0), (243.0, -292.0), (216.0, -345.0)])
    done = 0
    k = 0
    while done < count and k < 900:
        k += 1
        s = rng.uniform(0.02, 0.98) * line.length
        a, c = np.array(line.interpolate(s).coords[0]), np.array(line.interpolate(s + 0.5).coords[0])
        d = (c - a) / 0.5
        out = np.array([d[1], -d[0]])
        p = a + out * (rng.choice([15.0, 24.0, 33.0, 42.0]) + rng.normal(0, 0.8))
        y = ground(p)
        if not 2.6 < y < 13.2 or np.hypot(*(p - (334, -112))) < 13:
            continue
        gx, gn = ground(p + (0.7, 0)) - ground(p - (0.7, 0)), ground(p + (0, 0.7)) - ground(p - (0, 0.7))
        up_ = np.array([-gx / 1.4, 1.0, gn / 1.4])
        up_ /= np.linalg.norm(up_)
        t = np.cross(up_, [np.cos(k), 0, np.sin(k)])
        t /= np.linalg.norm(t)
        w = np.cross(t, up_)
        c = np.array(site.p(*p, y)) + up_ * 0.03
        kw = dict(color=np.array(IRON) * rng.uniform(0.8, 1.2), mat=PAINT)
        # Ring lying on the stones, held by an eye in a stone of its own
        r, th = 0.17, 0.021
        q = [c + (t * np.cos(a) + w * np.sin(a)) * r + t * r + up_ * 0.05 * (1 + np.cos(a)) * (k % 2) for a in np.linspace(0, 2 * np.pi, 13)]
        f.tube(q, th, sides=5, caps=False, **kw)
        f.tube([c - up_ * 0.05 - t * 0.03, c + up_ * 0.05, c + up_ * 0.05 + t * 0.05, c - up_ * 0.05 + t * 0.07], 0.02, sides=5, **kw)
        v = [c + (t * x + w * z) * 0.24 - up_ * 0.012 for x, z in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        n = np.cross(v[1] - v[0], v[2] - v[0])
        quad(f, v if np.dot(n, up_) > 0 else v[::-1], color=(122, 114, 102), mat=STONE)
        done += 1


def path_lights(b, site):
    """Low lamps along the walk above the stones. The design of the restoration shows them; their number is a guess."""
    for name in ("quay walk north", "quay walk"):
        line = next(s["line"] for s in shape.plan() if s["name"] == name)
        for e, n, head in along(line, 13.0, offset=-1.55):
            if np.hypot(e - RIM[0][0], n - RIM[0][1]) < RIM[1] + 0.8:
                continue
            m = MeshBuilder("low lamp")
            m.box((0, 0.45, 0), (0.13, 0.9, 0.13), color=(48, 52, 52), mat=PAINT)
            m.box((0, 0.84, 0), (0.15, 0.10, 0.15), skip=("+y", "-y"), color=(255, 208, 150), mat=LAMP, light=2.4, prog=WITH_LAMPS)
            m.box((0, 0.93, 0), (0.17, 0.05, 0.17), color=(48, 52, 52), mat=PAINT)
            stand(b, m, site, e, n, head)


def build(site):
    b, f = MeshBuilder("cobbles"), MeshBuilder("cobbles-fine")
    for k, (line, _) in enumerate(quay_walls.WALLS):
        street_wall(b, f, site, line, functools.partial(quay_walls.levels, k))
    ramps(b, f, site)
    overlook(b, f, site)
    for top, foot, y in FLIGHTS:
        new = y > 16.5  # the pair at the overlook
        flight(b, f, site, top, foot, 2.5, y, rest=1.6 if new else 0.0, stone=new)
    # Landing between the two arms of the southern stair
    d, w = np.array([-0.471, -0.882]), np.array([-0.882, 0.471])
    m = np.array(STAIR)
    h = STAIR_TOP - NAVD
    slab(b, site.ring([m - d * 1.45 - w * 3.3, m + d * 1.45 - w * 3.3, m + d * 1.45 + w * 1.35, m - d * 1.45 + w * 1.35]), h - 4.6 - site.y, h - site.y, color=STRIP, mat=CONCRETE)
    iron(b, f, site, [m - d * 1.4 + w * 1.3, m + d * 1.4 + w * 1.3], [h, h])
    rings(f, site)
    path_lights(b, site)
    return b, f
