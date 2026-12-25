"""Hyde Square, the court in the middle of the art museum, and the steps that lead from it down to the terrace above the river.

The plan was read off an aerial of late 2026 fitted to the roof's outline. Heights and doors come from photographs of the same
weeks whose cameras were solved on that plan: one along the court's axis, one from the roof, one across the terrace.
The error is about a third of a metre.
"""
import numpy as np
from shapely.geometry import Point, Polygon, box

from .artparts import *
from .plants import leafy, tuft

WEST, EAST, SOUTH, NORTH = -28.6, 16.4, -10.55, 10.45  # the timber walls, and the glass of the lobby in the east
EAVES = box(-23.05, -6.4, 12.4, 6.23)
SOFFIT_, LIP, RIM = HIGH, 6.44, 8.05  # ceiling under the eaves, edge of the eaves, upper end of their roof
JOINT = 3.03
DOORS = 20.6  # glass doors at the back of the lobby's porch
OPEN = (-24.4, -16.9, -6.3, 6.15)  # where the steps come up
RISERS, GOING, REST = 27, 0.31, 1.6
RISE = -TERRACE / RISERS
CEILING = -0.7  # over the terrace
MOUTH = lambda y: EDGE_U - (UNDER - y) * WEST_LEAN  # the sloping face of the base at height y
CLAY = (204, 186, 162)
BED = (10.9, 3.7)  # the round bed in the court

lamplit = dict(light=0.003, prog=WITH_POWER)
black = dict(color=(26, 27, 30), mat=PAINT)


def riser(j):
    """Where the j-th riser from the terrace stands; a landing follows the ninth."""
    return OPEN[1] - (RISERS - j) * GOING - (REST - GOING if j <= 9 else 0.0)


def steps(b, fine):
    """Low brick steps over the full width, on every third a plank to sit on."""
    s, n = OPEN[2], OPEN[3]
    for j in range(1, RISERS + 1):
        u, y = riser(j), TERRACE + j * RISE
        ahead = riser(j + 1) if j < RISERS else u + 0.35
        cut = lambda k, a=0.0, c=0.0: [(200 + 2 * n, 0.6 * k + a), (200 + 2 * s, 0.6 * k + a), (200 + 2 * s, 0.6 * k + c), (200 + 2 * n, 0.6 * k + c)]
        quad(b, [up((u, n), y - RISE), up((u, s), y - RISE), up((u, s), y), up((u, n), y)], uv=cut(j, 0.03, 0.57), color=tuple(0.9 * np.array(CLAY)), mat=STONE, ao=0.85, light=0.0008, prog=WITH_POWER)
        quad(b, [up((u, n), y), up((u, s), y), up((ahead, s), y), up((ahead, n), y)], uv=cut(j + 7, 0.03, 0.57), color=CLAY, mat=STONE, light=0.0008, prog=WITH_POWER)
    wood = dict(color=(214, 160, 112), mat=WOOD)
    for k in range(9):
        u0, u1, y = riser(3 * k + 1) + 0.03, riser(3 * k + 3), TERRACE + (3 * k + 3) * RISE
        b.box(((u0 + u1) / 2, y - 0.035, -(s + n) / 2), (u1 - u0, 0.07, n - s - 3.8), light=0.0012, prog=WITH_POWER, **wood)
        for v in np.arange(s + 2.3, n - 1.9, 1.52):
            fine.box((u0 + 0.13, y - 0.07 - RISE, -v), (0.2, 2 * RISE, 0.17), skip=("+y", "-y"), color=(196, 134, 84), mat=WOOD)
    # Handrails beside both flights: black posts, an oak rail that lies level over the landing, a thin steel one below it.
    line = [(riser(1) + 0.1, TERRACE + RISE), (riser(9), TERRACE + 9 * RISE), (riser(10), TERRACE + 9 * RISE), (OPEN[1], 0.0), (OPEN[1] + 0.35, 0.0)]
    for v in (s + 0.36, n - 0.36):
        for (u0, y0), (u1, y1) in zip(line, line[1:]):
            fine.beam((u0, y0 + 0.98, -v), (u1, y1 + 0.98, -v), 0.07, 0.05, caps=True, color=(222, 176, 128), mat=WOOD)
            fine.beam((u0, y0 + 0.8, -v), (u1, y1 + 0.8, -v), 0.03, 0.03, **black)
        for u in (riser(1) + 0.15, riser(5), riser(9) + 0.1, riser(10) - 0.2, riser(14), riser(18), riser(22), OPEN[1]):
            j = max((k for k in range(1, RISERS + 1) if riser(k) <= u + 1e-6), default=0)
            fine.beam((u, TERRACE + j * RISE, -v), (u, TERRACE + j * RISE + 0.98, -v), 0.035, 0.035, up=(1, 0, 0), **black)


