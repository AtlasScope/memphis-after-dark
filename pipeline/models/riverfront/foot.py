"""Foot of the Pyramid: battered corner blocks, stucco frames with terraces, the ledge, the drive and the yards.

Same axes as pyramid.py. Heights and plan are lidar; doors, furniture, lamp posts and colours follow photographs of 2021 to
2026, most of all one from a drone in February 2026. The lodge and the north door have modules of their own.
"""
import numpy as np
from shapely.geometry import Point, Polygon, box

from . import forecourt, lodge, northside, yard
from .kit import *
from .plants import conifer
from .pyramid import FACES, FOOT, FRAME, out_at, spot

WALL = (180, 156, 134)
DECKING = (178, 164, 142)
POST = (150, 96, 74)  # peeled logs in the shade of the ledge
SIDING = (112, 98, 84)
TEAL = (30, 98, 84)
DOOR = (26, 66, 58)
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
            end = lean  # two frames meet on the line of the corner
            put([(39.0, lean(low), low), (lo, lean(low), low), (lo, lean(z1), z1), (39.0, lean(z1), z1)], **kw)
            start = len(b.uv)
            put([(hi, lean(low), low), (end(low), lean(low), low), (end(z1), lean(z1), z1), (hi, lean(z1), z1)], **kw)
            if (face, k) in (("south", -1), ("west", 1)):  # green strays onto the end of the leaning frame
                wash(b, start, 0.0, lambda pos: 0.14 * np.exp(-(68.5 - np.maximum(abs(pos[:, 0]), abs(pos[:, 2]))) / 5.0))
            put([(39.0, lean(z1), z1), (end(z1), lean(z1), z1), (end(FRAME), lean(FRAME), FRAME), (39.0, lean(FRAME), FRAME)], **kw)
            start = len(b.uv)
            put([(39.0, lean(FRAME), FRAME), (end(FRAME), lean(FRAME), FRAME), (62.0, 64.4, FRAME), (39.0, 64.4, FRAME)], color=(188, 167, 149), mat=MATTE)
            if (face, k) in (("south", -1), ("west", 1), ("south", 1)):  # lamps for the steel stand on it
                wash(b, start, 0.1, lambda pos: np.where(np.maximum(abs(pos[:, 0]), abs(pos[:, 2])) > 64.5, 0.2, 0.26))
            start = len(b.uv)
            put([(39.0, 64.0, 9.4), (39.0, lean(low), low), (39.0, lean(FRAME), FRAME), (39.0, 64.0, FRAME)], **kw)
            if (face, k) == ("south", 1):
                wash(b, start, 0.05, 0.15)
            # the recess
            put([(lo, deep, z0), (hi, deep, z0), (hi, deep, z1), (lo, deep, z1)], color=(150, 124, 102), mat=MATTE, ao=0.45)
            put([(lo, deep, z1), (hi, deep, z1), (hi, lean(z1), z1), (lo, lean(z1), z1)], color=(132, 110, 92), mat=MATTE, ao=0.4)
            put([(lo, deep, z0), (lo, deep, z1), (lo, lean(z1), z1), (lo, lean(z0), z0)], color=WALL, mat=MATTE, ao=0.6)
            put([(hi, lean(z0), z0), (hi, lean(z1), z1), (hi, deep, z1), (hi, deep, z0)], color=WALL, mat=MATTE, ao=0.6)
            p, q = spot(face, k * (lo + 2.0), deep + 0.06, 0), spot(face, k * (hi - 4.0), deep + 0.06, 0)
            p, q = (p, q) if k > 0 else (q, p)
            b.wall((p[0], p[2]), (q[0], q[2]), z0, z0 + 2.75, part=room, color=(150, 124, 102), mat=MATTE, ao=0.6)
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
    inner = {"south": 68.4, "north": 68.2, "east": 73.0, "west": 72.7}  # their return walls start at the wall under the ledge
    for face, ends in reach.items():
        for k, s in ends:
            def put(q, **c):
                p = scene(face, [(k * a, o, z) for a, o, z in q])
                quad(b, p if k > 0 else p[::-1], **c)
            put([(s, out(base), base), (out(base), out(base), base), (out(top), out(top), top), (s, out(top), top)], uv=[(0, 0), (46, 0), (46, 18), (0, 18)], **kw)
            put([(s, inner[face], base), (s, out(base), base), (s, out(deck), deck), (s, inner[face], deck)], **kw)
            # its parapet: beside the drop to the exit stairs, only the end of it where the terrace goes on
            near = out(top) - 0.55 if face == "east" else 73.4
            put([(s, near, deck), (s, out(deck), deck), (s, out(top), top), (s, near, top)], **kw)
            if face != "east":
                put([(s, near, top), (s, out(top) - 0.55, top), (s + 0.4, out(top) - 0.55, top), (s + 0.4, near, top)], color=(224, 204, 184), mat=MATTE)
                put([(s + 0.4, out(top) - 0.55, deck), (s + 0.4, near, deck), (s + 0.4, near, top), (s + 0.4, out(top) - 0.55, top)], ao=0.7, **kw)
                put([(s + 0.4, near, deck), (s, near, deck), (s, near, top), (s + 0.4, near, top)], **kw)
            put([(s, out(top), top), (out(top), out(top), top), (out(top) - 0.55, out(top) - 0.55, top), (s, out(top) - 0.55, top)], color=(224, 204, 184), mat=MATTE)
            put([(out(top) - 0.55, out(top) - 0.55, deck), (s, out(top) - 0.55, deck), (s, out(top) - 0.55, top), (out(top) - 0.55, out(top) - 0.55, top)], ao=0.7, **kw)
            # joints in the stucco follow the slope
            for a in np.arange(s + 4.2, 80, 4.2):
                p = scene(face, [(k * (a - 0.035), out(0.5) + 0.02, 0.5), (k * (a + 0.035), out(0.5) + 0.02, 0.5), (k * (a + 0.035), out(top) + 0.02, top), (k * (a - 0.035), out(top) + 0.02, top)])
                quad(fine, p if k > 0 else p[::-1], color=(152, 126, 106), mat=MATTE)
    # terrace floor and ledge in one plate
    plan = Polygon([(-out(top), -out(top)), (out(top), -out(top)), (out(top), out(top)), (-out(top), out(top))])
    cut = shapely.unary_union([box(-42.5, -90, 42.0, -73.7), box(-42.5, 73.7, 41.2, 90), box(-90, -43, -75.5, 42.6), box(74.4, -42, 90, 42), box(78.6, -63.0, 90, 60.0)])  # ends just behind the ledge
    hole = box(-62, -62, 62, 62)
    b.prism(plan.difference(cut).difference(shapely.unary_union([hole, *yard.wells_plan()])), deck - 0.5, deck, color=DECKING, mat=CONCRETE)
    white = shapely.unary_union([box(-41, -73.4, 41, -69.8), box(-41, 69.8, 40, 73.4)])
    b.prism(white, deck, deck + 0.06, color=(214, 212, 206), mat=MATTE)


