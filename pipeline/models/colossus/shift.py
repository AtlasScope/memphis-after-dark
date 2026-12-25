"""The western yard of Colossus 2 at the change of shifts, as the company's photograph of September 2026 shows it.

Every place here was read off that photograph through its camera, good to one to three metres; what a thing is follows from its
shape and colour. Turns, the insides of heaps and most small sizes are guesses. The photograph itself is not redistributed.
"""
import numpy as np

from . import trucks, yardstuff as yard
from .halls import shade
from .kit import BLACK, C, container
from .steel import crane
from arch import up
from mesh_format import MATTE, MeshBuilder, PAINT, RUBBER

W, K, G, B, R, T = yard.WHITE, yard.CREAM, yard.GREEN, yard.BLUE, yard.RED, yard.TAN
RUST, NAVY, GREY, SMOKE, MAT, HOSE = (140, 74, 46), (36, 52, 84), (150, 154, 156), (62, 66, 70), (190, 150, 100), (52, 84, 128)

# Pickups and cars seen standing outside the marked lots: (east, north, heading)
PICKUPS = [(2021, -16136.9, 0), (2021, -16144.9, 0), (2021, -16156.7, 180), (2021, -16178.9, 0), (2021, -16187.2, 0), (2021, -16194.5, 0), (2021, -16253.4, 180), (2020.2, -16317.9, 0), (2024.9, -16358.5, 90), (2023.1, -16374.5, 80),
           (2016, -16388, 0), (2015.8, -16379.6, 0), (2034.5, -16233.1, 95), (2117.6, -16461.6, 10), (2116.4, -16447.1, 0), (2056.9, -16507.1, 90), (2052.4, -16508.3, 95)]
CARS = [(2091.2, -16498.0, 90), (2082.4, -16499.1, 90), (2063.7, -16500.1, 85), (2089.8, -16516.6, 90), (2083.5, -16516.1, 270)]
# Machines: (kind, east, north, heading)
MACHINES = [("telehandler", 2069.3, -16191.5, 100), ("telehandler", 2044.4, -16359.5, 170), ("telehandler", 2038.4, -16231.6, 60), ("telehandler", 2014.1, -16171.5, 0), ("telehandler", 2104, -16428, 200), ("telehandler", 2131, -16205, 10),
            ("excavator", 2041.3, -16209.2, 250), ("excavator", 2038.3, -16228.7, 100), ("excavator", 2067.9, -16450.9, 40), ("excavator", 2164.2, -16394.7, 300),
            ("boom_lift", 2070.9, -16243.9, 300), ("boom_lift", 2029.6, -16214.5, 180), ("boom_lift", 2078.9, -16502.9, 250), ("boom_lift", 2022.7, -16365.9, 0)]
TOWER = (2046.5, -16184.2)
ALONE = [(2028.6, -16224.3), (2029.4, -16225.1), (2033.5, -16219.0), (2019.4, -16416.4), (2020.6, -16417.0)]


def crew(count=30):
    """People round the light tower, most of them facing it: (east, north, heading)."""
    rng = np.random.default_rng(1904)
    out = []
    while len(out) < count:
        a, r = rng.uniform(0, 2 * np.pi), 1.9 + 5.2 * rng.random() ** 0.8
        p = np.array([TOWER[0] + 0.62 * r * np.cos(a), TOWER[1] + 4.0 + 1.15 * r * np.sin(a)])
        if all(np.hypot(*(p - q[:2])) > 0.75 for q in out) and np.hypot(*(p - TOWER)) > 1.7:
            to = np.array([TOWER[0], TOWER[1] + 3.0]) - p
            out.append((*p, np.degrees(np.arctan2(*to)) + rng.normal(0, 28)))
    return out


