"""Clark Tower, the mark on the horizon east of the city: white ribs that run into round-headed arches under a flared cap.

Outline, roofs, garage and flagpole from the points of the lidar of 2017, ten and sixteen bays and the shape of the crown from photographs.
"""
from .kit import *  # noqa: F403

BASE = 97.43 - NAVD
WHITE = dict(color=(214, 212, 205), mat=CONCRETE, grain=0.4)
DARK = dict(color=(40, 42, 46), mat=PAINT)
TAN = dict(color=(132, 120, 104), mat=CONCRETE, grain=0.4)
GLASS_ = dict(frame=(62, 64, 66), glass=(92, 100, 106), mirror=0.32, blinds=0.4, use=OFFICE, level=0.019, cool=0.45)


def crown(f, n, foot, spring, apex, top, out, rib, depth, glass, white=WHITE, rows=(6, 4), light=0.0, bend=0.72):
    """Round-headed arches between ribs that spread and lean outwards into a cornice, with mitred corners at both ends.

    f: the plane of the ribs' faces; n: bays; rib, depth: size of a rib; bend: how high in the arch the flare begins."""
    b = f.b
    pitch, half = (f.L - rib) / n, ((f.L - rib) / n - rib) / 2
    y = np.concatenate([[foot], spring + (apex - spring) * np.sin(np.linspace(0, np.pi / 2, rows[0] + 1)), np.linspace(apex, top, rows[1] + 1)[1:]])
    w = np.where(y <= spring, half, half * np.sqrt(np.clip(1 - ((y - spring) / (apex - spring)) ** 2, 0, 1)))
    start = foot + (apex - foot) * bend
    t = np.clip((y - start) / (top - start), 0, 1)
    o = out * (1 - np.cos(t * 1.42)) / (1 - np.cos(1.42))
    slope = np.gradient(o, y)
    N = (f.away[None] - UP * slope[:, None]) / np.hypot(1, slope)[:, None]
    glow = np.repeat(light * (0.35 + 0.65 * t), 2) if light else 0.0
    k = rows[0] + 2  # rows of the arch itself
    for i in range(n):
        m = rib / 2 + (i + 0.5) * pitch
        left, right = (np.full(len(y), m - pitch / 2) if i else -o), (np.full(len(y), m + pitch / 2) if i < n - 1 else f.L + o)
        for x0, x1 in ((left, m - w), (m + w, right)):
            skin(b, np.stack([f.at(x0, y, o), f.at(x1, y, o)], 1), np.stack([N, N], 1), ao=np.repeat(1 - 0.25 * t, 2), light=glow, prog=SHOW if light else 0, **white)
        for s in (-1, 1):
            q = np.stack([f.at(m + s * w[: k - 1], y[: k - 1], -depth), f.at(m + s * w[: k - 1], y[: k - 1], o[: k - 1]), f.at(m + s * w[1:k], y[1:k], o[1:k]), f.at(m + s * w[1:k], y[1:k], -depth)], 1)
            facing(b, q, -s * f.right - UP * 0.3, ao=0.6, light=light * 0.8, prog=SHOW if light else 0, **white)
    f.win(rib / 2, f.L - rib / 2, foot, apex, 1, n, glass, out=-depth, **DARK)


def ribs(f, n, h0, h1, rib, depth, **look):
    """The upright ribs of one side; the outer sides of the corner ones belong to the neighbours."""
    s = np.linspace(rib / 2, f.L - rib / 2, n + 1)
    f.blocks([(x - rib / 2, x + rib / 2, h0, h1) for x in s], 0.0, -depth, faces="f", **look)
    f.blocks([(x - rib / 2, x + rib / 2, h0, h1) for x in s[1:]], 0.0, -depth, faces="l", **look)
    f.blocks([(x - rib / 2, x + rib / 2, h0, h1) for x in s[:-1]], 0.0, -depth, faces="r", **look)


