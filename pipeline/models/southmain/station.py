"""Central Station: a red brick tower on a tall limestone base of 1914, a hotel since 2019; its platform and forecourt.

Axes of the main plot: u northwards along Main Street, v away from the street (westwards). Heights above 78.5 m NAVD88.
Bays were counted and scaled in photographs between the corners of the 2017 lidar, which also gave every roof.
"""
from southmain.kit import *  # noqa: F403
from southmain.legacy import meadow
from southmain.site import landmark

LIME = stone(182, 170, 146)
BRICKS = brick(122, 50, 42)
NAVY = paint(30, 35, 50)
STEEL = paint(44, 46, 50)
SOUTH, NORTH, DEEP = 2.65, 77.23, 43.85  # the two ends of the limestone front on Main Street, and how far it follows Patterson
A, B, W0, W1 = 28.35, 77.0, 0.3, 16.0  # the tower
OPEN = 3.26  # between two pilasters
FIRST = [6.5 + 4.755 * k for k in range(5)]  # middles of the bays south of the tower, below it, and along Patterson
SECOND = [33.05 + 4.906 * k for k in range(9)]
SIDE = [3.4 + 4.6 * k for k in range(9)]
SPRING, ATTIC, TOP = 9.95, 11.2, 13.85  # tops of the pilasters, of the architrave, of the cornice
CREST = 35.65
PLAZA = 5.55  # paving on the level of the tracks, drawn in yard.py
wash = lambda h: 0.0011 * np.exp(-np.maximum(h, 0) / 3.6) + 0.00014


def filling(f, c, kind):
    """What stands between two pilasters: navy metal and glass over two storeys."""
    a, b, o = c - OPEN / 2, c + OPEN / 2, -0.62
    win = dict(use=HOTEL, level=0.015, blinds=0.35)
    f.blocks([(a, b, 9.42, SPRING), (a, b, 3.62, 5.3)], o + 0.08, o, faces="fb", **NAVY)
    sides = [(a + 0.08, a + 0.78), (a + 0.9, b - 0.9), (b - 0.78, b - 0.08)]
    f.blocks([(a, a + 0.08, 5.3, 9.42), (b - 0.08, b, 5.3, 9.42), (a + 0.78, a + 0.9, 5.3, 9.42), (b - 0.9, b - 0.78, 5.3, 9.42), (a, b, 8.42, 8.54), (a, b, 5.3, 5.42)], o + 0.1, o, faces="flrt", fine=True, **NAVY)
    for s0, s1 in sides:
        glass(f, s0, s1, 5.42, 8.42, o, 1, 1, NAVY["color"], NIGHT, **win)
        glass(f, s0, s1, 8.54, 9.42, o, 2 if s1 - s0 > 1 else 1, 1, NAVY["color"], NIGHT, bar=0.05, **win)
    f.blocks([(a + 0.12 + k * 1.09, a + 1.13 + k * 1.09, 3.95, 5.0) for k in range(3)], o + 0.12, o + 0.08, faces="flrtb", fine=True, **tone(NAVY, 1.5))
    f.blocks([(a + 0.34 + k * 1.09, a + 0.91 + k * 1.09, 4.2, 4.75) for k in range(3)], o + 0.17, o + 0.12, faces="flrtb", fine=True, **tone(NAVY, 1.9))
    y = f.highest(a, b) + 0.02
    shop = dict(use=SHOP, shop=True, level=0.015, blinds=0.1)
    if kind == "door":
        f.blocks([(a, b, 2.5, 3.05)], o + 0.16, o, faces="ftb", **tone(NAVY, 1.4))
        f.studs(f.row(0.29, a, b, 0.16), 0.16, 3.05, 3.24, o + 0.14, o, faces="flrt", **tone(NAVY, 1.7))
        glass(f, a, b, 3.05, 3.62, o, 4, 1, NAVY["color"], **shop)
        glass(f, a, a + 0.72, y, 2.5, o, 1, 1, NAVY["color"], **shop)
        glass(f, b - 0.72, b, y, 2.5, o, 1, 1, NAVY["color"], **shop)
        door(f, a + 0.72, b - 0.72, y, 2.5, o, NAVY["color"], NIGHT, 2, **shop)
    elif kind == "side":
        glass(f, a, b, 2.55, 3.62, o, 3, 1, NAVY["color"], **shop)
        door(f, c - 0.62, c + 0.62, y, 2.5, o, NAVY["color"], NIGHT, 1, **shop)
        for s0, s1 in ((a, c - 0.62), (c + 0.62, b)):
            glass(f, s0, s1, y + 0.4, 2.5, o, 1, 1, NAVY["color"], **shop)
            f.blocks([(s0, s1, y - 1.5, y + 0.4)], o + 0.16, o, faces="ftlr", **LIME)
        f.blocks([(a, b, 2.45, 2.58), (c - 0.7, c - 0.58, y, 3.62), (c + 0.58, c + 0.7, y, 3.62)], o + 0.1, o, faces="flrtb", **NAVY)
    else:
        glass(f, a, b, 2.75, 3.62, o, 3, 1, NAVY["color"], **shop)
        glass(f, a, b, y + 0.45, 2.75, o, 3, 1, NAVY["color"], **shop)
        f.blocks([(a, b, y - 1.5, y + 0.45), (a, b, 2.68, 2.8)], o + 0.1, o, faces="ft", **NAVY)
    f.blocks([(a, b, y - 1.6, y)], -0.1, o - 0.1, faces="ft", color=(120, 114, 104), mat=STONE)


