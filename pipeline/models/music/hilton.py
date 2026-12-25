"""Hilton Memphis, a cylinder of mirror glass standing in its own lake beside a flat lift tower.

Circle, tower, the fan roof with its rising steps and the lake from the lidar of 2017, the June 2025 imagery and
OpenStreetMap; windows, colours and sign from photographs of the north side. The south side is taken to look the same.
"""
from .kit import *  # noqa: F403

Z = lambda navd: navd - NAVD
LAKE, YARD = Z(91.45), Z(92.6)
ROOF = Z(102.7)
CREAM = dict(color=(174, 163, 138), mat=CONCRETE)
BUFF = dict(color=(152, 134, 113), mat=BRICK)
WHITE = dict(color=(206, 202, 194), mat=MATTE)
FRAME = dict(color=(20, 24, 26), mat=PAINT)
MIRRORED = dict(frame=(22, 26, 28), glass=(112, 140, 150), mirror=0.86, blinds=0.0, use=HOTEL, level=0.0095, cool=0.1)
C = (17479.24, -4391.28)  # a circle through the points along its roof edge
SHORE = [(17455.4, -4398.0), (17456.7, -4415.1), (17458.2, -4443.7), (17475.4, -4442.2), (17488.0, -4433.8), (17502.0, -4422.8), (17512.1, -4406.9), (17515.4, -4398.1), (17515.8, -4387.1), (17512.8, -4377.3), (17509.1, -4372.0),
         (17504.1, -4364.9), (17500.9, -4359.2), (17496.5, -4354.5), (17493.7, -4351.7), (17489.8, -4349.9), (17477.9, -4348.6), (17475.7, -4349.7), (17474.5, -4352.0), (17473.5, -4356.8), (17473.4, -4362.3), (17471.5, -4370.5), (17462.0, -4376.0), (17456.0, -4385.0)]
# The fan: angle in degrees from which a sector starts, and its height above 92 m; and the grey roofs round the big hall.
FAN = [(2, 18.0), (18, 16.35), (32, 14.7), (47, 13.1), (63, 11.5), (79, 9.8)]


def cylinder(S, F):
    b, d = S.on(LAKE)
    N, R, TOP, FLOORS = 60, 15.57, Z(164.5), 27
    foot = LAKE + 0.9
    storey = (TOP - foot) / FLOORS
    w = 2 * R * np.sin(np.pi / N)
    ring = np.array([F(R * np.cos(a), R * np.sin(a)) for a in (np.arange(N) + 0.5) * 2 * np.pi / N])
    part = b.glazing(bay=w, storey=storey, w=w - 0.02, h=storey - 0.02, recess=0.02, bar=0.05, **MIRRORED)
    for i, (p, q) in enumerate(zip(ring, np.roll(ring, -1, 0))):
        middle = (i + 1) * 360 / N
        if 171 < middle < 201:
            continue  # where the lift tower stands close by
        b.wall((p[0], -p[1]), (q[0], -q[1]), foot, TOP, part=part, cols=1, rows=FLOORS, **FRAME)
        b.uv[-1] = b.uv[-1] + np.multiply((i, 0), b.presets[part - 1][:2])
    dark = [k for k in range(N) if 171 < (k + 1) * 360 / N < 201]
    walls(b, ring, foot, TOP, skip=[k for k in range(N) if k not in dark], color=(26, 28, 30), mat=PAINT)
    turned(b, F(0, 0), [(R - 0.5, LAKE - 1.5), (R - 0.5, foot), (R + 0.02, foot)], 40, color=(70, 68, 64), mat=CONCRETE)
    turned(b, F(0, 0), [(R + 0.03, TOP - 0.12), (R + 0.03, TOP + 0.12), (R - 0.5, TOP + 0.12)], N, soft=False, color=(60, 62, 62), mat=METAL)
    turned(b, F(0, 0), [(R - 0.5, Z(162.0)), (R - 0.5, TOP + 0.12)], 40, inside=True, color=(188, 186, 180))
    lid(b, arc(F(0, 0), R - 0.5, 0, 360, 40)[:-1], Z(162.0), **WHITE)
    # Plant room, turned out of line, with its open grid and what stands on it.
    G = S.frame(17478.85, -4391.45, 26.3)
    room = G.rect(-8.6, -7.75, 8.6, 7.75)
    walls(b, room, Z(162.0), Z(166.0), color=(128, 122, 112), mat=CORRUGATED)
    lid(b, room, Z(165.6), color=(72, 70, 66), mat=MATTE)
    for k in np.linspace(-7.75, 7.75, 8):
        b.beam(G.at(-8.6, k, Z(165.85)), G.at(8.6, k, Z(165.85)), 0.25, 0.3, color=(110, 106, 98), mat=METAL)
    for u, v, w_, l, h in ((-2.6, 0.9, 1.3, 2.6, 3.8), (-2.0, -2.1, 2.8, 1.8, 2.6), (-5.2, -4.1, 1.3, 1.2, 1.9), (-3.7, -5.7, 1.0, 1.4, 1.7), (3.4, 3.6, 3.2, 2.2, 0.8)):
        prism(b, G.rect(u - w_ / 2, v - l / 2, u + w_ / 2, v + l / 2), Z(165.6), Z(165.6 + h), color=(150, 150, 146), mat=METAL)
    for u, v, h in ((-6, 6, 4.4), (-4.6, 6.6, 4.2), (6.5, -6, 3.0)):
        d.tube([G.at(u, v, Z(165.6)), G.at(u, v, Z(165.6 + h))], 0.12, sides=6, color=(200, 200, 196), mat=PAINT)


