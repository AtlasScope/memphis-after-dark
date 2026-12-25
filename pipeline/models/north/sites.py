"""Building sites as they stood in December 2026: foundations of the second research center, and the new garage."""
import numpy as np
import shapely

from garages import garage, lights
from kit import *  # noqa: F403

CLAY = (170, 124, 82)
RAW = (204, 198, 186)


def light_tower(b, p, y, heading=0.0, h=7.1, on=True):
    """Trailer with a mast and four floodlights, the kind every night shift works under."""
    c, s = np.cos(heading), np.sin(heading)
    b.box(up(p, y + 0.9), (2.2, 1.1, 1.3), yaw=heading, color=(226, 178, 40), mat=PAINT)
    b.tube([up(p, y + 1.3), up(p, y + h)], [0.09, 0.06], sides=6, color=(120, 122, 122), mat=PAINT)
    b.beam((p[0] - 0.9 * c, y + h, -p[1] - 0.9 * s), (p[0] + 0.9 * c, y + h, -p[1] + 0.9 * s), 0.08, 0.08, color=(120, 122, 122), mat=PAINT)
    for k in (-0.75, -0.25, 0.25, 0.75):
        q = (p[0] + k * c + 0.12 * s, y + h - 0.12, -p[1] + k * s - 0.12 * c)
        b.box(q, (0.36, 0.28, 0.14), yaw=heading, color=(255, 246, 224), mat=LAMP, light=9.0 if on else 0.0, prog=WITH_LAMPS)
    for k in (-1, 1):
        b.lathe([(0.0, -0.1), (0.32, -0.1), (0.32, 0.1), (0.0, 0.1)], center=(p[0] + k * 0.5 * s, y + 0.32, -p[1] - k * 0.5 * c), sides=8, color=(30, 30, 32))


def digger(b, p, y, heading):
    """Excavator on tracks."""
    c, s = np.cos(heading), np.sin(heading)
    at = lambda f, r, h: (p[0] + f * s + r * c, y + h, -p[1] - f * c + r * s)
    for r in (-1.15, 1.15):
        b.box(at(0, r, 0.45), (0.6, 0.85, 3.8), yaw=heading, color=(52, 52, 54), mat=RUBBER)
    paint = {"color": (232, 176, 32), "mat": PAINT}
    b.box(at(-0.5, 0, 1.55), (2.5, 1.1, 3.0), yaw=heading, **paint)
    b.box(at(0.6, -0.75, 2.2), (0.95, 1.6, 1.5), yaw=heading, color=(52, 64, 70), mat=GLASS)
    b.beam(at(0.8, 0.2, 1.7), at(3.6, 0.2, 4.4), 0.42, 0.55, caps=True, **paint)
    b.beam(at(3.6, 0.2, 4.4), at(6.0, 0.2, 2.2), 0.34, 0.45, caps=True, **paint)
    b.beam(at(6.0, 0.2, 2.2), at(5.5, 0.2, 0.9), 0.95, 0.8, caps=True, color=(70, 70, 72), mat=METAL)


def cabin(b, f, p, y, heading, stories=1, color=(232, 232, 226)):
    """Site office made of trailers, windows lit."""
    w, d, h = 18.0, 3.6, 2.9
    win = b.glazing(bay=3.6, storey=h, w=1.5, h=1.1, lift=0.25, recess=0.05, mull=(0.75, 0), bar=0.05, frame=(210, 210, 206), glass=(60, 72, 78), mirror=0.25, blinds=0.5, use=OFFICE, seed=0.77, level=0.02, cool=0.7)
    F = Frame(p[0], p[1], -np.degrees(heading))
    r = F.rect(-w / 2, -d / 2, w / 2, d / 2)
    for k in range(stories):
        front(b, [*r, r[0]], y + 0.5 + k * h, y + 0.5 + (k + 1) * h, part=win, rows=1, color=color, mat=CLADDING)
    lid(b, r, y + 0.5 + stories * h, color=(238, 238, 234))
    front(b, [*r, r[0]], y - 0.4, y + 0.5, color=(120, 120, 116))


