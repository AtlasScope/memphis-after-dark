"""The steel footbridge that carries the Bluff Walk over Riverside Drive.

Its axis, the arch of the deck and the beams overhead (3.1 m above the deck, one every 1.5 m) are fitted to the first returns of
the 2017 lidar. A photograph gives the rest: a fin with a globe every three metres, end posts leaning back from piers of
limestone, light grey girders, sides of woven wire. What stands below the deck on either side of the road is seen from one end only.
"""
from .kit import *

WEST, EAST = np.array([-637.06, -1536.53]), np.array([-602.23, -1540.77])
LONG = float(np.linalg.norm(EAST - WEST))
ALONG = (EAST - WEST) / LONG
SOUTH = np.array([ALONG[1], -ALONG[0]])
BAYS = 12
WIRE, SIDE = 1.34, 1.46  # metres from the axis to the wire and to the middle of the beam above it
OVER = 3.12  # beams overhead, above the deck
LEGS = (8.8, 28.4)  # where it stands on either side of the road
FAR = (5.6, 3.4)  # length of the paths that lead onto it
DARK, GREY = dict(color=(46, 40, 36), mat=PAINT), dict(color=(122, 116, 113), mat=PAINT)
PATH, LIMESTONE, CAP = (150, 142, 128), (152, 142, 122), (118, 112, 103)
AMBER, CLEAR = (255, 188, 84), (250, 232, 200)


def at(u, v=0.0):
    """Place u metres along the bridge and v metres to its south side."""
    return WEST + ALONG * u + SOUTH * v


def level(u):
    """Deck, metres above the sea."""
    return 86.62 - 0.0031 * (np.asarray(u, float) - 17.8) ** 2


def way():
    """Middle line of what one walks on: [east, north, height in the scene]."""
    u = np.linspace(0, LONG, 9)
    ends = [(*at(x), float(ground(at(x))) + 0.04) for x in (-FAR[0], LONG + FAR[1])]
    return [ends[0], *[(*at(x), float(level(x)) - NAVD) for x in u], ends[1]]


def outline(half=1.6):
    return [tuple(at(u, v)) for u, v in ((0, -half), (LONG, -half), (LONG, half), (0, half))]


def wires():
    """Runs of the woven wire for the `fences` of the area file. Two layers half a mesh apart, because it is closer than the
    chain link that file is made for. Each bay is a run of its own, so that the posts of the link hide behind the fins."""
    runs = []
    for v in (-WIRE, WIRE):
        for k in range(BAYS):
            for shift in (0.0, 0.0375):
                ends = [((*at(u, v), float(level(u)) - NAVD + 0.12)) for u in (k * LONG / BAYS + shift, (k + 1) * LONG / BAYS)]
                runs.append({"height": 2.82, "at": [[round(float(e), 3), round(float(y), 3), round(float(n), 3)] for e, n, y in ends]})
    return runs


def globe(b, p, color):
    x, y, z = p
    b.lathe([(0.11, -0.02), (0.11, 0.05), (0.06, 0.09), (0.07, 0.20), (0.12, 0.28), (0.13, 0.33)], center=(x, y, z), sides=10, **DARK)
    b.lathe([(0.12, 0.33), (0.18, 0.42), (0.225, 0.58), (0.21, 0.73), (0.14, 0.85), (0.085, 0.89), (0.10, 0.93), (0.045, 0.99), (0.03, 1.05), (0.0, 1.08)], center=(x, y, z), sides=14, color=color, mat=LAMP, light=3.0, prog=WITH_LAMPS)


