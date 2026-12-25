"""Civic Center Plaza: the paved mall between City Hall and the federal building, the square before City Hall down to
Adams Avenue, and its continuation across Main Street; what surrounds it is in terraces.py.

At the west end stands the fountain of 1967, dark basins behind curling walls of river stone, a memorial to the nations
that claimed the land; two rows of flags lead to it. Outlines, wall heights and the paving grid were read from lidar
(2017) and the aerial photograph of June 2025. The clock tower of the trolley station, still in the lidar, was gone by
then and is left out. The two pairs of lawns before City Hall mirror each other; in June 2025 the northern pair was
finished and half of the southern one, the rest is drawn after its mirror image. The ground jets are dry in December.
"""
import rasterio
from rasterio.windows import from_bounds
from scipy.interpolate import splev, splprep
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, maximum_filter, median_filter
from shapely.geometry import LineString

import common
from flags import britain, fly, france, hung, spain, tennessee, united_states
from kit import *
from terraces import GRASS, boxes, court, drape, edges, grasses, lanes, steps

PAVER, BAND = (145, 126, 119), (168, 160, 153)
GRANITE, KERB = (104, 96, 92), (150, 142, 134)
PALE = (188, 186, 178)
RIVER_STONE = (176, 160, 138)
LIFT = 0.10  # the paving lies this far above the surveyed ground, clear of the coarser terrain drawn below it
STEP = 3.05  # ten feet between the pale bands, twice that on the mall
HOME = SITES["plaza"]
NATIONS = [united_states, tennessee, france, spain, britain]
MIRROR = -115.0  # sum of the v of two points that mirror each other across the walk to City Hall's door
# Paths between the northern lawns, which the southern ones repeat: a pale square where they meet, concrete from there to
# Main Street, brick between pale borders to a pad and a patch of brick beside City Hall.
SQUARE = box(-33.1, -35.0, -26.0, -28.1)
CORNER = Polygon([(-29.4, -28.1), (-26.0, -28.1), (-26.0, -30.6), (-18.1, -23.0), (-15.0, -23.0), (-15.0, -17.2), (-20.8, -17.2), (-20.8, -18.9)])
PATCH = box(-44.5, -46.5, -38.5, -40.7)
PAD = box(-41.3, -43.2, -36.9, -38.8).difference(PATCH)
PATH = Polygon([(-33.1, -32.9), (-39.4, -39.2), (-37.9, -43.0), (-30.1, -35.0), (-33.1, -35.0)]).difference(shapely.union_all([PAD, PATCH]))


class Ground:
    """Heights above the plaza's own zero, in its axes: the survey itself, and the paving's own level.

    The survey smears the edges of lawns, walls and stairs over the paving beside them. There the paving takes the level
    of the open paving round about, and rises only as far as the smear, which the terrain shows, would stand above it.
    beds: what stands on the paving; beyond: what lies outside it.
    """

    CELL, U, V = 0.5, (-116.0, 96.0), (-122.0, 42.0)

    def __init__(self, beds, beyond):
        e, n = HOME["at"]
        frame = Frame(e, n, HOME.get("turn", -18.0))
        with rasterio.open(common.RAW / "ground" / "r0_1m.tif") as r:
            w = from_bounds(e - 150, n - 150, e + 150, n + 150, r.transform).round_offsets().round_lengths()
            z = median_filter(r.read(1, window=w).astype(float), 3) - HOME["base"]
            t = ~r.window_transform(w)
        u, v = np.meshgrid(np.arange(self.U[0], self.U[1], self.CELL), np.arange(self.V[0], self.V[1], self.CELL), indexing="ij")
        x = np.array(frame(0.0, 0.0), float)
        a, b = np.array(frame(1.0, 0.0), float) - x, np.array(frame(0.0, 1.0), float) - x
        c, r = t * (x[0] + a[0] * u + b[0] * v, x[1] + a[1] * u + b[1] * v)
        self.own = map_coordinates(z, [r - 0.5, c - 0.5], order=1, mode="nearest")
        hidden = shapely.contains_xy(shapely.union_all([beds.buffer(1.2), beyond]), u, v)
        level = self.own[tuple(distance_transform_edt(hidden, return_distances=False, return_indices=True))]
        for _ in range(160):
            level = np.where(hidden, gaussian_filter(level, 3.0), self.own)
        level = gaussian_filter(level, 1.6)
        covered = shapely.contains_xy(beds.buffer(-0.1), u, v)
        smear = maximum_filter(np.where(covered, 0, np.clip(self.own - level, 0, 0.3)), 3)
        smear = smear[tuple(distance_transform_edt(covered, return_distances=False, return_indices=True))]
        self.level = level + gaussian_filter(smear, 0.8)

    def at(self, z, u, v):
        return float(map_coordinates(z, [[(u - self.U[0]) / self.CELL], [(v - self.V[0]) / self.CELL]], order=1, mode="nearest")[0])

    def __call__(self, u, v):
        return self.at(self.level, u, v)

    def bare(self, u, v):
        """The survey itself, for ground that slopes."""
        return self.at(self.own, u, v)