def ledges(b, fine):
    """Between the corners the ledge oversails a shaded wall; the kerb at the foot of the steel closes it on top."""
    door = b.glazing(bay=8.0, storey=7.0, w=4.2, h=4.6, lift=-1.15, recess=0.6, frame=(90, 82, 72), glass=(44, 42, 40), mirror=0.0, blinds=0.0, level=0.004, cool=0.6, use=WAREHOUSE)
    side = {"south": (-42.5, 42.0, 73.9, 68.5, -1.1), "north": (-41.2, 42.5, 73.9, northside.BACK - 0.2, -1.4), "east": (-42.0, 42.0, 74.6, 72.2, yard.LEVEL), "west": (-42.6, 43.0, 75.7, 72.8, -1.8)}
    gaps = {"south": (39.75, 42.0), "north": (23.55, 25.8)}  # its raised edge opens where the exit stairs start
    for face, (s0, s1, o, inner, ground) in side.items():
        g, low = ground - 1.5, northside.SOFFIT if face in ("north", "south") else 8.8
        W = lambda a, c, d, y0, y1, **kw: b.wall(*[(spot(face, x, d, 0)[0], spot(face, x, d, 0)[2]) for x in (a, c)], y0, y1, **kw)
        # tan fascia with its metal edge, then the recess under it
        W(s0, s1, o, low, 10.45, color=WALL, mat=MATTE)
        edge = dict(color=(214, 190, 168) if face == "north" else (236, 232, 224), mat=PAINT)
        cuts = sorted(k * x for k in (-1, 1) for x in gaps.get(face, ()))
        for a, c in zip([s0, *cuts[1::2]], [*cuts[::2], s1]):
            W(a, c, o, 10.45, 11.1, color=WALL, mat=MATTE)
            W(a, c, o + 0.05, 11.1, 11.35, **edge)
            quad(b, scene(face, [(a, o + 0.05, 11.35), (c, o + 0.05, 11.35), (c, o - 0.5, 11.35), (a, o - 0.5, 11.35)]), **edge)
            quad(b, scene(face, [(c, o - 0.5, 10.45), (a, o - 0.5, 10.45), (a, o - 0.5, 11.35), (c, o - 0.5, 11.35)]), color=WALL, mat=MATTE, ao=0.7)
            for x, way in ((a, -1), (c, 1)) if cuts else ():
                quad(b, scene(face, [(x, o - 0.5, 10.45), (x, o - 0.5, 11.35), (x, o, 11.35), (x, o, 10.45)][::way]), color=WALL, mat=MATTE)
        quad(b, scene(face, [(s0, inner, low), (s1, inner, low), (s1, o, low), (s0, o, low)]), color=(150, 130, 112), mat=MATTE, ao=0.4)
        shade = lambda p: 0.35 + 0.4 * np.clip(1 - (p[:, 1] - ground) / 9.0, 0, 1)
        if face == "south":
            recess(b, fine, inner, low, ground, shade)
        elif face != "north":
            W(s0, s1, inner, g, 8.8, part=0, color=(168, 146, 124), mat=MATTE, ao=shade)
            W(s0 + 2, s1 - 2, inner + 0.05, ground, 7.0 + ground, part=door, color=(168, 146, 124), mat=MATTE, ao=shade)
            for x in np.arange(s0 + 2, s1, 8.05):
                c = spot(face, x, (o + inner) / 2, 0)
                b.box((c[0], (g + 8.8) / 2, c[2]), (o - inner, 8.8 - g, 0.7), color=WALL, mat=MATTE, skip=("-y", "+y"))
        # a sloping kerb, then the gutter that catches what runs off the steel
        a, c, back = -39.2, 39.2, out_at(FOOT) - 0.05
        rows = [(70.05, 10.45), (69.35, 11.4), (69.0, 11.4), (68.75, 9.75), (back, 9.75), (back, FOOT + 0.12)]
        tones = [(WALL, 1.0), ((193, 176, 159), 1.0), (WALL, 0.55), ((128, 112, 98), 0.35), ((70, 72, 74), 0.4)]
        for (o0, h0), (o1, h1), (tone, open_) in zip(rows, rows[1:], tones):
            quad(b, scene(face, [(a, o0, h0), (c, o0, h0), (c, o1, h1), (a, o1, h1)]), color=tone, mat=MATTE, ao=open_)


