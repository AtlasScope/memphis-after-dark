"""The roof of the art museum: a public garden with winding paths, and the pavilions that stand in it.

Paths, beds and outlines were traced from an aerial of late 2026 (error under a metre), heights and faces come from
photographs of the same weeks. The painted words are set in plain cut letters in the manner of the mural, not copied from it;
of the four sides the southern one could not be seen, its word completes the sentence of the other three.
"""
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box

from .artcourt import EAST, NORTH, SOUTH, WEST
from .artparts import *
from .plants import leafy, tuft

EVENT = (-39.2, 9.1, -9.0, 36.55)  # roof of the event pavilion
METAL_ROOM = (16.5, -6.55, 37.8, 6.65)
WORDS = (22.05, 15.2, 32.95, 27.2)
PLANT = (-28.8, -32.7, -10.3, -16.6)
STAIR = (7.7, 30.4, 14.85, 38.8)
ROOM = 4.95  # height of the metal room above the garden

# The roof garden, traced as centre lines and outlines: metres east and south of the roof's north-west corner.
PATHS = [
    [(34.7, 24.8), (43.5, 25.5), (51.4, 26.6), (55.8, 25.5), (58.5, 21.2), (59.6, 15.3), (61.7, 10.4), (65.5, 6.6), (70.4, 3.6), (75.8, 2.6), (80.1, 4.5), (82.8, 7.8), (83.4, 11.5), (81.2, 15.6)],
    [(55.8, 25.6), (62.0, 25.6), (66.5, 26.2)],
    [(78.8, 25.6), (81.6, 28.8), (83.7, 32.6), (83.9, 38.6), (83.3, 46.2), (83.0, 51.0), (81.1, 54.8), (76.8, 58.0), (71.4, 59.9), (65.0, 60.4), (58.4, 59.1), (53.1, 56.4), (47.8, 54.5), (40.7, 53.9), (32.7, 54.2), (24.6, 54.7), (17.6, 54.7), (12.7, 53.9), (9.3, 52.6), (7.4, 49.3), (6.6, 45.5), (7.6, 41.2), (10.3, 36.9), (11.9, 33.1), (12.4, 31.0)],
    [(9.3, 52.6), (10.3, 55.8), (9.8, 61.2), (9.0, 67.2), (8.7, 71.0), (10.6, 73.6), (13.8, 75.0), (17.2, 74.4)],
    [(65.0, 60.4), (65.0, 63.3), (65.6, 68.0)],
    [(34.7, 4.5), (40.7, 5.0), (45.0, 6.6), (50.2, 7.5)],
]
GREEN = [
    [(34.7, 7.4), (38.5, 10.4), (42.3, 14.2), (48.8, 16.0), (54.7, 15.8), (59.3, 13.9), (59.3, 16.0), (54.7, 17.7), (48.8, 18.2), (42.3, 16.6), (37.5, 13.1), (34.7, 10.9)],
    [(0.7, 26.6), (3.6, 26.1), (4.2, 30.4), (7.8, 32.0), (7.6, 36.5), (5.6, 40.7), (5.2, 46.2), (7.8, 51.6), (8.7, 57.0), (8.4, 61.4), (5.8, 54.8), (3.7, 46.2), (2.0, 35.4)],
    [(0.7, 49.0), (3.0, 50.0), (4.5, 57.0), (3.6, 63.0), (0.7, 67.0)],
    [(45.6, 51.5), (52.6, 52.9), (59.6, 54.0), (66.1, 54.1), (69.4, 51.2), (70.4, 54.0), (66.0, 57.4), (59.0, 56.6), (52.0, 55.2)],
    [(77.0, 60.6), (80.5, 58.2), (81.4, 64.0), (83.4, 70.8), (83.2, 76.0), (79.0, 80.0), (72.6, 80.0), (57.0, 79.6), (66.0, 77.6), (75.8, 77.4), (80.0, 74.6), (80.2, 69.4), (78.0, 63.4)],
    [(32.0, 55.6), (40.7, 55.6), (46.1, 57.6), (44.0, 58.6), (37.0, 58.0), (32.0, 57.4)],
    [(0.7, 71.0), (3.6, 68.0), (5.2, 77.0), (8.0, 80.2), (0.7, 80.2)],
    [(38.8, 3.1), (44.5, 3.3), (49.8, 6.0), (49.8, 6.6), (44.0, 5.0)],
]
SOIL = [
    [(34.7, 14.6), (38.5, 17.0), (43.9, 19.0), (49.3, 20.1), (54.7, 19.0), (58.0, 17.8), (57.4, 22.8), (54.7, 25.4), (49.3, 25.4), (43.4, 23.8), (39.1, 21.1), (35.3, 18.0)],
    [(33.4, 63.4), (40.0, 60.8), (47.5, 60.8), (53.0, 59.0), (56.8, 60.4), (52.0, 64.4), (46.0, 68.8), (38.0, 69.2), (33.4, 68.6)],
    [(24.0, 77.4), (33.6, 74.6), (39.6, 71.0), (45.0, 69.8), (51.0, 73.6), (56.4, 78.0), (50.0, 77.0), (44.0, 78.6), (32.0, 79.0), (20.0, 80.0)],
    [(8.8, 44.0), (11.8, 39.0), (14.3, 37.0), (14.3, 52.4), (11.6, 51.6), (9.2, 48.6)],
    [(72.8, 8.8), (77.4, 5.2), (80.6, 7.4), (81.4, 11.4), (79.4, 16.0), (77.4, 13.2), (73.4, 12.4)],
    [(82.2, 24.0), (85.2, 18.0), (85.2, 45.0), (84.8, 34.0), (82.4, 28.0)],
    [(4.4, 57.0), (7.4, 60.0), (7.6, 68.0), (7.0, 74.0), (10.4, 80.0), (5.6, 77.0), (4.6, 68.0)],
]
STONES = [
    [(35.2, 5.6), (43.5, 5.8), (49.4, 9.3), (59.3, 10.1), (59.3, 13.6), (54.7, 15.5), (48.8, 15.2), (42.8, 13.3), (38.5, 9.3)],
    [(65.0, 3.0), (69.6, 1.0), (71.4, 1.0), (66.6, 5.2), (62.0, 8.0)],
    [(26.0, 80.2), (32.0, 77.8), (40.0, 79.2), (48.8, 77.4), (54.0, 78.6), (57.6, 80.2)],
    [(0.7, 31.0), (2.2, 40.0), (4.0, 48.0), (5.2, 56.0), (3.8, 64.0), (0.9, 69.4), (3.2, 62.0), (3.4, 55.0), (1.0, 47.0)],
    [(60.0, 47.6), (66.6, 47.6), (64.0, 50.4), (59.6, 50.0)],
    [(77.6, 47.6), (81.0, 48.6), (79.6, 54.0), (73.0, 57.6), (66.0, 58.4), (60.4, 57.6), (67.4, 56.6), (74.2, 54.0)],
    [(56.4, 70.8), (60.0, 72.6), (68.0, 72.6), (73.8, 69.0), (72.6, 73.4), (66.0, 76.4), (60.6, 75.8)],
]

