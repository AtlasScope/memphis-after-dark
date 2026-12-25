"""Central Station: a red brick tower on a tall limestone base of 1914, a hotel since 2019; its platform and forecourt.

Axes of the main plot: u northwards along Main Street from the south-east corner, v away from the street (westwards).
Heights above 78.5 m NAVD88. Bays were counted and scaled in a frontal photograph, masses taken from the 2017 lidar.
"""
from southmain.kit import *  # noqa: F403
from southmain.site import landmark

LIME = stone(182, 170, 146)
BRICKS = brick(122, 50, 42)
NAVY = paint(30, 35, 50)
STEEL = paint(44, 46, 50)
BAY, OPEN = 5.15, 3.44
SPRING, ATTIC, TOP = 9.95, 11.2, 13.85  # tops of the pilasters, of the architrave, of the cornice
CREST = 35.1
wash = lambda h: 0.0135 * np.exp(-np.maximum(h, 0) / 5.5) + 0.0016


def filling(f, c, kind):
    """What stands between two pilasters: navy metal and glass over two storeys."""
    a, b, o = c - OPEN / 2, c + OPEN / 2, -0.62
    win = dict(use=HOTEL, level=0.05, blinds=0.35)
    f.blocks([(a, b, 9.42, SPRING), (a, b, 3.62, 5.3)], o + 0.08, o, faces="fb", **NAVY)
    sides = [(a + 0.08, a + 0.78), (a + 0.9, b - 0.9), (b - 0.78, b - 0.08)]
    f.blocks([(a, a + 0.08, 5.3, 9.42), (b - 0.08, b, 5.3, 9.42), (a + 0.78, a + 0.9, 5.3, 9.42), (b - 0.9, b - 0.78, 5.3, 9.42), (a, b, 8.42, 8.54), (a, b, 5.3, 5.42)], o + 0.1, o, faces="flrt", **NAVY)
    for s0, s1 in sides:
        glass(f, s0, s1, 5.42, 8.42, o, 1, 1, NAVY["color"], NIGHT, **win)
        glass(f, s0, s1, 8.54, 9.42, o, 2 if s1 - s0 > 1 else 1, 1, NAVY["color"], NIGHT, bar=0.05, **win)
    f.blocks([(a + 0.12 + k * 1.09, a + 1.13 + k * 1.09, 3.95, 5.0) for k in range(3)], o + 0.12, o + 0.08, faces="flrtb", fine=True, **tone(NAVY, 1.5))
    f.blocks([(a + 0.34 + k * 1.09, a + 0.91 + k * 1.09, 4.2, 4.75) for k in range(3)], o + 0.17, o + 0.12, faces="flrtb", fine=True, **tone(NAVY, 1.9))
    y = f.highest(a, b) + 0.02
    shop = dict(use=SHOP, shop=True, level=0.09, blinds=0.1)
    if kind == "door":
        f.blocks([(a, b, 2.5, 3.05)], o + 0.16, o, faces="ftb", **tone(NAVY, 1.4))
        f.studs(f.row(0.29, a, b, 0.16), 0.16, 3.05, 3.24, o + 0.14, o, faces="flrt", **tone(NAVY, 1.7))
        glass(f, a, b, 3.05, 3.62, o, 4, 1, NAVY["color"], **shop)
        glass(f, a, a + 0.72, y, 2.5, o, 1, 1, NAVY["color"], **shop)
        glass(f, b - 0.72, b, y, 2.5, o, 1, 1, NAVY["color"], **shop)
        door(f, a + 0.72, b - 0.72, y, 2.5, o, NAVY["color"], NIGHT, 2, **shop)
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


