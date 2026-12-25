"""The yard between the gas plant in Southaven and its lines, piece by piece.

Places come from the photograph of August 2025, heights from the lidar surface of 2018, which shows the buses, beams and
even the wires. Which piece is a switch, a breaker or an instrument was judged by eye, and their shapes are typical.
Places are metres east and north of the middle of the plant, as in plants.py.
"""
import numpy as np

from mesh_format import CONCRETE, CORRUGATED, METAL, PAINT

GALV, ALU, PORCELAIN, TANK, WALL, WIRE = (190, 194, 194), (208, 210, 208), (198, 196, 190), (152, 158, 160), (182, 140, 108), (150, 152, 150)
COVER = (204, 190, 162)
# The three main buses: east, southern and northern end
BUSES = ((-93.6, -60.4, 22.1), (-89.1, -55.9, 22.1), (-84.4, -50.4, 22.1))
LOW, SWITCH, HIGH = 5.7, 6.8, 9.3  # main buses, switches beside them, and what crosses them
# Rows of three phases across the buses, the one for the first bus first
NORTH, MIDDLE, SOUTH = (5.8, 10.6, 15.3), (-39.7, -34.7, -29.7), (-59.1, -54.1, -49.2)
TALL, OVER = 28.3, 17.3  # beams on which the lines end, and those for the wires from the plant
UNITS = ((-128.7, 18.3), (-128.7, 3.1), (-128.7, -13.4), (-128.7, -28.9))  # transformers, the last one is the spare
WALLS = (10.8, -4.9, -20.9, -36.4)  # between them


def insulator(s, a, b, r=0.13):
    """Porcelain from a to b; its ribs belong to the fine mesh."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(4, int(round(np.linalg.norm(b - a) / 0.24)))
    s.bar(a, b, r * 1.1, color=PORCELAIN)
    s.d.tube([s.f.at(*(a + (b - a) * k / n)) for k in range(n + 1)], [r * (1.25 if k % 2 else 0.8) for k in range(n + 1)], sides=7, caps=False, color=PORCELAIN, mat=PAINT)


def post(s, u, v, y, high=1.5, w=0.24, r=0.13):
    s.bar((u, v, -0.6), (u, v, y - high), w, color=GALV)
    insulator(s, (u, v, y - high), (u, v, y), r)


def run(s, start, end, r=0.085, sides=7, **kw):
    """A straight pipe, which is what a bus is."""
    s.pipe([start, end], r, sides=sides, **({"color": ALU, "mat": PAINT} | kw))


def switch(s, u, v, y, along, gap=1.5):
    """One phase of a switch: a steel table, three insulators, the blade on top. along: 0 to the east, 1 to the north."""
    at = lambda t, h: (u + t, v, h) if along == 0 else (u, v + t, h)
    low = y - 1.6
    for t in (-gap * 0.85, gap * 0.85):
        s.bar(at(t, -0.6), at(t, low - 0.12), 0.2, color=GALV)
    s.bar(at(-gap - 0.3, low - 0.12), at(gap + 0.3, low - 0.12), 0.24, color=GALV)
    for t in (-gap, 0, gap):
        insulator(s, at(t, low), at(t, y), 0.11)
    run(s, at(-gap - 0.3, y), at(gap + 0.3, y), 0.06, sides=6)


def breaker(s, u, v, along, y=4.9, gap=1.9):
    """Three tanks with two bushings each, and the cabinet that moves them."""
    for k in (-1, 0, 1):
        at = lambda t, h: (u + t, v + k * gap, h) if along == 0 else (u + k * gap, v + t, h)
        run(s, at(-1.1, 1.75), at(1.1, 1.75), 0.44, sides=12, color=TANK, mat=PAINT)
        for t in (-1, 1):
            insulator(s, at(t * 0.75, 2.1), at(t * 1.75, y), 0.19)
            s.bar(at(t * 0.7, -0.6), at(t * 0.7, 1.4), 0.16, color=GALV)
    c = (u, v - gap - 1.3) if along == 0 else (u - gap - 1.3, v)
    s.box(c[0] - 0.5, c[1] - 0.4, c[0] + 0.5, c[1] + 0.4, 0.3, 2.1, color=TANK, mat=PAINT)


def gantry(s, a, b, h, spread=0.0, r=0.42, peak=0.0):
    """Two round steel masts, or two pairs that lean together, with a round beam between them."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    side = np.array([-d[1], d[0]])
    for p in (a, b):
        for t in (-spread, spread) if spread else (0,):
            foot = p + side * t
            s.b.tube([s.f.at(*foot, -1.2), s.f.at(*(p + side * t * 0.03), h + peak)], [r, r * 0.62], sides=10, color=GALV, mat=PAINT)
    s.b.tube([s.f.at(*(a - d * 0.7), h), s.f.at(*(b + d * 0.7), h)], r * 0.95, sides=10, color=GALV, mat=PAINT)
    if spread:
        for t in (-1, 1):  # low beams that tie the feet together
            o = side * t * spread * (1 - 3.4 / h)
            run(s, (*(a + o), 3.4), (*(b + o), 3.4), 0.2, sides=8, color=GALV, mat=PAINT)


