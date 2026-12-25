"""The Odell Horton Federal Building, 167 North Main Street, 1963.

A slab of ten office floors over a tall recessed ground floor. What makes it is the comb: pale precast fins every metre,
thin beside the windows and opening into long hollow frames in front of the spandrels, between dark piers that run from
the pavement past the roof. Bays were counted on the aerial (11 by 5, six lights each), storeys on a solved photograph.
"""
from kit import *

FIN = (214, 215, 212)
SPANDREL = (142, 134, 126)
PIER = (96, 90, 84)
SHADE = (112, 106, 100)
MID = 1.4  # middle of the plan along u
U, V = 35.9, 19.3  # half length and half width of the wall face
SILL, STOREY, OPEN, ROWS = 8.2, 3.89, 2.2, 10
FOOT_OF_FINS, PARAPET, ROOF = 6.55, 47.0, 46.4


def side_of(m, f, a, c, bays, pitch, part, fine=True):
    """One face from corner to corner, in whole bays with a narrow half bay at either end."""
    t, o, n = axes(a, c)
    first = (n - bays * pitch) / 2
    piers = [first + pitch * k for k in range(bays + 1)]
    P = lambda s, d=0.0: tuple(np.asarray(a, float) + t * s + o * d)
    y0 = SILL - 0.85
    y1 = y0 + STOREY * ROWS
    grey = dict(color=SPANDREL, mat=CONCRETE)
    for k in range(bays):
        wall(m, P(piers[k]), P(piers[k + 1]), y0, y1, part=part["bay" if pitch < 7 else "wide"], cols=6, rows=ROWS, **grey)
    for s0, s1 in ((0.0, piers[0]), (piers[-1], n)):
        wall(m, P(s0), P(s1), y0, y1, part=part["corner"], cols=max(1, round(first / 1.05)), rows=ROWS, **grey)
    wall(m, a, c, FOOT_OF_FINS + 0.3, y0, **grey)
    wall(m, a, c, y1, PARAPET, **grey)
    # Spandrels stand out a hand's breadth, with a dark sill above and a drip edge below.
    for r in range(ROWS + 1):
        lo = FOOT_OF_FINS + 0.3 if r == 0 else SILL + STOREY * (r - 1) + OPEN + 0.12
        hi = PARAPET if r == ROWS else SILL + STOREY * r - 0.1
        rails(m, a, c, [lo], hi - lo, 0.16, **grey)
        rails(f, a, c, [hi - 0.03], 0.09, 0.22, ends=False, color=(60, 57, 54), mat=METAL)
    ribs(m, a, c, piers, FOOT, PARAPET + 0.55, 0.74, 0.86, back=0.1, free=(FOOT, FOOT_OF_FINS + 0.3), color=PIER, mat=CONCRETE)
    step = pitch / 6
    at = [p + step * j for p in piers[:-1] for j in range(1, 6)] + [first / 2, n - first / 2]
    ribs(m, a, c, at, FOOT_OF_FINS, PARAPET + 0.28, 0.17, 0.52, foot=True, color=FIN, mat=CONCRETE)
    if not fine:
        return
    # In front of every spandrel the fin opens into a frame: two blades round a hollow, drawn together at both ends.
    for r in range(ROWS + 1):
        lo = FOOT_OF_FINS if r == 0 else SILL + STOREY * (r - 1) + OPEN - 0.02
        hi = PARAPET + 0.28 if r == ROWS else SILL + STOREY * r + 0.02
        for s in at:
            p, right = on_wall(a, c, s, 0.0)
            for k in (-1, 1):
                blade = [(0.015 * k, lo), (0.21 * k, lo + 0.2), (0.21 * k, hi - 0.2), (0.015 * k, hi), (0.125 * k, hi - 0.26), (0.125 * k, lo + 0.26)]
                sheet(f, Polygon(blade), p, right, (0, 1, 0), 0.64, color=FIN, mat=CONCRETE)
            sheet(f, box(-0.125, lo + 0.1, 0.125, hi - 0.1), p, right, (0, 1, 0), 0.545, color=SHADE, mat=CONCRETE, ao=0.6)
            for i, sign in ((-1, -1), (1, 1)):
                q0, q1 = P(s + 0.21 * i, 0.1), P(s + 0.21 * i, 0.64)
                wall(f, *((q1, q0) if sign > 0 else (q0, q1)), lo + 0.2, hi - 0.2, color=FIN, mat=CONCRETE)
                q0, q1 = P(s + 0.125 * i, 0.54), P(s + 0.125 * i, 0.64)
                wall(f, *((q0, q1) if sign > 0 else (q1, q0)), lo + 0.26, hi - 0.26, color=FIN, mat=CONCRETE, ao=0.75)


