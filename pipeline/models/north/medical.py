"""The medical district north of Union Avenue: Le Bonheur with its red heart, the research institute beside it, the white
cathedral on Poplar Avenue and the slabs of flats around them."""
import numpy as np
import shapely

from kit import *  # noqa: F403

BRICK_RED = (157, 87, 69)
BUFF = (204, 184, 156)  # pale bands in the brick
STONE_LOW = (198, 184, 160)
STEEL = (196, 200, 200)
AQUA = (62, 96, 100)
WALL = {"color": BRICK_RED, "mat": BRICK}


def heart_sign(b, f, face, s, y, size=7.8, tilt=-13.0):
    """The hospital's sign: a red heart sewn on with white thread, leaning to the right."""
    h = shapely.affinity.rotate(heart(size), tilt, origin=(0, 0))
    plate(b, h, face.at(s, y, 0.25), face.right, depth=0.75, side=(132, 18, 26), color=(214, 26, 36), mat=LAMP, light=0.0024, prog=WITH_POWER)
    line = h.buffer(-size * 0.085).exterior
    n = int(line.length / (size * 0.125))
    for k in range(n):
        a, c = line.interpolate(line.length * k / n), line.interpolate(line.length * (k + 0.58) / n)
        stitch = shapely.LineString([a, c]).buffer(size * 0.012, cap_style="flat")
        plate(f, stitch, face.at(s, y, 1.0), face.right, depth=0.05, color=(255, 240, 220), mat=LAMP, light=0.006, prog=WITH_POWER)


def banner(b, f, face, s0, s1, y0, y1):
    """Printed cloth on the corner of the tower: a child before flowers with both arms in the air, the slogan and a heart.

    The real one is a photograph; here the scene is a drawing in flat colours, laid out the same way.
    """
    blue, garden = (46, 78, 146), (74, 84, 48)
    face.wall(b, s0, s1, y0, y1, color=blue, mat=PAINT)
    a = Face(face.F, face.side, face.line + face.out * 0.12)
    a.wall(b, s0, s1, y0, y1, color=blue, mat=PAINT)
    a.wall(b, s0, s1, y1 - 10.4, y1, color=garden, mat=PAINT)
    m, half = (s0 + s1) / 2, (s1 - s0) / 2
    rng = np.random.default_rng(2010)
    tones = ((206, 158, 60), (214, 112, 58), (186, 58, 52), (150, 166, 82), (112, 132, 62), (222, 190, 112), (56, 70, 42))
    turn = np.linspace(0, 2 * np.pi, 7)[:-1]
    for k in range(150):  # flowers and leaves out of focus
        x, h, r = rng.uniform(-half + 0.5, half - 0.5), -rng.uniform(0.5, 9.9), rng.uniform(0.22, 0.5)
        spot = [(x + r * np.cos(t + k) * rng.uniform(0.75, 1.0), h + r * np.sin(t + k) * rng.uniform(0.75, 1.0)) for t in turn]
        plate(f, shapely.Polygon(spot), a.at(m, y1, 0.02 + 0.0004 * k), a.right, depth=0.0, color=tones[k % len(tones)], mat=PAINT)
    skin, hair, sleeve = (190, 136, 108), (44, 32, 28), (206, 204, 216)
    oval = lambda x, h, r, q: shapely.affinity.scale(shapely.Point(x, h).buffer(r, 5), 1.0, q, origin=(x, h))
    child_ = [
        (shapely.Polygon([(-1.75, -7.1), (-0.8, -6.7), (0.75, -6.7), (1.6, -7.3), (2.1, -10.4), (-2.1, -10.4)]), (34, 44, 82)),
        (shapely.LineString([(-1.45, -7.3), (-2.3, -4.6)]).buffer(0.5, 3), sleeve),
        (shapely.LineString([(1.4, -7.4), (2.25, -4.8)]).buffer(0.5, 3), sleeve),
        (oval(-2.55, -3.6, 0.38, 1.2), skin),
        (oval(2.5, -3.75, 0.38, 1.2), skin),
        (oval(-0.25, -5.3, 1.12, 1.12), hair),
        (oval(-0.27, -5.75, 0.86, 1.18), skin),
        (shapely.union_all([shapely.LineString([(x - 0.17, -5.62), (x - 0.06, -5.53), (x + 0.06, -5.53), (x + 0.17, -5.62)]).buffer(0.035, 2) for x in (-0.62, 0.08)]), hair),
        (shapely.Polygon([(-0.62, -6.12), (-0.45, -6.33), (-0.27, -6.40), (-0.09, -6.33), (0.08, -6.12), (-0.27, -6.18)]), (240, 232, 226)),
    ]
    for k, (shape, tone) in enumerate(child_):
        plate(f, shape.intersection(shapely.box(-half, -10.4, half, 0)), a.at(m, y1, 0.10 + 0.012 * k), a.right, depth=0.0, color=tone, mat=PAINT)
    for k, words in enumerate(("The", "Heart", "Inside", "Is", "Even", "Bigger.")):
        f.text(words, a.at(m, y1 - 13.5 - 1.48 * k), right=a.right, cap=0.98, font="crimson-pro", weight=600, depth=0.03, curve=3, color=(236, 238, 242), mat=PAINT)
    plate(f, shapely.box(-half, -0.05, half, 0.05), a.at(m, y0 + 2.2), a.right, depth=0.02, color=(236, 238, 242), mat=PAINT)
    plate(f, heart(2.3), a.at(m, y0 + 2.25), a.right, depth=0.04, color=(236, 238, 242), mat=PAINT)
    plate(f, heart(1.85), a.at(m, y0 + 2.27), a.right, depth=0.06, color=(214, 36, 42), mat=PAINT)