def terrace(b, fine):
    """The wide mouth in the river front: a brick floor half a storey below the box, a timber ceiling, brick walls narrowing to the steps."""
    f, s, n = TERRACE, OPEN[2], OPEN[3]
    edge, back = MOUTH(f) - 0.3, riser(1)
    plan = Polygon([(edge, -15.6), (back, s), (back, n), (edge, 15.6)])
    floor(b, plan, f, uv=lambda q: 2 * q + 200, color=CLAY, mat=STONE, light=0.0005, prog=WITH_POWER)
    b.prism(plan, f - 0.62, f - 0.001, top=False, bottom=False, color=CONCRETE_, mat=CONCRETE)
    b.box((edge + 0.1, f + 0.08, 0), (0.24, 0.18, 31.0), color=CONCRETE_, mat=CONCRETE)  # a low kerb under the railing
    under(b, box(edge, -15.6, MOUTH(f - 0.62) + 0.5, 15.6), f - 0.62, color=(120, 114, 104), mat=CONCRETE, ao=0.5)
    # timber ceiling, on under the court's walkway to where the steps come out into the light
    top = Polygon([(MOUTH(UNDER) + 0.02, -15.9), (back, s), (OPEN[0], s), (OPEN[0], n), (back, n), (MOUTH(UNDER) + 0.02, 15.9)])
    under(b, top, CEILING, color=(206, 164, 118), mat=WOOD, light=0.0022, prog=WITH_POWER)
    face(b, (MOUTH(UNDER) + 0.02, -15.9), (MOUTH(UNDER) + 0.02, 15.9), UNDER, CEILING, color=(140, 126, 106), mat=MATTE, ao=0.5)
    face(b, (OPEN[0], s), (OPEN[0], n), CEILING, 0.0, color=CONCRETE_, mat=CONCRETE)
    for way, v, w in ((1, n, 15.5), (-1, s, -15.5)):
        a, c = (MOUTH(f), w), (back, v)
        a, c = (a, c) if way > 0 else (c, a)
        ribbed(b, a, c, box(0, f, np.hypot(a[0] - c[0], a[1] - c[1]), CEILING), BONDED, light=0.0016, prog=WITH_POWER)
        a, c = ((back, v), (OPEN[1], v)) if way > 0 else ((OPEN[1], v), (back, v))
        ribbed(b, a, c, box(0, f, OPEN[1] - back, CEILING), BONDED, light=0.001, prog=WITH_POWER)
        face(b, a, c, CEILING, 0.0, color=(206, 202, 194), mat=CONCRETE)
    for u, v in ((-28.4, 3.55), (-28.4, -4.75), (-33.8, 11.0), (-33.8, -11.3)):
        b.box((u, (f + CEILING) / 2, -v), (0.8, CEILING - f, 0.8), color=(164, 158, 146), mat=CONCRETE, skip=("+y", "-y"), light=0.0009, prog=WITH_POWER)
    railing(fine, [(MOUTH(f) - 0.12, 15.3, f), (MOUTH(f) - 0.12, -15.3, f)], h=1.07, post=0.81, kind="cables", color=(40, 40, 42))
    rng = np.random.default_rng(601)
    for u in np.arange(-41.4, -24.5, 2.6):  # clear globes in a loose grid
        for v in np.arange(-13.0, 13.5, 3.25):
            p = (u + rng.uniform(-0.5, 0.5), v + rng.uniform(-0.6, 0.6))
            if top.buffer(-0.8).contains(Point(p)):
                fine.lathe([(0.0, -0.2), (0.045, -0.188), (0.075, -0.155), (0.08, -0.12), (0.07, -0.085), (0.04, -0.055), (0.02, -0.045), (0.02, 0.0)], (p[0], CEILING, -p[1]), sides=14, color=(255, 226, 184), mat=LAMP, light=0.35, prog=WITH_POWER)
    for k, at in enumerate(((-31.4, 0.6), (-34.6, -3.6), (-31.8, -7.4), (-36.4, 3.6), (-33.4, 6.6), (-37.6, -8.6), (-37.8, 9.4))):
        seats(fine, at, f, rng, square=k % 2 == 1)


