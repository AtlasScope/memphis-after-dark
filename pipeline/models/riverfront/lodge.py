"""Foot of the Pyramid: battered corner blocks, stucco frames with terraces, the ledge, Big Cypress Lodge and its yard.

Same axes as pyramid.py. Heights and plan are lidar; doors, logs, signs and colours follow photographs of 2021 to 2026.
"""
import numpy as np
from shapely.geometry import Point, Polygon, box

from .kit import *
from .pyramid import FACES, FOOT, FRAME, out_at, spot

WALL = (214, 184, 157)
DECKING = (178, 164, 142)
SHADE = (46, 40, 36)
LOG = (150, 104, 76)
LOG_END = (178, 128, 100)
SIDING = (132, 104, 82)
ROOF = (58, 92, 80)
DOOR = (26, 66, 58)
STONE_ = (184, 172, 152)
BATTER = 1.28


def scene(face, pts):
    return [spot(face, *p) for p in pts]


def frames(b, fine):
    """A leaning stucco frame either side of every corner, with a terrace room behind each opening."""
    room = b.glazing(bay=2.6, storey=2.75, w=1.9, h=2.35, lift=-0.1, recess=0.12, mull=(0.95, 0.6), frame=DOOR, glass=(30, 34, 36), mirror=0.1, blinds=0.3, level=0.012, cool=0.0, use=HOTEL)
    lean = lambda z: 66.35 + (FRAME - z) / BATTER
    lo, hi, z0, z1, deep = 42.9, 62.4, 10.45, 13.35, 63.4
    kw = dict(color=WALL, mat=MATTE)
    for face in FACES:
        for k in (-1, 1):
            def put(q, **c):
                p = scene(face, [(k * s, o, z) for s, o, z in q])
                quad(b, p if k > 0 else p[::-1], **c)
            low = 9.4
            end = lambda z: lean(z)  # two frames meet on the line of the corner
            put([(39.0, lean(low), low), (lo, lean(low), low), (lo, lean(z1), z1), (39.0, lean(z1), z1)], **kw)
            put([(hi, lean(low), low), (end(low), lean(low), low), (end(z1), lean(z1), z1), (hi, lean(z1), z1)], **kw)
            put([(39.0, lean(z1), z1), (end(z1), lean(z1), z1), (end(FRAME), lean(FRAME), FRAME), (39.0, lean(FRAME), FRAME)], **kw)
            start = len(b.uv)
            put([(39.0, lean(FRAME), FRAME), (end(FRAME), lean(FRAME), FRAME), (62.0, 64.4, FRAME), (39.0, 64.4, FRAME)], color=(222, 198, 176), mat=MATTE)
            if (face, k) in (("south", -1), ("west", 1), ("south", 1)):  # lamps for the steel stand on it
                wash(b, start, 0.1, lambda pos: np.where(np.maximum(abs(pos[:, 0]), abs(pos[:, 2])) > 64.5, 0.2, 0.26))
            put([(39.0, 64.0, 9.4), (39.0, lean(low), low), (39.0, lean(FRAME), FRAME), (39.0, 64.0, FRAME)], **kw)
            # the recess
            put([(lo, deep, z0), (hi, deep, z0), (hi, deep, z1), (lo, deep, z1)], color=(170, 140, 116), mat=MATTE, ao=0.45)
            put([(lo, deep, z1), (hi, deep, z1), (hi, lean(z1), z1), (lo, lean(z1), z1)], color=(150, 126, 106), mat=MATTE, ao=0.4)
            put([(lo, deep, z0), (lo, deep, z1), (lo, lean(z1), z1), (lo, lean(z0), z0)], color=WALL, mat=MATTE, ao=0.6)
            put([(hi, lean(z0), z0), (hi, lean(z1), z1), (hi, deep, z1), (hi, deep, z0)], color=WALL, mat=MATTE, ao=0.6)
            p, q = spot(face, k * (lo + 2.0), deep + 0.06, 0), spot(face, k * (hi - 4.0), deep + 0.06, 0)
            p, q = (p, q) if k > 0 else (q, p)
            b.wall((p[0], p[2]), (q[0], q[2]), z0, z0 + 2.75, part=room, color=(170, 140, 116), mat=MATTE, ao=0.6)
            if (face, k) not in (("south", -1), ("west", 1)):  # terrace railing and vent; the fourth corner is the restaurant
                rail = [spot(face, k * s, 71.2, z0) for s in np.linspace(lo - 1.0, hi + 2.0, 12)]
                railing(fine, [(p[0], -p[2], p[1]) for p in rail], h=1.05, post=1.8, kind="bars", color=(52, 50, 48), step=0.16)
                v = spot(face, k * 49.8, 73.6, 0)
                b.lathe([(0.62, z0), (0.62, 13.2), (0.45, 13.25), (0.45, 13.5), (0.8, 13.5), (0.8, 13.8), (0.0, 13.85)], (v[0], 0, v[2]), sides=12, color=WALL, mat=MATTE)
            for s in (43.0, 47.0, 51.0, 55.0, 59.0):
                p = scene(face, [(k * (s - 0.03), lean(z1) + 0.02, z1), (k * (s + 0.03), lean(z1) + 0.02, z1), (k * (s + 0.03), lean(FRAME) + 0.02, FRAME), (k * (s - 0.03), lean(FRAME) + 0.02, FRAME)])
                quad(fine, p if k > 0 else p[::-1], color=(150, 124, 104), mat=MATTE)


