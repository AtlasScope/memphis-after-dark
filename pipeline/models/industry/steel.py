"""Nucor's bar mill in the Frank C. Pidgeon industrial park, with the air separation plant that feeds its furnace.

Outlines from the 0.3 m aerial picture of 10 June 2025 (USGS NAIP) and the 2017 laser survey; roofs lean in the picture, so
plans follow the laser. Where a pipe runs and what stands inside the baghouse is a reconstruction.
"""
import numpy as np
import shapely

from kit import CORRUGATED, OLD_ALU, PAINT, STEEL, WHITE, WITH_POWER, Works, bars, boxes, level, shell, tubes
from quay import P, bridge, heap, lattice, leg, truss, way

TAN = (182, 170, 152)
TAN_ROOF = (170, 156, 142)
PALE = (188, 192, 194)
BLUE = (112, 146, 178)


def hall(w, e0, n0, e1, n1, h, g, monitor=None, **k):
    """One bay of the mill; monitor: (width, height) of the raised vent along its ridge."""
    w.hall([(e0, n0), (e1, n0), (e1, n1), (e0, n1)], h, floor=g, **({"wall": TAN, "roof": TAN_ROOF, "pitch": 1.2, "band": None if "wall" in k else (2.6, 1.2, 3.5)} | k))
    if not monitor:
        return
    b, t = monitor
    long = e1 - e0 > n1 - n0
    c, L = ((e0 + e1) / 2, (n0 + n1) / 2), max(e1 - e0, n1 - n0) - 12
    y = g + h + k.get("pitch", 1.2)
    size = (L, t, b) if long else (b, t, L)
    boxes(w.b, w.p(*c, y + t / 2 - 0.5), size, color=tuple(v * 0.86 for v in k.get("wall", TAN)), mat=CORRUGATED)
    boxes(w.b, w.p(*c, y + t - 0.4), (L + 0.6, 0.25, b + 1.4) if long else (b + 1.4, 0.25, L + 0.6), color=k.get("roof", TAN_ROOF))
    # Where the hot bars run, the vent glows a dull orange at night.
    for s in (-1, 1):
        q = w.p(c[0] + (0 if long else s * (b / 2 + 0.05)), c[1] + (s * (b / 2 + 0.05) if long else 0), y + t * 0.45)
        boxes(w.b, q, (L * 0.96, t * 0.34, 0.06) if long else (0.06, t * 0.34, L * 0.96), color=(78, 54, 40), light=0.0035, prog=WITH_POWER)


