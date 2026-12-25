"""The great corn mill at the head of the island's port road, and the stiff-leg derrick up the bank from it.

Outlines from the aerial pictures of 10 June 2025 (USGS NAIP), heights from the 2017 laser survey. Two things the survey still
shows, a round store and a hall at the east end, are gone in the picture and are left out.
"""
import numpy as np

from island import arms, farm, jetty, pipeway, platform
from kit import CONC, DARK, GALV, GRATE, OLD_ALU, ROOF, SILVER, STEEL, WHITE, YELLOW, Works, bars, boxes, level, quads, shell, tubes
from quay import RIVER, P, block, bridge, cell, chutes, dolphins, float_, jib, lattice, leg, silos, truss, way

PALE = (190, 184, 170)


def mill():
    w = Works("industry.mill", -6790, -7000, mid=None, fine=650)
    g = float(level(-6780, -7000))
    run = np.radians(70.3)  # the mill's long axis
    d, o = way(run)
    base = np.array([-6800.0, -6945.0])
    at = lambda a, s: base + d * a + o * s
    blk = lambda a, s, L, W, y0, y1, **k: block(w, *at(a, s), L, W, g + y0, g + y1, run, color=k.pop("color", PALE), **k)
    # The mill house in its steps, west to east.
    blk(-38, 2, 26, 24, -0.5, 19.5, storeys=4)
    blk(-8, 2, 34, 26, -0.5, 19, storeys=4, color=(202, 200, 192), mat=1)
    blk(28, 0, 38, 30, -0.5, 18.4, storeys=4, color=(206, 206, 200), mat=1)
    blk(-44, 6, 10, 10, 19.5, 31, storeys=2)
    blk(-20, 10, 9, 8, 19, 27.5, storeys=2)
    blk(8, 12, 10, 7, 19, 27, storeys=1, color=(170, 172, 168), mat=12)
    blk(-66, -2, 11, 14, -0.5, 25.5, storeys=5)
    blk(-48, -20, 12, 12, -0.5, 31.5, storeys=6)
    # Feed house and stores north of it.
    blk(-20, -33, 32, 18, -0.5, 13.6, storeys=2, color=(206, 206, 200), mat=1)
    blk(10, -46, 26, 24, -0.5, 13.4, storeys=2, color=(208, 208, 204), mat=1)
    blk(18, -28, 20, 12, -0.5, 11.6, storeys=2, color=(196, 196, 190), mat=1)
    blk(-10, -56, 13, 20, -0.5, 17.6, storeys=4)
    blk(2, -68, 14, 12, -0.5, 26, storeys=6)
    blk(-8, -24, 16, 7, 13.6, 22.4, storeys=2)
    blk(8, -88, 12, 5, -0.5, 12, storeys=2, color=(150, 152, 148), mat=12)
    # Dryers and cookers, open to the air.
    w.frame(-6892, -7012, -6870, -6978, (6, 12, 18), ground=g, fill=0.5, bay=7.5)
    w.frame(-6866, -7004, -6838, -6978, (6, 12, 17), ground=g, fill=0.5, bay=7.5)
    w.frame(-6836, -6990, -6806, -6966, (6, 12, 18, 24), ground=g, fill=0.45, bay=7.5)
    w.frame(-6746, -7122, -6706, -7086, (5.5, 11, 16), ground=g, fill=0.5, bay=8)
    for e, n, r, h in ((-6857, -6992, 2.6, 26), (-6848, -6996, 2.4, 25), (-6836, -6992, 1.6, 45), (-6794, -6980, 2.2, 26), (-6822, -6974, 2.6, 27), (-6805, -6972, 2.2, 23), (-6858, -6958, 1.4, 37)):
        w.stack(e, n, r, h, base=g, color=(176, 178, 174), decks=(0.6,), mouth=h > 30, tint="led")
    for e, n, r, h in ((-6752, -6930, 5.2, 22), (-6742, -6924, 4.6, 24), (-6729, -6943, 4.2, 20), (-6712, -6946, 4.6, 22), (-6700, -6943, 4.8, 22), (-6720, -6922, 6.0, 20), (-6728, -6906, 4.4, 24)):
        w.tank(e, n, r, h, "cone", rise=1.2, color=(204, 204, 196), stair=False, girder=False, base=g)
    # The stack of the boiler house and what stands round it.
    w.stack(-6835, -7049, 2.3, 60, base=g, color=(150, 146, 138), r1=1.8, decks=(0.5, 0.92), tint="led")
    block(w, -6819, -7055, 18, 16, g - 0.5, g + 15.5, run, color=(178, 178, 172), storeys=3, mat=12)
    block(w, -6799, -7052, 18, 20, g - 0.5, g + 28, run, color=(170, 170, 164), storeys=5, mat=12)
    block(w, -6806, -7033, 26, 12, g - 0.5, g + 21, run, color=(182, 180, 172), storeys=4)
    block(w, -6779, -7040, 17, 22, g - 0.5, g + 13.5, run, color=(212, 212, 208), storeys=2, mat=1)
    block(w, -6766, -7019, 14, 16, g - 0.5, g + 24, run, color=PALE, storeys=5)
    # Nine silos under a headhouse sixty metres high: the tallest thing on the island.
    silos(w, -6727, -7006.5, run, 4, 3, 5.0, 42, gallery=(9, 3.2), color=(196, 190, 176), base=g)
    block(w, -6750, -7014, 12, 15, g - 0.5, g + 55, run, color=(194, 188, 174), storeys=9)
    block(w, -6748, -7021, 7, 7, g + 55, g + 60, run, color=(194, 188, 174), storeys=1)
    w.lamp(-6748, -7021, g + 62, "led", 500)
    # Belts: from the house over the yard to the frame by the bank, and the covered gallery to the river.
    bridge(w, (-6799, -6954, g + 26), (-6771, -7036, g + 25), 2.6, 2.4, skin=(158, 162, 160), bents=40, lamps=40)
    bridge(w, (-6771, -7036, g + 25), (-6745, -7098, g + 15), 2.6, 2.4, skin=(158, 162, 160), bents=26, lamps=40)
    bridge(w, (-6757, -7074, g + 12), (-6779, -7176, 29), 4.6, 3.4, skin=(158, 172, 190), bents=30, lamps=26)
    lattice(w, -6780, -7182, 10, 10, -6, 38, 0.2, step=6.2, leg=0.45, color=(146, 150, 148), both=True)
    block(w, -6780, -7183, 9, 9, 27, 39, 0.2, color=(170, 172, 166), storeys=2, mat=12)
    truss(w, (-6780, -7188, 30), (-6777, -7204, 27), 2.4, 2.2, color=(146, 150, 148))
    shell(w.b, w.p(-6777, -7203, 0), [(0.9, 12), (0.9, 13), (0.45, 14), (0.45, 27)], 8, color=(120, 116, 108), mat=1)
    w.lamp(-6777, -7203, 28, "led", 1400)
    row = [(-6838, -7171), (-6805, -7178), (-6757, -7187), (-6733, -7195), (-6677, -7207)]
    for e, n in row:
        cell(w, e, n, 4.2, 15.2)
    for a, c in zip(row[:-1], row[1:-1]):
        truss(w, (*a, 15.9), (*c, 15.9), 1.4, 1.2)
    # Tanks for syrup and oil along the bank, bullets and small stuff between them.
    for e, n, r, h in ((-6924, -7080, 7, 15), (-6910, -7083, 6.6, 15.6), (-6897, -7086, 6.0, 17)):
        w.tank(e, n, r, h, "cone", rise=0.8, color=(204, 198, 184), top_color=(212, 206, 194), base=g)
    for i, (e, n) in enumerate([(-6884, -7072), (-6874, -7071), (-6863, -7070), (-6852, -7070), (-6883, -7084), (-6873, -7083), (-6862, -7082), (-6851, -7081), (-6879, -7093), (-6871, -7094), (-6861, -7093), (-6851, -7092)]):
        w.tank(e, n, 4.5, 12.6, "cone", rise=0.7, color=(210, 206, 194) if i % 5 else (196, 176, 150), stair=False, girder=False, base=g)
    for e, n, r, h in ((-6813, -7089, 5, 22), (-6795, -7092, 5.2, 17), (-6784, -7095, 5.2, 17), (-6888, -7067, 2.6, 23)):
        w.tank(e, n, r, h, "cone", rise=1.0, color=(196, 194, 186), stair=False, girder=False, base=g)
    w.rack([(-6892, -7050), (-6846, -7050), (-6846, -7030)], 3.4, (5, 7), lamps=22, trays=0)
    for ring, h, k in (([(-6925, -7047), (-6901, -7047), (-6901, -7031), (-6925, -7031)], 10, 1), ([(-6924, -7063), (-6896, -7063), (-6896, -7050), (-6924, -7050)], 13, 1),
                       ([(-6966, -6943), (-6938, -6963), (-6929, -6946), (-6957, -6926)], 6.4, 2), ([(-6957, -6924), (-6909, -6952), (-6890, -6894), (-6932, -6866)], 8.4, 5),
                       ([(-6862, -6905), (-6845, -6910), (-6814, -6852), (-6838, -6843)], 5.6, 3), ([(-6783, -6853), (-6733, -6880), (-6728, -6849), (-6780, -6838)], 5.4, 5),
                       ([(-6843, -6838), (-6819, -6844), (-6815, -6830), (-6840, -6821)], 6.2, 1), ([(-6681, -7129), (-6654, -7136), (-6648, -7120), (-6674, -7112)], 18, 2)):
        w.hall(ring, h, wall=(204, 204, 198), roof=(206, 208, 204), pitch=0.8, doors=k)
    w.hall([(-6634, -7034), (-6588, -6986), (-6603, -6971), (-6650, -7018)], 7.4, wall=(176, 178, 176), roof=(168, 172, 176), pitch=2.0, doors=4)
    block(w, -6815, -6834, 14, 9, g - 0.5, g + 12.4, run + np.pi / 2, color=(178, 178, 172), storeys=2, mat=12)
    for e in np.arange(-6806, -6786, 6.0):
        w.tank(e, -6833 - (e + 6806) * 0.35, 3.2, 14.5, "cone", rise=1.6, color=(190, 192, 188), stair=False, girder=False, base=g)
    leg(w, -6888, -7060, 48, 0.2, 4, base=g)
    pipeway(w, [(-6940, -7074), (-6936, -7098), (-6840, -7112), (-6760, -7112)], 5)
    # A second landing with a roof over its deck.
    m, d1, o1, h1, y = float_(w, (-6648, -7214), (-6612, -7220), 14, color=(176, 180, 182), house=(-2, 30, 11, 6.5, (212, 214, 212)), lamps=2)
    truss(w, (-6597, -7155, float(level(-6597, -7155)) + 1), (-6609, -7214, RIVER + 2.4), 2.2, 2.0)
    # Brenntag's and Vertex's tanks at the west fence.
    farm(w, (-7070, -6990, -6995, -6880), guess=12.5)
    for i in range(8):
        w.tank(-7021 + i * 1.5, -6812 - i * 5.0, 2.4, 11, "cone", rise=0.5, color=(212, 214, 210), stair=False, girder=False)
        w.tank(-7044 + i * 1.5, -6822 - i * 5.0, 2.4, 9.4, "cone", rise=0.5, color=(212, 214, 210), stair=False, girder=False)
    w.hall([(-7013, -6806), (-6976, -6795), (-6968, -6845), (-6999, -6852)], 5.6, wall=(200, 200, 194), roof=(176, 178, 176), pitch=1.0, doors=4)
    w.place("corn-mill", "Cargill's corn mill", "The wet corn mill closed in January 2015 and its headhouse, 60 metres high, has been dark since. The corn oil refinery on the site went on working.",
            "Outlines from aerial pictures of June 2025, heights from the 2017 laser survey; closure as announced by the company in 2014. Machinery reconstructed, state of 2026 not confirmed.",
            [(-6900, -7110), (-6690, -7130), (-6690, -6890), (-6860, -6860), (-6900, -6950)], g + 62)
    return w