def paving(m, land, height, u0, v0, step=STEP, wide=0.34, sheer=None):
    """Brown slabs, a metre wide, in a grid of pale bands, draped over the ground; the grid passes through (u0, v0).

    sheer: where the edge drops upright instead of sloping out into the ground, because a step or a wall begins there.
    """
    a, b, c, d = land.bounds
    lines = lambda lo, hi, o: np.arange(np.floor((lo - o) / step), np.ceil((hi - o) / step) + 1) * step + o
    us, vs = lines(a, c, u0), lines(b, d, v0)
    h = lambda u, v: height(u, v) + LIFT
    inner = step - wide
    slab, strip = inner / round(inner), 1.2
    for i, u in enumerate(us):
        for j, v in enumerate(vs):
            k = wide / 2
            for shape, color, size in ((box(u + k, v + k, u + step - k, v + step - k), PAVER, (slab, slab)), (box(u - k, v + k, u + k, v + step - k), BAND, (wide, strip)), (box(u - k, v - k, u + step - k, v + k), BAND, (strip, wide))):
                q = shape.intersection(land)
                if q.area > 0.004:
                    tone = 1.0 if color is BAND else 0.95 + 0.1 * ((i * 7 + j * 13 + i * j) % 5) / 4
                    lid(m, q, h, slabs=(shape.bounds[:2], size), color=tuple(c * tone for c in color), mat=CONCRETE)
    for g in getattr(land, "geoms", [land]):
        g = shapely.geometry.polygon.orient(g)
        for ring in [g.exterior, *g.interiors]:
            # The edge slopes down into the ground, as the paving has to lie a little higher than the street beside it.
            p = np.asarray(ring.segmentize(6.0).coords)[:-1]
            d = np.roll(p, -1, 0) - p
            o = np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)
            o = (o + np.roll(o, 1, 0)) / np.maximum(1 + np.sum(o * np.roll(o, 1, 0), 1, keepdims=True), 0.25)
            top = [up(s, h(*s)) for s in p]
            out = np.full(len(p), 0.6) if sheer is None else np.where(shapely.contains_xy(sheer, p), 0.0, 0.6)
            foot = [up(p[i] + out[i] * o[i], h(*(p[i] + 0.6 * o[i])) - 0.3) for i in range(len(p))]
            for i in range(len(p)):
                k = (i + 1) % len(p)
                m.flat([foot[i], foot[k], top[k], top[i]], [(0, 1, 2, 3)], color=BAND, mat=MATTE)