def le_bonheur(S):
    """Children's hospital of 2010 with the wing of 2024 along Dunlap Street."""
    F = S.frame(2573.0, -8.0, -6.7)
    g = level(80.7)
    b, f = S.on(g)
    y = lambda k: g + k
    pale = {"color": BUFF, "mat": STONE}
    metal = {"color": (214, 216, 214), "mat": PAINT}
    white = {"color": (222, 224, 224), "mat": CLADDING}
    glass = dict(frame=STEEL, glass=AQUA, mirror=0.42, blinds=0.3, use=HOSPITAL, recess=0.22)
    strip = b.glazing(bay=3.15, storey=4.6, w=2.2, h=4.5, mull=(1.1, 1.5), bar=0.06, seed=0.11, **glass)
    slim = b.glazing(bay=2.2, storey=4.6, w=1.35, h=4.5, mull=(0, 1.5), bar=0.06, seed=0.17, **glass)
    small = b.glazing(bay=3.15, storey=2.0, w=1.9, h=1.8, mull=(0.95, 0), bar=0.06, seed=0.23, **glass)
    paired = b.glazing(bay=3.05, storey=4.6, w=2.1, h=2.2, mull=(1.05, 0), bar=0.14, seed=0.29, **(glass | dict(frame=(226, 228, 226), recess=0.1)))
    # Shaft and its two narrower ends, brick to the parapet at 59 metres.
    top = 59.2
    shaft = [(-19.6, -27.0), (-12.9, -27.0), (-12.9, -37.5), (11.0, -37.5), (11.0, -27.0), (17.6, -27.0), (17.6, 28.0), (11.0, 28.0), (11.0, 38.4), (-13.2, 38.4), (-13.2, 28.0), (-19.6, 28.0)]
    q = [F(*p) for p in shaft]
    n = len(q)
    base = 13.0
    parts = {1: 0, 2: slim, 3: 0, 5: paired, 7: 0, 8: slim, 9: 0}
    for i in range(n):
        if i == n - 1:
            continue  # the west front is composed below
        a, c = q[i], q[(i + 1) % n]
        front(b, [a, c], y(base), y(23.3), **WALL)
        front(b, [a, c], y(23.3), y(55.5), part=parts.get(i, 0), rows=7, **WALL)
        front(b, [a, c], y(55.5), y(top), **WALL)
        if parts.get(i, 0) != paired:
            for k in range(8):
                ledge(b, [a, c], y(24.6 + 4.6 * k), y(25.1 + 4.6 * k), 0.04, **pale)
    roof(b, q, y(57.6), parapet=1.6, wall=BRICK_RED, mat=BRICK, color=(226, 226, 222))
    # West front: eleven tall strips of glass in a brick portal, three narrower ones on each side.
    w = Face(F, "w", -19.6, WALL)
    for s0, s1 in ((21.0, 28.0), (-27.0, -21.0)):
        w.wall(b, s0, s1, y(base), y(23.3), **WALL)
        w.wall(b, s0, s1, y(23.3), y(55.5), part=slim, rows=7, cols=3, **WALL)
        w.wall(b, s0, s1, y(55.5), y(top), **WALL)
    w.wall(b, -21.0, 21.0, y(base), y(23.3), **WALL)
    w.wall(b, -17.33, 17.33, y(23.3), y(53.6), part=strip, rows=7, cols=11, **WALL)
    for s0, s1 in ((17.33, 21.0), (-21.0, -17.33)):
        w.pier(b, s0, s1, y(23.3), y(53.6), 0.7, **WALL)
    w.ledge(b, -21.0, 21.0, y(53.6), y(56.1), 0.7, **WALL)
    Face(F, "w", -20.3).wall(b, -17.33, 17.33, y(56.1), y(58.1), part=small, rows=1, cols=11, **WALL)
    for s0, s1 in ((17.33, 21.0), (-21.0, -17.33)):
        w.pier(b, s0, s1, y(56.1), y(58.1), 0.7, **WALL)
    w.ledge(b, -21.0, 21.0, y(58.1), y(top), 0.7, **WALL)
    for k in range(1, 11):  # thin brick ribs between the strips
        s = -17.33 + 3.151 * k
        w.pier(b, s - 0.22, s + 0.22, y(23.3), y(53.6), 0.35, **WALL)
    for face in (Face(F, "w", -13.2), Face(F, "e", 11.0)):
        banner(b, f, face, 30.9, 37.4, y(30.2), y(55.2))
    # White penthouse with metal sunshades, the wall with the name, the plant block with the hearts.
    pent = [F(*p) for p in ((-12.0, -36.3), (9.8, -36.3), (9.8, 37.2), (-12.0, 37.2))]
    screen = b.glazing(bay=4.6, storey=5.6, w=2.6, h=3.0, mull=(1.3, 0), bar=0.08, seed=0.31, **(glass | dict(frame=(230, 232, 232))))
    front(b, [*pent, pent[0]], y(57.6), y(63.2), part=screen, rows=1, **white)
    lid(b, pent, y(63.2), color=(224, 224, 220))
    # Both ends lie under a shallow vault of ribbed metal that stands out over the glass, with tall white rods at its rim.
    vault = {"color": (172, 186, 194), "mat": CORRUGATED}
    for s in (1, -1):
        rows = [(s * v, y(h)) for v, h in ((25.6, 65.9), (29.5, 65.85), (33.5, 65.5), (37.0, 64.85), (39.6, 64.1))]
        for (v0, h0), (v1, h1) in zip(rows, rows[1:]):
            for drop, flip in ((0.0, s < 0), (0.3, s > 0)):
                q = [F.at(-14.0, v0, h0 - drop), F.at(12.1, v0, h0 - drop), F.at(12.1, v1, h1 - drop), F.at(-14.0, v1, h1 - drop)]
                b.flat(q[::-1] if flip else q, [(0, 1, 2, 3)], **(vault | {"ao": 0.6 if drop else 1.0}))
            for u, flip in ((12.1, s < 0), (-14.0, s > 0)):
                q = [F.at(u, v0, h0 - 0.3), F.at(u, v1, h1 - 0.3), F.at(u, v1, h1), F.at(u, v0, h0)]
                b.flat(q[::-1] if flip else q, [(0, 1, 2, 3)], **metal)
        front(b, [F(12.1, s * 39.6), F(-14.0, s * 39.6)][:: s], y(63.8), y(64.1), **metal)
        # The white wall of the penthouse goes up to it.
        under = lambda v: float(np.interp(v, [25.6, 29.5, 33.5, 37.0, 39.6], [65.6, 65.55, 65.2, 64.55, 63.8]))
        for u, flip in ((9.8, s < 0), (-12.0, s > 0)):
            for v0, v1 in ((25.6, 29.5), (29.5, 33.5), (33.5, 37.2)):
                q = [F.at(u, s * v0, y(63.1)), F.at(u, s * v1, y(63.1)), F.at(u, s * v1, y(under(v1))), F.at(u, s * v0, y(under(v0)))]
                b.flat(q[::-1] if flip else q, [(0, 1, 2, 3)], **white)
        front(b, [F(9.8, s * 37.2), F(-12.0, s * 37.2)][:: s], y(63.1), y(64.5), **white)
        front(b, [F(-12.0, s * 25.6), F(9.8, s * 25.6)][:: s], y(63.1), y(65.6), **white)
        front(b, [F(-14.0, s * 25.6), F(12.1, s * 25.6)][:: s], y(65.6), y(65.9), **metal)
        for k in range(13):
            u = -13.7 + 25.5 * k / 12
            f.beam(F.at(u, s * 39.0, y(57.9)), F.at(u, s * 39.0, y(66.4)), 0.14, 0.14, up=(1, 0, 0), **metal)
        for u in (-13.7, 11.8):
            for v in (29.0, 32.4, 35.8):
                f.beam(F.at(u, s * v, y(57.9)), F.at(u, s * v, y(66.4)), 0.14, 0.14, up=(1, 0, 0), **metal)
    b.prism(shapely.Polygon(ccw(F.rect(-19.0, -24.2, -18.4, 25.5))), y(58.6), y(65.6), color=(226, 228, 228), mat=CLADDING, light=0.0022, prog=WITH_LAMPS)
    sign = Face(F, "w", -19.0)
    words = "Le Bonheur Children’s Hospital"
    cap = 43.7 / text_length(words, 1.0, "open-sans", 700, 0.03)
    b.text(words, sign.at(0.9, y(60.9)), right=sign.right, cap=cap, font="open-sans", weight=700, spacing=0.03 * cap, depth=0.25, curve=3, side=(24, 46, 92), color=(34, 68, 128), mat=PAINT)
    plant = [F(*p) for p in ((-9.7, 4.7), (5.2, 4.7), (5.2, 18.1), (-9.7, 18.1))]
    front(b, [*plant, plant[0]], y(63.0), y(74.6), color=(218, 222, 224), mat=CORRUGATED)
    roof(b, plant, y(74.1), parapet=0.5, wall=(218, 222, 224), mat=CORRUGATED, color=(206, 208, 206))
    heart_sign(b, f, Face(F, "w", -9.7), 11.0, y(70.2))
    heart_sign(b, f, Face(F, "e", 5.2), 11.4, y(69.3))
    for k in range(4):
        mast(f, F(-6.0 + 3.2 * k, 16.0 - k), y(74.2), y(78.5 + k % 2), r=0.05)
    f.beam(F.at(-9.7, 4.7, y(74.7)), F.at(-9.7, 18.1, y(74.7)), 0.12, 0.12, color=(180, 30, 30), mat=PAINT)
    helipad(b, f, F, -5.6, -14.0, y(66.4))
    equipment(f, F.rect(-9, 20, 7, 35), y(63.2), seed=81, density=0.8)
    equipment(f, F.rect(-9, -35, 7, -24), y(63.2), seed=82, density=0.8)
    hospital_base(S, F, y, glass, pale, metal)
    west_wing(S, F, y, glass, pale, metal)
    S.place("mb-lebonheur", "Le Bonheur Children’s Hospital", "Twelve stories, opened in 2010, with a new wing on the west side since 2024. The stitched heart recalls the sewing circle that founded the hospital.", F.rect(-83.0, -41.0, 59.0, 43.0), g, y(74.6))
    S.clear(F.rect(-83.0, -41.0, -53.0, 43.0))  # the new wing, which the notes on the city's buildings give as one of its own


def helipad(b, f, F, u, v, y):
    """Red pad with a white cross and an H, raised on a frame, a net around it."""
    r = F.rect(u - 7.2, v - 7.6, u + 7.2, v + 7.6)
    b.prism(shapely.Polygon(ccw(r)), y - 0.5, y, bottom=True, color=(150, 38, 52), mat=PAINT)
    sweep(b, r, [(0, -0.4), (1.3, -0.1), (1.3, 0.0), (0, -0.15)], y=y, color=(210, 212, 210), mat=PAINT)
    cross = shapely.box(-4.8, -1.7, 4.8, 1.7).union(shapely.box(-1.7, -4.8, 1.7, 4.8))
    up_ = (F.v[0], 0, -F.v[1])
    right = (F.u[0], 0, -F.u[1])
    plate(b, cross, F.at(u, v, y), right, upward=up_, depth=0.03, color=(236, 236, 232), mat=PAINT)
    h = shapely.union_all([shapely.box(-1.1, -1.2, -0.65, 1.2), shapely.box(0.65, -1.2, 1.1, 1.2), shapely.box(-0.8, -0.2, 0.8, 0.2)])
    plate(b, h, F.at(u, v, y), right, upward=up_, depth=0.05, color=(120, 40, 50), mat=PAINT)
    for du in (-6.0, 0.0, 6.0):
        for dv in (-6.4, 6.4):
            b.box(F.at(u + du, v + dv, y - 2.0), (0.3, 3.2, 0.3), yaw=F.heading, color=(170, 172, 172), mat=PAINT)
            f.box(F.at(u + du * 1.12, v + dv * 1.1, y + 0.06), (0.16, 0.14, 0.16), color=(120, 255, 170), mat=LAMP, light=0.8, prog=WITH_POWER)


