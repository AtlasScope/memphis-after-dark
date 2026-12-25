"""Stax Museum of American Soul Music and the Stax Music Academy, 926 East McLemore Avenue.

The museum stands on the studio's lot and rebuilds the front of the Capitol Theatre with its marquee. Roofs, the curved
gable, the marquee's plan and the lattice mast are measured in the lidar of 2017, fronts are drawn from photographs of
2005 to 2016. The academy's street side beyond the yellow part is not documented in them and is kept plain.
"""
from .kit import *  # noqa: F403

ZERO = 93.9 - NAVD  # the lidar tables were read from this height
TAN = dict(color=(160, 124, 92), mat=BRICK)
MIXED = dict(color=(134, 84, 66), mat=BRICK)
CREAM = dict(color=(214, 204, 178), mat=PAINT)
TRIM = dict(color=(222, 216, 200), mat=PAINT)
SHINGLE = dict(color=(62, 60, 58), mat=MATTE)
RED = dict(color=(196, 32, 40), mat=PAINT)
BLUE = dict(color=(28, 78, 158), mat=PAINT)
NEON = dict(mat=LAMP, prog=WITH_POWER)
SILVER = (188, 190, 190)


def hood(S, F, line, foot, top, eave, out, soffit=0.28):
    """Shingled slope with a white fascia over the shopfronts. line: plan points along the wall, left to right."""
    b = S.main
    a, z = np.asarray(line, float), offset(line, out)
    P = lambda q, y: np.stack([q[:, 0], np.broadcast_to(np.asarray(y, float), len(q)), -q[:, 1]], 1)
    quads(b, np.stack([P(z[:-1], eave), P(z[1:], eave), P(a[1:], top), P(a[:-1], top)], 1), **SHINGLE)
    quads(b, np.stack([P(z[:-1], eave - soffit), P(z[1:], eave - soffit), P(z[1:], eave), P(z[:-1], eave)], 1), **TRIM)
    quads(b, np.stack([P(z[1:], eave - soffit), P(z[:-1], eave - soffit), P(a[:-1], eave - soffit), P(a[1:], eave - soffit)], 1), ao=0.6, **CREAM)
    for q, r, turn in ((a[0], z[0], True), (a[-1], z[-1], False)):
        p = [up(q, eave - soffit), up(r, eave - soffit), up(r, eave), up(q, top)]
        quads(b, [p[::-1] if not turn else p], **CREAM)
        quads(b, [p if not turn else p[::-1]], **CREAM)
    for k in range(len(a) - 1):  # downlights in the soffit
        f = Face(b, S.fine, z[k], z[k + 1], 0.0)
        for s in f.row(3.2):
            c = np.array(f.plan(s, -out * 0.45))
            turned(S.fine, c, [(0.11, eave - soffit - 0.01), (0.0, eave - soffit - 0.012)], 8, inside=True, color=(255, 214, 160), mat=LAMP, light=3.0, prog=WITH_LAMPS)


def mission_gable(f, m):
    """The theatre's front: buff brick under a curved gable with white coping, three arched windows and a vent."""
    top = f.b
    half = [(5.05, 7.0), (5.05, 7.62), (3.6, 7.62), (3.55, 7.42), (3.0, 7.46), (2.55, 7.75), (2.25, 8.2), (1.98, 8.56), (1.98, 8.86), (1.5, 8.86), (1.32, 9.2), (0.95, 9.62), (0.5, 9.88), (0.0, 9.98)]
    line = [(m - s, h) for s, h in half] + [(m + s, h) for s, h in half[::-1][1:]]
    wall = shapely.Polygon([(m - 5.05, 2.6), *line, (m + 5.05, 2.6)][::-1])
    arch = lambda s, w, y0, y1: shapely.Polygon([(s - w / 2, y0), (s + w / 2, y0), *[(p[0], p[1]) for p in arc((s, y1 - w / 2), w / 2, 0, 180, 8)]])
    three = [arch(m - 0.62, 0.46, 6.2, 7.45), arch(m, 0.5, 6.2, 7.75), arch(m + 0.62, 0.46, 6.2, 7.45)]
    vent = arch(m, 0.42, 8.3, 9.2)
    f.cut(wall, [*three, vent], 0.18, **TAN)
    f.sheet(shapely.union_all([g.buffer(0.17, join_style="mitre") for g in three]).difference(shapely.union_all(three)), 0.05, 0.0, **TRIM)
    f.sheet(vent.buffer(0.09, join_style="mitre").difference(vent), 0.04, 0.0, fine=True, **TRIM)
    for g in three:
        x0, y0, x1, y1 = g.bounds
        f.pane(x0, x1, y0, y1, -0.17, (1, 4), bar=0.05, frame=(214, 210, 198), glass=(24, 26, 30), use=OFFICE, level=0.0, blinds=0.0)
    x0, y0, x1, y1 = vent.bounds
    f.wall(x0, x1, y0, y1, -0.17, color=(206, 202, 190), mat=PAINT, ao=0.7)
    f.blocks([(x0, x1, y, y + 0.05) for y in np.arange(y0 + 0.06, y1 - 0.05, 0.11)], -0.08, -0.17, faces="ftb", fine=True, **TRIM)
    # Coping: a white band that follows the curve, thicker where the gable steps.
    c = shapely.LineString(line[1:-1]).buffer(0.13, cap_style="flat", join_style="mitre", mitre_limit=2)
    f.sheet(c, 0.09, -0.36, **TRIM)
    back = Face(f.b, f.d, f.plan(m + 5.05, -0.32), f.plan(m - 5.05, -0.32), f.base)
    back.sheet(shapely.affinity.translate(shapely.affinity.scale(wall, -1, 1, origin=(m, 0)), 5.05 - m, 0).intersection(shapely.box(-1, 5.9, 12, 12)), 0.0, **TAN)
    side = [(m - 5.05, True), (m + 5.05, False)]
    for s, left in side:
        p, q = f.plan(s, 0.0), f.plan(s, -0.32)
        walls_ = Face(f.b, f.d, q, p, f.base) if left else Face(f.b, f.d, p, q, f.base)
        walls_.wall(0, walls_.L, 2.6, 7.62, 0.0, **TAN)
    return top