def build(b, f, site):
    P = lambda u, v, h: np.array(site.p(*at(u, v), float(level(u)) - NAVD + h))
    lengthwise = (ALONG[0], 0.0, -ALONG[1])
    ends = np.linspace(0, LONG, 2 * BAYS + 1)
    span = np.linspace(*LEGS, 15)
    x = 2 * (span - LEGS[0]) / (LEGS[1] - LEGS[0]) - 1
    below = -0.40 - 0.78 * x**4  # lower edge of the arch between the legs
    # Deck
    for u, w in zip(ends, ends[1:]):
        toward(b, [P(u, -WIRE, 0), P(u, WIRE, 0), P(w, WIRE, 0), P(w, -WIRE, 0)], (0, 1, 0), uv=[(u, 0), (u, 2 * WIRE), (w, 2 * WIRE), (w, 0)], color=PATH, mat=CONCRETE)
        toward(b, [P(u, -SIDE, -0.24), P(u, SIDE, -0.24), P(w, SIDE, -0.24), P(w, -SIDE, -0.24)], (0, -1, 0), ao=0.5, **DARK)
        b.beam(P(u, -SIDE, -0.32), P(u, SIDE, -0.32), 0.10, 0.18, **DARK)
    for o in (-1, 1):
        out = np.array([SOUTH[0], 0, -SOUTH[1]]) * o
        for u, w in zip(ends, ends[1:]):
            # Girder along the deck, the light beam on top, and rails above and below the wire
            b.beam(P(u, o * SIDE, -0.15), P(w, o * SIDE, -0.15), 0.24, 0.32, **GREY)
            b.beam(P(u, o * SIDE, OVER + 0.05), P(w, o * SIDE, OVER + 0.05), 0.27, 0.24, **GREY)
            for h, tall in ((0.09, 0.10), (2.93, 0.07)):
                b.beam(P(u, o * WIRE, h), P(w, o * WIRE, h), 0.05, tall, **GREY)
        for (u, h), (w, g) in zip(zip(span, below), zip(span[1:], below[1:])):
            for v, way_ in ((SIDE + 0.12, out), (SIDE - 0.12, -out)):
                toward(b, [P(u, o * v, h), P(w, o * v, g), P(w, o * v, -0.28), P(u, o * v, -0.28)], way_, **GREY)
            toward(b, [P(u, o * (SIDE - 0.12), h), P(w, o * (SIDE - 0.12), g), P(w, o * (SIDE + 0.12), g), P(u, o * (SIDE + 0.12), h)], (0, -1, 0), ao=0.6, **GREY)
        # Fins outside of the wire with a flange on their edge, a slim post inside, a globe on top
        for k in range(BAYS + 1):
            u = k * LONG / BAYS
            b.beam(P(u, o * SIDE, -0.25), P(u, o * SIDE, OVER), 0.24, 0.05, up=lengthwise, **DARK)
            b.beam(P(u, o * (SIDE + 0.125), -0.25), P(u, o * (SIDE + 0.125), OVER), 0.02, 0.12, up=lengthwise, **GREY)
            b.beam(P(u, o * (WIRE - 0.02), 0.0), P(u, o * (WIRE - 0.02), 2.95), 0.05, 0.08, up=lengthwise, **GREY)
            globe(b, P(u, o * SIDE, OVER + 0.17), CLEAR if k < 2 else AMBER)
        # Guard of pickets with a rail to hold on to
        for k in range(BAYS):
            u, w = k * LONG / BAYS, (k + 1) * LONG / BAYS
            for h, size, v in ((1.07, 0.05, WIRE - 0.07), (0.90, 0.045, WIRE - 0.15)):
                f.beam(P(u, o * v, h), P(w, o * v, h), size, size, **GREY)
            f.beam(P((u + w) / 2, o * (WIRE - 0.15), 0.89), P((u + w) / 2, o * (WIRE - 0.05), 0.80), 0.03, 0.03, **DARK)
            for q in np.linspace(u, w, 24)[1:-1]:
                f.beam(P(q, o * (WIRE - 0.07), 0.12), P(q, o * (WIRE - 0.07), 1.05), 0.016, 0.016, up=lengthwise, **DARK)
        for u, lean in zip(LEGS, (-0.5, 0.5)):
            foot = np.array(site.p(*at(u + lean, o * SIDE), ground(at(u + lean, o * SIDE)) - 0.3))
            b.beam(foot, P(u, o * SIDE, -0.9), 0.26, 0.42, up=lengthwise, **DARK)
            b.box(foot + [0, 0.35, 0], (0.8, 0.7, 0.8), yaw=np.arctan2(*ALONG), color=(140, 134, 124), mat=CONCRETE)
    for u in LEGS:
        b.beam(P(u, -SIDE, -0.75), P(u, SIDE, -0.75), 0.22, 0.34, **DARK)
    for k, u in enumerate(ends):
        thick = 0.22 if k in (0, len(ends) - 1) else 0.09
        b.beam(P(u, -SIDE, OVER), P(u, SIDE, OVER), thick, max(thick, 0.13), **DARK)
    # The post in the middle of the western entrance, and the board before it
    b.beam(P(0.0, 0, 0), P(0.0, 0, OVER), 0.13, 0.13, up=lengthwise, **DARK)
    board(f, site)
    for u, back, far in ((0.0, -1, FAR[0]), (LONG, 1, FAR[1])):
        path(b, site, u, back, far)
        piers(b, site, P, u, back)


