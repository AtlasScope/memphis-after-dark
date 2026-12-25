"""Metal Museum bluff and Chickasaw Heritage Park, at the state of Christmas 2026: the museum has moved, its old campus waits.

The mounds are ground and stay as they are: a sacred place gets nothing of ours. Outlines from OpenStreetMap, moved to the
lidar; heights from the lidar of 2017; walls, windows and colours from photographs.
"""
import json

from .kit import *
from .play import stand

WHITE = (206, 204, 196)
BRICK_RED = (118, 72, 56)
SAGE, TEAL, PALE_GREEN = (110, 132, 116), (80, 106, 117), (126, 136, 130)  # roofs of the smithy, the foundry and the house
IRON_GREEN = (30, 78, 72)
SHINGLE = (106, 92, 78)
LAWN = 86.3

MANOR = [(-1315.1, -2358.3), (-1329.3, -2358.2), (-1329.3, -2360.3), (-1332.1, -2360.3), (-1332.1, -2370.1), (-1329.6, -2370.1), (-1329.6, -2376.4), (-1315.3, -2376.5)]
SMITHY = [(-1373.2, -2352.1), (-1363.2, -2352.3), (-1363.1, -2339.4), (-1373.0, -2339.0)]
FOUNDRY = [(-1360.5, -2353.0), (-1340.4, -2353.6), (-1340.2, -2340.5), (-1360.4, -2339.7)]
FOUNDRY_EAST = [(-1340.4, -2344.8), (-1334.1, -2344.9), (-1334.0, -2340.3), (-1340.2, -2340.5)]
LINK = [(-1363.2, -2343.3), (-1360.4, -2343.3), (-1360.4, -2339.7), (-1363.1, -2339.4)]
OLD = [
    ([(-1367.9, -2422.5), (-1354.8, -2422.7), (-1354.7, -2415.6), (-1352.6, -2415.6), (-1352.4, -2405.5), (-1354.2, -2405.4), (-1354.1, -2398.5), (-1367.5, -2398.3)], 6.8, 3.5),
    ([(-1375.9, -2422.2), (-1375.6, -2410.8), (-1376.9, -2410.7), (-1376.9, -2407.8), (-1392.7, -2407.4), (-1392.7, -2410.3), (-1394.4, -2410.3), (-1394.7, -2421.8)], 6.1, 3.0),
]
SHED = [(-1398.1, -2370.0), (-1412.8, -2366.5), (-1420.2, -2396.3), (-1405.4, -2399.9)]
GAZEBO = (-1404.6, -2362.4)


def rect(ring):
    """Smallest upright rectangle round a plan."""
    r = np.asarray(ring, float)
    (a, b_), (c, d) = r.min(0), r.max(0)
    return [(a, b_), (c, b_), (c, d), (a, d)]


