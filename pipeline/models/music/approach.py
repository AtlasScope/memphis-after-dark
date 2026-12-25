"""The west approach to the Brooks building: lion steps at Morrie Moss Lane, garden path, double stair, terrace, park drive, door steps.

The plan is traced from the aerial photograph of June 2025 and agrees with a photograph taken from the lane. The ground model
smooths the stairs away, so the levels between them come from it and the single steps are reconstructed. The drive is drawn
here because the street data leaves unnamed service roads out beyond downtown.
"""
from .kit import *  # noqa: F403
from .sculpture import conifer, lilyturf, lion

AXIS = -6.2  # north of the frame's middle: the line that door, stairs and lions share
LANE, PATH, GATE, TERRACE = 29.12, 30.47, 31.42, 32.62  # scene heights from the lane up
WORN = dict(color=(122, 108, 90), mat=CONCRETE)
CAST = dict(color=(146, 134, 114), mat=MATTE)
PALE = dict(color=(168, 160, 144), mat=CONCRETE)
IRON_ = dict(color=(24, 24, 25), mat=PAINT)
DRIVE = [(5923.6, -6.5), (5921.8, -11.0), (5919.0, -17.0), (5914.7, -25.5), (5911.0, -33.0), (5907.6, -40.8), (5904.6, -48.0), (5902.2, -55.5), (5900.7, -62.0), (5900.1, -68.0), (5900.6, -75.5), (5902.6, -83.5),
         (5906.0, -91.0), (5910.0, -98.5), (5912.0, -105.0), (5912.1, -110.0), (5911.6, -115.0), (5909.8, -120.0), (5906.9, -125.0), (5894.8, -142.1), (5891.9, -145.8), (5888.6, -148.2), (5885.0, -149.8), (5880.6, -150.5)]
NORTH_EDGE = [(5888.9, -27.9), (5890.6, -28.6), (5892.0, -28.3), (5893.3, -27.9), (5894.7, -28.4), (5896.2, -29.8), (5896.9, -31.2), (5897.5, -32.5)]
SOUTH_EDGE = [(5895.9, -35.8), (5894.3, -36.2), (5893.3, -37.2), (5892.2, -37.2), (5891.2, -36.6), (5890.6, -35.3), (5889.8, -33.8), (5888.8, -32.5)]


