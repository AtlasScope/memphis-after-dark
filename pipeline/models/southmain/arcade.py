"""The Arcade Restaurant and the rest of its corner building, 540 to 550 South Main, opposite Central Station.

A cafe has stood here since 1919, the present building is of 1925. Axes: u southwards along Main Street, v eastwards into the
house; the corner towards G.E. Patterson Avenue is cut off. The order of the parts comes from four photographs of 2026.
"""
from mesh_format import CARPAINT
from southmain.kit import *  # noqa: F403
from southmain.row import front

CREAM, WINE = stone(196, 186, 166), paint(92, 30, 36)
GOLD = brick(176, 130, 70)
PLINTH = brick(136, 104, 82)
GLOSS = dict(color=(66, 18, 28), mat=CARPAINT)
JOINT = paint(188, 180, 176)
BOARD = paint(128, 24, 32)
WHITE_, SILVER = paint(214, 210, 202), dict(color=(182, 186, 188), mat=METAL)
SIGNRED, GREEN_, AQUA = (255, 92, 70), (110, 255, 150), (150, 240, 214)
EAVE = 5.45


def tiled(f, s0, s1, h0, h1, out=0.0, step=0.56, rows=()):
    """Sheets of dark red structural glass with thin pale joints."""
    f.wall(s0, s1, h0, h1, out, **GLOSS)
    n = max(1, int(round((s1 - s0) / step)))
    f.blocks([(s0 + (s1 - s0) * k / n - 0.009, s0 + (s1 - s0) * k / n + 0.009, h0, h1) for k in range(1, n)] + [(s0, s1, y - 0.009, y + 0.009) for y in rows], out + 0.006, faces="f", fine=True, **JOINT)


def upper(f, piers, sign=()):
    """Everything over the shop windows: golden brick, cream frames, cornice with a dark red band, urns on the piers."""
    L = f.L
    f.wall(0, L, 3.95, EAVE, 0.0, **GOLD)
    f.blocks([(0, L, 3.88, 4.0), (0, L, 5.28, EAVE)], 0.06, faces="flrtb", **CREAM)
    f.blocks([(s - 0.3, s + 0.3, 0.0 if low else 3.95, EAVE) for s, low in piers], 0.1, faces="flr", **CREAM)
    f.blocks([(0, L, EAVE, EAVE + 0.1)], 0.16, faces="flrtb", **WINE)
    f.studs(f.row(0.19), 0.1, EAVE + 0.02, EAVE + 0.09, 0.19, 0.16, faces="flr", **tone(WINE, 1.5))
    f.run([(0.1, 0.0), (0.16, 0.0), (0.2, 0.16), (0.34, 0.26), (0.36, 0.4), (0.0, 0.46)], EAVE + 0.1, **CREAM)
    f.blocks([(0, L, EAVE + 0.5, 6.3)], 0.02, -0.28, faces="ftb", **CREAM)
    f.blocks([(0, L, 6.3, 6.42)], 0.08, -0.34, faces="flrtb", **CREAM)
    drop = Stamp(lambda b: b.lathe([(0.05, -0.55), (0.09, -0.1), (0.06, 0.1), (0.13, 0.25), (0.11, 0.42), (0.02, 0.46)], sides=8, **WINE))
    drop.press(f.d, f, [s for s, _ in piers], 4.75, 0.12)
    vase = Stamp(lambda b: urn(b, 0.62, **WINE))
    vase.press(f.b, f, [s for s, _ in piers], 6.42, -0.13)


def restaurant(f, s0, s1, to_left):
    """Red board with neon letters over a corrugated white arrow that points to the corner."""
    f.blocks([(s0, s1, 4.12, 4.98)], 0.36, 0.1, faces="flrtb", **BOARD)
    frame_of_brick(f.sub(0, f.L, 0.36), s0, s1, 4.12, 4.98, 0.05, 0.02, **WHITE_)
    m = (s0 + s1) / 2
    f.text("RESTAURANT", m, 4.32, 0.46, 0.38, "josefin-sans", weight=700, wide=(s1 - s0) * 0.9, fine=True, color=WHITE_["color"], mat=PAINT, depth=0.05, curve=2)
    neon(f, "RESTAURANT", m, 4.32, 0.46, SIGNRED, 3.0, "josefin-sans", out=0.47, tube=0.016, wide=(s1 - s0) * 0.9, curve=2)
    tip, tail = (s0 - 0.35, s1) if to_left else (s1 + 0.35, s0)
    d = 1 if to_left else -1
    y = 3.92
    arrow = poly([(tail, y - 0.13), (tail, y + 0.13), (tip + d * 0.75, y + 0.13), (tip + d * 0.62, y + 0.34), (tip, y - 0.12), (tip + d * 0.85, y - 0.42), (tip + d * 0.75, y - 0.13)])
    f.sheet(arrow.buffer(0), 0.42, 0.2, side=tone(WHITE_, 0.7), color=(206, 208, 200), mat=CORRUGATED)
    q = arrow.buffer(-0.05, join_style="mitre")
    q = max(getattr(q, "geoms", [q]), key=lambda g: g.area)
    tubes(f, list(q.exterior.coords), GREEN_, 2.6, 0.013, out=0.45)