def mill():
    w = Works("industry.steel", -9420, -10660, mid=None, fine=650)
    g = float(level(-9420, -10700))
    # The melt shop, forty metres high, and the caster's lower half beside it.
    hall(w, -9547, -10650, -9505, -10570, 40.5, g, wall=PALE, roof=(172, 174, 172), pitch=1.0)
    hall(w, -9547, -10760, -9505, -10650, 39.0, g, wall=(164, 184, 202), roof=BLUE, pitch=1.0)
    boxes(w.b, w.p(-9518, -10705, g + 40.6), (9, 1.2, 104), color=(196, 200, 202))
    hall(w, -9600, -10732, -9557, -10665, 38.4, g, wall=(162, 176, 190), roof=(150, 162, 172), pitch=0.8)
    for e, n, L, W, y0, y1 in ((-9572, -10675, 12, 12, 38, 46.5), (-9552, -10640, 9, 8, 30, 46), (-9585, -10655, 10, 16, 0, 44)):
        boxes(w.b, w.p(e, n, g + (y0 + y1) / 2), (L, y1 - y0, W), color=PALE, mat=CORRUGATED)
        w.block(shapely.box(e - L / 2, n - W / 2, e + L / 2, n + W / 2), g + y1)
    hall(w, -9500, -10650, -9478, -10592, 22, g, wall=PALE, roof=(150, 152, 150))
    # Rolling mill, cooling bed, finishing.
    hall(w, -9477, -10648, -9440, -10410, 17, g, monitor=(8, 4.6), doors=6)
    hall(w, -9440, -10648, -9422, -10562, 15.6, g)
    hall(w, -9422, -10645, -9255, -10612, 16.2, g, monitor=(5, 2.4))
    hall(w, -9395, -10612, -9240, -10586, 14.6, g, doors=5)
    hall(w, -9378, -10658, -9360, -10645, 12, g)
    hall(w, -9258, -10687, -9045, -10640, 16.4, g, doors=4)
    hall(w, -9240, -10640, -9045, -10616, 16.8, g, monitor=(6, 4.4))
    hall(w, -9228, -10727, -9150, -10690, 14.4, g, doors=6, wall=(196, 186, 168), roof=(184, 174, 160))
    hall(w, -9090, -10788, -9056, -10687, 17.2, g, doors=3)
    hall(w, -9114, -10791, -9090, -10778, 9, g)
    hall(w, -9054, -10690, -9042, -10655, 10, g)
    hall(w, -9500, -10570, -9478, -10510, 10, g, wall=PALE, roof=(160, 162, 160))
    hall(w, -9608, -10552, -9562, -10514, 5.6, g, wall=(196, 194, 188), roof=(190, 188, 182), doors=6)
    hall(w, -9546, -10552, -9507, -10521, 14, g, wall=(196, 194, 188), roof=(182, 180, 174), doors=2)
    hall(w, -9670, -10642, -9637, -10601, 11.6, g, wall=(186, 184, 176), roof=(168, 166, 160), doors=2)
    hall(w, -9390, -10733, -9336, -10712, 6, g, wall=(206, 206, 200), roof=(204, 202, 194), doors=5)
    hall(w, -9473, -10773, -9427, -10748, 6.4, g, wall=(196, 196, 190), roof=(178, 176, 168), doors=4)
    for e0, n0, e1, n1 in ((-9211, -10552, -9178, -10506), (-9133, -10555, -9102, -10512)):
        w.hall([(e0, n0), (e1, n0), (e1, n1), (e0, n1)], 7.2, wall=(188, 176, 156), roof=(176, 172, 164), windows=(3.2, 3.6, 1.7, 1.6), mat=PAINT, floor=g)
    # The baghouse: ducts as wide as a road take the furnace smoke past a cooler of upright tubes to the filters and the stack.
    b = float(level(-9728, -10670))
    w.b.prism(shapely.Polygon(w.here([(-9749, -10689), (-9708, -10689), (-9708, -10651), (-9749, -10651)])), b + 7, b + 25.5, color=(150, 158, 164), mat=CORRUGATED, top=False)
    w.block(shapely.box(-9749, -10689, -9708, -10651), b + 27)
    boxes(w.f, w.p(-9728.5, -10670, b + 16), (39, 20, 36), color=(150, 158, 164))
    for i in range(8):
        for j in range(2):
            e, n = -9746.4 + i * 5.1, -10679.5 + j * 19
            shell(w.b, w.p(e + 0, n, 0), [(0.5, b + 2.2), (3.4, b + 7.1)], 4, color=(128, 134, 138), mat=PAINT, smooth=False)
    q = [(e, n) for e in np.linspace(-9748, -9709, 5) for n in (-10688, -10670, -10652)]
    tubes(w.b, w.p(*np.array(q).T, b - 0.4), w.p(*np.array(q).T, b + 7), 0.35, sides=6, color=STEEL, mat=PAINT)
    for s in (-1, 1):
        boxes(w.b, w.p(-9728.5, -10670 + s * 9.6, b + 26.2), (41.6, 1.6, 17.6), color=(118, 70, 58), mat=CORRUGATED)
    w.stack(-9729, -10669, 3.9, 51, base=b, foot=26, color=(168, 170, 168), r1=3.7, decks=(0.72, 0.94), tint="led")
    for k, n in enumerate((-10661.5, -10669, -10676.5)):
        w.m.tube(w.p(np.array([-9709, -9690]), np.array([n, n]), np.array([b + 16, b + 16])), 1.9, sides=12, color=OLD_ALU, mat=PAINT)
    A, C = [], []
    for i in range(16):
        for n in (-10680, -10676.5, -10673, -10669.5, -10666, -10662.5, -10659):
            e = -9686 + i * 4.4
            A.append((e, n, b + 4)), C.append((e, n, b + 17))
    tubes(w.b, P(w, A), P(w, C), 0.62, sides=6, color=(150, 142, 130), mat=PAINT)
    for i in range(0, 16, 2):
        e = -9686 + i * 4.4
        boxes(w.b, w.p(e + 2.2, -10669.5, b + 17.4), (5.8, 1.3, 22.4), color=(140, 134, 124))
        boxes(w.b, w.p(e + 2.2, -10669.5, b + 3.4), (5.4, 1.5, 22.4), color=(118, 110, 100))
    w.block(shapely.box(-9688, -10681, -9618, -10658), b + 15, 0.55)
    w.b.tube(w.p(np.array([-9618, -9606, -9596, -9590]), np.array([-10669, -10669, -10667, -10664]), np.array([b + 16, b + 20, b + 28, b + 32])), 2.6, sides=14, color=(150, 142, 130), mat=PAINT)
    lattice(w, -9608, -10669, 6, 6, b, b + 17, step=5.5, color=(120, 124, 126))
    # Bins for iron, lime and carbon, and the belts that bring them to the furnace.
    c = float(level(-9720, -10790))
    for e, n in ((-9728, -10785), (-9716, -10785), (-9728, -10803), (-9716, -10803)):
        shell(w.b, w.p(e, n, 0), [(0.8, c + 6), (5.0, c + 12), (5.0, c + 25), (5.0, c + 36), (0.3, c + 37.6)], 20, color=(150, 152, 148), mat=PAINT, stain=0.05)
        k = np.arange(6) * np.pi / 3
        tubes(w.b, w.p(e + 4.8 * np.cos(k), n + 4.8 * np.sin(k), c - 0.4), w.p(e + 4.8 * np.cos(k), n + 4.8 * np.sin(k), c + 12.5), 0.3, sides=6, color=STEEL, mat=PAINT)
        w.block(shapely.Point(e, n).buffer(5), c + 36)
        w.deck(e, n, c + 36.4, 0.4, 5.3, lamps=2)
    boxes(w.f, w.p(-9722, -10794, c + 20), (20, 34, 26), color=(130, 132, 128))
    leg(w, -9736, -10776, 42, 0, 5, base=c)
    bridge(w, (-9736, -10776, c + 34), (-9560, -10780, c + 10), 3.0, 2.6, skin=(140, 158, 162), bents=30, lamps=40)
    bridge(w, (-9560, -10780, c + 10), (-9552, -10690, c + 34), 3.0, 2.6, skin=(150, 166, 176), bents=30, lamps=30)
    bridge(w, (-9588, -10884, c + 3), (-9730, -10780, c + 32), 3.0, 2.6, skin=(132, 150, 154), bents=30, lamps=40)
    w.hall([(-9768, -10800), (-9748, -10803), (-9746, -10770), (-9764, -10768)], 8, wall=(196, 200, 200), roof=(200, 204, 204), pitch=1.4)
    # Water treatment with its fans; the steam is drawn by the plume system from the same places.
    for e, n, L, W, k, fan, top, gap, hd in ((-9452, -10726, 27, 13, (2, 1), 4.2, 75.2, 12.3, 90), (-9269.6, -10505, 9.5, 9.5, (1, 1), 2.9, 76.5, 9, 0), (-9255.5, -10406.6, 9.5, 9.5, (1, 1), 2.9, 78.0, 9, 0)):
        rim = top - 56.092 - float(level(e, n))
        w.cooling(e, n, L, W, rim - 2.6, k, fan, rim, (gap, gap), hd)
    for e, n, r, h in ((-9486, -10668, 4, 9), (-9486, -10680, 4, 9), (-9486, -10694, 4, 9), (-9472, -10678, 3, 7)):
        w.tank(e, n, r, h, "cone", rise=0.6, color=(176, 178, 174), stair=False, girder=False, base=g)
    w.rack([(-9470, -10704), (-9412, -10704), (-9412, -10660)], 3.2, (5.5,), trays=0, lamps=26)
    # Air separation: two cold boxes as tall as a church tower, and vacuum tanks for liquid oxygen, nitrogen and argon.
    a = float(level(-9300, -10470))
    for e, n, s, h, col in ((-9305, -10450, 5.6, 60, WHITE), (-9290, -10516, 5.0, 55, WHITE), (-9352, -10517, 4.4, 47, (206, 206, 200))):
        boxes(w.b, w.p(e, n, a + h / 2), (s, h, s), color=col)
        boxes(w.f, w.p(e, n, a + h / 2 - 0.4), (s - 0.6, h - 0.8, s - 0.6), color=col)
        w.block(shapely.box(e - s / 2, n - s / 2, e + s / 2, n + s / 2), a + h)
        y = np.arange(6, h, 6.0)
        boxes(w.b, w.p(e, n, a + y), (s + 0.14, 0.22, s + 0.14), color=tuple(v * 0.9 for v in col))
        w.stairs(e + s / 2 + 1.6, n, (0, 1), a, a + h - 1, w=0.9, run=3.4, b=w.b)
        boxes(w.b, w.p(e - s / 2 - 1.4, n, a + h * 0.3), (2.6, h * 0.6, 3.2), color=(188, 190, 186))
        for k in (-1, 1):
            w.lamp(e + k * s / 2, n + s / 2, a + h + 0.6, "led", 500)
    for e, n, r, h in ((-9333, -10446, 9.4, 24), (-9333, -10522, 6.6, 19), (-9333, -10544, 6.6, 18)):
        w.tank(e, n, r, h, "cone", rise=2.6, color=WHITE, girder=False, base=a)
    w.drums(np.arange(-9368, -9350, 4.2), np.full(5, -10470.0), 15, 1.5, 0, 2.4, color=WHITE)
    w.rack([(-9340, -10484), (-9240, -10484)], 3.4, (5.5, 7.5), trays=1, lamps=20)
    w.rack([(-9305, -10446), (-9305, -10530)], 3.0, (5.5,), trays=0, lamps=26)
    for e0, n0, e1, n1, h in ((-9262, -10540, -9236, -10518, 9), (-9284, -10543, -9270, -10526, 7), (-9374, -10505, -9360, -10486, 6), (-9270, -10462, -9246, -10440, 7)):
        w.hall([(e0, n0), (e1, n0), (e1, n1), (e0, n1)], h, wall=(204, 206, 202), roof=(196, 196, 190), floor=a)
    # Bundles of bars in the yard: rusty for concrete, bluish where they are fresh.
    r = np.random.default_rng(2008)
    M, S, K = [], [], []
    def lay(e0, e1, rows, long, col, share=0.8, across=False):
        for n in rows:
            e = e0
            while e < e1 - long:
                if r.random() < share:
                    k = int(r.integers(1, 4))
                    M.append((e + long / 2, n + r.uniform(-0.6, 0.6), 0.45 * k)), S.append((long * 0.96, 0.9 * k, r.uniform(1.6, 3.0)))
                    K.append(np.array(col) * r.uniform(0.75, 1.12))
                e += long + r.uniform(0.6, 2.5)
    rust = (104, 74, 58)
    lay(-9395, -9110, (-10758, -10763, -10778, -10783, -10796, -10817, -10822, -10829, -10848, -10853, -10870, -10874), 12.4, rust)
    lay(-8998, -8855, (-10745, -10762, -10782, -10788, -10806, -10812, -10832, -10838, -10858, -10864, -10885, -10891, -10911, -10932), 12.4, rust)
    lay(-9246, -9128, np.arange(-10352, -10236, 12), 12.4, (92, 100, 110), 0.7)
    lay(-9556, -9514, np.arange(-10352, -10232, 8), 12.4, (88, 102, 120), 0.8)
    lay(-9546, -9400, np.arange(-10178, -10090, 20), 12.4, (92, 100, 110), 0.75)
    M, S, K = np.array(M), np.array(S), np.array(K)
    M[:, 2] += level(M[:, 0], M[:, 1])
    boxes(w.b, P(w, M), S, color=np.clip(K, 0, 255), mat=PAINT)
    # Scrap and slag.
    for i, (e, n, rx, ry, h) in enumerate(((-9716, -10402, 24, 20, 7), (-9738, -10470, 22, 18, 8), (-9712, -10462, 20, 26, 7), (-9742, -10530, 30, 16, 6), (-9716, -10556, 24, 20, 7.5), (-9770, -10500, 14, 46, 7),
                                           (-9750, -10590, 28, 16, 6), (-9712, -10598, 18, 14, 5), (-9772, -10422, 13, 26, 6))):
        heap(w, e, n, rx, ry, h, color=(96, 70, 54) if i % 3 else (118, 104, 96), seed=i)
    heap(w, -9695, -10165, 56, 24, 9, 0.2, color=(158, 162, 162), seed=21)
    heap(w, -9752, -10262, 22, 18, 7, 0.4, color=(150, 156, 158), seed=22)
    heap(w, -9640, -10508, 15, 12, 5, color=(196, 196, 190), seed=23)
    for e, n, h in ((-9732, -10432, 2.2), (-9752, -10548, 0.9), (-9700, -10520, 4.1)):  # scrap handlers with a bent arm
        d, o = way(h)
        y = float(level(e, n))
        boxes(w.b, w.p(e, n, y + 0.6), (3.2, 1.2, 4.6), heading=h, color=(48, 46, 44))
        boxes(w.b, w.p(e, n, y + 2.6), (2.8, 2.2, 4.4), heading=h, color=(168, 128, 58))
        q0, q1, q2 = np.array([e, n]) + d * 1.6, np.array([e, n]) + d * 8, np.array([e, n]) + d * 13
        bars(w.b, w.p(*np.array([q0, q1]).T, np.array([y + 3, y + 11])), w.p(*np.array([q1, q2]).T, np.array([y + 11, y + 5.5])), 0.6, 0.8, color=(168, 128, 58))
        shell(w.b, w.p(*q2, 0), [(0.2, y + 5.5), (1.3, y + 4), (0.3, y + 3)], 6, color=(60, 56, 52), mat=PAINT, smooth=False)
    truss(w, (-9608, -10611, g + 11), (-9552, -10611, g + 23), 3, 2.6, color=(120, 124, 126))
    # What the city's data has here as houses: bins, a strip of the melt shop's roof, the towers of the gas plant.
    w.plans += [[(-9745, -10762), (-9690, -10762), (-9690, -10815), (-9745, -10815)], [(-9612, -10560), (-9549, -10560), (-9549, -10762), (-9612, -10762)], [(-9385, -10398), (-9225, -10398), (-9225, -10556), (-9385, -10556)],
                [(-9295, -10798), (-9266, -10798), (-9266, -10814), (-9295, -10814)]]
    w.place("nucor", "Nucor Steel Memphis", "Scrap from the whole region is melted here with electricity and rolled into bars since 2008: about 890,000 tons a year from one furnace, day and night.",
            "Outlines from the aerial picture of June 2025 and the 2017 laser survey; year and capacity from the Global Energy Monitor's steel plant list. Pipes and bins reconstructed.",
            [(-9750, -10760), (-9500, -10800), (-9040, -10790), (-9040, -10585), (-9440, -10400), (-9550, -10400), (-9750, -10640)], g + 46)
    w.place("air-separation", "Air separation plant", "Two white towers, the taller one 60 metres high, cool air until it turns liquid and split it: the oxygen goes next door into the furnace.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey, operator from OpenStreetMap (Praxair, now part of Linde).", [(-9378, -10555), (-9225, -10555), (-9225, -10395), (-9378, -10395)], a + 62)
    return w


def build():
    return [mill()]
