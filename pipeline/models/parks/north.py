"""River Garden of 2018 below the bluff and Fourth Bluff Park on top of it.

Plan from the picture of June 2025, everything upright from photographs of the opening: three steel rooms with cedar slats on
stilts, joined by a net, nests woven from driftwood, hammocks, a dining pavilion, posts with bird houses.
"""
from .kit import *
from .play import stand

FRAME = (104, 120, 130)
SLAT = (138, 82, 54)
TEAL = (26, 128, 118)
BOARDS = (168, 142, 114)
ROPE, NET = (150, 132, 104), (34, 33, 34)
TWIG = (118, 94, 70)
STUMP, HEART = (92, 66, 46), (168, 122, 78)
BLUE, SKY, YELLOW = (30, 104, 176), (128, 192, 214), (222, 178, 44)
LED = (70, 170, 255)


def rope(f, pts, r=0.016, color=NET):
    for a, c in zip(pts, pts[1:]):
        f.beam(a, c, r * 2, r * 2, color=color, mat=MATTE)


def net(f, a, c, d, e, n, m, color=NET, r=0.014):
    """Diagonal mesh across a four-cornered opening."""
    a, c, d, e = [np.array(v, float) for v in (a, c, d, e)]
    P = lambda s, t: (a * (1 - s) + c * s) * (1 - t) + (e * (1 - s) + d * s) * t
    for i in range(n + 1):
        rope(f, [P(i / n, 0), P(i / n, 1)], r, color)
    for j in range(m + 1):
        rope(f, [P(0, j / m), P(1, j / m)], r, color)


def room(b, f, L=6.1, W=2.55, H=2.75, slats=(), rails=(), net_floor=0.0, glow=LED):
    """Steel frame with a teal ceiling, boards and walls of upright slats. Its long axis is z, y = 0 is the floor.

    slats: (side, z0, z1) with side -1 or 1; rails: ('mesh' or 'glass', side or end)."""
    k = dict(color=FRAME, mat=PAINT)
    w, l = W / 2, L / 2
    for x in (-w, w):
        for z in (-l, l):
            b.box((x, H / 2, z), (0.18, H, 0.18), skip=("+y", "-y"), **k)
        for y in (0.0, H):
            b.box((x, y, 0), (0.18, 0.20, L + 0.18), **k)
    for z in (-l, l):
        for y in (0.0, H):
            b.box((0, y, z), (W - 0.18, 0.20, 0.18), skip=("-x", "+x"), **k)
    b.box((0, H + 0.02, 0), (W - 0.1, 0.10, L - 0.1), skip=("-y",), color=(120, 134, 142), mat=CORRUGATED)
    quad(b, [(-w, H - 0.07, -l), (w, H - 0.07, -l), (w, H - 0.07, l), (-w, H - 0.07, l)], uv=[(0, 0), (0, W), (L, W), (L, 0)], color=TEAL, mat=CORRUGATED, ao=0.62, light=lit(TEAL, 0.5))
    z1 = l - net_floor
    quad(b, [(-w, 0.105, z1), (w, 0.105, z1), (w, 0.105, -l), (-w, 0.105, -l)], uv=[(0, z1 + l), (W, z1 + l), (W, 0), (0, 0)], color=BOARDS, mat=WOOD, ao=0.8)
    quad(b, [(-w, -0.09, -l), (w, -0.09, -l), (w, -0.09, z1), (-w, -0.09, z1)], color=(70, 72, 72), mat=PAINT, ao=0.5)
    if net_floor:
        net(f, (-w, 0.06, z1), (w, 0.06, z1), (w, 0.06, l), (-w, 0.06, l), 13, 14, ROPE, 0.013)
    for side, z0, z2 in slats:
        n = int((z2 - z0) / 0.205)
        for i in range(n):
            z = z0 + (i + 0.5) * (z2 - z0) / n
            tint = np.array(SLAT) * (0.88 + 0.06 * ((i * 5) % 4))
            b.box((side * w, H / 2, z), (0.05, H - 0.2, 0.14), skip=("+y", "-y"), color=tint, mat=PAINT)
        f.box((side * (w - 0.06), 1.0, (z0 + z2) / 2), (0.05, 0.09, z2 - z0), color=np.array(SLAT) * 0.9, mat=PAINT)
    for kind, where, z0, z2 in rails:
        a, c = ((where * w, 0, z0), (where * w, 0, z2)) if abs(where) == 1 else ((-w, 0, np.sign(where) * l), (w, 0, np.sign(where) * l))
        a, c = np.array(a, float), np.array(c, float)
        b.beam(a + [0, 1.08, 0], c + [0, 1.08, 0], 0.06, 0.06, **k)
        if kind == "glass":
            quad(b, [a + [0, 0.18, 0], c + [0, 0.18, 0], c + [0, 1.0, 0], a + [0, 1.0, 0]], both=True, color=(186, 196, 198), mat=PAINT)
        else:
            net(f, a + [0, 0.15, 0], c + [0, 0.15, 0], c + [0, 1.05, 0], a + [0, 1.05, 0], max(2, int(np.linalg.norm(c - a) / 0.16)), 6, FRAME, 0.007)
    for x in (-w + 0.12, w - 0.12):  # light strips that turn blue and green after dark
        b.box((x, H - 0.12, 0), (0.03, 0.03, L - 0.5), color=glow, mat=LAMP, light=1.5, prog=WITH_LAMPS)
    for x in (-0.55, 0.55):
        b.box((x, 0.50, -l * 0.35), (0.38, 0.09, 1.9), color=(170, 112, 62), mat=PAINT)
        for z in (-0.7, 0.7):
            b.box((x, 0.28, -l * 0.35 + z), (0.26, 0.36, 0.14), color=(150, 96, 54), mat=PAINT)