SOIL_TONE = (96, 82, 66)
MULCH = (120, 92, 70)


def garden(b, fine):
    """Gravel, winding paths, beds of low plants as they stand in the first winter."""
    here = lambda pts: [(e - U, V - s) for e, s in pts]
    deck = box(-U + 0.45, -V + 0.45, U - 0.45, V - 0.45)
    room = box(*EVENT).buffer(-1.4, join_style="mitre")
    solid = shapely.unary_union([room, box(WEST, SOUTH, EAST, NORTH), box(*METAL_ROOM), box(WORDS[0] + 0.7, WORDS[1] + 2.2, WORDS[2] - 0.8, WORDS[3] - 0.7), box(*STAIR), box(*PLANT)])
    left = deck.difference(solid)
    paths = shapely.unary_union([ribbon(here(p), 2.3) for p in PATHS] + [Point(here([(65.6, 69.0)])[0]).buffer(3.5, quad_segs=8), box(EVENT[0] + 0.3, EVENT[1] + 0.3, EVENT[2] - 0.3, EVENT[3] - 0.3)])
    round_ = Point(here([(65.4, 67.2)])[0]).buffer(9.4, quad_segs=10)

    def spread(shape, **kw):
        """What casts shadows lies a foot lower than what is seen close by: under a low sun a level roof would stripe itself."""
        floor(fine, shape, GARDEN, **kw)
        floor(b, shape.simplify(0.15), GARDEN - 0.3, **kw)

    layers = [(paths, (186, 182, 172), CONCRETE), (round_.difference(ribbon(here([(65.0, 58.0), (65.0, 66.0)]), 4.2)), (92, 88, 68), PLANTING)]
    layers += [(shapely.unary_union([rounded(here(p)) for p in g]), c, m) for g, c, m in ((GREEN, (62, 82, 44), PLANTING), (SOIL, SOIL_TONE, PLANTING), (STONES, (176, 156, 132), MATTE))]
    for g, c, m in layers:
        g = g.intersection(left)
        left = left.difference(g)
        spread(g, color=c, mat=m, uv=leafy if m == PLANTING and c != SOIL_TONE else None)
    spread(left, color=(142, 134, 122), mat=MATTE)
    # low grasses give the beds relief close by
    rng = np.random.default_rng(12)
    beds = shapely.unary_union([layers[1][0], layers[2][0], layers[3][0]]).intersection(deck.difference(solid)).difference(paths)
    pts = rng.uniform([-U, -V], [U, V], (3400, 2))
    for p in pts[shapely.contains_xy(beds, pts[:, 0], pts[:, 1])]:
        tuft(fine, p, GARDEN, rng.uniform(0.2, 0.6), [(84, 96, 52), (142, 124, 82), (112, 104, 66)][rng.integers(3)], rng)
    for e, s, w, d in ((67.5, 68.5, 0.5, 1.4), (9.0, 70.0, 0.5, 1.8), (54.5, 57.8, 2.6, 0.5), (46.0, 26.0, 1.4, 0.5)):
        fine.box((e - U, GARDEN + 0.24, -(V - s)), (w, 0.45, d), color=(60, 66, 78), mat=PAINT)
    # thin black railing on the outer side of the walk
    line = np.array(here([(35.0, 1.6), (50.0, 1.4)]) + here([(59.6, 1.4), (68.0, 2.0), (74.0, 1.8), (80.0, 3.2), (83.4, 5.8), (84.9, 7.4), (85.0, 9.9), (84.1, 12.9), (82.6, 15.6), (81.1, 19.0), (80.7, 22.7), (81.4, 26.2), (82.6, 30.1), (83.8, 33.5), (84.0, 38.1), (83.7, 44.7), (83.9, 50.3), (83.0, 56.3), (80.8, 63.7), (80.3, 67.3), (80.4, 73.9), (81.8, 78.4), (78.0, 79.4), (68.0, 79.2), (58.0, 79.4), (52.0, 75.4), (45.0, 71.6), (38.0, 74.0), (28.0, 77.0), (18.0, 77.6), (10.0, 76.8), (6.8, 72.0), (6.9, 62.0), (7.6, 55.0), (4.6, 47.0), (4.8, 39.0), (8.8, 33.6), (9.6, 32.4)]))
    beside = [(-29.3, -10.8), (-29.6, -5.0), (-29.9, 0.0), (-29.7, 5.0), (-29.2, 9.4)]  # the same between the walk and the court
    for way in (line, beside):
        railing(fine, [(p[0], p[1], GARDEN) for p in way], h=1.1, post=1.6, kind="cables", color=(38, 38, 40))