def panel(f, s, h=12.25, w=1.5, t=1.5):
    """Carved shield between scrolls on the piers at the corners."""
    f.blocks([(s - w / 2, s + w / 2, h - t / 2, h + t / 2)], 0.05, -0.2, faces="flrtb", fine=True, **LIME)
    egg = shapely.affinity.scale(shapely.Point(s, h + 0.04).buffer(1, 5), 0.38, 0.5)
    f.sheet(egg, 0.17, 0.05, fine=True, **LIME)
    f.sheet(shapely.union_all([shapely.Point(s + i * 0.5, h + j * 0.42).buffer(0.17, 3) for i in (-1, 1) for j in (-1, 1)]), 0.12, 0.05, fine=True, **tone(LIME, 0.86))


def base_front(f, bays, piers, attic, kinds, name=None, caps=(False, False), blank=()):
    """Limestone front: giant order, architrave, attic, cornice.

    bays: middles; piers: (from, to, how far forward) of the solid ends; attic: middles with a pair of windows; blank: with
    two sunken stone panels in their place; caps: ends of the mouldings that stop square instead of turning the corner.
    """
    L = f.L
    f.b.ground = None
    gaps = [(a, b) for a, b in zip(bays, bays[1:]) if b - a < 5.0]
    pilasters(f, [round((a + b) / 2, 3) for a, b in gaps], gaps[0][1] - gaps[0][0] - OPEN - 0.05, 0.0, SPRING + 0.1, 0.0, LIME, back=-0.7, light=wash)
    glow = dict(light=lambda x: wash(x[:, 1]), prog=WITH_LAMPS)
    for a, b, o in piers:
        for y0, y1 in ((-1.6, 1.0), (1.0, 3.2), (3.2, 6.0), (6.0, SPRING + 0.1)):
            f.blocks([(a, b, y0, y1)], o, -0.7, faces="flr", **glow, **LIME)
        f.blocks([(a - 0.05, b + 0.05, -1.6, 0.5), (a - 0.05, b + 0.05, SPRING - 0.38, SPRING - 0.26), (a - 0.05, b + 0.05, SPRING - 0.1, SPRING + 0.1)], o + 0.08, -0.7, faces="flrtb", **glow, **LIME)
    for c, kind in zip(bays, kinds):
        filling(f, c, kind)
    f.blocks([(0, L, SPRING + 0.1, ATTIC - 0.18)], 0.03, -0.72, faces="fb", light=0.0002, prog=WITH_LAMPS, **LIME)
    f.run([(0.0, 0.0), (0.05, 0.0), (0.05, 0.4), (0.0, 0.4)], SPRING + 0.62, out=0.03, caps=caps, **LIME)
    f.run([(0.0, 0.0), (0.27, 0.0), (0.27, 0.18), (-0.2, 0.18)], ATTIC - 0.18, out=0.03, caps=caps, **LIME)
    up_light = lambda s, h: 0.0002 + 0.0011 * np.exp(-(h - ATTIC) / 0.9)
    pair = lambda C: [q for c in C for q in ((c - 1.62, c - 0.46, 11.42, 13.0), (c + 0.46, c + 1.62, 11.42, 13.0))]
    washed(f, pair(attic) + pair(blank), ATTIC, 13.1, up_light, 0.3, out=-0.2, nodes=(11.9,), **LIME)
    for q in pair(attic):
        glass(f, *q, -0.45, 1, 2, NAVY["color"], NIGHT, use=HOTEL, level=0.015, blinds=0.5)
    f.blocks(pair(blank), -0.27, -0.45, faces="f", **tone(LIME, 0.93))
    cornice(f, 13.1, TOP - 13.1, 0.75, LIME, dentils=0.42, at=-0.2, caps=caps)
    f.run([(0.0, 0.0), (0.0, 0.42), (0.05, 0.42), (0.05, 0.52), (-0.35, 0.52)], TOP - 0.02, out=-0.5, caps=caps, **LIME)
    if name:
        n0, n1 = name
        m = (n0 + n1) / 2
        f.blocks([(n0, n1, 11.3, 11.42), (n0, n1, 12.92, 13.02), (n0, n0 + 0.1, 11.42, 12.92), (n1 - 0.1, n1, 11.42, 12.92)], -0.12, -0.2, faces="flrtb", fine=True, **LIME)
        f.text("CENTRAL STATION", m, 11.75, 0.88, -0.13, "sorts-mill-goudy", spacing=0.12, wide=12.4, fine=True, curve=2, depth=0.06, side=tone(LIME, 0.62)["color"], color=tone(LIME, 0.78)["color"], mat=STONE, light=0.0005, prog=WITH_LAMPS)
        for i in (-1, 1):
            c = shapely.Point(m + i * 7.44, 12.18)
            f.sheet(c.buffer(0.62, 6).difference(c.buffer(0.48, 6)), -0.1, -0.2, fine=True, **LIME)
            a, b = sorted((m + i * 8.25, m + i * 11.05))
            leaf = shapely.union_all([shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(a + 0.35 + k * 0.7, 12.18 + 0.14 * (-1) ** k).buffer(1, 3), 0.42, 0.17), 38 * (-1) ** (k + (i > 0))) for k in range(4)])
            f.sheet(box(a, 11.68, b, 11.74).union(box(a, 12.62, b, 12.68)).union(leaf), -0.12, -0.2, fine=True, **tone(LIME, 0.9))