def nest(b, f, r, h, seed, gap=0.0, rows=9):
    """Ring of branches laid crosswise. gap: how much of the ring stays open, in radians."""
    rng = np.random.default_rng(seed)
    a0, a1 = gap / 2, 2 * np.pi - gap / 2
    n = 18
    ang = np.linspace(a0, a1, n + 1)
    prof = lambda t: r * (0.90 + 0.16 * t)
    for i in range(n):
        for t0, t1 in ((0.0, 0.5), (0.5, 1.0)):
            v = [(prof(t) * np.cos(a), h * t * (0.92 + 0.08 * np.cos(3 * a)), prof(t) * np.sin(a)) for t, a in ((t0, ang[i]), (t0, ang[i + 1]), (t1, ang[i + 1]), (t1, ang[i]))]
            quad(b, v, both=True, color=np.array(TWIG) * rng.uniform(0.55, 0.8), mat=WOOD, ao=0.6)
    for k in range(rows):
        for i in range(12):
            t = (k + rng.uniform(0.0, 0.9)) / rows
            a = rng.uniform(a0, a1 - 0.35)
            s = rng.uniform(0.35, 0.8)
            s = min(s, a1 - a)
            o = rng.choice([-1, 1]) * rng.uniform(0.02, 0.09)
            pts = [((prof(t) + o + 0.03 * np.sin(4 * u)) * np.cos(a + s * u), h * t + rng.uniform(-0.05, 0.05), (prof(t) + o) * np.sin(a + s * u)) for u in (0, 0.5, 1)]
            f.tube(pts, [rng.uniform(0.025, 0.05)] * 3, sides=4, color=np.array(TWIG) * rng.uniform(0.8, 1.35), mat=MATTE)


def stump(b, x, z, r, h, y=0.0):
    b.lathe([(r * 1.06, 0), (r, h * 0.4), (r * 0.98, h)], center=(x, y, z), sides=9, color=STUMP, mat=WOOD)
    b.lathe([(r * 0.98, h), (0.0, h + 0.004)], center=(x, y, z), sides=9, color=HEART, mat=MATTE)