def heap(b, e, n, turn, L, w, color, count=12, r=0.14, layers=2, seed=1):
    """Hoses or cables dragged into a heap: long bends that lie over each other."""
    u, v = yard.axes(turn)
    y = yard.level((e, n))
    rng = np.random.default_rng(seed)
    for k in range(count):
        off = rng.uniform(-0.5, 0.5) * w
        a, f, p = rng.uniform(0.2, 0.9), rng.uniform(0.6, 1.6), rng.uniform(0, 6.28)
        s = np.linspace(-0.5, 0.5, 9) * L * rng.uniform(0.7, 1.0)
        h = y + r + rng.integers(0, layers) * r * 1.7
        pts = [up(np.array([e, n]) + u * t + v * (off + a * np.sin(f * t + p)), h + 0.1 * np.sin(f * 1.7 * t + p)) for t in s]
        b.tube(pts, r, sides=5, caps=False, color=shade(color if rng.random() < 0.75 else BLACK, rng.uniform(0.8, 1.15)), mat=RUBBER)


def mats(b, e, n, turn, L, w, h, seed=1):
    """Stack of timber mats that carry cranes on soft ground."""
    u, _ = yard.axes(turn)
    y, yaw = yard.level((e, n)), float(np.arctan2(-u[1], u[0]))
    rng = np.random.default_rng(seed)
    for k in range(max(1, int(round(h / 0.3)))):
        b.box(up(np.array([e, n]) + rng.normal(0, 0.12, 2), y + 0.15 + 0.3 * k), (L, 0.26, w), yaw=yaw + rng.normal(0, 0.02), color=shade(MAT, rng.uniform(0.75, 1.1)), mat=MATTE, skip=("-y",) if k else ())


def bags(b, e0, e1, n0, n1, nx, ny, seed=1):
    """Big white bags in rows, some of them missing."""
    rng = np.random.default_rng(seed)
    for e in np.linspace(e0, e1, nx):
        for n in np.linspace(n0, n1, ny):
            if rng.random() < 0.12:
                continue
            p = (e + rng.normal(0, 0.12), n + rng.normal(0, 0.12))
            b.lathe([(0.44, 0.0), (0.56, 0.3), (0.55, 0.75), (0.4, 1.0), (0.12, 1.06), (0.16, 1.2)], center=up(p, yard.level(p)), sides=7, color=shade((226, 226, 220), rng.uniform(0.9, 1.04)), mat=MATTE)


def put(b, model, e, n, heading, **kw):
    """Places one lorry or loader."""
    m = MeshBuilder("one")
    model(m, **kw)
    b.merge(m, offset=up((e, n), yard.level((e, n))), yaw=np.radians(heading))


def upper(m, near):
    """Between the cooler banks and the haul road, north of the stock tents."""
    y = yard.level((2156.9, -16232.6))
    crane(m, (2156.9, -16232.6), 300, y, 34, 58, (222, 170, 34))
    red, blue = (160, 48, 38), (38, 74, 140)
    yard.boxes(m, [(2168.1 + 12.6 * k, n, 12.2, 0, shade(red, 1 - 0.08 * k), 2.44, 2.9) for k in range(2) for n in (-16219.0, -16226.3)])
    rng = np.random.default_rng(5)
    for n in (-16238.0, -16245.0):
        for k in range(6):
            if not (n < -16240 and k == 5):
                e = 2144.4 + 2.95 * k
                container(m, (e, n), (6.06, 2.44, 2.6), 0.0, yard.level((e, n)), shade(blue, rng.uniform(0.86, 1.14)))
    yard.boxes(m, [(2130.7, -16221.3, 12, 0, NAVY, 2.4, 3.2), (2132.9, -16226.3, 12, 0, NAVY, 2.4, 3.2), (2099.5, -16247.4, 6.1, 5, (132, 140, 96)), (2074.5, -16232.5, 10.7, 90, GREY, 3.0, 3.3)])
    yard.boxes(near, [(2108.2, -16237.7, 3.2, 10, W, 2.2, 2.0), (2065.6, -16236.2, 4.6, 80, W, 2.1, 2.3)])
    yard.crates(near, 2088.1, -16229.2, 90, 4, 2, colors=(W, T, T), size=(2.6, 2.2, 1.1), seed=9)
    yard.crates(near, 2051.6, -16239.1, 90, 4, 2, colors=((206, 168, 48), (206, 168, 48), T), size=(2.2, 1.6, 1.2), seed=10)
    yard.pipes(near, 2064.0, -16196.0, 90, L=9, r=0.36, rows=2, base=5)
    put(near, trucks.skid, 2058.8, -16203.0, 200)
    heap(near, 2062.0, -16213.8, 85, 10, 3.0, BLACK, count=10, seed=2)


