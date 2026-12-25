"""South Main from Talbot to Butler: the furniture and film exchange blocks, with their water tanks and painted walls.

The murals are stand-ins of our own in the right place, size and colours. The real ones are works of living artists.
"""
from southmain.kit import *  # noqa: F403
from southmain.row import body, front, rear, side_windows

TANK_PALE, TANK_RUST, TANK_BLUE = paint(168, 166, 156), paint(122, 74, 54), paint(74, 88, 100)


# West side -----------------------------------------------------------------------------------------------------------
@front("m383", "lorraine")
def m383(p):
    wall, trim = brick(158, 122, 98), stone(200, 192, 174)
    body(p, brick(140, 98, 80), back=rear())
    f = p.face((0, 0), (8.0, 0))
    L = f.L
    ground(f, [(0.6, L - 0.6, 3.3, [("g", 1.7), ("g", 1.4), ("e", 1.6), ("g", 1.5)], dict(frame=(40, 60, 60), stall=paint(44, 64, 64), lights=8))], 4.2, wall)
    f.blocks([(0.5, L - 0.5, 3.4, 4.0)], 0.1, faces="flrtb", **paint(44, 64, 64))
    belt(f, 4.2, 0.14, 0.1, trim)
    parapet(f, stepped(L, 5.35, [(0, 0.35), (0.9, 0), (L / 2 - 1.4, 0.45), (L / 2 + 1.4, 0), (L - 0.9, 0.35)]), 4.34, wall, cap=trim)
    f.blocks([(s - 0.13, s + 0.13, 4.45, 5.25) for s in (0.45, L / 2 - 1.4, L / 2 + 1.4, L - 0.45)], 0.18, faces="flrtb", **trim)
    p.place((0, 0, L, 41), 5.9)


@front("m385", "lorraine")
def low_fi(p):
    wall, trim, cream = brick(150, 84, 64), stone(200, 192, 174), paint(212, 200, 172)
    body(p, brick(140, 98, 80), back=rear(), pieces=[((0.35, 0, 7.4, 41), 4.8, 0.3)])
    f = p.face((0.35, 0), (7.47, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.2, [("g", 1.6), ("d", 1.0), ("g", 1.4), ("g", 1.4)], dict(frame=(60, 44, 36), stall=paint(66, 48, 40), lights=7))], 4.2, wall)
    fascia(f, 0.5, L - 0.5, 3.35, 4.05, cream, "LOW FI COFFEE", paint(170, 74, 40), 0.36, "righteous", glow=0.005)
    belt(f, 4.2, 0.14, 0.1, trim)
    parapet(f, stepped(L, 5.3, [(0, 0.3), (0.8, 0), (L / 2 - 1.2, 0.45), (L / 2 + 1.2, 0), (L - 0.8, 0.3)]), 4.34, wall, cap=trim)
    f.blocks([(s - 0.13, s + 0.13, 4.45, 5.2) for s in (0.4, L / 2 - 1.2, L / 2 + 1.2, L - 0.4)], 0.18, faces="flrtb", **trim)
    hanging(f, L / 2, 2.55, 3.15, 0.8, cream, ["COFFEE"], paint(170, 74, 40), cap=0.18, font="righteous")
    p.place((0.35, 0, 7.47, 41), 5.9)


@front("m387", "lorraine")
def m387(p):
    wall, trim = brick(142, 90, 68), stone(192, 184, 164)
    body(p, wall, back=rear(1.6, 2.0, frame=(96, 98, 96)), skip=("front", "left"))
    f = p.face((0, 0), (22.93, 0))
    L = f.L
    bay, pier = (L - 1.0) / 4, 1.0
    shops = [(pier + k * bay, (k + 1) * bay, 3.4, [("g", 1.5), ("e" if k in (1, 3) else "g", 1.5), ("g", 1.5)], dict(frame=(50, 52, 52), stall=wall, transom=0.7, lights=8)) for k in range(4)]
    ground(f, shops, 4.4, wall)
    f.blocks([(pier + k * bay, (k + 1) * bay, 3.45, 3.9) for k in range(4)], 0.07, faces="flrtb", **paint(50, 52, 52))
    holes = [(pier + k * bay + 0.1, (k + 1) * bay - 0.1, 5.2, 8.0) for k in range(4)]
    opened(f, holes, 4.4, 9.4, 0.25, **wall)
    for a, b, c, d in holes:
        glass(f, a, b, c, d, -0.25, 6, 4, (76, 80, 78), use=OFFICE, bar=0.045, blinds=0.12)
    for y, o in ((4.98, 0.06), (5.09, 0.12)):
        f.blocks([(a, b, y, y + 0.11) for a, b, *_ in holes], o, faces="flrtb", fine=True, **wall)
    belt(f, 9.0, 0.1, 0.05, trim)
    parapet(f, stepped(L, 10.15, [(0, 0), (bay * 1 + 0.5, 0.35), (bay * 3 + 0.5, 0)]), 9.4, wall, cap=trim)
    for w, o, y in ((1.0, 0.16, 9.6), (0.62, 0.34, 10.9)):
        f.blocks([(max(0, pier / 2 + k * bay - w / 2), min(L, pier / 2 + k * bay + w / 2), -1.5, y) for k in range(5)], o, -0.26 if y > 10 else 0, faces="flrt", **wall)
    f.blocks([(pier / 2 + k * bay - 0.38, pier / 2 + k * bay + 0.38, 10.9, 11.05) for k in range(5)], 0.4, -0.32, faces="flrtb", **trim)
    fascia(f, 2 * bay + pier, 3 * bay, 3.5, 3.86, paint(50, 52, 52), "387 SOUTH MAIN", paint(214, 208, 194), 0.24, "josefin-sans")
    # Long side on Huling Avenue.
    s = p.face((-0.6, 57.6), (0, 0))
    n = 11
    holes = [((k + 0.5) * s.L / n - 1.6, (k + 0.5) * s.L / n + 1.6, y, y + h) for k in range(n) for y, h in ((1.3, 1.9), (5.2, 2.6))]
    opened(s, holes, -2.0, 10.33, 0.2, **wall)
    for a, b, c, d in holes:
        glass(s, a, b, c, d, -0.2, 4, 2 if d - c < 2 else 3, (76, 80, 78), use=OFFICE, bar=0.045, blinds=0.12)
    sills(s, holes, trim)
    p.place((0, 0, L, 57.6), 11.0)


