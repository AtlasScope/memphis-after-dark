"""Melbourne's type W2 of the 1920s as it runs in Memphis: a long body whose skirt and window sills drop in the middle, five
windows on either side of that, a front of three facets and narrow doors in the slanted corners.

The shape was measured in a photograph of number 455 on Main Street (2023): a camera fitted to 32 corners of the body and
to the four rails of the street, whose gauge gives the scale. That makes the car 14.40 m long over the bumpers; 14.59 m
is published, so everything was stretched by 1.3 percent. The floor is level all through, as the cars were rebuilt.

The front end is at -z. Seen from outside, both flanks look alike: the car can be turned round without a difference. Places
along a flank are therefore counted in metres `u` from its left-hand corner post.
"""

import numpy as np
import shapely

from kit import BOARDS, BODY, CEILING, CLOTH, DARK, DOOR, FRAME, INNER, INSIDE, IRON, LETTER, POST, ROLLSIGN, ROOF, SEAT, SKIN, TREAD, TRUCK, Stock, freight_truck, lamp
from mesh_format import LAMP, MATTE, METAL, PAINT, RUBBER, WOOD
from trolleys import BRASS, FOLDED, IN, WARM, card, moving, pane, plate, seat, straps

poly = shapely.Polygon

HALF, ENDS = 1.33, 6.335  # outside of the flanks, corner posts
NOSE = 7.135
PLAN = [(HALF, ENDS), (0.80, 6.79), (0.313, NOSE), (-0.313, NOSE), (-0.80, 6.79), (-HALF, ENDS)]  # an end from right to left
FLOOR, LOW, DEEP = 0.92, 0.80, 0.485  # floor; lower edge of the skirt at the ends and in the middle
BELT, SILL, HEAD, BAND, EDGE = 1.875, 1.97, 2.755, 2.91, 2.97  # top of the coloured panels, glass, band of colour above it, gutter
BELT2, SILL2 = 1.715, 1.80  # in the middle
BARS = (2.14, 2.53)  # what divides the middle windows
CROWN, HOOD = 3.60, 3.23  # roof in the middle, and over the destination
DASH, GLASS = 0.99, 2.04  # panel and panes of the front
M1, M2 = 3.86, 8.81  # where the skirt drops and rises again
FIVES = [(0.10 + 0.755 * k, 0.755 + 0.755 * k) for k in range(5)] + [(8.90 + 0.755 * k, 9.555 + 0.755 * k) for k in range(5)]
PAIRS = [(3.94, 4.66), (4.76, 5.55), (7.03, 7.75), (7.85, 8.66)]
GATE = (5.66, 6.60)  # the double door
LONG = 2 * ENDS
TRUCKS, BASE, WHEEL = 3.88, 0.805, 0.345
DOME = 5.45  # where the roof begins to bend down
WIRE = 5.75
ROWS = [2.875 + 0.71 * k for k in range(5)]  # seats behind the middle; before it the same the other way round
LINE = dict(part=LETTER, mat=PAINT)
LIGHT = dict(part=POST, mat=PAINT)


def at(s, u):
    """Place along the car of a point on one flank, u metres from its left-hand corner as one looks at it."""
    return -ENDS + u if s < 0 else ENDS - u


def wall(m, s, u0, u1, y0, y1, **kw):
    plate(m, s, HALF, *sorted((at(s, u0), at(s, u1))), y0, y1, **kw)


def flank_box(m, s, u0, u1, y0, y1, out, deep, **kw):
    """A box on a flank whose outer face stands `out` metres before it."""
    m.box((s * (HALF + out - deep / 2), (y0 + y1) / 2, at(s, (u0 + u1) / 2)), (deep, y1 - y0, u1 - u0), **kw)


def stroke(m, s, points, wide=0.013):
    """A painted line along a flank through points (u, y)."""
    x = s * (HALF + 0.006)
    for (u0, y0), (u1, y1) in zip(points, points[1:]):
        a, b, c, d = min(u0, u1) - wide / 2, max(u0, u1) + wide / 2, min(y0, y1) - wide / 2, max(y0, y1) + wide / 2
        v = [(x, c, at(s, a)), (x, c, at(s, b)), (x, d, at(s, b)), (x, d, at(s, a))]
        m.flat(v, [(0, 1, 2, 3)], **LINE)


def frame(m, s, u0, u1, y0, y1):
    """A panel's painted frame."""
    stroke(m, s, [(u0, y0), (u1, y0), (u1, y1), (u0, y1), (u0, y0)])


def facet(m, e, k, y0, y1, u0=0.0, u1=1.0, off=0.0, lined=False, only=False, **kw):
    """A piece of one of the five facets of an end, `off` metres before it. Returns its corners and which way it looks."""
    a, b = (np.array([x, 0, e * z]) for x, z in (PLAN[k], PLAN[k + 1]))
    d = b - a
    n = np.array([-d[2], 0, d[0]]) / np.linalg.norm(d)
    n = n if n[2] * e > 0 else -n
    v = np.array([a + d * u + (0, y, 0) + n * off for u, y in ((u0, y0), (u1, y0), (u1, y1), (u0, y1))])
    if np.cross(v[1] - v[0], v[2] - v[0]) @ n < 0:
        v = v[::-1]
    if not only:
        m.flat(v, [(0, 1, 2, 3)], **kw)
        if lined and m.lod == 0:
            m.flat(v[::-1] - n * 0.04, [(0, 1, 2, 3)], part=INNER | INSIDE, **IN)
    return v, n