def tower(S, F):
    b, d = S.on(BASE)
    U, V = 26.85, 16.78
    ring = [F(-U, -V), F(U, -V), F(U, V), F(-U, V)]
    RIB, DEEP = 0.5, 0.65
    LOBBY, LOW, FOOT, SPRING, APEX, TOP, CAP = 4.4, 5.8, 102.8, 104.2, 107.0, 110.3, 111.9
    for f, n in zip(S.faces(ring, BASE), (16, 10, 16, 10)):
        pitch = (f.L - RIB) / n
        f.win(RIB / 2, f.L - RIB / 2, LOW, FOOT, 30, n, dict(w=pitch - RIB, h=1.74, lift=1.1, recess=0.06, mull=((pitch - RIB) / 4, 0), bar=0.06, seed=3 + n) | GLASS_, out=-DEEP, cell=(0, 7 * n), **DARK)
        ribs(f, n, 0.0, FOOT, RIB, DEEP, **WHITE)
        f.blocks([(RIB + i * pitch, i * pitch + pitch, FOOT - 0.12, FOOT + 0.22) for i in range(n)], -0.3, -DEEP, faces="ftb", **WHITE)
        crown(f, n, FOOT + 0.22, SPRING, APEX, TOP, 2.05, RIB, DEEP, dict(w=pitch - RIB, h=APEX - FOOT - 0.3, recess=0.05, mull=((pitch - RIB) / 2, 2.2), bar=0.08, seed=9) | GLASS_, rows=(5, 3), light=0.0055)
        # Lobby behind the free ribs.
        g = f.sub(2.6, f.L - 2.6, -3.2)
        g.pane(0, g.L, 0.1, LOBBY, 0, (2 * n, 1), bar=0.07, frame=(120, 120, 116), glass=(70, 78, 80), mirror=0.15, use=OFFICE, level=0.012, blinds=0.0, color=(120, 118, 112))
    run(b, ring, [(-3.3, LOBBY), (0.25, LOBBY), (0.25, LOW), (-DEEP, LOW)], BASE, True, **WHITE)
    run(b, ring, [(2.05, TOP), (2.12, TOP + 0.05), (2.12, CAP - 0.25), (2.22, CAP - 0.2), (2.22, CAP), (1.7, CAP), (1.7, CAP - 0.75)], BASE, True, **WHITE)
    # Raised storey, plant room and the long mast with its flag.
    y = lambda h: BASE + h
    inner = [F(-24.85, -14.8), F(24.85, -14.8), F(24.85, 14.8), F(-24.85, 14.8)]
    lid(b, grow(ring, 1.72), y(CAP - 0.75), [inner], color=(84, 66, 52), mat=MATTE)
    deck(b, inner, y(114.5), y(114.8), 0.4, dict(color=(176, 178, 182), mat=MATTE), dict(color=(176, 176, 172)))
    walls(b, inner, y(CAP - 0.8), y(114.8), color=(168, 168, 164), mat=CLADDING)
    house = [F(-17.1, -4.75), F(17.2, -4.75), F(17.2, 4.6), F(-17.1, 4.6)]
    walls(b, house, y(114.5), y(121.9), color=(186, 186, 182), mat=CLADDING)
    deck(b, house, y(121.6), y(121.9), 0.3, dict(color=(170, 172, 176), mat=MATTE), dict(color=(176, 176, 172)))
    for f in S.faces(house, y(0)):
        f.blocks([(s - 1.6, s + 1.6, 115.4, 117.6) for s in f.row(9.0)], 0.04, 0.0, faces="flrt", color=(70, 72, 74), mat=CORRUGATED)
    p = F(-13.5, -4.2)
    mast(b, p, y(121.6), y(139.2), 0.16, color=(206, 206, 202), light=(255, 60, 40))
    flag(b, p, y(138.6), 8.2, 4.8, heading=2.7)
    for u, v, h in ((-20, -9, 4.5), (-8, -10.5, 3.2), (6, -11, 5.0), (12, 9, 3.6), (21, 11.5, 4.2), (-21, 11, 3.0), (17, -11.5, 2.6)):
        d.tube([up(F(u, v), y(114.5)), up(F(u, v), y(114.5 + h))], 0.05, sides=5, color=(170, 170, 168), mat=METAL)
    for u, v, a in ((-19, 8, 160), (20, -8, 20), (10, -12, 280)):
        c = F(u, v)
        turned(d, c, [(0.06, y(114.5)), (0.06, y(116.0))], 6, color=(150, 150, 148))
        k = np.radians(a)
        d.lathe([(0.0, 0.0), (0.5, 0.06), (0.9, 0.26), (0.9, 0.3), (0.0, 0.04)], center=(c[0] + 0.2 * np.cos(k), y(116.3), -c[1] - 0.2 * np.sin(k)), sides=10, color=(206, 206, 202), mat=PAINT)
    # Entrance canopy on the west side.
    w = [F(-43.0, -5.1), F(-26.7, -5.1), F(-26.7, 2.3), F(-43.0, 2.3)]
    prism(b, w, y(2.85), y(3.75), True, True, **WHITE)
    for u in (-42.0, -35.8):
        for v in (-4.2, 1.4):
            b.box(up(F(u, v), y(1.4)), (0.36, 3.2, 0.36), yaw=F.heading, **WHITE)
    carpet(b, [F(-45, -23.3), F(37, -23.3), F(37, 20.7), F(-45, 20.7)], S.origin, 0.12, 12, [ring], rim=True, color=(150, 146, 136), mat=CONCRETE)
    S.place("clark-tower", "Clark Tower", "Office tower of 34 storeys by Robert Lee Hall, finished in 1971 and opened a year later. The lights of its crown, dark for years, have been back since December 2021. Up for sale since July 2026.",
            [F(-U - 2, -V - 2), F(U + 2, -V - 2), F(U + 2, V + 2), F(-U - 2, V + 2)], BASE, y(121.9))