def tower_side(f, C, lit, rows=5, cream=True):
    """One side of the brick tower: pairs of sash under stone strips; lamps on the ledge below light the piers."""
    H = [(15.15 + 3.6 * k, 17.55 + 3.6 * k) for k in range(rows)]
    holes = [(c + d - 0.64, c + d + 0.64, a, b) for c in C for d in (-0.96, 0.96) for a, b in H]
    top = 32.7 if cream else CREST - 0.05
    if lit:
        mid = np.array([(a + b) / 2 for a, b in zip([C[0] - 4.8, *C], [*C, C[-1] + 4.8])])
        light = lambda s, h: 0.00042 * np.exp(-(h - 14.0) / 5.5) * np.maximum(0.12, 1 - np.min(np.abs(s[..., None] - mid), -1) / 1.35) + 0.000012
        washed(f, holes, 13.4, top, light, 0.22, **BRICKS)
    else:
        opened(f, holes, 9.0, top, 0.22, **BRICKS)
    hung(f, holes, -0.2, (26, 28, 34), use=HOTEL, blinds=0.6, level=0.015)
    f.blocks([(c - 1.85, c + 1.85, b, b + 0.3) for c in C for _, b in H], 0.05, faces="flrb", **LIME)
    f.blocks([(c - 1.85, c + 1.85, a - 0.17, a) for c in C for a, _ in H], 0.09, faces="flrtb", fine=True, **LIME)


def crown(f, s0=0.0, caps=(False, False)):
    """Cream terracotta: architrave, frieze with a roundel over every pier, dentils, cornice, a crest of palmettes. Turns the corners."""
    L, light = f.L, dict(light=0.00055, prog=WITH_LAMPS)
    f.run([(0.0, 0.0), (0.16, 0.0), (0.16, 0.3), (0.0, 0.3)], 32.7, s0, caps=caps, **LIME)
    f.wall(s0, L, 33.0, 34.25, 0.04, **LIME, **light)
    disc = shapely.union_all([shapely.Point(s, 33.6).buffer(0.3, 5).difference(shapely.Point(s, 33.6).buffer(0.17, 4)) for s in f.row(2.45, s0, L)])
    f.sheet(disc, 0.12, 0.04, fine=True, **LIME)
    cornice(f, 34.2, 1.15, 0.95, LIME, s0, dentils=0.5, brackets=1.3, caps=caps)
    f.run([(0.0, 0.0), (0.0, 0.3), (-0.65, 0.3)], 35.35, s0, out=0.35, caps=caps, **LIME)
    f.studs(f.row(0.86, s0 + 0.3, L - 0.3), 0.34, CREST, CREST + 0.34, 0.33, 0.1, faces="flrtb", **LIME)
    f.studs(f.row(5.15, s0 + 0.4, L - 0.4, 0.6, ends=True), 0.62, CREST, CREST + 0.62, 0.36, 0.02, faces="flrtb", fine=False, **LIME)