def recess(b, fine, back, low, ground, shade):
    """Under the south ledge: log fronts flush with it on both sides of the lodge, then open bays with the exit stairs."""
    door = b.glazing(bay=1.55, storey=2.85, w=1.47, h=2.72, recess=0.08, mull=(0.735, 0.0), frame=(120, 116, 108), glass=(20, 22, 22), mirror=0.12, blinds=0.0, level=0.012, cool=0.0, use=HOTEL)
    plaster = dict(color=northside.PLASTER, mat=MATTE, ao=shade)
    floor_ = 4.35
    for s, end, corner in ((1, 25.6, 42.0), (-1, 27.6, 42.5)):
        u0, u1 = sorted((s * 17.0, s * end))
        logs(b, box(u0, 0.0, u1, low), (0, 0, 73.9), (1, 0, 0), color=SIDING)
        logs(b, box(0, ground - 1.5, 73.9 - back, low), (s * end, 0, 73.9 if s > 0 else back), (0, 0, -s), color=SIDING, ao=0.5)
        log(b, [(s * end, ground - 1.0, 73.8), (s * end, low, 73.8)], 0.27, caps=False, color=POST, ao=0.85)
        u0, u1 = sorted((s * end, s * corner))
        b.wall((u0, back), (u1, back), ground - 1.5, low, **plaster)
        b.box((s * 35.0, (low + ground - 1.5) / 2, back + 0.3), (0.64, low - ground + 1.5, 0.75), skip=("-y", "+y"), **plaster)
        # a gallery joins the inner landing of the stair to the doors of the third floor
        b.box(((u0 + u1) / 2, floor_ - 0.14, back + 1.35), (u1 - u0, 0.28, 2.7), color=(176, 172, 164), mat=CONCRETE)
        railing(fine, [(s * (end + 0.2), -back - 2.6, floor_), (s * 37.2, -back - 2.6, floor_)], h=1.07, post=1.6, kind="bars", color=(150, 146, 138), step=0.17)
        for u in (end + 0.75, end + 6.2):
            a, c = sorted((s * u, s * (u + 1.55)))
            b.wall((a, back + 0.05), (c, back + 0.05), floor_, floor_ + 2.85, part=door, cols=1, rows=1, color=(150, 138, 122), mat=PAINT, ao=0.6)
    stairs_, rails = MeshBuilder("exits"), MeshBuilder("exits-fine")
    stairs_.ground = rails.ground = b.ground
    northside.exits(stairs_, rails, out=16.2, mid=floor_, rail=(206, 200, 190))
    b.merge(stairs_, yaw=np.pi)
    fine.merge(rails, yaw=np.pi)