def lawn(m, ring, top, color):
    """Grass behind a low kerb with a broad flat top."""
    r = ccw(ring)
    walls(m, r, -0.4, top, color=color, mat=STONE, ao=0.85)
    cap(m, r, top, 0.5, color=color, mat=STONE)
    inner = grow(r, -0.5)
    for a, c in zip(inner, np.roll(inner, -1, 0)):
        m.wall((c[0], -c[1]), (a[0], -a[1]), top - 0.06, top, color=color, mat=STONE)
    lid(m, inner, top - 0.06, **GRASS)


def spur(m, f, path, foot, head, seed):
    """A curling wall of river stones, thick at its foot and battered. path: [(u, v, height)...]."""
    rnd = np.random.default_rng(seed)
    p = np.asarray(path, float)
    tck, _ = splprep(p.T, s=0.02, k=min(3, len(p) - 1))
    n = max(6, int(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1).sum() / 0.6))
    s = np.linspace(0, 1, n + 1)
    c, d = np.stack(splev(s, tck), 1), np.stack(splev(s, tck, der=1), 1)[:, :2]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side_ = np.stack([-d[:, 1], d[:, 0]], 1)
    taper = np.clip(np.minimum(s, 1 - s) * 5, 0.25, 1)[:, None]
    lo, hi = side_ * foot / 2 * np.maximum(taper, 0.5), side_ * head / 2 * taper
    top = c[:, 2]
    tone = lambda k, wide=0.05: tuple(np.clip(np.array(RIVER_STONE) * (1 - wide + 2 * wide * rnd.random()) + rnd.normal(0, 30 * wide, 3), 0, 255))
    for hand in (1, -1):
        rows = np.linspace(0, 1, 4)
        for i in range(n):
            for r0, r1 in zip(rows, rows[1:]):
                P = lambda k, r: up(c[k, :2] + hand * (lo[k] * (1 - r) + hi[k] * r), -0.4 + (top[k] + 0.4) * r)
                q = [P(i, r0), P(i + 1, r0), P(i + 1, r1), P(i, r1)]
                m.flat(q if hand < 0 else q[::-1], [(0, 1, 2, 3)], color=tone(i), mat=MATTE)
        for i in range(n):  # boulders that stand proud of the mortar
            for _ in range(int(2 + top[i] * 1.6)):
                k, r = i + rnd.random(), rnd.random() ** 0.8 * 0.96
                w = lambda a: np.array([np.interp(k, range(n + 1), a[:, 0]), np.interp(k, range(n + 1), a[:, 1])])
                t = np.interp(k, range(n + 1), top)
                nrm = hand * w(side_)
                at = w(c) + hand * (w(lo) * (1 - r) + w(hi) * r)
                y = -0.05 + t * r
                if y > t - 0.12:
                    continue
                a = np.linspace(0, 2 * np.pi, 5, endpoint=False) + rnd.random()
                sx, sy = 0.13 + 0.14 * rnd.random(), 0.10 + 0.10 * rnd.random()
                along = np.array([-nrm[1], nrm[0]])
                rim = [up(at + along * np.cos(b) * sx - nrm * 0.03, y + np.sin(b) * sy) for b in a]
                peak = up(at + nrm * min(sx, sy) * 0.55, y)
                pts = np.array([peak, *rim])
                N = np.array([up(nrm, 0.25), *[up(nrm * 0.45 + along * np.cos(b), np.sin(b)) for b in a]])
                N /= np.linalg.norm(N, axis=1, keepdims=True)
                tri = [(0, 1 + (j + 1) % 5, 1 + j) for j in range(5)]
                e = pts[tri[0][1]] - pts[0], pts[tri[0][2]] - pts[0]
                if np.dot(np.cross(*e), up(nrm, 0.0)) < 0:
                    tri = [(x, z, y_) for x, y_, z in tri]
                f.add(pts, N, tri, color=tone(0, 0.2), mat=MATTE)
    for i in range(n):
        a, b = c[i], c[i + 1]
        m.flat([up(a[:2] - hi[i], top[i]), up(b[:2] - hi[i + 1], top[i + 1]), up(b[:2] + hi[i + 1], top[i + 1]), up(a[:2] + hi[i], top[i])], [(0, 1, 2, 3)], color=tone(i), mat=MATTE)
    for k in (0, n):
        q = [up(c[k, :2] - lo[k], -0.4), up(c[k, :2] + lo[k], -0.4), up(c[k, :2] + hi[k], top[k]), up(c[k, :2] - hi[k], top[k])]
        m.flat(q if k else q[::-1], [(0, 1, 2, 3)], color=tone(k), mat=MATTE)