def diner_window(f, s0, s1, lights):
    """Window of the restaurant in its dark glass surround, brick below."""
    y0, y1 = 1.12, 3.02
    f.wall(s0, s1, -1.6, 1.0, 0.0, **PLINTH)
    f.blocks([(s0, s1, 1.0, 1.1)], 0.05, faces="flrtb", **WHITE_)
    a, b = s0 + 0.62, s1 - 0.62
    tiled(f, s0, s1, y1 + 0.06, 3.88)
    for p, q in ((s0, a), (b, s1)):
        tiled(f, p, q, 1.1, y1 + 0.06, step=2.0, rows=(1.58, 2.06, 2.54, 3.02))
    f.hollow(a, b, 1.1, y1 + 0.06, 0.14, **SILVER)
    s = a
    for w in lights:
        t = s + (b - a) * w
        glass(f, s, t, y0, y1, -0.1, 1, 1, SILVER["color"], NIGHT, bar=0.05, use=SHOP, shop=True, level=0.020, blinds=0.05)
        s = t


def shop_window(f, s0, s1, words=None):
    """One of the neighbours: dark red wooden front with a row of upper lights, a red board with a green line under it."""
    red = WINE["color"]
    w = s1 - s0
    shopfront(f, s0, s1, 3.55, [("g", 1.3), ("d", 1.0), ("g", 2.4)], depth=0.25, transom=0.95, lights=max(3, int(w / 0.8)), riser=0.45, frame=red, stall=WINE, use=SHOP, blinds=0.1, level=0.018)
    f.blocks([(s0 + 0.15, s1 - 0.15, 4.08, 4.78)], 0.3, 0.05, faces="flrtb", **BOARD)
    frame_of_brick(f.sub(0, f.L, 0.3), s0 + 0.15, s1 - 0.15, 4.08, 4.78, 0.04, 0.015, **WHITE_)
    f.blocks([(s0 + 0.15, s1 - 0.15, 3.86, 4.06)], 0.34, 0.1, faces="flrtb", color=(196, 200, 192), mat=CORRUGATED)
    tubes(f, [(s0 + 0.2, 3.96), (s1 - 0.2, 3.96)], GREEN_, 2.2, 0.013, out=0.38)
    if words:
        f.text(words, (s0 + s1) / 2, 4.29, 0.28, 0.31, "josefin-sans", weight=700, wide=w * 0.8, fine=True, color=WHITE_["color"], mat=PAINT, depth=0.02, curve=2, light=0.003, prog=WITH_LAMPS)