def event_pavilion(b, fine):
    """Glass towards the river, a boarded middle, and an open loggia in the south-east, all under one thin white roof on joists."""
    y, (u0, v0, u1, v1) = GARDEN, EVENT
    w, s, e, n = u0 + 1.4, v0 + 1.4, u1 - 1.4, v1 - 1.4
    head, beam, plate = y + 3.28, y + 3.86, y + 4.27
    m, back = -20.4, s + 5.6  # the loggia begins here, its back wall stands there
    pane = b.glazing(bay=0.88, storey=3.28, w=0.82, h=3.22, recess=0.05, frame=(214, 208, 198), glass=(62, 50, 40), mirror=0.12, blinds=0.1, level=0.012, cool=0.0, use=CIVIC)
    glass = dict(part=pane, rows=1, color=(150, 112, 74), mat=WOOD)
    warm = dict(light=0.0022, prog=WITH_POWER)
    face(b, (w, n), (w, s), y, head, **glass)
    face(b, (w, s), (w + 6.1, s), y, head, **glass)
    boards(b, (w + 6.1, s), (m, s), box(0, y, m - w - 6.1, head), color=PALE_TIMBER)
    boards(b, (m, s), (m, back), box(0, y, back - s, head), color=PALE_TIMBER, **warm)
    boards(b, (m, back), (e, back), box(0, y, e - m, head), color=PALE_TIMBER, **warm)
    face(b, (e, back), (e, n), y, head, **glass)
    face(b, (e, n), (m, n), y, head, **glass)
    boards(b, (m, n), (w, n), box(0, y, m - w, head), color=PALE_TIMBER)
    room = Polygon([(w, s), (m, s), (m, back), (e, back), (e, n), (w, n)])
    timber = dict(color=(214, 168, 116), mat=WOOD)
    outer = rect(w, s, e, n)
    walls(b, grow(outer, 0.2), head, beam, **timber)
    under(b, Polygon(grow(outer, 0.2)).difference(room), head, color=(196, 148, 98), mat=WOOD, **warm)
    b.prism(box(u0, v0, u1, v1), plate + 0.01, plate + 0.25, bottom=True, color=(232, 232, 228), mat=PAINT)
    under(b, box(u0, v0, u1, v1).difference(room), plate, color=(214, 178, 132), mat=WOOD, ao=0.75)
    b.prism(box(-29.7, 10.5, -19.2, 32.9), plate + 0.25, plate + 0.86, color=(230, 230, 226), mat=MATTE)
    # square posts along every side, and the joists that carry the overhang
    spots = [(w - 0.15, v) for v in (31.6, 23.9, 16.9, 10.0)] + [(e + 0.15, v) for v in np.linspace(s + 0.3, n - 0.3, 5)]
    spots += [(e - 0.1, s + 0.1)] + [(u, n + 0.15) for u in np.linspace(w + 0.4, e - 0.4, 5)]
    for u, v in spots:
        post(b, (u, v), y, head, 0.36, color=(214, 168, 116))
    ring = np.array(rect(w - 0.2, s - 0.2, e + 0.2, n + 0.2))
    for p, q in zip(ring, np.roll(ring, -1, 0)):
        L = np.linalg.norm(q - p)
        t = (q - p) / L
        o = np.array([t[1], -t[0]])
        for k in range(int(L / 0.81)):
            c = p + t * (k + 0.5) * 0.81 + o * 0.45
            fine.box((c[0], (beam + plate) / 2, -c[1]), (0.1, plate - beam, 1.1) if abs(t[0]) > 0.5 else (1.1, plate - beam, 0.1), skip=("+y",), **timber)
    for u in (w + 6.1, m, e - 0.1):  # deep beams from south to north, their ends stand out under the eaves
        b.box((u, (head + beam) / 2, -(s + n) / 2), (0.34, beam - head + 0.04, n - s + 1.8), color=(222, 180, 130), mat=WOOD)
    railing(fine, [(m, s - 0.1, y), (e, s - 0.1, y)], h=1.05, post=1.5, kind="bars", color=(38, 38, 40))
    for u in np.arange(m + 1.5, e, 2.4):  # small lamps in the ceiling of the loggia
        for v in (s + 1.6, s + 4.0):
            fine.lathe([(0.09, 0.0), (0.0, -0.01)][::-1], (u, head - 0.015, -v), sides=8, color=(255, 232, 196), mat=LAMP, light=0.5, prog=WITH_POWER)
    # the museum's initials as open white frames on the river side of that roof
    f = plate + 0.86
    def bar(pts):
        for (a0, h0), (a1, h1) in zip(pts, pts[1:]):
            b.beam((u0 + 0.5, f + h0, -a0), (u0 + 0.5, f + h1, -a1), 0.13, 0.13, up=(1, 0, 0), color=(238, 238, 234), mat=PAINT)
    bar([(30.6, 0), (30.6, 2.35), (27.8, 2.35), (26.9, 0.95), (25.3, 1.6), (25.3, 0), (30.6, 0)])
    bar([(24.8, 0), (24.8, 1.75), (21.8, 3.05), (21.8, 0), (24.8, 0)])
    bar([(24.8, 0.75), (21.8, 0.75)])
    bar([(21.4, 0), (21.4, 2.4), (18.8, 0.95), (16.1, 1.75), (16.1, 0), (21.4, 0)])


