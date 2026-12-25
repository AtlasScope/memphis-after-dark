"""The Lorraine Motel and the National Civil Rights Museum around it.

Dr. Martin Luther King Jr. was killed here on 4 April 1968, on the upper gallery in front of the door of room 306. The model
shows the place as it is kept and adds nothing to it: no effect, no figure, only the soft light of the gallery lamps.

Axes: u southwards along the short wing from the inner corner of the court, v into the building. The long wing is turned by
fourteen degrees and has axes of its own, see far(). Walls, eaves, stairs and the two cars were taken from the 2017 lidar, the
low wall from the aerial picture; doors, windows and railings were measured in a photograph after its camera had been solved
against those walls. Heights are above 77.1 m NAVD88; the court lies 1.4 m higher.
"""
from southmain.cars import finned, formal
from southmain.kit import *  # noqa: F403
from southmain.site import landmark

COURT, WALK, DECK, SOFFIT, EAVE, TOP = 1.42, 1.52, 4.37, 6.74, 7.42, 9.5
STRIP, PANEL, TEAL = paint(178, 128, 82), paint(204, 194, 168), paint(102, 166, 144)
BLUE, WHITISH = paint(72, 106, 122), paint(206, 205, 199)
TANWALL, DARKCAP = matte(150, 110, 76), paint(58, 55, 54)
YELLOW = brick(178, 134, 80)
CURTAIN, DUSK = (184, 181, 170), (84, 93, 104)
GREY = matte(150, 156, 160)

# The long wing: far(s, w) is s metres along it from the bend and w metres behind its front wall.
_a = np.radians(14.0)
LU, LV = np.array([np.cos(_a), np.sin(_a)]), np.array([-np.sin(_a), np.cos(_a)])
LO = np.array([13.14, 0.0]) - LU * 4.05 + LV * 1.80


def soft(look):
    """A wall, a door or a curtain under the small lamps of the gallery ceilings: bright at the top, dim at the floor."""
    def fall(x):
        h = x[:, 1]
        return 0.0002 + 0.0012 * np.exp(-np.maximum(np.where(h > DECK - 0.1, SOFFIT, DECK - 0.2) - h, 0) / 1.1)
    return lit(look, fall)


def far(s, w):
    q = LO + LU * s + LV * w
    return (float(q[0]), float(q[1]))


GALLERY = [(1.75, -9.1), (1.75, -1.35), (14.55, -1.35), (14.55, 0.815), far(43.2, -1.35)]  # its outer edge
EAVES = [(2.15, -9.3), (2.15, -1.6), (14.85, -1.6), (14.85, 0.633), far(43.45, -1.6)]
FRONTS = [far(43.2, 0.0), far(4.61, 0.0), (13.25, 0.0), (0.0, 0.0)]


def room(f, y, head, window, door, number, curtain=CURTAIN):
    """One room seen from the gallery: a broad window over a cream panel with its air unit, a door with its number."""
    a, b = window
    f.wall(a, b, y, y + 0.57, 0.03, **soft(PANEL))
    if curtain is None:
        glass(f, a, b, y + 0.57, head, 0.03, 2, 1, (200, 200, 196), NIGHT, bar=0.05, use=CIVIC, blinds=0.0, level=0.02)
    else:
        w = (b - a) * 2.3
        quads(f.b, [[f.at(a, y + 0.57, 0.03), f.at(b, y + 0.57, 0.03), f.at(b, head, 0.03), f.at(a, head, 0.03)]], [[(0, 0), (w, 0), (w, 1.6), (0, 1.6)]], ao=0.85, **soft(dict(color=curtain, mat=CORRUGATED)))
    m = (a + b) / 2
    f.blocks([(a, a + 0.05, y + 0.57, head), (b - 0.05, b, y + 0.57, head), (m - 0.035, m + 0.035, y + 0.57, head), (a, b, head - 0.05, head), (a, b, y + 0.53, y + 0.6)], 0.08, 0.03, faces="flrtb", fine=True, **WHITISH)
    f.blocks([(m - 0.37, m + 0.37, y + 0.08, y + 0.48)], 0.22, 0.03, faces="flrtb", fine=True, **paint(168, 168, 160))
    f.blocks([(m - 0.33, m + 0.33, y + 0.13 + k * 0.055, y + 0.155 + k * 0.055) for k in range(6)], 0.225, faces="f", fine=True, color=(84, 84, 80))
    a, b = door
    f.wall(a, b, y, y + 2.03, 0.035, **soft(TEAL))
    f.wall(a, b, y + 2.03, head, 0.03, color=(38, 38, 38), mat=PAINT)
    f.blocks([(a - 0.04, a, y, head), (b, b + 0.04, y, head), (a, b, y + 2.01, y + 2.06)], 0.08, 0.03, faces="flrb", fine=True, **WHITISH)
    f.text(number, (a + b) / 2, y + 1.6, 0.095, 0.042, "kaushan-script", fine=True, curve=2, depth=0.0, color=(24, 26, 26), mat=PAINT)
    side = a + 0.09 if window[0] < a else b - 0.09
    f.blocks([(side - 0.03, side + 0.03, y + 0.96, y + 1.08)], 0.10, 0.035, faces="flrtb", fine=True, color=(196, 188, 160), mat=METAL)


