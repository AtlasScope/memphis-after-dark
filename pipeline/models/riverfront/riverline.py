"""Memphis Riverline Hotel on Main Street, 1985, and the white slab north of it.

Drawn along the tower: u from Main Street eastwards, v northwards, heights above 80.0 m NAVD88. Outlines, roof steps and the
diagonal terraces come from the 2017 lidar, the ribbon windows, cut corners and the dark lift slot from photographs. The
hotel lost its former name in February 2026 and no photograph of a new sign was found, so it carries none.
"""
import numpy as np
import shapely
from shapely.geometry import Point, Polygon

from .kit import *
from .plants import leafy, mound

CENTER = (941.8, 733.5, -18.4)
TAN_WALL, COPING, ROOF_BROWN = (160, 140, 115), (174, 158, 134), (116, 98, 87)
ROOF, CROWN = 58.6, 64.0
wall = dict(color=TAN_WALL, mat=CONCRETE)

TOWER = [(-36.6, 0.8), (-18.6, 0.8), (-13.4, -2.6), (22.4, -2.6), (25.8, 2.0), (26.3, 16.0), (23.0, 19.0), (-6.4, 19.0), (-6.4, 22.8), (-33.6, 22.8), (-36.8, 19.4), (-36.8, 12.6), (-37.6, 9.6), (-38.4, 9.2), (-38.4, 3.4)]
RAISED = [(-18.6, 0.8), (-13.4, -2.6), (22.4, -2.6), (25.8, 2.0), (26.3, 16.0), (23.0, 19.0), (-11.0, 19.0), (-18.6, 11.4)]
DECK = [(-24, -46.5), (44, -46.5), (44, 20), (-6.4, 20), (-36, 0.8), (-15.8, -20.5), (-17, -30), (-21.5, -36), (-24, -40)]
STEPS = [  # plan, foot, top
    ([(-37.5, 1.0), (-16.0, -20.5), (4.0, -40.5), (39.5, -40.5), (39.5, -20.0), (0.0, 1.0)], 5.5, 10.8),
    ([(-25.5, 1.0), (8.0, -33.8), (12.5, -33.8), (12.5, -18.0), (0.0, 1.0)], 10.8, 13.7),
    ([(-17.0, 1.0), (8.8, -26.0), (12.5, -26.0), (12.5, -19.5), (28.0, -19.5), (31.0, -23.5), (39.5, -23.5), (39.5, 15.0), (20.0, 15.0), (0.0, 1.0)], 5.5, 16.8),
    ([(-6.5, -2.0), (9.9, -18.6), (12.5, -18.6), (12.5, -2.0)], 16.8, 19.6),
]
TERRACE = [(-62.5, 3.8), (-60.0, 1.5), (-36.0, 1.2), (-36.0, 14.0), (-43.0, 19.5), (-47.5, 22.0), (-54.0, 21.4), (-62.0, 12.0)]


# The dark slot beside the western wing: its corners from the wing's end round to the cut corner of the main block
SLOT = [(-18.6, 0.8), (-18.6, 1.9), (-15.7, 1.9), (-15.7, -0.2), (-13.4, -2.6)]


