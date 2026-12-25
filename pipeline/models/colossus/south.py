"""South of Stateline Road: the Spam and Gun Range data centers, their batteries, and the power plant on Stanton Road."""
import numpy as np
import shapely

from . import plan
from . import yardstuff as yard
from .halls import barrel_tent, door, flat_hall, gabled, on_wall, roof_unit, shade, wallpack
from .heights import ground_at
from .kit import C, FABRIC, GALV, LOUVRE, MEMBRANE, PANEL, RIBBED, STEEL, TILTUP, deck, ladder, stairs
from .site import Site
from .steel import aframe, bus_run, cooler_frame, crane, mast, pipe_rack, switch
from .two import EAST, NORTH, SOUTH, WEST
from arch import ccw, grow, up
from mesh_format import CONCRETE, MATTE, PAINT

O = plan.objects()
g = lambda p: plan.y(float(ground_at(p[0], p[1])))
W, K, GR, B, R = yard.WHITE, yard.CREAM, yard.GREEN, yard.BLUE, yard.RED
STEELY = C["steel_painted_bluegrey"]


def bounds(name):
    r = plan.ring(name)
    return (*r.min(0), *r.max(0))


def spam(s):
    m, near = s.main(), s.fine("spam")
    beige = C["wall_tiltup_beige"]
    base = plan.y(83.9)
    hall = lambda name, h, roof: flat_hall(m, plan.ring(name), base, h, wall=beige, wall_mat=TILTUP, roof=roof, parapet=0.4, trim=(214, 210, 200))
    white = (236, 233, 225)
    top = hall("spam_main", 9.7, white)
    low = hall("spam_south", 9.4, (232, 230, 224))
    high = hall("spam_highbay", 12.6, C["roof_white"])
    # The eastern half is older and greyer; between north and south runs a low joint (picture of August 2025)
    deck(m, shapely.box(1819.0, -17304.6, 1913.4, -17107.1), top + 0.05, color=(205, 206, 204), mat=MEMBRANE)
    m.box(up((1813.2, -17216.4), top + 0.1), (200.6, 0.3, 0.5), color=(214, 212, 204), mat=PAINT, skip=("-y",))
    # In satellite images of November 2026 the weathered roofs have turned white
    fresh = s.main("spam_roof")
    for name, y in (("spam_main", top), ("spam_south", low), ("spam_highbay", high)):
        deck(fresh, shapely.Polygon(plan.ring(name)).buffer(-0.45, join_style=2), y + 0.14, color=(240, 241, 240), mat=MEMBRANE)
    # Row of vents along the western edge and refrigeration pipes on low stands
    for n in (17122.0, 17137.7, 17153.4, 17168.8, 17184.5, 17200.2, 17215.0, 17231.0, 17246.7, 17262.4, 17275.8, 17289.6):
        near.box(up((1732.0, -n), top + 0.5), (2.4, 1.0, 2.2), color=(120, 118, 112), mat=PAINT, skip=("-y",))
    for a, c, y in (((1692, -17311), (1908, -17311), low), ((1692.5, -17311), (1692.5, -17377), low), ((1692.5, -17377), (1692.5, -17411), high), ((1692.5, -17411), (1794, -17411), high), ((1811, -17311), (1811, -17352), low), ((1811, -17352), (1894, -17352), low), ((1894, -17352), (1894, -17387), low)):
        d = np.subtract(c, a)
        n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
        for o in (-0.55, 0.0, 0.55):
            near.tube([up(np.array(a) + n * o, y + 0.75), up(np.array(c) + n * o, y + 0.75)], 0.19 if o else 0.26, sides=5, color=(170, 172, 168), mat=PAINT)
        for p in plan.along([a, c], 7.0, 1, 1)[0]:
            near.box(up(p, y + 0.3), (1.8, 0.5, 0.2) if abs(d[1]) > abs(d[0]) else (0.2, 0.5, 1.8), color=(120, 124, 124), mat=PAINT, skip=("-y",))
    for k in range(12):
        roof_unit(near, near, (1716 + k * 16.4, -17318 - (k % 3) * 9), (3.4, 2.2, 1.6), 0.0, low, color=(176, 176, 170))
    # Docks: southern front of the high bay and of the recess, trailers standing at them
    for k, e in enumerate(np.arange(1676, 1794, 6.2)):
        on_wall(near, (e, -17445.0), EAST, 2.9, base + 1.2, base + 4.3, color=(206, 206, 200), mat=RIBBED)
    yard.trailers(near, [(e, -17453.6, 90, c) for e, c in ((1682, (120, 122, 124)), (1688, W), (1702, (120, 122, 124)), (1708, (126, 128, 130)), (1722, W), (1733, (120, 122, 124)), (1753, W), (1765, (120, 122, 124)), (1772, (126, 128, 130)), (1784, (120, 122, 124)))])
    for n in np.arange(-17130, -17300, -24):
        for e, t in ((1712.5, SOUTH), (1914.0, NORTH)):
            door(near, (e, n), t, base)
            wallpack(near, (e, n - 12), t, base + 7.6)
    flat_hall(m, plan.ring("spam_shop"), g((1618, -17450)), 6.1, wall=beige, wall_mat=TILTUP, roof=C["roof_greywhite"])
    r = plan.ring("spam_shop_canopy")
    y = g(r.mean(0))
    deck(m, r, y + 6.0, color=C["panel_grey"], mat=RIBBED)
    for p in grow(ccw(r), -0.6):
        m.beam(up(p, y - 0.3), up(p, y + 5.9), 0.25, 0.25, up=(1, 0, 0.01), color=STEELY, mat=PAINT)

    # Dry coolers going up on the north side: bare steel, then the deck that carries the first 45 fans
    m, near = s.main("spam_cooler"), s.fine("spam", "spam_cooler")
    y, top = plan.y(84.4), 10.4
    kw = dict(color=(150, 158, 164), mat=PAINT)
    es, ns = np.arange(1757.0, 1915.5, 9.8), np.linspace(-17081.0, -17039.5, 5)
    for i, e in enumerate(es):
        for n in ns:
            m.beam(up((e, n), y - 0.5), up((e, n), y + top), 0.34, 0.34, up=(1, 0, 0.01), **kw)
        m.beam(up((e, ns[0]), y + top - 0.25), up((e, ns[-1]), y + top - 0.25), 0.26, 0.5, **kw)
        if i % 2 == 0 and i + 1 < len(es):
            for n in ns:
                b = m if n in (ns[0], ns[-1]) else near
                b.beam(up((e, n), y + 0.3), up((es[i + 1], n), y + top - 0.6), 0.15, 0.15, **kw)
                b.beam(up((e, n), y + top - 0.6), up((es[i + 1], n), y + 0.3), 0.15, 0.15, **kw)
    for n in ns:
        m.beam(up((es[0], n), y + top - 0.25), up((es[-1], n), y + top - 0.25), 0.26, 0.5, **kw)
    for e in np.arange(1660, 1752, 9.8):
        for n in ns:
            near.box(up((e, n), y + 0.2), (1.6, 0.6, 1.6), color=(178, 174, 162), skip=("-y",))
    crane(m, (1742, -17058), 60, g((1742, -17058)), boom=32, angle=62)
    crane(m, (1634, -17152), 15, g((1634, -17152)), boom=38, angle=60)
    m, near = s.main("spam_works"), s.fine("spam", "spam_works")
    for k, along in ((1, 1), (2, 0), (3, 0)):
        o = O[f"spam_tent_{k}"]
        gabled(m, o["polygon"], g(np.mean(o["polygon"], 0)), o["eave_m"], o["height_m"], wall=C["tent_white"], roof=C["tent_white"], wall_mat=FABRIC, along=along, over=0.05)
    for r in O["spam_site_offices"]["polygons"]:
        gabled(m, r, g(np.mean(r, 0)), 2.9, 3.5, wall=(222, 224, 220), roof=C["tent_tan"], over=0.15)
    yard.boxes(m, [(1584, -17400, 12, 0, W), (1598, -17402, 12, 0, W), (1625, -17354, 12, 90, W), (1621, -17354, 9, 90, K), (1570, -17072, 18, 90, (120, 92, 66), 4.0, 2.4), (1564, -17060, 14, 90, grey := (150, 154, 156), 3.4, 2.4), (1575, -17074, 14, 90, (156, 126, 92), 3.6, 2.2),
                   (1770, -17016, 18, 0, (74, 78, 82), 2.6, 2.4), (1790, -17014, 14, 0, R), (1812, -17013, 26, -2, W, 2.6, 2.7), (1870, -17015, 26, -2, W, 2.6, 2.7), (1720, -17086, 12, 3, R), (1735, -17085, 12, -3, (150, 154, 156)), (1665, -17360, 24, 90, (140, 144, 146), 2.6, 3.0)])
    for k in range(14):
        yard.steel(near, 1675 + (k % 3) * 8, -17190 - 7.5 * k, 95 if k % 2 else 88, L=8, w=4, h=1.2, seed=k + 60)
    for k in range(9):
        yard.steel(near, 1690 + 7 * (k % 4), -17030 - 6 * k, 0 if k % 2 else 90, L=9, w=5, h=1.4, seed=k + 80)
    yard.crates(near, 1622, -17440, 0, 6, 8, colors=(grey, W, (110, 116, 120)), size=(2.6, 1.6, 1.8), seed=9)
    yard.reels(near, 1596, -17428, 90, 7)
    # Eastern battery yard: containers in blue rows on the lot north of it, boxes at its western end
    for i in range(12):
        yard.boxes(m, [(1961.5, -17020.5 - i * 5.9, 12.2, 2, B)])
    for i in range(9):
        yard.boxes(m, [(1986.5 + (i % 2), -17029.5 - i * 5.9, 12.2, 32, B)])
    for k in range(5):
        yard.steel(near, 1962, -17184 - 3.6 * k, 2, L=11, w=3, h=1.8, color=(96, 100, 104), seed=k)
    yard.boxes(m, [(1967, -17219, 14, 84, W), (1984, -17222, 9, 88, (176, 108, 60)), (1959, -17218, 12, 84, (96, 100, 104))])


