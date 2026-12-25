"""AutoZone Park, 2000: a brick horseshoe round a field that lies below the streets.

Heights along two dozen cuts through the stands, the plan of every tier and the light towers were read off the 2017 lidar,
field, warning track, aisles and lawns off the June 2025 aerial. Metres above 71.6 m NAVD88, the level of Union Avenue.
"""
from figures import HAIR, SHIRTS, SKIN, TROUSERS, put, sitting
from kit import *

FIELD = -2.6
GREEN, DARK, ROOFING = (38, 62, 52), (30, 40, 38), (58, 84, 84)
SEAT, SHADE = (28, 56, 45), (9, 17, 14)
WALL = (126, 70, 56)
CAP = (176, 168, 150)
TREAD = (142, 138, 130)
RED = (170, 26, 32)
LOW = -4.2  # foot of every wall: below the field

# The line of the field wall under the seats: straight along third base, round the plate, straight along first base.
T0, TD, TN = np.array([-49.1, 47.1]), np.array([-0.157, -0.9876]), np.array([-0.9876, 0.157])
TURN, RADIUS = np.array([-44.5, -19.3]), 15.0
S1, ARC = 65.0, RADIUS * np.radians(99.0)
S2 = S1 + ARC
END = S2 + 84.0
AISLES = [1.0, 11.6, 22.2, 32.8, 43.2, 53.8, 64.2, 72.8, 81.4, 90.2, 99.8, 110.4, 121.2, 131.9, 142.4, 152.9, 163.3, 173.6]


def bowl(s, out=0.0):
    """A point `out` metres behind the field wall, s metres along it from the left-field end."""
    if s <= S1:
        return T0 + TD * s + TN * out
    if s >= S2:
        return np.array([TURN[0] + s - S2, TURN[1] - RADIUS - out])
    a = np.radians(171.0 + (s - S1) / RADIUS * 180 / np.pi)
    return TURN + np.array([np.cos(a), np.sin(a)]) * (RADIUS + out)


def stations(s0, s1, step=1.75):
    """Where a sweep needs a joint: its ends, and every few metres on the bend."""
    bend = [s for s in np.linspace(S1, S2, max(2, int(round(ARC / step)) + 1)) if s0 < s < s1]
    return [s0, *bend, s1]


def tier(b, s0, s1, profile, step=1.75, rib=None, inside=False, **kw):
    """Sweeps a section along the bowl. profile: [(out, y)...], its left side seen when walked away from the field.
    rib: spacing in metres of what should look like one rib of the corrugated material, for rows of seats.
    inside: keeps wide floors behind the straight brick fronts, which cut across the bend."""
    q = stations(s0, s1, step)
    place = (lambda s, o: np.maximum(bowl(s, o), (-93.4, -71.4))) if inside else bowl
    for a, c in zip(q, q[1:]):
        for (o0, y0), (o1, y1) in zip(profile, profile[1:]):
            v = [up(place(a, o0), y0), up(place(a, o1), y1), up(place(c, o1), y1), up(place(c, o0), y0)]
            if rib:
                n = np.cross(np.subtract(v[1], v[0]), np.subtract(v[3], v[0]))
                k = 0.28 / rib
                h = float(np.hypot(o1 - o0, y1 - y0))
                b.add(v, np.tile(n / np.linalg.norm(n), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(a * k, 0), (a * k, h), (c * k, h), (c * k, 0)], **kw)
            else:
                b.flat(v, [(0, 1, 2, 3)], **kw)
    return b


def ends(b, s, outline, first=True, **kw):
    """Closes a sweep: the section seen from its left-field end (first) or its right-field end."""
    v = [up(bowl(s, o), y) for o, y in outline]
    f = tuple(range(len(v)))
    n = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
    along = np.subtract(up(bowl(s + 0.5), 0), up(bowl(s), 0))
    b.flat(v, [f if (np.dot(n, along) < 0) == first else f[::-1]], **kw)
    return b


# The field ------------------------------------------------------------------------------------------------------------
HOME = np.array([-42.5, -18.2])
F1, F3 = np.array([0.99756, -0.06976]), np.array([0.06976, 0.99756])  # towards first and third base
BASE = 27.43
MOUND = HOME + (F1 + F3) / np.sqrt(2) * 18.44
SQUARE = 6.1  # width of the mower's stripes
DIRT = {"color": (156, 116, 90)}
# Corners of the wall round the outfield, from the left-field end of the seats to the right-field end, and the height of its
# top from each corner to the next. Where it holds back a lawn the top climbs with the grass.
WALLS = [(-49.1, 47.1), (-47.9, 46.9), (-46.4, 55.4), (-41.1, 58.9), (-40.8, 62.9), (-40.5, 66.4), (-40.2, 69.4), (-39.9, 73.4), (-39.5, 78.1), (10.6, 79.6), (13.1, 78.8), (21.4, 72.3), (38.6, 72.0), (42.4, 69.6),
         (63.0, 46.5), (63.0, 39.9), (63.7, 20.3), (64.6, 14.4), (61.2, 8.0), (57.9, -11.8), (55.6, -22.6), (52.6, -27.6), (48.0, -31.2), (39.5, -34.3)]
TOPS = [(-1.4, -1.4), (-1.4, -1.4), (-1.4, -1.4), (-1.4, -1.0), (-1.0, -0.5), (-0.5, 0.35), (0.35, 1.0), (1.0, 2.25), (2.25, 2.1), (2.1, 2.1), (2.1, -0.1), (-0.1, -0.1), (-0.1, -0.1),
        (-0.1, -0.1), (-0.1, -0.1), (-0.2, -0.3), (-0.3, -0.3), (-0.4, -0.4), (-0.4, -0.4), (-0.4, -0.5), (-0.5, -0.6), (-0.7, -0.8), (-0.8, -1.2)]


def along(s, t):
    """Plan point s metres along the first foul line and t along the other."""
    return HOME + F1 * s + F3 * t


def field_plan():
    """Dirt of the infield, warning track, chalk and grass."""
    line = [tuple(bowl(s)) for s in stations(0, END)]
    ground = Polygon([*line, *WALLS[::-1]]).buffer(0)
    disc = lambda p, r, n=10: shapely.Point(*p).buffer(r, quad_segs=n)
    # Dirt of the infield: a circle round the mound cut off along the foul lines, less the grass square.
    wedge = Polygon([along(-1.6, -1.6), along(60, -1.6), along(60, 60), along(-1.6, 60)])
    skin = disc(MOUND, 28.96, 16).intersection(wedge).difference(Polygon([along(q, r) for q, r in ((0.9, 0.9), (BASE - 1.8, 0.9), (BASE - 1.8, BASE - 1.8), (0.9, BASE - 1.8))]))
    for q, r in ((0, 0), (BASE, 0), (BASE, BASE), (0, BASE)):
        skin = skin.union(disc(along(q, r), 3.96).intersection(wedge if (q, r) != (0, 0) else ground))
    for q, r in (((BASE + 3, -1.6), (60, 0.9)), ((-1.6, BASE + 3), (0.9, 60))):  # no dirt along the lines past the bases
        skin = skin.difference(Polygon([along(q[0], q[1]), along(r[0], q[1]), along(*r), along(q[0], r[1])]).difference(disc(MOUND, 28.96, 16)))
    skin = skin.union(disc(MOUND, 2.74))
    inner = ground.buffer(-4.6, join_style="mitre")
    track = ground.difference(inner)
    chalk = []
    for d, o, n in ((F1, F3, 97.9), (F3, F1, 97.0)):
        a, c = HOME + d * 1.0, HOME + d * n
        chalk.append(Polygon([a, c, c - o * 0.12, a - o * 0.12]))
    for side in (-1, 1):  # batter's boxes
        w = (F1 - F3) / np.sqrt(2) * side
        f = (F1 + F3) / np.sqrt(2)
        q = lambda x, y: HOME + w * x + f * y
        chalk.append(Polygon([q(0.37, -0.9), q(1.6, -0.9), q(1.6, 0.95), q(0.37, 0.95)]).buffer(0).boundary.buffer(0.05, cap_style="flat", join_style="mitre"))
    chalk = shapely.union_all(chalk).intersection(ground)
    return skin.difference(chalk), track.difference(chalk).difference(skin), chalk, inner.difference(skin).difference(chalk)


def mown(shape):
    """Cuts part of the field into squares lined up with the bases. For each its plan, the tone of grass mown both ways, and
    the corner towards the plate."""
    tones = [(58, 86, 42), (66, 95, 48), (76, 106, 56)]
    for i in range(-4, 22):
        for j in range(-4, 22):
            c = Polygon([along(SQUARE * (i + p), SQUARE * (j + q)) for p, q in ((0, 0), (1, 0), (1, 1), (0, 1))]).intersection(shape)
            if not c.is_empty:
                yield c, tones[i % 2 + j % 2], along(SQUARE * i, SQUARE * j)


