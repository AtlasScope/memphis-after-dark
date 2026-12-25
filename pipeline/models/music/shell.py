"""The Overton Park Shell, the bandshell of 1936, with its forecourt, path and the terrace behind the lawn.

Plan and heights from the lidar of 2017 and the aerial photograph of 2025; the curves of the arch were measured in two
photographs; the present lettering stands in a photograph of 2026. The coloured light in the rings only comes on for a
concert, see the programme "shell" of the area file.
"""
from .kit import *  # noqa: F403

Y = 82.7 - NAVD  # the paving in front of the stage
STAGE = 0.7
MID = 0.8  # the middle of the arch along the front
WHITE = dict(color=(205, 204, 198), mat=MATTE)
INNER = dict(color=(212, 211, 205), mat=MATTE)
ROOF = dict(color=(196, 195, 190), mat=MATTE)
CREAM = dict(color=(186, 178, 160), mat=CONCRETE)
PAVE = dict(color=(158, 142, 118), mat=CONCRETE)
DARK = dict(color=(24, 25, 27), mat=PAINT)
STEEL = dict(color=(176, 178, 178), mat=PAINT)
BLACK = dict(color=(26, 27, 28), mat=PAINT)
# Nested rings: distance behind the front line, half width, straight foot and rise of the curve, at the lip and at the back.
RINGS = [(1.2, (7.6, 1.2, 7.4), 3.2, (6.6, 1.1, 6.5)), (3.2, (6.1, 1.0, 6.1), 5.2, (5.1, 0.9, 5.1)),
         (5.2, (4.6, 0.8, 4.7), 7.2, (3.8, 0.7, 3.8)), (7.2, (3.3, 0.7, 3.3), 8.7, (2.8, 0.6, 2.8))]
# Outer steps of the roof: from, to, height of the crown, radius of its arc.
ROOFS = [(1.2, 3.0, 10.2, 12.0), (3.0, 5.0, 9.0, 8.7), (5.0, 7.0, 7.2, 7.8), (7.0, 9.0, 5.6, 6.0)]
SIDE = 8.85  # half width of the arch front


def curve(a, s, r, n=26):
    """An arch over the stage: half width, straight foot, rise; points from left to right."""
    t = np.linspace(0, np.pi, n + 1)
    return np.concatenate([[(-a, 0.0)], np.stack([-a * np.cos(t), s + r * np.sin(t)], 1), [(a, 0.0)]]) + [MID, STAGE]


def outer(top, R, low, n=20, half=None):
    """Top line of a roof step: an arc of radius R under its crown, down to the height `low` or to `half` metres aside."""
    x = min(np.sqrt(max(R * R - (low - top + R) ** 2, 0.0)), half or 99.0)
    t = np.linspace(-np.arcsin(x / R), np.arcsin(x / R), n + 1)
    return np.stack([MID + R * np.sin(t), top - R + R * np.cos(t)], 1)