def wings(p):
    """The doors and windows of both floors, the gallery, the eave."""
    north, short, long_ = p.face((0, -9.1), (0, 0)), p.face((0, 0), (13.25, 0)), p.face(far(4.61, 0), far(43.2, 0))
    rooms = [(north, "02", (1.80, 4.38), (0.72, 1.64)), (north, "03", (4.70, 7.36), (7.44, 8.36)), (short, "04", (1.30, 3.96), (4.0, 4.92)), (short, "05", (6.28, 8.94), (5.28, 6.20)), (short, "06", (9.30, 11.96), (12.02, 12.94))]
    posts = {id(north): [(0.02, 0.66), (4.41, 4.67), (8.42, 8.68)], id(short): [(0.95, 1.26), (4.98, 5.22), (8.98, 9.26), (12.98, 13.25)], id(long_): [(0.0, 0.12)]}
    m = long_.L / 10
    for k in range(10):
        s = k * m
        near_, off = ((s + 0.14, s + 2.76), (s + 2.80, s + 3.72)) if k % 2 == 0 else ((s + 1.10, s + 3.72), (s + 0.14, s + 1.06))
        rooms.append((long_, f"{7 + k:02d}", near_, off))
        posts[id(long_)].append((s + m - 0.11, min(s + m + 0.11, long_.L)))
    for f in (north, short, long_):
        f.wall(0, f.L, -1.5, DECK - 0.2, 0.0, **soft(STRIP))
        f.wall(0, f.L, DECK - 0.2, EAVE - 0.05, 0.0, **soft(STRIP))
        f.blocks([(a, b, y, h) for a, b in posts[id(f)] for y, h in ((WALK - 0.3, DECK - 0.2), (DECK, SOFFIT))], 0.09, faces="flr", **soft(STRIP))
    for f, n, window, door in rooms:
        room(f, WALK, 3.96, window, door, "2" + n, None if n == "07" else CURTAIN)
        room(f, DECK, 6.55, window, door, "3" + n, DUSK if n == "06" else None if n == "07" else CURTAIN)
    # Between 303 and 304 the corner is cut back; its narrow curtained window lies in the shade.
    for y, h in ((WALK, 3.96), (DECK, 6.55)):
        short.wall(0.0, 0.95, y, h, 0.02, color=(62, 46, 36), mat=PAINT)
        quads(p.b, [[short.at(0.22, y + 0.5, 0.03), short.at(0.88, y + 0.5, 0.03), short.at(0.88, h, 0.03), short.at(0.22, h, 0.03)]], [[(0, 0), (1.6, 0), (1.6, 2), (0, 2)]], color=(92, 88, 80), mat=CORRUGATED, ao=0.6)
    # White return wall between the wings.
    r = p.face((13.25, 0), far(4.61, 0))
    r.wall(0, r.L, -1.5, EAVE - 0.05, 0.0, **soft(WHITISH))
    r.blocks([(1.25, 1.42, DECK + 1.0, DECK + 1.6)], 0.16, faces="flrtb", fine=True, color=(120, 120, 118), mat=METAL)
    # Gallery floor on a steel edge, held by square posts at the room lines.
    floor = poly([*GALLERY, *FRONTS, (0.0, -9.1)]).buffer(0)
    lid(p.b, floor, DECK, color=(136, 134, 128), mat=CONCRETE, ao=0.8)
    flatten(p.b, floor, lambda q: np.stack([q[:, 0], np.full(len(q), DECK - 0.2), -q[:, 1]], 1), -UP, True, ao=0.55, **lit(dict(color=(178, 176, 168), mat=PAINT), 0.001))
    run(p.b, GALLERY, [(-0.06, 0.0), (0.0, 0.0), (0.0, 0.23), (-0.06, 0.23)], DECK - 0.22, caps=False, **BLUE)
    lid(p.b, floor, WALK, color=(142, 138, 130), mat=CONCRETE, ao=0.8)
    run(p.b, GALLERY, [(0, 0), (0, 0.8)], WALK - 0.8, caps=False, color=(132, 128, 120), mat=CONCRETE)
    feet = [(1.69, -5.2), (1.69, -8.95), (1.69, -1.42), *[(u, -1.29) for u in (5.1, 9.12, 13.1)], (14.49, 0.75), *[far(4.61 + (k + 1) * m, -1.29) for k in range(10)]]
    for q in feet:
        p.b.box(up(q, (WALK + DECK - 0.2) / 2), (0.1, DECK - 0.2 - WALK, 0.1), yaw=0.0, skip=("-y", "+y"), **BLUE)
    # Eave: soffit, a set back board and a gutter in front, flat roof on top.
    soffit = poly([*EAVES, far(43.45, 0.0), *FRONTS[1:], (0.0, -9.3)]).buffer(0)
    flatten(p.b, soffit, lambda q: np.stack([q[:, 0], np.full(len(q), SOFFIT), -q[:, 1]], 1), -UP, True, ao=0.6, **lit(dict(color=(188, 187, 180), mat=PAINT), 0.001))
    run(p.b, EAVES, [(-0.16, 0.0), (-0.1, 0.0), (-0.1, 0.30), (0.0, 0.33), (0.03, 0.66), (-0.08, 0.69)], SOFFIT, **WHITISH)
    lid(p.b, poly([*offset(EAVES, -0.08), far(43.4, 13.2), far(41.0, 13.2), far(41.0, 7.1), far(6.2, 7.1), far(5.2, 5.8), (8.8, 6.5), (9.26, 0.05), (0.0, 0.0), (0.0, -9.3)]).buffer(0), EAVE, **GREY)
    for a, c in (((0.0, -9.3), (2.05, -9.3)), (far(43.45, -1.5), far(43.45, 0.0))):
        end = p.face(a, c)
        end.wall(0, end.L, SOFFIT, EAVE, 0.0, **WHITISH)
    # Lamps under both ceilings and downpipes with an elbow under the gutter.
    lamps = [(1.1, -7.6), (1.1, -3.6), (1.0, -0.8), (4.5, -0.85), (8.0, -0.85), (11.9, -0.85), *[far(4.61 + (k + 0.75) * m, -0.85) for k in range(0, 10, 2)], *[far(4.61 + (k + 0.25) * m, -0.85) for k in range(1, 10, 2)]]
    for q in lamps:
        for y in (SOFFIT, DECK - 0.2):
            p.d.box(up(q, y - 0.05), (0.22, 0.1, 0.22), skip=("+y",), color=(110, 104, 92), mat=METAL)
            p.d.box(up(q, y - 0.115), (0.16, 0.05, 0.16), skip=("+y",), color=(255, 214, 160), mat=LAMP, light=0.9, prog=WITH_LAMPS)
    for f, s, out in [(north, 4.54, 2.05), (short, 5.1, 1.5), (short, 13.12, 1.5), *[(long_, k * m, 1.5) for k in (2, 4, 6, 8)]]:
        p.d.tube([f.at(s, SOFFIT + 0.3, out), f.at(s, SOFFIT - 0.12, out - 0.02), f.at(s, SOFFIT - 0.45, 0.16), f.at(s, DECK, 0.13)], 0.045, sides=6, caps=False, **WHITISH)
    return long_


