"""Shelby County Archives, 1925, the old Criminal Courts Building and jail, and the county office block behind it.

Masses, ledges and roofs are lidar; the bays and the three tiers of upper windows come from a photograph of 2005 taken
from Third Street, the colours from the aerial of June 2025. The great scrolls at the ends stand where the upper floors
step back.
"""
import numpy as np
import shapely

from brickwork import *
from town import equipment_on

LIME = (214, 207, 190)
SHINGLE = (150, 84, 78)
S = dict(color=LIME, mat=STONE)
P = dict(color=LIME, mat=MATTE)
BASE = dict(color=(196, 189, 174), mat=STONE)
U0, U1, V0, V1 = -29.1, 40.2, -34.5, -13.0  # lower floors
W0, W1 = -31.7, -16.2  # upper floors
C0, C1, S0, N0 = -2.0, 12.9, -35.9, -11.2  # the middle block
LEDGE, EAVE, RIDGE = 12.3, 21.9, 25.0


def volute(m, f, p, out, side_, thick=1.5):
    """One of the great scrolls: plan point p on the ledge beside the upper floors; out: which way it runs down."""
    big, small, tall = 1.42, 0.62, 8.2
    t = np.linspace(0, 1, 9)
    # Outline: a curl at the foot, a long hollow curve up to a small curl under the cornice.
    foot = [(2.85 - big + big * np.cos(a), big + big * np.sin(a)) for a in np.linspace(-np.pi / 2, np.pi * 0.62, 9)]
    back = [(0.25 + (foot[-1][0] - 0.25) * (1 - k) ** 2.2, foot[-1][1] + (tall - small - foot[-1][1]) * k**0.8) for k in t[1:]]
    top = [(0.28 + small * np.cos(a), tall - small + small * np.sin(a)) for a in np.linspace(-0.3, np.pi / 2, 4)]
    g = blob([(0, 0), *foot, *back, *top, (0, tall)])
    e = np.array([out[0], 0.0, -out[1]], float)
    a = np.array(up(p, LEDGE))
    n = np.cross(e, (0, 1, 0))
    for d in (1, -1):
        r = e * d
        shape = g if d > 0 else shapely.affinity.scale(g, -1, 1, origin=(0, 0))
        sheet(m, shape, a, r, (0, 1, 0), front=thick / 2, back=-thick / 2 if d > 0 else None, **P)
        if np.dot(n * d, side_) > 0:
            q = a + n * d * thick / 2
            scroll(f, q + e * (2.85 - big) + np.array([0, big, 0]), r, big * 0.93, hand=-d, out=0.12, steps=22, **P)
            scroll(f, q + e * 0.34 + np.array([0, tall - small, 0]), r, small * 0.9, hand=d, out=0.10, steps=12, **P)