@front("m409", "lorraine")
def lucky_heart(p):
    wall, white, green = brick(130, 66, 52), stone(210, 202, 184), paint(46, 58, 54)
    W, D = 15.45, 52.2
    body(p, wall, back=rear(), pieces=[((0, 0, W, D), 14.5, 0.4), ((W, 21.8, 19.2, D), 5.36, 0.2)], things=False, skip=("front", "right"))
    house(p.b, [(1.0, 32.6), (5.6, 32.6), (5.6, 39.8), (1.0, 39.8)], 14.5, 17.2, wall, (140, 136, 130))
    house(p.b, [(9.5, 41.5), (14.3, 41.5), (14.3, 46.5), (9.5, 46.5)], 14.5, 18.2, wall, (140, 136, 130))
    tank(p, 1.9, 37.0, 14.6, 20.8, 6.5, TANK_PALE)
    for q in ((10.2, 31.8, 2.8, 5.1, 14.5, 15.8), (6.2, 16.0, 2.1, 4.2, 14.5, 15.9), (4.7, 12.0, 1.7, 2.8, 14.5, 15.5), (7.7, 24.0, 2.4, 1.9, 14.5, 16.0)):
        unit(p, *q)
    f = p.face((0, 0), (W, 0))
    end = 1.55
    ground(f, [(end, W - end, 3.9, [("g", 1.9), ("|", 0.16), ("g", 1.9), ("|", 0.16), ("D", 1.8), ("|", 0.16), ("g", 1.9), ("|", 0.16), ("g", 1.9), ("|", 0.16), ("g", 1.6)], dict(frame=(50, 60, 56), stall=green, transom=1.3, lights=18, depth=0.4))], 4.6, wall)
    f.blocks([(end, W - end, 3.95, 4.6)], 0.1, faces="flrtb", **white)
    f.text("LUCKY HEART", W / 2, 4.08, 0.36, 0.11, "playfair-display", fine=True, color=(120, 40, 36), mat=PAINT, depth=0.03)
    inner = (W - 2 * end) / 3
    holes = [(end + k * inner + 0.28, end + (k + 1) * inner - 0.28, y, y + 2.45) for k in range(3) for y in (5.5, 9.3)]
    opened(f, holes, 4.6, 12.7, 0.25, **wall)
    hung(f, holes, -0.25, (204, 198, 184), 3, 2, use=OFFICE, blinds=0.25)
    sills(f, holes, white, fine=False)
    f.blocks([(0, end - 0.15, -1.5, 13.2), (W - end + 0.15, W, -1.5, 13.2)], 0.2, faces="flrt", **wall)
    f.blocks([(0, end - 0.1, -1.5, 0.9), (W - end + 0.1, W, -1.5, 0.9), (0, end - 0.1, 13.2, 13.6), (W - end + 0.1, W, 13.2, 13.6)], 0.28, faces="flrtb", **white)
    belt(f, 12.45, 0.25, 0.14, white, end, W - end)
    # Frieze: framed squares and lozenges by turns.
    S = np.linspace(end + 0.6, W - end - 0.6, 9)
    for s in S[::2]:
        frame_of_brick(f, s - 0.32, s + 0.32, 13.0, 13.64, 0.07, 0.04, **white)
    diamonds(f, S[1::2], 13.32, 0.34, 0.03, white)
    f.wall(0, W, 12.7, 13.8, **wall)
    parapet(f, [(0, 15.4), (1.4, 15.4), *bow(W, 15.4, 1.9, 10, 1.4, W - 1.4)[1:-1], (W, 15.4)], 13.8, wall, cap=white)
    # Terracotta panel in the gable: a boy under an apple tree, much simplified.
    c = W / 2
    f.blocks([(c - 1.15, c + 1.15, 14.35, 16.55)], 0.1, faces="flrtb", **white)
    f.sheet(box(c - 0.95, 14.55, c + 0.95, 16.35), 0.104, **stone(150, 168, 158))
    f.sheet(shapely.union_all([shapely.Point(c + 0.2, 15.75).buffer(0.55, quad_segs=3), box(c + 0.12, 14.6, c + 0.28, 15.5)]), 0.15, 0.1, fine=True, **stone(96, 122, 84))
    f.sheet(shapely.union_all([shapely.Point(c - 0.45, 15.42).buffer(0.13, quad_segs=3), box(c - 0.58, 14.6, c - 0.32, 15.3)]), 0.16, 0.1, fine=True, **stone(206, 170, 132))
    f.sheet(shapely.MultiPoint([(c, 15.9), (c + 0.35, 16.05), (c + 0.5, 15.65), (c + 0.1, 15.5)]).buffer(0.07, quad_segs=2), 0.17, fine=True, **paint(166, 48, 38))
    for s in (1.4, W - 1.4):
        f.blocks([(s - 0.14, s + 0.14, 13.6, 15.3)], 0.12, faces="flrtb", **white)
    # Huling Avenue: windows in pairs and the company's painted board.
    s = p.face((W, 0), (W, D))
    n = 9
    holes = [((k + 0.5) * s.L / n - 1.05, (k + 0.5) * s.L / n + 1.05, y, y + 2.1) for k in range(n) for y in (5.6, 9.5)] + [((k + 0.5) * s.L / n - 0.8, (k + 0.5) * s.L / n + 0.8, 1.5, 3.2) for k in (4, 5, 7)]
    opened(s, holes, -2.5, 14.9, 0.2, **wall)
    hung(s, holes, -0.2, (204, 198, 184), 2, 2, use=OFFICE, blinds=0.25)
    sills(s, holes, white)
    s.blocks([(0, s.L, 14.9, 15.02)], 0.05, -0.3, faces="flrt", **white)
    navy, cream, red, leaf = paint(38, 48, 74), paint(220, 208, 176), paint(158, 44, 38), paint(58, 96, 66)
    s.blocks([(2.0, 11.6, 1.1, 4.7)], 0.05, faces="flrtb", **navy)
    heart = shapely.union_all([shapely.Point(3.35, 3.2).buffer(0.52, quad_segs=5), shapely.Point(4.25, 3.2).buffer(0.52, quad_segs=5), poly([(2.9, 2.98), (4.7, 2.98), (3.8, 1.8)])])
    painted(s, [(box(2.2, 1.3, 11.4, 4.5), cream), (heart, red)], out=0.056)
    s.text("LUCKY HEART", 8.0, 3.15, 0.72, 0.062, "alfa-slab-one", fine=True, color=red["color"], mat=PAINT, depth=0.004)
    s.text("COSMETICS", 8.0, 2.2, 0.5, 0.062, "oswald", fine=True, color=leaf["color"], mat=PAINT, depth=0.004)
    s.text("MEMPHIS, TENN.", 8.0, 1.6, 0.26, 0.062, "oswald", fine=True, color=leaf["color"], mat=PAINT, depth=0.004)
    p.place((0, 0, W, D), 17.3)