@landmark("central_station", "station")
def central_station(p):
    p.b.ground = None
    main, north, south = p.face((SOUTH, 0), (NORTH, 0)), p.face((NORTH, 0), (NORTH, DEEP)), p.face((SOUTH, 1.8), (SOUTH, 0))
    first, second = [c - SOUTH for c in FIRST], [c - SOUTH for c in SECOND]
    mid = second[0] - OPEN / 2  # the pier at the south corner of the tower: a narrow strip, then a broad one with a sunken field
    kinds = ["shop", "shop", "shop", "door", "side", "side", "side", "door", "door", "door", "door", "door", "side", "side"]
    piers = [(0, first[0] - OPEN / 2, -0.04), (first[4] + OPEN / 2, mid - 3.2, -0.1), (mid - 3.2, mid - 2.5, 0.1), (mid - 2.5, mid - 0.7, 0.03), (mid - 0.7, mid, 0.1), (second[8] + OPEN / 2, main.L, -0.04)]
    base_front(main, first + second, piers, [*first[2:], *second[:2], *second[7:]], kinds, (second[2] - 1.85, second[6] + 1.85), blank=first[:2])
    base_front(north, SIDE, [(0, SIDE[0] - OPEN / 2, -0.04), (SIDE[8] + OPEN / 2, DEEP, -0.04)], SIDE, ["shop", "side", "shop", "shop", "shop", "side", "shop", "side", "shop"], caps=(False, True))
    for f, S in ((main, (1.2, mid - 1.6, main.L - 1.5)), (north, (0.9, DEEP - 0.95))):
        for s in S:
            panel(f, s, w=1.3 if f is north else 1.5)
    # South end of the limestone, where the brick wall over the forecourt meets it.
    south.blocks([(0, south.L, -1.6, 0.5), (0, south.L, 0.5, SPRING + 0.1), (0, south.L, SPRING + 0.1, 13.12)], -0.04, -0.3, faces="f", **LIME)
    for y in (SPRING - 0.2, 4.95 + PLAZA - 6.2):
        south.run([(0.0, 0.0), (0.09, 0.0), (0.12, 0.3), (0.0, 0.3)], y, out=-0.04, caps=(True, False), **LIME)
    south.run([(0.0, 0.0), (0.27, 0.0), (0.27, 0.18), (0.0, 0.18)], ATTIC - 0.18, out=0.03, caps=(True, False), **LIME)
    cornice(south, 13.1, TOP - 13.1, 0.75, LIME, dentils=0.42, at=-0.2, caps=(True, False))
    south.run([(0.0, 0.0), (0.0, 0.42), (0.05, 0.42), (0.05, 0.52), (-0.35, 0.52)], TOP - 0.02, out=-0.5, caps=(True, False), **LIME)
    # Canopy with a red edge over the hotel door, the black box sign over the southern one, blue signs at the corner.
    c = second[3]
    canopy(main, c - 2.9, c + 2.9, 3.7, 1.9, 0.3, STEEL, rods=2, lamps=3)
    main.text("CENTRAL STATION HOTEL", c, 3.75, 0.2, 1.93, "josefin-sans", weight=700, fine=True, color=(226, 40, 34), mat=LAMP, light=1.2, prog=WITH_POWER, depth=0.0, curve=2)
    main.d.tube([main.at(c - 2.9, 3.68, 1.93), main.at(c + 2.9, 3.68, 1.93)], 0.02, sides=5, color=(255, 60, 44), mat=LAMP, light=2.6, prog=WITH_POWER)
    c = first[3]
    main.blocks([(c - 1.75, c + 1.75, 4.1, 6.2)], 0.75, 0.55, faces="flrtb", **BLACK)
    for k, w in enumerate(("CENTRAL", "STATION", "HOTEL")):
        main.text(w, c, 5.62 - k * 0.62, 0.42, 0.76, "josefin-sans", weight=700, spacing=0.1, color=(236, 226, 204), mat=LAMP, light=0.35, prog=WITH_POWER, depth=0.0, curve=2)
    canopy(main, c - 2.1, c + 2.1, 3.45, 1.6, 0.25, STEEL, lamps=2)
    for f, s in ((main, main.L - 0.8), (north, 0.8)):
        hanging(f, s, 5.1, 6.4, 1.5, paint(24, 56, 122), ["CENTRAL", "STATION", "HOTEL"], dict(color=(255, 238, 232), mat=LAMP), out=0.45, thick=0.3, cap=0.25, font="josefin-sans", glow=1.6, rim=dict(color=(255, 70, 60), mat=LAMP, light=2.2, prog=WITH_POWER), prog=WITH_POWER)
    # Tower with its crown on the two street sides, plain brick towards the tracks.
    east, side = p.face((A, W0), (B, W0)), p.face((B, W0), (B, W1))
    west, back = p.face((B, W1), (A, W1)), p.face((A, W1), (A, W0))
    tower_side(east, [c - A for c in SECOND], True)
    tower_side(side, [c - W0 for c in SIDE[:3]], True)
    tower_side(west, [B - c for c in SECOND[::-1]], False, cream=False)
    tower_side(back, [W1 - c for c in SIDE[2::-1]], False, cream=False)
    crown(east)
    crown(side, caps=(False, True))
    crown(back, back.L - 1.5, caps=(True, False))
    grey, white = matte(168, 170, 170), (166, 166, 164)
    roof(p.b, rect(A, W0, B, W1), 35.0, CREST - 0.05, 0.4, (150, 154, 156), BRICKS, LIME)
    ladder(west, 21.0, 4.2, 10.5, 32.5, 3.6)
    house(p.b, rect(35.6, 8.0, 53.4, 15.95), 34.9, 39.6, BRICKS, (150, 154, 156), 0.4, coping=LIME)
    house(p.b, rect(38.6, 12.8, 40.4, 15.2), 39.1, 42.0, BRICKS, (140, 142, 144), 0.1)
    unit(p, 43.1, 4.9, 9.0, 3.0, 35.0, 37.25)
    for q in ((45.0, 12.0, 1.4, 1.2, 40.2), (49.4, 14.4, 1.6, 1.0, 40.2), (51.4, 10.0, 1.0, 1.0, 40.0)):
        unit(p, *q[:4], 39.2, q[4])
    # Mast of the radio aerials on the south-west corner, dishes on their posts.
    m = (30.6, 13.5)
    lattice(p.b, m, 0.95, 0.4, 35.0, 54.0, paint(120, 122, 122), 8)
    for y, r, turn in ((50.5, 0.9, 0.4), (47.0, 1.3, 0.2), (45.5, 0.6, 2.4), (52.0, 0.7, 3.6)):
        dish(p.b, (m[0] + 0.9 * np.cos(turn), m[1] + 0.9 * np.sin(turn)), y, r, turn - 1.55, grey)
    for k in range(3):
        a = 0.5 + k * 2 * np.pi / 3
        e = (m[0] + 1.6 * np.cos(a), m[1] + 1.6 * np.sin(a))
        p.b.beam(up(m, 53.6), up(e, 53.6), 0.07, 0.07, **IRON)
        for j in (-0.5, 0.5):
            p.b.box(up((e[0] - j * np.sin(a), e[1] + j * np.cos(a)), 53.7), (0.3, 1.9, 0.18), heading(a), **grey)
    mast(p.b, (53.4, 1.6), 35.0, 41.4, 0.1)
    dish(p.b, (53.4, 1.4), 41.6, 1.25, -2.2, grey)
    p.b.lathe([(0.0, -0.2), (0.16, -0.1), (0.16, 0.12), (0.0, 0.2)], center=up(m, 54.9), sides=8, color=(255, 60, 40), mat=LAMP, light=5.0, prog=WITH_LAMPS)
    p.lamp("red", 32, up(m, 54.9))
    lower_roofs(p, white, grey)
    forecourt(p)
    p.place([(1.9, -0.2), (77.6, -0.2), (77.6, 44.0), (49.4, 44.0), (49.4, 39.2), (23.6, 38.4), (14.2, 36.2), (2.4, 32.8)], CREST, basis="measured")


