"""North of the Pyramid along the old Wolf River: the tissue mill, the treatment plant with its neighbours, and what is left of the
grain landing, and south of downtown the tall old mill building at Florida Street.

Outlines from the 0.3 m aerial picture of 10 June 2025 (USDA NAIP), heights from the 2017 laser survey. What walls are made of
cannot be seen from above and is assumed.
"""
import numpy as np
import shapely

from kit import CORRUGATED, DARK, GALV, OLD_ALU, PAINT, SHEET, WHITE, Works, bars, boxes, level, quads, shell, tubes
from quay import heap, lattice, truss, way
from works import stiles

BRICK = 9
TAR, GREY, PALE = (142, 96, 72), (166, 168, 170), (212, 214, 210)  # roofs: gravel in tar, bitumen, new membrane


def paper():
    """The tissue mill: sheds of six decades grown together, and the tall hall of the machine that started in 2013."""
    w = Works("industry.paper", 1770, 4480, mid=None, fine=600)
    g = float(level(1700, 4450))
    old, sheet = (148, 118, 96), (190, 188, 178)
    k = {"floor": g}
    w.hall([(1580, 4302), (1692, 4302), (1692, 4291), (1852, 4285), (1852, 4236), (1838, 4205), (1815, 4172), (1790, 4150), (1765, 4141), (1580, 4148)], 5.8, wall=sheet, roof=GREY, **k)
    w.hall([(1541, 4299), (1583, 4299), (1581, 4148), (1517, 4152), (1521, 4240), (1541, 4240)], 7.4, wall=old, roof=TAR, mat=BRICK, **k)
    w.hall([(1573, 4299), (1628, 4299), (1628, 4363), (1692, 4363), (1692, 4378), (1720, 4378), (1720, 4425), (1574, 4426)], 6.6, wall=old, roof=TAR, mat=BRICK, **k)
    w.hall([(1628, 4300), (1692, 4300), (1692, 4363), (1628, 4363)], 6.3, wall=old, roof=GREY, mat=BRICK, **k)
    w.hall([(1576, 4424), (1722, 4424), (1722, 4480), (1577, 4482)], 7.2, wall=sheet, roof=(160, 164, 166), **k)
    w.hall([(1720, 4380), (1744, 4380), (1744, 4477), (1721, 4477)], 13.2, wall=sheet, roof=(66, 68, 72), **k)
    w.hall([(1744, 4385), (1822, 4385), (1822, 4496), (1744, 4496)], 11.4, wall=sheet, roof=(172, 170, 164), **k)
    for e0, n0, e1, n1, h in ((1766, 4442, 1801, 4462, 17.4), (1768, 4411, 1793, 4430, 19.2), (1822, 4412, 1833, 4448, 9.6)):
        w.hall([(e0, n0), (e1, n0), (e1, n1), (e0, n1)], h, wall=SHEET, roof=(176, 174, 168), **k)
    # Four parallel halls with raised roofs between flat ones.
    w.hall([(1590, 4482), (1822, 4482), (1823, 4567), (1657, 4570), (1592, 4581)], 8.6, wall=old, roof=(196, 198, 196), mat=BRICK, **k)
    for e0, n0, e1, n1, h in ((1612, 4486, 1820, 4500, 10.2), (1612, 4514, 1812, 4535, 11.2), (1606, 4551, 1822, 4566, 10.4)):
        w.hall([(e0, n0), (e1, n0), (e1, n1), (e0, n1)], h, wall=(176, 178, 176), roof=(204, 206, 202), pitch=0.9, lamps=False, **k)
    w.hall([(1657, 4570), (1855, 4566), (1854, 4629), (1712, 4632), (1690, 4620), (1656, 4606)], 9.2, wall=sheet, roof=TAR, **k)
    w.hall([(1705, 4632), (1854, 4629), (1932, 4627), (1932, 4725), (1763, 4728)], 10.2, wall=sheet, roof=(168, 172, 176), **k)
    w.hall([(1763, 4727), (1790, 4727), (1790, 4680), (1735, 4680)], 10.35, wall=sheet, roof=TAR, lamps=False, **k)
    w.hall([(1592, 4581), (1657, 4571), (1657, 4606), (1630, 4596)], 6.4, wall=old, roof=(150, 118, 98), mat=BRICK, **k)
    w.hall([(1731, 4287), (1771, 4287), (1771, 4385), (1731, 4385)], 5.0, wall=old, roof=(150, 148, 142), mat=BRICK, **k)
    w.hall([(1771, 4290), (1830, 4288), (1830, 4350), (1771, 4351)], 7.2, wall=old, roof=TAR, mat=BRICK, **k)
    w.hall([(1830, 4300), (1847, 4300), (1847, 4349), (1830, 4349)], 12.6, wall=PALE, roof=PALE, **k)
    # Boiler house with the stacks one sees from the Pyramid.
    w.hall([(1695, 4307), (1728, 4307), (1728, 4377), (1695, 4377)], 12.2, wall=sheet, roof=(170, 158, 136), **k)
    w.frame(1700, 4330, 1726, 4362, (16, 21), fill=0.8, ground=g)
    for e, n, r, h in ((1715, 4345, 1.3, 40), (1721, 4362, 1.0, 28), (1730, 4315, 0.9, 27), (1784, 4352, 1.0, 27)):
        w.stack(e, n, r, h, base=g, color=OLD_ALU, decks=(0.75,), tint="led")
    # The new hall. Vapour from the drying cylinders leaves by a row of hoods in its roof.
    w.hall([(1845, 4725), (1952, 4724), (1952, 4849), (1845, 4850)], 13.4, wall=PALE, roof=PALE, **k)
    w.hall([(1952, 4724), (1994, 4723), (1994, 4744), (2007, 4744), (2007, 4808), (1994, 4808), (1994, 4824), (1952, 4825)], 27.0, wall=PALE, roof=PALE, **k)
    w.hall([(1953, 4825), (1994, 4824), (1994, 4838), (1953, 4839)], 15.6, wall=PALE, roof=PALE, **k)
    w.hall([(1994, 4808), (2003, 4808), (2003, 4846), (1994, 4846)], 9.0, wall=SHEET, roof=PALE, **k)
    for n in (4740, 4756, 4771.5, 4787):
        shell(w.b, w.p(1982, n, 0), [(1.9, g + 27), (1.9, g + 28.2), (1.25, g + 29), (1.25, g + 30.4), (1.0, g + 30.4), (1.0, g + 28)], 14, color=GALV, mat=PAINT)
    w.b.tube(w.p(np.array([1992, 1992, 1980, 1980]), np.array([4823, 4808, 4797, 4735]), np.full(4, g + 28.4)), 0.8, sides=8, color=(122, 100, 84), mat=PAINT)
    q = np.array([(2011, n) for n in np.arange(4748, 4806, 8.0)])  # silencers and fans along its river side
    boxes(w.b, w.p(*q.T, g + 3), (5, 6, 4.4), color=GALV)
    w.rack([(2008, 4742), (1994, 4700), (1920, 4700), (1920, 4560), (1919, 4470), (1846, 4462), (1838, 4390)], 2.6, (5.4,), lamps=28, trays=1)
    for e, n, r, h in ((1902, 4386, 6.2, 13), (1902, 4372, 6.2, 9), (2004, 4716, 3.4, 9), (2006, 4732, 3.0, 11)):
        w.tank(e, n, r, h, "cone", rise=0.8, color=WHITE, base=g, girder=False)
    w.tank(1896, 4354, 10.0, 6, "flat", color=(74, 76, 78), base=g, girder=False)
    w.hall([(1862, 4371), (1886, 4371), (1886, 4383), (1862, 4383)], 5, wall=PALE, roof=PALE, **k)
    w.hall([(1858, 4433), (1896, 4433), (1896, 4447), (1858, 4447)], 6, wall=SHEET, roof=(60, 62, 66), **k)
    w.hall([(1900, 4410), (1921, 4418), (1917, 4430), (1896, 4421)], 6.5, wall=PALE, roof=PALE, **k)
    for e, n in ((1555, 4240), (1500, 4400), (1520, 4520), (1880, 4640), (1980, 4640), (1905, 4550), (1870, 4480)):
        w.lamp(e, n, g + 11, "led", 1400)
        tubes(w.b, w.p(e, n, g - 0.3), w.p(e, n, g + 11), 0.11, sides=6, color=GALV, mat=PAINT)
    w.place("paper-mill", "Tissue mill at Mahannah Avenue", "Toilet paper and napkins have been made here for more than sixty years. In the 27-metre hall at its north end a machine from 2013 dries the paper with hot air blown through it.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey, history from the owner, Kruger Products, and the State of Tennessee (2011, 2013). Walls and pipes reconstructed.",
            [(1517, 4148), (1765, 4138), (1855, 4240), (1855, 4560), (2008, 4720), (2008, 4850), (1845, 4850), (1700, 4635), (1590, 4585), (1573, 4300), (1540, 4300)], g + 40)
    return w


