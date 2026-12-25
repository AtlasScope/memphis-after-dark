"""Garages, offices and service buildings of the campus: plain precast and brick, but they fill its plan."""
import numpy as np
import shapely

from kit import *  # noqa: F403

ROSE = (214, 190, 172)
PINK = {"color": ROSE, "mat": CONCRETE}
DECK = (196, 190, 178)


def lights(b, p, y, h=6.0, heads=((1, 0), (-1, 0)), turn=0.0, on=True):
    """Pole on an open deck with flat heads that shine down."""
    b.tube([up(p, y), up(p, y + h)], [0.09, 0.06], sides=6, color=(120, 122, 122), mat=PAINT)
    c, s = np.cos(turn), np.sin(turn)
    for dx, dy in heads:
        q = (p[0] + 0.7 * (dx * c - dy * s), p[1] + 0.7 * (dx * s + dy * c))
        b.beam(up(p, y + h - 0.05), up(q, y + h - 0.05), 0.06, 0.06, color=(120, 122, 122), mat=PAINT)
        b.box(up(q, y + h), (0.6, 0.12, 0.6), yaw=-turn, color=(90, 92, 94), mat=PAINT)
        b.box(up(q, y + h - 0.08), (0.44, 0.05, 0.44), yaw=-turn, color=(255, 246, 226), mat=LAMP, light=3.5 if on else 0.0, prog=WITH_LAMPS)