def house(b, f, site):
    """White house of the former Marine Hospital's staff: pilasters, twin windows, pediment with a fan light."""
    y = LAWN - NAVD - site.y
    r = site.ring(MANOR)
    b.ground = y
    sash = b.glazing(bay=2.4, storey=3.75, w=1.05, h=2.35, recess=0.16, mull=(1, 1), bar=0.05, frame=(214, 214, 208), blinds=0.5, use=CIVIC, level=0.0, seed=0.21)
    twin = b.glazing(bay=2.95, storey=3.75, w=2.05, h=2.45, recess=0.16, mull=(3, 1), bar=0.05, frame=(214, 214, 208), blinds=0.4, use=CIVIC, level=0.0, seed=0.4)
    q = ccw(r)
    west = [i for i in range(len(q)) if abs(q[i][0] - q[(i + 1) % len(q)][0]) < 0.4 and q[i][0] < min(p[0] for p in q) + 0.4]
    walls(b, r, y - 1.5, y + 0.75, color=np.array(WHITE) * 0.9, mat=CONCRETE)
    walls(b, r, y + 0.75, y + 8.25, part=sash, parts={i: twin for i in west}, margin=0.5, color=WHITE, mat=BRICK)
    band(b, r, y + 0.70, 0.14, 0.08, color=WHITE, mat=PAINT)
    band(b, r, y + 7.95, 0.42, 0.10, color=WHITE, mat=PAINT)
    band(b, r, y + 8.30, 0.16, 0.42, color=WHITE, mat=PAINT)
    body = site.ring([(-1329.6, -2376.4), (-1315.2, -2376.4), (-1315.2, -2358.2), (-1329.6, -2358.2)])
    hip(b, body, y + 8.42, 1.9, over=0.45, color=PALE_GREEN, mat=CORRUGATED)
    x0, x1 = -1332.1, -1323.5
    s, n = -2370.1, -2360.3
    front = site.ring([(x0, s), (x1, s), (x1, n), (x0, n)])
    gable(b, front, y + 8.42, 2.1, over=0.42, thick=0.16, wall=WHITE, color=PALE_GREEN, mat=CORRUGATED)
    # Fan light, pilasters, door and steps on the west front
    cx = site.ring([(x0 - 0.03, (s + n) / 2)])[0]
    t = np.linspace(0, np.pi, 11)
    pts = np.array([(cx[0], y + 9.0 + 0.55 * np.sin(a), -(cx[1] + 0.85 * np.cos(a))) for a in t])
    m = pts.mean(0)
    for a, c in zip(pts, pts[1:]):
        n_ = np.cross(a - m, c - m)
        quad(b, (m, a, c) if n_[0] < 0 else (m, c, a), color=(30, 34, 38), mat=GLASS)
    for k in range(1, 6):
        a = k * np.pi / 6
        f.beam((cx[0] - 0.02, y + 9.0, -cx[1]), (cx[0] - 0.02, y + 9.0 + 0.55 * np.sin(a), -(cx[1] + 0.85 * np.cos(a))), 0.03, 0.03, color=WHITE, mat=PAINT)
    for k in range(4):
        e, nn = x0 - 0.10, n - 0.35 - k * (n - s - 0.7) / 3
        p = site.ring([(e, nn)])[0]
        b.box((p[0], y + 4.4, -p[1]), (0.22, 7.4, 0.62), skip=("-y", "+y"), color=np.array(WHITE) * 1.03, mat=PAINT)
        b.box((p[0] - 0.03, y + 7.85, -p[1]), (0.34, 0.26, 0.78), color=np.array(WHITE) * 1.03, mat=PAINT)
    p = site.ring([(x0 - 0.04, (s + n) / 2)])[0]
    b.box((p[0], y + 2.05, -p[1]), (0.10, 2.5, 1.7), color=(196, 196, 190), mat=PAINT)
    for o in (-0.42, 0.42):
        b.box((p[0] - 0.05, y + 2.05, -p[1] + o), (0.05, 1.5, 0.58), color=(34, 38, 42), mat=GLASS)
    for k in range(4):
        b.box((p[0] - 0.55 - 0.34 * (3 - k), y + 0.09 + 0.19 * k - 0.4, -p[1]), (1.1 if k == 3 else 0.36, 0.19 + 0.8, 3.2), color=(172, 166, 152), mat=CONCRETE)
    # Porch of two storeys at the south end
    e0, e1, n0, n1 = -1328.6, -1316.0, -2379.6, -2376.5
    for h in (0.55, 4.45, 8.1):
        slab(b, site.ring([(e0, n0), (e1, n0), (e1, n1), (e0, n1)]), y + h - 0.16, y + h, bottom=True, color=WHITE, mat=PAINT, ao=0.8)
    for e in np.linspace(e0 + 0.15, e1 - 0.15, 5):
        p = site.ring([(e, n0 + 0.15)])[0]
        b.box((p[0], y + 4.0, -p[1]), (0.24, 8.2, 0.24), skip=("-y", "+y"), color=WHITE, mat=PAINT)
    for h in (0.55, 4.45):
        railing(f, [(*site.ring([(e, n0 + 0.1)])[0], y + h) for e in np.linspace(e0, e1, 5)], h=0.95, color=(60, 74, 80))
    # Two chimneys
    for e, nn in ((-1318.4, -2362.0), (-1318.4, -2372.6)):
        p = site.ring([(e, nn)])[0]
        b.box((p[0], y + 10.2, -p[1]), (0.7, 2.6, 1.1), color=WHITE, mat=BRICK)