def heading(angle):
    """Turn of a box whose thin side looks towards an angle of the plan."""
    return angle + np.pi / 2


def lower_roofs(p, white, grey):
    """Everything west of the street front: the shed roof over the old concourse, the hipped hall, the long gabled hall, the north wing."""
    red, dark, green = brick(136, 74, 58), (52, 50, 48), dict(color=(92, 136, 134), mat=METAL)
    pale = dict(color=white, mat=MATTE)
    # Flat roof between the halls, its outer wall following the curve of the tracks.
    ring = [(13.9, 1.0), (59.7, 1.0), (59.7, 43.7), (49.6, 43.6), (49.6, 38.9), (33.5, 38.7), (23.6, 38.0), (18.6, 37.0), (14.4, 35.9), (13.9, 34.6)]
    lid(p.b, ring, 9.8, **pale)
    outer = [(59.7, 43.7), (49.6, 43.6), (49.6, 38.9), (33.5, 38.7), (23.6, 38.0), (18.6, 37.0), (14.4, 35.9), (13.9, 34.6)]
    shop = dict(use=SHOP, shop=True, level=0.012, blinds=0.1)
    for a, c in zip(outer, outer[1:]):
        f = p.face(a, c)
        n = int(f.L / 4.4)
        holes = [((k + 0.5) * f.L / n - 1.25, (k + 0.5) * f.L / n + 1.25, PLAZA + 0.1, PLAZA + 3.2) for k in range(n)]
        opened(f, holes, -1.5, 10.4, 0.3, **red)
        for q in holes:
            glass(f, *q, -0.28, 3, 3, dark, NIGHT, **shop)
        f.run([(0.0, 0.0), (0.05, 0.0), (0.05, 0.12), (-0.35, 0.12)], 10.4, caps=False, mitre=0.0, **LIME)
        r = p.face(c, a).sub(0, f.L, -0.3)
        r.wall(0, r.L, 9.7, 10.52, 0.0, **red)
    # Shed roof of the south end with its three long monitors, two of them glazed.
    h = lambda u: 12.5 - (u - 4.0) * 0.226
    w = lambda u: 32.5 + (u - 2.75) * 0.188
    quads(p.b, [[up((3.0, 1.0), h(3.0)), up((13.9, 1.0), h(13.9)), up((13.9, w(13.9)), h(13.9)), up((3.0, w(3.0)), h(3.0))]], **pale)
    for v0, v1, lit in ((25.2, 28.6, True), (15.9, 19.3, True), (6.6, 10.0, False)):
        a, c, t = 4.7, 12.6, 0.95
        q = [(a, v0), (c, v0), (c, v1), (a, v1)]
        for (a0, a1), (c0, c1) in zip(q, q[1:] + q[:1]):
            quads(p.b, [[up((a0, a1), h(a0) - 0.1), up((c0, c1), h(c0) - 0.1), up((c0, c1), h(c0) + t), up((a0, a1), h(a0) + t)]], **tone(pale, 0.85))
        top = [up(e, h(e[0]) + t) for e in q]
        quads(p.b, [top], **(dict(color=(34, 54, 74), mat=GLASS) if lit else pale))
        if lit:
            for k in range(8):
                u = a + (c - a) * k / 7
                p.d.beam(up((u, v0), h(u) + t + 0.02), up((u, v1), h(u) + t + 0.02), 0.07, 0.07, **matte(190, 192, 190))
    unit(p, 6.2, 4.2, 2.4, 1.8, h(6.2), h(6.2) + 1.6)
    unit(p, 11.6, 12.2, 1.8, 1.8, h(11.6), h(11.6) + 1.1)
    # Brick box behind the front, its parapet a little higher than the roof.
    q = rect(13.9, 0.9, A + 0.02, 15.95)
    walls(p.b, q, 9.7, 14.3, **red)
    roof(p.b, q, 13.7, 14.35, 0.35, white, red, LIME)
    # Hipped hall and the long hall of the trains' upper level, both under green metal.
    walls(p.b, rect(18.9, 19.7, 29.7, 34.1), 9.7, 11.6, **red)
    hip(p.b, rect(18.9, 19.7, 29.7, 34.1), 11.55, 1.75, 0.12, **green)
    q = (31.3, 19.8, 55.3, 34.1)
    for g in p.faces(q):
        g.win(0, g.L, 9.8, 14.55, 1, max(2, int(g.L / 3.6)), dict(w=2.4, h=2.8, recess=0.2, mull=(0.6, 0.93), bar=0.06, frame=(40, 60, 54), use=HOTEL, level=0.013, blinds=0.0, lift=0.3), **red)
    gable(p.b, 31.6, 19.8, 55.0, 34.1, 14.5, 16.35, along="u", **green)
    for f in (p.face((55.3, 19.8), (55.3, 34.1)), p.face((31.3, 34.1), (31.3, 19.8))):
        parapet(f, [(0, 14.75), (f.L / 2, 16.65), (f.L, 14.75)], 14.4, red, 0.3, cap=LIME)
    for v in (19.8, 33.8):
        p.b.box(up((43.3, v + 0.15), 14.65), (23.4, 0.3, 0.3), skip=("-y",), **LIME)
    # North wing with its ducts and plant, and the shaft of the lifts beside the tower.
    q = [(59.7, 15.9), (76.7, 15.9), (76.7, 43.6), (59.7, 43.6)]
    for f in (p.face(q[3], q[0]), p.face((76.7, 43.6), q[3])):
        f.wall(0, f.L, 9.7 if f.L > 20 else -1.5, 14.25, 0.0, **red)
    roof(p.b, q, 13.75, 14.3, 0.35, white, red, LIME)
    shaft = rect(63.4, 15.9, 69.6, 18.7)
    house(p.b, shaft, 13.7, 28.7, BRICKS, white, 0.5, coping=LIME)
    for u, v, a, b, y in ((67.1, 36.6, 4.4, 3.8, 16.9), (67.0, 31.5, 6.0, 3.4, 17.0), (67.2, 22.5, 5.4, 3.8, 17.0)):
        unit(p, u, v, a, b, 13.75, y)
    for u, v0, v1 in ((63.4, 19.2, 34.2), (71.1, 17.2, 34.2)):
        p.b.box(up((u, (v0 + v1) / 2), 14.2), (0.8, 0.7, v1 - v0), skip=("-y",), **grey)