# Lamp posts of the drive and its lawns: foot, ground, and which way the arm points, -1 west, 1 east, 0 south. Read in the
# drone photograph: the ones that show their foot are 8.6 m tall, the others were placed with that height.
GOOSENECKS = [
    (-59.2, -96.9, 0.40, -1), (-43.3, -100.7, -0.10, -1), (-44.2, -118.0, 0.11, -1), (-56.5, -109.8, 0.50, -1), (-10.2, -139.9, -1.66, -1), (-16.3, -129.5, -1.69, -1),
    (-21.4, -118.5, -1.64, -1), (-29.3, -93.3, -0.92, -1), (-11.1, -108.5, -1.13, 1), (-1.3, -108.6, -1.09, 1), (-17.2, -88.4, -0.97, -1), (10.0, -109.0, -1.00, 1),
    (19.0, -115.9, -1.44, 1), (13.5, -128.3, -1.15, 0), (6.8, -140.1, -1.21, 0), (20.8, -131.1, -1.88, 0), (29.1, -120.5, -1.53, 1), (24.1, -97.4, -1.21, -1),
    (19.2, -86.5, -1.03, -1), (38.6, -106.0, -0.53, -1), (39.6, -115.9, 0.03, -1), (43.1, -123.2, 0.43, 0), (52.2, -115.1, 0.29, 0),
]