def sash(m, s, u0, u1, y0, y1, bars):
    """One window: light posts and bars outside, a varnished frame round the glass."""
    z0, z1 = sorted((at(s, u0), at(s, u1)))
    if m.lod == 0:
        for a, b, c, d in ((z0, z1, y0, y0 + 0.03), (z0, z1, y1 - 0.03, y1), (z0, z0 + 0.03, y0, y1), (z1 - 0.03, z1, y0, y1)):
            m.box((s * (HALF - 0.038), (c + d) / 2, (a + b) / 2), (0.03, d - c, b - a), part=INNER, mat=PAINT)
        for y in bars:
            m.box((s * (HALF - 0.020), y, (z0 + z1) / 2), (0.04, 0.045, z1 - z0), **LIGHT)
        m.box((s * (HALF + 0.004), y0 - 0.012, (z0 + z1) / 2), (0.05, 0.024, z1 - z0 + 0.03), **LIGHT)
    x = s * (HALF - 0.034)
    pane(m, [(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)], (s, 0, 0))


def leaf(m, corner, hinge, stand, panels, glassy):
    """A door leaf as a flat board with panels and panes. corner(u, y, off): a place on it, u from 0 to 1. For the rest see
    moving() in trolleys.py."""
    d = Stock("leaf", m.lod)

    def put(u0, u1, y0, y1):
        v = np.array([corner(u, y, 0.0) for u, y in ((u0, y0), (u1, y0), (u1, y1), (u0, y1))])
        out = corner(0.5, 1.0, 1.0) - corner(0.5, 1.0, 0.0)
        v = v if np.cross(v[1] - v[0], v[2] - v[0]) @ out > 0 else v[::-1]
        d.flat(v, [(0, 1, 2, 3)], part=DOOR, mat=PAINT)
        if m.lod == 0:
            d.flat(v[::-1] - out * 0.034, [(0, 1, 2, 3)], part=DOOR, mat=PAINT)

    for u0, u1, y0, y1 in panels:
        put(u0, u1, y0, y1)
    moving(m, d, hinge, stand)
    for u0, u1, y0, y1 in glassy:
        v = np.array([corner(u, y, -0.016) for u, y in ((u0, y0), (u1, y0), (u1, y1), (u0, y1))])
        out = corner(0.5, 1.0, 1.0) - corner(0.5, 1.0, 0.0)
        v = v if np.cross(v[1] - v[0], v[2] - v[0]) @ out > 0 else v[::-1]
        if m.lod == 0:
            m.folds.append((v, hinge, stand))
        else:
            pane(m, v, out)


def sign(m, middle, along, up, out, wide, high, prog=0):
    """The dark pane of a destination. prog 1: only on the cars as they were until 2014, 2: only since 2018."""
    c, r, u, n = (np.asarray(v, float) for v in (middle, along, up, out))
    v = np.array([c - r * wide / 2 - u * high / 2, c + r * wide / 2 - u * high / 2, c + r * wide / 2 + u * high / 2, c - r * wide / 2 + u * high / 2])
    h = high / 2
    m.add(v, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(8 - wide / 2, 8 - h), (8 + wide / 2, 8 - h), (8 + wide / 2, 8 + h), (8 - wide / 2, 8 + h)], color=(18, 18, 18), mat=ROLLSIGN, light=0.06, prog=prog)
    m.g[-1][:, 3] = round(wide * 20)  # how much room the words have