def tower(b):
    """Fourteen unbroken ribbons of windows, drawn round the cut corners, with curtains behind nearly all of them."""
    ribbon_ = b.glazing(3.2, 3.0, 3.2, 1.42, lift=0.05, recess=0.22, mull=(1.0667, 0), bar=0.035, frame=(52, 49, 44), glass=(64, 62, 54), mirror=0.14, blinds=0.12, level=0.009, cool=0.0, use=HOTEL)
    slot = b.glazing(1.7, 3.0, 1.62, 2.9, mirror=0.55, blinds=0.0, recess=0.3, frame=(44, 44, 46), glass=(26, 28, 32), level=0.004, use=HOTEL)
    base, head = 5.5, 57.3
    n = len(TOWER)

    def side(p, q, top):
        face(b, p, q, base, 15.6, **wall)
        face(b, p, q, 15.6, 57.6, part=ribbon_, rows=14, **wall)
        face(b, p, q, 57.6, top, **wall)

    for i in range(n):
        p, q = TOWER[i], TOWER[(i + 1) % n]
        top = ROOF if 1 <= i <= 6 else ROOF + 0.9  # the screen wall stands on those
        if i == 1:
            face(b, p, q, head, top, **wall)  # a block of concrete that closes the slot at its upper end
        elif i == 11:
            face(b, p, q, base, ROOF, part=slot, color=(58, 58, 60), mat=PAINT)
        elif i in (7, 12):
            face(b, p, q, base, top, **wall)
        else:
            side(p, q, top)
    under(b, Polygon(SLOT), head, color=(140, 122, 100), mat=CONCRETE, ao=0.6)
    face(b, SLOT[0], SLOT[1], base, head, **(wall | dict(ao=0.8)))
    face(b, SLOT[1], SLOT[2], base, head, part=slot, color=(44, 44, 46), mat=PAINT, ao=0.7)
    face(b, SLOT[2], SLOT[3], base, head, part=slot, color=(44, 44, 46), mat=PAINT, ao=0.8)
    side(SLOT[3], SLOT[4], head)
    # In it stand two sharp prisms of dark polished stone, one a little behind the other.
    for tip in ([(-18.45, 1.5), (-17.35, 0.0), (-17.1, 1.5)], [(-16.95, 1.7), (-16.2, 0.55), (-15.95, 1.7)]):
        for p, q in zip(tip, tip[1:]):
            for k in range(26):
                y0, y1 = base + 2 * k, min(base + 2 * k + 1.96, head)
                face(b, p, q, y0, y1, color=(74, 74, 76), mat=PAINT)
    # Where the tower reaches beyond the deck it stands on a plain ground floor, set back a little.
    beyond = Polygon(TOWER).difference(Polygon(DECK).buffer(0))
    for g in getattr(beyond, "geoms", [beyond]):
        if g.area > 0.05:
            under(b, g, base, color=(140, 126, 106), mat=CONCRETE, ao=0.6)
    stand = Polygon(TOWER).buffer(-0.7, join_style="mitre").difference(Polygon(DECK).buffer(-1.5, join_style="mitre"))
    stand = max(getattr(stand, "geoms", [stand]), key=lambda g: g.area)
    walls(b, np.asarray(stand.exterior.coords)[:-1], -1.0, base, color=(156, 142, 120), mat=CONCRETE, ao=0.75)
    # Roof of the western part, then the screen wall that stands higher round the rest.
    low = Polygon(TOWER).buffer(-0.4, join_style="mitre").difference(Polygon(RAISED))
    floor(b, low, ROOF, color=ROOF_BROWN, mat=MATTE, ao=0.85)
    lid = Polygon(TOWER).buffer(0.08, join_style="mitre").difference(Polygon(TOWER).buffer(-0.4, join_style="mitre")).difference(Polygon(RAISED).buffer(-0.2))
    floor(b, lid, ROOF + 0.92, color=COPING, mat=MATTE)
    inner = grow(ccw(TOWER), -0.4)
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        if q[0] < -18 and p[0] < -18:
            face(b, q, p, ROOF, ROOF + 0.92, **(wall | dict(ao=0.8)))
    r = ccw(RAISED)
    walls(b, r, ROOF, CROWN, **wall)
    solid, open_ = shapely.box(-30, -10, -0.5, 30), shapely.box(-0.5, -10, 40, 30)
    core = Polygon(RAISED).buffer(-0.4, join_style="mitre")
    floor(b, core.intersection(solid), CROWN - 0.5, color=ROOF_BROWN, mat=MATTE, ao=0.9)
    floor(b, core.intersection(open_), ROOF, color=(108, 90, 80), mat=MATTE, ao=0.7)
    floor(b, Polygon(RAISED).buffer(0.08, join_style="mitre").difference(core), CROWN + 0.02, color=COPING, mat=MATTE)
    c = ccw(core.intersection(open_))
    for p, q in zip(c, np.roll(c, -1, 0)):
        face(b, q, p, ROOF, CROWN, **(wall | dict(ao=0.6)))
    for u in (8.2, 13.4):  # cooling towers behind the screen
        b.box((u, ROOF + 2.7, -12.6), (4.4, 5.4, 5.6), color=(182, 184, 184), mat=PAINT)
        b.lathe([(1.7, ROOF + 5.4), (1.7, ROOF + 6.0), (0.0, ROOF + 5.9)], (u, 0, -12.6), sides=14, color=(120, 124, 126), mat=PAINT)
    for u, v, w, d in ((22.0, 5.4, 6.0, 4.2), (23.4, 11.4, 3.4, 7.8)):
        b.box((u, ROOF + 2.4, -v), (w, 4.8, d), color=(176, 160, 136), mat=CONCRETE)
    equipment(b, [(-35, 3), (-20, 3), (-20, 21), (-35, 21)], ROOF, seed=11, density=2.0, big=False)
    mast(b, (-22.5, 14), ROOF, 7.0)
    mast(b, (-24.8, 15), ROOF, 5.5)


