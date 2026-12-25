"""AutoZone's head office on Front Street and its garage: a white block to the street, a blue glass bow to the river, and
between them the glass link over the ramp and the two terraces that step down to Wagner Place.

Plan, roofs, terraces and ramp: 2017 lidar. Storeys, bays and the screens of the garage: worked out from the architects'
photographs with the lidar as ruler, and for the garage's Front Street wall from the leaning aerial picture of 2025. The
fronts to Gayoso Avenue and to the south of the garage beyond its first bays repeat what is seen next to them."""
from cars import rows as standing
from kit import *
from offices import BLUE, INK, WHITE, sheer

SKIN = {"color": WHITE, "mat": CONCRETE}
DARK = {"color": (58, 63, 70), "mat": PAINT}
FLOOR, STOREY = 0.97, 4.17  # level of the entrance floor and height of a storey, the same in every part of the house
ROOF, RIM = 27.0, 28.3
TOP = FLOOR + 6 * STOREY
SASH = dict(bar=0.045, frame=INK, glass=BLUE, mirror=0.4, blinds=0.12, level=0.02)
WINDOW = dict(belt=1.07, sill=0.822)  # glass from 0.9 m above the floor to the ceiling


def windows(f, at, floors, first=0, depth=0.35, panes=1.2, seed=0.2, **kw):
    """Storeys of windows at = [(middle, width)...], each in panes about as wide as given with a transom above and below."""
    y = FLOOR + first * STOREY
    return f.bays(y, y + floors * STOREY, at, floors, WINDOW["belt"], depth, sill=WINDOW["sill"], win=SASH | dict(mull=(panes, 1.04), seed=seed), **(SKIN | kw))


def street_block(S):
    """Six floors on Front Street with square notches at both corners and a colonnade under the lower two."""
    b, d = S.b, S.d
    f = S.face((2.8, -1), (36.3, -1))
    windows(f, [(1.85, 2.2), *[(5.75 + 4.57 * k, 3.65) for k in range(6)], (31.8, 1.1)], 6)
    f.plane(-1.5, FLOOR, **SKIN).plane(TOP, RIM, **SKIN)
    for a, c, s, w, front in (((36.3, -1), (36.3, 2.3), 1.75, 1.0, False), ((36.3, 2.3), (39.6, 2.3), 1.2, 1.05, True), ((39.6, 31.4), (36.3, 31.4), 2.1, 1.05, True), ((36.3, 31.4), (36.3, 34), 1.2, 1.0, False)):
        f = S.face(a, c)
        windows(f, [(s, w)], 6, panes=1.0, seed=0.24)
        f.plane(-1.5, FLOOR, **SKIN).plane(TOP, RIM, **SKIN)
        if front:
            cornices(f)
    f = S.face((39.6, 2.3), (39.6, 31.4))
    at = [(0.65 + 3.09 * (k + 0.5), 2.34) for k in range(9)]
    windows(f, at, 4, 2, panes=1.17, seed=0.28)
    f.plane(TOP, RIM, **SKIN)
    # The colonnade: piers over two floors, the glass more than a metre behind them
    f.cut([box(s - w / 2, y0, s + w / 2, y1) for s, w in at for y0, y1 in ((0.95, 5.05), (6.2, 9.08))], -1.5, FLOOR + 2 * STOREY, depth=1.25, reveal={"ao": 0.75}, **SKIN)
    for y0, y1 in ((0.9, 5.1), (6.1, 9.1)):
        sheer(f, y0, y1, 1.55, y1 - y0, out=-1.25, mirror=0.2, seed=0.31, cell=(0, int(y0)))
    cornices(f)
    f = S.face((36.3, 34), (-25, 34))
    n = 13
    row = [(f.n / n * (k + 0.5), 3.65) for k in range(n)]
    windows(f, row, 6, seed=0.33)
    f.plane(TOP, RIM, **SKIN)
    # Gayoso Avenue falls towards the river, and a floor below the entrance comes to light
    windows(f, row[5:], 1, -1, seed=0.35, s0=row[5][0] - f.n / n / 2)
    f.plane(-2.5, FLOOR, 0, row[5][0] - f.n / n / 2, **SKIN).plane(-10, FLOOR - STOREY, **SKIN)
    f = S.face((-25, 34), (-25, 30.5))
    windows(f, [(1.75, 1.6)], 8, -2, seed=0.36)
    f.plane(TOP, RIM, **SKIN).plane(-11, FLOOR - 2 * STOREY, **SKIN)
    plan = [(-25, 34), (-25, -1), (36.3, -1), (36.3, 2.3), (39.6, 2.3), (39.6, 31.4), (36.3, 31.4), (36.3, 34)]
    roof(b, plan, ROOF, RIM - ROOF, color=(172, 174, 170), wall=WHITE, coping=WHITE)
    # West of the plant the roof is laid in stripes of pale and dark gravel
    for u0, u1, v0, v1 in ((-24.6, -24.3, 0, 33.6), (-20.9, -18.0, -0.4, 33.6), (-15.1, -12.2, -0.4, 12.0)):
        lid(b, rect(u0, v0, u1, v1), ROOF + 0.03, color=(104, 108, 118))
    equipment(d, rect(4, 22, 34, 32), ROOF, seed=11, density=0.8)
    equipment(d, rect(6, 1, 34, 11), ROOF, seed=12, density=0.7)
    return plan