@front("m413", "lorraine")
def m413(p):
    wall, trim = brick(142, 80, 62), stone(196, 188, 168)
    W, D = 14.76, 46.0
    body(p, wall, back=rear(), pieces=[((0, 0, W, 24.0), 13.52, 0.35), ((0, 24.0, W, D), 13.92, 0.3)], things=False)
    # Plant room and lift head near the street, a long duct over the middle, a flat for the plant at the back.
    grey, tin = (150, 150, 146), paint(150, 154, 156)
    house(p.b, [(4.4, 2.6), (10.7, 2.6), (10.7, 6.6), (4.4, 6.6)], 13.4, 14.9, tin, grey, 0.1)
    house(p.b, [(4.4, 6.5), (11.3, 6.5), (11.3, 9.5), (4.4, 9.5)], 13.4, 18.1, wall, grey, 0.15)
    for a, b in (((6.6, 9.5), (8.3, 18.0)), ((6.6, 18.0), (9.3, 24.4))):
        p.b.box(up(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), 14.4), (b[0] - a[0], 1.1, b[1] - a[1]), skip=("-y",), **tin)
    for r in ((0.3, 22.7, 5.2, 26.2), (10.8, 22.7, W - 0.3, 26.2)):
        house(p.b, rect(*r), 13.4, 14.6, wall, grey, 0.08)
    house(p.b, rect(6.4, 27.3, 10.6, 32.5), 13.7, 17.0, wall, grey, 0.1)
    house(p.b, rect(6.5, 25.6, 10.2, 27.4), 13.4, 16.1, wall, grey, 0.06)
    house(p.b, rect(11.6, 34.0, W - 0.3, 39.6), 13.7, 16.2, wall, grey, 0.1)
    f = p.face((0, 0), (W, 0))
    ground(f, [(0.7, 6.0, 3.9, [("g", 1.6), ("e", 1.7), ("g", 1.6)], dict(frame=(44, 46, 46), stall=wall, transom=0.9)), (6.8, W - 0.7, 4.1, [("G", 1.3), ("G", 1.3), ("D", 1.8), ("G", 1.3), ("G", 1.3)], dict(frame=(44, 46, 46), depth=1.6, transom=0.9))], 4.8, wall)
    canopy(f, 6.6, W - 0.5, 4.2, 1.5, 0.22, rods=4, lamps=4)
    f.text("SOUTH MAIN MARKET", (6.7 + W) / 2, 4.44, 0.42, 1.42, "bebas-neue", fine=True, color=(224, 218, 204), mat=PAINT, depth=0.04, light=0.008, prog=WITH_LAMPS)
    holes = [(a, b, y, y + 2.6) for a, b in ((0.9, 6.9), (7.86, W - 0.9)) for y in (5.7, 9.6)]
    opened(f, holes, 4.8, 12.9, 0.25, **wall)
    hung(f, holes, -0.25, (92, 96, 94), 5, 3, use=OFFICE, blinds=0.2, bar=0.045)
    sills(f, holes, trim, fine=False)
    belt(f, 12.6, 0.24, 0.12, trim)
    parapet(f, stepped(W, 14.05, [(0, 0.25), (1.1, 0), (W / 2 - 1.2, 0.3), (W / 2 + 1.2, 0), (W - 1.1, 0.25)]), 12.9, wall, cap=trim)
    diamonds(f, (1.2, W / 2, W - 1.2), 13.45, 0.26, 0.03, trim)
    p.place((0, 0, W, 48), 14.6)


@front("m417", "lorraine")
def m417(p):
    wall, trim = brick(188, 180, 162), stone(176, 168, 150)
    side = brick(150, 100, 80)
    W, D = 15.54, 52.1
    body(p, side, back=rear(), pieces=[((0, 0, W, 27.4), 13.1, 0.35), ((0, 27.4, W, 40.0), 13.42, 0.45), ((0, 40.0, W, D), 13.72, 0.45)], things=False)
    tank(p, 1.2, 39.8, 13.5, 19.95, 6.5, TANK_PALE, legs=0.3, pitch=0.04)
    house(p.b, rect(0.3, 33.6, 2.6, 36.4), 13.4, 16.0, side, (150, 148, 142), 0.08)
    house(p.b, rect(11.6, 35.0, 14.9, 41.2), 13.4, 15.9, side, (150, 148, 142), 0.1)
    house(p.b, rect(3.0, 43.7, 11.4, 47.3), 13.7, 14.6, paint(150, 152, 150), (150, 148, 142), 0.06)
    coolers(p, 2.9, 27.7, 12.8, 31.3, 13.4, 15.0, 6, 2)
    f = p.face((0, 0), (W, 0))
    ground(f, [(0.9, 5.2, 3.7, [("g", 1.5), ("e", 1.6)], dict(frame=(64, 70, 72), stall=trim)), (5.6, W - 5.6, 3.7, [("G", 1), ("D", 1.6), ("G", 1)], dict(frame=(64, 70, 72))), (W - 5.2, W - 0.9, 3.7, [("g", 1.5), ("g", 1.5)], dict(frame=(64, 70, 72), stall=trim))], 4.7, wall)
    belt(f, 4.5, 0.2, 0.1, trim)
    holes = [(a, b, y, y + 2.3) for a, b in ((0.9, 5.2), (5.6, W - 5.6), (W - 5.2, W - 0.9)) for y in (5.7, 9.4)]
    opened(f, holes, 4.7, 12.6, 0.22, **wall)
    hung(f, holes, -0.22, (70, 74, 74), 4, 2, use=OFFICE, blinds=0.25)
    sills(f, holes, trim)
    belt(f, 12.3, 0.22, 0.14, trim)
    parapet(f, peak(W, 14.0, 0.45, W / 2 - 2.2, W / 2 + 2.2, 0.3), 12.6, wall, cap=trim)
    diamonds(f, (2.9, W - 2.9), 13.3, 0.3, 0.03, trim)
    frame_of_brick(f, W / 2 - 1.5, W / 2 + 1.5, 13.0, 13.9, 0.1, 0.04, **trim)
    p.place((0, 0, W, D), 14.9)


