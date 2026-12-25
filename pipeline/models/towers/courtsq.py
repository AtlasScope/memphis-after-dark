"""Court Square: the round paved middle with the Hebe Fountain of 1876, the bandstand, and what people sit on.

Radii and heights of basin, bowls, statue, bandstand and beds come from raw lidar returns; the fountain's figures follow
the Smithsonian's inventory text and photographs of 2014, the bandstand photographs of 2023. The walks belong to the road
system, the trees to the tree system.
"""
import numpy as np
import shapely

from arch import railing, stairs
from common import RAW
from mesh_format import BRICK, CONCRETE, LAMP, LATTICE, MATTE, PAINT, POOL, STONE, WITH_LAMPS, WITH_POWER, WOOD

from .greens import hedge, shrub
from .parts import Site
from .sculpt import Clay, bather, drinker, hebe, swan, youth
from .survey import SITES

IRON, GRANITE, KERB, RUST = (52, 55, 58), (176, 168, 152), (172, 164, 148), (124, 72, 42)
RED, SLATE, SLAB = (124, 94, 84), (92, 93, 97), (184, 176, 160)   # paving after the aerial image of 2025
PINK, HEDGE = (148, 114, 105), (70, 88, 46)
WHITE, GREY, ROOF, BLACK = (232, 230, 222), (134, 140, 148), (158, 62, 58), (30, 32, 34)
STAND = (9.05, 26.1)                      # middle of the bandstand's roof
BASE = (4.35, 21.5, 13.7, 34.55)          # its platform, and where the stair cuts into it
STAIR = (7.2, 10.5, 32.3)
FLOOR, EAVES, PEAK = 0.9, 4.57, 7.15      # floor, roof edge and top over the ground at the fountain
WATER, COPING = 0.42, 0.86
BEDS = [(-12.4, 4.9, 3.3, 5.6, 0), (-12.4, -4.7, 3.3, 5.2, 0), (12.0, 4.9, 3.4, 5.8, 0), (12.0, -4.9, 3.6, 6.2, 0), (-5.6, 11.8, 6.9, 3.2, 20), (5.7, -11.7, 6.9, 3.2, 20), (-5.7, -11.7, 6.9, 3.2, -20)]
WALKS = dict(e=0, ne=42.5, n=89, nw=139, w=180, sw=221.7, s=270, se=316.7)  # directions from the fountain, degrees


def beside(walk, r, side):
    """A place r metres out along a walk and so far to the left of it, looking away from the fountain."""
    a = np.radians(WALKS[walk])
    return float(r * np.cos(a) - side * np.sin(a)), float(r * np.sin(a) + side * np.cos(a))


# Lamp posts on alternating sides of the walks. Only their look, height and spacing follow the photographs.
LAMPS = [beside(*q) for q in (("e", 17, 3), ("e", 35, -3), ("ne", 22, -3), ("ne", 38, 3), ("n", 16, 3), ("n", 39, 3), ("nw", 17, 3), ("nw", 34, -3), ("w", 17, 3), ("w", 33, -3), ("sw", 17, 3), ("sw", 33, -3), ("sw", 47, -3), ("s", 18, -3), ("s", 36, 3), ("se", 17, 3), ("se", 36, -3))]
# Benches: the bays beside the walks that the 2025 aerial image shows, and those of the photographs.
BENCHES = [("w", 21.0, 3.3), ("w", 23.4, 3.3), ("n", 32.0, 3.4), ("n", 34.4, 3.4), ("ne", 41.8, 3.4), ("ne", 44.2, 3.4), ("se", 42.8, -3.4), ("se", 45.2, -3.4), ("s", 24.5, 1.9), ("s", 26.9, 1.9), ("sw", 45.5, -3.2), ("sw", 48.3, -3.2), ("sw", 29, 3.2), ("e", 22, -3.3), ("nw", 40, -3.2)]


def terrain(key, reach=70):
    """Height of the ground over the site's own zero, from the metre raster."""
    import rasterio
    from rasterio.windows import from_bounds
    from scipy.ndimage import map_coordinates

    e, n, turn, base = SITES[key]
    a = np.radians(turn)
    with rasterio.open(RAW / "ground/r0_1m.tif") as r:
        w = from_bounds(e - reach, n - reach, e + reach, n + reach, r.transform)
        z, t = r.read(1, window=w), r.window_transform(w)

    def at(u, v):
        x, y = e + u * np.cos(a) - v * np.sin(a), n + u * np.sin(a) + v * np.cos(a)
        return float(map_coordinates(z, [[(y - t.f) / t.e - 0.5], [(x - t.c) / t.a - 0.5]], order=1, mode="nearest")[0]) - base

    return at


def ring(r, n=48, turn=0.0, c=(0, 0)):
    a = np.radians(turn) + np.linspace(0, 2 * np.pi, n, endpoint=False)
    return [(c[0] + r * np.cos(q), c[1] + r * np.sin(q)) for q in a]


def sector(r0, r1, a0, a1, n=4):
    a = np.radians(np.linspace(a0, a1, n + 1))
    return [(r0 * np.cos(q), r0 * np.sin(q)) for q in a] + [(r1 * np.cos(q), r1 * np.sin(q)) for q in a[::-1]]


def hollow(s, outer, inner):
    return s.polygon(*outer).difference(s.polygon(*inner))


def floor(b, s, shape, z, **kw):
    s.prism(b, shape, z - 0.3, z, **kw)