def cornices(f):
    """What wraps the front to the street: a cornice under the parapet, a ledge over the colonnade, a base of dark stone."""
    f.moulding([(0, 0), (0.18, 0.04), (0.34, 0.24), (0.62, 0.34), (0.62, 0.66), (0, 0.74)], 26.35, **SKIN)
    f.moulding([(0, 0), (0.2, 0.04), (0.42, 0.18), (0.42, 0.38), (0, 0.44)], 9.72, **SKIN)
    f.block(0, f.n, -1.5, 0.95, 0.04, -0.3, "b", color=(108, 106, 102), mat=STONE)


def river_block(S):
    """Eight rows of deep windows south of the bow. The third row from below is an open balcony."""
    b, d = S.b, S.d
    west, south = S.face((-31.4, -2.6), (-31.4, -13)), S.face((-31.4, -13), (-9, -13))
    for f, at, seed in ((west, [(1.4, 1.07), (4.38, 2.96), (8.23, 3.0)], 0.41), (south, [*[(2.7 + 4.55 * k, 3.5) for k in range(4)], (20.2, 2.0)], 0.43)):
        windows(f, at, 8, -2, depth=0.75, panes=1.17, seed=seed)
        f.plane(TOP, RIM, **SKIN).plane(-11, FLOOR - 2 * STOREY, **SKIN)
        for s, w in at[-2:] if f is west else at[:1]:
            for y in (0.35, 0.7, 1.05):
                d.beam(f.at(s - w / 2, FLOOR + 0.85 + y, -0.08), f.at(s + w / 2, FLOOR + 0.85 + y, -0.08), 0.05, 0.05, **DARK)
    west.text(5.2, 26.45, "AutoZone", 1.35, 0.1, b=b, font="archivo-black", depth=0.16, color=(196, 34, 36), side=(110, 20, 22), mat=PAINT, light=0.16, prog=WITH_POWER)
    S.face((-9, 0), (-31.4, 0)).plane(ROOF - 2, RIM, 0, 6.4, **SKIN)
    roof(b, [(-31.4, -13), (-9, -13), (-9, -0.5), (-25, -0.5), (-31.4, -2.6)], ROOF, RIM - ROOF, color=(172, 174, 170), wall=WHITE, coping=WHITE)
    for u0, u1 in ((-27.4, -24.6), (-20.9, -18.0), (-15.1, -12.2)):
        lid(b, rect(u0, -12.6, u1, -0.9), ROOF + 0.03, color=(104, 108, 118))