def field(S):
    b = S.b
    skin, track, chalk, turf = field_plan()
    kw = {"ao": 0.97}
    lid(b, skin, FIELD + 0.1, **DIRT, **kw)
    lid(b, track, FIELD + 0.1, color=(132, 88, 76), **kw)
    lid(b, chalk, FIELD + 0.1, color=(206, 204, 198), **kw)
    for c, tone, _ in mown(turf):
        lid(b, c, FIELD + 0.1, color=tone, mat=TURF)
    b.lathe([(2.7, 0), (0.9, 0.24), (0.0, 0.26)], center=up(MOUND, FIELD + 0.1), sides=20, color=(150, 108, 84))
    d = S.d
    turn = np.arctan2(-F1[1], F1[0])
    white = {"color": (226, 224, 218), "mat": MATTE}
    d.box(up(MOUND, FIELD + 0.38), (0.15, 0.04, 0.6), yaw=turn - np.pi / 4, **white)
    for q, r in ((BASE - 0.2, 0.2), (BASE, BASE), (0.2, BASE - 0.2)):
        d.box(up(along(q, r), FIELD + 0.15), (0.45, 0.12, 0.45), yaw=turn, **white)
    d.box(up(HOME, FIELD + 0.12), (0.43, 0.04, 0.43), yaw=turn, **white)
    for k, tag in ((97.9, "322"), (97.0, "319")):  # foul poles, yellow with their mesh wing
        p = HOME + (F1 if tag == "322" else F3) * k
        b.tube([up(p, FIELD), up(p, 12.5)], 0.14, sides=6, color=(226, 184, 40), mat=PAINT)
        q = HOME + (F1 if tag == "322" else F3) * (k - 0.9)
        b.flat([up(q, 1.0), up(p, 1.0), up(p, 12.3), up(q, 12.3)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(210, 170, 40), mat=LATTICE)


# Heights of the grass banks above the park's zero: first post, then rows to the north, four metres apart both ways. Posts
# beyond the wall go on with the slope, so that the grass meets the wall at the right height.
LEFT_BANK = ((-68, 44), [(1.8, 1.0, 0.1, -0.8, -1.6, -2.3, -2.6, -2.8), (2.1, 1.2, 0.4, -0.5, -1.4, -2.0, -2.5, -2.8), (2.3, 1.5, 0.5, -0.4, -1.3, -2.0, -2.5, -2.8), (2.3, 1.6, 0.7, -0.3, -1.1, -1.8, -2.3, -2.6),
                         (2.3, 2.0, 0.9, 0.0, -0.7, -1.4, -1.8, -2.1), (2.3, 2.2, 1.3, 0.6, -0.1, -0.8, -1.2, -1.4), (2.3, 2.3, 2.1, 1.2, 0.6, 0.0, -0.3, -0.4), (2.3, 2.3, 2.3, 2.0, 1.4, 0.8, 0.6, 0.6),
                         (2.3, 2.3, 2.3, 2.3, 2.1, 1.7, 1.6, 1.6), (2.3, 2.3, 2.3, 2.3, 2.3, 2.3, 2.3, 2.3)])
RIGHT_BANK = ((36, -56), [(1.7, 2.3, 2.3, 2.3, 2.3, 2.3, 2.3, 2.3, 2.3, 2.3), (1.4, 2.1, 2.3, 2.3, 2.3, 2.3, 2.3, 2.3, 2.3, 2.3), (0.9, 1.1, 1.4, 1.6, 1.9, 2.3, 2.3, 2.3, 2.3, 2.3), (0.0, 0.2, 0.4, 0.6, 1.0, 1.5, 2.3, 2.3, 2.3, 2.3),
                          (-0.9, -0.7, -0.5, -0.2, 0.2, 0.7, 1.4, 2.3, 2.3, 2.3), (-1.7, -1.5, -1.2, -0.9, -0.5, 0.0, 0.7, 1.5, 2.3, 2.3), (-2.4, -2.1, -1.8, -1.4, -1.0, -0.5, 0.2, 0.9, 1.9, 2.3), (-2.7, -2.5, -2.2, -1.8, -1.3, -0.8, -0.2, 0.6, 1.5, 2.3),
                          (-2.8, -2.6, -2.4, -2.0, -1.5, -1.0, -0.4, 0.3, 1.2, 2.3), (-2.8, -2.6, -2.4, -2.1, -1.7, -1.2, -0.7, 0.0, 0.9, 2.3)])


def inset(line, d):
    """The line moved d metres to its right, corners mitred."""
    line = np.asarray(line, float)
    t = np.diff(line, axis=0)
    n = np.stack([t[:, 1], -t[:, 0]], 1) / np.linalg.norm(t, axis=1)[:, None]
    a, c = np.vstack([n[:1], n]), np.vstack([n, n[-1:]])
    return line + (a + c) / (1 + (a * c).sum(1))[:, None] * d


def posts(table):
    """Heights between the posts of a table, for Site.carpet."""
    (u0, v0), rows = table[0], np.array(table[1])

    def level(p):
        x, y = np.clip((p[:, 0] - u0) / 4, 0, rows.shape[1] - 1.001), np.clip((p[:, 1] - v0) / 4, 0, rows.shape[0] - 1.001)
        i, j = x.astype(int), y.astype(int)
        s, t = x - i, y - j
        return (rows[j, i] * (1 - s) + rows[j, i + 1] * s) * (1 - t) + (rows[j + 1, i] * (1 - s) + rows[j + 1, i + 1] * s) * t

    return level


def outfield(S):
    b, d = S.b, S.d
    pad = {"color": (26, 54, 42), "mat": PAINT}
    face = inset(WALLS, 0.15)
    for p, q, p1, q1, (h0, h1) in zip(WALLS, WALLS[1:], face, face[1:], TOPS):
        f, g = S.face(p1, q1), S.face(q, p)  # the side towards the field, the back
        f.poly(Polygon([(0, LOW), (f.n, LOW), (f.n, h1), (0, h0)]), **pad)
        g.poly(Polygon([(0, LOW), (g.n, LOW), (g.n, h0), (0, h1)]), **pad)
        run = f.n > 9 and h0 > -0.35  # what a ball has to clear carries a yellow line
        b.flat([up(p, h0), up(p1, h0), up(q1, h1), up(q, h1)], [(0, 1, 2, 3)], color=(196, 164, 44) if run else pad["color"], mat=PAINT)
        if run:
            f.poly(Polygon([(0, h0 - 0.13), (f.n, h1 - 0.13), (f.n, h1), (0, h0)]), out=0.01, b=d, color=(196, 164, 44), mat=PAINT)
        for s in np.arange(2.44, f.n - 0.6, 2.44):  # joints of the padding
            f.block(s - 0.02, s + 0.02, FIELD + 0.1, h0 + (h1 - h0) * s / f.n - 0.14, 0.015, 0.0, "lrtb", b=d, color=(10, 24, 19), mat=PAINT)
    for i, share, words in ((8, 0.12, "319"), (8, 0.62, "360"), (13, 0.35, "400"), (15, 0.3, "373"), (19, 0.84, "322")):
        f = S.face(face[i], face[i + 1])
        f.text(f.n * share, max(TOPS[i]) - 1.2, words, 0.85, 0.03, font="oswald", weight=600, depth=0.02, color=(226, 190, 52))
    # The low wall in front of the seats, dugouts, and the net behind the plate
    tier(b, 0, END, [(0.0, LOW), (0.0, -0.85), (0.25, -0.85)], **pad)
    for f in dugouts(S):
        f.plane(-3.1, -1.05, color=(14, 18, 18))
        f.block(0, f.n, -1.05, -0.8, 0.35, -2.3, color=(40, 84, 88), mat=PAINT)
        f.rails([-2.2], 0.08, 0.05, b=d, color=(150, 156, 156), mat=METAL)
        f.ribs(np.arange(1.2, f.n, 2.4), -3.1, -0.95, 0.12, 0.08, b=d, color=GREEN, mat=PAINT)
        f.block(0.4, f.n - 0.4, -2.9, -2.45, 0.04, 0.0, b=d, color=(150, 110, 70), mat=WOOD)
    # Grass banks at both ends of the seats, their heights read from the lidar every four metres
    lawn = {"color": (70, 100, 50), "mat": TURF}
    left = [*WALLS[1:9], (-42.0, 77.3), (-50.2, 77.0), (-57.5, 72.8), (-63.5, 64.6), (-66.5, 48.3), (-64.0, 46.2)]
    S.carpet(Polygon(left), 0.05, level=posts(LEFT_BANK), **lawn)
    right = [*WALLS[20:][::-1], (70.6, -22.9), (70.6, -29.0), (67.0, -35.5), (62.0, -42.5), (55.0, -47.3), (47.0, -50.3), (38.4, -52.0)]
    S.carpet(Polygon(right), 0.05, level=posts(RIGHT_BANK), **lawn)
    rail = {"kind": "rails", "color": (32, 42, 40)}
    railing(d, [(*p, 2.35) for p in left[8:13]], 1.0, 2.0, **rail)
    railing(d, [(*p, 2.35) for p in right[4:]], 1.0, 2.0, **rail)
    # Walk north of the field, falling to the east, and the edge of the hill where people sit on the grass
    paved = {"color": (168, 160, 144), "mat": CONCRETE}
    fall = lambda u: np.interp(u, (-66, -46, -38, -30, -20, -10, 0, 10, 30, 50, 58, 66, 72), (2.35, 2.3, 2.2, 2.1, 1.9, 1.75, 1.55, 1.35, 1.2, 1.1, 0.9, 0.8, 0.45))
    hill = lambda u: np.interp(u, (-66, -46, -38, -30, -22, -14, -6, 2, 8), (3.9, 3.9, 3.7, 3.5, 3.3, 3.0, 2.5, 1.9, 1.5))
    walk = [(-66, 78.5), (-50.2, 77.0), (-42, 77.3), WALLS[8], WALLS[9], WALLS[10], (21.4, 72.5), (21.6, 80.8), (45.0, 80.9), (45.0, 73.0), (48.5, 74.6), (50, 81.0), (72, 81.2), (72, 84.5), (8, 84.5), (8, 82.6), (-66, 82.6)]
    S.carpet(Polygon(walk), 0.0, level=lambda p: fall(p[:, 0]), **paved)
    us = [-66, -46, -38, -30, -22, -14, -6, 2, 8]
    for u0, u1 in zip(us, us[1:]):
        f = S.face((u0, 82.5), (u1, 82.5))
        f.poly(Polygon([(0, fall(u0) - 0.4), (f.n, fall(u1) - 0.4), (f.n, hill(u1)), (0, hill(u0))]), color=(150, 144, 132), mat=CONCRETE)
        b.flat([up((u0, 82.5), hill(u0)), up((u1, 82.5), hill(u1)), up((u1, 84.4), hill(u1) + 0.1), up((u0, 84.4), hill(u0) + 0.1)], [(0, 1, 2, 3)], **lawn)
    railing(d, [(u, 78.45 + 0.03 * (u + 39), float(fall(u))) for u in range(-39, 11, 7)] + [(13.6, 79.2, 1.33), (21.3, 73.2, 1.27), (21.3, 81.0, 1.27), (45.2, 81.1, 1.12), (45.2, 74.0, 1.12)], 1.05, 2.4, **rail)
    # Bullpens between fence and walk
    pen = Polygon([WALLS[11], WALLS[12], WALLS[13], (45.0, 72.6), (45.0, 80.8), (21.5, 80.8)])
    lid(b, pen, -1.28, color=(74, 104, 54), mat=TURF)
    for p, q in (((21.5, 72.6), (21.5, 80.8)), ((21.5, 80.8), (45.0, 80.8)), ((45.0, 80.8), (45.0, 72.6))):
        f = S.face(p, q)
        f.poly(Polygon([(0, -1.6), (f.n, -1.6), (f.n, fall(q[0])), (0, fall(p[0]))]), color=(120, 116, 106), mat=CONCRETE)
    for u in (25.0, 37.5):
        lid(b, rect(u - 3.4, 74.2, u + 3.4, 79.4), -1.22, color=(150, 106, 84))
        for v in (75.0, 78.6):
            b.lathe([(1.3, 0), (0.4, 0.2), (0, 0.22)], center=(u - 2, -1.22, -v), sides=12, color=(156, 114, 90))
    # Batter's eye: planted slope, dark wall, evergreens
    slope = [WALLS[13], WALLS[14], (67.5, 52.0), (48.5, 74.5)]
    b.flat([up(p, y) for p, y in zip(slope, (-0.2, -0.2, 1.7, 1.7))], [(0, 1, 2, 3)], **lawn)
    f = S.face((63.4, 58.4), (49.6, 74.2))
    f.block(0, f.n, 0.2, 5.4, 0.25, -0.6, color=(20, 34, 30), mat=PAINT)
    f = S.face((67.0, 52.8), (48.7, 74.2))
    for k, s in enumerate(np.linspace(1.5, f.n - 1.5, 11)):
        h = 3.6 + 0.9 * ((k * 7) % 5) / 4
        shrub(b, f.at(s, 1.2, 0.6 + 0.5 * (k % 2)), [(0.3, 0), (1.0, 0.3), (1.14, 0.9), (0.98, h * 0.45), (0.64, h * 0.72), (0.27, h * 0.92), (0.0, h)], 9, (38, 56, 34), 0.09, k)
    # Terraces with tables above the right-field wall
    edge = [((61.6, 8.4), (74.5, 9.0)), ((58.2, -12.0), (73.0, -10.5)), ((56.2, -21.8), (71.0, -21.0))]
    levels, n = np.linspace(-1.0, 2.3, 5), 5
    for (a0, a1), (c0, c1) in zip(edge, edge[1:]):
        a0, a1, c0, c1 = map(np.array, (a0, a1, c0, c1))
        for k in range(n):
            p, q = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
            r, s = c0 + (c1 - c0) * k / n, c0 + (c1 - c0) * (k + 1) / n
            y = levels[k]
            b.flat([up(p, y), up(r, y), up(s, y), up(q, y)], [(0, 1, 2, 3)], color=TREAD, mat=CONCRETE)
            b.flat([up(r, y - 0.85), up(p, y - 0.85), up(p, y), up(r, y)], [(3, 2, 1, 0)], color=(120, 116, 108), mat=CONCRETE)
            L = float(np.linalg.norm(r - p))
            for t in np.arange(2.0, L - 1.5, 3.1):
                m = (p + q) / 2 + (r - p) / L * t
                yaw = float(np.arctan2(-(r - p)[1], (r - p)[0]))
                d.box(up(m, y + 0.72), (1.7, 0.05, 0.75), yaw=yaw, color=(40, 46, 46), mat=PAINT)
                d.box(up(m, y + 0.36), (0.12, 0.72, 0.12), yaw=yaw, color=(40, 46, 46), mat=PAINT, skip=("-y", "+y"))
                for e in (-0.62, 0.62):
                    o = (q - p) / np.linalg.norm(q - p) * e
                    d.box(up(m + o, y + 0.44), (1.6, 0.06, 0.32), yaw=yaw, color=(34, 40, 40), mat=PAINT)
    # Shade roofs, awnings and tents on the concourse
    canvas = lambda r, y, h, c: b.flat([up(p, y) for p in rect(*r)] + [up(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), y + h)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], color=c, mat=PAINT)
    for r, y, h, c in (((84, -8.3, 95, 4.2), 5.0, 1.5, (24, 96, 104)), ((85, -25, 95.4, -12), 5.6, 2.0, (196, 196, 192)), ((-88.5, 61.5, -78, 72), 9.0, 1.2, (166, 30, 40)), ((-90.5, 33.5, -82, 47.5), 6.0, 2.2, (206, 206, 202))):
        canvas(r, y, h, c)
        for p in rect(*r):
            b.beam(up(p, 2.2), up(p, y + 0.05), 0.16, 0.16, color=DARK, mat=PAINT)
        lid(b, rect(*r), y - 0.02, down=True, color=tuple(int(v * 0.6) for v in c))
    f = S.face((78, -28.8), (94, -28.8))
    for k in range(7):  # brick bleacher steps towards Fourth Street
        f.block(0, 16, 0.8, 2.2 - k * 0.2, 0.9 + k * 1.1, k * 1.1 - 0.2, skip="b", color=WALL, mat=BRICK)


