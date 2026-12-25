"""Freight cars. Outlines and the rhythm of posts, doors and hatches follow the common types; sizes are those of STOCK in
src/city/consist.ts. The near level has every ladder and hatch, the middle one the shape with its posts, the far one a
few faces."""

import numpy as np
import shapely

from engines import across
from kit import ADVERT, BODY, BOX_RIBS, COAL, COILS, DARK, DOOR, FRAME, GRILLE, IRON, LINE, LOAD, LOAD2, LUMBER, NOSE, RACK, RAIL, ROOF, SCRAP, SKIN, STRIPE, TREAD, WRAP, Stock, freight_truck
from mesh_format import MATTE, METAL, PAINT, RUBBER, WOOD

poly = shapely.Polygon
box = shapely.box


def under(m, L, truck, sill, half=1.35):
    """What all cars share below the floor: end sills with couplers, trucks in the coarser levels, brake gear in the finest."""
    for s in (-1, 1):
        if m.lod < 2:
            m.box((0, 0.92, s * (sill - 0.12)), (2 * half, 0.34, 0.24), part=FRAME, mat=PAINT)
            m.box((0, 0.90, s * (truck + sill) / 2), (0.62, 0.30, sill - truck), skip=("+z", "-z"), part=FRAME, mat=PAINT)
            m.box((0, 0.98, s * truck), (2 * half, 0.16, 0.7), part=FRAME, mat=PAINT)
        m.coupler(s * (sill - 0.05), s * L / 2)
        if m.lod:
            freight_truck(m, s * truck)
    if m.lod == 0:
        m.box((0, 0.90, 0), (0.62, 0.28, 2 * truck), part=FRAME, mat=PAINT, skip=("+z", "-z"))
        # Brake cylinder, air tank and a rod between them, hanging on one side.
        m.cylinder((-0.75, 0.72, 0.9), (-0.75, 0.72, 1.7), 0.17, 10, True, part=FRAME, mat=PAINT)
        m.cylinder((0.70, 0.74, -1.9), (0.70, 0.74, -0.7), 0.20, 10, True, part=FRAME, mat=PAINT)
        m.rod([(-0.75, 0.70, 1.7), (-0.5, 0.62, truck - 1.2)], 0.018, slot=FRAME)
    m.marks = dict(trucks=truck, bogie="truck_f")
    return m


def corner_ladders(m, half, z, y0, y1, width=0.42):
    """By law at every corner: a ladder on the side and one on the end next to it, with a stirrup below."""
    if m.lod:
        return
    for a, b in ((-1, -1), (1, 1)):
        x = a * (half + 0.055)
        m.ladder(x, b * (z - 0.10), b * (z - 0.10 - width), y0, y1)
        m.end_ladder(b * (z + 0.06), a * (half - 0.12), a * (half - 0.12 - width), y0, y1)
    for a in (-1, 1):
        for b in (-1, 1):
            x = a * (half + 0.03)
            m.rod([(x, y0 + 0.02, b * (z - 0.10)), (x, y0 - 0.42, b * (z - 0.14)), (x, y0 - 0.42, b * (z - 0.48)), (x, y0 + 0.02, b * (z - 0.52))], 0.016)
            if a * b < 0:
                for k in range(3):
                    m.rod([(x + a * 0.03, y0 + 0.25 + 0.4 * k, b * (z - 0.10)), (x + a * 0.03, y0 + 0.25 + 0.4 * k, b * (z - 0.52))], 0.012)


def posts(m, x, zs, y0, y1, deep=0.09, wide=0.11, part=BODY | SKIN, ends=True):
    for s in (-1, 1):
        for z in zs:
            m.box((s * (x + deep / 2), (y0 + y1) / 2, z), (deep, y1 - y0, wide), skip=("-x" if s > 0 else "+x",) + (() if ends and m.lod == 0 else ("+y", "-y")), part=part, mat=PAINT)