def bow(S):
    """Nine bands of blue glass on a ring of columns, a terrace on top and the steel visor floating over it."""
    b, d = S.b, S.d
    c, r = np.array([28.3, -0.86]), 63.1  # circle through the visor's edge in the lidar, less its overhang of two metres
    glass, foot = arc(c, r, 150.7, 181.6, 14), FLOOR - STOREY
    navy = dict(glass=(18, 50, 76), seed=0.47, mull=(0, 1.39))
    for i, (p, q) in enumerate(zip(glass, glass[1:])):
        f = S.face(p, q)
        sheer(f, foot, TOP, 2.5, STOREY, mirror=0.7, cell=(i, 0), **navy)
        sheer(f, -7.6, foot, 2.5, 4.4, out=-2.2, mirror=0.1, seed=0.49, cell=(i, 30))
        for k in range(8):  # ledges at the floors
            f.rails([foot - 0.07 + STOREY * k], 0.14, 0.42 if k else 0.5, color=(46, 50, 56), mat=PAINT)
        f.block(0, f.n, 25.9, 27.1, 0.12, -0.2, color=(60, 66, 74), mat=PAINT)
        f.block(0, f.n, foot - 0.4, foot, 0.05, -2.2, "lrt", color=(150, 148, 140))
        if i % 3 == 0:
            f.block(-0.09, 0.09, foot, TOP, 0.3, 0.0, "tb", color=(46, 50, 56), mat=PAINT)
        if i % 2 == 0:
            b.tube([f.at(0.3, -11, -0.5), f.at(0.3, -3.5, -0.5)], 0.32, sides=8, caps=False, color=(150, 152, 152), mat=PAINT)
    inner = [(-25, 30.0), (-25, -2.6)]
    for p, q in ((inner[0], glass[0]), (glass[-1], (-31.4, -2.6))):
        f = S.face(p, q)
        if f.n > 0.6:
            sheer(f, foot, TOP, 2.5, STOREY, mirror=0.6, **navy)
            f.plane(-11, foot, **SKIN)
    S.face((-25, 34), (-25, -2)).plane(-11, TOP, **SKIN)
    lid(b, [*glass, (-31.4, -2.6), *inner[::-1]], 26.6, color=(150, 146, 138))
    upright(d, [tuple(q) for q in glass], 26.6, 27.7, closed=False, color=(120, 130, 136), mat=GLASS)
    sheer(S.face((-25, 30.0), (-25, -2.6)), 26.6, 30.2, 2.6, 3.6, mirror=0.2, seed=0.5, level=0.024)
    # The visor: a pale roof over the terrace, then a strip of open louvres, then the steel rim that floats before the glass
    y, lo, steel = 31.45, 0.6, dict(color=(70, 74, 80), mat=PAINT)
    ring = lambda q: [tuple(p) for p in arc(c, q, 150.9, 182.75, 16)]
    slab = [*ring(r - 0.1), (-24.8, -4.0), (-24.8, 29.2)]
    solid(b, slab, y - lo, y - 0.12, top_kw=dict(color=(196, 194, 188), mat=MATTE), **steel)
    lid(b, slab, y - lo, down=True, color=(150, 152, 150), light=0.0012)
    rim = [*ring(r + 2.0), *ring(r + 1.1)[::-1]]
    solid(b, rim, y - lo, y, top_kw=dict(color=(150, 160, 168)), **steel)
    lid(b, rim, y - lo, down=True, **steel)
    for q in (r + 0.2, r + 0.5, r + 0.8):
        for p, e in zip(ring(q), ring(q)[1:]):
            d.beam(up(p, y - 0.3), up(e, y - 0.3), 0.04, 0.22, color=(186, 190, 192), mat=PAINT)
    for p, q, k in zip(ring(r - 1.6)[::2], ring(r + 1.5)[::2], ring(r - 0.1)[::2]):
        b.beam(up(p, 26.6), up(p, y - lo), 0.7, 0.4, up=(0, 0, 1), color=(120, 124, 128), mat=PAINT)
        b.beam(up(k, y - lo + 0.12), up(q, y - lo + 0.12), 0.2, 0.24, **steel)
        d.beam(up(p, y - lo - 1.2), up(q, y - lo), 0.16, 0.24, **steel)
    return glass


