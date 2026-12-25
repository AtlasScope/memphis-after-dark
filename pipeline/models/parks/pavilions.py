"""The two log-walled pavilions of Tom Lee Park (kiosk and restrooms), the timber terrace by the river walk and the tables.

Scene coordinates through a Site. Plans were read from the aerial picture of June 2025 and corrected for its lean; wall
heights were estimated from people in the architects' photographs.
"""
from .kit import *

RUST, RUST_DARK = (88, 52, 41), (66, 41, 34)
COPING = (62, 64, 66)
WARM, INSIDE = (178, 132, 84), (166, 122, 78)


def curve(line, n=2):
    """Rounds a hand-read polyline but keeps its ends."""
    p = np.asarray(line, float)
    for _ in range(n):
        p = np.concatenate([p[:1], np.stack([p[:-1] * 0.75 + p[1:] * 0.25, p[:-1] * 0.25 + p[1:] * 0.75], 1).reshape(-1, 2), p[-1:]])
    return shapely.LineString(p)


def at(line, s):
    """Point and unit direction at s metres along a line."""
    a, c = [np.array(line.interpolate(np.clip(q, 0, line.length)).coords[0]) for q in (s - 0.3, s + 0.3)]
    return np.array(line.interpolate(s).coords[0]), (c - a) / np.linalg.norm(c - a)


def log(b, foot, top, r, seed, sides=6, segs=2):
    """A debarked trunk, never quite straight."""
    rng = np.random.default_rng(seed)
    foot, top = np.asarray(foot, float), np.asarray(top, float)
    n = segs + 1
    axis = np.linspace(foot, top, n)
    axis[1:-1] += np.array([rng.uniform(-0.04, 0.04), 0, rng.uniform(-0.04, 0.04)])
    rad = r * np.linspace(1.12, 0.92, n) * (1 + rng.uniform(-0.05, 0.05, n))
    a0 = rng.uniform(0, 6.28)
    ang = a0 + np.arange(sides + 1) * 2 * np.pi / sides
    ring = np.stack([np.cos(ang), np.zeros(sides + 1), np.sin(ang)], 1)
    pos = np.concatenate([axis[k] + ring * rad[k] * (1 + 0.08 * np.sin(ang * 2 + k))[:, None] for k in range(n)])
    nrm = np.tile(ring, (n, 1))
    L = np.linalg.norm(top - foot)
    uv = np.concatenate([np.stack([PEELED + (ang - a0) * r, np.full(sides + 1, 7.0 * (seed % 90) + L * k / segs)], 1) for k in range(n)])
    tri = []
    for k in range(segs):
        for i in range(sides):
            p, q = k * (sides + 1) + i, (k + 1) * (sides + 1) + i
            tri += [(p, q, q + 1), (p, q + 1, p + 1)]
    warm = rng.uniform(0, 1)
    col = np.array(LOG) * rng.uniform(0.78, 1.16) * (np.array([1, 1, 1]) * (1 - warm) + np.array([1.08, 0.95, 0.80]) * warm)
    b.add(pos, nrm, tri, color=np.clip(col, 0, 255), mat=MIRROR, uv=uv)
    c = np.concatenate([[top], pos[-(sides + 1):]])
    b.add(c, np.tile([0, 1.0, 0], (len(c), 1)), [(0, i + 2, i + 1) for i in range(sides)], color=np.clip(col * 1.15, 0, 255), mat=MATTE)


def patch(b, v, nu, nv, uv=None, **kw):
    """A face cut into nu by nv parts, so that light can fall off across it."""
    v = np.array([np.asarray(q, float) for q in v])
    uv = np.array(uv if uv is not None else [(0, 0), (np.linalg.norm(v[1] - v[0]), 0), (np.linalg.norm(v[1] - v[0]), np.linalg.norm(v[2] - v[1])), (0, np.linalg.norm(v[2] - v[1]))], float)
    on = lambda q, s, t: (q[0] * (1 - s) + q[1] * s) * (1 - t) + (q[3] * (1 - s) + q[2] * s) * t
    for i in range(nu):
        for j in range(nv):
            st = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]
            quad(b, [on(v, *q) for q in st], uv=[on(uv, *q) for q in st], **kw)