def hospital_base(S, F, y, glass, pale, metal):
    """The wide lower floors of 2010: brick blocks of five storeys at the corners, lower roofs between them."""
    b, f = S.main, S.fine
    long_ = b.glazing(bay=2.9, storey=9.8, w=1.35, h=9.0, mull=(0, 1.8), bar=0.07, seed=0.37, **glass)
    paired = b.glazing(bay=4.2, storey=4.4, w=2.4, h=1.9, mull=(1.2, 0), bar=0.12, seed=0.43, **(glass | dict(frame=(226, 228, 226), recess=0.1)))
    b.ground = y(0)

    def wall(p, h0, h1, part=0, rows=None, bands=()):
        front(b, p, h0, h1, part=part, rows=rows, **WALL)
        for h in bands:
            ledge(b, p, y(h), y(h) + 0.4, 0.04, **pale)

    # Outer walls. The north front along Poplar Avenue is five storeys high, the south and east sides three.
    north = [F(40.5, 43.0), F(-53.5, 43.0)]
    front(b, north, y(-1.5), y(3.0), color=STONE_LOW, mat=STONE)
    wall(north, y(3.0), y(22.6), long_, 2, (12.6, 19.0))
    wall(north, y(22.6), y(24.0))
    south = [F(-53.5, -41.0), F(50.0, -41.0)]
    front(b, south, y(-1.5), y(3.0), color=STONE_LOW, mat=STONE)
    wall(south, y(3.0), y(12.8), long_, 1, (7.6,))
    wall(south, y(12.8), y(13.9))
    wall([F(50.0, -41.0), F(50.0, 43.0)], y(-1.5), y(13.9))
    wall([F(50.0, 43.0), F(40.5, 43.0)], y(-1.5), y(13.9), bands=(12.6,))
    wall([F(-53.5, 14.0), F(-53.5, -32.0)], y(12.0), y(13.9))
    wall([F(-53.5, -32.0), F(-53.5, -41.0)], y(-1.5), y(13.9))
    roof(b, F.rect(-53.5, -41.0, 50.0, 43.0), y(13.2), parapet=0.7, wall=BRICK_RED, mat=BRICK, holes=[F.rect(-19.6, -27.0, 17.6, 28.0)], color=(226, 226, 222))
    # The two western blocks reach the wing of 2024, which closed the gap that the survey of 2017 still shows.
    for u0, v0, u1, v1 in ((-53.5, 14.0, -13.0, 43.0), (11.0, 14.0, 40.5, 43.0), (-53.5, -32.0, -12.8, -2.4), (11.0, -32.2, 41.3, -1.6), (-13.2, 38.4, 11.0, 43.0)):
        r = ccw(F.rect(u0, v0, u1, v1))
        for i, (a, c) in enumerate(zip(r, np.roll(r, -1, 0))):
            if v1 == 43.0 and i == 2:
                continue
            wall([a, c], y(13.0), y(22.6), long_ if u1 - u0 > 25 else 0, 1, (19.0,))
            wall([a, c], y(22.6), y(24.0))
        roof(b, r, y(23.2), parapet=0.8, wall=BRICK_RED, mat=BRICK, color=(228, 228, 224))
        equipment(f, r, y(23.2), seed=int(u0 * 3 + v0) % 97, density=0.35, big=False)
    # Lower strip on the east, with the canopies of the emergency entrance.
    for r in (F.rect(50.0, -12.2, 59.0, 43.0), F.rect(50.0, -41.3, 68.0, -12.2)):
        q = ccw(r)
        front(b, [*q, q[0]], y(-5.0), y(-1.6), **WALL)
        front(b, [*q, q[0]], y(-1.6), y(7.2), part=paired, rows=2, **WALL)
        front(b, [*q, q[0]], y(7.2), y(8.0), **pale)
        roof(b, q, y(7.4), parapet=0.6, wall=BUFF, mat=STONE)
    for r, sign in ((F.rect(59.0, 27.0, 71.5, 40.0), "EMERGENCY"), (F.rect(59.0, -4.5, 70.0, 5.5), None)):
        S.clear(grow(r, 0.8))  # closed boxes in the maps
        b.prism(shapely.Polygon(ccw(r)), y(1.4), y(2.3), bottom=True, color=(226, 228, 226), mat=PAINT)
        q = grow(r, -1.2)
        for p in q:
            b.box(up(p, y(-1.4)), (0.6, 5.6, 0.6), yaw=F.heading, color=BUFF, mat=STONE)
        m = shapely.Polygon(r).centroid
        for k in (-1.4, 1.4):
            c = np.asarray(F(k, 0)) - np.asarray(F(0, 0))
            f.box((m.x + c[0], y(1.36), -m.y - c[1]), (1.0, 0.05, 0.6), yaw=F.heading, color=(255, 240, 214), mat=LAMP, light=1.2, prog=WITH_LAMPS)
        if sign:
            face = Face(F, "e", 71.5)
            b.text(sign, face.at(33.5, y(1.55)), right=face.right, cap=0.6, font="open-sans", weight=700, spacing=0.06, depth=0.08, color=(214, 34, 40), mat=LAMP, light=0.3, prog=WITH_POWER)
    # Front door on the south: a glass box under a white roof.
    r = F.rect(-9.0, -55.0, 2.3, -41.0)
    q = ccw(r)
    box = b.glazing(bay=1.9, storey=7.4, w=1.85, h=7.2, recess=0.02, mull=(0, 1.8), bar=0.06, frame=(226, 228, 228), glass=(48, 66, 70), mirror=0.25, blinds=0.0, use=HOSPITAL, level=0.03, cool=0.3, seed=0.47)
    front(b, [q[3], q[0], q[1], q[2]], y(-0.5), y(7.4), part=box, rows=1, color=(226, 228, 228), mat=PAINT)
    b.prism(shapely.Polygon(grow(r, 0.9)), y(7.4), y(8.2), bottom=True, color=(228, 230, 228), mat=PAINT)
    # Bridge to the research institute.
    r = [F(*p) for p in ((-37.3, -57.5), (-30.0, -57.5), (-30.0, -41.0), (-37.3, -41.0))]
    side = b.glazing(bay=4.1, storey=4.4, w=2.8, h=2.0, mull=(0.95, 0), bar=0.07, seed=0.53, **glass)
    for a, c in ((r[1], r[2]), (r[3], r[0])):
        wall([a, c], y(4.6), y(13.4), side, 2)
        ledge(b, [a, c], y(8.6), y(9.0), 0.05, **pale)
    wall([r[0], r[1]], y(4.6), y(13.4))
    b.prism(shapely.Polygon(ccw(r)), y(4.4), y(4.7), bottom=True, color=(150, 146, 140), mat=CONCRETE)
    lid(b, r, y(13.4), color=(224, 224, 220))