def workshops(b, f, site):
    """Smithy with its sage green roof and ridge vent, and the long foundry beside it under blue-green metal."""
    y = LAWN - NAVD - site.y
    b.ground = y
    win = b.glazing(bay=3.2, storey=3.2, w=1.15, h=1.25, lift=0.35, recess=0.12, mull=(1, 1), frame=(70, 78, 74), use=WAREHOUSE, level=0.0, blinds=0.1)
    kw = dict(color=BRICK_RED, mat=BRICK)
    r = site.ring(SMITHY)
    walls(b, r, y - 1.0, y + 2.95, part=win, margin=0.4, **kw)
    e = [(-1373.2, -2352.2), (-1363.1, -2352.2), (-1363.1, -2339.1), (-1373.2, -2339.1)]
    gable(b, site.ring(e), y + 2.95, 1.55, over=0.6, thick=0.12, wall=(BRICK_RED, BRICK), color=SAGE, mat=CORRUGATED)
    c = site.ring([(-1368.2, -2345.7)])[0]
    b.box((c[0], y + 4.85, -c[1]), (3.6, 0.55, 1.3), color=(42, 58, 48), mat=CORRUGATED)
    for s in (-1, 1):
        b.beam((c[0] - 2.0, y + 5.25, -c[1] + s * 0.42), (c[0] + 2.0, y + 5.25, -c[1] + s * 0.42), 1.0, 0.06, up=(0, 1, s * -0.45), caps=True, color=SAGE, mat=CORRUGATED)
    # Doors towards the path
    d = site.ring([(-1373.24, -2345.7)])[0]
    b.box((d[0], y + 1.25, -d[1]), (0.10, 2.5, 2.6), color=(74, 78, 74), mat=PAINT)
    for o in (-0.62, 0.62):
        b.box((d[0] - 0.06, y + 1.5, -d[1] + o), (0.04, 1.5, 0.9), color=(30, 34, 36), mat=GLASS)
    slab(b, site.ring(LINK), y, y + 3.55, color=np.array(BRICK_RED) * 0.9, mat=BRICK)
    r = site.ring(FOUNDRY)
    walls(b, r, y - 1.0, y + 3.5, part=win, margin=0.6, **kw)
    gable(b, site.ring([(-1360.5, -2353.4), (-1340.2, -2353.4), (-1340.2, -2340.0), (-1360.5, -2340.0)]), y + 3.5, 1.35, over=0.5, thick=0.12, wall=(BRICK_RED, BRICK), color=TEAL, mat=CORRUGATED)
    r = site.ring(FOUNDRY_EAST)
    walls(b, r, y - 1.0, y + 3.2, part=win, margin=0.5, **kw)
    slab(b, grow(r, 0.3), y + 3.2, y + 3.36, bottom=True, color=TEAL, mat=CORRUGATED)
    for e, n, h in ((-1357.6, -2345.2, 3.4), (-1352.0, -2346.0, 1.5), (-1346.0, -2347.6, 1.3), (-1342.0, -2343.0, 1.6), (-1366.0, -2343.0, 1.2)):
        p = site.ring([(e, n)])[0]
        b.tube([(p[0], y + 3.8, -p[1]), (p[0], y + 4.8 + h, -p[1])], 0.13, sides=8, color=(116, 112, 106), mat=METAL)
        b.lathe([(0.13, 0), (0.24, 0.05), (0.0, 0.2)], center=(p[0], y + 4.85 + h, -p[1]), sides=8, color=(96, 92, 88), mat=METAL)


def old_houses(b, site):
    for k, (ring, eave, rise) in enumerate(OLD):
        y = ground(np.mean(ring, 0)) - site.y
        b.ground = y
        win = b.glazing(bay=2.7, storey=3.1, w=1.0, h=1.85, recess=0.14, mull=(0, 1), frame=(204, 200, 190), use=HOUSE, blinds=0.6, level=0.0, seed=0.3 + 0.2 * k)
        r = site.ring(ring)
        walls(b, r, y - 1.2, y + eave, part=win, margin=0.6, color=(112, 66, 54) if k else (124, 74, 58), mat=BRICK)
        band(b, r, y + eave - 0.25, 0.25, 0.3, color=(196, 190, 178), mat=PAINT)
        hip(b, rect(r), y + eave, rise, over=0.5, color=(98, 100, 104), mat=MATTE)