def base_front(f, bays, piers, attic, kinds, name=None):
    """Limestone front: giant order, architrave, attic, cornice. bays: middles; piers: (from, to) of the solid ends."""
    L = f.L
    f.b.ground = None
    S = [round((a + b) / 2, 3) for a, b in zip(bays, bays[1:]) if b - a < BAY + 0.1]
    pilasters(f, S, BAY - OPEN - 0.05, 0.0, SPRING + 0.1, 0.0, LIME, back=-0.7, light=wash)
    for a, b in piers:
        for y0, y1 in ((-1.6, 1.0), (1.0, 3.2), (3.2, 6.0), (6.0, SPRING + 0.1)):
            f.blocks([(a, b, y0, y1)], -0.04, -0.7, faces="flr", light=lambda x: wash(x[:, 1]), prog=WITH_LAMPS, **LIME)
        n = max(1, int((b - a) / 1.9))
        pilasters(f, [a + (b - a) * (k + 0.5) / n for k in range(n)] if n > 1 else [], 1.3, 0.0, SPRING + 0.1, 0.05, LIME, back=-0.1, light=wash, flutes=0)
    for c, kind in zip(bays, kinds):
        filling(f, c, kind)
    f.blocks([(0, L, SPRING + 0.1, ATTIC - 0.18)], 0.03, -0.72, faces="fb", light=0.0024, prog=WITH_LAMPS, **LIME)
    f.blocks([(0, L, SPRING + 0.62, ATTIC - 0.18)], 0.08, 0.03, faces="flrb", **LIME)
    f.blocks([(0, L, ATTIC - 0.18, ATTIC)], 0.3, -0.2, faces="flrtb", **LIME)
    up_light = lambda s, h: 0.0032 + 0.0085 * np.exp(-(h - ATTIC) / 0.9)
    holes = [q for c in attic for q in ((c - 1.62, c - 0.42, 11.42, 13.0), (c + 0.42, c + 1.62, 11.42, 13.0))]
    washed(f, holes, ATTIC, 13.1, up_light, 0.3, out=-0.2, nodes=(11.9,), **LIME)
    for q in holes:
        glass(f, *q, -0.45, 1, 2, NAVY["color"], NIGHT, use=HOTEL, level=0.05, blinds=0.5)
    cornice(f, 13.1, TOP - 13.1, 0.75, LIME, dentils=0.42, at=-0.2)
    f.blocks([(0, L, TOP - 0.02, 14.35)], -0.5, -0.85, faces="fbt", **LIME)
    if name:
        n0, n1 = name
        m = (n0 + n1) / 2
        f.blocks([(n0, n1, 11.3, 11.42), (n0, n1, 12.92, 13.02), (n0, n0 + 0.1, 11.42, 12.92), (n1 - 0.1, n1, 11.42, 12.92)], -0.12, -0.2, faces="flrtb", fine=True, **LIME)
        f.text("CENTRAL STATION", m, 11.75, 0.88, -0.13, "sorts-mill-goudy", spacing=0.12, wide=12.7, depth=0.06, side=tone(LIME, 0.62)["color"], color=tone(LIME, 0.78)["color"], mat=STONE, light=0.004, prog=WITH_LAMPS)
        for i in (-1, 1):
            c = shapely.Point(m + i * 7.35, 12.18)
            f.sheet(c.buffer(0.62, 6).difference(c.buffer(0.48, 6)), -0.1, -0.2, fine=True, **LIME)
            a, b = sorted((m + i * 8.3, m + i * 11.1))
            leaf = shapely.union_all([shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(a + 0.35 + k * 0.7, 12.18 + 0.14 * (-1) ** k).buffer(1, 3), 0.42, 0.17), 38 * (-1) ** (k + (i > 0))) for k in range(4)])
            f.sheet(box(a, 11.68, b, 11.74).union(box(a, 12.62, b, 12.68)).union(leaf), -0.12, -0.2, fine=True, **tone(LIME, 0.9))


def tower_side(f, C, lit, rows=5, cream=True):
    """One side of the brick tower: pairs of sash under stone strips; lamps on the ledge below light the piers."""
    H = [(15.15 + 3.5 * k, 17.55 + 3.5 * k) for k in range(rows)]
    holes = [(c + d - 0.67, c + d + 0.67, a, b) for c in C for d in (-1.03, 1.03) for a, b in H]
    top = 32.2 if cream else CREST - 0.05
    if lit:
        mid = np.array([(a + b) / 2 for a, b in zip([C[0] - BAY, *C], [*C, C[-1] + BAY])])
        light = lambda s, h: 0.0115 * np.exp(-(h - 14.0) / 4.6) * np.maximum(0.12, 1 - np.min(np.abs(s[..., None] - mid), -1) / 1.35) + 0.0002
        washed(f, holes, 13.4, top, light, 0.22, **BRICKS)
    else:
        opened(f, holes, 9.0, top, 0.22, **BRICKS)
    hung(f, holes, -0.2, (26, 28, 34), use=HOTEL, blinds=0.6, level=0.05)
    f.blocks([(c - 1.85, c + 1.85, b, b + 0.3) for c in C for _, b in H], 0.05, faces="flrb", **LIME)
    f.blocks([(c - 1.85, c + 1.85, a - 0.17, a) for c in C for a, _ in H], 0.09, faces="flrtb", fine=True, **LIME)