def core(S):
    """The tower of stairs and lifts: a strip of dark glass to Front Street, slits beside it, louvres at the top."""
    b, d = S.b, S.d
    plan, high = rect(-9, -14, 2.8, 1), 37.0
    slit = lambda s, w, floors: [box(s - w / 2, FLOOR + STOREY * k + 0.88, s + w / 2, FLOOR + STOREY * k + 3.98) for k in floors]
    for i, f in enumerate(S.faces(plan)):
        behind = dict(color=BLUE, mat=GLASS)
        grille = (4.3, 6.1) if i == 0 else (4.7, 10.4)
        if i == 2:
            f.plane(-11, high, **SKIN)
            continue
        holes = []
        if i == 0:
            holes = [h for s in (4.75, 5.75) for h in slit(s, 0.55, range(3, 7))]
        if i == 1:
            holes = [*slit(3.0, 1.0, range(7)), *slit(12.1, 1.0, range(7)), box(4.7, FLOOR, 10.4, 29.5)]
        f.cut(holes, -11, high, depth=0.3, behind=behind, **SKIN) if holes else f.plane(-11, high, **SKIN)
        if i == 1:
            sheer(f, FLOOR, 29.5, 1.43, 1.39, 4.7, 10.4, out=-0.28, seed=0.53)
        f.plane(32.4, 35.7, *grille, 0.02, color=(38, 40, 42), ao=0.6)
        f.rails(np.arange(32.5, 35.6, 0.32), 0.1, 0.1, *grille, b=d, color=(80, 84, 86), mat=PAINT)
    roof(b, plan, 36.4, high - 36.4, color=(170, 172, 170), wall=WHITE, coping=WHITE)
    for f in S.faces((-9, 1, 2.2, 12)):
        f.plane(ROOF, 31.1, **SKIN)
    lid(b, rect(-9, 1, 2.2, 12), 31.1, color=(128, 144, 152), mat=METAL)
    # Plant behind a screen wall that is open to the sky: a deck, two pits down to the roof, a pair of cooling towers
    pen, wells = rect(-17.9, 12.3, 31.2, 20.6), ((10.3, 12.7, 14.9, 20.2), (20.8, 12.7, 25.2, 20.2))
    upright(b, pen, ROOF, 33.3, **SKIN)
    roof(b, pen, 31.3, 2.0, holes=[rect(*w) for w in wells], color=(176, 176, 172), wall=WHITE, coping=WHITE)
    for w in wells:
        upright(b, rect(*w), ROOF, 31.3, inward=True, color=(140, 142, 142))
        lid(b, rect(*w), ROOF + 0.02, color=(96, 98, 100))
    for r in ((-13.7, 14.6, -10.8, 19.2, 34.0), (25.4, 14.4, 29.8, 19.0, 34.0), (15.6, 12.9, 20.2, 20.0, 32.2)):
        solid(b, rect(*r[:4]), 31.3, r[4], color=(196, 196, 190) if r[4] > 33 else (92, 104, 110), mat=PAINT)
    for v in (14.8, 18.2):
        d.lathe([(1.35, 0), (1.45, 0.35), (1.25, 0.35), (0.0, 0.1)], center=(17.9, 32.2, -v), sides=14, color=(60, 64, 68), mat=PAINT)
    for u, v, w, h in ((-6, 15, 3.0, 1.2), (-1.5, 17.6, 5.0, 0.9), (3.6, 15.2, 3.4, 1.4), (7.6, 18.2, 2.2, 1.0)):
        d.box((u, 31.3 + h / 2, -v), (w, h, 1.8), color=(168, 170, 168), mat=PAINT)


def link(S):
    """Three glazed floors from the office to the garage, over the ramp; the entrance under a dark canopy on the street side."""
    b, d = S.b, S.d
    for a, c, foot in (((-8.0, -14), (-8.0, -33.5), 1.55), ((1.0, -33.5), (1.0, -14), 1.1)):
        f = S.face(a, c)
        sheer(f, foot, 14.2, 1.3, STOREY, seed=0.57, glass=(16, 40, 62))
        for y in (14.2 - 1.1, 14.2 - STOREY, 14.2 - STOREY - 1.1, 14.2 - 2 * STOREY, 14.2 - 2 * STOREY - 1.1):  # transoms
            f.rails([y], 0.06, 0.03, b=d, color=(120, 126, 134), mat=PAINT)
        f.ribs(spread(0, f.n, 16), foot, 14.2, 0.06, 0.04, b=d, color=(120, 126, 134), mat=PAINT)
        f.block(0, f.n, 14.2, 15.3, 0.12, 0.0, color=(150, 152, 150), mat=PAINT)
        f.plane(-5, foot, **SKIN)
    lid(b, rect(-8.0, -33.5, 1.0, -14), 15.2, color=(150, 156, 158))
    solid(b, rect(1.6, -25.5, 5.4, -10.5), 5.4, 5.9, bottom=True, color=(84, 88, 94), mat=PAINT)
    for v in (-24.5, -18, -11.5):
        b.beam((5.0, 0, -v), (5.0, 5.4, -v), 0.25, 0.25, up=(1, 0, 0), color=(110, 114, 118), mat=PAINT)
    S.face((16, -12), (20.2, -12.5)).block(0, 4.2, 0.2, 1.7, 0.2, -0.2, color=(66, 68, 70), mat=STONE)