def podium(b, fine):
    """Broad steps that run at 45 degrees across the corner, over a glazed ground floor behind round columns."""
    for plan, foot, top in STEPS:
        ring_ = ccw(plan)
        walls(b, ring_, foot + 0.45, top, **wall)
        walls(b, grow(ring_, -0.35), foot, foot + 0.45, color=(96, 84, 68), mat=CONCRETE, ao=0.5)
        flat_roof(b, ring_, top, parapet=0.5, thick=0.45, color=(126, 104, 90), wall=TAN_WALL, wall_mat=CONCRETE, coping=COPING, out=0.0)
    deck = ccw(DECK)
    shape = Polygon(DECK).buffer(0)
    walls(b, deck, 2.9, 6.3, **wall)
    under(b, shape, 2.9, color=(154, 140, 118), mat=CONCRETE, ao=0.45, light=0.002, prog=WITH_POWER)
    floor(b, shape.buffer(-0.4, join_style="mitre"), 5.45, color=(176, 160, 136), mat=CONCRETE)
    floor(b, shape.buffer(0.05, join_style="mitre").difference(shape.buffer(-0.4, join_style="mitre")), 6.32, color=COPING, mat=CONCRETE)
    inner = grow(deck, -0.4)
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        face(b, q, p, 5.45, 6.32, **(wall | dict(ao=0.8)))
    room = ccw(np.asarray(shape.buffer(-4.2, join_style="mitre").exterior.coords)[:-1])
    for p, q in zip(room, np.roll(room, -1, 0)):
        glass_hall(b, p, q, -1.0, 2.9, (1.15, 0), 0.016, (102, 92, 78), mat=CONCRETE, mirror=0.25, cool=0.0, frame=(50, 46, 42), glass=(28, 26, 24))
    line = shape.buffer(-1.0, join_style="mitre").exterior
    for s in np.arange(0, line.length, 7.2):
        p = line.interpolate(s)
        b.lathe([(0.52, -1.0), (0.52, 2.9)], (p.x, 0, -p.y), sides=14, color=(176, 158, 132), mat=CONCRETE, ao=0.8)
    outer = grow(deck, -0.15)
    railing(fine, [(*outer[i], 6.32) for i in range(0, 3)], h=0.5, post=2.4, kind="rails", color=(70, 64, 58))


def terrace(b, fine):
    """The deck across Main Street that once linked the hotel with the convention centre."""
    r = ccw(TERRACE)
    walls(b, r, 7.4, 11.0, **wall)
    under(b, Polygon(TERRACE), 7.4, color=(158, 144, 122), mat=CONCRETE, ao=0.5)
    floor(b, Polygon(TERRACE).buffer(-0.4, join_style="mitre"), 10.75, color=(150, 128, 108), mat=CONCRETE)
    floor(b, Polygon(TERRACE).difference(Polygon(TERRACE).buffer(-0.4, join_style="mitre")), 11.02, color=COPING, mat=CONCRETE)
    for u, v in ((-58.0, 4.4), (-58.0, 11.4), (-43.0, 4.0), (-43.0, 15.6)):
        b.lathe([(0.75, -1.0), (0.75, 7.4)], (u, 0, -v), sides=16, color=(176, 158, 132), mat=CONCRETE)
    pts = [(*p, 11.02) for p in grow(r, -0.2)]
    railing(fine, pts + pts[:1], h=0.75, post=2.2, kind="rails", color=(58, 54, 50))


def lobby(b):
    """Low northern hall under a dark three-sided roof with a raised spine."""
    ring_ = [(-15.0, 22.6), (29.0, 22.6), (8.0, 43.4)]
    walls(b, ring_, -1.0, 5.2, color=(150, 134, 110), mat=CONCRETE)
    roof = dict(color=(64, 76, 86), mat=CLADDING)
    top = [(p, 5.2) for p in ring_]
    peak = ((8.0, 28.0), 6.2)
    for (p, y0), (q, y1) in zip(top, top[1:] + top[:1]):
        quad(b, [up(p, y0), up(q, y1), up(peak[0], peak[1])], uv=[(0, 0), (9, 0), (4, 9)], **roof)
    b.beam(up((8, 27), 6.4), up((8, 42.6), 5.4), 1.2, 0.5, color=(104, 114, 120), mat=PAINT)
    b.beam(up((-6, 25.6), 5.9), up((22, 25.6), 5.9), 1.2, 0.5, color=(104, 114, 120), mat=PAINT)