def edge(m, near):
    """Along the western rim of the pad: trailers, stores, the loader; four big reels beside the haul road."""
    yard.boxes(m, [(2042.3, -16118.7, 12.4, 90, GREY, 2.6, 2.9), (2047.0, -16123.0, 8.0, 90, SMOKE, 2.5, 2.7), (2042.7, -16148.9, 8.4, 90, K, 2.6, 2.8), (2042.4, -16169.9, 6.1, 90, W), (2043.0, -16175.1, 4.5, 90, W, 2.2, 2.4), (2045.4, -16316.9, 6.1, 90, SMOKE),
                   (2045.1, -16331.5, 12.2, 90, (120, 124, 128), 2.6, 3.0), (2044.2, -16367.1, 7.5, 90, SMOKE, 2.4, 1.6)])
    yard.boxes(near, [(2043.0, -16130.9, 5.0, 15, SMOKE, 2.3, 2.4), (2042.5, -16136.5, 5.0, 90, (206, 206, 200), 2.4, 1.1), (2047.0, -16178.0, 3.0, 90, T, 2.2, 1.8), (2045.8, -16342.1, 5.0, 90, (188, 182, 160), 2.2, 2.2), (2044.6, -16351.3, 5.4, 90, W, 2.2, 2.4)])
    for z in (-16150.8, -16148.9, -16147.0):  # air conditioners on the cream container
        near.box(up((2041.0, z), yard.level((2042.7, z)) + 2.0), (0.5, 0.8, 0.9), color=(200, 200, 194), mat=PAINT)
    yard.crates(near, 2045.0, -16161.4, 90, 4, 1, colors=(NAVY,), size=(1.9, 1.7, 1.4), fill=1.0, seed=11)
    yard.steel(near, 2043.2, -16191.8, 90, L=6, w=2.6, h=1.0, seed=5)
    yard.steel(near, 2043.4, -16366.0, 90, L=6, w=2.0, h=1.4, color=SMOKE, seed=6)
    yard.reels(near, 2022.4, -16168.9, 0, 4, r=1.1, pitch=1.9)
    put(near, trucks.loader, 2046.4, -16197.7, 285)
    put(near, trucks.loader, 2039.1, -16255.1, 200)
    put(near, trucks.dump, 2044.6, -16345.0, 180, paint=(226, 228, 226), load=(170, 164, 150))
    heap(near, 2042.6, -16375.1, 90, 9, 3.0, BLACK, count=10, seed=3)
    heap(near, 2041.8, -16386.9, 90, 10, 3.4, BLACK, count=12, seed=4)
    for e, n in ((2056.0, -16338.7), (2054.1, -16364.0)):
        yard.crates(near, e, n, 90, 4, 2, colors=(B, B, W), size=(1.4, 1.2, 1.1), seed=int(-n))
    yard.toilets(near, 2046.6, -16189.4, 90, colors=((166, 38, 32),))
    yard.toilets(near, 2014.9, -16372.6, 90, colors=((44, 84, 160), (44, 84, 160), (44, 84, 160)))