def boards(b, v, way, light, rng, color, m=3, width=0.28):
    """A lined face, its boards running from the first edge of v to the third and looking towards `way`. Every board has its
    own shade by day and by night: light from lamps knows no grain, so without them a lit wall is one flat glow."""
    v = np.array([np.asarray(q, float) for q in v])
    on = lambda s, t: (v[0] * (1 - s) + v[1] * s) * (1 - t) + (v[3] * (1 - s) + v[2] * s) * t
    long = np.linalg.norm(v[3] - v[0])
    n = max(1, int(round(np.linalg.norm(v[1] - v[0]) / width)))
    for i in range(n):
        shade = rng.uniform(0.80, 1.12)
        tint = np.clip(np.array(color) * shade * np.array([1, 1 + rng.uniform(-0.04, 0.03), 1 + rng.uniform(-0.10, 0.06)]), 0, 255)
        s0, s1 = (i + 0.025) / n, (i + 0.975) / n
        for j in range(m):
            t0, t1 = j / m, (j + 1) / m
            toward(b, [on(s0, t0), on(s1, t0), on(s1, t1), on(s0, t1)], way, uv=[(long * t0, 0.005), (long * t0, 0.135), (long * t1, 0.135), (long * t1, 0.005)], color=tint, mat=WOOD, light=lambda p: light(p) * shade**1.6)