def paving(b, fine, s, ground):
    """Brick round the basin, then sixteen concrete panels with brick between them."""
    z = 0.07
    floor(b, s, hollow(s, ring(10.45, 64), ring(5.0, 40)), z - 0.012, color=RED, mat=BRICK)
    for r0, r1 in ((5.35, 5.6), (7.45, 7.62), (10.3, 10.45)):
        floor(b, s, hollow(s, ring(r1, 64), ring(r0, 64)), z - 0.004, color=SLATE, mat=BRICK)
    for k in range(16):
        m = 22.5 * k + 3
        floor(b, s, s.polygon(*sector(7.7, 10.2, m - 9.9, m + 9.9)), z, color=SLAB, mat=CONCRETE)
    # Terrace with tables south of the bandstand.
    patio = [(4.2, 10.6), (6.6, 9.4), (14.8, 16.6), (13.2, 18.4), (6.6, 19.2), (3.4, 18.0)]
    h = pad(b, s, patio, ground, color=PINK, mat=BRICK)
    for u, v, t in ((8.0, 13.4, 24), (5.9, 16.0, 70), (11.2, 16.4, 24)):
        table(fine, s, u, v, h(u, v), t, (228, 228, 222), white=True)


def lift(s, b, poly, shift, y0, y1, **kw):
    """An upright plate: poly in (outwards, up) from the fountain's axis, turned to the direction shift and as thick as y0..y1."""
    t = np.array([np.cos(shift), 0, -np.sin(shift)])
    side = np.array([np.sin(shift), 0, np.cos(shift)])
    o = np.array(s.at(0, 0, 0))
    ring = np.asarray(poly, float)
    at = lambda d: np.array([o + t * r + side * d + [0, h, 0] for r, h in ring])
    tri = np.array(shapely.constrained_delaunay_triangles(shapely.Polygon(ring)).geoms, dtype=object)
    index = {tuple(np.round(q, 5)): i for i, q in enumerate(ring)}
    faces = [[index[tuple(np.round(c, 5))] for c in g.exterior.coords[:3]] for g in tri]
    for d, sign in ((y0, -1), (y1, 1)):
        p = at(d)
        out = []
        for f in faces:
            n = np.cross(p[f[1]] - p[f[0]], p[f[2]] - p[f[0]])
            out.append(f if n @ side * sign > 0 else f[::-1])
        b.add(p, np.tile(side * sign, (len(p), 1)), out, uv=ring, **kw)
    p, q = at(y0), at(y1)
    middle = shapely.Polygon(ring)
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        v = np.array([p[i], p[j], q[j], q[i]])
        n = np.cross(v[1] - v[0], v[3] - v[0])
        n /= np.linalg.norm(n)
        m = (ring[i] + ring[j]) / 2
        probe = m + 1e-3 * np.array([n @ t, n[1]])
        if middle.contains(shapely.Point(probe)):
            n, v = -n, v[::-1]
        b.add(v, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=v[:, :2], **kw)


def spiral(r, h, r0, r1, turns, start, n=26):
    """Points of a scroll that winds from the radius r0 in to r1 round (r, h)."""
    a = np.linspace(0, 2 * np.pi * turns, n)
    k = r0 * (r1 / r0) ** (a / a[-1])
    return [(r + q * np.cos(start - x), h + q * np.sin(start - x)) for q, x in zip(k, a)]


def fence(fine, s, a, c, z, dark):
    """Low iron pickets with spear points and two rails."""
    p, q = np.array(s.at(*a, z)), np.array(s.at(*c, z))
    n = max(1, round(np.linalg.norm(q - p) / 0.125))
    up_ = np.array([0, 1.0, 0])
    for h in (0.1, 0.42):
        fine.beam(tuple(p + h * up_), tuple(q + h * up_), 0.03, 0.022, **dark)
    for k in range(1, n):
        x = p + (q - p) * k / n
        fine.beam(tuple(x + 0.02 * up_), tuple(x + 0.47 * up_), 0.018, 0.018, up=(1, 0, 0), **dark)
        fine.lathe([(0.009, 0.46), (0.02, 0.485), (0.0, 0.56)], center=tuple(x), sides=5, smooth=False, **dark)
    for x in (p, q):
        fine.lathe([(0.03, 0.0), (0.03, 0.5), (0.042, 0.51), (0.042, 0.53), (0.02, 0.56), (0.0, 0.62)], center=tuple(x), sides=8, **dark)


def basin(b, fine, s):
    """Ten-sided basin: iron foot, granite coping, water, and an iron fence between granite urns."""
    ten = lambda r: ring(r, 10, 18)
    stone, iron = dict(color=GRANITE, mat=STONE), dict(color=IRON, mat=PAINT)
    s.prism(b, hollow(s, ten(5.2), ten(4.4)), -0.3, 0.7, color=(120, 118, 112), mat=CONCRETE)
    s.prism(b, hollow(s, ten(5.42), ten(5.18)), -0.3, 0.16, **iron)
    s.prism(b, hollow(s, ten(5.38), ten(4.32)), 0.7, COPING, **stone)
    for r_, z0, z1 in ((5.3, 0.16, 0.2), (5.27, 0.2, 0.23), (5.27, 0.57, 0.6), (5.31, 0.6, 0.65), (5.27, 0.65, 0.68)):
        s.prism(fine, hollow(s, ten(r_), ten(5.19)), z0, z1, bottom=True, **iron)
    s.prism(b, s.polygon(*ten(4.45)), WATER - 0.02, WATER, color=(150, 172, 172), mat=POOL)
    c = ten(5.2)
    for i in range(10):
        w = s.face(c[i], c[(i + 1) % 10])
        n = w.length
        w.boxes(b, [(-0.01, n + 0.01, 0.16, 0.7, 0, 0.03)], skip="BLR", **iron)
        w.boxes(fine, [(0.12, n - 0.12, 0.27, 0.29, 0.03, 0.045), (0.12, n - 0.12, 0.5, 0.52, 0.03, 0.045)], skip="", **iron)
    c = ten(4.86)
    urns = [i for i in range(10) if i not in (2, 7)]
    for i in range(10):
        p, q = np.array(c[i]), np.array(c[(i + 1) % 10])
        t = (q - p) / np.linalg.norm(q - p)
        fence(fine, s, p + t * (0.2 if i in urns else 0), q - t * (0.2 if (i + 1) % 10 in urns else 0.0), COPING, dict(color=BLACK, mat=PAINT))
        if i in urns:
            x = s.at(*(p * 1.04), 0)
            b.box((x[0], s.y(COPING - 0.08), x[2]), (0.62, 0.2, 0.38), yaw=s.heading + np.radians(90 - 18 - 36 * i), **stone)
            b.lathe([(0.13, 0.02), (0.14, 0.05), (0.085, 0.09), (0.09, 0.13), (0.125, 0.3), (0.15, 0.42), (0.153, 0.48), (0.13, 0.54), (0.1, 0.57), (0.125, 0.59), (0.125, 0.61), (0.1, 0.65), (0.03, 0.69), (0.03, 0.71), (0.0, 0.73)], center=s.at(*p, COPING), sides=16, **stone)