def dugouts(S):
    """The front walls of the two dugouts; their roofs reach 2.3 m back from them."""
    for s0, s1 in ((37.5, 57.5), (S2 + 4.5, S2 + 26.3)):
        q = stations(s0, s1)
        yield S.face(tuple(bowl(q[-1], -0.05)), tuple(bowl(q[0], -0.05)))


def facing_field(rows):
    """Of every seat: its middle, the way out (away from the field) and the way right for somebody down on the field."""
    m, t = rows[:, :2], rows[:, 2:4]
    o = np.stack([t[:, 1], -t[:, 0]], 1)
    o *= np.sign(np.sum(o * (m - (-10.0, 12.0)), 1))[:, None]
    return m, o, np.stack([o[:, 1], -o[:, 0]], 1)


def folded_seats(b, rows):
    """Every seat of the park by itself, folded up. rows: middle (u, v), unit vector along the row, height of the floor."""
    rng = np.random.default_rng(2000)
    m, o, r = facing_field(rows)
    r, y = r * 0.228, rows[:, 4]
    at = lambda q, h: np.stack([q[:, 0], h, -q[:, 1]], 1)
    foot, head, back = m + o * 0.0, m + o * 0.13, m + o * 0.24
    front = np.stack([at(foot - r, y + 0.4), at(foot + r, y + 0.4), at(head + r, y + 0.86), at(head - r, y + 0.86)], 1)
    top = np.stack([at(head - r, y + 0.86), at(head + r, y + 0.86), at(back + r, y + 0.86), at(back - r, y + 0.86)], 1)
    n = np.stack([-o[:, 0], np.full(len(o), 0.28), o[:, 1]], 1)
    n /= np.linalg.norm(n, axis=1)[:, None]
    color = np.clip(np.array(SEAT) * rng.normal(1.08, 0.07, (len(m), 1)), 0, 255)  # sun and spare parts leave no two alike
    k = len(m) * 2
    tri = (np.arange(k)[:, None, None] * 4 + np.array([(0, 1, 2), (0, 2, 3)])).reshape(-1, 3)
    b.add(np.concatenate([front, top]).reshape(-1, 3), np.repeat(np.concatenate([n, np.tile([0, 1.0, 0], (len(m), 1))]), 4, 0), tri, color=np.repeat(np.concatenate([color, color]), 4, 0), mat=PAINT)