def forecourt(p):
    """South side, five metres above Main Street at the level of the tracks: glass doors under an old riveted canopy, and a new folded roof."""
    red, dark, rivet = brick(140, 78, 60), paint(46, 44, 44), paint(58, 56, 56)
    f = p.face((2.75, 32.5), (2.75, 1.8))
    y, frame = PLAZA, (52, 50, 48)
    mids = [4.9 + 4.72 * k for k in range(6)]
    holes = [(c - (1.5 if k == 0 else 1.92), c + (2.7 if k == 0 else 1.92 if k < 5 else 2.0), y - 0.6, y + 3.6) for k, c in enumerate(mids)]
    small = [(c - 1.42, c + 1.42, 10.72, 11.9) for c in mids]
    opened(f, holes + small, 0.0, 13.55, 0.35, **red)
    f.run([(0.0, 0.0), (0.06, 0.0), (0.06, 0.14), (-0.4, 0.14)], 13.55, caps=True, **LIME)
    back = p.face((2.75, 1.8), (2.75, 32.5)).sub(0, f.L, -0.35)
    back.wall(0, back.L, 9.7, 13.6, 0.0, **red)
    for q in small:
        glass(f, *q, -0.18, 3, 1, (58, 56, 54), use=HOTEL, level=0.015, blinds=0.1)
    shop = dict(use=SHOP, shop=True, level=0.021, blinds=0.0)
    for k, (a, b, _, h) in enumerate(holes):
        f.blocks([(a, b, y - 1.5, y)], -0.1, -0.35, faces="ft", color=(130, 126, 118), mat=CONCRETE)
        if k in (0, 5):
            m, r = (a + b) / 2, 1.9 if k == 0 else 1.0
            for s0, s1 in ((m - r, m), (m, m + r)) if k == 0 else ((m - r, m + r),):
                door(f, s0, s1, y, y + 2.45, -0.3, frame, NIGHT, 2, **shop)
            glass(f, a, m - r, y, y + 2.45, -0.3, 1, 2, frame, **shop)
            glass(f, m + r, b, y, y + 2.45, -0.3, 1, 2, frame, **shop)
            glass(f, a, b, y + 3.12, h, -0.3, 4, 1, frame, **shop)
            f.blocks([(a, b, y + 2.45, y + 3.12)], -0.18, -0.35, faces="ftb", **STEEL)
            f.text("HOTEL" if k == 0 else "STATION", m, y + 2.58, 0.42, -0.1, "josefin-sans", weight=700, spacing=0.06, color=(255, 232, 196), mat=LAMP, light=1.2, prog=WITH_POWER, depth=0.05, curve=3)
        else:
            glass(f, a, b, y, y + 2.45, -0.3, 4, 3, frame, **shop)
            glass(f, a, b, y + 2.45, h, -0.3, 4, 1, frame, **shop)
    s = mids[2]
    tubes(f, [(s - 1.3, y + 2.95), (s + 1.3, y + 3.05)], (70, 255, 200), 3.0, 0.03, out=-0.2)
    # West wall towards the tracks: the parapet steps down with the shed roof.
    g = p.face((13.9, 34.6), (2.75, 32.5))
    windows = [(1.0, 3.4, y + 0.1, y + 3.2), (4.5, 6.9, y + 0.1, y + 3.2), (8.0, 10.4, y + 0.1, y + 3.2)]
    opened(g, windows, 0.0, 10.3, 0.3, **red)
    for q in windows:
        glass(g, *q, -0.28, 3, 3, frame, **shop)
    steps = [(0.0, 3.0, 11.0), (3.0, 5.9, 11.9), (5.9, 8.7, 12.75), (8.7, g.L, 13.55)]
    g.blocks([(a, b, 10.3, h) for a, b, h in steps], 0.0, -0.35, faces="flrb", **red)
    b_ = p.face((2.75, 32.5), (13.9, 34.6)).sub(0, g.L, -0.35)
    b_.blocks([(g.L - b, g.L - a, 9.6, h) for a, b, h in steps], 0.0, faces="f", **red)
    g.blocks([(a, b, h, h + 0.14) for a, b, h in steps], 0.06, -0.41, faces="flrtb", **LIME)
    # The old canopy: riveted posts whose brackets meet in arches, a flat roof with a deep edge.
    u0, top, v0, v1 = -1.95, 10.4, 3.4, 31.4
    p.b.box(up(((u0 + 2.7) / 2, (v0 + v1) / 2), top - 0.12), (2.7 - u0, 0.24, v1 - v0), skip=("+y",), **rivet)
    lid(p.b, rect(u0, v0, 2.7, v1), top, color=(150, 146, 138), mat=METAL)
    e = p.face((0.3, v1), (0.3, v0))
    edge = p.face((u0, v1), (u0, v0))
    edge.blocks([(0, edge.L, top - 0.5, top - 0.1)], 0.03, -0.1, faces="flrb", **rivet)
    feet = [1.3 + 6.4 * k for k in range(5)]
    arc = lambda s, i: poly([(s, top - 0.5), *[(s + i * (3.1 - 2.95 * np.cos(t)), 8.05 + 1.85 * np.sin(t)) for t in np.linspace(0, np.pi / 2, 7)], (s + i * 3.1, top - 0.5)])
    ribs = shapely.union_all([arc(s, i) for s in feet for i in (-1, 1)]).intersection(box(0, 0, e.L, 12))
    e.sheet(ribs, 0.07, -0.07, **rivet)
    r = p.face((0.3, v0), (0.3, v1))
    r.sheet(shapely.affinity.scale(ribs, -1, 1, origin=(e.L / 2, 0)), 0.07, **rivet)
    e.blocks([(s - 0.17, s + 0.17, y - 0.1, top - 0.3) for s in feet], 0.17, -0.17, faces="flrb", **rivet)
    e.studs([s + d for s in feet for d in (-0.12, 0.12)], 0.035, y + 0.2, top - 0.6, 0.19, 0.17, faces="f", **tone(rivet, 1.35))
    e.blocks([(0, e.L, top - 0.62, top - 0.24)], 0.09, -0.09, faces="fb", **rivet)
    for s in feet:
        for d in (1.5, 1.95, 4.45, 4.9):
            if s + d < e.L:
                q = e.plan(s + d, -1.0)
                p.d.box(up(q, top - 0.42), (0.17, 0.3, 0.17), skip=("-y", "+y"), **dark)
                p.d.box(up(q, top - 0.55), (0.13, 0.05, 0.13), skip=("+y",), color=(255, 236, 206), mat=LAMP, light=4.0, prog=WITH_LAMPS)
    # Its lower continuation to the platform.
    p.b.box(up((0.15, 38.3), 9.5), (3.5, 0.3, 13.8), **rivet)
    for v in (32.6, 36.4, 40.2, 44.0):
        for u in (-1.3, 1.6):
            p.b.box(up((u, v), (y + 9.4) / 2), (0.18, 9.4 - y, 0.18), skip=("-y", "+y"), **rivet)
    folded_roof(p, dark)
    # On the paving: an oval bed of grasses and five old buffer stops from the days of ten tracks.
    u, v = p.local(55.25, -1460.0)
    bed = shapely.affinity.scale(shapely.Point(u, v).buffer(1.0, quad_segs=6), 1.6, 6.2)
    kerb = np.asarray(bed.buffer(0.18, 2).exterior.coords)[:-1]
    pale = dict(color=(150, 146, 136), mat=CONCRETE)
    walls(p.b, ccw(kerb), y - 0.4, y + 0.24, **pale)
    lid(p.b, ccw(kerb), y + 0.24, **pale)
    meadow(p, bed, y + 0.25, 0.85)
    for e in (77.0, 69.3, 64.8, 57.5, 51.5):
        buffer_stop(p, *p.local(e, -1445.2), y)