def rail(b, a, c, y, look=BLUE, high=0.95, step=3.22):
    """The motel's railing between two points of the plan: posts, and between them long flat loops held by short links."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    L = float(np.hypot(*(c - a)))
    if L < 0.25:
        return
    t = (c - a) / L
    n = max(1, int(round(L / step)))
    d = L / n
    P = lambda s, h: up(a + t * s, y + h)
    bar = lambda p, q, w=0.036: b.beam(P(*p), P(*q), w, w, up=(0, 1, 0) if abs(p[1] - q[1]) < 1e-6 else (t[0], 0, -t[1]), **look)
    bar((0, high), (L, high), 0.045)
    bar((0, 0.13), (L, 0.13))
    lo, hi = high * 0.42, high * 0.74
    for k in range(n + 1):
        bar((k * d, 0.0), (k * d, high), 0.045)
    for k in range(n):
        s0, s1, m = k * d + min(0.26, d * 0.12), (k + 1) * d - min(0.26, d * 0.12), (k + 0.5) * d
        for h in (lo, hi):
            bar((s0, h), (s1, h))
        for s in (s0, s1):
            bar((s, lo), (s, hi))
        bar((m, hi), (m, high))
        bar((m, 0.13), (m, lo))
        bar((k * d, (lo + hi) / 2), (s0, (lo + hi) / 2))
        bar((s1, (lo + hi) / 2), ((k + 1) * d, (lo + hi) / 2))


def flight(p, a, c, y0, y1, wide=0.95):
    """Open steel stair from a at y0 up to c at y1: two channels, treads without risers, a rail on each side."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = (c - a) / np.hypot(*(c - a))
    n = np.array([-t[1], t[0]])
    count = max(2, int(round((y1 - y0) / 0.185)))
    for i in (-1, 1):
        o = n * i * wide / 2
        p.b.beam(up(a + o, y0 - 0.02), up(c + o, y1 - 0.12), 0.05, 0.27, **BLUE)
        q = [(0.0, 0.0), (0.5, 0.0), (1.0, 0.0)]
        at = lambda k, h: up(a + (c - a) * k + o, y0 + (y1 - y0) * k + h)
        for h, w in ((0.95, 0.045), (0.68, 0.034), (0.42, 0.034)):
            p.d.beam(at(0, h), at(1, h), w, w, **BLUE)
        for k, _ in q:
            p.d.beam(at(k, 0), at(k, 0.95), 0.045, 0.045, up=(t[0], 0, -t[1]), **BLUE)
    for k in range(1, count):
        m = a + (c - a) * k / count
        p.d.box(up(m, y0 + (y1 - y0) * k / count), (wide, 0.045, 0.27), yaw=float(np.arctan2(t[0], t[1])), **tone(BLUE, 0.7))


def landing(p, corners, y, open_side):
    """Platform on four posts with rails on the sides nobody walks through. corners: along the flights first."""
    q = [np.asarray(c, float) for c in corners]
    lid(p.b, q, y, **tone(BLUE, 0.75))
    flatten(p.b, poly(ccw(q)), lambda r: np.stack([r[:, 0], np.full(len(r), y - 0.1), -r[:, 1]], 1), -UP, True, **tone(BLUE, 0.5))
    for k, (a, c) in enumerate(zip(q, q[1:] + q[:1])):
        p.b.beam(up(a, y - 0.12), up(c, y - 0.12), 0.06, 0.26, **BLUE)
        if k != open_side:
            rail(p.d, a, c, y, step=2.4)
    for c in q:
        p.b.box(up(c, (y - 0.1 + COURT) / 2), (0.1, y - 0.1 - COURT, 0.1), skip=("-y", "+y"), **BLUE)


def stairs_of(p):
    """Three stairs from the court to the gallery, each turning once on a landing."""
    mid = 2.93
    flight(p, (2.3, -4.85), (2.3, -7.55), mid, DECK)
    flight(p, (3.6, -7.5), (3.6, -4.85), COURT + 0.05, mid)
    landing(p, [(4.15, -4.85), (4.15, -3.65), (1.8, -3.65), (1.8, -4.85)], mid, 3)
    p.b.beam(up((1.8, -7.6), DECK - 0.1), up((2.8, -7.6), DECK - 0.1), 0.06, 0.24, **BLUE)
    lid(p.b, rect(1.74, -8.5, 2.85, -7.55), DECK, **tone(BLUE, 0.75))
    rail(p.d, (2.85, -8.5), (2.85, -7.6), DECK, step=1.2)
    rail(p.d, (1.75, -8.5), (2.85, -8.5), DECK, step=1.2)
    for top, turn, end, foot in ((12.1, 15.1, 16.45, 12.7), (42.5, 39.45, 38.1, 41.85)):
        i = 1 if turn > top else -1
        flight(p, far(turn, -1.95), far(top + i * 0.35, -1.95), mid, DECK)
        flight(p, far(foot, -3.15), far(turn, -3.15), COURT + 0.05, mid)
        landing(p, [far(turn, -3.75), far(end, -3.75), far(end, -1.4), far(turn, -1.4)], mid, 3)
        q = [far(top - i * 0.65, -1.3), far(top + i * 0.35, -1.3), far(top + i * 0.35, -2.45), far(top - i * 0.65, -2.45)]
        lid(p.b, ccw(q), DECK, **tone(BLUE, 0.75))
        p.b.beam(up(q[2], DECK - 0.1), up(q[3], DECK - 0.1), 0.06, 0.24, **BLUE)
        rail(p.d, q[2], q[3], DECK, step=1.2)
        rail(p.d, q[3], q[0], DECK, step=1.2)


def wreath(b, f, s, h, out, R=0.515, r=0.16):
    """White flowers with a red band above and below, outside the rail in front of room 306."""
    rng = np.random.default_rng(306)
    n, m = 34, 8
    A = (np.arange(n)[:, None] + 0.5 * (np.arange(m) % 2)) * 2 * np.pi / n + rng.uniform(-0.03, 0.03, (n, m))
    B = np.broadcast_to(np.linspace(-0.62, 0.62, m) * np.pi, A.shape) + rng.uniform(-0.05, 0.05, (n, m))
    A, B, size = A.ravel(), B.ravel(), rng.uniform(0.062, 0.082, n * m)
    # Every flower is a small dome of five petals on the front and the flanks of the ring; a dark core closes the gaps.
    out_ = np.stack([np.sin(A) * np.sin(B), np.cos(A) * np.sin(B), np.cos(B)], 1)
    side = np.stack([np.cos(A), -np.sin(A), np.zeros_like(A)], 1)
    up_ = np.cross(out_, side)
    centre = np.stack([(R + r * 0.86 * np.sin(B)) * np.sin(A), (R + r * 0.86 * np.sin(B)) * np.cos(A), r * 0.86 * np.cos(B)], 1)
    k = np.arange(5) * 2 * np.pi / 5
    spin = rng.uniform(0, 6.3, len(A))[:, None] + k
    rim = centre[:, None] + size[:, None, None] * (np.cos(spin)[..., None] * side[:, None] + np.sin(spin)[..., None] * up_[:, None])
    tip = centre + out_ * size[:, None] * 0.75
    P = np.concatenate([tip[:, None], rim], 1)
    N = np.concatenate([out_[:, None], 0.6 * out_[:, None] + 0.8 * (rim - centre[:, None]) / size[:, None, None]], 1)
    X = f.at(1.0, 0.0) - f.at(0.0, 0.0)
    Z = f.at(0.0, 0.0, 1.0) - f.at(0.0, 0.0, 0.0)
    M = np.stack([X, (0.0, 1.0, 0.0), Z])
    place = lambda q: (q.reshape(-1, 3) @ M) + f.at(s, h, out)
    red = np.minimum(np.abs(np.angle(np.exp(1j * A))), np.abs(np.angle(np.exp(1j * (A - np.pi))))) < 0.29
    base = np.arange(5)
    flower = np.stack([np.zeros(5, int), 1 + (base + 1) % 5, 1 + base], 1)
    a, c, d = place(tip[:1])[0], place(rim[:1, 1:2])[0], place(rim[:1, :1])[0]
    if np.cross(c - a, d - a) @ (out_[0] @ M) < 0:
        flower = flower[:, ::-1]
    for which, color in ((~red, (214, 214, 210)), (red, (148, 18, 28))):
        v, w = P[which], N[which]
        t = (flower[None] + 6 * np.arange(len(v))[:, None, None]).reshape(-1, 3)
        shade = np.tile([1.0, 0.72, 0.72, 0.72, 0.72, 0.72], len(v))
        b.add(place(v), w.reshape(-1, 3) @ M, t, ao=shade, **lit(dict(color=color, mat=MATTE), 0.001))
    ring = shapely.Point(0, 0).buffer(R + r * 0.8, 10).difference(shapely.Point(0, 0).buffer(R - r * 0.8, 10))
    f.sheet(shapely.affinity.translate(ring, s, h), out + 0.02, out - 0.1, color=(96, 22, 26), mat=MATTE)


