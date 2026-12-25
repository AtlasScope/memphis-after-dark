"""Around the south end of Main Street: ARRIVE, the fire station, the Powerhouse cinema, the farmers market, Artspace and its
old warehouse, the South Line flats, Central BBQ and the brewery on B.B. King Boulevard."""
from southmain.kit import *  # noqa: F403
from southmain.site import landmark
from southmain.row import front

CREAM = stone(196, 188, 168)
STEEL = paint(40, 42, 46)


@landmark("arrive", "station")
def arrive(p):
    """Warehouse of about 1915, a hotel since 2019. u northwards along Main Street, v westwards along Butler Avenue."""
    wall = brick(118, 66, 52)
    white = dict(color=(214, 211, 202), mat=PAINT)
    top, st = 18.3, 3.08
    f, side = p.face((0, 0), (15.8, 0)), p.face((15.8, 0), (15.8, 50.0))
    # Main Street: three white arches through four storeys over a brick ground floor.
    C, w, spring, rise = (2.95, 7.9, 12.85), 3.7, 15.4, 1.55
    shapes = [arch_shape(c, w, 5.15, spring + rise, rise, 10) for c in C]
    f.cut(shapes, 4.95, top, 0.5, reveal=white, **wall)
    for c, g in zip(C, shapes):
        ring = g.buffer(0.42, join_style="mitre", mitre_limit=2).difference(g).intersection(box(0, 5.15, f.L, 20))
        f.sheet(ring, 0.12, 0.0, light=lambda x: 0.0013 * np.exp(-(x[:, 1] - 5) / 8.0) + 0.0002, prog=WITH_LAMPS, **white)
        for k in range(4):
            y = 5.15 + st * k
            f.blocks([(c - w / 2, c + w / 2, y, y + 0.55)], -0.32, -0.45, faces="ft", **tone(wall, 0.8))
            glass(f, c - w / 2, c + w / 2, y + 0.55, y + st if k < 3 else spring + rise, -0.42, 4, 3 if k < 3 else 4, STEEL["color"], NIGHT, use=HOTEL, level=0.015, blinds=0.35)
    ground(f, [(c - 1.9, c + 1.9, 4.0, kinds, dict(depth=0.5, transom=0.9, lights=4, frame=STEEL["color"], stall=wall, use=SHOP, level=0.013, blinds=0.1)) for c, kinds in zip(C, ([("g", 1), ("D", 1), ("g", 1)], [("G", 1), ("D", 1.1), ("G", 1)], [("g", 1), ("g", 1)]))], 4.45, wall)
    trim(f, wall, white)
    canopy(f, 5.6, 10.2, 3.55, 1.4, 0.2, STEEL, rods=2, lamps=3)
    f.text("HUSTLE & DOUGH", 2.95, 3.62, 0.24, 0.12, "josefin-sans", weight=700, fine=True, color=(255, 246, 232), mat=LAMP, light=0.6, prog=WITH_POWER, depth=0.03, curve=2)
    f.blocks([(1.35, 4.55, 3.5, 3.98)], 0.1, faces="flrtb", **BLACK)
    # Wide eave on wooden brackets.
    for g, s0, s1 in ((f, -0.9, f.L + 0.9), (side, -0.9, 8.0)):
        g.blocks([(s0, s1, top + 0.42, top + 0.7)], 1.15, -0.4, faces="flrtb", soft=0.45, color=(92, 78, 62), mat=PAINT)
        g.studs(np.arange(s0 + 0.5, s1, 0.95), 0.13, top - 0.1, top + 0.42, 1.0, faces="flrb", color=(84, 66, 50), mat=WOOD)
        g.wall(max(s0, 0), min(s1, g.L), top, top + 0.45, 0.0, **wall)
    blade(p, f, 15.45, 8.2, 17.9, 1.3, 0.34, paint(14, 20, 24), "ARRIVE", dict(color=(255, 226, 222), mat=LAMP), cap=1.05, font="league-gothic", kcd=2.0, out=0.3, upright=True)
    a, c = np.array(f.plan(15.45, 0.3)), np.array(f.plan(15.45, 1.6))
    for i, (q, r) in ((-1, (a, c)), (1, (c, a))):
        g = Face(p.d, p.d, q + f.t * 0.18 * i, r + f.t * 0.18 * i)
        g.d.tube([g.at(x, y, 0.03) for x, y in ((0.06, 9.6), (0.06, 16.75), (1.24, 16.75), (1.24, 9.6), (0.06, 9.6))], 0.022, sides=5, caps=False, color=(90, 236, 244), mat=LAMP, light=3.0, prog=WITH_POWER)
        neon(g, "Hotel", 0.65, 8.7, 0.36, (100, 255, 156), 3.0, "pacifico", out=0.03, tube=0.014, wide=1.1, curve=2)
        g.sheet(shapely.union_all([shapely.LineString([(0.65, 16.95), (0.65 + 0.5 * np.cos(t), 16.95 + 0.5 * np.sin(t))]).buffer(0.018, cap_style="flat") for t in np.linspace(0.25, np.pi - 0.25, 9)]), 0.03, color=(255, 250, 244), mat=LAMP, light=2.2, prog=WITH_POWER)
    # Butler Avenue: the open stair behind glass beside the corner, small windows beyond.
    bay = (1.1, 7.2)
    small = [(s, s + 1.25, 5.95 + st * k, 7.85 + st * k) for k in range(4) for s in np.arange(9.6, 48, 4.75)]
    opened(side, [(*bay, 5.15, 17.7), *small], 4.95, top, 0.3, **wall)
    hung(side, small, -0.28, STEEL["color"], 1, 2, use=HOTEL, level=0.015)
    sills(side, small, CREAM)
    stair_bay(p, side, *bay, 5.15, 17.7)
    ground(side, [(1.1, 7.2, 4.0, [("g", 1), ("d", 0.6), ("g", 1)], dict(depth=0.4, transom=0.9, lights=6, frame=STEEL["color"], stall=wall, use=SHOP, level=0.013, blinds=0.1)), (9.4, 13.8, 4.0, [("g", 1), ("g", 1)], dict(depth=0.3, frame=STEEL["color"], stall=wall, use=SHOP, level=0.018)), (24.0, 26.2, 3.4, [("D", 1)], dict(depth=0.3, frame=STEEL["color"], use=SHOP))], 4.45, wall)
    trim(side, wall, white)
    for g in (p.face((15.8, 50.0), (0.3, 49.2)), p.face((0.3, 49.2), (0, 0))):
        g.win(0, g.L, 5.0, top - 0.6, 4, max(2, int(g.L / 5.2)), dict(w=1.25, h=1.85, recess=0.2, mull=(0, 0.92), bar=0.05, frame=STEEL["color"], use=HOTEL, level=0.015), **wall)
        g.wall(0, g.L, -1.5, 5.0, 0.0, **wall)
        g.wall(0, g.L, top - 0.6, top + 0.5, 0.0, **wall)
    ring = [(0, 0), (15.8, 0), (15.8, 50.0), (0.3, 49.2)]
    roof(p.b, ring, top - 0.2, top + 0.62, 0.3, (206, 206, 204), wall, CREAM)
    house(p.b, rect(0.3, 38.6, 6.0, 44.8), top - 0.2, 23.3, wall, (170, 172, 172), 0.3, coping=CREAM)
    house(p.b, rect(6.0, 42.8, 10.2, 45.0), top - 0.2, 20.4, paint(150, 150, 146), (170, 172, 172), 0.2)
    # A condenser for every room, in double rows as the aerial shows them.
    spots_ = [(u, v) for v in (13.0, 14.7, 22.0, 23.7) for u in np.linspace(3.8, 12.8, 9)] + [(u, v) for u in (4.0, 5.6, 7.2) for v in (5.4, 7.1)] + [(u, v) for u in (13.1, 14.5) for v in np.arange(30.2, 35.9, 1.4)]
    for q in spots_:
        p.d.box(up(q, top + 0.28), (0.85, 0.9, 0.85), skip=("-y",), color=(146, 146, 142), mat=METAL)
        p.d.box(up(q, top + 0.735), (0.62, 0.02, 0.62), skip=("-y",), color=(36, 38, 40), mat=METAL)
    for q in ((9.0, 28.6, 2.6, 1.8, 1.5), (5.0, 31.6, 2.2, 1.8, 1.4)):
        unit(p, *q[:4], top - 0.2, top - 0.2 + q[4])
    p.place(ring, 19.0, basis="measured")