def basin(m, u0, v0, u1, v1, rim, deep=0.55):
    """Still dark water sunk in a slab."""
    for a, c in zip(ccw(rect(u0, v0, u1, v1)), np.roll(ccw(rect(u0, v0, u1, v1)), -1, 0)):
        m.wall((c[0], -c[1]), (a[0], -a[1]), rim - deep, rim, color=(92, 88, 82), mat=CONCRETE, ao=0.6)
    lid(m, rect(u0, v0, u1, v1), rim - deep + 0.25, color=(18, 24, 26), mat=POOL)


def fountain(m, f):
    round_ = lambda q, r: np.asarray(q.buffer(-r).buffer(r, quad_segs=4).exterior.coords)[:-1]
    block = round_(box(-100.2, -10.4, -93.2, 5.4), 2.2)
    big = [(-98.7, -9.0, -95.0, -6.5), (-98.7, -5.7, -95.0, -3.2), (-98.7, -2.8, -95.0, 0.3), (-98.7, 1.5, -95.0, 4.0)]
    small = [(-104.2, -9.2, -101.9, -7.0), (-104.2, -5.9, -101.9, -3.1), (-104.2, -2.3, -101.9, 0.6), (-104.2, 1.4, -101.9, 3.8)]
    kw = dict(color=PALE, mat=CONCRETE)
    walls(m, block, -0.4, 1.0, **kw)
    lid(m, block, 1.0, [rect(*b) for b in big], **kw)
    for b in big:
        basin(m, *b, 1.0)
    west = [(-106.6, -10.2), (-100.4, -10.2), (-100.4, 5.2), (-104.0, 5.2), (-107.4, 2.6), (-107.7, -1.0), (-107.2, -3.6)]
    walls(m, west, -4.6, 0.85, **kw)
    lid(m, west, 0.85, [rect(*b) for b in small], **kw)
    for b in small:
        basin(m, *b, 0.85, 0.4)
        q = grow(rect(*b), 0.22)
        walls(f, q, 0.85, 1.25, **kw)
        cap(f, q, 1.25, 0.22, **kw)
        inner = grow(q, -0.22)
        for a, c in zip(inner, np.roll(inner, -1, 0)):
            f.wall((c[0], -c[1]), (a[0], -a[1]), 0.8, 1.25, **kw)
    # The curved parapet over Front Street, and the walls that curl round the white disc.
    spur(m, f, [(-107.3, 5.2, 1.4), (-106.5, 3.4, 2.5), (-106.1, 1.4, 2.5), (-106.2, -1.0, 2.5), (-106.9, -3.2, 1.9)], 0.8, 0.5, 4)
    spur(m, f, [(-92.0, -4.0, 2.0), (-92.5, -2.5, 5.7), (-91.8, -0.5, 5.3), (-90.5, 0.8, 5.2), (-89.0, 1.8, 4.8), (-87.5, 2.6, 4.3), (-86.0, 3.3, 4.0)], 1.5, 0.75, 1)
    spur(m, f, [(-89.2, -2.0, 3.2), (-88.5, -3.5, 3.5), (-88.0, -5.0, 3.6), (-87.3, -6.0, 3.8), (-86.0, -7.0, 4.2), (-84.5, -7.7, 4.3), (-83.0, -8.5, 3.0)], 1.3, 0.7, 2)
    spur(m, f, [(-91.0, -5.0, 3.3), (-90.5, -7.0, 3.3), (-89.5, -9.0, 3.0)], 1.1, 0.7, 3)
    disc_ = np.asarray(LineString([(-87.0, -1.5), (-86.99, -1.5)]).buffer(3.4, quad_segs=6).exterior.coords)[:-1]
    white = dict(color=(224, 222, 214), mat=CONCRETE)
    walls(m, disc_, 0.0, 0.62, **white)
    lid(m, disc_, 0.62, **white)
    m.lathe([(0.75, 0.62), (0.75, 1.0), (0.45, 1.12), (0.0, 1.12)], center=up((-87.0, -1.5), 0.0), sides=12, color=(150, 96, 70), mat=METAL)


