"""The Mid-South Coliseum of 1964, closed since 2006.

Dome, ring roof and wings from the lidar of 2017, leaning ring and canopy from a photograph, plan of the canopy from the
aerial photograph of June 2025.
"""
from .kit import *  # noqa: F403

G = 93.0 - NAVD  # the drive on the west side
BASE = 98.8 - NAVD  # roof of the lower storey
RIMH = 108.7 - NAVD
TOP = 124.6 - NAVD
WHITE = dict(color=(186, 183, 172), mat=MATTE)
FIN = dict(color=(192, 189, 178), mat=MATTE)
TAN = dict(color=(150, 128, 94), mat=BRICK)
DOME = dict(color=(186, 188, 188), mat=PAINT)
SLAB = dict(color=(168, 164, 152), mat=CONCRETE)
LETTER = dict(color=(62, 146, 188), mat=PAINT)
N = 30


def dome(S, c):
    b = S.main
    R = (50.6 ** 2 + (TOP - RIMH) ** 2) / (2 * (TOP - RIMH))
    r = np.array([50.6, 46, 41, 35, 28, 20, 12, 3.6])
    line = [(x, TOP - R + np.sqrt(R * R - x * x)) for x in r]
    turned(b, c, [(51.0, RIMH - 0.5), (51.0, RIMH - 0.05), (50.6, RIMH)], 60, soft=False, **(DOME | dict(color=(150, 150, 146))))
    turned(b, c, [(50.4, RIMH - 0.5), (51.0, RIMH - 0.5)], 60, soft=False, ao=0.6, **DOME)
    turned(b, c, line, 60, **(DOME | dict(mat=CORRUGATED)), grain=0.45)
    turned(b, c, [(3.9, line[-1][1] - 0.2), (3.9, line[-1][1] + 1.7), (3.6, line[-1][1] + 1.9), (0.0, line[-1][1] + 2.1)], 20, soft=False, **DOME)


def ring(S, c):
    """The bowl's outside: panels leaning in between thirty slanted fins, brick and louvres at their foot."""
    b, d = S.main, S.fine
    turned(b, c, [(43.6, BASE - 0.4), (43.6, BASE + 1.0)], N * 2, soft=False, color=(96, 99, 102), mat=CORRUGATED)
    turned(b, c, [(43.6, BASE + 1.0), (43.6, BASE + 2.7)], N * 2, soft=False, **TAN)
    turned(b, c, [(43.6, BASE + 2.7), (47.0, BASE + 4.6), (49.0, BASE + 6.7), (49.6, BASE + 8.0), (49.7, BASE + 8.5)], N * 2, soft=False, ao=0.92, **WHITE)
    turned(b, c, [(50.4, BASE + 8.5), (50.7, RIMH - 0.4)], N * 2, soft=False, **FIN)
    turned(b, c, [(49.7, BASE + 8.5), (50.4, BASE + 8.5)], N * 2, soft=False, ao=0.6, **FIN)
    side = shapely.Polygon([(43.4, BASE - 0.2), (46.4, BASE - 0.2), (51.1, RIMH - 0.4), (49.4, RIMH - 0.4), (48.4, BASE + 6.7), (45.2, BASE + 3.4), (43.4, BASE + 1.6)])
    for k in range(N):
        a = 2 * np.pi * (k + 0.5) / N
        e, t = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        for s in (-0.42, 0.42):
            put = lambda q: np.stack([c[0] + e[0] * q[:, 0] + t[0] * s, q[:, 1], -(c[1] + e[1] * q[:, 0] + t[1] * s)], 1)
            n = np.array([t[0], 0.0, -t[1]]) * np.sign(s)
            flatten(b, side, put, n, turn=s > 0, **FIN)
        P = lambda r, h, s: np.array([c[0] + e[0] * r + t[0] * s, h, -(c[1] + e[1] * r + t[1] * s)])
        facing(b, [P(46.4, BASE - 0.2, -0.42), P(46.4, BASE - 0.2, 0.42), P(51.1, RIMH - 0.4, 0.42), P(51.1, RIMH - 0.4, -0.42)], np.array([e[0], 0.0, -e[1]]), **FIN)