def approach(S, B, Y, ground, stamp):
    """ground: scene heights of plan points; stamp: a baluster 0.56 m high."""
    b, d = S.main, S.fine
    C = lambda u, v: B(u, AXIS + v)
    R = lambda u0, u1, a, c: B.rect(u0, AXIS + min(a, c), u1, AXIS + max(a, c))
    o, east = np.array(B(0, 0)), np.subtract(B(1, 0), B(0, 0))
    U = lambda q: (np.asarray(q, float) - o) @ east
    level = lambda p: float(ground([p])[0])

    def post(u, v, y, tall=1.0, wide=0.44, cap=0.56):
        prism(b, R(u - wide / 2, u + wide / 2, v - wide / 2, v + wide / 2), y - 0.9, y + tall, **CAST)
        prism(b, R(u - cap / 2, u + cap / 2, v - cap / 2, v + cap / 2), y + tall, y + tall + 0.1, bottom=True, **CAST)

    def parapet(p, q, y0, y1, tall=0.92):
        """Stone rail on balusters from (u, v) to (u, v), level or down a stair, seen from both sides."""
        p, q = C(*p), C(*q)
        a, c = np.array(up(p, y0)), np.array(up(q, y1))
        b.beam(a + UP * (tall - 0.09), c + UP * (tall - 0.09), 0.34, 0.18, **CAST)
        b.beam(a + UP * 0.08, c + UP * 0.08, 0.30, 0.16, **CAST)
        run = np.array([q[0] - p[0], 0, p[1] - q[1]])
        n = max(1, int(round(np.linalg.norm(run) / 0.3)))
        right = run / np.linalg.norm(run)
        stamp.put(d, a + (c - a) * ((np.arange(n) + 0.5) / n)[:, None] + UP * 0.16, right, np.cross(right, UP), (tall - 0.34) / 0.56, color=CAST["color"])

    # Nine steps at the lane; cheeks sweep out from them to the blocks on which the lions sit, each with a paw on its shield.
    for k in range(9):
        w = 2.2 + (0.62, 0.36, 0.14, 0, 0, 0, 0, 0, 0)[k]
        prism(b, R(-80.9 + 0.39 * k, -77.3, -w, w), LANE - 0.6, LANE + (PATH - LANE) * (k + 1) / 9, **WORN)
    for s in (-1, 1):
        sweep = smooth([C(-77.2, s * 2.4), C(-78.3, s * 2.42), C(-79.2, s * 2.56), C(-79.7, s * 2.9), C(-79.8, s * 3.2)], 0.25)
        ribbon(b, sweep, 0.36, lambda q: np.interp(U(q), (-79.6, -79.0, -77.3), (LANE + 0.6, LANE + 0.7, PATH + 0.3)) - 1.6, 0.0, 1.6, 0.4, **WORN)
        prism(b, R(-77.4, -77.0, s * 2.2, s * 2.6), PATH - 0.6, PATH + 0.32, **WORN)
        prism(b, R(-80.45, -79.4, s * 3.5 - 0.53, s * 3.5 + 0.53), LANE - 0.6, LANE + 0.7, **WORN)
        lion(d, C(-79.95, s * 3.5), LANE + 0.7, 156.0, 1.35, shield=-s, color=(112, 104, 92), mat=MATTE)
    # The path widens round a bed of lilyturf between mounds of evergreens.
    rise = lambda q: np.interp(U(q), (-77.4, -64.6), (PATH, GATE))
    path = shapely.Polygon([C(-77.5, 2.2), *S.local(NORTH_EDGE), C(-64.6, 1.6), C(-64.6, -1.6), *S.local(SOUTH_EDGE), C(-77.5, -2.2)]).buffer(0)
    carpet(b, path, S.origin, 0.0, 6.0, height=rise, rim=True, color=(158, 142, 122), mat=CONCRETE)
    c = C(-70.0, 0)
    y = float(rise([c])[0])
    turned(b, c, [(1.5, y - 0.2), (1.5, y + 0.16), (1.3, y + 0.16), (1.3, y + 0.1)], 24, **WORN)
    turned(b, c, [(1.3, y + 0.1), (0.0, y + 0.2)], 24, color=(52, 42, 32), mat=PLANTING)
    lilyturf(d, shapely.Point(c).buffer(1.3), y + 0.12, 5, 24, 0.5, (58, 80, 40))
    for k, (u, v, r, h) in enumerate(((-74.4, 4.4, 1.7, 1.6), (-74.2, -4.2, 1.7, 1.6), (-66.6, 3.9, 1.3, 1.5), (-66.5, -3.9, 1.3, 1.5), (-66.4, -7.9, 1.4, 1.3), (-59.0, 8.3, 1.5, 1.3), (-58.6, -8.3, 1.5, 1.3))):
        p = C(u, v)
        shrub(d, p, level(p) - 0.05, r, h, 70 + k, (50, 70, 38), 150, 1.35, (13, 7))
    # Two flights climb outwards from the gate to landings, two come back inwards to the bay in the middle.
    mid, foot = (GATE + TERRACE) / 2, GATE - 1.0
    prism(b, R(-64.75, -62.6, -1.5, 1.5), foot, GATE, **WORN)
    for s in (-1, 1):
        for k in range(5):
            prism(b, R(-64.75, -62.6, s * (1.5 + 0.46 * k), s * 6.35), foot, GATE + (mid - GATE) * (k + 1) / 5, **WORN)
            prism(b, R(-62.6, -60.4, 0, s * (3.8 - 0.46 * k)), foot, mid + (TERRACE - mid) * (k + 1) / 5, **WORN)
        prism(b, R(-62.6, -60.4, s * 3.8, s * 6.35), foot, mid, **WORN)
        prism(b, R(-60.5, -60.1, s * 1.5, s * 6.35), foot, TERRACE, **WORN)
        post(-62.6, s * 1.75, TERRACE)
        post(-62.6, s * 4.0, mid, 0.96, 0.36, 0.46)
        post(-64.6, s * 1.6, GATE, 0.95, 0.5, 0.72)
        post(-64.6, s * 6.2, mid)
        post(-60.3, s * 6.2, TERRACE)
        post(-60.3, s * 1.6, TERRACE)
        parapet((-62.6, s * 1.97), (-62.6, s * 3.82), TERRACE - 0.12, mid)
        parapet((-64.6, s * 5.98), (-64.6, s * 3.8), mid, mid)
        parapet((-64.6, s * 3.8), (-64.6, s * 1.85), mid, GATE + 0.08)
        parapet((-64.38, s * 6.2), (-60.52, s * 6.2), mid, mid)
        parapet((-60.3, s * 5.98), (-60.3, s * 1.82), TERRACE, TERRACE)
    parapet((-62.6, 1.53), (-62.6, -1.53), TERRACE, TERRACE)
    # Terrace on the drive, with a pot in its middle and a broad urn on the grass to either side.
    carpet(b, R(-60.4, -56.6, -6.35, 6.35), S.origin, 0.0, 6.0, height=lambda q: np.maximum(ground(q) + 0.05, TERRACE), rim=True, **(PALE | dict(color=(178, 172, 158))))
    c = C(-58.7, 0)
    y = max(level(c) + 0.05, TERRACE)
    turned(b, c, [(0.44, y - 0.1), (0.56, y + 0.42), (0.48, y + 0.42), (0.46, y + 0.36), (0.0, y + 0.38)], 18, **CAST)
    shrub(d, c, y + 0.36, 0.42, 0.55, 81, (52, 72, 40), 60, 0.8)
    for s in (-1, 1):
        p = C(-57.8, s * 10.15)
        y = level(p)
        prism(b, R(-58.2, -57.4, s * 10.15 - 0.4, s * 10.15 + 0.4), y - 0.3, y + 0.14, **PALE)
        urn(b, p, y + 0.14, 1.15, 18, color=(194, 184, 164), mat=MATTE)
    line = smooth(S.local(DRIVE), 2.4)
    carpet(b, shapely.LineString(line).buffer(2.7, cap_style="flat"), S.origin, 0.06, 5.0, color=(68, 66, 64), mat=CONCRETE, grain=0.31)
    for side in (-1, 1):
        ribbon(b, offset(line, side * 2.85), 0.36, ground, 0.05, 0.09, 3.0, **PALE)
    # Steps with black handrails to the walk before the door.
    low, high = level(C(-51.6, 0)) + 0.06, Y - 0.12
    slope = lambda u: np.interp(u, (-51.2, -48.6), (low, high))
    for k in range(6):
        prism(b, R(-51.1 + 0.46 * k, -47.6, -1.62, 1.62), low - 0.5, low + (high - low) * (k + 1) / 6, **PALE)
    for s in (-1, 1):
        ribbon(b, [C(-51.3, s * 1.8), C(-47.6, s * 1.8)], 0.34, lambda q: slope(U(q)) - 1.0, 0.0, 1.17, 0.45, **PALE)
        prism(b, R(-51.42, -51.2, s * 1.63, s * 1.97), low - 0.5, low + 0.16, **PALE)
        p = C(-48.4, s * 6.0)
        conifer(d, p, level(p) - 0.05, 1.9, 0.62, 90 + s, (46, 64, 36))
        bed = shapely.Polygon(R(-48.25, -47.8, s * 2.1, s * 5.3))
        lilyturf(d, bed, lambda q: ground(q) + 0.05, 95 + s, 20, 0.26, (56, 76, 42))
    for v in (-1.52, 0.0, 1.52):
        at = lambda u, h: np.array(up(C(u, v), float(slope(u)) + 0.08 + h))
        d.tube([at(-51.45, 0.88), at(-51.05, 0.88), at(-48.55, 0.88), at(-48.05, 0.88)], 0.027, sides=6, **IRON_)
        for u in (-51.05, -49.8, -48.55):
            d.tube([at(u, -0.2), at(u, 0.88)], 0.022, sides=5, **IRON_)
    carpet(b, R(-47.8, -39.7, -6.35, 6.9), S.origin, 0.0, 6.0, height=lambda q: np.maximum(ground(q) + 0.06, high), rim=True, color=(156, 144, 124), mat=CONCRETE)
    S.keep(B.rect(-80.6, AXIS - 17.0, -39.8, AXIS + 17.0))  # mown lawns under the trees on both sides
    S.place("brooks-steps", "Lion steps, Overton Park", "The old way in from the west: nine steps between two seated lions, a garden path and a double stair lead up to the marble house of 1916.",
            B.rect(-80.9, AXIS - 6.4, -56.6, AXIS + 6.4), LANE - 0.5, TERRACE + 1.2, clear=False)