def drop(s, a, b, slack=0.12):
    """A wire that hangs loosely from a beam down to a switch."""
    a, b = np.array(a, float), np.array(b, float)
    m = a * 0.35 + b * 0.65 + (0, 0, -slack * abs(a[2] - b[2]))
    s.d.tube([s.f.at(*((1 - t) ** 2 * a + 2 * t * (1 - t) * m + t * t * b)) for t in np.linspace(0, 1, 7)], 0.035, sides=5, caps=False, color=WIRE, mat=METAL)


def over_plant(v):
    """Ends of the beam over the transformers of the turbine whose axis is at v."""
    return np.array([-33.3, v + 33.0]), np.array([-27.9, v + 13.4])


def riser(s, u, v, y0, y1):
    run(s, (u, v, y0), (u, v, y1), 0.06, sides=6)


def lines_end(s):
    """The two tall gantries, 500,000 volts in the west and 161,000 in the south, and what hangs below them."""
    gantry(s, (-164.9, 7.1), (-164.9, -14.9), TALL, 4.3)
    for v in (2.0, -9.8):
        for t in (-1, 1):
            s.b.tube([s.f.at(-164.9 + 4.3 * t, v, -1.2), s.f.at(-164.9 + 0.12 * t, v, TALL)], [0.42, 0.26], sides=10, color=GALV, mat=PAINT)
        s.b.tube([s.f.at(-164.9, v, TALL), s.f.at(-164.9, v, 36.9)], [0.16, 0.05], sides=7, color=GALV, mat=PAINT)
    gantry(s, (-117.9, -46.0), (-117.9, -62.0), TALL, 4.4, 0.38)
    for v in (-46.2, -61.8):
        s.b.tube([s.f.at(-117.9, v, TALL), s.f.at(-117.9, v, 32.6)], [0.14, 0.05], sides=7, color=GALV, mat=PAINT)
    for v, w in zip((-60.0, -54.1, -48.2), SOUTH):
        drop(s, (-117.9, v, TALL - 2.4), (-116.8, w, 7.3))
        run(s, (-117.2, w, 7.3), (-112.6, w, 7.3))
        insulator(s, (-113.7, w, 4.7), (-113.7, w, 7.2), 0.18)
        insulator(s, (-122.0, w, 4.7), (-122.0, w, 7.2), 0.18)
    # High side, from the beam over switches to three of the four transformers
    for u in (-158.2, -152.0):
        s.bar((u, 8.6, 7.8), (u, -15.7, 7.8), 0.42, color=GALV)
        for v in (8.2, 2.2, -3.6, -9.4, -15.3):
            s.bar((u, v, -0.6), (u, v, 7.6), 0.34, color=GALV)
    for k, (v, w) in enumerate(((7.1, 12.6), (-3.6, -3.6), (-14.2, -18.7))):
        y = UNITS[k][1]
        drop(s, (-164.9, v, TALL - 4.2), (-162.6, v, 12.1))
        run(s, (-162.8, v, 12.1), (-151.2, v, 12.1), 0.1)
        for u in (-158.2, -152.0):
            insulator(s, (u, v, 8.0), (u, v, 12.0), 0.2)
        drop(s, (-137.0, w, 15.6), (-151.2, v, 12.1), 0.0)
        post(s, -137.0, w, 15.6, 4.1, 0.4, 0.2)
        s.pipe([(-137.0, w, 15.5), (-137.0, y + 1.5, 11.9), (-131.6, y + 2.8, 11.8)], 0.07, sides=6, color=ALU, mat=PAINT)