def build(m, f):
    common = dict(storey=STOREY, w=0.86, h=OPEN, lift=0.0, recess=0.16, bar=0.03, frame=(120, 116, 110), glass=(20, 27, 38), blinds=0.45, use=OFFICE)
    part = dict(bay=m.glazing(bay=1.024, seed=0.13, **common), wide=m.glazing(bay=1.2, **(common | {"w": 1.0}), seed=0.17), corner=m.glazing(bay=1.0, **(common | {"w": 0.8}), seed=0.19))
    ring = rect(MID - U, -V, MID + U, V)
    for i, (bays, pitch) in enumerate(((11, 6.145), (5, 7.2), (11, 6.145), (5, 7.2))):
        side_of(m, f, *side(ring, i), bays, pitch, part, fine=i < 2)  # the faces towards the mall and Main Street
    # Recessed ground floor: grey-brown panels and dark shopfront glass between columns.
    core = rect(MID - 29.6, -13.6, MID + 29.6, 13.6)
    soffit(m, ring, FOOT_OF_FINS + 0.3, [core], color=(150, 146, 138))
    lobby = m.glazing(bay=3.07, storey=6.8, w=2.95, h=6.2, lift=-0.1, recess=0.1, mull=(1.5, 2.6), bar=0.04, frame=(70, 68, 66), glass=(18, 22, 27), blinds=0.1, use=OFFICE + ONE_ROOM, shop=True, level=0.004, seed=0.23)
    for i in range(4):
        a, c = side(core, i)
        wall(m, a, c, FOOT, 0.0, color=PIER, mat=CONCRETE)
        wall(m, a, c, 0.0, FOOT_OF_FINS + 0.3, part=lobby, rows=1, color=(118, 112, 104), mat=CONCRETE, ao=0.7)
    # Canopies over the middle doors, north and south.
    for s in (-1, 1):
        v0, v1 = sorted((s * 13.6, s * 22.0))
        blk(m, -9.0, 12.0, v0, v1, 3.55, 4.1, skip="", color=(162, 158, 150), mat=CONCRETE)
        for u in (-8.0, -2.4, 5.4, 11.0):
            blk(m, u - 0.25, u + 0.25, s * 21.2 - 0.25, s * 21.2 + 0.25, FOOT, 3.55, skip="tb", color=PIER, mat=CONCRETE)
    roof(m, ring, ROOF, PARAPET - ROOF, 0.4, color=MEMBRANE, wall_color=SPANDREL, mat=CONCRETE)
    plant(m, f)
    terrace(m, f)
    canopy = on_wall((-9.0, -22.0), (12.0, -22.0), 10.5, 3.64, 0.02)
    f.text("ODELL HORTON FEDERAL BUILDING", canopy[0], right=canopy[1], cap=0.3, font="archivo-black", depth=0.04, curve=2, color=(52, 50, 48), mat=METAL)
    return dict(places={"federal": (ring, 54.6)})