def pavilion(b, f, site, front, back, slot, court, seed, room=6.2):
    """front, back: wall lines from the wide, open end to the narrow one, front on the side of the river.

    slot: metres along the front where the way in to the open court is; court: its extent along and across, 0 to 1.
    """
    F, B = curve(front), curve(back)
    mid = (np.array(F.interpolate(0.5, normalized=True).coords[0]) + np.array(B.interpolate(0.5, normalized=True).coords[0])) / 2
    y0 = ground(mid)
    rng = np.random.default_rng(seed)
    high = lambda t: 4.35 - 1.25 * t ** 0.8
    H = lambda line, s: high(s / line.length)
    spot = lambda t, w: at(F, t * F.length)[0] * (1 - w) + at(B, t * B.length)[0] * w
    lamps = [np.array(site.p(*spot(0.10 + k * 0.05, 0.3 + 0.2 * k), y0 + high(0.1) - 0.86)) for k in range(3)]

    def shine(color):
        """Light of the three lamps in the ceiling on a surface of this colour."""
        return lambda v: lit(color, 1) * (0.07 + sum(0.75 / (1 + ((v - q) ** 2).sum(1) / 1.9) for q in lamps))

    for line, out in ((F, 1), (B, -1)):  # which side is outside, seen walking from the open end
        s = 0.16
        k = 0
        while s < line.length:
            r = rng.uniform(0.155, 0.215)
            p, d = at(line, s)
            o = np.array([-d[1], d[0]]) * out
            if not (out == 1 and slot[0] < s < slot[1]):
                h = H(line, s) - 0.09
                foot, top = p + o * (0.50 + rng.uniform(-0.03, 0.03)), p + o * 0.25
                log(f, site.p(*foot, y0 - 0.3), site.p(*(top + rng.uniform(-0.03, 0.03, 2)), y0 + h), r, seed * 100 + k)
            s += r * 1.93
            k += 1
        # What closes the wall behind the logs: from afar it stands for them. Then the logs seen from inside the room
        n = 14
        t = np.linspace(0, line.length, n)
        for a, c in zip(t, t[1:]):
            p, q = at(line, a)[0], at(line, c)[0]
            if out == 1 and a < slot[1] and c > slot[0]:
                continue
            v = [site.p(*p, y0 - 0.2), site.p(*q, y0 - 0.2), site.p(*q, y0 + H(line, c) - 0.1), site.p(*p, y0 + H(line, a) - 0.1)]
            warm = c < room + 0.8
            patch(b, v, 1, 1, both=True, uv=[(0, 0), (0, c - a), (3.6, c - a), (3.6, 0)], color=(40, 33, 27), mat=WOOD)
            o, g = (np.array([-d[1], d[0]]) * out for d in (at(line, a)[1], at(line, c)[1]))
            skin = [site.p(*(p + o * 0.40), y0 - 0.2), site.p(*(q + g * 0.40), y0 - 0.2), site.p(*(q + g * 0.16), y0 + H(line, c) - 0.1), site.p(*(p + o * 0.16), y0 + H(line, a) - 0.1)]
            toward(b, skin, (o[0], 0, -o[1]), uv=[(PEELED + a, 0), (PEELED + c, 0), (PEELED + c, 3.4), (PEELED + a, 3.4)], color=np.array(LOG) * 0.80, mat=MIRROR, ao=0.85)
            if warm:
                (p, d), (q, e) = at(line, a), at(line, c)
                i, j = np.array([d[1], -d[0]]) * out * 0.03, np.array([e[1], -e[0]]) * out * 0.03
                boards(b, [site.p(*(p + i), y0), site.p(*(q + j), y0), site.p(*(q + j), y0 + H(line, c) - 0.1), site.p(*(p + i), y0 + H(line, a) - 0.1)], (i[0], 0, -i[1]), shine(INSIDE), rng, INSIDE)
        # Steel coping
        t = np.linspace(0, line.length, 22)
        P = [at(line, x) for x in t]
        for i in range(21):
            (p, d), (q, e) = P[i], P[i + 1]
            o, g = np.array([-d[1], d[0]]) * out, np.array([-e[1], e[0]]) * out
            ha, hc = y0 + H(line, t[i]), y0 + H(line, t[i + 1])
            i0, i1, o0, o1 = p - o * 0.16, q - g * 0.16, p + o * 0.56, q + g * 0.56
            order = 1 if out == 1 else -1
            quad(b, [site.p(*x, y) for x, y in ((i0, ha + 0.10), (i1, hc + 0.10), (o1, hc + 0.10), (o0, ha + 0.10))][::order], color=COPING, mat=PAINT)
            quad(b, [site.p(*x, y) for x, y in ((o1, hc - 0.05), (o0, ha - 0.05), (o0, ha + 0.10), (o1, hc + 0.10))][::order], color=COPING, mat=PAINT)
            quad(b, [site.p(*x, y) for x, y in ((i0, ha - 0.45), (i1, hc - 0.45), (i1, hc + 0.10), (i0, ha + 0.10))][::order], color=COPING, mat=PAINT, ao=0.8)
        # The square ends of the coping
        for (p, d), h in ((P[0], H(line, 0)), (P[-1], H(line, line.length))):
            o = np.array([-d[1], d[0]]) * out
            quad(b, [site.p(*(p + o * w), y0 + h + z) for w, z in ((-0.16, -0.45), (0.56, -0.05), (0.56, 0.10), (-0.16, 0.10))], both=True, color=COPING, mat=PAINT)
    # Roof of brown gravel a foot below the walls, with the open court cut out of it
    both = lambda t, w: at(F, t * F.length)[0] * (1 - w) + at(B, t * B.length)[0] * w
    c0, c1, w0, w1 = court
    ts = sorted({0.0, 0.03, c0, c1, 1.0, *np.linspace(0.1, 0.9, 7)})
    low = 0.38
    for a, c in zip(ts, ts[1:]):
        spans = [(0, w0), (w1, 1)] if c0 - 1e-6 <= a and c <= c1 + 1e-6 else [(0, 1)]
        for wa, wb in spans:
            v = [site.p(*both(a, wa), y0 + high(a) - low), site.p(*both(a, wb), y0 + high(a) - low), site.p(*both(c, wb), y0 + high(c) - low), site.p(*both(c, wa), y0 + high(c) - low)]
            if np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))[1] < 0:
                v = v[::-1]
            quad(b, v, color=(94, 78, 62), mat=MATTE)
            if wa == 0 and wb == 1:
                under = [np.array(x) - [0, 0.45, 0] for x in v][::-1]
                warm = c < 0.42
                quad(b, under, uv=[(0, 0), (0, 5), (c * 24 - a * 24, 5), (c * 24 - a * 24, 0)], color=(70, 50, 36), mat=WOOD)
                if warm:
                    x = [q - [0, 0.03, 0] for q in under]
                    if abs(np.linalg.norm(x[1] - x[0])) > abs(np.linalg.norm(x[2] - x[1])):
                        x = x[1:] + x[:1]
                    boards(b, x, (0, -1, 0), shine(WARM), rng, WARM, m=5)
    ring = [both(c0, w0), both(c1, w0), both(c1, w1), both(c0, w1)]
    for (p, ta), (q, tb) in zip(zip(ring, (c0, c1, c1, c0)), zip(ring[1:] + ring[:1], (c1, c1, c0, c0))):
        quad(b, [site.p(*p, y0), site.p(*q, y0), site.p(*q, y0 + high(tb) + 0.05), site.p(*p, y0 + high(ta) + 0.05)], both=True, color=(98, 58, 44), mat=PAINT, ao=lambda v: np.clip(0.35 + (v[:, 1] + site.y - y0) * 0.16, 0, 1))
    # Way in through the front
    for s in slot:
        p, d = at(F, s)
        o = np.array([-d[1], d[0]])
        h = H(F, s)
        quad(b, [site.p(*(p + o * 0.3), y0), site.p(*(p - o * 2.4), y0), site.p(*(p - o * 2.4), y0 + h - 0.1), site.p(*(p + o * 0.3), y0 + h - 0.1)], both=True, color=RUST_DARK, mat=PAINT, ao=0.6)
    # The open end: a box of rusted steel between the walls, the lit room under it and glass doors folded aside
    fa, ba = both(0, 0.0), both(0, 1.0)
    d = at(F, 0)[1]
    for x0, x1 in ((-0.12, 0.42),):
        p, q = fa + d * x0, ba + d * x0
        r, s = fa + d * 1.6, ba + d * 1.6
        top, bot = y0 + high(0) - 0.30, y0 + high(0) - 0.95
        quad(b, [site.p(*p, bot), site.p(*q, bot), site.p(*q, top), site.p(*p, top)], both=True, color=RUST, mat=PAINT)
        quad(b, [site.p(*p, top), site.p(*q, top), site.p(*s, top), site.p(*r, top)], both=True, color=RUST, mat=PAINT)
        quad(b, [site.p(*p, bot), site.p(*r, bot), site.p(*s, bot), site.p(*q, bot)], both=True, color=RUST, mat=PAINT, light=lit(RUST, 0.25))
    tr = room / F.length
    p, q = both(tr, 0.02), both(tr, 0.98)
    span = float(np.linalg.norm(q - p))
    h = high(tr) - 0.8
    patch(b, [site.p(*p, y0), site.p(*q, y0), site.p(*q, y0 + h), site.p(*p, y0 + h)], 1, 1, both=True, color=(40, 33, 27), mat=WOOD)
    d = d * 0.04  # the room lies before this wall, towards the open end
    boards(b, [site.p(*(p - d), y0), site.p(*(q - d), y0), site.p(*(q - d), y0 + h), site.p(*(p - d), y0 + h)], (-d[0], 0, d[1]), shine(INSIDE), rng, INSIDE)
    p, q = both(0.02, 0.03), both(0.02, 0.97)
    r, s = both(tr, 0.03), both(tr, 0.97)
    patch(b, [site.p(*p, y0 + 0.07), site.p(*q, y0 + 0.07), site.p(*s, y0 + 0.07), site.p(*r, y0 + 0.07)][::-1], 5, 4, both=True, color=(170, 160, 146), mat=CONCRETE, light=shine((170, 160, 146)))
    # Counter of brushed steel, and the doors
    m = both(tr * 0.72, 0.62)
    w = (q - p) / np.linalg.norm(q - p)
    head = float(np.degrees(np.arctan2(w[0], w[1])))
    c = MeshBuilder("counter")
    c.box((0, 0.55, 0), (0.8, 1.05, 2.9), color=(150, 154, 156), mat=METAL)
    c.box((0, 1.10, 0), (0.95, 0.05, 3.05), color=(190, 186, 178), mat=STONE)
    c.box((-0.6, 0.45, -1.1), (0.05, 0.9, 0.6), yaw=0.2, color=(30, 32, 34))
    place(f, c, *m, y0 + 0.07, head, site)
    for k in range(5):
        g = both(0.05 + 0.006 * k, 0.05 + 0.028 * k)
        door = MeshBuilder("door")
        door.box((0, 1.35, 0), (0.05, 2.7, 0.06), color=(34, 36, 40), mat=PAINT)
        door.box((0, 1.35, -0.45), (0.012, 2.6, 0.85), color=(120, 132, 136), mat=GLASS)
        place(f, door, *g, y0 + 0.07, head + 90 + (18 if k % 2 else -18), site)
    for q in lamps:
        f.lathe([(0.0, -0.02), (0.07, 0.0)], center=q, sides=8, color=(255, 214, 160), mat=LAMP, light=14.0)
    return y0