def hopper(name, lod):
    """Covered hopper with ribbed sides, three outlets and one long row of hatches: grain, plastic pellets, cement."""
    m = Stock(name, lod)
    half, y0, y1, z = 1.50, 1.04, 4.32, 8.05
    side = [(-z, y1), (z, y1), (z, 2.60), (5.35, y0), (-5.35, y0), (-z, 2.60)]
    for s in (-1, 1):
        m.slab(poly(side), *sorted((s * (half - 0.03), s * half)), part=BODY | SKIN, mat=PAINT, sides=(s < 0, s > 0))
        # Slope sheets at the ends.
        v = np.array([(-half, 2.60, s * z), (half, 2.60, s * z), (half, y0, s * 5.35), (-half, y0, s * 5.35)])
        m.flat(v if s < 0 else v[::-1], [(3, 2, 1, 0)], part=BODY | SKIN, mat=PAINT, ao=0.55)
        v = np.array([(-half, 2.60, s * z), (half, 2.60, s * z), (half, y1, s * z), (-half, y1, s * z)])
        m.flat(v if s > 0 else v[::-1], [(0, 1, 2, 3)], part=BODY | SKIN, mat=PAINT)
    roof = [(half, y1), (half - 0.06, y1 + 0.05), (0.62, y1 + 0.20)]
    ring = roof + [(-a, b) for a, b in roof[::-1]]
    m.skin([across(ring, -z), across(ring, z)], part=ROOF | SKIN, mat=PAINT, caps=(True, True))
    if lod < 2:
        n = 17 if lod == 0 else 9
        zs = np.linspace(-z + 0.10, z - 0.10, n)
        for s in (-1, 1):
            for q in zs:
                low = y0 if abs(q) < 5.35 else y0 + (abs(q) - 5.35) * (2.60 - y0) / (z - 5.35)
                m.box((s * (half + 0.045), (low + y1) / 2, q), (0.09, y1 - low, 0.10), skip=("-x" if s > 0 else "+x",) + (("+y", "-y") if lod else ()), part=BODY | SKIN, mat=PAINT)
            m.box((s * (half + 0.03), y1 - 0.05, 0), (0.10, 0.13, 2 * z), skip=("-x" if s > 0 else "+x",), part=BODY | SKIN, mat=PAINT)
            m.box((s * (half + 0.02), y0 + 0.06, 0), (0.08, 0.16, 10.8), skip=("-x" if s > 0 else "+x",), part=BODY | SKIN, mat=PAINT)
        # Hatches in a trough along the middle, walkways of grating beside it.
        m.box((0, y1 + 0.27, 0), (0.62, 0.14, 2 * z - 1.0), skip=("-y",), part=ROOF | SKIN, mat=PAINT)
        for s in (-1, 1):
            m.box((s * 0.95, y1 + 0.24, 0), (0.44, 0.04, 2 * z + 0.3), color=(118, 116, 110), mat=TREAD)
    for k in (-1, 0, 1):
        a, b = 3.45 * k - 1.55, 3.45 * k + 1.55
        c = 3.45 * k
        top = [(1.25, y0, a), (1.25, y0, b), (-1.25, y0, b), (-1.25, y0, a)]
        low = [(0.55, 0.46, c - 0.40), (0.55, 0.46, c + 0.40), (-0.55, 0.46, c + 0.40), (-0.55, 0.46, c - 0.40)]
        if lod == 2 and k:
            continue
        m.flat(top + low, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], part=BODY, mat=PAINT, ao=0.6)
        if lod == 0:
            m.box((0, 0.42, c), (1.25, 0.12, 0.95), part=FRAME, mat=IRON)
            m.rod([(-0.9, 0.42, c), (0.9, 0.42, c)], 0.03, slot=FRAME, mat=IRON)
    if lod == 0:
        for k in range(10):
            m.box((0, y1 + 0.355, -7.0 + 1.555 * k), (0.70, 0.05, 1.45), part=ROOF | SKIN, mat=PAINT)
            m.rod([(0.36, y1 + 0.36, -7.55 + 1.555 * k), (0.46, y1 + 0.30, -7.55 + 1.555 * k)], 0.02)
        for s in (-1, 1):
            # Platform at the end under the slope, with its posts, ladder and brake wheel.
            m.box((0, 1.13, s * 7.55), (2.7, 0.05, 1.7), color=(110, 108, 102), mat=TREAD)
            for a in (-1, 1):
                m.beam((a * 1.38, 1.10, s * 8.2), (a * 1.38, 2.62, s * 8.0), 0.12, 0.10, part=BODY | SKIN, mat=PAINT)
                m.beam((a * 0.9, 1.10, s * 7.9), (a * 0.9, 2.55, s * 7.8), 0.08, 0.08, part=BODY | SKIN, mat=PAINT)
            m.rod([(-1.35, 2.15, s * 8.34), (1.35, 2.15, s * 8.34)], 0.018)
        m.handbrake(-0.45, 2.2, 8.36, 1)
    corner_ladders(m, half, z + 0.12, 1.15, y1 + 0.1)
    return under(m, 18.0, 6.45, 8.45)