def archives(m, f):
    kw = dict(use=CIVIC, frame=(96, 98, 94), blinds=0.45, cool=0.5)
    low = m.glazing(4.5, 4.4, 1.6, 1.35, lift=0.75, recess=0.35, mull=(0.8, 0.68), bar=0.05, **kw)
    tall = m.glazing(4.5, 6.4, 1.95, 3.05, lift=0.05, recess=0.35, mull=(0.975, 2.2), bar=0.07, **kw)
    tier = m.glazing(4.5, 2.62, 1.62, 2.12, lift=0.0, recess=0.30, mull=(0.54, 0.53), bar=0.035, **kw)
    lower = [((U0, V0), (C0, V0), 6), ((C1, V0), (U1, V0), 6), ((U1, V0), (U1, V1), 5), ((U1, V1), (C1, V1), 6), ((C0, V1), (U0, V1), 6), ((U0, V1), (U0, V0), 5)]
    for a, c, k in lower:
        wall(m, a, c, -2.0, 0.4, **BASE)
        wall(m, a, c, 0.4, 4.8, part=low, cols=k, rows=1, margin=0.35, **BASE)
        wall(m, a, c, 4.8, 11.2, part=tall, cols=k, rows=1, margin=0.35, **S)
        n = axes(a, c)[2]
        at = [0.35 + (n - 0.7) * (i + 0.5) / k for i in range(k)]
        ribs(f, a, c, at, 9.62, 9.98, 2.6, 0.14, foot=True, **P)  # lintels
        ribs(f, a, c, at, 6.30, 6.48, 2.3, 0.16, foot=True, **P)  # sills
    rim = [(0, 0), (0.10, 0.03), (0.10, 0.22), (0.32, 0.42), (0.36, 0.72), (0.0, 0.80)]
    belt = [(0, 0), (0.14, 0.03), (0.14, 0.26), (0.0, 0.36)]
    lines = [[(C1, V0), (U1, V0), (U1, V1), (C1, V1)], [(C0, V1), (U0, V1), (U0, V0), (C0, V0)]]
    for line in lines:
        for a, c in zip(line, line[1:]):
            wall(m, a, c, 11.2, LEDGE, **S)
        course(m, line, belt, 4.62, **P)
        course(m, line, rim, 11.6, **P)
    for u0, u1 in ((U0, C0), (C1, U1)):
        lid(m, rect(u0, V0, u1, W0), LEDGE, color=(218, 212, 198))
        lid(m, rect(u0, W1, u1, V1), LEDGE, color=(218, 212, 198))
    # Upper floors.
    upper = [((U0, W0), (C0, W0), 6), ((C1, W0), (U1, W0), 6), ((U1, W0), (U1, W1), 4), ((U1, W1), (C1, W1), 6), ((C0, W1), (U0, W1), 6), ((U0, W1), (U0, W0), 4)]
    eaves = [(0, 0), (0.10, 0.02), (0.10, 0.34), (0.22, 0.42), (0.55, 0.52), (0.62, 0.82), (0.0, 0.86)]
    for a, c, k in upper:
        wall(m, a, c, LEDGE, LEDGE + 0.45, **S)
        wall(m, a, c, LEDGE + 0.45, LEDGE + 8.31, part=tier, cols=k, rows=3, margin=0.35, **S)
        wall(m, a, c, LEDGE + 8.31, EAVE, **S)
        n = axes(a, c)[2]
        ribs(f, a, c, [0.35 + (n - 0.7) * i / k for i in range(1, k)], LEDGE + 0.2, LEDGE + 8.5, 0.9, 0.10, **S)
    for line in ([(C1, W0), (U1, W0), (U1, W1), (C1, W1)], [(C0, W1), (U0, W1), (U0, W0), (C0, W0)]):
        course(m, line, eaves, EAVE - 0.86, **P)
        for a, c in zip(line, line[1:]):
            dentils(f, a, c, EAVE - 0.50, step=0.42, w=0.22, h=0.16, d=0.26, **P)
    shingle = dict(color=SHINGLE, mat=MATTE)
    gable(m, rect(U0, W0, U1, W1), EAVE, RIDGE - EAVE - 0.18, over=0.62, thick=0.18, wall=(LIME, STONE), **shingle)
    # The middle block runs through from front to back under its own gable.
    front, back = ((C0, S0), (C1, S0)), ((C1, N0), (C0, N0))
    three = m.glazing(4.4, 6.4, 1.95, 3.05, lift=0.05, recess=0.35, mull=(0.975, 2.2), bar=0.07, **kw)
    for a, c in (front, back):
        wall(m, a, c, -2.0, 4.8, **BASE)
        wall(m, a, c, 4.8, 11.2, part=three, cols=3, rows=1, margin=0.85, **S)
        wall(m, a, c, 11.2, LEDGE + 0.45, **S)
        wall(m, a, c, LEDGE + 0.45, LEDGE + 8.31, part=tier, cols=3, rows=3, margin=0.85, **S)
        wall(m, a, c, LEDGE + 8.31, EAVE, **S)
        ribs(m, a, c, [0.42, 5.25, 9.65, 14.48], 4.98, EAVE - 0.86, 0.84, 0.22, top=False, **S)
    for a, c in (((C1, S0), (C1, W0)), ((C1, W1), (C1, N0)), ((C0, N0), (C0, W1)), ((C0, W0), (C0, S0))):
        wall(m, a, c, -2.0, EAVE, **S)
    for line in ([(C0, V0), (C0, S0), (C1, S0), (C1, V0)], [(C1, V1), (C1, N0), (C0, N0), (C0, V1)]):
        course(m, line, belt, 4.62, **P)
        course(m, line, rim, 11.6, **P)
        course(m, line, eaves, EAVE - 0.86, **P)
        dentils(f, line[1], line[2], EAVE - 0.50, step=0.42, w=0.22, h=0.16, d=0.26, **P)
    gable(m, [(C1, S0), (C1, N0), (C0, N0), (C0, S0)], EAVE, RIDGE - EAVE - 0.18, over=0.55, thick=0.18, wall=(LIME, STONE), **shingle)
    mid = (C0 + C1) / 2
    for v, s in ((S0, 1), (N0, -1)):  # the triangle over each front has a moulded edge and a round window
        for d in (-1, 1):
            m.beam(up((mid + d * 7.95, v - 0.3 * s), EAVE - 0.17), up((mid, v - 0.3 * s), RIDGE - 0.21), 0.62, 0.36, caps=True, **P)
        disc(m, up((mid, v), EAVE + 1.35), (s, 0, 0), 0.62, 0.07, sides=16, color=(60, 62, 62), mat=GLASS)
        disc(m, up((mid, v), EAVE + 1.35), (s, 0, 0), 0.84, 0.12, sides=16, r0=0.62, **P)
    # The way in on Washington Avenue: a door at the head of a stoop, between two arched windows.
    a, c = front
    at, right = on_wall(a, c, 0.0, 0.0)
    for s, w, y0, y1 in ((7.45, 2.5, 1.42, 4.35), (2.95, 1.7, 2.2, 4.2), (11.95, 1.7, 2.2, 4.2)):
        door = arch_shape(s, w, y0, y1, steps=10)
        sheet(m, door.buffer(0.34, join_style="mitre").intersection(shapely.box(0, y0 - (0.0 if w > 2 else 0.2), 20, 9)).difference(door), at, right, (0, 1, 0), front=0.16, back=0.0, **P)
        sheet(m, door, at, right, (0, 1, 0), front=0.03, color=(46, 40, 36), mat=GLASS)
        bars = [s + w * k / 4 for k in ((-1, 0, 1) if w > 2 else (0,))]
        for x in bars:
            f.box((at[0] + x, (y0 + y1) / 2 - 0.1, at[2] + 0.06), (0.07, y1 - y0 - 0.3, 0.05), color=(120, 100, 66), mat=METAL)
        f.box((at[0] + s, y1 - w / 2, at[2] + 0.06), (w, 0.10, 0.05), color=(120, 100, 66), mat=METAL)
    blk(m, 1.5, 9.7, S0 - 2.1, S0, -1.0, 1.42, **BASE)
    stairs(m, (5.6, S0 - 4.5), (5.6, S0 - 2.1), 0.2, 1.42, 8.2, **BASE)
    for u in (0.55, 9.65):
        blk(m, u, u + 1.0, S0 - 3.7, S0, -1.0, 1.72, **BASE)
        lamp_post(f, (u + 0.5, S0 - 3.2), 1.72, h=2.3, globe=0.21, kcd=4.0, color=(38, 40, 40))
    mast(f, (4.4, S0 - 5.8), -0.5, 10.3, 0.09)
    # Scrolls where the upper floors step back, at both ends of the building.
    for u, d in ((U1 - 0.78, 1), (U0 + 0.78, -1)):
        see = np.array([d, 0, 0])
        volute(m, f, (u, W0), (0, -1), see)
        volute(m, f, (u, W1), (0, 1), see)
    # Low additions in the yard.
    tan = dict(color=(150, 112, 92), mat=BRICK)
    ring = rect(-1.4, N0, 12.3, -6.4)
    for i in (1, 2, 3):
        wall(m, *side(ring, i), -1.5, 4.9, part=m.glazing(3.6, 4.4, 1.5, 1.8, recess=0.2, mull=(0.75, 0.9), **kw) if i == 2 else 0, **tan)
    gable(m, [(-1.4, N0), (12.3, N0), (12.3, -6.4), (-1.4, -6.4)], 4.75, 0.6, over=0.2, thick=0.15, wall=(tan["color"], BRICK), color=(120, 74, 60), mat=MATTE)
    for u0, u1, v0, v1, y in ((-24.8, -16.9, -9.0, -6.1, 4.05), (28.0, 35.9, -8.9, -6.0, 3.5)):
        blk(m, u0, u1, v0, v1, -1.0, y, color=(128, 62, 58), mat=PAINT)


