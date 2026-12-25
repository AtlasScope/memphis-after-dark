"""Sunset Canopy, Studio Gang 2023: 85 timber coffers, 54 by 38 metres, on six bundles of leaning steel pipes.

Own axes: x towards the bluff, z = minus the way north along the roof, heights above the court. Sizes come from the
architects' drawings, checked against the aerial picture of 2025: coffers of 4.185 metres, long axis on heading 23.
"""
from .kit import *
from .pavilions import patch
from roof_lamps import C, CELLS, FRAME, LIT, OPEN, ROWS  # noqa: E402,F401
from roof_lamps import coffer as middle  # noqa: E402

SOFFIT, EDGE, EAVE, APEX, NECK, TIP = 7.72, 8.34, 9.08, 10.72, 11.4, 14.25
SLATS = 8


def corner(i, j):
    """Grid point i rows from the north, j columns from the river."""
    return np.array([(j - 4.5) * C, (i - 6.5) * C])


def low(i, j):
    """Underside of the beams at a grid point: they taper towards the edge of the roof."""
    return SOFFIT if all((i - a, j - b) in CELLS for a in (0, 1) for b in (0, 1)) else EDGE


def glow(cell, share=1.0):
    """Warm light on the timber of one coffer: a pool round its lamp if it has one, dusk if not, as photographed.

    The beams hide a lamp from the next coffer, so all it gets from there is what the court throws back."""
    x, z = middle(*cell)

    def at(p):
        d = np.sqrt((p[:, 0] - x) ** 2 + (p[:, 2] - z) ** 2 + (p[:, 1] - 9.0) ** 2)
        return 0.00014 + (0.00095 * share * (1.96 / np.maximum(d, 1.96)) ** 3 if cell in LIT else 0.0)

    return at


BOUNCE = 0.00026  # what the court throws back at the undersides of the beams, which hang below the lamps


def coffer(b, r, c):
    x, z = middle(r, c)
    h = C / 2
    ne, nw, sw, se = (x + h, z - h), (x - h, z - h), (x - h, z + h), (x + h, z + h)
    # The bright cap runs over the top from corner to corner, turned by a right angle in every other coffer
    a, b1, d, b2 = (sw, nw, ne, se) if (r + c) % 2 else (nw, ne, se, sw)
    top = np.array([x, APEX, z])
    at = lambda q, y=EAVE: np.array([q[0], y, q[1]])
    for e0, side in ((a, b1), (d, b1), (a, b2), (d, b2)):
        e, s = at(e0), at(side)
        rng = np.random.default_rng(int(r * 101 + c * 13 + side[0] * 7 + e0[1] * 3) % 9973)
        for k in range(SLATS):
            f0, f1 = (k + 0.10) / SLATS, (k + 0.97) / SLATS
            lift = np.array([0, 0.075, 0])
            q = [e + (s - e) * f0, top + (s - top) * f0, top + (s - top) * f1 + lift, e + (s - e) * f1 + lift]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            if n[1] < 0:
                q = [q[1], q[0], q[3], q[2]]
            L = np.linalg.norm(q[0] - q[1])
            uv = [(0, 0), (L, 0), (L, 0.13), (0, 0.13)]
            tint = rng.uniform(0.84, 1.12)
            quad(b, q, uv=uv, color=np.array((122, 106, 90)) * tint, mat=WOOD)
            under = [q[3], q[2], q[1], q[0]]
            under = [p - [0, 0.04, 0] for p in under]
            quad(b, under, uv=uv, color=np.array((116, 61, 41)) * tint, mat=WOOD, ao=0.62, light=glow((r, c), 0.3))
            lip = [q[3], q[2]]
            drop = np.array([0, 0.05, 0])
            v = [lip[0] - drop, lip[1] - drop, lip[1], lip[0]]
            m = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
            out = (at(side) - top) * [1, 0, 1]
            quad(b, v if np.dot(m, out) > 0 else v[::-1], color=np.array((108, 82, 62)) * tint, mat=WOOD)
    # Dark steel rafters under the other diagonal carry the boards
    for s in (b1, b2):
        p, q = at(s) - [0, 0.12, 0], top - [0, 0.12, 0]
        b.beam(p, q, 0.10, 0.16, color=(26, 28, 32), mat=PAINT)
    # Folded sheet metal over the ridge
    w = 0.17
    across = np.array([b1[0] - x, 0, b1[1] - z])
    across /= np.linalg.norm(across)
    for e0 in (a, d):
        e = at(e0) + [0, 0.10, 0]
        t = top + [0, 0.12, 0]
        for s in (1, -1):
            o = across * w * s - [0, 0.055, 0]
            v = [e, t, t + o, e + o]
            if np.cross(v[1] - v[0], v[2] - v[0])[1] < 0:
                v = v[::-1]
            quad(b, v, color=GALVANISED, mat=METAL)


