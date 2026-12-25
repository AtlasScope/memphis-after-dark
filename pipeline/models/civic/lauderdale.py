"""Lauderdale Courts, now the flats of Uptown Square: rows of brick round lawns, and two tall blocks on Third Street.

Places, sizes, ridges and the side on which the long green porch roofs lie are read from the lidar and the aerial
(lauderdale.json). Windows and doors follow the National Register nomination in words only: brick, small casements,
hipped roofs, copper-green porches along the one-storey rows, separate door hoods on the two-storey ones.
"""
import json

from kit import *

BRICK_C = (152, 98, 82)
TRIM = (232, 228, 218)
SHINGLE = (134, 134, 141)
MINT = (150, 176, 162)
B = dict(color=BRICK_C, mat=BRICK)
AT, BASE = SITES["lauderdale"]["at"], SITES["lauderdale"]["base"]


def row(m, f, n, length, depth, storeys, ridge, porch):
    """One row in its own axes, u along it and the porch towards +v or -v."""
    u, v, eave = length / 2, depth / 2 - (0.9 if porch else 0.2), 2.95 if storeys == 1 else 5.75
    # The full porch lies inside the footprint: the wall stands back behind it.
    shift = -0.9 * porch
    ring = rect(-u + 0.2, shift - v, u - 0.2, shift + v)
    low = m.glazing(3.0, 2.8, 1.35, 1.25, lift=0.2, recess=0.12, mull=(0.675, 0.625), bar=0.045, frame=TRIM, use=FLATS, blinds=0.6, seed=0.13 * (n % 7) + 0.05)
    for i in range(4):
        a, c = side(ring, i)
        w = axes(a, c)[2]
        wall(m, a, c, FOOT, 0.15, color=(150, 142, 132), mat=CONCRETE)
        wall(m, a, c, 0.15, eave, part=low, cols=max(1, int(w // 3.0)) if i in (0, 2) else 2, rows=storeys, margin=0.4, **B)
    o = 0.35
    e0 = ccw(grow(ring, o))
    half = depth / 2 if porch == 0 else v + o
    r0, r1 = up((-u + half, shift), ridge), up((u - half, shift), ridge)
    q = [up(p, eave) for p in e0]
    kw = dict(color=SHINGLE, mat=MATTE)
    m.flat([q[0], q[1], r1, r0], [(0, 1, 2, 3)], **kw)
    m.flat([q[1], q[2], r1], [(0, 1, 2)], **kw)
    m.flat([q[2], q[3], r0, r1], [(0, 1, 2, 3)], **kw)
    m.flat([q[3], q[0], r0], [(0, 1, 2)], **kw)
    course(f, [*e0, e0[0]], [(0.0, eave - 0.18), (0.0, eave)], color=TRIM, mat=PAINT)
    s = porch or (1 if n % 2 else -1)
    line = (lambda k, out: (k, shift + s * (v + out)))
    order = lambda p: p if s < 0 else p[::-1]
    flats = max(2, int(round(length / 6.0)))
    if porch:
        d = 2.0
        m.flat(order([up(line(-u + 0.2, d), eave - 0.75), up(line(u - 0.2, d), eave - 0.75), up(line(u - 0.2, 0), eave - 0.1), up(line(-u + 0.2, 0), eave - 0.1)]), [(0, 1, 2, 3)], color=MINT, mat=PAINT)
        p = order([up(line(-u + 0.2, d), eave - 0.95), up(line(u - 0.2, d), eave - 0.95), up(line(u - 0.2, d), eave - 0.75), up(line(-u + 0.2, d), eave - 0.75)])
        m.flat(p, [(0, 1, 2, 3)], color=TRIM, mat=PAINT)
        for k in range(flats + 1):
            c = line(-u + 0.4 + (length - 0.8) * k / flats, d - 0.12)
            blk(f, c[0] - 0.06, c[0] + 0.06, c[1] - 0.06, c[1] + 0.06, 0.0, eave - 0.9, skip="tb", color=TRIM, mat=PAINT)
        slab(f, [line(-u + 0.2, 0), line(u - 0.2, 0), line(u - 0.2, d), line(-u + 0.2, d)], -0.4, 0.12, color=(176, 172, 164), mat=CONCRETE)
    # Doors stand between two windows, so where the cells of the wall meet.
    cells = max(1, int((length - 0.4) // 3.0))
    for k in range(cells // 2):
        c = -u + 0.6 + (length - 1.2) * (2 * k + 1) / cells
        lo, hi = line(c - 0.46, 0), line(c + 0.46, 0.07)
        blk(f, lo[0], hi[0], min(lo[1], hi[1]), max(lo[1], hi[1]), 0.12, 2.2, skip="b", color=((92, 44, 40), (58, 78, 70), (66, 62, 60))[n % 3], mat=PAINT)
        if not porch:
            x0, x1 = line(c - 0.8, 0), line(c + 0.8, 1.0)
            blk(f, x0[0], x1[0], min(x0[1], x1[1]), max(x0[1], x1[1]), 2.42, 2.56, color=MINT, mat=PAINT)
        if (n + k) % 3 == 0:
            f.box(up(line(c + 0.8, 0.1), 2.1), (0.16, 0.22, 0.16), color=(255, 220, 172), light=0.03, prog=WITH_LAMPS)


def block(m, f, low):
    """Three storeys in the shape of an I along Third Street. low: height of the flat roof at its north end."""
    x0, x1 = -22.3, 22.3
    bar = lambda s: [(x0, s * 24), (x1, s * 24), (x1, s * 38.7), (14.2, s * 38.7), (14.2, s * 34.4), (12, s * 32), (-12, s * 32), (-14.2, s * 34.4), (-14.2, s * 38.7), (x0, s * 38.7)]
    whole = shapely.union_all([Polygon(bar(1)), Polygon(bar(-1)), box(-4.1, -24.5, 4.5, 24.5)])
    ring = [tuple(p) for p in np.asarray(whole.exterior.simplify(0.01).coords)[:-1]]
    cell = m.glazing(3.05, 3.15, 1.75, 1.6, lift=0.15, recess=0.14, mull=(0.875, 0.8), bar=0.05, frame=TRIM, use=FLATS, blinds=0.6, seed=0.71)
    slim = m.glazing(3.05, 3.15, 0.9, 1.5, lift=0.15, recess=0.14, mull=(0, 0.75), bar=0.05, frame=TRIM, use=FLATS, blinds=0.6, seed=0.17)
    height = lambda v: 12.6 if v < 20 else low
    r = ccw(ring)
    inner = grow(r, -0.3)
    for i in range(len(r)):
        a, c = side(ring, i)
        n = axes(a, c)[2]
        # The parts at the north end lie lower in the northern block, its long middle steps with them.
        top = min(height(a[1]), height(c[1])) if min(a[1], c[1]) > 20 else 12.6
        y0 = top - 0.55 - 3 * 3.15
        wall(m, a, c, FOOT - 1.6, y0, **B)
        wall(m, inner[(i + 1) % len(r)], inner[i], min(top, low) - 0.5, top, ao=0.8, **B)
        rails(m, a, c, [top], 0.14, 0.08, back=0.3, color=TRIM, mat=PAINT)
        if n < 2.0:
            wall(m, a, c, y0, top, **B)
            continue
        wall(m, a, c, y0, top - 0.55, part=cell if n > 7 else slim, cols=max(1, int(n // 3.05)), rows=3, margin=0.2, **B)
        wall(m, a, c, top - 0.55, top, **B)
    south, north = whole.intersection(box(-50, -50, 50, 20)), whole.intersection(box(-50, 20, 50, 50))
    lid(m, south, 12.2, color=MEMBRANE)
    lid(m, north, low - 0.4, color=MEMBRANE)
    if low < 12:
        wall(m, (4.5, 20), (-4.1, 20), low - 0.5, 12.6, **B)
    # Stair doors with small stone frames on the court side.
    for v in (-15.0, 0.0, 15.0):
        a, c = (4.5, v - 1.1), (4.5, v + 1.1)
        rails(f, a, c, [2.9], 0.25, 0.9, color=TRIM, mat=PAINT)
        wall(f, (4.5, v - 0.7), (4.5, v + 0.7), 0.2, 2.8, out=0.05, color=(70, 66, 62), mat=PAINT)
    equipment(f, rect(-3.6, -20, 4.0, 18), 12.2, int(low * 10), density=0.6, big=False)
    return ring


def build(m, f):
    home = Frame(*AT, -18.0)
    data = json.loads((HERE / "lauderdale.json").read_text())["rows"]
    extra = []

    def put(e, n, turn, base, make):
        """Draws a house in its own axes and sets it down at its place in the estate; returns how to place its outline."""
        p, q = pair("house")
        make(p, q)
        at = np.array([e, n]) - AT
        fr = Frame(float(at @ home.u), float(at @ home.v), turn + 18.0)
        for whole, part in ((m, p), (f, q)):
            if part.count:
                whole.merge(part, offset=(fr.c[0], base - BASE, -fr.c[1]), yaw=fr.heading)
        return lambda ring: fr.ring(*ring)

    for k, (e, n, turn, length, depth, base, storeys, ridge, porch) in enumerate(data):
        place = put(e, n, turn, base, lambda p, q: row(p, q, k, length, depth, storeys, ridge, porch))
        extra.append(place(rect(-length / 2, -depth / 2, length / 2, depth / 2)))
    tall = {}
    for name, e, n, base, low in (("lauderdale", 1190.2, 766.0, 73.5, 10.55), ("lauderdale-south", 1152.9, 651.6, 73.7, 12.6)):
        shape = []
        place = put(e, n, -18.0, base, lambda p, q: shape.extend(block(p, q, low)))
        tall[name] = (place(shape), base - BASE + 12.7, base - BASE)

    def centre(p, q):
        """The old administration building on Lauderdale Street."""
        ring = rect(-10.2, -7.8, 10.2, 7.8)
        cell = p.glazing(3.2, 3.7, 1.5, 1.9, lift=0.1, recess=0.16, mull=(0.75, 0.95), bar=0.05, frame=TRIM, use=OFFICE, blinds=0.4)
        for i in range(4):
            a, c = side(ring, i)
            wall(p, a, c, FOOT, 0.6, **B)
            wall(p, a, c, 0.6, 8.0, part=cell, cols=6 if i % 2 == 0 else 4, rows=2, **B)
            wall(p, a, c, 8.0, 8.9, **B)
            rails(q, a, c, [8.1], 0.22, 0.14, color=TRIM, mat=MATTE)
        roof(p, ring, 8.4, 0.5, 0.3, color=TAR, wall_color=BRICK_C, coping=TRIM)
        blk(p, -4.5, 3.0, -2.0, 5.5, 8.4, 10.2, **B)

    extra.append(put(1364.2, 740.4, -18.0, 69.3, centre)(rect(-10.2, -7.8, 10.2, 7.8)))

    def club(p, q):
        """The day nursery in the horseshoe, two hipped wings with a flat link, and its pool."""
        ring = [(-11, -15.3), (10, -15.3), (10, -8.7), (8.5, -8.7), (8.5, 8.4), (10.8, 8.4), (10.8, 15.3), (-11, 15.3)]
        cell = p.glazing(3.0, 3.2, 1.5, 1.6, lift=0.1, recess=0.14, mull=(0.75, 0), bar=0.05, frame=TRIM, use=SCHOOL, blinds=0.5)
        r = ccw(ring)
        for i in range(len(r)):
            a, c = side(ring, i)
            w = axes(a, c)[2]
            wall(p, a, c, FOOT, 0.1, **B)
            wall(p, a, c, 0.1, 3.4, part=cell if w > 3 else 0, cols=max(1, int(w // 3)), rows=1, margin=0.2, **B)
        for v0, v1 in ((-15.7, -8.0), (7.9, 15.7)):
            mid = (v0 + v1) / 2
            x = [up((-11.4, v0), 3.4), up((11.0, v0), 3.4), up((11.0, v1), 3.4), up((-11.4, v1), 3.4), up((-7.4, mid), 5.35), up((7.2, mid), 5.35)]
            p.flat(x, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], color=SHINGLE)
        x = [up((-11.4, -8.0), 3.4), up((8.9, -8.0), 3.4), up((8.9, 7.9), 3.4), up((-11.4, 7.9), 3.4), up((-7.2, -5.0), 5.0), up((5.0, -5.0), 5.0), up((5.0, 5.0), 5.0), up((-7.2, 5.0), 5.0)]
        p.flat(x, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], color=SHINGLE)
        lid(p, [(12, -11), (30, -14), (36, -6), (36, 8), (28, 14), (12, 12)], 1.35, color=(196, 178, 158), mat=CONCRETE)
        lid(p, rect(18.5, -3.5, 33.5, 6.0), 1.4, color=(120, 196, 208), mat=POOL)

    extra.append(put(1475.1, 609.9, -18.0, 69.6, club)(rect(-11.4, -15.7, 11, 15.7)))
    return dict(places=tall, extra=extra)