def shell(b, center, profile, waves, depth, sides, **kw):
    """Turned shape whose edge is scalloped: depth is the share of the radius, one number per ring of the profile."""
    q = np.linspace(0, 2 * np.pi, sides + 1)
    pr = np.asarray(profile, float)
    wave = np.abs(np.sin(waves * q / 2)) - 0.6
    r = pr[:, :1] * (1 + np.asarray(depth, float)[:, None] * wave[None])
    p = np.stack([r * np.cos(q), np.broadcast_to(pr[:, 1:], r.shape), r * np.sin(q)], -1)
    du, dv = np.gradient(p, axis=1), np.gradient(p, axis=0)
    du[:, 0] = du[:, -1] = (p[:, 1] - p[:, -2]) / 2
    n = np.cross(dv, du)
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    i = np.arange(len(p) - 1)[:, None] * (sides + 1) + np.arange(sides)[None]
    tri = np.concatenate([np.stack([i, i + sides + 1, i + sides + 2], -1).reshape(-1, 3), np.stack([i, i + sides + 2, i + 1], -1).reshape(-1, 3)])
    b.add(p.reshape(-1, 3) + np.asarray(center, float), n.reshape(-1, 3), tri, uv=np.stack([np.broadcast_to(q, r.shape) * pr[:, :1], np.broadcast_to(pr[:, 1:], r.shape)], -1).reshape(-1, 2), **kw)