def hammock(f, x, y, z, seed, color=(104, 170, 44)):
    """Hanging chair of striped cloth."""
    top = np.array([x, y, z])
    a = seed * 1.3
    d = np.array([np.cos(a), 0, np.sin(a)])
    for s in (-1, 1):
        f.beam(top, top + d * s * 0.45 - [0, 0.42, 0], 0.02, 0.02, color=(206, 198, 176), mat=MATTE)
    f.beam(top - d * 0.45 - [0, 0.42, 0], top + d * 0.45 - [0, 0.42, 0], 0.045, 0.045, color=(150, 104, 62), mat=PAINT)
    o = np.array([-d[2], 0, d[0]])
    m = 7
    g = []
    for i in range(m):
        u = i / (m - 1) * 2 - 1
        row = []
        for j in range(5):
            v = j / 4 * 2 - 1
            drop = 0.55 + 1.05 * (1 - abs(u) ** 2.2)
            row.append(top + d * u * 0.42 * (1 - 0.25 * abs(v)) + o * v * 0.34 * (1 - abs(u) ** 2.5) - [0, drop - 0.16 * v * v, 0])
        g.append(row)
    for flip in (False, True):
        cloth(f, np.array(g), flip=flip, color=color, mat=MATTE)


def umbrella(b, color=(0, 124, 134)):
    m = b
    n = 8
    for k in range(n):
        a, c = 2 * np.pi * k / n, 2 * np.pi * (k + 1) / n
        p = [(0, 2.85, 0), (1.42 * np.cos(c), 2.28, 1.42 * np.sin(c)), (1.42 * np.cos(a), 2.28, 1.42 * np.sin(a))]
        nrm = np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0]))
        quad(m, p if nrm[1] > 0 else p[::-1], both=True, color=np.array(color) * (1.0 if k % 2 else 0.93), mat=MATTE)
        q = [(1.42 * np.cos(a), 2.28, 1.42 * np.sin(a)), (1.42 * np.cos(c), 2.28, 1.42 * np.sin(c)), (1.40 * np.cos(c), 2.12, 1.40 * np.sin(c)), (1.40 * np.cos(a), 2.12, 1.40 * np.sin(a))]
        quad(m, q, both=True, color=np.array(color) * 0.9, mat=MATTE)
    m.tube([(0, 0, 0), (0, 2.85, 0)], 0.024, sides=6, color=(200, 200, 196), mat=METAL)


