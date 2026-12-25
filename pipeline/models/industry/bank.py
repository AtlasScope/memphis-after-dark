"""The oil and stone landings on the main river, from the old bridges down to President's Island: what one sees from the bluff.

Outlines from the 0.3 m aerial picture of 10 June 2025 (USGS NAIP), heights from the 2017 laser survey, the users of the docks
from the port series of the Corps of Engineers.
"""
import numpy as np

from island import arms, farm, jetty, pipeway, platform
from kit import RUST, STEEL, Works, bars, boxes, level
from quay import bridge, crane, dolphins, float_, heap, lattice, truss, way

STONE = (118, 122, 126)


def terminals():
    w = Works("industry.bank", -1640, -2700, mid=None, fine=600)
    farm(w, (-1700, -2850, -1290, -2590))
    farm(w, (-1680, -3300, -1510, -3160), skip=((-1650, -3170),))
    white, rusty = (212, 212, 204), (138, 98, 80)
    for e, n, r, h, roof, top_ in ((-1336.7, -2715.8, 9.1, 15.2, "cone", white), (-1421.8, -2818.6, 10.1, 12.2, "cone", white), (-1392.7, -2809.5, 6.7, 12.6, "open", white), (-1361.9, -2810.2, 7.3, 9.5, "cone", rusty),
                                   (-1381.1, -2835.8, 4.9, 11.8, "open", rusty), (-1358.8, -2836.6, 4.4, 12.2, "cone", white), (-1334.1, -2819.4, 2.2, 10.8, "cone", white), (-1340.7, -2819.4, 2.3, 10.8, "cone", white)):
        w.tank(e, n, r, h, roof, float_=h * 0.4 if roof == "open" else None, color=white, top_color=top_, stair=r > 4 or None, girder=r > 4)
    for e, n, h in ((-1704.7, -2718.6, 6.4), (-1699.8, -2719.6, 5.6), (-1704.5, -2725.5, 7.0), (-1694.9, -2725.3, 5.6), (-1690.6, -2726.5, 5.6), (-1705.4, -2733.7, 5.8), (-1707.2, -2740.4, 7.0), (-1708.1, -2747.7, 7.0)):
        w.tank(e, n, 1.8, h, "cone", rise=0.4, color=white, stair=False, girder=False)
    w.plans.append([(-1536, -2470), (-1474, -2470), (-1474, -2514), (-1536, -2514)])  # small tanks that stood under the bluff
    w.tank(-1649, -3170, 12.2, 15.4, "open", float_=4.5, color=(214, 214, 206), top_color=(196, 196, 188))
    # Pipes: over the road on a bridge, down to three landings in the river.
    w.rack([(-1655, -2612), (-1606, -2622), (-1606, -2645), (-1528, -2665)], 3.2, (6.0, 8.0), lamps=24, trays=1)
    w.rack([(-1498, -2694), (-1308, -2700)], 2.6, (1.6,), lamps=40, trays=0)
    w.rack([(-1434, -2790), (-1330, -2790)], 2.4, (1.4,), lamps=40, trays=0)
    w.rack([(-1390, -2765), (-1390, -2835)], 2.4, (1.4,), lamps=40, trays=0)
    pipeway(w, [(-1695, -2712), (-1600, -2716), (-1596, -2662)], 5)
    pipeway(w, [(-1583, -3172), (-1583, -3290)], 4)
    pipeway(w, [(-1660, -3262), (-1520, -3262)], 4)
    top = 17.5
    jetty(w, (-1655, -2612), (-1738, -2597), wide=3.0, y0=float(level(-1655, -2612)) + 3.5, y1=top, pipes=5, feet=0)
    jetty(w, (-1721, -2680), (-1768, -2630), wide=2.4, y0=float(level(-1721, -2680)) + 1.5, y1=top, pipes=2, feet=0)
    truss(w, (-1738, -2597, top), (-1768, -2630, top), 2.2, 1.8)
    platform(w, -1737, -2595, 17, 7, 0.75, top, legs=True)
    platform(w, -1769, -2630, 12, 7, 0.75, top)
    lattice(w, -1735, -2593, 4, 4, top, top + 9, 0.75, step=3, color=(160, 164, 160))
    arms(w, -1740, -2597, top, 0.75 + np.pi, 2)
    jetty(w, (-1540, -2456), (-1580, -2432), wide=2.2, y1=15.5, pipes=2, feet=0)
    platform(w, -1583, -2430, 11, 8, 0.7, 15.5, color=RUST)
    crane(w, -1583, -2430, 15.5, 4.2, boom=13, angle=48, size=0.5)
    jetty(w, (-1919, -2876), (-1951, -2832), wide=2.2, y1=15.5, pipes=3, feet=0)
    platform(w, -1953, -2829, 13, 7, 0.75, 15.5)
    arms(w, -1956, -2831, 15.5, 0.75 + np.pi, 1)
    at = np.array([(-1560, -2391), (-1612, -2467), (-1687, -2540), (-1728, -2571), (-1802, -2652), (-1841, -2692), (-1863, -2715), (-1889, -2782), (-1921, -2800), (-1989, -2850)], float)
    dolphins(w, *at.T, 12.2)
    w.hall([(-1685, -2768), (-1684, -2749), (-1640, -2755), (-1642, -2775)], 6, wall=(206, 206, 200), roof=(212, 212, 208), pitch=0.8, doors=4)
    # Loading racks for tank trucks: a roof on posts, with lamps under it.
    for e, n, L, W, h in ((-1610, -2815, 28, 11, 0.62), (-1521, -2862, 44, 9, 0.98), (-1305, -2790, 32, 12, 3.14)):
        q, o = way(h)
        y = float(level(e, n))
        boxes(w.b, w.p(e, n, y + 6.1), (W, 0.5, L), heading=h, color=(206, 208, 204))
        A = np.array([np.array([e, n]) + q * a * (L / 2 - 1) + o * b * (W / 2 - 0.8) for a in (-1, -0.33, 0.33, 1) for b in (-1, 1)])
        bars(w.b, w.p(*A.T, y), w.p(*A.T, y + 6), 0.25, color=STEEL)
        for a in np.linspace(-0.7, 0.7, 4):
            m = np.array([e, n]) + q * a * L / 2
            w.lamp(*m, y + 5.6, "led", 900)
            boxes(w.b, w.p(*m, y + 2.0), (1.2, 3.6, 1.8), heading=h, color=(170, 172, 168))
    # A grocery and filling station for towboats: they take on food, mail and fuel without stopping their tow for long.
    m, d, o, h, y = float_(w, (-1552, -2336), (-1452, -2243), 15, color=(150, 152, 150), house=(22, 26, 9, 5.2, (110, 142, 126)), lamps=5, tint="ledWarm")
    boxes(w.b, w.p(*(m - d * 24), y + 2.4), (9.5, 4.8, 15), heading=h, color=(214, 210, 200))
    boxes(w.b, w.p(*(m - d * 24), y + 5.0), (11, 0.4, 17), heading=h, color=(150, 66, 56))
    boxes(w.b, w.p(*(m - d * 2), y + 2.0), (7, 4.0, 14), heading=h, color=(206, 206, 198))
    truss(w, (*(m + d * 44 - o * 4), y + 0.4), (-1412, -2290, float(level(-1412, -2290)) + 0.3), 3.2, 2.2, color=(150, 154, 152))
    dolphins(w, np.array([-1548, -1468]), np.array([-2310, -2228]), 11.5)
    w.place("oil-terminals", "Oil terminals below the old bridges", "Gasoline and diesel come by barge and pipeline and leave by truck. The pier heads stand on tall piles because the river can rise 15 metres.",
            "Tanks from OpenStreetMap, heights from the 2017 laser survey, docks from the aerial picture of June 2025. The Corps of Engineers' port series lists ExxonMobil, American Commercial Terminals and Lion Oil here.",
            [(-1770, -2640), (-1690, -2780), (-1295, -2860), (-1295, -2660), (-1600, -2590), (-1740, -2585)], 48)
    w.place("economy-boat-store", "Economy Boat Store", "A floating shop and filling station for towboats, where crews order groceries by radio and take them on in the middle of the river.",
            "Barge and roofs from the aerial picture of June 2025, name from the Corps of Engineers' port series.", w.rect(*m, 140, 18, h), 14, 0)
    return w


