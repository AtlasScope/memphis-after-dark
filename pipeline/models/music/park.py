"""Two spots on the Overton Park greensward: the copper soldier of 1926 on Veterans Plaza, and the rim of Rainbow Lake.

Positions come from lidar and imagery. The soldier's pose follows an old postcard, his place between two raised beds, the flags and the
stone walls a photograph of 2012; plaques and planting are simplified.
"""
from scipy.spatial import ConvexHull

from .kit import *  # noqa: F403

LIME = dict(color=(160, 152, 134), mat=MATTE)
CONC = dict(color=(150, 142, 126), mat=CONCRETE)
COPPER = dict(color=(76, 98, 89), mat=MATTE)
BRONZE = dict(color=(74, 54, 36), mat=METAL)
AXIS = 15.0  # the way from the plaza to the soldier

LAKE = 77.03 - NAVD  # its surface in the lidar of 2017
SHORE = ((6211.2, 442.2), (6212.0, 437.5), (6215.9, 425.8), (6220.7, 417.1), (6229.6, 404.8), (6233.0, 397.4), (6233.7, 390.4), (6233.3, 381.9), (6232.1, 366.9), (6236.0, 359.1), (6240.9, 343.1),
         (6237.5, 328.0), (6227.2, 310.5), (6222.8, 295.9), (6222.8, 276.9), (6228.7, 275.0), (6258.0, 285.7), (6266.3, 281.3), (6272.7, 286.7), (6274.6, 298.3), (6275.1, 312.0), (6268.3, 326.1),
         (6267.8, 339.7), (6268.5, 346.6), (6271.7, 352.4), (6283.8, 364.4), (6286.2, 367.9), (6288.2, 371.7), (6289.5, 375.6), (6289.6, 379.5), (6288.5, 382.3), (6285.8, 384.5), (6282.1, 385.6),
         (6273.1, 388.7), (6260.9, 393.2), (6254.4, 397.2), (6249.0, 401.7), (6242.9, 408.1), (6237.4, 416.4), (6234.5, 423.4), (6232.2, 432.6), (6231.0, 438.3), (6228.8, 442.7), (6222.8, 446.6),
         (6215.3, 447.8), (6212.3, 445.1))


def lake(S):
    """Concrete rim round the shallow pond; its water is drawn with the other lakes."""
    p = shapely.Polygon(S.local(SHORE)).buffer(2, join_style="round").buffer(-2, join_style="round").simplify(0.25)
    ring = np.array(shapely.geometry.polygon.orient(p).exterior.coords)[:-1]
    run(S.main, ring, [(-0.5, -0.8), (-0.32, 0.2), (-0.26, 0.24), (0.3, 0.28), (0.34, 0.24), (0.36, -0.5)], LAKE, True, **CONC)
    S.place("rainbow-lake", "Rainbow Lake", "Shallow pond of two acres, made about 1910. It is named for lights that once shone up through a curtain of water.",
            ring, LAKE - 0.2, LAKE + 0.3, clear=False)


def rock(b, F, y, front=2.05, back=1.62, half=1.68, wide=1.12, seed=9, **look):
    """Rough-hewn block that rises towards its front."""
    r = np.random.default_rng(seed)
    a = np.linspace(0, 2 * np.pi, 15)[:-1]
    e = lambda t: np.sign(t) * np.abs(t) ** 0.55
    p = []
    for h, k in ((-0.6, 1.06), (0.5, 1.02), (1.15, 0.97), (None, 0.84)):
        x, z = e(np.cos(a)) * half * k + r.normal(0, 0.05, 14), e(np.sin(a)) * wide * k + r.normal(0, 0.05, 14)
        up_ = back + (front - back) * (x + half) / (2 * half) if h is None else h + r.normal(0, 0.05, 14)
        p.append(np.stack([x, z, up_], 1))
    p = np.concatenate(p)
    H = ConvexHull(p)
    T = p[H.simplices]
    q = np.array([[F.at(u, v, y + h) for u, v, h in t] for t in T])
    n = np.array([np.array(F.at(*v)) - np.array(F.at(0, 0, 0)) for v in H.equations[:, :3]])
    tone = r.uniform(0.9, 1.1, (len(q), 1)) * np.asarray(look.pop("color"), float)
    facing(b, np.concatenate([q, q[:, 2:]], 1), n, color=tone, **look)