def treehouse(b, f, site):
    g = lambda e, n: ground((e, n))
    # The high room: 2.75 m above the ground on raking tubes
    e, n, turn = 432.2, 301.7, 54.0
    y = g(e, n) + 2.8
    m, h = MeshBuilder("high"), MeshBuilder("high-fine")
    room(m, h, slats=((-1, -1.2, 2.95), (1, -1.7, 1.6)), rails=(("glass", 2, 0, 0), ("mesh", 1, 1.6, 2.95), ("mesh", -1, -2.95, -1.2)))
    for x, z in ((-1.1, -2.6), (1.1, -2.6), (-1.1, 0), (1.1, 0), (-1.1, 2.6), (1.1, 2.6)):
        m.tube([(x * 0.92, -0.05, z), (x * (1.12 + 0.1 * (z > 0)), -3.1, z * 1.05)], 0.085, sides=8, caps=False, color=(134, 138, 138), mat=METAL)
    for k, (x, z) in enumerate(((-0.5, -1.7), (0.55, -0.4), (-0.45, 1.0), (0.5, 2.1))):
        hammock(h, x, -0.12, z, k)
    place(b, m, e, n, y, turn, site)
    place(f, h, e, n, y, turn, site)
    # Two low rooms side by side
    for (e, n), slats, rails, gap in (
        ((433.8, 310.4), ((-1, -2.9, 1.4), (1, 0.4, 2.9)), (("mesh", -2, 0, 0), ("mesh", -1, 1.4, 2.95)), 0.0),
        ((438.6, 308.2), ((1, -1.3, 2.9), (-1, 1.0, 2.9)), (("mesh", -2, 0, 0),), 0.0),
    ):
        m, h = MeshBuilder("low"), MeshBuilder("low-fine")
        # The long axis z points along the heading of the room, south end at +z
        room(m, h, slats=slats, rails=rails, net_floor=1.9 if e < 435 else 0.0, glow=(60, 235, 150) if e > 435 else LED)
        for x in (-1.1, 1.1):
            for z in (-2.7, 0, 2.7):
                m.box((x, -0.62, z), (0.14, 1.1, 0.14), skip=("+y", "-y"), color=FRAME, mat=PAINT)
        y = g(e, n) + 1.05
        place(b, m, e, n, y, 327.4, site)
        place(f, h, e, n, y, 327.4, site)
    # Net between low and high: a hanging trough of black rope
    p0, p1 = np.array(site.p(434.9, 303.8, g(432.2, 301.7) + 2.85)), np.array(site.p(435.6, 307.6, g(433.8, 310.4) + 1.12))
    d = (p1 - p0) * [1, 0, 1]
    d /= np.linalg.norm(d)
    s = np.array([-d[2], 0, d[0]])
    rings = []
    for t in np.linspace(0, 1, 15):
        c = p0 * (1 - t) + p1 * t - [0, 0.75 * 4 * t * (1 - t) * 0.6, 0]
        rings.append([c + s * 1.02 * np.sin(a) + np.array([0, 1.02 - 1.02 * np.cos(a), 0]) for a in np.linspace(-2.0, 2.0, 13)])
    rings = np.array(rings)
    for i in range(0, 15):
        rope(f, rings[i], 0.012)
    for j in range(13):
        rope(f, rings[:, j], 0.012 if j not in (0, 12) else 0.028)
    # Steps of sawn stone at the south end of the eastern room, rails of steel
    a = np.radians(147.4)
    way, side = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    end = np.array([438.6, 308.2]) + way * 3.15
    y = g(438.6, 308.2) + 1.10
    for k in range(5):
        for j in range(4):
            c = end + way * (0.22 + 0.36 * k) + side * (j - 1.5) * 0.62
            top = y - 0.19 * (k + 1)
            x, hh, z = site.p(*c, top)
            block(b, (x, hh - 0.45, z), (0.60, 0.90, 0.40), 147.4 - 0, seed=600 + k * 7 + j, color=(166, 152, 112), rough=0.012)
    for o in (-0.62, 0.62):
        q = [end + side * o, end + side * o + way * 1.9]
        h0, h1 = y + 0.92, y + 0.02
        b.tube([site.p(*q[0], h0), site.p(*q[1], h1), site.p(*q[1], h1 - 0.95)], 0.024, sides=6, color=(150, 156, 158), mat=METAL)
        b.tube([site.p(*q[0], h0), site.p(*q[0], h0 - 0.95)], 0.024, sides=6, color=(150, 156, 158), mat=METAL)
    # Ramp beside it with rails of steel mesh, and the frame that marks its foot
    lo, hi = np.array([443.6, 303.6]), np.array([439.1, 311.6])
    y0, y1 = g(*lo) + 0.04, g(438.6, 308.2) + 1.12
    d2 = (hi - lo) / np.linalg.norm(hi - lo)
    s2 = np.array([d2[1], -d2[0]])
    P = lambda q, h: site.p(*q, h)
    deck = [(lo, y0), (hi, y1)]
    for o in (0,):
        v = [P(lo - s2 * 0.75, y0), P(lo + s2 * 0.75, y0), P(hi + s2 * 0.75, y1), P(hi - s2 * 0.75, y1)]
        quad(b, v, uv=[(0, 0), (1.5, 0), (1.5, 9), (0, 9)], color=(150, 144, 134), mat=CONCRETE)
        quad(b, v[::-1], color=(70, 72, 72), mat=PAINT, ao=0.5)
    for o in (-0.78, 0.78):
        a_, c_ = np.array(P(lo + s2 * o, y0)), np.array(P(hi + s2 * o, y1))
        b.beam(a_ - [0, 0.08, 0], c_ - [0, 0.08, 0], 0.06, 0.20, color=FRAME, mat=PAINT)
        b.beam(a_ + [0, 1.02, 0], c_ + [0, 1.02, 0], 0.05, 0.05, color=FRAME, mat=PAINT)
        net(f, a_ + [0, 0.12, 0], c_ + [0, 0.12, 0], c_ + [0, 0.95, 0], a_ + [0, 0.95, 0], 44, 6, FRAME, 0.006)
        for t in np.linspace(0, 1, 6):
            q = a_ * (1 - t) + c_ * t
            b.beam(q + [0, 1.02, 0], q - [0, 0.1 + 1.0 * t, 0], 0.06, 0.06, up=(1, 0, 0), color=FRAME, mat=PAINT)
    land = np.array([438.0, 312.3])
    ring = [hi - s2 * 0.75, hi + s2 * 0.75, hi + s2 * 0.75 + d2 * 1.6, land + np.array([-2.2, 0.2]), np.array([436.3, 311.0]), np.array([437.6, 311.4])]
    x = shapely.Polygon(site.ring(ring)).convex_hull
    b.prism(x, y1 - 0.2 - site.y, y1 - site.y, bottom=True, color=BOARDS, mat=PAINT)


