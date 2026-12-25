"""FedExForum with its plaza, its garage and the museum building beside it.

Masses, the dome and the step of the ribs: 2017 lidar. Bays, bands and signs: published photographs, their cameras found
from the lidar so that the walls could be straightened and measured. Dome lettering and the east wall: June 2025 aerial.
What no photograph shows, the south side and the yard, is kept plain.
"""
import figures
from cars import rows as standing
from lamps import Lamps, overhead, shine
from kit import *
from offices import decks

C, R = np.array([28.35, 4.46]), 66.0  # middle and radius of the drum
RIBS = [6.0 + 10 * k for k in range(36)]
IRON = (58, 54, 50)
CLAY = {"color": (140, 88, 72), "mat": BRICK}
PALE = (204, 206, 204)
RED = [(140, 58, 48), (126, 52, 48), (152, 64, 50), (166, 72, 52), (112, 50, 48), (146, 72, 62), (134, 62, 56)]
FED, EX, FORUM = (150, 120, 255), (255, 104, 24), (30, 130, 255)
WARM = (255, 206, 146)
FRONT = np.array([(-61.5, 68.0), (-83.7, 14.2)])  # edge of the sail roof, north to south
OUT = np.array([-0.9244, 0.3814])  # from there towards Beale and Third
STAIR = [(-50.6, -15.6), (-30.3, -24.3), (-27.1, -16.8), (-47.3, -8.0)]
BESIDE = [(-54.3, -25.5), (-32.2, -35.4), (-27.9, -25.6), (-49.9, -15.7)]
SOUTH = [(-25.3, -57.4), (17.2, -76.0), (24.0, -60.0), (-19.0, -41.0)]
STEP = [(-25.5, 53.0), (-36.4, 58.6), (-32.3, 66.2)]  # where the hall's roof steps down to the room beside the terrace
WEST = [(-82.2, 13.2), (-88.0, -9.9), (-54.6, -25.0), (-36.0, -20.0), (-36.0, 10.0)]


def dome(r):
    return 41.27 - 0.0033885 * np.asarray(r) ** 2


def tiles(b, quads, seed, w=2.6, h=1.25):
    """Metal panels in seven reds. quads: (four corners, normals, columns from the left, row)."""
    rng = np.random.default_rng(seed)
    tone = rng.integers(0, 7, (500, 40))
    for j in range(1, 500):  # neighbours often share a tone, so the wall looks cloudy and not like confetti
        tone[j] = np.where(rng.random(40) < 0.35, tone[j - 1], tone[j])
    p, n, t, c, uv = [], [], [], [], []
    for k, (q, m, i, r) in enumerate(quads):
        p.append(q), n.append(m), c.append(np.tile(RED[tone[i, r % 40]], (4, 1)))
        t.append(np.array([(0, 1, 2), (0, 2, 3)]) + 4 * k)
        y = r * 2.6
        uv.append([(y, i * 1.25), (y, i * 1.25 + 1.25), (y + 2.6, i * 1.25 + 1.25), (y + 2.6, i * 1.25)])
    b.add(np.concatenate(p), np.concatenate(n), np.concatenate(t), color=np.concatenate(c), uv=np.concatenate(uv), mat=CLADDING)


def red_wall(f, y0, y1, seed, w=2.7, h=1.3):
    """The same panels on a flat wall."""
    m, r = max(1, round(f.n / w)), max(1, round((y1 - y0) / h))
    s, y = np.linspace(0, f.n, m + 1), np.linspace(y0, y1, r + 1)
    tiles(f.b, [(f.lay([(s[i], y[j]), (s[i + 1], y[j]), (s[i + 1], y[j + 1]), (s[i], y[j + 1])]), np.tile(f.normal, (4, 1)), i, j) for i in range(m) for j in range(r)], seed)


def drum(S):
    b, d = S.b, S.d
    low = [(Polygon(p).buffer(0.3), y) for p, y in ((np.array([*FRONT, *WEST]), 15.0), (rect(-5, 55, 63.5, 77), 15.0), (rect(-36, 48, -5, 66), 5.5), (SOUTH, 15.0), (rect(66, -57, 85.2, -47.9), 15.0), (rect(66, -47.9, 85.2, -43.5), 22.2), (rect(47, -70, 86, -55), 5.5), (BESIDE, 21.0), (STAIR, 30.0))]
    gaps = [(26.0, 36.0, 1.6, 11.2), (-29.8, -24.4, 3.5, 10.4), (-23.6, -18.2, 3.5, 10.4)]
    n, rows, quads = 144, 17, []
    a = np.linspace(0, 360, n + 1) + 6.0 - 2.5
    y = np.linspace(0, 22.1, rows + 1)
    y[0] = FOOT
    for i in range(n):
        m = np.radians((a[i] + a[i + 1]) / 2)
        q = shapely.Point(C + R * np.array([np.cos(m), np.sin(m)]))
        for j in range(rows):
            if any(g.contains(q) and y[j + 1] <= h + 0.1 for g, h in low):
                continue
            mid = (np.degrees(m) + 180) % 360 - 180
            if any(a0 - 0.1 < mid < a1 + 0.1 and y[j] >= y0 - 0.9 and y[j + 1] <= y1 + 0.9 for a0, a1, y0, y1 in gaps):
                continue
            k = np.radians([a[i], a[i + 1], a[i + 1], a[i]])
            o = np.stack([np.cos(k), np.zeros(4), -np.sin(k)], 1)
            p = o * R + [C[0], 0, -C[1]]
            p[:, 1] = [y[j], y[j], y[j + 1], y[j + 1]]
            quads.append((p, o, i, j))
    tiles(b, quads, 38)
    for a0, a1, y0, y1 in gaps:  # tall windows in the red wall towards Fourth Street
        p, q = (C + (R - 0.4) * np.array([np.cos(np.radians(k)), np.sin(np.radians(k))]) for k in (a0 - 0.6, a1 + 0.6))
        f = S.face(p, q)
        w = round(f.n / 4 * 32) / 32
        f.plane(y0 - 0.9, y1 + 0.9, color=IRON, mat=PAINT)
        f.plane(y0, y1, 0.3, f.n - 0.3, 0.12, win=dict(bay=w, storey=2.5, w=w - 0.16, h=2.4, mull=(0, 0.8), bar=0.05, frame=IRON, glass=(40, 48, 52), mirror=0.35, blinds=0.1, use=SHOP, level=0.012, seed=0.3), cols=4, rows=4, color=IRON)
        f.block(0, f.n, y1 + 0.3, y1 + 0.9, 0.9, 0.0, b=b, color=IRON, mat=PAINT)
    # A white band, the ribbed cream drum washed by two small lamps at the foot of every rib
    sector(b, C, [(R, 22.1), (R + 0.3, 22.1), (R + 0.3, 22.8), (R - 0.05, 22.8)], np.linspace(6, 366, 73), color=(212, 212, 204), mat=PAINT)
    ang = np.array([r + k for r in RIBS for k in (0.0, 0.7, 1.9, 5.0, 8.1, 9.3)] + [366.0])
    high = [22.8, 23.7, 25.2, 28.0]

    def wash(p):
        t = np.degrees(np.arctan2(-p[:, 2] - C[1], p[:, 0] - C[0])) - 6
        s = np.abs((t + 5) % 10 - 5) * np.pi / 180 * R
        h = p[:, 1] - 22.8
        return 0.012 * np.exp(-((s - 0.8) / 1.2) ** 2 - h / 1.5) + 0.0016 * np.exp(-h / 5)

    for y0, y1 in zip(high, high[1:]):
        k = np.radians(ang)
        m = len(k)
        o = np.stack([np.cos(k), np.zeros(m), -np.sin(k)], 1)
        p = np.concatenate([o * (R - 0.05) + [C[0], h, -C[1]] for h in (y0, y1)])
        i = np.arange(m - 1)
        t = np.concatenate([np.stack([i, i + 1, i + m + 1], 1), np.stack([i, i + m + 1, i + m], 1)])
        uv = np.concatenate([np.stack([np.full(m, h - 22.8), k * R], 1) for h in (y0, y1)])
        b.add(p, np.tile(o, (2, 1)), t, uv=uv, color=(200, 198, 164), mat=CORRUGATED, light=wash, prog=SHOW)
    sector(b, C, [(R - 0.05, 28.0), (R - 0.5, 28.0), (R - 0.5, 26.9)], np.linspace(6, 366, 73), color=(180, 180, 170), mat=PAINT)
    kw = {"color": IRON, "mat": PAINT}
    for r in RIBS:
        k = np.radians(r)
        o, t = np.array([np.cos(k), np.sin(k)]), np.array([-np.sin(k), np.cos(k)])
        at = lambda x, h, s=0.0: up(C + o * x + t * s, h)
        yaw = -k
        b.box(at(R + 0.22, 25.95), (0.5, 6.3, 0.55), yaw=yaw, skip=("-x", "-y", "+y"), **kw)
        b.beam(at(R - 0.3, 28.85), at(71.1, 28.95), 0.32, 0.42, **kw)
        b.beam(at(R + 0.3, 27.2), at(69.4, 28.7), 0.26, 0.26, **kw)
        for s in (-0.75, 0.75):
            d.box(at(R + 0.35, 22.98, s), (0.34, 0.3, 0.3), yaw=yaw, color=WARM, mat=LAMP, light=2.6, prog=WITH_LAMPS, skip=("-y",))
        for m in (2.5, 5.0, 7.5):
            q = k + np.radians(m)
            e = np.array([np.cos(q), np.sin(q)])
            d.beam(up(C + e * 66.4, 29.0), up(C + e * 71.0, 29.15), 0.12, 0.2, **kw)


def ring(S):
    """The steel sunshade that floats over the drum: rings of louvres with the sky between them."""
    whole = np.linspace(6, 366, 73)
    metal = {"color": (166, 164, 154), "mat": PAINT}
    for r, w, y in ((66.55, 0.5, 29.2), (67.6, 0.6, 29.24), (68.65, 0.6, 29.28), (69.7, 0.6, 29.33), (70.6, 0.5, 29.38)):
        a, c = r - w / 2, r + w / 2
        sector(S.b, C, [(a, y), (c, y), (c, y + 0.1), (a, y + 0.1), (a, y)], whole, **metal)
    edge = [(70.9, 28.45), (71.35, 28.55), (71.62, 28.95), (71.62, 29.35), (71.4, 29.6), (70.95, 29.6), (70.95, 28.45)]
    sector(S.b, C, edge, whole, **metal | {"color": (178, 176, 164)})
    for k in np.arange(6, 366, 2.0):  # joints of the edge
        q = np.radians(k)
        e = np.array([np.cos(q), np.sin(q)])
        S.d.box(up(C + e * 71.6, 29.0), (0.1, 1.0, 0.07), yaw=-q, color=(120, 118, 110), mat=PAINT, skip=("-x", "-y", "+y"))