def blocks(b, fine):
    """The four corner blocks lean like the steel above them; the ledge runs between."""
    kw = dict(color=WALL, mat=MATTE)
    top, deck, base = 11.5, 10.45, -2.6
    out = lambda z: 78.7 + (top - z) / BATTER
    reach = {"south": ((-1, 42.5), (1, 42.0)), "north": ((-1, 41.2), (1, 42.5)), "east": ((-1, 63.0), (1, 60.0)), "west": ((-1, 42.6), (1, 43.0))}
    for face, ends in reach.items():
        for k, s in ends:
            def put(q, **c):
                p = scene(face, [(k * a, o, z) for a, o, z in q])
                quad(b, p if k > 0 else p[::-1], **c)
            put([(s, out(base), base), (out(base), out(base), base), (out(top), out(top), top), (s, out(top), top)], uv=[(0, 0), (46, 0), (46, 18), (0, 18)], **kw)
            put([(s, 73.0, base), (s, out(base), base), (s, out(top), top), (s, 73.0, top)], **kw)
            put([(s, out(top), top), (out(top), out(top), top), (out(top) - 0.55, out(top) - 0.55, top), (s, out(top) - 0.55, top)], color=(224, 204, 184), mat=MATTE)
            put([(out(top) - 0.55, out(top) - 0.55, deck), (s, out(top) - 0.55, deck), (s, out(top) - 0.55, top), (out(top) - 0.55, out(top) - 0.55, top)], ao=0.7, **kw)
            # joints in the stucco follow the slope
            for a in np.arange(s + 4.2, 80, 4.2):
                p = scene(face, [(k * (a - 0.035), out(0.5) + 0.02, 0.5), (k * (a + 0.035), out(0.5) + 0.02, 0.5), (k * (a + 0.035), out(top) + 0.02, top), (k * (a - 0.035), out(top) + 0.02, top)])
                quad(fine, p if k > 0 else p[::-1], color=(152, 126, 106), mat=MATTE)
    # terrace floor and ledge in one plate
    plan = Polygon([(-out(top), -out(top)), (out(top), -out(top)), (out(top), out(top)), (-out(top), out(top))])
    cut = shapely.unary_union([box(-42.5, -90, 42.0, -73.9), box(-42.5, 73.9, 41.2, 90), box(-90, -43, -75.7, 42.6), box(74.6, -42, 90, 42), box(78.6, -63.0, 90, 60.0)])
    hole = box(-62, -62, 62, 62)
    b.prism(plan.difference(cut).difference(hole), deck - 0.5, deck, color=DECKING, mat=CONCRETE)
    white = shapely.unary_union([box(-41, -73.4, 41, -69.8), box(-41, 69.8, 40, 73.4)])
    b.prism(white, deck, deck + 0.06, color=(214, 212, 206), mat=MATTE)


def ledges(b, fine):
    """Between the corners the ledge oversails a shaded wall; the kerb at the foot of the steel closes it on top."""
    door = b.glazing(bay=8.0, storey=7.0, w=4.2, h=4.6, lift=-1.15, recess=0.6, frame=(90, 82, 72), glass=(44, 42, 40), mirror=0.0, blinds=0.0, level=0.004, cool=0.6, use=WAREHOUSE)
    glass = b.glazing(bay=4.0, storey=3.3, w=3.2, h=2.5, recess=0.2, mull=(1.07, 1.25), frame=(70, 52, 42), glass=(26, 26, 26), mirror=0.05, blinds=0.1, level=0.014, cool=0.0, use=HOTEL)
    side = {"south": (-42.5, 42.0, 73.9, 70.4, -1.1), "north": (-41.2, 42.5, 73.9, 70.6, -1.4), "east": (-42.0, 42.0, 74.6, 72.2, 0.6), "west": (-42.6, 43.0, 75.7, 72.8, -1.8)}
    for face, (s0, s1, o, inner, ground) in side.items():
        g = ground - 1.5
        W = lambda a, c, d, y0, y1, **kw: b.wall(*[(spot(face, x, d, 0)[0], spot(face, x, d, 0)[2]) for x in (a, c)], y0, y1, **kw)
        # tan fascia with its white metal edge, then the recess under it
        W(s0, s1, o, 8.8, 11.1, color=WALL, mat=MATTE)
        W(s0, s1, o + 0.05, 11.1, 11.35, color=(236, 232, 224), mat=PAINT)
        quad(b, scene(face, [(s0, o + 0.05, 11.35), (s1, o + 0.05, 11.35), (s1, o - 0.5, 11.35), (s0, o - 0.5, 11.35)]), color=(228, 222, 212), mat=PAINT)
        quad(b, scene(face, [(s1, o - 0.5, 10.45), (s0, o - 0.5, 10.45), (s0, o - 0.5, 11.35), (s1, o - 0.5, 11.35)]), color=WALL, mat=MATTE, ao=0.7)
        quad(b, scene(face, [(s0, inner, 8.8), (s1, inner, 8.8), (s1, o, 8.8), (s0, o, 8.8)]), color=(150, 130, 112), mat=MATTE, ao=0.4)
        shade = lambda p: 0.35 + 0.4 * np.clip(1 - (p[:, 1] - ground) / 9.0, 0, 1)
        if face in ("south", "north"):
            for a, c in ((s0, s1),):
                W(a, c, inner, g, ground + 0.8, color=(150, 140, 126), mat=STONE, ao=0.6)
                W(a, c, inner, ground + 0.8, 8.8, color=SIDING, mat=WOOD, ao=shade)
            for x in ((-36.5, -26.5), (26.0, 36.0)) if face == "south" else ((-38, -28), (-18, -8), (8, 18), (28, 38)):
                W(x[0], x[1], inner + 0.05, ground + 0.9, ground + 7.5, part=glass, color=SIDING, mat=WOOD, ao=0.7)
            for x in np.arange(-40, 41, 5.0):
                if face == "south" and abs(x) < 31:
                    continue
                c = spot(face, x, o - 0.6, 0)
                b.tube([(c[0], ground - 0.5, c[2]), (c[0], 8.85, c[2])], 0.27, sides=8, caps=False, color=LOG, mat=WOOD)
        else:
            W(s0, s1, inner, g, 8.8, part=0, color=(168, 146, 124), mat=MATTE, ao=shade)
            W(s0 + 2, s1 - 2, inner + 0.05, ground, 7.0 + ground, part=door, color=(168, 146, 124), mat=MATTE, ao=shade)
            for x in np.arange(s0 + 2, s1, 8.05):
                c = spot(face, x, (o + inner) / 2, 0)
                b.box((c[0], (g + 8.8) / 2, c[2]), (0.7 if face == "north" else o - inner, 8.8 - g, 0.7), color=WALL, mat=MATTE, skip=("-y", "+y"))
        # stucco kerb that takes the foot of the steel
        for a, c in ((s0 if abs(s0) < 39 else -39.2, s1 if abs(s1) < 39 else 39.2),):
            for q, col in (([(a, 69.7, 10.45), (c, 69.7, 10.45), (c, 69.4, 11.4), (a, 69.4, 11.4)], WALL), ([(a, 69.4, 11.4), (c, 69.4, 11.4), (c, out_at(FOOT) - 0.05, FOOT + 0.12), (a, out_at(FOOT) - 0.05, FOOT + 0.12)], (228, 208, 188))):
                quad(b, scene(face, q), color=col, mat=MATTE)


