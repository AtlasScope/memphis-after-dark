"""Public works: the Corps of Engineers' yard at Ensley, the two treatment plants of the city, and what is left of the old Allen
power station.

Outlines from aerial pictures (USGS NAIP, 10 June 2025), a satellite picture of 20 December 2026 (Sentinel-2) and OpenStreetMap,
heights from the 2017 laser survey.
"""
import numpy as np
import shapely

from island import arms, farm, pipeway, platform
from kit import ALU, CONC, GALV, GLASS, OLD_CONC, PAINT, RUST, WHITE, Works, bars, boxes, level, quads, shell, tubes
from mesh_format import POOL
from quay import RIVER, P, block, crane, float_, heap, lattice, truss, way

RED = (150, 74, 60)
CREAM = (214, 210, 196)
YELLOW_ = (182, 158, 78)
HURLEY = (-5958, -7868)  # a free berth on the landing's river side, long enough for the dredge


def sheds(w, rows, **k):
    """Halls from (middle e, n, length, width, heading in degrees, height, ridge, doors, wall, roof)."""
    for e, n, L, W, h, tall, ridge, doors, wall, roof in rows:
        w.hall(w.rect(e, n, L, W, np.radians(h)), tall, wall=wall, roof=roof, pitch=ridge, doors=doors, **k)