def trim(f, wall, white):
    """Cream course over the ground floor and cream feet of its piers."""
    f.wall(0, f.L, 4.45, 4.95, 0.0, **CREAM)
    f.run([(0, 0), (0.14, 0.03), (0.24, 0.16), (0.24, 0.24), (0, 0.27)], 4.78, **CREAM)
    f.studs([0.5, *([5.4, 10.35, f.L - 0.5] if f.L < 20 else [8.2])], 0.95, -1.5, 0.95, 0.06, faces="flrt", fine=False, **CREAM)


def stair_bay(p, f, s0, s1, h0, h1):
    """Black steel stairs in front of a bright white wall; only the posts of the glazing are drawn."""
    glowing = dict(color=(224, 218, 204), mat=PAINT, light=0.005, prog=WITH_LAMPS)
    f.hollow(s0, s1, h0, h1, 1.9, sides="lrtb", **glowing)
    f.wall(s0, s1, h0, h1, -1.9, **glowing)
    n = 4
    step = (h1 - h0) / n
    look = paint(26, 27, 29)
    for k in range(n):
        y, i = h0 + k * step, 1 if k % 2 else -1
        m, half = (s0 + s1) / 2, (s1 - s0) / 2 - 1.1
        f.blocks([(s0, s0 + 1.1, y + step * 0.5 * (i > 0), y + step * 0.5 * (i > 0) + 0.12), (s1 - 1.1, s1, y + step * 0.5 * (i < 0), y + step * 0.5 * (i < 0) + 0.12)], -0.2, -1.8, faces="ftb", **look)
        for o, y0, y1, e in ((-0.55, y, y + step / 2, i), (-1.35, y + step / 2, y + step, -i)):
            a, b = m + e * half, m - e * half
            for z in (o - 0.32, o + 0.32):
                p.b.beam(f.at(a, y0 + 0.05, z), f.at(b, y1 + 0.05, z), 0.06, 0.28, **look)
                p.d.beam(f.at(a, y0 + 1.0, z), f.at(b, y1 + 1.0, z), 0.04, 0.04, **look)
            for t in np.linspace(0.06, 0.94, 9):
                p.d.beam(f.at(a + (b - a) * t, y0 + (y1 - y0) * t + 0.1, o - 0.34), f.at(a + (b - a) * t, y0 + (y1 - y0) * t + 0.1, o + 0.34), 0.28, 0.05, **look)
        f.blocks([(s0, s1, y + step - 0.16, y + step)], -0.02, -0.14, faces="ftb", **look)
    f.blocks([(s - 0.05, s + 0.05, h0, h1) for s in np.linspace(s0, s1, 5)], -0.02, -0.14, faces="flr", **look)


@front("firehouse", "lorraine")
def firehouse(p):
    """Fire Station 2 of 1952: low brick boxes, a rounded glazed corner under a broad copper eave."""
    wall, lime = brick(150, 96, 74), stone(190, 180, 158)
    copper = dict(color=(96, 124, 108), mat=METAL)
    f = p.face((0, 0), (23.2, 0))
    top = 5.05
    gates = [(2.2 + 4.55 * k, 6.05 + 4.55 * k, -2, 3.75) for k in range(3)]
    opened(f, gates, -1.5, top - 0.35, 0.35, s0=0.0, s1=15.9, **wall)
    for a, b, _, h in gates:
        y = f.lowest(a, b)
        red = paint(142, 30, 30)
        f.wall(a, b, y - 0.5, h, -0.32, **red)
        f.blocks([(a, b, y + k * 0.62 - 0.012, y + k * 0.62 + 0.012) for k in range(1, 6)], -0.3, -0.32, faces="ft", fine=True, **tone(red, 0.6))
        glass(f, a + 0.3, b - 0.3, y + 1.9, y + 2.42, -0.3, 5, 1, red["color"], use=CIVIC, level=0.012, bar=0.07)
    f.blocks([(0, 15.9, top - 0.35, top)], 0.05, -0.3, faces="flrtb", **lime)
    f.text("MEMPHIS FIRE DEPARTMENT", 8.3, 4.1, 0.3, 0.03, "josefin-sans", weight=700, fine=True, color=(188, 184, 172), mat=METAL, depth=0.04, curve=2)
    for g in p.faces((0, 0, 15.9, 22.5))[1:]:
        g.wall(0, g.L, -1.5, top, 0.0, **wall)
    roof(p.b, rect(0, 0, 15.9, 22.5), top - 0.5, top, 0.3, (116, 114, 110), wall, lime)
    # Offices with the rounded corner to the south.
    low = 3.65
    t = np.linspace(-np.pi / 2, 0, 9)
    c = (19.0, 4.2)
    ring = [(15.9, 0.0), *[(c[0] + 4.2 * np.cos(a), c[1] + 4.2 * np.sin(a)) for a in t], (23.2, 36.6), (-0.6, 36.6), (-0.6, 30.6), (-6.1, 30.6), (-6.1, 23.0), (15.9, 22.5)]
    for k, g in enumerate(p.faces(ring)):
        if 0 < k < 9 or g.L < 1.2:
            g.wall(0, g.L, -1.5, 0.75, 0.0, **lime)
            glass(g, 0, g.L, 0.75, 2.75, 0.0, 1, 2, (150, 152, 150), use=CIVIC, level=0.015, blinds=0.5)
            g.wall(0, g.L, 2.75, low, 0.0, **lime)
        else:
            n = max(1, int(g.L / 3.6))
            g.win(0, g.L, 0.6, 3.0, 1, n, dict(w=1.6, h=1.3, recess=0.12, mull=(0.8, 0.65), frame=(150, 152, 150), use=CIVIC, level=0.012, blinds=0.5), **wall)
            g.wall(0, g.L, -1.5, 0.6, 0.0, **wall)
            g.wall(0, g.L, 3.0, low, 0.0, **wall)
    roof(p.b, ring, low - 0.3, low, 0.25, (100, 99, 96), wall, lime)
    eave = [(15.9, -1.3), *[(c[0] + 5.5 * np.cos(a), c[1] + 5.5 * np.sin(a)) for a in t], (24.5, 12.0), (22.5, 12.0), (15.9, 1.0)]
    house(p.b, eave, 2.95, 3.35, copper, (110, 134, 118), 0.05)
    flatten(p.b, poly(ccw(eave)).buffer(0), lambda q: np.stack([q[:, 0], np.full(len(q), 2.95), -q[:, 1]], 1), -UP, True, color=(176, 172, 160), mat=PAINT, ao=0.6)
    for q in ((4.9, 25.8, 2.8, 2.3, 2.0), (18.9, 9.8, 2.8, 2.3, 1.9), (13.1, 31.5, 2.0, 1.6, 2.0)):
        unit(p, *q[:4], 3.35, 3.35 + q[4])
    mast(p.b, (24.6, -2.6), p.low(24.6, -2.6), 9.0, 0.06)
    p.place(ring, top, basis="measured")