def flight(S, u0, u1, foot, head, balustrades):
    """A flight of steps along v between u0 and u1, from foot to head = (v, y), with solid sloping balustrades."""
    b = S.b
    (v0, y0), (v1, y1) = foot, head
    stairs(b, ((u0 + u1) / 2, v0), ((u0 + u1) / 2, v1), y0, y1, u1 - u0, color=(176, 172, 162), mat=CONCRETE)
    for u, out in balustrades:
        for x, s in ((u - 0.14, -1), (u + 0.14, 1)):
            p = [up((x, v0), y0 - 1.5), up((x, v1), y0 - 1.5), up((x, v1), y1 + 1.0), up((x, v0), y0 + 1.0)]
            b.flat(p if (s < 0) == (v1 < v0) else p[::-1], [(0, 1, 2, 3)], **SKIN)
        b.flat([up((u - 0.14, v0), y0 + 1.0), up((u + 0.14, v0), y0 + 1.0), up((u + 0.14, v1), y1 + 1.0), up((u - 0.14, v1), y1 + 1.0)][:: 1 if v1 > v0 else -1], [(0, 1, 2, 3)], **SKIN)
        e = S.face((u - 0.14, v0), (u + 0.14, v0)) if v1 > v0 else S.face((u + 0.14, v0), (u - 0.14, v0))
        e.plane(y0 - 1.5, y0 + 1.0, **SKIN)


def terraces(S):
    """Two terraces and two flights of steps between the office and the ramp that climbs from Wagner Place to a door under
    the link."""
    b, d = S.b, S.d
    high, mid, low = 1.55, -2.5, -7.4
    pave = {"color": (172, 168, 158), "mat": CONCRETE}
    lid(b, rect(-19.5, -33.6, -8.0, -13.0), high, **pave)
    f = S.face((-19.5, -13.0), (-19.5, -34.2))
    f.cut([box(14.0, -4.4, 20.4, -0.6)], -5, high + 0.95, s0=11.5, depth=0.5, behind=dict(color=(60, 63, 68), mat=CORRUGATED), **SKIN)
    f.plane(mid - 1, high - 0.02, 0, 4, **SKIN)
    f.plane(mid - 1, high + 0.95, 4, 11.5, **SKIN)
    S.face((-19.2, -34.2), (-19.2, -17.0)).plane(high, high + 0.95, **SKIN)
    f.block(4, f.n, high + 0.9, high + 0.95, 0.0, -0.3, "lrb", **SKIN)
    flight(S, -22.2, -19.5, (-24.9, mid), (-17.0, high), [(-22.3, 1)])
    lid(b, rect(-22.4, -17.0, -19.5, -13.0), high, **pave)
    g = S.face((-22.4, -13.0), (-22.4, -17.0))
    g.block(0, g.n, mid - 1, high + 1.0, 0.0, -0.28, "b", **SKIN)
    lid(b, rect(-31.0, -26.1, -22.2, -13.0), mid, **pave)
    lid(b, rect(-33.4, -26.1, -31.0, -23.0), mid, **pave)
    flight(S, -33.3, -31.1, (-14.4, low), (-23.0, mid), [(-33.3, -1), (-31.0, 1)])
    # Walls to the ramp and to the lawn, a service door in the short one
    f = S.face((-33.4, -26.1), (-19.5, -26.1))
    f.block(0, f.n, -8.5, mid + 1.0, 0.0, -0.28, "b", **SKIN)
    f = S.face((-33.4, -23.0), (-33.4, -26.1))
    f.cut([box(0.7, -8, 2.5, -4.6)], -9, mid + 1.0, depth=0.3, behind=dict(color=(74, 78, 84), mat=PAINT), **SKIN)
    S.face((-33.1, -26.1), (-33.1, -23.0)).plane(mid, mid + 1.0, **SKIN)
    f = S.face((-31.1, -13.0), (-31.1, -14.4))
    f.plane(-9, mid + 1.0, **SKIN)
    # Kerbs of the ramp with leaning steel posts and three wires
    slope = lambda u: -7.0 + 3.35 * (u + 47) / 27
    for v, u1 in ((-26.4, -33.5), (-33.9, -37.0)):
        f = S.face((-52.0, v), (u1, v)) if v > -30 else S.face((u1, v), (-52.0, v))
        n = int(f.n / 1.9)
        y = lambda s: slope(f.p(s)[0])
        for s0, s1 in zip(spread(0, f.n, n + 1), spread(0, f.n, n + 1)[1:]):
            for o, w in ((0.0, 1), (-0.25, -1)):
                q = [f.at(s0, y(s0) - 1.2, o), f.at(s1, y(s1) - 1.2, o), f.at(s1, y(s1) + 0.45, o), f.at(s0, y(s0) + 0.45, o)]
                b.flat(q[::w], [(0, 1, 2, 3)], **SKIN)
            b.flat([f.at(s0, y(s0) + 0.45, 0.0), f.at(s1, y(s1) + 0.45, 0.0), f.at(s1, y(s1) + 0.45, -0.25), f.at(s0, y(s0) + 0.45, -0.25)], [(0, 1, 2, 3)], **SKIN)
            d.beam(f.at(s0, y(s0) + 0.4, -0.12), f.at(s0 + 0.12, y(s0) + 1.4, -0.12), 0.05, 0.16, color=(120, 124, 128), mat=PAINT)
            for h in (0.7, 0.95, 1.35):
                d.beam(f.at(s0 + 0.1 * h, y(s0) + h, -0.12), f.at(s1 + 0.1 * h, y(s1) + h, -0.12), 0.03 if h < 1.2 else 0.06, 0.03, color=(130, 134, 138), mat=PAINT)