def storey(S, c, F):
    """The lower storey with its flat ring roof, the wings on the east and the entrances."""
    b, d = S.main, S.fine
    out = 54.6
    pts = arc(c, out, 0, 360, 72)[:-1]
    for p, q in zip(pts, pts[1:] + pts[:1]):
        f = S.face(p, q, G)
        g = min(S.ground(p), S.ground(q)) - G
        f.wall(0, f.L, g - 1.5, BASE - G - 1.15, 0.0, **TAN)
    run(b, pts, [(0, 0), (0.5, 0.0), (0.5, 1.15), (0.0, 1.15)], BASE - 1.15, closed=True, **WHITE)
    g = shapely.Polygon(grow(ccw(pts), 0.5)).difference(shapely.Polygon(arc(c, 43.4, 0, 360, 72)))
    lid(b, g, BASE, color=(150, 148, 142), mat=MATTE)
    # Glass doors under the canopy on the west and at the two side entrances.
    glass = dict(frame=(150, 148, 142), glass=(24, 28, 30), use=CIVIC, level=0.0, blinds=0.0)
    for a0, a1 in ((166, 194), (82, 98), (262, 278)):
        e = arc(c, out + 0.06, a0, a1, 6)
        for p, q in zip(e, e[1:]):
            f = S.face(p, q, G)
            f.pane(0.15, f.L - 0.15, 0.1, 3.0, 0.0, mull=(3, 1), bar=0.1, color=(126, 124, 118), mat=PAINT, **glass)
            f.pane(0.15, f.L - 0.15, 3.2, 4.5, 0.0, mull=(3, 1), bar=0.1, color=(126, 124, 118), mat=PAINT, **glass)
    roof = dict(color=(120, 84, 58), mat=CONCRETE)
    for plan, top in (([(47.0, 38.0), (54.0, 48.5), (63.5, 29.0), (58.0, 23.5), (50.5, 26.5)], 97.1), ([(33.5, -45.0), (41.0, -55.5), (58.0, -36.5), (52.0, -31.5), (55.0, -21.0), (49.5, -20.0)], 97.0),
                      ([(49.0, -19.5), (64.5, -23.0), (68.5, -5.5), (66.5, 16.5), (50.0, 16.5)], 99.9), ([(51.5, 12.5), (60.0, 13.5), (60.0, 18.5), (51.5, 18.5)], 102.2)):
        r = [F(u + 1.0, v + 1.0) for u, v in plan]
        low = min(S.ground(p) for p in r) - 1.5
        walls(b, r, low, top - NAVD, **TAN)
        run(b, ccw(r), [(0, 0), (0.12, 0), (0.12, 0.5), (0, 0.5)], top - NAVD - 0.45, closed=True, **WHITE)
        deck(b, r, top - NAVD - 0.4, top - NAVD + 0.05, 0.3, roof=roof if top < 98 else dict(color=(96, 88, 80), mat=MATTE), wall=WHITE)
        for f in S.faces(r, G):
            if f.L > 12:
                h = S.ground(f.plan(f.L / 2)) - G
                f.studs(f.row(8.0), 3.2, h, h + 3.0, 0.05, 0.0, faces="f", fine=False, color=(92, 94, 94), mat=CORRUGATED)


def canopy(S, c, F):
    """The long bent porch on the drive, its pale blue letters on the roof's edge."""
    b, d = S.main, S.fine
    m = (c[0] + 1.6, c[1] + 1.5)
    r0, r1, a0, a1 = 70.6, 77.4, 147.5, 216.0
    h = 3.0
    band = [*arc(m, r1, a0, a1, 28), *arc(m, r0, a1, a0, 28)]
    y = G + h
    prism(b, band, y, y + 0.34, bottom=True, **SLAB)
    prism(b, [*arc(m, r0 + 0.2, 166, 194, 10), *arc(m, 53.6, 194, 166, 10)], y, y + 0.3, bottom=True, **SLAB)
    inner = np.linspace(a0 + 1.4, a1 - 1.4, 11)
    for i, a in enumerate(inner):
        e = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
        p, q = np.array(m) + e * (r0 + 0.4), np.array(m) + e * (r1 - 0.5)
        b.beam((p[0], y + 0.52, -p[1]), (q[0], y + 0.52, -q[1]), 0.35, 0.36, color=(190, 188, 180), mat=CONCRETE)
        k = np.array(m) + e * (r1 - 1.1)
        g = S.ground(tuple(k))
        yaw = np.degrees(np.arctan2(e[0], e[1]))
        b.box((k[0], (g - 1 + y) / 2, -k[1]), (1.0, y - g + 1, 0.55), yaw=yaw, **SLAB)
        k = np.array(m) + e * (r0 + 1.0)
        g = S.ground(tuple(k))
        b.box((k[0], (g - 1 + y) / 2, -k[1]), (0.5, y - g + 1, 0.4), yaw=yaw, **SLAB)
    # The words stand along the outer edge, read from the drive: they run from north to south.
    words = "MID-SOUTH COLISEUM"
    pitch = 2.4
    n = len(words)
    for i, ch in enumerate(words):
        if ch == " ":
            continue
        a = np.radians(181.0 + np.degrees((i - (n - 1) / 2) * pitch / r1))
        e = np.array([np.cos(a), np.sin(a)])
        t = np.array([-np.sin(a), np.cos(a)])
        at = np.array(m) + e * (r1 - 0.25)
        g, w = letters(ch, 1.02, "jost", 700, curve=3)
        plate(b, shapely.affinity.translate(g, -w / 2, 0), (at[0], y + 0.42, -at[1]), (t[0], 0.0, -t[1]), depth=0.12, side=dict(color=(40, 98, 130), mat=PAINT), back=True, **LETTER)
    for r in (r0 + 0.6, r1 - 0.6):
        for a in np.linspace(a0 + 5, a1 - 5, 7):
            lamp(d, (m[0] + r * np.cos(np.radians(a)), m[1] + r * np.sin(np.radians(a))), y - 0.02, 0.08, 0.6, sides=5)


def build(S):
    c = tuple(S.local([(7257.9, -2955.3)])[0])
    F = S.frame(7258.0, -2955.5, 0.0)
    S.on(G)
    dome(S, c)
    ring(S, c)
    storey(S, c, F)
    canopy(S, c, F)
    S.place("mid-south-coliseum", "Mid-South Coliseum", "Opened in 1964, designed by Merrill Ehrman and Robert Lee Hall. The Beatles played here on 19 August 1966. Closed since 2006, on the National Register since 2000; its future is not decided.",
            arc(c, 55.0, 0, 360, 40)[:-1], G - 1.0, TOP + 2.0)
    S.clear([F(47, 38), F(54, 50), F(66, 29), F(70, 0), F(66, -24), F(60, -36), F(42, -57), F(32, -46)])
    S.clear([*arc(c, 79.5, 146, 218, 20), *arc(c, 54.0, 218, 146, 20)])