def transformers(s):
    """Walls and buses round the four transformers, which themselves are drawn by src/world/Grid.ts."""
    for v in WALLS:
        s.box(-136.7, v - 0.2, -124.7, v + 0.2, 0, 8.1, color=WALL, mat=CONCRETE)
    # Low side to the switches, each phase its own way
    for k, way in enumerate((((-126.6, 21.1), (-117.2, 21.1), (-117.2, NORTH[2])), ((-126.6, 5.7), (-123.4, 5.7), (-123.4, NORTH[1])), ((-126.6, -9.9), (-117.2, -9.9), (-117.2, NORTH[0])))):
        q = NORTH[2 - k]
        s.pipe([(*p, 8.5) for p in way] + [(-111.2, q, 8.5)], 0.09, sides=7, color=ALU, mat=PAINT)
        riser(s, -111.8, q, 5.7, 8.5)
        switch(s, -113.4, q, 5.7, 0)
        post(s, -111.2, q, 8.4)
    for v in (21.1, -2.0, -9.9):
        post(s, -117.2, v, 8.4)
    # Buses on which the spare can take the place of any other: high side, low side and two thin ones
    for u, y, v0, v1, r in ((-121.9, 15.6, -35.4, 15.6, 0.11), (-119.2, 11.6, -35.4, 16.6, 0.1), (-122.8, 6.3, -35.4, 24.8, 0.07), (-120.7, 5.4, -35.4, 24.8, 0.07)):
        run(s, (u, v0, y), (u, v1, y), r)
        high = 4.0 if y > 15 else 1.5 if y > 8 else 0.6
        for v in (-34.6, -22.6, -6.6, 1.6, 14.6):
            post(s, u, v, y, high, 0.3 if y > 8 else 0.16, 0.18 if y > 15 else 0.12)
    run(s, (-137.0, -34.7, 15.6), (-121.9, -34.7, 15.6), 0.1)
    post(s, -137.0, -34.7, 15.6, 4.1, 0.4, 0.2)
    s.pipe([(-137.0, -34.7, 15.5), (-137.0, -27.6, 11.9), (-131.6, -26.1, 11.8)], 0.07, sides=6, color=ALU, mat=PAINT)
    s.pipe([(-126.6, -25.4, 8.5), (-119.2, -25.4, 8.5), (-119.2, -25.4, 11.6)], 0.09, sides=7, color=ALU, mat=PAINT)