@front("m421", "lorraine")
def blues_hall_of_fame(p):
    wall, trim, navy = brick(150, 98, 76), stone(200, 192, 172), paint(28, 38, 66)
    A, B, D = -1.85, 13.9, 52.2
    body(p, wall, back=rear(), pieces=[((A, 0, B, 25.5), 12.82, 0.4), ((A, 25.5, B, 39.0), 13.18, 0.35), ((A, 39.0, B, D), 13.5, 0.35)], things=False, skip=("front", "left"))
    tank(p, 12.0, 28.3, 13.1, 24.7, 5.2, TANK_RUST, legs=0.53, walk=0.75)
    house(p.b, rect(10.5, 31.9, 13.5, 35.5), 13.1, 16.2, wall, (180, 176, 168), 0.08)
    house(p.b, rect(2.8, 41.0, 7.3, 47.4), 13.4, 13.85, paint(150, 152, 150), (180, 176, 168), 0.04)
    f = p.face((A, 0), (B, 0))
    L = f.L
    ground(f, [(0.8, 6.6, 3.7, [("G", 1.6), ("G", 2.4), ("G", 1.6)], dict(frame=(28, 38, 66), stall=navy, transom=0.5, reveal=navy)), (7.0, 9.6, 3.7, [("D", 1.8)], dict(frame=(28, 38, 66), reveal=navy, depth=1.2)), (10.0, L - 0.8, 3.7, [("G", 1.6), ("G", 1.6), ("G", 1.6)], dict(frame=(28, 38, 66), stall=navy, transom=0.5, reveal=navy))], 4.6, navy)
    f.text("BLUES HALL OF FAME MUSEUM", L / 2, 3.92, 0.4, 0.02, "league-gothic", fine=True, color=(226, 222, 208), mat=PAINT, depth=0.05, light=0.012, prog=WITH_LAMPS, spacing=0.05)
    f.awning(0.7, L - 0.7, 3.75, 1.7, 0.45, (28, 38, 66), 0.25)
    # The star in the window.
    a = np.arange(10) * np.pi / 5 + np.pi / 2
    star = poly([(3.7 + (0.62 if k % 2 == 0 else 0.26) * np.cos(t), 2.2 + (0.62 if k % 2 == 0 else 0.26) * np.sin(t)) for k, t in enumerate(a)])
    f.sheet(star, -0.26, fine=True, color=(80, 120, 186), mat=LAMP, light=0.3, prog=WITH_POWER)
    f.text("BLUES", 3.7, 1.15, 0.28, -0.27, "league-gothic", fine=True, color=(80, 120, 186), mat=LAMP, light=0.25, prog=WITH_POWER, depth=0.01, spacing=0.05)
    holes = [(a, b, y, y + 2.6) for a, b in ((0.8, 5.2), (5.7, L - 5.7), (L - 5.2, L - 0.8)) for y in (5.6, 9.2)]
    opened(f, holes, 4.6, 12.5, 0.24, **wall)
    hung(f, holes, -0.24, (196, 190, 174), 4, 4, use=OFFICE, blinds=0.15, bar=0.045)
    sills(f, holes, trim, fine=False)
    belt(f, 12.3, 0.2, 0.12, trim)
    parapet(f, stepped(L, 13.8, [(0, 0.2), (1.0, 0), (L - 1.0, 0.2)]), 12.5, wall, cap=trim)
    for c in (3.0, L / 2, L - 3.0):
        g = shapely.Point(c, 13.15).buffer(0.4, quad_segs=4)
        f.sheet(g.difference(g.buffer(-0.12)), 0.05, 0.0, **trim)
    # A bench outside where a seated figure of bronze plays the guitar.
    y = f.low(4.0, 1.2)
    b = f.sub(0, L, 0.95)
    b.blocks([(2.7, 4.9, y + 0.38, y + 0.46)], 0.22, -0.22, faces="flrtb", fine=True, **wood(196, 178, 148))
    b.blocks([(2.75, 2.85, y - 0.1, y + 0.4), (4.75, 4.85, y - 0.1, y + 0.4)], 0.2, -0.2, faces="flr", fine=True, **IRON)
    bronze = metal(84, 66, 46)
    at = lambda s, h, o: b.at(s, y + h, o)
    d = p.d
    for i in (-0.12, 0.12):
        d.tube([at(3.6 + i, 0.55, 0.0), at(3.6 + i * 1.4, 0.55, 0.42), at(3.6 + i * 1.4, 0.05, 0.46)], [0.09, 0.075, 0.055], sides=7, **bronze)
        d.box(at(3.6 + i * 1.4, 0.04, 0.54), (0.1, 0.08, 0.26), yaw=0.0, **bronze)
    d.tube([at(3.6, 0.48, -0.02), at(3.6, 0.8, -0.03), at(3.6, 1.08, 0.02)], [0.17, 0.18, 0.13], sides=9, **bronze)
    d.lathe([(0.05, 0), (0.1, 0.06), (0.105, 0.15), (0.07, 0.24), (0.0, 0.27)], center=at(3.6, 1.12, 0.05), sides=9, **bronze)
    d.lathe([(0.17, 0), (0.17, 0.02), (0.1, 0.03), (0.1, 0.12), (0.0, 0.13)], center=at(3.6, 1.33, 0.05), sides=10, **bronze)
    for g in (shapely.Point(0, 0).buffer(0.19, quad_segs=4), shapely.Point(0.23, 0.05).buffer(0.14, quad_segs=4)):
        b.sheet(shapely.affinity.translate(g, 3.42, y + 0.72), 0.3, 0.2, fine=True, **metal(110, 74, 42))
    d.beam(at(3.6, 0.78, 0.27), at(4.25, 0.98, 0.27), 0.05, 0.05, **bronze)
    d.tube([at(3.42, 1.0, 0.0), at(3.3, 0.78, 0.12), at(3.44, 0.7, 0.32)], [0.06, 0.05, 0.04], sides=6, **bronze)
    d.tube([at(3.78, 1.0, 0.0), at(3.98, 0.8, 0.14), at(4.02, 0.92, 0.28)], [0.06, 0.05, 0.04], sides=6, **bronze)
    s = p.face((A, D), (A, 0))
    side_windows(s, 1.0, s.L, (1.4, 5.6, 9.3), 12, 1.4, 2.2, wall, frame=(196, 190, 174), sill=trim, use=OFFICE, foot=-2.5, top=13.3)
    s.wall(0, 1.0, -2.5, 13.3, **wall)
    p.place((A, 0, B, D), 14.2)


@front("m431", "lorraine")
def m431(p):
    wall, white = brick(134, 74, 58), stone(210, 202, 184)
    W, D = 15.39, 50.2
    body(p, wall, back=rear(), pieces=[((0, 0, W, D), 12.8, 0.4)], things=False, skip=("front", "left", "right"))
    tank(p, 12.9, 37.0, 12.9, 18.0, 6.3, TANK_BLUE)
    house(p.b, [(8.0, 33.8), (11.6, 33.8), (11.6, 44.2), (8.0, 44.2)], 12.8, 15.8, wall, (190, 186, 178))
    f = p.face((0, 0), (W, 0))
    ground(f, [(1.5, W - 1.5, 3.6, [("g", 1.7), ("g", 1.7), ("D", 1.8), ("g", 1.7), ("g", 1.7)], dict(frame=(44, 46, 46), stall=paint(44, 46, 46), transom=0.9, lights=12))], 4.6, wall)
    f.blocks([(1.5, W - 1.5, 3.7, 4.45)], 0.1, faces="flrtb", **paint(52, 58, 60))
    f.awning(1.4, W - 1.4, 3.65, 1.3, 0.7, (60, 74, 72), 0.24)
    holes = [(a, b, y, y + 2.4) for a, b in ((1.6, 5.4), (5.8, W - 5.8), (W - 5.4, W - 1.6)) for y in (5.5, 9.1)]
    opened(f, holes, 4.6, 12.2, 0.24, **wall)
    hung(f, holes, -0.24, (208, 202, 188), 3, 2, use=OFFICE, blinds=0.25)
    sills(f, holes, white, fine=False)
    f.blocks([(0, 1.35, -1.5, 13.0), (W - 1.35, W, -1.5, 13.0)], 0.18, faces="flrt", **wall)
    f.blocks([(0, 1.4, 12.5, 12.9), (W - 1.4, W, 12.5, 12.9), (0, 1.4, -1.5, 0.8), (W - 1.4, W, -1.5, 0.8)], 0.26, faces="flrtb", **white)
    belt(f, 12.0, 0.2, 0.12, white, 1.35, W - 1.35)
    parapet(f, [(0, 13.9), (2.6, 13.9), *bow(W, 13.9, 1.25, 8, 2.6, W - 2.6)[1:-1], (W, 13.9)], 12.2, wall, cap=white)
    Stamp(lambda b: rosette(b, 0.62, 8, 0.08, white["color"], eye=(176, 150, 110))).press(p.b, f, [W / 2], 14.05, 0.02)
    diamonds(f, (3.6, W - 3.6), 13.2, 0.3, 0.03, white)
    for a, b in (((0, D), (0, 0)), ((W, 0), (W, D))):
        s = p.face(a, b)
        side_windows(s, 0, s.L, (1.5, 5.4, 9.1), 12, 1.2, 2.0, wall, frame=(208, 202, 188), sill=white, use=OFFICE, foot=-2.5, top=13.2)
    # Low shed of the car park along its south side.
    lid(p.b, [(-3.6, 14.0), (-0.1, 14.0), (-0.1, 44.0), (-3.6, 44.0)], 2.9, **matte(168, 166, 160))
    q = p.face((-3.6, 44.0), (-3.6, 14.0))
    q.blocks([(0, q.L, 2.7, 2.92)], 0.03, -0.12, faces="flrt", **paint(120, 122, 122))
    q.studs(np.linspace(0.2, q.L - 0.2, 9), 0.14, -1.5, 2.72, 0.0, -0.14, faces="flrb", **paint(120, 122, 122))
    p.place((0, 0, W, D), 15.2)