def pedestal(b, fine, s, iron):
    """Eight-sided block between the water and the figures: four panels with rosettes, four scrolled brackets, a round frieze."""
    o = s.at(0, 0, 0)
    for a, w, d in ((0, 2.95, 0.8), (0, 0.8, 2.95), (45, 1.6, 1.6)):  # rust-stained footing in the water
        b.box((o[0], s.y(0.36), o[2]), (w, 0.74, d), yaw=s.heading + np.radians(45 + a), color=RUST, mat=STONE)
    body = lambda k: [(0.56 * k, -0.33 * k), (0.56 * k, 0.33 * k), (0.33 * k, 0.56 * k), (-0.33 * k, 0.56 * k), (-0.56 * k, 0.33 * k), (-0.56 * k, -0.33 * k), (-0.33 * k, -0.56 * k), (0.33 * k, -0.56 * k)]
    for k, z0, z1 in ((1.2, 0.72, 0.8), (1.12, 0.8, 0.87), (1.0, 0.87, 1.36), (1.1, 1.36, 1.4), (1.18, 1.4, 1.44)):
        s.prism(b, body(k), z0, z1, **iron)
    b.lathe([(0.66, 1.44), (0.7, 1.45), (0.68, 1.48), (0.68, 1.62), (0.72, 1.65), (0.72, 1.685), (0.0, 1.69)], center=o, sides=36, **iron)
    for a in np.linspace(0, 2 * np.pi, 21)[:-1]:  # palmettes of the frieze
        t, n = np.array([np.cos(a), 0, np.sin(a)]), np.array([-np.sin(a), 0, np.cos(a)])
        c = np.array(o) + t * 0.685
        fine.tube([tuple(c - n * 0.07 + [0, 1.5, 0]), tuple(c - n * 0.045 + [0, 1.59, 0]), tuple(c + t * 0.008 + [0, 1.605, 0]), tuple(c + n * 0.045 + [0, 1.59, 0]), tuple(c + n * 0.07 + [0, 1.5, 0])], 0.013, sides=5, caps=False, **iron)
        fine.tube([tuple(c + [0, 1.5, 0]), tuple(c + t * 0.01 + [0, 1.58, 0])], [0.02, 0.006], sides=5, **iron)
    c = body(1.0)
    for i in range(0, 8, 2):  # the four broad sides
        w = s.face(c[i], c[(i + 1) % 8])
        m = w.length / 2
        w.boxes(fine, [(m - 0.21, m + 0.21, 0.92, 0.94, 0, 0.022), (m - 0.21, m + 0.21, 1.28, 1.3, 0, 0.022), (m - 0.21, m - 0.19, 0.94, 1.28, 0, 0.022), (m + 0.19, m + 0.21, 0.94, 1.28, 0, 0.022)], **iron)
        face = np.array(w.pts(m, 1.11, 0))
        out = np.array(w.out)
        fine.tube([tuple(face), tuple(face + out * 0.02), tuple(face + out * 0.045)], [0.1, 0.085, 0.03], sides=14, **iron)
        for q in range(8):
            a = 2 * np.pi * q / 8
            d = np.array(w.right) * np.cos(a) + np.array([0, 1.0, 0]) * np.sin(a)
            fine.tube([tuple(face + d * 0.05 + out * 0.012), tuple(face + d * 0.1 + out * 0.03), tuple(face + d * 0.14 + out * 0.008)], [0.012, 0.03, 0.006], sides=5, **iron)
        for q in (0.03, w.length - 0.03):  # little columns at the corners
            fine.lathe([(0.042, 0.87), (0.042, 0.9), (0.028, 0.92), (0.024, 1.24), (0.04, 1.3), (0.045, 1.36)], center=tuple(np.array(w.pts(q, 0, 0.03)) * [1, 0, 1] + [0, s.base, 0]), sides=8, **iron)
    for k in range(4):  # scrolled brackets: a big scroll at the foot, a small one under the frieze
        a = np.radians(45 + 90 * k + SITES["courtsq"][2])
        curve = [(0.5, 0.74), (0.5, 1.4), (0.62, 1.42), (0.7, 1.38), (0.715, 1.31), (0.68, 1.25), (0.7, 1.14), (0.79, 1.07), (0.93, 1.02), (1.03, 0.93), (1.05, 0.83), (1.01, 0.75)]
        lift(s, b, curve, a, -0.13, 0.13, **iron)
        t, n = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])
        at = lambda r, h, d=0.0: tuple(np.array(o) + t * r + n * d + [0, h, 0])
        for d in (-0.135, 0.135):
            fine.tube([at(r, h, d) for r, h in spiral(0.87, 0.9, 0.155, 0.04, 1.6, 1.9)], np.linspace(0.02, 0.012, 26), sides=5, **iron)
            fine.tube([at(r, h, d) for r, h in spiral(0.63, 1.34, 0.075, 0.02, 1.4, 1.2, 18)], 0.013, sides=5, **iron)
            fine.tube([at(0.87, 0.9, d * 0.95), at(0.87, 0.9, d * 1.22)], [0.045, 0.02], sides=8, **iron)
        leaf = Clay(0.012)  # acanthus leaf over the front and the mask that holds it
        for d, w, long in ((-0.095, 0.026, 0.0), (-0.05, 0.032, 0.03), (0.0, 0.036, 0.05), (0.05, 0.032, 0.03), (0.095, 0.026, 0.0)):
            leaf.chain([(d * 0.45, 1.33, 0.7), (d * 0.8, 1.2, 0.735), (d, 1.1, 0.83), (d * 1.15, 1.01, 0.97), (d * 1.2, 0.88, 1.07 + long * 0.5), (d * 1.35, 0.775, 1.13 + long)], [w * 0.7, w, w, w * 1.05, w, w * 0.45])
        leaf.ball((0, 1.37, 0.745), 0.055).limb((0, 1.34, 0.785), (0, 1.31, 0.79), 0.028, 0.02).limb((0.05, 1.41, 0.72), (0.075, 1.385, 0.7), 0.02).limb((-0.05, 1.41, 0.72), (-0.075, 1.385, 0.7), 0.02)
        leaf.cast(fine, o, np.degrees(a), 1.0, 0.024, **iron)


def fountain(b, fine, s):
    """Two scalloped bowls on a stem, drinking boys above, boys and swans below, and Hebe."""
    iron = dict(color=IRON, mat=PAINT)
    o = s.at(0, 0, 0)
    pedestal(b, fine, s, iron)
    b.lathe([(0.42, 1.68), (0.42, 1.9), (0.44, 1.93), (0.42, 1.97), (0.3, 2.0), (0.26, 2.08), (0.25, 2.45), (0.29, 2.72), (0.33, 2.8), (0.26, 2.84), (0.25, 3.0)], center=o, sides=20, **iron)
    for k in range(12):  # leaves up the stem
        a = 2 * np.pi * k / 12
        t = np.array([np.cos(a), 0, np.sin(a)])
        h = 0.62 if k % 2 else 0.45
        fine.tube([tuple(np.array(o) + t * r + [0, z, 0]) for r, z in ((0.27, 2.04), (0.275, 2.04 + h * 0.5), (0.285, 2.04 + h * 0.85), (0.34, 2.04 + h))], [0.05, 0.055, 0.04, 0.012], sides=6, **iron)
    shell(b, o, [(0.24, 2.92), (0.6, 2.93), (0.88, 3.0), (1.1, 3.14), (1.27, 3.32), (1.45, 3.42), (1.6, 3.48), (1.68, 3.54), (1.67, 3.59), (1.56, 3.61), (1.4, 3.57), (1.2, 3.5)], 32, [0, 0.03, 0.05, 0.05, 0.04, 0.035, 0.045, 0.05, 0.05, 0.04, 0.02, 0], 128, **iron)
    b.lathe([(1.45, 3.565), (0.0, 3.57)], center=o, sides=32, color=(120, 140, 142), mat=POOL)
    b.lathe([(0.36, 3.55), (0.37, 3.7), (0.33, 3.86), (0.2, 3.95), (0.17, 4.04), (0.18, 4.28), (0.14, 4.33), (0.13, 4.62), (0.17, 4.68), (0.2, 4.71), (0.14, 4.76)], center=o, sides=16, **iron)
    for k in range(8):  # curled leaves at the foot of the upper stem, masks above them
        a = 2 * np.pi * (k + 0.5) / 8
        t = np.array([np.cos(a), 0, np.sin(a)])
        fine.tube([tuple(np.array(o) + t * r + [0, z, 0]) for r, z in ((0.2, 3.98), (0.31, 3.93), (0.4, 3.82), (0.42, 3.7), (0.36, 3.63))], [0.03, 0.06, 0.075, 0.06, 0.03], sides=7, **iron)
        if k % 2:
            fine.lathe([(0.0, -0.09), (0.05, -0.07), (0.075, 0.0), (0.06, 0.07), (0.0, 0.1)], center=tuple(np.array(o) + t * 0.18 + [0, 4.17, 0]), sides=9, **iron)
    shell(b, o, [(0.13, 4.7), (0.34, 4.72), (0.55, 4.82), (0.72, 4.98), (0.86, 5.05), (0.95, 5.1), (0.95, 5.14), (0.86, 5.16), (0.7, 5.12)], 24, [0, 0.04, 0.05, 0.05, 0.05, 0.06, 0.06, 0.04, 0.02], 96, **iron)
    b.lathe([(0.78, 5.125), (0.0, 5.13)], center=o, sides=24, color=(120, 140, 142), mat=POOL)
    turn = SITES["courtsq"][2]
    hebe().cast(b, s.at(0.05, 0, 5.22), 90 + turn, 1.0, 0.026, **iron)  # seen from Main Street she stands in profile and looks to the left
    sitting, bent, tall, bird = drinker(), bather(), youth(), swan()
    for k in range(2):  # the inventory counts four, the photographs of 2014 show these two
        a = np.radians(90 + 180 * k)
        sitting.cast(fine, s.at(0.9 * np.cos(a), 0.9 * np.sin(a), 3.6), np.degrees(a) + turn, 1.0, 0.026, **iron)
    for k in range(2):
        for make, off, r in ((bent, 20, 0.52), (tall, 95, 0.47), (bird, 140, 0.44)):
            a = np.radians(off + 180 * k)
            make.cast(fine, s.at(r * np.cos(a), r * np.sin(a), 1.69), np.degrees(a) + turn, 0.95, 0.026, **iron)