def landing():
    """Wolf River Harbor above the bridge: a stripped river boat aground and the last piece of a grain elevator's belt."""
    w = Works("industry.landing", 1290, 3890, mid=None, fine=450)
    rim = np.array([(1249, 3966), (1250.5, 3972), (1256, 3977), (1263, 3976), (1270, 3970), (1278, 3962.5), (1287, 3960), (1299, 3952.5), (1311, 3944.5), (1317, 3937), (1318, 3931), (1306, 3918),
                    (1297, 3925), (1290, 3932), (1282, 3937.5), (1270, 3946), (1257, 3955), (1250.5, 3961)], float)
    y = 5.6  # the deck; the boat sits on the bank with its bow over the water
    k = len(rim)
    mid = rim.mean(0)
    low = mid + (rim - mid) * 0.93
    for a, c, y0, y1, col in ((low, rim, 1.2, y, (96, 76, 66)), (rim, rim, y, y + 0.9, (150, 144, 136))):
        q = np.stack([w.p(*a.T, y0), w.p(*np.roll(a, -1, 0).T, y0), w.p(*np.roll(c, -1, 0).T, y1), w.p(*c.T, y1)], 1)
        quads(w.b, q, color=col, both=True)
    w.b.prism(shapely.Polygon(w.here([tuple(q) for q in rim])), y - 0.05, y, color=(98, 72, 62), mat=0)
    r = np.random.default_rng(1957)
    d, o = way(np.arctan2(1318 - 1249, 3925 - 3968))
    # Frames where the deck is torn open, and heaps of what came down with the upper works.
    s = np.arange(-30, 28, 3.4)
    a, c = (np.array([mid + d * t + o * side * r.uniform(5, 9.5) for t in s]) for side in (-1, 1))
    bars(w.b, w.p(*a.T, y + 0.12), w.p(*c.T, y + 0.12), 0.3, 0.24, color=(120, 92, 78))
    for t, side, size, h in ((-26, 3, 6, 1.7), (-17, 5, 5, 1.3), (-8, 7, 5, 1.5), (4, -7, 4, 1.0), (16, 6, 6, 1.1), (24, -3, 5, 1.2)):
        m = mid + d * t + o * side
        n = 9
        e_, n_ = (m[i] + r.uniform(-size / 2, size / 2, n) for i in (0, 1))
        boxes(w.b, w.p(e_, n_, y + r.uniform(0.2, h, n)), np.stack([r.uniform(0.5, 3.4, n), r.uniform(0.2, h, n), r.uniform(0.4, 2.2, n)], 1), heading=r.uniform(0, 3, n), color=np.array([(206, 194, 170), (120, 70, 58), (170, 168, 160)])[r.integers(0, 3, n)][0])
    house = [(1318, 3931), (1327, 3930), (1328, 3926), (1320, 3913), (1314, 3912.5), (1308, 3916.5)]
    q = np.array(w.here(house))
    w.b.prism(shapely.Polygon(q), 5.2, 9.0, color=(196, 188, 174), mat=PAINT, top=False)
    w.b.prism(shapely.Polygon(q).buffer(-0.4), 7.6, 7.7, color=(112, 72, 64), mat=0)
    boxes(w.b, w.p(1297.5, 3926.5, 5.6), (11, 2.6, 4.4), heading=0.62, color=(186, 150, 110))
    boxes(w.b, w.p(1242.5, 3978.5, 4.6), (6, 2.4, 12.4), heading=0.12, color=(206, 186, 176))
    # The belt that loaded barges when the elevator behind it still stood.
    truss(w, (1238, 3831, 12.0), (1276, 3826.5, 14.0), 2.4, 2.2, color=(140, 132, 124))
    truss(w, (1238, 3834.5, 11.4), (1271, 3834, 13.6), 1.2, 1.2, color=(140, 132, 124))
    lattice(w, 1240, 3832, 5, 5, -4, 15.5, 0.0, step=4.2, color=(128, 116, 106))
    boxes(w.b, w.p(1240, 3832, 17), (5.4, 3, 5.4), color=(158, 160, 156), mat=CORRUGATED)
    lattice(w, 1262, 3830, 3, 5, 1.0, 13, 0.0, step=4, color=(128, 116, 106), floors=False)
    heap(w, 1310, 3804, 6.5, 13, 2.6, -0.12, color=(176, 158, 124), seed=44)
    heap(w, 1319, 3778, 6, 17, 2.2, -0.2, color=(176, 158, 124), seed=45)
    w.place("stripped-boat", "A stripped river boat", "Ninety metres of hull lie aground here, cleared down to the rusty deck. Whose boat it was, we could not find out.",
            "Outline from the aerial picture of June 2025; whether it still lay there in December 2026 is not known.", [tuple(q) for q in rim[[0, 2, 6, 9]]] + [(1328, 3928), (1318, 3913), (1290, 3932), (1257, 3955)], 9)
    w.place("belt-stub", "The end of a grain belt", "Until about 2023 a grain elevator with its bins stood on this bank. Only the last piece of the belt that filled the barges is left, out in the water.",
            "Elevator in the 2017 laser survey, gone in the aerial picture of October 2023; the user, Cargill, from the Corps of Engineers' port series.", [(1234, 3826), (1277, 3822), (1277, 3838), (1234, 3838)], 19)
    return w


