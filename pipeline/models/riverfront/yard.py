"""East flank of the Pyramid: the upright faces of the corner blocks, the service yard, and the exit stairs in the ledges.

Same axes as pyramid.py. Levels, faces, the walled yard for the compactors and the stairwells are lidar of 2017. What can be
moved stands where a drone photograph of February 2026 shows it (about half a metre); the storage firm's name on the
containers is left out, and so is a lift that was parked there that day.
"""
import numpy as np
from shapely.geometry import box

from .kit import *

WALL = (180, 156, 134)
SOFFIT = (150, 130, 112)
LEVEL = 1.35  # paving of the yard
FACE, DEEP, LOW, TOP = 78.75, 75.2, 8.1, 11.35  # face and back wall of the bays, their head, the parapet

# Stairwells in the ledges, the same on the east and on the west side: v of the head and of the foot.
WELLS = ((-30.8, -25.2), (-3.2, -8.8), (3.2, 8.8), (30.8, 25.2))
INNER, OUTER, FOOT_ = 70.15, 71.75, 7.0


def wells_plan():
    """Holes for the stairs in the plate of the terraces."""
    return [box(s * a, min(w), s * c, max(w)) for w in WELLS for s, a, c in ((1, INNER, OUTER), (-1, -OUTER, -INNER))]


def wells(b, fine):
    """Exit stairs that sink into the ledge beside the steel, each between a mesh guard and two white gates."""
    dark = dict(color=(150, 130, 112), mat=MATTE)
    for s in (1, -1):
        for head, foot in WELLS:
            way = np.sign(foot - head)
            v0, v1 = sorted((head, foot))
            at = lambda u, v, z: (s * u, z, -v)
            wall = lambda p, q, **kw: b.wall((p[0], p[2]), (q[0], q[2]), FOOT_, 9.95, ao=0.45, **dark, **kw)
            # the pit seen from inside: outer wall, wall under the kerb, the end with its door
            a, c = (v1, v0) if s > 0 else (v0, v1)
            wall(at(OUTER, a, 0), at(OUTER, c, 0))
            wall(at(INNER, c, 0), at(INNER, a, 0))
            e = (at(INNER, foot, 0), at(OUTER, foot, 0)) if s * way > 0 else (at(OUTER, foot, 0), at(INNER, foot, 0))
            wall(*e)
            n = 17
            rise, going = (10.45 - FOOT_ - 0.35) / n, (abs(foot - head) - 1.1) / n
            for k in range(n):
                v, z = head + way * going * k, 10.45 - rise * k
                p = [at(INNER, v, z - rise), at(OUTER, v, z - rise), at(OUTER, v + way * going, z - rise), at(INNER, v + way * going, z - rise)]
                fine.flat(p, [(0, 1, 2, 3) if s * way > 0 else (3, 2, 1, 0)], color=(172, 166, 154), mat=CONCRETE, ao=0.7)
                p = [at(INNER, v, z - rise), at(OUTER, v, z - rise), at(OUTER, v, z), at(INNER, v, z)]
                fine.flat(p, [(3, 2, 1, 0) if s * way > 0 else (0, 1, 2, 3)], color=(128, 120, 108), mat=CONCRETE, ao=0.6)
            v = head + way * going * n
            slope = [at(INNER, head, 10.4), at(OUTER, head, 10.4), at(OUTER, v, FOOT_ + 0.3), at(INNER, v, FOOT_ + 0.3), at(OUTER, foot, FOOT_ + 0.3), at(INNER, foot, FOOT_ + 0.3)]
            b.flat(slope, [(0, 1, 2, 3), (3, 2, 4, 5)] if s * way > 0 else [(3, 2, 1, 0), (5, 4, 2, 3)], color=(140, 130, 116), mat=CONCRETE, ao=0.5)

            mesh = dict(h=1.25, post=1.9, kind="bars", color=(168, 154, 134), step=0.22)
            railing(fine, [(s * (OUTER + 0.08), v0, 10.45), (s * (OUTER + 0.08), v1, 10.45)], **mesh)
            fine.box((s * (OUTER + 0.08), 10.53, -(v0 + v1) / 2), (0.05, 0.16, v1 - v0), color=(70, 62, 56), mat=PAINT)
            for v in (v0, v1):  # the gates reach over the sloping kerb
                for y in np.linspace(0.12, 1.2, 5):
                    fine.beam(at(INNER - 0.72 * y, v, 10.45 + y), at(OUTER, v, 10.45 + y), 0.04, 0.05, color=(232, 230, 224), mat=PAINT)
                for u, lean in ((INNER, 0.72), (OUTER, 0.0), ((INNER + OUTER) / 2, 0.0)):
                    fine.beam(at(u, v, 10.45), at(u - lean * 1.2, v, 11.68), 0.05, 0.05, up=(0, 0, 1), color=(232, 230, 224), mat=PAINT)