def octagon(r, c=STAND):
    """Corners of an octagon whose sides face the walks; r is the distance to a side."""
    return ring(r / np.cos(np.pi / 8), 8, 22.5, c)


def bandstand(b, fine, s, ground):
    """A tin roof on eight columns over a brick platform, with a broad stair cut into its north end."""
    white, brick = dict(color=WHITE, mat=PAINT), dict(color=GREY, mat=BRICK)
    cu, cv = STAND
    u0, v0, u1, v1 = BASE
    a, d, top_v = STAIR
    body = shapely.box(u0, v0, u1, v1).difference(shapely.box(a, top_v, d, v1 + 1))
    cap = shapely.box(u0 - 0.09, v0 - 0.09, u1 + 0.09, v1 + 0.09).difference(shapely.box(a, top_v, d, v1 + 1))
    s.prism(b, s.polygon(*body.exterior.coords[:-1]), -1.6, 0.56, top=False, **brick)
    s.prism(b, s.polygon(*cap.exterior.coords[:-1]), 0.55, FLOOR, bottom=True, color=(222, 220, 212), mat=CONCRETE)
    middle = (a + d) / 2
    foot = ground(middle, v1 + 1.4) + 0.04
    foot_v = top_v + round((FLOOR - foot) / 0.165) * 0.285
    step = dict(color=(206, 204, 196), mat=CONCRETE)
    stairs(b, s.f(middle, foot_v), s.f(middle, top_v), s.y(foot), s.y(FLOOR), d - a, **step)
    slab = pad(b, s, [(a - 1.7, v1), (d + 4.4, v1), (d + 4.4, foot_v + 1.6), (a - 1.7, foot_v + 1.6)], ground)
    p = lambda u, v, z=FLOOR: (*s.f(u, v), s.y(z))
    bars = dict(h=1.05, step=0.125, color=BLACK)
    i = 0.12
    railing(fine, [p(a - i, top_v), p(a - i, v1 - i), p(u0 + i, v1 - i), p(u0 + i, v0 + i), p(u1 - i, v0 + i), p(u1 - i, v1 - i), p(d + i, v1 - i), p(d + i, top_v)], post=1.85, **bars)
    for u in (a + 0.05, d - 0.05):
        railing(fine, [p(u, top_v - 0.05), p(u, foot_v, foot + 0.02), p(u, foot_v + 0.75, foot)], post=1.6, h=0.95, step=0.125, color=BLACK)
    # Eight Tuscan columns, a beam, a flat boarded ceiling and a low tin roof with a gutter.
    under = EAVES - 0.42
    for u, v in octagon(4.12):
        h = under - 0.26 - FLOOR
        b.lathe([(0.31, 0), (0.31, 0.12), (0.27, 0.16), (0.23, 0.22), (0.23, 1.1), (0.195, h - 0.34), (0.23, h - 0.3), (0.23, h - 0.26), (0.2, h - 0.24), (0.205, h - 0.16), (0.31, h - 0.08), (0.31, h)], center=s.at(u, v, FLOOR), sides=18, color=(214, 206, 188), mat=PAINT)
    s.prism(b, hollow(s, octagon(4.36), octagon(3.9)), under - 0.26, under + 0.02, top=False, bottom=True, **white)
    s.prism(b, s.polygon(*octagon(5.6)), under, under + 0.04, top=False, bottom=True, **white)
    edge, beam = octagon(5.6), octagon(4.36)
    for k in range(8):
        w = s.face(edge[k], edge[(k + 1) % 8])
        w.moulds(b, 0, w.length, under - 0.03, [(-0.05, 0), (0.0, 0.0), (0.0, 0.2), (0.06, 0.24), (0.06, 0.3), (0.13, 0.36), (0.13, 0.46), (0.02, 0.47)], ends=False, **white)
        w = s.face(beam[k], beam[(k + 1) % 8])
        for q in (np.arange(13) + 0.5) / 13 * w.length:  # string of small bulbs along the beam
            fine.box(tuple(w.pts(q, under - 0.05, 0.05)), (0.045, 0.06, 0.045), color=(255, 214, 158), mat=LAMP, light=1.2, prog=WITH_POWER)
    crown = s.at(cu, cv, PEAK)
    rim = octagon(5.75)
    for k in range(8):
        A, D, C = (np.array(q) for q in (s.at(*rim[k], EAVES), s.at(*rim[(k + 1) % 8], EAVES), crown))
        b.flat([tuple(A), tuple(D), tuple(C)], [(0, 1, 2)], color=ROOF, mat=PAINT)
        fine.beam(tuple(A + [0, 0.02, 0]), tuple(C + [0, 0.02, 0]), 0.1, 0.07, color=ROOF, mat=PAINT)
        n = np.linalg.norm(D - A)
        t, half = (D - A) / n, (A + D) / 2
        for q in np.arange(-n / 2 + 0.3, n / 2 - 0.1, 0.41):  # standing seams, square to the eaves
            fine.beam(tuple(half + t * q + [0, 0.015, 0]), tuple(half + t * q + (C - half) * (1 - abs(q) / (n / 2)) + [0, 0.015, 0]), 0.025, 0.045, color=ROOF, mat=PAINT)
    b.lathe([(0.2, -0.05), (0.16, 0.08), (0.06, 0.12), (0.1, 0.2), (0.12, 0.27), (0.07, 0.36), (0.0, 0.42)], center=crown, sides=10, color=(140, 44, 40), mat=PAINT)
    for u, w, z0, h in ((6.75, 0.45, 0.7, 1.0), (6.1, 0.55, 0.45, 1.2), (5.35, 0.7, 0.35, 1.25)):  # meters on the wall beside the stair
        s.box(b, u - w / 2, v1, u + w / 2, v1 + 0.32, foot + z0, foot + z0 + h, skip=(), color=(178, 180, 178), mat=PAINT)
    can(fine, s, d + 0.7, foot_v + 0.9, slab(d + 0.7, foot_v + 0.9))
    loose_beds(b, fine, s, ground)
    return rim