def crown(f):
    """Cream terracotta: architrave, frieze with a roundel over every pier, dentils, cornice, a crest of palmettes."""
    L, up_ = f.L, dict(light=0.0034, prog=WITH_LAMPS)
    f.blocks([(0, L, 32.2, 32.5)], 0.16, faces="flrtb", **LIME)
    f.wall(0, L, 32.5, 33.75, 0.04, **LIME, **up_)
    disc = shapely.union_all([shapely.Point(s, 33.1).buffer(0.3, 5).difference(shapely.Point(s, 33.1).buffer(0.17, 4)) for s in f.row(2.57)])
    f.sheet(disc, 0.12, 0.04, fine=True, **LIME)
    cornice(f, 33.7, 1.15, 0.95, LIME, dentils=0.5, brackets=1.3)
    f.blocks([(0, L, 34.85, CREST)], 0.35, -0.3, faces="flrtb", **LIME)
    f.studs(f.row(0.86, 0.3, L - 0.3), 0.34, CREST, CREST + 0.34, 0.33, 0.1, faces="flrtb", **LIME)
    f.studs([s for s in f.row(5.15, 0.4, L - 0.4, 0.6, ends=True)], 0.62, CREST, CREST + 0.62, 0.36, 0.02, faces="flrtb", fine=False, **LIME)