def frame(b):
    """Glulam grid and the dark steel round the edge."""
    n = lambda i, j, y: (corner(i, j)[0], y, corner(i, j)[1])
    for i in range(14):
        for j in range(10):
            for di, dj, one, two in ((0, 1, (i - 1, j), (i, j)), (1, 0, (i, j - 1), (i, j))):
                inside = (one in CELLS) + (two in CELLS)
                if not inside:
                    continue
                p, q = (i, j), (i + di, j + dj)
                y0, y1 = low(*p), low(*q)
                a, c = n(*p, 0), n(*q, 0)
                steel = one in OPEN or two in OPEN
                w = 0.13
                s = np.array([0, 0, w]) if dj else np.array([w, 0, 0])
                a, c = np.array(a), np.array(c)
                hi = np.array([0, EAVE, 0])
                la, lc = np.array([0, y0, 0]), np.array([0, y1, 0])
                L = C
                for sign in (1, -1):
                    v = [a + la + s * sign, c + lc + s * sign, c + hi + s * sign, a + hi + s * sign]
                    if np.dot(np.cross(v[1] - v[0], v[2] - v[0]), s * sign) < 0:
                        v = [v[1], v[0], v[3], v[2]]
                    cell = two if (s * sign)[2 if dj else 0] > 0 else one
                    dark = cell in OPEN
                    # Four pieces round a lamp, so that its light can fall off towards the corners
                    n_ = 4 if cell in LIT else 1
                    v = np.array(v)
                    for k in range(n_):
                        k0, k1 = k / n_, (k + 1) / n_
                        part = [v[0] + (v[1] - v[0]) * k0, v[0] + (v[1] - v[0]) * k1, v[3] + (v[2] - v[3]) * k1, v[3] + (v[2] - v[3]) * k0]
                        quad(b, part, uv=[(L * k0, 0), (L * k1, 0), (L * k1, 1.3), (L * k0, 1.3)], color=(38, 46, 60) if dark else GLULAM, mat=PAINT if dark else WOOD, ao=lambda p, y0=y0: np.clip(0.95 - 0.35 * (p[:, 1] - y0) / 1.3, 0.5, 1), light=0.0 if dark else glow(cell))
                v = [a + la - s, c + lc - s, c + lc + s, a + la + s]
                if np.cross(v[1] - v[0], v[2] - v[0])[1] > 0:
                    v = v[::-1]
                quad(b, v, uv=[(0, 0), (L, 0), (L, 0.26), (0, 0.26)], color=(38, 46, 60) if steel else GLULAM, mat=PAINT if steel else WOOD, light=0.0 if steel else BOUNCE)
                if inside == 1:
                    # Steel edge, folded outwards at the top
                    out = np.array([0, 0, -1.0 if two in CELLS else 1.0]) if dj else np.array([-1.0 if two in CELLS else 1.0, 0, 0])
                    along_ = (c - a) / C
                    e0, e1 = a - along_ * 0.17 + out * 0.17, c + along_ * 0.17 + out * 0.17
                    v = [e0 + [0, EDGE - 0.03, 0], e1 + [0, EDGE - 0.03, 0], e1 + [0, EAVE + 0.10, 0], e0 + [0, EAVE + 0.10, 0]]
                    if np.dot(np.cross(v[1] - v[0], v[2] - v[0]), out) < 0:
                        v = [v[1], v[0], v[3], v[2]]
                    quad(b, v, color=(40, 48, 62), mat=PAINT)
                    for y, sgn in ((EDGE - 0.03, -1), (EAVE + 0.10, 1)):
                        v = [e0 + [0, y, 0], e1 + [0, y, 0], e1 - out * 0.34 + [0, y, 0], e0 - out * 0.34 + [0, y, 0]]
                        if np.cross(v[1] - v[0], v[2] - v[0])[1] * sgn < 0:
                            v = v[::-1]
                        quad(b, v, color=(40, 48, 62), mat=PAINT)