def court(p):
    """Low yellow brick wall with a stone cap and the motel's railing round the court; tablet, panels, cars."""
    line = [(3.2, -9.1), (15.3, -9.1), (15.25, -6.7), far(44.2, -8.8), far(44.2, -1.5)]
    foot, cap = 0.6, 1.74
    for a, c in zip(line, line[1:]):
        p.face(a, c).wall(0, float(np.hypot(*np.subtract(c, a))), foot, cap, 0.0, **YELLOW)
        q = p.face(c, a).sub(0, float(np.hypot(*np.subtract(c, a))), 0.3)
        q.wall(0, q.L, foot, cap, 0.0, **YELLOW)
    run(p.b, line, [(-0.36, 0.0), (0.05, 0.0), (0.05, 0.085), (-0.36, 0.085), (-0.36, 0.0)], cap, color=(168, 146, 112), mat=STONE)
    inner = offset(line, -0.16)
    for a, c in zip(inner, inner[1:]):
        rail(p.d, a, c, cap + 0.08, high=0.58, step=2.15)
    for k, S in ((0, (2.6, 7.0, 11.4)), (2, np.arange(0.9, 28, 4.4))):
        p.face(line[k], line[k + 1]).studs(S, 0.27, 1.44, 1.62, 0.02, faces="flrtb", **tone(BLUE, 0.9))
    yard = poly([(1.9, -9.0), (15.2, -9.0), (15.15, -6.6), far(44.0, -8.7), far(44.0, 0.0), *FRONTS[1:], (0.0, -9.0)]).buffer(0).difference(poly([*GALLERY, *FRONTS, (0.0, -9.1)]).buffer(0))
    lid(p.b, max(getattr(yard, "geoms", [yard]), key=lambda g: g.area), COURT + 0.05, color=(66, 66, 67), mat=MATTE)
    formal(p.d, (11.75, -7.7), (11.65, -2.0), COURT + 0.05)
    finned(p.d, (6.95, -7.25), (8.85, -2.1), COURT + 0.05)
    # Grey tablet beside the cars, two slanted panels on the wall.
    t = p.face((15.5, -5.85), (17.0, -5.47))
    y = COURT + 0.05
    quads(p.d, [[t.at(0, y + 0.45, 0.35), t.at(1.45, y + 0.45, 0.35), t.at(1.45, y + 1.25, -0.25), t.at(0, y + 1.25, -0.25)]], color=(150, 152, 150), mat=STONE)
    quads(p.d, [[t.at(1.45, y + 0.41, 0.33), t.at(0, y + 0.41, 0.33), t.at(0, y + 1.21, -0.27), t.at(1.45, y + 1.21, -0.27)]], color=(40, 40, 42), mat=PAINT)
    for s in (0.15, 1.3):
        p.d.beam(t.at(s, y, 0.05), t.at(s, y + 0.85, 0.02), 0.06, 0.06, up=(1, 0, 0), **BLACK)
    for k in range(6):
        h = 1.1 - k * 0.1
        quads(p.d, [[t.at(0.22, y + h - 0.035, 0.36 - (h - 0.035 - 0.45) * 0.75), t.at(1.23, y + h - 0.035, 0.36 - (h - 0.035 - 0.45) * 0.75), t.at(1.23, y + h, 0.36 - (h - 0.45) * 0.75), t.at(0.22, y + h, 0.36 - (h - 0.45) * 0.75)]], color=(96, 98, 97), mat=STONE)
    for u, look in ((10.0, (140, 44, 42)), (17.5, (140, 44, 42)), (31.0, (140, 44, 42))):
        a, c = ((u - 0.85, -9.6), (u + 0.85, -9.6)) if u < 12 else (far(u - 0.85, -9.3), far(u + 0.85, -9.3))
        s = p.face(a, c)
        y = s.low(0.85, 0.3)
        s.blocks([(0.72, 0.98, y - 0.3, y + 0.9)], 0.08, -0.05, faces="flr", fine=True, **paint(92, 88, 84))
        P = lambda q, h: s.at(q, y + 0.78 + h, 0.32 - h * 1.5)
        quads(p.d, [[P(0, 0), P(0.78, 0), P(1.02, 0.42), P(0, 0.42)]], color=(196, 190, 178), mat=PAINT)
        quads(p.d, [[P(0.80, 0), P(1.7, 0), P(1.7, 0.42), P(1.04, 0.42)]], color=look, mat=PAINT)
        quads(p.d, [[P(1.7, -0.06), P(0, -0.06), P(0, 0.36), P(1.7, 0.36)]], color=(70, 26, 26), mat=PAINT)
        quads(p.d, [[P(x0, h0), P(x1, h0), P(x1, h1), P(x0, h1)] for x0, x1, h0, h1 in ((0.1, 0.34, 0.27, 0.37), (0.5, 0.86, 0.18, 0.30), (1.25, 1.5, 0.24, 0.38), (1.25, 1.5, 0.12, 0.22))], color=(96, 88, 84), mat=PAINT)