def yards(b, fine):
    """Loading side to the west and east, small log pavilions in the garden to the north, the cooling plant."""
    for v in (33.5, 24.0, 14.5, -2.0, -18.0, -32.5):  # dock walls below the river side
        b.box((-81.0, 0.0, -v), (9.0, 4.6, 0.45), color=(176, 158, 136), mat=CONCRETE)
    b.box((-88.5, 0.2, -3.0), (0.4, 3.4, 78.0), color=(176, 158, 136), mat=CONCRETE)
    for k, v in enumerate((39.0, 26.5, 8.0, -4.5, -15.0, -24.0)):  # containers and compactors along the tracks
        b.box((79.0, 2.5, -v), (7.6, 2.9, 2.6), yaw=0.03 * (k % 3 - 1), color=((224, 224, 220), (206, 208, 208), (218, 214, 206))[k % 3], mat=CORRUGATED)
    b.prism(box(78.6, -62.5, 84.2, -43.0), -1, 6.4, color=WALL, mat=MATTE)
    for s in (-23.0, 23.2):
        b.prism(box(s - 2.6, 73.9, s + 2.6, 79.9), -2.6, 7.6, color=(150, 126, 102), mat=WOOD)
        gable(b, rect(s - 2.6, 73.9, s + 2.6, 79.9), 7.6, 1.2, over=0.5, wall=((150, 126, 102), WOOD), color=(112, 104, 94), mat=CORRUGATED)
    hip(b, rect(-6.6, 73.4, 6.6, 78.6), 6.9, 1.6, over=0.6, color=ROOF, mat=CORRUGATED)
    for x in (-5.8, -2.0, 2.0, 5.8):
        b.tube([(x, -2.0, -78.0), (x, 7.0, -78.0)], 0.24, sides=8, caps=False, color=LOG, mat=WOOD)
    # cooling plant in the shrubs south-east of the building, set up after 2017: three fans over tall louvres
    c, yaw = np.array([71.5, -99.4]), np.radians(47.0)
    r, f = np.array([np.cos(yaw), np.sin(yaw)]), np.array([-np.sin(yaw), np.cos(yaw)])
    ring = lambda a, d: [((c + r * x + f * y)[0], -(c + r * x + f * y)[1]) for x, y in ((-a, -d), (a, -d), (a, d), (-a, d))]
    b.block(ring(6.0, 2.9), -1.0, 3.2, color=(70, 78, 86), mat=CORRUGATED, roof=False)
    b.block(ring(6.0, 2.95), 3.2, 8.9, color=(104, 112, 118), mat=CORRUGATED, roof_color=(156, 160, 162))
    frame = dict(color=(214, 218, 220), mat=PAINT)
    corners = [c + r * x + f * y for x, y in ((-6.15, -3.05), (6.15, -3.05), (6.15, 3.05), (-6.15, 3.05))]
    for p, q in zip(corners, corners[1:] + corners[:1]):
        for h in (3.25, 5.1, 6.9, 8.85):
            b.beam((p[0], h, -p[1]), (q[0], h, -q[1]), 0.14, 0.3, **frame)
        n = 6 if np.hypot(*(q - p)) > 8 else 3
        for k in range(n + 1):
            m = p + (q - p) * k / n
            b.beam((m[0], 3.2, -m[1]), (m[0], 8.9, -m[1]), 0.2, 0.2, up=(1, 0, 0), **frame)
    for x in (-4.1, 0.0, 4.1):
        p = c + r * x
        b.lathe([(1.8, 8.9), (1.7, 9.7), (1.56, 9.7), (1.56, 9.0), (0.0, 9.0)], (p[0], 0, -p[1]), sides=18, color=(206, 210, 212), mat=METAL)
    rail = [c + r * x + f * y for x, y in ((-6.2, -3.1), (6.2, -3.1), (6.2, 3.1), (-6.2, 3.1), (-6.2, -3.1))]
    railing(fine, [(p[0], p[1], 8.9) for p in rail], h=1.1, post=1.5, kind="rails", color=(210, 212, 212))