@front("arcaderow", "station")
def arcaderow(p):
    north, cut, main = p.face((5.5, 21.5), (-3.1, 2.1)), p.face((-3.1, 2.1), (0.0, 0.0)), p.face((0, 0), (38.18, 0))
    ring = [(-3.1, 2.1), (0.0, 0.0), (38.18, 0.0), (38.18, 46.0), (31.4, 46.0), (31.4, 20.4), (5.5, 21.5)]
    # Main Street: the restaurant, then five shops between cream piers.
    piers = [0.3, 7.5, 12.7, 18.0, 23.1, 28.2, 33.3, 37.88]
    upper(main, [(s, k > 0) for k, s in enumerate(piers)])
    diner_window(main, 0.0, 7.2, (0.28, 0.44, 0.28))
    restaurant(main, 1.3, 5.9, True)
    main.wall(7.2, 7.8, -1.5, 3.95, 0.0, **CREAM)
    names = [None, None, "THE BROOM CLOSET", None, "SOUTH MAIN SOUNDS", None]
    for a, b, words in zip(piers[1:], piers[2:], names):
        shop_window(main, a + 0.3, b - 0.3, words)
        main.wall(b - 0.3, min(b + 0.3, main.L), -1.5, 3.95, 0.0, **CREAM)
        main.wall(a + 0.3, b - 0.3, 3.55, 3.95, 0.0, **CREAM)
    # G.E. Patterson Avenue.
    N = north.L
    side = [0.3, 5.4, 10.6, 14.4, N - 0.3]
    upper(north, [(s, k < 4) for k, s in enumerate(side)])
    diner_window(north, 14.7, N, (0.24, 0.5, 0.26))
    restaurant(north, 15.6, 19.9, False)
    for a, b in zip(side[:3], side[1:]):
        shop_window(north, a + 0.3, b - 0.3)
        north.wall(a + 0.3, b - 0.3, 3.55, 3.95, 0.0, **CREAM)
    for s in side[:4]:
        north.wall(max(0, s - 0.3), s + 0.3, -1.5, 3.95, 0.0, **CREAM)
    # The cut corner: door, its number, a tall round-headed panel with a wine red rosette over the parapet.
    L = cut.L
    upper(cut, [])
    m = L / 2
    top = shapely.union_all([box(m - 0.78, EAVE + 0.5, m + 0.78, 6.62), shapely.Point(m, 6.62).buffer(0.78, 8)])
    cut.sheet(top, 0.24, -0.3, **CREAM)
    cut.blocks([(m - 0.86, m + 0.86, 4.2, 5.15)], 0.07, faces="flrtb", **CREAM)
    cut.sheet(shapely.affinity.scale(shapely.Point(m, 4.68).buffer(0.3, 8), 1.8, 1.0), 0.13, 0.07, fine=True, **WINE)
    cut.hood(shapely.Point(m, 6.62).buffer(0.62, 8), 0.1, 0.34, back=0.24, **CREAM)
    cut.sheet(shapely.Point(m, 6.62).buffer(0.34, 8), 0.32, 0.24, fine=True, **WINE)
    cut.sheet(shapely.union_all([box(m + x - 0.06, y0, m + x + 0.06, 6.4) for x, y0 in ((-0.3, 5.75), (0.0, 5.95), (0.3, 5.75))]), 0.3, 0.24, fine=True, **WINE)
    cut.wall(0, 0.85, -1.6, 1.05, 0.0, **PLINTH)
    cut.wall(L - 0.85, L, -1.6, 1.05, 0.0, **PLINTH)
    for a, b in ((0, 0.85), (L - 0.85, L)):
        tiled(cut, a, b, 1.05, 3.9, step=2.0, rows=(1.58, 2.06, 2.54, 3.02, 3.46))
    y = cut.highest(0.9, L - 0.9) + 0.03
    cut.hollow(0.85, L - 0.85, -1.0, 3.9, 1.0, sides="lrt", **GLOSS)
    shop = dict(use=SHOP, shop=True, level=0.020, blinds=0.0)
    cut.blocks([(0.85, L - 0.85, -1.6, y)], 0.02, -1.0, faces="ft", color=(120, 112, 104), mat=STONE)
    glass(cut, 0.85, 1.4, y + 0.1, 3.0, -0.95, 1, 1, SILVER["color"], **shop)
    glass(cut, L - 1.4, L - 0.85, y + 0.1, 3.0, -0.95, 1, 1, SILVER["color"], **shop)
    door(cut, 1.4, L - 1.4, y, y + 2.15, -0.95, SILVER["color"], NIGHT, 1, **shop)
    glass(cut, 1.4, L - 1.4, y + 2.15, 3.0, -0.95, 1, 1, SILVER["color"], **shop)
    cut.text("540", m, y + 2.5, 0.2, -0.9, "josefin-sans", weight=700, fine=True, color=(206, 204, 200), mat=METAL, depth=0.02, curve=2)
    neon(cut, "OPEN", m, y + 2.2, 0.16, SIGNRED, 2.2, "josefin-sans", out=-0.9, tube=0.01, curve=2)
    marquee(p, north, cut, main)
    # Letters of red bulbs on the roof, a hanging sign on the avenue.
    for f, s, words in ((main, 3.6, "MEMPHIS"), (north, N - 4.2, "#LOVE")):
        w = 0.98 * len(words)
        f.blocks([(s - w / 2, s + w / 2, 6.62, 6.72)], -0.75, -0.85, faces="flrtb", **BOARD)
        f.text(words, s, 6.75, 1.12, -0.74, "alfa-slab-one", wide=w, color=(176, 26, 32), mat=PAINT, depth=0.16, curve=3)
        shapes, W = lettering(words, "alfa-slab-one", None, 1.12, 0.0, 2)
        k = min(1.0, w / W)
        dots = []
        for g in shapes:
            line = shapely.affinity.scale(g, k, k, origin=(0, 0)).buffer(-0.09)
            for r in getattr(line, "geoms", [line]):
                if not r.is_empty:
                    c = r.exterior
                    dots += [(c.interpolate(t).x - W * k / 2 + s, c.interpolate(t).y + 6.75) for t in np.arange(0, c.length, 0.19)]
        bulbs(f, [(*q,) for q in dots], 0.03, (255, 90, 60), 5.0, out=-0.7)
        for x in (s - w / 2 + 0.2, s + w / 2 - 0.2):
            f.d.beam(f.at(x, 7.7, -0.86), f.at(x, 6.3, -2.0), 0.05, 0.05, **BOARD)
    hang(north, 6.8)
    # Behind the parapets: flat white roofs, party walls, plain rear in brick.
    lid(p.b, ring, 5.75, color=(204, 200, 192), mat=MATTE)
    for f in p.faces(ring)[2:6]:
        f.wall(0, f.L, -1.5, 6.0, 0.0, **brick(146, 92, 72))
        f.blocks([(0, f.L, 6.0, 6.1)], 0.03, -0.25, faces="flrtb", **CREAM)
    for u in (7.5, 23.1, 31.9):
        p.b.beam(up((u, 0.3), 5.85), up((u, 20.2), 5.85), 0.25, 0.22, color=(190, 186, 178), mat=MATTE)
    for q in ((2.6, 13.0, 1.5, 1.5, 1.4), (4.6, 17.5, 1.2, 1.2, 1.1), (11, 12, 2.2, 1.8, 1.3), (20, 13, 2.2, 1.8, 1.3), (29.5, 15, 1.8, 1.5, 1.2), (35, 18, 2.0, 1.6, 1.2), (35, 36, 2.0, 1.6, 1.2)):
        unit(p, *q[:4], 5.75, 5.75 + q[4])
    p.place([*ring], 6.4, basis="reconstructed")