def can(fine, s, u, v, z):
    """Black litter bin of upright slats."""
    p = s.at(u, v, z)
    fine.lathe([(0.25, 0.02), (0.25, 0.74)], center=p, sides=16, color=(20, 22, 24), mat=PAINT)
    fine.lathe([(0.25, 0.86), (0.33, 0.93), (0.33, 0.95), (0.24, 0.9)], center=p, sides=20, color=(34, 36, 38), mat=PAINT)
    for k in range(24):
        q = 2 * np.pi * k / 24
        x, y = np.cos(q), np.sin(q)
        fine.beam((p[0] + 0.27 * x, p[1] + 0.03, p[2] + 0.27 * y), (p[0] + 0.27 * x, p[1] + 0.84, p[2] + 0.27 * y), 0.035, 0.014, up=(x, 0, y), color=(34, 36, 38), mat=PAINT)
        fine.beam((p[0] + 0.27 * x, p[1] + 0.84, p[2] + 0.27 * y), (p[0] + 0.33 * x, p[1] + 0.93, p[2] + 0.33 * y), 0.035, 0.014, up=(x, 0, y), color=(34, 36, 38), mat=PAINT)


def bed(b, fine, s, u, v, lu, lv, turn, ground, seed, tall=0.72):
    """Clipped evergreens inside a low kerb."""
    a = np.radians(turn)
    loc = lambda x, y: (u + x * np.cos(a) - y * np.sin(a), v + x * np.sin(a) + y * np.cos(a))
    z = ground(u, v)
    rect = [loc(-lu / 2, -lv / 2), loc(lu / 2, -lv / 2), loc(lu / 2, lv / 2), loc(-lu / 2, lv / 2)]
    s.prism(b, s.polygon(*rect), z - 0.12, z + 0.13, color=KERB, mat=CONCRETE)
    hedge(b, fine, lambda x, y, h: s.at(*loc(x, y), z + h), lu - 0.4, lv - 0.4, tall, HEDGE, np.random.default_rng(seed))


def loose_beds(b, fine, s, ground):
    """Beds of dark mulch against the bandstand with azaleas and thin young shrubs, as in the photograph from the north-east."""
    rng = np.random.default_rng(77)
    cu, cv = STAND
    east = [(13.7, 21.2), (15.4, 22.4), (16.5, 25.4), (16.8, 29.4), (16.5, 32.6), (15.5, 35.0), (13.7, 34.9)]
    west = [(4.35, 33.8), (3.3, 33.4), (2.6, 31.4), (2.6, 28.4), (3.4, 26.8), (4.35, 26.6)]
    for ring_ in (east, west):
        c = np.mean(ring_, 0)
        p = [np.array(s.at(*q, ground(*q) + 0.05)) for q in ring_]
        m = np.array(s.at(*c, ground(*c) + 0.1))
        for q, r in zip(p, p[1:] + p[:1]):
            b.flat([tuple(m), tuple(q), tuple(r)], [(0, 1, 2)], color=(50, 40, 34), mat=MATTE)
        for q, r in zip(p[1:-2], p[2:-1]):  # thin steel edging
            fine.beam(tuple(q), tuple(r), 0.02, 0.1, color=(96, 88, 80), mat=PAINT)
    bright, thin = (92, 112, 50), (88, 104, 66)
    for u, v, r, h, tone in ((14.6, 24.2, 0.72, 1.0, bright), (14.7, 25.7, 0.85, 1.15, bright), (14.8, 27.4, 0.9, 1.2, bright), (14.7, 29.1, 0.85, 1.15, (84, 104, 46)), (15.7, 26.5, 0.6, 0.85, bright), (15.7, 28.3, 0.62, 0.9, (84, 104, 46)),
                             (14.5, 31.3, 0.5, 0.75, thin), (15.4, 31.8, 0.55, 0.72, thin), (14.6, 32.7, 0.52, 0.8, thin), (15.6, 33.1, 0.5, 0.7, thin), (14.7, 34.0, 0.48, 0.75, thin), (3.5, 28.0, 0.6, 0.85, thin), (3.5, 29.6, 0.7, 1.0, bright), (3.4, 31.3, 0.65, 0.95, bright), (3.7, 32.8, 0.45, 0.7, thin)):
        shrub(b, fine, s.at(u, v, ground(u, v) + 0.05), r, h, tone, rng, density=95 if tone is thin else 85)