def rings(S, F, front):
    """The four nested rings, their steps and the light behind every lip."""
    b, d = S.main, S.fine
    F = Raised(F)
    P = lambda c, v: np.array([F.at(u, v, h) for u, h in c])
    for i, (v0, a, v1, c) in enumerate(RINGS):
        lip, end = curve(*a), curve(*c)
        t = np.array([0.0, 0.06, 0.2, 0.5, 1.0])
        G = np.stack([P(lip + (end - lip) * k, v0 + (v1 - v0) * k) for k in t])
        N = np.stack([[F.at(MID, v0, STAGE + 2.0)] * len(lip)] * len(t)) - G
        glow = np.repeat(np.array([0.022, 0.014, 0.006, 0.0026, 0.0014]) * (1.0 + 0.25 * i), len(lip))
        skin(b, G, N, **INNER, light=glow, prog=SHOW, ao=np.repeat([0.95, 0.9, 0.82, 0.76, 0.7], len(lip)))
        if i < 3:
            gap = shapely.Polygon(end + [20, 0]).difference(shapely.Polygon(curve(*RINGS[i + 1][1]) + [20, 0]))
            front.sheet(gap, -v1, color=INNER["color"], mat=MATTE, ao=0.8, light=0.0026, prog=SHOW)
        else:
            front.sheet(shapely.Polygon(end + [20, 0]), -v1, **INNER, ao=0.68, light=0.0032, prog=SHOW)
            front.blocks([(20 + MID - 1.0, 20 + MID + 1.0, STAGE, STAGE + 2.2)], -v1 + 0.03, -v1, faces="flrt", fine=True, color=(188, 187, 181), mat=PAINT)
            front.blocks([(20 + MID - 0.012, 20 + MID + 0.012, STAGE, STAGE + 2.2)], -v1 + 0.035, -v1, faces="f", fine=True, **BLACK)
        # A thin rail of lamps behind every lip.
        k = curve(a[0] - 0.05, a[1], a[2] - 0.05)
        for p, q in zip(k[1:-2:2], k[3::2]):
            d.beam(F.at(p[0], v0 + 0.16, p[1]), F.at(q[0], v0 + 0.16, q[1]), 0.05, 0.07, color=(150, 150, 148), mat=PAINT)


def arch(S, F, front):
    b = S.main
    F = Raised(F)
    P = lambda c, v: np.array([F.at(u, v, h) for u, h in c])
    top = outer(10.2, 12.0, 0.0, 24, SIDE)
    band = shapely.Polygon(np.concatenate([[(MID - SIDE, -1.5)], top, [(MID + SIDE, -1.5)]]) + [20, 0]).difference(shapely.Polygon(np.concatenate([curve(*RINGS[0][1]), [(MID + 7.6, -2.0), (MID - 7.6, -2.0)]]) + [20, 0]))
    front.sheet(band, -1.2, **WHITE, light=0.0014, prog=SHOW)
    # A rounded edge towards the opening, as deep as a hand.
    front.sheet(shapely.Polygon(np.concatenate([curve(7.72, 1.2, 7.52), [(MID + 7.72, -1), (MID - 7.72, -1)]]) + [20, 0]).difference(shapely.Polygon(np.concatenate([curve(7.6, 1.2, 7.4), [(MID + 7.6, -2.0), (MID - 7.6, -2.0)]]) + [20, 0])),
                -1.14, -1.2, fine=True, **WHITE)
    for i, (v0, v1, crown, R) in enumerate(ROOFS):
        c = outer(crown, R, 4.8, 20, SIDE if i == 0 else None)
        G = np.stack([P(c, v0), P(c, v1)])
        skin(b, G, G - np.array([F.at(MID, v, crown - R) for v in (v0, v1)])[:, None], **ROOF)
        low = outer(*ROOFS[i + 1][2:], 4.8, 20) if i < 3 else np.array([[MID - 0.1, 4.8], [MID + 0.1, 4.8]])
        step = shapely.Polygon(np.concatenate([c, [(c[-1][0], 4.8), (c[0][0], 4.8)]])).difference(shapely.Polygon(low) if len(low) > 2 else shapely.Polygon())
        back = S.face(F(20, v1), F(-20, v1), Y)
        back.sheet(shapely.affinity.affine_transform(step, [-1, 0, 0, 1, 20, 0]), 0.0, color=(120, 120, 118), mat=MATTE)
    for s in (-1, 1):  # ends of the front wall beside the arch
        u = MID + s * SIDE
        f = S.face(F(u, 1.2), F(u, 3.0), Y) if s > 0 else S.face(F(u, 3.0), F(u, 1.2), Y)
        f.wall(0, f.L, 4.8, 6.36, **WHITE)
        for k in range(4):  # the fluted piers at its foot
            x = 20 + MID + s * (8.95 + k * 0.3)
            front.blocks([(x - 0.1, x + 0.1, STAGE, 6.2)], -0.95, -1.2, faces="flrt", **WHITE)
    # The name follows the outer edge.
    name = arc_letters("OVERTON PARK SHELL", 11.28, 0.5, "jost", 700, spacing=0.17, curve=3)
    plate(S.main, name, F.at(MID, 1.12, 10.2 - 12.0), front.right, depth=0.05, color=(20, 20, 21), mat=PAINT, side=BLACK)