def lower(m, near):
    """The southern part between the long halls and the road: hoses, tanks, timber, concrete lorries."""
    yard.boxes(m, [(2102.2, -16389.3, 6.1, 0, RUST), (2106.0, -16400.0, 12, 0, W, 2.6, 3.0), (2095.2, -16459.2, 6.1, 90, K, 2.44, 5.2), (2098.0, -16459.2, 6.1, 90, shade(K, 0.94), 2.44, 5.2), (2140.6, -16477.0, 6.1, 0, W), (2139.6, -16483.5, 6.1, 0, SMOKE),
                   (2143.1, -16491.6, 6.1, 5, R), (2106.6, -16498.1, 8.2, 0, W, 2.5, 2.9), (2101.8, -16521.7, 5.0, 0, W, 2.4, 2.4), (2058.6, -16465.5, 5.0, 90, W, 2.4, 2.4)])
    yard.boxes(near, [(2101.0, -16441.8, 4.0, 20, R, 2.0, 1.8)])
    for k in range(8):  # white tanks in two rows
        p = (2068.9 + 2.9 * (k % 2), -16404.3 - 3.2 * (k // 2))
        near.lathe([(1.15, 0), (1.18, 0.1), (1.15, 2.1), (0.8, 2.5), (0.25, 2.62), (0.25, 2.75), (0.01, 2.75)], center=up(p, yard.level(p)), sides=12, color=(224, 226, 222), mat=PAINT)
    for k in range(3):
        p = (2034.4 + 1.6 * (k % 2), -16426.4 - 1.7 * k)
        near.lathe([(0.75, 0), (0.75, 1.5), (0.5, 1.8), (0.01, 1.85)], center=up(p, yard.level(p)), sides=10, color=(224, 226, 222), mat=PAINT)
    yard.steel(near, 2113.4, -16408.3, 90, L=8, w=2.4, h=1.7, color=(206, 164, 40), seed=7)
    heap(near, 2100.5, -16392.8, 0, 9, 2.6, HOSE, count=10, seed=5)
    heap(near, 2057.0, -16384.5, 0, 13, 7.0, HOSE, count=30, r=0.16, layers=4, seed=6)
    heap(near, 2057.0, -16392.8, 4, 13, 5.5, BLACK, count=24, r=0.16, layers=4, seed=7)
    bags(near, 2080.9, 2091.0, -16390.7, -16397.0, 7, 4, seed=8)
    yard.pipes(near, 2081.4, -16405.0, 0, L=9, r=0.2, rows=3, base=7, color=(46, 88, 150))
    yard.pipes(near, 2051.3, -16402.6, 90, L=9, r=0.55, rows=1, base=2)
    yard.reels(near, 2032.6, -16405.1, 90, 4)
    yard.reels(near, 2033.0, -16413.6, 90, 2)
    put(near, trucks.mixer, 2065.8, -16430.1, 75)
    put(near, trucks.mixer, 2176.1, -16399.1, 200, paint=(188, 40, 34), stripe=(210, 210, 206))
    put(near, trucks.dump, 2126.7, -16513.1, 350)
    put(near, trucks.dump, 2171.4, -16405.4, 200, paint=(226, 228, 226))
    put(near, trucks.skid, 2098.4, -16434.5, 120, paint=(222, 170, 40))
    # Galvanised beams for the next hall
    for k, n in enumerate(np.linspace(-16437.5, -16451.0, 5)):
        yard.steel(near, 2085.0 + (k % 2), n, 0, L=19, w=2.1, h=0.9, color=C["steel_galv"], seed=30 + k)
    yard.crates(near, 2070.9, -16457.1, 90, 4, 2, colors=((206, 168, 48),), size=(2.4, 1.7, 1.3), seed=12)
    for k in range(6):
        t = k / 5
        mats(near, 2134.2 + 3.7 * t, -16427.5 - 28.7 * t, 4, 5.2, 2.4, 0.6 + 0.3 * (k % 3), seed=40 + k)
    for k in range(7):
        t = k / 6
        mats(near, 2137.0 + 0.9 * t, -16496.2 - 23.6 * t, 2, 5.6, 2.5, 0.6 + 0.3 * ((k * 2) % 3), seed=50 + k)
    # Box van
    yard.boxes(near, [(2067.1, -16517.4, 5.4, 92, W, 2.4, 3.1)])
    near.box(up((2067.0, -16513.6), yard.level((2067, -16514)) + 1.2), (2.1, 1.7, 1.9), color=(228, 230, 228), mat=PAINT, skip=("-y",))


def western_yard(m, near):
    for part in (upper, edge, lower):
        part(m, near)