def west_wing(S, F, y, glass, pale, metal):
    """The wing of 2024: a long low front with the staff entrance, two higher blocks and a roof garden between them."""
    b, f = S.main, S.fine
    tall = b.glazing(bay=2.0, storey=8.9, w=1.9, h=8.6, mull=(0.63, 2.15), bar=0.05, seed=0.59, **(glass | dict(glass=(38, 62, 66), recess=0.15)))
    upper = b.glazing(bay=1.95, storey=4.3, w=1.85, h=4.2, mull=(0.62, 2.1), bar=0.05, seed=0.61, **(glass | dict(glass=(38, 62, 66), recess=0.15)))
    w = Face(F, "w", -83.0, WALL)
    v0, v1 = -32.0, 43.0
    # Low front, 14.6 metres high.
    ring = [F(-83.0, v0), F(-53.5, v0), F(-53.5, v1), F(-83.0, v1)]
    for a, c in ((ring[0], ring[1]), (ring[2], ring[3])):
        front(b, [a, c], y(-1.5), y(3.0), color=STONE_LOW, mat=STONE)
        front(b, [a, c], y(3.0), y(14.6), **WALL)
        for h in (5.9, 11.4):
            ledge(b, [a, c], y(h), y(h + 0.4), 0.04, **pale)
    for s0, s1 in ((12.9, v1), (v0, -10.1)):
        w.wall(b, s0, s1, y(-1.5), y(3.0), color=STONE_LOW, mat=STONE)
        w.wall(b, s0, s1, y(3.0), y(5.6), **WALL)
        for h in (5.9, 11.4):
            w.ledge(b, s0, s1, y(h), y(h + 0.4), 0.04, **pale)
    w.wall(b, v0, v1, y(5.6), y(14.6), **WALL)
    for s in (39.5, 33.6, 31.2, 24.6, 22.0, -12.6, -20.2, -22.9, -29.2):
        pane2(b, w, s, y(3.0), 1.9 if s not in (39.5, -29.2) else 2.5, 8.5, tall)
    for s in (15.4, 12.6, -10.4):
        pane2(b, w, s, y(6.7), 1.8, 4.5, upper)
    big = b.glazing(bay=1.35, storey=5.8, w=1.35, h=5.8, recess=0.0, mull=(0, 1.45), bar=0.05, frame=(70, 78, 80), glass=(40, 62, 66), mirror=0.3, blinds=0.0, use=HOSPITAL, level=0.02, cool=0.4, seed=0.67)
    w.ledge(b, -8.6, 10.1, y(6.1), y(12.6), 0.5, color=(204, 208, 208), mat=PAINT)
    Face(F, "w", -83.55).wall(b, -8.0, 9.5, y(6.4), y(12.0), part=big, rows=1, cols=13, color=(204, 208, 208), mat=PAINT)
    # Canopy, and the lit recess of the staff entrance under it.
    b.prism(shapely.Polygon(ccw(F.rect(-88.4, -13.2, -83.0, 14.7))), y(4.9), y(6.1), bottom=True, color=(206, 210, 210), mat=PAINT)
    in_ = Face(F, "w", -78.6)
    in_.wall(b, -10.1, 12.9, y(-0.5), y(4.9), color=(218, 186, 138), mat=STONE, light=wash(y(4.9), 0.0021), prog=WITH_LAMPS)
    for s, k in ((12.9, 1), (-10.1, -1)):
        e = [F(-83.0, s), F(-78.6, s)]
        front(b, e[::k], y(-0.5), y(4.9), color=(218, 186, 138), mat=STONE, light=wash(y(4.9), 0.0016), prog=WITH_LAMPS)
    doors = b.glazing(bay=1.5, storey=3.2, w=1.45, h=3.1, recess=0.03, mull=(0.72, 0), bar=0.05, frame=(206, 210, 210), glass=(60, 70, 70), mirror=0.15, blinds=0.0, use=HOSPITAL, level=0.03, cool=0.2, seed=0.71)
    Face(F, "w", -78.7).wall(b, -3.0, 3.0, y(0.0), y(3.2), part=doors, rows=1, cols=4, color=(206, 210, 210), mat=PAINT)
    ribbon = b.glazing(bay=1.5, storey=1.5, w=1.45, h=1.4, recess=0.03, bar=0.05, frame=(90, 98, 100), glass=(54, 74, 78), mirror=0.2, blinds=0.0, use=HOSPITAL, level=0.02, cool=0.3, seed=0.73)
    for s0, s1 in ((3.8, 12.0), (-9.4, -3.8)):
        Face(F, "w", -78.7).wall(b, s0, s1, y(2.4), y(3.9), part=ribbon, rows=1, color=(206, 210, 210), mat=PAINT)
    sign = Face(F, "w", -88.45)
    plate(b, shapely.box(-3.4, -0.45, 3.4, 0.45), sign.at(0.5, y(5.5)), sign.right, depth=0.06, side=(24, 52, 116), color=(30, 78, 168), mat=PAINT)
    b.text("ASSOCIATE ENTRANCE", sign.at(0.5, y(5.3), 0.06), right=sign.right, cap=0.42, font="open-sans", weight=700, spacing=0.05, depth=0.03, color=(244, 246, 250), mat=LAMP, light=0.05, prog=WITH_POWER)
    for k in range(9):
        f.tube([F.at(-89.6, -9.0 + 2.6 * k, y(-0.2)), F.at(-89.6, -9.0 + 2.6 * k, y(0.95))], 0.09, sides=6, color=(210, 212, 210), mat=METAL)
        if k % 2:
            f.box(F.at(-85.8, -9.0 + 2.6 * k, y(4.88)), (0.4, 0.05, 0.4), color=(255, 226, 170), mat=LAMP, light=1.4, prog=WITH_LAMPS)
    lid(b, [F(-82.7, v0 + 0.3), F(-53.5, v0 + 0.3), F(-53.5, v1 - 0.3), F(-82.7, v1 - 0.3)], y(13.8), color=(228, 228, 224))
    front(b, [F(-53.5, v0 + 0.35), F(-82.65, v0 + 0.35), F(-82.65, v1 - 0.35), F(-53.5, v1 - 0.35)], y(13.8), y(14.6), **WALL)
    sweep(b, ring, [(-0.36, 0.0), (0.06, 0.0), (0.06, 0.18), (-0.36, 0.18), (-0.36, 0.0)], y=y(14.6), color=(214, 214, 208), mat=PAINT)
    # The two upper blocks, corners set back, glass above pale louvres.
    for lo, hi, strips in ((13.3, v1, (35.1, 31.7, 28.9, 26.0, 22.5)), (v0 + 0.6, 3.7, (-5.4, -8.3, -11.3, -14.2, -17.1, -20.1, -23.0))):
        m0, m1 = min(strips) - 3.2, max(strips) + 3.2
        r = [F(*p) for p in ((-76.6, lo), (-53.5, lo), (-53.5, hi), (-76.6, hi), (-76.6, m1), (-78.0, m1), (-78.0, m0), (-76.6, m0))]
        front(b, [*r, r[0]], y(13.4), y(24.3), **WALL)
        for h in (18.0, 22.6):
            ledge(b, [r[i] for i in (3, 4, 5, 6, 7, 0)], y(h), y(h + 0.4), 0.04, **pale)
        roof(b, r, y(23.4), parapet=0.9, wall=BRICK_RED, mat=BRICK, color=(230, 230, 226), cap=(214, 214, 208))
        face = Face(F, "w", -78.0, WALL)
        for s in strips:
            pane2(b, face, s, y(18.3), 1.9, 4.2, upper)
            face.pier(b, s - 0.95, s + 0.95, y(14.4), y(18.3), 0.06, color=(188, 190, 188), mat=CORRUGATED)
        equipment(f, grow(r, -4), y(23.4), seed=int(hi), density=0.25, big=False)
    # Roof garden between them, with its green plastic trees.
    back = Face(F, "w", -67.2)
    back.wall(b, 3.7, 13.3, y(13.8), y(23.4), part=b.glazing(bay=1.6, storey=9.6, w=1.55, h=4.6, lift=0.6, recess=0.05, mull=(0, 1.5), bar=0.05, frame=(80, 88, 90), glass=(38, 60, 64), mirror=0.35, blinds=0.1, use=HOSPITAL, seed=0.79), rows=1, **WALL)
    lid(b, F.rect(-67.2, 3.7, -53.5, 13.3), y(23.4), color=(230, 230, 226))
    for u, v, r in ((-75.0, 6.0, 1.3), (-72.5, 10.4, 1.6)):
        f.tube([F.at(u, v, y(13.8)), F.at(u, v, y(16.6))], 0.12, sides=6, color=(120, 170, 90), mat=PAINT)
        f.lathe([(0.0, 0.0), (r, 0.15), (r * 0.9, 0.5), (0.0, 0.9)], center=F.at(u, v, y(16.4)), sides=10, color=(96, 176, 92), mat=PAINT)


def pane2(b, face, s, y, w, h, part):
    """One opening of a glass strip set just in front of the brick."""
    a, c = face.span(s - w / 2 - 0.05, s + w / 2 + 0.05, 0.03)
    return front(b, [a, c], y, y + h, part=part, rows=1, cols=1, **face.skin)