def marquee(S, f, m):
    """Three-cornered sign over the entrance: two letter boards in blue frames with red bulbs, STAX on top, the stack of records."""
    b, d = S.main, S.fine
    y0, y1 = f.base + 3.42, f.base + 5.38
    pts = [(m - 4.35, 0.0), (m - 0.42, 3.72), (m + 0.42, 3.72), (m + 4.35, 0.0)]
    plan = [f.plan(*p) for p in pts]
    lid(b, plan, y1 - 0.5, color=(150, 148, 142))
    under(b, plan, y0, color=(226, 222, 212), mat=PAINT, ao=0.75)
    # Bulbs under the ceiling: rows of clear lamps and one of red ones along the edge.
    area = shapely.Polygon(ccw([(p[0], p[1]) for p in pts])).buffer(-0.3)
    for i in range(12):
        for j in range(8):
            q = (m - 4.2 + i * 0.76, 0.3 + j * 0.46)
            if area.contains(shapely.Point(q)):
                turned(d, f.plan(*q), [(0.045, y0), (0.04, y0 - 0.07), (0.0, y0 - 0.09)][::-1], 5, color=(255, 214, 150), mat=LAMP, light=1.6, prog=WITH_POWER)
    words = ("SOULSVILLE", "U S A")
    for i, (p, q) in enumerate(zip(plan, plan[1:])):
        g = Face(b, d, p, q, y0)
        L, H = g.L, y1 - y0
        g.wall(0, L, 0, H, 0.0, **BLUE)
        g.blocks([(-0.05, L + 0.05, H - 0.1, H + 0.02), (-0.05, L + 0.05, -0.05, 0.04)], 0.09, -0.05, **TRIM)
        back = Face(b, d, q, p, y0)
        back.wall(0, L, H - 0.5, H, 0.12, color=(120, 122, 126), mat=PAINT)
        bulb = dict(color=(255, 40, 32), mat=LAMP, light=0.5, prog=WITH_POWER)
        if i == 1:  # the nose: white with bulbs down both edges
            g.wall(0.1, L - 0.1, 0.05, H - 0.12, 0.02, color=(226, 224, 220), mat=PAINT)
            for h in np.arange(0.12, H - 0.15, 0.155):
                g.studs(np.array([0.08, L - 0.08]), 0.085, h, h + 0.085, 0.1, 0.02, faces="flrtb", fine=True, **bulb)
            continue
        s0, s1 = 0.5, L - 0.5
        g.wall(s0, s1, 0.42, H - 0.12, 0.02, color=(238, 240, 240), mat=LAMP, light=0.05, prog=WITH_POWER)
        g.blocks([(s0, s1, h, h + 0.022) for h in np.arange(0.42, H - 0.1, 0.193)], 0.045, 0.02, faces="fb", fine=True, color=(120, 126, 130), mat=METAL)
        g.blocks([(s, s + 0.012, 0.42, H - 0.12) for s in np.linspace(s0, s1, 7)[1:-1]], 0.03, 0.02, faces="f", fine=True, color=(140, 146, 150), mat=METAL)
        for word, h in zip(words, (1.06, 0.62)):
            g.text(word, L / 2, h, 0.31, 0.03, "archivo-black", wide=s1 - s0 - 0.5, spacing=0.075, depth=0.035, color=(180, 26, 34), mat=PAINT)
        cols = np.concatenate([np.array([0.1, 0.24, 0.38]), L - np.array([0.1, 0.24, 0.38])])
        for h in np.linspace(0.5, H - 0.3, 8):
            g.studs(cols, 0.075, h - 0.037, h + 0.037, 0.075, 0.0, faces="flrtb", fine=True, **bulb)
        # The double zigzag at the foot makes a row of diamonds.
        n = 13
        x = np.linspace(0.42, L - 0.42, n * 2 + 1)
        for sign in (1, -1):
            z = shapely.LineString([(s, 0.22 + sign * (0.085 if k % 2 else -0.085)) for k, s in enumerate(x)])
            g.sheet(z.buffer(0.03, cap_style="flat", join_style="mitre", mitre_limit=2), 0.045, 0.0, color=(232, 236, 238), mat=PAINT)
            g.sheet(z.buffer(0.009, cap_style="flat", join_style="mitre", mitre_limit=2), 0.075, 0.045, fine=True, color=(196, 226, 255), light=2.6, **NEON)
        g.sheet(shapely.box(0.02, H - 0.17, L - 0.02, H - 0.145), 0.12, 0.09, fine=True, color=(150, 190, 255), light=2.0, **NEON)
        # STAX: channel letters with a double tube, standing on the edge.
        order = "STAX"
        w = (L - 1.35) / 4
        for k, ch in enumerate(order):
            c = (0.15 if i == 0 else 1.2) + w * (k + 0.5)
            shape, wide = letters(ch, 1.12, "archivo-black")
            shape = shapely.affinity.scale(shapely.affinity.translate(shape, c - wide / 2, H + 0.06), 0.94, 1, origin=(c, 0))
            g.sheet(shape, 0.06, -0.16, side=dict(color=(150, 24, 32)), **RED)
            tube = shape.buffer(-0.075).boundary.buffer(0.014, quad_segs=1)
            g.sheet(tube, 0.075, color=(255, 42, 34), light=3.6, **NEON)
            back.sheet(shapely.affinity.translate(shapely.affinity.scale(shape, -1, 1, origin=(0, 0)), L, 0), 0.16, color=(126, 26, 32), mat=PAINT)
            g.blocks([(c - 0.3, c - 0.26, H, H + 0.3), (c + 0.26, c + 0.3, H, H + 0.3)], -0.17, -0.21, fine=True, color=(70, 72, 74), mat=METAL)
    # A stack of discs at the corner, every one a little askew, under a tone arm in neon.
    c = np.array(f.plan(m, 3.42))
    turn = np.random.default_rng(1957)
    turned(b, c, [(0.12, y1 - 0.3), (0.12, y1 + 0.15)], 8, color=(30, 30, 32), mat=METAL)
    vinyl = dict(color=(26, 26, 29), mat=PAINT)
    for k in range(13):
        q = c + turn.normal(0, 0.035, 2)
        y = y1 + 0.12 + k * 0.112
        turned(b, q, [(0.46, y - 0.012), (0.55, y + 0.03), (0.55, y + 0.05), (0.46, y + 0.085), (0.0, y + 0.09)], 22, **vinyl)
        turned(d, q, [(0.553, y + 0.032), (0.553, y + 0.048)], 22, color=(120, 124, 128), mat=METAL)
    y = y1 + 0.12 + 13 * 0.112
    turned(b, c, [(0.19, y - 0.05), (0.0, y - 0.045)], 14, color=(226, 224, 216), mat=PAINT)
    turned(d, c, [(0.06, y - 0.05), (0.05, y + 0.12), (0.0, y + 0.13)], 6, color=(190, 60, 60), mat=PAINT)
    for k, (dx, dy) in enumerate(((0.62, 0.0), (0.5, 0.18), (0.66, 0.1))):
        o, r = f.right * dx, UP * (0.16 + 0.12 * k)
        p = np.array(up(c, y))
        d.tube([p - o + r, p + r * 1.15, p + o + r * (1.5 - 0.2 * k)], 0.012, sides=4, color=(150, 170, 190), mat=METAL)