def bays(b, fine):
    """Where the leaning blocks end, the terrace stands on piers over deep bays with roller doors."""
    kw = dict(color=WALL, mat=MATTE)
    roller = b.glazing(bay=8.05, storey=6.75, w=5.2, h=5.0, lift=-0.87, recess=0.25, mull=(0.0, 0.5), bar=0.02, frame=(70, 66, 62), glass=(50, 48, 46), mirror=0.0, blinds=0.0, level=0.003, cool=0.6, use=WAREHOUSE)
    for v0, v1, end in ((-63.0, -42.0, -42.0), (42.0, 60.0, 42.0)):
        b.wall((FACE, -v0), (FACE, -v1), LOW, TOP, **kw)
        b.wall((DEEP, -v0), (DEEP, -v1), LEVEL - 0.8, LEVEL + 6.75, part=roller, cols=2, rows=1, color=(132, 110, 92), mat=MATTE, ao=0.45)
        under(b, box(DEEP, v0, FACE, v1), LOW, color=SOFFIT, mat=MATTE, ao=0.4)
        for v in (-56.1, -48.05) if end < 0 else (48.05, 56.1):
            b.box((FACE - 0.4, (LOW + LEVEL - 0.8) / 2, -v), (0.8, LOW - LEVEL + 0.8, 1.0), skip=("-y", "+y"), ao=0.8, **kw)
            quad(b, [(FACE + 0.02, y, -v + d) for y, d in ((LOW, 0.35), (LOW, -0.35), (10.95, -0.35), (10.95, 0.35))], color=(112, 96, 84), mat=MATTE, ao=0.6)
        # the wall towards the yard, and its back inside the bay
        s = 1 if end > 0 else -1
        a, c = (72.0, -end), (FACE, -end)
        b.wall(*((a, c) if s > 0 else (c, a)), LEVEL - 0.8, TOP, **kw)
        i = end + s * 0.5
        a, c = (DEEP, -i), (FACE, -i)
        b.wall(*((c, a) if s > 0 else (a, c)), LEVEL - 0.8, LOW, ao=0.45, **kw)
        a = [(FACE, -end + s * -0.5), (FACE, -end)]
        b.wall(*(a[::-1] if s > 0 else a), LEVEL - 0.8, LOW, **kw)
        quad(fine, [(x, y, -end + s * 0.012) for x, y in ((72.2, 7.55), (FACE, 7.55), (FACE, 7.62), (72.2, 7.62))][::s], color=(152, 126, 106), mat=MATTE)
        # parapets: along the face and back along the yard wall
        rim = box(FACE - 0.5, v0, FACE, v1).union(box(74.08, *sorted((end, end + s * 0.5))[:1], FACE, max(end, end + s * 0.5)))
        floor(b, rim, TOP, color=(190, 172, 155), mat=MATTE)
        b.wall((FACE - 0.5, -v1), (FACE - 0.5, -v0), 10.45, TOP, ao=0.7, **kw)
        a, c = (74.08, -end - s * 0.5), (FACE - 0.5, -end - s * 0.5)
        b.wall(*((c, a) if s > 0 else (a, c)), 10.45, TOP, ao=0.7, **kw)
        for v in np.linspace(v0 + 2.5, v1 - 1.0, 4):  # floodlights for the yard, clipped to the parapet
            fine.box((FACE + 0.12, TOP - 0.02, -v), (0.34, 0.12, 0.3), color=(230, 228, 220), mat=PAINT)