@front("m451", "lorraine")
def triangle(p):
    """Flats on the wedge that is left where the old town grid meets the later one."""
    wall, pale, dark = matte(196, 188, 172), matte(214, 208, 194), paint(56, 60, 62)
    ring = [(-1.1, 0.4), (9.6, 0.0), (53.5, 20.1), (24.8, 46.9), (-1.3, 11.4)]
    r = ccw(ring)
    top = 12.0
    lid(p.b, r, 11.52, **matte(85, 88, 90))
    for a, c in zip(r, np.roll(r, -1, 0)):
        f = p.face(a, c)
        n = max(2, int(round(f.L / 3.9)))
        w = f.L / n
        foot = f.lowest(0, f.L) - 1.5
        holes = [((k + 0.5) * w - 0.95, (k + 0.5) * w + 0.95, y, y + 1.75) for k in range(n) for y in (1.0, 4.7, 8.4)]
        opened(f, holes, foot, top, 0.16, **wall)
        hung(f, holes, -0.16, (60, 62, 62), 2, 2, use=FLATS)
        f.blocks([(a0 - 0.1, b0 + 0.1, c0 - 0.14, c0) for a0, b0, c0, _ in holes], 0.07, faces="flrtb", fine=True, **pale)
        belt(f, 3.7, 0.18, 0.06, pale)
        f.blocks([(0, f.L, top - 0.06, top + 0.12)], 0.08, -0.3, faces="flrtb", **pale)
        quads(p.b, [[f.at(f.L, 11.52, -0.3), f.at(0, 11.52, -0.3), f.at(0, top, -0.3), f.at(f.L, top, -0.3)]], **(wall | {"ao": 0.75}))
    f = p.face((-1.1, 0.4), (9.6, 0.0))
    y = f.low(5)
    door(f, 4.4, 6.2, y + 0.05, y + 2.4, 0.04, (60, 62, 62), leaves=2)
    canopy(f, 3.8, 6.8, 3.0, 1.4, 0.2, dark, rods=2, lamps=2)
    for u, v, w, d, h in ((22.4, 20.8, 4.4, 5.5, 12.9), (17.4, 17.2, 3.6, 4.7, 12.6), (10.9, 7.2, 2.5, 2.1, 12.5)):
        unit(p, u, v, w, d, 11.5, h)
    p.place(ring, 12.2)


@front("h44", "lorraine")
def h44(p):
    wall, trim = brick(140, 88, 70), stone(196, 188, 168)
    body(p, wall, back=rear(), pieces=[((0, 0, 42.5, 13.1), 12.55, 0.35), ((0, 6.0, 5.0, 13.0), 14.65, 0.2)], skip=("front",))
    f = p.face((0, 0), (42.5, 0))
    L = f.L
    n = 11
    w = L / n
    holes = [((k + 0.5) * w - 1.2, (k + 0.5) * w + 1.2, y, y + 2.2) for k in range(n) for y in (1.0, 5.2, 9.0) if not (y < 2 and k in (2, 8))]
    opened(f, holes, -2.0, 12.4, 0.2, **wall)
    hung(f, holes, -0.2, (74, 78, 78), 3, 3, use=FLATS)
    sills(f, holes, trim)
    lintels(f, holes, trim)
    for k in (2, 8):
        door(f, (k + 0.5) * w - 0.9, (k + 0.5) * w + 0.9, f.low(k * w) + 0.05, f.low(k * w) + 2.4, 0.03, (52, 56, 56), leaves=2)
        canopy(f, (k + 0.5) * w - 1.5, (k + 0.5) * w + 1.5, 3.0, 1.2, 0.18, rods=2)
    belt(f, 12.1, 0.2, 0.1, trim)
    f.wall(0, L, 12.4, 12.95, **wall)
    f.blocks([(0, L, 12.95, 13.07)], 0.06, -0.3, faces="flrtb", **trim)
    p.place((0, 0, 42.5, 13.1), 13.2)


@front("h46", "lorraine")
def h46(p):
    wall, trim = brick(158, 112, 86), stone(196, 188, 168)
    body(p, wall, back=rear())
    f = p.face((0, 0), (12.66, 0))
    ground(f, [(0.8, 5.0, 3.2, [("r", 1)], dict(blind=paint(92, 98, 100), transom=0.0)), (6.2, 12.0, 3.2, [("g", 1.5), ("d", 1.0), ("g", 1.5)], dict(frame=(50, 52, 54), stall=wall))], 4.2, wall)
    storey(f, 4.2, 7.9, spots(4, 1.5, 0, f.L, 5.0, 6.9), wall, cols=2, sill=trim, head=trim)
    parapet(f, stepped(f.L, 8.35, [(0, 0.2), (0.8, 0), (f.L - 0.8, 0.2)]), 7.9, wall, cap=trim)
    p.place((0, 0, 12.66, 26.1), 8.6)


# East side -------------------------------------------------------------------------------------------------------------
@front("m372", "lorraine")
def m372(p):
    white, belt_, dark = brick(204, 198, 184), stone(214, 208, 196), paint(44, 46, 48)
    body(p, brick(150, 112, 92), back=rear(), skip=("front", "right"))
    f = p.face((0, 0), (12.49, 0))
    L = f.L
    ground(f, [(1.3, L - 1.3, 3.6, [("g", 1.7), ("g", 1.7), ("e", 1.7), ("g", 1.7), ("g", 1.7)], dict(frame=(44, 46, 48), stall=dark, transom=0.9, lights=10))], 4.7, white)
    f.text("372 SOUTH MAIN", L / 2, 4.0, 0.36, 0.03, "josefin-sans", fine=True, color=(60, 62, 64), mat=PAINT, depth=0.03)
    belt(f, 4.7, 0.3, 0.14, belt_)
    holes = [(1.5, 3.3, 5.7, 7.9), (3.7, 5.5, 5.7, 7.9), (L - 5.5, L - 3.7, 5.7, 7.9), (L - 3.3, L - 1.5, 5.7, 7.9)]
    storey(f, 5.0, 8.7, holes, white, frame=(60, 62, 62), cols=2, sill=belt_)
    f.blocks([(0, 1.1, -1.5, 9.2), (L - 1.1, L, -1.5, 9.2)], 0.16, faces="flrt", **white)
    f.blocks([(0, 1.18, 8.75, 9.05), (L - 1.18, L, 8.75, 9.05)], 0.24, faces="flrtb", **belt_)
    belt(f, 8.7, 0.2, 0.1, belt_, 1.1, L - 1.1)
    f.wall(0, L, 8.7, 9.2, **white)
    parapet(f, level(L, 9.95), 9.2, white, cap=belt_)
    # South side wall: long waves in blues, our own picture in the place of the mural there.
    s = p.face((L, 0), (12.3, 53.8))
    s.wall(0, 27, -2.5, 9.13, **brick(150, 112, 92))
    s.wall(27, s.L, -2.5, 8.43, **brick(150, 112, 92))
    x = np.linspace(28.0, s.L - 0.4, 40)
    g = s.highest(28, s.L)
    cuts = [box(28.0, g + 0.2, s.L - 0.4, 8.0)]
    for k in range(4):
        y = 6.6 - k * 1.45 + 0.62 * np.sin(x * (0.42 + 0.05 * k) + k * 1.9) + 0.2 * np.sin(x * 1.1 + k)
        cuts.append(poly([(28.0, g + 0.2), *zip(x, y), (s.L - 0.4, g + 0.2)][:1] + [*zip(x, np.maximum(y, g + 0.21)), (s.L - 0.4, g + 0.2)]))
    looks = [paint(150, 186, 196), paint(82, 142, 172), paint(44, 98, 144), paint(30, 66, 112), paint(24, 44, 82)]
    painted(s, list(zip(cuts, looks)))
    p.place((0, 0, L, 53.8), 10.3)