def path(b, site, u, back, far):
    """Slab between the end of the bridge and the ground."""
    edge = [[(*site.p(*at(w, v), y - NAVD),) for v in (-1.5, 1.5)] for w, y in ((u, float(level(u))), (u + back * far, float(ground(at(u + back * far))) + 0.04 + NAVD))]
    (a, c), (d, e) = edge
    toward(b, [a, c, e, d], (0, 1, 0), uv=[(0, 0), (0, 3), (far, 3), (far, 0)], color=PATH, mat=CONCRETE)
    for p, q in ((a, d), (c, e)):
        quad(b, [p, q, (q[0], q[1] - 1.6, q[2]), (p[0], p[1] - 1.6, p[2])], both=True, color=(150, 142, 130), mat=CONCRETE)


def piers(b, site, P, u, back):
    """Low piers of squared limestone with a wing each; the end posts lean back from them to the beams."""
    start, turn = len(b.uv), np.arctan2(*ALONG)
    foot = float(ground(at(u + back * 1.6))) + NAVD
    for o in (-1, 1):
        p = at(u + back * 1.6, o * 1.50)
        q = at(u + back * 1.75, o * 2.75)
        b.box(site.p(*p, foot + 0.33 - NAVD), (0.58, 1.86, 0.62), yaw=turn, color=LIMESTONE, mat=STONE)
        b.box(site.p(*p, foot + 1.31 - NAVD), (0.70, 0.11, 0.74), yaw=turn, color=CAP, mat=STONE)
        b.box(site.p(*q, foot - 0.02 - NAVD), (2.0, 1.16, 0.44), yaw=turn + 0.10 * o * back, color=LIMESTONE, mat=STONE)
        b.box(site.p(*q, foot + 0.61 - NAVD), (2.1, 0.10, 0.54), yaw=turn + 0.10 * o * back, color=CAP, mat=STONE)
    rocky(b, start)
    for o in (-1, 1):
        p = at(u + back * 1.6, o * (SIDE + 0.05))
        b.beam(np.array(site.p(*p, foot + 1.3 - NAVD)), P(u, o * SIDE, OVER + 0.05), 0.22, 0.22, up=(ALONG[0], 0.3, -ALONG[1]), **DARK)


def board(f, site):
    p = at(-2.3, -0.33)
    foot = float(ground(p)) + 0.04
    m = MeshBuilder("board")
    m.box((0, 0.6, 0), (0.47, 1.2, 0.18), color=(34, 58, 48), mat=PAINT)
    m.box((0, 0.36, 0.095), (0.38, 0.54, 0.012), color=(226, 220, 200), mat=PAINT)
    m.box((0, 0.90, 0.095), (0.38, 0.46, 0.012), color=(226, 220, 200), mat=PAINT)
    for line, y in (("NO", 0.53), ("SCOOTERS", 0.455), ("ALLOWED", 0.13)):
        m.text(line, (0, y, 0.102), cap=0.045, depth=0.002, color=(30, 32, 30), mat=PAINT)
    place(f, m, *p, foot, np.degrees(np.arctan2(*ALONG)), site)