def pad(b, s, corners, ground, color=SLAB, mat=CONCRETE):
    """A slab laid with the slope of the lawn. Returns its height at a place, for whatever stands on it.

    Its sides are thin: the ground is drawn as if it lay a third of a metre lower, so all of a deeper side would show."""
    q = np.array(corners, float)
    mid = q.mean(0)
    spots = np.array([mid + (c - mid) * k for c in q for k in (0.3, 0.6, 0.95)])
    g = np.array([ground(*p) for p in spots])
    A = np.c_[spots - mid, np.ones(len(spots))]
    fit = np.linalg.lstsq(A, g, rcond=None)[0]
    raise_ = max(0.03, float(np.percentile(g - A @ fit, 80)) + 0.015)
    z = lambda u, v: float(np.array([u - mid[0], v - mid[1], 1.0]) @ fit) + raise_
    top = [s.at(*p, z(*p)) for p in q]
    (x0, y0), (x1, y1) = q[1] - q[0], q[2] - q[1]
    if x0 * y1 - y0 * x1 < 0:
        top = top[::-1]
    b.flat(top, [tuple(range(len(top)))], color=color, mat=mat)
    for c, d in zip(top, top[1:] + top[:1]):
        b.flat([(c[0], c[1] - 0.07, c[2]), (d[0], d[1] - 0.07, d[2]), d, c], [(0, 1, 2, 3)], color=color, mat=mat)
    return z


def pyramid(b, fine, s, ground):
    """Black steel tetrahedron of pierced triangles beside the walk to the south-west corner; place and size from two photographs."""
    c, edge, turn = np.array([-34.9, -23.4]), 3.1, 38
    z = ground(*c)
    r = edge / np.sqrt(3)
    foot = [np.array(s.at(*(c + r * np.array([np.cos(a), np.sin(a)])), z + 0.06)) for a in np.radians(turn + np.array([0, 120, 240]))]
    top = np.array(s.at(*c, z + 0.06 + edge * np.sqrt(2 / 3)))
    black = dict(color=(34, 36, 40), mat=PAINT)

    def split(a, d, e, depth):
        if depth == 0:
            return [(a, d, e)]
        x, y, w = (a + d) / 2, (d + e) / 2, (e + a) / 2
        return split(a, x, w, depth - 1) + split(x, d, y, depth - 1) + split(w, y, e, depth - 1)

    for i in range(3):
        a, d = foot[i], foot[(i + 1) % 3]
        for t in split(a, d, top, 3):
            m = sum(t) / 3
            q = [tuple(m + (p - m) * 0.93) for p in t]
            fine.flat(q, [(0, 1, 2), (2, 1, 0)], color=(40, 42, 46), mat=LATTICE)
        for p, q in ((a, d), (a, top)):
            b.beam(tuple(p), tuple(q), 0.09, 0.09, caps=True, **black)
        for p, q in (((a + d) / 2, (a + top) / 2), ((a + d) / 2, (d + top) / 2), ((a + top) / 2, (d + top) / 2)):
            b.beam(tuple(p), tuple(q), 0.06, 0.06, **black)
    s.prism(b, s.polygon(*ring(2.1, 20, 0, tuple(c))), z - 0.3, z + 0.05, color=SLAB, mat=CONCRETE)


def bench(fine, s, u, v, z, turn):
    """Black steel slat bench, 1.8 m."""
    a = np.radians(turn)
    at = lambda x, y, h: s.at(u + x * np.cos(a) - y * np.sin(a), v + x * np.sin(a) + y * np.cos(a), z + h)
    steel = dict(color=(36, 38, 40), mat=PAINT)
    for k in range(6):
        fine.beam(at(-0.9, -0.22 + 0.09 * k, 0.43 - 0.012 * k), at(0.9, -0.22 + 0.09 * k, 0.43 - 0.012 * k), 0.06, 0.012, **steel)
    for k in range(5):
        fine.beam(at(-0.9, 0.27 + 0.03 * k, 0.5 + 0.085 * k), at(0.9, 0.27 + 0.03 * k, 0.5 + 0.085 * k), 0.014, 0.06, **steel)
    for x in (-0.88, 0.0, 0.88):
        fine.tube([at(x, -0.24, 0), at(x, -0.24, 0.6), at(x, 0.24, 0.62)], 0.018, sides=5, **steel)
        fine.tube([at(x, 0.36, 0), at(x, 0.24, 0.4), at(x, 0.4, 0.9)], 0.018, sides=5, **steel)