def lodge(b, fine):
    """Big Cypress Lodge: a wide log gable, its green roof running back into the steel, and the porch over the drive."""
    front, ridge, k, half = -79.6, 17.9, 0.5, 30.5
    roof = dict(color=ROOF, mat=CORRUGATED)
    top = lambda u: ridge - k * abs(u)

    def slope(u0, u1, v0, v1, thick=0.3):
        """One roof plane between two distances from the ridge, front to back."""
        q = [(u0, top(u0), -v0), (u1, top(u1), -v0), (u1, top(u1), -v1), (u0, top(u0), -v1)]
        q = q if u1 > u0 else q[::-1]
        n = len(b.uv)
        length = abs(u1 - u0) * np.hypot(1, k)
        uv = [(0, 0), (0, length), (abs(v1 - v0), length), (abs(v1 - v0), 0)]
        quad(b, q, uv=uv if u1 > u0 else uv[::-1], **roof)
        quad(b, [(p[0], p[1] - thick, p[2]) for p in q[::-1]], color=(96, 70, 52), mat=WOOD, ao=0.6)
        return n

    for s in (-1, 1):
        slope(0, s * half, front - 1.5, -73.6)
        slope(0, s * 14.2, -73.6, -69.0)
        slope(0, s * 11.4, -69.0, -64.0)
        slope(0, s * 5.0, -64.0, -62.3)
        # rake: a dark metal edge over a long log, log purlin ends below it
        a, c = (0, top(0) - 0.05, -(front - 1.5)), (s * half, top(half) - 0.05, -(front - 1.5))
        b.beam(a, c, 0.12, 0.42, color=(60, 48, 42), mat=PAINT)
        b.tube([(0, top(0) - 0.75, -(front - 1.1)), (s * half, top(half) - 0.75, -(front - 1.1))], 0.3, sides=8, color=LOG, mat=WOOD)
        for u in (6.6, 13.2, 19.8, 26.4):
            b.tube([(s * u, top(u) - 0.55, -(front - 2.0)), (s * u, top(u) - 0.55, -front)], 0.36, sides=8, color=LOG_END, mat=WOOD)
        b.beam((s * half, top(half) - 0.1, -(front - 1.5)), (s * half, top(half) - 0.1, 73.6), 0.2, 0.3, color=(40, 62, 54), mat=PAINT)
    b.tube([(0, ridge - 0.6, -(front - 2.0)), (0, ridge - 0.6, -front)], 0.36, sides=8, color=LOG_END, mat=WOOD)

    # front wall: board siding in the middle, glass between log posts to either side
    pane = b.glazing(bay=1.55, storey=2.3, w=1.46, h=2.2, recess=0.08, frame=(44, 36, 32), glass=(24, 24, 24), mirror=0.12, blinds=0.05, level=0.018, cool=0.0, use=HOTEL)
    y0 = -2.6
    under = lambda u: top(u) - 0.35
    bay = [(-29.5, -22.0, 0), (-22.0, -12.8, 1), (-12.8, -5.4, 1), (-5.4, 6.4, 2), (6.4, 14.3, 1), (14.3, 20.2, 1), (20.2, 24.6, 1), (24.6, 29.5, 0)]
    for a, c, kind in bay:
        g = Polygon([(a, y0), (c, y0), (c, under(c)), *([(0, under(0))] if a < 0 < c else []), (a, under(a))])
        at = (0, 0, -front)
        if kind == 1:
            n = len(b.uv)
            sheet(b, g.intersection(box(-40, 0.2, 40, 30)), at, (1, 0, 0), (0, 1, 0), color=(60, 46, 38), mat=PAINT, part=pane)
            for i in range(n, len(b.uv)):
                b.uv[i] = b.uv[i] * 0 + np.stack([b.p[i][:, 0] - a, b.p[i][:, 1] + 1.4], 1)
            sheet(b, g.intersection(box(-40, y0, 40, 0.2)), at, (1, 0, 0), (0, 1, 0), color=STONE_, mat=STONE)
        elif kind == 2:
            sheet(b, g.intersection(box(-40, 7.6, 40, 30)), at, (1, 0, 0), (0, 1, 0), color=SIDING, mat=WOOD)
            sheet(b, g.intersection(box(-40, y0, 40, 7.6)), at, (1, 0, 0), (0, 1, 0), color=(60, 46, 38), mat=PAINT, part=pane)
        else:
            sheet(b, g, at, (1, 0, 0), (0, 1, 0), color=SIDING, mat=WOOD)
    log = lambda p, q, r=0.34: b.tube([p, q], r, sides=9, color=LOG, mat=WOOD)
    for u in (-29.4, -22.0, -12.8, -5.4, 6.4, 14.3, 20.2, 24.6, 29.4):
        log((u, y0, 0.25 - front), (u, under(u) - 0.3, 0.25 - front))
    for h, a, c in ((10.2, -5.4, 6.4), (7.7, -13.6, 14.9), (4.6, -22.4, 24.9)):
        log((a, h, 0.32 - front), (c, h, 0.32 - front), 0.3)
    side = [(-half + 0.8, -73.8), (half - 0.8, -73.8)]
    for u, s in ((side[0][0], -1), (side[1][0], 1)):
        p, q = ((u, -front), (u, 73.8)) if s > 0 else ((u, 73.8), (u, -front))
        b.wall(p, q, y0, under(u), color=SIDING, mat=WOOD)

    # cypress medallion and the name in bronze letters
    m = (0.5, 13.6, -front + 0.05)
    disc = Point(0, 0).buffer(2.3, quad_segs=12)
    sheet(b, disc, m, (1, 0, 0), (0, 1, 0), 0.25, 0.0, color=(196, 160, 116), side=(96, 70, 48), mat=PAINT)
    sheet(b, Point(0, 0).buffer(2.0, quad_segs=12), m, (1, 0, 0), (0, 1, 0), 0.27, color=(148, 128, 100), mat=PAINT)
    rng = np.random.default_rng(5)
    crown = shapely.unary_union([Point(1.25 * r * np.cos(a), 0.65 + 0.8 * r * np.sin(a)).buffer(0.34, quad_segs=2) for a, r in zip(rng.uniform(0, 2 * np.pi, 26), rng.uniform(0.2, 1.0, 26))])
    trunk = Polygon([(-0.5, -1.7), (-0.18, -1.1), (-0.13, 0.4), (0.13, 0.4), (0.18, -1.1), (0.55, -1.7), (0.1, -1.45), (0, -1.75), (-0.12, -1.45)])
    sheet(b, shapely.unary_union([crown, trunk]), m, (1, 0, 0), (0, 1, 0), 0.31, color=(78, 58, 42), mat=PAINT)
    for s, x0, x1, y in (("BIG CYPRESS", -3.6, 4.3, 10.95), ("LODGE", -1.7, 2.4, 10.42)):
        for g in word(s, "roboto-slab", 800, x0, x1, y, y + 0.62 if s != "LODGE" else y + 0.4):
            sheet(b, g, (0, 0, -front + 0.6), (1, 0, 0), (0, 1, 0), 0.08, 0.0, color=(206, 176, 128), side=(90, 66, 46), mat=PAINT)

    signboards(b, fine, front)

    # fieldstone chimney on the right-hand slope, with its dark iron cap
    b.box((9.2, 14.6, 72.2), (2.7, 4.6, 2.4), color=STONE_, mat=STONE)
    b.box((9.2, 17.0, 72.2), (3.0, 0.22, 2.7), color=(150, 140, 124), mat=STONE)
    b.box((9.2, 17.55, 72.2), (2.3, 0.75, 2.0), color=(58, 50, 46), mat=METAL)
    b.flat([(7.8, 17.95, 73.5), (10.6, 17.95, 73.5), (10.6, 17.95, 70.9), (7.8, 17.95, 70.9), (9.2, 18.7, 72.2)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], color=(52, 46, 44), mat=METAL)
    # weathervane over the gable: a leaping fish on an iron rod
    v = -(front - 1.0)
    b.flat([(-0.6, ridge - 0.2, v + 0.6), (0.6, ridge - 0.2, v + 0.6), (0.6, ridge - 0.2, v - 0.6), (-0.6, ridge - 0.2, v - 0.6), (0, ridge + 0.9, v)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], color=ROOF, mat=PAINT)
    fine.tube([(0, ridge + 0.8, v), (0, ridge + 4.6, v)], 0.045, sides=5, color=(40, 38, 36), mat=PAINT)
    fish = Polygon([(-0.9, 0.05), (-0.55, 0.25), (0.0, 0.32), (0.5, 0.18), (0.8, 0.42), (0.75, 0.0), (0.85, -0.35), (0.5, -0.1), (0.0, -0.25), (-0.5, -0.18)])
    for r in ((0.8, 0, 0.6), (-0.8, 0, -0.6)):
        sheet(fine, fish if r[0] > 0 else shapely.affinity.scale(fish, -1, 1, origin=(0, 0)), (0, ridge + 3.4, v), r, (0, 1, 0), 0.02, color=(44, 40, 38), mat=PAINT)
    porch(b, fine)