def big_roof(S):
    """White membrane dome with the arena's name across it, to be read from the air."""
    b = S.b
    rr = [61.6, 54, 46, 38, 30, 21, 11, 0.0]
    whole = np.linspace(6, 366, 73)
    for r0, r1 in zip(rr, rr[1:]):
        k = np.radians(whole if r0 > 25 else whole[::2])
        m = len(k)
        p, n = [], []
        for r in (r0, r1):
            p.append(np.stack([C[0] + r * np.cos(k), np.full(m, dome(r)), -(C[1] + r * np.sin(k))], 1))
            g = 2 * 0.0033885 * r
            n.append(np.stack([g * np.cos(k), np.ones(m), -g * np.sin(k)], 1) / np.hypot(1, g))
        i = np.arange(m - 1)
        t = np.concatenate([np.stack([i, i + 1, i + m + 1], 1), np.stack([i, i + m + 1, i + m], 1)])
        b.add(np.concatenate(p), np.concatenate(n), t if r1 > 0 else t[: m - 1], color=(226, 225, 220))
    sector(b, C, [(65.5, 26.95), (64.2, dome(64.2)), (61.6, dome(61.6))], whole, color=(126, 138, 152), mat=PAINT)
    sector(b, C, [(61.7, dome(61.7) + 0.02), (61.7, dome(61.7) + 0.16), (61.3, dome(61.3) + 0.16), (61.3, dome(61.3))], whole, color=(206, 196, 172), mat=PAINT)
    for r in RIBS:
        k = np.radians(r)
        e = np.array([np.cos(k), np.sin(k)])
        b.beam(up(C + e * 60.4, dome(60.4) + 0.15), up(C + e * 65.6, 27.05), 0.2, 0.35, color=IRON, mat=PAINT)
    b.lathe([(0.9, 0), (0.9, 0.9), (0.3, 1.3), (0.0, 1.35)], center=up(C, dome(0) - 0.05), sides=10, color=(120, 122, 124), mat=PAINT)
    b.tube([up(C, 42), up(C, 48.3)], [0.1, 0.05], sides=5, color=(170, 170, 168), mat=PAINT)
    b.lathe([(0.0, -0.2), (0.2, 0), (0.0, 0.25)], center=up(C, 48.3), sides=6, color=(255, 60, 40), mat=LAMP, light=3.0, prog=WITH_LAMPS)
    # The letters follow the curve: cut into four-metre squares, every corner on the dome
    right, rise = np.array([-0.398, -0.917]), np.array([0.917, -0.398])
    x = 0.0
    for word, color in (("Fed", (92, 70, 140)), ("Ex", (236, 202, 154)), ("Forum", (62, 180, 214))):
        shapes, width = lettering(word, "jost", 800, 11.9, -0.035, 4)
        for g in shapes:
            x0, y0, x1, y1 = g.bounds
            for i in range(int(x0 // 4), int(x1 // 4) + 1):
                for j in range(int(y0 // 4), int(y1 // 4) + 1):
                    cell = g.intersection(box(i * 4, j * 4, i * 4 + 4, j * 4 + 4))
                    if cell.is_empty:
                        continue
                    cell = shapely.transform(cell, lambda q: np.array([40.9, 44.4]) + np.outer(q[:, 0] + x, right) + np.outer(q[:, 1], rise))
                    lid(b, cell, lambda u, v: dome(np.hypot(u - C[0], v - C[1])) + 0.09, color=color)
        x += width - 0.25


def pavilion(S):
    """The glass hall at Beale and Third: seven bays by three tiers behind a thin roof that turns up towards the plaza."""
    b, d = S.b, S.d
    iron = {"color": IRON, "mat": PAINT}
    t = (FRONT[1] - FRONT[0]) / np.linalg.norm(FRONT[1] - FRONT[0])
    P0, P1 = np.array([-59.3, 66.85]), FRONT[1] - OUT * 2.4 - t * 0.2
    tiers = [(0.0, 4.75), (5.25, 9.85), (10.45, 14.8)]
    pane = dict(bar=0.06, frame=(168, 170, 168), glass=(34, 40, 42), mirror=0.22, blinds=0.0, use=CIVIC + ONE_ROOM, shop=True, recess=0.05)
    front, north = S.face(P0, P1), S.face((-35.3, 66.85), P0)
    for f, s0, bays, seed in ((front, 0.0, 7, 0.2), (north, 4.4, 3, 0.45)):
        w = (f.n - s0) / bays
        q = round(w * 32) / 32
        for k, (y0, y1) in enumerate(tiers):
            h = round((y1 - y0) * 32) / 32
            win = pane | dict(bay=q, storey=h, w=q - 0.5, h=h - 0.1, mull=((q - 0.5) / 3, 0.62), level=(0.0095, 0.0007, 0.0002)[k], seed=seed + 0.1 * k)
            if k == 0:  # white doors under the canopy
                doors = (1, 5) if bays == 7 else (1, 3)
                for a, c in ((0, doors[0]), (doors[1], bays)):
                    f.plane(FOOT, y0, s0 + a * w, s0 + c * w, **iron)
                    f.plane(y0, y1, s0 + a * w, s0 + c * w, win=win, cols=c - a, rows=1, cell=(a, 0), color=IRON, prog=SHOW)
                a, c = doors
                f.plane(FOOT, 2.7, s0 + a * w, s0 + c * w, win=pane | dict(bay=1.03125, storey=4.1875, w=0.97, h=2.6, lift=0.75, mull=(0, 0), bar=0.11, frame=(214, 214, 208), level=0.0095, seed=seed + 0.05), cols=round((c - a) * w / 1.03), rows=1, color=IRON, prog=SHOW)
                f.plane(2.7, y1, s0 + a * w, s0 + c * w, win=win | dict(storey=2.0625, h=1.9, seed=seed + 0.07), cols=c - a, rows=1, cell=(a, 0), color=IRON, prog=SHOW)
            else:
                f.plane(y0, y1, s0, f.n, win=win, cols=bays, rows=1, cell=(0, k), color=IRON, prog=SHOW)
        for y0, y1 in ((4.75, 5.25), (9.85, 10.45), (14.8, 16.3)):
            f.block(s0, f.n, y0, y1, 0.16, 0.0, "lr", **iron)
        f.ribs([s0 + w * k for k in range(bays + 1)], FOOT, 16.2, 0.42, 0.38, 0.0, "tb", **iron)
        f.ribs([s0 + w * k for k in range(bays + 1)], FOOT, 16.2, 0.14, 0.62, 0.38, "tb", b=d, **iron)
    north.block(-2.9, 4.4, FOOT, 17.0, 0.55, -2.4, "b", **CLAY | {"color": (118, 82, 66)})
    # Roof: level over the hall, rising 1.2 m to its edge
    A, B = FRONT
    A2, B2 = np.array([-52.85, 68.0]), B - OUT * 8
    white = {"color": (222, 222, 216), "mat": PAINT}
    edge = lambda p: 17.0 - 1.15 * np.clip((A - p) @ OUT / 8, 0, 1)
    top = [(*q, edge(np.asarray(q))) for q in (A, B, B2, A2)]
    b.flat([up(q[:2], q[2]) for q in top], [(0, 1, 2, 3)], color=(214, 213, 207))
    hall = Polygon([A2, B2, (-79.0, 13.2), (-20, 13.2), (-20, 45), *STEP, (-32.4, 68)]).buffer(0).difference(shapely.Point(C).buffer(R - 0.3))
    lid(b, hall, 15.85, color=(214, 213, 207))
    for p, q in ((A, B), (A2, A), (B, B2), ((-32.4, 68.0), A2)):
        p, q = np.asarray(p, float), np.asarray(q, float)
        yp, yq = edge(p), edge(q)
        v = [up(p, yp - 0.45), up(q, yq - 0.45), up(q, yq), up(p, yp)]
        b.flat(v, [(0, 1, 2, 3)], **white)
    # Soffit with two rows of lamps
    mids = [(k + 0.5) / 7 for k in range(7)]
    st = sorted({0.0, 1.0, *mids, *[k / 7 for k in range(1, 7)]})
    L = np.linalg.norm(B - A)
    lit = lambda p: np.where(np.min(np.abs(((p[:, [0, 2]] * [1, -1] - A) @ t / L)[:, None] - mids), 1) < 0.02, 0.016, 0.0045) * np.where((p[:, [0, 2]] * [1, -1] - A) @ OUT > -0.5, 1.0, 0.8)
    for s0, s1 in zip(st, st[1:]):
        p, q = A + (B - A) * s0, A + (B - A) * s1
        v = [up(q, 16.55), up(p, 16.55), up(p - OUT * 2.4, 16.2), up(q - OUT * 2.4, 16.2)]
        b.flat(v, [(0, 1, 2, 3)], color=(206, 206, 198), mat=PAINT, light=lit, prog=WITH_LAMPS)
    b.flat([up(q, y) for q, y in (((-59.3, 66.85), 15.4), ((-32.4, 66.85), 15.4), ((-32.4, 68.0), 15.4), (A, 16.5))], [(0, 1, 2, 3)], color=(206, 206, 198), mat=PAINT, ao=0.6)
    for m in mids:
        for o, r, kcd in ((0.55, 0.2, 9.0), (1.9, 0.12, 6.0)):
            p = up(A + (B - A) * m - OUT * o, 16.55 - o * 0.145 - 0.03)
            d.lathe([(0.0, -0.05), (r, -0.04), (r, 0.02)], center=p, sides=8, color=(255, 226, 176), mat=LAMP, light=kcd)
    # Canopies over the doors
    for f, s0, s1, y in ((front, 7.6, 42.2, 4.95), (north, 4.6, 24.0, 4.35)):
        f.block(s0, s1, y, y + 0.32, 3.7, 0.6, b=b, **iron)
        f.plane(y - 0.005, y, s0, s1, 3.7, **iron)
        v = [f.at(s0 + 0.3, y - 0.02, 0.8), f.at(s1 - 0.3, y - 0.02, 0.8), f.at(s1 - 0.3, y - 0.02, 3.5), f.at(s0 + 0.3, y - 0.02, 3.5)]
        b.flat(v, [(0, 1, 2, 3)], color=(150, 140, 122), light=0.008)
        for s in np.arange(s0 + 1, s1, 2.05):
            for o in (1.4, 3.2):
                d.box(f.at(s, y - 0.06, o), (0.2, 0.1, 0.2), yaw=f.yaw, color=WARM, mat=LAMP, light=5.0, skip=("+y",))
        for s in np.arange(s0 + 0.6, s1, 4.1):
            d.beam(f.at(s, y + 0.3, 3.4), f.at(s, y + 2.9, 0.4), 0.06, 0.06, **iron)
    # The big letters stand in front of the glass
    x = 7.4
    for word, color, kcd in (("Fed", FED, 0.34), ("Ex", EX, 0.34), ("Forum", FORUM, 0.34)):
        w = letters(b, word, front.at(x, 7.1, 0.85), front.right, 4.45, "jost", 800, spacing=-0.03, align="left", depth=0.5, color=color, side=(170, 174, 172), light=kcd, mat=SIGN)
        x += w - 0.08
    front.rails([6.6], 0.25, 0.8, 7.0, 41.2, 0.6, **iron)
    x = 8.2
    for word, color in (("Fed", FED), ("Ex", EX), ("Forum", FORUM)):
        x += letters(b, word, north.at(24.8 - 8.6 + x - 8.2, 4.95, 3.5), north.right, 1.15, "jost", 800, spacing=-0.03, align="left", depth=0.16, color=color, side=(170, 174, 172), light=0.3, mat=SIGN)
    S.roof_units = [((-51.6, 52.7), 9.5, 4.4, 19.1, -31), ((-63.4, 22.6), 9.5, 4.4, 19.1, -34), ((-46.0, 17.5), 7.6, 3.4, 18.4, -16), ((-52.5, 6.2), 9.4, 3.1, 18.4, -29), ((-43.5, 37.0), 5.0, 3.0, 17.6, -25)]
    for (u, v), w, l, y, a in S.roof_units:
        b.box((u, (16.2 + y) / 2, -v), (w, y - 16.2, l), yaw=np.radians(-a), color=(158, 160, 154), mat=PAINT, skip=("-y",))
        d.box((u, 16.0, -v), (w * 0.9, 0.5, l * 0.8), yaw=np.radians(-a), color=(60, 60, 60), ao=0.5, skip=("-y", "+y"))
    return front, north


def side_blocks(S):
    """Brick frames round tall windows along Lt. George W. Lee Avenue, the terrace between them, and the plain south side."""
    b, d = S.b, S.d
    iron = {"color": IRON, "mat": PAINT}
    pane = dict(bar=0.07, frame=(150, 146, 132), glass=(38, 42, 42), mirror=0.12, blinds=0.15, use=SHOP, recess=0.05, level=0.02)
    # Tall block: three windows with banners between them
    f = S.face((23.5, 77.3), (-5.0, 77.3))
    at = [5.9, 14.4, 22.9]
    f.cut([box(s - 2.2, 0, s + 2.2, 15.2) for s in at], FOOT, 18.3, depth=0.55, **CLAY)
    big = lambda g, s, w, seed: [
        g.plane(y0, y1, s - w / 2, s + w / 2, -0.55, win=pane | dict(bay=w, storey=y1 - y0, w=w - 0.1, h=y1 - y0 - 0.1, mull=(w / 4, 0.95), seed=seed + 0.1 * k), cols=1, rows=1, cell=(int(s), k), color=IRON)
        for k, (y0, y1) in enumerate(((3.75, 9.5), (10.25, 14.25)))]
    for i, s in enumerate(at):
        big(f, s, 4.375, 0.1 + 0.2 * i)
        f.plane(FOOT, 3.0, s - 2.2, s + 2.2, -0.55, win=pane | dict(bay=1.09375, storey=4.5, w=1.03, h=2.85, lift=0.7, mull=(0, 0), bar=0.1, level=0.03, seed=0.5 + 0.1 * i), cols=4, rows=1, color=IRON)
        for y0, y1 in ((3.0, 3.75), (9.5, 10.25), (14.25, 15.2)):
            f.block(s - 2.2, s + 2.2, y0, y1, -0.3, -0.55, "lr", **iron)
        f.block(s - 2.4, s + 2.4, 3.2, 3.5, 1.3, -0.3, b=b, **iron)
        d.box(f.at(s, 3.16, 0.6), (3.6, 0.06, 0.4), yaw=f.yaw, color=WARM, mat=LAMP, light=1.6, skip=("+y",))
    for i, s in enumerate((1.5, 10.1, 18.7, 26.9)):  # banners: plain cloth, the club's artwork is not ours to copy
        f.block(s - 0.85, s + 0.85, 4.0, 15.0, 0.34, 0.26, b=b, color=(26, 34, 66), mat=MATTE)
        f.plane(4.0, 6.2, s - 0.85, s + 0.85, 0.35, b=b, color=(88, 132, 186))
        d.text("MEMPHIS", f.at(s + 0.42, 10.4, 0.36), right=(0, 1, 0), up=tuple(-np.asarray(f.right)), cap=0.85, font="bebas-neue", depth=0.01, color=(222, 224, 226))
        for y in (3.9, 15.05):
            d.beam(f.at(s, y, 0.0), f.at(s, y, 0.5), 0.05, 0.05, **iron)
    for s in (3.2, 8.7, 11.7, 17.2, 20.2, 25.6):
        for y in (4.4, 12.4):
            d.box(f.at(s, y, 0.12), (0.22, 0.34, 0.24), yaw=f.yaw, color=WARM, mat=LAMP, light=1.3, skip=("+z",))
    f = S.face((-5.0, 77.3), (-5.0, 61.4))
    f.cut([box(1.4, 3.75, 7.0, 15.8)], FOOT, 18.3, depth=0.55, **CLAY)
    big(f, 4.2, 5.625, 0.8)
    for y0, y1 in ((3.2, 3.75), (9.5, 10.25), (14.25, 15.8)):
        f.block(1.4, 7.0, y0, y1, -0.25, -0.55, "lr", **iron)
    f.block(3.95, 4.4, 3.75, 14.25, -0.3, -0.55, "tb", color=(208, 206, 198), mat=PAINT)
    f.plane(6.4, 9.0, 8.6, 10.6, 0.03, win=pane | dict(bay=1.0, storey=2.625, w=0.9, h=2.5, bar=0.12, mull=(0, 0.8), frame=(210, 208, 200), seed=0.9), cols=2, rows=1, color=(210, 208, 200))
    S.face((23.5, 76.3), (23.5, 77.3)).plane(15.8, 18.3, **CLAY)
    tall = rect(-5.0, 60, 23.5, 77.3)
    lid(b, Polygon(tall).difference(shapely.Point(C).buffer(R - 0.5)), 16.9, color=(206, 204, 198))
    upright(b, grow(tall, -0.4), 16.9, 18.3, inward=True, **CLAY)
    sweep(b, ccw(tall), [(-0.4, 0), (-0.4, 0.08), (0.04, 0.08), (0.04, 0)], 18.3, color=(150, 146, 136), mat=PAINT)
    # Lower block with grey translucent sheets
    f = S.face((63.5, 76.3), (23.5, 76.3))
    spans = [(6.0, 13.6), (17.8, 25.4), (29.7, 37.3)]
    f.cut([box(a, 3.9, c, 14.9) for a, c in spans], FOOT, 14.9, depth=0.4, **CLAY)
    for i, (a, c) in enumerate(spans):
        for y0, y1 in ((3.9, 9.7), (10.3, 14.9)):
            f.plane(y0, y1, a, c, -0.4, win=dict(bay=1.90625, storey=y1 - y0, w=1.87, h=y1 - y0 - 0.06, mull=(0, 0), bar=0.03, frame=(120, 126, 130), glass=(150, 158, 164), mirror=0.0, blinds=1.0, use=OFFICE, level=0.01, recess=0.02, seed=0.3 + 0.1 * i), cols=4, rows=1, color=(150, 158, 164))
        f.block(a, c, 9.7, 10.3, -0.15, -0.4, "lr", **iron)
        f.block((a + c) / 2 - 0.2, (a + c) / 2 + 0.2, 3.9, 14.9, -0.12, -0.4, "tb", **iron)
        d.box(f.at((a + c) / 2, 3.4, 0.4), (0.5, 0.25, 0.3), yaw=f.yaw, color=WARM, mat=LAMP, light=2.0, skip=("+z",))
    f.block(0, f.n, 14.9, 15.8, 0.12, 0.0, "r", **iron)
    f.ribs(np.arange(2.0, f.n, 4.0), 14.9, 15.8, 0.25, 0.3, 0.1, "b", b=d, **iron)
    for s, w in ((33.5, 5.6), (16.5, 2.2), (10.5, 2.2), (4.6, 2.2)):
        f.block(s - w / 2, s + w / 2, 3.3, 3.62, 1.7, 0.0, b=b, **iron)
        f.plane(FOOT + 1.0, 2.6, s - w / 2 + 0.2, s + w / 2 - 0.2, 0.03, color=(62, 58, 54), mat=PAINT)
    f = S.face((63.5, 60.2), (63.5, 76.3))
    f.plane(FOOT, 15.8, **CLAY)
    roof(b, [(23.5, 60), (63.5, 55), (63.5, 76.3), (23.5, 76.3)], 15.3, 0.5, 0.3, (206, 204, 198), PALE, PAINT, holes=[shapely.Point(C).buffer(R - 0.5)])
    # Terrace over Lt. Lee: a brick wall with pale-capped piers, fence panels, a steel canopy with red lamps
    f = S.face((-5.0, 66.9), (-35.3, 66.9))
    f.plane(FOOT, 7.3, **CLAY)
    for s in spread(0.8, f.n - 0.8, 7):
        f.block(s - 0.55, s + 0.55, FOOT, 7.9, 0.25, 0.0, "b", b=b, **CLAY)
        f.block(s - 0.65, s + 0.65, 7.9, 8.1, 0.35, -0.6, "", b=b, color=(198, 192, 178), mat=STONE)
        d.box(f.at(s, 7.4, 0.36), (0.2, 0.34, 0.2), yaw=f.yaw, color=WARM, mat=LAMP, light=1.4)
        f.block(s - 0.2, s + 0.2, 6.3, 9.9, -5.4, -5.8, "tb", b=b, **iron)
        d.box(f.at(s, 9.5, -5.2), (0.3, 0.3, 0.3), yaw=f.yaw, color=(255, 70, 36), mat=LAMP, light=2.2)
    f.block(0, f.n, 7.3, 7.42, 0.08, -0.4, "lr", color=(198, 192, 178), mat=STONE)
    d.flat([f.at(0, 7.42, -0.1), f.at(f.n, 7.42, -0.1), f.at(f.n, 8.1, -0.1), f.at(0, 8.1, -0.1)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(196, 204, 206), mat=GLASS)
    f.block(0, f.n, 9.9, 10.5, -5.3, -5.8, "lr", b=b, **iron)
    near = Polygon([(-35.3, 45), (-5, 45), (-5, 66.9), (-35.3, 66.9)]).difference(shapely.Point(C).buffer(R - 0.2))
    lid(b, near, 6.3, color=(160, 124, 108), mat=BRICK)
    # A lower room in the corner between the terrace, the hall and the drum, square to the hall
    room = [STEP[1], STEP[2], (-18.4, 60.0), (-22.5, 50.8)]
    lid(b, Polygon([*room, (-14, 45), (-25.5, 45)]).buffer(0).difference(shapely.Point(C).buffer(R - 0.2)), 10.5, color=(176, 174, 168))
    for p, q, y0, y1 in ((STEP[0], STEP[1], 10.5, 15.85), (STEP[1], STEP[2], 10.5, 15.85), (STEP[2], (-32.4, 68), 6.3, 15.85), (room[2], STEP[2], 6.3, 10.9), (room[3], room[2], 6.3, 10.9)):
        S.face(p, q).plane(y0, y1, **CLAY)
    # The long canopy to the glass hall
    f = S.face((-5.0, 66.9), (-35.3, 66.9))
    f.block(0.4, f.n, 3.95, 4.3, 4.1, 0.0, b=b, **iron)
    v = [f.at(0.6, 3.93, 0.3), f.at(f.n, 3.93, 0.3), f.at(f.n, 3.93, 3.9), f.at(0.6, 3.93, 3.9)]
    b.flat(v, [(0, 1, 2, 3)], color=(150, 140, 122), light=0.016)
    for s in np.arange(1.6, f.n, 2.05):
        d.box(f.at(s, 3.88, 3.6), (0.2, 0.1, 0.2), yaw=f.yaw, color=WARM, mat=LAMP, light=4.0, skip=("+y",))
    for s in np.arange(2.6, f.n, 4.1):
        d.beam(f.at(s, 4.3, 3.8), f.at(s, 6.9, 0.0), 0.06, 0.06, **iron)
        f.block(s - 1.4, s + 1.4, 4.7, 6.9, 0.12, 0.0, b=b, color=(34, 36, 44), mat=PAINT)
    # Brick with tall windows south of the hall, over the box office
    f = S.face((-82.2, 13.2), (-88.0, -9.9))
    at = [(1.0, 1.0), (6.2, 3.3), (12.1, 3.3), (18.0, 3.3)]
    f.cut([box(s - w / 2, 5.1, s + w / 2, 12.6) for s, w in at], FOOT, 13.9, depth=0.45, **CLAY)
    for s, w in at:
        n = max(1, round(w / 1.1))
        for k, (y0, y1) in enumerate(((5.1, 9.1), (9.85, 12.6))):
            f.plane(y0, y1, s - w / 2, s + w / 2, -0.45, win=pane | dict(bay=1.09375, storey=y1 - y0, w=1.04, h=y1 - y0 - 0.08, mull=(0, 0.95), frame=(196, 188, 164), seed=0.4 + 0.1 * k), cols=n, rows=1, cell=(int(s), k), color=IRON)
        f.block(s - w / 2, s + w / 2, 9.1, 9.85, -0.2, -0.45, "lr", **iron)
    for g in (f, S.face((-88.0, -9.9), (-54.6, -25.0))):
        if g is not f:
            g.plane(FOOT, 13.9, **CLAY)
        g.plane(13.9, 15.5, color=(120, 122, 118), mat=CORRUGATED)
        g.ribs(np.arange(1.0, g.n, 2.9), 13.9, 15.5, 0.4, 0.22, 0.0, "b", b=d, **iron)
        g.block(0, g.n, 15.5, 15.85, 0.35, -0.6, "b", color=(214, 213, 207), mat=PAINT)
    lid(b, Polygon([(-79.0, 13.2), (-82.2, 13.2), (-88, -9.9), (-54.6, -25), (-30, -15), (-30, 13.2)]).buffer(0).difference(shapely.Point(C).buffer(R - 0.3)), 15.7, color=(214, 213, 207))
    # Lift and stair tower in the same reds as the drum, a lower one beside it
    for k, f in enumerate(S.faces(STAIR)):
        red_wall(f, 15.5, 33.4, 60 + k)
    lid(b, grow(STAIR, -0.3), 33.0, color=(222, 221, 215))
    sweep(b, ccw(STAIR), [(-0.3, -0.4), (-0.3, 0.1), (0.05, 0.1), (0.05, 0)], 33.4, color=(150, 80, 66), mat=PAINT)
    solid(b, BESIDE, 13.0, 21.7, color=(206, 204, 196), mat=CLADDING, top_kw={"color": (222, 221, 215), "mat": MATTE})
    # South side, not seen in any photograph found
    for i, f in enumerate(S.faces(SOUTH)):
        if i in (0, 1, 3):
            f.plane(FOOT, 15.8, **CLAY)
            if i == 0:
                f.rails([4.2, 14.6], 0.5, 0.1, color=(190, 182, 166), mat=STONE)
                f.strips(5.6, 13.4, spread(4, f.n - 4, 6), 3.0, dict(bay=3.0, storey=3.875, w=2.9, h=3.2, mull=(1.0, 0.8), frame=IRON, glass=(38, 42, 42), level=0.008, seed=0.7), rows=2, out=0.04, **CLAY)
    lid(b, Polygon(SOUTH).difference(shapely.Point(C).buffer(R - 0.5)), 15.6, color=(206, 204, 198))
    # South-east block with a narrow tower against the drum
    block, tower = rect(66, -57, 85.2, -47.9), rect(66, -47.9, 85.2, -43.5)
    S.face(block[0], block[1]).plane(FOOT, 15.8, **CLAY)
    f = S.face(block[1], block[2])
    f.plane(FOOT, 4.5, **CLAY).plane(14.5, 15.8, **CLAY)
    f.grid(4.5, 14.5, 2, 2, 1.0, 1.6, 0.35, win=dict(mull=(1.2, 0.9), frame=IRON, level=0.008, seed=0.6), **CLAY)
    red_wall(S.face(tower[0], tower[1]), 15.6, 26.0, 64)
    red_wall(S.face(tower[1], tower[2]), FOOT, 26.0, 65)
    red_wall(S.face(tower[2], tower[3]), FOOT, 26.0, 66)
    for ring, y in ((block, 15.6), (tower, 25.8)):
        lid(b, Polygon(ring).difference(shapely.Point(C).buffer(R - 0.5)), y, color=(206, 204, 198))
    yard = rect(47.5, -70, 85.2, -57)
    for i, f in enumerate(S.faces(yard)):
        if i == 2:
            continue  # the block stands there
        f.plane(FOOT, 5.9, **CLAY)
        f.plane(5.9, 10.2, out=-0.1, color=(118, 114, 106), mat=CORRUGATED)
        f.ribs(np.arange(0, f.n + 0.1, f.n / round(f.n / 4.3)), 5.9, 15.6, 0.3, 0.1, -0.1, "b", b=b, **iron)
        for y in (12.1, 13.8, 15.4):  # an open steel frame goes on above the metal screen
            f.block(0, f.n, y, y + 0.22, 0.05, -0.08, "lr", b=b, **iron)
    upright(b, grow(yard, -0.2), 6.0, 10.2, inward=True, color=(104, 102, 96))
    lid(b, yard, 6.0, color=(120, 118, 114))
    for u in (57, 66, 75.6):
        b.beam(up((u, -69.8), 15.5), up((u, -57.2), 15.5), 0.24, 0.3, **iron)
    for k in range(5):  # cooling towers
        p = up((57 + 6.0 * k, -63.5), 6.0)
        b.box((p[0], 7.9, p[2]), (5.4, 3.8, 5.6), color=(166, 168, 164), mat=PAINT, skip=("-y",))
        b.lathe([(2.1, 0), (2.1, 0.7), (1.9, 0.7), (1.9, 0.2), (0.0, 0.2)], center=(p[0], 9.8, p[2]), sides=14, color=(70, 72, 74), mat=PAINT)


def box_office(S):
    b, d = S.b, S.d
    c, r = np.array([-80.9, 4.2]), 12.7
    a0, a1 = 86.0, 268.0
    k = np.linspace(a0, a1, 25)
    q = arc(c, r, a0, a1, 24)
    crimson = {"color": (134, 42, 38), "mat": PAINT}
    sector(b, c, [(r - 0.7, FOOT), (r - 0.7, 3.0)], k, color=(196, 176, 134), mat=CONCRETE, light=lambda p: 0.012 * np.clip(p[:, 1] / 3, 0, 1) ** 2, prog=WITH_LAMPS)
    sector(b, c, [(r - 0.7, 3.0), (r, 3.0), (r, 3.75), (r + 0.12, 3.75), (r + 0.12, 4.9), (r - 0.3, 4.9), (r - 0.3, 4.2)], k, color=(150, 152, 150), mat=PAINT)
    sector(b, c, [(r + 0.02, 3.02), (r + 0.02, 3.74)], k, **crimson)
    sector(b, c, [(r + 0.16, 3.85), (r + 0.16, 4.8)], np.linspace(120, 236, 17), color=(20, 20, 22), mat=SCREEN, light=0.22, prog=WITH_POWER)
    lid(b, [*q, (-80.0, -8.5), (-80, 16.9)], 4.25, color=(206, 204, 198))
    for a, e in ((92, 112), (240, 262)):  # red walls at both ends
        sector(b, c, [(r - 0.66, FOOT), (r - 0.66, 3.0)], np.linspace(a, e, 5), **crimson)
    for a in np.linspace(128, 228, 11):
        e = np.radians(a)
        n = np.array([np.cos(e), np.sin(e)])
        yaw = -e
        p = c + n * (r - 0.66)
        b.box(up(p, 1.55), (0.06, 1.1, 0.8), yaw=yaw, color=(30, 32, 34), mat=GLASS)
        d.box(up(p, 0.92), (0.5, 0.08, 1.1), yaw=yaw, color=(170, 172, 172), mat=METAL)
        d.box(up(p + n * 0.04, 2.35), (0.05, 0.28, 0.7), yaw=yaw, color=(255, 60, 40), mat=LIGHTBOX, light=0.5, prog=WITH_POWER)
    bent_text(d, "191 BEALE STREET   MEMPHIS TENNESSEE   FEDEXFORUM BOX OFFICE   TICKETS AND WILL CALL", c, r + 0.05, 178, 3.2, 0.34, "barlow-condensed", spacing=0.12, depth=0.01, color=(255, 60, 24), mat=LAMP, light=0.9, prog=WITH_POWER, curve=2)
    bent_text(b, "BOX OFFICE", c, r + 0.05, 178, 5.05, 0.85, "bebas-neue", spacing=0.3, gap=0.9, depth=0.14, color=(40, 120, 255), mat=SIGN, light=0.8, prog=WITH_POWER, side=(60, 66, 78), curve=3)


def pylon(S):
    """Black slab on a block base at the corner of B.B. King and Lt. Lee, the name reading upwards on both broad sides."""
    b, d = S.b, S.d
    p = np.array([-114.7, 70.85])
    y0 = float(S.ground([p])[0])
    t = np.array([-0.3814, -0.9244])
    for s in (1, -1):
        f = S.face(p - s * t * 1.25 + OUT * s * 0.55, p + s * t * 1.25 + OUT * s * 0.55)
        f.plane(y0 - 1.2, y0 + 3.2, color=(196, 194, 186), mat=STONE)
        f.plane(y0 + 3.4, y0 + 11.1, color=(24, 25, 28), mat=PAINT)
        f.rails([y0 + 3.4 + 0.96 * k for k in range(1, 8)], 0.03, 0.02, b=d, color=(70, 72, 76), mat=METAL)
        g = S.face(p + s * t * 1.25 + OUT * s * 0.55, p + s * t * 1.25 - OUT * s * 0.55)
        g.plane(y0 - 1.2, y0 + 3.2, color=(196, 194, 186), mat=STONE)
        g.plane(y0 + 3.4, y0 + 11.1, color=(24, 25, 28), mat=PAINT)
        up_, x = tuple(-np.asarray(f.right)), y0 + 3.85
        for word, color in (("Fed", (226, 224, 255)), ("Ex", (255, 74, 30)), ("Forum", (62, 107, 255))):
            w = lettering(word, "jost", 800, 0.92, -0.03, 4)[1]
            b.text(word, f.at(1.25 + 0.46, x, 0.02), right=(0, 1, 0), up=up_, cap=0.92, font="jost", weight=800, spacing=-0.03, align="left", depth=0.12, color=color, mat=SIGN, light=0.5, prog=WITH_LAMPS, side=(60, 62, 66))
            x += w - 0.02
    ringed = [p - t * 1.25 - OUT * 0.55, p + t * 1.25 - OUT * 0.55, p + t * 1.25 + OUT * 0.55, p - t * 1.25 + OUT * 0.55]
    lid(b, ringed, y0 + 11.1, color=(40, 41, 44), mat=PAINT)
    lid(b, ringed, y0 + 3.2, color=(196, 194, 186), mat=STONE)
    solid(b, grow(ringed, -0.12), y0 + 3.2, y0 + 3.4, color=(30, 30, 32))


def plaza(S):
    """Concrete terraces stepping up from B.B. King Boulevard to the doors: two flights between brick walls, planting beds,
    lantern posts and a line of round bollards. Returns the places where nobody can stand."""
    b, d = S.b, S.d
    beds = [([(-120, 39.2), (-117.6, 42.4), (-108.3, 38.0), (-113.4, 33.6)], "soil"), ([(-112.2, 31.4), (-105.5, 36.4), (-96.9, 32.7), (-104.6, 26.0), (-107.2, 27.0)], "lawn"), ([(-104.2, 25.4), (-96.7, 32.4), (-92.0, 30.6), (-100.4, 22.8)], "soil"),
            ([(-92.0, 30.4), (-88.6, 29.4), (-91.2, 23.4), (-97.2, 19.0), (-100.2, 22.4)], "lawn"), ([(-127.4, 28.0), (-120.2, 25.0), (-120.6, 21.8), (-128.2, 24.9)], "lawn"), ([(-117.6, 22.2), (-115.4, 22.6), (-101.2, 14.2), (-101.6, 12.6), (-118.0, 20.2)], "lawn")]
    edge = [(-113.0, 76.2), (-55.0, 76.0), (-5.0, 78.6), (64.0, 79.2), (64.0, 77.5), (24.0, 77.5), (24.0, 78.4), (-5.2, 78.4), (-5.2, 66.5), (-59.0, 66.5), (-81.4, 13.5), (-88.5, -9), (-96.6, -8.2), (-103.0, 0.0), (-108.5, 4.2), (-109.6, 13.0), (-119.5, 16.6), (-131.0, 21.5), (-134.2, 21.5), (-128.6, 42.0), (-122.6, 62.0), (-119.2, 74.0)]
    ground = Polygon(edge).buffer(0)
    pave = {"color": (152, 146, 134), "mat": CONCRETE}
    S.carpet(ground, 0.06, 4.0, holes=[q for q, _ in beds], turn=66.5, **pave)
    taken = [Polygon(q).buffer(0.5) for q, _ in beds]
    clay = {"color": (126, 62, 50), "mat": BRICK}
    rng = np.random.default_rng(5)
    for q, kind in beds:
        S.carpet(q, 0.14, 4.0, color=(78, 92, 48) if kind == "lawn" else (70, 56, 46), mat=TURF if kind == "lawn" else MATTE)
        r = ccw(q)
        for p, c in zip(r, np.roll(r, -1, 0)):
            t = (c - p) / np.linalg.norm(c - p) * 0.13  # closes the corners
            y = S.ground([p, c]) + 0.2
            b.beam(up(p - t, y[0]), up(c + t, y[1]), 0.3, 0.5, **clay)
        if kind == "soil":  # dense and brown in the winter photograph
            grasses(S, r)
    # Brick walls with rounded ends, steps and handrails between them
    along = np.array([-0.3814, -0.9244])
    for row, start, n, gap, tread, length in ((0, np.array([-105.9, 67.6]), 5, 8.15, 0.42, 5.2), (1, np.array([-74.6, 64.3]), 5, 8.3, 0.36, 3.7)):
        for k in range(n):
            m = start + along * gap * k
            if row == 0 and k == 4:
                break
            p, q = m + OUT * length / 2, m - OUT * length / 2
            yp, yq = S.ground([p, q])
            y = max(yp, yq) + 0.75
            taken.append(shapely.LineString([p + OUT * 0.8, q - OUT * 0.8]).buffer(1.0))
            f = S.face(p + along * 0.55, q + along * 0.55)
            for g in (S.face(p - along * 0.55, p + along * 0.55), f, S.face(q + along * 0.55, q - along * 0.55), S.face(q - along * 0.55, p - along * 0.55)):
                g.plane(min(yp, yq) - 0.4, y, **clay)
            lid(b, [p - along * 0.6, p + along * 0.6, q + along * 0.6, q - along * 0.6], y, color=(112, 54, 46), mat=BRICK)
            if k == n - 1 or (row == 0 and k == 3):
                break
            c0, c1 = m + along * 0.6, m + along * (gap - 0.6)
            half = tread * 2
            taken.append(shapely.LineString([c0, c1]).buffer(half + 1.0))
            ys = S.ground([(c0 + c1) / 2 + OUT * (half + 0.4), (c0 + c1) / 2 - OUT * (half + 0.4)])
            rise = ys[1] - ys[0]
            steps = max(2, int(round(rise / 0.16)))
            for j in range(steps):
                o = half - (j + 0.5) * 2 * half / steps
                h = ys[0] + rise * (j + 1) / steps + 0.09
                e0, e1 = c0 + OUT * (o + half / steps), c1 + OUT * (o + half / steps)
                g = S.face(e0, e1)
                g.plane(h - rise / steps - 0.25, h, color=(132, 126, 114), mat=CONCRETE)
                b.flat([up(e0, h), up(e1, h), up(e1 - OUT * (2 * half / steps + 0.05), h), up(e0 - OUT * (2 * half / steps + 0.05), h)], [(0, 1, 2, 3)], color=(166, 160, 148), mat=CONCRETE)
            for s in (0.33, 0.67):
                m2 = c0 + (c1 - c0) * s
                p0, p1 = m2 + OUT * (half + 0.5), m2 - OUT * (half + 0.4)
                h0, h1 = S.ground([p0, p1]) + 0.95
                d.tube([up(p0, h0 - 0.9), up(p0, h0), up(p1, h1), up(p1, h1 - 0.9)], 0.035, sides=5, color=(170, 172, 172), mat=METAL)
    # Lanterns with yellow and blue glass at both ends of every wall; places and height from the lidar
    posts = [(np.array(p) + along * step * k, k + j) for p, step, n, j in (((-106.4, 69.8), 8.15, 4, 0), ((-99.9, 67.2), 8.15, 4, 1), ((-76.4, 65.8), 8.3, 5, 0), ((-71.2, 63.4), 8.3, 5, 1)) for k in range(n)]
    for p, k in posts:
        y = float(S.ground([p])[0])
        glass = (250, 212, 36) if k % 2 == 0 else (30, 170, 235)
        b.tube([up(p, y - 0.2), up(p, y + 4.4)], [0.09, 0.07], sides=6, color=(172, 174, 174), mat=PAINT)
        b.lathe([(0.12, 0), (0.22, 0.1), (0.22, 0.6), (0.14, 0.68)], center=up(p, y + 4.36), sides=8, color=glass, mat=LIGHTBOX, light=2.4)
        b.lathe([(0.22, 0), (0.6, 0.02), (0.58, 0.06), (0.1, 0.15), (0.0, 0.16)], center=up(p, y + 4.9), sides=10, color=glass, mat=LIGHTBOX, light=0.3)
        d.lathe([(0.0, 0.0), (0.2, 0.01)], center=up(p, y + 4.35), sides=8, color=(255, 236, 200), mat=LAMP, light=5.0)  # what lights the paving
        d.box(up(p + OUT * 0.33, y + 3.7), (0.36, 0.5, 0.36), yaw=0.4, color=(30, 31, 33), mat=PAINT)
        o = along * 0.12
        d.flat([up(p + o, y + 2.3), up(p + o * 7, y + 2.3), up(p + o * 7, y + 4.0), up(p + o, y + 4.0)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(58, 78, 120))
    # Seven flags along Beale Street: poles from the lidar, cloths as far as a photograph of 2014 shows them
    ink, white, sea = (26, 30, 44), (206, 208, 206), (34, 52, 96)
    state = lambda s, t: sea if s > 0.93 or np.hypot(1.5 * (s - 0.48), t - 0.5) < 0.3 else white if s > 0.86 else (150, 26, 40)
    county = lambda s, t: (206, 160, 50) if np.hypot(1.5 * (s - 0.5), t - 0.42) < 0.2 else sea if np.hypot(1.5 * (s - 0.5), t - 0.6) < 0.27 else white
    club = lambda s, t: ink if abs(1.5 * (s - 0.5)) + abs(t - 0.5) < 0.34 else white
    masts = [np.array([-102.8 + 3.2 * k, 74.1]) for k in range(7)]
    for p, cloth in zip(masts, (None, club, lambda s, t: sea, club, state, lambda s, t: (24, 62, 52), county)):
        y = float(S.ground([p])[0])
        mast(d, p, y - 0.2, y + 8.2, 0.065, color=(188, 190, 190))
        d.lathe([(0.0, 0), (0.09, 0.05), (0.09, 0.12), (0.0, 0.18)], center=up(p, y + 8.18), sides=7, color=(28, 28, 30), mat=METAL)
        flag(d, p, y + 7.9, 1.8, 1.15, heading=0.9, paint=cloth)
    # Round bollards along the kerbs: big basketballs towards the boulevard, as seen in 2022, slim posts towards Beale Street
    line = shapely.LineString([(-132.9, 29.4), (-120.5, 66.6), (-118.4, 72.6), (-114.0, 74.2), (-108.0, 74.4), (-58.0, 75.0)])
    for s in np.arange(0, line.length, 2.3):
        p = np.array(line.interpolate(s).coords[0])
        y = float(S.ground([p])[0])
        if s < 57:
            r, c = 0.42, up(p, y + 0.38)
            a = np.linspace(-1.2, np.pi / 2, 7)
            d.lathe([(r * np.cos(e), r * np.sin(e)) for e in a], center=c, sides=12, color=(152, 76, 38), mat=PAINT)
            spin = rng.uniform(0, np.pi)
            for t, w in ((spin, 0.0), (spin + np.pi / 2, 0.0), (0.0, None)):  # its seams
                e = np.linspace(0, 2 * np.pi, 17)
                ring_ = [(c[0] + (r + 0.002) * np.cos(q) * np.cos(t), c[1] + (r + 0.002) * np.sin(q), c[2] + (r + 0.002) * np.cos(q) * np.sin(t)) if w is not None else (c[0] + (r + 0.002) * np.cos(q), c[1], c[2] + (r + 0.002) * np.sin(q)) for q in e]
                d.tube(ring_, 0.011, sides=3, color=(26, 22, 20), mat=PAINT, caps=False)
        elif min(np.linalg.norm(p - q) for q in masts) > 0.7:
            d.lathe([(0.11, 0), (0.11, 0.9), (0.0, 0.98)], center=up(p, y), sides=7, color=(34, 35, 37), mat=PAINT)
    for p in ((-88.0, 61.0), (-91.4, 53.0), (-94.8, 45.0), (-85.4, 55.8), (-88.6, 47.2)):  # picnic tables
        y = float(S.ground([p])[0]) + 0.06
        d.box(up(p, y + 0.74), (1.8, 0.05, 0.75), yaw=0.4, color=(40, 42, 44), mat=PAINT)
        for o in (-0.7, 0.7):
            q = np.asarray(p) + np.array([np.sin(0.4), np.cos(0.4)]) * o
            d.box(up(q, y + 0.44), (1.8, 0.05, 0.28), yaw=0.4, color=(40, 42, 44), mat=PAINT)
        along_, across = np.array([np.cos(0.4), -np.sin(0.4)]), np.array([np.sin(0.4), np.cos(0.4)])
        for o in (-0.62, 0.62):  # splayed legs and the bar that carries the benches
            m = np.asarray(p) + along_ * o
            d.beam(up(m - across * 0.8, y + 0.4), up(m + across * 0.8, y + 0.4), 0.05, 0.07, color=(40, 42, 44), mat=PAINT)
            for s in (-1, 1):
                d.beam(up(m + across * s * 0.62, y), up(m + across * s * 0.2, y + 0.72), 0.05, 0.07, color=(40, 42, 44), mat=PAINT)
        taken.append(shapely.Point(p).buffer(1.5))
    return shapely.union_all(taken)


def fans(S, front, taken):
    """People before a game: in line at the doors and the box office, in twos and threes on the terraces. They are there only
    while the arena wears its evening dress. A photograph of a wet game night shows such a crowd; who stands where is invented."""
    b, rng = MeshBuilder("arena-fans"), np.random.default_rng(901)
    poses = [figures.standing(*q) for q in ((0.0, 0.0), (0.12, 0.0), (0.22, 0.0), (0.1, 0.7), (-0.18, 0.35), (-0.08, 0.0))]
    coats, caps = figures.COATS + [(36, 41, 58), (36, 41, 58), (88, 106, 130)], figures.HAIR[:6] + [(36, 41, 58), (36, 41, 58), (30, 31, 34)]  # the home side wears blue
    here = []

    def one(p, facing, loose=0.25):
        p, y = np.asarray(p), float(S.ground([p])[0]) + 0.07
        a = np.arctan2(facing[1], facing[0]) + rng.normal(0, loose)
        b.ground = y - 0.05
        figures.put(b, poses[rng.integers(6)], p, (np.cos(a), np.sin(a)), y, [c[rng.integers(len(c))] for c in (coats, figures.TROUSERS, figures.SKIN, caps, [(26, 26, 28), (70, 52, 38), (196, 194, 188)])])
        here.append(p)

    for s in (11.0, 16.4, 22.2, 28.0, 33.6):  # one line to every pair of open doors
        for k in range(rng.integers(3, 8)):
            one(front.p(s + rng.normal(0, 0.14), 1.7 + 0.86 * k + rng.normal(0, 0.1)), -OUT)
    c, r = np.array([-80.9, 4.2]), 12.7
    for a in (148, 168, 198):  # at the windows of the box office
        n = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
        for k in range(rng.integers(1, 4)):
            one(c + n * (r + 0.55 + 0.9 * k), -n)
    for _ in range(400):
        if len(here) > 74:
            break
        m = np.array(front.p(rng.uniform(0, front.n), rng.choice([rng.uniform(5, 11.5), rng.uniform(16.5, 40)])))
        if taken.distance(shapely.Point(m)) < 0.9 or min(np.linalg.norm(m - q) for q in here) < 2.2:
            continue
        n, turn = rng.integers(2, 5), rng.uniform(0, 2 * np.pi)
        for k in range(n):
            o = np.array([np.cos(turn + 2 * np.pi * k / n), np.sin(turn + 2 * np.pi * k / n)])
            one(m + o * (0.42 + 0.07 * n), -o)
    light = Lamps()
    for s in np.arange(9.6, 42, 4.1):
        light.add(front.at(s, 4.8, 2.3), 260, (255, 214, 160), 0.6)
    S.guests.append((shine(b, light, WITH_POWER), 260, "arena"))


def smooth(points, step=3.0):
    """Even points along a curve through the given ones (Catmull-Rom)."""
    q = np.asarray(points, float)
    q = np.concatenate([[2 * q[0] - q[1]], q, [2 * q[-1] - q[-2]]])
    out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        n = max(1, int(np.linalg.norm((c - b)[:2]) / step))
        for t in np.arange(n) / n:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array([*out, q[-2]])


def edges(q):
    """Both edges of a ramp (east, north, height, width to its right, width to its left) and the directions to its left."""
    t = np.gradient(q[:, :2], axis=0)
    n = np.stack([-t[:, 1], t[:, 0]], 1) / np.linalg.norm(t, axis=1)[:, None]
    return q[:, :2] - n * q[:, 3:4], q[:, :2] + n * q[:, 4:5], n


def deck_lamp(S, p, y, h=8.0):
    """Light pole of a parking deck with two flat heads."""
    S.b.tube([up(p, y), up(p, y + h)], [0.12, 0.08], sides=5, color=(120, 104, 90), mat=PAINT)
    for s in (-1, 1):
        S.d.box(up((p[0], p[1] + 0.75 * s), y + h), (0.34, 0.14, 0.8), color=(110, 96, 84), mat=PAINT)
        S.d.box(up((p[0], p[1] + 0.8 * s), y + h - 0.08), (0.26, 0.04, 0.6), color=(228, 240, 255), mat=LAMP, light=14.0, skip=("+y",))


def plaza_tower(S, grey):
    """Lifts behind a tall wall of glass, stairs with lit landings beside them, a low link to the museum.
    Plans and heights from the lidar, fronts from a picture taken at dusk; the sponsor's badge on top is left out."""
    b, d = S.b, S.d
    steel = {"color": (46, 48, 50), "mat": PAINT}
    lift, stair = rect(-63, 53.3, -52.7, 57.5), rect(-52.7, 49.8, -45.9, 55.2)
    south, east, f, west = S.faces(lift)
    top, a, c = 19.35, 1.13, 7.76
    for g in (south, east, west):
        g.plane(FOOT, top, **grey)
    for s0, s1, y0 in ((0, a, FOOT), (c, f.n, FOOT), (a, c, 17.35)):
        f.plane(y0, top, s0, s1, **grey)
    f.plane(FOOT, 0.15, a, c, color=(110, 110, 106), mat=CONCRETE)
    for k, (s0, s1) in enumerate(((a, 2.98), (3.2, 5.7), (5.92, c))):
        w = round((s1 - s0) * 32) / 32
        f.plane(0.15, 17.35, s0, s1, 0.02, win=dict(bay=w, storey=3.4375, w=w - 0.06, h=3.38, mull=(w / 2, 2.65), bar=0.07, frame=(176, 182, 180), glass=(34, 48, 46), mirror=0.4, blinds=0, use=PARKING, cool=True, level=0.012, seed=0.75), cols=1, rows=5, cell=(k, 0), **steel)
    f.ribs([3.09, 5.81], FOOT, top + 0.05, 0.24, 0.16, 0.0, "b", **steel)
    f.ribs([a, c], FOOT, 17.35, 0.12, 0.08, 0.0, "b", **steel)
    for g in S.faces(lift):  # joints of the panels
        g.rails([3.6 + 3.4375 * k for k in range(5)], 0.05, 0.02, *((0, a) if g.o[1] > 0.9 else (0, g.n)), b=d, color=(120, 120, 116))
    roof(b, lift, 18.5, top - 18.5, 0.25, (206, 204, 198), grey["color"], CONCRETE, coping=steel["color"])
    south, east, f, west = S.faces(stair)
    for g in (south, east, west):
        g.plane(FOOT, 17.9, **grey)
    rows = [0.6 + 3.4 * k for k in range(5)]
    f.cut([box(s0, y, s1, y + 2.15) for y in rows for s0, s1 in ((0.75, 2.85), (3.4, 4.6))], FOOT, 17.9, depth=0.9, behind=dict(win=dict(bay=1.5, storey=2.375, w=1.48, h=2.3, mull=(0, 0), bar=0.02, frame=(120, 110, 96), glass=(80, 70, 58), use=PARKING, deck=True, level=0.035, seed=0.7), color=(120, 110, 96)), **grey)
    f.rails([y - 0.25 for y in rows], 0.04, 0.02, b=d, color=(120, 120, 116))
    for y in rows:
        d.box(f.at(1.8, y + 1.7, -0.6), (1.2, 0.12, 0.12), yaw=f.yaw, color=(255, 214, 160), mat=LAMP, light=6.0, skip=("+z",))
        railing(d, [(*f.p(s, -0.12), y) for s in (0.75, 2.85)], 1.0, 1.0, "rails", color=(60, 62, 64))
    roof(b, stair, 17.2, 0.7, 0.25, (206, 204, 198), grey["color"], CONCRETE)
    for q, y in ((rect(-69.4, 55, -63, 57.5), 3.5), (rect(-69.0, 57.5, -63, 59.6), 2.65)):
        solid(b, q, y - 0.45, y, color=(120, 122, 124), mat=PAINT, bottom=True, top_kw=dict(color=(186, 188, 186)))
    for u in (-68.8, -63.3):
        b.box(up((u, 59.3), 1.0), (0.2, 2.5, 0.2), skip=("-y", "+y"), **steel)


def forum_garage():
    """Four decks with a long curved ramp round their south-east side. No photograph of its street fronts was found: the brick
    piers and pale bands follow the research note, the ramps, roofs and stall lines the lidar and the aerial."""
    S = Site("fedexforum_garage")
    b, d = S.b, S.d
    brick, band = {"color": (134, 88, 72), "mat": BRICK}, {"color": (190, 182, 166), "mat": CONCRETE}
    grey = {"color": (164, 164, 160), "mat": CONCRETE}
    floor = {"color": (150, 145, 136), "mat": CONCRETE}
    levels = [3.7, 7.1, 10.5, 13.9]
    inner = smooth([(-20, -45.7), (0.5, -39.4), (15.7, -31), (30.5, -20.2), (45.6, -6.1), (57, 5.5)], 6.0)
    outer = smooth([(-30, -57), (-15, -54.4), (0, -50), (13, -44.4), (26, -36.5), (39, -26.6), (50.5, -16.5), (62, -5.5), (71, 4.4), (75, 13), (75.2, 22), (72, 29), (66.5, 33.2), (58, 34.6)], 5.0)
    deck = Polygon([(-72, 4.5), (-46, 4.5), (-46, -38), (-36, -38), (-36, -50), (-30, -50), *outer[:1], *outer[:6], *inner[2:], (57, 34), (39, 34), (39, 47), (22, 55), (-72, 55)]).buffer(0)
    ramp_w = box(-46.1, -28, -36, 4.6)
    # Rows of stalls as the aerial of June 2025 shows them, 2.59 m each, and the painted islands at their ends
    masts = [(u, v) for u in (-54, -35, -16.5, 1.5, 20) for v in (39.5, 16.5)] + [(u, -2) for u in (-16.5, 1.5, 20)] + [(-16.5, -20), (1.5, -20), (38.5, 8.0)]
    roofs = Stalls(S, 13.9, masts, color=floor["color"])
    for u, lo, n in ((-53.1, 15.4, 10), (-34.4, 15.4, 10), (-15.9, -28.65, 27), (2.4, -20.88, 24), (20.9, -5.34, 18), (39.2, 8.7, 6)):
        roofs.row((u, lo), (u, lo + 2.59 * n), n, 5.6, both=True)
    for a, c, n, deep in (((20.9, -10.52), (20.9, -5.34), 2, 5.6), ((56.3, 14.3), (56.3, 29.84), 6, 4.6), ((-71.3, 45.4), (-71.3, 9.14), 14, 5.0),
                          ((-33.4, 4.0), (-33.4, -27.08), 12, 4.6), ((-64.95, 4.8), (-36.46, 4.8), 11, 4.3), ((7.4, 54.1), (-46.99, 54.1), 21, 5.2)):
        roofs.row(a, c, n, deep)
    edge = shapely.LineString(inner).offset_curve(0.45)
    fan = [np.array(edge.interpolate(s).coords[0]) for s in np.arange(7.0, 84.0, 2.64 * 3)]
    for p, q in zip(fan, fan[1:]):  # in threes round the curve
        t = (q - p) / np.linalg.norm(q - p) * 0.35
        roofs.row(p + t, q - t, 3, 4.9)
    roofs.line([(-21.4, -28.9), (-20.2, -31.2), (-16, -32), (-11.6, -31.2), (-10.3, -28.9)]).line([(-3.1, -21), (-2.6, -25.4), (0, -25.7), (2.6, -24.1), (8, -21)])
    roofs.line([(26.4, -5.5), (26.1, -6.9), (19, -13.3), (16.4, -13.2), (15.3, -11)]).line([(33.6, 8.6), (33.8, 5.6), (35.6, 4), (38.4, 4), (40.9, 6.4), (44.8, 8.6)])
    roofs.line([(33.6, 24.4), (33.6, 25.5), (44.8, 25.5), (44.8, 24.4)]).line([(-36.3, 9), (-32.6, 8.6), (-29.6, 6.8), (-28.8, 4.2)]).line([(-71.2, 48), (-66.3, 48), (-66.3, 45.6)])
    for k in range(4):
        roofs.line([(-70.9 + 1.3 * k, 47.9), (-69.9 + 1.3 * min(k, 2.7), 45.6)])
    # East, north and height of a line along the long ramp, and how far it reaches to the street and to the decks
    line = smooth([(-24, -51, 13.9, 5.4, 4.8), (-5, -46, 12.7, 5.6, 4.7), (10, -40, 11.2, 5.8, 5.1), (25, -32, 10.0, 4.9, 5.8), (40, -20.8, 8.3, 4.0, 7.0),
                   (55, -6.6, 7.1, 3.1, 7.0), (65.5, 6.5, 5.9, 5.1, 4.4), (69.3, 17.5, 4.9, 6.6, 4.1), (66, 27.4, 4.1, 4.4, 6.6), (57, 29.4, 3.7, 4.2, 5.8)], 4.0)
    roofs.deck(deck, holes=[ramp_w, Polygon([*edges(line)[0], *edges(line)[1][::-1]]).buffer(0)])
    # The cut in the deck where the west ramp comes up: a wall on the deck's side, the dark of the floor below at its foot
    f = S.face((-36, 4.6), (-36, -28))
    f.poly(Polygon([(0, 10.2), (f.n, 13.6), (f.n, 13.9), (0, 13.9)]), **band)
    f.block(0, 24.5, 13.9, 14.95, 0.0, -0.22, "", b=b, **band)
    S.face((-46.1, 4.6), (-36, 4.6)).plane(9.8, 13.9, color=(16, 16, 17)).block(0, 10.1, 13.9, 14.95, 0.0, -0.22, "", b=b, **band)
    # Ramps: the straight one on the west side, the long one round the outside
    for q in (np.array([(-41, 4.4, 10.6, 5, 5), (-41, -28, 13.9, 5, 5)], float), line):
        street, inside, n = edges(q)
        for lo, side in ((0.0, 1), (0.55, -1)):
            for i in range(len(q) - 1):
                v = [up(street[i], q[i, 2] - lo), up(street[i + 1], q[i + 1, 2] - lo), up(inside[i + 1], q[i + 1, 2] - lo), up(inside[i], q[i, 2] - lo)]
                b.flat(v, [(0, 1, 2, 3) if side > 0 else (3, 2, 1, 0)], **floor, ao=1.0 if side > 0 else 0.5, light=0.0004 if side > 0 else 0.0)
        for e, edge in ((-1, street), (1, inside)):
            for i in range(len(q) - 1):
                if e > 0 and q is line and q[i, 1] < 3:  # there the decks begin
                    continue
                p0, p1 = edge[i], edge[i + 1]
                y0, y1 = q[i, 2], q[i + 1, 2]
                for o, flip in ((0.0, False), (-0.22, True)):
                    a, c = p0 + n[i] * e * o, p1 + n[i + 1] * e * o
                    v = [up(a, y0 - 0.6), up(c, y1 - 0.6), up(c, y1 + 1.05), up(a, y0 + 1.05)]
                    front = (e < 0) != flip
                    b.flat(v if front else v[::-1], [(0, 1, 2, 3)], **band)
                v = [up(p0, y0 + 1.05), up(p1, y1 + 1.05), up(p1 - n[i + 1] * e * 0.22, y1 + 1.05), up(p0 - n[i] * e * 0.22, y0 + 1.05)]
                b.flat(v if e < 0 else v[::-1], [(0, 1, 2, 3)], **band)
    # Brick piers carry the outer edge of the ramp once it has left the front of the decks
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line[:, :2], axis=0), axis=1))])
    for s in np.arange(11.5, length[-1] - 1, 8.5):
        p = np.array([np.interp(s, length, line[:, k]) for k in range(4)])
        q = np.array([np.interp(s + 0.5, length, line[:, k]) for k in range(4)])
        t = (q - p)[:2] / np.linalg.norm((q - p)[:2])
        o = p[:2] + np.array([t[1], -t[0]]) * (p[3] - 0.15)
        yaw = np.arctan2(t[1], t[0])
        g = float(S.ground([o])[0])
        b.box(up(o, (g - 0.6 + p[2] - 0.5) / 2), (1.1, p[2] - g + 0.1, 0.9), yaw=yaw, skip=("-y",), **brick)
        b.box(up(o, p[2] + 0.2), (1.3, 1.9, 1.06), yaw=yaw, skip=("-y",), **brick)
        b.box(up(o, p[2] + 1.2), (1.4, 0.16, 1.16), yaw=yaw, **band)
    # Fronts of the decks
    deckwin = dict(cool=True, level=0.02)
    for p, q in zip(inner, inner[1:]):
        f = S.face(p, q)
        f.plane(FOOT, 0.4, **brick)
        decks(f, 0.4, 13.9, 4, 1, win=deckwin, pier=0.7, rail=1.05, depth=0.5, seed=0.2, **band)
        f.plane(13.9, 14.95, **band)
        f.block(0, f.n, 14.9, 14.96, 0.05, -0.25, "b", **band)
        g = S.face(q, p)
        g.plane(13.9, 14.95, out=0.2, **band)
    ring = [(-72, 4.5), (-46, 4.5), (-46, -38)]
    for a, c, cols, foot in ((ring[0], ring[1], 3, -2.6), (ring[1], ring[2], 5, -1.6), ((57, 5.5), (57, 34), 3, -0.4), ((57, 34), (39, 34), 2, -0.4), ((-46, -38), (-36, -38), 1, FOOT)):
        f = S.face(a, c)
        ramped = a == ring[1]
        f.plane(foot - 1.2, 0.3, **brick)
        w = (f.n - 1.1) / cols
        for y, h in ((3.2, 1.55), (6.6, 1.55), (10.0, 1.55), (13.4, 1.55)):
            if ramped and y > 8:
                continue
            f.block(0, f.n, y, y + h, -0.12, -0.5, "lr", **band)
            f.block(0, f.n, y + h, y + h + 0.05, -0.06, -0.55, "b", b=d, **band)
        f.plane(0.3, 10.2 if ramped else 13.4, out=-0.5, win=dict(bay=4.25, storey=3.40625, w=4.2, h=3.35, deck=True, use=PARKING, frame=(120, 118, 112), seed=0.3, mull=(0, 0)) | deckwin, cols=max(1, round(f.n / 4.25)), rows=3 if ramped else 4, color=(60, 60, 60))
        f.ribs([0.55 + w * k for k in range(cols + 1)], foot - 1.2, 10.4 if ramped else 14.6, 1.1, 0.18, -0.5, "b", **brick)
        for k in range(cols + 1):
            if not ramped:
                f.block(w * k - 0.1, w * k + 1.2, 14.6, 14.85, 0.26, -0.6, "", **band)
        if ramped:  # the wall climbs with the ramp behind it
            f.poly(Polygon([(0, 10.2), (f.n, 10.2), (f.n, 13.6), (32.5, 13.6), (0, 10.4)]), out=-0.2, **band)
            for k in range(cols + 1):
                s = 0.55 + w * k
                f.block(s - 0.55, s + 0.55, 10.4, 11.6 + 3.3 * min(1, s / 32.5), 0.18, -0.5, "b", **brick)
    for a, c, y in (((-72, 55), (-72, 48), 14.95), ((39, 47), (22, 55), 14.95), ((39, 34), (39, 47), 14.95), ((22, 55.2), (-45.9, 55.2), 16.75), ((-63, 55), (-72, 55), 15.0)):  # behind the arena
        S.face(a, c).plane(FOOT, y, **(brick if y == 14.95 else grey))
        S.face(c, a).plane(13.9, y, out=0.2, **(band if y == 14.95 else grey))
        S.face(a, c).block(0, np.hypot(*np.subtract(a, c)), y, y + 0.05, 0.03, -0.25, "b", **(band if y == 14.95 else grey))
    S.face((-30, -50), (-30, -57)).plane(FOOT, 14.95, **brick)
    S.face((-36, -38), (-36, -50)).plane(FOOT, 14.95, **brick)
    S.face((-15, -54.4), (-16.5, -43.4)).plane(FOOT, 13.4, **brick)
    f = S.face((-30, -57), (-15, -54.4))
    f.plane(FOOT, 0.4, **brick)
    decks(f, 0.4, 13.9, 4, 2, win=deckwin, pier=0.9, rail=1.05, depth=0.5, seed=0.2, **band)
    f.plane(13.9, 14.95, **band)
    solid(b, rect(-46, -52, -36, -38), -2.0, 6.7, **brick, top_kw=floor)
    S.face((-46, -52), (-36, -52)).cut([box(0.8, -0.4, 4.6, 3.6), box(5.4, -0.4, 9.2, 3.6)], -2.0, 5.6, out=0.05, depth=0.5, behind=dict(color=(26, 26, 28)), **band)
    # Stair towers
    for r, y in (((56.8, 10, 61.4, 16.4), 17.2), ((-36.2, -58.2, -30, -50), 17.8)):
        ring = rect(*r)
        for f in S.faces(ring):
            f.grid(0.5, 16.2, 1, 5, 1.0, 1.0, 0.3, win=dict(mull=(0.8, 0.9), bar=0.05, frame=(70, 72, 74), glass=(48, 58, 62), use=PARKING, cool=True, level=0.02, seed=0.6), **brick)
            f.plane(FOOT, 0.5, **brick)
            f.plane(16.2, y, **band)
        roof(b, ring, y, 0.35, 0.2, (206, 204, 198), (190, 182, 166), CONCRETE)
    for p in masts:
        deck_lamp(S, p, 13.9)
    # Empty on the aerial of a Tuesday in June; when there is a game the roof fills up. Which car stands where is invented
    rng = np.random.default_rng(41)
    full = standing(S, roofs.y, [(a, c, o, "".join(rng.choice(list("wkgsbrmt."), n, p=(0.24, 0.21, 0.16, 0.12, 0.09, 0.07, 0.02, 0.02, 0.07)))) for a, c, o, n in roofs.rows], "arena-cars")[0]
    S.guests.append((shine(full, overhead(19, 0.25)), 450, "arena"))
    plaza_tower(S, grey)
    S.place([*[(u, v) for u, v in ((-72, 4.5), (-46, 4.5), (-46, -52), (-36, -58))], *outer, (57, 34), (39, 34), (39, 47), (22, 55), (-72, 55)], 15)
    S.clear(rect(-68.5, 49.8, -45.9, 57.5))
    return S


def rock_n_soul():
    """Brick block of the museum and the club's offices: windows measured at the plaza end, repeated along the street."""
    S = Site("rock_n_soul")
    b, d = S.b, S.d
    brick, trim = {"color": (138, 74, 58), "mat": BRICK}, {"color": (200, 190, 170), "mat": STONE}
    pane = dict(mull=(0, 0.95), bar=0.05, frame=(196, 190, 176), glass=(44, 52, 58), mirror=0.15, blinds=0.35, use=OFFICE)
    shop = dict(mull=(1.0, 0.9), bar=0.06, frame=(186, 184, 176), glass=(34, 38, 40), use=OFFICE + ONE_ROOM, shop=True, level=0.03, blinds=0)
    top, right = 19.2, 20.0
    rows = [(14.6, 1.8), (10.3, 1.8), (6.2, 1.8)]
    NW, NE = (-11.5, 28.6), (3.1, 30.9)

    def windows(f, at, w, y1, lo=4.7, s0=0.0, s1=None):
        f.cut([box(s - w / 2, y, s + w / 2, y + h) for s in at for y, h in rows], lo, y1, s0, s1, depth=0.2, behind=dict(win=pane | dict(bay=max(1.0, round(w * 16) / 16), storey=1.8125, w=w - 0.02, h=1.78, mull=(w / 2 if w > 1.4 else 0, 0.95), seed=0.3), color=(196, 190, 176)), **brick)
        for s in at:
            for y, h in rows:
                f.block(s - w / 2 - 0.05, s + w / 2 + 0.05, y - 0.16, y, 0.07, 0.0, b=d, **trim)

    def belts(f, y1):
        f.rails([4.4], 0.42, 0.12, b=b, color=(104, 58, 48), mat=PAINT)
        f.moulding([(0, 0), (0.08, 0.03), (0.08, 0.26), (0, 0.3)], 17.8, **trim)
        f.moulding([(0, 0), (0.1, 0.02), (0.1, 0.2), (0, 0.24)], y1 - 0.24, **trim)

    def ground(f, s0, s1, cols):
        """Glass set back behind round pale columns."""
        q = (s1 - s0) / cols
        w = round(q * 32) / 32
        f.plane(FOOT, 4.4, s0, s1, -1.1, win=shop | dict(bay=w, storey=5.875, w=w - 0.1, h=4.2, lift=0.85, seed=0.5), cols=cols, rows=1, color=(150, 146, 136))
        b.flat([f.at(s0, 4.4, -1.1), f.at(s1, 4.4, -1.1), f.at(s1, 4.4, 0), f.at(s0, 4.4, 0)], [(0, 1, 2, 3)], color=(170, 160, 140), ao=0.6)
        for k in range(cols + 1):
            b.lathe([(0.3, 0), (0.3, 5.9)], center=f.at(s0 + q * k, FOOT, -0.4), sides=12, color=(200, 192, 176), mat=CONCRETE)

    # Plaza end: the entrance bay stands a little forward and higher
    f = S.face(NE, NW)
    windows(f, [2.6, 5.6, 8.6, 11.6], 1.15, top)
    belts(f, top)
    ground(f, 0.4, f.n - 0.4, 4)
    f = S.face((10.5, 32.0), (3.1, 32.0))
    f.cut([box(s - 0.88, y, s + 0.88, y + 1.9) for s in (1.95, 5.45) for y, _ in rows[:2]] + [box(0.7, FOOT, 6.7, 7.9)], FOOT, right, depth=0.25, behind=dict(win=pane | dict(bay=0.875, storey=1.9, w=0.84, h=1.86, mull=(0, 0.95), blinds=0.3, seed=0.36), color=(196, 190, 176)), **brick)
    f.plane(FOOT, 7.9, 0.7, 6.7, -0.24, win=shop | dict(bay=1.5, storey=4.703125, w=1.44, h=4.6, mull=(0, 1.1), seed=0.55, level=0.05), cols=4, rows=2, color=(150, 146, 136))
    f.moulding([(0, 0), (0.08, 0.03), (0.08, 0.26), (0, 0.3)], 17.8, **trim)
    f.moulding([(0, 0), (0.1, 0.02), (0.1, 0.2), (0, 0.24)], right - 0.24, **trim)
    f.block(0.2, 7.2, 5.2, 5.5, 1.7, -0.1, b=b, color=(46, 44, 44), mat=PAINT)
    letters(b, "MEMPHIS GRIZZLIES", f.at(3.7, 5.55, 1.55), f.right, 0.5, "bebas-neue", spacing=0.06, depth=0.08, color=(206, 214, 226), light=0.12, mat=SIGN)
    for s in (1.6, 3.7, 5.8):
        d.box(f.at(s, 5.17, 1.0), (0.3, 0.06, 0.3), yaw=f.yaw, color=WARM, mat=LAMP, light=6.0, skip=("+y",))
    for a, c in (((3.1, 32.0), (3.1, 30.9)), ((3.1, 24.0), (3.1, 32.0))):
        S.face(a, c).plane(FOOT if a[1] > 30 else top, right, **brick)
    # Third Street side
    f = S.face(NW, (-11.5, -31.2))
    m = 11
    w = f.n / m
    windows(f, [w * (k + 0.5) for k in range(m)], 1.75, top)
    belts(f, top)
    f.ribs([w * k for k in range(m + 1)], FOOT, 17.8, 0.7, 0.16, 0.0, "tb", **brick)
    ground(f, 0.5, f.n - 0.5, 12)
    # Yard end, and the walls that look over the garage roof
    f = S.face((-11.5, -31.2), (8.0, -31.2))
    windows(f, [2.6 + 3.55 * k for k in range(5)], 1.15, top, lo=-2.4)
    f = S.face((8.0, -31.2), (8.0, 13.0))
    f.plane(13.0, top, **brick)
    S.face((8.0, 13.0), (10.5, 13.0)).plane(13.0, top, **brick)
    f = S.face((10.5, 13.0), (10.5, 32.0))
    windows(f, [8.6, 12.2, 15.8], 1.75, right, lo=FOOT)
    f.moulding([(0, 0), (0.1, 0.02), (0.1, 0.2), (0, 0.24)], right - 0.24, **trim)
    plan = [(-11.5, -31.2), (8, -31.2), (8, 13), (10.5, 13), (10.5, 32), (3.1, 32), NE, NW]
    lid(b, plan, 18.6, color=(226, 224, 220))
    upright(b, grow(plan, -0.3), 18.6, top, inward=True, **brick)
    sweep(b, ccw(plan), [(-0.3, 0), (-0.3, 0.1), (0.06, 0.1), (0.06, 0)], top, **trim)
    solid(b, rect(1.9, -30.9, 7.7, -23.4), 18.4, 21.9, **brick, top_kw={"color": (226, 224, 220), "mat": MATTE})
    equipment(d, rect(-9, -20, 5, 20), 18.6, seed=4, density=0.03)
    # Video board on the roof
    f = S.face((4.0, 31.2), (-8.6, 29.2))
    f.block(0, f.n, 19.7, 24.4, 0.0, -1.3, b=b, color=(30, 32, 36), mat=PAINT)
    b.flat([f.at(0.25, 19.9, 0.02), f.at(f.n - 0.25, 19.9, 0.02), f.at(f.n - 0.25, 24.2, 0.02), f.at(0.25, 24.2, 0.02)], [(0, 1, 2, 3)], color=(255, 255, 255), mat=SCREEN, light=0.35, prog=WITH_POWER)
    for s in np.linspace(0.8, f.n - 0.8, 5):
        b.beam(f.at(s, 18.6, -0.6), f.at(s, 19.8, -0.6), 0.14, 0.14, color=(70, 72, 76), mat=PAINT)
        d.beam(f.at(s, 18.7, -3.4), f.at(s, 23.2, -1.3), 0.12, 0.12, color=(70, 72, 76), mat=PAINT)
        d.beam(f.at(s, 18.7, -3.4), f.at(s, 18.7, -0.6), 0.12, 0.12, color=(70, 72, 76), mat=PAINT)
    # Round neon sign on the corner: a black record with a guitar-red rim
    c = np.array([-12.9, 26.6])
    for e in (1, -1):
        g = S.face((c[0] - 1.9, c[1]), (c[0] + 1.9, c[1])) if e > 0 else S.face((c[0] + 1.9, c[1]), (c[0] - 1.9, c[1]))
        g.disc(1.9, 12.2, 1.85, 0.14, color=(24, 22, 26), mat=PAINT)
        for r, col, kcd in ((1.78, (255, 70, 36), 1.8), (1.52, (255, 190, 60), 1.4)):
            d.tube([g.at(1.9 + r * np.cos(a), 12.2 + r * np.sin(a), 0.2) for a in np.linspace(0, 2 * np.pi, 29)], 0.035, sides=5, color=col, mat=LIGHTBOX, light=kcd, prog=WITH_POWER)
        g.text(1.9, 12.45, "ROCK 'N'", 0.52, 0.16, d, font="righteous", depth=0.05, color=(255, 236, 200), mat=LAMP, light=0.9, prog=WITH_POWER)
        g.text(1.9, 11.6, "SOUL", 0.72, 0.16, d, font="righteous", depth=0.05, color=(90, 200, 255), mat=LAMP, light=0.9, prog=WITH_POWER)
        g.text(1.9, 11.05, "MUSEUM", 0.28, 0.16, d, font="righteous", depth=0.04, color=(255, 236, 200), mat=LAMP, light=0.7, prog=WITH_POWER)
    for y in (11.4, 13.0):
        b.beam(up((-11.5, 26.6), y), up((-13.4, 26.6), y), 0.12, 0.12, color=(60, 60, 64), mat=PAINT)
    S.place(plan, 24)
    return S


def fedexforum():
    S = Site("fedexforum")
    drum(S)
    ring(S)
    big_roof(S)
    front, _ = pavilion(S)
    side_blocks(S)
    box_office(S)
    pylon(S)
    fans(S, front, plaza(S))
    bent_text(S.b, "FedExForum", C, R + 0.12, 3.0, 8.4, 5.5, "jost", weight=800, spacing=-0.02, depth=0.3, color=(236, 236, 232), mat=PAINT, light=0.04, prog=WITH_LAMPS, side=(150, 150, 146), curve=4)
    body = [*arc(C, 71.4, -60, 60, 12), (63.5, 77.3), (-5, 77.3), (-5, 67), (-35.3, 68), *FRONT, (-88, -9.9), (-54.3, -25.5), (-32.2, -35.4), (-25.3, -57.4), (17.2, -76), (47.5, -70)]
    S.place(body, 41)
    return S