EAST = dict(front=[(-205.2, -853.0), (-201.6, -853.5), (-194.5, -854.9), (-188.0, -857.7), (-181.9, -861.3)],
            back=[(-206.3, -860.3), (-198.0, -861.0), (-191.0, -862.4), (-184.0, -864.8)], slot=(14.2, 16.4), court=(0.56, 0.70, 0.22, 0.74), seed=11)
WEST = dict(front=[(-237.7, -871.0), (-226.6, -863.5), (-217.3, -861.0), (-214.4, -861.6)],
            back=[(-228.8, -877.2), (-220.9, -869.6), (-213.3, -865.0)], slot=(14.0, 16.2), court=(0.52, 0.72, 0.22, 0.76), seed=23)


def lounger(length):
    """The wedge on the terrace: a flat top to sit on and a long sloping back towards the river (own -x)."""
    b = MeshBuilder("lounger")
    sec = [(-1.55, 0.02), (-0.45, 0.88), (0.35, 0.88), (0.35, 0.02)]
    for (xa, ya), (xb, yb) in zip(sec, sec[1:]):
        w = float(np.hypot(xb - xa, yb - ya))
        L = length
        quad(b, [(xa, ya, L / 2), (xb, yb, L / 2), (xb, yb, -L / 2), (xa, ya, -L / 2)], color=DECK, mat=WOOD, uv=[(0, 0), (w, 0), (w, L), (0, L)])
    quad(b, [(x, y, L / 2) for x, y in sec][::-1], color=(120, 98, 78), mat=WOOD, uv=[(0, 1.9), (0.9, 1.9), (0.9, 1.1), (0, 0)])
    quad(b, [(x, y, -L / 2) for x, y in sec], color=(120, 98, 78), mat=WOOD, uv=[(0, 0), (0.9, 1.1), (0.9, 1.9), (0, 1.9)])
    return b