def goosenecks(fine):
    """Green lamp posts with a bell shade that hangs from a ring. The street light map carries their light."""
    paint = dict(color=TEAL, mat=PAINT)
    for u, v, y, way in GOOSENECKS:
        d = np.array({-1: (-0.88, -0.47), 1: (0.88, 0.47), 0: (0.47, -0.88)}[way])
        at = lambda s, h: up((u + d[0] * s, v + d[1] * s), y + h)
        fine.lathe([(0.15, -0.3), (0.15, 0.35), (0.075, 0.6)], (u, y, -v), sides=6, **paint)
        fine.tube([at(0, 0.5), at(0, 8.0)], [0.075, 0.055], sides=6, caps=False, **paint)
        a = np.linspace(-np.pi * 0.72, np.pi * 1.0, 12)
        fine.tube([at(0.42 - 0.42 * np.cos(t), 8.18 + 0.42 * np.sin(t)) for t in a], 0.035, sides=4, caps=False, smooth=True, **paint)
        r = np.array([d[0], 0, -d[1]])
        for k in (1, -1):  # the leaping bass inside the ring
            sheet(fine, Point(0, 0).buffer(0.16, quad_segs=1).union(box(-0.24, -0.05, 0.24, 0.06)), at(0.42, 8.2), r * k, (0, 1, 0), 0.01, **paint)
        c = at(0.78, 0)
        fine.lathe([(0.32, 7.36), (0.3, 7.5), (0.14, 7.72), (0.09, 7.92), (0.0, 7.96)], c, sides=9, color=(36, 116, 100), mat=PAINT)
        fine.lathe([(0.0, 7.2), (0.2, 7.25), (0.3, 7.37)], c, sides=9, color=(255, 226, 184), mat=LAMP, light=1.5, prog=WITH_LAMPS)
        # The street light map reads what a lamp gives from its glowing surface; most of it burns up inside the closed bell,
        # so that the lens itself stays small to the eye.
        fine.lathe([(0.0, 7.4), (0.26, 7.42), (0.0, 7.44)], c, sides=6, color=(255, 226, 184), mat=LAMP, light=3.0, prog=WITH_LAMPS)


def yards(b, fine):
    """Loading side to the west and the cooling plant."""
    for v in (33.5, 24.0, 14.5, -2.0, -18.0, -32.5):  # dock walls below the river side
        b.box((-81.0, 0.0, -v), (9.0, 4.6, 0.45), color=(176, 158, 136), mat=CONCRETE)
    b.box((-88.5, 0.2, -3.0), (0.4, 3.4, 78.0), color=(176, 158, 136), mat=CONCRETE)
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


def lounge(b, fine):
    """South-east terrace: wicker seats with pale cushions, and the pole with six floodlights that colour the steel."""
    for u, v, w, d, turn in ((56.7, -64.6, 0.95, 0.9, 0.0), (58.9, -67.6, 0.95, 0.9, 0.2), (61.0, -66.7, 2.0, 0.9, 0.1), (61.4, -69.3, 0.9, 0.9, 0.0), (47.0, -66.4, 0.9, 0.9, 0.3)):
        fine.box((u, 10.65, -v), (w, 0.4, d), yaw=turn, color=(72, 58, 50), mat=WOOD)
        fine.box((u, 10.95, -v - d / 2), (w, 0.6, 0.14), yaw=turn, color=(72, 58, 50), mat=WOOD)
        fine.box((u, 10.9, -v + 0.04), (w - 0.2, 0.12, d - 0.2), yaw=turn, color=(226, 220, 210), mat=MATTE)
    fine.box((59.8, 10.85, 68.4), (1.3, 0.06, 0.8), yaw=0.2, color=(66, 62, 60), mat=PAINT)
    pole, dark = (76.8, -72.9), dict(color=(34, 36, 38), mat=PAINT)
    b.tube([up(pole, 10.4), up(pole, 17.1)], [0.12, 0.09], sides=6, **dark)
    aim = np.array([-0.76, 0.65])  # towards the south face
    for h in (15.95, 14.55, 13.1):
        fine.beam(up((pole[0] - 0.6 * aim[1], pole[1] + 0.6 * aim[0]), h - 0.32), up((pole[0] + 0.6 * aim[1], pole[1] - 0.6 * aim[0]), h - 0.32), 0.07, 0.07, **dark)
        for k in (-1, 1):
            p = np.array([pole[0] + k * 0.55 * aim[1], pole[1] - k * 0.55 * aim[0]])
            fine.tube([up(p - aim * 0.22, h), up(p + aim * 0.02, h + 0.05), up(p + aim * 0.2, h + 0.1)], [0.12, 0.27, 0.3], sides=9, **dark)