def slab_north(b):
    """The pale slab: ribbon windows on both long sides, blank ends, a taller stair end with small square windows."""
    pale = dict(color=(202, 195, 187), mat=CONCRETE)
    white = dict(color=(222, 218, 212), mat=CONCRETE)
    band_ = b.glazing(3.0, 3.4, 2.98, 1.75, recess=0.3, mull=(1.5, 0), bar=0.05, frame=(80, 78, 78), glass=(40, 42, 46), mirror=0.3, blinds=0.45, level=0.0085, cool=0.1, use=HOTEL)
    small = b.glazing(4.2, 3.4, 1.0, 1.1, recess=0.25, frame=(90, 88, 88), glass=(36, 38, 42), mirror=0.3, blinds=0.2, level=0.008, use=HOTEL)
    u0, v0, u1, v1 = -36.5, 26.3, -18.0, 61.5
    m = 35.4
    for x, ways in ((u0, 1), (u1, -1)):
        a, c = ((x, v1), (x, m)) if ways > 0 else ((x, m), (x, v1))
        face(b, a, c, 5.0, 42.4, part=band_, rows=11, margin=1.6, **white)
        face(b, a, c, -1.0, 5.0, part=b.glazing(4.6, 6.0, 3.8, 3.6, lift=-0.2, recess=0.5, mull=(1.9, 0), frame=(70, 68, 68), glass=(30, 32, 36), mirror=0.25, blinds=0.1, level=0.018, use=HOTEL), rows=1, **white)
        a, c = ((x, m), (x, v0)) if ways > 0 else ((x, v0), (x, m))
        face(b, a, c, 5.0, 45.8, part=small, cols=2, rows=12, **pale)
        face(b, a, c, 45.8, 48.0, **pale)
        face(b, a, c, -1.0, 5.0, **pale)
    face(b, (u1, v1), (u0, v1), -1.0, 42.4, **pale)
    face(b, (u0, v0), (u1, v0), -1.0, 48.0, **pale)
    face(b, (u1, m), (u0, m), 42.4, 48.0, **pale)
    flat_roof(b, rect(u0, m, u1, v1), 42.4, parapet=0.9, color=(214, 212, 206), wall=(222, 218, 212), wall_mat=CONCRETE, coping=(226, 224, 218))
    flat_roof(b, rect(u0, v0, u1, m), 47.4, parapet=0.8, color=(222, 220, 214), wall=(202, 195, 187), wall_mat=CONCRETE, coping=(226, 224, 218))
    b.box((-26.2, 44.9, -43.0), (4.6, 5.0, 8.4), color=(196, 188, 180), mat=PAINT)
    for u in (-31.0, -23.6):
        b.box((u, 43.4, -47.0), (0.3, 2.0, 21.0), color=(200, 198, 192), mat=PAINT)
    equipment(b, rect(-35, 50, -19, 60), 42.4, seed=5, density=1.6, big=False)


def plaza(b, fine):
    """Round planter, low walls and globe lamps at the corner of Main and Poplar."""
    b.lathe([(4.1, -0.4), (4.1, 1.35), (3.78, 1.35)], up((-27.0, -24.4), 0), sides=40, **wall)
    floor(b, Point(-27.0, -24.4).buffer(3.8, quad_segs=10), 1.33, color=(74, 68, 52), mat=PLANTING, uv=leafy)
    rng = np.random.default_rng(1985)
    for r, n, wide, tall in ((0.0, 1, 1.25, 1.35), (1.75, 7, 0.95, 0.95), (3.05, 13, 0.7, 0.6)):
        for t in np.arange(n) * 2 * np.pi / max(n, 1) + 0.3:
            k = rng.uniform(0.85, 1.12)
            mound(fine, (-27.0 + r * np.cos(t), -24.4 + r * np.sin(t)), 1.3, wide * k, tall * k, [(70, 80, 48), (88, 90, 56), (62, 74, 50)][rng.integers(3)], rng)
    for line in ([(-44, -34), (-36, -39), (-27.5, -45.5)], [(-33, -8.5), (-22, -17.5), (-18.4, -24.0)]):
        for p, q in zip(line, line[1:]):
            b.beam(up(p, 0.9), up(q, 0.9), 0.4, 1.3, caps=True, **wall)
    for u, v in ((-39.6, -31.0), (-33.0, -37.6), (-24.6, -14.0), (-31.6, -17.0)):
        lamp_post(b, (u, v), 0.6, h=3.6, globe=0.24, kcd=0.6, color=(44, 62, 56))


def build():
    b, fine = MeshBuilder("riverline"), MeshBuilder("riverline-fine")
    b.ground = fine.ground = 0.6
    tower(b)
    podium(b, fine)
    terrace(b, fine)
    lobby(b)
    slab_north(b)
    plaza(b, fine)
    return b, fine