def shopfront(f, s0, s1, h1, door=False, sign=None):
    """White framed bay between two brick piers: riser, glass, transom."""
    f.hollow(s0, s1, 0.05, h1, 0.28, sides="lrt", **TAN)
    out = -0.26
    f.wall(s0, s1, -1.5, 0.62, out + 0.05, **TAN)
    f.blocks([(s0, s1, 0.6, 0.72), (s0, s1, 2.62, 2.78)], out + 0.1, out, faces="ftb", **TRIM)
    look = dict(bar=0.075, frame=(222, 218, 206), glass=(26, 28, 30), shop=True, use=SHOP, level=0.018, cool=0.0)
    if door:
        m = (s0 + s1) / 2
        f.pane(s0, m - 0.5, 0.72, 2.62, out, (1, 1), **look)
        f.pane(m + 0.5, s1, 0.72, 2.62, out, (1, 1), **look)
        f.pane(m - 0.5, m + 0.5, 0.05, 2.62, out + 0.06, (1, 1), **(look | dict(bar=0.13)))
    else:
        f.pane(s0, s1, 0.72, 2.62, out, (3, 1), **look)
    f.pane(s0, s1, 2.78, h1, out, (4, 1), **(look | dict(blinds=0.0)))
    if sign:
        f.blocks([(s0 + 0.05, s1 - 0.05, 2.86, h1 - 0.08)], out + 0.2, out, color=(74, 38, 32), mat=PAINT)
        f.text("SATELLITE", (s0 + s1) / 2, 3.42, 0.34, out + 0.21, "josefin-sans", fine=True, wide=s1 - s0 - 1.0, weight=700, depth=0.0, color=(226, 214, 184))
        f.text("Record Shop", (s0 + s1) / 2, 3.06, 0.2, out + 0.21, "lobster", fine=True, wide=s1 - s0 - 1.2, depth=0.0, color=(226, 214, 184))