def smooth_hopper(name, lod):
    """The other common covered hopper: no posts, sides rounded like a barrel."""
    m = Stock(name, lod)
    z, n = 8.0, {0: 9, 1: 5, 2: 3}[lod]
    # From the hem of the round side up to the roof.
    a = np.linspace(-0.62, 1.10, n)
    right = [(1.02 + 0.56 * np.cos(t) * 1.0, 2.62 + 1.95 * np.sin(t)) for t in a]
    ring = right + [(-p, q) for p, q in right[::-1]]
    rings = [across(ring, -z, 1.0), across(ring, z, 1.0)]
    m.skin(rings, crease=40, part=BODY | SKIN, mat=PAINT, caps=(True, True))
    y0 = right[0][1]
    for s in (-1, 1):
        x = right[0][0]
        m.slab(poly([(-z, y0 + 0.02), (z, y0 + 0.02), (5.4, 1.02), (-5.4, 1.02)]), *sorted((s * (x - 0.05), s * x)), sides=(s < 0, s > 0), part=BODY | SKIN, mat=PAINT)
        v = np.array([(-x, y0, s * z), (x, y0, s * z), (x, 1.02, s * 5.4), (-x, 1.02, s * 5.4)])
        m.flat(v if s < 0 else v[::-1], [(3, 2, 1, 0)], part=BODY | SKIN, mat=PAINT, ao=0.55)
    top = right[-1][1]
    if lod < 2:
        m.box((0, top + 0.06, 0), (0.62, 0.14, 2 * z - 0.8), skip=("-y",), part=ROOF | SKIN, mat=PAINT)
        for s in (-1, 1):
            m.box((s * 0.72, top + 0.04, 0), (0.40, 0.04, 2 * z + 0.3), color=(118, 116, 110), mat=TREAD)
    for k in (-1.5, -0.5, 0.5, 1.5) if lod < 2 else (0,):
        c, w = 2.65 * k, 1.2
        hi = [(1.25, 1.02, c - w), (1.25, 1.02, c + w), (-1.25, 1.02, c + w), (-1.25, 1.02, c - w)]
        lo = [(0.5, 0.46, c - 0.35), (0.5, 0.46, c + 0.35), (-0.5, 0.46, c + 0.35), (-0.5, 0.46, c - 0.35)]
        m.flat(hi + lo, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], part=BODY, mat=PAINT, ao=0.6)
        if lod == 0:
            m.box((0, 0.42, c), (1.15, 0.12, 0.85), part=FRAME, mat=IRON)
    if lod == 0:
        for k in range(8):
            m.lathe([(0.27, top + 0.13), (0.27, top + 0.19), (0.20, top + 0.22), (0, top + 0.23)], (0, 0, -6.6 + 1.885 * k), 12, part=ROOF | SKIN, mat=PAINT)
        for s in (-1, 1):
            m.box((0, 1.10, s * 7.6), (2.7, 0.05, 1.6), color=(110, 108, 102), mat=TREAD)
            for q in (-1, 1):
                m.beam((q * 1.36, 1.05, s * 8.2), (q * 1.30, 2.2, s * 7.95), 0.12, 0.10, part=BODY | SKIN, mat=PAINT)
        m.handbrake(-0.45, 2.2, 8.30, 1)
    corner_ladders(m, 1.52, z + 0.15, 1.12, top)
    return under(m, 18.0, 6.45, 8.45)


def tank_car(name, lod):
    """A steel barrel on two saddles, walkway and valves on top in the middle, ladders on both sides."""
    m = Stock(name, lod)
    r, c, z = 1.51, 2.55, 7.95
    n = {0: 20, 1: 12, 2: 8}[lod]
    ang = np.linspace(-np.pi / 2, 1.5 * np.pi, n + 1)
    ring = lambda k, zz: [(r * k * np.cos(t), c + r * k * np.sin(t), zz) for t in ang]
    heads = {0: ((0.0, 0.0), (0.45, 0.075), (0.78, 0.26), (0.95, 0.48), (1.0, 0.72)), 1: ((0.0, 0.0), (0.72, 0.22), (1.0, 0.70)), 2: ((0.0, 0.1), (1.0, 0.45))}[lod]
    rings = [ring(k, -z + d) for k, d in heads] + [ring(k, z - d) for k, d in heads[::-1]]
    m.skin(rings, crease=65, part=BODY | SKIN, mat=PAINT)
    if lod < 2:
        for s in (-1, 1):
            # Saddle over the truck, the stub sill to the coupler.
            m.slab(poly([(-1.42, 0.95), (1.42, 0.95), (1.30, 1.75), (0.9, 1.35), (0, 1.12), (-0.9, 1.35), (-1.30, 1.75)]), *sorted((s * 6.35, s * 6.95)), axis="z", part=FRAME, mat=PAINT)
        m.cylinder((0, c + r - 0.08, 0), (0, c + r + 0.34, 0), 0.52, 14 if lod == 0 else 8, True, part=BODY | SKIN, mat=PAINT)
        m.box((0, c + r + 0.02, 0), (2.05, 0.05, 2.3), color=(112, 110, 104), mat=TREAD)
    if lod == 0:
        for s in (-1, 1):
            # Railing around the platform, open where the ladder comes up.
            y0 = c + r + 0.04
            for a in (-1, 1):
                for high, thick in ((0.95, 0.02), (0.50, 0.015)):
                    m.rod([(s * 1.0, y0 + high, a * 0.36), (s * 1.0, y0 + high, a * 1.13), (0.0, y0 + high, a * 1.13)], thick)
                for z0 in (0.36, 1.13):
                    m.rod([(s * 1.0, y0, a * z0), (s * 1.0, y0 + 0.95, a * z0)], 0.02)
            # Ladder bowed around the barrel, handrail along the side.
            pts = [(s * (r + 0.13) * np.cos(t), c + (r + 0.13) * np.sin(t)) for t in np.linspace(-0.42, 1.10, 7)]
            for zz in (-0.24, 0.24):
                m.rod([(x, y, zz) for x, y in pts] + [], 0.015)
                m.rod([(pts[0][0], pts[0][1], zz), (s * 1.52, 1.02, zz)], 0.015)
            for x, y in pts[:-1] + [(s * 1.56, 1.55), (s * 1.53, 1.2)]:
                m.rod([(x, y, -0.24), (x, y, 0.24)], 0.012)
            m.rod([(s * (r + 0.10), 2.10, -z + 0.9), (s * (r + 0.10), 2.10, z - 0.9)], 0.016)
            m.box((s * 1.30, 1.04, s * 0.0), (0.44, 0.05, 1.3), color=(110, 108, 102), mat=TREAD)
            m.box((0, 1.10, s * 7.95), (2.8, 0.05, 1.0), color=(110, 108, 102), mat=TREAD)
            m.rod([(-1.38, 1.10, s * 8.35), (-1.38, 2.10, s * 8.35), (1.38, 2.10, s * 8.35), (1.38, 1.10, s * 8.35)], 0.018)
            m.rod([(-1.38, 1.62, s * 8.35), (1.38, 1.62, s * 8.35)], 0.014)
            for a in (-1, 1):
                m.rod([(a * 1.38, 2.1, s * 8.35), (a * 1.38, 2.1, s * 7.55), (a * 1.38, 1.1, s * 7.55)], 0.016)
        # Fittings under a hinged cover, safety valve, outlet at the bottom.
        m.lathe([(0.55, c + r + 0.34), (0.50, c + r + 0.42), (0.0, c + r + 0.46)], (0, 0, 0), 14, part=BODY | SKIN, mat=PAINT)
        m.cylinder((0.0, c + r - 0.05, 0.95), (0, c + r + 0.28, 0.95), 0.12, 10, True, color=(96, 92, 86), mat=METAL)
        m.cylinder((0, c - r + 0.05, 0), (0, 0.62, 0), 0.20, 12, True, part=FRAME, mat=PAINT)
        m.cylinder((0, 0.62, 0), (0, 0.44, 0), 0.10, 10, True, color=(120, 104, 60), mat=METAL)
        m.handbrake(-0.5, 1.75, 8.36, 1)
    under(m, 18.2, 6.65, 8.55, 1.3)
    return m