def flank(m, s):
    """One side of the body with its windows, the double door in the middle and everything painted on it."""
    skirt = BODY | SKIN
    for a, b, low, belt, sill in ((0.0, M1, LOW, BELT, SILL), (M1, GATE[0], DEEP, BELT2, SILL2), (GATE[1], M2, DEEP, BELT2, SILL2), (M2, LONG, LOW, BELT, SILL)):
        wall(m, s, a, b, low, belt, out=skirt)
        wall(m, s, a, b, belt, sill, out=POST | SKIN)
        # Posts fill what the windows leave free.
        holes = [w for w in FIVES + PAIRS if a - 0.01 < w[0] < b]
        edges = [a, *[x for w in holes for x in w], b]
        for p, q in zip(edges[::2], edges[1::2]):
            wall(m, s, p, q, sill, HEAD, out=POST | SKIN)
    wall(m, s, *GATE, DEEP, FLOOR - 0.03, out=skirt)
    wall(m, s, 0.0, LONG, HEAD, BAND, out=skirt)
    for u, w in ((M1, -0.24), (M2, 0.24)):  # the skirt drops aslant
        v = np.array([(s * HALF, y, at(s, x)) for x, y in ((u + w, LOW), (u, LOW), (u, DEEP))])
        m.flat(v if np.cross(v[1] - v[0], v[2] - v[0])[0] * s > 0 else v[::-1], [(0, 1, 2)], part=BODY, mat=PAINT)
    for a, b in FIVES:
        sash(m, s, a, b, SILL, HEAD, ((SILL + HEAD) / 2,))
    for a, b in PAIRS:
        sash(m, s, a, b, SILL2, HEAD, BARS)
    # Two leaves, each with a tall narrow pane above and below a light board. They fold towards their posts.
    a, b = GATE
    for u0, u1, hinge in ((a + 0.03, (a + b) / 2, a), ((a + b) / 2, b - 0.03, b)):
        corner = lambda u, y, off, u0=u0, u1=u1: np.array([s * (HALF - 0.035 + off), y, at(s, u0 + (u1 - u0) * u)])
        y0, y1, y2, y3, y4, y5 = FLOOR, 1.10, 1.86, 2.04, 2.66, HEAD - 0.02
        leaf(m, corner, at(s, hinge), FOLDED, [(0, 1, y0, y1), (0, 1, y2, y3), (0, 1, y4, y5), (0, 0.24, y1, y2), (0.76, 1, y1, y2), (0, 0.24, y3, y4), (0.76, 1, y3, y4)], [(0.24, 0.76, y1, y2), (0.24, 0.76, y3, y4)])
    # Gutter along the edge of the roof.
    flank_box(m, s, 0.0, LONG, BAND, EDGE, 0.045, 0.06, **LIGHT)
    if m.lod:
        return
    # Thin lines: round the panels, two along the skirt that follow its drop, two on the band above the windows.
    frame(m, s, 3.95, 5.54, 0.89, 1.645)
    frame(m, s, 7.05, 8.67, 0.89, 1.645)
    frame(m, s, 8.93, LONG - 0.07, 1.075, BELT - 0.05)
    stroke(m, s, [(0.07, 0.995), (3.91, 0.995), (3.91, 0.775), (GATE[0] - 0.02, 0.775)])
    stroke(m, s, [(GATE[1] + 0.02, 0.775), (8.76, 0.775), (8.76, 0.995), (LONG - 0.07, 0.995), (LONG - 0.07, 0.835), (8.86, 0.835), (8.86, 0.52), (3.81, 0.52), (3.81, 0.835), (0.07, 0.835), (0.07, 0.995)])
    for y in (HEAD + 0.030, BAND - 0.022):
        stroke(m, s, [(0.02, y), (LONG - 0.02, y)], 0.010)
    # Sill of the door, brass rails on both sides of it, and below it the folded ramp.
    flank_box(m, s, GATE[0] - 0.04, 6.98, FLOOR - 0.045, FLOOR - 0.005, 0.035, 0.10, color=(150, 150, 146), mat=TREAD)
    for u in (GATE[0] - 0.05, 6.74):
        x = s * (HALF + 0.055)
        m.rod([(s * HALF, 2.40, at(s, u)), (x, 2.40, at(s, u)), (x, 1.40, at(s, u)), (s * HALF, 1.40, at(s, u))], 0.019, slot=0, color=BRASS, mat=METAL)
        for y in (2.40, 1.40):
            m.box((s * (HALF + 0.025), y, at(s, u)), (0.05, 0.09, 0.07), color=BRASS, mat=METAL)
    flank_box(m, s, 5.72, 6.80, 0.50, 0.70, 0.10, 0.20, color=(54, 54, 52), mat=METAL)
    for k in range(5):
        flank_box(m, s, 5.80 + 0.2 * k, 5.90 + 0.2 * k, 0.52, 0.68, 0.112, 0.03, color=(72, 72, 70), mat=METAL)
    # The line's name stands in the pane beside the door; until 2014 a board on the roof told it.
    sign(m, (s * (HALF - 0.012), 2.64, at(s, 5.15)), (0, 0, -s), (0, 1, 0), (s, 0, 0), 0.62, 0.16, 2)
    lean = np.array([s * 0.80, 0.60, 0.0])
    along, up = np.array([0, 0, -s]), np.array([-s * 0.60, 0.80, 0.0])
    c = np.array([s * 1.27, 3.27, at(s, 6.05)])
    sign(m, c, along, up, lean, 1.30, 0.17, 1)
    for a, b, w, h in ((up, 0.085, 1.30, 0.06), (-up, 0.085, 1.30, 0.06)):
        q = c + a * b - lean * h / 2
        v = np.array([q - along * w / 2 - lean * h / 2, q + along * w / 2 - lean * h / 2, q + along * w / 2 + lean * h / 2, q - along * w / 2 + lean * h / 2])
        n = a if np.cross(v[1] - v[0], v[2] - v[0]) @ a > 0 else -a
        m.add(v if n is a else v[::-1], np.tile(a, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(1, 1)] * 4, color=(18, 18, 18), mat=ROLLSIGN, prog=1)
        m.g[-1][:, 3] = 1