@front("bbq", "lorraine")
def bbq(p):
    """Central BBQ: a low painted front before an old barrel-roofed hall. u westwards along Butler Avenue."""
    wall, blue = brick(116, 58, 48), dict(color=(38, 84, 142), mat=METAL)
    cobalt = paint(24, 74, 142)
    f = p.face((0, 0), (30.53, 0))
    # Western half as in a photograph taken across the car park: single windows over a blue belt. The entrance is a guess.
    holes = [(s - 0.62, s + 0.62, 1.98, 3.5) for s in np.arange(15.4, 29.6, 2.25)]
    ground(f, [(3.2, 7.2, 3.0, [("g", 1.2), ("D", 1.6), ("g", 1.2)], dict(depth=0.3, transom=0.6, frame=(196, 196, 190), stall=cobalt, level=0.017, blinds=0.05))], 4.6, wall, s1=13.6)
    opened(f, holes, -1.6, 4.6, 0.14, s0=13.6, **wall)
    hung(f, holes, -0.1, (112, 122, 134), 1, 2, use=SHOP, level=0.013, blinds=0.1)
    parapet(f, stepped(f.L, 5.45, [(0.0, 0.0), (10.2, 0.4), (20.4, 0.0)]), 4.6, wall, 0.3, cobalt)
    f.blocks([(13.6, f.L, 1.78, 1.96)], 0.05, faces="flrtb", **cobalt)
    f.sheet(shapely.union_all([box(0, -1.2, 3.1, 0.55), box(7.3, -1.2, f.L, 0.55), box(8.4, 0.5, 13.6, 4.4)]), 0.02, **cobalt)
    f.blocks([(2.4, 8.0, 3.35, 4.5)], 0.16, faces="flrtb", **paint(28, 26, 26))
    f.text("CENTRAL BBQ", 5.2, 3.65, 0.56, 0.18, "alfa-slab-one", wide=5.2, color=(230, 120, 30), mat=PAINT, depth=0.05, light=0.09, prog=WITH_POWER)
    rest = [(0, 0), (30.5, 0), (30.5, 33.0), (28.4, 33.0), (28.4, 44.2), (20.4, 44.2), (20.4, 37.5), (17.4, 39.7), (14.2, 39.7), (14.2, 44.9), (2.6, 44.9), (2.7, 37.9), (-0.7, 37.9), (-0.7, 32.1), (0, 32.0)]
    for g in p.faces(rest):
        if g.o[1] > -0.9:
            g.wall(0, g.L, -1.5, 5.1, 0.0, **wall)
    lid(p.b, rect(0, 0.2, 30.5, 21.0), 4.95, color=(136, 136, 136), mat=MATTE)
    lid(p.b, rest[2:-1], 4.9, color=(120, 130, 152), mat=MATTE)
    # Barrel roof between two gables.
    v = np.linspace(21.0, 33.0, 13)
    h = 5.6 + 4.5 * (1 - ((v - 27.0) / 6.0) ** 2) ** 0.62
    quads(p.b, [[up((0, a), y), up((30.5, a), y), up((30.5, b), z), up((0, b), z)] for a, b, y, z in zip(v, v[1:], h, h[1:])], [[(0, 0), (30, 0), (30, 1), (0, 1)]] * 12, color=blue["color"], mat=METAL)
    arc = poly([(21.0, 4.0), *zip(v, h), (33.0, 4.0)])
    p.face((30.53, 0), (30.53, 40)).sheet(arc, 0.02, **wall)
    p.face((-0.03, 40), (-0.03, 0)).sheet(shapely.affinity.scale(arc, -1, 1, origin=(20, 0)), 0.02, **wall)
    for q in ((8.6, 12.5, 3.3, 2.6, 1.4), (17.3, 18.0, 3.4, 2.4, 1.9), (26.6, 13.5, 2.8, 2.4, 1.4), (9.8, 5.8, 2.4, 2.0, 1.6)):
        unit(p, *q[:4], 4.95, 4.95 + q[4])
    p.place(rest, 10.1, basis="measured")


@landmark("powerhouse_cinema", "bluffs")
def powerhouse(p):
    """Power house of the railway station (1914) with its chimney, a cinema since 2019. u eastwards, v northwards."""
    wall, new = brick(120, 58, 48), brick(108, 62, 52)
    tar = paint(34, 36, 40)
    # Old hall: street gable with stepped shoulders and three tall windows, four on the east side.
    u0, v0, u1, v1, eave = 20.6, -4.4, 32.4, 18.9, 7.2
    south, east, north, west = p.faces((u0, v0, u1, v1))
    L = north.L
    y0, y1 = 1.05, 5.55
    big = [(1.95, 3.95, y0, y1), (4.35, 7.45, y0, y1), (7.85, 9.85, y0, y1)]
    opened(north, big, -2.0, 6.0, 0.4, **wall)
    for a, b, c, d in big:
        glass(north, a, b, c, d, -0.38, 4 if b - a < 2.5 else 6, 8, (40, 44, 48), NIGHT, bar=0.035, use=SHOP, level=0.018, blinds=0.0)
    sills(north, big, CREAM)
    gab = [(0, 7.35), (1.7, 7.35), (1.7, 7.05), (2.1, 7.05), (2.1, 7.5), (L / 2, 8.35), (L - 2.1, 7.5), (L - 2.1, 7.05), (L - 1.7, 7.05), (L - 1.7, 7.35), (L, 7.35)]
    parapet(north, gab, 6.0, wall, 0.35, tone(wall, 0.8))
    north.text("POWERHOUSE", L / 2, 6.3, 0.62, 0.14, "archivo-black", wide=5.6, color=(222, 222, 216), mat=PAINT, depth=0.12, light=0.32, prog=WITH_POWER)
    for s in (0.85, L - 0.85):
        frame_of_brick(north, s - 0.55, s + 0.55, 5.9, 7.0, 0.12, 0.05, **wall)
    win = [(1.6 + 5.6 * k, 5.1 + 5.6 * k, 1.1, 5.2) for k in range(4)]
    for f in (east, west):
        opened(f, win, -2.0, eave, 0.35, **wall)
        for q in win:
            glass(f, *q, -0.33, 7, 7, (40, 44, 48), NIGHT, bar=0.035, use=SHOP, level=0.018, blinds=0.0)
        sills(f, win, CREAM)
        f.blocks([(0, f.L, eave - 0.18, eave + 0.05)], 0.28, faces="flrtb", color=(120, 116, 96), mat=METAL)
    parapet(south, [(0, 7.35), (L / 2, 8.35), (L, 7.35)], -2.0, wall, 0.3, tone(wall, 0.8))
    gable(p.b, u0, v0 + 0.3, u1, v1 - 0.35, eave, 8.05, along="v", lip=0.2, color=(118, 128, 124), mat=METAL)
    chimney(p, (26.4, 6.2), wall)
    # Terrace on a concrete wall beside it, railing and strings of lamps, grey entrance pavilion with an oversailing roof.
    deck = 0.95
    t = (u1, v0, u1 + 6.2, v1 - 0.6)
    walls(p.b, rect(*t), -2.0, deck, color=(150, 148, 142), mat=CONCRETE)
    lid(p.b, rect(*t), deck, color=(138, 134, 126), mat=CONCRETE)
    railing(p.d, [(u1 + 6.1, v0, deck), (u1 + 6.1, v1 - 0.7, deck), (u1, v1 - 0.7, deck)], 1.05, 1.8, "cables", (60, 62, 62), METAL)
    strings = [((u1 + 0.1, v), (u1 + 6.0, v + 3.4)) for v in (0.5, 5.5, 10.5)] + [((u1 + 6.0, v + 3.4), (u1 + 0.1, v + 5.0)) for v in (0.5, 5.5, 10.5)]
    for a, c in strings:
        s = np.linspace(0, 1, 15)[:, None]
        q = np.array(a) + (np.array(c) - a) * s
        y = deck + 3.7 - 0.55 * np.sin(np.pi * s[:, 0])
        p.d.tube([up(x, h) for x, h in zip(q, y)], 0.008, sides=3, caps=False, **BLACK)
        pips(p.d, [up(x, h) for x, h in zip(q[1:-1], y[1:-1])], 0.035, (255, 214, 150), 5.0, WITH_POWER, 0.06)
    for v in (4.0, 9.0, 14.0):
        p.b.box(up((u1 + 6.0, v), deck + 1.9), (0.1, 3.8, 0.1), skip=("-y",), **STEEL)
    grey = cladding(112, 118, 124)
    hut = (22.4, -14.3, 34.2, -4.5)
    for i, f in enumerate(p.faces(hut)):
        glazed = i in (1, 2)
        opened(f, [(1.2, f.L - 1.2, 0.0, 3.3), (2.0, f.L - 2.0, 5.2, 7.0)] if glazed else [], -2.0, 8.2, 0.25, **grey)
        if glazed:
            shopfront(f, 1.2, f.L - 1.2, 3.3, [("G", 1), ("D", 1), ("G", 1)], depth=0.25, transom=0.8, frame=(44, 46, 48), use=SHOP, level=0.023, blinds=0.0)
            glass(f, 2.0, f.L - 2.0, 5.2, 7.0, -0.2, 4, 1, (44, 46, 48), use=SHOP, level=0.017, blinds=0.0)
            canopy(f, 0.4, f.L - 0.4, 3.6, 1.9, 0.5, tar, lamps=4)
            f.text("CINEMA", f.L / 2, 3.68, 0.36, 1.93, "archivo-black", spacing=0.12, color=(255, 150, 44), mat=LIGHTBOX, light=0.03, prog=WITH_POWER, depth=0.05)
    walls(p.b, rect(21.1, -15.6, 35.5, -3.3), 8.35, 8.7, **tar)
    lid(p.b, rect(21.1, -15.6, 35.5, -3.3), 8.7, color=(209, 201, 192))
    flatten(p.b, box(21.1, -15.6, 35.5, -3.3), lambda q: np.stack([q[:, 0], np.full(len(q), 8.35), -q[:, 1]], 1), -UP, True, color=(150, 146, 138), mat=PAINT, ao=0.55)
    # New halls towards Front Street: brick with a stepped parapet, dark panels like blind windows, the upright CINEMA.
    P = lambda *q: [p.local(*x) for x in q]
    a = P((-64.8, -1358.6), (-65.2, -1380.5), (-22.5, -1380.5), (-22.5, -1359.6))
    b = P((-65.2, -1380.5), (-63.6, -1380.6), (-63.9, -1397.0), (-26.7, -1397.7), (-26.6, -1395.7), (-10.4, -1396.1), (-10.5, -1380.5))
    c = P((-22.5, -1359.6), (-22.5, -1380.5), (-10.6, -1380.5), (-10.6, -1366.0), (-14.0, -1365.0), (-14.0, -1359.7))
    for ring, top in ((a, 11.3), (b, 8.4), (c, 6.0)):
        hall(p, ring, top, new, tar)
    f = p.face(P((-22.5, -1359.55))[0], P((-64.8, -1358.55))[0])
    s = f.L - 25.0
    f.blocks([(s - 1.3, s + 1.3, -1.5, 13.0)], 0.7, 0.0, faces="flrt", **new)
    for k, ch in enumerate("CINEMA"):
        f.text(ch, s, 9.0 - k * 1.05, 0.72, 0.82, "archivo-black", color=(255, 138, 40), mat=LIGHTBOX, depth=0.1, light=0.03, prog=WITH_POWER, curve=4)
    f.blocks([(s - 0.75, s + 0.75, 3.4, 10.1)], 0.76, 0.7, faces="flrtb", **tar)
    for i, q in enumerate(((-20, 9, 4, 2.4, 1.9), (-8, 9, 4, 2.4, 1.9), (-28, 9, 3, 2, 1.6))):
        unit(p, *q[:4], 11.0, 11.0 + q[4])
    for q in ((-25, -12, 3.6, 2.2, 1.7), (-10, -10, 3.6, 2.2, 1.7), (5, -12, 3, 2, 1.5), (0, -8, 2.2, 1.8, 1.4)):
        unit(p, *q[:4], 8.1, 8.1 + q[4])
    p.place([p.local(*q) for q in ((2.0, -1360.0), (-64.8, -1358.6), (-65.2, -1380.5), (-63.6, -1380.6), (-63.9, -1397.0), (-26.7, -1397.7), (-26.6, -1395.7), (-10.4, -1396.1), (-10.3, -1392.6), (3.1, -1392.9), (3.3, -1381.9), (1.5, -1381.3))], 11.3)