def wings(S, F, front):
    """The two side towers whose fronts rise outwards, with a stage door and a projection sheet, and the house behind."""
    b = S.main
    for s, inner, out in ((-1, -8.7, -14.3), (1, 10.2, 15.8)):
        lo, hi = 20 + min(inner, out), 20 + max(inner, out)
        a, c = 20 + inner, 20 + out
        shape = shapely.Polygon([(a, -1.5), (a, 6.55), (c + s * 0.5, 7.85), (c - s * 0.25, -1.5)])
        x = sorted((a + s * 0.4, a + s * 2.95))
        door = shapely.box(x[0], STAGE, x[1], STAGE + 2.55)
        front.cut(shape, [door], depth=0.32, out=3.3, **WHITE)
        front.blocks([(x[0], x[1], STAGE, STAGE + 2.55)], 2.98, faces="f", **DARK)
        edge(b, shape, lambda q, o: front.at(q[:, 0], q[:, 1], o), 2.9, 3.3, **WHITE)
        y0, y1 = STAGE + 2.75, STAGE + 4.95
        front.blocks([(x[0], x[1], y0, y1)], 3.38, 3.3, faces="flrtb", **BLACK)
        front.blocks([(x[0] + 0.08, x[1] - 0.08, y0 + 0.08, y1 - 0.08)], 3.4, 3.38, faces="f", color=(150, 152, 154), mat=MATTE, light=0.005, prog=SHOW)
        back = S.face(F(max(inner, out), -2.9), F(min(inner, out), -2.9), Y)
        back.sheet(shapely.affinity.affine_transform(shape, [-1, 0, 0, 1, 20 + max(inner, out), 0]), 0.0, **WHITE)
        # Body of the tower and its lower rear.
        u0, u1 = (min(inner, out) + (0.3 if s < 0 else 0), max(inner, out) - (0.3 if s > 0 else 0))
        r = F.rect(u0, -2.95, u1, 4.0)
        walls(b, r, Y - 1.5, Y + 6.55, **WHITE)
        deck(b, r, Y + 6.4, Y + 6.75, 0.25, roof=ROOF, wall=WHITE)
        r = F.rect(*((-13.2, 4.0, -9.4, 11.6) if s < 0 else (11.4, 4.0, 15.2, 11.6)))
        walls(b, r, Y - 1.5, Y + 6.1, **WHITE)
        deck(b, r, Y + 5.95, Y + 6.25, 0.2, roof=ROOF, wall=WHITE)
        # The return beside the stage with a grey door.
        f = S.face(F(inner, -2.9), F(inner, 1.2), Y) if s < 0 else S.face(F(inner, 1.2), F(inner, -2.9), Y)
        m = 2.6 if s < 0 else f.L - 2.6
        f.blocks([(m - 0.5, m + 0.5, STAGE, STAGE + 2.1)], 0.04, 0.0, fine=True, color=(128, 130, 131), mat=PAINT)
        f.blocks([(m - 0.6, m - 0.5, STAGE, STAGE + 2.2), (m + 0.5, m + 0.6, STAGE, STAGE + 2.2), (m - 0.6, m + 0.6, STAGE + 2.1, STAGE + 2.2)], 0.07, 0.0, fine=True, **WHITE)
    r = F.rect(-9.5, 1.2, 11.5, 11.6)
    walls(b, r, Y - 1.5, Y + 4.95, skip=(0,), **WHITE)
    front.wall(20 - 9.5, 20 + MID - SIDE + 0.02, -1.5, 5.05, -1.2, **WHITE)
    front.wall(20 + MID + SIDE - 0.02, 20 + 11.5, -1.5, 5.05, -1.2, **WHITE)
    deck(b, r, Y + 4.8, Y + 5.05, 0.2, roof=ROOF, wall=WHITE)
    rear = S.face(F(15.2, 11.6), F(-13.2, 11.6), Y)
    rear.blocks([(5.0, 8.2, 0.9, 4.0)], 0.06, 0.0, color=(150, 152, 152), mat=CORRUGATED)
    for x in (2.0, 12.0, 20.0, 25.0):
        rear.blocks([(x, x + 1.0, 0.1, 2.25)], 0.05, 0.0, faces="flrt", color=(116, 118, 118), mat=PAINT)
    # Dressing rooms and kitchen to the west.
    r = F.rect(-25.0, 0.5, -13.6, 8.1)
    walls(b, r, Y - 1.5, Y + 4.1, **WHITE)
    deck(b, r, Y + 3.95, Y + 4.25, 0.2, roof=ROOF, wall=WHITE)
    f = S.face(F(-25.0, 0.5), F(-14.3, 0.5), Y)
    for x in (1.2, 4.6):
        f.blocks([(x, x + 2.4, 1.0, 2.7)], 0.05, 0.0, faces="flrtb", color=(138, 141, 142), mat=CORRUGATED)
        f.blocks([(x - 0.1, x + 2.5, 0.92, 1.0)], 0.3, 0.0, faces="flrtb", fine=True, **STEEL)
    f.blocks([(8.2, 9.2, 0.0, 2.15)], 0.05, 0.0, faces="flrt", color=(90, 94, 96), mat=PAINT)
    pitched(b, Raised(F), -26.2, -19.4, -5.6, -2.9, 2.45, 2.95, roof=dict(color=(132, 138, 142), mat=CORRUGATED), trim=STEEL, thick=0.08)
    for u in (-25.9, -19.7):
        for v in (-5.4, -3.1):
            post(b, F(u, v), Y - 0.4, Y + 2.45, 0.07, 6, **STEEL)