def metal_room(b):
    """The tall gallery's upper part. Its coating changes with the light: lilac towards the street, violet in the shade, aqua from the court."""
    y, (u0, v0, u1, v1) = GARDEN, METAL_ROOM
    r = rect(u0, v0, u1, v1)
    for k, tone in enumerate(((156, 148, 164), (172, 156, 174), (128, 130, 144), (134, 164, 160))):
        p, q = r[k], r[(k + 1) % 4]
        n = np.hypot(q[0] - p[0], q[1] - p[1])
        uv = sheets(n / round(n / 1.42), 12.0, 0, -0.5, True)(np.array([(0, 0), (n, 0), (n, ROOM), (0, ROOM)]))
        quad(b, [up(p, y), up(q, y), up(q, y + ROOM), up(p, y + ROOM)], uv=uv, color=tone, mat=MIRROR)
    b.prism(box(u0, v0, u1, v1), y + ROOM - 0.01, y + ROOM, color=(228, 228, 226), mat=MATTE)
    sweep(b, r, [(0.0, -0.05), (0.04, -0.05), (0.04, 0.05), (-0.25, 0.05), (-0.25, 0.0)], y + ROOM, color=(214, 212, 214), mat=PAINT)
    for u, v in ((35.4, 2.6), (35.4, -2.0)):
        b.box((u, y + ROOM + 0.4, -v), (1.2, 0.8, 1.6), color=(206, 208, 210), mat=METAL)


