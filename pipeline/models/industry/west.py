"""The Arkansas bank: four grain elevators, the harbour sheds and the tank farm of West Memphis, the towers one sees across the river.

Outlines from the 1.2 m aerial picture of June 2025 (USDA NAIP), heights from the 2017 laser survey, the users of the docks and
the rates of their spouts from the port series of the Corps of Engineers. Machinery between the bins is reconstructed.
"""
import numpy as np
import shapely

from island import farm, jetty, pipeway, platform
from kit import CONC, GALV, STEEL, Works, boxes, level
from quay import bins, bridge, cell, chutes, crane, dolphins, float_, heap, lattice, leg, spout, way

SILVER_BIN, SKIN = (170, 176, 178), (164, 170, 172)
BED = -5.0  # where the trestles of the landings stand on the river bed


def catwalk(w, line, wide=1.8, tall=1.7):
    """Open belt bridge from roof to roof: (east, north, height in the scene) points."""
    for a, c in zip(line, line[1:]):
        bridge(w, a, c, wide, tall, bents=400, lamps=30, color=GALV, first=2)


def loader(w, e, n, heading, top, foot=BED, wide=5.0, reach=9.0, drop=8.0):
    """Tower on piles at the end of a belt, its house and the spout that hangs over the barge."""
    lattice(w, e, n, wide, wide, foot, top - 4.5, heading, step=5.5, color=STEEL)
    boxes(w.b, w.p(e, n, top - 2.4), (wide + 1.4, 4.4, wide + 2.2), heading=heading, color=SKIN, mat=12)
    d, o = way(heading)
    m = np.array([e, n]) + o * reach
    y = top - 2.6 - 0.72 * reach
    chutes(w, (*(np.array([e, n]) + o * 2), top - 3.4), [(*m, y)], r=0.5)
    spout(w, *m, y, drop)
    w.lamp(*m, y + 2.5, "led", 1100)
    w.lamp(e, n, top + 0.7, "led", 500)