def ground(S, q):
    return GROUND.many(np.asarray(q, float) + np.asarray(S.origin))


class Raised:
    """A frame whose heights count from a level, the paving by default."""

    def __init__(self, F, y=Y):
        self.F, self.y = F, y

    def __call__(self, u, v):
        return self.F(u, v)

    def at(self, u, v, h):
        return self.F.at(u, v, h + self.y)


def stage(S, F):
    b, d = S.main, S.fine
    line = [(-13.6, -4.7), (-6.2, -4.7), *smooth([(-6.2, -4.7), (-3.6, -5.5), (MID, -6.35), (5.2, -5.5), (7.8, -4.7)], 1.0)[1:-1], (7.8, -4.7), (15.2, -4.7)]
    ring = [F(u, v) for u, v in [*line, (15.2, -2.0), (10.4, 1.6), (6.5, 8.7), (-4.9, 8.7), (-8.9, 1.6), (-13.6, -2.0)]]
    prism(b, ring, Y - 1.0, Y + STAGE, color=(190, 182, 166), mat=CONCRETE, light=0.0014, prog=SHOW)
    run(d, [F(u, v) for u, v in line], [(0, 0), (0.05, 0.0), (0.05, 0.09), (0, 0.1)], Y + STAGE - 0.09, color=(200, 192, 176), mat=CONCRETE)
    for u in (-9.4, 11.0):
        for k in range(3):
            prism(b, F.rect(u - 0.9, -4.7 - 0.3 * (3 - k), u + 0.9, -4.7), Y - 0.5, Y + 0.175 * (k + 1), color=(182, 172, 154), mat=CONCRETE)
    # Monitors at the edge of the stage are put away in winter; the mounts of the footlights stay.
    for u in np.arange(-5.5, 7.6, 1.9):
        v = float(np.interp(u, [p[0] for p in line], [p[1] for p in line]))
        d.box(F.at(u, v + 0.25, Y + STAGE + 0.05), (0.32, 0.1, 0.2), yaw=F.heading, **BLACK)