@landmark("central_station", "station")
def central_station(p):
    p.b.ground = None
    main, north = p.face((0, 0), (78.1, 0)), p.face((78.1, 0), (78.1, 44.7))
    first = [28.0 - BAY * (k + 0.5) for k in range(4, -1, -1)]
    second = [78.1 - 1.75 - BAY * (k + 0.5) for k in range(8, -1, -1)]
    kinds = ["shop", "shop", "shop", "door", "shop", "shop", "door", "door", "door", "door", "door", "door", "shop", "shop"]
    base_front(main, first + second, [(0, 2.25), (28.0, 30.0), (76.35, 78.1)], [first[2], first[3], first[4], second[0], second[1], second[7], second[8]], kinds, (second[2] - 1.3, second[6] + 1.3))
    base_front(north, [1.75 + BAY * (k + 0.5) for k in range(8)], [(0, 1.75), (42.95, 44.7)], [1.75 + BAY * (k + 0.5) for k in range(8)], ["shop", "door", "shop", "shop", "shop", "door", "shop", "shop"])
    for f, S in ((main, (1.1, 29.0, 77.25)), (north, (0.87, 43.8))):
        for s in S:
            panel(f, s)
    # Canopy with a red edge over the hotel door, the black box sign over the southern one, blue signs at the corner.
    c = second[3]
    canopy(main, c - 2.9, c + 2.9, 3.7, 1.9, 0.3, STEEL, rods=2, lamps=3)
    main.text("CENTRAL STATION HOTEL", c, 3.75, 0.2, 1.93, "josefin-sans", weight=700, fine=True, color=(226, 40, 34), mat=LAMP, light=1.2, prog=WITH_POWER, depth=0.0, curve=2)
    main.d.tube([main.at(c - 2.9, 3.68, 1.93), main.at(c + 2.9, 3.68, 1.93)], 0.02, sides=5, color=(255, 60, 44), mat=LAMP, light=2.6, prog=WITH_POWER)
    c = first[3]
    main.blocks([(c - 1.75, c + 1.75, 4.1, 6.2)], 0.75, 0.55, faces="flrtb", **BLACK)
    for k, w in enumerate(("CENTRAL", "STATION", "HOTEL")):
        main.text(w, c, 5.62 - k * 0.62, 0.42, 0.76, "josefin-sans", weight=700, spacing=0.1, color=(236, 226, 204), mat=LAMP, light=0.35, prog=WITH_POWER, depth=0.03, curve=3)
    canopy(main, c - 2.1, c + 2.1, 3.45, 1.6, 0.25, STEEL, lamps=2)
    for f, s in ((main, 77.3), (north, 0.8)):
        hanging(f, s, 5.1, 6.4, 1.5, paint(24, 56, 122), ["CENTRAL", "STATION", "HOTEL"], dict(color=(255, 238, 232), mat=LAMP), out=0.45, thick=0.3, cap=0.25, font="josefin-sans", glow=1.6, rim=dict(color=(255, 70, 60), mat=LAMP, light=2.2, prog=WITH_POWER), prog=WITH_POWER)
    f = main.sub(0, 78.1, 0)
    f.studs([1.75 / 2 + 76.35], 0.12, 0.2, 0.2, 0.0)
    # Tower with its crown on the two street sides, plain brick towards the tracks.
    a, b, w0, w1 = 27.6, 77.65, 0.45, 17.2
    east, side = p.face((a, w0), (b, w0)), p.face((b, w0), (b, w1))
    west, south = p.face((b, w1), (a, w1)), p.face((a, w1), (a, w0))
    tower_side(east, [c - a for c in second], True)
    tower_side(side, [1.3 + BAY * (k + 0.5) for k in range(3)], True)
    tower_side(west, [b - c for c in second[::-1]], False, cream=False)
    tower_side(south, [w1 - w0 - 1.3 - BAY * (k + 0.5) for k in range(2, -1, -1)], False, cream=False)
    crown(east)
    crown(side)
    for f, s0, s1 in ((south, south.L - 1.5, south.L), (west, 0.0, 1.5)):
        f.blocks([(s0, s1, 32.2, CREST)], 0.55, faces="flrtb", **LIME)
    roof(p.b, rect(a, w0, b, w1), 34.3, CREST - 0.05, 0.4, (150, 154, 156), BRICKS, LIME)
    ladder(west, 21.0, 4.2, 10.5, 32.0, 3.55)
    house(p.b, rect(35.8, 8.8, 54.1, 17.0), 34.2, 39.1, BRICKS, (150, 154, 156), 0.3, coping=LIME)
    house(p.b, rect(56.5, 9.6, 61.5, 14.0), 34.2, 37.0, matte(150, 152, 150), (140, 142, 144), 0.2)
    for q in ((42, 4.6, 2.6, 1.8, 1.6), (63, 6.0, 3.4, 2.2, 1.8), (68, 12.0, 2.2, 1.8, 1.5), (72, 5.0, 1.8, 1.4, 1.3)):
        unit(p, *q[:4], 34.3, 34.3 + q[4])
    lattice(p.b, (31.4, 14.4), 0.95, 0.4, 34.3, 54.4, paint(120, 122, 122), 8)
    grey = matte(168, 170, 170)
    for y, r, turn in ((50.5, 0.9, 0.4), (47.0, 1.3, 0.2), (45.5, 0.6, 2.4), (52.0, 0.7, 3.6)):
        dish(p.b, (31.4 + 0.9 * np.cos(turn), 14.4 + 0.9 * np.sin(turn)), y, r, turn - 1.55, grey)
    mast(p.b, (59.2, 3.4), 34.3, 39.6, 0.1)
    dish(p.b, (59.2, 3.2), 39.0, 1.1, -2.2, grey)
    p.b.lathe([(0.0, -0.2), (0.16, -0.1), (0.16, 0.12), (0.0, 0.2)], center=up((31.4, 14.4), 54.7), sides=8, color=(255, 60, 40), mat=LAMP, light=5.0, prog=WITH_LAMPS)
    # Lower wings: roofs behind the parapets, the old concourse, a hipped hall, the edge that follows the tracks.
    red = brick(136, 74, 58)
    lid(p.b, rect(2.0, 0.5, 78.0, 17.4), 13.4, color=(158, 162, 164), mat=MATTE)
    lid(p.b, rect(59.4, 17.0, 78.0, 44.3), 13.4, color=(158, 162, 164), mat=MATTE)
    curve_ = [(0.6, 29.3), (0.6, 4.0), (3.0, 4.0), (3.0, 16.8), (59.7, 16.8), (59.7, 44.9), (52.4, 45.0), (20.5, 39.2), (5.8, 32.8), (5.7, 29.4)]
    house(p.b, curve_, -1.5, 9.95, red, (152, 156, 158), 0.35, coping=LIME)
    for q, h in ((rect(59.65, 17.0, 78.0, 44.65), 14.2), (rect(2.3, 0.6, 28.0, 16.9), 14.2)):
        walls(p.b, q, 9.0, h, skip=(), **red)
        run(p.b, [*ccw(q), ccw(q)[0]], [(-0.3, 0.0), (0.04, 0.0), (0.04, 0.12), (-0.3, 0.12)], h, caps=False, **LIME)
    for g in p.faces(rect(30.6, 20.0, 55.9, 35.3)):
        g.win(0, g.L, 9.9, 14.8, 1, max(2, int(g.L / 3.6)), dict(w=2.4, h=2.8, recess=0.2, mull=(0.6, 0.93), bar=0.06, frame=(40, 60, 54), use=HOTEL, level=0.08, blinds=0.0, lift=0.3), **red)
    gable(p.b, 30.6, 20.0, 55.9, 35.3, 14.8, 16.1, along="u", lip=0.4, over=0.4, wall=red, color=(74, 116, 112), mat=METAL)
    walls(p.b, rect(19.2, 18.4, 30.6, 31.4), 9.9, 11.3, **red)
    hip(p.b, rect(18.9, 18.1, 30.9, 31.7), 11.3, 1.4, 0.0, color=(74, 116, 112), mat=METAL)
    for g in p.faces(curve_)[:0]:
        g.wall(0, g.L, 0, 1)
    forecourt(p)
    p.place([(-0.1, -0.1), (78.2, -0.1), (78.2, 44.8), (52.4, 45.2), (20.5, 39.4), (5.6, 33.0), (0.5, 29.5), (0.2, 0.0)], CREST, basis="measured")