def end(m, e):
    """One end: panel, panes and sign on three facets, a narrow door in each slanted corner, lamps, bumper, lifeguard."""
    skin = dict(part=BODY | SKIN, mat=PAINT, lined=True)
    light = dict(part=POST | SKIN, mat=PAINT)
    for k in range(5):
        facet(m, e, k, HEAD, BAND, **skin)
        long = np.hypot(PLAN[k][0] - PLAN[k + 1][0], PLAN[k][1] - PLAN[k + 1][1])
        if k in (1, 2, 3):
            facet(m, e, k, DASH, BELT, **skin)
            facet(m, e, k, BELT, GLASS, lined=True, **light)
            g = 0.050 / long
            for a, b in ((0, g), (1 - g, 1)):
                facet(m, e, k, GLASS, HEAD, a, b, lined=True, **light)
            v, n = facet(m, e, k, GLASS, HEAD, g, 1 - g, -0.02, only=True)
            pane(m, v, n, 6)
            if m.lod == 0:
                for y in (GLASS + 0.012, HEAD - 0.012):
                    facet(m, e, k, y - 0.014, y + 0.014, g, 1 - g, 0.004, **LIGHT)
                w = 0.007 / long
                a, b = (0.085 / long if k == 1 else 0.0), (1 - 0.085 / long if k == 3 else 1.0)
                for y in (DASH + 0.055, BELT - 0.055):
                    facet(m, e, k, y - 0.007, y + 0.007, a, b, 0.006, **LINE)
                if k != 2:
                    q = a if k == 1 else b
                    facet(m, e, k, DASH + 0.055, BELT - 0.055, q - w, q + w, 0.006, **LINE)
        else:
            # The door: two raised panels below, a pane above. It folds inwards, across the corner.
            for a, b in ((0, 0.075), (0.925, 1)):
                facet(m, e, k, FLOOR, HEAD, a, b, lined=True, **light)
            a, b = (np.array([x, 0, e * z]) for x, z in (PLAN[k], PLAN[k + 1]))
            n = facet(m, e, k, 1, 2, only=True)[1]
            corner = lambda u, y, off, a=a, b=b, n=n: a + (b - a) * (0.075 + 0.85 * u) + (0, y, 0) + n * (off - 0.03)
            boards = [(0, 1, FLOOR, 1.90), (0, 1, 2.68, HEAD), (0, 0.14, 1.90, 2.68), (0.86, 1, 1.90, 2.68)]
            leaf(m, corner, e * (ENDS + 0.02), 0.0, boards, [(0.14, 0.86, 1.90, 2.68)])
        if m.lod == 0:
            for y in (HEAD + 0.030, BAND - 0.022):
                facet(m, e, k, y - 0.005, y + 0.005, off=0.006, **LINE)
        facet(m, e, k, BAND, EDGE, off=0.045, **LIGHT)
        v, n = facet(m, e, k, EDGE, EDGE + 0.1, only=True)
        q = np.array([v[np.argsort(v[:, 1])[0]], v[np.argsort(v[:, 1])[1]]])
        lid = np.concatenate([q, q[::-1] + n * 0.045])
        if np.cross(lid[1] - lid[0], lid[2] - lid[0])[1] < 0:
            lid = lid[::-1]
        m.flat(lid, [(0, 1, 2, 3)], **LIGHT)
    # Headlight in its ring, red lamps on stubs to both sides of it.
    z = e * NOSE
    lamp(m, (0, 1.41, z + e * 0.15), 0.105, e, (255, 240, 212), 5.0)
    m.lamps.append(["head", 0, 1.41, z + e * 0.20, e])
    for x in (-0.61, 0.61):
        q = e * 6.925
        lamp(m, (x, 1.37, q + e * 0.19), 0.060, e, (255, 40, 30), 0.0, 1)
        m.lamps.append(["marker", x, 1.37, q + e * 0.22, e])
        if m.lod == 0:
            m.cylinder((x, 1.37, q - e * 0.06), (x, 1.37, q + e * 0.185), 0.078, 14, True, part=BODY, mat=PAINT)
    if m.lod == 0:
        m.cylinder((0, 1.41, z - e * 0.02), (0, 1.41, z + e * 0.145), 0.145, 18, True, part=BODY, mat=PAINT)
    # The destination in its box over the middle pane, and the coloured wings that lead from it down to the gutter.
    if m.lod < 2:
        f = e * (NOSE + 0.055)
        y0, y1 = EDGE - 0.03, HOOD + 0.012
        m.box((0, (y0 + y1) / 2, f - e * 0.16), (1.30, y1 - y0, 0.32), **LIGHT)
        sign(m, (0, (y0 + y1) / 2 - 0.008, f + e * 0.004), (e, 0, 0), (0, 1, 0), (0, 0, e), 1.17, 0.205)
        for x in (-1, 1):
            foot = [(0.655, 7.08), (0.80, 6.835), (0.93, 6.725), (1.05, 6.625)]
            tops = [3.19, 3.085, 3.01, 2.975]
            for (p, a), (q, b) in zip(zip(foot, tops), zip(foot[1:], tops[1:])):
                v = np.array([(x * p[0], EDGE - 0.02, e * p[1]), (x * q[0], EDGE - 0.02, e * q[1]), (x * q[0], b, e * q[1]), (x * p[0], a, e * p[1])])
                n = np.cross(v[1] - v[0], v[2] - v[0])
                m.flat(v if n[2] * e > 0 else v[::-1], [(0, 1, 2, 3)], part=BODY, mat=PAINT)
    # Bumper of black channel iron round the front, with ribs in the middle and a light tread on top.
    outer = [(1.33, 6.38), (0.86, 6.93), (0.36, NOSE + 0.16), (-0.36, NOSE + 0.16), (-0.86, 6.93), (-1.33, 6.38)]
    inner = [(-1.20, 6.30), (-0.76, 6.70), (-0.30, NOSE - 0.04), (0.30, NOSE - 0.04), (0.76, 6.70), (1.20, 6.30)]
    ring = shapely.affinity.scale(poly(outer + inner), 1, e, origin=(0, 0))
    m.slab(ring, 0.70, 0.90, axis="y", color=(62, 61, 57), mat=METAL)
    if m.lod == 0:
        m.slab(ring.buffer(-0.012), 0.90, 0.915, axis="y", color=(168, 166, 158), mat=TREAD)
        for y in (0.735, 0.78, 0.825, 0.87):
            m.box((0, y, e * (NOSE + 0.165)), (0.75, 0.022, 0.03), color=(44, 44, 42), mat=RUBBER)
        for k in (1, 2, 3):
            facet(m, e, k, 0.915, DASH, **LIGHT)
        for x in (-0.90, 0.90):
            m.box((x, 0.875, e * 6.93), (0.055, 0.10, 0.055), color=(226, 224, 214), mat=MATTE)
        # Two planks that hang before the wheels, and what they hang on.
        for y in (0.245, 0.335):
            m.box((0, y, e * 6.74), (2.17, 0.068, 0.045), color=(58, 55, 50), mat=WOOD)
        for x in (-0.95, 0.95):
            m.beam((x, 0.70, e * 6.70), (x, 0.21, e * 6.71), 0.045, 0.03, color=(48, 46, 43), mat=IRON, caps=True)
            m.beam((x, 0.68, e * 6.35), (x, 0.36, e * 6.70), 0.035, 0.03, color=(48, 46, 43), mat=IRON)
            # A step below each corner door.
            q = x * 1.16
            m.rod([(q, 0.70, e * 6.66), (q * 1.04, 0.46, e * 6.60), (q * 1.12, 0.46, e * 6.42), (q * 1.14, 0.70, e * 6.38)], 0.014, slot=0, color=(120, 118, 110), mat=METAL)
        m.coupler(e * 6.8, e * (NOSE + 0.12), 0.56, False)
        # Rails to hold on to beside the doors, a wiper, round mirrors on arms.
        for x in (-1, 1):
            m.rod([(x * 0.835, 1.44, e * 6.80), (x * 0.875, 1.46, e * 6.86), (x * 0.875, 2.28, e * 6.86), (x * 0.835, 2.30, e * 6.80)], 0.013, slot=0, color=(28, 28, 28), mat=METAL)
            m.rod([(x * 1.10, BAND + 0.03, e * 6.60), (x * 1.33, 2.66, e * 6.50)], 0.013, slot=0, color=(190, 190, 186), mat=METAL)
            m.cylinder((x * 1.37, 2.62, e * 6.47), (x * 1.37, 2.62, e * 6.50), 0.105, 14, True, color=(196, 198, 200), mat=METAL)
        m.rod([(0.20, HEAD, e * (NOSE + 0.02)), (0.02, GLASS + 0.22, e * (NOSE + 0.02))], 0.010, slot=0, color=(24, 24, 24), mat=RUBBER)
    else:
        m.box((0, 0.29, e * 6.74), (2.17, 0.16, 0.05), color=(58, 55, 50), mat=WOOD)