def table(fine, s, u, v, z, turn, color, white=False):
    """Picnic table with its two benches."""
    a = np.radians(turn)
    at = lambda x, y, h: s.at(u + x * np.cos(a) - y * np.sin(a), v + x * np.sin(a) + y * np.cos(a), z + h)
    kw = dict(color=color, mat=PAINT if white else WOOD)
    for k in range(5):
        fine.beam(at(-0.95, -0.32 + 0.16 * k, 0.75), at(0.95, -0.32 + 0.16 * k, 0.75), 0.14, 0.035, **kw)
    for y in (-0.72, 0.72):
        for d in (-0.075, 0.075):
            fine.beam(at(-0.95, y + d, 0.45), at(0.95, y + d, 0.45), 0.13, 0.035, **kw)
    for x in (-0.7, 0.7):
        for y in (-1, 1):
            fine.beam(at(x, 0.72 * y, 0), at(x, 0.28 * y, 0.74), 0.09, 0.04, up=(1, 0, 0), **kw)
        fine.beam(at(x, -0.8, 0.41), at(x, 0.8, 0.41), 0.04, 0.09, **kw)


def lamp(b, fine, s, u, v, z):
    """Fluted dark post with an acorn globe. Its light on the ground comes from the lamp list in pipeline/lights.py."""
    p = s.at(u, v, z)
    dark = dict(color=(34, 40, 38), mat=PAINT)
    b.lathe([(0.24, -0.06), (0.24, 0.12), (0.17, 0.2), (0.15, 0.5), (0.1, 0.62), (0.075, 0.8), (0.055, 3.3), (0.11, 3.4), (0.07, 3.5), (0.12, 3.58)], center=p, sides=8, **dark)
    b.lathe([(0.11, 3.58), (0.19, 3.74), (0.2, 3.9), (0.15, 4.08), (0.06, 4.16), (0.0, 4.2)], center=p, sides=10, color=(255, 236, 205), mat=LAMP, light=3.0, prog=WITH_LAMPS)
    fine.lathe([(0.08, 4.12), (0.05, 4.2), (0.025, 4.24), (0.03, 4.3), (0.0, 4.36)], center=p, sides=8, **dark)


def furniture(b, fine, s, ground):
    for u, v in LAMPS:
        lamp(b, fine, s, u, v, ground(u, v))
    last, z = None, ground
    for walk, r, side in BENCHES:
        u, v = beside(walk, r, side)
        if walk != last:  # a pad under each group and a bin at its end
            last = walk
            n = sum(q[0] == walk and abs(q[1] - r) < 4 for q in BENCHES)
            z = pad(b, s, [beside(walk, r + x, side + y) for x, y in ((-2.2, -1.1), (n * 2.6 - 1.3, -1.1), (n * 2.6 - 1.3, 1.1), (-2.2, 1.1))], ground)
            spot = beside(walk, r - 1.7, side)
            can(fine, s, *spot, z(*spot))
        bench(fine, s, u, v, z(u, v), WALKS[walk] + (0 if side > 0 else 180))
    for u, v, t, c in ((-33.0, -12.6, 20, (168, 58, 46)), (-26.0, -8.8, -12, (168, 58, 46)), (-18.0, -29.0, 35, (196, 132, 42)), (27.0, 11.0, 15, (168, 58, 46)), (24.0, -26.0, 60, (196, 132, 42))):
        table(fine, s, u, v, ground(u, v) + 0.02, t, c)
    # Flower beds of rough blocks at the corner of Main Street and Court Avenue.
    for u, v, r in ((-47.6, -38.6, 2.5), (-42.0, -45.2, 2.3)):
        z = ground(u, v)
        for k, (h, c) in enumerate(((0.2, 1.0), (0.4, 0.95))):
            s.prism(b, hollow(s, ring(r, 22, 5 * k, (u, v)), ring(r - 0.32, 22, 5 * k, (u, v))), z + h - 0.2 - (0.3 if k == 0 else 0), z + h, color=tuple(int(q * c) for q in (186, 176, 156)), mat=STONE)
        s.prism(b, s.polygon(*ring(r - 0.3, 18, 0, (u, v))), z, z + 0.3, color=(58, 46, 38), mat=MATTE)
        rng = np.random.default_rng(int(r * 10))
        for k in range(26):  # low winter planting
            q, d = 2.4 * k, (r - 0.6) * np.sqrt((k + 0.5) / 26)
            shrub(b, fine, s.at(u + d * np.cos(q), v + d * np.sin(q), z + 0.26), 0.3, 0.3, ((74, 98, 48), (120, 134, 110), (92, 60, 86))[k % 7 // 3], rng, density=110, size=0.09)


def build(b, fine, origin):
    s = Site("courtsq", origin)
    s.start(b, fine)
    ground = terrain("courtsq")
    paving(b, fine, s, ground)
    basin(b, fine, s)
    fountain(b, fine, s)
    bandstand(b, fine, s, ground)
    for i, (u, v, lu, lv, t) in enumerate(BEDS):
        bed(b, fine, s, u, v, lu, lv, t, ground, 40 + i)
    pyramid(b, fine, s, ground)
    furniture(b, fine, s, ground)
    stand = octagon(5.7)
    park = [(-50.7, -46.5), (50.5, -46.5), (50.5, 45.5), (-50.7, 45.5)]
    places = [
        s.place("Hebe Fountain", "Cast iron, 1876: the cupbearer of the Greek gods after Canova, above two scalloped bowls, boys and swans.", ring(5.4, 20), 6.6, key="hebe"),
        s.place("Court Square bandstand", "Octagonal bandstand of about 1912 on eight columns, with a red tin roof.", stand, 7.5, key="bandstand"),
        s.place("Court Square", "One of the public squares laid out with the city in 1819.", park, 0.45, base=-3.0),
    ]
    plan = shapely.union_all([shapely.Polygon(stand), shapely.box(*BASE)]).convex_hull.exterior.coords[:-1]
    return places, [s.world.ring(*plan)]