def shaft(S, F):
    """The lift tower: mirror glass on its narrow faces, a column of small windows on the west, a heavy block on top."""
    b, d = S.on(LAKE)
    X0, X1, Y0, Y1 = -24.04, -16.59, -6.37, 2.53
    ring = F.rect(X0, Y0, X1, Y1)
    foot, neck, top = LAKE + 0.4, Z(159.6), Z(166.0)
    rows = 25
    south, east, north, west = S.faces(ring, 0.0)
    for f in (north, south):
        a, c = 0.62, f.L - 0.5
        f.cut(shapely.box(0, foot - 2, f.L, neck), [shapely.box(a, foot + 1.0, c, neck - 0.05)], 0.3, reveal=dict(color=(30, 32, 34), mat=PAINT), **CREAM)
        # Every storey: two wide panes and two narrow ones between them.
        step, at = (neck - foot - 1.05) / rows, np.array([0.0, 0.36, 0.50, 0.64, 1.0]) * (c - a) + a
        f.win(a, c, foot + 1.0, neck - 0.05, rows, 1, dict(w=c - a, h=step, recess=0.0, bar=0.09) | MIRRORED, out=-0.28, color=(26, 28, 30), mat=PAINT)
        f.blocks([(a, c, foot + 1.0 + step * k - 0.06, foot + 1.0 + step * k + 0.06) for k in range(1, rows)], -0.2, -0.28, faces="ftb", **FRAME)
        f.blocks([(x - 0.035, x + 0.035, foot + 1.0, neck - 0.05) for x in at[1:-1]], -0.22, -0.28, faces="flr", **FRAME)
    h = (neck - foot - 1.0) / rows
    windows = [shapely.box(west.L * 0.40, foot + 1.0 + k * h + 0.55, west.L * 0.40 + 1.25, foot + 1.0 + k * h + 2.35) for k in range(rows)]
    west.cut(shapely.box(0, foot - 2, west.L, neck), windows, 0.28, reveal=dict(color=(120, 110, 90)), **CREAM)
    west.win(west.L * 0.40, west.L * 0.40 + 1.25, foot + 1.0, foot + 1.0 + rows * h, rows, 1, dict(w=1.25, h=1.8, lift=0.55, recess=0.0, mull=(0.62, 0), bar=0.05, frame=(40, 42, 44), glass=(46, 54, 58), mirror=0.2, use=HOTEL, level=0.012, blinds=0.1), out=-0.26, color=(70, 66, 58))
    walls(b, ring, foot - 2, neck, skip=[0, 2, 3], **CREAM)
    head = grow(ring, 0.35)
    walls(b, head, neck, top, **CREAM)
    under(b, head, neck, **CREAM)
    deck(b, head, top - 0.15, top, 0.3, dict(color=(190, 186, 176), mat=MATTE), CREAM)
    for f in S.faces(head, 0.0)[0::2]:
        f.text("Hilton", f.L / 2, neck + 2.1, 3.2, 0.12, "bevan", wide=f.L * 0.93, color=(74, 78, 84), mat=PAINT, light=0.09, prog=WITH_LAMPS, depth=0.18, side=(48, 50, 54), curve=2)
    # Dark slot between tower and cylinder with the landings' windows.
    slot = F.rect(X1 - 0.02, -5.0, -14.2, 1.2)
    walls(b, slot, foot, Z(164.4), skip=[1, 3], color=(26, 28, 30), mat=PAINT)
    for f in S.faces(slot, 0.0)[0::2]:
        f.win(0.25, f.L - 0.25, foot + 1.0, Z(164.0), 27, 2, dict(w=0.9, h=1.5, lift=0.6, recess=0.0, bar=0.0, frame=(30, 30, 32), glass=(40, 46, 50), mirror=0.25, blinds=0.75, use=HOTEL, level=0.012), out=0.02, color=(26, 28, 30), mat=PAINT)
    lid(b, F.rect(X1 - 0.4, -5.6, -13.4, 1.8), Z(165.0), **WHITE)
    walls(b, F.rect(X1 - 0.4, -5.6, -13.4, 1.8), Z(164.4), Z(165.0), color=(60, 62, 62), mat=METAL)
    under(b, F.rect(X1 - 0.4, -5.6, -13.4, 1.8), Z(164.4), color=(60, 60, 60))