def bundle(b, f, r, c, foot, hammocks=False):
    """Four pipes that meet in a collar above the roof and fan out again, like the poles of a tent."""
    x, z = middle(r, c)
    turn = 0.55 + 0.21 * r
    base, neck = 2.75, 0.27
    feet = []
    for k in range(4):
        a = turn + k * np.pi / 2
        d = np.array([np.cos(a), 0, np.sin(a)])
        t = np.array([-d[2], 0, d[0]])
        p = np.array([x, foot, z]) + d * base
        q = np.array([x, NECK, z]) + t * neck
        way = (q - p) / (NECK - foot)
        end = q + way * (TIP - NECK + 0.35 * ((k * 7 + r) % 3 - 1) * 0.5)
        # Rings on the way up, because their light at night comes from the lamps in the roof and falls off downwards
        rings = [p - way * 0.3, *(p + way * (y - foot) for y in (2.4, 5.4, 7.8)), end]
        b.tube(rings, [0.185] * 5, sides=10, color=STEEL, mat=PAINT)
        b.lathe([(0.0, 0.012), (0.15, 0.012)], center=end, sides=8, color=(14, 15, 17))
        f.lathe([(0.33, 0.0), (0.33, 0.035), (0.20, 0.05)], center=p, sides=12, color=(54, 58, 64), mat=PAINT)
        feet.append((p, way))
    b.lathe([(0.42, NECK - 0.32), (0.50, NECK - 0.28), (0.50, NECK - 0.05), (0.42, NECK)], center=(x, 0, z), sides=12, color=STEEL, mat=PAINT)
    # Struts from the collar to the corners of the open coffer
    for i, j in ((r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1)):
        g = corner(i, j)
        b.tube([(x + (g[0] - x) * 0.13, NECK - 0.45, z + (g[1] - z) * 0.13), (g[0] * 0.97 + x * 0.03, EAVE + 0.02, g[1] * 0.97 + z * 0.03)], 0.075, sides=6, caps=False, color=STEEL, mat=PAINT)
    for s in (-1, 1):
        f.tube([(x + s * 1.75, 8.5, z), (x + s * 1.75, 8.28, z)], [0.13, 0.15], sides=8, color=(30, 32, 36), mat=PAINT)
        f.lathe([(0.0, -0.02), (0.13, 0.0)], center=(x + s * 1.75, 8.27, z), sides=8, color=(255, 214, 160), mat=LAMP, light=12.0)
    if hammocks:
        for k, colour in ((0, (190, 92, 40)), (1, (34, 32, 34)), (2, (170, 62, 44))):
            (p, w0), (q, w1) = feet[k], feet[(k + 1) % 4]
            a, e = p + w0 * 1.75, q + w1 * 1.75
            hammock(f, a, e, colour)


def hammock(f, a, e, colour):
    m, n = 11, 5
    side = np.cross(e - a, (0, 1, 0))
    side /= np.linalg.norm(side)
    grid = np.zeros((m, n, 3))
    for i in range(m):
        t = i / (m - 1)
        wide = 0.62 * np.sin(np.pi * np.clip((t - 0.12) / 0.76, 0, 1)) ** 0.5 if 0.12 < t < 0.88 else 0.02
        for j in range(n):
            s = (j / (n - 1) - 0.5) * 2
            sag = 1.05 * 4 * t * (1 - t)
            grid[i, j] = a + (e - a) * t + side * wide * s - np.array([0, sag * (1 - 0.35 * s * s) , 0])
    for i in range(m - 1):
        for j in range(n - 1):
            quad(f, [grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]], both=True, color=colour, mat=MATTE)