def heap(b, p, y, r, h, color=CLAY, seed=1, sides=11, rows=4):
    """Pile of dug soil: a blunt cone with an uneven foot, gullies down its flanks and a soft skin."""
    rng = np.random.default_rng(seed)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    s = np.linspace(1, 0, rows + 1)[:-1, None]
    k = np.arange(1, 5)[:, None]
    wave = np.sum(np.sin(k * a + rng.uniform(0, 2 * np.pi, (4, 1))) * rng.uniform(0.4, 1.0, (4, 1)) / k**0.7, 0)
    q = r * s * (1 + 0.13 * wave + rng.normal(0, 0.035, (rows, sides)))
    z = h * (1 - np.sqrt((s**2 + 0.05) / 1.05)) / 0.782 * (1 + 0.1 * wave) + 0.05 * h * rng.normal(size=(rows, sides)) * (s < 1)
    v = np.stack([p[0] + 1.2 * q * np.cos(a), y - 0.15 + z, -(p[1] + q * np.sin(a))], -1).reshape(-1, 3)
    v = np.vstack([v, up(p, y - 0.15 + h)])
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(sides), indexing="ij")
    at = lambda i, j: (i * sides + j % sides).ravel()
    last, top = (rows - 1) * sides, rows * sides
    tri = np.concatenate([
        np.stack([at(i, j), at(i, j + 1), at(i + 1, j + 1)], 1), np.stack([at(i, j), at(i + 1, j + 1), at(i + 1, j)], 1),
        [(last + n, last + (n + 1) % sides, top) for n in range(sides)]])
    face = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    nrm = np.zeros_like(v)
    for c in range(3):
        np.add.at(nrm, tri[:, c], face)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    b.add(v, nrm, tri, color=np.clip(np.asarray(color) * rng.uniform(0.88, 1.1, (len(v), 1)), 0, 255), mat=MATTE)