def signboards(b, fine, front):
    """White River Fish House on the left, Wahlburgers Wild on the right."""
    z = -front + 1.2
    c = (-15.9, 6.0, z)
    board = Polygon([(-2.6, -0.75), (-2.25, -0.95), (2.25, -0.95), (2.6, -0.75), (2.45, 0.0), (2.6, 0.75), (2.25, 0.95), (-2.25, 0.95), (-2.6, 0.75), (-2.45, 0.0)])
    arch = Polygon([(-1.6, 0.9), *[(1.6 * np.cos(a), 0.9 + 1.35 * np.sin(a)) for a in np.linspace(np.pi, 0, 13)], (1.6, 0.9)])
    lit = dict(light=0.05, prog=WITH_POWER)
    sheet(b, arch, c, (1, 0, 0), (0, 1, 0), 0.05, -0.1, color=(222, 226, 226), side=(60, 60, 56), mat=PAINT, **lit)
    trout = Polygon([(-1.5, 1.2), (-0.9, 1.75), (0.0, 2.0), (0.8, 1.7), (1.35, 1.05), (1.75, 0.9), (1.5, 0.75), (1.0, 0.9), (0.3, 1.45), (-0.5, 1.45), (-1.1, 1.15)])
    sheet(b, trout, c, (1, 0, 0), (0, 1, 0), 0.12, 0.0, color=(120, 104, 74), side=(70, 60, 44), mat=PAINT)
    sheet(b, board, c, (1, 0, 0), (0, 1, 0), 0.14, 0.0, color=(28, 62, 48), side=(24, 40, 34), mat=PAINT)
    sheet(b, board.buffer(-0.14), c, (1, 0, 0), (0, 1, 0), 0.16, color=(234, 234, 226), mat=PAINT, **lit)
    for s, x0, x1 in (("White", -2.15, -0.1), ("River", 0.2, 2.15)):
        for g in word(s, "roboto-slab", 800, x0, x1, -0.42, 0.5):
            sheet(b, g, c, (1, 0, 0), (0, 1, 0), 0.19, color=(24, 54, 44), mat=PAINT)
    for g in word("Fish House", "yellowtail", 400, -0.9, 1.5, -1.5, -1.0):
        sheet(fine, g, c, (1, 0, 0), (0, 1, 0), 0.12, 0.02, color=(196, 150, 86), side=(90, 66, 40), mat=PAINT)
    c = (17.2, 5.9, z)
    green = dict(mat=PAINT, light=0.06, prog=WITH_POWER)
    sheet(b, box(-2.45, -1.35, 2.45, 0.95), c, (1, 0, 0), (0, 1, 0), 0.12, -0.12, color=(24, 128, 60), side=(14, 70, 36), **green)
    sheet(b, Point(-0.2, 1.35).buffer(1.0, quad_segs=8), c, (1, 0, 0), (0, 1, 0), 0.16, -0.12, color=(48, 178, 84), side=(14, 70, 36), **green)
    for s, x0, x1, y0, y1 in (("wahlburgers", -2.1, 2.1, -0.35, 0.42), ("wild", -0.75, 0.75, -1.1, -0.5), ("w", -0.62, 0.22, 1.05, 1.62)):
        for g in word(s, "barlow-condensed", 700, x0, x1, y0, y1):
            sheet(b, g, c, (1, 0, 0), (0, 1, 0), 0.2, color=(240, 244, 238), mat=PAINT, light=0.22, prog=WITH_POWER)