def grounds(S, F):
    b, d = S.main, S.fine
    west = [(-21.5, -2.0), (-18.0, -9.8), (-12.6, -10.6), (-7.6, -13.9), (-3.8, -15.0), (0.0, -15.35), (4.0, -14.9), (7.4, -14.0), (13.8, -11.6), (17.5, -8.6), (19.5, -3.0)]
    fore = [F(u, v) for u, v in [*west, (15.8, -2.0), (15.2, -4.6), (7.8, -4.6), (MID, -6.2), (-6.2, -4.6), (-13.6, -4.6), (-14.0, -2.0)]]
    fields = ([(-8.3, -12.2), (-6.0, -8.3), (-0.45, -8.9), (-0.45, -14.6), (-4.2, -14.2)], [(1.45, -8.9), (7.4, -8.6), (8.9, -12.4), (4.6, -14.1), (1.45, -14.6)])
    carpet(b, fore, S.origin, 0.09, 5.0, holes=[[F(u, v) for u, v in r] for r in fields], rim=True, **PAVE)
    for r in fields:
        g = shapely.Polygon([F(u, v) for u, v in r])
        flags(d, g, lambda q: ground(S, q) + 0.1, seed=5, size=(0.3, 0.9), turn=23.4, colors=((132, 104, 80), (118, 94, 74), (146, 118, 92), (108, 88, 72)), sink=0, base=(96, 80, 66))
        carpet(b, [F(u, v) for u, v in r], S.origin, 0.05, 5.0, color=(122, 98, 78), mat=STONE)
    ribbon(b, [F(0.5, -6.6), F(0.5, -36.2)], 1.5, lambda q: ground(S, q), 0.03, 0.05, **PAVE)
    carpet(b, F.rect(-3.3, -39.8, 4.0, -36.1), S.origin, 0.1, 5.0, rim=True, color=(150, 134, 112), mat=CONCRETE)
    # The terrace at the top of the lawn with its two open houses.
    top = [(-12.0, -50.0), (-9.8, -49.8), (-9.0, -51.0), (15.5, -51.8), (15.5, -56.5), (9.0, -60.0), (2.0, -60.2), (-7.0, -58.4), (-14.0, -56.0), (-12.4, -54.6)]
    carpet(b, [F(u, v) for u, v in top], S.origin, 0.09, 6.0, rim=True, **PAVE)
    for u0, u1, v0, v1 in ((-9.0, -2.4, -54.4, -50.4), (2.6, 8.8, -55.0, -51.4)):
        y = S.ground(F((u0 + u1) / 2, (v0 + v1) / 2))
        G = Raised(F, y)
        pitched(b, G, u0, u1, v0, v1, 2.7, 3.5, ends=0.5, eaves=0.5, thick=0.1, roof=dict(color=(128, 134, 138), mat=CORRUGATED), trim=STEEL, gable=(STEEL, STEEL))
        for u in (u0 + 0.2, (u0 + u1) / 2, u1 - 0.2):
            for v in (v0 + 0.2, v1 - 0.2):
                prism(b, F.rect(u - 0.15, v - 0.15, u + 0.15, v + 0.15), y - 0.5, y + 2.75, color=(142, 128, 108), mat=STONE)
        prism(b, F.rect(u0 + 0.6, v0 + 0.5, u1 - 0.6, v0 + 1.1), y - 0.3, y + 1.1, color=(142, 128, 108), mat=STONE)
        lid(d, F.rect(u0 + 0.5, v0 + 0.4, u1 - 0.5, v0 + 1.2), y + 1.14, color=(120, 122, 122), mat=METAL)
    for pts in ([(-26.0, -46.6), (-21.0, -50.2), (-16.0, -52.6), (-12.2, -54.0)], [(-26.5, -48.2), (-21.0, -51.9), (-16.0, -54.2), (-12.6, -55.4)], [(15.6, -55.4), (21.0, -54.6), (27.0, -53.0), (31.0, -51.6)]):
        ribbon(b, [F(*p) for p in smooth(pts, 2.0)], 0.45, lambda q: ground(S, q), 0.0, 0.5, color=(168, 154, 130), mat=STONE)
    # Rough stone wall of the yard to the east.
    for u in np.arange(18.8, 30.0, 3.7):
        y = S.ground(F(u, -7.2))
        prism(b, F.rect(u - 0.45, -7.65, u + 0.45, -6.75), y - 0.6, y + 1.75, color=(150, 134, 112), mat=STONE)
        prism(b, F.rect(u - 0.55, -7.75, u + 0.55, -6.65), y + 1.75, y + 1.87, color=(178, 168, 148), mat=STONE)
        if u < 29:
            prism(b, F.rect(u + 0.45, -7.4, u + 3.25, -7.0), y - 0.6, y + 1.4, color=(140, 124, 102), mat=STONE)
    carpet(b, F.rect(18.6, -6.6, 38.0, 9.2), S.origin, 0.1, 6.0, rim=True, color=(150, 132, 106), mat=CONCRETE)