def autozone_hq():
    S = Site("autozone_hq")
    plan = street_block(S)
    river_block(S)
    glass = bow(S)
    core(S)
    link(S)
    terraces(S)
    S.place([*plan[2:], *glass, (-31.4, -13), (-9, -14), (2.8, -14)], 32)
    S.clear([(-9, -34), (1.5, -34), (1.5, -13), (-9, -13)])
    return S


# The garage ------------------------------------------------------------------------------------------------------------
DECK, HALF, SPLIT = 2.4, 1.2, 19.2  # storeys are low; east of u = 19.2 the tray on Front Street lies half a storey lower
DECKS = dict(deck=True, use=PARKING, frame=(120, 118, 112), mull=(0, 0), recess=0.04)


def screens(f, at, seed=0.3):
    """Columns of steel frames with wire mesh, three high and each two decks tall, standing before the open decks."""
    b, d = f.b, f.d
    frames = [(14.2 - 4.79 * k - 4.33, 14.2 - 4.79 * k) for k in range(3)]
    f.cut([box(a + 0.1, y0 + 0.05, c - 0.1, y1 - 0.05) for a, c in at for y0, y1 in frames], 0.0, 14.9, depth=0.6, behind=dict(color=(112, 110, 104), mat=CONCRETE, ao=0.6), **SKIN)
    for i, (a, c) in enumerate(at):
        w = c - a
        for k, (y0, y1) in enumerate(frames):
            win = DECKS | dict(bay=round(w * 32) / 32, storey=1.0, w=w - 0.3, h=0.92, seed=seed + 0.03 * i)
            for j, y in enumerate((y0 + 0.2, y0 + 2.62)):
                f.plane(y, y + 1.0, a + 0.1, c - 0.1, -0.58, win=win, cols=1, rows=1, cell=(i, 2 * k + j), color=(60, 62, 66))
            b.flat([f.at(a, y0 + 1.2, 0.2), f.at(c, y0 + 1.2, 0.2), f.at(c, y0 + 2.75, 0.2), f.at(a, y0 + 2.75, 0.2)], [(0, 1, 2, 3)], color=(92, 98, 108), mat=LATTICE)
            for s in (a, a + 0.22 * w, a + 0.77 * w, c):
                f.block(s - 0.05, s + 0.05, y0, y1, 0.32, 0.2, "tb", b if s in (a, c) else d, **DARK)
            for y in (y0, y0 + 1.15, y0 + 2.75, y1 - 0.1):
                f.block(a, c, y, y + 0.1, 0.32, 0.2, "lr", b if y in (y0, y1 - 0.1) else d, **DARK)
            for s in spread(a + 0.4, c - 0.4, 4):  # brackets that carry the frame
                d.beam(f.at(s, y1 - 0.3, 0.0), f.at(s, y1 - 0.05, 0.3), 0.05, 0.05, color=(150, 152, 152), mat=PAINT)