def build(s):
    """Adds the yard to the plant, and notes for grid.py where on its beams the lines end."""
    lines_end(s)
    transformers(s)
    # Main buses on posts, and the instruments in their middle
    for u, v0, v1 in BUSES:
        run(s, (u, v0 - 0.4, LOW), (u, v1 + 0.4, LOW), 0.1)
        for v in np.linspace(v0, v1, 9):
            post(s, u, v, LOW)
        s.bar((u - 0.7, -8.4, -0.6), (u - 0.7, -8.4, 2.6), 0.5, color=TANK)
        insulator(s, (u - 0.7, -8.4, 2.6), (u - 0.7, -8.4, LOW - 0.1), 0.22)
        s.bar((u, 17.6, -0.6), (u, 17.6, 1.4), 0.3, color=GALV)
        s.bar((u, 17.6, 1.4), (u, 17.6, 2.8), 0.6, color=TANK)
    # What crosses them: tied to one bus for each phase, with a switch at the end
    for row, west, east in ((NORTH, -99.7, -78.2), (MIDDLE, None, -78.2), (SOUTH, -99.7, None)):
        for (u, _, _), v in zip(BUSES, row):
            a, b = west if west is not None else u, east if east is not None else u
            run(s, (a, v, HIGH), (b, v, HIGH))
            riser(s, u, v, LOW, HIGH)
            if west is not None:
                switch(s, -97.5, v, SWITCH, 0)
                riser(s, -95.9, v, SWITCH, HIGH)
                post(s, -99.6, v, HIGH)
            if east is not None:
                switch(s, -80.6, v, SWITCH, 0)
                riser(s, -82.2, v, SWITCH, HIGH)
                post(s, -78.3, v, HIGH)
            if west is not None and east is not None:
                post(s, -91.3, v, HIGH)
    for u, row, ends in ((-105.4, NORTH, ((-99.3, SWITCH), (-111.6, 5.7))), (-72.9, NORTH, ((-78.8, SWITCH),)), (-72.9, MIDDLE, ((-78.8, SWITCH),)), (-106.1, SOUTH, ((-99.3, SWITCH), (-112.6, 7.3)))):
        v = row[1]
        breaker(s, u, v, 0)
        for k, q in enumerate(row):
            for e, y in ends:
                t = 1 if e > u else -1
                drop(s, (e, q, y), (u + t * 1.75, v + (k - 1) * 1.9, 4.9), 0.0)
    # Over from the transformers of the plant: beams in the yard, and the first turbine comes in at the north end
    over = [((-66.7, 15.9), (-66.7, 5.3)), ((-66.7, -29.1), (-66.7, -40.5)), ((-84.5, 31.8), (-93.9, 35.3))]
    for a, b in over:
        gantry(s, a, b, OVER, r=0.27, peak=4.7)
    for (a, b), row in zip(over[:2], (NORTH, MIDDLE)):
        for t, w in zip((-1, 0, 1), row):
            drop(s, (-66.7, (a[1] + b[1]) / 2 + 4.9 * t, OVER - 2.4), (-71.15, row[1] + 1.9 * t, 4.95))
    breaker(s, -88.8, 27.6, 1)
    for t, (u, _, v) in zip((-1, 0, 1), BUSES):
        drop(s, (u, v + 0.4, LOW), (-88.8 + t * 1.9, 25.85, 4.9), 0.0)
        m = np.add(over[2][0], over[2][1]) / 2 + np.array([0.937, -0.349]) * 4.9 * t
        drop(s, (*m, OVER - 2.4), (-88.8 + t * 1.9, 29.35, 4.95))
    # Two small cabins, and the covers over the cable trenches
    s.box(-107.2, -17.2, -104.2, -12.8, 0.2, 2.7, color=(214, 214, 206), mat=CORRUGATED)
    s.box(-79.4, -15.9, -76.6, -9.6, 0.2, 3.0, color=(216, 200, 164), mat=CORRUGATED)
    for u0, v0, u1, v1 in ((-82.95, -49.3, -82.25, 29.8), (-116.0, 0.25, -82.95, 0.95), (-82.25, 18.55, -57.2, 19.25), (-82.25, -5.75, -67.9, -5.05)):
        s.box(u0, v0, u1, v1, -0.3, 0.14, color=COVER, mat=CONCRETE)
    # For grid.py: places on the map of the two line ends, where they really are, and the height of the beam; then the
    # spans from the plant to the yard, each end with its beam
    at = lambda u, v, y: [round(float(x), 2) for x in (s.east + u, s.north + v, s.level + y)]
    ends = [[-166.1, -5.2, *at(-164.9, -3.6, TALL - 0.4)], [-129.1, -56.3, *at(-117.9, -54.1, TALL - 0.4)]]
    ends = [[round(s.east + u, 1), round(s.north + v, 1), *q] for u, v, *q in ends]
    links = []
    for train, (a, b) in zip((-2.1, -56.6, 52.4), over):
        row = []
        for c, d in (over_plant(train), (np.array(a), np.array(b))):
            row += [*at(*((c + d) / 2), OVER - 0.3), *np.round((d - c) / np.linalg.norm(d - c), 4).tolist()]
        links.append(row)
    return dict(ends=ends, links=links, units=[at(u, v, 0)[:2] for u, v in UNITS], yard=at(-114.9, -15.0, 0)[:2])