def office(m, f):
    """157 Poplar, the county's office block: blank panels of pale brick between narrow strips of windows."""
    pale = dict(color=(222, 214, 200), mat=BRICK)
    frame = dict(color=(232, 228, 218), mat=CONCRETE)
    strip = m.glazing(7.06, 3.75, 1.55, 3.1, recess=0.12, mull=(0.775, 1.2), bar=0.05, use=CIVIC, frame=(74, 76, 78), glass=(26, 30, 34), blinds=0.5)
    ground = m.glazing(3.53, 3.6, 3.1, 2.7, lift=0.1, recess=0.9, mull=(1.55, 2.0), bar=0.05, use=CIVIC, frame=(70, 72, 74))
    ring = rect(-28.7, 5.8, 27.8, 21.2)
    for i in range(4):
        a, c = side(ring, i)
        n = axes(a, c)[2]
        k = 8 if i in (0, 2) else 2
        wall(m, a, c, -1.0, 0.9, color=(120, 112, 104), mat=CONCRETE)
        wall(m, a, c, 0.9, 4.5, part=ground, cols=2 * k, rows=1, color=(150, 140, 130), mat=CONCRETE)
        wall(m, a, c, 4.5, 19.5, part=strip, cols=k, rows=4, **pale)
        wall(m, a, c, 19.5, 20.3, **frame)
        rails(m, a, c, [4.3, 19.45], 0.34, 0.22, **frame)
        at = [n * (j + 0.5) / k + s for j in range(k) for s in (-0.92, 0.92)]
        ribs(m, a, c, at, 4.64, 19.45, 0.18, 0.34, top=False, **frame)
        rails(f, a, c, [4.5 + 3.75 * j - 0.14 for j in range(1, 4)], 0.28, 0.10, **frame)
    roof(m, ring, 19.7, 0.6, 0.4, color=MEMBRANE, wall_color=frame["color"], mat=CONCRETE)
    pent = rect(-5.0, 7.9, 21.7, 19.2)
    for i in range(4):
        wall(m, *side(pent, i), 19.7, 22.7, color=(212, 206, 194), mat=CORRUGATED)
    roof(m, pent, 22.4, 0.3, 0.3, color=MEMBRANE, wall_color=(212, 206, 194))
    for u, v in ((-22.0, 13.0), (-14.0, 9.4), (-9.6, 16.8)):
        f.lathe([(0.25, 0), (0.25, 0.5), (0.4, 0.55), (0.4, 0.75), (0, 0.85)], center=up((u, v), 19.7), sides=8, color=(170, 172, 170), mat=METAL)
    # Halls behind it with a colonnade of thin fins, and the yard with the cooling towers.
    ring = rect(-26.3, 21.2, 25.1, 43.6)
    for i in (1, 2, 3):
        a, c = side(ring, i)
        n = axes(a, c)[2]
        wall(m, a, c, -1.0, 5.6, part=m.glazing(1.5, 5.0, 1.2, 3.0, recess=0.1, mull=(0, 1.5), use=CIVIC, frame=(70, 72, 74), blinds=0.6), cols=int(n / 1.5), rows=1, **frame)
        ribs(m, a, c, grid(0.15, n - 0.15, int(round(n / 3.0))), -1.0, 5.6, 0.24, 0.75, top=False, **frame)
        rails(m, a, c, [5.6], 0.8, 0.9, **frame)
    lid(m, ring, 5.95, color=(132, 138, 142))
    cap(m, ring, 6.4, 0.3, **frame)
    for p, q in zip(np.roll(grow(ring, -0.3), -1, 0), grow(ring, -0.3)):
        wall(m, p, q, 5.95, 6.4, **frame)
    equipment_on(f, [(-14.6, 29.0, 1.2, 1.2, 0.7), (-9.0, 27.2, 1.4, 1.4, 0.8), (-3.6, 32.0, 1.2, 1.2, 0.6), (-1.6, 26.6, 1.0, 1.0, 0.7), (12.4, 28.6, 1.2, 1.2, 0.7)], 5.95)
    yard = rect(32.5, 9.1, 42.0, 24.9)
    walls(m, yard, -1.5, 7.3, **frame)
    cap(m, yard, 7.3, 0.35, **frame)
    inner = grow(yard, -0.35)
    for p, q in zip(np.roll(inner, -1, 0), inner):
        wall(m, p, q, 0.2, 7.3, ao=0.6, **frame)
    lid(m, inner, 0.6, color=(96, 96, 94), ao=0.4)
    blk(m, 35.3, 39.1, 15.4, 24.9, 0.4, 6.7, color=(150, 158, 160), mat=CORRUGATED)
    for v in (17.7, 22.4):
        m.lathe([(1.5, 0.0), (1.5, 0.7), (1.25, 0.7), (1.15, 0.25), (0.0, 0.25)], center=up((37.2, v), 6.7), sides=16, color=(112, 118, 120), mat=PAINT)
    blk(m, 34.4, 36.2, 11.0, 13.0, 0.4, 2.0, color=(170, 174, 170), mat=PAINT)


def build(m, f):
    archives(m, f)
    office(m, f)
    hall = [(U0, V0), (C0, V0), (C0, S0), (C1, S0), (C1, V0), (U1, V0), (U1, V1), (12.9, V1), (12.9, -6.4), (-2, -6.4), (-2, V1), (U0, V1)]
    return dict(places={"archives": (hall, 25.2), "countyoffice": ([(-29, 5.8), (27.8, 5.8), (27.8, 21.2), (25.1, 21.2), (25.1, 43.6), (-26.3, 43.6), (-26.3, 21.2), (-29, 21.2)], 22.7)}, extra=[rect(32.4, 8, 41.9, 25.8), rect(-25.6, -9.6, -16.8, -3.9), rect(26.8, -9.6, 37.4, -3.9)])