def heap(m, half, z, y, top, mat, part=LOAD, seed=5, long=12, wide=5):
    """Load lying free in an open car: highest in the middle, uneven along its length."""
    rng = np.random.default_rng(seed)
    long, wide = (long, wide) if m.lod == 0 else (max(3, long // 3), 3)
    zs = np.linspace(-z, z, long + 1)
    xs = np.linspace(half, -half, wide + 1)
    bump = rng.uniform(0.82, 1.12, (long + 1, wide + 1))
    rows = []
    for i, zz in enumerate(zs):
        end = np.clip((z - abs(zz)) / 1.3, 0, 1) ** 0.7
        rows.append([(x, y + (top - y) * end * (1 - (abs(x) / half) ** 2.2) * bump[i, j], zz) for j, x in enumerate(xs)])
    return m.skin(rows, crease=80, part=part, mat=mat)


def open_box(m, half, z, floor, top, thick=0.06, ends=True, lean=0.0):
    """Four walls and a floor, seen from both sides."""
    for s in (-1, 1):
        m.box((s * (half - thick / 2), (floor + top) / 2, 0), (thick, top - floor, 2 * z), part=BODY | SKIN, mat=PAINT)
        v = np.array([(-half, floor, s * (z - lean)), (half, floor, s * (z - lean)), (half, top, s * z), (-half, top, s * z)])
        m.flat(v if s > 0 else v[::-1], [(0, 1, 2, 3)], part=BODY | SKIN, mat=PAINT)
        w = v - (0, 0, s * thick)
        m.flat(w if s < 0 else w[::-1], [(0, 1, 2, 3)], part=BODY, mat=PAINT, ao=0.6)
    m.flat([(-half, floor + 0.02, z), (half, floor + 0.02, z), (half, floor + 0.02, -z), (-half, floor + 0.02, -z)], [(0, 1, 2, 3)], color=(78, 60, 46), mat=IRON, ao=0.5)


def gondola(name, lod, full):
    m = Stock(name, lod)
    half, z, y0, y1 = 1.46, 8.05, 1.06, 2.58
    open_box(m, half, z, y0, y1)
    if lod < 2:
        posts(m, half, np.linspace(-z + 0.25, z - 0.25, 15 if lod == 0 else 8), y0 - 0.1, y1 - 0.05)
        for s in (-1, 1):
            m.box((s * (half + 0.03), y1 - 0.02, 0), (0.18, 0.14, 2 * z + 0.1), part=BODY | SKIN, mat=PAINT)
            m.box((s * (half + 0.02), y0 - 0.06, 0), (0.12, 0.24, 2 * z), part=BODY | SKIN, mat=PAINT)
            m.box((0, y1 - 0.02, s * z), (2 * half, 0.14, 0.18), part=BODY | SKIN, mat=PAINT)
            if lod == 0:
                for y in (1.45, 1.95):
                    m.box((0, y, s * (z + 0.05)), (2 * half - 0.2, 0.12, 0.10), part=BODY | SKIN, mat=PAINT)
    if full:
        heap(m, half - 0.08, z - 0.15, 2.0, 3.0, SCRAP, seed=9, long=16, wide=6)
    if lod == 0:
        m.handbrake(-0.7, 2.0, z + 0.12, 1)
    corner_ladders(m, half, z, 1.0, y1)
    return under(m, 17.7, 6.35, 8.30)


def coal_car(name, lod, full):
    """High sided gondola with two tubs between the trucks, for coal: loaded eastbound, empty back west."""
    m = Stock(name, lod)
    half, z, y0, y1 = 1.54, 7.45, 1.05, 3.70
    open_box(m, half, z, y0, y1, lean=0.35)
    for s in (-1, 1):
        a = np.linspace(0, np.pi, 7 if lod == 0 else 4)
        pts = [(s * (0.10 + 1.22 * (1 - np.cos(t)) / 2), y0 + 0.02 - 0.55 * np.sin(t)) for t in a]
        if lod < 2:
            m.slab(poly(pts), -4.3, 4.3, axis="z", part=BODY | SKIN, mat=PAINT)
    if lod < 2:
        posts(m, half, np.linspace(-z + 0.2, z - 0.2, 12 if lod == 0 else 7), y0, y1 - 0.05, 0.10, 0.13)
        for s in (-1, 1):
            m.box((s * (half + 0.03), y1 - 0.03, 0), (0.20, 0.16, 2 * z + 0.1), part=BODY | SKIN, mat=PAINT)
            m.box((s * (half + 0.02), y0, 0), (0.14, 0.22, 2 * z), part=BODY | SKIN, mat=PAINT)
            m.box((0, y1 - 0.03, s * z), (2 * half, 0.16, 0.20), part=BODY | SKIN, mat=PAINT)
            for y in (1.7, 2.35, 3.0) if lod == 0 else ():
                m.box((0, y, s * (z - 0.05)), (2 * half - 0.1, 0.12, 0.16), part=BODY | SKIN, mat=PAINT)
    if full:
        heap(m, half - 0.07, z - 0.2, 3.35, 4.12, COAL, seed=3, long=10, wide=6)
    if lod == 0:
        m.handbrake(-0.7, 2.6, z + 0.10, 1)
    corner_ladders(m, half, z + 0.05, 1.05, y1)
    return under(m, 16.2, 6.15, 7.60)


def boxcar(name, lod, long=False):
    """Steel boxcar with posts outside; the long one is higher and has two doors on each side."""
    m = Stock(name, lod)
    L, z, y1, truck = (20.7, 9.35, 5.02, 7.1) if long else (17.7, 7.80, 4.48, 6.2)
    half, y0 = 1.45, 1.02
    right = [(half, y0), (half, y1), (half - 0.10, y1 + 0.05), (0, y1 + 0.20)]
    ring = right + [(-a, b) for a, b in right[-2::-1]]
    m.skin([across(ring, -z), across(ring, z)], part=BODY | SKIN, mat=PAINT, caps=(True, True), cols={k: dict(part=ROOF | SKIN) for k in range(1, len(ring) - 2)})
    doors = (-1.35, 1.35) if long else (0.0,)
    wide = 2.62 if long else 3.10
    clear = max(abs(d) for d in doors) + wide / 2 + 0.12
    if lod < 2:
        n = (7 if long else 6) if lod == 0 else 4
        zs = np.linspace(clear + 0.10, z - 0.12, n)
        posts(m, half, [*(-zs), *zs], y0, y1 - 0.02, 0.10, 0.12)
        for s in (-1, 1):
            m.box((s * (half + 0.03), y0 - 0.02, 0), (0.14, 0.24, 2 * z), part=BODY | SKIN, mat=PAINT)
            m.box((s * (half + 0.03), y1 - 0.04, 0), (0.12, 0.14, 2 * z), part=BODY | SKIN, mat=PAINT)
            for d in doors:
                m.box((s * (half + 0.075), (y0 + y1) / 2 + 0.02, d), (0.07, y1 - y0 - 0.22, wide), skip=("-x" if s > 0 else "+x",), part=DOOR | SKIN, mat=PAINT)
                if lod == 0:
                    for k in range(5):
                        m.box((s * (half + 0.12), y0 + 0.45 + k * (y1 - y0 - 0.8) / 4, d), (0.035, 0.10, wide - 0.1), skip=("-x" if s > 0 else "+x",), part=DOOR | SKIN, mat=PAINT)
                    for q in (-0.35, 0.35):
                        m.rod([(s * (half + 0.17), y0 + 0.15, d + q), (s * (half + 0.17), y1 - 0.2, d + q)], 0.02)
                    m.rod([(s * (half + 0.18), y0 + 1.0, d - 0.35), (s * (half + 0.18), y0 + 1.15, d + 0.35)], 0.016)
            if lod == 0:
                # Tracks the doors slide on, and the pressed ribs of the ends.
                for y in (y0 + 0.10, y1 - 0.10):
                    m.box((s * (half + 0.13), y, 0), (0.08, 0.07, 2 * clear + wide), part=BODY | SKIN, mat=PAINT)
            for k in range(4 if lod == 0 else 0):
                y = y0 + 0.45 + k * (y1 - y0 - 0.7) / 3.6
                m.skin([[(1.32, y - 0.14, s * z), (1.32, y, s * (z + 0.09)), (1.32, y + 0.14, s * z)], [(-1.32, y - 0.14, s * z), (-1.32, y, s * (z + 0.09)), (-1.32, y + 0.14, s * z)]], crease=20, flip=s > 0, part=BODY | SKIN, mat=PAINT)
        for q in np.linspace(-z + 0.6, z - 0.6, 13 if long else 11) if lod == 0 else ():
            m.skin([[(half - 0.08, y1 + 0.06, q - 0.04), (0, y1 + 0.24, q - 0.04), (-half + 0.08, y1 + 0.06, q - 0.04)], [(half - 0.08, y1 + 0.06, q + 0.04), (0, y1 + 0.24, q + 0.04), (-half + 0.08, y1 + 0.06, q + 0.04)]], part=ROOF | SKIN, mat=PAINT)
    if lod == 0:
        m.handbrake(-0.75, 2.1, z + 0.10, 1)
    corner_ladders(m, half, z, 1.0, min(y1, 4.4))
    return under(m, L, truck, z + 0.28)


def autorack(name, lod):
    """Two or three decks of new cars behind galvanised panels full of small holes, on a flat car of 89 feet."""
    m = Stock(name, lod)
    half, z, y0, y1 = 1.50, 13.75, 1.02, 5.42
    m.box((0, 0.90, 0), (2.75, 0.30, 2 * z + 0.4), part=FRAME, mat=PAINT)
    roof = [(half, y1), (half - 0.10, y1 + 0.10), (0.75, y1 + 0.24)]
    ring = roof + [(-a, b) for a, b in roof[::-1]]
    m.skin([across(ring, -z), across(ring, z)], part=ROOF, mat=BOX_RIBS if lod == 0 else PAINT, crease=50)
    n = 13
    zs = np.linspace(-z + 1.35, z - 1.35, n)
    for s in (-1, 1):
        x = s * (half - 0.05)
        v = [(x, y0, zs[0]), (x, y0, zs[-1]), (x, y1, zs[-1]), (x, y1, zs[0])]
        v = v if s < 0 else v[::-1]
        m.add(v, np.tile([s, 0, 0], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(q[2] + 40, q[1]) for q in v], part=BODY | SKIN, mat=RACK)
        if lod < 2:
            posts(m, half - 0.05, zs if lod == 0 else zs[::3], y0, y1, 0.10, 0.13) if s > 0 else None
            for y in (2.45, 3.92) if lod == 0 else (3.2,):
                m.box((s * half, y, 0), (0.12, 0.10, 2 * z - 2.7), skip=("-x" if s > 0 else "+x",), part=BODY | SKIN, mat=PAINT)
            m.box((s * half, y1 - 0.03, 0), (0.10, 0.14, 2 * z), part=BODY | SKIN, mat=PAINT)
            m.box((s * half, y0 + 0.02, 0), (0.10, 0.16, 2 * z), part=FRAME, mat=PAINT)
        for e in (-1, 1):
            # Painted end bays with doors that swing around the corner.
            a, b = sorted((e * abs(zs[0]), e * z))
            m.box((s * (half - 0.03), (y0 + y1) / 2, (a + b) / 2), (0.06, y1 - y0, b - a), skip=("-x" if s > 0 else "+x",), part=DOOR | SKIN, mat=PAINT)
    for e in (-1, 1):
        m.box((0, (y0 + y1) / 2, e * (z - 0.05)), (2 * half - 0.08, y1 - y0, 0.06), part=DOOR | SKIN, mat=PAINT)
        if lod == 0:
            m.box((0, (y0 + y1) / 2, e * (z - 0.01)), (0.05, y1 - y0 - 0.1, 0.06), color=DARK, mat=RUBBER)
            for y in (1.5, 2.5, 3.5, 4.5):
                m.box((0, y, e * (z - 0.01)), (2 * half - 0.3, 0.07, 0.08), part=DOOR | SKIN, mat=PAINT)
            m.ladder(half + 0.06, e * (z - 0.15), e * (z - 0.62), 1.1, y1)
            m.ladder(-half - 0.06, e * (z - 0.15), e * (z - 0.62), 1.1, y1)
    if lod == 0:
        m.handbrake(-0.95, 1.7, z + 0.08, 1)
    under(m, 28.6, 9.9, 13.95, 1.3)
    return m


FT = 0.3048


def container(m, z, y, long, high, wide, slot, near=True):
    """A steel box: corrugated sides, corner posts and castings, at one end the doors with their four bars."""
    a, b, h, w = -long / 2 + z, long / 2 + z, high, wide / 2
    side = dict(part=slot | SKIN, mat=BOX_RIBS)
    for s in (-1, 1):
        x = s * (w - 0.02)
        v = [(x, y + 0.12, a), (x, y + 0.12, b), (x, y + h - 0.08, b), (x, y + h - 0.08, a)]
        v = v if s < 0 else v[::-1]
        m.add(v, np.tile([s, 0, 0], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(q[2] + 40, q[1] - y) for q in v], **side)
        if m.lod < 2:
            for yy, t in ((y + 0.07, 0.14), (y + h - 0.05, 0.10)):
                m.box((s * (w - 0.03), yy, z), (0.06, t, long), skip=("-x" if s > 0 else "+x",), part=slot | SKIN, mat=PAINT)
    m.flat([(-w, y + h, b), (w, y + h, b), (w, y + h, a), (-w, y + h, a)], [(0, 1, 2, 3)], part=slot, mat=PAINT)
    m.flat([(-w, y, a), (w, y, a), (w, y, b), (-w, y, b)], [(0, 1, 2, 3)], color=DARK, mat=IRON) if m.lod == 0 else None
    for s, q in ((-1, a), (1, b)):
        v = [(-w, y, q), (w, y, q), (w, y + h, q), (-w, y + h, q)]
        v = v if s > 0 else v[::-1]
        m.add(v, np.tile([0, 0, s], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(p[0] + 8, p[1] - y) for p in v], part=slot, mat=BOX_RIBS if s < 0 else PAINT)
    if m.lod:
        return m
    for s in (-1, 1):
        for q in (a + 0.09, b - 0.09):
            m.box((s * (w - 0.06), y + h / 2, q), (0.13, h, 0.18), part=slot | SKIN, mat=PAINT)
            for yy in (y + 0.06, y + h - 0.06):
                m.box((s * (w - 0.08), yy, q), (0.18, 0.13, 0.19), color=(84, 78, 70), mat=IRON)
        for x in (0.34, 0.86):
            m.rod([(s * x, y + 0.12, b + 0.05), (s * x, y + h - 0.12, b + 0.05)], 0.018, slot=0, color=(150, 148, 142), mat=METAL)
            m.box((s * x, y + 1.15, b + 0.06), (0.30, 0.05, 0.04), color=(150, 148, 142), mat=METAL)
        m.box((s * (w - 0.61), y + h / 2, b + 0.012), (1.14, h - 0.24, 0.03), part=slot, mat=PAINT)
    return m


def well(name, lod, boxes):
    """Well car for double stacks: the floor hangs between the trucks, so that two boxes on top of each other clear the bridges.
    boxes: lengths in feet from the bottom up."""
    m = Stock(name, lod)
    a, y0, y1 = 8.35, 0.34, 1.18
    half = 1.42
    for s in (-1, 1):
        # Side sills: deep in the middle, rising over the trucks.
        side = [(-a, y1), (a, y1), (a + 0.9, y1 + 0.02), (a + 2.05, 0.98), (a + 2.05, 0.78), (a + 0.7, 0.78), (a - 0.1, y0), (-a + 0.1, y0), (-a - 0.7, 0.78), (-a - 2.05, 0.78), (-a - 2.05, 0.98), (-a - 0.9, y1 + 0.02)]
        m.slab(poly(side), *sorted((s * (half - 0.05), s * (half + 0.03))), part=BODY | SKIN, mat=PAINT)
        if lod == 0:
            m.box((s * half, y1 - 0.02, 0), (0.18, 0.07, 2 * a), part=BODY | SKIN, mat=PAINT)
            posts(m, half + 0.03, np.linspace(-a + 0.8, a - 0.8, 9), y0 + 0.05, y1 - 0.06, 0.05, 0.10) if s > 0 else None
        # Platform over the truck and the bulkhead towards the well.
        m.box((0, 0.98, s * (a + 1.1)), (2.6, 0.10, 1.9), part=BODY | SKIN, mat=PAINT)
        v = np.array([(-half, y0, s * a), (half, y0, s * a), (half, 1.0, s * (a + 0.25)), (-half, 1.0, s * (a + 0.25))])
        m.flat(v if s < 0 else v[::-1], [(0, 1, 2, 3)], part=BODY, mat=PAINT, ao=0.6)
        if lod == 0:
            m.rod([(-1.3, 1.02, s * (a + 1.95)), (-1.3, 1.95, s * (a + 1.95)), (1.3, 1.95, s * (a + 1.95)), (1.3, 1.02, s * (a + 1.95))], 0.018)
            m.rod([(-1.3, 1.5, s * (a + 1.95)), (1.3, 1.5, s * (a + 1.95))], 0.014)
            m.box((0.6 * s, 1.18, s * (a + 1.2)), (0.7, 0.32, 0.45), part=FRAME, mat=PAINT)
    m.box((0, y0 + 0.02, 0), (2.7, 0.05, 2 * a), color=(66, 56, 48), mat=IRON, ao=0.5)
    y = y0 + 0.06
    for k, feet in enumerate(boxes):
        high, wide = (2.90, 2.59) if feet == 53 else (2.80, 2.44)
        container(m, 0.0, y, feet * FT, high, wide, (LOAD, LOAD2)[k])
        y += high + 0.02
    if lod == 0:
        m.handbrake(-0.6, 1.75, a + 2.0, 1)
    under(m, 21.6, 8.45, a + 2.15, 1.2)
    return m


def centre_beam(name, lod, full):
    """Flat car with bulkheads and a trussed wall along its middle; packs of lumber in plastic lean against it."""
    m = Stock(name, lod)
    z, deck, top = 11.35, 1.12, 4.62
    m.box((0, deck - 0.10, 0), (2.85, 0.20, 2 * z), part=BODY | SKIN, mat=PAINT)
    m.slab(poly([(-z, 1.02), (z, 1.02), (7.5, 0.62), (-7.5, 0.62)]), -0.45, 0.45, part=FRAME, mat=PAINT) if lod < 2 else None
    for s in (-1, 1):
        m.box((0, (deck + top) / 2, s * (z - 0.12)), (2.75, top - deck, 0.24), part=BODY | SKIN, mat=PAINT)
        if lod == 0:
            for x in (-0.9, 0, 0.9):
                m.box((x, (deck + top) / 2, s * (z + 0.05)), (0.12, top - deck - 0.1, 0.10), part=BODY | SKIN, mat=PAINT)
    if lod == 2 and not full:
        m.box((0, top - 0.3, 0), (0.12, 0.6, 2 * z - 0.3), part=BODY | SKIN, mat=PAINT)
    if lod < 2:
        m.box((0, top - 0.10, 0), (0.42, 0.20, 2 * z - 0.4), part=BODY | SKIN, mat=PAINT)
        n = 14 if lod == 0 else 7
        zs = np.linspace(-z + 0.3, z - 0.3, n + 1)
        for q in zs[1:-1]:
            m.box((0, (deck + top) / 2, q), (0.14, top - deck, 0.18), part=BODY | SKIN, mat=PAINT)
        if not full or lod == 0:
            for i in range(n):
                p, q = (zs[i], zs[i + 1]) if i % 2 else (zs[i + 1], zs[i])
                m.beam((0, deck, p), (0, top - 0.15, q), 0.08, 0.10, part=BODY | SKIN, mat=PAINT)
    if full:
        rng = np.random.default_rng(4)
        rows, cols = (3, 5) if lod < 2 else (1, 1)
        h, w = (top - 0.30 - deck) / rows, (2 * z - 0.7) / cols
        for s in (-1, 1):
            for i in range(cols):
                for j in range(rows):
                    q = -z + 0.35 + (i + 0.5) * w
                    pack = Stock("pack", lod)
                    pack.box((s * 0.74, deck + (j + 0.5) * h, q), (1.16, h - 0.07, w - 0.10 - 0.05 * rng.random()), skip=("-x" if s > 0 else "+x",), part=LOAD, mat=WRAP)
                    pack.g[-1][:, 3] = 1 + int(rng.integers(0, 200))
                    m.merge(pack)
    if lod == 0:
        m.handbrake(-0.8, 1.9, z + 0.12, 1)
        corner_ladders(m, 1.36, z, 0.95, 3.4)
    return under(m, 24.4, 9.15, z + 0.35)


def coil_car(name, lod):
    """Steel coils in a cradle under two loose covers."""
    m = Stock(name, lod)
    z, y = 7.1, 1.35
    m.slab(poly([(-z, 1.45), (z, 1.45), (z, 0.95), (4.6, 0.55), (-4.6, 0.55), (-z, 0.95)]), -1.42, 1.42, part=BODY | SKIN, mat=PAINT)
    n = {0: 8, 1: 5, 2: 3}[lod]
    a = np.linspace(0, np.pi / 2, n)
    right = [(1.40, 1.45), (1.40, 2.30)] + [(0.55 + 0.85 * np.cos(t), 2.30 + 0.85 * np.sin(t)) for t in a[1:]]
    ring = right + [(-p, q) for p, q in right[::-1]]
    for s in (-1, 1):
        p, q = sorted((s * 0.10, s * (z - 0.15)))
        m.skin([across(ring, p), across(ring, q)], crease=40, part=DOOR | SKIN, mat=PAINT, caps=(True, True))
        if lod == 0:
            for k in np.linspace(p + 0.15, q - 0.15, 7):
                big = [(x * 1.03, yy + (0.04 if yy > 2 else 0)) for x, yy in ring]
                m.skin([across(big, k - 0.05), across(big, k + 0.05)], crease=40, part=DOOR | SKIN, mat=PAINT)
            c = (p + q) / 2
            m.rod([(-0.25, 3.16, c), (-0.25, 3.40, c), (0.25, 3.40, c), (0.25, 3.16, c)], 0.03)
    if lod == 0:
        m.handbrake(-0.8, 1.9, z + 0.12, 1)
        corner_ladders(m, 1.40, z + 0.1, 0.9, 2.2)
    return under(m, 15.9, 4.95, 7.35)


TRUCKS = {"truck_f": lambda: freight_truck(Stock("truck_f"))}
CARS = {
    "hopper": hopper,
    "hopper2": smooth_hopper,
    "tank": tank_car,
    "gondola": lambda n, lod: gondola(n, lod, False),
    "gondola_full": lambda n, lod: gondola(n, lod, True),
    "coal": lambda n, lod: coal_car(n, lod, False),
    "coal_full": lambda n, lod: coal_car(n, lod, True),
    "boxcar": boxcar,
    "hicube": lambda n, lod: boxcar(n, lod, True),
    "autorack": autorack,
    "well": lambda n, lod: well(n, lod, ()),
    "well_53": lambda n, lod: well(n, lod, (53,)),
    "well_40": lambda n, lod: well(n, lod, (40,)),
    "well_53_53": lambda n, lod: well(n, lod, (53, 53)),
    "well_40_40": lambda n, lod: well(n, lod, (40, 40)),
    "well_40_53": lambda n, lod: well(n, lod, (40, 53)),
    "lumber": lambda n, lod: centre_beam(n, lod, False),
    "lumber_full": lambda n, lod: centre_beam(n, lod, True),
    "coil": coil_car,
}