@front("m376", "lorraine")
def m376(p):
    wall, trim = brick(126, 78, 62), stone(192, 182, 160)
    body(p, wall, back=rear())
    f = p.face((0, 0), (7.0, 0))
    L = f.L
    black = paint(28, 30, 33)
    ground(f, [(0.5, L - 0.5, 3.3, [("g", 1.7), ("e", 1.6), ("g", 1.7)], dict(frame=(170, 168, 160), stall=black, transom=0.0))], 4.4, wall)
    f.blocks([(0.35, L - 0.35, 3.3, 4.3)], 0.08, faces="flrtb", **black)
    storey(f, 4.4, 8.3, spots(5, 0.85, 0, L, 5.3, 7.3), wall, sill=trim, head=trim)
    f.sheet(shapely.MultiPolygon([box(c - 0.26, 8.0, c + 0.26, 8.2) for c in [(a + b) / 2 for a, b, *_ in spots(5, 0.85, 0, L, 0, 1)]]), 0.02, fine=True, **IRON)
    f.studs(f.row(0.34), 0.16, 8.5, 8.75, 0.09, **wall)
    belt(f, 8.75, 0.14, 0.14, wall)
    f.wall(0, L, 8.3, 9.2, **wall)
    parapet(f, stepped(L, 9.9, [(0, 0), (0.9, 0.35), (2.0, 0.75), (L - 2.0, 0.35), (L - 0.9, 0)]), 9.2, wall, cap=trim)
    p.place((0, 0, L, 27.8), 10.9)


def arched_pair(p, L, shops, red, white):
    """The twin fronts of 378 to 384: two groups of three arches on one bracketed sill each, keystones in the frieze."""
    f = p.face((0, 0), (L, 0))
    ground(f, shops, 4.5, red)
    belt(f, 4.5, 0.14, 0.1, white)
    m, w = L / 2, 1.08
    C = [m + i * (1.0 + j * 1.45 + 0.3) for i in (-1, 1) for j in range(3)]
    C = sorted(C)
    rounds(f, C, w, 7.0, 4.64, 8.5, 5.5, 0.22, red, dict(rows=2, frame=(200, 194, 180), use=FLATS, blinds=0.4), ring=0.3, out=0.09, look=tone(red, 1.16), imposts=False)
    for a, b in ((C[0], C[2]), (C[3], C[5])):
        f.blocks([(a - 0.8, b + 0.8, 5.32, 5.5)], 0.18, faces="flrtb", **white)
        f.studs(np.linspace(a - 0.55, b + 0.55, 5), 0.16, 5.1, 5.32, 0.14, **white)
        f.blocks([((a + b) / 2 - 0.2, (a + b) / 2 + 0.2, 7.75, 8.45)], 0.16, faces="flrtb", **white)
        f.blocks([((a + b) / 2 - 0.42, (a + b) / 2 + 0.42, 8.3, 8.5)], 0.2, faces="flrtb", **white)
    f.wall(0, L, 8.5, 9.1, **red)
    f.studs(f.row(0.4), 0.18, 8.72, 8.95, 0.1, **red)
    belt(f, 8.95, 0.16, 0.16, red)
    parapet(f, level(L, 10.0), 9.1, red, cap=white)
    return f


@front("m378", "lorraine")
def m378(p):
    red = brick(138, 70, 54)
    body(p, red, back=rear())
    arched_pair(p, 12.4, [(0.5, 6.0, 3.5, [("g", 1.7), ("e", 1.6), ("g", 1.7)], dict(frame=(60, 44, 38), stall=paint(66, 48, 42))), (6.4, 11.9, 3.5, [("g", 1.7), ("d", 1.0), ("g", 1.7)], dict(frame=(60, 44, 38), stall=paint(66, 48, 42)))], red, stone(206, 196, 176))
    p.place((0, 0, 12.4, 25), 10.3)


@front("m382", "lorraine")
def m382(p):
    red = brick(142, 74, 56)
    body(p, red, back=rear(), skip=("front", "right"))
    f = arched_pair(p, 11.01, [(0.5, 5.3, 3.5, [("e", 1.6), ("g", 1.7), ("g", 1.7)], dict(frame=(42, 52, 50), stall=paint(46, 58, 56))), (5.7, 10.5, 3.5, [("g", 1.7), ("g", 1.7), ("d", 1.0)], dict(frame=(42, 52, 50), stall=paint(46, 58, 56)))], red, stone(206, 196, 176))
    f.awning(5.6, 10.6, 3.5, 1.2, 0.7, (46, 58, 56), 0.2)
    s = p.face((11.01, 0), (11.0, 24.7))
    side_windows(s, 0, s.L, (5.2,), 5, 0.95, 1.8, red, top=9.2, foot=-2.5, head=tone(red, 1.15))
    p.place((0, 0, 11.01, 25), 10.2)


@front("m390", "lorraine")
def hmg(p):
    wall, trim, grey = brick(124, 76, 62), stone(200, 192, 176), paint(168, 162, 148)
    body(p, wall, back=rear(), skip=("front", "left", "right"))
    f = p.face((0, 0), (6.52, 0))
    L = f.L
    ground(f, [(0.45, L - 0.45, 3.7, [("g", 1.7), ("e", 1.7), ("g", 1.5)], dict(frame=(38, 42, 46), stall=paint(38, 42, 46), transom=0.95, lights=7))], 4.7, wall)
    fascia(f, 0.45, L - 0.45, 3.85, 4.55, paint(38, 42, 46), "HMG", paint(222, 214, 196), 0.4, "josefin-sans", glow=0.006)
    storey(f, 4.7, 8.6, spots(3, 1.05, 0, L, 5.7, 7.9), wall, sill=trim, head=trim, key=0.24)
    # Pressed metal cornice with an arch and round vents.
    f.wall(0, L, 8.6, 9.7, **wall)
    for c in (1.2, L - 1.2):
        g = shapely.Point(c, 9.1).buffer(0.3, quad_segs=4)
        f.sheet(g.difference(g.buffer(-0.1)), 0.05, 0.0, fine=True, **grey)
        f.sheet(g.buffer(-0.1), 0.015, fine=True, **IRON)
    cornice(f, 9.45, 0.55, 0.5, grey, brackets=0.85, dentils=0.2)
    parapet(f, level(L, 10.6), 9.7, wall, cap=grey)
    arch = shapely.Point(L / 2, 10.0).buffer(1.25, quad_segs=7).intersection(box(0, 10.0, L, 12))
    f.sheet(arch, 0.32, -0.2, **grey)
    f.sheet(arch.buffer(-0.22), 0.335, fine=True, **tone(grey, 0.72))
    for a, b in (((-0.44, 40), (0, 0)), ((L, 0), (6.0, 53.8))):
        s = p.face(a, b)
        side_windows(s, 1.0, s.L, (1.6, 5.6), 9, 1.0, 1.9, wall, foot=-2.5, top=9.9, head=tone(wall, 1.12))
        s.wall(0, 1.0, -2.5, 10.4, **wall)
    p.place((0, 0, L, 53.8), 11.3)