def bird_houses(b, f, site):
    rng = np.random.default_rng(118)
    spots = [(459.8, 250.3), (459.9, 248.6), (459.7, 247.6), (459.5, 246.4), (451.0, 241.8), (451.5, 241.0), (450.5, 240.0), (450.0, 239.2), (449.9, 238.0), (450.2, 236.9), (450.8, 236.2), (456.6, 246.0), (455.2, 244.4), (453.6, 243.2)]
    colors = [BLUE, SKY, YELLOW, (36, 146, 176), SKY, YELLOW, BLUE]
    for k, (e, n) in enumerate(spots):
        h = rng.uniform(2.9, 4.9)
        m = MeshBuilder("bird")
        m.box((0, h / 2, 0), (0.15, h, 0.15), skip=("-y",), color=colors[k % 7], mat=PAINT)
        w = (178, 132, 86)
        m.box((0, h + 0.16, 0), (0.24, 0.32, 0.24), color=w, mat=PAINT)
        for s in (-1, 1):
            m.beam((0, h + 0.42, 0), (s * 0.20, h + 0.27, 0), 0.34, 0.025, up=(0, 1, 0), caps=True, color=(126, 92, 62), mat=PAINT)
        m.tube([(0, h + 0.2, -0.121), (0, h + 0.2, -0.125)], 0.032, sides=8, color=(20, 18, 16), mat=MATTE)
        stand(b, m, site, e, n, rng.uniform(0, 360))