def hall(S):
    """Low buildings west of the lake. Plans in metres from (17470, -4400)."""
    b, d = S.on(YARD)
    T = S.frame(17470.0, -4400.0)
    low = Z(90.5)
    big = [T(-81.5, -73), T(-47, -73.5), T(-47, -50.5), T(-11.5, -49), T(-15.4, 11.5), T(-57.5, 11.5), T(-57.5, -10), T(-81.5, -12)]
    walls(b, big, low, ROOF + 0.5, **BUFF)
    pit, sky = [T(-42.5, -49.2), T(-25, -49.2), T(-25, -37.5), T(-42.5, -37.5)], [T(-46.5, 0.4), T(-34, 0.4), T(-34, 10.4), T(-46.5, 10.4)]
    deck(b, big, ROOF, ROOF + 0.5, 0.35, WHITE, dict(color=(176, 156, 128)), holes=[pit, sky])
    for hole, y, look in ((pit, Z(97.4), dict(color=(70, 68, 64))), (sky, Z(97.4), dict(color=(40, 50, 54), mat=GLASS))):
        lid(b, hole, y, **look)
        walls(b, ccw(hole)[::-1], y, ROOF, color=(140, 130, 112))
        turn = ccw(hole)
        quads(b, [[up(q, y), up(p, y), up(p, ROOF), up(q, ROOF)] for p, q in zip(turn, np.roll(turn, -1, 0))], color=(140, 130, 112), ao=0.7)
    for v in np.linspace(1.4, 9.4, 7):
        b.beam(up(T(-46.5, v), ROOF - 0.2), up(T(-34, v), ROOF - 0.2), 0.3, 0.5, color=(70, 66, 60), mat=METAL)
    for x in (-40.0, -34.0, -29.0):
        prism(b, T.rect(x - 2, -46.5, x + 2, -40.5), Z(97.4), Z(101.4), color=(150, 148, 142), mat=METAL)
    # Grey metal roofs that step down round the south and west sides.
    grey = dict(color=(112, 118, 118), mat=CORRUGATED)
    for r, y in (((-46.8, -73.5, -22.0, -50.5), 98.2), ((-85.5, -82.0, -47.0, -73.0), 97.1), ((-85.5, -73.0, -81.5, -43.0), 97.1)):
        prism(b, T.rect(*r), low, Z(y), **BUFF)
        lid(b, T.rect(r[0] - 0.3, r[1] - 0.3, r[2] + 0.3, r[3]), Z(y) + 0.03, **grey)
    prism(b, T.rect(-15.6, -20.5, -12.0, 5.0), low, Z(101.0), **BUFF)
    prism(b, T.rect(-20.0, 5.0, -14.6, 11.2), low, Z(103.8), **BUFF)
    # Glazed pavilion by the pool.
    pav = T.rect(-21.4, 12.0, -9.0, 24.8)
    for f in S.faces(pav, YARD):
        f.pane(0, f.L, -1.5, 6.2, 0, (6, 3), bar=0.09, color=(60, 60, 60), frame=(40, 42, 44), glass=(70, 84, 88), mirror=0.4, use=HOTEL, shop=True, level=0.012, blinds=0.1)
    prism(b, grow(pav, 0.7), YARD + 6.2, Z(99.3), color=(96, 98, 98), mat=METAL)
    # The fan: six sectors, each a step lower than the one before, round a small round tower.
    c, r = (-63.8, 9.3), 36.0
    for (a0, h), (a1, lower) in zip(FAN, FAN[1:] + [(98, 0.0)]):
        n = 4
        rim = arc(c, r, a0, a1, n)
        q = [T(*p) for p in [c, *rim]]
        y = Z(92 + h)
        lid(b, q, y, **WHITE)
        outer = [T(*p) for p in rim]
        quads(b, [[up(p, low), up(k, low), up(k, y), up(p, y)] for p, k in zip(outer, outer[1:])], **BUFF)
        run(b, [tuple(p) for p in outer], [(0, y - 0.35), (0.12, y - 0.35), (0.12, y + 0.12), (0, y + 0.12)], 0.0, color=(190, 184, 172))
        # Clerestory in the riser towards the next sector; the last one is a plain wall.
        f = S.face(T(*rim[-1]), T(*c), Z(92 + lower) if lower else low)
        f.wall(0, f.L, 0, y - f.base, **(dict(color=(52, 50, 48), mat=PAINT) if lower else BUFF))
        if lower:
            f.blocks([(0, f.L, y - f.base - 0.3, y - f.base)], 0.12, 0.0, faces="fbt", color=(150, 140, 120))
    south = S.face(T(*c), T(*arc(c, r, FAN[0][0], 90, 1)[0]), low)
    south.wall(0, south.L, 0, Z(92 + 18) - low, **BUFF)
    turned(b, T(*c), [(3.2, low), (3.2, Z(111.0)), (2.9, Z(111.0)), (0, Z(110.8))], 20, **CREAM)
    # Barrel roof over the drive and its supports.
    V = S.frame(17470.0 - 72.5, -4400.0 + 33.5, 90)
    vault(b, V, -10.2, 10.2, 6.2, Z(103.9), Z(103.9), 2.2, 8, (False, False), 0.0, color=(206, 204, 198), mat=PAINT)
    for u in np.linspace(-9.6, 9.6, 5):
        for v in (-5.9, 5.9):
            g = S.ground(V(u, v))
            b.beam(V.at(u, v, g - 0.5), V.at(u, v, Z(104.0)), 0.5, 0.5, up=(1, 0, 0), **CREAM)
    for v in (-6.2, 6.2):
        b.beam(V.at(-10.2, v, Z(103.7)), V.at(10.2, v, Z(103.7)), 0.4, 0.7, **CREAM)
    S.clear([T(-86, -82.5), T(-46.5, -82.5), T(-46.5, -74), T(-20, -73), T(-10.5, -49), T(-8, 12), T(-8, 26), T(-27, 26), T(-38, 38), T(-60, 46), T(-80, 46), T(-80, 22), T(-66, 20), T(-60, -8), T(-83, -9), T(-86, -42)], 0.3)