def buffer_stop(p, u, v, y):
    """Old rails riveted into two wedges with a heavy beam across, facing the tracks that are gone."""
    iron = paint(48, 40, 36)
    for w in (-0.72, 0.72):
        p.d.beam(up((u - 0.1, v + w), y), up((u - 0.1, v + w), y + 1.42), 0.12, 0.16, up=(1, 0, 0), **iron)
        p.d.beam(up((u + 1.75, v + w), y + 0.05), up((u - 0.1, v + w), y + 1.3), 0.11, 0.15, **iron)
        p.d.beam(up((u - 0.5, v + w), y + 0.07), up((u + 1.9, v + w), y + 0.07), 0.13, 0.14, **iron)
    p.b.beam(up((u - 0.24, v - 1.2), y + 1.12), up((u - 0.24, v + 1.2), y + 1.12), 0.22, 0.34, **iron)
    p.d.beam(up((u + 0.5, v - 0.72), y + 0.82), up((u + 0.5, v + 0.72), y + 0.82), 0.1, 0.12, **iron)


def folded_roof(p, dark):
    """The roof over the drive: two rows of twin posts under the valleys, wings that rise to both sides, coloured light on their ribs."""
    y = PLAZA
    fold = [(28.2, y + 7.5), (25.4, y + 6.5), (22.5, y + 7.5), (19.6, y + 6.5), (16.7, y + 7.5)]
    u0, u1 = -19.3, -2.6
    for (v0, h0), (v1, h1) in zip(fold, fold[1:]):
        quads(p.b, [[up((u0, v1), h1), up((u1, v1), h1), up((u1, v0), h0), up((u0, v0), h0)]], color=(196, 196, 198), mat=METAL)
        q = [up((u0, v0), h0 - 0.12), up((u1, v0), h0 - 0.12), up((u1, v1), h1 - 0.12), up((u0, v1), h1 - 0.12)]
        valley = 1 if h1 < h0 else 0
        light = lambda x, m=min(h0, h1): 0.0012 + 0.006 * np.exp(-np.maximum(x[:, 1] - m + 0.1, 0) / 0.45)
        quads(p.b, [q], color=(168, 170, 204), mat=LIGHTBOX, light=light, prog=WITH_LAMPS)
        for u in (u0, u1):
            p.b.beam(up((u, v0), h0 - 0.12), up((u, v1), h1 - 0.12), 0.16, 0.36, **dark)
        lo, hi = ((v1, h1), (v0, h0)) if valley else ((v0, h0), (v1, h1))
        for j in range(7):
            u = u0 + (u1 - u0) * (j + 0.5) / 7
            for i in (-1, 1):  # tapered plates seen from both sides
                r = [up((u + i * 0.03, lo[0]), lo[1] - 0.75), up((u + i * 0.03, hi[0]), hi[1] - 0.25), up((u + i * 0.03, hi[0]), hi[1] - 0.12), up((u + i * 0.03, lo[0]), lo[1] - 0.12)]
                flip = (i > 0) == (hi[0] > lo[0])
                quads(p.b, [r if flip else r[::-1]], color=(150, 146, 200), mat=LIGHTBOX, light=0.004, prog=WITH_LAMPS)
        for j in range(1, 6):
            t = j / 6
            m = (v0 + (v1 - v0) * t, h0 + (h1 - h0) * t - 0.2)
            p.d.beam(up((u0, m[0]), m[1]), up((u1, m[0]), m[1]), 0.05, 0.14, **tone(dark, 1.3))
    for v, h in (fold[0], fold[2], fold[4]):
        p.b.beam(up((u0, v), h - 0.16), up((u1, v), h - 0.16), 0.14, 0.34, **dark)
    for v, h in (fold[1], fold[3]):
        p.b.beam(up((u0, v), h - 0.5), up((u1, v), h - 0.5), 0.3, 0.5, **dark)
        for u in (-16.4, -5.4):
            for d in (-0.2, 0.2):
                p.b.box(up((u + d, v), (y + h - 0.6) / 2), (0.17, h - 0.6 - y, 0.42), skip=("-y", "+y"), **dark)
        for u in np.linspace(u0 + 0.8, u1 - 0.8, 8):
            for d in (-0.22, 0.22):
                p.d.box(up((u, v + d), h - 0.8), (0.12, 0.1, 0.12), color=(150, 150, 255), mat=LIGHTBOX, light=1.5, prog=WITH_LAMPS)