@front("m396", "lorraine")
def gattas(p):
    """396 to 400, the grandest cornice of the row, and the painted wall that closes the lot beside it."""
    wall, white = brick(118, 66, 52), stone(208, 200, 182)
    grey = paint(196, 188, 170)
    body(p, brick(140, 90, 72), back=rear(), skip=("front", "left", "right"))
    f = p.face((0, 0), (19.03, 0))
    L = f.L
    end = 1.0
    black = dict(frame=(40, 42, 44), stall=paint(46, 48, 50), transom=1.0, depth=0.5)
    a, b = end + 5.35, end + 5.95
    ground(f, [(end, a, 3.8, [("g", 1.7), ("g", 1.5), ("e", 1.7)], black | dict(lights=6)), (b, L - b, 3.8, [("G", 1.5), ("D", 1.8), ("G", 1.5)], black | dict(lights=6)), (L - a, L - end, 3.8, [("e", 1.7), ("g", 1.5), ("g", 1.7)], black | dict(lights=6))], 4.8, wall)
    f.blocks([(a, b, -1.5, 4.0), (L - b, L - a, -1.5, 4.0)], 0.14, faces="flrt", **white)
    f.blocks([(end, L - end, 3.95, 4.6)], 0.1, faces="flrtb", **white)
    f.text("THE RAMBLER", L - 3.6, 4.08, 0.38, 0.11, "bebas-neue", fine=True, color=(46, 48, 50), mat=PAINT, depth=0.03)
    f.text("SIMMONS BANK", 3.7, 4.08, 0.38, 0.11, "libre-franklin", weight=700, fine=True, color=(110, 40, 44), mat=PAINT, depth=0.03, light=0.005, prog=WITH_LAMPS)
    holes = spots(6, 1.25, 0, L, 5.9, 8.2, ends=1.75)
    storey(f, 4.8, 9.0, holes, wall, sill=None)
    surrounds(f, holes, white, 0.22, 0.07, teeth=0.17, key=0.3, head=0.34)
    for s0, s1 in ((0, end - 0.1), (L - end + 0.1, L)):  # quoins, long and short by turns
        k = np.arange(20)
        f.blocks([(s0 if i % 2 == 0 else (s0 if s0 == 0 else s0 + 0.28), s1 if i % 2 == 0 else (s1 - 0.28 if s0 == 0 else s1), i * 0.46 - 0.2, i * 0.46 + 0.24) for i in k], 0.08, faces="flrtb", **white)
    cornice(f, 8.95, 0.85, 0.8, grey, brackets=0.72, dentils=0.24, size=0.2)
    parapet(f, stepped(L, 10.75, [(0, 0.35), (1.4, 0), (L - 1.4, 0.35)]), 9.5, wall, cap=grey)
    for a0, b0 in (((-1.0, 49.5), (0, 0)), ((L, 0), (17.3, 54.3))):
        s = p.face(a0, b0)
        side_windows(s, 0, s.L, (5.3,), 12, 1.1, 2.0, brick(140, 90, 72), foot=-3.0, top=10.3, head=tone(wall, 1.2))
    # I AM A MAN: the place of a mural on the wall towards the gap. This is a plain picture of the same subject by us.
    w = p.face((-11.9, 0.1), (-0.15, 0.1))
    g = w.highest(0, w.L)
    w.blocks([(0, w.L, g - 1.5, 3.7)], 0.0, -0.3, faces="flrt", **brick(96, 158, 158))
    sky = paint(104, 168, 168)
    layers, people = [(box(0.15, g + 0.15, w.L - 0.15, 3.6), sky)], np.linspace(0.9, w.L - 0.9, 11)
    tints = [(168, 60, 44), (226, 178, 70), (52, 74, 120), (206, 200, 188), (120, 72, 52), (74, 112, 76)]
    skin = [(96, 62, 44), (120, 80, 56), (78, 50, 38)]
    for row, (lift, k0) in enumerate(((0.75, 0), (0.0, 3))):
        for i, s in enumerate(people + (0.45 if row else 0.0)):
            y = g + 0.15 + lift + 0.12 * np.sin(i * 2.3 + row)
            if s > w.L - 0.6:
                continue
            layers.append((poly([(s - 0.42, g + 0.15), (s - 0.42, y + 0.95), (s - 0.22, y + 1.15), (s + 0.22, y + 1.15), (s + 0.42, y + 0.95), (s + 0.42, g + 0.15)]), paint(*tints[(i + k0) % 6])))
            layers.append((shapely.Point(s, y + 1.38).buffer(0.19, quad_segs=3), paint(*skin[(i + row) % 3])))
            if (i + row) % 2 == 0:
                layers.append((box(s - 0.36, y + 0.35, s + 0.36, y + 0.98), paint(226, 222, 212)))
    painted(w, layers)
    for i, s in enumerate(people + 0.45):
        if (i + 1) % 2 == 0 and s < w.L - 0.6:
            y = g + 0.15 + 0.12 * np.sin(i * 2.3 + 1)
            w.text("I AM", s, y + 0.7, 0.17, 0.016, "archivo-black", fine=True, color=(32, 32, 34), mat=PAINT, depth=0.003, wide=0.6)
            w.text("A MAN", s, y + 0.43, 0.17, 0.016, "archivo-black", fine=True, color=(32, 32, 34), mat=PAINT, depth=0.003, wide=0.6)
    p.place((0, 0, L, 54), 11.4)
    p.place((-11.9, 0.0, -0.15, 0.6), 3.8, "man_wall")


def fixture_front(p, L, bays, shops, upper=2, **kw):
    """410 to 414: tall windows under flat stones, small iron vents above, cast iron below."""
    wall, trim = brick(156, 92, 70), stone(200, 192, 174)
    f = p.face((0, 0), (L, 0))
    ground(f, shops, 4.4, wall)
    belt(f, 4.4, 0.14, 0.1, trim)
    holes = spots(bays, 0.95, 0, L, 5.5, 7.5)
    storey(f, 4.54, 8.7, holes, wall, sill=trim, head=trim)
    f.sheet(shapely.MultiPolygon([box((a + b) / 2 - 0.28, 8.25, (a + b) / 2 + 0.28, 8.48) for a, b, *_ in holes]), 0.02, fine=True, **IRON)
    f.studs(f.row(0.45), 0.2, 8.85, 9.1, 0.1, **wall)
    belt(f, 9.1, 0.14, 0.14, wall)
    f.wall(0, L, 8.7, 9.25, **wall)
    parapet(f, level(L, 9.85), 9.25, wall, cap=trim)
    return f, wall, trim