def water(S, F):
    b, d = S.on(LAKE)
    shore = shapely.Polygon(S.local(SHORE)).buffer(1.2).buffer(-0.4)
    island = shapely.Point(S.local([(17481.5, -4359.3)])[0]).buffer(6.0, quad_segs=5)
    lid(b, shore.difference(island), LAKE, color=(14, 74, 80), mat=POOL)
    ring = np.asarray(shapely.geometry.polygon.orient(shore).exterior.coords)[:-1]
    run(b, ring, [(0.0, -0.7), (0.0, 0.42), (0.7, 0.42), (0.9, -0.6)][::1], LAKE, True, color=(134, 128, 114), mat=CONCRETE)
    quads(b, [[up(q, LAKE - 0.3), up(p, LAKE - 0.3), up(p, LAKE + 0.42), up(q, LAKE + 0.42)] for p, q in zip(ring, np.roll(ring, -1, 0))], color=(110, 106, 96), mat=CONCRETE, ao=0.8)
    lid(b, island, LAKE + 0.45, color=(150, 126, 98), mat=CONCRETE)
    e = np.asarray(shapely.geometry.polygon.orient(island).exterior.coords)
    quads(b, [[up(p, LAKE - 0.3), up(q, LAKE - 0.3), up(q, LAKE + 0.45), up(p, LAKE + 0.45)] for p, q in zip(e, e[1:])], color=(120, 112, 98), mat=CONCRETE)
    c = S.local([(17481.5, -4359.3)])[0]
    for k in range(8):
        a = np.radians(45 * k + 22)
        post(d, (c[0] + 2.4 * np.cos(a), c[1] + 2.4 * np.sin(a)), LAKE + 0.4, LAKE + 3.0, 0.08, 6, color=(210, 208, 200), mat=PAINT)
    turned(b, c, [(3.0, LAKE + 2.95), (3.0, LAKE + 3.1), (0.0, LAKE + 4.7)], 8, soft=False, color=(86, 84, 80), mat=WOOD)
    # Pool terrace.
    T = S.frame(17470.0, -4400.0)
    carpet(b, T.rect(-28.0, 26.5, -3.5, 50.0), S.origin, 0.2, 6, color=(168, 158, 142), mat=CONCRETE, skirt=0.4)
    g = S.ground(T(-14.5, 39)) + 0.24
    lid(b, T.rect(-19.0, 31.2, -9.8, 47.4), g, color=(190, 188, 180), mat=CONCRETE)
    lid(b, T.rect(-18.6, 31.6, -10.2, 47.0), g + 0.02, color=(70, 160, 176), mat=POOL)


def build(S):
    F = S.frame(*C)
    cylinder(S, F)
    shaft(S, F)
    hall(S)
    water(S, F)
    S.place("hilton-memphis", "Hilton Memphis", "Mirror glass cylinder of 27 floors by Francis Mah, opened in September 1975 as the Hyatt Regency. It stands in its own small lake beside the interstate.",
            [F(-24.6, -7), F(-14, -8), F(-8, -13.8), F(0, -16), F(8, -13.8), F(13.8, -8), F(16, 0), F(13.8, 8), F(8, 13.8), F(0, 16), F(-8, 13.8), F(-14, 8), F(-24.6, 3.2)], LAKE, Z(166.0))