def upper():
    """The elevator at river mile 728 and the tank farm behind the levee."""
    w = Works("industry.west-north", -10780, -2600, mid=None, fine=600)
    g = float(level(-10810, -3295))
    A, B, C = (-10791, -3256), (-10802.6, -3279.5), (-10828.4, -3342.6)
    bins(w, [(*q, 12) for q in (A, B, C)], 18.4, 6.2, color=SILVER_BIN, base=g)
    # Square steel bins in one block, the scalper and the scales stand on their roof.
    boxes(w.b, w.p(-10821, -3322, g + 18), (24, 38, 18), heading=1.86, color=(158, 166, 172), mat=12)
    w.block(shapely.Polygon(w.rect(-10821, -3322, 24, 18, 1.86)), g + 37)
    lattice(w, -10809, -3304, 9, 13, g, g + 50, 0.3, step=6.2, color=GALV, leg=0.34)
    boxes(w.b, w.p(-10809, -3304, g + 54), (8, 7.6, 11), heading=0.3, color=SKIN, mat=12)
    leg(w, -10802, -3299, 52, 0.3, 4.4, base=g)
    leg(w, -10815, -3308, 58, 0.3, 4.4, base=g)
    y = g + 31.0
    catwalk(w, [(*A, y), (*B, y), (-10808, -3300, y)])
    catwalk(w, [(-10812, -3309, y + 7), (-10822, -3324, y + 7)])
    catwalk(w, [(-10824, -3329, y), (*C, y)])
    top = g + 47
    chutes(w, (-10802, -3299, top), [(*B, y + 1), (-10811, -3303, g + 40), (*A, y + 1)])
    chutes(w, (-10815, -3308, top + 4), [(-10820, -3320, g + 40), (*C, y + 1)])
    shed = 1.86  # the dump pits lie across the slope of the bank
    w.hall(w.rect(-10843, -3301, 27, 17, shed), 9.4, wall=(150, 164, 176), roof=(168, 178, 184), pitch=2.2, doors=1)
    w.hall([(-10873, -3253), (-10851, -3251), (-10849, -3269), (-10871, -3271)], 4.6, wall=(202, 202, 196), roof=(208, 208, 202), pitch=0.8, doors=2)
    w.hall(w.rect(-10866, -3290, 10, 8, 0.2), 5.4, wall=(198, 196, 188), roof=(206, 206, 200), pitch=0.6)
    w.hall([(-10917, -3172), (-10895, -3172), (-10895, -3188), (-10917, -3188)], 5.2, wall=(178, 168, 150), roof=(92, 94, 96), pitch=1.8)
    bridge(w, (-10808, -3311, g + 11), (-10720, -3348.5, 35.5), 2.6, 2.4, skin=(178, 184, 184), bents=24, feet=None, lamps=30)
    loader(w, -10718, -3349.5, 0.3, 40.7)
    m, d, o, h, y = float_(w, (-10712, -3345), (-10693, -3295), 8, color=(142, 138, 130), lamps=2)
    crane(w, *(m + d * 14), y, h + 1.2, boom=16, angle=52, size=0.55)
    float_(w, (-10727, -3380), (-10718, -3353), 10, color=(150, 146, 138), house=(-4, 9, 6, 3.2, (206, 202, 192)), lamps=2)
    dolphins(w, np.array([-10656, -10678, -10694, -10705, -10718, -10728, -10734, -10738, -10749, -10760, -10769]), np.array([-3212, -3264, -3290, -3298, -3330, -3362, -3373, -3407, -3431, -3458, -3483]), 17.9, r=0.5)
    w.place("west-elevator-upper", "Grain elevator at river mile 728", "Trucks from the Arkansas Delta tip soybeans and corn here, a belt carries them out over the bank, and barges take them to New Orleans.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey, the user from the Corps of Engineers' port series: Cargill. Machinery reconstructed.",
            [(-10870, -3245), (-10780, -3240), (-10800, -3360), (-10860, -3330)], g + 60)
    # The tank farm behind the levee, joined with the refinery by a pipe under the river.
    seven = {(-11017.3, -1878.3): 4.4, (-10784.9, -1933.8): 5.0, (-10726.1, -1694.9): 4.0, (-10707.4, -1829.2): 4.6, (-10629.7, -1885.6): 5.2, (-10575.0, -1810.1): 8.6}
    farm(w, (-11100, -2150, -10500, -1650), guess=13.2, skip=list(seven))
    for (e, n), f in seven.items():
        rusty = e == -10629.7
        w.tank(e, n, 19.2 if e < -11000 else 17.4, 13.2, "open", float_=f, color=(206, 204, 194), top_color=(120, 104, 90) if rusty else (196, 194, 186))
    w.rack([(-10900, -1716), (-10822, -1782), (-10700, -1866)], 3.4, (2.6, 4.6), lamps=26, trays=1)
    pipeway(w, [(-10960, -1826), (-10874, -1764)], 4)
    pipeway(w, [(-10784, -1914), (-10770, -1818)], 4)
    pipeway(w, [(-10640, -1772), (-10700, -1860), (-10712, -1974)], 4)
    pipeway(w, [(-10842, -1990), (-10800, -1950), (-10700, -1868)], 3)
    y = float(level(-10862, -1684))
    for e, n in ((-10872, -1674), (-10850, -1692)):
        boxes(w.b, w.p(e, n, y + 6.0), (30, 0.6, 11), heading=0.7, color=(206, 208, 204))
        q, r = way(0.7 + np.pi / 2)
        A = np.array([np.array([e, n]) + q * a * 13 + r * b * 4.4 for a in (-1, -0.33, 0.33, 1) for b in (-1, 1)])
        boxes(w.b, w.p(*A.T, y + 2.9), (0.3, 5.8, 0.3), color=STEEL)
        for a in (-0.66, 0, 0.66):
            w.lamp(*(np.array([e, n]) + q * a * 13), y + 5.4, "led", 900)
    w.hall([(-10900, -1690), (-10886, -1680), (-10874, -1697), (-10888, -1707)], 5, wall=(196, 192, 180), roof=(206, 206, 200), pitch=0.8)
    w.place("west-memphis-tanks", "Tank farm on the Arkansas side", "Eighteen tanks belong to the refinery four miles down the opposite bank and are joined with it by pipe.",
            "Tanks from OpenStreetMap, heights from the 2017 laser survey, name of the operator from OpenStreetMap. The pipe is stated by the operator; its course is not shown.",
            [(-11045, -1880), (-10726, -1665), (-10545, -1805), (-10765, -2095)], y + 14)
    # Its landing: two barges that never leave, held by four hinged trusses because the river moves up and down by 17 metres.
    for a, c in (((-10254, -2621), (-10213, -2580)), ((-10212, -2579), (-10171, -2538))):
        float_(w, a, c, 9, color=(158, 160, 154), house=(4, 7, 5, 3, (214, 212, 204)), lamps=2)
    for a, c in (((-10278, -2597), (-10256, -2616)), ((-10252, -2563), (-10227, -2592)), ((-10226, -2536), (-10204, -2562)), ((-10191, -2523), (-10176, -2538))):
        bridge(w, (*a, float(level(*a)) + 1.4), (*c, 6.2), 2.2, 2.0, bents=400, first=2, lamps=26, color=(176, 180, 178))
    crane(w, -10236, -2602, 5.0, 2.3, boom=9, angle=50, size=0.4)
    # The lubricant plant's pier and its four tanks behind the railway.
    for e, n in ((-10182, -1345), (-10158, -1317), (-10134, -1288), (-10111, -1260)):
        w.tank(e, n, 15.6, 14.6, "cone", rise=1.2, color=(206, 204, 196))
    jetty(w, (-9826, -2147), (-9798, -2174), wide=2.0, y1=15.0, pipes=2, feet=BED)
    platform(w, -9796, -2175, 9, 7, 0.75, 15.0, color=(150, 146, 136))
    dolphins(w, np.array([-9770, -9778, -9812, -9824]), np.array([-2146, -2158, -2186, -2197]), 13.0, r=0.4)
    return w