def rim(e):
    """The edge of the roof from the right flank round one end to the left one: along the gutter, up over the sign and down."""
    half = [(HALF + 0.05, EDGE, DOME), (HALF + 0.05, EDGE, 6.36), (1.06, EDGE + 0.005, 6.655), (0.95, 3.025, 6.755), (0.83, 3.10, 6.875), (0.70, HOOD - 0.02, 7.08), (0.64, HOOD, NOSE + 0.075), (0.22, HOOD + 0.012, NOSE + 0.085)]
    return [(x, y, e * z) for x, y, z in half] + [(-x, y, e * z) for x, y, z in half[::-1]]


def roof(m):
    """A round roof whose ends come down like the shell of a tortoise and lift over the destination signs."""
    n = 9 if m.lod == 0 else 4
    turn = np.linspace(0, np.pi / 2, n)
    arch = lambda z, k=1.0, off=0.0: [((HALF + 0.05) * k * np.cos(v), EDGE - off + (CROWN - EDGE) * np.sin(v), z) for v in np.linspace(0, np.pi, 2 * n - 1)]
    m.skin([arch(-DOME), arch(DOME)], crease=60, part=ROOF | SKIN, mat=PAINT)
    for e in (-1, 1):
        edge = rim(e)
        if m.lod:
            edge = [edge[k] for k in (0, 1, 2, 4, 6, 9, 11, 13, 14, 15)]
        g = np.array([[(p[0] * np.cos(v), p[1] + (CROWN - p[1]) * np.sin(v), e * DOME + (p[2] - e * DOME) * np.cos(v)) for v in turn] for p in edge])
        k = len(edge) // 2 - 1
        face = np.cross(g[k + 1, 1] - g[k, 0], g[k + 1, 0] - g[k, 1])
        m.skin(g, crease=50, part=ROOF | SKIN, mat=PAINT, flip=face[1] < 0)
        if m.lod == 0:
            for a, b in zip(edge[1:], edge[2:-1]):
                m.beam(a, b, 0.045, 0.030, **LIGHT)
    if m.lod == 2:
        return
    # A walk of weathered planks on bearers, so that nobody steps on the canvas. It breaks off at the pantograph.
    pale = dict(color=(178, 175, 165), mat=WOOD)
    for a, b in ((-6.05, -4.05), (-1.95, 6.05)):
        if m.lod:
            m.box((0, CROWN + 0.125, (a + b) / 2), (0.56, 0.04, b - a), **pale)
            continue
        for x in (-0.205, 0.0, 0.205):
            m.box((x, CROWN + 0.125, (a + b) / 2), (0.185, 0.032, b - a), **pale)
        for z in np.arange(a + 0.25, b, 0.95):
            m.box((0, CROWN + 0.085, z), (0.96, 0.045, 0.055), color=(150, 147, 137), mat=WOOD)
            for x in (-0.44, 0.44):
                m.box((x, CROWN + 0.020, z), (0.07, 0.13, 0.09), color=(150, 147, 137), mat=WOOD)
    if m.lod == 0:
        # Slats up the curve at one corner: the way to the walk.
        for s, e in ((-1, 1), (1, -1)):
            for v in np.radians((26, 33, 41, 50, 60)):
                m.box((s * (HALF + 0.09) * np.cos(v), EDGE + 0.05 + (CROWN - EDGE) * np.sin(v), e * 5.10), (0.075, 0.035, 0.66), yaw=0, **pale)
        for z in (2.4, 4.3):  # ventilators
            m.box((0, CROWN + 0.19, z), (0.24, 0.10, 0.34), color=(150, 150, 146), mat=METAL)
        m.box((0.0, CROWN + 0.22, -0.9), (0.42, 0.16, 1.1), color=(62, 62, 60), mat=METAL)