def platform(b, x0, z0, x1, z1, h=0.48):
    """Low timber stage round the feet of the pipes."""
    patch(b, [(x0, h, z1), (x1, h, z1), (x1, h, z0), (x0, h, z0)], max(1, round((x1 - x0) / 1.8)), max(1, round((z1 - z0) / 1.8)), color=DECK, mat=WOOD)
    ring = [(x0, z1), (x1, z1), (x1, z0), (x0, z0)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        L = np.hypot(q[0] - p[0], q[1] - p[1])
        d = np.array([q[1] - p[1], 0, -(q[0] - p[0])]) / -L
        quad(b, [(p[0], -0.3, p[1]), (q[0], -0.3, q[1]), (q[0], h, q[1]), (p[0], h, p[1])], uv=[(0, 0), (0, L), (h + 0.3, L), (h + 0.3, 0)], color=(142, 92, 58), mat=WOOD)


def hoop(f, x, z, way, wheels=False):
    """Basketball goal; way: +1 plays towards +z."""
    pole = STEEL if not wheels else (52, 96, 104)
    f.tube([(x, -0.2, z), (x, 2.7, z), (x, 3.35, z + 0.75 * way), (x, 3.4, z + 1.12 * way)], [0.10, 0.10, 0.07, 0.07], sides=8, color=pole, mat=PAINT)
    y, w = 3.44, z + 1.2 * way
    f.flat([(x - 0.92, 2.9, w), (x + 0.92, 2.9, w), (x + 0.92, 3.97, w), (x - 0.92, 3.97, w)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(196, 206, 208), mat=GLASS)
    for a, c in (((-0.92, 2.9), (0.92, 2.9)), ((0.92, 2.9), (0.92, 3.97)), ((0.92, 3.97), (-0.92, 3.97)), ((-0.92, 3.97), (-0.92, 2.9)), ((-0.3, 3.05), (0.3, 3.05)), ((0.3, 3.05), (0.3, 3.5)), ((0.3, 3.5), (-0.3, 3.5)), ((-0.3, 3.5), (-0.3, 3.05))):
        f.beam((x + a[0], a[1], w), (x + c[0], c[1], w), 0.05, 0.05, up=(0, 0, 1), color=(232, 232, 228), mat=PAINT)
    a = np.linspace(0, 2 * np.pi, 17)
    ring = np.stack([x + 0.229 * np.cos(a), np.full(17, 3.05), w + way * (0.38 + 0.229 * np.sin(a))], 1)
    f.tube(ring, 0.012, sides=5, caps=False, color=(208, 78, 32), mat=PAINT)
    for k in range(8):
        t0, t1 = 2 * np.pi * k / 8, 2 * np.pi * (k + 1) / 8
        p = lambda t, r_, h_: (x + r_ * np.cos(t), h_, w + way * (0.38 + r_ * np.sin(t)))
        f.beam(p(t0, 0.225, 3.04), p(t1, 0.15, 2.64), 0.008, 0.008, color=(230, 230, 226))
        f.beam(p(t1, 0.225, 3.04), p(t0, 0.15, 2.64), 0.008, 0.008, color=(230, 230, 226))
    if wheels:
        f.box((x, 0.28, z - 0.9 * way), (1.1, 0.5, 1.7), color=(46, 100, 104), mat=PAINT)


def build():
    b, f = MeshBuilder("canopy"), MeshBuilder("canopy-fine")
    frame(b)
    for r, c in sorted(CELLS):
        if (r, c) not in OPEN:
            coffer(b, r, c)
    stages = {(4, 1): (-15.6, -13.2, -8.4, -4.0), (8, 1): (-15.6, 4.0, -8.4, 13.2), (8, 7): (9.2, 5.0, 16.4, 12.0)}
    for r, c in OPEN:
        bundle(b, f, r, c, 0.48 if (r, c) in stages else 0.0, hammocks=(r, c) in ((4, 7), (1, 4)))
        if (r, c) in stages:
            platform(b, *stages[r, c])
    for r, c in LIT:
        x, z = middle(r, c)
        f.tube([(x, 10.2, z), (x, 9.05, z)], 0.02, sides=4, caps=False, color=(30, 30, 32), mat=PAINT)
        f.tube([(x, 9.05, z), (x, 8.86, z)], [0.12, 0.14], sides=8, color=(34, 36, 40), mat=PAINT)
        f.lathe([(0.0, -0.02), (0.125, 0.0)], center=(x, 8.85, z), sides=8, color=(255, 214, 160), mat=LAMP, light=12.0)
    # Benches that hang from the pipes on the river side
    for z in (-8.6, 8.6):
        f.beam((-12.55, 0.98, z - 2.1), (-12.55, 0.98, z + 2.1), 0.42, 0.055, caps=True, color=DECK, mat=WOOD)
        for s in (-1, 1):
            f.beam((-12.55, 0.98, z + 1.9 * s), (-12.55, 7.75, z + 1.75 * s), 0.05, 0.05, up=(1, 0, 0), color=(70, 74, 78), mat=PAINT)
    # The river side ends in a long low timber seat, its back sloping towards the water
    for z0, z1 in ((-13.4, -1.4), (0.2, 13.6)):
        x = -21.4
        sec = [(x - 1.35, 0.0), (x - 0.35, 0.86), (x, 0.86), (x, 0.44), (x + 0.72, 0.44), (x + 0.72, 0.0)]
        for (xa, ya), (xb, yb) in zip(sec, sec[1:]):
            L = z1 - z0
            patch(b, [(xa, ya, z1), (xb, yb, z1), (xb, yb, z0), (xa, ya, z0)], 1, round(L / 3), uv=[(L, 0), (L, np.hypot(xb - xa, yb - ya)), (0, np.hypot(xb - xa, yb - ya)), (0, 0)], color=DECK, mat=WOOD)
        for z, order in ((z0, -1), (z1, 1)):
            v = [(x_, y_, z) for x_, y_ in sec]
            b.flat(v, [tuple(range(len(v)))[::-order]], color=(128, 96, 70), mat=WOOD)
    hoop(f, 9.7, -33.0, 1)
    hoop(f, -14.3, 31.8, -1)
    hoop(f, 3.5, 12.6, -1, wheels=True)
    # Two slim rails beside the steps on the river side
    for z in (-14.6, 14.8):
        for s in (0, 1.4):
            f.tube([(-20.4, 0.0, z + s), (-20.4, 0.95, z + s), (-23.2, 0.55, z + s), (-23.2, -0.4, z + s)], 0.022, sides=6, color=(150, 154, 156), mat=METAL)
    return b, f