def gazebo(b, f, site):
    """Iron pavilion at the edge of the bluff with a shingle roof in two tiers and a golden ball."""
    y = ground(GAZEBO) + 0.45
    m, h = MeshBuilder("gazebo"), MeshBuilder("gazebo-fine")
    n = 8
    ang = [np.pi / 8 + k * np.pi / 4 for k in range(n)]
    ring = lambda r, yy: [np.array([r * np.cos(a), yy, r * np.sin(a)]) for a in ang]
    m.lathe([(3.45, -0.6), (3.45, 0.0), (0.0, 0.0)], sides=8, color=(150, 142, 128), mat=CONCRETE)
    iron = dict(color=IRON_GREEN, mat=PAINT)
    for p in ring(3.05, 0):
        m.tube([p, p + [0, 2.75, 0]], [0.085, 0.07], sides=8, caps=False, **iron)
        m.lathe([(0.13, 0), (0.13, 0.25), (0.085, 0.32)], center=tuple(p), sides=8, **iron)
    lo, hi = ring(4.05, 2.55), ring(1.05, 3.85)
    lo2, hi2 = ring(1.55, 4.20), ring(0.12, 4.85)
    for a, c, e, g in ((lo, hi, 0.0, 0), (lo2, hi2, 0.0, 1)):
        for k in range(n):
            j = (k + 1) % n
            q = [a[j], a[k], c[k], c[j]]
            nrm = np.cross(q[1] - q[0], q[2] - q[0])
            q = q if nrm[1] > 0 else q[::-1]
            quad(m, q, uv=[(0, 0), (3, 0), (2, 3), (1, 3)], color=np.array(SHINGLE) * (0.94 + 0.08 * (k % 2)), mat=WOOD)
            quad(m, q[::-1], color=(84, 70, 56), mat=MATTE, ao=0.5)
            m.beam(a[k] - [0, 0.05, 0], a[j] - [0, 0.05, 0], 0.06, 0.16, color=(92, 78, 64), mat=PAINT)
    for k in range(n):
        m.beam(ring(1.0, 3.8)[k], ring(1.0, 4.3)[k], 0.09, 0.09, up=(1, 0, 0), color=(92, 78, 64), mat=PAINT)
    m.lathe([(0.10, 4.8), (0.05, 5.1), (0.0, 5.1)], sides=6, **iron)
    m.lathe([(0.0, 5.05), (0.11, 5.12), (0.14, 5.22), (0.11, 5.32), (0.0, 5.38)], sides=10, color=(196, 148, 48), mat=METAL)
    for k in range(n):
        a, c = ring(3.05, 0)[k], ring(3.05, 0)[(k + 1) % n]
        # Arched lattice below the eaves on every side, balustrade on all but the entrance
        for t0, t1 in ((0.0, 0.34), (1.0, 0.66)):
            p, q = a * (1 - t0) + c * t0, a * (1 - t1) + c * t1
            quad(m, [p + [0, 2.6, 0], p + [0, 1.75, 0], q + [0, 2.42, 0], q + [0, 2.6, 0]], both=True, uv=[(0, 1), (0, 0), (1, 1), (1, 1.2)], color=IRON_GREEN, mat=LATTICE)
        m.beam(a + [0, 2.62, 0], c + [0, 2.62, 0], 0.07, 0.10, **iron)
        if k != 1:
            railing(h, [(a[0], -a[2], 0.0), (c[0], -c[2], 0.0)], h=0.98, post=2.4, step=0.10, color=IRON_GREEN)
            m.beam(a + [0, 0.98, 0], c + [0, 0.98, 0], 0.06, 0.06, **iron)
    place(b, m, *GAZEBO, y, 0, site)
    place(f, h, *GAZEBO, y, 0, site)


def shed(b, site):
    """Open metal roof along the edge of the bluff, for large work."""
    y = LAWN - NAVD - site.y
    r = site.ring(SHED)
    f_ = lambda s, t: np.array(r[0]) * (1 - s) * (1 - t) + np.array(r[1]) * s * (1 - t) + np.array(r[2]) * s * t + np.array(r[3]) * (1 - s) * t
    steel = dict(color=(132, 140, 146), mat=PAINT)
    gable(b, [f_(0, 1), f_(0, 0), f_(1, 0), f_(1, 1)], y + 4.3, 1.1, over=0.4, thick=0.1, color=(116, 134, 146), mat=CORRUGATED)
    for t in np.linspace(0.02, 0.98, 6):
        for s in (0.02, 0.98):
            p = f_(s, t)
            b.beam((p[0], y - 0.3, -p[1]), (p[0], y + 4.35, -p[1]), 0.22, 0.22, up=(1, 0, 0), **steel)
        a, c, m = f_(0.02, t), f_(0.98, t), f_(0.5, t)
        b.beam((a[0], y + 4.3, -a[1]), (m[0], y + 5.3, -m[1]), 0.16, 0.26, **steel)
        b.beam((c[0], y + 4.3, -c[1]), (m[0], y + 5.3, -m[1]), 0.16, 0.26, **steel)