def interstate():
    """The elevator close below the western end of the old bridges."""
    w = Works("industry.west-bridge", -8090, -1030, mid=None, fine=600)
    g = 13.4
    bins(w, [(-8134, -1022, 16)], 25.4, 8.4, color=SILVER_BIN, base=g)
    bins(w, [(-8106, -1016, 7)], 19.5, 3.4, color=SILVER_BIN, base=g)
    bins(w, [(-8075, -1011, 6.6)], 27.5, 3.4, color=(158, 166, 172), base=g)
    bins(w, [(-8049, -1005, 8)], 24.6, 4.6, color=SILVER_BIN, base=g)
    leg(w, -8090, -1013, 46.4, 0.24, 5.0, base=g)
    leg(w, -8063, -1003, 48.0, 0.24, 5.0, base=g)
    boxes(w.b, w.p(-8090, -1013, g + 38), (7, 4, 7), heading=0.24, color=SKIN, mat=12)
    catwalk(w, [(-8134, -1022, g + 36), (-8092, -1013.5, g + 37)])
    chutes(w, (-8090, -1013, g + 43), [(-8106, -1016, g + 23.5), (-8075, -1011, g + 32), (-8064, -1004, g + 30)])
    chutes(w, (-8063, -1003, g + 44), [(-8049, -1005, g + 30), (-8075, -1011, g + 32), (-8058, -1013, g + 18)])
    w.hall([(-8104, -967), (-8093, -968), (-8091, -997), (-8102, -996)], 9.6, wall=(140, 156, 170), roof=(150, 164, 176), pitch=1.2, floor=g + 1)
    w.hall([(-8278, -1024), (-8255, -1022), (-8254, -1037), (-8277, -1039)], 6.4, wall=(188, 184, 174), roof=(98, 100, 102), pitch=1.6)
    w.hall([(-8114, -1036), (-8096, -1034), (-8095, -1044), (-8113, -1046)], 3.4, wall=(206, 206, 200), roof=(176, 180, 182), pitch=0.6, floor=g)
    w.hall([(-8128, -987), (-8106, -985), (-8106, -989), (-8128, -991)], 3.0, wall=(196, 196, 190), roof=(204, 204, 198), floor=g)
    bridge(w, (-8087, -1018, g + 14), (-8062, -1110, 28.5), 2.6, 2.4, skin=(182, 188, 188), bents=26, lamps=30)
    loader(w, -8060.5, -1114, 1.3, 34.5)
    platform(w, -8060, -1109, 20, 9, 1.31, 12.4, color=(150, 146, 136))
    dolphins(w, np.array([-8118, -8089, -8034, -8007, -7981]), np.array([-1129, -1121, -1100, -1092, -1083]), 15.8, r=0.5)
    w.place("west-elevator-bridge", "Grain elevator by the interstate", "The first of West Memphis's four river elevators. In October the bins fill faster than barges can empty them.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey, the user from the Corps of Engineers' port series: Consolidated Grain and Barge. Machinery reconstructed.",
            [(-8150, -1040), (-8145, -1000), (-8060, -990), (-8040, -1000), (-8050, -1020), (-8100, -1030)], g + 49)
    return w