def museum(S):
    b, d = S.main, S.fine
    F = S.frame(2600.4, -3256.8, -1.82)
    y0 = 93.5 - NAVD
    S.on(y0)
    f = S.face(F(0, 0), F(50.35, 0), y0)
    ring = F.rect(0, 0, 50.35, 31.9)
    west, north, east = (S.face(p, q, y0) for p, q in ((F(0, 31.9), F(0, 0)), (F(50.35, 31.9), F(0, 31.9)), (F(50.35, 0), F(50.35, 31.9))))
    low, high = ZERO + 6.25 - y0, ZERO + 7.12 - y0
    # Blue glazed hall west of the theatre.
    f.blocks([(0, 1.45, -1.5, low)], 0.12, 0.0, **TAN)
    f.blocks([(0, 1.5, -1.5, 1.0)], 0.17, 0.0, color=(214, 200, 172), mat=STONE)
    f.wall(1.45, 13.3, -1.5, 0.22, 0.02, color=(150, 146, 138), mat=CONCRETE)
    f.wall(1.45, 13.3, 4.62, low, 0.0, **CREAM)
    grid = dict(bar=0.03, frame=(196, 198, 196), mirror=0.18, blinds=0.0, use=SHOP, shop=False, level=0.0)
    f.win(1.45, 13.3, 0.22, 4.62, 5, 10, dict(w=1.175, h=0.87, recess=0.03, glass=(16, 56, 132)) | grid, 0.0, color=(196, 198, 196), mat=METAL)
    for s0, s1 in ((8.6, 9.7), (10.95, 12.1)):
        f.blocks([(s0, s1, 0.1, 2.85)], 0.03, 0.0, color=(196, 198, 196), mat=METAL)
        f.pane(s0 + 0.03, s1 - 0.03, 0.12, 2.82, 0.035, (1, 1), bar=0.09, frame=(206, 208, 206), glass=(22, 25, 28), shop=True, use=SHOP, level=0.02, cool=0.0)
    hood(S, F, [F(0.02, 0.0), F(13.35, 0.0)], y0, ZERO + 6.12, ZERO + 4.62, 1.5)
    # The entrance under the marquee.
    m = 18.35
    mission_gable(f, m)
    f.hollow(m - 3.9, m + 4.55, -0.1, 3.4, 1.6, sides="lr", **TAN)
    f.blocks([(m - 5.05, m - 3.9, -1.5, 3.4), (m + 4.55, m + 5.05, -1.5, 3.4)], 0.0, -0.4, faces="flr", **TAN)
    f.blocks([(m - 5.08, m - 3.86, -1.5, 0.85), (m + 4.5, m + 5.1, -1.5, 0.75)], 0.06, 0.0, faces="flrt", color=(212, 206, 190), mat=STONE)
    f.wall(m - 3.9, m + 4.55, -1.5, 3.4, -1.6, color=(44, 34, 30), mat=PAINT)
    under(b, [f.plan(s, o) for s, o in ((m - 3.9, 0.0), (m + 4.55, 0.0), (m + 4.55, -1.6), (m - 3.9, -1.6))], y0 + 3.4, color=(222, 216, 204), mat=PAINT)
    f.blocks([(m - 5.05, m + 5.05, 2.6, 3.42)], 0.0, -0.3, faces="fb", **TAN)
    for s in (m - 3.05, m - 2.15):
        f.blocks([(s - 0.43, s + 0.43, 0.02, 2.3)], -1.52, -1.6, color=(62, 40, 30), mat=WOOD)
        f.sheet(shapely.Polygon([(s, 1.32), (s + 0.13, 1.55), (s, 1.78), (s - 0.13, 1.55)]), -1.51, fine=True, color=(196, 176, 130), mat=LAMP, light=0.03, prog=WITH_POWER)
        f.blocks([(s + 0.3, s + 0.34, 0.8, 1.6)], -1.46, -1.5, fine=True, color=(200, 200, 196), mat=METAL)
    f.pane(m - 3.6, m + 1.4, 2.4, 3.3, -1.55, (4, 1), bar=0.06, frame=(52, 40, 34), glass=(24, 22, 20), shop=True, use=SHOP, level=0.03, cool=0.0)
    # Ticket booth of glass block with rounded corners.
    booth = [(m - 1.5, -1.6), (m - 1.5, -0.72), *[(m - 1.05 + 0.45 * np.cos(a), -0.72 + 0.45 * np.sin(a)) for a in np.radians((150, 120, 90))], *[(m + 0.35 + 0.45 * np.cos(a), -0.72 + 0.45 * np.sin(a)) for a in np.radians((90, 60, 30))], (m + 0.8, -0.72), (m + 0.8, -1.6)]
    line = [f.plan(*p) for p in booth]
    block = dict(w=0.18, h=0.18, recess=0.02, bar=0.012, frame=(150, 160, 156), glass=(120, 142, 138), mirror=0.12, blinds=0.0, use=SHOP, shop=False, level=0.012, cool=1.0)
    for p, q in zip(line, line[1:]):
        g = Face(b, d, p, q, y0)
        n = max(1, int(round(g.L / 0.2)))
        g.win(0, g.L, 0.0, 1.2, 6, n, dict(bay=0.2, storey=0.2) | block, color=(140, 150, 146), mat=PAINT)
        g.pane(0, g.L, 1.28, 2.35, -0.06, (1, 1), bar=0.05, frame=(214, 208, 196), glass=(46, 46, 44), shop=True, use=SHOP, level=0.02, cool=0.0)
    lid(b, line, y0 + 1.28, color=(74, 54, 44), mat=WOOD)
    walls(b, line, y0 + 1.2, y0 + 1.28, color=(74, 54, 44), mat=WOOD)
    prism(b, line, y0 + 2.35, y0 + 3.4, top=False, bottom=True, color=(92, 112, 116), mat=PAINT)
    f.blocks([(m - 1.32, m - 0.08, 1.36, 2.95)], -0.2, -0.3, color=(226, 222, 212), mat=PAINT)
    for word, h, c in (("STAX", 2.46, 0.3), ("RECORD", 2.02, 0.2), ("CO.", 1.68, 0.2)):
        f.text(word, m - 0.7, h, c, -0.2, "josefin-sans", fine=True, weight=700, wide=1.0, depth=0.012, color=(170, 34, 40))
    f.blocks([(m + 1.4, m + 4.55, -0.05, 3.4)], -0.75, -1.6, **CREAM)
    f.blocks([(m + 2.2, m + 3.65, 0.75, 2.75)], -0.66, -0.75, color=(206, 208, 206), mat=METAL)
    f.wall(m + 2.29, m + 3.56, 0.84, 2.66, -0.655, color=(206, 204, 196), mat=LAMP, light=0.03, prog=WITH_POWER)
    f.text("SOULSVILLE", m + 2.93, 2.3, 0.16, -0.65, "anton", fine=True, wide=1.1, depth=0.0, color=(40, 38, 40))
    f.sheet(shapely.Point(m + 2.93, 1.55).buffer(0.46).difference(shapely.Point(m + 2.93, 1.55).buffer(0.06)), -0.65, fine=True, color=(40, 38, 40))
    f.sheet(shapely.Point(m + 2.93, 1.55).buffer(0.17).difference(shapely.Point(m + 2.93, 1.55).buffer(0.05)), -0.645, fine=True, color=(190, 60, 40))
    marquee(S, f, m)
    # Shops east of it: record shop first, then five bays to College Street.
    s = m + 5.05
    edges = np.linspace(s, 50.35, 8)
    h1 = 4.15
    for i, (p, q) in enumerate(zip(edges, edges[1:])):
        slope = 0.012 * (p - s)
        g = f.sub(p, q)
        g.base = y0 + slope
        g.blocks([(0, 0.42, -1.5, 5.4)], 0.0, -0.3, faces="fr", **TAN)
        g.blocks([(-0.04, 0.46, -1.5, 0.62)], 0.06, 0.0, faces="flrt", color=(212, 206, 190), mat=STONE)
        g.wall(0.42, g.L, h1, 5.4, 0.0, **TAN)
        shopfront(g, 0.42, g.L, h1, door=i in (0, 1, 4), sign=i == 0)
    f.blocks([(49.9, 50.35, -1.5, 6.0)], 0.02, 0.0, faces="fl", **TAN)
    e_ = east.sub(0, 15.2)
    e_.base = y0 + 0.4
    hood(S, F, [F(23.45, 0.0), F(50.35, 0.0), F(50.35, 15.2)], y0, ZERO + 7.1, ZERO + 5.45, 1.75)
    for i, p in enumerate(np.arange(0.3, 15.0, 3.7)):
        e_.blocks([(p - 0.3, p + 0.35, -1.5, 5.2)], 0.05, 0.0, faces="flr", **TAN)
        if i < 3:
            e_.pane(p + 0.4, p + 3.35, 0.75, 4.1, -0.12, (3, 2), bar=0.08, frame=(222, 218, 206), glass=(26, 28, 30), shop=True, use=SHOP, level=0.014, cool=0.0)
    e_.wall(0, 15.2, -1.5, 5.4, -0.13, **TAN)
    east.wall(15.2, 31.9, -1.5, ZERO + 6.3 - y0, 0.0, **MIXED)
    for p in (18.0, 23.5):
        east.pane(p, p + 1.1, 0.35, 2.6, 0.02, (1, 1), bar=0.09, frame=(92, 90, 86), glass=(70, 68, 64), shop=True, use=WAREHOUSE, level=0.0)
    # An oval board hangs over the pavement.
    p = f.at(m + 9.3, 3.35, 0.95)
    oval = shapely.affinity.scale(shapely.Point(0, 0).buffer(0.62), 1.0, 0.5)
    for turn in (1, -1):
        r = np.array(f.away) * -turn
        n = np.cross(r, UP)
        plate(b, oval, np.array(p) + n * 0.0, r, depth=0.05, side=dict(color=(70, 40, 34)), color=(74, 40, 34), mat=PAINT)
        plate(b, oval.buffer(-0.05), np.array(p) + n * 0.05, r, depth=0.004, color=(222, 210, 180), mat=PAINT)
        d.text("RECORDS", np.array(p) + n * 0.055 - UP * 0.06, right=r, up=UP, cap=0.17, font="alfa-slab-one", depth=0.0, color=(74, 40, 34))
    # Walls towards the yard and the academy.
    west.wall(0, 31.9, -1.5, ZERO + 6.3 - y0, 0.0, **MIXED)
    west.blocks([(0, 31.9, -1.5, 0.9)], 0.05, faces="ft", color=(206, 190, 162), mat=STONE)
    west.blocks([(s - 0.22, s + 0.22, 4.2, 4.75) for s in (6.0, 12.0, 18.0, 24.0)], 0.02, fine=True, color=(214, 200, 172), mat=STONE)
    north.wall(0, 50.35, -1.5, ZERO + 6.3 - y0, 0.0, **MIXED)
    for p, w in ((8.0, 3.0), (20.0, 1.2), (31.0, 1.2), (40.0, 2.4)):
        north.pane(p, p + w, 0.55, 3.0 if w > 2 else 2.7, 0.02, (1, 1), bar=0.09, frame=(92, 90, 86), glass=(96, 94, 90), shop=True, use=WAREHOUSE, level=0.0)
    # Roof, the screen round the machines, and the mast at its corner.
    white = dict(color=(186, 184, 178))
    deck(b, ring, ZERO + 5.86, ZERO + 6.3, 0.35, white, CREAM, TRIM, holes=[F.rect(6.0, 6.0, 27.6, 22.6)])
    f.b.beam(f.at(23.45, high, -0.2), f.at(50.35, high, -0.2), 0.4, 0.12, **TRIM)
    east.b.beam(east.at(0, high, -0.2), east.at(15.2, high, -0.2), 0.4, 0.12, **TRIM)
    for g, L in ((Face(b, d, f.plan(50.0, -0.4), f.plan(23.45, -0.4), y0), 26.55), (Face(b, d, east.plan(15.2, -0.4), east.plan(0.4, -0.4), y0), 14.8)):
        g.wall(0, L, ZERO + 5.86 - y0, high, 0.0, ao=0.8, **CREAM)
    grey = dict(color=(150, 148, 142), mat=CORRUGATED)
    inner, outer = F.rect(9.4, 6.3, 26.2, 22.3), F.rect(6.9, 6.0, 28.6, 22.6)
    y2, y3 = ZERO + 5.86, ZERO + 9.42
    lid(b, F.rect(6.0, 6.0, 27.6, 22.6), ZERO + 5.95, **white)
    walls(b, [p for p in inner[::-1]], y2, y3, **grey)
    q = [F(9.1, 6.0), F(26.5, 6.0), F(26.5, 22.6), F(9.1, 22.6)]
    wall = lambda i, j: Face(b, d, q[i], q[j], 0.0)
    for i, j in ((0, 1), (2, 3)):
        g = wall(i, j)
        g.wall(0, g.L, y2, y3, 0.0, **grey)
        g.b.beam(g.at(0, y3, -0.15), g.at(g.L, y3, -0.15), 0.36, 0.1, color=(196, 194, 188), mat=METAL)
        back = Face(b, d, g.plan(g.L, -0.3), g.plan(0, -0.3), 0.0)
        back.wall(0, g.L, y2, y3, 0.0, ao=0.7, **grey)
    for u, side in ((9.1, -1), (26.5, 1)):  # the screen's flanks lean outwards like a mansard
        a, c = (F(u, 22.6), F(u, 6.0)) if side < 0 else (F(u, 6.0), F(u, 22.6))
        a2, c2 = (F(u + side * 2.0, 22.6), F(u + side * 2.0, 6.0)) if side < 0 else (F(u + side * 2.0, 6.0), F(u + side * 2.0, 22.6))
        quads(b, [[up(a2, ZERO + 7.3), up(c2, ZERO + 7.3), up(c, y3), up(a, y3)], [up(a2, y2), up(c2, y2), up(c2, ZERO + 7.3), up(a2, ZERO + 7.3)], [up(c, y2), up(a, y2), up(a, y3), up(c, y3)]], **SHINGLE)
    for u in (14.2, 20.0):
        b.box(F.at(u, 15.5, ZERO + 7.2), (3.0, 2.4, 4.2), yaw=F.heading, color=(176, 178, 176), mat=PAINT)
        turned(d, F(u, 14.6), [(0.7, ZERO + 8.42), (0.7, ZERO + 8.6), (0.0, ZERO + 8.6)], 14, color=(120, 122, 122), mat=METAL)
        turned(d, F(u, 16.4), [(0.7, ZERO + 8.42), (0.7, ZERO + 8.6), (0.0, ZERO + 8.6)], 14, color=(120, 122, 122), mat=METAL)
    b.box(F.at(26.7, 6.3, ZERO + 8.6), (0.5, 4.9, 0.5), yaw=F.heading, **TAN)
    b.box(F.at(26.7, 6.3, ZERO + 11.1), (0.66, 0.14, 0.66), yaw=F.heading, **TRIM)
    S.place("stax-museum", "Stax Museum of American Soul Music", "Opened on 2 May 2003 on the site of Stax Records, which recorded in the old Capitol Theatre here until 1975. The studio was torn down in 1989; its front and marquee are rebuilt.",
            [F(0, 0), *[f.plan(*p) for p in ((m - 4.35, 0.0), (m - 0.42, 3.72), (m + 0.42, 3.72), (m + 4.35, 0.0))], F(50.35, 0), F(50.35, 31.9), F(0, 31.9)], y0, ZERO + 9.9)