def plant(m, f):
    """The plant storey: a second, smaller comb under a thick roof edge, with a yard for the cooling towers."""
    ring = [(-26.4, -11.2), (29.2, -11.2), (29.2, 11.5), (10.4, 11.5), (10.4, -1.0), (-7.6, -1.0), (-7.6, 11.5), (-26.4, 11.5)]
    r = ccw(ring)
    for i, (a, c) in enumerate(zip(r, np.roll(r, -1, 0))):
        wall(m, a, c, ROOF, 53.7, color=SPANDREL, mat=CONCRETE)
        n = float(np.linalg.norm(c - a))
        k = int(n / 0.98)
        ribs(m, a, c, grid(0.4, n - 0.4, k)[:: 1], ROOF + 0.3, 53.7, 0.12, 0.34, color=FIN, mat=CONCRETE, top=False)
    m.prism(Polygon(grow(ring, 0.4)), 53.7, 54.35, top=False, color=(128, 122, 114), mat=CONCRETE)
    lid(m, grow(ring, 0.4), 54.35, color=MEMBRANE)
    soffit(m, grow(ring, 0.4), 53.7, [ring], color=(110, 106, 100))
    lid(m, rect(-7.6, -1.0, 10.4, 11.3), 46.6, color=(120, 118, 114), ao=0.5)
    # A screen closes the yard to the north; behind it stands the cooling tower with its three fans.
    comb = dict(color=FIN, mat=CONCRETE)
    wall(m, (10.4, 11.45), (-7.6, 11.45), ROOF, 53.7, color=SPANDREL, mat=CONCRETE)
    wall(m, (-7.6, 11.2), (10.4, 11.2), ROOF, 53.7, color=SPANDREL, mat=CONCRETE, ao=0.6)
    ribs(m, (10.4, 11.45), (-7.6, 11.45), grid(0.4, 17.6, 18), ROOF + 0.3, 53.7, 0.12, 0.34, top=False, **comb)
    blk(m, -7.2, 10.0, 11.0, 11.9, 53.7, 54.35, skip="", color=(128, 122, 114), mat=CONCRETE)
    blk(m, -2.9, 5.2, 2.7, 9.9, 46.6, 52.5, color=(168, 172, 172), mat=CORRUGATED)
    blk(m, -4.8, -2.9, 2.4, 8.8, 46.6, 48.6, color=(160, 164, 164), mat=METAL)
    blk(m, 5.2, 7.4, 3.4, 8.8, 46.6, 49.0, color=(160, 164, 164), mat=METAL)
    for u in (-1.5, 1.15, 3.8):
        m.lathe([(1.2, 52.5), (1.2, 53.1), (1.0, 53.1), (1.0, 52.7), (0, 52.7)], center=(u, 0, -6.2), sides=14, color=(90, 92, 94), mat=METAL)
    blk(m, -8.0, -2.0, -16.0, -12.4, ROOF, 48.5, color=(182, 180, 174), mat=PAINT)
    for u, v, h in ((-20.0, 2.0, 9.0), (-18.5, 4.5, 6.5)):
        mast(f, (u, v), 54.35, 54.35 + h, 0.07)
    blk(m, 7.4, 8.9, -5.3, -3.9, 54.35, 56.0, color=(182, 180, 174), mat=PAINT)
    for u, v in ((-20.5, -5.9), (-15.0, -5.7), (4.0, -9.9), (26.0, -8.0), (6.0, -1.6), (-6.0, -6.4), (-14.4, 8.2), (20.4, 7.6)):
        f.lathe([(0.22, 0), (0.22, 0.45), (0.36, 0.5), (0.36, 0.7), (0, 0.8)], center=up((u, v), 54.35), sides=8, color=(170, 172, 170), mat=METAL)


def terrace(m, f):
    """Tan paving in the grid of the bays, with a row of square tree planters on the plaza side and on the parking side."""
    tan, joint, kerb = (186, 174, 156), (112, 104, 96), (150, 142, 132)
    for v0, v1 in ((-31.8, -25.6), (19.4, 25.4)):
        lid(m, rect(-46.0, v0, 46.0, v1), 0.10, color=tan, mat=CONCRETE)
        for k in range(-6, 7):
            u = 6.145 * k
            if abs(u - 1.4) > 13 and u < 41:
                c = (v0 + v1) / 2
                m.prism(box(u - 1.75, c - 1.75, u + 1.75, c + 1.75).difference(box(u - 1.35, c - 1.35, u + 1.35, c + 1.35)), -0.5, 0.62, color=kerb, mat=CONCRETE)
                lid(m, rect(u - 1.35, c - 1.35, u + 1.35, c + 1.35), 0.5, color=(74, 62, 50))
        for k in range(-7, 8):
            lid(f, rect(6.145 * k + 3.0, v0, 6.145 * k + 3.14, v1), 0.115, color=joint)
    lid(m, rect(37.3, -25.6, 46.0, 19.4), 0.10, color=tan, mat=CONCRETE)
    lid(m, Polygon(rect(-36.0, -25.6, 37.3, 19.4)).difference(Polygon(rect(MID - 29.6, -13.6, MID + 29.6, 13.6))), 0.09, color=(170, 160, 146), mat=CONCRETE)
    for v in (-18.0, -10.8, -3.6, 3.6, 10.8, 18.0):
        lid(f, rect(37.3, v - 0.07, 46.0, v + 0.07), 0.115, color=joint)
    rails(m, (-46.0, -31.8), (46.0, -31.8), [-0.6], 0.72, 0.15, back=0.25, color=kerb, mat=CONCRETE)