@landmark("station_platform", "station")
def platform(p):
    """Island roof on one row of steel posts along the raised tracks. u northwards."""
    steel, tin = paint(66, 74, 78), dict(color=(128, 134, 138), mat=METAL)
    y = 5.75
    L, h = 110.0, 11.5
    for a, b, i in ((-2.35, 0.0, 1), (0.0, 2.35, -1)):
        h0, h1 = (h + 0.45, h) if i > 0 else (h, h + 0.45)
        quads(p.b, [[up((0, a), h0 + 0.12), up((L, a), h0 + 0.12), up((L, b), h1 + 0.12), up((0, b), h1 + 0.12)]], **tin)
        quads(p.b, [[up((L, a), h0), up((0, a), h0), up((0, b), h1), up((L, b), h1)]], color=(150, 148, 138), mat=PAINT, light=0.0012, prog=WITH_LAMPS)
    for v in (-2.35, 2.35):
        p.b.beam(up((0, v), h + 0.42), up((L, v), h + 0.42), 0.1, 0.26, **steel)
    p.b.beam(up((0, 0), h - 0.14), up((L, 0), h - 0.14), 0.16, 0.3, **steel)
    for u in np.arange(2.0, L, 6.05):
        p.b.box(up((u, 0), (y + h) / 2), (0.24, h - y, 0.24), skip=("-y",), **steel)
        for i in (-1, 1):
            p.d.beam(up((u, 0), h - 1.0), up((u, i * 2.2), h + 0.25), 0.09, 0.16, **steel)
        p.d.box(up((u + 3.0, 0), h - 0.36), (1.2, 0.08, 0.2), color=(255, 232, 200), mat=LAMP, light=1.6, prog=WITH_LAMPS)
    lid(p.b, rect(-3.0, -1.9, L + 3, 1.9), y + 0.02, color=(146, 142, 134), mat=CONCRETE)
    for v0, v1 in ((-1.9, -1.6), (1.6, 1.9)):
        lid(p.d, rect(-3.0, v0, L + 3, v1), y + 0.035, color=(196, 164, 60), mat=MATTE)
    p.place(rect(-0.2, -2.5, L + 0.2, 2.5), h + 0.6, basis="measured")