# Boats ----------------------------------------------------------------------------------------------
def decks(w, at, h, plan, windows=True):
    """Deck houses one above the other: (along, length, width, floor, height, colour), with a band of windows each."""
    d, o = way(h)
    m = np.asarray(at, float)
    for t, L, W, y, H, col in plan:
        q = m + d * t
        boxes(w.b, w.p(*q, y + H / 2), (W, H, L), heading=h, color=col)
        boxes(w.b, w.p(*q, y + H), (W + 1.6, 0.14, L + 1.6), heading=h, color=tuple(v * 0.94 for v in col))
        c = [q + d * a * (L / 2 + 0.7) + o * b * (W / 2 + 0.7) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
        w.rails([(*k, y + H) for k in c], color=(226, 226, 220), post=2.2)
        if windows:
            n = max(2, int(L / 2.4))
            s = (np.arange(n) - (n - 1) / 2) * L / n
            M = np.concatenate([[w.p(*(q + d * x + o * b * W / 2), y + H * 0.58) for x in s] for b in (-1, 1)])
            boxes(w.b, M, (0.07, H * 0.36, L / n * 0.5), heading=h, color=(44, 50, 56), mat=GLASS)


def hull(w, m, h, L, W, high, color, rake=4.0, deck=(120, 60, 50)):
    """Square-ended river hull."""
    d, o = way(h)
    m = np.asarray(m, float)
    pt = lambda t, s, z: w.p(*(m + d * t + o * s), RIVER + z)
    prof = [(-L / 2, high), (-L / 2, 0.2), (-L / 2 + rake * 0.6, -1.6), (L / 2 - rake, -1.6), (L / 2, high * 0.5), (L / 2, high)]
    quads(w.b, [[pt(a[0], -W / 2, a[1]), pt(c[0], -W / 2, c[1]), pt(c[0], W / 2, c[1]), pt(a[0], W / 2, a[1])] for a, c in zip(prof, prof[1:])], color=color, both=True)
    quads(w.b, [[pt(-L / 2, -W / 2, high), pt(L / 2, -W / 2, high), pt(L / 2, W / 2, high), pt(-L / 2, W / 2, high)]], color=deck, both=True)
    for s in (-1, 1):
        q = [pt(t, s * W / 2, z) for t, z in prof]
        quads(w.b, [[q[0], q[1], q[4], q[5]], [q[1], q[2], q[3], q[4]]], color=color, both=True)
    return d, o


def mississippi(w, e, n, h):
    """M/V Mississippi, the largest towboat on the river and the Corps' floating hearing room: 73.5 x 17.7 metres, five decks."""
    y = RIVER + 2.4
    d, o = hull(w, (e, n), h, 73.5, 17.7, 2.4, (60, 60, 62))
    white = (228, 228, 222)
    decks(w, (e, n), h, [(-3, 58, 15.4, y, 3.0, white), (-3, 54, 14.6, y + 3.0, 2.9, white), (-1, 46, 13.4, y + 5.9, 2.9, white), (4, 30, 11.6, y + 8.8, 2.8, white), (12, 9, 8.6, y + 11.6, 2.9, white)])
    m = np.array([e, n])
    boxes(w.b, w.p(*(m + d * 12), y + 13.4), (8.8, 1.3, 9.2), heading=h, color=(40, 48, 54), mat=GLASS)
    for s in (-1, 0, 1):
        q = m - d * 19 + o * s * 5.0
        boxes(w.b, w.p(*q, y + 10.4), (2.2, 5.0, 6.4), heading=h, color=RED)
        boxes(w.b, w.p(*q, y + 13.0), (1.8, 0.3, 5.6), heading=h, color=(40, 40, 42))
    for s in (-1, 1):
        boxes(w.b, w.p(*(m + d * 35.8 + o * s * 4.5), y + 1.4), (1.6, 4.6, 1.8), heading=h, color=(60, 60, 62))
        for t in (-24, 0, 20):
            w.lamp(*(m + d * t + o * s * 8), y + 5.4, "ledWarm", 160)
    lattice(w, *(m + d * 9), 1.4, 1.4, y + 14.6, y + 21, h, step=2.2, leg=0.12, color=white, floors=False)
    w.lamp(*(m + d * 12), y + 15.6, "ledWarm", 260)


def hurley(w, e, n, h):
    """The dustpan dredge Hurley: a white house over a long hull, the suction ladder in its bow under an A-frame."""
    y = RIVER + 2.2
    d, o = hull(w, (e, n), h, 106, 17.7, 2.2, (70, 72, 74))
    white = (222, 222, 214)
    decks(w, (e, n), h, [(-6, 62, 14.6, y, 3.6, white), (-4, 50, 13.4, y + 3.6, 3.0, white), (12, 14, 10, y + 6.6, 3.0, white)])
    m = np.array([e, n])
    a = [m + d * 33 + o * s * 6 for s in (-1, 1)]
    top = m + d * 39
    bars(w.b, P(w, [(*q, y) for q in a]), P(w, [(*(top + o * s * 2.4), y + 15) for s in (-1, 1)]), 0.6, color=(196, 160, 50))
    bars(w.b, P(w, [(*(top - o * 2.4), y + 15)]), P(w, [(*(top + o * 2.4), y + 15)]), 0.7, color=(196, 160, 50))
    bars(w.b, P(w, [(*(m + d * 20 + o * s * 3), y + 9.6) for s in (-1, 1)]), P(w, [(*(top + o * s * 2.4), y + 15) for s in (-1, 1)]), 0.3, color=(196, 160, 50))
    truss(w, (*(m + d * 22), y + 0.6), (*(m + d * 49), y + 2.6), 5.0, 2.0, color=(120, 104, 60))
    shell(w.b, w.p(*(m - d * 12), 0), [(1.3, y + 6.6), (1.1, y + 13)], 10, color=(60, 60, 62), mat=PAINT)
    q = np.array([(*(m - d * t), y + 1.2) for t in (30, 60, 100, 150)])
    tubes(w.b, P(w, q[:-1]), P(w, q[1:]), 0.42, sides=8, color=RUST, mat=PAINT)
    for t in (62, 84, 108, 132, 150):
        boxes(w.b, w.p(*(m - d * t), RIVER + 0.4), (6.5, 1.3, 2.4), heading=h, color=(110, 84, 70))
    for t in (-28, 0, 24):
        w.lamp(*(m + d * t + o * 7.6), y + 6, "ledWarm", 200)


# What lay at the yard on 10 June 2025: middle, length, width, freeboard, colour, turned a quarter to the landing, house as
# (along, length, width, height, colour).
RUSTY, BROWN, DECK, PINK, PALE = (142, 92, 76), (132, 116, 92), (118, 112, 108), (178, 120, 112), (206, 206, 200)
FLEET = (
    (-6322, -7770, 60, 10, 1.6, RUSTY, 0, None), (-6300, -7794, 54, 9, 1.4, BROWN, 0, None), (-6296, -7808, 104, 9, 1.9, RUSTY, 0, (12, 16, 7, 3.4, PALE)),
    (-6207, -7785, 39, 11, 2.0, RUSTY, 0, (-2, 9, 6, 2.8, PALE)), (-6209, -7795, 37, 9, 1.0, BROWN, 0, None), (-6210, -7805, 39, 11, 2.0, RUSTY, 0, None),
    (-6199, -7819, 60, 11, 1.8, (134, 108, 98), 0, (14, 9, 7, 2.6, (150, 150, 146))), (-6192, -7830, 38, 10, 1.6, RUSTY, 0, None),
    (-6141, -7817, 36, 14, 2.0, (216, 218, 214), 1, None), (-6110, -7845, 52, 8, 1.7, RUSTY, 0, (-16, 12, 4, 2.6, PALE)), (-6052, -7857, 62, 9, 1.7, (150, 104, 88), 0, None),
    (-6012, -7864, 34, 8, 1.8, RUSTY, 0, (0, 24, 6, 2.4, PALE)), (-5878, -7885, 40, 22, 2.2, RUSTY, 0, None), (-5833, -7893, 38, 21, 2.0, (214, 214, 204), 0, None),
    (-5824, -7875, 27, 13, 1.8, RUSTY, 0, (4, 8, 6, 2.6, PALE)), (-5724, -7913, 54, 11, 2.0, RUSTY, 0, (-18, 10, 7, 3.0, (214, 200, 150))), (-5654, -7923, 35, 15, 1.7, (140, 116, 104), 0, None),
    (-5540, -7950, 110, 9, 1.7, (146, 134, 118), 0, None), (-5367, -7994, 37, 11, 1.8, DECK, 0, (0, 34, 9.6, 4.2, (212, 214, 212))), (-5328, -7981, 40, 15, 1.2, (150, 96, 64), 1, None),
    (-5297, -7994, 62, 22, 2.0, RUSTY, 0, None), (-5301, -8029, 36, 14, 1.8, (176, 160, 128), 0, (-4, 20, 5, 2.8, PALE)), (-5254, -8037, 18, 16, 2.0, (196, 164, 74), 0, (-3, 6, 6, 3, PALE)),
    (-5187, -8028, 47, 9, 1.1, (150, 96, 70), 0, None), (-5170, -8041, 60, 8, 1.6, (176, 136, 120), 0, None), (-5122, -8038, 46, 18, 1.8, RUSTY, 0, (-10, 9, 9, 4.6, PALE)), (-5097, -8058, 32, 10, 1.6, DECK, 0, (0, 30, 8.6, 3.6, (196, 200, 200))),
)


def ensley():
    w = Works("industry.ensley", -5520, -8110, mid=None, fine=600)
    # The landing: a kilometre and a half of steel deck barges, end to end, with cranes and boats along its river side.
    a, c = np.array([-6352.0, -7812.0]), np.array([-5000.0, -8088.0])
    L = float(np.linalg.norm(c - a))
    d = (c - a) / L
    o = np.array([d[1], -d[0]])
    h = float(np.arctan2(d[0], d[1]))
    r = np.random.default_rng(1948)
    k = int(L / 38)
    M, S, K = [], [], []
    for i in range(k):
        q = a + d * L * (i + 0.5) / k + o * r.uniform(-0.6, 0.6)
        col = np.array(r.choice([[112, 108, 106], [126, 118, 110], [138, 112, 102], [132, 130, 124]]))
        hi = r.uniform(1.6, 2.1)
        M.append((*q, RIVER + hi - 1.6)), S.append((13 if i % 5 else 16, 3.2, 37.4)), K.append(col)
    boxes(w.b, P(w, M), np.array(S), heading=h, color=np.array(K), mat=PAINT)
    t = np.arange(1, k)[:, None] * L / k
    E = a + d * t + o * 8.4
    tubes(w.b, w.p(*E.T, -6), w.p(*E.T, RIVER + 5.5), 0.35, sides=6, color=(80, 70, 62), mat=PAINT)
    for x in range(1, k, 4):
        w.lamp(*(a + d * L * x / k + o * 5), RIVER + 9, "sodium" if x % 3 else "led", 700)
    for e, n, long_, wide, high, col, across, house in FLEET:
        u = o if across else d
        m = np.array([e, n], float)
        if long_ < 45 and not house:
            boxes(w.b, w.p(e, n, RIVER + high / 2 - 0.6), (wide, high + 1.2, long_), heading=h + across * np.pi / 2, color=col)
            boxes(w.b, w.p(e, n, RIVER + high + 0.03), (wide - 0.9, 0.06, long_ - 0.9), heading=h + across * np.pi / 2, color=tuple(v * 0.78 for v in col))
        else:
            float_(w, m - u * long_ / 2, m + u * long_ / 2, wide, high=high, color=col, house=house, lamps=0, rails=bool(house))
    for m, y, hd, boom, angle, col, big in ((( -5880, -7886), 2.2, h - 0.5, 34, 28, (176, 40, 34), 1.5), ((-6139, -7806), 2.0, 0.3, 26, 22, (60, 96, 124), 0.9), ((-6176, -7825), 1.8, h, 22, 30, (190, 160, 60), 0.8), ((-5114, -8041), 1.8, h, 26, 40, (186, 70, 50), 0.9)):
        crane(w, *m, RIVER + y, hd, boom=boom, angle=angle, color=col, crawler=True, size=big)
    # Two white workboats side by side across the landing, and the yellow frames of the barge that carries the mats' reels.
    d2, o2 = hull(w, (-6155, -7818), h - np.pi / 2, 35, 10.5, 2.2, (206, 208, 206), deck=(196, 198, 196))
    decks(w, (-6157, -7826), h - np.pi / 2, [(0, 13, 7.6, RIVER + 2.2, 2.7, (222, 222, 216)), (-1, 6.5, 6, RIVER + 4.9, 2.6, (222, 222, 216))])
    for x in (-5842, -5824):
        q = np.array([x, -7891.0 - (x + 5833) * 0.2])
        bars(w.b, w.p(*(q - o * 9), RIVER + 3), w.p(*(q + o * 9), RIVER + 3), 0.8, 1.4, color=(182, 158, 78))
    # The floating dry dock, with a barge full of bunks for the mat crews between its walls.
    m = np.array([-5452.0, -7954.0])
    dl, wd = 95, 35
    pt = lambda x, s, z: w.p(*(m + d * x + o * s), RIVER + z)
    boxes(w.b, pt(0, 0, 0.1), (wd, 1.6, dl), heading=h, color=(158, 100, 88))
    for s in (-1, 1):
        boxes(w.b, pt(0, s * (wd / 2 - 1.6), 4.6), (3.2, 8.2, dl), heading=h, color=PINK)
        w.rails([(*(m + d * x + o * s * (wd / 2 - 0.2)), RIVER + 8.7) for x in (-dl / 2, dl / 2)], color=YELLOW_, mid=False)
        for x in (-36, 0, 36):
            w.lamp(*(m + d * x + o * s * (wd / 2 - 1.6)), RIVER + 11, "led", 900)
    float_(w, m - d * 60, m + d * 60, 11.4, high=3.2, color=(188, 150, 84), house=(-2, 92, 10.2, 5.4, (198, 202, 204)), lamps=0)
    # Workshop afloat: a grey roof over a red deck.
    for x, l, hh, col in ((-14, 14, 7.0, (214, 216, 212)), (4, 26, 6.0, (150, 158, 162))):
        q = np.array([-5297.0, -7994.0]) + d * x
        boxes(w.b, w.p(*q, RIVER + 2 + hh / 2), (15, hh, l), heading=h, color=col, mat=12)
        w.lamp(*(q - o * 8), RIVER + 2 + hh, "led", 500)
    # Two long gangways that follow the river up and down.
    for x, y in (((-6153, -7850), (-6170, -7924)), ((-5402, -8000), (-5424, -8100))):
        truss(w, (*x, RIVER + 2.2), (*y, float(level(*y)) + 0.3), 4.6, 2.4, color=(120, 122, 118), step=3.6)
    mississippi(w, -6065, -7839, h)
    hurley(w, *HURLEY, h)
    w.plans.append([tuple(q) for q in w.rect(*((a + c) / 2), L + 20, 90, h)])  # the city's data has dry dock and barges as houses
    # The yard behind the bank: shops, stores, offices.
    pale, grey = (206, 204, 194), (176, 178, 174)
    sheds(w, [(-5695, -8166, 52, 26, 97, 7, 2.0, 4, pale, (198, 196, 186)), (-5541, -8141, 46, 22, 97, 6.4, 0, 3, (188, 178, 160), (176, 160, 130)), (-5446, -8196, 104, 27, 97, 8.6, 2.6, 6, pale, (200, 200, 192)),
              (-5476, -8234, 56, 24, 97, 7.4, 2.2, 4, pale, (186, 188, 184)), (-5461, -8279, 142, 27, 97, 8.0, 2.4, 9, pale, (184, 184, 178)), (-5471, -8319, 120, 14, 97, 5.6, 1.6, 7, grey, (178, 178, 172)),
              (-5578, -8214, 46, 14, 97, 4.6, 1.2, 0, pale, (204, 204, 198)), (-5595, -8262, 60, 13, 97, 5, 1.4, 4, grey, (194, 194, 188)), (-5721, -8250, 26, 26, 97, 6.6, 1.6, 2, pale, (190, 190, 184)),
              (-5358, -8196, 30, 13, 97, 6, 1.2, 2, pale, (200, 200, 194)), (-5366, -8370, 24, 18, 97, 4.6, 1.0, 2, grey, (190, 188, 182))])
    # The look-out over the lake.
    y = float(level(-5492, -8110))
    lattice(w, -5492, -8110, 3.4, 3.4, y, y + 13, 0.2, step=3.2, color=GALV)
    boxes(w.b, w.p(-5492, -8110, y + 14.6), (4.4, 2.8, 4.4), color=pale)
    boxes(w.b, w.p(-5492, -8110, y + 15.0), (4.5, 1.2, 4.5), color=(40, 46, 52), mat=GLASS)
    boxes(w.b, w.p(-5492, -8110, y + 16.2), (5.4, 0.3, 5.4), color=(120, 70, 60))
    for i in range(9):
        w.drums(np.array([-5634 + i * 3.6]), np.array([-8213 - i * 0.45]), 9, 1.3, 7, 1.9, color=WHITE)
    w.place("ensley-yard", "Ensley Engineer Yard", "Home of the Corps of Engineers' Memphis fleet. The long row of flat barges belongs to the crews that lay concrete mats on the riverbed each autumn.",
            "Barges, dry dock and buildings as in the aerial picture of 10 June 2025; they are rearranged through the year. Yard and docks from the Corps' port series.",
            [(-6352, -7826), (-5000, -8102), (-5000, -8040), (-5380, -7930), (-5520, -7910), (-6345, -7760)], 16)
    w.place("mv-mississippi", "M/V Mississippi", "The largest towboat on the river, 73 metres long. Twice a year the Mississippi River Commission holds public hearings on board; between trips it lies here.",
            "Size as published by the Corps of Engineers. A white vessel of just this size with three stacks abreast lies at this place in the aerial picture of 10 June 2025.", w.rect(-6065, -7839, 74, 19, h), 24, 0)
    w.place("dredge-hurley", "Dredge Hurley", "A dustpan dredge that keeps the channel open at low water: it sucks sand from the bed and blows it aside through a floating pipe.",
            "Length 348 and beam 58 feet as published by the Corps of Engineers in 2024; shape simplified, berth assumed: the season usually ends in December.", w.rect(*HURLEY, 106, 19, h), 22, 0)
    return w



# Treatment plants -----------------------------------------------------------------------------------
def basin(w, e, n, r, h, water=(58, 64, 50), drop=0.7, turn=0.4, bridges=1, high=0.35):
    """Round clarifier: a low concrete wall, water almost to its rim, the weir trough and the bridge that turns the scraper."""
    y0 = float(level(e, n))
    at = w.p(e, n, 0)
    k = 30 if r < 14 else 44
    shell(w.b, at, [(r + 0.4, y0 - 0.5), (r + 0.4, y0 + h), (r, y0 + h), (r, y0 + h - drop)], k, color=CONC, mat=11, smooth=False)
    shell(w.b, at, [(r, y0 + h - drop), (0.02, y0 + h - drop + 0.01)], k, color=water, mat=POOL)
    shell(w.b, at, [(r - 1.2, y0 + h - drop - 0.05), (r - 1.2, y0 + h - drop + 0.28), (r - 1.4, y0 + h - drop + 0.28)], k, color=(150, 152, 146), mat=PAINT, smooth=False)
    Y = y0 + h + high
    a = np.array([e, n])
    for i in range(bridges):
        q = np.array([np.cos(turn + i * np.pi / 2), np.sin(turn + i * np.pi / 2)])
        o = np.array([-q[1], q[0]]) * 0.7
        lo = -(r + 0.3) if bridges > 1 else -0.8
        quads(w.b, [[w.p(*(a + q * lo - o), Y), w.p(*(a + q * (r + 0.6) - o), Y), w.p(*(a + q * (r + 0.6) + o), Y), w.p(*(a + q * lo + o), Y)]], color=(176, 178, 172), both=True)
        bars(w.b, w.p(*np.array([a + q * lo + s for s in (o, -o)]).T, Y - 0.25), w.p(*np.array([a + q * (r + 0.6) + s for s in (o, -o)]).T, Y - 0.25), 0.12, 0.5, color=(166, 168, 164))
        for s in (o, -o):
            w.rails([(*(a + q * lo + s), Y), (*(a + q * (r + 0.6) + s), Y)], color=GALV)
    shell(w.b, at, [(min(3.2, r * 0.2), y0 + h - drop - 0.3), (min(3.2, r * 0.2), y0 + h + 0.15)], 14, color=(150, 152, 146), mat=PAINT)
    boxes(w.b, w.p(e, n, Y + 0.7), (1.6, 1.4, 1.6), color=(96, 116, 124))
    w.lamp(e, n, Y + 3.2, "led", 260)


def lanes(w, e0, n0, e1, n1, k, h, water, walk=2, across=True, base=None):
    """Long aeration lanes between concrete walls, all full of brown water; across: lanes run north and south."""
    y0 = float(level((e0 + e1) / 2, (n0 + n1) / 2)) if base is None else base
    W, D = e1 - e0, n1 - n0
    boxes(w.b, w.p((e0 + e1) / 2, (n0 + n1) / 2, y0 + h / 2 - 1.1), (W - 0.2, h + 1.0, D - 0.2), color=water, mat=POOL)
    x = np.linspace(0, 1, k + 1)
    for i, t in enumerate(x):
        wide = 1.6 if i % walk == 0 else 0.45
        c, s = ((e0 + W * t, (n0 + n1) / 2), (wide, h + 0.6, D)) if across else (((e0 + e1) / 2, n0 + D * t), (W, h + 0.6, wide))
        boxes(w.b, w.p(*c, y0 + h / 2 - 0.3), s, color=CONC if i % walk == 0 else OLD_CONC, mat=11)
        if i % (walk * 2) == 0:
            a, b = ((c[0], n0), (c[0], n1)) if across else ((e0, c[1]), (e1, c[1]))
            w.rails([(*a, y0 + h), (*b, y0 + h)], color=GALV, mid=False, post=5)
            w.lamp(*((np.array(a) * 0.5 + np.array(b) * 0.5)), y0 + h + 4.5, "led", 420)
    for s in (0, 1):
        c, z = (((e0 + e1) / 2, n0 + D * s), (W, h + 0.6, 0.6)) if across else ((e0 + W * s, (n0 + n1) / 2), (0.6, h + 0.6, D))
        boxes(w.b, w.p(*c, y0 + h / 2 - 0.3), z, color=CONC, mat=11)


def maxson():
    w = Works("industry.maxson", -8810, -8200, mid=None, fine=600)
    alga, dark, grey = (92, 118, 24), (30, 38, 36), (70, 76, 58)
    for e, n, r, c, t in ((-8952, -7990, 20, dark, 2.6), (-8894, -7994, 20, dark, 0.6), (-8955, -8039, 20, alga, 0.0), (-8898, -8044, 20, alga, 1.6), (-8962, -8117, 20, alga, 0.1), (-8906, -8121, 20, alga, 0.0), (-8967, -8165, 20, alga, 0.8), (-8910, -8171, 20, alga, 2.4),
                          (-8688, -8270, 26.5, (86, 96, 104), 5.4), (-8618, -8275, 26.5, grey, 3.8), (-8695, -8337, 26.5, (96, 92, 78), 0.8), (-8625, -8344, 26.5, (66, 62, 34), 3.1)):
        basin(w, e, n, r, 1.6, c, turn=t)
    for e, n in ((-8840, -8249), (-8785, -8254), (-8845, -8302), (-8791, -8307), (-8854, -8394), (-8800, -8399)):  # sludge thickeners: tall drums with crossed bridges
        y0 = float(level(e, n))
        basin(w, e, n, 21, 9.6, dark, drop=1.6, turn=0.9, bridges=2, high=0.5)
        w.block(shapely.Point(e, n).buffer(21.4).difference(shapely.Point(e, n).buffer(20)), y0 + 9.6)
        w.stairs(e + 21.4 * np.cos(-0.6) + 1.4, n + 21.4 * np.sin(-0.6), (0.6, 0.8), y0, y0 + 9.6, b=w.b)
        shell(w.f, w.p(e, n, 0), [(21, y0), (21, y0 + 9)], 16, color=CONC, mat=PAINT)
    brown = (62, 58, 46)
    for box, k, wk in (((-8816, -8092, -8780, -8006), 5, 1), ((-8780, -8092, -8707, -8010), 10, 2), ((-8828, -8180, -8800, -8104), 5, 1), ((-8798, -8188, -8722, -8106), 10, 2), ((-8882, -8190, -8834, -8104), 6, 2)):
        lanes(w, *box, k, 2.6, brown, wk)
    for t in np.linspace(-8086, -8014, 8):
        g = float(level(-8800, -8050))
        boxes(w.b, w.p(-8798, t, g + 2.8), (35, 0.5, 0.9), color=CONC, mat=11)
    for t in np.linspace(-8174, -8110, 7):
        g = float(level(-8814, -8140))
        boxes(w.b, w.p(-8814, t, g + 2.8), (28, 0.5, 0.9), color=CONC, mat=11)
    grey_, white = (178, 180, 176), (206, 206, 200)
    w.hall([(-8942, -8092), (-8850, -8098), (-8850, -8076), (-8941, -8068)], 4.6, wall=grey_, roof=(150, 154, 152))
    w.hall([(-8850, -8098), (-8718, -8108), (-8718, -8088), (-8850, -8080)], 5.6, wall=white, roof=(196, 198, 194), vents=5)
    w.hall([(-8718, -8122), (-8683, -8122), (-8683, -8087), (-8718, -8087)], 14, wall=white, roof=(196, 196, 190), windows=(5.0, 4.6, 2.2, 1.5), mat=11)
    w.hall([(-8646, -8074), (-8603, -8074), (-8603, -8054), (-8646, -8054)], 6, wall=white, roof=(202, 202, 196), windows=(3.2, 3.0, 1.6, 1.4), mat=PAINT)
    for e0, n0, e1, n1, h in ((-8697, -8060, -8675, -8044, 5), (-8676, -8038, -8653, -8029, 5), (-8694, -8185, -8674, -8166, 6), (-8598, -8140, -8580, -8112, 8), (-8580, -8136, -8562, -8118, 4), (-8919, -8234, -8890, -8216, 4.6), (-8655, -8182, -8640, -8166, 4), (-8644, -8124, -8609, -8098, 5)):
        w.hall([(e0, n0), (e1, n0), (e1, n1), (e0, n1)], h, wall=white, roof=(200, 200, 194), doors=1)
    w.hall([(-8514, -8110), (-8494, -8108), (-8490, -8046), (-8512, -8046)], 6, wall=(196, 186, 168), roof=(56, 68, 104), pitch=2.4, windows=None, mat=PAINT)
    w.frame(-8760, -8296, -8734, -8272, (4.5,), fill=0.6)
    w.frame(-8656, -8240, -8622, -8216, (4,), fill=0.8)
    w.tank(-8707, -9709.5, 6.2, 12.4, "dome", color=(180, 184, 182), stair=False)
    pipeway(w, [(-8872, -8350), (-8780, -8350)], 4)
    w.place("maxson", "T. E. Maxson treatment plant", "Everything the southern half of Memphis flushes away is cleaned in these basins. Warm sludge gas from here has been burned for power since the old Allen plant's time.",
            "Basins and drums from the aerial picture of June 2025, heights from the 2017 laser survey. The use of gas at the Allen plant was published by TVA and the city.",
            [(-8985, -8420), (-8590, -8380), (-8590, -7970), (-8985, -7970)], 26)
    return w


def stiles():
    w = Works("industry.stiles", 480, 4840, mid=None, fine=600)
    dark, brown = (38, 44, 40), (84, 74, 54)
    for e in (335, 380, 427, 473):
        for n in (4614, 4662, 4801, 4849):
            small = e == 473 and n in (4614, 4849)
            basin(w, e, n, 11 if small else 18.4, 3.4 if small else 1.7, dark, turn=np.pi / 2 if n in (4614, 4801) else -np.pi / 2)
    for i, (n0, n1) in enumerate(((4732, 4880), (4589, 4730))):
        for e0, e1 in ((523, 586), (594, 654)):
            lanes(w, e0, n0, e1, n1, 14, 3.2, brown if i else (104, 92, 68), 2, across=False)
    y = float(level(590, 4735))
    boxes(w.b, w.p(590, 4735, y + 2.6), (8, 5.2, 291), color=CONC, mat=11)
    boxes(w.b, w.p(590, 4737, y + 5.6), (3.6, 1.0, 291), color=(170, 172, 168))
    lanes(w, 254, 4702, 305, 4758, 6, 2.0, (44, 50, 46), 1)
    w.hall([(456, 4708), (485, 4708), (485, 4754), (456, 4754)], 12.2, wall=(196, 192, 180), roof=(176, 170, 156), windows=(4.6, 4.0, 2.0, 1.4), mat=11)
    w.hall([(380, 4722), (400, 4722), (400, 4748), (380, 4748)], 6, wall=(196, 192, 180), roof=(190, 184, 170))
    w.hall([(404, 4724), (420, 4724), (420, 4745), (404, 4745)], 6, wall=(196, 192, 180), roof=(190, 184, 170))
    w.hall([(784, 4852), (872, 4856), (872, 4884), (812, 4884), (812, 4920), (784, 4920)], 6, wall=(190, 178, 158), roof=(170, 170, 164), windows=(3.2, 3.0, 1.6, 1.4), mat=9)
    w.hall([(856, 4806), (886, 4806), (886, 4828), (856, 4828)], 6, wall=(206, 204, 196), roof=(204, 202, 194), doors=2)
    w.frame(788, 4760, 820, 4830, (4, 8), fill=0.5)
    # The terminal next door, with its pier in the Wolf River's old mouth, and the peroxide works.
    farm(w, (230, 4950, 480, 5130), guess=12.6)
    g = float(level(390, 5070))
    for e, n, r, h in ((248, 5105, 10.5, 26), (289, 5105, 10.5, 26)):
        w.tank(e, n, r, h, "cone", rise=2.2, color=(208, 210, 206), top_color=(170, 172, 168), girder=False)
    for e, n, r, h in ((337, 4963, 8, 14.6), (400, 4963, 8, 15)):
        w.tank(e, n, r, h, "dome", color=(206, 208, 204))
    for n in (5054, 5074, 5093):
        w.tank(472, n, 8.4, 13.6, "cone", rise=1, color=(150, 152, 148), top_color=(136, 138, 134), base=g)
    pipeway(w, [(200, 5030), (290, 5030), (290, 5080), (350, 5100)], 5)
    w.rack([(75, 5028), (200, 5028)], 3.0, (6.5,), lamps=26, trays=0)
    platform(w, 54, 4975, 98, 6, 0.0, float(level(120, 5028)) + 5.5, color=(146, 140, 130))
    arms(w, 50, 5010, float(level(120, 5028)) + 5.5, np.pi, 2)
    block(w, 588, 5046, 66, 58, g - 0.5, g + 12.6, 0.0, color=(206, 206, 200), storeys=3, mat=PAINT)
    w.frame(520, 5020, 552, 5080, (5, 10, 15), fill=0.8)
    for e, n, r, h in ((540, 5074, 2.0, 27), (556, 5024, 1.4, 19), (530, 5050, 1.6, 22)):
        w.stack(e, n, r, h, color=GALV, decks=(0.7,), mouth=False, tint="led")
    for i in range(11):  # rail cars' worth of peroxide in aluminium
        w.tank(661 + (i % 6) * 5.2, 4958 + (i // 6) * 17, 2.1, 7.4, "dome", color=ALU, stair=False)
    w.hall([(698, 4950), (718, 4950), (718, 4982), (698, 4982)], 8, wall=(204, 206, 202), roof=(196, 198, 194))
    w.place("stiles", "Maynard C. Stiles treatment plant", "The northern of the city's two plants: sixteen round basins and lanes longer than three football fields, where air and bacteria do the work.",
            "Basins from OpenStreetMap and the aerial picture of June 2025, heights from the 2017 laser survey.", [(245, 4585), (665, 4585), (665, 4885), (245, 4885)], y + 16)
    w.place("lucy-woodstock", "Marine terminal on the north bank", "Tank barges are pumped out at a pier 98 metres long; the two tall tanks behind it hold cold gas or oil.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey, dock from the Corps of Engineers' port series. What the tall tanks hold is not published.", [(45, 4920), (480, 4940), (480, 5130), (45, 5040)], g + 30)
    return w


def aeros(w, y):
    """Six small turbines of the aircraft kind on the ground of the sixteen that went in 2024. The satellite shows their row
    and its rhythm on 20 December 2026; how far each has come, and all sizes, are assumed from units of the same make."""
    pale, grey = (206, 208, 204), (166, 172, 174)
    for i in range(6):
        e = -7826 + i * 25.2
        done = (6, 6, 5, 4, 3, 2)[i]  # the row grows from the west
        b = w.b
        boxes(b, w.p(e, -8092, y + 0.4), (9, 0.8, 52), color=CONC, mat=11)
        if done > 1:  # turbine and generator in their sound-proof house
            boxes(b, w.p(e, -8078, y + 3.0), (4.2, 4.4, 15), color=pale)
        if done > 2:  # the filter house on its legs over it
            boxes(b, w.p(e, -8075, y + 9.0), (8.4, 5.2, 6.4), color=grey, mat=12)
            for x in (-3.6, 3.6):
                for z in (-8077.6, -8072.4):
                    boxes(b, w.p(e + x, z, y + 3.6), (0.4, 6.0, 0.4), color=GALV)
        if done > 3:  # the long casing of the catalyst, widening from the exhaust
            boxes(b, w.p(e, -8096, y + 5.4), (5.6, 8.6, 16), color=(150, 156, 158), mat=12)
            boxes(b, w.p(e, -8087, y + 3.8), (3.8, 4.6, 3.4), color=(150, 156, 158), mat=12)
            w.rails([(e - 3, -8104, y + 9.8), (e + 3, -8104, y + 9.8), (e + 3, -8088, y + 9.8), (e - 3, -8088, y + 9.8), (e - 3, -8104, y + 9.8)])
        if done > 4:
            w.stack(e, -8109, 1.65, 24.5, base=y + 0.6, color=(168, 172, 172), decks=(0.72,), mouth=False, tint="led")
        elif done == 4:
            shell(b, w.p(e, -8109, 0), [(1.65, y + 0.6), (1.65, y + 11)], 12, color=(168, 172, 172), mat=PAINT)
        w.block(shapely.box(e - 3, -8104, e + 3, -8070), y + 8)
        w.lamp(e + 9, -8094, y + 9, "led", 900 if done < 6 else 420)
    crane(w, -7737, -8118, y + 0.2, 0.3, boom=44, angle=66, color=(200, 60, 44), crawler=True, size=1.0)
    w.hall([(-7786, -8061), (-7750, -8061), (-7750, -8046), (-7786, -8046)], 6.4, wall=(212, 213, 208), roof=(214, 215, 211), doors=2)
    w.hall([(-7913, -8020), (-7881, -8020), (-7881, -7996), (-7913, -7996)], 7, wall=(212, 213, 208), roof=(214, 215, 211), pitch=1.6, doors=2)


def allen():
    """The cleared ground of the coal plant: two oil tanks, the last two old gas turbines, the row that is being built, and
    heaps of ash being dug out."""
    w = Works("industry.allen", -7720, -8060, mid=None, fine=600)
    for e, n in ((-7691, -8186), (-7653, -8190)):
        w.tank(e, n, 17, 13, "cone", rise=1.4, color=(206, 200, 190), top_color=WHITE)
    g = float(level(-7660, -8090))
    aeros(w, float(level(-7765, -8085)))
    for e in (-7622, -7594):  # units 19 and 20 of 1971
        boxes(w.b, w.p(e, -8110, g + 3.4), (10.5, 6.8, 18), color=(208, 204, 190))
        boxes(w.b, w.p(e, -8094, g + 2.4), (4.6, 4.8, 13), color=(186, 186, 178))
        boxes(w.b, w.p(e - 1.5, -8111, g + 7.4), (6.4, 1.2, 9), color=(150, 110, 92))
        shell(w.b, w.p(e, -8086, 0), [(2.0, g + 3), (2.0, g + 11)], 12, color=(140, 136, 128), mat=PAINT)
        boxes(w.b, w.p(e + 3, -8066, g + 2.4), (5, 4.8, 7), color=(172, 178, 174))
        w.block(shapely.box(e - 5, -8119, e + 5, -8088), g + 6)
        w.lamp(e + 6, -8098, g + 8, "sodium", 420)
    for e0, n0, e1, n1, h in ((-7576, -8140, -7552, -8110, 5), (-7582, -8072, -7570, -8054, 4), (-7528, -7898, -7498, -7864, 7), (-7494, -7928, -7466, -7908, 5), (-7638, -7946, -7618, -7922, 5), (-7912.5, -7910, -7884.5, -7866, 6), (-8222.5, -7937, -8199.5, -7899.5, 6)):
        w.hall([(e0, n0), (e1, n0), (e1, n1), (e0, n1)], h, wall=(206, 206, 200), roof=(208, 208, 204), doors=1)
    w.tank(-7489, -7879, 7.6, 9, "cone", rise=0.8, color=(150, 170, 164))
    # The city's data still holds the power house, its bunkers and the first sixteen turbines.
    w.plans += [[(-8246, -7759), (-7982, -7770), (-7812, -7796), (-7812, -7848), (-7857, -7861), (-7857, -7995), (-7920, -7995), (-7939, -7970), (-8020, -7969), (-8200, -7948), (-8200, -7825), (-8246, -7801)],
                [(-7840, -8040), (-7640, -8040), (-7640, -8118), (-7840, -8118)], [(-7788, -8160), (-7710, -8160), (-7710, -8203), (-7788, -8203)]]
    # Machines and trailers in rows, as in the picture.
    r = np.random.default_rng(1959)
    M, S, K = [], [], []
    for n in (-7976, -7990, -8006):
        for e in np.arange(-7796, -7560, 9.0):
            if r.random() < 0.6:
                M.append((e + r.uniform(-1, 1), n, 0)), S.append((r.choice([2.5, 2.6, 3.0]), r.uniform(2.2, 3.2), r.uniform(6, 13))), K.append(r.choice([[190, 190, 184], [168, 140, 78], [120, 124, 120], [138, 84, 72]]))
    M, S = np.array(M, float), np.array(S)
    M[:, 2] = level(M[:, 0], M[:, 1]) + S[:, 1] / 2
    boxes(w.b, P(w, M), S, color=np.array(K, float))
    for i, (e, n, rx, ry, h) in enumerate(((-7362, -8020, 40, 60, 5), (-7310, -7960, 22, 60, 4), (-7440, -8180, 26, 30, 5), (-7390, -8170, 18, 26, 4), (-7262, -8180, 20, 34, 6))):
        heap(w, e, n, rx, ry, h, color=(58, 58, 58) if i < 4 else (190, 158, 110), seed=60 + i)
    # The house in the bank that took the plant's cooling water out of the lake.
    q = float(level(-8053, -7722))
    boxes(w.b, w.p(-8053, -7709, q - 5), (45, 11, 22), color=(168, 156, 140), mat=11)
    for i in range(7):
        boxes(w.b, w.p(-8071 + i * 6, -7704, q + 1.6), (3.2, 2.4, 5), color=(122, 80, 68) if i % 2 else (150, 150, 144))
    w.rails([(-8075, -7698, q + 0.5), (-8031, -7698, q + 0.5), (-8031, -7720, q + 0.5), (-8075, -7720, q + 0.5), (-8075, -7698, q + 0.5)])
    w.place("allen-old", "Where the Allen coal plant stood", "The coal plant of 1959 made its last power in 2018, and its three stacks, 122 metres high, were brought down in February 2023. Six new gas turbines are being built beside it, due in July 2027, and its ash is still being dug out.",
            "Halls and roads from the aerial picture of June 2025, tanks and the row of new turbines from a Sentinel-2 picture of 20 December 2026; how far each turbine has come is assumed. Dates from TVA's inspector general, 21 July 2026, and the Daily Memphian, 2 February 2023.",
            [(-8230, -7990), (-7690, -8000), (-7540, -8210), (-7540, -7810), (-8230, -7770)], g + 16)
    return w


def build():
    return [ensley(), maxson(), allen()]


def north():
    return [stiles()]