def masts(S, F):
    """Two white steel masts with bars of lamps for the front light."""
    b, d = S.main, S.fine
    for u, v, turn in ((-15.6, -10.2, 28), (15.9, -11.2, -28)):
        y = S.ground(F(u, v))
        for s in (-0.28, 0.28):
            post(b, F(u + s, v), y - 0.5, y + 9.4, 0.055, 6, color=(206, 206, 202), mat=PAINT)
        for h in np.arange(0.5, 9.4, 0.55):
            d.beam(F.at(u - 0.28, v, y + h), F.at(u + 0.28, v, y + h + (0.5 if int(h / 0.55) % 2 else -0.0)), 0.03, 0.03, color=(206, 206, 202), mat=PAINT)
        a = np.radians(turn)
        for h, L in ((9.1, 2.6), (7.9, 2.2)):
            p, q = (u - np.cos(a) * L, v - np.sin(a) * L), (u + np.cos(a) * L, v + np.sin(a) * L)
            b.beam(F.at(*p, y + h), F.at(*q, y + h), 0.07, 0.07, **STEEL)
            for k in np.linspace(-0.9, 0.9, 7):
                c = np.array(F.at(u + np.cos(a) * L * k, v + np.sin(a) * L * k, y + h - 0.28))
                toward = np.array(F.at(MID, 3.0, Y + 1.5)) - c
                toward /= np.linalg.norm(toward)
                d.tube([c - toward * 0.2, c + toward * 0.2], [0.09, 0.13], sides=7, **BLACK)
                d.tube([c + toward * 0.2, c + toward * 0.205], [0.12, 0.0], sides=7, color=(255, 226, 190), mat=LAMP, light=25.0, prog=SHOW)
    # The framed name beside the gate.
    y = S.ground(F(-19.5, -4.0))
    for u in (-20.2, -18.8):
        post(b, F(u, -4.6), y - 0.5, y + 4.6, 0.06, 6, **STEEL)
    b.box(F.at(-19.5, -4.6, y + 3.1), (1.25, 2.7, 0.12), yaw=F.heading, color=(28, 62, 78), mat=PAINT)


def build(S):
    F = S.frame(5945, 74, 23.4)
    S.on(Y)
    front = S.face(F(-20, 0), F(20, 0), Y)  # s = u + 20, out = -v
    rings(S, F, front)
    arch(S, F, front)
    wings(S, F, front)
    stage(S, F)
    grounds(S, F)
    masts(S, F)
    S.place("overton-park-shell", "Overton Park Shell", "Bandshell of 1936, built by the Works Progress Administration to plans by Max Furbringer. Elvis Presley, then hardly known, played here on 30 July 1954 before Slim Whitman. Its free concerts come in early summer and again in September and October.",
            F.rect(-14.6, -4.7, 15.9, 11.6), Y, Y + 10.2)
    S.clear(F.rect(-25.0, 0.5, -13.6, 8.1))