def collector(m, z, facing):
    """The pantograph: one stout lower arm, an elbow, a light frame of two tubes, and a shoe with bent horns on the wire."""
    base = CROWN + 0.12
    dark = dict(color=(40, 41, 43), mat=METAL)
    up, e = base + 0.98, z + facing * 1.30
    top, h = WIRE - 0.10, z - facing * 0.25
    for x in (-0.36, 0.36):
        m.box((x, base + 0.02, z), (0.07, 0.08, 1.85), **dark)
        if m.lod == 0:
            for q in (-0.78, 0.78):
                m.cylinder((x, base - 0.13, z + q), (x, base, z + q), 0.055, 8, True, color=(96, 60, 42), mat=PAINT)
    for q in (-0.80, -0.28, 0.42, 0.85):
        m.box((0, base + 0.04, z + facing * q), (0.80, 0.06, 0.09), **dark)
    foot = z - facing * 0.42
    if m.lod:
        m.beam((0, base + 0.12, foot), (0, up, e), 0.09, 0.09, **dark)
    else:
        m.cylinder((0, base + 0.12, foot), (0, up, e), 0.050, 10, True, r1=0.038, color=(84, 86, 88), mat=METAL)
        m.rod([(0.07, base + 0.10, z + facing * 0.30), (0.07, up - 0.12, e + facing * 0.06)], 0.014, slot=0, **dark)
        m.cylinder((-0.13, up, e), (0.13, up, e), 0.045, 8, True, **dark)
        for x in (-0.20, 0.20):  # the springs that hold it up
            m.cylinder((x, base + 0.13, z + facing * 0.05), (x, base + 0.13, z + facing * 0.72), 0.045, 8, True, color=(70, 70, 68), mat=METAL)
    for x in (-1, 1):
        m.beam((x * 0.09, up, e), (x * 0.40, top - 0.06, h), 0.030, 0.030, **dark)
    if m.lod == 0:
        m.rod([(0.0, up + 0.05, e + facing * 0.08), (0.0, top - 0.10, h + facing * 0.10)], 0.009, slot=0, **dark)
        m.beam((-0.42, top - 0.06, h), (0.42, top - 0.06, h), 0.028, 0.028, **dark)
    for d in (-0.17, 0.17):
        q = h + d
        for a, b in (((-0.88, top - 0.16), (-0.62, top + 0.055)), ((-0.62, top + 0.055), (0.62, top + 0.055)), ((0.62, top + 0.055), (0.88, top - 0.16))):
            m.beam((*a, q), (*b, q), 0.045, 0.026, **dark)
    if m.lod == 0:
        for x in (-0.42, 0.42):
            m.beam((x, top, h - 0.19), (x, top, h + 0.19), 0.028, 0.028, **dark)


def truck():
    """The truck: an arch over each axle box, a beam that hangs low between the wheels, a coil spring beside each box and
    braces that lean together towards the middle. The boxes stand close to the wheels: 1.02 m from the middle of the track."""
    m = Stock("truck_w")
    grey = dict(part=TRUCK, mat=PAINT)
    for s in (-1, 1):
        m.axle(s * BASE, WHEEL, 0.90, 18, box=False)
    arch = poly([(0.66, 0.27), (0.66, 0.54), (0.74, 0.635), (0.87, 0.635), (0.95, 0.54), (0.95, 0.24), (0.905, 0.24), (0.905, 0.52), (0.85, 0.585), (0.76, 0.585), (0.705, 0.52), (0.705, 0.27)])
    arm = poly([(0.92, 0.60), (1.20, 0.40), (1.20, 0.34), (1.08, 0.34), (0.93, 0.50)])  # carries the brake outside the wheel
    brace = poly([(0.45, 0.60), (0.51, 0.60), (0.31, 0.27), (0.24, 0.27)])
    beam = poly([(-0.71, 0.29), (-0.62, 0.165), (0.62, 0.165), (0.71, 0.29), (0.60, 0.275), (-0.60, 0.275)])
    turned = [shapely.affinity.scale(g, -1, 1, origin=(0, 0)) for g in (arch, arm, brace)]
    side = shapely.unary_union([arch, arm, brace, beam, shapely.box(-0.76, 0.585, 0.76, 0.635), *turned])
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.865, s * 0.925))
        m.slab(side, x0, x1, axis="x", **grey)
        for q in (-1, 1):
            m.box((s * 0.915, WHEEL, q * BASE), (0.15, 0.19, 0.17), **grey)
            m.cylinder((s * 0.98, WHEEL, q * BASE), (s * 1.02, WHEEL, q * BASE), 0.062, 12, True, **grey)
            for k in range(6):  # a spring as six rings
                m.cylinder((s * 0.90, 0.288 + 0.050 * k, q * 0.585), (s * 0.90, 0.316 + 0.050 * k, q * 0.585), 0.070, 8, True, **grey)
            m.box((s * 0.78, 0.30, q * (BASE + WHEEL + 0.045)), (0.11, 0.22, 0.06), color=(60, 52, 44), mat=IRON)
        m.box((s * 0.90, 0.44, 0), (0.10, 0.09, 0.40), **grey)
    m.box((0, 0.50, 0), (1.78, 0.16, 0.30), color=(56, 50, 44), mat=IRON)
    for q in (-1, 1):
        m.box((0, 0.36, q * 0.42), (1.2, 0.34, 0.42), color=DARK, mat=IRON)  # motors
    return m