def institute(S):
    """Children's Foundation Research Institute: brick with dark square windows, stepped back along Dunlap Street."""
    g = level(81.0)
    b, f = S.on(g)
    y = lambda k: g + k
    win = b.glazing(bay=3.9, storey=4.5, w=2.7, h=1.9, recess=0.3, mull=(1.35, 0), bar=0.07, frame=(66, 62, 60), glass=(34, 38, 42), mirror=0.25, blinds=0.35, use=OFFICE, seed=0.34)
    main = S.local([(2490.5, -75), (2490.5, -62), (2531, -66.5), (2535.5, -67), (2531.5, -113), (2514.5, -111.5), (2514.8, -104), (2511.5, -103.7), (2511.8, -95), (2508.4, -94.7), (2508.8, -90), (2504.6, -89.6), (2505, -85), (2499.6, -84.4), (2500, -79.5), (2495.5, -79)])
    upper = S.local([(2500.5, -68), (2534, -71), (2532, -93), (2527, -93), (2526, -103), (2520, -102.5), (2518, -91), (2508, -78.5)])
    east = S.local([(2535.5, -64), (2548.5, -66.5), (2543, -128), (2530.2, -127), (2535.5, -67)])
    south = S.local([(2497, -113), (2531.5, -116), (2530.2, -128), (2506, -126.5), (2497, -123)])
    step = S.local([(2499.6, -84.4), (2505, -85), (2514.5, -111.5), (2499, -113), (2496, -95)])
    low = S.local([(2476.5, -86), (2489, -85), (2490, -102), (2477, -103)])
    wing = S.local([(2483.5, -63), (2490.5, -62), (2490.5, -80), (2488, -83), (2483.5, -78)])
    for ring, h, floors in ((main, 28.3, 6), (east, 16.4, 3), (south, 16.2, 3), (step, 13.2, 3), (low, 7.4, 1), (wing, 10.2, 2)):
        q = ccw(ring)
        front(b, [*q, q[0]], g - 1.5, y(1.2), color=BUFF, mat=STONE)
        front(b, [*q, q[0]], y(1.2), y(h - 0.9), part=win, rows=floors, **WALL)
        front(b, [*q, q[0]], y(h - 0.9), y(h + 0.7), **WALL)
        roof(b, q, y(h), parapet=0.7, wall=BRICK_RED, mat=BRICK, color=(176, 178, 178))
    q = ccw(upper)
    front(b, [*q, q[0]], y(28.3), y(33.2), color=(222, 224, 222), mat=CLADDING)
    lid(b, q, y(33.2), color=(188, 190, 190))
    equipment(f, upper, y(33.2), seed=44, density=0.8)
    equipment(f, east, y(16.4), seed=45, density=0.4, big=False)
    # Sloping rooflight of green glass along the east side.
    a, c = S.local([(2548.3, -66.8), (2543.0, -127.8)])
    d = np.subtract(c, a) / np.hypot(*np.subtract(c, a))
    n = out_of(d) * -1
    glass = {"color": (150, 206, 198), "mat": GLASS}
    b.flat([up(np.add(a, n * 0.1), y(14.4)), up(np.add(c, n * 0.1), y(14.4)), up(np.add(c, -n * 4.2), y(18.0)), up(np.add(a, -n * 4.2), y(18.0))], [(0, 1, 2, 3), (3, 2, 1, 0)], **glass)
    S.place("mb-cfri", "Children’s Foundation Research Institute", "Laboratories joined to Le Bonheur by a bridge over the garden path.", main, g, y(33), also=(S.local([(2483, -62), (2549, -66), (2543, -128), (2477, -124)]),))


def century_old(b, start, rough):
    """Gives stone drawn since `start` its years: blocks of unequal tone, soot on all that faces the rain, streaks below it.

    rough: the colour that marks rock-faced walls; they take the bond of the brick shader at blocks of 86 by 30 centimetres.
    """
    rng = np.random.default_rng(1898)
    for c, n, p, k in zip(b.c[start:], b.n[start:], b.p[start:], range(start, len(b.c))):
        if c[0, 3] != STONE or p[0, 3] > 0:
            continue
        rock = tuple(c[0, :3].astype(int)) == rough
        up_ = float(n[:, 1].mean())
        shade = np.full(len(c), rng.uniform(0.87, 1.05))
        if up_ > 0.25:
            shade *= 0.7
        elif abs(up_) < 0.1 and np.ptp(p[:, 1]) > 0.6:
            shade *= np.where(p[:, 1] > p[:, 1].mean(), 0.84, 1.0)
        c[:, :3] *= shade[:, None]
        if rock and up_ < 0.25:
            c[:, 3] = BRICK
            b.uv[k] = b.uv[k] * 0.25