def tower_site(S, T):
    """Second research center: clay, a mat of concrete and steel, first walls, two cranes, site offices."""
    b, f = S.main, S.fine
    A = S.frame(1918, 1108, -17.2)
    g = float(np.median(T([(1880, 1100), (1920, 1120), (1950, 1090), (1900, 1080), (1960, 1140)])))
    S.on(g)
    site = S.local([(1866, 1094), (1884, 1062), (1935, 1046), (1966, 1037), (1988, 1080), (2003, 1140), (1990, 1161), (1938, 1168), (1880, 1166), (1862, 1122)])
    clay = Drawn.under(site, S.origin)
    carpet(b, site, clay, S.origin, lift=0.1, color=CLAY)
    dug = [A(*p) for p in ((-42, -30), (30, -30), (30, 26), (-6, 26), (-6, 36), (-42, 36))]
    carpet(b, dug, clay, S.origin, lift=0.16, color=(146, 104, 70))
    floor = float(np.max(T([np.add(A(*p), S.origin) for p in ((-37, -25), (25, -25), (25, 21), (-37, 21), (-6, 0))]))) - 0.5
    # A low bank of dug clay follows the edge of the excavation; the ground of the scene cannot be opened here.
    r = np.asarray(dug + dug[:1])
    for k in range(len(r) - 1):
        d = r[k + 1] - r[k]
        for i in range(int(np.hypot(*d) / 9.0)):
            p = r[k] + d * (i + 0.5) / int(np.hypot(*d) / 9.0)
            heap(f, p, float(T([p + S.origin])[0]) + 0.1, 4.6, 0.9 + 0.5 * ((i * 7 + k * 3) % 4) / 3, color=(160, 114, 76), seed=100 + 17 * k + i)
    # Foundation mat with the darker field where the steel already lies, and stubs of columns.
    mat_ = A.rect(-37, -25, 25, 21)
    b.prism(shapely.Polygon(ccw(mat_)), floor, floor + 1.4, color=RAW, mat=CONCRETE)
    steel = A.rect(-8, -23, 23, 2)
    lid(b, steel, floor + 1.55, color=(112, 78, 62))
    for k in range(16):
        u = -8 + 31 * k / 15
        f.beam(A.at(u, -23, floor + 1.62), A.at(u, 2, floor + 1.62), 0.07, 0.07, color=(128, 76, 54), mat=METAL)
    for k in range(13):
        v = -23 + 25 * k / 12
        f.beam(A.at(-8, v, floor + 1.68), A.at(23, v, floor + 1.68), 0.07, 0.07, color=(128, 76, 54), mat=METAL)
    for i in range(7):
        for j in range(5):
            u, v = -33 + i * 9.2, -20.5 + j * 9.6
            if u > 26 or (u > -9 and v < 3):
                continue
            h = 5.6 if (i + j) % 3 else 2.4
            b.box(A.at(u, v, floor + 1.4 + h / 2), (0.9, h, 0.9), yaw=A.heading, color=RAW, mat=CONCRETE)
            for du in (-0.3, 0.3):
                for dv in (-0.3, 0.3):
                    f.beam(A.at(u + du, v + dv, floor + 1.4 + h), A.at(u + du, v + dv, floor + 2.7 + h), 0.05, 0.05, up=(1, 0, 0), color=(128, 76, 54), mat=METAL)
    for a, c in (((-24, 4), (-24, 16)), ((-24, 16), (-14, 16)), ((-14, 16), (-14, 4))):
        a, c = np.asarray(A(*a)), np.asarray(A(*c))
        t = (c - a) / np.linalg.norm(c - a)
        r = [a - out_of(t) * 0.25, a + out_of(t) * 0.25, c + out_of(t) * 0.25, c - out_of(t) * 0.25]
        b.prism(shapely.Polygon(ccw(r)), floor + 1.4, floor + 8.6, color=RAW, mat=CONCRETE)
    for k, (u, v) in enumerate(((-30, -34), (-10, -34), (12, -34))):
        for i in range(5):
            f.box(A.at(u + i * 1.3, v, g + 0.6), (1.1, 0.9, 6.0), yaw=A.heading, color=((128, 76, 54), (196, 190, 176), (176, 142, 92))[k], mat=METAL if k == 0 else WOOD)
    # Two luffing cranes stand in the pit's corners; the number is an assumption, the type is what the hospital's other sites used.
    crane(S, A(-31, 27), floor, 58.0, 50.0, heading=128, raise_deg=58, color=(226, 170, 40))
    crane(S, A(20, -26), floor, 46.0, 46.0, heading=292, raise_deg=66, color=(226, 170, 40))
    o = lambda e, n: S.local([(e, n)])[0]
    for k in range(5):
        p = o(1992 - k * 1.6, 1155 - k * 7.4)
        cabin(b, f, p, float(T([np.add(p, S.origin)])[0]) + 0.14, np.radians(-12), stories=2 if k < 3 else 1)
    for e, n, r, h, s in ((1958, 1060, 8, 3.0, 4), (1972, 1078, 6, 2.2, 5), (1884, 1152, 5, 1.8, 6)):
        p = o(e, n)
        heap(b, p, float(T([(e, n)])[0]) + 0.1, r, h, seed=s, sides=22, rows=7)
    for e, n, a in ((1950, 1068, 0.8), (1890, 1144, 2.4), (1946, 1150, 4.0)):
        digger(f, o(e, n), float(T([(e, n)])[0]) + 0.16, a)
    for e, n, a in ((1874, 1112, 1.9), (1902, 1158, 3.4), (1964, 1152, 4.4), (1968, 1072, 5.6), (1908, 1062, 0.2)):
        light_tower(f, o(e, n), float(T([(e, n)])[0]) + 0.14, a)
    r = [*site, site[0]]
    n = 0
    for a, c in zip(r, r[1:]):
        ln = float(np.hypot(*np.subtract(c, a)))
        m = max(1, int(ln / 12))
        for k in range(m):
            p, q = np.add(a, np.subtract(c, a) * k / m), np.add(a, np.subtract(c, a) * (k + 1) / m)
            y0, y1 = (float(v) + 0.1 for v in T([p + S.origin, q + S.origin]))
            v = [up(p, y0), up(q, y1), up(q, y1 + 1.9), up(p, y0 + 1.9)]
            b.flat(v, [(0, 1, 2, 3), (3, 2, 1, 0)], color=(28, 74, 62) if n % 9 else (168, 34, 40), mat=PAINT)
            n += 1
    S.place("sj-arc2", "Advanced Research Center II, building site", "A 16-story laboratory, about 280 feet tall, is due to open here in 2029. On December 20, 2026 satellites still saw only foundations.", site, g, g + 55)


