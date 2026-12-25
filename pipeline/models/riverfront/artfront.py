"""The museum's side on Front Street: the recess under the canopy, the lobby through which one looks into the court, the rooms
behind the long windows, and the brick steps to sit on.

Placed after photographs of November and December 2026. The lobby and the rooms are real spaces behind frames without panes,
because clear glass by day hardly shows; what hangs and stands in the rooms is invented.
"""
import numpy as np
from shapely.geometry import Polygon, box

from .artcourt import DOORS, EAST, NORTH, SOUTH, lamplit
from .artparts import *

GATE = (-10.6, 9.9)  # the recess, south and north
FRONT, HIGH = U - 8.2, 5.75  # its back wall and its ceiling
LOFT = 6.33  # ceiling of the lobby
GLASS_ = U - 0.45  # line of the long windows
STREET = lambda v: float(np.interp(v, (-44, -26, -20, -14, -2, 10, 22, 28, 34, 40, 46), (-0.16, -0.24, -0.35, -0.62, -0.8, -0.98, -1.2, -1.5, -1.72, -1.88, -2.1)))
frame = dict(color=BRONZE, mat=PAINT)


def bars(b, p, q, y0, y1, bay, levels=(), wide=0.07, deep=0.14):
    """An open frame from plan point p to q: uprights every `bay`, level bars at head, foot and `levels`."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    L = np.linalg.norm(q - p)
    n = max(1, round(L / bay))
    for k in range(n + 1):
        m = p + (q - p) * k / n
        size = (deep, y1 - y0, wide) if abs(p[0] - q[0]) < 1e-6 else (wide, y1 - y0, deep)
        b.box((m[0], (y0 + y1) / 2, -m[1]), size, skip=("+y", "-y"), **frame)
    for y in (y0 + wide / 2, y1 - wide / 2, *levels):
        b.beam(up(p, y), up(q, y), deep * 0.9, wide, **frame)


def recess_(b):
    """Timber on both sides, two tall posts, a ceiling of polished metal that runs out into the canopy."""
    v0, v1 = GATE
    deep = U - FRONT
    lit = dict(light=0.004, prog=WITH_POWER)
    side = box(0, 0, deep, HIGH)
    p, q = (U, v0), (FRONT, v0)
    boards(b, p, q, side.difference(box(2.7, -1, 3.75, 2.55)).difference(box(4.6, -1, 5.75, 2.55)), joint=2.75, **lit)
    for x0, x1 in ((2.7, 3.75), (4.6, 5.75)):
        recess(b, p, q, x0, x1, 0.0, 2.55, 0.35, dict(color=(140, 92, 52), mat=WOOD, ao=0.6), color=(22, 22, 24), mat=GLASS)
    boards(b, (FRONT, v1), (U, v1), side, joint=2.75, **lit)
    floor(b, box(FRONT, v0, U + 1.2, v1), 0.0, color=(214, 200, 180), mat=CONCRETE, light=0.0012, prog=WITH_POWER)
    for v in (v0 + 6.9, v1 - 6.4):
        post(b, (U - 0.6, v), 0.0, HIGH, 0.62, **lit)
    for a, c in ((v0 - 0.35, v0), (v1, v1 + 0.35)):  # narrow boarded piers between the recess and the windows
        boards(b, (U - 0.01, a), (U - 0.01, c), box(0, 0, 0.35, SOFFIT), **lit)
    mirror = dict(color=(196, 160, 124), mat=METAL, ao=0.75, light=0.0018, prog=WITH_POWER)
    under(b, box(FRONT, v0, U + 3.3, v1), HIGH, **mirror)
    for u in np.arange(FRONT + 1.5, U + 3, 1.6):  # joints between its sheets
        b.box((u, HIGH - 0.004, -(v0 + v1) / 2), (0.018, 0.006, v1 - v0), color=(96, 74, 56), mat=PAINT, skip=("+y",))
    for v in np.arange(v0 + 2.5, v1, 2.56):
        b.box(((FRONT + U + 3.3) / 2, HIGH - 0.004, -v), (U + 3.3 - FRONT, 0.006, 0.018), color=(96, 74, 56), mat=PAINT, skip=("+y",))
    # the canopy thins out over the pavement: standing seams on top, the same metal at its ends, a dark edge
    n, down = v1 - v0, float(np.hypot(3.6, TOP - HIGH))
    quad(b, [(U + 3.3, HIGH + 0.12, -v0), (U + 3.3, HIGH + 0.12, -v1), (U - 0.3, TOP + 0.05, -v1), (U - 0.3, TOP + 0.05, -v0)], uv=[seam(20, down), seam(20 + n, down), seam(20 + n, 0), seam(20, 0)], color=(196, 204, 210), mat=MIRROR)
    b.box((U + 3.3, HIGH + 0.06, -(v0 + v1) / 2), (0.05, 0.14, n), color=(44, 44, 46), mat=PAINT)
    for v, s in ((v0, -1), (v1, 1)):
        q = [(U, HIGH, -v), (U + 3.3, HIGH, -v), (U + 3.3, HIGH + 0.12, -v), (U, TOP, -v)]
        quad(b, q if s < 0 else q[::-1], color=(214, 200, 180), mat=METAL)
    for u, v in ((U - 3.4, v0 + 3.6), (U - 3.4, v0 + 7.4), (U - 4.6, v1 - 7.6), (U - 3.4, v1 - 3.0)):  # opal domes on thin rods
        b.lathe([(0.0, 0.03), (0.27, 0.0), (0.28, 0.05), (0.25, 0.2), (0.17, 0.32), (0.04, 0.4)], (u, 2.95, -v), sides=14, color=(255, 240, 216), mat=LAMP, light=0.4, prog=WITH_POWER)
        b.beam((u, 3.35, -v), (u, HIGH, -v), 0.02, 0.02, up=(1, 0, 0), color=(30, 30, 32), mat=PAINT)


def lobby(b, fine):
    """From the street doors through to the porch at the court, one tall room lined with timber."""
    v0, v1 = GATE
    low = dict(light=0.0035, prog=WITH_POWER)
    floor(b, box(DOORS, v0, FRONT, v1), 0.0, color=(188, 180, 168), mat=CONCRETE, ao=0.45, light=0.0016, prog=WITH_POWER)
    under(b, box(EAST, v0, FRONT, v1), LOFT, color=(168, 114, 68), mat=WOOD, ao=0.4, **low)
    boards(b, (FRONT, v0), (EAST, v0), box(0, 0, FRONT - DOORS, LOFT).union(box(0, 3.0, FRONT - EAST, LOFT)), joint=2.75, ao=0.45, **low)
    boards(b, (EAST, v1), (FRONT, v1), box(DOORS - EAST, 0, FRONT - EAST, LOFT).union(box(0, 3.0, FRONT - EAST, LOFT)), joint=2.75, ao=0.45, **low)
    face(b, (FRONT - 0.01, v1), (FRONT - 0.01, v0), HIGH, LOFT, color=(120, 84, 52), mat=WOOD, ao=0.4, **low)
    floor(b, box(EAST, v0, DOORS + 0.2, v1), 3.02, color=(120, 90, 62), mat=MATTE, ao=0.4)
    face(b, (DOORS + 0.2, v0), (DOORS + 0.2, v1), 2.98, 3.3, color=PALE_TIMBER, mat=WOOD, ao=0.5, **low)
    bars(b, (FRONT, v0), (FRONT, v1), 0.0, HIGH, 1.71, (2.6,))
    b.box((FRONT + 0.1, 2.95, -(v0 + v1) / 2), (0.34, 0.55, v1 - v0), color=TIMBER, mat=WOOD, light=0.004, prog=WITH_POWER)
    bars(b, (EAST, NORTH), (EAST, SOUTH), 3.5, 6.33, 1.6)
    bars(b, (DOORS, NORTH), (DOORS, SOUTH), 0.0, 3.0, 1.6)
    for v in (v0 + 9.0, v0 + 12.4):  # door leaves in timber frames
        for y0, y1 in ((0.0, 0.25), (2.3, 2.6)):
            b.box((FRONT, (y0 + y1) / 2, -(v + 0.85)), (0.1, y1 - y0, 1.7), color=TIMBER, mat=WOOD)
        for e in (0.0, 0.85, 1.7):
            b.box((FRONT, 1.3, -(v + e)), (0.1, 2.6, 0.12), color=TIMBER, mat=WOOD, skip=("+y", "-y"))
    # a wide hanging the colour of embers, seen through the upper panes
    t = np.linspace(0, 1, 25)
    top = 4.25 + 0.75 * np.sin(2.1 * np.pi * t + 0.6) * (0.4 + 0.6 * t) + 0.22 * np.sin(9.0 * t + 1.0)
    cloth = Polygon([(12.6, 2.4), (0.0, 2.4), *zip(12.6 * t, top)])
    for u, z, shape, way in ((30.6, 9.6, cloth, 1), (30.56, 9.6 - 12.6, shapely.affinity.scale(cloth, -1, 1, origin=(6.3, 0)), -1)):
        sheet(b, shape, (u, 0, z), (0, 0, -way), (0, 1, 0), color=(212, 66, 28), mat=PLANTING, light=0.006, prog=WITH_POWER)
    b.box((26.4, 0.55, -5.2), (1.0, 1.1, 5.2), color=PALE_TIMBER, mat=WOOD, **low)
    b.box((26.4, 1.12, -5.2), (1.2, 0.06, 5.4), color=(216, 208, 196), mat=STONE)
    for u in (22.0, 28.4, 32.6):
        for v in (-7.0, -1.0, 5.6):
            fine.lathe([(0.0, 0.02), (0.15, 0.0), (0.16, 0.05), (0.02, 0.24)], (u, 4.0, -v), sides=10, color=(255, 236, 206), mat=LAMP, light=0.5, prog=WITH_POWER)
            fine.beam((u, 4.2, -v), (u, LOFT, -v), 0.015, 0.015, up=(1, 0, 0), color=(30, 30, 32), mat=PAINT)
    b.text("55", (FRONT + 0.1, 2.1, -(v0 + 1.4)), right=(0, 0, -1), cap=0.3, font="barlow", weight=600, depth=0.01, color=(236, 232, 224))


def rooms(b, fine):
    """The long windows on both sides of the recess, timber posts and pale rooms behind them."""
    rng = np.random.default_rng(5511)
    for v0, v1 in ((-V + 0.8, GATE[0] - 0.35), (GATE[1] + 0.35, V - 0.7)):
        back = GLASS_ - 6.2
        wall = dict(mat=MATTE, prog=WITH_POWER)
        ribbed(b, (U, v0), (U, v1), box(0, STREET(v1) - 1.0, v1 - v0, 0.0))
        floor(b, box(GLASS_ - 0.1, v0, U, v1), 0.0, color=(206, 192, 172), mat=CONCRETE)
        under(b, box(GLASS_ - 0.1, v0, U, v1), SOFFIT, color=(176, 160, 138), mat=MATTE, ao=0.6)
        bars(b, (GLASS_, v0), (GLASS_, v1), 0.0, SOFFIT, 1.55, wide=0.06, deep=0.12)
        floor(b, box(back, v0, GLASS_, v1), 0.01, uv=lambda q: q[:, ::-1] + 60, color=(176, 132, 88), mat=WOOD, ao=0.5, light=0.002, prog=WITH_POWER)
        under(b, box(back, v0, GLASS_, v1), SOFFIT, color=(222, 216, 204), ao=0.35, light=0.004, **wall)
        face(b, (back, v0), (back, v1), 0.0, SOFFIT, color=(230, 220, 200), ao=0.45, light=0.011, **wall)
        face(b, (GLASS_, v0), (back, v0), 0.0, SOFFIT, color=(228, 218, 198), ao=0.5, light=0.008, **wall)
        face(b, (back, v1), (GLASS_, v1), 0.0, SOFFIT, color=(228, 218, 198), ao=0.5, light=0.008, **wall)
        n = round((v1 - v0) / 3.1)
        for k in range(1, n):
            post(b, (GLASS_ - 0.62, v0 + (v1 - v0) * k / n), 0.0, SOFFIT, 0.42, ao=0.65, light=0.003, prog=WITH_POWER)
        # pictures on the back wall, a few things on plinths
        v = v0 + 2.0
        while v < v1 - 3.0:
            w, h = rng.uniform(1.0, 2.4), rng.uniform(0.9, 1.6)
            tone = np.array([(172, 60, 44), (46, 84, 120), (206, 162, 70), (70, 104, 84), (60, 52, 60), (196, 140, 120)][rng.integers(6)])
            y = 1.5
            b.box((back + 0.03, y, -(v + w / 2)), (0.06, h, w), color=(40, 34, 30), mat=PAINT)
            for x0, x1, e0, e1, k in ((0.05, w - 0.05, 0.05, h - 0.05, 1.0), (0.05, w * rng.uniform(0.3, 0.7), 0.05, h * rng.uniform(0.4, 0.8), 0.6), (w * rng.uniform(0.4, 0.6), w - 0.12, h * rng.uniform(0.5, 0.7), h - 0.12, 1.35)):
                face(b, (back + 0.065 + 0.004 * k, v + x0), (back + 0.065 + 0.004 * k, v + x1), y - h / 2 + e0, y - h / 2 + e1, color=tuple(np.clip(tone * k, 0, 255)), mat=MATTE, ao=0.6, light=0.008, prog=WITH_POWER)
            if rng.random() < 0.45:
                at = (back + 2.8 + rng.uniform(0, 1.2), v + w + 0.6)
                fine.box((at[0], 0.5, -at[1]), (0.55, 1.0, 0.55), color=(236, 232, 224), mat=MATTE, ao=0.6)
                fine.lathe([(0.1, 1.0), (0.19, 1.22), (0.11, 1.45), (0.16, 1.6), (0.0, 1.66)], (at[0], 0, -at[1]), sides=12, color=((120, 74, 50), (52, 66, 74), (190, 176, 150))[rng.integers(3)], mat=PAINT, ao=0.7)
            v += w + rng.uniform(0.9, 2.2)
        for m in np.arange(v0 + 1.5, v1 - 1, 3.1):
            fine.box((back + 1.6, SOFFIT - 0.05, -m), (0.12, 0.08, 1.4), color=(255, 238, 210), mat=LAMP, light=0.6, prog=WITH_POWER)


def steps(b, fine):
    """The gallery floor is level and Front Street falls to the north: wide brick steps, more of them the further down."""
    foot = STREET(V) - 0.9
    # north of the entrance four long benches, a single low one to the south
    for k in range(4):
        step(b, U - 0.02, U + 0.9 * (4 - k), GATE[1] + 0.02, V - 0.05, foot, -0.42 * (4 - k), faces="esn")
    step(b, U - 0.02, U + 0.9, -V + 0.05, GATE[0] - 0.02, -1.3, -0.34, faces="esn")
    for k in range(1, 7):
        step(b, U + 1.0, U + 1.2 + 0.36 * k, GATE[0], GATE[1] + 0.02 - 0.004 * k, -2.0, -0.165 * k, faces="esn")
    step(b, U - 0.1, U + 1.2, GATE[0], GATE[1], -2.0, 0.0, faces="esn", cap=False)
    # pale stone cubes keep cars off the pavement
    for v in np.arange(-6.5, 40, 3.85):
        y = STREET(v) - 0.05
        stone = dict(color=(224, 214, 196), mat=MATTE)
        for (r0, y0), (r1, y1) in zip(((0.23, 0.0), (0.27, 0.05), (0.27, 0.38)), ((0.27, 0.05), (0.27, 0.38), (0.22, 0.44))):
            a, c = (ccw(np.asarray(box(-r, -r, r, r).buffer(-0.08).buffer(0.08, quad_segs=2).exterior.coords)[:-1]) + (U + 8.3, v) for r in (r0, r1))
            for i in range(len(a)):
                j = (i + 1) % len(a)
                quad(fine, [up(a[i], y + y0), up(a[j], y + y0), up(c[j], y + y1), up(c[i], y + y1)], **stone)
        fine.box((U + 8.3, y + 0.43, -v), (0.42, 0.02, 0.42), **stone)


def build(b, fine):
    recess_(b)
    lobby(b, fine)
    rooms(b, fine)
    steps(b, fine)