def strip_window(b):
    """The low window of the river room under the terrace; only three panes at its north end are lit after hours."""
    for z0, z1, lit in ((-15.0, -10.9, 0.016), (-10.9, 15.0, 0.0)):
        pane = b.glazing(bay=1.36, storey=0.65, w=1.32, h=0.6, recess=0.05, frame=BRONZE, glass=(28, 30, 32), mirror=0.05, blinds=0.0, level=lit, cool=0.2, use=CIVIC, shop=lit > 0)
        b.wall((MOUTH(-5.2) + 0.5, z0), (MOUTH(-5.2) + 0.5, z1), -5.25, -4.47, part=pane, color=BRONZE, mat=PAINT)


def walls_(b):
    """Upright boards on three sides, dark doors and slots set into them, the lobby's glass in the east."""
    lit = dict(joint=JOINT, **lamplit)
    dark = dict(color=(24, 24, 26), mat=GLASS)
    lining = dict(color=(164, 120, 82), mat=WOOD, ao=0.7)
    long = DOORS - WEST
    # south: a wide opening of six panes between deep fins
    p, q = (DOORS, SOUTH), (WEST, SOUTH)
    x0, x1 = DOORS + 12.0, DOORS + 20.0
    boards(b, p, q, box(0, 0, long, SOFFIT_).difference(box(x0, -1, x1, JOINT)), **lit)
    a, c, t, inward = recess(b, p, q, x0, x1, 0.0, JOINT, 0.5, lining, **dark)
    for k in range(1, 6):
        m = a + (c - a) * k / 6 + inward * 0.55
        b.box((m[0], JOINT / 2, -m[1]), (0.12, JOINT, 0.42), color=(186, 138, 94), mat=WOOD, skip=("+y", "-y"), **lamplit)
    # north: glazed doors, and a slot that runs up to the ceiling
    p, q = (WEST, NORTH), (DOORS, NORTH)
    door, slot = (-0.95 - WEST, 7.15 - WEST, 3.1), (-23.8 - WEST, -22.4 - WEST, SOFFIT_)
    boards(b, p, q, box(0, 0, long, SOFFIT_).difference(shapely.union_all([box(x0, -1, x1, y) for x0, x1, y in (door, slot)])), **lit)
    pane = b.glazing(bay=1.35, storey=3.1, w=1.27, h=3.0, recess=0.05, frame=BRONZE, glass=(30, 28, 26), mirror=0.14, blinds=0.0, level=0.012, cool=0.0, use=CIVIC)
    recess(b, p, q, *door[:2], 0.0, door[2], 0.45, lining, part=pane, rows=1, color=BRONZE, mat=PAINT)
    recess(b, p, q, *slot[:2], 0.0, slot[2], 0.6, lining, **dark)
    # west: boards, and one slot not quite so tall
    p, q = (WEST, SOUTH), (WEST, NORTH)
    boards(b, p, q, box(0, 0, NORTH - SOUTH, SOFFIT_).difference(box(2.18, -1, 3.16, 5.31)), **lit)
    recess(b, p, q, 2.18, 3.16, 0.0, 5.31, 0.5, lining, **dark)
    # east: a timber beam between the lobby's upper panes and the porch before its doors, see artfront.py
    b.box((EAST + 0.1, 3.25, -(NORTH + SOUTH) / 2), (0.44, 0.5, NORTH - SOUTH), color=PALE_TIMBER, mat=WOOD, skip=("+z", "-z"), **lamplit)
    under(b, box(EAST, SOUTH, DOORS, NORTH), 3.0, uv=lambda s: s[:, ::-1] + 40, color=(170, 128, 90), mat=WOOD, ao=0.5, **lamplit)
    for u in np.arange(EAST + 0.35, DOORS, 0.38):
        b.box((u, 2.96, -(NORTH + SOUTH) / 2), (0.09, 0.09, NORTH - SOUTH), color=(190, 146, 102), mat=WOOD, ao=0.6, skip=("+z", "-z", "+y"), **lamplit)
    for v in (-4.4, 4.3):
        post(b, (EAST + 0.35, v), 0.0, 3.0, 0.42, **lamplit)