def garage4(S, T):
    """Garage 4: bright new decks beside the interstate, not open yet."""
    F = S.frame(1962.9, 808.6, 11.5)
    g = float(np.median(T([(1890, 830), (2035, 850), (2040, 800), (1900, 765), (1960, 790)])))
    b, f = S.on(g)
    ring = [(-76.5, -28.2), (76.5, -28.2), (76.5, 28.2), (-76.5, 28.2)]
    pale = (222, 214, 200)
    garage(S, F, ring, g, 23.4, 8, ramps=((-56, -9.0, 56, 9.0, 20.2, 23.4),), towers=(((-76.5, -28.2, -67, -19.5), 27.6), ((67, 19.5, 76.5, 28.2), 27.6)),
           rows=(((-56, -9.2), (56, -9.2), 23.4, 23.4), ((-56, -8.8), (56, -8.8), 20.2, 23.4), ((56, 8.8), (-56, 8.8), 23.4, 20.2), ((-66, -27.6), (75, -27.6), 23.4, 23.4), ((66, 27.6), (-75, 27.6), 23.4, 23.4)), color=pale, seed=0.57, glow=0.002)
    ring2 = [(-37, 36.5), (52, 36.5), (52, 53.5), (-37, 53.5)]
    garage(S, F, ring2, g, 13.2, 4, color=pale, seed=0.62, glow=0.002)
    for h in (7.2, 13.2):  # bridges between the two buildings
        b.prism(shapely.Polygon(ccw(F.rect(20.0, 28.2, 26.0, 36.5))), g + h - 0.7, g + h, bottom=True, color=pale, mat=CONCRETE)
    for u in (-50, -17, 17, 50):  # dark until it opens
        for v in (-18, 18):
            lights(f, F(u, v), g + 23.4, h=7.0, on=False)
    soil = [F(*p) for p in ((-80, -29), (78, -29), (74, -58), (30, -64), (-30, -56), (-66, -44))]
    walk = [F(*p) for p in ((-80, -30.5), (79.5, -30.5), (79.5, 56), (-40, 56), (-80, 31))]
    floor = Drawn.under([*soil, *walk], S.origin)
    carpet(b, soil, floor, S.origin, lift=0.09, color=(164, 126, 86))
    carpet(b, walk, floor, S.origin, holes=[[F(*p) for p in grow(ring, -1.0)]], color=(178, 172, 160))
    S.place("sj-garage-4", "St. Jude Parking Garage 4", "About 2,500 spaces on what was a warehouse lot. The bare concrete decks were poured in the summer of 2026.", [F(*p) for p in ring], g, g + 27, also=[[F(*p) for p in ring2], [F(*p) for p in ((-80, -60), (80, -60), (80, 56), (-80, 56))]])