def lobby(p):
    """Entrance between the old hotel and the motel, the raised round roof behind it."""
    for a, c, window, doors in (((-7.3, -12.9), (-2.6, -9.6), (0.12, 5.62), (0.4, 5.2)), ((-2.6, -9.6), (0.0, -8.95), (0.0, 1.55), None), ((-8.4, -20.42), (-7.3, -12.9), (3.4, 7.5), None)):
        f = p.face(a, c)
        opened(f, [(*window, 5.05, 8.25), *([(*doors, -2, 4.25)] if doors else [])], -1.5, TOP, 0.35, reveal=paint(52, 50, 48), **TANWALL)
        glass(f, *window, 5.05, 8.25, -0.3, max(1, int(round((window[1] - window[0]) / 1.35))), 1, (44, 44, 46), (20, 25, 30), use=CIVIC, blinds=0.0, level=0.015, bar=0.07)
        f.blocks([(0, f.L, TOP - 0.22, TOP)], 0.05, -0.2, faces="flrtb", **DARKCAP)
        if doors:
            g = f.sub(*doors, -0.02)
            y = g.highest(0, g.L) + 0.02
            g.hollow(0, g.L, -0.5, 4.25, 2.0, sides="lrt", **TANWALL)
            quads(p.b, [[g.at(0, y, 0.02), g.at(g.L, y, 0.02), g.at(g.L, y, -2), g.at(0, y, -2)]], color=(120, 112, 104), mat=STONE, ao=0.6)
            back = g.sub(0, g.L, -2.0)
            back.wall(0, g.L, y - 0.5, 4.25, -0.06, color=(34, 36, 38), mat=PAINT)
            glass(back, 0, g.L, y + 2.35, 4.25, 0.0, 4, 1, (40, 40, 42), (24, 28, 32), use=CIVIC, level=0.018, bar=0.06)
            for k in range(2):
                door(back, k * g.L / 2 + 0.2, (k + 1) * g.L / 2 - 0.2, y, y + 2.35, 0.0, (40, 40, 42), (24, 28, 32), 2, use=CIVIC, level=0.018)
            quads(p.d, [[g.at(s - 0.1, 4.24, -0.9), g.at(s + 0.1, 4.24, -0.9), g.at(s + 0.1, 4.24, -1.1), g.at(s - 0.1, 4.24, -1.1)] for s in (1.0, 2.4, 3.8)], color=(255, 226, 186), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    # Drum cut by a plane that rises at 25 degrees to the east; standing seams and a round skylight on it.
    ring = ccw([p.local(e, n) for e, n in ((224.5, -1133.5), (219.5, -1135.0), (221.5, -1140.5), (221.5, -1143.5), (222.5, -1144.0), (228.5, -1142.5), (230.3, -1141.0), (231.0, -1139.0), (231.0, -1136.0), (230.2, -1134.6), (228.5, -1133.5))])
    b = np.radians(78.0)
    e0 = np.array([219.5, -1135.0])
    rise = np.array([np.sin(b), np.cos(b)])

    def h(q):
        w = np.array(p.frame(*q)) - e0
        return 9.75 + np.tan(np.radians(25)) * max(0.0, float(w @ rise))

    top = [h(q) for q in ring]
    for i, (a, c) in enumerate(zip(ring, np.roll(ring, -1, 0))):
        j = (i + 1) % len(ring)
        p.b.flat([up(a, 9.2), up(c, 9.2), up(c, top[j]), up(a, top[i])], [(0, 1, 2, 3)], **TANWALL)
        p.b.beam(up(a, top[i] + 0.02), up(c, top[j] + 0.02), 0.34, 0.2, color=(170, 168, 160), mat=PAINT)
    k0 = np.tan(np.radians(25))
    n = np.array([-(p.frame.u @ rise) * k0, 1.0, (p.frame.v @ rise) * k0])
    n /= np.linalg.norm(n)
    place = lambda d: lambda q: np.array([up(r, h(r) + d) for r in q])
    flatten(p.b, poly(ring), place(0.05), n, color=(92, 98, 102), mat=METAL)
    d = np.array([p.frame.u @ rise, p.frame.v @ rise])
    s = np.array([-d[1], d[0]])
    m = np.mean(ring, 0)
    for k in np.arange(-6, 6.1, 0.55):
        g = shapely.LineString([m + s * k - d * 9, m + s * k + d * 9]).intersection(poly(ring).buffer(-0.12))
        if g.length > 0.5:
            a, c = [np.array(x) for x in g.coords]
            p.d.beam(up(a, h(a) + 0.09), up(c, h(c) + 0.09), 0.04, 0.08, color=(104, 110, 114), mat=METAL)
    c0 = np.array(p.local(227.2, -1138.4))
    disc = lambda r: [c0 + r * np.array([np.cos(t), np.sin(t)]) for t in np.arange(20) * np.pi / 10]
    flatten(p.b, poly(disc(1.95)), place(0.34), n, color=(188, 194, 196), mat=PAINT, light=0.004, prog=WITH_POWER)
    for a, c in zip(disc(1.95), disc(1.95)[1:] + disc(1.95)[:1]):
        quads(p.b, [[up(a, h(a)), up(c, h(c)), up(c, h(c) + 0.34), up(a, h(a) + 0.34)]], **WHITISH)


def museum(p):
    """Tan halls behind the motel; the higher hall lies to the north-east."""
    main = [(0, 0), (0, -8.95), (-2.6, -9.6), (-7.3, -12.9), (-23.2, -12.9), (-23.2, -9.2), (-30.0, -8.6), (-30.0, 4.6), (-11.7, 4.6), (-11.7, 28.2), (-6.6, 28.2), (-6.6, 33.4), (42.3, 33.4), (48.5, 19.2), far(41.0, 7.1), far(6.2, 7.1), far(5.2, 5.8), (8.8, 6.5), (9.26, 0)]
    hall = [(-29.8, 4.6), (-11.7, 4.6), (-11.7, 28.4), (-29.8, 28.4)]
    for ring, top in ((main, TOP), (hall, 11.1)):
        for f in p.faces(ring):
            m = np.array(f.plan(f.L / 2))
            if ring is main and m[1] < -8.9 and -7.4 < m[0] < 0:
                continue  # the entrance draws these sides
            over = (abs(m[0]) < 0.1 and m[1] < 0) or (abs(m[1]) < 0.1 and m[0] > 0)
            f.wall(0, f.L, EAVE - 0.1 if over or (m[0] > 8 and m[1] < 19 and f.o[1] < 0.5) else -1.5 if ring is main or m[1] > 28 or m[0] < -29 else 9.3, top, 0.0, **TANWALL)
            f.blocks([(0, f.L, top - 0.22, top)], 0.05, -0.2, faces="ftb", **DARKCAP)
            f.studs(np.arange(3.0, f.L - 1, 7.5), 0.34, top - 0.62, top - 0.3, 0.04, faces="flrtb", **DARKCAP)
        roof(p.b, ring, top - 0.35, top - 0.02, 0.22, (150, 156, 160), TANWALL, DARKCAP)
    # Raised roof along the long wing, and the low end block with the yellow brick end wall.
    for q in ([far(11.6, 0.3), far(38.6, 0.3), far(38.6, 6.9), far(11.6, 6.9)],):
        house(p.b, q, EAVE - 0.05, 8.12, matte(172, 140, 104), (150, 156, 160), 0.1, coping=WHITISH)
    end = p.face(far(43.42, 0.0), far(43.42, 13.3))
    end.wall(0, end.L, -1.5, 7.7, 0.0, **YELLOW)
    end.blocks([(0, end.L, 7.7, 7.8)], 0.05, -0.3, faces="flrtb", color=(170, 160, 140), mat=STONE)
    other = p.face(far(43.12, 13.3), far(43.12, 0.0))
    other.wall(0, other.L, EAVE - 0.1, 7.7, 0.0, **YELLOW)
    # White screen wall that closes the galleries to the south.
    fin = [far(43.18, -1.95), far(43.42, -1.95), far(43.42, 0.0), far(43.18, 0.0)]
    walls(p.b, fin, -1.0, SOFFIT + 0.02, **WHITISH)
    # Sign on the end wall: navy board between aqua bars.
    aqua = paint(96, 186, 176)
    end.blocks([(2.2, 9.2, 5.75, 6.75)], 0.16, faces="flrtb", **paint(20, 28, 48))
    end.blocks([(2.2, 9.2, 6.66, 6.75), (2.2, 9.2, 5.75, 5.84), *[(a, a + 0.62, h, h + 0.05) for a in (2.24, 8.54) for h in (6.0, 6.2, 6.4)]], 0.2, 0.16, faces="flrtb", **aqua)
    end.text("LORRAINE MOTEL", 5.7, 6.0, 0.5, 0.17, "jost", weight=700, color=(210, 208, 200), mat=PAINT, depth=0.05, curve=3, light=0.003, prog=WITH_LAMPS)
    neon(end, "LORRAINE MOTEL", 5.7, 6.0, 0.5, (255, 246, 232), 1.6, "jost", out=0.24, tube=0.018, curve=2, prog=WITH_LAMPS)
    for u, v, w, d, t in ((14, 20, 4.2, 2.2, 1.9), (24, 24, 2.6, 2.0, 1.4), (30, 19, 2.2, 1.8, 1.3), (20, 11, 2.0, 1.6, 1.2), (36, 25, 3.4, 2.2, 1.7), (2, 14, 2.4, 1.8, 1.3), (-3, 24, 3.0, 2.2, 1.6), (8, 27, 1.8, 1.6, 1.1)):
        unit(p, u, v, w, d, TOP - 0.35, TOP - 0.35 + t)
    for u, v in ((-20, 10), (-25, 20), (-17, 22)):
        unit(p, u, v, 2.6, 2.0, 10.75, 12.2)


def hotel(p):
    """The brick hotel of the 1920s along Mulberry Street that the motel grew from, with its two projecting signs."""
    wall, trim = brick(172, 134, 88), stone(186, 172, 146)
    ring = [(-43.4, -20.42), (-8.4, -20.42), (-7.3, -12.9), (-43.0, -12.5)]
    top = 8.35
    f, south, back, north = p.faces(ring)
    for g in (back, north):
        g.win(0, g.L, 1.2, 7.6, 2, max(2, int(g.L / 3.4)), dict(w=1.0, h=1.7, recess=0.14, mull=(0, 0.85), bar=0.05, frame=(196, 192, 180), use=CIVIC, blinds=0.7, level=0.02), **wall)
        g.wall(0, g.L, -1.5, 1.2, 0.0, **wall)
        g.wall(0, g.L, 7.6, top, 0.0, **wall)
    south.wall(0, south.L, top - 0.3, TOP, 0.0, **TANWALL)
    roof(p.b, ring, top - 0.45, top, 0.3, (156, 160, 162), wall, trim)
    # Street front: pairs and single sashes over a plain base, one entrance and the window of the old coffee shop.
    base = 1.6
    up_ = [q for c in (2.2, 5.6, 9.0, 12.4, 17.2, 21.4, 24.8, 28.2, 32.2) for q in ([(c - 1.02, c - 0.08, 5.35, 7.0), (c + 0.08, c + 1.02, 5.35, 7.0)] if c not in (17.2,) else [(c - 0.45, c + 0.45, 5.35, 7.0)])]
    low = [q for c in (2.2, 5.6, 21.4, 24.8, 28.2, 32.2) for q in [(c - 1.02, c - 0.08, base + 0.65, base + 2.35), (c + 0.08, c + 1.02, base + 0.65, base + 2.35)]]
    storey(f, 4.75, 7.45, up_, wall, (206, 202, 190), use=CIVIC, blinds=0.8, level=0.02)
    sash_ = low
    opened(f, [*sash_, (9.2, 14.6, 0.9, 3.85), (16.4, 18.0, -2, 3.7)], -1.5, 4.75, 0.2, **wall)
    hung(f, sash_, -0.2, (206, 202, 190), use=CIVIC, blinds=0.8, level=0.02)
    sills(f, sash_)
    shopfront(f, 9.2, 14.6, 3.85, [("g", 1.6), ("d", 0.9), ("g", 2.2)], transom=0.7, frame=(120, 176, 168), stall=wall, use=CIVIC, blinds=0.9, level=0.02)
    f.hollow(16.4, 18.0, -0.5, 3.7, 0.9, sides="lrt", **wall)
    g = f.sub(16.4, 18.0, -0.9)
    y = f.highest(16.4, 18.0) + 0.06
    door(g, 0.0, 1.6, y, y + 2.2, 0.0, (70, 62, 52), NIGHT, 2, use=CIVIC, level=0.017)
    glass(g, 0.0, 1.6, y + 2.2, 3.7, 0.0, 2, 1, (70, 62, 52), use=CIVIC, level=0.017)
    canopy(f, 15.8, 18.6, 3.85, 1.2, 0.2, BLACK, rods=2)
    belt(f, 4.5, 0.18, 0.06, trim)
    f.wall(0, f.L, 7.45, top, 0.0, **wall)
    pent(f, 7.55, 0.62, 0.55, paint(120, 66, 48), eave=0.12)
    # Hotel sign, its shape an upside-down T, standing out over the street from two arms.
    s, w0 = 30.3, 0.75
    for look_south in (True, False):
        a, c = f.plan(s, w0 + 3.6), f.plan(s, w0)
        g = p.face(a, c) if look_south else p.face(c, a)
        blade_face(g.sub(0, g.L, 0.17))
    for y, t in ((9.2, 0.1), (6.0, 0.1)):
        p.b.beam(up(f.plan(s, 0.0), y), up(f.plan(s, w0 + 1.6), y), t, t, **BLACK)
    # Coffee shop sign under a long arm with a spear tip.
    s, w0 = 15.65, 0.35
    p.d.beam(up(f.plan(s, 0.0), 5.55), up(f.plan(s, 3.3), 5.55), 0.06, 0.06, **BLACK)
    cone_ = [f.plan(s, 3.3), f.plan(s, 3.62)]
    p.d.beam(up(cone_[0], 5.55), up(cone_[1], 5.55), 0.14, 0.03, **BLACK)
    for look_south in (True, False):
        a, c = f.plan(s, w0 + 2.4), f.plan(s, w0)
        g = (p.face(a, c) if look_south else p.face(c, a)).sub(0, 2.4, 0.11)
        coffee(g, look_south)


def flip(shape, W, on):
    return shapely.affinity.scale(shape, -1, 1, origin=(W / 2, 0)) if on else shape


def blade_face(g):
    """One side of the hotel sign, 3.6 m wide and 5.5 m high, foot 5.0 m above the frame's ground."""
    y, c = 5.35, 1.8
    navy, blue, cyan, white, tube = paint(20, 20, 24), paint(38, 100, 178), paint(56, 164, 206), paint(206, 206, 202), (255, 246, 236)
    bar = shapely.union_all([box(0, y + 0.1, 3.6, y + 1.05), shapely.affinity.scale(shapely.Point(c, y + 0.22).buffer(1.0, 6), 1.0, 0.24)])
    head = shapely.union_all([box(c - 0.40, y + 0.9, c + 0.40, y + 4.7), box(c - 0.5, y + 4.25, c + 0.5, y + 4.95), shapely.affinity.scale(shapely.Point(c, y + 4.95).buffer(0.5, 6), 0.86, 0.45)])
    body = bar.union(head)
    fins = lambda i: [(poly([(c + i * 0.40, y + 1.0), (c + i * 0.72, y + 1.0), (c + i * 0.52, y + 3.35), (c + i * 0.40, y + 3.45)]), cyan), (poly([(c + i * 0.72, y + 1.0), (c + i * 0.98, y + 1.0), (c + i * 0.68, y + 2.75), (c + i * 0.575, y + 2.75)]), blue)]
    everything = shapely.union_all([body, *[q for i in (-1, 1) for q, _ in fins(i)]])
    g.sheet(everything.buffer(0.07, join_style="mitre"), 0.0, -0.17, **blue)
    g.sheet(body.buffer(-0.01), 0.02, **white)
    g.sheet(body.buffer(-0.035, join_style="mitre"), 0.03, **navy)
    for i in (-1, 1):
        for q, look in fins(i):
            g.sheet(q.buffer(-0.02), 0.02, **look)
        g.sheet(shapely.union_all([shapely.LineString([(c + i * (0.40 + k * 0.105), y + 1.05), (c + i * (0.40 + k * 0.062), y + 3.3)]).buffer(0.012) for k in range(1, 3)]), 0.03, fine=True, **white)
    for k, ch in enumerate("LORRAINE"):
        h = y + 4.62 - k * 0.487
        g.text(ch, c, h, 0.31, 0.04, "cinzel", weight=900, color=(212, 210, 204), mat=PAINT, depth=0.0, curve=2, light=0.003, prog=WITH_LAMPS)
        g.text(ch, c, h, 0.31, 0.06, "cinzel", weight=900, fine=True, line=0.022, color=(255, 84, 52), mat=LAMP, light=1.6, prog=WITH_LAMPS, depth=0.0, curve=2)
    g.text("HOTEL", c, y + 0.28, 0.6, 0.04, "cinzel", weight=900, wide=3.2, color=(212, 210, 204), mat=PAINT, depth=0.0, curve=2, light=0.003, prog=WITH_LAMPS)
    g.text("HOTEL", c, y + 0.28, 0.6, 0.08, "cinzel", weight=900, wide=3.2, fine=True, line=0.026, color=(255, 246, 236), mat=LAMP, light=1.6, prog=WITH_LAMPS, depth=0.0, curve=3)
    line = everything.buffer(0.12, join_style="round", quad_segs=2).exterior
    q = np.array(line.simplify(0.03).coords)
    g.d.tube(g.at(q[:, 0], q[:, 1], 0.08), 0.016, sides=5, caps=False, color=tube, mat=LAMP, light=1.4, prog=WITH_LAMPS)


def coffee(g, mirrored):
    """One side of the coffee shop sign: black over red, with stepped fins at the outer end."""
    y, W = 3.75, 2.4
    black, teal, red = paint(20, 20, 22), paint(96, 186, 176), paint(176, 38, 40)
    put = lambda q: flip(q, W, mirrored)
    upper = box(0.05, y + 0.66, 1.78, y + 1.56).union(shapely.Point(1.62, y + 1.40).buffer(0.16, 4))
    g.sheet(put(upper), 0.0, -0.11, **teal)
    g.sheet(put(upper.buffer(-0.05)), 0.02, **black)
    lower = box(0.0, y, 2.22, y + 0.62).union(shapely.Point(2.2, y + 0.31).buffer(0.3, 5))
    g.sheet(put(lower), 0.0, -0.11, **red)
    g.sheet(put(shapely.union_all([box(1.98, y + 0.08 + k * 0.125, 2.42, y + 0.15 + k * 0.125) for k in range(4)])), 0.03, 0.0, fine=True, **teal)
    for k, (x, h, look) in enumerate(((1.80, 1.28, paint(206, 196, 164)), (1.93, 1.06, paint(204, 150, 130)))):
        g.sheet(put(box(x, y + 0.66, x + 0.12, y + h)), 0.0, -0.11, **look)
    m = put(shapely.Point(0.92, 0)).x
    for words, h, cap in (("COFFEE", 1.16, 0.28), ("SHOP", 0.76, 0.28)):
        g.text(words, m, y + h, cap, 0.03, "jost", weight=700, color=(210, 208, 200), mat=PAINT, depth=0.0, curve=2, wide=1.5, light=0.003, prog=WITH_LAMPS)
        neon(g, words, m, y + h, cap, (255, 246, 236), 1.6, "jost", out=0.1, tube=0.013, wide=1.5, curve=2, prog=WITH_LAMPS)
    m = put(shapely.Point(1.0, 0)).x
    for words, h in (("CHICKEN STEAK", 0.37), ("SEA FOOD", 0.1)):
        g.text(words, m, y + h, 0.17, 0.03, "jost", weight=700, fine=True, color=(212, 208, 200), mat=PAINT, depth=0.02, curve=2, wide=1.85, light=0.003, prog=WITH_LAMPS)


@landmark("lorraine", "lorraine")
def lorraine(p):
    long_ = wings(p)
    # Railings of the gallery, open where the stairs arrive.
    e = GALLERY
    rail(p.d, (1.75, -9.1), (1.75, -8.5), DECK)
    rail(p.d, (1.75, -7.55), e[1], DECK)
    rail(p.d, e[1], e[2], DECK)
    rail(p.d, e[2], e[3], DECK)
    rail(p.d, e[3], far(11.45, -1.35), DECK)
    rail(p.d, far(12.45, -1.35), far(42.15, -1.35), DECK)
    stairs_of(p)
    wreath(p.d, p.face((0, 0), (13.25, 0)), 12.42, 4.72, 1.35 + 0.2)
    court(p)
    lobby(p)
    museum(p)
    hotel(p)
    p.place([(0, -9.1), (2.0, -9.1), (2.0, -1.4), (14.7, -1.4), (14.7, 0.7), far(43.4, -1.4), far(43.4, 7.0), far(6.2, 7.0), (9.2, 4.0), (0, 0.5)], EAVE, basis="measured")
    p.place([(-30.0, -8.6), (-23.2, -9.2), (-23.2, -12.9), (-7.3, -12.9), (-0.1, -9.0), (-0.1, 0.6), (9.0, 4.2), far(6.0, 7.2), far(41.0, 7.2), (48.5, 19.2), (42.3, 33.4), (-6.6, 33.4), (-6.6, 28.4), (-29.8, 28.4)], 11.1, id="ncrm", basis="measured")
    p.place([(-43.4, -20.42), (-8.4, -20.42), (-7.3, -12.95), (-43.0, -12.5)], 8.35, id="lorraine_hotel")
    assert long_.L > 38


@landmark("lorraine_sign", "lorraine")
def sign(p):
    """The motel sign at the south tip of the lawn, 9.4 m high, the same on both sides. u runs across it."""
    aqua = paint(98, 184, 164)
    x = 0.755
    y0 = p.low(0, 0)
    for i in (-1, 1):
        p.b.box(up((i * x, 0), y0 + 3.9), (0.34, 8.9, 0.34), skip=("-y",), **aqua)
    p.b.box(up((0, 0), y0 + 8.2), (2 * x - 0.34, 0.3, 0.34), skip=("-x", "+x"), **aqua)
    arrow = poly([(0.69, 9.42), (-0.43, 7.93), (0.44, 7.28), (0.22, 7.93)])
    oval = shapely.affinity.scale(shapely.Point(0, 6.78).buffer(1.0, 12), 1.52, 0.42)
    discs = [shapely.Point((k - 2) * 0.785, 5.62).buffer(0.44, 8) for k in range(5)]
    board = box(-1.24, 3.83, 1.24, 4.95)
    lens = shapely.union_all([a.intersection(c) for a, c in zip(discs, discs[1:])])
    mesh = box(-x + 0.17, 1.7, x - 0.17, 3.82).difference(shapely.affinity.scale(shapely.Point(0, 3.84).buffer(1.0, 10), 0.585, 0.52)).difference(shapely.affinity.scale(shapely.Point(0, 1.68).buffer(1.0, 10), 0.585, 0.42))
    for turn in (False, True):
        o = Face(p.b, p.d, (0, 0), (1, 0)) if not turn else Face(p.b, p.d, (0, 0), (-1, 0))
        put = lambda q, m=turn: shapely.affinity.translate(shapely.affinity.scale(q, -1, 1, origin=(0, 0)) if m else q, 0, y0)
        o.sheet(put(arrow), 0.17, -0.02, side=tone(paint(176, 30, 34), 0.7), **paint(182, 32, 36))
        o.sheet(put(arrow.buffer(-0.13).exterior.buffer(0.012, quad_segs=1)), 0.2, fine=True, color=(255, 236, 226), mat=LAMP, light=1.2, prog=WITH_LAMPS)
        o.sheet(put(oval), 0.24, -0.02, side=BLACK, **BLACK)
        o.sheet(put(oval.buffer(-0.035)), 0.25, color=(222, 186, 30), mat=PAINT, light=0.006, prog=WITH_LAMPS)
        o.text("Lorraine", 0.0, y0 + 6.62, 0.42, 0.26, "lobster", wide=2.3, fine=True, color=(22, 22, 22), mat=PAINT, depth=0.0, curve=4)
        whole = shapely.union_all(discs)
        o.sheet(put(whole.buffer(0.03, 3).simplify(0.006)), 0.24, -0.02, side=BLACK, **BLACK)
        o.sheet(put(whole.difference(lens)), 0.25, color=(206, 205, 198), mat=PAINT, light=0.008, prog=WITH_LAMPS)
        o.sheet(put(lens), 0.255, color=(70, 164, 146), mat=PAINT, light=0.005, prog=WITH_LAMPS)
        for d in discs:
            o.sheet(put(d.buffer(0.03).exterior.buffer(0.012, quad_segs=1)), 0.262, fine=True, **BLACK)
        for k, ch in enumerate("MOTEL"):
            o.text(ch, (k - 2) * 0.785, y0 + 5.62 - 0.235, 0.47, 0.262, "roboto-slab", weight=800, color=(188, 34, 38), mat=PAINT, depth=0.0, curve=3)
        o.sheet(put(board), 0.2, -0.02, side=BLACK, **BLACK)
        o.sheet(put(board.buffer(-0.06, join_style="mitre")), 0.21, color=(204, 202, 190), mat=PAINT, light=0.009, prog=WITH_LAMPS)
        o.blocks([(-1.18, 1.18, y0 + 4.0 + k * 0.125, y0 + 4.008 + k * 0.125) for k in range(8)], 0.215, faces="f", fine=True, color=(90, 90, 86), mat=PAINT)
        for words, h in (("I HAVE", 4.70), ("A", 4.48), ("DREAM", 4.24), ("MLK", 4.0)):
            o.text(words, 0.0, y0 + h, 0.165, 0.22, "archivo-black", spacing=0.03, color=(26, 26, 26), mat=PAINT, depth=0.0, curve=2)
        o.sheet(put(mesh), 0.04, color=(112, 178, 160), mat=LATTICE)
    # Dark green wedge at its foot, with a plate on the slanted side.
    q = [(-0.66, -0.62), (0.66, -0.62), (0.56, 0.62), (-0.56, 0.62)]
    lo, hi = [up(c, y0 - 0.3) for c in q], [up((c[0] * 0.9, 0.12 if c[1] < 0 else 0.3), y0 + 0.62) for c in q]
    p.b.flat([*lo, *hi], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], **paint(34, 74, 60))
    p.place([(-2.0, -0.35), (2.0, -0.35), (2.0, 0.35), (-2.0, 0.35)], y0 + 9.4, basis="measured")