def derrick():
    """Barnhart's stiff-leg derrick: a mast held by two rigid legs instead of guy ropes, on a square of concrete by the water."""
    w = Works("industry.derrick", -7640, -6690, mid=None, fine=600)
    g = float(level(-7640, -6683))
    yard = w.rect(-7640, -6683, 40, 40, 0.42)
    w.slab(yard, 0.6, color=(150, 146, 138), sink=2.0)
    m = np.array([-7640.0, -6687.0])
    y = g + 0.6
    # Mast, the two stiff legs with their sills, the boom out over the dock.
    head = np.array([*m, y + 48.0])
    jib(w, (*m, y + 1.5), head, 3.0, 0.7, color=(196, 160, 40), step=2.8)
    d, o = way(0.42)
    feet = [np.array([*(m + d * 26 + o * 15), y + 1.0]), np.array([*(m + d * 26 - o * 15), y + 1.0])]
    for f in feet:
        jib(w, f, head - (0, 0, 1.0), 2.4, 0.6, color=(196, 160, 40), step=2.8)
        jib(w, (*m, y + 1.2), f, 1.8, 0.8, color=(186, 150, 40), step=2.8)
        boxes(w.b, w.p(*f[:2], g + 1.2), (7, 2.8, 7), heading=0.42, color=CONC, mat=11)
    boxes(w.b, w.p(*m, g + 1.0), (8, 2.2, 8), heading=0.42, color=CONC, mat=11)
    aim = np.array([np.sin(3.5), np.cos(3.5)])
    foot, tip = np.array([*(m + aim * 2.4), y + 2.4]), np.array([*(m + aim * 36), y + 62.0])
    jib(w, foot, tip, 3.2, 0.5, color=(196, 160, 40), step=2.8)
    hook = np.array([tip[0], tip[1], y + 30])
    A = [head + (0, 0, 0.4), head + (0.4, 0, 0.4), head - (0.4, 0, -0.4)] + [tip + (x, 0, 0) for x in (-0.7, -0.25, 0.25, 0.7)]
    C = [tip, tip, tip] + [hook + (x, 0, 0) for x in (-0.7, -0.25, 0.25, 0.7)]
    tubes(w.b, P(w, A), P(w, C), 0.09, sides=4, color=(54, 52, 50), mat=1)
    boxes(w.b, w.p(*hook), (2.6, 3.2, 1.0), color=(196, 160, 40))
    boxes(w.b, w.p(*(m + d * 17), y + 2.2), (6.5, 4.0, 9.0), heading=0.42, color=(188, 188, 180))
    for z in (0.35, 0.7):
        q = foot + (tip - foot) * z
        w.lamp(*q[:2], q[2] + 1, "led", 420)
    w.lamp(*m, y + 20, "led", 1400)
    # The landing in front of it and what waits to be lifted.
    float_(w, (-7672, -6716), (-7628, -6728), 15, color=(140, 120, 106), house=(-14, 8, 6, 3, (206, 204, 196)), lamps=2)
    for e, n, L, c in ((-7610, -6668, 14, (150, 152, 148)), (-7604, -6676, 9, (120, 90, 70)), (-7664, -6660, 11, (170, 172, 168))):
        w.drums(np.array([e]), np.array([n]), L, 1.7, 24, 2.4, color=c)
    for e, n in ((-7682, -6712), (-7615, -6732)):
        cell(w, e, n, 3.6, 14.6)
    boxes(w.f, w.p(*m, y + 24), (2, 46, 2), color=(150, 124, 40))
    bars(w.f, P(w, foot), P(w, tip), 1.8, color=(150, 124, 40))
    for f in feet:
        bars(w.f, P(w, f), P(w, head), 1.2, color=(150, 124, 40))
    w.place("ichabod", "Ichabod, the 1,250-ton derrick", "Built to lift reactor vessels on to barges when nuclear steelwork was made on this island, and run today by Barnhart Crane and Rigging for the heaviest loads that travel by river.",
            "Position from OpenStreetMap and aerial pictures, height 70 metres from the FAA's obstacle file, capacity and name from the company. The history joins the company's page with a photograph in the University of Memphis archive and is likely, not certain. Lattice reconstructed.",
            [(-7675, -6735), (-7605, -6735), (-7605, -6650), (-7675, -6650)], g + 70)
    return w


def build():
    return [mill(), derrick()]


__all__ = ["build", "DARK", "GALV", "GRATE", "OLD_ALU", "ROOF", "SILVER", "STEEL", "WHITE", "YELLOW", "quads", "arms", "jetty", "platform", "chutes", "dolphins"]