def terrace(b, f, site):
    """Raised timber terrace beside the river walk with two loungers and broad steps at its south end."""
    ring = [(-213.3, -820.0), (-208.9, -821.8), (-215.6, -833.6), (-214.2, -840.6), (-228.0, -840.7), (-222.6, -838.9)]
    y0 = ground((-215, -831))
    h = 0.42
    g = shapely.Polygon(ring)
    turn = np.radians(60)
    c, s = np.cos(turn), np.sin(turn)
    b.prism(shapely.Polygon(site.ring(ring)), y0 + h - site.y - 0.02, y0 + h - site.y, color=DECK, mat=WOOD)
    r = ccw(ring)
    for p, q in zip(r, np.roll(r, -1, 0)):
        L = float(np.linalg.norm(q - p))
        quad(b, [site.p(*p, y0 - 0.2), site.p(*q, y0 - 0.2), site.p(*q, y0 + h), site.p(*p, y0 + h)], uv=[(0, 0), (0, L), (h + 0.2, L), (h + 0.2, 0)], color=(112, 92, 74), mat=WOOD)
    # Two steps along the south side
    for k in range(2):
        a, e = np.array([-228.0, -840.7]), np.array([-214.2, -840.6])
        o = np.array([0, -1.0])
        t = h - 0.14 * (k + 1)
        p, q = a + o * 0.42 * k, e + o * 0.42 * k
        quad(b, [site.p(*(p + o * 0.42), y0 + t), site.p(*(q + o * 0.42), y0 + t), site.p(*q, y0 + t), site.p(*p, y0 + t)], uv=[(0, 0), (13.8, 0), (13.8, 0.42), (0, 0.42)], color=DECK, mat=WOOD)
        quad(b, [site.p(*(p + o * 0.42), y0 + t - 0.14), site.p(*(q + o * 0.42), y0 + t - 0.14), site.p(*(q + o * 0.42), y0 + t), site.p(*(p + o * 0.42), y0 + t)], uv=[(0, 0), (13.8, 0), (13.8, 0.14), (0, 0.14)], color=(104, 86, 70), mat=WOOD)
    way = np.degrees(np.arctan2(-222.6 + 213.3, -838.9 + 820.0)) % 360
    for t, L in ((0.27, 8.0), (0.74, 8.4)):
        m = np.array([-213.3, -820.0]) * (1 - t) + np.array([-222.6, -838.9]) * t + np.array([0.90, -0.44]) * 0.75
        place(b, lounger(L), *m, y0 + h, way + 180, site)
    for e, n, t, col in ((-213.0, -825.6, 250, (196, 70, 34)), (-214.2, -827.4, 215, (196, 70, 34)), (-217.4, -839.4, 330, (170, 40, 44)), (-219.4, -839.6, 20, (170, 40, 44))):
        place(f, adirondack(col), e, n, y0 + h, t, site)