def hall(p, ring, top, wall, tar):
    """Cinema hall: brick piers, dark panels between them, a parapet that steps up in the middle of long sides."""
    for f in p.faces(ring):
        if f.L < 8:
            f.wall(0, f.L, -1.5, top, 0.0, **wall)
            continue
        n = max(2, int(round(f.L / 5.2)))
        step = f.L / n
        f.wall(0, f.L, -1.5, top, 0.0, **wall)
        f.blocks([(max(0, k * step - 0.45), min(f.L, k * step + 0.45), -1.5, top - 0.7) for k in range(n + 1)], 0.16, faces="flrt", **wall)
        f.blocks([(k * step + 0.95, (k + 1) * step - 0.95, 1.6, top - 2.6) for k in range(n)], 0.03, faces="f", **tar)
        f.blocks([(k * step + 0.95 + (step - 1.9) * j / 3 - 0.03, k * step + 0.95 + (step - 1.9) * j / 3 + 0.03, 1.6, top - 2.6) for k in range(n) for j in range(4)] + [(k * step + 0.95, (k + 1) * step - 0.95, 1.6 + (top - 4.2) * j / 4 - 0.03, 1.6 + (top - 4.2) * j / 4 + 0.03) for k in range(n) for j in range(5)], 0.07, 0.03, faces="flrt", fine=True, **tone(tar, 1.5))
        m = f.L / 2
        parapet(f, stepped(f.L, top - 0.3, [(0.0, 0.0), (m - step, 0.7), (m + step, 0.0)]) if f.L > 20 else level(f.L, top), top - 0.75, wall, 0.3, CREAM)
        f.blocks([(0, f.L, 1.0, 1.25)], 0.2, faces="flrt", **CREAM)
    lid(p.b, ring, top - 0.7, color=(206, 206, 204), mat=MATTE)


def chimney(p, c, wall):
    """Eight-sided brick stack on a square foot; MALCO down its street side under a bolt: white letters by day, their orange tubes at night."""
    p.b.box(up(c, 8.6), (3.1, 3.6, 3.1), skip=("-y",), **wall)
    p.b.box(up(c, 10.5), (3.35, 0.3, 3.35), **wall)
    r = lambda y: 1.38 - 0.55 * (y - 10.6) / 27.2
    cone(p.b, c, [(r(10.6), 10.6), (r(24.0), 24.0), (r(36.6), 36.6), (r(36.6) + 0.1, 36.7), (r(36.6) + 0.12, 37.6), (0.55, 37.8)], sides=8, **wall)
    # The flat towards the avenue; the stack leans back a little as it narrows.
    f = p.face((c[0] + 1.2, c[1]), (c[0] - 1.2, c[1]))
    white = dict(color=(224, 224, 218), mat=PAINT, depth=0.14)
    for k, ch in enumerate("MALCO"):
        y = 24.0 - k * 2.25
        f.text(ch, 1.2, y, 1.45, r(y) + 0.12, "archivo-black", **white)
        f.text(ch, 1.2, y, 1.45, r(y) + 0.28, "archivo-black", line=0.1, color=(255, 112, 34), mat=LIGHTBOX, light=0.03, prog=WITH_POWER, depth=0.0, curve=3)
    bolt = poly([(1.05, 29.6), (1.55, 29.6), (1.32, 28.55), (1.62, 28.55), (0.98, 26.6), (1.15, 27.95), (0.86, 27.95)])
    f.sheet(bolt, r(28) + 0.2, r(28) + 0.05, side=paint(150, 110, 30), color=(255, 136, 44), mat=LIGHTBOX, light=0.03, prog=WITH_POWER)
    pts = [up((c[0] + (r(y) + 0.05) * np.cos(a), c[1] + (r(y) + 0.05) * np.sin(a)), y) for a in (np.pi / 4, 3 * np.pi / 4) for y in np.arange(11.0, 36.4, 0.55)]
    pips(p.d, pts, 0.05, (255, 222, 160), 5.0, WITH_POWER, 0.0)