def plant_yard(S, T):
    """Open yard beside the data center: four blue chiller modules on a concrete pad, two dark tanks, generators, a cooling tower.

    The survey of 2017 has the western tank, the cooling tower and the two northern generators, and gives their heights; the
    other tank looks the same in the picture of 2025, and the heights of the rest are guesses.
    """
    b, f = S.main, S.fine
    A = S.frame(2095.5, 904.6, -50.2)
    g = float(np.median(T([(2070, 885), (2085, 890), (2095, 905), (2110, 900)])))
    S.on(g)
    pad = S.local([(2053.2, 894.6), (2057.2, 899.5), (2064.5, 905.0), (2086.6, 923.6), (2102.4, 918.0), (2112.8, 903.8), (2106.4, 898.6), (2098.2, 890.8), (2088.8, 881.9), (2081.5, 877.2), (2068.8, 871.8)])
    carpet(b, pad, Drawn(), S.origin, rim=(196, 192, 182), color=(196, 192, 182), mat=MATTE)
    blue = (84, 112, 146)
    for k in range(4):
        v = -9.75 + 6.5 * k
        r = A.rect(-9.0, v - 2.1, 9.0, v + 2.1)
        front(b, [*ccw(r), ccw(r)[0]], g + 0.2, g + 3.9, color=blue, mat=CORRUGATED)
        lid(b, r, g + 3.9, color=(104, 130, 160), mat=PAINT)
        for i in range(5):
            f.lathe([(0.85, 0.0), (0.85, 0.35), (0.7, 0.35), (0.65, 0.05), (0.0, 0.05)], center=A.at(-7.0 + 3.5 * i, v, g + 3.9), sides=12, color=(60, 66, 72), mat=PAINT)
        b.tube([A.at(-9.0, v, g + 1.2), A.at(-11.0, v, g + 1.2)], 0.25, sides=8, color=(190, 192, 190), mat=PAINT)
    b.tube([A.at(-11.0, -10.0, g + 1.2), A.at(-11.0, 10.0, g + 1.2)], 0.3, sides=8, color=(190, 192, 190), mat=PAINT)
    for e, n in ((2103.65, 925.45), (2114.35, 922.3)):
        c = up(S.local([(e, n)])[0], level(71.23))
        b.lathe([(5.25, -0.6), (5.25, 0.15), (4.7, 0.15)], center=c, sides=36, color=(188, 184, 176), mat=CONCRETE)
        b.lathe([(4.72, 0.0), (4.72, 9.75), (4.6, 9.86), (0.0, 10.2)], center=c, sides=36, smooth=True, color=(58, 70, 80), mat=PAINT)
        for h in (2.4, 4.85, 7.3, 9.68):
            f.lathe([(4.72, h), (4.8, h), (4.8, h + 0.12), (4.72, h + 0.12)], center=c, sides=36, color=(78, 90, 98), mat=PAINT)
        f.lathe([(0.0, 10.15), (0.45, 10.15), (0.45, 10.5), (0.0, 10.5)], center=c, sides=10, color=(200, 204, 204), mat=PAINT)
        rail = [np.array((c[0] + 4.95 * np.cos(a), c[1], c[2] - 4.95 * np.sin(a))) for a in (-1.94, -1.85)]
        for p in rail:  # a ladder on the side of the yard
            f.beam(p + (0, 0.2, 0), p + (0, 10.7, 0), 0.05, 0.05, caps=False, color=(150, 154, 156), mat=METAL)
        for h in np.arange(0.5, 10.5, 0.33):
            f.beam(rail[0] + (0, h, 0), rail[1] + (0, h, 0), 0.03, 0.03, caps=False, color=(150, 154, 156), mat=METAL)
    B = S.frame(2112, 948, -16)
    g1 = level(71.0)
    for v, h, tone in ((4.7, 5.2, (112, 124, 116)), (-0.6, 5.2, (112, 124, 116)), (-9.0, 4.6, (70, 78, 82))):
        r = B.rect(-8.8, v - 1.8, 7.6, v + 1.8)
        front(b, [*ccw(r), ccw(r)[0]], g1 - 0.6, g1 + h, color=tone, mat=CORRUGATED)
        lid(b, r, g1 + h, color=tone, mat=PAINT)
        f.box(B.at(5.4, v, g1 + h + 0.3), (3.2, 0.6, 2.8), yaw=B.heading, color=(104, 128, 146), mat=PAINT)
        f.tube([B.at(-6.4, v, g1 + h - 0.1), B.at(-6.4, v, g1 + h + 1.5)], 0.22, sides=8, color=(150, 152, 150), mat=METAL)
    # Cooling tower of three cells: louvers all round, fans on top.
    fans(b, B, -23.5, -14.3, -18.0, -1.6, g1 + 4.4, 3, 1, r=2.0, color=(196, 200, 200), h=1.9)
    r = B.rect(-23.4, -14.2, -18.1, -1.7)
    front(b, [*r, r[0]], g1 - 0.6, g1 + 4.4, color=(96, 100, 102), mat=CORRUGATED)
    for box, h in (((-28.4, 7.4, -17.5, 10.6), 3.3), ((-23.6, 3.9, -17.2, 7.4), 3.6)):
        r = B.rect(*box)
        front(b, [*r, r[0]], g1 - 0.6, g1 + h, color=(120, 122, 128), mat=CORRUGATED)
        lid(b, r, g1 + h, color=(74, 74, 84), mat=PAINT)
    for u, v in ((-27.6, -20.6), (-24.6, -20.4)):
        b.lathe([(1.15, -0.5), (1.15, 2.9), (0.8, 3.3), (0.0, 3.45)], center=B.at(u, v, g1), sides=18, smooth=True, color=(226, 228, 226), mat=PAINT)
    for k in range(3):
        f.tube([B.at(-31.0, -17.4 + 0.5 * k, g1 + 3.9), B.at(-18.4, -17.4 + 0.5 * k, g1 + 3.9), B.at(-18.4, -14.2, g1 + 3.9)], 0.16, sides=7, color=(190, 192, 190), mat=PAINT)
    for u in (-30.0, -24.4, -18.6):
        f.box(B.at(u, -16.9, g1 + 1.7), (0.2, 4.4, 1.5), yaw=B.heading, color=(150, 152, 150), mat=PAINT)
    north = [B(*p) for p in ((-30.0, 12.0), (12.0, 12.0), (12.0, -12.5), (-24.0, -12.5), (-30.0, -5.0))]
    S.place("sj-yard", "St. Jude plant yard", "Chillers, generators and two round tanks beside the data center. Only one of the tanks stood here in 2017.", pad, g, g + 10.2, also=[north])