def porch(b, fine):
    """The porch over the drive: a lower gable on battered fieldstone piers, OUTDOOR WORLD in white letters."""
    v0, v1, ridge, half, k = -103.0, -80.4, 9.35, 10.1, 0.5
    top = lambda u: ridge - k * abs(u)
    for s in (-1, 1):
        q = [(0, ridge, -v0), (s * half, top(half), -v0), (s * half, top(half), -v1), (0, ridge, -v1)]
        w = half * np.hypot(1, k)
        uv = [(0, 0), (0, w), (v1 - v0, w), (v1 - v0, 0)]
        quad(b, q if s > 0 else q[::-1], uv=uv if s > 0 else uv[::-1], color=ROOF, mat=CORRUGATED)
        quad(b, [(p[0], p[1] - 0.3, p[2]) for p in (q[::-1] if s > 0 else q)], color=(110, 82, 60), mat=WOOD, ao=0.55)
        b.beam((0, ridge - 0.05, -v0), (s * half, top(half) - 0.05, -v0), 0.12, 0.4, color=(60, 48, 42), mat=PAINT)
        b.tube([(0, ridge - 0.65, -v0 - 0.35), (s * half, top(half) - 0.65, -v0 - 0.35)], 0.26, sides=8, color=LOG, mat=WOOD)
        b.beam((s * half, top(half) - 0.12, -v0), (s * half, top(half) - 0.12, -v1), 0.16, 0.26, color=(40, 62, 54), mat=PAINT)
        for u in (4.6, 9.2):
            b.tube([(s * u, top(u) - 0.55, -v0 + 0.5), (s * u, top(u) - 0.55, -v1)], 0.27, sides=8, color=LOG_END, mat=WOOD)
        for v in (-100.2, -91.6, -83.0):  # piers taper upwards, a log post stands on each
            p, r0, r1 = (s * 8.3, -v), 1.35, 0.85
            lo = [(p[0] + r0 * a, -2.4, p[1] + r0 * c) for a, c in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
            hi = [(p[0] + r1 * a, 2.3, p[1] + r1 * c) for a, c in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
            b.flat(lo + hi, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], color=(204, 192, 168), mat=STONE)
            b.tube([(p[0], 2.2, p[1]), (p[0], top(8.3) - 0.4, p[1])], 0.36, sides=9, color=LOG, mat=WOOD)
    b.tube([(0, ridge - 0.5, -v0 + 0.6), (0, ridge - 0.5, -v1)], 0.3, sides=8, color=LOG_END, mat=WOOD)
    # cross logs and the letters, set back three metres under the gable
    z = -v0 - 3.2
    for h, w in ((4.75, 8.6), (6.2, 5.6)):
        b.tube([(-w, h, z), (w, h, z)], 0.3, sides=8, color=LOG, mat=WOOD)
    lit = dict(color=(240, 238, 230), mat=PAINT, light=0.16, prog=WITH_POWER)
    for s, x0, x1 in (("Outdoor", -6.5, 0.4), ("World", 1.3, 6.4)):
        for g in word(s, "roboto-slab", 800, x0, x1, 4.75, 6.2):
            sheet(b, g, (0, 0.15, z + 0.42), (1, 0, 0), (0, 1, 0), 0.2, 0.0, side=(120, 118, 112), **lit)
    oval = shapely.affinity.scale(Point(0, 0).buffer(1, quad_segs=10), 1.75, 0.95)
    sheet(b, oval, (0, 7.25, z + 0.4), (1, 0, 0), (0, 1, 0), 0.12, -0.1, color=(214, 146, 40), side=(60, 44, 30), mat=PAINT, light=0.05, prog=WITH_POWER)
    for s, y0, y1 in (("Bass Pro", 0.02, 0.5), ("Shops", -0.62, -0.1)):
        for g in word(s, "rokkitt", 800, -0.75 if s != "Shops" else -0.6, 1.25 if s != "Shops" else 0.9, y0, y1):
            sheet(fine, g, (0, 7.25, z + 0.4), (1, 0, 0), (0, 1, 0), 0.15, color=(120, 30, 26), mat=PAINT)
    # lamps under the porch roof
    for v in (-96.0, -88.0):
        for u in (-4.2, 4.2):
            b.lathe([(0.0, 0.0), (0.2, 0.06), (0.24, 0.3), (0.12, 0.5), (0.0, 0.5)], (u, top(u) - 1.6, -v), sides=8, color=(255, 214, 150), mat=LAMP, light=6.0, prog=WITH_POWER)
            fine.tube([(u, top(u) - 1.1, -v), (u, top(u) - 0.3, -v)], 0.02, sides=4, caps=False, color=(40, 36, 34), mat=PAINT)


def shade(b, fine, c, wide, deep, turn=0.0, eave=12.7, rise=0.65):
    """A grey canopy with a short ridge on four posts. c: its middle in plan, wide along the terrace, deep across it."""
    t = np.radians(turn)
    at = lambda u, v, y: (c[0] + u * np.cos(t) - v * np.sin(t), y, -(c[1] + u * np.sin(t) + v * np.cos(t)))
    w, d, r = wide / 2, deep / 2, max(wide - deep, 0.6) / 2
    q = [at(-w, -d, eave), at(w, -d, eave), at(w, d, eave), at(-w, d, eave), at(-r, 0, eave + rise), at(r, 0, eave + rise)]
    faces = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
    b.flat(q, faces, color=(92, 90, 88), mat=PAINT)
    b.flat(q, [f[::-1] for f in faces], color=(80, 78, 76), mat=PAINT, ao=0.6)
    for u, v in ((-w + 0.2, -d + 0.2), (w - 0.2, -d + 0.2), (w - 0.2, d - 0.2), (-w + 0.2, d - 0.2)):
        fine.beam(at(u, v, 10.4), at(u, v, eave + 0.05), 0.08, 0.08, color=(52, 50, 48), mat=PAINT)
    for u in (-w / 2, w / 2):
        fine.box(at(u, 0, 11.2), (1.5, 0.06, 0.9), yaw=-t, color=(70, 58, 48), mat=WOOD)
        fine.box(at(u, 0, 10.8), (0.1, 0.75, 0.1), color=(50, 46, 44), mat=PAINT)
        for v in (-0.85, 0.85):
            fine.box(at(u, v, 10.88), (1.4, 0.06, 0.36), yaw=-t, color=(56, 50, 46), mat=PAINT)
            fine.box(at(u, v, 10.66), (1.2, 0.4, 0.08), yaw=-t, color=(46, 42, 40), mat=PAINT)
        fine.lathe([(0.0, eave - 0.32), (0.06, eave - 0.28), (0.07, eave - 0.2), (0.0, eave - 0.12)], at(u, 0, 0), sides=5, color=(255, 190, 112), mat=LAMP, light=0.9, prog=WITH_POWER)


def bulbs(fine, p, q, sag, step=1.0):
    """A string of warm bulbs from p to q, both (u, v, height)."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    n = max(int(np.linalg.norm(q - p) / step), 2)
    k = np.linspace(0, 1, n + 1)
    line = p + (q - p) * k[:, None]
    line[:, 2] -= sag * 4 * k * (1 - k)
    pts = [up(x[:2], x[2]) for x in line]
    for a, c in zip(pts, pts[1:]):
        fine.beam(a, c, 0.025, 0.025, color=(36, 34, 32), mat=PAINT)
    for x in pts[1:-1]:
        fine.lathe([(0.0, x[1] - 0.17), (0.055, x[1] - 0.1), (0.0, x[1] - 0.02)], (x[0], 0, x[2]), sides=5, color=(255, 196, 120), mat=LAMP, light=1.6, prog=WITH_POWER)


def terrace(b, fine):
    """The corner towards the river is an outdoor restaurant, three floors up: grey canopies, strings of bulbs from a tall
    pole, a barrel under an iron ring, small conifers in tubs. Below it a red canopy marks its door, beside upright kayaks.

    Placed after a drone photograph of February 2026, the light after one looking down from the deck in August 2024.
    """
    for c in ((-59.9, -76.1), (-52.6, -76.1), (-45.7, -76.1)):
        shade(b, fine, c, 6.0, 4.1)
    for c in ((-56.4, -71.5), (-49.5, -71.5)):
        shade(b, fine, c, 4.4, 4.0)
    shade(b, fine, (-62.4, -69.6), 6.2, 3.8, turn=42.0, eave=12.85)
    for v in (-57.6, -49.8):
        shade(b, fine, (-74.0, v), 5.0, 4.2, turn=90.0)
    # the floodlight pole on the corner and the strings that hang from it to the frame and back
    pole = (-77.7, -77.8)
    b.tube([up(pole, 10.4), up(pole, 17.8)], [0.13, 0.09], sides=6, color=(40, 42, 42), mat=PAINT)
    for h in (17.4, 16.5, 15.6):
        for k in (-1, 1):
            fine.box(up((pole[0] + 0.35 * k, pole[1] + 0.1 * k), h), (0.42, 0.34, 0.3), color=(48, 50, 50), mat=PAINT)
    b.lathe([(0.0, 17.75), (0.2, 17.85), (0.24, 18.05), (0.0, 18.3)], up(pole, 0), sides=6, color=(255, 122, 58), mat=LAMP, light=0.7, prog=WITH_POWER)
    for p, q, sag in (((*pole, 17.0), (-63.6, -68.5, 13.3), 0.9), ((-63.6, -68.5, 13.3), (-54.4, -73.9, 14.4), 0.35), ((-54.4, -73.9, 14.4), (-50.2, -68.5, 13.3), 0.2),
                      ((*pole, 17.0), (-68.5, -58.0, 13.3), 0.9), ((-63.4, -68.3, 13.25), (-43.2, -68.3, 13.25), 0.0)):
        bulbs(fine, p, q, sag)
    fine.beam(up((-54.4, -73.9), 10.4), up((-54.4, -73.9), 14.5), 0.09, 0.09, color=(48, 46, 44), mat=PAINT)
    # the barrel, its iron ring, the conifers, and pools of blue light on the floor
    b.lathe([(0.62, 10.45), (0.62, 11.7), (0.0, 11.7)], up((-57.0, -69.0), 0), sides=8, color=(120, 92, 74), mat=BRICK)
    b.lathe([(0.55, 11.7), (0.7, 12.2), (0.72, 12.6), (0.56, 13.2), (0.0, 13.2)], up((-57.0, -69.0), 0), sides=10, color=(104, 76, 54), mat=WOOD)
    ring = [up((-57.0 + 1.15 * np.cos(a), -69.0 + 1.15 * np.sin(a)), 14.4) for a in np.linspace(0, 2 * np.pi, 13)]
    for x, y in zip(ring, ring[1:]):
        fine.beam(x, y, 0.05, 0.16, color=(44, 42, 40), mat=PAINT)
    for x in ring[:-1:4]:
        fine.beam((x[0], 10.4, x[2]), x, 0.06, 0.06, color=(44, 42, 40), mat=PAINT)
    for c, h in (((-64.0, -76.4), 2.7), ((-56.2, -76.6), 2.3), ((-49.2, -76.6), 2.4), ((-75.6, -66.0), 3.6), ((-70.5, -76.6), 1.5)):
        b.lathe([(0.45, 10.45), (0.52, 11.0), (0.0, 11.0)], up(c, 0), sides=8, color=(74, 64, 56), mat=WOOD)
        b.lathe([(0.0, 10.95), (0.78, 11.2), (0.62, 11.2 + 0.4 * (h - 0.5)), (0.3, 10.9 + 0.75 * h), (0.0, 10.95 + h)], up(c, 0), sides=8, color=(52, 72, 52), mat=PLANTING)
    for c, r in (((-60.0, -73.0), 1.9), ((-52.9, -73.4), 2.2), ((-67.2, -75.4), 1.8)):
        a = np.linspace(0, 2 * np.pi, 13)[:-1]
        rim = [up((c[0] + r * np.cos(k), c[1] + r * np.sin(k)), 10.475) for k in a]
        fine.add([up(c, 10.475), *rim], [(0, 1, 0)] * 13, [(0, k + 1, (k + 1) % 12 + 1) for k in range(12)], color=DECKING, mat=MIRROR, uv=washed(1.0, 0.42, *([0.02] * 12)))
    # the red canopy over the walk to the lift, and kayaks stood up in a cone
    e, d = np.array([-26.8, -90.1]), np.array([-2.4, 5.8]) / np.hypot(2.4, 5.8)
    o = np.array([-d[1], d[0]])
    at = lambda s, a, y: up(e + d * a - o * s, y)
    red, back = dict(color=(150, 44, 58), mat=PAINT), dict(color=(110, 34, 44), mat=PAINT, ao=0.6)
    for a0, a1 in ((0.0, 6.4),):
        q = [at(-1.75, a0, 1.6), at(1.75, a0, 1.6), at(1.75, a1, 1.6), at(-1.75, a1, 1.6), at(0, a0, 3.1), at(0, a1, 3.1), at(-1.75, a0, 1.25), at(1.75, a0, 1.25), at(1.75, a1, 1.25), at(-1.75, a1, 1.25)]
        faces = [(1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (6, 7, 1, 0), (7, 8, 2, 1), (9, 6, 0, 3)]
        b.flat(q, faces, **red)
        b.flat(q, [f[::-1] for f in faces], **back)
    for s in (-1.65, 1.65):
        for a in (0.1, 6.2):
            fine.beam(at(s, a, -1.3), at(s, a, 1.4), 0.07, 0.07, color=(44, 42, 40), mat=PAINT)
    for g in word("MISSISSIPPI", "alegreya", 800, -1.0, 1.0, 1.78, 2.02) + word("TERRACE", "alegreya", 800, -0.7, 0.7, 1.45, 1.66):
        sheet(fine, g, at(0, -0.02, 0.0), (o[0] * -1, 0, o[1]), (0, 1, 0), 0.02, color=(236, 230, 224), mat=PAINT)
    for k, c in enumerate(((232, 164, 34), (196, 44, 34), (38, 84, 150), (226, 120, 30), (60, 66, 72), (214, 178, 44))):
        a = k * np.pi / 3 + 0.3
        foot, top = np.array([np.cos(a), np.sin(a)]) * 1.15 + (-20.1, -96.5), np.array([np.cos(a), np.sin(a)]) * 0.28 + (-20.1, -96.5)
        pts = [up(foot + (top - foot) * t, -1.0 + 4.0 * t) for t in (0.0, 0.12, 0.35, 0.65, 0.88, 1.0)]
        b.tube(pts, [0.03, 0.2, 0.36, 0.36, 0.2, 0.03], sides=6, color=c, mat=PAINT)
    flag_at = (-25.6, -84.4)
    b.tube([up(flag_at, -1.5), up(flag_at, 8.2)], 0.08, sides=6, color=(196, 198, 198), mat=METAL)
    flag(b, flag_at, 8.0, w=2.4, h=1.5, heading=1.2)
    # red letters of the boat dealer on a low kerb along the bend of the drive, read from the drive
    curve = lambda t: np.array([-29.9 + 1.9 * t + 1.5 * np.sin(np.pi * t) * -1, -122.6 + 19.4 * t])
    row = "TRACKER BOAT CENTER"
    n = len(row)
    for i, ch in enumerate(row):
        if ch == " ":
            continue
        p, q = curve((i + 0.08) / n), curve((i + 0.92) / n)
        d = (q - p) / np.linalg.norm(q - p)
        for g in word(ch, "archivo-black", 400, 0, float(np.linalg.norm(q - p)), 0, 1.45):
            sheet(b, g, (p[0], -0.75, -p[1]), (d[0], 0, -d[1]), (0, 1, 0), 0.25, 0.0, color=(176, 34, 30), side=(110, 26, 24), mat=PAINT, light=0.10, prog=WITH_POWER)
    for i in range(10):
        p, q = curve(i / 10), curve((i + 1) / 10)
        b.beam((p[0], -0.95, -p[1]), (q[0], -0.95, -q[1]), 0.5, 0.45, color=(150, 146, 138), mat=CONCRETE)


def build():
    b, fine = MeshBuilder("pyramid-foot"), MeshBuilder("pyramid-foot-fine")
    b.ground = fine.ground = -1.0
    frames(b, fine)
    blocks(b, fine)
    ledges(b, fine)
    yards(b, fine)
    lodge(b, fine)
    terrace(b, fine)
    return b, fine