def slots(f, at, w, tops, h=1.25, seed=0.5, foot=-2.0, holes=()):
    """Plain wall with flat openings before the decks: at = their middles, tops = their upper edges."""
    hole = [box(s - w / 2, y - h, s + w / 2, y) for y in tops for s in at]
    f.cut([*hole, *holes], foot, f.site.rim, depth=0.45, behind=dict(win=DECKS | dict(bay=round(w * 32) / 32, storey=round(h * 32) / 32, w=w, h=h, seed=seed), color=(60, 62, 66)), **SKIN)


def autozone_garage():
    S = Site("autozone_garage")
    b, d = S.b, S.d
    S.rim = 14.9
    west, east, foot = 13.7, 12.5, -11.0
    # To the river: screens, a blank pier, screens again and the wall of the stairs with one small window to a floor
    f = S.face((-37, 16), (-37, -23))
    screens(f.sub(0, 29.5), [(0.8, 4.95), (5.85, 10.0), (14.6, 18.75), (19.65, 23.8), (24.7, 28.85)])
    f.cut([box(34.2, 1.9 + DECK * k, 34.9, 2.6 + DECK * k) for k in range(5)], 0.0, 14.9, s0=29.5, depth=0.3, behind=dict(color=(40, 44, 50), mat=GLASS), **SKIN)
    doors = [(a + 0.1, c - 0.1) for a, c in ((0.8, 4.95), (5.85, 10.0), (14.6, 18.75), (19.65, 23.8), (24.7, 28.85))]
    f.cut([box(a, -7.4, c, -3.3) for a, c in doors], foot, 0.0, out=0.12, depth=0.9, behind=dict(win=SASH | dict(bay=3.9375, storey=4.09375, w=3.8, h=3.9, mull=(1.3, 1.5), use=OFFICE + ONE_ROOM, shop=True, level=0.004, recess=0.05, seed=0.3), color=INK), **SKIN)
    f.block(0, f.n, -0.05, 0.0, 0.12, 0.0, "b", **SKIN)
    # South: five decks of long slots, and below them a row of small vents
    rows = [13.3 - DECK * k for k in range(5)]
    f = S.face((-37, -23), (SPLIT, -23))
    at = [6.7 + 7.05 * k for k in range(7)]
    slots(f, at[:6], 5.75, rows, seed=0.42, foot=foot, holes=[box(s - 2.1 + 1.25 * k, 0.9, s - 1.6 + 1.25 * k, 1.4) for s in at[:4] for k in range(4)])
    slots(S.face((SPLIT, -23), (37, -23)), [11.8], 5.75, [y - HALF for y in rows[:4]], seed=0.45)
    # Front Street: nine piers, ten bays, square openings at the pavement
    f = S.face((37, -23), (37, 24))
    at = [5.0 + 4.26 * k for k in range(10)]
    slots(f, at, 2.65, [y - HALF for y in rows[:3]], seed=0.48, holes=[box(s - 1.3, 1.6, s + 1.3, 3.8) for s in at])
    slots(S.face((37, 24), (SPLIT, 24)), [5.0, 12.2], 5.75, [y - HALF for y in rows[:4]], seed=0.52)
    slots(S.face((SPLIT, 24), (0, 24)), [6.0, 13.2], 5.75, rows[:4], seed=0.55)
    S.face((0, 24), (0, 16)).plane(-2, 14.9, **SKIN)
    f = S.face((0, 16), (-37, 16))  # blank along the ramp but for one column of screens
    f.plane(foot, 14.9, 0, 31.5, **SKIN).plane(foot, 0.0, 31.5, **SKIN)
    screens(f.sub(31.5, f.n), [(0.5, 4.65)], seed=0.6)
    # Two trays half a storey apart with a ramp between them
    grey = dict(color=(128, 128, 126), mat=CONCRETE)
    ramp = rect(14.6, 2.3, 24.4, 9.4)
    W, E = [(-37, -23), (SPLIT, -23), (SPLIT, 24), (0, 24), (0, 16), (-37, 16)], [(SPLIT, -23), (37, -23), (37, 24), (SPLIT, 24)]
    lift, stair, block = rect(-10.3, 8.9, -0.6, 16.2), rect(18.4, 12.0, 23.4, 16.6), rect(12.8, -23.2, 25, -14)
    # Rows from the noses on; the island in the west tray stands askew. A letter is a car of June 2025, see cars.py
    low, high = SPLIT + 0.35, SPLIT - 0.35
    parked = {west: [((-36.6, 9.0), (-36.6, -15.4), 5.0, 0, "wgkwwkwkr"), ((-12.9, 15.6), (-32.2, 15.6), 5.0, 0, "kwmwgkk"), ((-27.3, -4.6), (5.72, -4.6), 5.4, 2.0, "wkkkbkkwkwktm"),
                     ((5.72, -4.6), (-24.76, -4.6), 5.4, 2.0, "rwwskwwbmkkk"), ((-32.3, -22.6), (7.3, -22.6), 5.0, 0, "kwkwkwkkkwkwskw"), ((high, -13.9), (high, 2.0), 5.0, 0, "wwkgwk"),
                     ((high - 0.5, 10.3), (high - 0.5, 23.55), 5.0, 0, "ktkwk"), ((0.35, 23.5), (0.35, 9.4), 5.0, 0, "wkkwk")],
              east: [((low, 2.0), (low, -13.9), 5.0, 0, "gkgkbk"), ((low, 23.5), (low, 18.3), 5.0, 0, "gw"), ((low, 11.95), (low, 9.45), 5.0, 0, "r"), ((36.6, -22.5), (36.6, 23.3), 5.0, 0, "kwkkggkkkkkwwkwkgm")]}
    lots, masts = [], [(-24, -4.6), (-9.5, -4.6), (4.5, -4.6)]
    for y, tray in ((west, W), (east, E)):
        deck = Stalls(S, y, masts, 20.5 - y, 18.0, color=grey["color"])
        for a, c, deep, lean, who in parked[y]:
            deck.row(a, c, len(who), deep, lean)
            t = np.subtract(c, a) / np.linalg.norm(np.subtract(c, a))
            lots.append((a, c, (-t[1] * deep + t[0] * lean, t[0] * deep + t[1] * lean), who, y))
        deck.deck(tray, holes=[ramp, lift, stair, block])
    fleet = [standing(S, y, [q[:4] for q in lots if q[4] == y], "autozone-cars", 2) for y in (west, east)]
    for a, c, hours in zip(*fleet, ((7, 17), (8, 18))):  # one half of the office comes and goes an hour before the other
        S.guests.append((a.merge(c), 450, hours))
    lid(b, ramp, lambda u, v: west - (west - east) * (u - 14.6) / 9.8, **grey)
    for v0, v1 in ((-23, 2.3), (9.4, 24)):
        f = S.face((SPLIT, v0), (SPLIT, v1))
        f.plane(east, west, **SKIN)
        f.block(0, f.n, west, west + 0.95, 0.1, -0.1, "b", **SKIN)
    ring = [(-37, -23), (37, -23), (37, 24), (0, 24), (0, 16), (-37, 16)]
    upright(b, grow(ring, -0.25), east, 14.9, inward=True, color=(170, 168, 158))
    sweep(b, ccw(ring), [(-0.25, 0), (-0.25, 0.05), (0.03, 0.05), (0.03, 0)], 14.9, color=WHITE)
    solid(b, stair, east, 16.5, **SKIN)
    solid(b, block, east, 17.1, **SKIN)
    upright(b, lift, west, 19.5, **SKIN)
    roof(b, lift, 17.8, 1.7, wall=WHITE, coping=WHITE)
    solid(b, rect(-37.1, -23.1, -33, -17), foot, 16.4, **SKIN)
    for u, v in masts:
        b.tube([(u, west, -v), (u, 20.5, -v)], 0.09, sides=5, color=(120, 122, 124), mat=PAINT)
        for e in (-1, 1):
            d.box((u + e * 0.6, 20.5, -v), (0.7, 0.16, 0.4), color=(90, 92, 94), mat=PAINT)
            d.box((u + e * 0.6, 20.4, -v), (0.6, 0.06, 0.32), color=(255, 236, 206), mat=LAMP, light=5.0, prog=WITH_LAMPS)
    S.place(ring, 15)
    return S