def below(m):
    m.box((0, FLOOR - 0.06, 0), (2 * HALF - 0.12, 0.10, LONG), color=DARK, mat=IRON)
    if m.lod:
        for s in (-1, 1):
            freight_truck(m, s * TRUCKS, BASE, WHEEL)
        return
    for x, z, w in ((-0.62, -1.1, 1.3), (0.62, 0.9, 1.6), (-0.60, 1.0, 0.9)):
        m.box((x, 0.60, z), (0.62, 0.40, w), part=FRAME, mat=PAINT)
    for s in (-1, 1):
        for e in (-1, 1):  # guards beside the outer wheels, with the lever that lets the planks down
            m.box((s * 0.88, 0.36, e * (TRUCKS + 1.36)), (0.045, 0.52, 0.26), color=(66, 62, 54), mat=IRON)
            m.beam((s * 0.95, 0.74, e * (TRUCKS + 1.50)), (s * 0.95, 0.30, e * (TRUCKS + 1.54)), 0.05, 0.035, part=TRUCK, mat=PAINT)


def bench(m, x, z0, z1, side):
    """A long seat with its back to the wall."""
    z, w = (z0 + z1) / 2, z1 - z0
    m.box((x, FLOOR + 0.44, z), (0.44, 0.07, w), part=SEAT | INSIDE, mat=CLOTH, ao=0.55)
    m.box((x + side * 0.20, FLOOR + 0.70, z), (0.05, 0.42, w), part=SEAT | INSIDE, mat=CLOTH, ao=0.55)
    m.box((x - side * 0.17, FLOOR + 0.21, z), (0.03, 0.40, w), part=INNER | INSIDE, **IN)


def inside(m):
    """Two saloons with pairs of seats, a middle part with benches along the walls, a platform at each end."""
    x = HALF - 0.06
    boards = dict(part=INSIDE, color=(110, 82, 58), mat=BOARDS, ao=0.45)
    m.flat([(-x, FLOOR, ENDS), (x, FLOOR, ENDS), (x, FLOOR, -ENDS), (-x, FLOOR, -ENDS)], [(0, 1, 2, 3)], **boards)
    for e in (-1, 1):
        m.slab(poly([(a * 0.985, e * b * 0.995) for a, b in PLAN]), FLOOR - 0.08, FLOOR, axis="y", **boards)
        m.slab(poly([(a * 0.985, e * b * 0.995) for a, b in PLAN]), BAND - 0.03, BAND, axis="y", part=CEILING | INSIDE, mat=PAINT, ao=0.55)
    turn = np.linspace(0, np.pi, 17)
    m.skin([[(x * np.cos(v), BAND - 0.04 + (CROWN - BAND - 0.03) * np.sin(v), z) for v in turn] for z in (-ENDS, ENDS)], crease=60, flip=True, part=CEILING | INSIDE, mat=PAINT, ao=0.6)
    # Ribs of varnished wood across the ceiling, over the posts between the windows.
    for z in np.arange(-5.5, 5.6, 1.1):
        p = [(x * 0.985 * np.cos(v), BAND - 0.055 + (CROWN - BAND - 0.03) * np.sin(v), z) for v in np.linspace(0.16, np.pi - 0.16, 11)]
        for a, b in zip(p, p[1:]):
            m.beam(a, b, 0.05, 0.035, part=INNER | INSIDE, **IN)
    # Partitions with an opening: before the platforms, and on both sides of the middle.
    mid = -ENDS + M1
    for z in (-ENDS + 0.03, mid, -mid, ENDS - 0.03):
        end_wall = abs(z) > 5
        for s in (-1, 1):
            shape = poly([(s * x, FLOOR), (s * x, BAND + 0.05), (s * 0.95, 3.32), (s * 0.44, 3.50), (s * 0.44, FLOOR)]) - shapely.box(*sorted((s * 0.52, s * (x - 0.09)))[:1], SILL - 0.05, sorted((s * 0.52, s * (x - 0.09)))[1], HEAD - 0.05)
            m.slab(shape, z - 0.02, z + 0.02, axis="z", part=INNER | INSIDE, **IN)
            m.rod([(s * 0.44, FLOOR, z), (s * 0.44, 3.4, z)], 0.018, slot=INSIDE, color=BRASS, mat=METAL)
        if end_wall:
            m.slab(poly([(-0.44, 2.82), (0.44, 2.82), (0.44, 3.50), (0, 3.56), (-0.44, 3.50)]), z - 0.02, z + 0.02, axis="z", part=INNER | INSIDE, **IN)
    wide = 0.84
    for a, b, e in ((-ENDS + 0.08, mid - 0.04, -1), (-mid + 0.04, ENDS - 0.08, 1)):
        for s in (-1, 1):
            for z in ROWS:
                seat(m, s * (x - wide / 2 - 0.02), FLOOR, e * z, wide)
            straps(m, s * 0.50, a + 0.1, b - 0.1, 2.86)
            lo, hi, (p, q) = (s * (x - 0.02), HEAD + 0.06), (s * (x - 0.10), HEAD + 0.34), (a + 0.05, b - 0.05) if s > 0 else (b - 0.05, a + 0.05)
            card(m, [(*lo, p), (*lo, q), (*hi, q), (*hi, p)], (-s, -0.3, 0), 4, part=INSIDE, ao=0.6)
    for s in (-1, 1):
        for u0, u1 in ((M1 + 0.08, PAIRS[1][1] + 0.02), (PAIRS[2][0], M2 - 0.08)):
            z0, z1 = sorted((at(s, u0), at(s, u1)))
            bench(m, s * (x - 0.24), z0, z1, s)
    # Frosted globes along the ceiling and one over each platform.
    m.marks["bulbs"] = []
    for z in (-5.0, -3.3, -1.4, 0.45, 2.1, 3.9, 5.5, -6.72, 6.72):
        y = 3.44 if abs(z) < ENDS else BAND - 0.05
        m.lathe([(0.0, y - 0.13), (0.035, y - 0.12), (0.055, y - 0.075), (0.040, y - 0.02), (0.025, y)], (0, 0, z), 10, color=WARM, mat=LAMP, light=0.9)
        m.lathe([(0.030, y - 0.012), (0.065, y + 0.05)], (0, 0, z), 10, color=BRASS, mat=METAL, part=INSIDE)
        m.marks["bulbs"].append([0.0, y - 0.075, z])
    # What the driver holds, at both ends: controller with its brass handle, brake valve, stool, fare box.
    for e in (-1, 1):
        z = e * (NOSE - 0.36)
        side = -e  # on his left hand
        m.box((side * -0.36, FLOOR + 0.50, z), (0.30, 1.0, 0.26), part=INSIDE, color=(44, 60, 50), mat=PAINT, ao=0.6)
        m.cylinder((side * -0.36, FLOOR + 1.0, z), (side * -0.36, FLOOR + 1.05, z), 0.15, 12, True, color=BRASS, mat=METAL, part=INSIDE)
        m.beam((side * -0.36, FLOOR + 1.08, z), (side * -0.20, FLOOR + 1.08, z - e * 0.12), 0.03, 0.03, caps=True, color=BRASS, mat=METAL, part=INSIDE)
        m.cylinder((side * 0.30, FLOOR, z), (side * 0.30, FLOOR + 1.0, z), 0.03, 8, False, color=(60, 60, 58), mat=METAL, part=INSIDE)
        m.beam((side * 0.30, FLOOR + 1.02, z), (side * 0.14, FLOOR + 1.02, z - e * 0.14), 0.03, 0.03, caps=True, color=BRASS, mat=METAL, part=INSIDE)
        m.cylinder((0, FLOOR, e * 6.45), (0, FLOOR + 0.66, e * 6.45), 0.025, 8, False, color=(60, 60, 58), mat=METAL, part=INSIDE)
        m.cylinder((0, FLOOR + 0.66, e * 6.45), (0, FLOOR + 0.72, e * 6.45), 0.17, 12, True, part=SEAT | INSIDE, mat=CLOTH)
        m.box((side * -0.62, FLOOR + 0.52, e * 6.28), (0.24, 0.46, 0.24), color=(150, 150, 146), mat=METAL, part=INSIDE, ao=0.6)
        m.lathe([(0.02, 0.60), (0.13, 0.62), (0.15, 0.56)], (-0.4, 0, e * (NOSE - 0.45)), 10, color=BRASS, mat=METAL)  # the gong