def stroke(a, c, w0, w1):
    """One cut of the scissors: a straight stroke that swells from w0 to w1."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    n = np.array([c[1] - a[1], a[0] - c[0]]) / np.linalg.norm(c - a)
    return Polygon([a - n * w0 / 2, a + n * w0 / 2, c + n * w1 / 2, c - n * w1 / 2])


def oval(x, y, rx, ry):
    return affinity.scale(Point(x, y).buffer(1.0, quad_segs=7), rx, ry)


def cut_letter(c):
    """A stout letter in a unit square."""
    unit = box(0, 0, 1, 1)
    stem = stroke((0.17, 0), (0.17, 1), 0.28, 0.34)
    bowl = lambda y, ry: oval(0.42, y, 0.56, ry).difference(oval(0.46, y, 0.2, ry * 0.4)).intersection(box(0.1, 0, 1, 1))
    bars = lambda *rows: [stroke((0.1, y), (x, y + 0.015), w, w * 1.25) for y, x, w in rows]
    parts = {
        "A": [stroke((0.14, 0), (0.45, 1), 0.27, 0.22), stroke((0.86, 0), (0.55, 1), 0.29, 0.22), stroke((0.25, 0.27), (0.75, 0.28), 0.16, 0.15)],
        "B": [stem, bowl(0.74, 0.27), bowl(0.27, 0.28)],
        "E": [stem] + bars((0.1, 0.96, 0.18), (0.5, 0.82, 0.15), (0.88, 1.0, 0.19)),
        "F": [stem] + bars((0.5, 0.84, 0.17), (0.87, 1.0, 0.2)),
        "G": [oval(0.5, 0.5, 0.5, 0.5).difference(oval(0.52, 0.5, 0.2, 0.28)).difference(box(0.58, 0.46, 1, 0.72)), box(0.55, 0.32, 1.0, 0.47), box(0.72, 0.03, 1.0, 0.4)],
        "H": [stem, stroke((0.83, 0), (0.83, 1), 0.34, 0.28), box(0.1, 0.41, 0.9, 0.57)],
        "I": [stroke((0.5, 0), (0.5, 1), 0.78, 0.98)],
        "M": [stroke((0.1, 0), (0.13, 1), 0.2, 0.24), stroke((0.9, 0), (0.87, 1), 0.2, 0.24), stroke((0.15, 1), (0.5, 0.2), 0.21, 0.17), stroke((0.85, 1), (0.5, 0.2), 0.21, 0.17)],
        "N": [stroke((0.14, 0), (0.14, 1), 0.25, 0.28), stroke((0.86, 0), (0.86, 1), 0.28, 0.25), stroke((0.17, 1), (0.83, 0), 0.28, 0.28)],
        "O": [oval(0.5, 0.48, 0.5, 0.46).difference(oval(0.5, 0.48, 0.17, 0.25))],
        "P": [stem, bowl(0.69, 0.32)],
        "R": [stem, bowl(0.7, 0.31), stroke((0.4, 0.46), (0.86, 0), 0.24, 0.3)],
        "S": [LineString([(0.94, 0.84), (0.6, 0.9), (0.28, 0.84), (0.2, 0.7), (0.4, 0.57), (0.66, 0.44), (0.8, 0.3), (0.7, 0.15), (0.4, 0.1), (0.06, 0.17)]).buffer(0.135, cap_style="flat")],
        "T": [stroke((0.5, 0), (0.5, 0.95), 0.28, 0.36), stroke((0.0, 0.88), (1.0, 0.9), 0.2, 0.24)],
        "W": [stroke((0.1, 1), (0.28, 0), 0.23, 0.17), stroke((0.28, 0), (0.5, 0.92), 0.15, 0.15), stroke((0.5, 0.92), (0.72, 0), 0.15, 0.15), stroke((0.72, 0), (0.9, 1), 0.17, 0.23)],
        "Y": [stroke((0.5, 0), (0.5, 0.52), 0.28, 0.27), stroke((0.5, 0.4), (0.12, 1), 0.25, 0.3), stroke((0.5, 0.4), (0.88, 1), 0.25, 0.3)],
    }[c]
    return shapely.unary_union(parts).intersection(unit)


def painted_word(s, x0, x1, y0, y1, rng):
    """The word from edge to edge of its wall, no two letters quite in line."""
    wide = {"I": 0.42, "M": 1.35, "W": 1.4, " ": 0.35}
    total = sum(wide.get(c, 1.0) for c in s) + 0.09 * (len(s) - 1)
    k, x = (x1 - x0) / total, x0
    for c in s:
        w = wide.get(c, 1.0) * k
        if c != " ":
            lo, hi = y0 + rng.uniform(0, 0.12) * (y1 - y0), y1 - rng.uniform(0, 0.08) * (y1 - y0)
            g = affinity.affine_transform(cut_letter(c), [w, 0, 0, hi - lo, x, lo])
            yield affinity.rotate(g, rng.uniform(-2.5, 2.5)).simplify(0.02)
        x += w + 0.09 * k


def words(b):
    """MEMPHIS BEEN WAITING FOR YA, one part to a side, over a timber foot."""
    u0, v0, u1, v1 = WORDS
    y0, y1 = GARDEN + 2.5, GARDEN + 6.5
    foot = rect(u0 + 0.7, v0 + 2.2, u1 - 0.8, v1 - 0.7)
    for k in range(4):
        p, q = foot[k], foot[(k + 1) % 4]
        boards(b, p, q, box(0, GARDEN, np.hypot(q[0] - p[0], q[1] - p[1]), y0))
    r = rect(u0, v0, u1, v1)
    blue, cream, red = (24, 44, 150), (226, 214, 172), (214, 72, 50)
    rng = np.random.default_rng(38103)
    for k, (word_, ground, tone) in enumerate((("BEEN", cream, (60, 130, 92)), ("WAITING", blue, (178, 112, 206)), ("FOR YA", cream, (214, 88, 38)), ("MEMPHIS", red, (104, 190, 222)))):
        p, q = r[k], r[(k + 1) % 4]
        n = np.hypot(q[0] - p[0], q[1] - p[1])
        face(b, p, q, y0, y1, color=ground, mat=PAINT)
        for g in painted_word(word_, 0.25, n - 0.25, y0 + 0.12, y1 - 0.12, rng):
            sheet(b, g, up(p, 0), (q[0] - p[0], 0, p[1] - q[1]), (0, 1, 0), 0.02, color=tone, mat=PAINT)
    under(b, box(u0, v0, u1, v1).difference(Polygon(foot)), y0, color=(150, 132, 108), mat=MATTE, ao=0.5)
    b.prism(box(u0 + 0.3, v0 + 0.3, u1 - 0.3, v1 - 0.3), y1 - 0.4, y1 - 0.3, color=(226, 226, 222), mat=MATTE)
    sweep(b, r, [(0.0, 0.0), (0.03, 0.0), (0.03, 0.05), (-0.3, 0.05), (-0.3, -0.35)], y1, color=(222, 222, 220), mat=PAINT)
    for u, v, w, d in ((29.4, 20.6, 1.6, 3.2), (25.4, 22.6, 1.0, 1.0), (30.6, 24.4, 1.2, 1.0)):
        b.box((u, y1 + 0.2, -v), (w, 1.0, d), color=(214, 216, 216), mat=METAL)


def plant_yard(b, fine):
    """Machines behind crimson panels with long dark points, after a beadwork pattern."""
    y, tall = GARDEN, 3.8
    m = rect(*PLANT)
    red, dark = (140, 26, 42), (88, 16, 50)
    walls(b, m, y - 0.02, y + tall, color=red, mat=PAINT)
    inner = np.array(grow(m, -0.15))
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        face(b, q, p, y, y + tall, color=(150, 152, 156), mat=CORRUGATED, ao=0.7)
    b.prism(Polygon(m).difference(Polygon(inner)), y + tall - 0.01, y + tall, color=(214, 216, 218), mat=PAINT)
    floor(b, Polygon(inner), y + 0.02, color=(92, 98, 108), mat=CORRUGATED, ao=0.7)
    rows = 14
    h = tall / rows
    for p, q in zip(np.array(m), np.roll(np.array(m), -1, 0)):
        r = np.array([(q - p)[0], 0, -(q - p)[1]])
        L = np.linalg.norm(r)
        n = int(round(L / 2.05))
        for k in range(n):
            for i in range(rows):
                a, c = L * k / n, L * (k + (0.98 if (k + i // 2) % 3 else 0.62)) / n
                if i % 2:
                    a, c = L * (k + 1) / n, L * (k + 1) / n - (c - a)
                g = Polygon([(a, h * i + 0.03), (c, h * (i + 0.5)), (a, h * (i + 1) - 0.03)])
                sheet(b, g, (p[0], y, -p[1]), r, (0, 1, 0), 0.02, color=dark, mat=PAINT)
    for v in (-20.4, -25.4):
        b.box((-21.4, y + 1.5, -v), (8.9, 2.3, 2.9), color=(206, 204, 192), mat=CORRUGATED)
        for i in range(7):
            for k in (-0.7, 0.7):
                fine.lathe([(0.5, 0.0), (0.5, 0.12), (0.42, 0.12), (0.42, 0.02), (0.0, 0.02)], (-25.2 + i * 1.26, y + 2.65, -(v + k)), sides=12, color=(40, 42, 44), mat=PAINT)
    for v in (-21.4, -28.4):
        b.box((-12.5, y + 1.0, -v), (1.9, 1.9, 5.4), color=(150, 158, 160), mat=METAL)
    b.box((-20.8, y + 1.3, 30.7), (11.8, 2.5, 3.2), color=(226, 226, 222), mat=MATTE)


def stair_head(b):
    """The small pale house over the public stair."""
    u0, v0, u1, v1 = STAIR
    b.block([(u0, -v0), (u1, -v0), (u1, -v1), (u0, -v1)], GARDEN, GARDEN + 4.8, color=(204, 208, 210), mat=CLADDING, roof_color=(214, 218, 222))
    b.box((u1 + 0.02, GARDEN + 1.1, -33.0), (0.05, 2.2, 1.1), color=(60, 62, 64), mat=GLASS)


def build(b, fine):
    garden(b, fine)
    event_pavilion(b, fine)
    metal_room(b)
    words(b)
    plant_yard(b, fine)
    stair_head(b)