def rail_side(s):
    """The battery yard by the railroad with its hall and open switchyard, and the pipe yard north of it."""
    m, near = s.main("spam_far"), s.fine("rail", "spam_far")
    o = O["spam_far_hall"]
    y = plan.y(o["base_elev_m"])
    gabled(m, o["polygon"], y, 6.6, o["height_m"], wall=(224, 227, 226), roof=(228, 230, 230), along=0)
    e0, n0, e1, n1 = bounds("spam_far_hall")
    for e in np.arange(e0 + 6, e1 - 3, 9):
        on_wall(near, (e, n0), EAST, 2.4, y + 0.2, y + 3.1, color=(170, 174, 174), mat=LOUVRE)
        on_wall(near, (e, n1), WEST, 2.4, y + 0.2, y + 3.1, color=(170, 174, 174), mat=LOUVRE)
    o = O["spam_far_switchyard"]
    rows, cols = o["post_rows_n"], o["post_columns_e"]
    for k, n in enumerate(rows):
        bus_run(m, near, (cols[0] - 4, n), (cols[-1] - 4, n), y, 8.4, gap=2.4, supports=7)
        for e in cols[1:6:2]:
            switch(near, (e, n), 0, y)
    for n in (-17517.0, -17547.0):
        aframe(m, (cols[-1], n - 5.5), (cols[-1], n + 5.5), y, 14.0)
        aframe(m, (cols[3], n - 5.5), (cols[3], n + 5.5), y, 14.0)
    for e, n in ((2656, -17532), (2690, -17532), (2712, -17532)):
        mast(m, (e, n), y, 21)
    m, near = s.main("spam_works"), s.fine("rail", "spam_works")
    # Pipe, reels and red-capped cable in the order of the preview
    for k in range(6):
        yard.pipes(m, 2625.5, -17092 - 13.5 * k, 86, L=12, r=0.42, rows=3, base=5, color=(84, 86, 86))
    for k in range(3):
        yard.pipes(m, 2636, -17040 - 13.5 * k, 88, L=12, r=0.42, rows=3, base=6, color=(74, 76, 78))
    yard.pipes(m, 2640, -17169, 8, L=12, r=0.42, rows=2, base=5, color=(40, 41, 43))
    yard.pipes(m, 2616, -17171, 4, L=12, r=0.42, rows=2, base=5, color=(40, 41, 43))
    for k in range(5):
        yard.reels(near, 2624, -17186 - 4.0 * k, 0, 15, r=1.15, w=1.4, color=(44, 45, 48), pitch=3.0)
    for k in range(4):
        yard.reels(near, 2678, -17182 - 4.4 * k, 6, 5, r=1.3, w=1.5, color=(176, 44, 34))
    for i in range(7):
        for j in range(3):
            yard.steel(near, 2604 + j * 15, -17210 - 6.4 * i, 3 if j % 2 else 92, L=13, w=5, h=1.8, color=((92, 112, 138), (150, 158, 164), (112, 128, 148))[(i + j) % 3], seed=i * 3 + j)
    for k in range(3):
        yard.reels(near, 2680, -17252 - 5.0 * k, -8, 6, r=1.5, w=1.7, color=(206, 62, 40))
    yard.crates(near, 2701, -17254, 10, 6, 5, colors=(W, W, (206, 226, 236)), size=(2.2, 2.2, 1.7), gap=0.8, seed=4)
    for k in range(6):
        yard.reels(near, 2627, -17283 - 4.4 * k, -4, 9, r=1.3, w=1.4, color=(186, 142, 84))
    for k in range(3):
        yard.reels(near, 2589, -17284 - 14 * k, 0, 4, r=1.2, w=1.4, color=((186, 142, 84), (210, 212, 210), (196, 150, 60))[k])
    for k in range(6):
        yard.reels(near, 2622, -17342 - 5.0 * k, 0, 14, r=1.35, w=1.6, color=(38, 38, 40), pitch=2.9)
    yard.boxes(m, [(2624, -17325, 12, 86, W), (2628, -17325, 12, 86, W), (2612, -17326, 12, 88, (84, 88, 92)), (2642, -17326, 12, 90, R), (2664, -17440, 24, 92, (58, 61, 64), 2.4, 1.2), (2668, -17470, 24, 88, (58, 61, 64), 2.4, 1.2), (2682, -17237, 26, 4, (120, 72, 62), 5, 1.5), (2685, -17022, 15, 0, (206, 196, 168), 9.0, 3.6)])
    hut = [(2694, -17134), (2706, -17130), (2703, -17120), (2691, -17124)]
    barrel_tent(m, hut, g((2698, -17127)), 5.0, color=C["tent_white"])
    barrel_tent(m, [(2701, -17187), (2714, -17187), (2714, -17174), (2701, -17174)], g((2707, -17180)), 5.5, color=C["tent_white"])