def lower():
    """The harbour of West Memphis with the rice elevator, and the long belt over the levee farthest down."""
    w = Works("industry.west-south", -11500, -4850, mid=None, fine=600)
    g = 12.5
    w.hall([(-11166.7, -4574.7), (-11076.7, -4606.7), (-11085, -4637), (-11174.7, -4605)], 11.6, wall=(204, 198, 178), roof=(212, 206, 186), pitch=4.2, doors=3, floor=g)
    w.hall([(-11164, -4610), (-11073, -4642), (-11085, -4677), (-11171, -4647)], 5.4, wall=(168, 172, 172), roof=(166, 170, 172), pitch=2.0, doors=3, floor=g)
    platform(w, -11037, -4631, 82, 12, 1.93, 15.2, color=CONC)
    platform(w, -10998, -4646, 38, 15, 0.22, 16.0, color=CONC)
    bridge(w, (-11078, -4630, g + 5), (-11008, -4656, 21.5), 2.4, 2.4, skin=(206, 208, 204), bents=22, lamps=26)
    crane(w, -11002, -4640, 16.0, 1.2, boom=30, angle=58, crawler=True, color=(176, 118, 58))
    for e, n in ((-10997, -4597), (-10984, -4610), (-10991, -4683)):
        cell(w, e, n, 3.4, 14.6)
    for q in ((-11012, -4632), (-10996, -4662)):
        w.lamp(*q, 25, "led", 1400)
        boxes(w.b, w.p(*q, 20.5), (0.3, 9, 0.3), color=GALV)
    heap(w, -11092, -4585, 9, 7, 3.4, color=(176, 172, 160), seed=61)
    # Rice and beans: one wide bin and four slim ones round their towers.
    bins(w, [(-11195, -4705, 19)], 16.4, 9.6, color=(184, 188, 188), base=g)
    bins(w, [(-11168, n, 3.95) for n in (-4674, -4682, -4690, -4698)], 21.5, 2.6, color=(176, 182, 184), base=11.5)
    leg(w, -11176, -4699, 31, 0.0, 3.8, base=11.5)
    catwalk(w, [(-11195, -4705, g + 28), (-11176, -4701, g + 27)])
    catwalk(w, [(-11168, -4702, g + 25.6), (-11168, -4671, g + 25.6)])
    w.hall(w.rect(-11166, -4725, 17, 11, 0.96), 6.0, wall=(188, 192, 192), roof=(200, 204, 204), pitch=1.0, doors=1, floor=11.5)
    w.hall(w.rect(-11214, -4686, 16, 7, 0.9), 3.4, wall=(196, 196, 190), roof=(206, 206, 200), floor=g)
    bridge(w, (-11156, -4727, 15.5), (-11112, -4778, 18.6), 2.6, 2.4, skin=(150, 164, 174), bents=20, lamps=26)
    loader(w, -11111, -4779, 0.72, 20.9, wide=4.2, reach=5.0, drop=6.0)
    dolphins(w, np.array([-11057, -11098, -11155, -11185]), np.array([-4722, -4752, -4795, -4817]), 11.6, r=0.5)
    # The belt that crosses the levee, 850 metres from the bins to the barge, high enough for floods and trucks.
    f = 8.1
    bins(w, [(-12096, -5054, 14.5)], 27.0, 7.2, color=SILVER_BIN, base=f)
    bins(w, [(-12110, -5010, 7.4)], 47.0, 4.4, color=(160, 168, 172), base=f)
    bins(w, [(-12089, -5010, 7.4)], 42.0, 4.0, color=(160, 168, 172), base=f)
    lattice(w, -12097, -5021, 10, 8, f, f + 54, 0.0, step=6, color=GALV, leg=0.34)
    leg(w, -12100, -5006, 59, 0.0, 5.0, base=f)
    leg(w, -12094, -5023, 60, 0.0, 5.0, base=f)
    boxes(w.b, w.p(-12099, -5005, f + 51), (7, 5, 7), color=SKIN, mat=12)
    boxes(w.b, w.p(-12098, -5021, f + 55), (7, 5, 7), color=SKIN, mat=12)
    catwalk(w, [(-12095, -5025, f + 40.5), (-12096, -5055, f + 40), (-12097, -5070, f + 36)])
    catwalk(w, [(-12110, -5010, f + 53), (-12100, -5007, f + 53)])
    chutes(w, (-12094, -5023, f + 55), [(-12089, -5011, f + 47), (-12096, -5044, f + 41)])
    chutes(w, (-12100, -5006, f + 56), [(-12110, -5010, f + 52), (-12089, -5010, f + 47)])
    w.hall([(-12074, -5015), (-12055, -5016), (-12055, -5043), (-12074, -5043)], 12.6, wall=(150, 166, 172), roof=(158, 172, 178), pitch=1.6, doors=2, floor=f)
    w.hall([(-12124, -5022), (-12091, -5026), (-12092, -5038), (-12126, -5034)], 6.4, wall=(196, 184, 160), roof=(190, 176, 148), pitch=0.8, floor=f)
    w.hall([(-12100, -5106), (-12091, -5106), (-12091, -5124), (-12100, -5124)], 3.6, wall=(206, 206, 200), roof=(210, 210, 204), pitch=0.6)
    line = [(-12055, -5036.5, 21.5), (-11948, -5054.5, 22.6), (-11650, -5104, 26.4), (-11330, -5157.6, 27.0), (-11242, -5172.4, 37.0)]
    for a, c in zip(line, line[1:]):
        bridge(w, a, c, 2.8, 2.6, skin=(158, 168, 176), bents=34, lamps=42)
    loader(w, -11239, -5173, 0.33, 41.6)
    dolphins(w, np.array([-11205, -11217, -11228, -11253, -11267, -11280]), np.array([-5093, -5117, -5143, -5205, -5230, -5255]), 17.1, r=0.5)
    w.place("west-harbor", "Port of West Memphis", "Steel, stone and sacks change here between barge and truck. The ridge of the older shed is 16 metres high so that a crane can run under it.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey, equipment from the Corps of Engineers' port series.",
            [(-11175, -4572), (-10985, -4630), (-10985, -4665), (-11085, -4680), (-11172, -4650)], 30)
    w.place("rice-elevator", "Rice elevator", "Five steel bins hold 628,000 bushels of rice and grain from the fields of eastern Arkansas; the spout over the river runs at 12,000 bushels an hour.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey, figures from the Corps of Engineers' port series, where it is Riceland Foods' export terminal.",
            [(-11216, -4690), (-11200, -4725), (-11155, -4730), (-11160, -4665)], g + 31)
    w.place("dreyfus-belt", "The belt over the levee", "Soybeans ride 850 metres from the bins behind the levee to the barges, above fields, flood and trucks.",
            "Belt from OpenStreetMap, bins from the aerial picture of June 2025, heights from the 2017 laser survey, the user from the Corps of Engineers' port series: Louis Dreyfus. Machinery reconstructed.",
            [(-12125, -5000), (-12085, -5000), (-12050, -5030), (-11235, -5168), (-11235, -5178), (-12050, -5042), (-12080, -5070), (-12110, -5065)], f + 62)
    return w


def build():
    return [upper(), interstate(), lower()]