def marquee(p, north, cut, main):
    """Five-sided canopy round the corner: red bands with neon letters, fluted silver corners, the name in script on top."""
    reach, out = 1.75, 1.9
    A, B = np.array(north.plan(north.L - 1.5)), np.array(main.plan(1.5))
    a, b = np.array(north.plan(north.L - 1.5, reach)), np.array(main.plan(1.5, reach))
    # The front runs parallel to the cut corner; it meets the two sides where their lines cross it.
    q0, q1 = np.array(cut.plan(0, out)), np.array(cut.plan(cut.L, out))
    d = (q1 - q0) / cut.L
    c0, c1 = q0 + d * (a[0] - q0[0]) / d[0], q0 + d * (b[1] - q0[1]) / d[1]
    y0, y1 = 2.98, 3.72
    P = [A, a, c0, c1, b, B]
    body = ccw([*P, (0.4, 0.4), (-2.6, 2.4)])
    lid(p.b, body, y1 - 0.05, color=(150, 146, 140), mat=METAL)
    flatten(p.b, poly(body), lambda q: np.stack([q[:, 0], np.full(len(q), y0), -q[:, 1]], 1), -UP, True, color=(196, 178, 140), mat=PAINT, light=0.0024, prog=WITH_POWER, ao=0.7)
    for k, (q, r) in enumerate(zip(P, P[1:])):
        f = p.face(q, r)
        L = f.L
        f.wall(0, L, y0, y1, 0.0, **BOARD)
        f.blocks([(0, L, y0 - 0.05, y0 + 0.02), (0, L, y1 - 0.02, y1 + 0.05)], 0.05, -0.05, faces="flrtb", **WHITE_)
        if k in (0, 4):
            continue
        # Fluted silver on both sides of every bend.
        w0, w1 = (0.36 if k > 1 else 0.0), (0.36 if k < 3 else 0.0)
        for s0, s1 in ((0.0, w0), (L - w1, L)):
            if s1 - s0 > 0.1:
                f.blocks([(s0 + (s1 - s0) * (i + 0.1) / 6, s0 + (s1 - s0) * (i + 0.9) / 6, y0 + 0.02, y1 - 0.02) for i in range(6)], 0.03, faces="flr", **SILVER)
        x, w, cap = (w0 + L - w1) / 2, (L - w0 - w1) * 0.9, 0.42 if k == 2 else 0.3
        f.text("RESTAURANT", x, (y0 + y1 - cap) / 2, cap, 0.02, "josefin-sans", weight=700, wide=w, fine=True, color=WHITE_["color"], mat=PAINT, depth=0.02, curve=2)
        neon(f, "RESTAURANT", x, (y0 + y1 - cap) / 2, cap, SIGNRED, 3.0, "josefin-sans", out=0.09, tube=0.014, wide=w, curve=2)
        if k == 2:
            script = dict(font="pacifico", curve=3)
            f.text("Arcade", L / 2 + 0.05, y1 + 0.2, 0.7, 0.0, wide=2.9, color=(160, 26, 34), mat=PAINT, depth=0.1, **script)
            f.text("Arcade", L / 2, y1 + 0.24, 0.7, 0.06, wide=2.9, color=(150, 214, 196), mat=PAINT, depth=0.05, light=0.12, prog=WITH_POWER, **script)
            neon(f, "Arcade", L / 2, y1 + 0.24, 0.7, AQUA, 3.2, "pacifico", out=0.12, tube=0.02, wide=2.9, curve=3)
    ring = poly(body).buffer(-0.3, join_style="mitre")
    line = np.array(ring.exterior.coords)
    p.d.tube([up(c, y0 - 0.03) for c in line], 0.014, sides=5, caps=False, color=(255, 240, 214), mat=LAMP, light=0.3, prog=WITH_POWER)
    for t in (0.15, 0.38, 0.62, 0.85):
        c = q0 + (q1 - q0) * t - np.array([cut.t[1], -cut.t[0]]) * 0.95
        p.d.box(up(c, y0 - 0.02), (0.26, 0.03, 0.26), skip=("+y",), color=(255, 238, 210), mat=LAMP, light=0.3, prog=WITH_POWER)
    for s in (0.8, cut.L - 0.8):
        p.d.beam(cut.at(s, 5.2, 0.05), cut.at(s, y1, 1.5), 0.03, 0.03, **IRON)