def tram(name="w2", lod=0):
    m = Stock(name, lod)
    m.glass, m.folds = [], []
    if lod == 2:
        for s in (-1, 1):
            for y0, y1, part in ((LOW - 0.08, BELT, BODY | SKIN), (HEAD, EDGE, BODY | SKIN)):
                v = [(s * HALF, y0, -ENDS), (s * HALF, y0, ENDS), (s * HALF, y1, ENDS), (s * HALF, y1, -ENDS)]
                m.flat(v if s < 0 else v[::-1], [(0, 1, 2, 3)], part=part, mat=PAINT)
            pane(m, [(s * HALF, BELT, -ENDS), (s * HALF, BELT, ENDS), (s * HALF, HEAD, ENDS), (s * HALF, HEAD, -ENDS)], (s, 0, 0))
        for e in (-1, 1):
            for k in range(5):
                facet(m, e, k, FLOOR - 0.15, BELT, part=(BODY if 0 < k < 4 else POST) | SKIN, mat=PAINT)
                v, n = facet(m, e, k, BELT, HEAD, only=True)
                pane(m, v, n, 6)
                facet(m, e, k, HEAD, EDGE, part=BODY | SKIN, mat=PAINT)
            lamp(m, (0, 1.41, e * (NOSE + 0.15)), 0.105, e, (255, 240, 212), 5.0)
    else:
        for s in (-1, 1):
            flank(m, s)
            # The advertisement under the forward windows, in its bright frame.
            p, q = at(s, 0.10), at(s, 3.80)
            x = s * (HALF + 0.022)
            card(m, [(x, 1.05, p), (x, 1.05, q), (x, BELT - 0.03, q), (x, BELT - 0.03, p)], (s, 0, 0), 1)
            if lod == 0:
                for a, b, c, d in ((0.08, 3.82, 1.03, 1.055), (0.08, 3.82, BELT - 0.035, BELT - 0.01), (0.08, 0.105, 1.03, BELT - 0.01), (3.795, 3.82, 1.03, BELT - 0.01)):
                    flank_box(m, s, a, b, c, d, 0.030, 0.03, color=(170, 172, 174), mat=METAL)
        for e in (-1, 1):
            end(m, e)
    roof(m)
    collector(m, -3.0, 1)
    below(m)
    if lod == 0:
        inside(m)
        # Their light comes from lamps higher than those of the other cars: stock.frag.glsl knows them by a 1 here.
        for p, g in zip(m.p, m.g):
            g[(p[:, 3].astype(int) & (INSIDE | 64) == INSIDE) & (g[:, 3] == 0), 3] = 1
        m.marks["seat"] = [HALF - 0.23, FLOOR + 1.20, ROWS[1] + 0.03]
    m.marks.update(trucks=TRUCKS, bogie="truck_w", wire=WIRE)
    m.marks["doors"] = [[s * HALF, FLOOR, at(s, sum(GATE) / 2)] for s in (-1, 1)] + [[s * 1.06, FLOOR, e * 6.56] for s in (-1, 1) for e in (-1, 1)]
    return m