def crowd(S, rows):
    """People in the seats, there only while the floodlights burn: close together behind the plate, thinning out towards the
    outfield, in twos and threes. About as many as come on an ordinary evening; who sits where is invented."""
    b = MeshBuilder("ballpark-crowd")
    rng = np.random.default_rng(1901)
    m, o, _ = facing_field(rows)
    party = np.repeat(rng.random(len(rows) // 3 + 1), 3)[:len(rows)]  # neighbours come or stay away together
    share = np.interp(np.linalg.norm(m - HOME, axis=1), [25, 45, 95], [0.5, 0.36, 0.14])
    here = np.flatnonzero((0.75 * party + 0.25 * rng.random(len(rows))) < share)
    pose = rng.integers(0, 10, len(here))
    for k in range(10):
        body = sitting(1 + 0.05 * rng.normal(), 0.05 * rng.normal(), 0.06 * rng.normal())
        for i in here[pose == k]:
            put(b, body, m[i], -o[i], rows[i, 4], [c[rng.integers(len(c))] for c in (SHIRTS, TROUSERS, SKIN, HAIR)])
    S.guests.append((b, 420, "ballpark"))


def stands(S):
    """Seats, the club deck with its suites, the roofs and the steel that carries them."""
    b, d = S.b, S.d
    concrete = {"color": TREAD, "mat": CONCRETE, "ao": 0.9}
    rows, tread, first, rise = 16, 0.9, -2.0, 0.178
    steps = [(0.25, -0.85), (0.25, first)]
    for k in range(rows):
        steps += [(0.25 + tread * k, first + rise * k), (0.25 + tread * (k + 1), first + rise * k)]
    tier(b, 0, END, steps[1:], **concrete)
    back = 0.25 + tread * rows
    tier(b, 3, END, [(back, 0.7), (21, 2.3), (31, 2.3)], color=(84, 82, 78), mat=CONCRETE, ao=0.35)
    tier(b, 3, END, [(31, 2.3), (31, 5.0)], color=(74, 44, 36), mat=BRICK, ao=0.35)
    tier(d, 3, END, [(24, 4.85), (23.4, 4.85)], color=(255, 226, 180), mat=LAMP, light=0.5, prog=WITH_LAMPS)

    places = []

    def seats(s0, s1, out, y):
        """One row of folded seats. From afar a strip that is dark at its foot, so that row stands out from row."""
        tier(b, s0, s1, [(out + 0.42, y + 0.36), (out + 0.56, y + 0.86)], step=2.2, rib=0.5, color=np.array([SHADE, SEAT, SEAT, SHADE]), mat=CORRUGATED, ao=0.85)
        tier(d, s0, s1, [(out + 0.58, y + 0.86), (out + 0.47, y + 0.34)], step=2.2, rib=0.5, color=(20, 40, 33), mat=CORRUGATED, ao=0.7)
        q = np.array([bowl(s, out + 0.36) for s in np.linspace(s0, s1, 12)])
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        n = max(1, int(run[-1] / 0.52))
        m = (np.arange(n) + 0.5) * run[-1] / n
        p, e = (np.stack([np.interp(m + o, run, q[:, i]) for i in (0, 1)], 1) for o in (0.0, 0.05))
        places.append(np.c_[p, (e - p) / np.linalg.norm(e - p, axis=1)[:, None], np.full(n, y)])

    for a, c in zip(AISLES, AISLES[1:]):
        inner = 0 if not (43.2 <= a < 53.8 or S2 + 9 < a < S2 + 20) else 2  # rows lost to the dugouts
        for k in range(inner, rows):
            seats(a + 0.62, c - 0.62, 0.25 + tread * k, first + rise * k)
        for k in range(4):
            if a > 1.5 and c < 174:
                seats(a + 0.62, c - 0.62, back + 0.55 + 0.95 * k, 5.35 + 0.42 * k)
    places = np.concatenate(places)
    roofs = shapely.union_all([Polygon([f.p(0, 0.35), f.p(f.n, 0.35), f.p(f.n, -2.3), f.p(0, -2.3)]).buffer(0.3) for f in dugouts(S)])
    places = places[~(shapely.contains_xy(roofs, places[:, 0], places[:, 1]) & (places[:, 4] < 1))]
    folded_seats(d, places)
    crowd(S, places)
    for a in AISLES[1:-1]:  # hand rails up the middle of the aisles
        for k in (1, 6, 11):
            p = [(*bowl(a, 0.25 + tread * i), first + rise * i) for i in (k, k + 4)]
            d.tube([up(p[0], p[0][2]), up(p[0], p[0][2] + 0.9), up(p[1], p[1][2] + 0.9), up(p[1], p[1][2])], 0.03, sides=5, color=(26, 30, 30), mat=PAINT)
    # Club deck: front with its lit boards, four rows, floor to the outer wall
    deck = back + 0.1
    end = S2 + 82.6
    tier(b, 3, end, [(deck, 4.35), (deck, 6.1), (deck + 0.14, 6.1), (deck + 0.14, 5.35)], color=GREEN, mat=PAINT)
    tier(b, 3, end, [(37, 4.35), (deck, 4.35)], inside=True, color=(60, 66, 62), mat=CONCRETE, ao=0.35)
    steps = [(deck + 0.14, 5.35)]
    for k in range(4):
        steps += [(back + 0.55 + 0.95 * (k + 1), 5.35 + 0.42 * k), (back + 0.55 + 0.95 * (k + 1), 5.35 + 0.42 * (k + 1))]
    tier(b, 3, end, steps, **concrete)
    tier(b, 3, end, [(steps[-1][0], 7.03), (37, 7.03)], inside=True, color=(120, 116, 110), mat=CONCRETE, ao=0.6)
    for s in np.arange(38, 150, 9.6):
        q, r = bowl(s, deck - 0.02), bowl(s + 4.2, deck - 0.02)
        if S1 - 3 < s < S2:
            continue
        S.face(tuple(r), tuple(q)).plane(4.75, 5.75, 0, 4.2, out=0.04, b=d, color=[(196, 200, 204), (168, 52, 44), (58, 92, 140), (204, 180, 90)][int(s) % 4], mat=PAINT)

    def suites(s0, s1, top):
        """Two storeys of glass boxes facing the field."""
        q = stations(s0, s1, 3.0)
        for a, c in zip(q, q[1:]):
            n = max(1, round((c - a) / 4.2))
            for j in range(n):
                p0, p1 = a + (c - a) * j / n, a + (c - a) * (j + 1) / n
                for o, y0, y1 in ((20.0, 7.0, 10.1), (20.8, 10.6, top)):
                    r, l = bowl(p0, o), bowl(p1, o)
                    f = S.face(tuple(l), tuple(r))
                    f.plane(y0, y1, win=dict(bay=4.2, storey=3.2, w=3.9, h=2.7, mull=(1.3, 0), frame=(44, 58, 54), glass=(24, 30, 32), use=OFFICE, blinds=0.15, level=0.016, cool=0.0, seed=0.21), cols=1, rows=1, cell=(int(p0), int(y0)), color=GREEN, mat=PAINT)
        tier(b, s0, s1, [(31, 10.1), (18.9, 10.1), (18.9, 10.6), (20.8, 10.6)][1:], color=DARK, mat=PAINT)
        tier(b, s0, s1, [(20.8, 10.1), (18.9, 10.1)], color=DARK, mat=PAINT, ao=0.5)
        tier(b, s0, s1, [(20.8, top), (31.0, top)], color=DARK)
        tier(b, s0, s1, [(31.0, top), (31.0, 7.0)], color=WALL, mat=BRICK, ao=0.6)
        ends(b, s0, [(20, 7.0), (31, 7.0), (31, top), (20, top)], True, color=WALL, mat=BRICK)
        ends(b, s1, [(20, 7.0), (31, 7.0), (31, top), (20, top)], False, color=WALL, mat=BRICK)
        r = [(*bowl(s, 19.0), 10.6) for s in stations(s0, s1, 3.0)]
        railing(d, r, 0.95, 2.1, "rails", DARK)

    suites(21.5, S2 + 66, 14.4)

    def canopy(s0, s1, line, step=3.2, closed=(True, True)):
        """Standing-seam roof: line is its upper side from the field outwards."""
        kw = {"color": ROOFING, "mat": CORRUGATED}
        tier(b, s0, s1, line, step, rib=0.55, **kw)
        low = [(o, y - 0.35) for o, y in line]
        tier(b, s0, s1, low[::-1], step, color=(52, 66, 64), ao=0.45)
        tier(b, s0, s1, [low[0], line[0]], step, color=GREEN, mat=PAINT)
        tier(b, s0, s1, [line[-1], low[-1]], step, color=GREEN, mat=PAINT)
        for s, first in ((s0, True), (s1, False)):
            ends(b, s, [*low, *line[::-1]], first, color=GREEN, mat=PAINT)
        # Trusses: a post behind the suites, a bottom chord and lacing under the overhang.
        q = [s for s in np.linspace(s0 + 0.4, s1 - 0.4, max(2, round((s1 - s0) / 7.5) + 1))]
        height = lambda o: float(np.interp(o, [x for x, _ in line], [y for _, y in line])) - 0.45
        steel = {"color": GREEN, "mat": PAINT}
        for s in q:
            o0, o1 = line[0][0], line[-1][0]
            at = lambda o, y: up(bowl(s, o), y)
            b.beam(at(21.2, 7.0), at(21.2, height(21.2)), 0.36, 0.36, up=(1, 0, 0), **steel)
            b.beam(at(31.2, 7.0), at(31.2, height(31.2)), 0.36, 0.36, up=(1, 0, 0), **steel)
            tip, root = (o0 + 0.5, height(o0 + 0.5) - 0.4), (21.2, 14.2)
            d.beam(at(*tip), at(*root), 0.2, 0.25, **steel)
            for t0, t1 in ((0.0, 0.33), (0.33, 0.66), (0.66, 1.0)):
                p = lambda t: tip[0] + (root[0] - tip[0]) * t
                y = lambda t: tip[1] + (root[1] - tip[1]) * t
                d.beam(at(p(t1), y(t1)), at(p(t0), height(p(t0))), 0.12, 0.12, **steel)
                d.beam(at(p(t1), y(t1)), at(p(t1), height(p(t1))), 0.12, 0.12, up=(1, 0, 0), **steel)
            for o in (24.6, 28.0):
                d.beam(at(21.2 if o < 26 else 31.2, 14.5), at(o, height(o)), 0.14, 0.14, **steel)
            d.beam(at(o0 + 0.3, height(o0 + 0.3)), at(o1 - 0.3, height(o1 - 0.3)), 0.16, 0.3, **steel)
        for o in np.linspace(line[0][0] + 0.6, line[-1][0] - 0.6, 7):
            tier(d, s0, s1, [(o + 0.1, height(o) + 0.02), (o - 0.1, height(o) + 0.02)], step, color=GREEN, mat=PAINT, ao=0.5)

    high = [(11.8, 21.3), (28.0, 19.9), (33.5, 18.6), (36.6, 18.4)]
    low3 = [(17.2, 15.9), (27.3, 20.0), (33.6, 18.4)]
    low1 = [(18.9, 15.4), (28.4, 20.0), (36.2, 17.3)]
    canopy(21.0, 37.4, [(o, y) for o, y in high])
    canopy(37.4, 66.5, low3)
    canopy(66.5, S2 - 5.5, [(12.6, 21.2), (27.0, 20.1), (36.4, 17.2)], 3.2)
    canopy(S2 - 5.5, S2 + 47.6, low1)
    canopy(S2 + 47.6, S2 + 65.8, [(13.0, 21.1), (27.8, 20.0), (36.8, 17.6)])


def windows(S, f, s0, s1, floors, out=0.0, bay=6.6, seed=0.4, y0=LOW):
    """Brick wall of the ballpark: tall openings with green steel sash between piers, a stone course at each floor."""
    n = max(1, round((s1 - s0) / bay))
    w = (s1 - s0) / n
    holes, panes = [], []
    for k in range(n):
        m = s0 + (k + 0.5) * w
        for a, c in floors:
            holes.append(box(m - w * 0.33, a, m + w * 0.33, c))
    f.cut(holes, y0, floors[-1][1] + 1.0, s0, s1, out, 0.5, behind=dict(win=dict(bay=1.6, storey=1.5, w=1.5, h=1.4, mull=(0.75, 0.7), bar=0.06, frame=(44, 62, 56), glass=(26, 32, 34), use=OFFICE, blinds=0.1, level=0.012, cool=0.0, seed=seed), color=(40, 58, 52)), color=WALL, mat=BRICK)
    f.ribs([s0 + k * w for k in range(1, n)], y0, floors[-1][1] + 0.6, 0.9, out + 0.22, out, color=WALL, mat=BRICK)
    for a, _ in floors[1:]:
        f.rails([a - 0.75], 0.3, out + 0.12, s0, s1, out, skip="b", color=CAP, mat=STONE)
    return f


def pavilion(S, r, top, floors, seed=0.5, roof_y=None):
    """Brick block that stands out of the long walls, with a stone cap."""
    for i, f in enumerate(S.faces(r)):
        windows(S, f, 0, f.n, floors, bay=max(3.6, min(6.6, f.n / max(1, round(f.n / 5.5)))), seed=seed + i * 0.07)
        f.plane(floors[-1][1] + 1.0, top, color=WALL, mat=BRICK)
        f.rails([floors[-1][1] + 0.9], 0.4, 0.14, color=CAP, mat=STONE)
    q = rect(*r)
    sweep(S.b, q, [(0, -0.5), (0.35, -0.3), (0.42, 0.0), (0.42, 0.18), (-0.4, 0.18), (-0.4, -0.1)], top, color=CAP, mat=STONE)
    lid(S.b, grow(q, -0.4), top - 1.0, color=(112, 116, 118))
    upright(S.b, grow(q, -0.4), top - 1.0, top + 0.1, inward=True, color=WALL, mat=BRICK)


def outside(S):
    """The brick fronts to Union Avenue and to the plaza, and the low clubhouse block towards Fourth Street."""
    b, d = S.b, S.d
    three = [(0.6, 3.6), (5.0, 8.0), (9.2, 11.6)]
    f = S.face((-94, 36.5), (-94, -38))
    windows(S, f, 0, f.n, [(2.6, 5.4), (6.9, 11.4)], seed=0.31)
    f = S.face((-94, -46), (-94, -64.3))
    windows(S, f, 0, f.n, [(2.6, 5.4), (6.9, 11.2)], seed=0.33)
    f = S.face((-83, -74.3), (-73, -74.3))
    windows(S, f, 0, f.n, three, seed=0.35)
    for a, c in ((-65, -44), (-36, 19.5)):
        f = S.face((a, -72), (c, -72))
        windows(S, f, 0, f.n, three, seed=0.37)
        f.rails([12.6], 0.3, 0.2, back=-0.4, color=CAP, mat=STONE)
    S.face((-94, 36.5), (-94, -38)).rails([12.4], 0.3, 0.2, back=-0.4, color=CAP, mat=STONE)
    S.face((-79, 37.5), (-94, 37.5)).plane(LOW, 11.6, color=WALL, mat=BRICK)
    lid(b, rect(-94, 27, -79, 37.5), 11.4, color=(120, 122, 120))
    lid(b, [(-94, -46), (-87.5, -47), (-72.5, -62.5), (-73, -74.3), (-83, -74.3), (-83, -64.3), (-94, -64.3)], 12.45, color=(172, 162, 146))
    tall = [(0.8, 3.8), (5.2, 9.4), (11.0, 15.2)]
    pavilion(S, (-96, -46, -88.2, -38), 18.0, [(2.7, 5.2), (6.6, 10.0), (11.4, 15.0)], 0.5)
    pavilion(S, (-95.6, -77.2, -83, -64.4), 18.2, tall, 0.52)
    pavilion(S, (-73, -75.9, -65, -64), 17.8, tall, 0.54)
    pavilion(S, (-44, -75.2, -36, -69), 17.8, tall, 0.56)
    pavilion(S, (19.6, -74, 27.4, -66), 18.6, tall, 0.58)
    pavilion(S, (27.4, -71.4, 37, -62.6), 16.9, [(0.8, 3.8), (5.2, 9.4), (11.0, 14.6)], 0.6)
    pavilion(S, (37, -73.2, 45.2, -61), 18.6, tall, 0.62)
    # Flat roofs that close the corners between the towers and the round roof
    flat = Polygon(rect(-65, -72.3, -44, -60)).difference(shapely.Point(TURN).buffer(RADIUS + 36.2))
    lid(b, flat, 16.9, color=ROOFING, mat=PAINT)
    lid(b, flat, 16.5, down=True, color=(52, 66, 64), ao=0.5)
    S.face((-65, -72.3), (-44, -72.3)).plane(16.4, 16.95, color=GREEN, mat=PAINT)
    solid(b, rect(20, -66.4, 27.8, -61.4), 8.0, 16.9, color=WALL, mat=BRICK, top_kw=dict(color=(112, 116, 118), mat=MATTE))
    # Upper terrace in right field, open to the sky
    tier(b, S2 + 66, S2 + 82.6, [(19, 8.3), (28.6, 8.3)], color=(150, 146, 136), mat=CONCRETE)
    railing(d, [(*bowl(S2 + 82.5, o), 8.3) for o in (15, 28.5)], 1.05, 2.0, "rails", DARK)
    ends(b, S2 + 82.6, [(14.8, 2.3), (28.6, 2.3), (28.6, 8.3), (19, 8.3), (14.8, 5.3)], False, color=WALL, mat=BRICK)
    # Clubhouse and shops
    ring = [(45.2, -71.3), (92, -71.3), (92, -37), (77.4, -37), (77.4, -44.2), (73, -44.2), (73, -50.6), (66.4, -50.6), (66.4, -55.8), (59.8, -55.8), (59.8, -60), (45.2, -60)]
    for i, f in enumerate(S.faces(ring)):
        if f.n > 3:
            windows(S, f, 0, f.n, [(0.6 if i < 2 else 2.9, 3.8 if i < 2 else 5.4), (4.9, 7.2)] if i < 2 else [(2.9, 6.4)], bay=5.4, seed=0.7 + 0.02 * i)
        f.plane(8.2 if i < 2 else 7.4, 8.9, color=WALL, mat=BRICK)
        if f.n <= 3:
            f.plane(LOW, 8.9, color=WALL, mat=BRICK)
        f.rails([8.3], 0.25, 0.16, color=CAP, mat=STONE)
    roof(b, ring, 8.1, 0.8, color=(104, 110, 118), wall=WALL, mat=BRICK, coping=CAP)
    equipment(d, rect(80, -58, 91, -39), 8.1, seed=5, density=2.2)
    equipment(d, rect(48, -70, 78, -61), 8.1, seed=6, density=1.0)


def light_towers(S):
    """Three gates of black steel over the stands, four slim poles behind the outfield. Their lamps burn on game nights
    only; the glare around them and the light on the grass come from the city's own floodlights in the same places."""
    b, d = S.b, S.d
    middle = np.array([8.0, 12.0])
    steel = {"color": (30, 35, 36), "mat": PAINT}
    glass = {"color": (226, 228, 230), "mat": LAMP, "light": 0.3, "prog": SHOW}
    for (u, v), top, foot in (((-88.7, 24.0), 45.0, 11.0), ((-37.0, -63.1), 45.0, 12.0), ((31.6, -61.3), 45.4, 16.5)):
        look = middle - (u, v)
        look /= np.linalg.norm(look)
        if abs(look[0]) > abs(look[1]):
            look = np.array([np.sign(look[0]), 0.0])
        else:
            look = np.array([0.0, np.sign(look[1])])
        side = np.array([look[1], -look[0]])
        at = lambda s, o, y: up(np.array([u, v]) + side * s + look * o, y)
        for e in (-1, 1):  # each leg is a ladder of four posts, splayed towards the foot
            for o0, o1 in ((-1.9, -1.0), (1.9, 1.0)):
                for w in (-0.75, 0.75):
                    b.beam(at(e * 4.1 + w, o0, foot), at(e * 4.1 + w, o1, top - 6.5), 0.24, 0.24, up=(1, 0, 0), **steel)
            y = np.linspace(foot, top - 6.5, 9)
            for k in range(8):
                o = lambda q: 1.9 - 0.9 * (q - foot) / (top - 6.5 - foot)
                z = 1 if k % 2 else -1
                for w in (-0.75, 0.75):
                    b.beam(at(e * 4.1 + w, -o(y[k]) * z, y[k]), at(e * 4.1 + w, o(y[k + 1]) * z, y[k + 1]), 0.12, 0.12, **steel)
                for f in (-1, 1):
                    d.beam(at(e * 4.1 - 0.75, f * o(y[k]), y[k]), at(e * 4.1 + 0.75, f * o(y[k + 1]), y[k + 1]), 0.1, 0.1, **steel)
                    b.beam(at(e * 4.1 - 0.75, f * o(y[k + 1]), y[k + 1]), at(e * 4.1 + 0.75, f * o(y[k + 1]), y[k + 1]), 0.14, 0.14, **steel)
        for y0 in (foot + 9, top - 9.4, top - 6.6):
            for o in (-1.2, 1.2):
                b.beam(at(-3.4, o, y0), at(3.4, o, y0), 0.2, 0.3, **steel)
        arch = [at(3.35 * np.cos(a), 0, top - 12.6 + 3.1 * np.sin(a)) for a in np.linspace(0, np.pi, 11)]
        for p, q in zip(arch, arch[1:]):
            b.beam(p, q, 0.24, 0.24, **steel)
        # Rack: six rows of floodlights in a black frame
        for k in range(7):
            b.beam(at(-5.2, 0.7, top - 6.3 + k), at(5.2, 0.7, top - 6.3 + k), 0.1, 0.16, **steel)
        for s in (-5.2, -2.6, 0, 2.6, 5.2):
            b.beam(at(s, 0.6, top - 6.5), at(s, 0.6, top), 0.16, 0.16, up=(1, 0, 0), **steel)
            d.beam(at(s, -1.0, top - 6.5), at(s, 0.5, top - 0.6), 0.12, 0.12, **steel)
        yaw = float(np.arctan2(look[0], look[1]))
        for k in range(6):
            for s in np.linspace(-4.8, 4.8, 10):
                d.box(at(s, 0.98, top - 5.8 + k), (0.62, 0.62, 0.5), yaw=yaw, skip=("-z",), color=(40, 44, 45), mat=PAINT)
                p = at(s, 1.24, top - 5.8 + k)
                n = (look[0], 0.0, -look[1])
                r = (side[0], 0.0, -side[1])
                d.flat([np.add(p, np.multiply(r, -a * 0.28)) + (0, c * 0.28, 0) + np.multiply(n, 0.0) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3), (3, 2, 1, 0)], **glass)
    for (u, v), top, foot in (((-55.6, 75.3), 43.0, 0.0), ((50.2, 77.3), 41.2, 0.0), ((71.1, 55.2), 40.0, 0.0), ((99.1, -5.3), 40.6, 0.0)):
        p = np.array([u, v])
        look = (middle - p) / np.linalg.norm(middle - p)
        side = np.array([look[1], -look[0]])
        yaw = float(np.arctan2(look[0], look[1]))
        b.tube([up(p, foot - 1.5), up(p, foot + 12), up(p, top)], [0.42, 0.34, 0.2], sides=8, color=(150, 156, 160), mat=METAL)
        for k in range(7):
            y = top - 0.4 - k * 0.95
            b.beam(up(p - side * 3.4 + look * 0.3, y), up(p + side * 3.4 + look * 0.3, y), 0.1, 0.14, color=(120, 126, 130), mat=METAL)
            for s in np.linspace(-3.1, 3.1, 7):
                c = p + side * s + look * 0.62
                d.box(up(c, y + 0.1), (0.56, 0.52, 0.44), yaw=yaw, color=(150, 154, 156), mat=METAL)
                e, g = side * 0.23, look * 0.24
                d.flat([up(c + e + g, y - 0.1), up(c - e + g, y - 0.1), up(c - e + g, y + 0.3), up(c + e + g, y + 0.3)], [(0, 1, 2, 3), (3, 2, 1, 0)], **glass)
        d.box(up(p - look * 0.5, top - 3.2), (1.6, 0.08, 1.2), yaw=yaw, color=(120, 126, 130), mat=METAL)


def scoreboard(S):
    """Tower of brick and steel in right field with the video board, the line score below it and a clock on top."""
    b, d = S.b, S.d
    steel = {"color": GREEN, "mat": PAINT}
    f = S.face((87, 30.2), (87, 11.2))  # towards the plate
    for s in (0.6, 4.6, 14.4, 18.4):
        for o in (0.0, -4.0):
            b.beam(f.at(s, LOW, o), f.at(s, 24, o), 0.5, 0.5, up=(1, 0, 0), **steel)
    for y in (7.0, 12.4, 23.6):
        for s0, s1 in ((0.6, 4.6), (14.4, 18.4)):
            b.beam(f.at(s0, y, -4), f.at(s1, y - 5, -4), 0.2, 0.2, **steel)
        for s in (0.6, 18.4):
            b.beam(f.at(s, y, 0), f.at(s, y, -4), 0.3, 0.3, **steel)
    f.block(-0.2, 19.2, LOW, 2.2, 0.6, -5.0, color=WALL, mat=BRICK)
    f.block(-0.4, 19.4, 2.2, 2.5, 0.8, -5.2, color=CAP, mat=STONE)
    dark = {"color": (22, 24, 26), "mat": PAINT}
    f.block(0.0, 19.0, 3.4, 7.6, 0.5, -0.8, **dark)
    f.block(0.0, 19.0, 8.0, 18.6, 0.5, -0.8, **dark)
    f.block(0.0, 19.0, 19.0, 23.8, 0.5, -0.8, color=(28, 50, 42), mat=PAINT)
    f.plane(8.5, 18.1, 0.6, 18.4, out=0.52, color=(30, 30, 32), mat=SCREEN, light=0.9, prog=SHOW)
    f.text(9.5, 20.2, "AUTOZONE PARK", 1.9, 0.56, b=b, font="rokkitt", weight=700, spacing=0.12, depth=0.12, color=RED, mat=PAINT)
    for k in range(3):  # line score: visitors and Redbirds by innings
        for i in range(12):
            f.block(6.2 + i * 1.0, 6.95 + i * 1.0, 4.0 + k * 1.1, 4.8 + k * 1.1, 0.56, 0.5, b=d, skip="b", color=(42, 52, 48), mat=PAINT)
    f.text(3.1, 5.2, "GUEST", 0.6, 0.52, font="oswald", weight=600, color=(220, 220, 212))
    f.text(3.1, 4.1, "REDBIRDS", 0.6, 0.52, font="oswald", weight=600, color=(220, 220, 212))
    f.block(6.6, 12.4, 23.8, 25.0, 0.3, -0.8, **steel)
    c = f.at(9.5, 27.9, 0.0)
    for o, r, col in ((0.0, 2.7, RED), (0.12, 2.35, (226, 224, 214))):
        f.disc(9.5, 27.9, r, 0.3 + o, 28, b, color=col, mat=PAINT)
        S.face(f.p(f.n, -0.6), f.p(0, -0.6)).disc(9.5, 27.9, r, 0.05 + o, 28, b, color=col, mat=PAINT)
    for k in range(12):
        a = k * np.pi / 6
        f.block(9.5 + np.sin(a) * 2.0 - 0.07, 9.5 + np.sin(a) * 2.0 + 0.07, 27.9 + np.cos(a) * 2.0 - 0.18, 27.9 + np.cos(a) * 2.0 + 0.18, 0.5, 0.2, b=d, color=(30, 30, 30))
    d.beam(f.at(9.5, 27.9, 0.52), f.at(8.6, 29.2, 0.52), 0.16, 0.05, color=(24, 24, 24))
    d.beam(f.at(9.5, 27.9, 0.54), f.at(10.6, 29.5, 0.54), 0.1, 0.05, color=(24, 24, 24))
    for s in (7.2, 11.8):
        b.beam(f.at(s, 25, -0.3), f.at(9.5 + (s - 9.5) * 0.5, 26.4, -0.3), 0.18, 0.18, **steel)
    lid(b, [f.p(-0.6, 1.0), f.p(19.6, 1.0), f.p(19.6, -5.4), f.p(-0.6, -5.4)][::-1], 24.4, color=ROOFING, mat=PAINT)
    # The long board on the left-field side
    g = S.face((-41.9, 59.6), (-40.4, 78.6))
    g = S.face(g.p(g.n), g.p(0))
    g.block(0, g.n, -2.6, 1.9, 0.35, -0.3, **dark)
    g.plane(-2.0, 1.6, 0.3, g.n - 0.3, out=0.37, color=(30, 30, 32), mat=SCREEN, light=0.7, prog=SHOW)


def ticket_house(S, f, y0, plaza, steel, pale):
    """One wall of a ticket house: windows with a shelf of steel over them to the street, door and poster to the plaza."""
    b, d = S.b, S.d
    if not plaza:
        k = max(1, round(f.n / 2.6))
        f.cut([box(s - 0.8, 1.05 + y0, s + 0.8, 2.6 + y0) for s in spread(0, f.n, k, ends=False)], LOW, y0 + 4.2, depth=0.3, color=WALL, mat=BRICK, behind=dict(win=dict(bay=1.6, storey=1.55, w=1.6, h=1.55, mull=(0.8, 0), frame=(40, 60, 54), use=OFFICE + ONE_ROOM, shop=True, level=0.02), color=(40, 58, 52)))
        f.block(-0.5, f.n + 0.5, y0 + 3.0, y0 + 3.14, 1.0, **steel)
        return
    door, sheet = f.n * 0.2, f.n * 0.63
    f.cut([box(door - 0.55, y0 - 0.2, door + 0.55, y0 + 2.25), box(sheet - 1.35, y0 + 0.75, sheet + 1.35, y0 + 3.35)], LOW, y0 + 4.2, depth=0.16, behind=dict(color=(26, 34, 32), mat=PAINT), color=WALL, mat=BRICK)
    f.plane(y0 + 0.87, y0 + 3.23, sheet - 1.23, sheet + 1.23, out=-0.1, b=b, color=(52, 74, 70), mat=PAINT)
    f.plane(y0 + 1.9, y0 + 2.9, sheet - 0.95, sheet + 0.95, out=-0.08, b=d, color=(190, 182, 160), mat=PAINT)
    f.plane(y0 + 1.1, y0 + 1.65, sheet - 0.95, sheet + 0.95, out=-0.08, b=d, color=(134, 120, 92), mat=PAINT)
    for s in (sheet - 1.75, sheet + 1.75):  # pale posts that carry the lamps
        f.block(s - 0.07, s + 0.07, y0, y0 + 3.55, 0.12, b=b, **pale)
        d.lathe([(0.02, 0.0), (0.2, -0.14), (0.22, -0.18)], center=f.at(s, y0 + 3.6, 0.42), sides=8, **steel)
        d.beam(f.at(s, y0 + 3.75, 0.05), f.at(s, y0 + 3.62, 0.42), 0.05, 0.05, **steel)
        d.lathe([(0.0, -0.34), (0.1, -0.31), (0.14, -0.18)], center=f.at(s, y0 + 3.6, 0.42), sides=8, color=(255, 232, 196), mat=LAMP, light=1.6)


def gate(S):
    """The entrance at Union and B.B. King: a bowed green truss with red letters on brick piers, ticket houses, the plaza.
    The painted batter that once stood in it is gone."""
    b, d = S.b, S.d
    steel = {"color": GREEN, "mat": PAINT}
    y0, a, c, bulge = 2.3, np.array([-141.6, -58.4]), np.array([-129.0, -70.9]), 1.7
    t = (c - a) / np.linalg.norm(c - a)
    n = np.array([t[1], -t[0]])  # towards the crossing
    L = float(np.linalg.norm(c - a))
    curve = lambda s, o=0.0: a + t * s * L + n * (bulge * 4 * s * (1 - s) + o)
    q = np.linspace(0, 1, 11)
    for o in (0.0, -1.5):
        for y in (y0 + 4.5, y0 + 6.1):
            for s0, s1 in zip(q, q[1:]):
                b.beam(up(curve(s0, o), y), up(curve(s1, o), y), 0.22, 0.26, **steel)
        for s0, s1 in zip(q, q[1:]):
            d.beam(up(curve(s0, o), y0 + 4.5), up(curve(s1, o), y0 + 6.1), 0.12, 0.12, **steel)
    for s in q:
        d.beam(up(curve(s, 0), y0 + 6.1), up(curve(s, -1.5), y0 + 4.5), 0.12, 0.12, **steel)
        d.beam(up(curve(s, 0), y0 + 4.5), up(curve(s, 0), y0 + 6.1), 0.12, 0.12, up=(1, 0, 0), **steel)
    for s0, s1 in zip(q, q[1:]):  # dark sign band along the lower edge
        f = S.face(tuple(curve(s0, 0.2)), tuple(curve(s1, 0.2)))
        f.block(0, f.n, y0 + 4.4, y0 + 5.5, 0.12, -0.1, color=(24, 28, 27), mat=PAINT)
    for s in (0.04, 0.36, 0.64, 0.96):  # brick piers with stone caps
        p = curve(s, -0.75)
        yaw = float(np.arctan2(-t[1], t[0]))
        b.box(up(p, y0 + 1.5), (1.35, 6.0, 1.35), yaw=yaw, skip=("-y",), color=WALL, mat=BRICK)
        b.box(up(p, y0 + 4.42), (1.7, 0.2, 1.7), yaw=yaw, color=CAP, mat=STONE)
        for e in (-1, 1):
            m = p + n * 0.95 * e
            d.lathe([(0.02, 0.0), (0.24, -0.16), (0.27, -0.2)], center=up(m, y0 + 3.3), sides=8, **steel)
            d.lathe([(0.0, -0.4), (0.12, -0.36), (0.16, -0.2)], center=up(m, y0 + 3.3), sides=8, color=(255, 232, 196), mat=LAMP, light=2.2)
    from mesh_format import lettering as shapes

    words, cap, gap = "AUTOZONE PARK", 1.62, 0.12
    wide = [(shapes(ch, "rokkitt", 700, cap)[1] if ch != " " else 0.75) for ch in words]
    total, x = sum(wide) + gap * (len(words) - 1), 0.0
    for ch, w in zip(words, wide):  # one by one, because the truss is bent
        s = (0.5 * (L * 1.03 - total) + x + w / 2) / (L * 1.03)
        e = curve(s + 0.01) - curve(s - 0.01)
        e /= np.linalg.norm(e)
        if ch != " ":
            letters(b, ch, up(curve(s, 0.25), y0 + 5.62), (e[0], 0, -e[1]), cap, "rokkitt", 700, depth=0.22, color=RED, side=(60, 14, 18), light=0.3, tube=dict(inset=0.13, width=0.05, color=(255, 70, 50), light=2.6), back=True)
        x += w + gap
    pale = {"color": (206, 200, 186), "mat": STONE}
    for r, yaw in (((-147.4, -58.2, -141.4, -51.0), 0.28), ((-127.8, -76.2, -119.6, -70.2), 0.28)):
        m = np.array([(r[0] + r[2]) / 2, (r[1] + r[3]) / 2])
        q = rect(*r) - m
        q = np.stack([q[:, 0] * np.cos(yaw) + q[:, 1] * np.sin(yaw), -q[:, 0] * np.sin(yaw) + q[:, 1] * np.cos(yaw)], 1) + m
        for f in S.faces(q):
            ticket_house(S, f, y0, f.o @ (np.array([-117.8, -46.9]) - m) > 3, steel, pale)
        roof(b, q, y0 + 3.75, 0.55, color=(52, 56, 58), wall=WALL, mat=BRICK, coping=pale["color"], out=0.1)
        sweep(b, q, [(0.0, 0.0), (0.16, 0.06), (0.16, 0.34), (-0.42, 0.34), (-0.42, 0.0)], y0 + 4.2, **pale)
        d.box(up(m, y0 + 4.05), (1.5, 0.5, 0.9), yaw=-yaw, color=(150, 154, 156), mat=METAL)
    iron = (26, 30, 30)
    for p, q in (((-119.8, -73.2), (-96.4, -70.2)), ((-141.4, -51.2), (-140.2, -30))):
        p, q = np.array(p), np.array(q)
        k = max(1, round(np.linalg.norm(q - p) / 6))
        for i in range(k + 1):
            m = p + (q - p) * i / k
            b.box(up(m, y0 + 0.6), (0.7, 3.8, 0.7), skip=("-y",), color=WALL, mat=BRICK)
            b.box(up(m, y0 + 2.55), (0.9, 0.14, 0.9), color=CAP, mat=STONE)
        railing(d, [(*p, y0), (*q, y0)], 2.0, 3.0, "bars", iron, step=0.15)
    for (u, v), turn in (((-131.2, -62.6), -0.78), ((-128.2, -65.4), -0.62), ((-122.6, -64.8), 0.2), ((-134.6, -54.0), 1.3), ((-104.4, -52.0), 1.5), ((-104.4, -44.6), 1.5)):
        for o, y, h, w in ((0.0, 0.42, 0.07, 0.42), (0.24, 0.72, 0.4, 0.07)):  # red benches: seat and back
            m = np.array([u, v]) + o * np.array([-np.sin(turn), np.cos(turn)])
            d.box(up(m, y0 + 0.1 + y), (2.3, h, w), yaw=turn, color=(120, 34, 36), mat=PAINT)
        for e in (-0.9, 0.9):
            m = np.array([u, v]) + e * np.array([np.cos(turn), np.sin(turn)])
            d.box(up(m, y0 + 0.28), (0.08, 0.38, 0.4), yaw=turn, skip=("-y",), color=iron, mat=PAINT)
    # Pattern of the plaza: green squares, tan diamonds, brick discs, round a planted ring
    ground = y0 + 0.1
    lid(b, rect(-131.4, -60, -107, -35.8), ground, color=(112, 122, 96), mat=CONCRETE)
    rng = np.random.default_rng(3)
    for i in range(9):
        for j in range(9):
            u, v = -129.9 + i * 2.72, -58.5 + j * 2.72
            if np.hypot(u + 117.8, v + 46.9) < 3.3:
                continue
            k = 0.95
            if (i + j) % 2:
                lid(d, [(u - k, v), (u, v - k), (u + k, v), (u, v + k)], ground + 0.02, color=(158, 140, 106), mat=CONCRETE)
            else:
                lid(d, arc((u, v), 0.55, 0, 315, 7), ground + 0.02, color=(112, 74, 62), mat=BRICK)
    b.lathe([(2.4, 0), (2.4, 0.5), (2.0, 0.5), (2.0, 0.35), (0.0, 0.35)], center=(-117.8, ground, 46.9), sides=24, color=(150, 142, 126), mat=STONE)
    shrub(b, (-117.8, ground + 0.35, 46.9), [(1.95, 0), (1.85, 0.4), (1.45, 0.75), (0.9, 1.15), (0.4, 1.38), (0.0, 1.45)], 14, (72, 86, 48), 0.07, 3)
    b.lathe([(4.5, 0), (4.4, 0.5), (3.2, 1.5), (0.0, 2.2)], center=(-108.3, y0 + 3.8, 34.9), sides=20, color=(66, 72, 78), mat=PAINT)  # round shade roof
    b.lathe([(0.0, 0), (4.5, 0)], center=(-108.3, y0 + 3.8, 34.9), sides=20, color=(60, 64, 68), ao=0.5)
    for a in np.arange(0, 360, 60):
        p = arc((-108.3, -34.9), 4.1, a, a + 1, 1)[0]
        b.beam(up(p, y0), up(p, y0 + 3.9), 0.16, 0.16, up=(1, 0, 0), **steel)


def ballpark():
    S = Site("autozone_park")
    field(S)
    outfield(S)
    stands(S)
    outside(S)
    light_towers(S)
    scoreboard(S)
    gate(S)
    around = [tuple(bowl(s, 37)) for s in stations(3, S2 + 40, 6)]
    S.place([*around, (45, -73), (92, -71.3), (96, -25), (92, 30), (76, 32), (64, 60), (46, 82), (-41, 80), (-66, 80)], 21)
    for corner in [(-148, -77, -119, -50), (-96.5, -77.5, -43, -27), (-88.5, 61.5, -77, 72), (-110, -38, -104, -32), (-104.5, -9.5, -94, -0.5)]:
        S.clear(corner)  # mapped by themselves: pieces of the west front, the round shade roof and a tent
    return S