def soldier(b, F, y, k=1.28, **look):
    """Infantryman of 1917 who storms uphill with his rifle lowered. u of the frame is where he looks; y: under his front foot."""
    P = lambda x, h, z=0.0: np.array(F.at(x * k, z * k, y + h * k))
    t = lambda pts, radii, n=8: b.tube([P(*q) for q in pts], [q * k for q in radii], sides=n, **look)
    t([(0.02, 0.80, -0.1), (0.24, 0.70, -0.12), (0.41, 0.53, -0.12), (0.42, 0.30, -0.12), (0.41, 0.09, -0.12)], [0.13, 0.11, 0.08, 0.075, 0.055])
    t([(0.0, 0.80, 0.1), (-0.17, 0.58, 0.12), (-0.33, 0.35, 0.13), (-0.48, 0.12, 0.13), (-0.60, -0.08, 0.13)], [0.13, 0.11, 0.08, 0.075, 0.055])
    for x, h, z, lift in ((0.36, 0.0, -0.12, 0.0), (-0.66, -0.17, 0.13, 0.05)):  # boots
        t([(x - 0.02, h + 0.06 + lift, z), (x + 0.12, h + 0.06, z), (x + 0.25, h + 0.04, z)], [0.055, 0.06, 0.045], 7)
    t([(-0.02, 0.72), (0.04, 0.88), (0.13, 1.06), (0.23, 1.24), (0.30, 1.34), (0.35, 1.41)], [0.2, 0.165, 0.19, 0.2, 0.13, 0.07], 11)
    # Skirts of the long coat, blown back.
    t([(0.05, 0.92), (-0.02, 0.76), (-0.12, 0.58), (-0.24, 0.40)], [0.165, 0.21, 0.265, 0.30], 11)
    b.lathe([(0.0, 0.0), (0.27 * k, 0.012)], center=P(-0.25, 0.395), sides=10, **look)
    t([(-0.06, 1.05), (-0.03, 1.12), (0.05, 1.32), (0.09, 1.38)], [0.10, 0.17, 0.17, 0.10], 8)  # pack
    t([(-0.02, 1.36, -0.16), (0.10, 1.44, 0.0), (-0.02, 1.36, 0.16)], [0.05, 0.055, 0.05], 6)  # rolled blanket
    c = P(0.42, 1.52)
    ball(b, (c[0], -c[2]), c[1], 0.108 * k, 9, 7, **look)
    turned(b, (c[0], -c[2]), [(0.10 * k, c[1] + 0.035 * k), (0.215 * k, c[1] + 0.03 * k), (0.2 * k, c[1] + 0.055 * k), (0.135 * k, c[1] + 0.08 * k), (0.115 * k, c[1] + 0.13 * k), (0.06 * k, c[1] + 0.17 * k), (0.0, c[1] + 0.18 * k)], 12, **look)
    t([(0.24, 1.27, -0.2), (0.10, 1.12, -0.31), (0.0, 0.98, -0.31), (0.12, 0.93, -0.25), (0.23, 0.93, -0.16)], [0.075, 0.07, 0.06, 0.05, 0.045], 7)
    t([(0.27, 1.27, 0.2), (0.40, 1.12, 0.25), (0.50, 1.00, 0.22), (0.62, 1.02, 0.12), (0.72, 1.05, 0.02)], [0.075, 0.07, 0.06, 0.05, 0.045], 7)
    t([(-0.12, 0.84, -0.2), (0.08, 0.90, -0.17), (0.24, 0.945, -0.13)], [0.05, 0.045, 0.03], 5)  # rifle and bayonet
    t([(0.22, 0.945, -0.13), (0.80, 1.075, -0.02), (1.14, 1.15, 0.045)], [0.03, 0.026, 0.018], 5)
    t([(1.14, 1.16, 0.045), (1.52, 1.245, 0.115)], [0.014, 0.004], 4)


def belle(b, F, y, **look):
    """Woman in a dress of the 1940s who shades her eyes and looks up. u of the frame is where she looks."""
    P = lambda x, h, z=0.0: np.array(F.at(x, z, y + h))
    t = lambda pts, radii, n=8: b.tube([P(*q) for q in pts], radii, sides=n, **look)
    for z in (-0.09, 0.08):
        t([(0.0, 0.62, z), (0.01, 0.36, z), (0.0, 0.08, z)], [0.07, 0.055, 0.035], 7)
        t([(-0.05, 0.05, z), (0.05, 0.035, z), (0.15, 0.03, z)], [0.035, 0.04, 0.025], 6)
    t([(0.0, 0.52), (0.0, 0.72), (0.0, 0.92), (0.0, 1.04), (0.01, 1.20), (0.0, 1.34), (-0.01, 1.41), (-0.01, 1.47)], [0.235, 0.205, 0.165, 0.125, 0.165, 0.155, 0.07, 0.05], 11)
    c = P(0.0, 1.57)
    ball(b, (c[0], -c[2]), c[1], 0.105, 9, 7, **look)
    c = P(-0.05, 1.59)
    ball(b, (c[0], -c[2]), c[1], 0.125, 9, 6, **look)
    t([(0.0, 1.34, 0.17), (-0.02, 1.12, 0.22), (0.05, 0.92, 0.21)], [0.05, 0.043, 0.03], 7)
    t([(0.0, 1.35, -0.17), (0.08, 1.45, -0.36), (0.13, 1.62, -0.17), (0.14, 1.65, -0.02)], [0.05, 0.043, 0.032, 0.02], 7)