def florida():
    """A mill or store of nine floors, alone among low sheds, with a chimney 42 metres tall. It is seen from the bridges."""
    w = Works("industry.florida", -150, -2960, mid=None, fine=450)
    g = float(level(-150, -2965))
    frame, k = (150, 140, 128), {"mat": 11, "floor": g, "roof": TAR}
    big = (5.2, 3.75, 4.0, 2.3)
    w.hall([(-180, -2943.5), (-173, -2943.5), (-173, -2978), (-180, -2978)], 27.6, wall=frame, windows=big, **k)
    w.hall([(-132, -2943.5), (-125.5, -2943.5), (-125.5, -2978), (-132, -2978)], 27.8, wall=frame, windows=big, **k)
    w.hall([(-173, -2943.5), (-132, -2943.5), (-132, -2978), (-173, -2978)], 30.8, wall=frame, windows=big, **k)
    w.hall([(-161, -2943.2), (-144.5, -2943.2), (-144.5, -2957), (-161, -2957)], 39.4, wall=(142, 122, 106), windows=(4.2, 4.0, 1.6, 1.5), **k)
    w.hall([(-154, -2973), (-149, -2973), (-149, -2977.6), (-154, -2977.6)], 34.0, wall=(142, 122, 106), **k)
    for e, n in ((-167.5, -2944.6), (-159, -2954), (-157, -2966), (-137, -2952), (-137, -2960), (-137, -2967)):
        boxes(w.b, w.p(e, n, g + 31.6), (2.0, 1.2, 2.0), color=PALE)
    w.hall([(-182, -2978), (-124, -2978), (-124, -2986), (-182, -2985)], 5.4, wall=(186, 184, 176), roof=PALE, doors=6, floor=g)
    # Brick chimney, iron bands round it.
    at = w.p(-116.5, -2951.1, 0)
    shell(w.b, at, [(1.6, g - 0.6), (1.45, g + 12), (1.25, g + 27), (1.08, g + 40.2), (1.3, g + 40.6), (1.3, g + 41.6), (0.9, g + 41.6), (0.9, g + 39)], 16, color=(124, 74, 58), mat=BRICK, stain=0.06)
    for y in np.arange(5, 40, 5.0):
        r = 1.62 - 0.0135 * y
        shell(w.m, at, [(r + 0.03, g + y), (r + 0.03, g + y + 0.16)], 16, color=DARK, mat=PAINT)
    w.block(shapely.Point(-116.5, -2951.1).buffer(1.3), g + 41.6)
    boxes(w.f, w.p(-116.5, -2951.1, g + 20), (1.8, 41, 1.8), color=(124, 74, 58))
    w.place("florida-street", "Nine floors on Florida Street", "Concrete frames with wide windows, a tower on the roof and a brick chimney 42 metres tall. What was made here, we could not find out.",
            "Outlines from the aerial picture of June 2025, heights from the 2017 laser survey, address from the county's list. Storeys and windows after the frames visible in the picture; the material is assumed.",
            [(-180, -2943), (-114, -2943), (-114, -2986), (-182, -2986)], g + 41)
    return w


def build():
    return [paper(), stiles(), landing()]