@front("m410", "lorraine")
def grecian_gourmet(p):
    body(p, brick(156, 92, 70), back=rear(), skip=("front", "left"))
    W = 14.24
    blue, cream = paint(48, 92, 138), paint(212, 204, 186)
    f, wall, trim = fixture_front(p, W, 5, [(0.4, 6.9, 3.4, [("e", 1.6), ("|", 0.14), ("g", 1.7), ("|", 0.14), ("g", 1.7)], dict(frame=(212, 206, 194), stall=blue, lights=8)), (7.3, W - 0.4, 3.4, [("g", 1.7), ("|", 0.14), ("e", 1.6), ("|", 0.14), ("g", 1.7)], dict(frame=(44, 46, 48), stall=paint(44, 46, 48), lights=8))])
    fascia(f, 0.4, 6.9, 3.5, 4.2, blue, "GRECIAN GOURMET", cream, 0.36, "cinzel", glow=0.006)
    fascia(f, 7.3, W - 0.4, 3.5, 4.2, paint(214, 210, 200), "CONTEMPORARY ART", paint(40, 42, 44), 0.28, "josefin-sans")
    s = p.face((-0.1, 24.5), (0, 0))
    side_windows(s, 0, s.L, (1.4, 5.4), 7, 1.0, 1.9, wall, foot=-2.5, top=9.3, sill=trim, head=trim)
    p.place((0, 0, W, 24.5), 10.1)


@front("m414", "lorraine")
def art_village(p):
    """Seen in a photograph from the south: broad, narrow and broad window over a red shopfront with yellow doors."""
    wall, trim = brick(150, 88, 68), stone(200, 192, 174)
    red, yellow = paint(172, 44, 26), (206, 160, 34)
    body(p, wall, back=rear())
    f = p.face((0, 0), (7.25, 0))
    L = f.L
    ground(f, [(0.75, L - 0.75, 3.55, [("g", 1.75), ("D", 1.6), ("g", 1.75)], dict(frame=yellow, stall=red, transom=1.45, depth=0.35, sill=red))], 4.45, wall)
    f.blocks([(a, b, -0.1, 3.6) for a, b in ((0.5, 0.78), (2.42, 2.62), (4.63, 4.83), (L - 0.78, L - 0.5))] + [(0.78, L - 0.78, 2.02, 2.2)], 0.06, -0.3, faces="flrtb", **red)
    f.blocks([(0.5, L - 0.5, 3.55, 4.2)], 0.12, faces="flrtb", **red)
    pips(f.d, np.array([f.at(s, 3.88, 0.16) for s in np.linspace(0.95, L - 0.95, 7)]), 0.045, (255, 196, 92), 2.0)
    belt(f, 4.45, 0.13, 0.1, trim)
    wide = [(s - 0.86, s + 0.86, 5.4, 7.35) for s in (1.55, L - 1.55)]
    slim = [(L / 2 - 0.45, L / 2 + 0.45, 5.4, 7.35)]
    storey(f, 4.58, 8.6, wide + slim, wall, cols=1, rows=2, sill=None)
    f.blocks([((a + b) / 2 - 0.06, (a + b) / 2 + 0.06, c, d) for a, b, c, d in wide], -0.1, -0.2, faces="flr", **paint(206, 204, 196))
    f.blocks([(a - 0.12, b + 0.12, d, d + 0.34) for a, b, c, d in wide + slim], 0.03, faces="flrtb", **trim)
    f.sheet(shapely.MultiPolygon([box((a + b) / 2 - 0.13, 7.98, (a + b) / 2 + 0.13, 8.26) for a, b, *_ in wide + slim]), 0.015, **BLACK)
    f.wall(0, L, 8.6, 9.35, **wall)
    f.studs(f.row(0.3), 0.15, 8.86, 9.04, 0.08, **wall)
    belt(f, 9.04, 0.12, 0.1, wall)
    f.studs(f.row(0.3), 0.15, 9.22, 9.4, 0.14, **wall)
    parapet(f, level(L, 9.85), 9.35, wall, cap=tone(wall, 0.8))
    p.place((0, 0, 7.25, 24.5), 10.0)


@front("m416", "lorraine")
def m416(p):
    """The house behind the left half of 418; its front is drawn with the one next door, see legacy.py."""
    body(p, brick(130, 72, 56), back=rear())
    p.place((0, 0, 7.5, 30.8), 10.2)


@front("h115", "lorraine")
def facing_history(p):
    wall, trim = brick(172, 112, 72), stone(196, 184, 160)
    body(p, wall, back=rear(), skip=("front", "right"))
    f = p.face((0, 0), (23.04, 0))
    L = f.L
    n, w = 8, L / 8
    holes = [((k + 0.5) * w - 0.85, (k + 0.5) * w + 0.85, y, y + h) for k in range(n) for y, h in ((1.0, 2.0), (4.7, 1.9)) if not (y < 2 and k == 3)]
    opened(f, holes, -2.0, 7.4, 0.2, **wall)
    hung(f, holes, -0.2, (70, 74, 74), 2, 2, use=OFFICE, blinds=0.2)
    sills(f, holes, trim)
    y = f.low(3.5 * w)
    door(f, 3.5 * w - 0.9, 3.5 * w + 0.9, y + 0.05, y + 2.4, 0.03, (60, 64, 64), leaves=2)
    belt(f, 7.4, 0.14, 0.08, trim)
    f.wall(0, L, 7.4, 7.8, **wall)
    parapet(f, level(L, 8.0), 7.8, wall, cap=trim)
    # Portraits in black and white between the upper windows: plain heads of our own, not the painted ones.
    s = p.face((L, 0), (23.1, 21.2))
    s.wall(0, s.L, -2.5, 7.9, **wall)
    grey = [paint(k, k, k - 2) for k in (54, 206, 150, 96)]
    g = s.highest(0, s.L)
    layers = []
    for k in range(6):
        c = 2.0 + k * 3.4
        layers.append((box(c - 1.5, g + 0.6, c + 1.5, 6.6), grey[1]))
        layers.append((poly([(c - 1.3, g + 0.6), (c - 1.2, 3.0), (c - 0.5, 3.6), (c + 0.5, 3.6), (c + 1.2, 3.0), (c + 1.3, g + 0.6)]), grey[0] if k % 2 else grey[3]))
        layers.append((shapely.affinity.scale(shapely.Point(c, 4.55).buffer(0.85, quad_segs=5), 0.86, 1.15), grey[2]))
        layers.append((shapely.affinity.scale(shapely.Point(c, 5.15).buffer(0.9, quad_segs=5), 0.95, 0.7), grey[0]))
        layers.append((shapely.affinity.scale(shapely.Point(c + 0.12, 4.4).buffer(0.72, quad_segs=5), 0.8, 1.05), grey[2]))
    painted(s, layers)
    p.place((0, 0, L, 21.2), 8.1)