def veterans(S):
    b, d = S.main, S.fine
    F = S.frame(6026.3, 261.0, AXIS)
    ground = float(S.ground(F(0, 0)))
    # Two raised beds with walls of cast stone.
    for s in (1, -1):
        a = np.radians(np.linspace(52, 134, 21)) * s
        arc_ = lambda r: np.stack([r * np.cos(a), r * np.sin(a)], 1)
        ring = lambda r0, r1: F.ring(*np.concatenate([arc_(r0), arc_(r1)[::-1]]))
        top = ground + 0.62
        prism(b, ring(5.95, 9.85), ground - 0.8, top, **LIME)
        lid(b, ring(6.3, 9.5), top + 0.01, color=(62, 47, 38), mat=MATTE)
        r = np.random.default_rng(1926 + s)
        for t, q in zip(r.uniform(56, 130, 46), r.uniform(6.6, 9.2, 46)):
            p = F(q * np.cos(np.radians(t)), s * q * np.sin(np.radians(t)))
            shrub(d, p, top, 0.17, 0.2, int(q * 1e4), ((46, 62, 38), (74, 66, 92), (118, 102, 52))[r.integers(3)], 14)
        p = F(0.0, 7.9 * s)
        prism(b, S.frame(*(np.array(p) + S.origin), AXIS).rect(-0.32, -0.32, 0.32, 0.32), top - 0.1, top + 0.55, **LIME)
        urn(b, p, top + 0.55, 0.85, 12, **LIME)
    # The soldier looks across the way, his back to the north.
    D = S.frame(6026.3, 261.0, AXIS - 90)
    rock(b, D, ground, color=(116, 108, 96), mat=MATTE)
    soldier(b, D, ground + 1.93, **COPPER)
    f = S.face(D(1.68, -0.62), D(1.68, 0.62), ground)
    f.blocks([(0.02, 1.22, 0.42, 1.32)], 0.05, -0.2, **BRONZE)
    for h in np.arange(0.52, 1.2, 0.075):
        d_ = [(0.1 + 0.36 * i, 0.4 + 0.36 * i, h, h + 0.028) for i in range(3)]
        f.blocks(d_, 0.056, 0.05, faces="f", fine=True, color=(128, 98, 62), mat=METAL)
    # Limestone walls that carry the names of later wars.
    for c, turn, L, n in (((6011.9, 265.7), -66, 6.6, 5), ((6017.0, 249.9), -66, 6.6, 3)):
        W = S.frame(*c, turn)
        g = float(S.ground(W(0, 0)))
        prism(b, W.rect(-L / 2, -0.2, L / 2, 0.2), g - 0.8, g + 1.65, **LIME)
        prism(b, W.rect(-L / 2 - 0.15, -0.36, L / 2 + 0.15, 0.36), g - 0.8, g + 0.14, **LIME)
        f = S.face(W(-L / 2, -0.2), W(L / 2, -0.2), g)
        for s in f.row(L / n):
            f.blocks([(s - 0.5, s + 0.5, 0.42, 1.42)], 0.03, 0.0, **BRONZE)
            f.blocks([(s - 0.42, s + 0.42, h, h + 0.02) for h in np.arange(0.5, 1.36, 0.07)], 0.034, 0.03, faces="f", fine=True, color=(122, 94, 60), mat=METAL)
    # Memorial to the bomber Memphis Belle and to the woman she was named for.
    M = S.frame(6010.4, 277.4, AXIS)
    g = float(S.ground(M(0, 0)))
    prism(b, M.rect(-2.3, -2.3, 2.3, 2.3), g - 0.5, g + 0.16, **CONC)
    prism(b, M.rect(-0.75, -0.6, 0.75, 0.6), g, g + 0.95, **LIME)
    prism(b, M.rect(-0.85, -0.7, 0.85, 0.7), g, g + 0.34, **LIME)
    f = S.face(M(-0.75, -0.6), M(0.75, -0.6), g)
    f.blocks([(0.2, 1.3, 0.42, 0.88)], 0.03, 0.0, **BRONZE)
    belle(b, S.frame(6010.4, 277.4, AXIS - 90), g + 0.95, color=(70, 62, 48), mat=METAL)
    for p, h, look in (((6024.0, 273.4), 8.6, {}), ((6025.6, 277.0), 8.6, dict(stripes=((166, 28, 44), (166, 28, 44)), canton=(28, 44, 98))), ((6017.4, 270.6), 7.0, dict(stripes=((16, 16, 18), (16, 16, 18)), canton=(16, 16, 18)))):
        q = np.array(p) - S.origin
        g = float(S.ground(q))
        mast(b, q, g - 0.2, g + h, 0.06, (196, 196, 194))
        flag(b, q, g + h - 0.3, 1.8, 1.1, 0.7, **look)
    S.place("veterans-plaza", "Veterans Plaza", "The copper soldier of 1926 is the work of Nancy Coonsman Hahn. A plaque on the plaza says that schoolchildren gave the pennies it was cast from.",
            F.ring((-9.9, -9.9), (9.9, -9.9), (9.9, 9.9), (-9.9, 9.9)), ground, ground + 4.4, clear=False)