def gun_range(s):
    base = plan.y(82.0)
    slate = (92, 104, 118)
    m, near = s.main("gr_shell"), s.fine("gun", "gr_shell")
    wall = C["wall_dark"]
    e0, n0, e1, n1 = bounds("gr_west")
    top = 11.1 + plan.y(81.4)
    kw = dict(wall=wall, wall_mat=RIBBED, trim=(86, 92, 100))
    flat_hall(m, [(e0, n0), (e1, n0), (e1, -18108.0), (e0, -18108.0)], base, top - base, roof=slate, roof_mat=RIBBED, **kw)
    flat_hall(m, [(e0, -18108.0), (e1, -18108.0), (e1, -18050.5), (e0, -18050.5)], base, top - base + 0.05, roof=C["roof_white"], wall=wall, wall_mat=RIBBED)
    flat_hall(m, [(e0, -18050.5), (e1, -18050.5), (e1, n1), (1297.0, n1), (1297.0, -18015.0), (1284.0, -18015.0), (1284.0, -17986.0), (1270.0, -17986.0), (1270.0, -17960.0), (e0, -17960.0)], base, top - base, roof=slate, roof_mat=RIBBED, **kw)
    # The north-west corner was still open steel
    rust = dict(color=(66, 72, 82), mat=PAINT)
    for e in np.linspace(e0 + 0.3, 1297, 5):
        for n in np.arange(-18014.0, n1 + 1, 12.6):
            m.beam(up((e, n), base - 0.5), up((e, n), top - 0.4), 0.34, 0.34, up=(1, 0, 0.01), **rust)
        m.beam(up((e, -18014.0), top - 0.3), up((e, n1), top - 0.3), 0.3, 0.55, **rust)
    for n in np.arange(-18014.0, n1 + 1, 6.3):
        m.beam(up((e0, n), top - 0.25), up((1297, n), top - 0.25), 0.24, 0.45, **rust)
    # By November 30 the whole wing was white: the membrane follows the decking from south to north, the open corner is closed last
    roof = s.main("gr_roof")
    wing = shapely.Polygon([(e0, -17960.0), (1270.0, -17960.0), (1270.0, -17986.0), (1284.0, -17986.0), (1284.0, -18015.0), (1297.0, -18015.0), (1297.0, n1), (e1, n1), (e1, -18050.5), (e0, -18050.5)])
    south = shapely.box(e0, n0, e1, -18108.0)
    for part, a, c in ((south, n0, -18108.0), (wing, -18050.5, max(n1, -17960.0))):
        for k in range(4):
            strip = part.buffer(-0.3, join_style=2).intersection(shapely.box(e0, a + (c - a) * k / 4, e1, a + (c - a) * (k + 1) / 4))
            for q in getattr(strip, "geoms", [strip]):
                if q.area > 1:
                    deck(roof, q, top + 0.12, color=C["roof_white"], mat=MEMBRANE)
    corner = shapely.box(e0, n0, e1, n1).difference(shapely.unary_union([wing, shapely.box(e0, n0, e1, -18050.5)]))
    for q in getattr(corner, "geoms", [corner]):
        if q.area > 30:
            flat_hall(roof, np.array(q.exterior.coords)[:-1], base, top - base, wall=wall, wall_mat=RIBBED, roof=C["roof_white"], trim=(206, 208, 206))
    flat_hall(m, plan.ring("gr_link"), base, plan.y(84.9) + 11.1 - base - 2.6, wall=wall, wall_mat=RIBBED, roof=C["roof_white"])
    flat_hall(m, plan.ring("gr_east"), base, plan.y(82.3) + 11.1 - base, wall=wall, wall_mat=RIBBED, roof=C["roof_white"], trim=(206, 208, 206))
    yard.crates(near, 1318, -18092, 8, 6, 4, colors=((120, 124, 126), W, (96, 100, 104)), size=(3.4, 2.4, 1.2), gap=1.2, seed=11)
    for e, t in ((1449.3, NORTH), (1368.8, SOUTH), (1256.4, SOUTH), (1336.3, NORTH)):
        for n in np.arange(-18225, -17950, 27):
            if e in (1336.3, 1368.8) and -18120 < n < -18060:
                continue
            on_wall(near, (e, n), t, 4.6, base, base + 4.8, out=0.05, color=(150, 154, 154), mat=RIBBED)
            door(near, (e, n + 7), t, base)
    # Dry coolers: southern bank complete, the northern one a frame
    m, near = s.main("gr_cooler_s"), s.fine("gun", "gr_cooler_s")
    r = plan.ring("gr_fans_s")
    y = plan.y(82.2)
    f, ext = cooler_frame(m, near, r, y, y + 10.9, y + 12.8, 0, bay=(9.0, 10.0), color=STEELY, headers=2, ground=g)
    for d in (-1.0, 1.0):
        m.tube([up((1500.0 + d, -18217.0), y + 12.3), up((1500.0 + d, -18096.0), y + 12.3)], 0.36, sides=7, color=C["pipe_black"], mat=PAINT)
    stairs(near, (1484.0, -18220.5), 0, g((1484, -18221)), y + 12.8, color=STEELY, run=4.0)
    m, near = s.main("gr_cooler_n"), s.fine("gun", "gr_cooler_n")
    e0, n0, e1, n1 = bounds("gr_fans_n")
    kw = dict(color=(120, 98, 92), mat=PAINT)
    for e in np.linspace(e0, e1, 5):
        for n in np.linspace(n0, n0 + 52, 6):
            m.beam(up((e, n), y - 0.5), up((e, n), y + 11.0), 0.34, 0.34, up=(1, 0, 0.01), **kw)
        m.beam(up((e, n0), y + 10.8), up((e, n0 + 52), y + 10.8), 0.26, 0.5, **kw)
    for n in np.linspace(n0, n0 + 52, 6):
        m.beam(up((e0, n), y + 10.8), up((e1, n), y + 10.8), 0.26, 0.5, **kw)
        near.beam(up((e0, n), y + 0.3), up((e0 + 10.4, n), y + 10.4), 0.15, 0.15, **kw)
        near.beam(up((e1, n), y + 0.3), up((e1 - 10.4, n), y + 10.4), 0.15, 0.15, **kw)
    crane(m, (1522, -18160), 325, g((1522, -18160)), boom=34, angle=52)
    # Electrical houses, slab with bolt groups, cable trenches, shed and offices
    m, near = s.main("gr_works"), s.fine("gun", "gr_works")
    for k in range(1, 11):
        r = plan.ring(f"gr_ehouse_{k}")
        c = r.mean(0)
        y = g(c)
        L, wd = r.max(0) - r.min(0)
        m.box(up(c, y + 0.1), (L - 0.5, 0.7, wd - 0.5), color=(74, 75, 74), mat=PAINT, skip=("-y", "+y"))  # steel skid
        m.box(up(c, y + 1.75), (L - 0.3, 2.9, wd - 0.3), color=(214, 216, 210), mat=PANEL, skip=("-y",))
        m.box(up(c, y + 3.28), (L, 0.16, wd), color=C["roof_sage"], mat=RIBBED)
        n = int(max(L, wd) // 3)
        for i in range(n):
            q = c + (np.array([(i - (n - 1) / 2) * 3.0, -wd / 2]) if L > wd else np.array([L / 2, (i - (n - 1) / 2) * 3.0]))
            on_wall(near, q, EAST if L > wd else NORTH, 1.1, y + 0.4, y + 2.5, out=-0.12, color=(168, 172, 166), mat=PAINT)
    r = plan.ring("gr_batt_slab")
    y = g(r.mean(0))
    for e in np.arange(1385, 1439, 3.2):
        for n in np.arange(-18349, -18273, 6.4):
            near.box(up((e, n), y + 0.08), (0.5, 0.16, 0.5), color=(66, 68, 70), skip=("-y",))
    for path in O["gr_trenches"]["paths"]:
        for side in (-1.3, 1.3):
            q = plan.offset(path, side) if len(path) == 2 else plan.offset(np.asarray(path, float), side)
            for a, c in zip(q, q[1:]):
                m.beam(up(a, g(a) + 0.1), up(c, g(c) + 0.1), 0.25, 0.5, color=C["concrete_new"], mat=CONCRETE)
        for a, c in zip(path, path[1:]):
            m.beam(up(a, g(a) + 0.02), up(c, g(c) + 0.02), 2.4, 0.1, color=(46, 45, 42), mat=MATTE)
    o = O["gr_shed"]
    gabled(m, o["polygon"], g((1308, -18251)), 3.5, 5.3, wall=(222, 224, 222), roof=(190, 200, 208), along=0)
    for r in O["gr_site_trailers"]["polygons"]:
        gabled(m, r, g(np.mean(r, 0)), 2.4, 2.8, wall=(222, 224, 220), roof=C["tent_tan"], over=0.1)
    for k in range(16):
        yard.steel(near, 1463 + (k % 2) * 7, -18150 - 4.4 * k + (60 if k > 8 else 0), 60 if k % 3 else 90, L=8, w=3.4, h=1.1, seed=k + 100)
    for k in range(10):
        yard.steel(near, 1398 + 9 * k, -17912 - 4 * (k % 2), 0, L=9, w=4, h=1.2, color=(110, 84, 74) if k % 3 else None, seed=k + 120)
    for k in range(8):
        yard.steel(near, 1488 + 8 * (k % 4), -17960 - 12 * (k // 4) - 18, 90, L=10, w=5, h=1.4, color=(124, 88, 70), seed=k + 140)
    yard.boxes(m, [(1500, -17826, 12, 0, (176, 178, 176)), (1486, -17826, 12, 0, W), (1470, -17824, 12, 0, W), (1312, -17831, 14, 2, W, 3.2, 3.0), (1236, -18190, 12, 88, W), (1238, -18170, 12, 90, K)])
    # Large white tank, there before the data center
    o = O["gr_tank"]
    m, near = s.main("gr_tank"), s.fine("gun", "gr_tank")
    r = o["diameter_m"] / 2
    y = plan.y(o["base_elev_m"])
    c = up(o["centre"], y)
    m.lathe([(r, -1.5), (r, 11.2)], center=c, sides=64, color=C["tank_white"], mat=PANEL)
    m.lathe([(r + 0.2, 10.9), (r + 0.2, 11.3), (r * 0.7, 12.6), (r * 0.35, 13.3), (0.01, 13.5)], center=c, sides=64, color=(238, 238, 234), mat=PAINT)
    t = np.array([0.7, 0.71])
    ladder(near, np.asarray(o["centre"], float) + t * (r + 0.15), t, y, y + 11.2)


def noise_wall(b, fine, path, h, inside, panel=6.0, color=None, seed=1):
    """Sound wall: pale panels between steel posts, braced on the side of the machines (the point `inside`) in every other field."""
    color = color or C["noise_panel_light"]
    pts, dirs = plan.along(np.asarray(path, float), panel)
    rng = np.random.default_rng(seed)
    for a, c, t in zip(pts, pts[1:], dirs):
        ya, yc = g(a), g(c)
        y0, top = min(ya, yc) - 0.8, (ya + yc) / 2 + h
        col = shade(color, rng.uniform(0.95, 1.03))
        d = (c - a) / np.linalg.norm(c - a)
        o = np.array([-d[1], d[0]]) * 0.12
        b.wall((a[0] - o[0], -(a[1] - o[1])), (c[0] - o[0], -(c[1] - o[1])), y0, top, color=col, mat=PANEL)
        b.wall((c[0] + o[0], -(c[1] + o[1])), (a[0] + o[0], -(a[1] + o[1])), y0, top, color=shade(col, 0.96), mat=PANEL)
        b.flat([up(a - o, top), up(c - o, top), up(c + o, top), up(a + o, top)], [(0, 1, 2, 3)], color=col, mat=PAINT)
    for k, (p, t) in enumerate(zip(pts, dirs)):
        o = np.array([-t[1], t[0]])
        o *= np.sign(o @ (np.asarray(inside, float) - p)) or 1.0
        y = g(p)
        b.beam(up(p + o * 0.22, y - 0.6), up(p + o * 0.22, y + h + 0.1), 0.3, 0.3, up=(1, 0, 0.01), color=(120, 126, 128), mat=GALV)
        if k % 2 == 0:
            fine.beam(up(p + o * 0.4, y + h * 0.62), up(p + o * (h * 0.36), y), 0.2, 0.2, color=(120, 126, 128), mat=GALV)
            fine.box(up(p + o * (h * 0.36 + 0.3), y + 0.35), (1.4, 0.8, 1.4), color=(176, 173, 164), skip=("-y",))


OLD_PLANT = ("pp_small_1", "pp_small_3")  # with the two tanks all that is left of the gas-fired station that stood here before
# When each tent was first seen: number 2 in August 2025, 3 in January, 6 in April, 4, 5, 7 and 8 in June, 1 in October 2026
TENTS = {1: "pp_corner", 2: "pp_temp", 3: "pp_east", 4: "pp_west", 5: "pp_west", 6: "pp_south", 7: "pp_west", 8: "pp_west"}


def power_plant(s):
    for k, wall, roof in ((1, C["wall_tiltup_white"], C["roof_white"]), (2, C["wall_tiltup_white"], C["roof_white"]), (3, C["wall_tiltup_white"], C["roof_white"])):
        o = O[f"pp_building_{k}"]
        r = ccw(o["polygon"])
        m, near = s.main("pp_halls_2" if k == 2 else "pp_halls"), s.fine("plant", "pp_halls_2" if k == 2 else "pp_halls")
        y = g(r.mean(0))
        gabled(m, r, y, o["height_m"] - 1.0, o["height_m"], wall=wall, roof=roof, wall_mat=RIBBED, along=1 if k != 2 else 0)
        e0, n0, e1, n1 = bounds(f"pp_building_{k}")
        for n in np.arange(n0 + 7, n1 - 4, 12):
            on_wall(near, (e0, n), SOUTH, 4.6, y, y + 5.0, color=(176, 180, 180), mat=RIBBED)
            on_wall(near, (e1, n), NORTH, 4.6, y, y + 5.0, color=(176, 180, 180), mat=RIBBED)
        door(near, ((e0 + e1) / 2, n0), EAST, y)
    cream = C["wall_cream_metal"]
    for name, wall, roof, eave, top in (("pp_small_1", cream, C["roof_cream"], 5.0, 6.0), ("pp_small_2", cream, C["roof_cream"], 4.2, 5.0), ("pp_small_3", (222, 224, 222), C["panel_grey"], 5.4, 6.3), ("pp_small_4", K, C["tent_tan"], 3.2, 4.0), ("pp_small_5", K, C["tent_tan"], 3.2, 4.0)):
        r = plan.ring(name)
        gabled(s.main("always" if name in OLD_PLANT else "pp_halls_2"), r, g(r.mean(0)), eave, top, wall=wall, roof=roof)
    m, near = s.main("pp_perm"), s.fine("plant", "pp_perm")
    # Main cable and pipe rack: three levels, 12 m wide, running from the northern building round to the control building
    path = O["pp_cable_rack"]["path"]
    pipe_rack(m, near, path, plan.y(87.6), h=7.0, width=12.0, pipes=((-4.6, 0.35), (-3.5, 0.35), (3.2, 0.3), (4.4, 0.3)), step=7.6, tiers=2, base=g)
    for d, w in ((-1.6, 1.0), (0.0, 1.0), (1.6, 1.0)):
        q = plan.offset(np.asarray(path, float), d)
        for a, c in zip(q, q[1:]):
            m.beam(up(a, plan.y(87.6) + 7.2), up(c, plan.y(87.6) + 7.2), w, 0.16, color=(92, 96, 98), mat=GALV)
            m.beam(up(a, plan.y(87.6) + 4.2), up(c, plan.y(87.6) + 4.2), w, 0.16, color=(92, 96, 98), mat=GALV)
    # Second rack between the PGM-130 rows and to the Titans
    pipe_rack(m, near, [(1802.0, -18395.0), (1940.0, -18395.0), (1940.0, -18344.0)], plan.y(86.6), h=6.4, width=6.0, pipes=((-2.0, 0.3), (-1.0, 0.3), (0.6, 0.3), (1.8, 0.4)), step=8.0, tiers=2, base=g)
    pipe_rack(m, near, [(1996.0, -18330.0), (1996.0, -18560.0)], plan.y(86.6), h=5.6, width=5.0, pipes=((-1.6, 0.3), (-0.6, 0.3), (0.8, 0.4)), step=8.5, tiers=2, base=g)
    # Gas pipes: yellow headers with valves, white supports
    for e, n0, n1 in ((1787.0, -18222.0, -17972.0), (1753.0, -18560.0, -18436.0), (1856.0, -18560.0, -18420.0)):
        m.tube([up((e, n0), g((e, n0)) + 0.9), up((e, n1), g((e, n1)) + 0.9)], 0.16, sides=6, color=(196, 160, 40), mat=PAINT)
        for n in np.arange(n0 + 4, n1, 8.2):
            near.beam(up((e, n), g((e, n))), up((e, n), g((e, n)) + 0.8), 0.1, 0.1, up=(1, 0, 0.01), color=(210, 212, 210), mat=PAINT)
    for name in ("pp_tank_1", "pp_tank_2"):
        o = O[name]
        y = plan.y(o["base_elev_m"])
        r, h = o["diameter_m"] / 2, o["height_m"]
        c = up(o["centre"], y)
        dome = [(r * np.cos(t), h - o["dome_rise_m"] + o["dome_rise_m"] * np.sin(t)) for t in np.linspace(0, np.pi / 2, 6)]
        dome[-1] = (0.01, h)
        s.main("always").lathe([(r, -1.0), *dome], center=c, sides=32 if r > 4 else 20, color=(196, 200, 202), mat=PANEL)
        t = np.array([-0.6, 0.8])
        ladder(s.fine("plant"), np.asarray(o["centre"], float) + t * (r + 0.15), t, y, y + h - 1)
    o = O["pp_tank_row"]
    deck(m, o["pad"], plan.y(88.0) + 0.25, color=(184, 181, 172), mat=CONCRETE)
    for name, L, d in (("pp_tank_row", 13.1, 3.2), ("pp_cylinders", 11.5, 2.6)):
        for e, n, _ in plan.instances(name):
            y = g((e, n)) + 0.4 + d / 2
            r = d / 2
            m.tube([up((e, n - L / 2), y), up((e, n - L / 2 + 0.7), y), up((e, n + L / 2 - 0.7), y), up((e, n + L / 2), y)], [r * 0.6, r, r, r * 0.6], sides=14, color=(192, 197, 200), mat=GALV)
            for k in (-L * 0.3, L * 0.3):
                m.box(up((e, n + k), y - r * 0.8), (d * 0.8, r, 0.4), color=(150, 148, 142), skip=("-y",))
    y = plan.y(84.2) + 0.1
    for i in range(13):
        for j in range(2):
            p = (2036.6 + j * 6.4, -18331 + i * 2.6)
            m.box(up(p, g(p) + 1.3), (4.6, 2.4, 1.6), color=C["chiller_brown"], mat=PAINT, skip=("-y",))
            near.tube([up((p[0] - 2.4, p[1]), g(p) + 0.9), up((p[0] + 2.4, p[1]), g(p) + 0.9)], 0.2, sides=6, color=STEEL, mat=GALV)
    for e, n, _ in O["pp_skid_yard"]["instances"]:
        y = g((e, n))
        m.box(up((e, n), y + 1.7), (6.4, 3.0, 2.6), color=C["control_green"], mat=PAINT, skip=("-y",))
        m.box(up((e, n), y + 3.3), (6.5, 0.2, 2.7), color=W, mat=PAINT)
    # Foundations that wait for the last Titans; two still open pits with walls of formwork
    for e, n, _ in O["pp_titan_pads"]["instances"]:
        y = g((e, n))
        m.prism(shapely.Polygon([(e - 17, n - 8), (e + 17, n - 8), (e + 17, n + 8), (e - 17, n + 8)]), y - 0.5, y + 0.25, color=(182, 179, 168), mat=CONCRETE)
        near.box(up((e + 5, n), y + 0.6), (18, 0.9, 5), color=(174, 171, 160), mat=CONCRETE, skip=("-y",))
    crane(m, (1928, -18436), 150, g((1928, -18436)), boom=42, angle=58, color=(60, 74, 98))
    crane(m, (1726, -18060), 80, g((1726, -18060)), boom=30, angle=30)

    # Temporary yards: cable troughs and trestles between the trailers, tents, offices
    def yard_of(e, n):
        when = plan.plant_part(e, n)
        return s.main(when), s.fine("plant", when)

    pipe_rack(*yard_of(1650, -17900), [(1650.0, -17860.0), (1650.0, -18100.0)], plan.y(85.0), h=3.4, width=3.6, pipes=((-1.0, 0.2), (0.0, 0.2), (1.0, 0.25)), step=8.0, base=g)
    pipe_rack(*yard_of(1984, -18050), [(1984.0, -18010.0), (1984.0, -18140.0)], plan.y(87.8), h=3.4, width=3.6, pipes=((-1.0, 0.2), (0.0, 0.2), (1.0, 0.25)), step=8.0, base=g)
    pipe_rack(*yard_of(2088, -18100), [(2088.0, -18040.0), (2088.0, -18235.0)], plan.y(87.4), h=3.4, width=3.0, pipes=((-0.8, 0.2), (0.6, 0.25)), step=8.0, base=g)
    pipe_rack(*yard_of(2062, -18300), [(2062.0, -18240.0), (2062.0, -18296.0), (2062.0, -18332.0)], plan.y(86.6), h=4.2, width=4.0, pipes=((-1.2, 0.25), (0.0, 0.3), (1.2, 0.25)), step=8.0, base=g)
    for k in range(1, 9):
        o = O[f"pp_tent_{k}"]
        r = plan.ring(f"pp_tent_{k}")
        when = TENTS[k]
        barrel_tent(s.main(when), r, g(r.mean(0)), o["height_m"], color=C["tent_white"], open_end=k % 2, fine=s.fine("plant", when))
    # A long white tent of two halves, seen on January 13, 2026 only
    r = np.array([(2027.0, -18370.0), (2042.0, -18367.5), (2053.5, -18438.5), (2038.5, -18441.0)])
    barrel_tent(s.main("pp_tent_jan"), r, g(r.mean(0)), 6.5, color=C["tent_white"], open_end=0, fine=s.fine("plant", "pp_tent_jan"))
    for k in (9, 10):
        o = O[f"pp_tent_{k}"]
        r = plan.ring(f"pp_tent_{k}")
        gabled(s.main("pp_corner"), r, g(r.mean(0)), 3.6, 5.0, wall=C["tent_white"], roof=C["tent_white"], wall_mat=FABRIC, along=0, over=0.05)
    walls = (("pp_wall_north", "pp_wall_nw"), ("pp_wall_west", "pp_wall_nw"), ("pp_wall_east_inner", "pp_wall_e"), ("pp_wall_east_outer", "pp_wall_e2"), ("pp_wall_south_piece", "pp_wall_e2"), ("pp_wall_rail_s", "pp_wall_rail"), ("pp_wall_rail_n", "pp_wall_rail"))
    for k, (name, when) in enumerate(walls):
        o = O[name]
        rail = "rail" in name
        noise_wall(s.main(when), s.fine("rail" if rail else "plant", when), o["path"], o["height_m"], (2600, -17500) if rail else (1850, -18150), o["panel_width_m"], seed=k)


def clutter(s):
    """Laydown yards of the power plant."""
    at = lambda e, n: s.main(plan.plant_part(e, n))

    def put(what, e, n, *a, **kw):
        what(s.fine("plant", plan.plant_part(e, n)), e, n, *a, **kw)

    navy, violet, grey = C["accent_navy"], (84, 62, 128), (150, 154, 156)
    for i in range(5):
        for j in range(7):
            yard.boxes(s.main("pp_corner"), [(1640.0, -18517.6 - i * 8.6 - (j % 3) * 2.7, 12.2, 0, navy if (i * 3 + j) % 4 else violet)] if j < 3 else [])
    for box in [(1852, -17884, 14, 22, (120, 92, 84)), (1853, -17892, 14, 22, (110, 112, 112)), (1850, -17876, 14, 22, (120, 92, 84)), (1868, -17848, 14, 80, W), (1875, -17848, 14, 82, R), (1878, -17849, 14, 82, R), (1881, -17850, 14, 82, R), (1887, -17878, 18, 20, (112, 84, 74)), (1888, -17886, 18, 20, grey), (1889, -17893, 18, 20, grey), (1886, -17871, 18, 20, (112, 84, 74)),
                   (1800, -17938, 12, 0, K), (1800, -17942, 12, 0, K), (1822, -17918, 10, 5, grey), (1938, -17947, 30, 0, (84, 70, 98), 6.0, 2.4), (1986, -17955, 12, 5, W), (1988, -17965, 12, 0, W), (1958, -17953, 10, 5, K, 6.0, 3.0),
                   (1896, -17982, 24, 90, (120, 96, 130)), (1897, -18026, 16, 90, W, 3.0, 3.0), (1896, -18046, 10, 0, GR), (1895, -18040, 10, 0, GR), (1896, -18080, 16, 90, W, 3.0, 3.0), (1890, -18004, 10, 0, W),
                   (1843, -18120, 18, 90, (90, 94, 96), 4.0, 3.0), (1849, -18120, 18, 90, (90, 94, 96), 4.0, 3.0), (1858, -18120, 18, 90, (90, 94, 96), 4.0, 3.0), (1836, -18103, 12, 88, K),
                   (1838, -18186, 16, 0, (120, 128, 124), 3.0, 3.0), (1838, -18192, 16, 0, (120, 128, 124), 3.0, 3.0), (1838, -18198, 16, 0, (120, 128, 124), 3.0, 3.0), (1862, -18192, 14, 90, (90, 94, 98)), (1868, -18192, 14, 90, (90, 94, 98)),
                   (1561, -18060, 12, 88, (150, 154, 150), 2.6, 3.0), (1560, -18030, 16, 88, W), (1560, -18046, 16, 88, W), (1586, -18118, 14, 0, W), (1588, -18125, 14, 0, K), (1606, -18108, 16, 5, (70, 74, 76)),
                   (1862, -18323, 9, 90, W), (1905, -18322, 30, -1, W), (1884, -18315, 18, 90, W), (1770, -18253, 14, 90, W, 6.0, 4.0), (1768, -18285, 26, 90, W), (1735, -18345, 24, 90, (112, 116, 118)),
                   (1688, -18512, 16, 85, W), (1692, -18530, 14, 88, (110, 114, 110)), (1693, -18560, 18, 85, (110, 114, 110)), (1711, -18550, 12, 85, W), (1606, -18503, 14, 0, (150, 154, 156)), (1592, -18494, 20, 0, (120, 124, 126))]:
        yard.boxes(at(*box[:2]), [box])
    for k in range(20):
        put(yard.steel, 1712 + (k * 7) % 32, -17975 - 9 * k + (k % 2) * 4, 90 * (k % 2) + 5, L=9, w=4.2, h=1.3, seed=k + 200)
    for k in range(16):
        put(yard.steel, 1805 + (k * 11) % 44, -18272 - (k % 5) * 8, 90 * (k % 2) + 8, L=8, w=4.5, h=1.3, color=(110, 78, 96) if k % 3 else None, seed=k + 230)
    for k in range(7):
        put(yard.pipes, 1722 + (k % 3) * 9, -18128 - 5 * (k // 3), 8, L=10, r=0.3, rows=2, base=5, color=(90, 98, 106))
    put(yard.crates, 1772, -18378, 4, 9, 7, colors=((186, 150, 116), W, (170, 120, 96), grey), size=(2.4, 1.6, 1.4), seed=12)
    put(yard.crates, 1580, -18530, 10, 8, 9, colors=(navy, violet, grey, W), size=(2.6, 1.8, 1.7), gap=1.0, seed=13, fill=0.6)
    put(yard.crates, 1668, -18536, 3, 4, 12, colors=((160, 74, 54), (176, 112, 70), W), size=(2.4, 1.6, 1.4), gap=0.7, seed=14, fill=0.75)
    put(yard.crates, 1890, -18062, 90, 8, 4, colors=((170, 90, 60), W, (110, 60, 50)), size=(2.4, 1.4, 1.4), seed=15)
    # Rows of boats and campers on the neighbouring lot south-west of the gate, white
    for i in range(7):
        for j in range(3):
            p = (1563.0 + i * 3.4 + j * 2.4, -18186 - j * 13.0)
            s.fine("plant", plan.plant_part(*p)).box(up(p, g(p) + 1.4), (2.3, 2.4, 9.0), yaw=0.35, color=W, mat=PAINT, skip=("-y",))


def build():
    s = Site("colossus.south", (1950.0, -17800.0))
    for part in (spam, rail_side, gun_range, power_plant, clutter):
        part(s)
    return s