@landmark("market", "station")
def market(p):
    """Two open halls of the Memphis Farmers Market: steel posts and trusses, low roofs with a raised vent along the ridge."""
    main, west = dict(color=(118, 128, 132), mat=METAL), dict(color=(88, 104, 104), mat=METAL)
    shed(p, "v", (-45.6, 41.7), (-13.7, 0.2), -6.75, 1.3, (4.75, 3.85), (6.05, 5.5), (6.9, 6.2), main)
    shed(p, "u", (-38.5, -9.5), (-8.2, 7.6), -0.3, 1.5, (5.2, 5.2), (6.8, 6.8), (7.5, 7.5), west)
    # The west hall ends in a cross gable with a little square lantern, next to the long one.
    shed(p, "v", (-9.3, 8.3), (0.5, 9.5), 5.0, 0.0, (5.35, 5.35), (6.9, 6.9), None, west, posts=8.0)
    house(p.b, rect(-6.0, -2.0, -4.0, 1.0), 6.0, 7.9, paint(188, 190, 186), (120, 126, 126), 0.02)
    gable(p.b, -6.2, -2.2, -3.8, 1.2, 7.9, 8.6, "v", over=0.1, wall=paint(188, 190, 186), **west)
    # Translucent sheets let light in over the northern stands; a white hood stands over the south end of the ridge.
    P = lambda u, v, h: up((u, v), h)
    y = lambda u, v: np.interp(u, (8.05, 13.7), (5.78 - 0.0063 * v, 4.28 - 0.0103 * v)) + 0.03
    for v0, v1 in ((20.0, 24.4), (25.2, 29.6), (30.4, 34.8)):
        quads(p.b, np.array([[P(9.6, v0, y(9.6, v0)), P(13.4, v0, y(13.4, v0)), P(13.4, v1, y(13.4, v1)), P(9.6, v1, y(9.6, v1))]]), color=(172, 180, 180), mat=METAL)
    for f in p.faces((3.4, -33.9, 10.2, -27.6)):
        f.blocks([(0, f.L, 7.3, 8.2)], 0.0, -0.3, faces="flrtb", **paint(208, 208, 202))
    lid(p.b, rect(3.6, -33.7, 10.0, -27.8), 7.9, color=(70, 76, 80), mat=METAL)
    for u, v in ((3.7, -33.6), (9.9, -33.6), (9.9, -27.9), (3.7, -27.9)):
        p.b.box(up((u, v), 6.4), (0.2, 2.4, 0.2), skip=("-y", "+y"), **paint(96, 112, 118))
    p.place(rect(-0.2, -45.6, 13.7, 41.7), 6.6, basis="measured")
    p.place(rect(-38.5, -8.2, -0.5, 7.6), 7.2, id="market_west", basis="measured")