def cathedral(S):
    """St. Mary's Episcopal Cathedral: a Latin cross in white Sewanee stone under green metal, a square tower over the crossing.

    Plan and heights come from the survey, the openings from the National Register nomination of 1979."""
    F = S.frame(2120.8, 198.2, -18.0)
    g = level(81.6)
    b, f = S.on(g)
    old = (len(b.c), len(f.c))
    y = lambda k: g + k
    stone = {"color": (229, 223, 208), "mat": STONE}
    trim = {"color": (243, 239, 226), "mat": STONE}
    copper = {"color": (96, 170, 152), "mat": CORRUGATED}
    dark = {"color": (34, 38, 52), "mat": GLASS}

    def lancet(face, s, h0, w, h, frame=0.22, out=0.1, fill=dark):
        """Pointed window: dark leaded glass in a moulded stone frame."""
        r = w * 1.1
        point = shapely.Point(w / 2 - r, 0).buffer(r, quad_segs=6).intersection(shapely.Point(r - w / 2, 0).buffer(r, quad_segs=6)).intersection(shapely.box(-w, 0, w, r * 2))
        shape = shapely.union_all([shapely.box(-w / 2, -h, w / 2, 0.02), point])
        at = face.at(s, y(h0 + h))
        plate(b, shape, at, face.right, depth=0.03, **fill)
        plate(b, shape.buffer(frame, join_style="mitre").difference(shape), at, face.right, depth=out, side=trim["color"], **trim)

    def eye(face, s, h, r):
        """Round window."""
        disc = shapely.Point(0, 0).buffer(r, quad_segs=6)
        plate(b, disc, face.at(s, y(h)), face.right, depth=0.03, **dark)
        plate(b, disc.buffer(0.28).difference(disc), face.at(s, y(h)), face.right, depth=0.14, side=trim["color"], **trim)

    def tower_pier(face, s0, s1, out, h0, h1, back=0.6):
        """Tall buttress that ends in its own little gable."""
        m = (s0 + s1) / 2
        face.pier(b, s0, s1, g - 1.0, y(h0), out, back, **stone)
        s0, s1 = (s0, s1) if face.sign > 0 else (s1, s0)
        front_ = [face.at(s0, y(h0), out), face.at(s1, y(h0), out), face.at(m, y(h1), out)]
        rear = [face.at(s0, y(h0), -back), face.at(s1, y(h0), -back), face.at(m, y(h1), -back)]
        b.flat([*front_, *rear], [(0, 1, 2), (4, 3, 5)], **stone)
        front(b, face.span(s1, s0, -back)[::-1], y(10.0), y(h0), **stone)
        b.flat([*front_, *rear], [(1, 4, 5, 2), (3, 0, 2, 5)], **trim)

    def buttress(face, s, h, w=0.9, out=1.1):
        face.pier(b, s - w / 2, s + w / 2, g - 1.0, y(h * 0.55), out, **stone)
        face.pier(b, s - w / 2, s + w / 2, y(h * 0.55), y(h * 0.9), out * 0.6, **stone)
        a = face.span(s - w / 2, s + w / 2, out * 0.6)
        e = face.span(s - w / 2, s + w / 2, 0.0)
        b.flat([up(a[0], y(h * 0.9)), up(a[1], y(h * 0.9)), up(e[1], y(h)), up(e[0], y(h))], [(0, 1, 2, 3)], **trim)

    wall = (stone["color"], STONE)
    head = -23.8  # line of the front on Poplar Avenue
    for u0, v0, u1, v1, eave, ridge in ((-7.2, head + 0.8, 7.2, -6.3, 13.6, 6.4), (-7.2, 6.3, 7.2, 12.0, 13.6, 6.0)):
        block = ccw(F.rect(u0, v0, u1, v1))
        front(b, [*block, block[0]], g - 1.5, y(eave), **stone)
        gable(b, [F(u1, v0), F(u1, v1), F(u0, v1), F(u0, v0)], y(eave), ridge, over=0.3, thick=0.25, wall=wall, **copper)
    # Choir: nine sides, seven tall windows, a low passage bent around it.
    apse = [F(7.0 * np.cos(t), 12.0 + 5.8 * np.sin(t)) for t in np.linspace(0, np.pi, 10)]
    front(b, apse, g - 1.5, y(13.6), **stone)
    for k, (a, c) in enumerate(zip(apse, apse[1:])):
        b.flat([up(a, y(13.5)), up(c, y(13.5)), up(F(0, 12.0), y(19.6))], [(0, 1, 2)], **copper)
        if 0 < k < 8:
            d = np.subtract(c, a) / np.hypot(*np.subtract(c, a))
            m = np.add(a, c) / 2 + np.asarray(out_of(d)) * 0.02
            arch_ = shapely.box(-0.45, -3.6, 0.45, 0).union(shapely.Point(0, 0).buffer(0.45, quad_segs=3))
            plate(b, arch_, up(m, y(11.4)), (d[0], 0, -d[1]), depth=0.03, **dark)
            plate(b, arch_.buffer(0.18, join_style="mitre").difference(arch_), up(m, y(11.4)), (d[0], 0, -d[1]), depth=0.1, side=trim["color"], **trim)
    low = [F(10.8 * np.cos(t), 11.0 + 9.6 * np.sin(t)) for t in np.linspace(0, np.pi, 13)]
    front(b, low, g - 1.5, y(5.4), **stone)
    lid(b, [*low, F(-10.8, 5.0), F(10.8, 5.0)], y(5.2), [apse], color=(208, 206, 198))
    for sgn in (1, -1):
        side = "e" if sgn > 0 else "w"
        q = ccw([F(sgn * u, v) for u, v in ((6.3, -5.0), (13.6, -5.0), (13.6, 5.0), (6.3, 5.0))])
        front(b, [*q, q[0]], g - 1.5, y(14.4), **stone)
        gable(b, [F(6.0, -5.0), F(13.6, -5.0), F(13.6, 5.0), F(6.0, 5.0)] if sgn > 0 else [F(-13.6, -5.0), F(-6.0, -5.0), F(-6.0, 5.0), F(-13.6, 5.0)], y(14.4), 5.2, over=0.3, thick=0.25, wall=wall, **copper)
        end = Face(F, side, sgn * 13.6)
        for s in (-1.7, 1.7):
            lancet(end, s, 5.2, 1.5, 6.6)
        eye(end, 0.0, 15.6, 0.85)
        for s in (-4.6, 4.6):
            tower_pier(end, s - 0.55, s + 0.55, 0.8, 14.2, 15.8)
        # Aisle under a lean-to roof with four windows, five more in the wall above.
        out, high = Face(F, side, sgn * 10.5), Face(F, side, sgn * 7.2)
        out.wall(b, head + 2, -5.0, g - 1.5, y(7.8), **stone)
        a, c = out.span(head + 2, -5.0, 0.3)
        d, e = high.span(head + 2, -5.0, 0.0)
        b.flat([up(a, y(7.8)), up(c, y(7.8)), up(e, y(10.2)), up(d, y(10.2))], [(0, 1, 2, 3)], **copper)
        for k in range(4):
            lancet(out, -17.7 + 3.6 * k, 2.2, 1.25, 4.0)
            buttress(out, -19.5 + 3.6 * k, 7.6, 0.7, 0.8)
        for k in range(5):
            lancet(high, -18.6 + 3.1 * k, 10.7, 1.05, 1.5, frame=0.16)
        # Corner bay with a round window in its gable, and the side porch under a small green pyramid.
        q = ccw([F(sgn * u, v) for u, v in ((7.0, head), (10.7, head), (10.7, head + 4.2), (7.0, head + 4.2))])
        front(b, [*q, q[0]], g - 1.5, y(13.0), **stone)
        gable(b, [F(sgn * 7.0, head), F(sgn * 10.7, head), F(sgn * 10.7, head + 4.2), F(sgn * 7.0, head + 4.2)][:: sgn], y(13.0), 2.9, over=0.12, thick=0.3, wall=wall, **trim)
        eye(Face(F, side, sgn * 10.7), head + 2.1, 12.6, 0.8)
        tower_pier(Face(F, "s", head), *sorted((sgn * 9.6, sgn * 10.9)), 0.35, 13.6, 14.8)
        q = ccw([F(sgn * u, v) for u, v in ((7.6, head - 1.7), (12.3, head - 1.7), (12.3, head + 3.6), (7.6, head + 3.6))])
        front(b, [*q, q[0]], g - 1.5, y(7.5), **stone)
        sweep(b, q, [(0, -0.3), (0.12, -0.2), (0.12, 0.0), (-0.3, 0.0), (-0.3, -0.5)], y=y(7.6), **trim)
        spire(b, grow(q, -0.4), y(7.2), y(9.9), **copper)
        door = {"color": (74, 60, 50), "mat": WOOD}
        way = Face(F, side, sgn * 12.3)
        way.pier(b, head - 0.5, head + 2.4, g - 1.0, y(4.6), 0.35, **stone)
        b.flat([way.at(head - 0.5, y(4.6), 0.35), way.at(head + 2.4, y(4.6), 0.35), way.at(head + 0.95, y(7.0), 0.35)][:: sgn], [(0, 1, 2)], **stone)
        lancet(Face(F, side, sgn * 12.65), head + 0.95, 0.4, 1.7, 2.3, frame=0.3, out=0.16, fill=door)
        south = Face(F, "s", head - 1.7)
        lancet(south, sgn * 10.0, 0.4, 1.3, 2.2, frame=0.26, out=0.14, fill=door)
        for ds in (-0.4, 0.4):
            lancet(south, sgn * 10.0 + ds, 4.8, 0.5, 1.0, frame=0.12)
    # The front itself: a gable with a round window over two tall lights, between stepped piers.
    s_ = Face(F, "s", head)
    s_.wall(b, -7.0, 7.0, g - 1.5, y(13.6), **stone)
    b.flat([s_.at(-3.5, y(13.6)), s_.at(3.5, y(13.6)), s_.at(3.5, y(17.6)), s_.at(0, y(21.8)), s_.at(-3.5, y(17.6))], [(0, 1, 2, 3, 4)], **stone)
    b.flat([s_.at(-3.5, y(13.6), -0.8), s_.at(3.5, y(13.6), -0.8), s_.at(3.5, y(17.6), -0.8), s_.at(0, y(21.8), -0.8), s_.at(-3.5, y(17.6), -0.8)], [(4, 3, 2, 1, 0)], **stone)
    for s0, h0, s1, h1 in ((-3.5, 17.6, 0, 21.9), (0, 21.9, 3.5, 17.6)):
        b.flat([s_.at(s0, y(h0), 0.2), s_.at(s1, y(h1), 0.2), s_.at(s1, y(h1), -0.9), s_.at(s0, y(h0), -0.9)], [(0, 1, 2, 3)], **trim)
        b.flat([s_.at(s0, y(h0 - 0.45), 0.2), s_.at(s1, y(h1 - 0.45), 0.2), s_.at(s1, y(h1), 0.2), s_.at(s0, y(h0), 0.2)], [(0, 1, 2, 3)], **trim)
    for s in (-1, 1):
        tower_pier(s_, *sorted((s * 3.3, s * 5.3)), 0.95, 18.0, 20.0)
        tower_pier(s_, *sorted((s * 5.3, s * 7.1)), 0.5, 15.8, 17.3)
        lancet(s_, s * 0.75, 7.4, 1.05, 6.6, frame=0.24, out=0.3)
        niche = Face(F, "s", head - 0.95)
        lancet(niche, s * 4.3, 9.6, 0.75, 2.6, frame=0.16, out=0.2, fill={"color": (150, 144, 130), "mat": STONE})
        spire(f, [F(s * 4.3 - 0.65, head - 1.5), F(s * 4.3 + 0.65, head - 1.5), F(s * 4.3 + 0.65, head - 0.95), F(s * 4.3 - 0.65, head - 0.95)], y(13.0), y(15.2), **trim)
        f.box(niche.at(s * 4.3, y(9.2), 0.3), (1.0, 0.7, 0.6), yaw=F.heading, **trim)
        f.box(niche.at(s * 4.3, y(10.5), 0.28), (0.42, 1.8, 0.34), yaw=F.heading, **trim)
    eye(s_, 0.0, 17.6, 0.75)
    s_.pier(b, -0.12, 0.12, y(7.2), y(14.6), 0.5, **trim)
    for k in range(2):
        b.box(s_.at(0, y(22.3 + 0.55 * k), -0.35), (0.8 - 0.35 * k, 0.6, 0.6 - 0.2 * k), yaw=F.heading, **trim)
    b.box(s_.at(0, y(24.2), -0.35), (0.26, 2.2, 0.24), yaw=F.heading, **trim)
    b.box(s_.at(0, y(24.6), -0.35), (1.2, 0.26, 0.24), yaw=F.heading, **trim)
    # Entrance porch, open on three sides under stepped battlements.
    p0 = Face(F, "s", head - 3.2)
    room = [F(-2.9, head - 3.2), F(2.9, head - 3.2), F(2.9, head), F(-2.9, head)]
    door = {"color": (38, 32, 30), "mat": WOOD}
    front(b, [room[3], room[0], room[1], room[2]], g - 1.0, y(5.9), **stone)
    lid(b, room, y(5.6), color=(120, 118, 112))
    lancet(p0, 0.0, 0.7, 2.5, 2.5, frame=0.42, out=0.3, fill=door)
    lancet(Face(F, "e", 2.9), head - 1.6, 0.7, 1.5, 2.4, frame=0.26, out=0.16, fill=door)
    lancet(Face(F, "w", -2.9), head - 1.6, 0.7, 1.5, 2.4, frame=0.26, out=0.16, fill=door)
    for s in (-2.75, 2.75):
        tower_pier(p0, s - 0.5, s + 0.5, 0.75, 4.4, 5.6)
    for s, h in ((-2.5, 6.6), (-1.25, 6.9), (0.0, 7.3), (1.25, 6.9), (2.5, 6.6)):
        p0.pier(b, s - 0.42, s + 0.42, y(5.8), y(h), 0.1, 0.45, **trim)
    for u in (-2.9, 2.9):
        for v in (0.7, 1.9):
            b.box(F.at(u, head - 3.2 + v, y(6.3)), (0.45, 0.8, 0.7), yaw=F.heading, **trim)
    for k in range(4):
        b.prism(shapely.Polygon(ccw(F.rect(-2.0, head - 4.9 + 0.35 * k, 2.0, head - 3.2))), g - 0.4, y(0.17 * (k + 1)), **trim)
    for s in (-2.05, 2.05):
        railing(f, [F.at(s, head - 4.9, y(0.1))[:1] + (-F.at(s, head - 4.9, 0)[2], y(0.1)), F.at(s, head - 3.6, 0)[:1] + (-F.at(s, head - 3.6, 0)[2], y(0.7))], h=0.95, color=(30, 30, 30))
    f.box(p0.at(0, y(4.7), 0.4), (0.22, 0.4, 0.22), color=(255, 214, 158), mat=LAMP, light=0.7, prog=WITH_LAMPS)
    # Tower of smooth stone: paired bell openings, corner buttresses, battlements.
    e = 5.0
    top = F.rect(-e, -e, e, e)
    smooth_ = {"color": (212, 207, 194), "mat": STONE}
    front(b, [*ccw(top), ccw(top)[0]], g - 1.5, y(33.9), **smooth_)
    roof(b, top, y(33.2), parapet=0.7, thick=0.5, wall=smooth_["color"], mat=STONE, color=(74, 78, 84))
    for k, c in (("s", -e), ("e", e), ("n", e), ("w", -e)):
        face = Face(F, k, c)
        for s in (-2.4, -0.95, 0.95, 2.4):
            lancet(face, s, 23.6, 1.0, 5.0, frame=0.18, out=0.12)
        for h in (22.2, 31.4):
            face.ledge(b, -e, e, y(h), y(h + 0.4), 0.2, **trim)
        for s in (-e + 0.62, e - 0.62):
            face.pier(b, s - 0.62, s + 0.62, y(14), y(30.6), 0.6, **smooth_)
            face.pier(b, s - 0.45, s + 0.45, y(30.6), y(34.2), 0.3, **smooth_)
        for j in range(5):
            face.pier(b, -3.5 + 1.55 * j, -2.7 + 1.55 * j, y(33.9), y(34.8), 0.05, 0.5, **trim)
    for s in (-1, 1):
        for t in (-1, 1):
            m = e - 0.45
            spire(b, F.rect(s * m - 0.7, t * m - 0.7, s * m + 0.7, t * m + 0.7), y(34.2), y(35.7), **trim)
    # Chapel of 1887 beside the garden, flat-roofed parish rooms between it and the choir.
    r = [F(27.4, -25.0), F(34.6, -25.0), F(34.6, -4.0), F(27.4, -4.0)]
    front(b, [*r, r[0]], g - 1.5, y(6.4), **stone)
    gable(b, [r[1], r[2], r[3], r[0]], y(6.4), 4.2, over=0.35, thick=0.22, wall=wall, **copper)
    south = Face(F, "s", -25.0)
    for s, h in ((29.9, 1.7), (31.0, 2.2), (32.1, 1.7)):
        lancet(south, s, 4.4, 0.7, h, frame=0.14)
    south.pier(b, 29.7, 32.3, g - 1.0, y(3.4), 1.6, **stone)
    lancet(Face(F, "s", -26.6), 31.0, 0.3, 1.4, 1.6, frame=0.24, fill={"color": (110, 44, 38), "mat": WOOD})
    for k in range(5):
        for ds in (-0.75, 0.0, 0.75):
            lancet(Face(F, "w", 27.4), -22.6 + 3.9 * k + ds, 2.2, 0.5, 2.0, frame=0.1)
            lancet(Face(F, "e", 34.6), -22.6 + 3.9 * k + ds, 2.2, 0.5, 2.0, frame=0.1)
    hall = b.glazing(bay=3.4, storey=4.0, w=1.8, h=2.2, recess=0.2, mull=(0.9, 1.1), bar=0.06, frame=(214, 212, 204), glass=(40, 46, 52), mirror=0.15, blinds=0.4, use=CIVIC, seed=0.36)
    for ring, h in ((S.local([(2137, 202), (2147, 198.5), (2151, 191), (2148, 184.5), (2138, 188)]), 8.4), (S.local([(2128, 206), (2143, 204.5), (2147, 198.5), (2137, 202), (2134, 190), (2129, 199)]), 5.2)):
        q = ccw(ring)
        front(b, [*q, q[0]], g - 1.5, y(h - 0.5), part=hall, rows=2 if h > 6 else 1, **stone)
        front(b, [*q, q[0]], y(h - 0.5), y(h), **stone)
        roof(b, q, y(h - 0.5), parapet=0.5, wall=stone["color"], mat=STONE)
    # Diocesan House of 1902: smooth stone, a stepped gable to the street, steep slates.
    slate = {"color": (112, 114, 122), "mat": CORRUGATED}
    r = [F(-31.4, -19.6), F(-19.2, -19.6), F(-19.2, -2.6), F(-31.4, -2.6)]
    sash = b.glazing(bay=3.0, storey=3.9, w=1.5, h=2.1, recess=0.18, mull=(0, 1.05), bar=0.06, frame=(120, 90, 72), glass=(40, 46, 52), mirror=0.15, blinds=0.4, use=OFFICE, seed=0.41)
    front(b, [*r, r[0]], g - 1.5, y(1.0), **smooth_)
    front(b, [*r, r[0]], y(1.0), y(8.8), part=sash, rows=2, **smooth_)
    gable(b, [r[1], r[2], r[3], r[0]], y(8.8), 4.6, over=0.3, thick=0.2, wall=(smooth_["color"], STONE), **slate)
    hs = Face(F, "s", -19.6)
    for k in range(5):  # stepped gable
        w = 5.6 - 1.15 * k
        hs.pier(b, -28.6 - w / 2 * 0.9, -28.6 + w / 2 * 0.9, y(8.6 + 0.9 * k), y(9.6 + 0.95 * k), 0.3, 0.4, **trim)
    hs.pier(b, -31.4, -25.8, y(0), y(8.8), 0.3, part=0, **smooth_)
    for h0 in (1.8, 5.7):
        for s in (-29.8, -27.4):
            pane2(b, Face(F, "s", -19.9, smooth_), s, y(h0), 1.5, 2.1, sash)
    b.prism(shapely.Polygon(ccw(F.rect(-25.4, -22.6, -20.0, -19.6))), g - 1.0, y(4.4), **smooth_)
    lancet(Face(F, "s", -22.6), -22.7, 0.4, 2.6, 1.6, frame=0.22, fill=door)
    for s in (-28.4, -21.4):
        b.box(F.at(s, -9.0, y(13.4)), (1.0, 3.6, 1.6), yaw=F.heading, color=(150, 84, 66), mat=BRICK)
    for m, k in zip((b, f), old):
        century_old(m, k, stone["color"])
    S.place("mb-marys", "St. Mary’s Episcopal Cathedral", "Begun in 1898 and finished in 1926, in white stone under green roofs. The sisters and priests who stayed to nurse the city in 1878 are remembered here as the Martyrs of Memphis.", F.rect(-13.6, -27, 13.6, 20), g, y(35), also=(F.rect(27.4, -26.6, 34.6, -4), r, S.local([(2129, 206), (2143, 204.5), (2151, 192), (2148, 184), (2134, 189)])))


