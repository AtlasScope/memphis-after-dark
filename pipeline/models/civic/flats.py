"""New flats between the Pyramid and the Snuff District: Harborside at Conwood Flats (2025) and Uptown Flats (2018).

Both are missing from the lidar of 2017 and Harborside from every map of buildings, so its plan comes from the aerial of June
2025. That picture leans by 0.43 m for each metre of height, which gives the heights (16.5 and 11 m) and shows the east
fronts: five and three storeys, brick frames round pale panels, one dark green wall. All other fronts repeat them.
Zero is 70.5 m above sea level, the axes are those of the Snuff District.
"""
from town import *

BRICK_, PALE, TOP, GREEN = dict(color=(150, 92, 80), mat=BRICK), dict(color=(208, 208, 202), mat=MATTE), dict(color=(190, 196, 200), mat=MATTE), dict(color=(62, 92, 92), mat=PAINT)
G, F1, H = -0.8, 3.0, 15.6  # street, first upper floor, parapet


def harborside(m, f):
    kw = dict(frame=(206, 206, 202), use=FLATS, blinds=0.5)
    wide = m.glazing(4.75, 3.05, 3.0, 1.75, lift=0.0, recess=0.12, mull=(0.75, 0), **kw)
    dark = m.glazing(4.75, 3.05, 3.0, 1.95, lift=0.0, recess=0.16, mull=(0.75, 0), **(kw | {"frame": (58, 60, 62)}))
    top = m.glazing(4.75, 3.1, 2.2, 1.6, lift=0.0, recess=0.1, mull=(0.73, 0), **kw)
    punch = m.glazing(2.4, 3.05, 1.0, 1.6, lift=0.0, recess=0.12, mull=(0, 0.8), **kw)
    shop = m.glazing(4.75, 3.6, 4.2, 3.1, lift=-0.1, recess=0.3, mull=(1.05, 2.4), frame=(52, 54, 56), use=HOTEL + ONE_ROOM, shop=True, level=0.016)
    base = m.glazing(4.75, 3.6, 3.0, 1.9, lift=0.1, recess=0.12, mull=(0.75, 0), **kw)

    def front(a, c, order, ground="home", deep=0.45):
        """One side of a wing. order: a letter for every bay: W pale, B brick, G green, repeated as often as it takes."""
        t, o, n = axes(a, c)
        k = max(1, int(round(n / 4.75)))
        w = n / k
        P = lambda i: tuple(np.asarray(a, float) + t * (i * w))
        first = shop if ground == "shop" else base
        wall(m, a, c, G - 2.6, G, **BRICK_)
        wall(m, a, c, G, F1 - 0.2, part=first, cols=k, rows=1, **BRICK_)
        wall(m, a, c, F1 - 0.2, F1, **BRICK_)
        i = 0
        while i < k:
            kind = order[i % len(order)]
            j = i
            while j < k and order[j % len(order)] == kind:
                j += 1
            style, part = {"W": (PALE, wide), "B": (BRICK_, dark), "G": (GREEN, None)}[kind]
            wall(m, P(i), P(j), F1, F1 + 9.15, **(style | ({} if part is None else {"part": part, "cols": j - i, "rows": 3})))
            i = j
        wall(m, a, c, F1 + 9.15, F1 + 12.0, part=top, cols=k, rows=1, **TOP)
        wall(m, a, c, F1 + 12.0, H, **TOP)
        # Brick frames round the pale fields; the shadow line under the light top floor.
        for i in range(k + 1):
            if "B" in (order[(i - 1) % len(order)], order[i % len(order)]):
                span = G - 0.5, F1 + 9.15
                ribs(m, a, c, [i * w], *span, deep, 0.22, free=span if i in (0, k) else None, **BRICK_)
        rails(m, a, c, [F1 + 9.1], 0.24, 0.26, **BRICK_)
        rails(f, a, c, [H - 0.24], 0.24, 0.16, color=(168, 170, 170), mat=METAL)

    street, yard = "WBWWBWWB", "WWB"
    north, middle, south = rect(-30.2, -86.0, 15.6, -58.6), rect(-31.0, -147.2, 15.6, -126.6), rect(-31.0, -202.0, 15.2, -181.2)
    bar1, west, bar2, last = rect(-7.4, -126.6, 15.6, -86.0), rect(-31.0, -181.2, -10.4, -147.2), rect(-15.0, -246.6, 7.0, -202.0), rect(-31.0, -270.4, 15.0, -246.6)
    # Front Street from north to south, seen from outside left to right is south to north.
    front((15.6, -147.2), (15.6, -126.6), "WBBB", "shop")
    front((15.6, -122.4), (15.6, -77.2), "BWWBWWBW", "shop")
    front((15.6, -72.2), (15.6, -58.6), "BBW", "shop")
    front((15.2, -202.0), (15.2, -181.2), "WBBW", "shop")
    front((15.0, -270.4), (15.0, -246.6), "WBBGG", "shop")
    # The corner in green glass and the entrance in white, both a little in front.
    for v0, v1, style, part in ((-126.6, -122.4, GREEN, dark), (-77.2, -72.2, PALE, wide)):
        ring = rect(12.0, v0, 16.9, v1)
        for i in (0, 1, 2):
            a, c = side(ring, i)
            wall(m, a, c, G - 1.0, F1, part=shop, cols=1, rows=1, **style)
            wall(m, a, c, F1, F1 + 12.2, part=part, cols=1, rows=4, **style)
            wall(m, a, c, F1 + 12.2, H + 0.5, **style)
        lid(m, ring, H + 0.5, color=MEMBRANE, mat=MATTE)
    # The side set back behind the drive has small windows and two large frames.
    a, c = side(bar2, 1)
    n = axes(a, c)[2]
    wall(m, a, c, G - 1.0, F1, part=shop, cols=9, rows=1, **BRICK_)
    wall(m, a, c, F1, F1 + 12.2, part=punch, cols=18, rows=4, **PALE)
    wall(m, a, c, F1 + 12.2, H, **PALE)
    for s in (17.0, 27.0):
        ribs(m, a, c, [s - 3.4, s + 3.4], F1 + 0.6, F1 + 9.4, 0.4, 0.5, **GREEN)
        rails(m, tuple(np.asarray(a) + (0, s - 3.6)), tuple(np.asarray(a) + (0, s + 3.6)), [F1 + 0.6, F1 + 9.0], 0.4, 0.5, **GREEN)
    # Ends, yards and the long side to the railway.
    front((15.6, -58.6), (-30.2, -58.6), yard)
    for ring, sides in ((north, (0, 3)), (middle, (3,)), (west, (3,)), (south, (3,)), (last, (3, 0)), (bar1, (3,)), (bar2, (3,)), (west, (1,))):
        for i in sides:
            a, c = side(ring, i)
            if ring is north and i == 0:
                c = (-7.4, -86.0)
            front(a, c, yard)
    front((-7.4, -126.6), (-31.0, -126.6), yard)
    front((15.6 - 26.0, -147.2), (15.6, -147.2), yard)
    front((15.2, -181.2), (-10.4, -181.2), yard)
    front((-31.0, -202.0), (-15.0, -202.0), yard)
    front((7.0, -202.0), (15.2, -202.0), yard)
    front((-15.0, -246.6), (-31.0, -246.6), yard)
    front((15.0, -246.6), (7.0, -246.6), yard)
    whole = shapely.union_all([Polygon(r) for r in (north, middle, south, bar1, west, bar2, last)]).buffer(0.02, join_style="mitre")
    lid(m, whole, H - 0.7, color=MEMBRANE, mat=MATTE, ao=0.92)
    for g in getattr(whole, "geoms", [whole]):
        r = np.asarray(ccw(list(g.exterior.coords)[:-1]))
        for p, q in zip(r, np.roll(r, -1, 0)):
            blk_ = np.asarray(axes(p, q)[1]) * 0.3
            m.flat([up(q - blk_, H - 0.7), up(p - blk_, H - 0.7), up(p - blk_, H), up(q - blk_, H)], [(0, 1, 2, 3)], ao=0.8, **TOP)
            m.flat([up(p, H), up(q, H), up(q - blk_, H), up(p - blk_, H)], [(0, 1, 2, 3)], color=(176, 178, 178), mat=METAL)

    # Yards: a pool to the west, courts for pickleball and a lawn for dogs in the middle, patios in the south.
    deck = dict(color=(190, 182, 168), mat=CONCRETE)
    d = 0.1
    blk(m, -27.0, -7.4, -126.6, -86.0, -5.0, d, **deck)
    blk(m, -26.9, -26.6, -126.6, -86.0, d, d + 1.3, **BRICK_)
    blk(m, -20.4, -13.2, -106.2, -90.6, d, d + 0.12, color=(214, 212, 204), mat=CONCRETE)
    m.flat([up((-19.8, -105.6), d + 0.13), up((-13.8, -105.6), d + 0.13), up((-13.8, -91.2), d + 0.13), up((-19.8, -91.2), d + 0.13)], [(0, 1, 2, 3)], color=(120, 190, 208), mat=POOL, light=0.007, prog=WITH_LAMPS)
    blk(m, -22.0, -10.4, -122.4, -109.6, d, d + 0.1, color=(170, 160, 146), mat=CONCRETE)
    for v in grid(-120.0, -112.0, 2):
        for u in (-19.0, -14.4):
            blk(f, u - 1.1, u + 1.1, v - 0.5, v + 0.5, d, d + 0.8, color=(96, 78, 66), mat=WOOD)
    for v in grid(-104.0, -92.0, 9):
        for u in (-24.4, -22.6):
            blk(f, u - 0.35, u + 0.35, v - 0.9, v + 0.9, d, d + 0.45, color=(206, 204, 198), mat=PAINT)
    blk(m, -10.4, 14.6, -181.2, -147.2, -5.0, d, **deck)
    m.flat([up((-1.0, -157.0), d + 0.03), up((7.6, -157.0), d + 0.03), up((7.6, -149.4), d + 0.03), up((-1.0, -149.4), d + 0.03)], [(0, 1, 2, 3)], color=(92, 124, 68), mat=TURF)
    field = lambda u0, v0, u1, v1, y, color: m.flat([up((u0, v0), y), up((u1, v0), y), up((u1, v1), y), up((u0, v1), y)], [(0, 1, 2, 3)], color=color, mat=MATTE)
    field(-0.6, -175.8, 8.8, -158.2, d + 0.03, (74, 92, 142))
    for v0, v1 in ((-173.4, -167.6), (-166.4, -160.6)):
        field(0.6, v0, 7.0, v1, d + 0.05, (88, 158, 206))
    for v in (-173.4, -170.5, -167.6, -166.4, -163.5, -160.6):
        blk(f, 0.6, 7.0, v - 0.04, v + 0.04, d + 0.04, d + 0.06, color=(232, 232, 228), mat=PAINT)
    railing(f, [(-1.0, -176.4, d), (9.2, -176.4, d), (9.2, -148.6, d), (-1.0, -148.6, d)], h=1.6, post=3.0, kind="cables", color=(48, 48, 50))
    blk(m, -30.6, -15.0, -246.6, -202.0, -5.0, d, **deck)
    railing(f, [(-30.5, -246.0, d), (-30.5, -202.4, d)], h=1.1, post=2.4, kind="cables", color=(60, 60, 62))
    for v in grid(-243.0, -206.0, 6):
        blk(m, -21.0, -15.0, v - 0.12, v + 0.12, d, d + 1.7, color=(176, 172, 164), mat=PAINT)
    # Flat canopies over the shops.
    for v0, v1 in ((-190.6, -184.8), (-197.4, -191.8), (-259.6, -254.6), (-253.6, -248.8), (-146.2, -140.4)):
        blk(m, 15.2, 17.6, v0, v1, 2.5, 2.75, skip="", color=(222, 222, 218), mat=METAL)
    # Condensers stand in clusters all over the roofs.
    for r, nu, nv in ((north, 5, 3), (bar1, 2, 5), (middle, 5, 2), (west, 2, 4), (south, 5, 2), (bar2, 2, 5), (last, 5, 2)):
        for u in grid(r[0][0] + 4.6, r[2][0] - 4.6, nu - 1):
            for v in grid(r[0][1] + 4.4, r[2][1] - 4.4, nv - 1):
                for du, dv in ((-0.75, -0.7), (0.75, -0.7), (-0.75, 0.7), (0.75, 0.7)):
                    blk(f, u + du - 0.4, u + du + 0.4, v + dv - 0.4, v + dv + 0.4, H - 0.72, H + 0.2, color=(150, 152, 152), mat=METAL)
    return [north, middle, south, bar1, west, bar2, last], whole