def garage(S, F):
    """Parking decks in the tower's own dress, in brown, with a round ramp at the north-east corner."""
    b, d = S.on(BASE)
    X0, X1, Y0, Y1 = -31.75, 34.55, 22.75, 134.85
    CAP, OUT, RIB = 29.0, 1.5, 0.42
    y = lambda h: BASE + h
    ring = [F(X0, Y0), F(X1, Y0), F(X1, Y1), F(X0, Y1)]
    grid = dict(color=(74, 68, 62), mat=CONCRETE)
    # Pierced screens: many small openings with the decks' lamps behind them.
    holes = dict(w=0.26, h=0.3, recess=0.12, frame=(70, 64, 58), glass=(30, 30, 32), mirror=0.0, blinds=0.0, use=PARKING, deck=True, level=0.0032, cool=0.5)
    for f, n in zip(S.faces(ring, BASE), (19, 32, 19, 32)):
        pitch = (f.L - RIB) / n
        f.win(RIB / 2, f.L - RIB / 2, -1.0, 23.4, 61, int((f.L - RIB) / 0.4), holes, out=-0.5, **grid)
        ribs(f, n, -1.0, 21.2, RIB, 0.5, **TAN)
        crown(f, n, 21.2, 22.0, 24.4, 27.6, OUT, RIB, 0.5, dict(w=0.26, h=0.3, recess=0.12, storey=0.4) | holes, TAN, rows=(3, 2))
    run(b, ring, [(OUT, 27.6), (OUT + 0.06, 27.65), (OUT + 0.06, CAP), (OUT - 0.5, CAP), (OUT - 0.5, 22.0)], BASE, True, **TAN)
    P = lambda *r: [F(r[0], r[1]), F(r[2], r[1]), F(r[2], r[3]), F(r[0], r[3])]
    floor = dict(color=(134, 124, 114), mat=CONCRETE)
    x0, x1, y0, y1 = X0 - 1.0, X1 + 1.0, Y0 - 1.0, Y1 + 1.0
    lid(b, P(x0, 29, -1.5, 62), y(22.9), **floor)
    lid(b, P(-1.5, 29, x1, 62), y(24.1), **floor)
    lid(b, P(x0, 62, 3.4, y1), y(27.6), **floor)
    lid(b, P(3.4, 90, x1, y1), y(26.0), **floor)
    step = S.faces(P(x0, 62, 3.4, y1), y(0))
    step[0].wall(0, step[0].L, 22.9, 27.6, **TAN)
    step[1].wall(28.0, step[1].L, 26.0, 28.4, **TAN)
    # Roofed link to the tower, a storey on the garage, cooling towers, stairs.
    link = P(-26.0, 15.0, 27.0, 29.0)
    prism(b, link, y(24.0), y(28.0), color=(172, 166, 154), mat=CONCRETE)
    walls(b, P(-26.0, 17.0, 27.0, 23.0), y(-1.0), y(24.0), color=(82, 76, 70), mat=CONCRETE)
    block = P(3.4, 62, x1 + 0.4, 90)
    prism(b, block, y(24.0), y(32.0), color=(120, 104, 90), mat=CLADDING)
    lid(b, grow(block, -0.4), y(32.02), color=(88, 68, 56), mat=MATTE)
    for v in (43.0, 49.2, 55.4):
        prism(b, P(-2.6, v - 2.8, 4.6, v + 2.8), y(24.1), y(30.6), color=(150, 146, 136), mat=CORRUGATED)
        turned(b, F(1.0, v), [(2.5, y(30.6)), (2.35, y(31.9)), (2.2, y(31.9)), (2.2, y(31.0))], 14, color=(120, 118, 112), mat=METAL)
        lid(b, arc(F(1.0, v), 2.2, 0, 360, 12)[:-1], y(31.0), color=(30, 30, 32))
    prism(b, P(-5.2, 134.0, 2.6, 141.0), y(0.0), y(32.4), **TAN)
    # Low deck and the round ramp, which climbs one more turn than the garage.
    low = P(-31.0, 136.5, 34.0, 157.5)
    walls(b, low, y(-1.5), y(5.6), color=(140, 126, 106), mat=CONCRETE)
    deck(b, low, y(5.0), y(5.6), 0.3, dict(color=(166, 158, 146), mat=CONCRETE), dict(color=(140, 126, 106), mat=CONCRETE))
    c, n = F(18.6, 147.4), 40
    a = np.linspace(np.radians(250), np.radians(250 - 700), n * 2 - 1)
    h = np.linspace(8.0, 24.0, len(a))
    R = lambda r, up_: np.stack([c[0] + r * np.cos(a), BASE + h + up_, -(c[1] + r * np.sin(a))], 1)
    q = lambda lo, hi: np.stack([lo[:-1], lo[1:], hi[1:], hi[:-1]], 1)
    radial = np.stack([np.cos(a[:-1]), 0 * a[:-1], -np.sin(a[:-1])], 1)
    facing(b, q(R(6.4, 0), R(12.0, 0)), UP, color=(150, 140, 126), mat=CONCRETE)
    facing(b, q(R(6.4, -0.4), R(12.0, -0.4)), -UP, ao=0.5, **TAN)
    for r, s in ((12.0, 1), (6.4, -1)):
        facing(b, q(R(r, -0.4), R(r, 1.0)), radial * s, **TAN)
        facing(b, q(R(r - 0.2 * s, 0), R(r - 0.2 * s, 1.0)), -radial * s, ao=0.7, **TAN)
    for k in range(10):
        g = np.radians(36 * k + 10)
        b.box((c[0] + 12.1 * np.cos(g), y(11.0), -(c[1] + 12.1 * np.sin(g))), (0.5, 24.0, 0.5), yaw=np.pi / 2 - g, **TAN)
    S.place("clark-tower-garage", "Clark Tower garage", "Parking decks in the tower's own dress of ribs and arches, with a round ramp at their north-east corner.", grow(ring, OUT), BASE, y(32.0), clear=False)
    S.clear([F(-35.0, 15.0), F(36.8, 15.0), F(36.8, 159.0), F(-35.0, 159.0)])


def build(S):
    tower(S, S.frame(15336.2, -3627.9, -1.2))
    garage(S, S.frame(15335.2, -3627.2, -1.15))