def compactors(b, fine):
    """A walled yard in front of the southern bays, open to the sky, with the machines for waste and cardboard."""
    u0, u1, v0, v1, t = FACE - 0.05, 84.0, -56.5, -43.0, 0.3
    b.prism(box(u0, v0, u1, v1).difference(box(u0 + 0.05, v0 + t, u1 - t, v1 - t)), LEVEL - 0.8, 6.5, color=(176, 152, 130), mat=MATTE)
    floor(b, box(u0, v0 + t, u1 - t, v1 - t), 5.1, color=(62, 60, 58), mat=MATTE, ao=0.5)
    for u, v, w, d, h in ((80.4, -46.6, 2.0, 4.4, 0.9), (81.9, -52.4, 2.4, 3.6, 0.7)):
        b.box((u, 5.1 + h / 2, -v), (w, h, d), color=(96, 100, 100), mat=CLADDING, skip=("-y",), ao=0.8)
    pale = dict(color=(188, 190, 188), mat=PAINT)
    for p in ([(80.0, 5.7, 49.6), (83.0, 5.7, 48.3)], [(79.6, 5.6, 52.6), (81.0, 6.4, 50.0), (83.4, 6.4, 49.6)], [(82.6, 5.2, 45.0), (82.6, 6.3, 45.0), (83.6, 6.3, 45.0)]):
        fine.tube(p, 0.07, sides=6, **pale)
    quad(b, [(80.4, LEVEL, 0.02 - v0), (82.8, LEVEL, 0.02 - v0), (82.8, 4.3, 0.02 - v0), (80.4, 4.3, 0.02 - v0)], color=(58, 56, 54), mat=PAINT)
    for p in ((84.05, 5.6, 56.1), (83.6, 5.6, 56.6)):
        fine.box(p, (0.3, 0.45, 0.3), color=(226, 226, 220), mat=PAINT)


def stores(b, fine):
    """White storage containers backed up to the ledge, a chute from the dock and a lean-to with a blue roof."""
    for u0, u1, v, h, tone in ((72.4, 81.0, 21.1, 2.9, 204), (72.4, 80.5, -2.6, 2.9, 198), (73.0, 78.3, -12.1, 2.6, 192), (76.0, 82.1, -33.1, 2.9, 214)):
        b.box(((u0 + u1) / 2, LEVEL + h / 2, -v - 1.22), (u1 - u0, h, 2.44), color=(tone, tone + 3, tone + 1), mat=CORRUGATED, skip=("-y",))
        for d in (0.25, 0.95, 1.49, 2.19):  # lock rods on the doors
            fine.beam((u1 + 0.04, LEVEL + 0.15, -v - d), (u1 + 0.04, LEVEL + h - 0.12, -v - d), 0.05, 0.05, up=(1, 0, 0), color=(176, 180, 178), mat=PAINT)
        for y in (0.06, h - 0.06):
            fine.beam((u0, LEVEL + y, 0.02 - v), (u1, LEVEL + y, 0.02 - v), 0.05, 0.14, color=(tone - 16, tone - 14, tone - 16), mat=PAINT)
    # chute
    b.beam((72.3, 7.2, -16.6), (76.9, LEVEL + 0.5, -16.6), 1.7, 1.1, up=(0, 1, 0), caps=True, color=(66, 62, 60), mat=CORRUGATED)
    # lean-to
    b.beam((DEEP - 0.6, 5.3, 25.9), (78.9, 4.2, 25.9), 9.4, 0.08, caps=True, color=(52, 108, 178), mat=CORRUGATED)
    for z in (30.4, 25.9, 21.4):
        b.beam((78.7, LEVEL - 0.3, z), (78.7, 4.2, z), 0.14, 0.14, up=(1, 0, 0), color=(150, 152, 150), mat=PAINT)


def fence(fine):
    """Dark pickets along the drive, a pale gate beside the compactor yard."""
    railing(fine, [(86.0, -61.8, 1.45), (86.0, -39.5, 1.37), (86.0, 0.0, 1.35), (86.0, 46.0, 1.34)], h=2.05, post=2.45, kind="bars", color=(52, 48, 46), step=0.3)
    railing(fine, [(84.1, -53.6, 1.47), (86.0, -53.0, 1.45)], h=2.05, post=2.0, kind="bars", color=(214, 216, 214), step=0.15)


def draw(b, fine):
    wells(b, fine)
    bays(b, fine)
    compactors(b, fine)
    stores(b, fine)
    fence(fine)