UPTOWN = [
    (0.8, 11.0, [(96.0, -150.0), (135.8, -150.0), (135.8, -57.6), (114.4, -57.6), (114.4, -137.4), (96.0, -137.4)]),
    (-0.4, 9.9, [(40.1, -265.8), (75.5, -265.8), (75.5, -253.2), (60.0, -253.2), (60.0, -185.4), (75.7, -185.4), (75.7, -173.0), (40.1, -173.0)]),
    (0.3, 10.5, [(99.3, -186.0), (99.3, -173.6), (135.0, -173.6), (135.0, -244.6), (114.0, -244.6), (114.0, -186.0)][::-1]),
]


def uptown_flats(m, f):
    """Three blocks of three storeys: pale siding on a brick base, windows in pairs, bays every third window."""
    pair_ = m.glazing(3.55, 3.05, 1.8, 1.6, lift=0.0, recess=0.08, mull=(0.9, 0.8), frame=(230, 230, 226), use=FLATS, blinds=0.55)
    siding, trim, base = dict(color=(200, 198, 188), mat=WOOD), dict(color=(228, 226, 218), mat=PAINT), dict(color=(152, 104, 88), mat=BRICK)
    plans = []
    for g, h, ring in UPTOWN:
        r = ccw(ring)
        plans.append((ring, h))
        for i in range(len(r)):
            a, c = r[i], r[(i + 1) % len(r)]
            n = axes(a, c)[2]
            k = max(1, int(round(n / 3.55)))
            wall(m, a, c, g - 3.0, g + 0.75, **base)
            wall(m, a, c, g + 0.75, g + 9.9, part=pair_, cols=k, rows=3, **siding)
            wall(m, a, c, g + 9.9, h + 0.2, **trim)
            rails(f, a, c, [h - 0.1], 0.35, 0.22, free=True, **trim)
            rails(f, a, c, [g + 3.75, g + 6.8], 0.22, 0.05, **trim)
            if n > 20:
                w = n / k
                for j in range(2, k - 1, 6):
                    P = lambda s, d: np.asarray(a, float) + axes(a, c)[0] * s + axes(a, c)[1] * d
                    q = [P(j * w, 0), P(j * w, 1.0), P((j + 2) * w, 1.0), P((j + 2) * w, 0)]
                    for p0, p1, cols in ((q[0], q[1], 0), (q[1], q[2], 2), (q[2], q[3], 0)):
                        wall(m, p0, p1, g - 1.0, g + 0.75, **base)
                        kw = dict(part=pair_, cols=2, rows=3) if cols else {}
                        wall(m, p0, p1, g + 0.75, g + 9.9, **kw, color=(172, 116, 98) if j % 12 == 2 else (200, 198, 188), mat=BRICK if j % 12 == 2 else WOOD)
                        wall(m, p0, p1, g + 9.9, h + 0.7, **trim)
                    wall(m, q[3], q[0], h - 0.35, h + 0.7, **trim)
                    lid(m, ccw(q), h + 0.7, color=(214, 212, 204), mat=MATTE)
        lid(m, r, h - 0.35, color=MEMBRANE, mat=MATTE, ao=0.92)
        for p, q in zip(np.asarray(r), np.roll(np.asarray(r), -1, 0)):
            o = np.asarray(axes(p, q)[1]) * 0.25
            m.flat([up(q - o, h - 0.35), up(p - o, h - 0.35), up(p - o, h + 0.2), up(q - o, h + 0.2)], [(0, 1, 2, 3)], ao=0.8, **trim)
            m.flat([up(p, h + 0.2), up(q, h + 0.2), up(q - o, h + 0.2), up(p - o, h + 0.2)], [(0, 1, 2, 3)], **trim)
        u0, v0 = np.min(r, 0)
        u1, v1 = np.max(r, 0)
        inside = Polygon(r).buffer(-4.0)
        for v in grid(v0 + 6, v1 - 6, 9):
            for u in (u0 + 12.5, u0 + 14.2, u1 - 12.0, u1 - 10.3):
                if inside.contains(shapely.Point(u, v)):
                    blk(f, u - 0.5, u + 0.5, v - 1.4, v + 1.4, h - 0.36, h + 0.4, color=(150, 152, 152), mat=METAL)
    return plans


def build(m, f):
    rings, whole = harborside(m, f)
    outline = [tuple(p) for p in np.asarray(whole.exterior.coords)[:-1]]
    ups = uptown_flats(m, f)
    return dict(places={"harborside": (outline, H), **{f"uptownflats{i}": (ring, h) for i, (ring, h) in enumerate(ups)}},
                extra=[rect(-27.0, -126.6, -7.4, -86.0), rect(-10.4, -181.2, 14.6, -147.2), rect(-30.6, -246.6, -15.0, -202.0), rect(-3.4, -150.8, 13.2, -134.0)])