def eaves(b, fine):
    """Ceiling of bronze-tinted metal that mirrors the court, over it a standing seam roof that sheds rain inwards."""
    rim = box(WEST, SOUTH, EAST, NORTH)
    under(b, box(WEST - 0.05, SOUTH - 0.05, EAST, NORTH + 0.05).difference(EAVES), SOFFIT_, uv=sheets(2.4, 1.37, 0.2, 0.0), color=(166, 124, 86), mat=MIRROR, ao=0.8, light=0.0016, prog=WITH_POWER)
    outer, inner = np.array(rect(*rim.bounds)), np.array(rect(*EAVES.bounds))
    for i in range(4):
        j = (i + 1) % 4
        seamed(b, fine, outer[i], outer[j], inner[j], inner[i], RIM, LIP)
        face(b, inner[j], inner[i], SOFFIT_, LIP, color=(48, 44, 42), mat=PAINT)
    walls(b, rect(*rim.bounds), GARDEN - 0.05, RIM, color=(196, 200, 202), mat=PAINT)
    sweep(b, rect(*rim.bounds), [(0.0, -0.06), (0.05, -0.06), (0.05, 0.05), (-0.22, 0.05), (-0.22, -0.02)], RIM, color=COPING, mat=PAINT)


def sapling(b, at, y, tall, rng, color=(92, 80, 70)):
    """A young tree of several stems, bare in winter."""
    def grow_(p, way, length, thick, depth):
        q = p + way * length
        b.beam(p, q, thick, thick, up=(1, 0, 0) if abs(way[1]) > 0.9 else (0, 1, 0), color=color, mat=MATTE)
        if depth:
            for _ in range(3 if depth > 1 else 2):
                turn = way + rng.normal(0, 0.42, 3) + (0, 0.12, 0)
                grow_(p + way * length * rng.uniform(0.6, 1.0), turn / np.linalg.norm(turn), length * rng.uniform(0.55, 0.8), thick * 0.55, depth - 1)
    for k in range(3):
        a = k * 2.1 + rng.uniform(0, 1)
        way = np.array([0.3 * np.cos(a), 1.0, 0.3 * np.sin(a)])
        grow_(np.array([at[0] + 0.12 * np.cos(a), y, -at[1] + 0.12 * np.sin(a)]), way / np.linalg.norm(way), 0.36 * tall, 0.055, 3)