def stone():
    w = Works("industry.stone", -3080, -3620, mid=None, fine=500)
    piles = [(-3067, -3518, 52, 48, 9, 0.2, 0), (-3192, -3420, 48, 30, 8, 1.5, 0), (-3160, -3498, 18, 32, 7, 2.9, 1), (-3083, -3674, 24, 38, 8, 2.8, 0), (-3036, -3645, 20, 18, 7, 0, 0), (-2966, -3675, 16, 24, 7, 2.8, 1),
             (-3034, -3795, 28, 46, 9, 2.8, 0), (-2968, -3780, 32, 32, 8, 2.8, 0), (-2946, -3855, 30, 40, 9, 2.8, 0), (-2838, -3775, 26, 50, 8, 2.8, 0), (-2987, -3922, 34, 30, 7, 2.7, 0), (-2872, -3922, 32, 18, 6, 1.4, 0),
             (-3283, -3577, 24, 18, 7, 1.0, 1), (-3236, -3512, 16, 13, 6, 0, 0), (-3363, -3586, 28, 20, 7, 1.2, 1), (-3322, -3658, 20, 24, 7, 0, 1), (-3205, -3772, 32, 22, 7, 1.4, 2), (-3300, -3768, 26, 34, 6, 0.4, 3), (-3360, -3558, 16, 12, 5, 0, 3),
             (-3330, -3828, 12, 14, 5, 0, 1), (-3152, -3832, 12, 13, 5, 0, 1), (-3300, -3420, 22, 24, 5, 0.2, 3), (-3290, -3532, 34, 20, 4, 1.4, 3)]
    tone = [STONE, (84, 86, 88), (188, 160, 112), (178, 178, 170)]
    for i, (e, n, rx, ry, h, a, c) in enumerate(piles):
        heap(w, e, n, rx, ry, h, a, color=tone[c], seed=100 + i)
    m, d, o, h, y = float_(w, (-3121, -3353), (-3063, -3372), 11, color=(156, 154, 146), house=(-18, 8, 6, 3, (206, 204, 196)), lamps=2)
    bridge(w, (*m, y + 4), (-3106, -3444, float(level(-3106, -3444)) + 11), 1.8, 1.4, bents=30, lamps=40, feet=0)
    bridge(w, (-3352, -3352, 12), (-3368, -3420, float(level(-3368, -3420)) + 9), 1.6, 1.2, bents=26, lamps=40)
    for e0, n0, e1, n1, y0, y1 in ((-3108, -3452, -3130, -3490, 2, 11), (-3000, -3570, -2976, -3610, 2, 10), (-3265, -3880, -3240, -3905, 2, 12), (-3130, -3385, -3096, -3410, 2, 9)):
        g = float(level(e0, n0))
        bridge(w, (e0, n0, g + y0), (e1, n1, g + y1), 1.3, 1.0, bents=18, lamps=0, color=(150, 140, 110))
    y = float(level(-3250, -3895))
    lattice(w, -3240, -3905, 6, 6, y, y + 15, 0.4, step=5, color=(150, 146, 136))
    boxes(w.b, w.p(-3240, -3905, y + 17), (6, 5, 6), heading=0.4, color=(178, 170, 150))
    for e, n, r in ((-3252, -3912, 2.4), (-3262, -3906, 2.4)):
        w.tank(e, n, r, 15, "cone", rise=1.4, color=(188, 180, 160), stair=False, girder=False)
    w.lamp(-3240, -3905, y + 20.5, "led", 700)
    # The refinery's upper landing stands alone in the old channel at the end of a long pipe.
    jetty(w, (-2298, -3985), (-2236, -4070), wide=1.8, y1=13.5, pipes=2, feet=0, bents=14)
    platform(w, -2231, -4077, 12, 8, 0.9, 13.5, color=RUST)
    lattice(w, -2231, -4077, 3, 3, 13.5, 20.5, 0.9, step=2.4, color=(160, 164, 160))
    w.place("stone-yards", "Stone and sand yards", "Limestone from quarries far up the Ohio and Mississippi comes here by barge, is stacked by size and goes into the roads and concrete of Memphis.",
            "Piles as in the aerial picture of June 2025; they change from week to week, their heights are estimated. Users from the Corps of Engineers' port series: Vulcan and APAC.",
            [(-3440, -3400), (-3260, -3900), (-2760, -3890), (-2900, -3440), (-3120, -3345)], 26)
    return w


def build():
    return [terminals(), stone()]