def hang(f, s):
    """Navy sign with a red and white sunburst edge, across the pavement of the avenue."""
    y, W, o = 3.15, 2.7, 0.35
    f.d.beam(f.at(s, y + 1.55, 0.0), f.at(s, y + 1.55, o + W + 0.1), 0.07, 0.07, **BLACK)
    a, c, t = np.array(f.plan(s, o)), np.array(f.plan(s, o + W)), f.t * 0.12
    shape = poly([(0.0, 0.22), (0.1, 0.95), (0.5, 0.95), (0.72, 1.28), (1.95, 1.28), (2.2, 1.02), (2.62, 1.12), (2.7, 0.22)])
    rays = []
    for x, h in ((0.05, 0.9), (1.35, 1.3), (2.62, 1.05), (1.35, 0.2)):
        for k in range(16):
            a0 = 2 * np.pi * k / 16
            rays.append((poly([(x, h), (x + 0.42 * np.cos(a0), h + 0.36 * np.sin(a0)), (x + 0.42 * np.cos(a0 + 0.393), h + 0.36 * np.sin(a0 + 0.393))]), k % 2))
    for i, (q, r) in ((-1, (a, c)), (1, (c, a))):
        g = Face(f.d, f.d, q + t * i, r + t * i)
        put = (lambda z: z) if i < 0 else (lambda z: shapely.affinity.scale(z, -1, 1, origin=(W / 2, 0)))
        for odd, look in ((0, BOARD), (1, WHITE_)):
            g.sheet(put(shapely.affinity.translate(shapely.union_all([z for z, k in rays if k == odd]), 0, y)), 0.0, -0.05, **look)
        g.sheet(put(shapely.affinity.translate(shape.buffer(0.04), 0, y)), 0.02, -0.12, **WHITE_)
        g.sheet(put(shapely.affinity.translate(shape, 0, y)), 0.03, color=(26, 30, 92), mat=PAINT, light=0.01, prog=WITH_POWER)
        x = put(shapely.Point(1.3, 0)).x
        g.text("ARCADE", x, y + 0.86, 0.2, 0.05, "josefin-sans", weight=700, spacing=0.05, color=(170, 230, 190), mat=PAINT, depth=0.02, curve=2, light=0.3, prog=WITH_POWER)
        g.text("Restaurant", x, y + 0.36, 0.4, 0.05, "pacifico", wide=2.35, color=(222, 210, 200), mat=PAINT, depth=0.02, curve=3)
        neon(g, "Restaurant", x, y + 0.36, 0.4, SIGNRED, 3.0, "pacifico", out=0.09, tube=0.013, wide=2.35, curve=2)