def picnic(length=2.4, top=(206, 204, 198), legs=(60, 62, 64)):
    """Table with two fixed benches."""
    b = MeshBuilder("picnic")
    b.box((0, 0.74, 0), (0.78, 0.05, length), color=top, mat=PAINT)
    for s in (-1, 1):
        b.box((s * 0.66, 0.44, 0), (0.28, 0.045, length), color=top, mat=PAINT)
        b.beam((s * 0.06, 0.72, length * 0.32), (s * 0.62, 0.0, length * 0.32), 0.06, 0.05, up=(0, 0, 1), color=legs, mat=PAINT)
        b.beam((s * 0.06, 0.72, -length * 0.32), (s * 0.62, 0.0, -length * 0.32), 0.06, 0.05, up=(0, 0, 1), color=legs, mat=PAINT)
        b.beam((-0.66, 0.42, s * length * 0.32), (0.66, 0.42, s * length * 0.32), 0.05, 0.04, color=legs, mat=PAINT)
    return b


def long_table(length, stools=True, color=(186, 48, 44)):
    """Communal table with red stools down both sides."""
    b = MeshBuilder("table")
    b.box((0, 0.90, 0), (0.95, 0.07, length), color=(208, 204, 194), mat=CONCRETE)
    for z in np.linspace(-length / 2 + 0.7, length / 2 - 0.7, max(2, int(length / 2.4))):
        b.box((0, 0.44, z), (0.5, 0.86, 0.10), color=(70, 72, 74), mat=PAINT)
    if stools:
        for k, z in enumerate(np.arange(-length / 2 + 0.45, length / 2 - 0.2, 0.78)):
            for s in (-1, 1):
                x, dz = s * (0.78 + 0.07 * ((k * 5 + s) % 3)), 0.06 * ((k * 7) % 3)
                b.lathe([(0.17, 0.59), (0.17, 0.62), (0.0, 0.62)], center=(x, 0, z + dz), sides=8, color=color, mat=PAINT)
                for a in (0.6, 2.2, 3.7, 5.3):
                    b.beam((x + 0.11 * np.cos(a), 0.60, z + dz + 0.11 * np.sin(a)), (x + 0.21 * np.cos(a), 0.0, z + dz + 0.21 * np.sin(a)), 0.022, 0.022, up=(0, 0, 1), color=color, mat=PAINT)
    return b