def forecourt(p):
    """South side, five metres above Main Street at the level of the tracks: glass doors under a long flat canopy, two folded roofs."""
    red, dark = brick(140, 78, 60), paint(46, 44, 44)
    f = p.face((0.45, 29.0), (0.45, 3.8))
    y = f.highest(0.5, f.L - 0.5) + 0.03
    y = float(np.clip(y, 4.6, 5.6))
    holes = [(0.9 + k * 4.05, 4.1 + k * 4.05, y - 2, y + 3.0) for k in range(6)]
    opened(f, holes, 0.0, 10.35, 0.35, **red)
    small = [(1.2 + k * 4.05, 3.8 + k * 4.05, y + 3.75, y + 4.55) for k in (0, 1, 3, 4, 5)]
    for q in small:
        glass(f, *q, 0.02, 3, 1, (206, 204, 198), use=HOTEL, level=0.09, blinds=0.1)
    for k, (a, b, _, h) in enumerate(holes):
        shop = dict(use=SHOP, shop=True, level=0.12, blinds=0.0)
        f.blocks([(a, b, y - 1.5, y)], -0.1, -0.35, faces="ft", color=(130, 126, 118), mat=CONCRETE)
        if k in (0, 3):
            door(f, a, b, y, y + 2.3, -0.3, (52, 50, 48), NIGHT, 2, **shop)
            glass(f, a, b, y + 2.3, h, -0.3, 3, 1, (52, 50, 48), **shop)
        else:
            glass(f, a, b, y, h, -0.3, 3, 2, (52, 50, 48), **shop)
    f.blocks([(0, f.L, 10.35, 10.5)], 0.06, -0.3, faces="flrtb", **LIME)
    canopy(f, -4.0, f.L + 0.3, y + 3.35, 3.4, 0.3, dark, under=(112, 100, 88), lamps=9, kcd=1.6)
    for s in np.linspace(-3.4, f.L - 0.4, 8):
        q = f.plan(s, 3.0)
        p.b.box(up(q, y + 1.6), (0.16, 3.4, 0.16), skip=("-y", "+y"), **dark)
        for i in (-1, 1):
            p.d.tube([f.at(s, y + 2.2, 3.0), f.at(s + i * 0.35, y + 2.95, 3.0), f.at(s + i * 1.0, y + 3.33, 3.0)], 0.04, sides=5, caps=False, **dark)
    for words, s in (("HOTEL", 2.5), ("STATION", 18.7)):
        f.text(words, s, y + 2.62, 0.42, 0.1, "josefin-sans", weight=700, color=(255, 96, 70) if s < 9 else (255, 232, 196), mat=LAMP, light=1.4, prog=WITH_POWER, depth=0.06, curve=3)
    # Two folded steel roofs one behind the other; blue and violet light from below on their ribs.
    fold = [(26.4, 3.5), (18.2, 5.6), (15.9, 4.7), (13.9, 5.3)]
    for u0, u1 in ((-9.6, -2.6), (-18.2, -10.4)):
        g = float(np.clip(p.low((u0 + u1) / 2, 18.0), 4.4, 5.6))
        for (v0, h0), (v1, h1) in zip(fold, fold[1:]):
            q = [up((u0, v0), g + h0), up((u0, v1), g + h1), up((u1, v1), g + h1), up((u1, v0), g + h0)]
            n = np.cross(q[1] - np.array(q[0]), q[3] - np.array(q[0]))
            q = q if n[1] > 0 else q[::-1]
            quads(p.b, [np.array(q) + (0, 0.22, 0)], **dark)
            quads(p.b, [np.array(q)[::-1]], color=(120, 112, 190), mat=PAINT, light=0.02, prog=WITH_LAMPS)
            for u in (u0, u1):
                p.b.beam(up((u, v0), g + h0 + 0.11), up((u, v1), g + h1 + 0.11), 0.14, 0.34, **dark)
            for k in range(1, 7):
                t = k / 7
                m = (v0 + (v1 - v0) * t, g + h0 + (h1 - h0) * t - 0.1)
                p.d.beam(up((u0, m[0]), m[1]), up((u1, m[0]), m[1]), 0.08, 0.16, **tone(dark, 1.3))
        for v in (fold[0][0], fold[-1][0]):
            h = g + dict(fold)[v]
            p.b.beam(up((u0, v), h + 0.11), up((u1, v), h + 0.11), 0.14, 0.34, **dark)
        for u in (u0 + 1.0, u1 - 1.0):
            for v in (15.6, 16.3):
                p.b.box(up((u, v), g + 1.9), (0.22, 5.8, 0.34), skip=("-y",), **dark)
        p.b.box(up(((u0 + u1) / 2, 15.95), g + 4.55), (u1 - u0 - 1.6, 0.4, 0.5), **dark)