def dining(b, f, site):
    """Pavilion for meals: a long steel frame with open beams and strings of bulbs over two tables."""
    from .pavilions import cafe_set, long_table

    e, n, turn = 444.2, 292.3, 59.0
    m, h = MeshBuilder("dining"), MeshBuilder("dining-fine")
    k = dict(color=FRAME, mat=PAINT)
    W, L, H = 4.9, 12.0, 3.05
    for x in (-W / 2, W / 2):
        for z in (-L / 2, -L / 6, L / 6, L / 2):
            m.box((x, H / 2, z), (0.18, H, 0.18), skip=("-y", "+y"), **k)
        m.box((x, H, 0), (0.18, 0.24, L + 0.18), **k)
    for z in (-L / 2, -L / 6, L / 6, L / 2):
        m.box((0, H, z), (W - 0.18, 0.24, 0.18), skip=("-x", "+x"), **k)
    for z in np.arange(-L / 2 + 0.5, L / 2, 0.5):
        m.box((0, H + 0.02, z), (W - 0.2, 0.10, 0.05), color=TEAL, mat=PAINT)
    m.box((0, 0.03, 0), (W + 1.2, 0.10, L + 1.2), skip=("-y",), color=(176, 170, 158), mat=CONCRETE)
    for x in (-1.6, 1.6):
        for z0, z1 in ((-L / 2, -L / 6), (-L / 6, L / 6), (L / 6, L / 2)):
            for t in np.linspace(0.06, 0.94, 8):
                z = z0 + (z1 - z0) * t
                y = H - 0.18 - 0.34 * 4 * t * (1 - t)
                m.box((x, y, z), (0.07, 0.09, 0.07), color=(255, 206, 136), mat=LAMP, light=3.0, prog=WITH_LAMPS)
            rope(h, [(x, H - 0.13 - 0.34 * 4 * t * (1 - t), z0 + (z1 - z0) * t) for t in np.linspace(0, 1, 9)], 0.008, (20, 20, 20))
    for z in (-3.3, 2.6):
        t = long_table(4.4, color=(150, 104, 64))
        m.merge(t, offset=(0, 0.08, z))
    stand(b, m, site, e, n, turn, 0.0)
    stand(f, h, site, e, n, turn, 0.0)
    teal, gold = cafe_set((0, 122, 130)), cafe_set((206, 152, 24))
    shade = MeshBuilder("umbrella")
    umbrella(shade)
    for i, (e, n) in enumerate(((442.4, 316.4), (444.4, 315.2), (448.8, 318.8), (456.0, 294.0), (450.2, 299.4), (437.0, 288.6), (434.0, 284.8), (430.4, 291.4), (426.0, 285.5))):
        stand(f, teal if i % 3 else gold, site, e, n, 40 * i)
        if i in (0, 1, 2, 3, 6):
            stand(b, shade, site, e, n, 25 * i)
    # Fire bowl in a ring of stones with stumps to sit on
    c = (432.2, 287.6)
    m = MeshBuilder("fire")
    m.lathe([(0.16, 0.16), (0.52, 0.34), (0.62, 0.58), (0.58, 0.58), (0.44, 0.40), (0.0, 0.32)], sides=16, color=(34, 32, 32), mat=METAL)
    for a in range(4):
        m.box((0.36 * np.cos(a * 1.57), 0.14, 0.36 * np.sin(a * 1.57)), (0.06, 0.3, 0.06), color=(30, 30, 30), mat=PAINT)
    rng = np.random.default_rng(18)
    for k in range(34):
        a, r = rng.uniform(0, 6.283), rng.uniform(0.62, 1.15)
        boulder(m, (r * np.cos(a), 0.05, r * np.sin(a)), (0.24, 0.16, 0.2), 800 + k, color=(150, 144, 132), facets=0)
    stand(b, m, site, *c, 0)
    for k in range(6):
        a = k * 1.047 + 0.3
        x, y, z = site.on(c[0] + 2.0 * np.cos(a), c[1] + 2.0 * np.sin(a))
        stump(b, x, z, 0.24, 0.44, y)
    # Blue sail over a small deck
    m = MeshBuilder("sail")
    m.box((0, 0.08, 0), (4.4, 0.16, 4.0), skip=("-y",), color=(150, 126, 98), mat=PAINT)
    tips = [np.array([-2.5, 3.0, -2.0]), np.array([2.5, 2.7, -2.0]), np.array([0.2, 2.5, 2.6])]
    for t in tips:
        m.beam((t[0] * 0.86, 0, t[2] * 0.86), t * [1, 1.02, 1], 0.12, 0.12, color=(176, 142, 96), mat=PAINT)
    mid = sum(tips) / 3 - [0, 0.35, 0]
    for i in range(3):
        a, c_ = tips[i], tips[(i + 1) % 3]
        e_ = (a + c_) / 2 * 0.86 + mid * 0.14
        for tri in ((a, e_, mid), (e_, c_, mid)):
            nrm = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            quad(m, tri if nrm[1] > 0 else tri[::-1], both=True, color=(20, 74, 170), mat=MATTE)
    stand(b, m, site, 425.2, 289.2, 20)