def academy(S):
    """Stax Music Academy: a grey hall, the golden box with three banners, the blue lobby and a lattice mast."""
    b, d = S.main, S.fine
    F = S.frame(2519.8, -3255.6, -1.8)  # u east along the street, v north
    y0 = 91.75 - NAVD
    S.on(y0)
    h = lambda v: ZERO + v - y0  # from the lidar table to heights above this base
    grey, gold = dict(color=(120, 124, 128), mat=CORRUGATED), dict(color=(206, 142, 28), mat=CORRUGATED)
    blue, base = dict(color=(26, 84, 178), mat=CORRUGATED), dict(color=(126, 52, 44), mat=BRICK)
    roof = dict(color=(150, 152, 152))
    # The hall.
    hall = F.rect(0, 0, 48.0, 20.6)
    ff = S.faces(hall, y0)
    for g in ff:
        g.wall(0, g.L, -1.5, 1.0, 0.03, **base)
        g.blocks([(0, g.L, 1.0, 1.12)], 0.06, faces="ft", color=(206, 200, 188), mat=STONE)
        g.wall(0, g.L, 1.12, h(9.25), 0.0, **grey)
        g.blocks([(0, g.L, h(9.15), h(9.3))], 0.06, -0.05, color=(170, 174, 176), mat=METAL)
    deck(b, hall, ZERO + 8.2, ZERO + 9.25, 0.3, roof, grey)
    front, back = ff[0], ff[2]
    glass = dict(bar=0.06, frame=(176, 180, 182), glass=(22, 26, 30), mirror=0.1, use=SCHOOL, shop=False, blinds=0.25, level=0.012)
    for s in (1.6, 21.5, 26.5):
        front.pane(s, s + 4.0, 1.3, 7.2, 0.02, (4, 5), **glass)
        front.blocks([(s - 0.12, s, 1.2, 7.3), (s + 4.0, s + 4.12, 1.2, 7.3), (s - 0.12, s + 4.12, 7.2, 7.34)], 0.14, 0.0, color=(176, 180, 182), mat=METAL)
    for s in np.arange(3.0, 45.0, 7.0):
        back.pane(s, s + 4.2, 1.3, 4.4, 0.02, (4, 2), **glass)
        back.pane(s, s + 4.2, 5.6, 8.4, 0.02, (4, 2), **glass)
    for u0, u1, top, look in ((9.2, 19.8, 12.2, grey), (35.0, 44.0, 10.9, blue)):
        bay = F.rect(u0, -1.9, u1, 0.6)
        walls(b, bay, y0 - 1.5, y0 + 1.0, **base)
        walls(b, bay, y0 + 1.0, ZERO + top, **look)
        lid(b, bay, ZERO + top, **roof)
        g = S.face(F(u0, -1.9), F(u1, -1.9), y0)
        g.pane(0.6, u1 - u0 - 0.6, 1.3, h(top) - 1.2, 0.03, (6, 8), **glass)
        run(b, bay, [(0, 0), (0.12, 0), (0.12, 0.14), (0, 0.14)], ZERO + top - 0.1, closed=True, color=(176, 180, 182), mat=METAL)
    b.box(F.at(16.5, 11.5, ZERO + 9.4), (8.0, 2.4, 5.5), yaw=F.heading, color=(168, 170, 170), mat=PAINT)
    # The golden box, its long wall towards the forecourt.
    G = S.frame(2568.2, -3257.3, -1.8)
    box = G.rect(0, 0, 10.9, 28.4)
    gg = S.faces(box, y0 + 0.9)
    yb = y0 + 0.9
    t = lambda v: ZERO + v - yb
    for i, g in enumerate(gg):
        g.wall(0, g.L, -1.8, 0.95, 0.04, **base)
        g.wall(0, g.L, 0.95, t(7.5), 0.0, **gold)
        g.blocks([(0, g.L, t(7.12), t(7.5))], 0.09, -0.3, **gold)
    deck(b, box, ZERO + 6.35, ZERO + 7.5, 0.3, roof, gold)
    for g, S_ in ((gg[0], (2.2, 6.0)), (gg[1], (1.2, 4.7, 8.2))):
        for s in S_:
            g.pane(s, s + 2.3, 0.1, 5.4, 0.05, (3, 4), **(glass | dict(blinds=0.0, level=0.03)))
            g.blocks([(s - 0.09, s, 0.1, 5.45), (s + 2.3, s + 2.39, 0.1, 5.45), (s - 0.09, s + 2.39, 5.4, 5.5)], 0.1, 0.0, faces="flrtb", color=(196, 198, 198), mat=METAL)
    # Leaning steel frame before the street end.
    for s in (0.0, 5.45, 10.9):
        b.beam(gg[0].at(s, -0.3, 0.25), gg[0].at(s, t(9.6), 1.25), 0.2, 0.28, color=(182, 186, 188), mat=METAL)
    for k in range(1, 6):
        q = k / 6
        d.beam(gg[0].at(0, -0.3 + q * (t(9.6) + 0.3), 0.25 + q), gg[0].at(10.9, -0.3 + q * (t(9.6) + 0.3), 0.25 + q), 0.1, 0.1, color=(182, 186, 188), mat=METAL)
    east = gg[1]
    for s in (2.35, 5.85, 9.35):
        east.sheet(shapely.box(s - 0.72, 4.3, s + 0.72, 8.9), 0.62, 0.59, color=(120, 122, 126), mat=MATTE)
        back = Face(b, d, east.plan(s + 0.72, 0.585), east.plan(s - 0.72, 0.585), yb)
        back.wall(0, 1.44, 4.3, 8.9, 0.0, color=(104, 106, 110))
        east.text("stax", s, 8.1, 0.42, 0.63, "archivo-black", wide=1.2, depth=0.0, color=(236, 236, 232))
        for r in (0.45, 0.75, 1.05):
            ring = shapely.Point(s, 6.3).buffer(r + 0.035).difference(shapely.Point(s, 6.3).buffer(r)).intersection(shapely.box(s - 0.7, 4.32, s + 0.7, 7.9))
            east.sheet(ring, 0.632, fine=True, color=(200, 168, 84))
        east.sheet(shapely.Point(s, 5.9).buffer(0.16), 0.634, fine=True, color=(190, 44, 44))
        d.text("MUSIC ACADEMY", east.at(s + 0.52, 4.5, 0.63), right=UP, up=-np.array(east.right), cap=0.2, font="barlow", weight=700, align="left", spacing=0.05, depth=0.0, color=(232, 232, 230))
        for h0 in (4.3, 8.9):
            east.d.beam(east.at(s - 0.8, h0, 0.0), east.at(s - 0.8, h0, 0.66), 0.04, 0.04, color=(170, 172, 174), mat=METAL)
            east.d.beam(east.at(s + 0.8, h0, 0.0), east.at(s + 0.8, h0, 0.66), 0.04, 0.04, color=(170, 172, 174), mat=METAL)
    # The blue lobby with its canopy, and the covered way to the museum.
    L = S.frame(2579.2, -3246.0, -1.8)
    lobby = L.rect(0, 0, 10.9, 16.4)
    yl = y0 + 1.5
    for i, g in enumerate(S.faces(lobby, yl)):
        top = ZERO + 6.75 - yl
        g.wall(0, g.L, -1.8, 0.8, 0.03, **base)
        g.wall(0, g.L, 0.8, top, 0.0, **blue)
        g.blocks([(0, g.L, top - 0.1, top + 0.06)], 0.07, -0.25, color=(36, 96, 190), mat=METAL)
        if i in (0, 1):
            for s in (1.0, 4.4) if i == 0 else (1.2, 6.2, 11.2):
                g.pane(s, s + 2.6, 0.05 if i == 0 else 0.9, 2.95, 0.03, (3, 2), **(glass | dict(shop=True, use=SHOP, level=0.03)))
    deck(b, lobby, ZERO + 4.4, ZERO + 6.75, 0.3, roof, blue)
    way = [L(0.2, 0.0), L(0.2, -3.6), L(21.2, -4.6), L(21.2, 0.8), L(10.9, 0.4), L(10.9, 0.0)]
    steel = dict(color=(172, 178, 182), mat=METAL)
    prism(b, way, ZERO + 3.02, ZERO + 3.2, bottom=True, **steel)
    for u in (1.0, 6.0, 11.0, 16.0, 20.6):
        post(b, L(u, -3.2 - u * 0.045), y0 + 0.5, ZERO + 3.05, 0.09, 10, **steel)
    # The mast: four legs with lacing in brackets of square tube, twenty-four metres high.
    c = np.array([2582.3 - S.origin[0], -3248.2 - S.origin[1]])
    r = 0.62
    foot, top, mid = y0 + 0.4, ZERO + 24.3, ZERO + 6.6
    legs = [c + r * np.array(k) for k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for q in legs:
        b.beam(up(q, foot), up(q, top), 0.11, 0.11, up=(1, 0, 0), **steel)
    n = 15
    ys = np.linspace(mid, top, n + 1)
    for i in range(4):
        p, q = legs[i], legs[(i + 1) % 4]
        for k, (h0, h1) in enumerate(zip(ys, ys[1:])):
            b.beam(up(p, h1), up(q, h1), 0.055, 0.055, **steel)
            a, z = (p, q) if (k + i) % 2 else (q, p)
            b.beam(up(a, h0), up(z, h1), 0.05, 0.05, **steel)
    for i in range(4):  # splayed frames at the foot
        p, q = legs[i], c + (legs[i] - c) * 1.75
        b.beam(up(q, foot), up(q, mid), 0.16, 0.16, up=(1, 0, 0), **steel)
        for y in (mid - 0.1, mid - 1.5):
            b.beam(up(p, y), up(q, y), 0.12, 0.16, **steel)
        q2 = c + (legs[(i + 1) % 4] - c) * 1.75
        b.beam(up(q, mid), up(q2, mid), 0.12, 0.2, **steel)
    lamp(d, c, top + 0.25, 0.14, 0.6, (255, 60, 40), prog=WITH_POWER)
    # Red brick planter in the forecourt.
    wall = [L(1.2, -8.6), L(9.6, -8.9), L(10.2, -5.8)]
    for p, q in zip(wall, wall[1:]):
        b.beam(up(p, y0 + 1.15), up(q, y0 + 1.15), 0.4, 0.9, **base)
    S.place("stax-academy", "Stax Music Academy", "Music school for young people beside the museum, opened with it on the Soulsville campus; the lattice mast stands about 25 metres high.",
            [F(0, 0), F(48, 0), G(0, 0), G(10.9, 0), L(0, 0), L(10.9, 0), L(10.9, 16.4), L(0, 16.4), G(0, 28.4), F(48, 20.6), F(0, 20.6)], y0, ZERO + 9.3)


def build(S):
    museum(S)
    academy(S)