def jefferson(S):
    """Jefferson Square: thirteen floors behind close white fins, blank ends."""
    F = S.frame(2184.8, -148.1, -18.6)
    g = level(83.5)
    b, f = S.on(g)
    y = lambda k: g + k
    pale = (208, 205, 200)
    q = F.rect(-31.2, -8.25, 31.2, 8.25)
    win = b.glazing(bay=1.95, storey=2.64, w=1.3, h=1.4, recess=0.35, mull=(0.65, 0), bar=0.04, frame=(150, 148, 144), glass=(38, 42, 46), mirror=0.12, blinds=0.5, use=FLATS, seed=0.38)
    for i, (a, c) in enumerate(zip(q, np.roll(q, -1, 0))):
        front(b, [a, c], g - 1.5, y(0.6), color=pale, mat=CONCRETE)
        front(b, [a, c], y(0.6), y(34.9), part=win if i in (0, 2) else 0, rows=13, color=(150, 142, 132) if i in (0, 2) else pale, mat=CONCRETE)
        front(b, [a, c], y(34.9), y(35.7), color=pale, mat=CONCRETE)
    roof(b, q, y(34.9), parapet=0.8, wall=pale, color=(226, 226, 222))
    for side, line in (("n", 8.25), ("s", -8.25)):
        face = Face(F, side, line)
        for k in range(33):
            s = -31.2 + 1.95 * k
            face.pier(b, max(s - 0.09, -31.2), min(s + 0.09, 31.2), y(3.2), y(35.4), 0.55, color=(226, 225, 220), mat=CONCRETE)
        for k in range(1, 13):
            face.ledge(f, -31.2, 31.2, y(0.6 + 2.64 * k - 0.16), y(0.6 + 2.64 * k + 0.1), 0.2, color=(200, 197, 191), mat=CONCRETE)
    pent = F.rect(-3.6, -7.0, 5.6, -0.4)
    front(b, [*pent, pent[0]], y(34.9), y(40.8), color=pale, mat=CONCRETE)
    lid(b, pent, y(40.8), color=(214, 213, 208))
    equipment(f, q, y(34.9), seed=51, density=0.6, keep=[pent], big=False)
    b.prism(shapely.Polygon(ccw(F.rect(-6.0, 8.0, 6.0, 14.0))), y(3.2), y(3.7), bottom=True, color=(220, 218, 212), mat=CONCRETE)
    S.place("mb-jefferson", "Jefferson Square Apartments", "Thirteen floors of apartments behind white concrete fins.", q, g, y(41))