@landmark("station_platform", "station")
def platform(p):
    """Island roof on one row of steel posts along the raised tracks, and the covered bridge from the station. u northwards."""
    steel, tin = paint(66, 74, 78), dict(color=(128, 134, 138), mat=METAL)
    y = 5.75
    L, h = 110.0, 11.5
    for a, b, i in ((-2.35, 0.0, 1), (0.0, 2.35, -1)):
        h0, h1 = (h + 0.45, h) if i > 0 else (h, h + 0.45)
        quads(p.b, [[up((0, a), h0 + 0.12), up((L, a), h0 + 0.12), up((L, b), h1 + 0.12), up((0, b), h1 + 0.12)]], **tin)
        quads(p.b, [[up((L, a), h0), up((0, a), h0), up((0, b), h1), up((L, b), h1)]], color=(150, 148, 138), mat=PAINT, light=0.0022, prog=WITH_LAMPS)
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
    # Bridge to the station hall.
    f = p.face((87.4, -2.4), (87.4, -21.0))
    g = p.face((91.6, -21.0), (91.6, -2.4))
    for s in (f, g):
        s.wall(0, s.L, 5.6, 6.9, 0.0, **brick(136, 74, 58))
        glass(s, 0, s.L, 6.9, 9.4, 0.0, 9, 1, (52, 50, 48), use=CIVIC, level=0.08, blinds=0.0)
        s.wall(0, s.L, 9.4, 10.0, 0.05, **steel)
    lid(p.b, rect(87.2, -21.0, 91.8, -2.3), 10.05, **tin)
    p.place(rect(-0.2, -2.5, L + 0.2, 2.5), h + 0.6, basis="measured")