def chicken(S, T):
    """The newest restaurant on the campus's edge: brick box, two steel canopies over the drive-through, bright red script."""
    b, f = S.main, S.fine
    F = S.frame(1994.2, 1270.6, -5.2)
    g = float(np.median(T([(1980, 1270), (2005, 1268), (1995, 1255), (1995, 1282)]))) + 0.15
    lot = S.local([(1968, 1212), (1966, 1290), (1974, 1296), (2012, 1287), (2026, 1276), (2030, 1250), (2026, 1218), (2020, 1211)])
    walk = [F(*p) for p in ((-16.6, -9.6), (16.0, -9.6), (16.0, 5.6), (-16.6, 5.6))]
    floor = Drawn.under(lot, S.origin)
    carpet(b, lot, floor, S.origin, lift=0.09, holes=[walk], color=(112, 111, 109), mat=MATTE)
    carpet(b, walk, floor, S.origin, lift=0.17, rim=(190, 186, 176), color=(190, 186, 176), mat=MATTE)
    for u0, v0, u1, v1 in ((-26.5, -49.0, 26.5, -46.4), (-27.5, -39.0, -25.0, -14.0), (-20.0, -29.5, 14.0, -26.6), (25.5, -38.0, 28.5, 12.0), (-24.0, 15.5, 22.0, 18.0), (-26.0, -8.0, -21.5, 10.0)):
        bed = [F(*p) for p in rounded([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], dict.fromkeys(range(4), 1.1))]
        inside = shapely.Polygon(bed).intersection(shapely.Polygon(lot).buffer(-0.5))
        if inside.geom_type == "Polygon" and inside.area > 4:
            carpet(b, list(inside.exterior.coords)[:-1], floor, S.origin, lift=0.19, rim=(186, 182, 172), color=(88, 100, 54), mat=TURF)
    S.on(g)
    brick, dark = {"color": (150, 112, 90), "mat": BRICK}, {"color": (66, 56, 50), "mat": CLADDING}
    ring = [F(*p) for p in ((-14.3, -6.6), (6.2, -6.6), (6.2, -7.6), (13.6, -7.6), (13.6, 5.2), (-14.3, 5.2))]
    shop = b.glazing(bay=2.6, storey=3.4, w=2.2, h=2.4, lift=-0.1, recess=0.1, mull=(1.1, 0), bar=0.06, frame=(60, 52, 46), glass=(46, 48, 46), mirror=0.15, use=SHOP, shop=True, seed=0.3, level=0.06, cool=0.2)
    q = ccw(ring)
    front(b, [*q, q[0]], g - 1.0, g + 0.3, **brick)
    n = len(q)
    for i in range(n):
        a, c = q[i], q[(i + 1) % n]
        front(b, [a, c], g + 0.3, g + 3.7, part=shop if i in (0, 3, 4) else 0, rows=1, margin=0.6, **brick)
        front(b, [a, c], g + 3.7, g + 6.2, **(dark if i in (3, 4) else brick))
        ledge(b, [a, c], g + 5.95, g + 6.25, 0.12, 0.3, color=(58, 50, 46), mat=PAINT)
    roof(b, q, g + 5.4, parapet=0.8, wall=(58, 50, 46), color=(226, 224, 218), mat=PAINT)
    equipment(b, q, g + 5.4, seed=11, density=0.9, big=False)
    script = {"font": "leckerli-one", "color": (226, 24, 44), "mat": LAMP, "light": 0.22, "prog": WITH_POWER, "depth": 0.12, "side": (120, 16, 26)}
    for (u, v), (ru, rv), cap in (((13.75, -1.2), (0, 1), 1.0), ((0.0, 5.35), (-1, 0), 1.0), ((-4.0, -6.75), (1, 0), 0.9)):
        r = np.asarray(F(ru, rv)) - np.asarray(F(0, 0))
        b.text("Chick-fil-A", F.at(u, v, g + 4.3), right=(r[0], 0, -r[1]), cap=cap, **script)
    # Canopies over the ordering and the pick-up lane.
    for u0, v0, u1, v1 in ((-13.0, 5.9, 8.0, 12.4), (-8.0, -24.0, 12.0, -17.0)):
        r = F.rect(u0, v0, u1, v1)
        b.prism(shapely.Polygon(ccw(r)), g + 3.5, g + 3.9, bottom=True, color=(232, 230, 224), mat=PAINT)
        for u in np.linspace(u0 + 1.2, u1 - 1.2, 4):
            for v in (v0 + 0.4, v1 - 0.4):
                b.tube([F.at(u, v, g - 0.1), F.at(u, v, g + 3.5)], 0.10, sides=6, color=(66, 56, 50), mat=PAINT)
            f.box(F.at(u, (v0 + v1) / 2, g + 3.47), (1.0, 0.06, 0.3), yaw=F.heading, color=(255, 246, 228), mat=LAMP, light=7.0, prog=WITH_LAMPS)
    top = floor.patch(*floor.box)
    for k in range(17):
        a, c = (up(p, float(top([np.add(p, S.origin)])[0]) + 0.075) for p in (F(-24 + 2.75 * k, -46.0), F(-24 + 2.75 * k, -40.6)))
        f.beam(a, c, 0.1, 0.012, color=(226, 224, 214))
    for u, v in ((-20, -34), (24, -34), (24, 10), (-22, 14)):
        lights(f, F(u, v), g, h=7.2)
    S.place("chicken-uptown", "Chick-fil-A Uptown", "Restaurant with two drive-through lanes, opened on September 25, 2025.", q, g, g + 7)


def build(S):
    T = Terrain()
    tower_site(S, T)
    garage4(S, T)
    plant_yard(S, T)
    chicken(S, T)