def blair(S):
    """Blair Tower: eleven floors with blue-grey bands; the top one steps back behind a terrace with a swimming pool."""
    F = S.frame(2410.1, -9.4, -7.2)
    g = level(82.3)
    b, f = S.on(g)
    y = lambda k: g + k
    white, blue = {"color": (218, 220, 217), "mat": CONCRETE}, {"color": (150, 164, 176), "mat": CONCRETE}
    u, v = 41.1, 8.5
    win = b.glazing(bay=4.55, storey=2.95, w=4.4, h=1.55, lift=0.15, recess=0.3, mull=(1.11, 0), bar=0.05, frame=(196, 200, 202), glass=(52, 68, 80), mirror=0.3, blinds=0.5, use=FLATS, seed=0.39)
    low = F.rect(-u, -v, u, v)
    high = [F(*p) for p in ((-u, -v), (-18.4, -v), (-18.4, -3.6), (4.6, -3.6), (4.6, -v), (u, -v), (u, v), (-u, v))]
    for ring, y0, y1, rows in ((low, 3.3, 29.85, 9), (high, 29.85, 32.8, 1)):
        q = ccw(ring)
        for a, c in zip(q, np.roll(q, -1, 0)):
            d = np.subtract(c, a)
            long_ = abs(np.dot(d, F.u)) > abs(np.dot(d, F.v))
            front(b, [a, c], y(y0), y(y1), part=win if long_ else 0, rows=rows, **(blue if long_ else white))
    q = ccw(low)
    front(b, [*q, q[0]], g - 1.5, y(0.4), **white)
    front(b, [*q, q[0]], y(0.4), y(3.3), part=win, rows=1, **white)
    roof(b, high, y(32.8), parapet=0.9, wall=white["color"], color=(168, 158, 156))
    front(b, [*ccw(high), ccw(high)[0]], y(32.8), y(33.7), **white)
    # Terrace on the tenth floor's roof, with the pool.
    deck, pool = F.rect(-18.4, -v, 4.6, -3.6), F.rect(-12.6, -7.6, -1.8, -4.6)
    lid(b, deck, y(29.9), holes=[pool], color=(190, 184, 176))
    lid(b, pool, y(29.72), color=(96, 190, 214), mat=POOL)
    front(b, [*ccw(pool)[::-1], ccw(pool)[-1]], y(29.6), y(29.9), color=(226, 230, 230), mat=PAINT)
    railing(f, [(*F(*p), y(29.9)) for p in ((-18.4, -v + 0.1), (4.6, -v + 0.1))], h=1.1, color=(226, 228, 228))
    for k in range(6):  # sunbeds
        f.box(F.at(-13.6 + 2.2 * k, -4.1, y(30.1)), (0.7, 0.12, 1.7), yaw=F.heading, color=(236, 238, 238), mat=PAINT)
    # Balconies in five stacks on the north side, thin slabs on the south.
    north, south = Face(F, "n", v), Face(F, "s", -v)
    for s0, s1 in ((-37, -24), (-18, -12), (-6, 6), (11, 18), (22, 36)):
        for k in range(1, 10):
            north.ledge(b, s0, s1, y(0.4 + 2.95 * k), y(0.6 + 2.95 * k), 2.6, **white)
            railing(f, [(*north.plan(s0, 0), y(0.6 + 2.95 * k)), (*north.plan(s0, 2.5), y(0.6 + 2.95 * k)), (*north.plan(s1, 2.5), y(0.6 + 2.95 * k)), (*north.plan(s1, 0), y(0.6 + 2.95 * k))], h=1.0, kind="rails", color=(214, 218, 220))
        for s in (s0, (s0 + s1) / 2, s1):
            north.pier(b, s - 0.1, s + 0.1, y(0), y(27.2), 2.6, 0.0, **white)
    for k in range(1, 11):
        south.ledge(b, -u, u, y(0.4 + 2.95 * k), y(0.62 + 2.95 * k), 0.8, rear=k == 10, **white)  # the last one edges the terrace
    for k in range(19):
        s = -u + 4.567 * k
        south.pier(b, max(s - 0.12, -u), min(s + 0.12, u), y(0), y(29.8), 0.8, **white)
    end = Face(F, "e", u)
    for k in range(5):
        end.pier(b, -7.9 + 3.72 * k, -6.9 + 3.72 * k, y(0), y(33.0), 0.3, **white)
    core = F.rect(-2.0, 0.0, 6.4, 4.4)
    front(b, [*core, core[0]], y(32.8), y(37.0), color=(200, 196, 190), mat=CONCRETE)
    lid(b, core, y(37.0), color=(214, 212, 206))
    equipment(f, F.rect(-38, -7, -22, 7), y(32.8), seed=52, density=0.8, big=False)
    S.place("mb-blair", "Blair Tower", "Eleven floors of apartments, with a swimming pool on a terrace at the top.", low, g, y(37))


def slab(S, id, name, detail, center, turn, size, ground, h, floors, wall, glass, frame, bay, ratio, use, top=0.0, mat=CONCRETE, seed=0.4, ends=False):
    """A plain block of flats or offices from one line of measurements."""
    F = S.frame(*center, turn)
    g = level(ground)
    b, f = S.on(g)
    y = lambda k: g + k
    w, d = size[0] / 2, size[1] / 2
    q = F.rect(-w, -d, w, d)
    storey = (h - 1.4) / floors
    win = b.glazing(bay=bay, storey=storey, w=bay * ratio[0], h=storey * ratio[1], recess=0.25, mull=(bay * ratio[0] / 2, 0), bar=0.05, frame=frame, glass=glass, mirror=0.2, blinds=0.5, use=use, seed=seed)
    for i, (a, c) in enumerate(zip(q, np.roll(q, -1, 0))):
        front(b, [a, c], g - 1.5, y(1.0), color=wall, mat=mat)
        front(b, [a, c], y(1.0), y(h - 0.4), part=win if ends or i in (0, 2) else 0, rows=floors, color=wall, mat=mat)
        front(b, [a, c], y(h - 0.4), y(h + 0.8), color=wall, mat=mat)
    roof(b, q, y(h), parapet=0.8, wall=wall, color=(222, 222, 218), mat=mat)
    keep = []
    if top:
        p = F.rect(-w * 0.3, -d * 0.5, w * 0.3, d * 0.5)
        front(b, [*p, p[0]], y(h), y(h + top), color=wall, mat=mat)
        lid(b, p, y(h + top), color=(210, 210, 206))
        keep = [p]
    equipment(f, q, y(h), seed=int(center[0]) % 89, density=0.5, keep=keep, big=False)
    S.place(id, name, detail, q, g, y(h + top))


def build(S):
    le_bonheur(S)
    institute(S)
    cathedral(S)
    jefferson(S)
    blair(S)
    # Position, axis, length and depth, ground, height, storeys from the 2017 survey; colours from the June 2025 photograph.
    slab(S, "mb-borda", "Paul Borda Tower", "Thirteen floors of apartments, standing alone between downtown and the medical center.", (1699.0, -236.4), 71.5, (59.0, 19.0), 75.9, 35.8, 13, (190, 174, 158), (52, 58, 64), (214, 214, 210), 3.0, (0.72, 0.55), FLATS, top=3.0, seed=0.72)
    slab(S, "mb-edison", "The Edison Apartments", "Nine floors of apartments along Jefferson Avenue, beside a one-story parking deck.", (1618.3, -114.6), -18.4, (74.0, 17.0), 74.8, 23.9, 9, (178, 184, 190), (46, 54, 62), (216, 218, 218), 3.4, (0.6, 0.5), FLATS, seed=0.74)
    slab(S, "mb-adams750", "750 Adams Avenue", "Eleven floors of apartments across the street from Jefferson Square.", (2206.4, -84.6), -18.6, (44.0, 17.0), 83.0, 30.2, 11, (196, 206, 212), (50, 62, 72), (222, 224, 224), 3.2, (0.62, 0.5), FLATS, top=2.4, seed=0.76)
    slab(S, "mb-jefferson600", "600 Jefferson Avenue", "Offices behind pale concrete bands and dark ribbon windows.", (1761.8, -17.4), -18.4, (60.0, 26.5), 75.3, 17.5, 4, (202, 202, 199), (34, 38, 42), (90, 92, 94), 5.0, (0.98, 0.42), OFFICE, top=4.4, seed=0.78, ends=True)