def garden(b, f, site):
    treehouse(b, f, site)
    # Raised nest beside the high room, on raking logs
    g0 = ground((431.4, 305.6))
    m, h = MeshBuilder("nest"), MeshBuilder("nest-fine")
    nest(m, h, 1.85, 1.15, 21, rows=9)
    m.lathe([(1.7, 0.1), (0.0, 0.1)], sides=16, color=(150, 118, 84), mat=WOOD)
    m.lathe([(1.7, 0.04), (0.0, 0.0)], sides=16, color=(80, 62, 46), mat=WOOD)
    for k in range(7):
        a = k * 0.9 + 0.2
        m.tube([(1.25 * np.cos(a), 0.05, 1.25 * np.sin(a)), (1.55 * np.cos(a + 0.12), -2.7, 1.55 * np.sin(a + 0.12))], [0.09, 0.12], sides=6, caps=False, color=(120, 100, 80), mat=WOOD)
    place(b, m, 431.4, 305.6, g0 + 2.5, 0, site)
    place(f, h, 431.4, 305.6, g0 + 2.5, 0, site)
    for e, n, r, gap, turn, seed in ((452.8, 308.4, 2.1, 2.2, 200, 31), (437.4, 299.4, 1.6, 1.7, 20, 32), (424.0, 304.2, 1.5, 2.0, 100, 33)):
        m, h = MeshBuilder("low nest"), MeshBuilder("low nest-fine")
        nest(m, h, r, 0.85, seed, gap=gap, rows=8)
        for k in range(3):
            stump(m, 0.7 * r * np.cos(k * 2.0 + 2), 0.5 * r * np.sin(k * 2.0 + 2), 0.24, 0.45)
        stand(b, m, site, e, n, turn)
        stand(f, h, site, e, n, turn)
    bird_houses(b, f, site)
    dining(b, f, site)
    rng = np.random.default_rng(2018)
    line = shapely.LineString([(431.0, 314.6), (437.0, 316.6), (444.6, 310.8), (448.8, 304.8), (441.0, 299.6), (436.2, 297.4), (430.6, 299.0), (429.8, 306.0)])
    for k in range(20):
        p = np.array(line.interpolate(rng.uniform(0, line.length)).coords[0]) + rng.normal(0, 0.4, 2)
        s = rng.uniform(0.5, 1.15)
        boulder(b, site.on(*p, s * 0.18), (s * 1.3, s * 0.75, s), 900 + k, color=(168, 154, 132))
    # Two swinging benches that face the river
    from .play import swings

    for e, n in ((417.4, 283.0), (412.6, 266.0)):
        m, h = MeshBuilder("swing"), MeshBuilder("swing-fine")
        swings(m, h, 1)
        stand(b, m, site, e, n, 286)
        stand(f, h, site, e, n, 286)


def bluff_park(b, f, site):
    """Paved square under the trees with loose tables, and the long low wall towards the river."""
    from .pavilions import cafe_set, picnic

    a, c = np.array([513.7, 223.6]), np.array([520.4, 236.6])
    d = (c - a) / np.linalg.norm(c - a)
    m = (a + c) / 2
    top = max(ground(a), ground(c), ground(m)) + 0.52
    x, y, z = site.p(*m, top)
    turn = np.arctan2(d[0], d[1])
    b.box((x, y - 0.6, z), (1.05, 1.2, np.linalg.norm(c - a)), yaw=turn, color=(182, 172, 152), mat=STONE)
    b.box((x, y + 0.05, z), (1.25, 0.12, np.linalg.norm(c - a) + 0.2), yaw=turn, color=(196, 188, 170), mat=CONCRETE)
    sets = [cafe_set((0, 122, 130)), cafe_set((206, 152, 24)), cafe_set((60, 62, 64))]
    for k, (e, n) in enumerate(((527.2, 228.2), (531.0, 230.0), (537.6, 224.6), (536.4, 221.4), (528.8, 220.2), (524.4, 225.6), (533.0, 226.4))):
        stand(b if k % 2 else f, sets[k % 3], site, e, n, 37 * k)
    t = picnic(2.4, top=(134, 104, 78))
    for k, (e, n, turn) in enumerate(((541.6, 214.8, 25), (547.0, 209.0, 40), (529.6, 252.6, 110), (541.0, 244.2, 70))):
        stand(b, t, site, e, n, turn)


def build(site):
    b, f = MeshBuilder("north"), MeshBuilder("north-fine")
    garden(b, f, site)
    bluff_park(b, f, site)
    return b, f