def shed(p, along, a, c, ridge, w, eave, beside, top, tin, posts=7.2):
    """Open hall from a[0] to a[1] with its ridge in the middle and a raised vent 2w wide over it. Heights come in pairs, one for each end."""
    P = (lambda s, t, h: up((s, t), h)) if along == "u" else (lambda s, t, h: up((-t, s), h))
    (a0, a1), (c0, c1) = a, c
    steel, trim_, T = paint(96, 112, 118), paint(176, 180, 178), 0.22
    slopes = [[P(a0, c0, eave[0]), P(a1, c0, eave[1]), P(a1, ridge - w, beside[1]), P(a0, ridge - w, beside[0])], [P(a0, ridge + w, beside[0]), P(a1, ridge + w, beside[1]), P(a1, c1, eave[1]), P(a0, c1, eave[0])]]
    if top:
        o = w + 0.35
        slopes += [[P(a0, ridge - o, top[0] - 0.35), P(a1, ridge - o, top[1] - 0.35), P(a1, ridge, top[1]), P(a0, ridge, top[0])], [P(a0, ridge, top[0]), P(a1, ridge, top[1]), P(a1, ridge + o, top[1] - 0.35), P(a0, ridge + o, top[0] - 0.35)]]
        dark = [[P(a0, ridge - w, beside[0]), P(a1, ridge - w, beside[1]), P(a1, ridge - w, top[1] - 0.3), P(a0, ridge - w, top[0] - 0.3)], [P(a1, ridge + w, beside[1]), P(a0, ridge + w, beside[0]), P(a0, ridge + w, top[0] - 0.3), P(a1, ridge + w, top[1] - 0.3)]]
        quads(p.b, np.array(dark), color=(44, 50, 52), mat=METAL)
    slopes = np.array(slopes)
    drop = np.array([0, T, 0])
    quads(p.b, slopes, **tin)
    quads(p.b, (slopes - drop)[:, ::-1], **tone(tin, 0.6))
    # Edges of the roof: along the eaves and up the gables.
    edges = [(P(a0, c0, eave[0]), P(a1, c0, eave[1])), (P(a1, c1, eave[1]), P(a0, c1, eave[0]))]
    for q in slopes:
        i, j, k, m = q
        edges += [(m, i), (j, k)]
    edges = np.array(edges)
    quads(p.b, np.stack([edges[:, 0] - drop, edges[:, 1] - drop, edges[:, 1], edges[:, 0]], 1), **trim_)
    n = max(1, int(round((a1 - a0) / posts)))
    rail = lambda s, t: float(np.interp(t, (c0, ridge, c1), (np.interp(s, a, eave), np.interp(s, a, beside), np.interp(s, a, eave)))) - T
    line = [a0 + 0.5 + (a1 - a0 - 1.0) * k / n for k in range(n + 1)]
    floor = lambda s, t: p.low(*((s, t) if along == "u" else (-t, s))) + 0.05
    for s in line:
        for t in (c0 + 0.8, c1 - 0.8):
            y0, y1 = floor(s, t), rail(s, t)
            p.b.box(P(s, t, (y0 + y1) / 2 - 0.2), (0.26, y1 - y0 + 0.4, 0.26), skip=("-y", "+y"), **steel)
            p.b.box(P(s, t, y0 + 0.2), (0.62, 1.2, 0.62), skip=("-y",), color=(150, 146, 138), mat=CONCRETE)
        tie = rail(s, c0 + 0.8) - 0.25
        p.b.beam(P(s, c0 + 0.8, tie), P(s, c1 - 0.8, tie), 0.13, 0.2, **steel)
        knots = np.linspace(c0 + 0.8, c1 - 0.8, 9)
        for i in range(8):
            h = [tie if (i + e) % 2 == 0 else rail(s, knots[i + e]) for e in (0, 1)]
            p.d.beam(P(s, knots[i], h[0]), P(s, knots[i + 1], h[1]), 0.08, 0.09, **steel)
        p.d.box(P(s, (c0 + c1) / 2, tie - 0.2), (0.5, 0.12, 0.5), color=(255, 236, 206), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    for t0, t1 in ((c0, ridge), (ridge, c1)):
        # Purlins under the sheets, a floor of concrete that follows the ground.
        for x in (0.2, 0.5, 0.8):
            t = t0 + (t1 - t0) * x
            p.d.beam(P(a0 + 0.1, t, rail(a0, t) - 0.08), P(a1 - 0.1, t, rail(a1, t) - 0.08), 0.1, 0.16, **steel)
        quads(p.b, np.array([[P(s0, t0, floor(s0, t0)), P(s1, t0, floor(s1, t0)), P(s1, t1, floor(s1, t1)), P(s0, t1, floor(s0, t1))] for s0, s1 in zip(line, line[1:])]), color=(142, 138, 130), mat=CONCRETE, ao=0.7)


@landmark("artspace", "station")
def artspace(p):
    """Flats and studios for artists: a ribbed grey bar with lime window edges, a lit glass stair, a dark brick end."""
    ring = p.outline()
    rib, dark = dict(color=(116, 120, 130), mat=CORRUGATED), brick(74, 52, 50)
    lime = (138, 206, 92)
    lo, hi = np.min(ring, 0), np.max(ring, 0)
    top = 14.5
    q = rect(lo[0] + 1.6, lo[1] + 0.9, hi[0] - 6.4, hi[1] - 0.3)
    for i, f in enumerate(p.faces(q)):
        if i in (0, 2):
            n = int(round(f.L / 3.55))
            shopfront(f, 0.6, f.L - 0.6, 3.5, [("G", 2), ("D", 1), ("G", 2)] * 4, depth=0.5, transom=0.8, lights=24, frame=(70, 74, 78), use=SHOP, level=0.013, blinds=0.15)
            opened(f, [(0.6, f.L - 0.6, -3, 3.5)], -1.5, 4.2, 0.0, **dict(color=(84, 88, 96), mat=PAINT))
            f.win(0, f.L, 4.2, 13.8, 3, n, dict(w=1.55, h=1.5, recess=0.2, mull=(0, 0.75), bar=0.075, frame=lime, use=FLATS, blinds=0.35), **rib)
        else:
            f.wall(0, f.L, -1.5, 13.8, 0.0, **rib)
        f.wall(0, f.L, 13.8, top, 0.0, **rib)
    roof(p.b, q, top - 0.5, top, 0.25, (208, 210, 208), rib, paint(150, 152, 154))
    stair = rect(lo[0], lo[1] + 1.4, lo[0] + 1.62, hi[1] - 1.0)
    for f in p.faces(stair):
        f.win(0, f.L, 0.2, top - 0.2, 6, max(1, int(f.L / 1.2)), dict(w=1.15, h=2.3, recess=0.0, bar=0.06, mull=(0, 0), frame=(172, 182, 176), glass=(120, 150, 128), use=CIVIC, level=0.015, blinds=0.0), color=(150, 170, 150), mat=PAINT)
        f.wall(0, f.L, -1.5, 0.2, 0.0, color=(150, 148, 142), mat=CONCRETE)
    lid(p.b, stair, top - 0.2, color=(170, 174, 172), mat=PAINT)
    end = rect(hi[0] - 6.45, lo[1] + 0.4, hi[0] - 0.2, hi[1])
    block(p, end, top + 0.4, dark, (3.9, 7.0, 10.1, 13.2), dict(w=1.0, h=1.7, recess=0.18, mull=(0, 0.85), bar=0.05, frame=(196, 198, 194), use=FLATS, blinds=0.4), bay=2.0)
    for f in (p.faces(end)[0], p.faces(end)[2]):
        f.text("artspace", f.L / 2, 13.55, 0.62, 0.05, "righteous", wide=5.4, color=(222, 222, 218), mat=PAINT, depth=0.08, light=0.05, prog=WITH_POWER)
    for u, v in ((-14, 0), (-6, 2), (2, -1), (8, 3)):
        unit(p, u, v, 2.8, 2.0, top - 0.5, top + 0.9)
    p.place(ring, top)


@front("stpaul", "station")
def stpaul(p):
    """The old warehouse beside it, 138 St. Paul Avenue. The street front looks south, u runs eastwards."""
    wall = brick(112, 54, 44)
    ring = rect(-4.4, 0.0, 26.3, 48.8)
    top, floors = 12.95, 4
    for i, f in enumerate(p.faces(ring)):
        n = max(3, int(round(f.L / 4.4)))
        C = [f.L * (k + 0.5) / n for k in range(n)]
        for k in range(floors):
            y0, y1 = (-1.6 if k == 0 else 0.2 + 3.05 * k), 0.2 + 3.05 * (k + 1)
            sill = 0.2 + 3.05 * k + 0.9
            if i in (0, 3):
                rounds(f, C, 1.65, sill + 1.35, y0, y1, sill, 0.28, wall, dict(cols=4, rows=4, frame=(150, 152, 148), bar=0.035, use=FLATS, blinds=0.3), ring=0.0, rise=0.34)
                sills(f, [(c - 0.83, c + 0.83, sill, sill + 1) for c in C], CREAM)
            else:
                f.win(0, f.L, y0 if k else 0.2, y1, 1, n, dict(w=1.65, h=1.65, lift=0.1, recess=0.28, mull=(0.41, 0.41), arch=0.2, bar=0.035, frame=(150, 152, 148), use=FLATS, blinds=0.3), **wall)
                if not k:
                    f.wall(0, f.L, -1.6, 0.2, 0.0, **wall)
        f.wall(0, f.L, 12.4, top, 0.0, **wall)
        f.blocks([(0, f.L, 12.4, 12.55)], 0.08, faces="flrtb", **wall)
        f.studs(f.row(0.6), 0.22, 12.15, 12.4, 0.08, faces="flrb", **wall)
    f = p.faces(ring)[0]
    painted(f, [(box(1.0, 11.35, f.L - 1.0, 12.1), paint(188, 180, 168))], 0.012)
    f.text("UNITED WAREHOUSE", f.L / 2, 11.47, 0.5, 0.02, "league-gothic", spacing=0.5, wide=f.L - 4, color=(96, 58, 48), mat=PAINT, depth=0.0, curve=3)
    canopy(f, 2.0, f.L - 2.0, 3.15, 2.6, 0.2, IRON, rods=7, lamps=6)
    f.blocks([(2.0, f.L - 2.0, -1.5, 0.9)], 2.4, 0.0, faces="flrt", color=(146, 142, 134), mat=CONCRETE)
    railing(p.d, [(*f.plan(s, 2.35), 0.9) for s in (2.0, f.L - 2.0)], 1.0, 1.8, "rails", (44, 46, 48))
    roof(p.b, ring, top - 0.15, top + 0.2, 0.35, (196, 192, 184), wall, CREAM)
    house(p.b, rect(-2.8, 19.8, 0.4, 23.0), top - 0.2, top + 3.2, wall, (170, 168, 162), 0.2)
    p.place(ring, 13.3, basis="measured")


def south_line_block(p, c, turn, dormers):
    """One block of 37 by 23 metres: a dark wing with a roof of its own across each end, pale clapboard between them, white porches.

    u runs along the block. The porches stand as the survey shows them, four on each side; the end at +u may have dormers."""
    F = Frame(*c, turn)
    put = lambda u, v: tuple(F(u, v))
    P = lambda u, v, h: up(put(u, v), h)
    pale, dark, white = dict(color=(174, 169, 158), mat=WOOD), dict(color=(85, 79, 74), mat=WOOD), paint(212, 212, 208)
    shingle = dict(color=(104, 108, 114), mat=MATTE)
    y = p.low(*c)
    eave, ridge, cross = y + 10.2, y + 13.55, y + 14.3
    E, A, M, W, D, o = 18.7, 9.2, 13.7, 11.5, 10.9, 0.5  # end wall, inner side and ridge of a wing; half its width, half the middle's; eaves
    h0, st = y + 0.5, 3.1
    h1 = h0 + 3 * st
    sash = dict(w=0.95, h=1.95, recess=0.06, mull=(0, 0.98), bar=0.07, frame=(214, 214, 210), use=FLATS, blinds=0.45)
    pair, glazed, small = sash | dict(w=1.95, mull=(0.98, 0.98)), sash | dict(w=1.9, h=2.25, lift=-0.2, mull=(0.95, 0)), sash | dict(w=0.5, h=0.95, mull=(0, 0))

    def boards(f, parts, look, s1=None):
        """Clapboard with columns of windows: parts [(middle, half of the column, window)...]."""
        s, s1 = 0.0, f.L if s1 is None else s1
        f.wall(0, s1, y - 1.2, h0, 0.0, **look)
        f.wall(0, s1, h1, eave, 0.0, **look)
        for m, w, win in sorted(parts, key=lambda q: q[0]):
            if m - w > s + 0.01:
                f.wall(s, m - w, h0, h1, 0.0, **look)
            f.win(m - w, m + w, h0, h1, 3, 1, win, **look)
            s = m + w
        if s1 > s + 0.01:
            f.wall(s, s1, h0, h1, 0.0, **look)

    def eaves(f, s0, s1):
        f.blocks([(s0, s1, eave - 0.3, eave - 0.04)], o, 0.0, faces="flrb", **white)

    for k in (-1, 1):
        def side(u0, u1, v):
            f = p.face(put(u0, k * v), put(u1, k * v)) if k < 0 else p.face(put(u1, k * v), put(u0, k * v))
            return f, (lambda u: u - u0) if k < 0 else (lambda u: u1 - u)

        porches = []
        f, at = side(-A, A, D)
        boards(f, [(at(6.2), 1.1, pair), (at(1.0), 1.1, glazed), (at(-3.2), 1.1, pair), (at(-7.0), 1.1, glazed)], pale)
        eaves(f, 0, f.L)
        porches += [(f, at(1.0)), (f, at(-7.0))]
        for u0, u1, singles, porch in ((A, E, (17.2, 15.3), 12.2), (-E, -A, (-11.2, -13.1), -16.4)):
            f, at = side(u0, u1, W)
            boards(f, [(at(u), 0.75, sash) for u in singles] + [(at(porch), 1.1, glazed)], dark)
            porches.append((f, at(porch)))
            top = at(np.sign(u0 + u1) * M)
            h = [eave + (0.33 if abs(f_ - at(np.sign(u0 + u1) * E)) < 0.01 else 0.36) for f_ in (0.0, f.L)]
            f.b.flat([f.at(0, eave), f.at(f.L, eave), f.at(f.L, h[1]), f.at(top, cross - 0.08), f.at(0, h[0])], [(0, 1, 2, 3, 4)], **dark)
            f.blocks([(top - 0.2, top + 0.2, eave + 1.0, eave + 2.1), (0, 0.14, y - 1.0, eave), (f.L - 0.14, f.L, y - 1.0, eave)], 0.04, faces="flrtb", **white)
            e = np.sign(u0 + u1)
            a, b = (put(e * A, k * W), put(e * A, k * D))
            r = p.face(a, b) if e * k > 0 else p.face(b, a)
            r.wall(0, r.L, y - 1.2, eave + 0.4, 0.0, **dark)
        for f, m in porches:
            for j in range(3):
                balcony(f, m - 1.9, m + 1.9, h0 + st * j - 0.05, 1.7, white, white, "bars", posts=white)
            f.blocks([(m - 2.05, m + 2.05, h1 + 0.06, h1 + 0.32)], 1.95, 0.0, faces="flrtb", **white)
    for e in (-1, 1):
        f = p.face(put(e * E, -e * W), put(e * E, e * W))
        for s in (0.0, f.L - 5.4):
            boards(f.sub(s, s + 5.4), [((1.5 if s == 0 else 3.9), 0.75, sash), ((3.5 if s == 0 else 1.9), 0.75, sash)], dark)
        g = f.sub(5.4, f.L - 5.4, -0.35)
        boards(g, [(2.1, 0.5, small)], pale, 4.6)
        q = f.sub(5.4 + 7.6, f.L - 5.4, -0.35)
        boards(q, [(q.L - 2.1, 0.5, small)], pale)
        opened(g, [(4.9, 7.3, y - 0.3, eave - 0.5)], y - 1.2, eave, 1.2, s0=4.6, s1=7.6, **pale)
        g.wall(4.9, 7.3, y - 0.3, eave - 0.5, -1.2, ao=0.5, **pale)
        f.blocks([(5.32, 5.5, y - 1.0, eave), (f.L - 5.5, f.L - 5.32, y - 1.0, eave), (0, 0.14, y - 1.0, eave), (f.L - 0.14, f.L, y - 1.0, eave)], 0.05, -0.36, faces="flr", **white)
        eaves(f, -o, f.L + o)

    def slope(u0, a, u1, b, v0, v1, look, down=False):
        q = [P(u0, v0, a), P(u1, v0, b), P(u1, v1, b), P(u0, v1, a)]
        p.b.flat(q[::-1] if down else q, [(0, 1, 2, 3)], **look)

    lo = eave - 0.05
    p.b.flat([P(-M, -D - o, lo), P(M, -D - o, lo), P(M, 0, ridge), P(-M, 0, ridge)], [(0, 1, 2, 3)], **shingle)
    p.b.flat([P(M, D + o, lo), P(-M, D + o, lo), P(-M, 0, ridge), P(M, 0, ridge)], [(0, 1, 2, 3)], **shingle)
    V = W + o
    for u0, a, u1, b in ((A - o, lo, M, cross), (M, cross, E + o, lo), (-E - o, lo, -M, cross), (-M, cross, -A + o, lo)):
        slope(u0, a, u1, b, -V, V, shingle)
        for k in (-1, 1):
            slope(u0, a - 0.06, u1, b - 0.06, *sorted((k * W, k * V)), white | dict(ao=0.6), down=True)
            p.b.beam(P(u0, k * V, a - 0.12), P(u1, k * V, b - 0.12), 0.08, 0.32, **white)
    for v in (-8.2, -3.8, 3.8, 8.2) if dormers else ():
        u, back, foot, top = 17.7, 14.7, eave + 1.05, y + 13.3
        g = p.face(put(u, v - 0.95), put(u, v + 0.95))
        g.wall(0, 1.9, foot - 0.2, top, 0.0, **white)
        g.blocks([(0.42, 1.48, foot + 0.45, top - 0.45)], 0.03, faces="flrtb", fine=True, **paint(170, 174, 176))
        p.b.flat([P(back, v - 0.95, top + 0.2), P(u, v - 0.95, foot), P(u, v - 0.95, top)], [(0, 1, 2)], **dark)
        p.b.flat([P(u, v + 0.95, top), P(u, v + 0.95, foot), P(back, v + 0.95, top + 0.2)], [(0, 1, 2)], **dark)
        p.b.flat([P(back, v - 1.15, top + 0.24), P(u + 0.25, v - 1.15, top + 0.06), P(u + 0.25, v + 1.15, top + 0.06), P(back, v + 1.15, top + 0.24)], [(0, 1, 2, 3)], **white)
        g.blocks([(-0.2, 2.1, top - 0.1, top + 0.06)], 0.25, 0.0, faces="flrb", **white)


@landmark("south_line", "bluffs")
def south_line(p):
    """The six blocks between Front Street and the tracks, the pool between two of them and the sign wall beside it."""
    for k, (e, n, turn, dormers) in enumerate(((-54.2, -1543.2, 90, True), (-20.0, -1536.0, 0, False), (-55.2, -1586.8, -90, True), (-44.4, -1636.4, 180, True), (-44.9, -1677.2, 180, True), (-58.2, -1712.9, 90, False))):
        c = p.local(e, n)
        south_line_block(p, c, turn, dormers)
        a, b = (12.0, 19.2) if turn % 180 else (19.2, 12.0)
        p.place(rect(c[0] - a, c[1] - b, c[0] + a, c[1] + b), p.low(*c) + 14.4, id="south_line" if not k else f"south_line_{k + 1}", basis="measured")
    deck, pool = [rect(*p.local(*a), *p.local(*b)) for a, b in (((-53.7, -1662.4), (-24.4, -1652.6)), ((-51.2, -1660.5), (-28.0, -1654.4)))]
    y = max(p.low(*q) for q in deck) + 0.05
    lid(p.b, deck, y, holes=[pool], color=(140, 104, 86), mat=BRICK)
    lid(p.b, pool, y - 0.02, color=(84, 168, 180), mat=POOL)
    for a, c in zip(pool, np.roll(pool, -1, 0)):
        p.face(a, c).blocks([(0, float(np.hypot(*np.subtract(a, c))), y - 0.02, y + 0.06)], 0.4, 0.0, faces="flrt", color=(176, 172, 162), mat=CONCRETE)
    railing(p.d, [(*p.local(-64.0, n), p.low(*p.local(-64.0, n))) for n in (-1649.6, -1656.0, -1663.4)], 1.5, 2.4, "bars", (26, 28, 30))
    q = p.local(-66.6, -1655.0)
    s = p.face((q[0], q[1] + 2.15), (q[0], q[1] - 2.15))
    y = s.low(2.15)
    s.blocks([(0, 4.3, y - 0.5, y + 1.7)], 0.3, -0.3, faces="flrt", **brick(196, 190, 178))
    s.b.box(up(s.plan(2.15, 0.0), y + 1.76), (0.72, 0.12, 4.46), 0.0, **stone(196, 190, 178))
    r = p.face(s.plan(4.3, -0.3), s.plan(0, -0.3))
    r.wall(0, 4.3, y - 0.5, y + 1.7, **brick(196, 190, 178))
    s.blocks([(0.62, 3.68, y + 0.72, y + 0.77)], 0.36, 0.3, faces="flrtb", fine=True, color=(36, 36, 38), mat=PAINT)
    s.text("CENTRAL STATION", 2.15, y + 0.42, 0.2, 0.31, "josefin-sans", weight=400, fine=True, color=(36, 36, 38), mat=PAINT, depth=0.02, curve=3)
    s.text("SOUTH LINE", 2.15, y + 0.88, 0.43, 0.31, "josefin-sans", weight=700, wide=3.05, fine=True, color=(36, 36, 38), mat=PAINT, depth=0.05, curve=4)


@landmark("wiseacre", "lorraine")
def wiseacre(p):
    """Brewery of 2020: ribbed grey-green box with a tall mesh porch at its south-west corner. u eastwards, v northwards."""
    rib = dict(color=(104, 114, 104), mat=CORRUGATED)
    steel = paint(58, 60, 60)
    ring = p.outline()
    top = 12.5
    sw = np.array(p.local(461.9, -1223.4))
    west = np.array(p.local(471.5, -1133.3)) - sw
    south = np.array(p.local(506.7, -1228.1)) - sw
    Lw, Ls = np.hypot(*west), np.hypot(*south)
    w, s = west / Lw, south / Ls
    P = lambda a, b: tuple(sw + s * a + w * b)
    pw, ps, deep = 29.2, 17.0, 4.6  # length of the porch along B.B. King and along the south side, depth
    shape = [P(deep, deep), P(ps, deep), P(ps, 0), P(Ls, 0), *[tuple(q) for q in (p.local(515.3, -1146.4), p.local(507.0, -1145.6), p.local(507.8, -1137.1))], P(0, Lw), P(0, pw), P(deep, pw)]
    for f in p.faces(shape):
        mid = np.array(f.plan(f.L / 2))
        inside = min(abs((mid - sw) @ s - deep), abs((mid - sw) @ w - deep)) < 0.1 and f.L > 10 and (mid - sw) @ s < ps + 0.1 and (mid - sw) @ w < pw + 0.1
        if inside:
            porch_wall(f, rib)
        else:
            f.wall(0, f.L, -1.5, top - 0.4, 0.0, **rib)
            f.wall(0, f.L, top - 0.4, top, 0.02, **paint(150, 156, 150))
    roof(p.b, ring, top - 0.35, top, 0.25, (206, 208, 208), rib, paint(150, 156, 150))
    # Porch: steel frame with see-through mesh above 4.6 metres, timber deck and steps.
    soffit = [P(0, 0), P(ps, 0), P(ps, deep), P(deep, deep), P(deep, pw), P(0, pw)]
    flatten(p.b, poly(ccw(soffit)), lambda q: np.stack([q[:, 0], np.full(len(q), top - 0.4), -q[:, 1]], 1), -UP, True, color=(140, 144, 138), mat=PAINT, ao=0.7)
    for a, c, n in ((P(0, pw), P(0, 0), 4), (P(0, 0), P(ps, 0), 3)):
        f = p.face(a, c)
        k = f.L / n
        quads(p.b, [[f.at(0, 4.7, 0), f.at(f.L, 4.7, 0), f.at(f.L, top - 0.35, 0), f.at(0, top - 0.35, 0)]], [[(0, 0), (f.L, 0), (f.L, 7), (0, 7)]], color=(70, 74, 72), mat=LATTICE)
        f.wall(0, f.L, top - 0.4, top, 0.02, **steel)
        f.blocks([(i * k - 0.15, i * k + 0.15, -1.5, top - 0.4) for i in range(n + 1)] + [(0, f.L, 4.55, 4.75), (0, f.L, 8.4, 8.55)], 0.05, -0.25, faces="flrtb", **steel)
        f.blocks([(0, f.L, -0.8, 0.55 - 0.18 * j) for j in range(3)], np.array([0.5, 1.0, 1.5]), 0.0, faces="flrt", color=(126, 104, 78), mat=WOOD)
    lid(p.b, ccw(soffit), 0.55, color=(120, 98, 74), mat=WOOD)
    # Planted wall east of the porch under a row of small floods.
    f = p.face(P(ps + 0.3, 0), P(Ls - 6.0, 0))
    f.blocks([(0, f.L, 0.0, 8.8)], 0.35, 0.0, faces="flrt", color=(46, 78, 36), mat=PLANTING, light=lambda x: 0.0005 * np.clip((x[:, 1] - 1) / 8, 0, 1), prog=WITH_LAMPS)
    for x in f.row(3.0):
        f.d.beam(f.at(x, 9.4, 0.0), f.at(x, 9.5, 0.9), 0.05, 0.05, **steel)
        p.d.box(f.at(x, 9.4, 0.95), (0.16, 0.12, 0.16), color=(255, 250, 240), mat=LAMP, light=6.0, prog=WITH_LAMPS)
    # Steel tanks on the east side.
    base = np.array(p.local(511.2, -1190.0))
    for k in range(5):
        c = base + w * (k * 4.6 - 6)
        p.b.lathe([(0.3, 0.6), (1.75, 2.0), (1.75, 9.6), (1.2, 10.3), (0.3, 10.6), (0, 10.6)], center=up(c, p.low(*c)), sides=16, color=(186, 190, 192), mat=METAL)
    for k, (a, b) in enumerate(((20, 40), (30, 60), (14, 70), (34, 22), (26, 78))):
        unit(p, *P(a, b), 3.6, 2.4, top - 0.35, top + 1.4)
    p.place(ring, top)


def porch_wall(f, rib):
    """Behind the mesh: white framed shop glass, above it broad bands of green, drawn anew and not after the mural there."""
    f.wall(0, f.L, -1.5, 0.55, 0.0, **rib)
    shop = dict(use=SHOP, shop=True, level=0.026, blinds=0.0)
    shopfront(f, 0.6, f.L - 0.6, 4.7, [("G", 2), ("D", 1), ("G", 2), ("G", 2)], depth=0.12, transom=1.6, lights=int(f.L / 1.3), frame=(208, 208, 202), h0=0.55, **{k: v for k, v in shop.items() if k != "shop"})
    opened(f, [(0.6, f.L - 0.6, 0, 4.7)], 0.55, 5.0, 0.0, **rib)
    glowing = dict(light=0.0004, prog=WITH_LAMPS)
    f.wall(0, f.L, 5.0, 12.1, 0.0, color=(34, 92, 66), mat=PAINT, **glowing)
    layers = []
    x = np.linspace(0, f.L, max(24, int(f.L * 1.6)))
    for k, look in enumerate(((66, 148, 92), (28, 74, 60), (120, 186, 116), (46, 120, 88), (24, 66, 56), (92, 170, 112))):
        y = 5.6 + k * 1.15 + 0.75 * np.sin(x * 0.55 + k * 1.7) + 0.35 * np.sin(x * 1.3 + k * 2.9)
        band = shapely.LineString(np.stack([x, y], 1)).buffer(0.24 + 0.07 * (k % 3), quad_segs=2).intersection(box(0, 5.0, f.L, 12.1))
        layers.append((band, dict(color=look, mat=PAINT, **glowing)))
    painted(f, layers, 0.012)