def cafe_set(color=(40, 92, 92)):
    """Round steel table with four chairs."""
    b = MeshBuilder("cafe")
    kw = dict(color=color, mat=PAINT)
    b.lathe([(0.46, 0.71), (0.46, 0.74), (0.0, 0.74)], sides=14, **kw)
    b.tube([(0, 0, 0), (0, 0.72, 0)], 0.035, sides=6, **kw)
    b.lathe([(0.26, 0.0), (0.24, 0.03), (0.0, 0.05)], sides=10, **kw)
    for k in range(4):
        a = k * np.pi / 2 + 0.4 + 0.12 * k
        c, s = np.cos(a), np.sin(a)
        R = lambda x, y, z: (c * (0.74 + x) - s * z, y, s * (0.74 + x) + c * z)
        b.flat([R(-0.2, 0.45, -0.2), R(-0.2, 0.45, 0.2), R(0.2, 0.45, 0.2), R(0.2, 0.45, -0.2)], [(0, 1, 2, 3), (3, 2, 1, 0)], **kw)
        b.flat([R(0.2, 0.52, -0.2), R(0.2, 0.52, 0.2), R(0.27, 0.84, 0.19), R(0.27, 0.84, -0.19)], [(0, 1, 2, 3), (3, 2, 1, 0)], **kw)
        for x in (-0.18, 0.2):
            for z in (-0.18, 0.18):
                b.beam(R(x, 0.45, z), R(x * 1.15, 0, z * 1.15), 0.022, 0.022, up=(0.3, 0, 0.9), **kw)
    return b


def grill():
    """Outdoor kitchen block between the pavilions: rusted steel box, steel worktop, two covered grills."""
    b = MeshBuilder("grill")
    b.box((0, 0.45, 0), (0.95, 0.9, 3.4), color=RUST, mat=PAINT)
    b.box((0, 0.93, 0), (1.05, 0.05, 3.5), color=(168, 170, 170), mat=METAL)
    for z in (-0.9, 0.9):
        b.lathe([(0.34, 0.0), (0.33, 0.12), (0.22, 0.26), (0.0, 0.31)], center=(0, 0.95, z), sides=12, color=(178, 182, 184), mat=METAL)
    return b


def bin_():
    b = MeshBuilder("bin")
    b.lathe([(0.27, 0.0), (0.27, 0.92), (0.22, 1.0), (0.0, 1.03)], sides=12, color=(150, 152, 150), mat=PAINT)
    b.box((0.2, 0.82, 0), (0.16, 0.14, 0.3), color=(20, 22, 24))
    return b


def build(site):
    b, f = MeshBuilder("pavilions"), MeshBuilder("pavilions-fine")
    ye = pavilion(b, f, site, **EAST)
    yw = pavilion(b, f, site, **WEST)
    terrace(b, f, site)
    place(f, grill(), -210.8, -855.9, ye, 100, site)
    place(f, grill(), -211.4, -871.2, yw, 40, site)
    for e, n, t, L in ((-239.6, -861.6, 336, 7.6), (-243.4, -868.2, 330, 6.4)):
        place(f, long_table(L), e, n, ground((e, n)) + 0.05, t, site)
    for e, n in ((-242.8, -888.0), (-246.0, -892.4), (-241.2, -894.0), (-245.2, -899.0), (-243.0, -902.6), (-200.6, -835.4), (-197.2, -841.0), (-200.8, -845.4), (-195.8, -834.6)):
        place(f, cafe_set(((40, 92, 92), (150, 40, 38), (52, 56, 58))[int(abs(e * 3)) % 3]), e, n, ground((e, n)) + 0.05, (e * 37) % 90, site)
    for e, n in ((-229.6, -842.8), (-209.6, -851.6), (-232.0, -879.8), (-190.5, -851.2), (-248.6, -905.6)):
        place(f, bin_(), e, n, ground((e, n)) + 0.03, (e * 53) % 360, site)
    return b, f