def grounds(b, f, site):
    """Garden: pond with a brick rim, the split iron sphere, and the paved court of the Chickasaw park."""
    rows = json.loads((Path(shape.__file__).parent / "plan.json").read_text())
    loop = next(r for r in rows if r["name"] == "museum loop")["rings"][0]
    bed = shapely.Polygon(loop[1]).buffer(-0.12)
    y = float(np.median(ground(np.array(loop[1]))))
    move = lambda g: shapely.affinity.translate(g, -site.e, -site.n)
    rim = bed.difference(bed.buffer(-0.36))
    b.prism(move(rim), y - 0.3 - site.y, y + 0.36 - site.y, color=(120, 70, 54), mat=BRICK)
    # The point of the drop is a basin, the round end a planted bed
    c = bed.centroid
    south = shapely.intersection(bed.buffer(-0.36), shapely.box(c.x - 9, c.y - 12, c.x + 9, c.y - 1.8))
    north = shapely.difference(bed.buffer(-0.36), south.buffer(0.3))
    b.prism(move(south.difference(south.buffer(-0.22))), y - 0.3 - site.y, y + 0.30 - site.y, color=(132, 82, 64), mat=BRICK)
    b.prism(move(south.buffer(-0.22)), y - 0.3 - site.y, y + 0.14 - site.y, color=(40, 48, 44), mat=POOL)
    b.prism(move(north), y - 0.3 - site.y, y + 0.20 - site.y, color=(70, 58, 44), mat=MATTE)
    rng = np.random.default_rng(1979)
    for k in range(46):
        q = np.array([rng.uniform(*north.bounds[0::2]), rng.uniform(*north.bounds[1::2])])
        if not north.buffer(-0.3).contains(shapely.Point(q)):
            continue
        r, h = rng.uniform(0.35, 0.7), rng.uniform(0.35, 0.8)
        way = rng.normal(size=(int(150 * r * r) + 14, 3))
        way = np.abs(way / np.linalg.norm(way, axis=1, keepdims=True)) * np.where(rng.random((len(way), 3)) < 0.5, -1, 1) * (1, 0, 1) + np.abs(way) * (0, 0.6, 0)
        sprigs(f, np.array(site.p(*q, y + 0.2)) + way * (r, h, r), way + (0, 0.2, 0), 0.24, [(58, 72, 42), (74, 82, 50), (96, 80, 56)], 1900 + k)
    m = MeshBuilder("sphere")
    n, k = 18, 11
    for half in (-1, 1):
        g = []
        for i in range(k):
            th = np.pi * i / (k - 1)
            g.append([(0.95 * np.sin(th) * np.cos(a) * half + 0.10 * half, 1.05 + 0.95 * np.cos(th), 0.95 * np.sin(th) * np.sin(a)) for a in np.linspace(-np.pi / 2, np.pi / 2, n // 2 + 1)])
        for flip in (False, True):
            cloth(m, np.array(g), flip=flip, color=(92, 52, 36), mat=PAINT)
    m.box((0, 0.05, 0), (1.9, 0.12, 1.3), color=(164, 158, 146), mat=CONCRETE)
    stand(b, m, site, -1370.6, -2363.4, 35)
    court = [(-1287.2, -2498.2), (-1274.5, -2498.8), (-1273.5, -2476.0), (-1286.2, -2475.5)]
    q = shapely.affinity.translate(shapely.Polygon(court), -site.e, -site.n)
    c = ground((-1280.4, -2487.2))
    b.prism(q, c - 0.5 - site.y, c + 0.05 - site.y, color=(146, 126, 108), mat=CONCRETE)
    x, h, z = site.p(-1280.6, -2486.0, c + 0.055)
    b.lathe([(1.5, 0.0), (1.2, 0.0)][::-1], center=(x, h, z), sides=28, color=(186, 182, 170), mat=CONCRETE)
    for k in range(8):
        a = k * np.pi / 4
        d, s = np.array([np.cos(a), 0, np.sin(a)]), np.array([-np.sin(a), 0, np.cos(a)]) * 0.12
        o = np.array([x, h, z])
        v = [o + d * 0.2 - s, o + d * 0.2 + s, o + d * 1.1 + s * 0.4, o + d * 1.1 - s * 0.4]
        nrm = np.cross(v[1] - v[0], v[2] - v[0])
        quad(b, v if nrm[1] > 0 else v[::-1], color=(112, 58, 48), mat=CONCRETE)


def build(site):
    b, f = MeshBuilder("heritage"), MeshBuilder("heritage-fine")
    house(b, f, site)
    workshops(b, f, site)
    old_houses(b, site)
    gazebo(b, f, site)
    shed(b, site)
    grounds(b, f, site)
    return b, f