def yard(b, fine):
    """Pale grey boards, benches along the walls, white glass lamps, a round bed, rows of tables."""
    u0, u1, v0, v1 = OPEN
    hole, kerb = box(u0, v0, u1, v1), box(u0 - 0.9, v0 - 0.9, u1, v1 + 0.9)
    bed = Point(BED).buffer(2.1, quad_segs=10)
    lay = lambda q: np.stack([q[:, 1] + 60, q[:, 0] + 60], 1)
    floor(b, box(WEST, SOUTH, DOORS, NORTH).difference(shapely.union_all([kerb, bed])), 0.0, uv=lay, color=(188, 183, 176), mat=WOOD, **(lamplit | dict(light=0.0014)))
    floor(b, kerb.difference(hole), 0.0, color=(190, 186, 178), mat=CONCRETE)
    floor(b, bed, 0.03, color=(72, 84, 46), mat=PLANTING, uv=leafy)
    b.lathe([(2.13, 0.0), (2.13, 0.05), (2.09, 0.05)], (BED[0], 0, -BED[1]), sides=40, **black)
    rng = np.random.default_rng(1916)
    for t, r in zip(rng.uniform(0, 2 * np.pi, 120), 2.0 * np.sqrt(rng.uniform(0, 1, 120))):
        tuft(fine, (BED[0] + r * np.cos(t), BED[1] + r * np.sin(t)), 0.02, rng.uniform(0.12, 0.3), ((92, 106, 56), (120, 120, 74))[int(rng.random() < 0.3)], rng, blades=7)
    sapling(fine, (BED[0] - 0.9, BED[1] + 0.8), 0.0, 4.6, rng)
    # benches: a thick plank on brackets
    plank = dict(color=(214, 164, 114), mat=WOOD)
    for a, c, wall in (((-22.2, NORTH), (-1.1, NORTH), -1), ((7.3, NORTH), (16.0, NORTH), -1), ((16.0, SOUTH), (-11.9, SOUTH), 1), ((-20.2, SOUTH), (-28.2, SOUTH), 1), ((WEST, -7.2), (WEST, 9.9), 0)):
        a, c = np.array(a), np.array(c)
        off = np.array((0.0, 0.24 * wall)) if wall else np.array((0.24, 0.0))
        p, q = a + off, c + off
        b.beam(up(p, 0.44), up(q, 0.44), 0.42, 0.07, caps=True, **plank, **lamplit)
        for k in range(int(np.linalg.norm(q - p) / 0.8)):
            m = p + (q - p) * (k + 0.5) / int(np.linalg.norm(q - p) / 0.8)
            fine.beam(up(m - off * 0.92, 0.1), up(m + off * 0.5, 0.4), 0.06, 0.09, color=(170, 116, 70), mat=WOOD)
    # the opening above the steps: black bars under an oak rail
    line = [(u1 + 0.65, v0 - 0.05, 0.0), (u0 - 0.1, v0 - 0.05, 0.0), (u0 - 0.1, v1 + 0.05, 0.0), (u1 + 0.65, v1 + 0.05, 0.0)]
    railing(fine, line, h=1.02, post=1.5, kind="bars", color=(28, 28, 30))
    for p, q in zip(line, line[1:]):
        fine.beam((p[0], 1.06, -p[1]), (q[0], 1.06, -q[1]), 0.075, 0.045, caps=True, **plank)
    # lamps under the eaves, and a black rail with its brackets along both long walls
    for u, v in [(u, v) for u in (8.7, -0.7, -10.1, -19.5) for v in (-8.45, 8.1)] + [(-25.8, -4.6), (-25.8, 4.6)]:
        b.lathe([(0.0, 0.03), (0.27, 0.0), (0.28, 0.05), (0.26, 0.2), (0.18, 0.34), (0.05, 0.42), (0.03, 0.46)], (u, 5.05, -v), sides=14, color=(255, 240, 216), mat=LAMP, light=0.4, prog=WITH_POWER)
        fine.beam((u, 5.5, -v), (u, SOFFIT_, -v), 0.02, 0.02, up=(1, 0, 0), **black)
    for v, wall in ((SOUTH + 0.35, SOUTH), (NORTH - 0.35, NORTH)):
        fine.beam((WEST + 0.4, 5.6, -v), (EAST - 0.2, 5.6, -v), 0.05, 0.05, **black)
        for u in np.arange(WEST + 1.0, EAST, 1.25):
            fine.beam((u, 5.6, -v), (u, 5.6, -wall), 0.03, 0.03, **black)
    for u, v in ((0.5, -0.6), (3.6, -0.6), (7.1, -0.45), (10.7, -0.55), (0.5, -3.9), (3.9, -3.9), (7.3, -3.8), (10.8, -3.8), (0.4, 3.7), (3.4, 3.75), (7.0, 3.75)):
        seats(fine, (u, v), 0.0, rng, table=(40, 42, 48))


def build(b, fine):
    steps(b, fine)
    terrace(b, fine)
    strip_window(b)
    walls_(b)
    eaves(b, fine)
    yard(b, fine)