def shade(b, fine, c, wide, deep, turn=0.0, eave=12.7, rise=0.65):
    """A grey canopy with a short ridge on four posts. c: its middle in plan, wide along the terrace, deep across it."""
    t = np.radians(turn)
    at = lambda u, v, y: (c[0] + u * np.cos(t) - v * np.sin(t), y, -(c[1] + u * np.sin(t) + v * np.cos(t)))
    w, d, r = wide / 2, deep / 2, max(wide - deep, 0.6) / 2
    q = [at(-w, -d, eave), at(w, -d, eave), at(w, d, eave), at(-w, d, eave), at(-r, 0, eave + rise), at(r, 0, eave + rise)]
    faces = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
    b.flat(q, faces, color=(92, 90, 88), mat=PAINT)
    b.flat(q, [f[::-1] for f in faces], color=(150, 148, 143), mat=MATTE)  # the cloth lets some daylight through
    for u, v in ((-w + 0.2, -d + 0.2), (w - 0.2, -d + 0.2), (w - 0.2, d - 0.2), (-w + 0.2, d - 0.2)):
        fine.beam(at(u, v, 10.4), at(u, v, eave + 0.05), 0.08, 0.08, color=(52, 50, 48), mat=PAINT)
    for u in (-w / 2, w / 2):
        fine.box(at(u, 0, 11.2), (1.5, 0.06, 0.9), yaw=-t, color=(70, 58, 48), mat=WOOD)
        fine.box(at(u, 0, 10.8), (0.1, 0.75, 0.1), color=(50, 46, 44), mat=PAINT)
        for v in (-0.85, 0.85):
            fine.box(at(u, v, 10.88), (1.4, 0.06, 0.36), yaw=-t, color=(56, 50, 46), mat=PAINT)
            fine.box(at(u, v, 10.66), (1.2, 0.4, 0.08), yaw=-t, color=(46, 42, 40), mat=PAINT)
        fine.lathe([(0.0, eave - 0.32), (0.06, eave - 0.28), (0.07, eave - 0.2), (0.0, eave - 0.12)], at(u, 0, 0), sides=7, color=(200, 149, 86), mat=LAMP, light=0.9, prog=WITH_POWER)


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
        bulb = [(0.0, -0.155), (0.027, -0.142), (0.04, -0.112), (0.033, -0.078), (0.015, -0.05), (0.015, 0.0)]
        fine.lathe([(r, x[1] + y) for r, y in bulb], (x[0], 0, x[2]), sides=7, color=(200, 152, 92), mat=LAMP, light=2.4, prog=WITH_POWER)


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
    b.lathe([(0.62, 10.45), (0.62, 11.7), (0.0, 11.7)], up((-57.0, -69.0), 0), sides=16, color=(120, 92, 74), mat=BRICK)
    start = len(b.uv)
    staves = [(0.55, 11.7), (0.635, 11.93), (0.695, 12.2), (0.715, 12.45), (0.695, 12.7), (0.635, 12.97), (0.55, 13.2)]
    b.lathe([*staves, (0.55, 13.2), (0.0, 13.2)], up((-57.0, -69.0), 0), sides=20, color=(104, 76, 54), mat=WOOD)
    upright(b, start)
    for y in (11.78, 12.06, 12.84, 13.12):  # hoops
        r = np.interp([y - 0.035, y + 0.035], [s[1] for s in staves], [s[0] for s in staves]) + 0.008
        fine.lathe([(r[0], y - 0.035), (r[1], y + 0.035)], up((-57.0, -69.0), 0), sides=20, color=(58, 54, 50), mat=METAL)
    ring = [up((-57.0 + 1.15 * np.cos(a), -69.0 + 1.15 * np.sin(a)), 14.4) for a in np.linspace(0, 2 * np.pi, 13)]
    for x, y in zip(ring, ring[1:]):
        fine.beam(x, y, 0.05, 0.16, color=(44, 42, 40), mat=PAINT)
    for x in ring[:-1:4]:
        fine.beam((x[0], 10.4, x[2]), x, 0.06, 0.06, color=(44, 42, 40), mat=PAINT)
    rng = np.random.default_rng(321)
    for c, h in (((-64.0, -76.4), 2.7), ((-56.2, -76.6), 2.3), ((-49.2, -76.6), 2.4), ((-75.6, -66.0), 3.6), ((-70.5, -76.6), 1.5)):
        b.lathe([(0.45, 10.45), (0.52, 11.0), (0.0, 11.0)], up(c, 0), sides=14, color=(74, 64, 56), mat=WOOD)
        conifer(b, c, 10.95, 0.78, h, (50, 68, 50), rng, sides=10, size=0.17, leaves=45)
    for c, r in (((-60.0, -73.0), 1.9), ((-52.9, -73.4), 2.2), ((-67.2, -75.4), 1.8)):
        a = np.linspace(0, 2 * np.pi, 13)[:-1]
        rim = [up((c[0] + r * np.cos(k), c[1] + r * np.sin(k)), 10.475) for k in a]
        fine.add([up(c, 10.475), *rim], [(0, 1, 0)] * 13, [(0, k + 1, (k + 1) % 12 + 1) for k in range(12)], color=DECKING, mat=MIRROR, uv=washed(1.0, 0.42, *([0.02] * 12)))
    # the red canopy over the walk to the lift, and kayaks stood up in a cone
    e, d = np.array([-26.8, -90.1]), np.array([-2.4, 5.8]) / np.hypot(2.4, 5.8)
    o = np.array([-d[1], d[0]])
    at = lambda s, a, y: up(e + d * a - o * s, y)
    red, back = dict(color=(150, 44, 58), mat=PAINT), dict(color=(110, 34, 44), mat=PAINT, ao=0.6)
    long = 6.4
    q = [at(-1.75, 0, 1.6), at(1.75, 0, 1.6), at(1.75, long, 1.6), at(-1.75, long, 1.6), at(0, 0, 3.1), at(0, long, 3.1), at(-1.75, 0, 1.25), at(1.75, 0, 1.25), at(1.75, long, 1.25), at(-1.75, long, 1.25)]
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
    # letters of the boat dealer on a low kerb along the bend of the drive: grey faces with red sides, red by night
    curve = lambda t: np.array([-29.9 + 1.9 * t + 1.5 * np.sin(np.pi * t) * -1, -122.6 + 19.4 * t])
    row = "TRACKER BOAT CENTER"
    n = len(row)
    for i, ch in enumerate(row):
        if ch == " ":
            continue
        first = i == 0 or row[i - 1] == " "
        p, q = curve((i + (0.0 if first else 0.08)) / n), curve((i + (1.0 if first else 0.92)) / n)
        d = (q - p) / np.linalg.norm(q - p)
        for g in word(ch, "archivo-black", 400, 0, float(np.linalg.norm(q - p)), 0, 1.6 if first else 1.3):
            g, right, red = shapely.affinity.skew(g, xs=11, origin=(0, 0)), np.array([d[0], 0, -d[1]]), dict(color=(206, 44, 36), mat=PAINT)
            sheet(b, g, (p[0], -0.75, -p[1]), right, (0, 1, 0), 0.25, 0.0, color=(255, 44, 30), mat=SIGN, side=red, light=0.0024, prog=WITH_POWER)
            sheet(b, shapely.affinity.scale(g, -1, 1, origin=(0, 0)), (p[0], -0.75, -p[1]), -right, (0, 1, 0), 0.0, **red)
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
    yard.draw(b, fine)
    lodge.draw(b, fine)
    forecourt.draw(b, fine)
    terrace(b, fine)
    lounge(b, fine)
    goosenecks(fine)
    northside.draw(b, fine)
    return b, fine