def flagpole(m, f, p, y, h, k, turn):
    """An aluminium pole on a stepped granite plinth, its flag hanging out on a light north-west air."""
    for half, top in ((1.15, 0.26), (0.62, 0.52)):
        (m if half > 1 else f).prism(box(p[0] - half, p[1] - half, p[0] + half, p[1] + half), y - 0.3, y + top, color=GRANITE, mat=STONE)
    m.tube([up(p, y + 0.5), up(p, y + h)], [0.09, 0.045], sides=6, color=(206, 208, 208), mat=METAL)
    f.lathe([(0.0, 0.0), (0.1, 0.06), (0.1, 0.16), (0.0, 0.22)], center=up(p, y + h), sides=6, color=(196, 160, 80), mat=METAL)
    fly(f, NATIONS[k](), hung(p, y + h - 0.35, 2.5, 1.55, turn, droop=0.17, phase=1.3 * k))


def bollard(m, f, p, y):
    """A granite post with a ring of light under a flat lid."""
    m.box(center=up(p, y + 0.42), size=(0.42, 1.04, 0.42), color=(154, 138, 131), mat=MATTE)
    f.lathe([(0.15, 0.94), (0.15, 1.16)], center=up(p, y), sides=8, color=(255, 214, 160), mat=LAMP, light=1.6, prog=WITH_LAMPS)
    f.lathe([(0.21, 1.16), (0.21, 1.24), (0.0, 1.27)], center=up(p, y), sides=8, color=(60, 60, 58), mat=METAL, smooth=False)


def bowl(m, f, p, y, seed):
    """A cast bowl a metre and a half wide with evergreen in it."""
    spun(m, [(0.34, 0.0), (0.36, 0.05), (0.52, 0.24), (0.68, 0.5), (0.77, 0.74)], up(p, y), color=(136, 125, 116), mat=MATTE)
    m.lathe([(0.77, 0.74), (0.81, 0.75), (0.81, 0.81), (0.70, 0.81), (0.67, 0.68), (0.0, 0.70)], center=up(p, y), sides=16, color=(136, 125, 116), mat=MATTE, smooth=False)
    bush(f, p, y + 0.64, 0.66, 0.68, seed)


def across(shape):
    """The same on the other side of the walk to City Hall."""
    return shapely.affinity.scale(shape, 1, -1, origin=(0, MIRROR / 2))


def walks(m, h, lawns):
    """The paths between the four lawns before City Hall."""
    pale, brick = dict(color=(178, 168, 154), mat=CONCRETE), dict(color=(146, 110, 100), mat=BRICK)
    inner = PATH.buffer(-0.55, join_style="mitre")
    for turn in (lambda g: g, across):
        for g, size, kw in ((SQUARE, 1.75, pale | dict(color=(186, 174, 158))), (CORNER, 1.5, pale), (PAD, 1.45, pale | dict(color=(200, 196, 190))), (PATH.difference(inner), 1.1, pale), (inner, None, brick), (PATCH, None, brick | dict(color=(158, 116, 100)))):
            g = turn(g).difference(lawns)
            drape(m, g, h, 2.0, slabs=size and (g.bounds[:2], (size, size)), **kw)
            # Edges below the surface, so that no gap opens where two pavings meet.
            for q in getattr(g, "geoms", [g]):
                hem(m, np.asarray(shapely.geometry.polygon.orient(q).exterior.segmentize(2.0).coords)[:-1], -0.3, h, **kw)


