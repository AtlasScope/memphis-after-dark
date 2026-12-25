"""What is left of the great corn mill at the head of the island's port road, and the stiff-leg derrick up the bank from it.

The mill closed in January 2015. A picture of October 2023 (USGS NAIP) still shows all of it; in the one of 10 June 2025 the
mill house, the cookers and the bins are cleared away, and Sentinel-2 pictures show the shadow of the silos whole on 20 December
2025 and, a year later to the day, that of one narrow tower about 40 m high. The corn oil refinery beside it still has its cars,
tank wagons and barges. So this is the site as it stood on 20 December 2026; heights are from the 2017 laser survey.
"""
import numpy as np

from island import pipeway
from kit import CONC, Works, bars, boxes, level, shell, tubes
from quay import RIVER, P, block, bridge, cell, float_, jib, lattice, truss, way

PALE = (190, 184, 170)
BRIGHT = (206, 206, 200)


def mill():
    w = Works("industry.mill", -6790, -7000, mid=None, fine=650)
    g = float(level(-6780, -7000))
    run = np.radians(70.3)  # the long axis everything here was laid out on
    # Refinery of corn oil: white blocks round a court full of tall process floors.
    put = lambda e, n, L, W, y0, y1, **k: block(w, e, n, L, W, g + y0, g + y1, run, **{"color": BRIGHT, "mat": 1, **k})
    put(-6833, -6923, 34, 21, -0.5, 13, storeys=2)
    put(-6782, -6897, 30, 26, -0.5, 13.4, storeys=2)
    put(-6783, -6917, 32, 9, -0.5, 8, storeys=1)
    put(-6806, -6916, 20, 9, -0.5, 23, storeys=5, color=PALE, mat=11)
    put(-6809, -6884, 20, 18, -0.5, 18, storeys=4, color=PALE, mat=11)
    put(-6807, -6881, 12, 10, 18, 22.6, storeys=1, color=(170, 172, 168), mat=12)
    put(-6791, -6879, 11, 10, -0.5, 30, storeys=7, color=PALE, mat=11)
    put(-6815, -6901, 17, 12, -0.5, 15.5, storeys=3)
    w.frame(-6760, -6899, -6752, -6888, (4, 8, 11), ground=g, fill=0.5)
    for ring, h, k in (([(-6968, -6949), (-6936, -6963), (-6928, -6946), (-6962, -6932)], 6.8, 2), ([(-6957, -6924), (-6909, -6952), (-6890, -6894), (-6932, -6866)], 8.0, 5),
                       ([(-6862, -6905), (-6845, -6910), (-6814, -6852), (-6838, -6843)], 5.2, 3), ([(-6784, -6857), (-6776, -6857), (-6776, -6871), (-6733, -6880), (-6727, -6849), (-6779, -6839)], 5.0, 5),
                       ([(-6847, -6836), (-6829, -6841), (-6826, -6826), (-6844, -6822)], 5.4, 1), ([(-6679, -7132), (-6651, -7139), (-6647, -7123), (-6674, -7116)], 19, 2),
                       ([(-6911, -7009), (-6896, -7017), (-6892, -6992), (-6905, -6988)], 7.5, 1)):
        w.hall(ring, h, wall=(204, 204, 198), roof=(210, 211, 207), pitch=0.8, doors=k)
    block(w, -6822, -6834, 14, 14, g - 0.5, g + 12, run, color=(178, 180, 176), storeys=2, mat=12)
    for i, e in enumerate((-6812, -6806.5, -6801)):
        w.tank(e, -6832.5 - i * 1.6, 2.6, 13.5, "cone", rise=1.2, color=(196, 198, 192), stair=False, girder=False, base=g)
    for e, n in ((-6791, -6838), (-6789, -6848)):
        w.tank(e, n, 5.4, 12, "cone", rise=2.2, color=(196, 198, 194), stair=False, girder=False, base=g)
    bridge(w, (-6813, -6842, g + 11), (-6797, -6872, g + 12), 2.6, 2.4, skin=(178, 180, 176), bents=30, lamps=0)
    # Pipes along the spur, over the cleared ground of the mill house and down to the tanks.
    w.rack([(-6890, -6949), (-6852, -6936), (-6833, -6985), (-6838, -7041), (-6806, -7041)], 2.6, (6.4,), lamps=30, trays=1)
    w.rack([(-6892, -7050), (-6846, -7050), (-6838, -7041)], 3.4, (5, 7), lamps=22, trays=0)
    # Where rail cars were filled, and the last piece of the silos.
    w.hall([(-6777, -6978), (-6747, -6968), (-6742, -6982), (-6772, -6992)], 12.5, wall=(150, 152, 148), roof=(168, 172, 172), pitch=1.2)
    block(w, -6750, -7013, 16, 16, g - 0.5, g + 40, run, color=(158, 150, 134), storeys=0)
    r = np.random.default_rng(2026)
    for i in range(26):  # torn edges where walls and floors went on, and the rubble at its foot
        s, y = r.uniform(-7, 7), r.uniform(2, 39)
        u, v = np.array([np.sin(run), np.cos(run)]), np.array([np.cos(run), -np.sin(run)])
        q = np.array([-6750, -7013]) + u * 8.3 + v * s
        boxes(w.b, w.p(*q, g + y), (r.uniform(0.5, 2.6), r.uniform(0.3, 1.6), r.uniform(0.8, 2.2)), heading=run, color=(136, 126, 110), mat=11)
        q = np.array([-6750, -7013]) + u * r.uniform(9, 34) + v * r.uniform(-14, 14)
        boxes(w.b, w.p(*q, float(level(*q)) + 0.4), r.uniform(0.6, 2.8, 3), heading=r.uniform(0, 6), color=(150, 142, 126), mat=11)
    # Boiler house: half of its steel stands open.
    w.frame(-6806, -7058, -6786, -7038, (7, 14, 21, 28), ground=g, fill=0.55, bay=7)
    block(w, -6777, -7040, 20, 25, g - 0.5, g + 13.6, run, color=(212, 212, 208), storeys=2, mat=1)
    block(w, -6791, -7069, 12, 16, g - 0.5, g + 9.5, run, color=(208, 208, 202), storeys=2, mat=1)
    w.frame(-6818, -7034, -6792, -7020, (6, 12), ground=g, fill=0.5, bay=7)
    for e, n, r, h in ((-6796, -7060, 1.5, 34), (-6789, -7036, 0.9, 27)):
        w.stack(e, n, r, h, base=g, color=(150, 146, 138), decks=(), mouth=h > 30)
    # Belts over the yard, and the covered gallery to the river.
    bridge(w, (-6786, -7013, g + 25), (-6763, -7058, g + 17), 2.6, 2.4, bents=40, lamps=0, color=(110, 108, 102))
    bridge(w, (-6763, -7058, g + 17), (-6748, -7098, g + 11.5), 2.6, 2.4, bents=26, lamps=0, color=(110, 108, 102))
    bridge(w, (-6797, -7089, g + 15), (-6763, -7096, g + 12), 2.4, 2.2, skin=(196, 170, 164), bents=30, lamps=0)
    bridge(w, (-6757, -7074, g + 12), (-6779, -7176, 29), 4.6, 3.4, skin=(158, 172, 190), bents=30, lamps=40)
    lattice(w, -6780, -7182, 10, 10, -6, 38, 0.2, step=6.2, leg=0.45, color=(146, 150, 148), both=True)
    block(w, -6780, -7183, 9, 9, 27, 39, 0.2, color=(170, 172, 166), storeys=2, mat=12)
    truss(w, (-6780, -7188, 30), (-6777, -7204, 27), 2.4, 2.2, color=(146, 150, 148))
    shell(w.b, w.p(-6777, -7203, 0), [(0.9, 12), (0.9, 13), (0.45, 14), (0.45, 27)], 8, color=(120, 116, 108), mat=1)
    boxes(w.b, w.p(-6773, -7183, 9.6), (28, 1.2, 9), heading=0.2, color=(158, 150, 134), mat=11)
    row = [(-6838, -7171), (-6805, -7178), (-6757, -7187), (-6733, -7195), (-6677, -7207)]
    for e, n in row:
        cell(w, e, n, 3.8, 15.2)
    # Steep house with its floors open to the weather, and what stands east of it.
    w.frame(-6746, -7122, -6706, -7086, (5.5, 11, 16), ground=g, fill=0.5, bay=8)
    block(w, -6697, -7092, 12, 10, g - 0.5, g + 12, run, color=(178, 178, 172), storeys=2, mat=12)
    # Tanks for oil and sweetener along the bank: three big ones, twelve in a block, a tall one by itself.
    for e, n, r, h in ((-6924, -7080, 7, 15), (-6911, -7083, 6.8, 15.4), (-6897, -7086, 6.6, 14.6)):
        w.tank(e, n, r, h, "cone", rise=0.8, color=(204, 198, 184), top_color=(212, 206, 194), base=g)
    for i, (e, n) in enumerate([(-6884, -7074), (-6874, -7073), (-6864, -7072), (-6853, -7072), (-6884, -7085), (-6873, -7084), (-6863, -7083), (-6852, -7082), (-6880, -7093), (-6872, -7094), (-6861, -7093), (-6851, -7092)]):
        w.tank(e, n, 4.9 if i != 8 else 3.2, 12.6, "cone", rise=0.7, color=(210, 206, 194) if i % 5 else (196, 176, 150), stair=False, girder=False, base=g)
    w.tank(-6812, -7089, 5.6, 34, "cone", rise=1.0, color=(198, 192, 178), stair=False, girder=False, base=g)
    for e, n, r, h in ((-6797, -7092, 5.4, 16.5), (-6785, -7096, 6.0, 15), (-6951, -7058, 4.4, 9.5)):
        w.tank(e, n, r, h, "cone", rise=0.8, color=(200, 198, 190), stair=False, girder=False, base=g)
    w.frame(-6816, -7106, -6794, -7098, (5, 11, 17), ground=g, fill=0.5, bay=7)
    for ring, h, k in (([(-6925, -7047), (-6901, -7047), (-6901, -7033), (-6925, -7033)], 10, 1), ([(-6922, -7064), (-6897, -7064), (-6897, -7049), (-6922, -7049)], 12, 1)):
        w.hall(ring, h, wall=(196, 198, 192), roof=(196, 198, 194) if h < 11 else (84, 88, 92), doors=k)
    pipeway(w, [(-6940, -7074), (-6936, -7098), (-6840, -7112), (-6760, -7112)], 5)
    # The long shed beside the cleared ground.
    w.hall([(-6634, -7034), (-6588, -6986), (-6603, -6971), (-6650, -7018)], 7.4, wall=(176, 178, 176), roof=(196, 198, 196), pitch=2.0, doors=4)
    # A second landing with a roof over its deck.
    float_(w, (-6648, -7214), (-6612, -7220), 14, color=(176, 180, 182), house=(-2, 30, 11, 6.5, (212, 214, 212)), lamps=2)
    truss(w, (-6597, -7155, float(level(-6597, -7155)) + 1), (-6609, -7214, RIVER + 2.4), 2.2, 2.0)
    # Brenntag's and Vertex's tanks at the west fence.
    for e, n, r in ((-7033, -6895, 6.7), (-7038, -6908, 6.7), (-7044, -6923, 6.8), (-7049, -6937, 6.8), (-7008, -6920, 10), (-7020, -6948, 10), (-7068, -6970, 7.6), (-7052, -6978, 7.8)):
        w.tank(e, n, r, 14.4 if n == -6978 else 11.9, "cone", rise=0.8, color=(206, 206, 198), girder=False)
    for i in range(8):
        w.tank(-7021 + i * 1.5, -6812 - i * 5.0, 2.4, 11, "cone", rise=0.5, color=(212, 214, 210), stair=False, girder=False)
        w.tank(-7044 + i * 1.5, -6822 - i * 5.0, 2.4, 9.4, "cone", rise=0.5, color=(212, 214, 210), stair=False, girder=False)
    w.hall([(-7013, -6806), (-6976, -6795), (-6968, -6845), (-6999, -6852)], 5.6, wall=(200, 200, 194), roof=(208, 210, 206), pitch=1.0, doors=4)
    # Whatever the city's list of buildings still has here is gone or stands above.
    w.plans.append([(-6970, -6945), (-6935, -6860), (-6850, -6815), (-6725, -6830), (-6700, -6960), (-6580, -6970), (-6640, -7150), (-6960, -7105)])
    w.place("corn-mill", "What is left of the corn mill", "Cargill closed the wet corn mill in January 2015. The mill house was cleared away by June 2025 and its silos, 42 metres high, fell in 2026, all but one tower. The corn oil refinery next to it works on.",
            "Closure as announced by the company in 2014. State from the aerial picture of June 2025 and from Sentinel-2 pictures of 20 December 2025 and 2026; heights from the 2017 laser survey. Machinery reconstructed.",
            [(-6960, -7100), (-6690, -7135), (-6690, -6990), (-6760, -6960), (-6725, -6850), (-6850, -6815), (-6965, -6940)], g + 40)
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
    jib(w, (*m, y + 1.5), head, 3.0, 0.7, color=(170, 142, 62), step=2.8)
    d, o = way(0.42)
    feet = [np.array([*(m + d * 26 + o * 15), y + 1.0]), np.array([*(m + d * 26 - o * 15), y + 1.0])]
    for f in feet:
        jib(w, f, head - (0, 0, 1.0), 2.4, 0.6, color=(170, 142, 62), step=2.8)
        jib(w, (*m, y + 1.2), f, 1.8, 0.8, color=(186, 150, 40), step=2.8)
        boxes(w.b, w.p(*f[:2], g + 1.2), (7, 2.8, 7), heading=0.42, color=CONC, mat=11)
    boxes(w.b, w.p(*m, g + 1.0), (8, 2.2, 8), heading=0.42, color=CONC, mat=11)
    aim = np.array([np.sin(3.5), np.cos(3.5)])
    foot, tip = np.array([*(m + aim * 2.4), y + 2.4]), np.array([*(m + aim * 36), y + 62.0])
    jib(w, foot, tip, 3.2, 0.5, color=(170, 142, 62), step=2.8)
    hook = np.array([tip[0], tip[1], y + 30])
    A = [head + (0, 0, 0.4), head + (0.4, 0, 0.4), head - (0.4, 0, -0.4)] + [tip + (x, 0, 0) for x in (-0.7, -0.25, 0.25, 0.7)]
    C = [tip, tip, tip] + [hook + (x, 0, 0) for x in (-0.7, -0.25, 0.25, 0.7)]
    tubes(w.b, P(w, A), P(w, C), 0.09, sides=4, color=(54, 52, 50), mat=1)
    boxes(w.b, w.p(*hook), (2.6, 3.2, 1.0), color=(170, 142, 62))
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