def stalls(f, F, a, c, y0, y1, step=2.6, depth=5.4):
    """White lines of one row of parking bays, from a to c in the garage's plan; the row lies to the left of the line."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a
    ln = float(np.hypot(*d))
    n = max(1, int(ln / step))
    t = d / ln
    s = np.array([-t[1], t[0]]) * depth
    for i in range(n + 1):
        p = a + d * i / n
        y = y0 + (y1 - y0) * i / n + 0.03
        q = [F.at(*(p - t * 0.05), y), F.at(*(p + t * 0.05), y), F.at(*(p + t * 0.05 + s), y), F.at(*(p - t * 0.05 + s), y)]
        n0 = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
        f.flat(q if n0[1] > 0 else q[::-1], [(0, 1, 2, 3)], color=(228, 226, 216), mat=PAINT)


def garage(S, F, ring, g, height, levels, ramps=(), towers=(), solid=(), rows=(), poles=(), color=ROSE, seed=0.4, first=3.6, glow=0.015):
    """Precast parking deck. height: of the top deck. ramps: (u0, v0, u1, v1, height at u0, at u1). towers: (box, height).
    poles: lamps on the top deck as (u, v, how far their foot is from its level). glow: of the lamps under the slabs, kcd/m2."""
    b, f = S.on(g)
    y = lambda k: g + k
    look = {"color": color, "mat": CONCRETE}
    shine = {"light": pools([F(u, v) for u, v, _ in poles], 7.0, 0.0011), "prog": WITH_LAMPS} if poles else {}
    storey = (height - first) / (levels - 1)
    open_ = b.glazing(bay=8.6, storey=storey, w=7.7, h=storey - 1.35, lift=0.55, recess=0.9, bar=0.0, frame=(150, 146, 138), glass=(24, 25, 27), use=PARKING, deck=True, seed=seed, level=glow, cool=0.35)
    q = [F(*p) for p in ccw(ring)]
    n = len(q)
    for i in range(n):
        a, c = np.asarray(q[i]), np.asarray(q[(i + 1) % n])
        ln = float(np.hypot(*(c - a)))
        t = (c - a) / ln
        front(b, [a, c], g - 1.5, y(0.2), **look)
        if ln < 5 or i in solid:
            front(b, [a, c], y(0.2), y(height + 1.1), **look)
            continue
        cols = max(1, int(round(ln / 8.6)))
        front(b, [a, c], y(0.2), y(first), part=open_, cols=cols, rows=1, **look)
        front(b, [a, c], y(first), y(height), part=open_, cols=cols, rows=levels - 1, **look)
        front(b, [a, c], y(height), y(height + 1.1), **look)
        for k in range(levels):
            ledge(b, [a, c], y(first + k * storey - 0.75), y(first + k * storey + (1.1 if k == levels - 1 else 0.32)), 0.16, 0.02, **look)
        for k in range(cols + 1):
            m = a + (c - a) * k / cols
            m = m + t * (0.42 if k == 0 else -0.42 if k == cols else 0)
            post(b, m - t * 0.42, m + t * 0.42, y(0), y(height + 1.1), 0.30, **look)
    holes = [[F(u0, v0), F(u1, v0), F(u1, v1), F(u0, v1)] for u0, v0, u1, v1, _, _ in ramps]
    inner = grow(q, -0.3)
    if poles:
        carpet(b, inner, Plain(y(height)), S.origin, lift=0.0, step=6.0, holes=holes, color=DECK, ao=0.95, **shine)
    else:
        lid(b, inner, y(height), holes, color=DECK, ao=0.95)
    for p, r in zip(inner, np.roll(inner, -1, 0)):
        b.wall((r[0], -r[1]), (p[0], -p[1]), y(height), y(height + 1.1), color=color, mat=CONCRETE, ao=0.8)
    for i in range(n):
        j = (i + 1) % n
        b.flat([up(q[i], y(height + 1.1)), up(q[j], y(height + 1.1)), up(inner[j], y(height + 1.1)), up(inner[i], y(height + 1.1))], [(0, 1, 2, 3)], **look)
    for u0, v0, u1, v1, h0, h1 in ramps:
        n, m = (max(1, round(abs(u1 - u0) / 7)), 3) if poles else (1, 1)
        P = [[F.at(u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * j / m, y(h0 + (h1 - h0) * i / n)) for j in range(m + 1)] for i in range(n + 1)]
        for i in range(n):
            for j in range(m):
                b.flat([P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]], [(0, 1, 2, 3)], color=(188, 182, 170), ao=0.85, **shine)
        for v in (v0, v1):
            hi = height + 0.85
            r = [F.at(u0, v, y(h0)), F.at(u1, v, y(h1)), F.at(u1, v, y(max(hi, h1 + 0.8))), F.at(u0, v, y(max(hi, h0 + 0.8)))]
            b.flat(r, [(0, 1, 2, 3), (3, 2, 1, 0)], **look, ao=0.8)
            b.beam(F.at(u0, v, y(max(hi, h0 + 0.8))), F.at(u1, v, y(max(hi, h1 + 0.8))), 0.25, 0.12, **look)
        for u, h in ((u0, h0), (u1, h1)):
            if abs(h - height) > 1.0:
                r = [F.at(u, v0, y(min(h, height))), F.at(u, v1, y(min(h, height))), F.at(u, v1, y(max(h, height) + 0.85)), F.at(u, v0, y(max(h, height) + 0.85))]
                b.flat(r, [(0, 1, 2, 3), (3, 2, 1, 0)], **look, ao=0.8)
            elif abs(h - height) > 0.05:  # a small step where the ramp meets the deck
                r = [F.at(u, v0, y(min(h, height))), F.at(u, v1, y(min(h, height))), F.at(u, v1, y(max(h, height))), F.at(u, v0, y(max(h, height)))]
                b.flat(r, [(0, 1, 2, 3), (3, 2, 1, 0)], color=(188, 182, 170), ao=0.85)
    for box, h in towers:
        r = ccw(F.rect(*box) if len(box) == 4 and not isinstance(box[0], tuple) else [F(*p) for p in box])
        slit = b.glazing(bay=4.0, storey=storey, w=1.6, h=2.2, recess=0.2, mull=(0.8, 1.1), bar=0.06, frame=(120, 118, 112), glass=(44, 62, 66), mirror=0.3, use=PARKING, seed=seed + 0.1, level=0.02, cool=0.3) if h > 24 else 0
        grown = [tuple(p) for p in grow(r, 0.35)]
        front(b, [*grown, grown[0]], g - 1.5, y(h), part=0, **look)
        roof(b, grown, y(h - 0.5), parapet=0.5, wall=color, color=(92, 94, 98))
        if slit:
            for p, c in zip(grown, grown[1:] + grown[:1]):
                ln = float(np.hypot(*np.subtract(c, p)))
                if ln > 5:
                    t = np.subtract(c, p) / ln
                    m = np.add(p, c) / 2 + out_of(t) * 0.02
                    front(b, [m - t * 2, m + t * 2], y(1.0), y(h - 1.6), part=slit, cols=1, rows=max(1, int((h - 2.6) / storey)), **look)
    for r in rows:
        stalls(f, F, *r[:2], y(r[2]), y(r[3]))
    for u, v, off in poles:
        lights(f, F(u, v), y(height + off), h=7.0)
        S.lamp("led", 250, F.at(u, v, y(height + off) + 6.8))
    return b


def garage2(S):
    F = S.frame(1493, 1140, -18.5)
    g = level(69.3)
    ring = [(-54, -28.5), (51, -28.5), (51, 29.5), (-54, 29.5)]
    garage(S, F, ring, g, 23.0, 7, ramps=((-37.5, -9, 35.5, 9.5, 19.4, 23.0), (-37.5, 9.7, 35.5, 28.0, 23.0, 20.0)), towers=(((-54, -28.5, -46, -20.5), 28.0), ((41.5, -28.5, 51, -20.5), 27.6), ((-54.5, 24.5, -43, 30.0), 24.6), ((39, 25.5, 51.5, 30.0), 24.6)),
           rows=(((-42, -28.0), (40, -28.0), 23.0, 23.0), ((35, -9.2), (-37, -9.2), 23.0, 23.0), ((-37, -8.8), (35, -8.8), 19.4, 23.0), ((35, 9.3), (-37, 9.3), 23.0, 19.4), ((-37, 9.9), (35, 9.9), 23.0, 20.0), ((35, 27.8), (-37, 27.8), 20.0, 23.0), ((-53.6, 22), (-53.6, -18), 23.0, 23.0), ((50.6, -18), (50.6, 22), 23.0, 23.0)),
           poles=[(u, v, 0.0 if v < -9 else -1.5) for u in (-29, 27) for v in (-18, 0, 19)], seed=0.42)
    S.place("sj-garage-2", "St. Jude Parking Garage 2", "Seven decks for staff and visitors, right behind the two new towers.", [F(*p) for p in ring], g, g + 28)


def garage3(S):
    F = S.frame(1808, 1139, 31.1)
    g = level(71.0)
    ring = [(-52, -24), (-38, -28.5), (54, -27.5), (54, 10), (50, 18.5), (37, 28.5), (33, 30), (-47, 29.5), (-52, 26.5)]
    garage(S, F, ring, g, 25.3, 8, ramps=((-35.5, -8.8, 37.5, 9.3, 22.2, 25.8), (-35.5, -27.6, 37.5, -9.0, 25.3, 22.2)), towers=(([(-52, -24), (-40, -28), (-40, -20), (-46, -16), (-52, -16)], 30.6), ((43.5, -27.5, 54, -19), 30.0), ([(37.5, 26.5), (47.0, 19.0), (49.0, 20.0), (39.0, 28.5)], 28.4), ((-4, 28.5, 3.5, 31.0), 28.0)),
           rows=(((-35, -27.4), (37, -27.4), 25.3, 22.2), ((37, -9.2), (-35, -9.2), 22.2, 25.3), ((-35, -8.6), (37, -8.6), 22.2, 25.8), ((37, 9.1), (-35, 9.1), 25.8, 22.2), ((-35, 9.6), (37, 9.6), 25.3, 25.3), ((33, 29.4), (-46, 29.4), 25.3, 25.3), ((-51.6, 25), (-51.6, -14), 25.3, 25.3), ((53.6, -17), (53.6, 9), 25.3, 25.3)),
           poles=[(u, v, 0.0 if v > 9 else -1.7) for u in (-28, 28) for v in (-18, 0, 19)], seed=0.47)
    S.place("sj-garage-3", "St. Jude Parking Garage 3", "Eight decks on the north-east corner of the campus. The second research center is going up right behind it.", [F(*p) for p in ring], g, g + 30.5)


def garage1(S):
    F = S.frame(1824, 909, 19.3)
    g = level(70.4)
    ring = [(-44, -13), (-38, -13), (-38, -18.5), (41, -18.2), (41, -12), (46, -11), (46, 19.3), (-44, 19.3)]
    garage(S, F, ring, g, 22.2, 7, ramps=((-36, 0.3, -9, 18.6, 21.6, 20.0), (-9, 0.3, 37, 18.6, 23.6, 21.6), (-36, -17.8, 10, -0.3, 21.6, 23.6), (10, -17.8, 37, -0.3, 20.0, 21.9)), towers=(((-44, 9.5, -36, 19.3), 26.5), ((38, 15.5, 46, 19.3), 25.2)),
           rows=(((-36, -17.6), (10, -17.6), 21.6, 23.6), ((10, -17.6), (37, -17.6), 20.0, 21.9), ((-9, -0.5), (-36, -0.5), 22.7, 21.6), ((37, -0.5), (10, -0.5), 21.9, 20.0), ((-36, 0.5), (-9, 0.5), 21.6, 20.0), ((37, 18.4), (-9, 18.4), 21.6, 23.6), ((-9, 18.4), (-36, 18.4), 20.0, 21.6), ((-43.6, 8), (-43.6, -12), 22.2, 22.2)),
           poles=[(u, v, -0.8) for u in (-22, 24) for v in (-9, 9)], seed=0.52)
    b = S.main
    for box, h in (((-27, -25.5, -10, -18.5), 4.4), ((-8, -31, 16, -19.0), 3.8), ((-2, 19.3, 15, 28.0), 5.4)):
        r = F.rect(*box)
        front(b, [*r, r[0]], g - 1.5, g + h, **PINK)
        roof(b, r, g + h - 0.4, parapet=0.4, wall=ROSE)
    S.place("sj-garage-1", "St. Jude Parking Garage 1", "Seven decks between the research towers and the interstate.", [F(*p) for p in ring], g, g + 26, also=[F.rect(-27, -31, 16, 19), F.rect(-2, 19, 15, 28)])


def offices(S):
    """Longinotti and Barry buildings: red brick twins of six floors around one stair tower."""
    F = S.frame(1339, 944, -18.4)
    g = level(69.5)
    b, f = S.on(g)
    y = lambda k: g + k
    brick = {"color": (142, 82, 66), "mat": BRICK}
    trim = {"color": (222, 216, 202), "mat": CONCRETE}
    win = b.glazing(bay=2.7, storey=3.55, w=1.5, h=1.9, recess=0.18, mull=(0.75, 0.95), bar=0.06, frame=(196, 192, 182), glass=(40, 50, 54), mirror=0.3, blinds=0.5, use=OFFICE, seed=0.33)
    for v0, v1, id, name, text in ((-25.0, -5.0, "sj-longinotti", "Longinotti Building", "The southern one of the campus’s two brick twins."), (4.0, 23.6, "sj-barry", "Barry Building", "The northern one of the campus’s two brick twins.")):
        r = F.rect(-21.5, v0, 19.6, v1)
        for i in range(4):
            a, c = r[i], r[(i + 1) % 4]
            n = 15 if i % 2 == 0 else 7
            front(b, [a, c], g - 1.5, y(0.8), **trim)
            front(b, [a, c], y(0.8), y(22.1), part=win, cols=n, rows=6, **brick)
            front(b, [a, c], y(22.1), y(22.9), **trim)
            d = np.subtract(c, a)
            t = d / np.hypot(*d)
            for k in range(0, n + 1, 1 if n < 10 else 3):
                m = np.add(a, d * k / n) + t * (0.3 if k == 0 else -0.3 if k == n else 0)
                post(b, m - t * 0.3, m + t * 0.3, y(0), y(22.9), 0.22, **brick)
            for j in range(1, 6):
                ledge(f, [a, c], y(0.8 + j * 3.55 - 0.1), y(0.8 + j * 3.55 + 0.1), 0.06, **trim)
        roof(b, r, y(22.1), parapet=0.8, wall=trim["color"], color=(132, 122, 118))
        S.place(id, name, text, r, g, y(26))
    for box, h in (((-4.2, -5.0, 5.6, 4.0), 26.2), ((-9.0, -16.2, 7.2, -6.6), 26.0), ((-9.0, 9.0, 1.4, 14.0), 26.0), ((-6.2, 14.0, -2.0, 18.0), 24.2)):
        r = F.rect(*box)
        if h > 26.1:
            S.clear(grow(r, 0.4))  # the maps hold the stair tower as a building of its own
        front(b, [*r, r[0]], y(-1.5) if h > 26.1 else y(22.0), y(h), **(brick if box[1] < 5 else {"color": (222, 220, 214), "mat": CLADDING}))
        roof(b, r, y(h - 0.4), parapet=0.4, wall=(214, 208, 198), color=(140, 132, 128))
    for k in range(4):
        f.box(F.at(-4.0 + k * 2.1, -20.6, y(23.2)), (1.6, 2.2, 3.4), yaw=F.heading, color=(196, 198, 196), mat=PAINT)


def drug_plant(S):
    """White clean-room boxes where the hospital makes medicines for very few patients."""
    F = S.frame(1345, 1175, -18.4)
    g = level(68.3)
    b, f = S.on(g)
    y = lambda k: g + k
    white = {"color": (226, 226, 220), "mat": CLADDING}
    win = b.glazing(bay=5.0, storey=5.0, w=3.0, h=1.6, recess=0.12, mull=(1.0, 0), bar=0.06, frame=(110, 114, 116), glass=(44, 66, 76), mirror=0.4, use=HOSPITAL, seed=0.28)
    for box, h, part in (((-38.3, -15.5, 10, 16.5), 16.6, win), ((10, -15.5, 35, 16.0), 10.6, win), ((35, -10.5, 45.5, -2.4), 10.4, 0), ((35, -2.4, 41.5, 13), 5.4, 0), ((-41.3, 6, -38.3, 16), 14.2, 0)):
        r = F.rect(*box)
        front(b, [*r, r[0]], g - 1.5, y(1.2), **PINK)
        front(b, [*r, r[0]], y(1.2), y(h - 0.6), part=part, rows=max(1, round(h / 5.4)), **white)
        front(b, [*r, r[0]], y(h - 0.6), y(h), color=(206, 176, 168), mat=PAINT)
        roof(b, r, y(h - 0.6), parapet=0.6, wall=(206, 176, 168), color=(230, 230, 226))
        equipment(f, r, y(h - 0.6), seed=int(h * 10), density=1.2)
    S.place("sj-gmp", "Children’s GMP facility", "A small factory for vaccines, antibodies and gene therapies that no company would make for so few patients.", F.rect(-41.3, -15.5, 45.5, 16.5), g, y(17))


def offices305(S):
    o = S.local([(1605.5, 1197.5), (1604.5, 1160.8), (1737.5, 1156.9), (1744.3, 1171.8), (1744.5, 1182.0), (1739.2, 1192.7)])
    g = level(69.6)
    b, f = S.on(g)
    y = lambda k: g + k
    tan = {"color": (206, 184, 162), "mat": CONCRETE}
    band = b.glazing(bay=4.8, storey=3.7, w=3.8, h=1.7, recess=0.15, mull=(1.27, 0), bar=0.06, frame=(96, 96, 94), glass=(38, 56, 62), mirror=0.35, blinds=0.5, use=OFFICE, seed=0.38)
    q = ccw(o)
    front(b, [*q, q[0]], g - 1.5, y(0.5), **tan)
    front(b, [*q, q[0]], y(0.5), y(8.0), part=band, rows=2, **tan)
    front(b, [*q, q[0]], y(8.0), y(9.2), **tan)
    roof(b, q, y(8.6), parapet=0.6, wall=tan["color"], color=(150, 126, 114))
    equipment(f, q, y(8.6), seed=305, density=0.8)
    S.place("sj-305", "305 Building", "Long two-story office block on the north edge of the campus.", q, g, y(9))


def event_hall(S):
    """Hall with a pitched roof, low wings round it and red steel frames before its two gables on the plaza.

    Heights of the hall and the western wing come from the survey of 2017; the southern wings are newer and only known
    from above, so their heights and the look of the plaza front are guesses.
    """
    q = ccw(S.local([(1522.8, 1178.8), (1523.4, 1198.6), (1484.3, 1199.9), (1483.6, 1180.1)]))
    g = level(69.0)
    b, f = S.on(g)
    y = lambda k: g + k
    hall = b.glazing(bay=3.2, storey=5.0, w=2.8, h=4.0, recess=0.15, mull=(1.4, 2.0), bar=0.08, frame=(150, 40, 46), glass=(40, 58, 66), mirror=0.35, blinds=0.1, use=CIVIC, seed=0.48, level=0.02)
    front(b, [*q, q[0]], g - 1.5, y(0.4), **PINK)
    front(b, [*q, q[0]], y(0.4), y(5.4), part=hall, rows=1, **PINK)
    gable(b, [tuple(p) for p in np.roll(q, -int(np.argmax(np.hypot(*(np.roll(q, -1, 0) - q).T))), 0)], y(5.4), 5.5, over=0.7, wall=(ROSE, CONCRETE), color=(176, 182, 190), mat=CORRUGATED)
    F = S.frame(1503.5, 1189.4, -1.9)
    pale = {"color": (222, 214, 200), "mat": CONCRETE}
    west, kitchen = F.rect(-32.4, -8.2, -19.3, 9.7), F.rect(-34.9, -2.2, -32.4, 4.0)
    south = F.ring((-0.5, -20.0), (19.6, -25.2), (19.6, -9.8), (-0.5, -9.8))
    low = F.ring((-17.6, -15.4), (-0.5, -20.0), (-0.5, -9.8), (-17.6, -9.8))
    for r, h in ((west, 4.9), (kitchen, 2.4), (low, 3.6), (south, 4.9)):
        front(b, [*r, r[0]], g - 1.5, y(h), **PINK)
        roof(b, r, y(h - 0.5), parapet=0.5, wall=pale["color"], color=(230, 228, 222))
    equipment(f, west, y(4.4), seed=11, density=2.2, big=False)
    equipment(f, low, y(3.1), seed=12, density=1.4, big=False)
    # The southern wing repeats the hall's gable as a plain screen.
    screen = ((-25.2, 5.9), (-18.0, 9.0), (-10.8, 5.9))
    for u, line in ((19.6, screen), (19.0, screen[::-1])):
        b.flat([F.at(u, line[0][0], y(4.8)), F.at(u, line[2][0], y(4.8)), *(F.at(u, v, y(h)) for v, h in line[::-1])], [(0, 1, 2, 3, 4)], **PINK)
    for (v0, h0), (v1, h1) in zip(screen, screen[1:]):
        b.beam(F.at(19.3, v0, y(h0 + 0.06)), F.at(19.3, v1, y(h1 + 0.06)), 0.8, 0.16, **pale)
    for u in (-19.4, 19.4):
        for v in (-9.2, 9.2):
            b.box(F.at(u, v, y(4.0)), (1.9, 10.4, 1.9), yaw=F.heading, **pale)
    # Red frames, two beams deep, and white canopies over the doors in the middle of both gables.
    red = {"color": (176, 40, 46), "mat": PAINT}
    for rows, h in (((8.5, 2.0, -3.6, -9.3), 6.6), ((-11.5, -15.5, -20.8, -24.9), 5.6)):
        for v in rows:
            b.box(F.at(21.9, v, y(h / 2 - 0.5)), (0.42, h + 1.0, 0.42), yaw=F.heading, **red)
        for u in (21.0, 21.9):
            for k in (h - 0.2, h - 1.5):
                b.beam(F.at(u, rows[0], y(k)), F.at(u, rows[-1], y(k)), 0.24, 0.3, **red)
        for v in (*rows, *(0.5 * (p + r) for p, r in zip(rows, rows[1:]))):
            b.beam(F.at(19.5, v, y(h - 0.2)), F.at(21.9, v, y(h - 0.2)), 0.2, 0.26, **red)
        m = 0.5 * (rows[1] + rows[2])
        b.prism(shapely.Polygon(ccw(F.rect(19.6, m - 1.8, 22.6, m + 1.8))), y(3.1), y(3.6), bottom=True, color=(236, 234, 228), mat=PAINT)
        f.box(F.at(21.0, m, y(3.08)), (0.8, 0.05, 0.8), yaw=F.heading, color=(255, 240, 214), mat=LAMP, light=1.0, prog=WITH_LAMPS)
    doors = b.glazing(bay=2.0, storey=3.1, w=1.9, h=2.9, recess=0.05, mull=(0.95, 2.2), bar=0.08, frame=(150, 40, 46), glass=(40, 58, 66), mirror=0.3, blinds=0.0, use=CIVIC, seed=0.52, level=0.02)
    front(b, [F(19.62, -23.0), F(19.62, -12.8)], y(0.1), y(3.2), part=doors, rows=1, **PINK)
    S.place("sj-event", "Domino’s Event Center", "Hall for the campus’s events, beside the garage.", q, g, y(11), also=[west, south, low])
    # Parked cars and trees stand where the maps put another building.
    S.clear(S.local([(1480.4, 1203.2), (1463.8, 1207.9), (1461.4, 1199.6), (1478.0, 1194.8)]))


def data_center(S):
    """A blank box of 18 metres and, to the east and south of it, a lower wing of 7. Measured in the lidar of 2017."""
    F = S.frame(2044, 945, -20)
    g = level(70.9)
    b, f = S.on(g)
    y = lambda k: g + k
    slot = b.glazing(bay=7.0, storey=5.8, w=3.0, h=1.4, recess=0.15, mull=(1.0, 0), bar=0.06, frame=(96, 98, 100), glass=(40, 58, 66), mirror=0.35, use=OFFICE, seed=0.58)
    high = F.rect(-31.2, -11.6, 23.2, 17.0)
    low = [F(*p) for p in ((-17.0, -16.2), (36.0, -16.2), (36.0, 14.6), (23.2, 15.4), (23.2, -11.6), (-17.0, -11.6))]
    for r, h, rows in ((ccw(high), 17.4, 3), (ccw(low), 6.4, 1)):
        front(b, [*r, r[0]], g - 2.0, y(0.4), **PINK)
        front(b, [*r, r[0]], y(0.4), y(h), part=slot, rows=rows, **PINK)
        front(b, [*r, r[0]], y(h), y(h + 0.7), **PINK)
        roof(b, r, y(h), parapet=0.7, wall=ROSE, color=(230, 230, 226))
        equipment(f, r, y(h), seed=88 + rows, density=1.0)
    S.place("sj-z", "Z Building", "Data center of the hospital, across Danny Thomas Boulevard.", high, g, y(18), also=[low])