def hem(b, ring, foot, top, **kw):
    """Upright faces along a closed line, counter-clockwise from above, from `foot` up to top(u, v)."""
    for a, c in zip(ring, np.roll(ring, -1, 0)):
        b.flat([up(a, foot), up(c, foot), up(c, top(*c)), up(a, top(*a))], [(0, 1, 2, 3)], **kw)


def build(m, f):
    north = [
        ([(-43.9, -17.2), (-43.9, -39.2), (-39.4, -39.2), (-33.1, -32.9), (-33.1, -28.1), (-29.4, -28.1), (-20.8, -18.9), (-20.8, -17.2)], 0.70),
        ([(-15.6, -23.0), (-18.1, -23.0), (-26.0, -30.6), (-26.0, -35.0), (-30.1, -35.0), (-37.9, -43.0), (-37.9, -46.5), (-15.6, -46.5)], 0.74),
    ]
    beds = north + [([(u, MIRROR - v) for u, v in ring], top) for ring, top in north] + [
        ([(36.3, -36.7), (51.0, -36.7), (51.0, -22.2), (45.3, -22.2), (45.3, -25.5), (42.3, -25.5), (42.3, -28.5), (39.3, -28.5), (39.3, -31.5), (36.3, -31.5)], 0.86),
        ([(17.7, -54.8), (32.6, -54.8), (32.6, -40.6), (27.0, -40.6), (27.0, -43.5), (24.0, -43.5), (24.0, -46.5), (21.0, -46.5), (21.0, -49.5), (17.7, -49.5)], 0.95),
        ([(36.0, -54.8), (41.7, -54.8), (41.7, -52.0), (44.7, -52.0), (44.7, -49.0), (47.8, -49.0), (47.8, -46.0), (51.0, -46.0), (51.0, -40.6), (36.0, -40.6)], 0.98),
    ]
    # The kerbs stand a little outside their surveyed line, over the slope that the metre-wide ground raster makes of them.
    beds = [(grow(ring, 0.4), top) for ring, top in beds]
    green = shapely.union_all([Polygon(b[0]).buffer(-0.1, join_style="mitre") for b in beds])
    troughs = [(-15.25, -46.5, -11.2, -23.0), (-15.25, -92.0, -11.2, -68.5)]
    troughed = shapely.union_all([green, *[box(*r) for r in troughs]])
    # Beyond the paving: the wall above Adams Avenue and Front Street, the fountain, City Hall, the sunken court, the lawn
    # and the hedge in the east, the planted strip before the county's podium.
    beyond = [(-130, -130, 100, -109.6), (-130, -130, -103.4, 50), (-109, -12, -92, 7), (-90, -94, -54.5, -20.5), (9.4, -130, 100, -66.4), (35, -130, 100, -58.4), (53.2, -70, 100, -2.4), (57.4, -10, 100, 50), (53.4, 2.2, 100, 50), (30.5, 11.4, 100, 50)]
    height = Ground(troughed, shapely.union_all([box(*r) for r in beyond]))
    h = lambda u, v: height(u, v) + LIFT
    for ring, top in beds:
        lawn(m, ring, top, GRANITE if ring[0][0] < 0 else KERB)
    for k, r in enumerate(troughs):
        grasses(m, f, r, 11 + k)
    walks(m, h, green)

    pale = box(-93.2, -9.6, -82.0, 4.6)
    paths = shapely.union_all([SQUARE, CORNER, PATCH, PAD, PATH])
    special = shapely.union_all([pale, green, paths, across(paths), *[box(*r).buffer(-0.1, join_style="mitre") for r in troughs]])
    # From the fountain round City Hall, whose ground floor stands back behind its columns, to the wall above Adams Avenue.
    inside = shapely.union_all([box(-108, -10.4, -93.2, 5.4), box(-88.0, -92.1, -56.2, -22.1)])
    mall = shapely.union_all([box(-104.5, -16.9, -5.2, 10.4), box(-105.2, -111.1, -5.2, -11.0)]).difference(shapely.union_all([inside, special]))
    paving(m, mall, height, -13.9, -10.4, 2 * STEP, sheer=box(-110, -113, -31, -10.9))
    lid(m, pale, h, color=PALE, mat=CONCRETE)
    # East of the street the square ends at a long lawn, steps and a hedge, and south of that at the sunken court.
    east = [(4.8, -59.0, 54.9, -3.8), (4.8, -3.8, 58.3, 3.1), (58.3, -3.8, 59.6, -1.1), (4.8, 3.1, 54.6, 10.6), (10.5, 10.6, 29.5, 34.5), (4.8, -67.75, 36.0, -59.0), (4.8, -90.3, 11.35, -67.75), (4.8, -111.1, 13.9, -90.3)]
    east = shapely.union_all([box(*r) for r in east]).difference(green)
    paving(m, east, height, 8.4, -19.5, sheer=shapely.union_all([box(54, -62, 62, 12), box(10.4, -92, 45, -58)]))
    boxes(m, f, LIFT)
    court(m, f, paving)
    edges(m, f)
    steps(m, f)
    lanes(m, height.bare)

    fountain(m, f)
    order = [0, 4, 2, 3, 1]  # United States, Britain, France, Spain, Tennessee
    for j, v in enumerate((1.2, -7.8)):
        for i in range(11):
            u = -78.4 + 5.55 * i
            flagpole(m, f, (u, v), h(u, v), 9.2, order[(i + j * 2) % 5], -0.75 + 0.12 * np.sin(i * 2.1 + j))
    west = [(-46.2, -20 - 7.4 * k) for k in range(4)] + [(-21.2, -20.4), (-27.0, -26.7), (-34.3, -38.6), (-39.0, -44.9)] + [(-52.0 + 9.2 * k, -48.9) for k in range(5)]
    for u, v in [*west, *[(u, MIRROR - v) for u, v in west]] + [(33.9, -39.0 - 5.2 * k) for k in range(4)] + [(34.0 - 2.1 * k, -34.4 - 2.2 * k) for k in range(0, 8, 2)]:
        bollard(m, f, (u, v), h(u, v))
    for k, (u, v) in enumerate([(-55.0, -14.2), (-55.0, -4.0), (-24.0, -13.6), (-16.4, -13.6), (-16.4, 5.4), (-49.0, 8.2), (-68.0, 8.2), (-68.0, -14.6), (12.0, 6.6), (30.0, 6.6), (49.5, 6.6), (49.5, -14.0)]):
        bowl(m, f, (u, v), h(u, v), k)
    # Flush steel plates of the ground jets, in the crossings of the bands.
    for i in range(5):
        for j in range(8):
            u, v = 8.4 + STEP * i, -19.5 + STEP * (1 - j)
            f.lathe([(0.17, 0.006), (0.07, 0.014), (0.0, 0.0)], center=up((u, v), h(u, v)), sides=10, color=(120, 122, 122), mat=METAL, smooth=False)
    square = [(-93.0, -16.0), (-49.8, -16.0), (-49.8, -111.0), (11.3, -111.0), (11.3, -60.0), (54.9, -60.0), (54.9, 9.0), (-93.0, 9.0)]
    return dict(
        places={"civicplaza": (square, 0.5), "memorial": (rect(-107.5, -10.3, -82.5, 5.4), 5.8)},
        extra=[rect(-9.0, -12.0, 11.0, 7.0)],
    )
