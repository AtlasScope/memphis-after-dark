"""North side of Beale Street from B.B. King Boulevard to Fourth Street: Handy Park, Docks, the New Daisy, the Handy House.

Fronts look south, so a wall's own coordinate s runs from its west end to its east end, as one sees it from the street.
"""
import numpy as np
import shapely
from shapely import affinity

import arch
import signs_east as se
import statues
from kit import *
from kit import BLACK, LIT, SITE
from mesh_format import BRICK, CONCRETE, CORRUGATED, GLASS, LAMP, LATTICE, MATTE, METAL, PAINT, STONE, TURF, WAREHOUSE, WITH_LAMPS, WOOD
from neon import CHASE, STEADY, Face, Sign
from south import disc_, lantern

PALE, SLATE = (178, 172, 158), (92, 88, 96)


def canopy(fr, s0, s1, y, out, color, rods=2.4, slope=0.35):
    """Corrugated sheet on tie rods over a counter."""
    b, f = fr.m, fr.f
    q = [fr.at(s0, y - slope, out), fr.at(s1, y - slope, out), fr.at(s1, y, 0.02), fr.at(s0, y, 0.02)]
    b.flat(q, [(0, 1, 2, 3)], color=color, mat=CORRUGATED)
    b.flat(q[::-1], [(0, 1, 2, 3)], color=tuple(int(c * 0.8) for c in color), mat=CORRUGATED, ao=0.6)
    fr.box(b, s0, s1, y - slope - 0.1, y - slope + 0.02, out - 0.04, out, skip=(), color=(60, 62, 64), mat=PAINT)
    for s in np.linspace(s0 + 0.1, s1 - 0.1, max(2, int(round((s1 - s0) / rods)) + 1)):
        fr.rod(f, [(s, y - slope, out - 0.05), (s, y + 0.75, 0.02)], 0.012, sides=4, color=(150, 152, 152), mat=METAL)
        fr.beam(f, (s, y - 0.03, 0.02), (s, y - slope - 0.03, out - 0.03), 0.05, 0.07, color=(60, 62, 64), mat=PAINT)


def kiosk_west(bl):
    """Gift shop, cookie shop and the bar of the park in one low brick building along B.B. King Boulevard."""
    S = SITE["kiosk_west"]
    wall, red, orange, plum = (138, 78, 62), (104, 36, 38), (176, 98, 48), (112, 66, 62)
    mass(bl, "kiosk_west", S["roof"], 4.4, wall, coping=(206, 204, 196), skip={0, 1, 2, 3, 4}, roof_color=(70, 70, 74))
    rooftop(bl, "kiosk_west", S["roof"], 91, 1.3)
    b, f = bl.m, bl.f
    corner, fr, plaza, back, bar = (Front.of(bl, "kiosk_west", k) for k in range(5))
    L, C = fr.length, corner.length
    gifts, cookies = "handy-park-gifts", "insomnia-cookies"
    corner.shops(4.4, [], [(0.4, C - 0.4)], 3.0, wall)
    shopfront(corner, 0.4, C - 0.4, 3.0, [("W", 1.0), ("DD", 1.7)], gifts, "shop", (46, 38, 36), glass=(0.6, 2.4), deep=0.5)
    corner.box(b, 0.3, C - 0.2, 3.05, 4.0, 0, 0.1, color=red, mat=PAINT)
    # Along Beale: the gift shop, a brick fin that carries its sign, the cookie shop, a taller block of brick
    f0, f1, d0, d1, g1, e0 = 4.45, 4.87, 6.1, 7.0, 7.45, 8.4
    gaps = [rect(0.45, -1.6, f0, 3.0), rect(f1, -1.6, g1, 3.0)]
    fr.wall(-SUNK, 4.05, gaps, 0.2, color=wall, mat=BRICK)
    fr.weather(4.05, gaps, wall, 0.8)
    trim = (206, 204, 196)
    for x0, x1, h, d in ((0.0, 0.45, 4.45, 0.1), (f0, f1, 5.0, 0.3), (e0, L, 4.8, 0.14)):
        fr.box(b, x0, x1, -1.0, h, -0.3, d, color=wall, mat=BRICK, skip=())
        fr.box(f, x0 - 0.03, x1 + 0.03, h, h + 0.07, -0.33, d + 0.03, color=trim, mat=PAINT, skip=())
    fr.box(b, d0 - 0.1, e0, 3.05, 4.58, -0.3, 0.05, color=wall, mat=BRICK, skip=())
    fr.box(f, d0 - 0.13, e0, 4.58, 4.65, -0.33, 0.08, color=trim, mat=PAINT, skip=())
    fr.box(b, 0.45, f0, 3.05, 4.0, 0, 0.07, color=red, mat=PAINT)
    fr.box(b, f1, d0 - 0.1, 3.05, 4.0, -0.18, -0.1, color=(128, 66, 44), mat=PAINT)
    shopfront(fr, 0.45, f0, 3.0, [("W", 1.0), ("W", 1.0), ("W", 1.0)], gifts, "shop", (46, 38, 36), glass=(0.6, 2.4))
    shopfront(fr, f1, g1, 3.0, [("W", d0 - f1), ("F", d1 - d0), ("W", g1 - d1)], cookies, "candy", (206, 206, 202), glass=(0.3, 2.35), door_color=(210, 210, 208), transom=True)
    fr.text(f, (d0 + d1) / 2, 2.12, "200C", 0.1, "archivo-black", out=-0.15, depth=0.004, color=(226, 226, 226), mat=PAINT)
    # Flat pale canopy with blue light under it
    k0, k1 = d0 - 0.75, e0 - 0.05
    fr.box(b, k0, k1, 2.72, 2.9, 0.0, 1.25, color=(188, 180, 160), mat=PAINT, skip=())
    fr.box(f, k0 + 0.1, k1 - 0.1, 2.7, 2.72, 0.1, 1.15, color=(120, 160, 255), mat=LAMP, light=0.32, prog=WITH_LAMPS, skip=("+y",))
    for x in (k0 + 0.35, k1 - 0.35):
        fr.rod(f, [(x, 2.9, 1.1), (x, 3.75, 0.06)], 0.018, color=(206, 200, 184), mat=PAINT)
    se.insomnia(fr)
    blue = Sign("insomnia_blue", cookies)
    blue.floor = fr.y
    for x in np.linspace(k0 + 0.3, k1 - 0.3, 5):
        blue.lamp(fr.world(x, 2.66, 0.6), 420, "blue", face=np.array([0.0, -1.0, 0.0]))
    se.gift_shop(fr)
    # Towards the plaza: plum brick, orange metal above, counters under corrugated roofs
    P = plaza.length
    holes = [rect(1.1, 1.0, 4.0, 2.7), rect(4.9, 1.0, 7.8, 2.7), rect(9.6, 0, 10.7, 2.3)]
    plaza.wall(-SUNK, 4.4, holes, 0.25, color=plum, mat=BRICK)
    plaza.box(b, 0.0, P, 3.1, 4.5, 0, 0.09, color=orange, mat=PAINT)
    for x in np.arange(0.0, P, 1.2):
        plaza.box(f, x, x + 0.015, 3.1, 4.5, 0.09, 0.093, color=(110, 60, 30), mat=PAINT)
    for h in holes[:2]:
        x0, y0, x1, y1 = h.bounds
        plaza.box(b, x0, x1, 0.96, 1.04, -0.2, 0.3, color=(150, 150, 148), mat=METAL, skip=())
        Rooms.add(plaza, x0, x1, y0, y1, -0.05, "handy-park-bar", "bar", open_=1.0)
    plaza.sheet(b, holes[2], -0.2, color=(66, 62, 60), mat=PAINT)
    canopy(plaza, 0.8, 8.1, 3.1, 1.7, (196, 194, 188))
    back.wall(-SUNK, 4.4, [], color=wall, mat=BRICK)
    B = bar.length
    holes = [rect(0.8 + 3.1 * k, 1.0, 3.3 + 3.1 * k, 2.7) for k in range(3)]
    bar.wall(-SUNK, 4.4, holes, 0.25, color=wall, mat=BRICK)
    for h in holes:
        x0, y0, x1, y1 = h.bounds
        Rooms.add(bar, x0, x1, y0, y1, -0.05, "handy-park-bar", "bar", open_=1.0)
        bar.box(b, x0, x1, 0.96, 1.04, -0.2, 0.3, color=(150, 150, 148), mat=METAL, skip=())
    canopy(bar, 0.2, B - 0.2, 3.1, 1.6, (150, 70, 58))
    # Blind arches on the boulevard
    west = Front.of(bl, "kiosk_west", 7)
    W = west.length
    n = 6
    for k in range(n + 1):
        x = k * (W - 0.5) / n
        west.box(b, x, x + 0.5, -1.0, 4.2, 0, 0.12, color=wall, mat=BRICK)
    west.band(3.55, 0.35, 0.1, color=wall, mat=BRICK)
    for k in range(n):
        x = (k + 0.5) * (W - 0.5) / n + 0.25
        west.sheet(b, rect(x - 1.0, 1.7, x + 1.0, 2.9), 0.012, color=(50, 54, 58), mat=GLASS)
        west.sheet(f, rect(x - 1.06, 1.64, x + 1.06, 2.96).difference(rect(x - 0.98, 1.72, x + 0.98, 2.88)), 0.03, thick=0.03, color=(150, 144, 130), mat=STONE)
    bl.place("kiosk_west", "Handy Park, west pavilion", "Gift shop, cookie shop and the bar of the park, in a low brick pavilion at the corner of B.B. King Boulevard.", top=4.6)


def kiosk_east(bl):
    """Club Handy: a cut glass corner under a white fascia, striped awnings, a red neon between brick piers."""
    S = SITE["kiosk_east"]
    wall, white, green = (138, 78, 62), (188, 192, 190), (28, 56, 46)
    mass(bl, "kiosk_east", S["roof"], 4.3, wall, coping=(206, 204, 196), skip={0, 1, 2, 9}, roof_color=(70, 70, 74))
    rooftop(bl, "kiosk_east", S["roof"], 92, 1.5)
    b, f = bl.m, bl.f
    fr, corner, east = (Front.of(bl, "kiosk_east", k) for k in range(3))
    west = Front.of(bl, "kiosk_east", 9)
    L, C = fr.length, corner.length
    club = "club-handy"
    spans = [(0.9, 3.1), (3.7, L - 0.15)]
    fr.shops(4.3, [], spans, 2.95, wall)
    corner.shops(4.3, [], [(0.15, C - 0.15)], 2.95, wall)
    east.shops(4.3, [rect(7.5, 1.4, 9.0, 2.6)], [(0.15, 5.3)], 2.95, wall)
    kw = {"glass": (0.5, 2.5), "transom": False, "door_color": (196, 198, 196), "frame": (170, 174, 172)}
    shopfront(fr, *spans[0], 2.95, [("O", 1.0)], club, "bar", (30, 30, 32), **{**kw, "glass": (1.05, 2.7)})
    shopfront(fr, *spans[1], 2.95, [("O", 3.0), ("W", 1.0)], club, "bar", (150, 154, 152), **{**kw, "glass": (1.0, 2.6)})
    shopfront(corner, 0.15, C - 0.15, 2.95, [("W", 0.8), ("DD", 1.9), ("W", 0.8)], club, "bar", (150, 154, 152), deep=0.5, **kw)
    shopfront(east, 0.15, 5.3, 2.95, [("W", 1.0)] * 4, club, "bar", (150, 154, 152), **kw)
    for g, s0, s1 in ((fr, 3.55, L), (corner, 0, C), (east, 0, 5.6)):  # sheet metal round the corner
        g.box(b, s0, s1, 3.0, 4.45, 0, 0.12, color=white, mat=METAL)
        g.box(b, s0, s1, 4.45, 4.55, -0.1, 0.2, color=(206, 208, 206), mat=PAINT)
        for x in np.arange(s0, s1, 1.2):
            g.box(f, x, x + 0.012, 3.0, 4.45, 0.12, 0.123, color=(110, 114, 114), mat=PAINT)
    for x, w, h in ((0.0, 0.75, 4.9), (3.1, 0.5, 4.9), (0.75, 2.35, 4.35)):
        fr.box(b, x, x + w, -1.0 if h > 4.5 else 3.0, h, -0.3, 0.1, color=wall, mat=BRICK, skip=())
        fr.box(f, x - 0.04, x + w + 0.04, h, h + 0.08, -0.34, 0.14, color=wall, mat=BRICK, skip=())
    awning(fr, 0.8, 3.2, 3.0, out=1.3, drop=0.65, colors=(green, (22, 26, 26)), stripe=0.3, valance=0.24)
    awning(fr, 3.7, 7.9, 3.55, out=1.6, drop=0.95, colors=(green, (22, 26, 26)), stripe=0.3, valance=0.24, base=0.12)
    awning(east, 0.8, 5.2, 3.5, out=1.4, drop=0.9, colors=(green, (22, 26, 26)), stripe=0.3, valance=0.24, base=0.12)
    se.handy_club(fr)
    west.wall(-SUNK, 4.3, [rect(2.0, -0.2, 3.1, 2.4), rect(4.6, 1.0, 7.4, 2.6)], 0.22, color=wall, mat=BRICK)
    west.sheet(b, rect(2.0, -0.2, 3.1, 2.4), -0.2, color=(60, 62, 64), mat=PAINT)
    west.sheet(b, rect(4.6, 1.0, 7.4, 2.6), -0.18, color=(170, 172, 170), mat=CORRUGATED)
    east.box(f, 9.6, 17.6, 0.7, 3.3, 0, 0.02, color=(196, 188, 170), mat=PAINT)
    east.text(f, 13.6, 2.35, "BEALE STREET", 0.5, "limelight", out=0.022, depth=0.0, color=(120, 60, 48), mat=PAINT)
    east.text(f, 13.6, 1.5, "HOME OF THE BLUES", 0.34, "limelight", out=0.022, depth=0.0, color=(60, 90, 120), mat=PAINT)
    se.window_neon(corner, "handy_open", club, 0.75, 1.5, [("outline", "OPEN", 0, 0.0, 0.17, "archivo-black", "red"), ("box", -0.42, -0.1, 0.42, 0.28, "blue")], -0.24)
    bl.place("kiosk_east", "Club Handy and Handy Bar", "Blues bar at 200 Beale in the east pavilion of Handy Park; it takes its name from a club that ran upstairs across the street in the 1950s.", top=4.6)


def stage(bl):
    S = SITE["stage"]
    p = arch.ccw(bl.rel(S["ring"]))
    b, f = bl.m, bl.f
    y = 18.0
    bl.ground(y)
    p = np.array(p)
    # Ring order: NE, NW, SW, SE. The roof rises from 4.4 m at the back to 8 m over the lawn.
    ne, nw, sw, se_ = p
    lo, hi = y + 4.45, y + 7.55
    red, black, pale = (150, 78, 66), (30, 31, 34), (206, 200, 186)
    level = lambda t: lo + (hi - lo) * t
    at = lambda u, t, d=0.0: (lambda q: np.array([q[0], level(t) + d, -q[1]]))((nw + (ne - nw) * u) * (1 - t) + (sw + (se_ - sw) * u) * t)
    for d, order in ((0.22, (0, 1, 2, 3)), (0.0, (3, 2, 1, 0))):
        b.flat([at(0, 1, d), at(1, 1, d), at(1, 0, d), at(0, 0, d)], [order], color=red if d else (84, 60, 54), mat=CORRUGATED, ao=1.0 if d else 0.6)
    for a, c in (((0, 1), (1, 1)), ((1, 1), (1, 0)), ((1, 0), (0, 0)), ((0, 0), (0, 1))):
        b.flat([at(*a, -0.08), at(*c, -0.08), at(*c, 0.26), at(*a, 0.26)], [(0, 1, 2, 3)], color=black, mat=PAINT)
    kw = {"color": black, "mat": PAINT}
    deep = lambda t: 1.15 if t > 0.12 else 0.5
    for u in np.linspace(0.04, 0.96, 7):  # girders from back to front, each with a lower chord
        n = 8
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            b.beam(at(u, t0, -0.1), at(u, t1, -0.1), 0.12, 0.14, **kw)
            b.beam(at(u, t0, -deep(t0)), at(u, t1, -deep(t1)), 0.09, 0.09, **kw)
            p0, p1 = (at(u, t0, -deep(t0)), at(u, t1, -0.1)) if k % 2 else (at(u, t0, -0.1), at(u, t1, -deep(t1)))
            f.beam(p0, p1, 0.05, 0.05, **kw)
    for t in np.linspace(0.05, 0.98, 9):
        f.beam(at(0.0, t, -0.03), at(1.0, t, -0.03), 0.07, 0.1, **kw)
    for t in (0.2, 0.8):
        b.beam(at(0.03, t, -1.1), at(0.97, t, -1.1), 0.1, 0.16, **kw)
    # Columns that open like umbrellas
    floor_ = y + 0.95
    for u in (0.13, 0.87):
        for t in (0.24, 0.8):
            q = at(u, t)
            b.tube([(q[0], y - 1, q[2]), (q[0], level(t) - 2.6, q[2])], 0.33, sides=16, color=pale, mat=CONCRETE)
            b.lathe([(0.33, 0), (0.42, 0.06), (0.42, 0.2), (0.0, 0.2)], center=(q[0], level(t) - 2.62, q[2]), sides=16, color=pale, mat=CONCRETE)
            for k in range(8):
                a = np.radians(22.5 + 45 * k)
                du, dt = 1.9 * np.cos(a) / 19.5, 1.9 * np.sin(a) / 17.0
                f.beam((q[0], level(t) - 2.45, q[2]), at(u + du, min(1.0, max(0.0, t + dt)), -1.1), 0.07, 0.07, **kw)
    # Floor with two broad curved steps to the lawn
    inner = lambda u, t: (nw + (ne - nw) * u) * (1 - t) + (sw + (se_ - sw) * u) * t
    deck = [inner(0.05, 0.05), *[inner(u, 0.78 + 0.13 * np.sin(np.pi * (u - 0.05) / 0.9)) for u in np.linspace(0.05, 0.95, 15)], inner(0.95, 0.05)]
    deck = shapely.Polygon(deck)
    for k, d in enumerate((0.0, 0.55, 1.1)):
        b.prism(deck.buffer(d, quad_segs=3) if d else deck, y - 1.0, floor_ - 0.32 * k, color=(186, 180, 166), mat=CONCRETE)
    # Back wall in brick with red panels, wings to both sides
    brick = (146, 74, 56)
    corners = [inner(0.955, 0.42), inner(0.955, 0.06), inner(0.045, 0.06), inner(0.045, 0.42)]
    for a, c in zip(corners, corners[1:]):
        fr = Front(bl, a + bl.origin, c + bl.origin, y)
        h = 4.2 if a is not corners[1] else 4.3
        fr.box(b, 0, fr.length, -1.0, h, -0.35, 0, color=brick, mat=BRICK, skip=())
        fr.box(b, -0.05, fr.length + 0.05, h, h + 0.1, -0.4, 0.05, color=(170, 160, 146), mat=STONE, skip=())
    fr = Front(bl, corners[2] + bl.origin, corners[1] + bl.origin, floor_)
    B = fr.length
    for x in (1.6, B - 1.6):
        fr.box(b, x - 1.0, x + 1.0, 1.7, 2.9, 0.35, 0.42, color=(168, 40, 42), mat=PAINT)
    fr.box(b, B / 2 - 2.8, B / 2 + 2.8, 0.1, 2.9, 0.35, 0.38, color=(54, 40, 38), mat=PAINT)
    for x in np.linspace(B / 2 - 2.8, B / 2 + 2.8, 5):
        fr.box(f, x - 0.03, x + 0.03, 0.1, 2.9, 0.38, 0.4, color=(36, 28, 28), mat=PAINT)
    LIT.append((fr, [], brick, True, 0.0, 3.2))
    # A row of stage lamps on the front girder
    for u in np.linspace(0.12, 0.88, 9):
        q = at(u, 0.86, -1.35)
        f.lathe([(0.0, 0.3), (0.12, 0.26), (0.13, 0.0), (0.11, 0.0)], center=q, sides=8, color=(40, 40, 42), mat=PAINT)
    g = Sign("stage_lamps", "handy-park-bar", "night", lift=0.7)
    g.floor = floor_
    o = np.array([bl.origin[0], 0.0, -bl.origin[1]])
    for u, gas in zip(np.linspace(0.16, 0.84, 6), ("ruby", "bulb", "blue", "blue", "bulb", "violet")):
        q = at(u, 0.72, -1.3) + o
        g.lamp(q, 1500, gas, face=np.array([0.0, -1.0, 0.0]))
        g.tube([q], gas, 0.075, STEADY)
    bl.place("stage", "Handy Park stage", "Open-air stage under a sloping steel roof; bands play here from spring to autumn.", top=8.0)


def handy_park(bl):
    """Lawn, steps, dark square, lamps and the bronze trumpeter."""
    b, f = bl.m, bl.f
    ground = bl.floor
    P = shapely.Polygon
    flat = lambda e, n: float(ground(e, n))
    # The hollow before the old stage, still in the survey of 2017, has been filled since
    lawn = P([(776.0, -551.4), (800.4, -553.6), (800.8, -560.5), (796.9, -571.0), (795.3, -570.6), (794.6, -572.0), (789.6, -571.4), (789.4, -569.1), (783.2, -568.4), (783.2, -570.4), (777.8, -570.0), (777.2, -568.3), (775.7, -567.6), (774.2, -559.5)])
    edge = lawn.exterior

    def turf(e, n):
        d = edge.distance(shapely.Point(e, n))
        rise = 0.30 * float(np.clip((-560.0 - n) / 8.0, 0, 1))
        side = float(np.clip((min(e - 774.0, 801.0 - e)) / 3.0, 0, 1))
        base = 17.99 - 0.012 * max(0.0, e - 787) if n > -564 else flat(e, max(n, -569.0))
        return max(base, 17.72) + 0.07 + rise * side * min(1.0, 0.45 + d)

    paved(b, bl, lawn, turf, 2.6, color=(112, 116, 66), mat=TURF)
    # Three broad steps on both sides of the bronze
    stone = {"color": PALE, "mat": CONCRETE}
    line = np.array([(776.3, -571.2), (795.8, -573.75)])
    d = line[1] - line[0]
    d = d / np.hypot(*d)
    up_ = np.array([-d[1], d[0]])
    y0 = flat(786, -574.5)
    for k in range(3):
        q = [line[0] + up_ * 0.42 * k, line[1] + up_ * 0.42 * k, line[1] + up_ * 2.6 + d * 0.9, line[0] + up_ * 2.6 - d * 0.35]
        shape = P(bl.rel(q)).difference(P(bl.rel([(783.4, -571.9 + 0.42 * k), (789.3, -572.6 + 0.42 * k), (789.4, -566), (783.4, -566)]))) if k else P(bl.rel(q))
        b.prism(shape, y0 - 0.6, y0 + 0.15 * (k + 1), **stone)
    b.prism(P(bl.rel([(783.2, -568.3), (783.2, -571.4), (789.5, -572.2), (789.5, -569.0)])), y0 - 0.6, y0 + 0.46, **stone)
    # Granite pedestal and the trumpeter, looking at Beale Street
    c = np.array([786.1, -570.9])
    face = -up_
    q = bl.rel([c])[0]
    sq = lambda r: P([q + d * r + up_ * r, q - d * r + up_ * r, q - d * r - up_ * r, q + d * r - up_ * r])
    b.prism(sq(0.85), y0 + 0.4, y0 + 0.62, color=(196, 190, 176), mat=STONE)
    b.prism(sq(0.62), y0 + 0.62, y0 + 1.95, color=(112, 62, 52), mat=STONE)
    b.prism(sq(0.68), y0 + 1.95, y0 + 2.08, color=(112, 62, 52), mat=STONE)
    fr = Front(bl, c + d * -0.62 + face * 0.62, c + d * 0.62 + face * 0.62, y0 + 0.62)
    fr.text(f, 0.62, 0.86, "W. C. HANDY", 0.13, "cinzel", out=0.0, depth=0.008, weight=700, color=(176, 150, 100), mat=METAL)
    fr.text(f, 0.62, 0.62, "FATHER OF THE BLUES", 0.07, "cinzel", out=0.0, depth=0.006, weight=700, color=(176, 150, 100), mat=METAL)
    statues.stand(b, "trumpeter", (*q, y0 + 2.08), face, 1.28, 3200)
    bl.place("handy_statue", "W. C. Handy", "Statue of the composer who wrote down the blues in Memphis, put up in 1960, two years after his death; this figure is a stand-in in the same place and size.", ring=np.array([c + d * a + up_ * v for a, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), top=4.4)
    # Dark square between pale walks, laid in fields along the diagonals
    dark = P([(777.4, -575.5), (793.7, -577.2), (790.8, -602.7), (774.5, -601.2)])
    lift = lambda k: lambda e, n: flat(e, n) + k
    wells = []
    for e, n in ((775.4, -578.7), (774.05, -587.7), (772.7, -596.4), (791.9, -580.8), (790.7, -589.4), (789.7, -598.1)):
        wells.append((np.array([e, n]), affinity.rotate(rect(e - 1.05, n - 1.05, e + 1.05, n + 1.05), -7)))
    holes = shapely.union_all([w for _, w in wells])
    joints = shapely.union_all([shapely.LineString(s).buffer(0.035, cap_style="flat") for s in (((777.4, -575.5), (792.2, -590.0)), ((793.7, -577.2), (775.9, -588.4)), ((775.9, -588.4), (790.8, -602.7)), ((792.2, -590.0), (774.5, -601.2)))])
    field = dark.difference(holes)
    paved(f, bl, field.difference(joints), lift(0.055), 2.0, color=SLATE, mat=CONCRETE)
    paved(f, bl, joints.intersection(field), lift(0.05), 2.0, color=(48, 46, 50), mat=CONCRETE)
    for _, w in wells:
        paved(f, bl, w.difference(w.buffer(-0.26, join_style="mitre")), lift(0.075), 1.5, color=(196, 190, 176), mat=CONCRETE)
        paved(f, bl, w.buffer(-0.26, join_style="mitre"), lift(0.04), 1.5, color=(62, 48, 38), mat=MATTE)
    # Tall black lamps with two heads each along the square and the lawn
    for e, n in ((777.2, -575.4), (775.9, -583.9), (774.7, -592.6), (774.2, -601.3), (793.7, -577.3), (792.5, -585.8), (791.4, -594.5), (790.9, -602.8), (775.6, -566.0), (799.4, -566.8), (776.4, -553.5), (801.6, -556.0)):
        g0 = flat(e, n)
        glow = Sign(f"park_lamp_{int(e)}_{int(-n)}", "street", "night")
        glow.floor = g0
        q = bl.rel([(e, n)])[0]
        b.tube([(q[0], g0 - 0.3, -q[1]), (q[0], g0 + 5.6, -q[1])], 0.06, sides=8, color=BLACK, mat=PAINT)
        f.lathe([(0.17, 0), (0.17, 0.25), (0.1, 0.36), (0.06, 0.4)], center=(q[0], g0, -q[1]), sides=10, color=BLACK, mat=PAINT)
        ax = np.array([d[0], d[1]])
        f.beam((q[0] - ax[0] * 0.55, g0 + 5.45, -(q[1] - ax[1] * 0.55)), (q[0] + ax[0] * 0.55, g0 + 5.45, -(q[1] + ax[1] * 0.55)), 0.05, 0.06, color=BLACK, mat=PAINT)
        for s in (-1, 1):
            h = np.array([q[0] + s * ax[0] * 0.55, g0 + 5.28, -(q[1] + s * ax[1] * 0.55)])
            b.lathe([(0.0, 0.32), (0.09, 0.28), (0.2, 0.06), (0.2, 0.0), (0.16, 0.0)], center=h, sides=10, color=BLACK, mat=PAINT)
            glow.tube([h + [bl.origin[0], 0.02, -bl.origin[1]]], "bulb", 0.11)
            glow.lamp(h + [bl.origin[0], -0.05, -bl.origin[1]], 1900, "bulb", face=np.array([0.0, -1.0, 0.0]))
    # Iron fence towards Rufus Thomas Boulevard and the terrace behind Club Handy
    fence(f, bl, [(799.5, -533.5), (811.5, -534.6), (814.4, -538.6), (814.5, -556.0), (813.3, -578.5)], [17.6, 17.4, 17.35, 17.45, 17.3], h=1.9, step=0.15)
    fence(f, bl, [(779.0, -533.5), (768.4, -536.5), (763.0, -537.8), (765.3, -549.0), (760.8, -549.9), (760.6, -561.0)], [18.0, 18.0, 17.95, 17.95, 17.85, 17.7], h=1.9, step=0.15)
    ramp_ = [(798.8, -586.5), (798.6, -592.5)]
    b.prism(P(bl.rel([(798.6, -592.9), (806.0, -592.4), (806.4, -586.9), (798.9, -587.2)])), 17.3, 18.02, color=PALE, mat=CONCRETE)
    fence(f, bl, [(806.2, -587.0), (799.0, -587.3), (798.7, -591.0)], 18.02, h=1.05, step=0.13)
    del ramp_
    for e, n, a in ((803.6, -558.6, 118), (805.2, -562.6, 118), (803.9, -567.4, 118)):  # benches on the east walk
        q = bl.rel([(e, n)])[0]
        f.box((q[0], flat(e, n) + 0.42, -q[1]), (1.8, 0.06, 0.45), yaw=np.radians(a), color=(40, 42, 44), mat=METAL)
        for s in (-0.7, 0.7):
            f.box((q[0] + s * np.cos(np.radians(a)), flat(e, n) + 0.2, -(q[1] + s * np.sin(np.radians(a)))), (0.06, 0.42, 0.42), yaw=np.radians(a), color=(40, 42, 44), mat=METAL)
    bl.place("handy_park", "Handy Park", "Dedicated to W. C. Handy in 1931 on the site of the old market house; its lawn and dark paved square were laid out anew after 2017.", ring=np.array([(777.4, -575.5), (793.7, -577.2), (790.8, -602.7), (774.5, -601.2)]), top=0.6)


def french(fr, x, y0, w, h, shutters=(40, 66, 68), hood=False):
    """White french window with green shutters on both sides."""
    o = sash(fr, x, y0, w, h, lights=(2, 4), frame=(218, 218, 212), sill=0.0, trim=(206, 200, 184), depth=0.16, use=WAREHOUSE, level=0.004)
    for m in (-1, 1):
        c = x + m * (w / 2 + 0.27)
        fr.box(fr.m, c - 0.23, c + 0.23, y0, y0 + h, 0.0, 0.05, color=shutters, mat=PAINT)
        for k in range(int(h / 0.16)):
            fr.box(fr.f, c - 0.18, c + 0.18, y0 + 0.08 + 0.16 * k, y0 + 0.14 + 0.16 * k, 0.05, 0.062, color=tuple(int(v * 0.8) for v in shutters), mat=PAINT)
    return o


def docks(bl):
    """Salmon stucco with green shutters and a long iron balcony, a front that was made to look like New Orleans."""
    stucco, pink, green, white = (156, 90, 76), (178, 112, 96), (40, 66, 68), (218, 218, 212)
    club = "docks-off-5th"
    b, f = bl.m, bl.f
    # Main house, its roof rising to the north
    S = SITE["docks"]
    mass(bl, "docks", S["roof"], 9.9, stucco, mat=MATTE, coping=(196, 188, 170), skip={2}, back=(168, 104, 90))
    rooftop(bl, "docks", S["roof"], 95, 1.6)
    fr = Front.of(bl, "docks")
    L = fr.length
    xs = 2.0 + (L - 4.0) / 6 * np.arange(7)
    up = [french(fr, x, 4.75, 1.15, 2.7) for x in xs]
    d0, d1 = L * 0.24, L * 0.24 + 3.6
    ground = [arched((d0 + d1) / 2, d1 - d0, -1.6, 3.6, 0.9, 12)]
    xs2 = [2.2, L * 0.24 + 5.4, L * 0.24 + 8.1, L * 0.24 + 10.8, L - 2.4]
    low = [french(fr, x, 0.35 if k % 2 else 0.8, 1.35, 2.6 if k % 2 else 2.1) for k, x in enumerate(xs2[:4])]
    hatch = rect(L - 3.6, 1.0, L - 1.2, 2.9)
    holes = [*up, *ground, *low, hatch]
    fr.wall(-SUNK, 9.9, holes, 0.2, color=stucco, mat=MATTE)
    for x in xs2[:4]:
        Rooms.add(fr, x - 0.62, x + 0.62, 0.9, 2.85, -0.17, club, "club")
    fr.sheet(b, ground[0], -1.5, color=(92, 28, 30), mat=PAINT)
    shape = ground[0]
    ring = shape.buffer(0.22).difference(shape).intersection(rect(0, 0, L, 6))
    fr.sheet(b, ring, 0.08, thick=0.08, color=(196, 188, 170), mat=STONE)
    q = np.asarray(shape.exterior.coords)
    q = q[(q[:, 1] > -1.55)]
    order = np.argsort(np.arctan2(q[:, 1] - 1.5, q[:, 0] - (d0 + d1) / 2))
    del order
    for (x0, y0), (x1, y1) in zip([(d1, -0.2), *[(x, y) for x, y in shape.exterior.coords[:-1] if y > 0]], [*[(x, y) for x, y in shape.exterior.coords[:-1] if y > 0], (d0, -0.2)]):
        if abs(x1 - x0) + abs(y1 - y0) < 6:
            b.flat([fr.at(x0, y0, 0), fr.at(x1, y1, 0), fr.at(x1, y1, -1.5), fr.at(x0, y0, -1.5)], [(3, 2, 1, 0), (0, 1, 2, 3)], color=(120, 36, 38), mat=PAINT)
    m = (d0 + d1) / 2
    for s in (-1, 1):
        fr.box(f, m + s * 0.5 - 0.46, m + s * 0.5 + 0.46, 0.05, 2.35, -1.5, -1.42, color=(46, 28, 26), mat=WOOD)
        Rooms.add(fr, m + s * 0.5 - 0.32, m + s * 0.5 + 0.32, 0.9, 2.1, -1.41, club, "club")
    fr.sheet(b, hatch, -0.18, color=green, mat=PAINT)
    for k in range(10):
        fr.box(f, L - 3.5, L - 1.3, 1.08 + 0.18 * k, 1.16 + 0.18 * k, -0.18, -0.16, color=(30, 50, 52), mat=PAINT)
    kw = {"color": (190, 178, 158), "mat": STONE}
    fr.moulding(b, [(0, 0), (0.08, 0.04), (0.1, 0.16), (0.26, 0.26), (0.26, 0.36), (0, 0.4)], 9.0, **kw)
    fr.band(8.45, 0.16, 0.06, **kw)
    fr.box(b, L * 0.3, L * 0.7, 9.9, 10.45, -0.3, 0.0, color=stucco, mat=MATTE, skip=())
    fr.box(b, L * 0.3 - 0.1, L * 0.7 + 0.1, 10.45, 10.58, -0.36, 0.08, skip=(), **kw)
    # The balcony over the whole front, its rail a run of scrolls
    y = 4.6
    fr.box(b, 0.5, L - 0.5, y - 0.12, y, 0, 1.35, color=BLACK, mat=PAINT, skip=())
    rail = lambda s0, s1, o: [fr.beam(b, (s0, y + h, o), (s1, y + h, o), w, w, color=BLACK, mat=PAINT) for h, w in ((1.05, 0.055), (0.86, 0.025), (0.1, 0.03))]
    rail(0.5, L - 0.5, 1.32)
    for x in np.linspace(0.5, L - 0.5, 14):
        fr.box(b, x - 0.025, x + 0.025, y, y + 1.05, 1.295, 1.345, color=BLACK, mat=PAINT, skip=())
        fr.beam(f, (x, y - 0.12, 1.2), (x, y - 0.85, 0.03), 0.035, 0.05, color=BLACK, mat=PAINT)
    lace = rect(0.5, y + 0.1, L - 0.5, y + 0.86)
    fr.sheet(b, lace, 1.32, both=True, color=(34, 34, 36), mat=LATTICE)
    n = int((L - 1.0) / 0.52)
    for k in range(n):
        x = 0.5 + (k + 0.5) * (L - 1.0) / n
        a = np.linspace(0, 2 * np.pi, 11)
        f.tube([fr.at(x + 0.2 * np.cos(t), y + 0.48 + 0.3 * np.sin(t), 1.32) for t in a], 0.011, sides=3, color=BLACK, mat=PAINT)
    for s in (0.5, L - 0.5):
        fr.beam(b, (s, y + 1.05, 0.0), (s, y + 1.05, 1.32), 0.05, 0.05, color=BLACK, mat=PAINT)
        fr.beam(f, (s, y + 0.1, 0.0), (s, y + 0.1, 1.32), 0.03, 0.03, color=BLACK, mat=PAINT)
    for x in (d0 - 0.8, d1 + 0.6, L * 0.24 + 6.8, L - 0.8):
        lantern(fr, x, 2.75, 0.0)
    downpipe(fr, L - 0.2, 0.2, 9.0, (60, 62, 60))
    for x in (0.0, L - 0.5):
        fr.box(b, x, x + 0.5, -1.0, 9.0, 0, 0.05, color=pink, mat=MATTE)
    glow = Sign("docks_lanterns", club, "dusk")
    glow.floor = fr.y
    for x in (d0 - 0.8, d1 + 0.6, L * 0.24 + 6.8, L - 0.8):
        glow.lamp(fr.world(x, 2.88, 0.17), 420, "bulb")
    glow.lamp(fr.world(m, 3.3, -0.7), 700, "ruby", face=np.array([0.0, -1.0, 0.0]))
    se.docks(fr)
    bl.place("docks", "Docks Off 5th", "Seafood restaurant and lounge, opened in 2025 in the former Jerry Lee Lewis cafe at 310 Beale; its balconies follow those of New Orleans.", top=10.4)
    # East house
    S = SITE["docks_east"]
    mass(bl, "docks_east", S["roof"], 9.4, pink, mat=MATTE, coping=(196, 188, 170), skip={2}, back=(186, 120, 104))
    rooftop(bl, "docks_east", S["roof"], 96, 0.8)
    fr = Front.of(bl, "docks_east")
    L = fr.length
    xs = [L * 0.2, L * 0.5, L * 0.8]
    up = [sash(fr, x, 5.0, 1.15, 2.6, rise=0.45, lights=(2, 3), frame=white, sill=0.08, trim=(206, 200, 184), hood="round", use=WAREHOUSE, level=0.004) for x in xs]
    dx = L * 0.36
    holes = [*up, rect(dx - 0.6, 0.18, dx + 0.6, 2.75)]
    fr.wall(-SUNK, 9.4, holes, 0.2, color=stucco, mat=MATTE)
    for x in xs:
        for s in (-1, 1):
            c = x + s * 0.86
            fr.box(b, c - 0.22, c + 0.22, 5.0, 7.3, 0, 0.05, color=green, mat=PAINT)
            fr.sheet(f, shapely.Polygon([(c - 0.1, 6.15), (c, 5.95), (c + 0.1, 6.15), (c, 6.35)]), 0.055, color=(150, 50, 44), mat=PAINT)
        fr.sheet(f, disc_(x, 8.35, 0.17), 0.02, color=(60, 40, 36), mat=LATTICE)
        fr.sheet(f, disc_(x, 8.35, 0.22).difference(disc_(x, 8.35, 0.16)), 0.04, thick=0.04, color=(196, 188, 170), mat=STONE)
    door(fr, dx - 0.6, dx + 0.6, 2.75, -0.16, color=white, glass=0.6, leaves=2, place=club, look="club")
    fr.box(b, dx - 0.9, dx + 0.9, -0.2, 0.16, 0, 0.5, color=(176, 170, 156), mat=CONCRETE)
    for c in (dx - 0.9, dx + 0.9):
        fr.box(b, c - 0.2, c + 0.2, 0.3, 2.75, 0, 0.05, color=green, mat=PAINT)
    for x in (L * 0.12, L * 0.78):
        for s in (-1, 1):
            fr.box(b, x + s * 0.44 - 0.42, x + s * 0.44 + 0.42, 0.7, 2.7, 0, 0.05, color=green, mat=PAINT)
            for k in range(11):
                fr.box(f, x + s * 0.44 - 0.35, x + s * 0.44 + 0.35, 0.8 + 0.17 * k, 0.88 + 0.17 * k, 0.05, 0.06, color=(30, 50, 52), mat=PAINT)
    fr.moulding(b, [(0, 0), (0.1, 0.04), (0.12, 0.18), (0.2, 0.26), (0, 0.32)], 4.25, **kw)
    fr.moulding(b, [(0, 0), (0.08, 0.04), (0.1, 0.16), (0.26, 0.26), (0.26, 0.36), (0, 0.4)], 8.9, **kw)
    lantern(fr, dx + 1.45, 2.6, 0.0)
    glow.lamp(fr.world(dx + 1.45, 2.73, 0.17), 420, "bulb")
    bl.place("docks_east", "Docks Off 5th, east house", "Second front of the same house, with arched windows and shutters.", top=9.4)
    # Low part: boards and shutters under a tin roof
    S = SITE["docks_low"]
    y = S["pavement"]
    bl.ground(y)
    p = arch.ccw(bl.rel(S["ring"]))
    red = (124, 46, 40)
    arch.walls(b, p, y - SUNK, y + 3.1, color=red, mat=WOOD)
    c = p.mean(0)
    e = arch.grow(p, 0.35)
    b.flat([arch.up(e[0], y + 3.75), arch.up(e[1], y + 3.75), arch.up(e[2], y + 3.0), arch.up(e[3], y + 3.0)], [(0, 1, 2, 3)], color=(196, 198, 196), mat=CORRUGATED)
    b.flat([arch.up(e[0], y + 3.68), arch.up(e[1], y + 3.68), arch.up(e[2], y + 2.93), arch.up(e[3], y + 2.93)], [(3, 2, 1, 0)], color=(120, 120, 118), mat=CORRUGATED, ao=0.6)
    for i in range(4):
        u, v = p[i], p[(i + 1) % 4]
        hh = [3.68, 3.68, 2.93, 2.93]
        b.flat([arch.up(u, y + 2.6), arch.up(v, y + 2.6), arch.up(v, y + hh[(i + 1) % 4]), arch.up(u, y + hh[i])], [(0, 1, 2, 3)], color=red, mat=WOOD)
    fr = Front.of(bl, "docks_low")
    L = fr.length
    for x in (1.4, 3.7, 6.0, 8.4):
        for s in (-1, 1):
            fr.box(b, x + s * 0.42 - 0.4, x + s * 0.42 + 0.4, 0.6, 2.4, 0, 0.06, color=green, mat=PAINT)
        fr.box(f, x - 0.9, x + 0.9, 2.4, 2.5, 0, 0.09, color=(206, 200, 186), mat=PAINT)
    bl.place("docks_low", "Docks Off 5th, annex", "Board-walled annex under a tin roof.", top=3.7)
    del c


def coyote(bl):
    """326 Beale: buff brick with purple-brown bands, dark since the saloon left."""
    S = SITE["coyote"]
    buff, band, black, stone = (166, 146, 118), (94, 74, 78), (30, 31, 33), (176, 164, 140)
    mass(bl, "coyote", S["roof"], 5.2, buff, coping=stone, skip={6, 5}, back=(150, 112, 92))
    rooftop(bl, "coyote", S["roof"], 97, 1.8)
    b, f = bl.m, bl.f
    fr, side = Front.of(bl, "coyote"), Front.of(bl, "coyote", 5)
    L = fr.length
    spans = [(0.7, 3.4), (3.95, 6.0), (6.9, 8.95), (9.5, L - 0.7)]
    fr.shops(5.2, [], spans, 3.5, buff, worn=0.4)
    for k, (s0, s1) in enumerate(spans):
        shopfront(fr, s0, s1, 3.5, [("W", 1.0), ("W", 1.0)] if k in (0, 3) else [("F", 1.0), ("W", 0.9)] if k == 1 else [("W", 0.9), ("F", 1.0)], "street", "dark", black, glass=(0.6, 2.6))
    side.shops(5.2, [], [(0.8, 2.9), (4.2, 6.3)], 3.5, buff, worn=0.4)
    for s0, s1 in ((0.8, 2.9), (4.2, 6.3)):
        shopfront(side, s0, s1, 3.5, [("W", 1.0), ("W", 1.0)], "street", "dark", black, glass=(0.9, 2.6))
    for g in (fr, side):
        W = g.length
        for y, h in ((3.62, 0.11), (3.9, 0.07), (4.45, 0.07), (0.45, 0.11)):
            cut = rect(0, y, W, y + h).difference(shapely.union_all([rect(a - 0.02, 0, c + 0.02, 3.5) for a, c in (spans if g is fr else ((0.8, 2.9), (4.2, 6.3)))]))
            g.sheet(b, cut, 0.02, thick=0.02, color=band, mat=BRICK)
        g.box(b, -0.05, W + 0.05, 5.08, 5.24, -0.32, 0.08, color=stone, mat=STONE, skip=())
    m = L / 2
    curve = [(m + 3.2 * np.cos(t), 5.2 + 0.75 * np.sin(t) ** 0.8) for t in np.linspace(0, np.pi, 15)]
    fr.sheet(b, shapely.Polygon([*curve]), 0.02, both=True, thick=0.3, color=buff, mat=BRICK)
    for p, q in zip(curve, curve[1:]):
        fr.beam(b, (*p, -0.13), (*q, -0.13), 0.38, 0.1, color=stone, mat=STONE)
    for x in (m - 3.35, m + 3.35, 0.35, L - 0.35):  # stone scrolls
        fr.sheet(f, disc_(x, 5.45, 0.24).union(rect(x - 0.24, 5.2, x + 0.24, 5.45)), 0.05, thick=0.4, both=True, color=stone, mat=STONE)
    # The iron arm that held the sign is still on the wall
    fr.beam(f, (6.45, 4.7, 0), (6.45, 4.7, 2.2), 0.06, 0.06, color=BLACK, mat=PAINT)
    fr.beam(f, (6.45, 5.0, 0), (6.45, 4.72, 2.0), 0.03, 0.03, color=BLACK, mat=PAINT)
    bl.place("coyote", "326 Beale", "Single-storey hall in buff brick, 44 m deep; the saloon that filled it has closed.", top=5.6)


def new_daisy(bl):
    """The New Daisy of 1942: a stepped, fluted cement front without windows over a long marquee."""
    S = SITE["new_daisy"]
    grey, light = (146, 141, 128), (168, 162, 148)
    y = S["pavement"]
    mass(bl, "new_daisy", S["roof"], 9.5, (150, 112, 92), coping=(140, 134, 122), skip={4, 5}, sides=(150, 112, 92))
    rooftop(bl, "new_daisy", S["roof"], 98, 1.6)
    b, f = bl.m, bl.f
    fr, end = Front.of(bl, "new_daisy"), Front.of(bl, "new_daisy", 5)
    L = fr.length
    m = L / 2
    out = shapely.union_all([rect(0, -1.5, L, 9.5), rect(m - 6.1, 9, m + 6.1, 10.0), rect(m - 3.4, 9, m + 3.4, 10.5)])
    mouth = rect(3.2, -1.6, L - 3.2, 3.1)
    fr.sheet(b, out.difference(mouth), 0.0, both=True, thick=0.4, color=grey, mat=CONCRETE)
    LIT.append((fr, [mouth], grey, False, 0.0, 10.4))
    end.wall(-SUNK, 9.5, [], color=grey, mat=CONCRETE)
    # Piers of fluting, wide in the middle, thin at the sides
    for x0, x1, h, d in ((m - 3.4, m + 3.4, 10.5, 0.16), (m - 6.1, m - 3.4, 10.0, 0.09), (m + 3.4, m + 6.1, 10.0, 0.09)):
        fr.box(b, x0, x1, 5.3, h, 0, d, color=light, mat=CONCRETE)
        n = int(round((x1 - x0) / 0.34))
        for k in range(n):
            c = x0 + (k + 0.5) * (x1 - x0) / n
            fr.sheet(b if d > 0.1 else f, rect(c - 0.09, 5.45, c + 0.09, h - 0.25), d + 0.06, thick=0.06, color=light, mat=CONCRETE)
    for x in (1.0, 1.7, 2.4, L - 1.0, L - 1.7, L - 2.4):
        fr.box(f, x - 0.13, x + 0.13, 3.6, 9.2, 0, 0.05, color=light, mat=CONCRETE)
    fr.box(b, m - 3.5, m + 3.5, 10.45, 10.58, -0.42, 0.22, color=(136, 130, 118), mat=STONE, skip=())
    for d in (-1, 1):
        x0, x1 = sorted((m + d * 3.4, m + d * 6.2))
        fr.box(b, x0, x1, 9.95, 10.07, -0.42, 0.14, color=(136, 130, 118), mat=STONE, skip=())
        x0, x1 = sorted((m + d * 6.1, m + d * (m + 0.05)))
        fr.box(b, x0, x1, 9.45, 9.57, -0.42, 0.08, color=(136, 130, 118), mat=STONE, skip=())
    # Lobby: doors well back, ticket window, terrazzo
    fr.box(b, 3.2, L - 3.2, 3.02, 3.12, -2.6, 0, color=(196, 190, 176), mat=MATTE, skip=())
    back = fr.part(3.2, L - 3.2, -2.6)
    W = back.length
    doors = [rect(0.7 + 1.95 * k, -0.2, 2.5 + 1.95 * k, 2.4) for k in range(int((W - 0.6) / 1.95))]
    back.wall(-SUNK, 3.1, doors, 0.1, color=(120, 40, 44), mat=PAINT)
    for k, h in enumerate(doors):
        x0, _, x1, y1 = h.bounds
        door(back, x0, x1, y1, -0.06, color=(170, 172, 172), glass=0.5, leaves=2, place="new-daisy", look="dark")
    for x in (3.2, L - 3.2):
        u, v = fr.plan(x, 0.0) + bl.origin, fr.plan(x, -2.6) + bl.origin
        side = Front(bl, v, u, y) if x > 5 else Front(bl, u, v, y)
        side.sheet(b, rect(0, -0.4, side.length, 3.1), 0.0, both=True, color=(150, 144, 130), mat=CONCRETE)
        side.box(f, 0.7, 1.9, 0.8, 2.3, 0, 0.06, color=(60, 62, 66), mat=METAL)
        side.box(f, 0.78, 1.82, 0.88, 2.22, 0.06, 0.066, color=(196, 188, 170), mat=PAINT)
    b.flat([fr.at(3.2, 0.03, 0), fr.at(L - 3.2, 0.03, 0), fr.at(L - 3.2, 0.03, -2.6), fr.at(3.2, 0.03, -2.6)], [(0, 1, 2, 3)], color=(150, 138, 124), mat=STONE)
    for x in (1.7, L - 1.7):
        fr.box(f, x - 0.62, x + 0.62, 0.9, 2.7, 0, 0.07, color=(150, 152, 152), mat=METAL)
        fr.box(f, x - 0.54, x + 0.54, 0.98, 2.62, 0.07, 0.076, color=(44, 46, 60), mat=PAINT)
    new_daisy_marquee(fr)
    bl.place("new_daisy", "New Daisy Theatre", "Cinema of the early 1940s across from the older Daisy, a concert hall since the 1980s; no evening is announced for December 2026.", top=10.5)


def new_daisy_marquee(fr):
    """Wedge of letter boards over the pavement, the name in pale blue above, 330 on the short sides."""
    b, f, L = fr.m, fr.f, fr.length
    g = Sign("new_daisy", "new-daisy", "dusk")
    g.floor = fr.y
    m, blue, white = L / 2, (96, 146, 194), (206, 208, 206)
    y0, y1 = 3.35, 5.05
    left, right = m - 6.4, m + 6.4
    noses = (m - 3.3, m + 3.0)
    out = 3.2
    plan = [(left, 0.0), (noses[0], out), (noses[1], out), (right, 0.0)]
    P = [np.array(fr.plan(*q)) for q in plan]
    b.prism(shapely.Polygon(P), fr.y + y0, fr.y + y0 + 0.22, color=(150, 152, 154), mat=PAINT, bottom=True)
    b.prism(shapely.Polygon(P), fr.y + y1, fr.y + y1 + 0.16, color=(120, 122, 124), mat=PAINT)
    lines = {0: ("LIVE ON BEALE", "NEW DAISY THEATRE"), 1: ("THE NEW DAISY", "SINCE 1942"), 2: ("NEW DAISY THEATRE", "330 BEALE ST")}
    for k in range(3):
        w = Front(fr.block, P[k] + fr.block.origin, P[k + 1] + fr.block.origin, fr.y)
        W = w.length
        F = Face(g, w, w.world(0.0, y0, 0.0), w.right, w.face, W, y1 - y0)
        board = rect(0.12, 0.3, W - 0.12, y1 - y0 - 0.1)
        w.box(b, 0, W, y0 + 0.2, y1, -0.1, 0.0, color=(70, 74, 80), mat=PAINT)
        F.board = rect(0, 0, W, y1 - y0)
        F.panel(board, (238, 236, 224), 0.055, d=0.01)
        w.sheet(b, rect(0.12, y0 + 0.3, W - 0.12, y1 - 0.1), 0.006, color=white, mat=PAINT)
        for j in range(4):
            F.paint(rect(0.12, 0.3 + 0.32 * (j + 1), W - 0.12, 0.312 + 0.32 * (j + 1)), (150, 152, 150), 0.012)
        for j, words in enumerate(lines[k]):
            F.text(words, W / 2, 1.05 - 0.58 * j, 0.34, "anton", (24, 24, 26), width=W * 0.82, d=0.02)
        for row_, y in ((0, 0.12), (1, y1 - y0 - 0.02)):
            n = max(6, int(W / 0.22))
            F.bulbs([(W * (i + 0.5) / n, y) for i in range(n)], "bulb", r=0.025, prog=CHASE, phase=3)
            del row_
    # Name on a plinth above, letters with a tube each
    w = fr.part(m - 4.2, m + 4.2, 1.6)
    F = Face(g, w, w.world(0, y1 + 0.2, 0.0), w.right, w.face, w.length, 1.3)
    F.board = None
    t = F.text("NEW DAISY", w.length / 2, 0.18, 1.0, "limelight", blue, width=7.6, d=0.06, thick=0.14)
    F.outline(t, "ice", inset=0.02, d=0.1)
    for x in np.linspace(m - 3.8, m + 3.8, 6):
        fr.beam(f, (x, y1 + 0.16, 1.5), (x, y1 + 1.2, 1.5), 0.05, 0.05, color=(70, 74, 80), mat=PAINT)
    # Downlights in the soffit
    for x in np.linspace(m - 4.4, m + 4.2, 8):
        for o in (0.7, 1.9):
            if o < 1.0 or noses[0] - 0.8 < x < noses[1] + 0.8:
                q = fr.world(x, y0 - 0.01, o)
                g.tube([q], "bulb", 0.06, STEADY)
                g.lamp(q - [0, 0.05, 0], 480, "bulb", face=np.array([0.0, -1.0, 0.0]))
    return g


def flag_mural(fr, s1, y0, top):
    """A flag as long as the wall, in folds that run down to the right. The drawing is ours; the subject and its size are not."""
    colors = {"red": (164, 48, 34), "white": (206, 203, 194), "blue": (34, 76, 148)}
    fold, lean, steps = 2.3, 0.6, 8  # metres from crest to crest, slant of the folds, shades in each
    edges = y0 + np.array([-1.0, 1.0, 2.0, 3.1, 4.25, 5.4, 8.0])
    wall = shapely.Polygon([(0.12, y0), (s1, y0), (s1, top[1]), (0.12, top[0])])
    canton = 3.5  # folds from the street

    def corner(j, i):
        up = edges[j] + 0.5 * abs(np.sin(np.pi * i / steps)) - 0.3
        return fold * i / steps - lean * (up - y0), up

    for i in range(-2, int((s1 + lean * 8) / fold * steps) + 2):
        shade = 1.14 - 0.62 * ((i % steps) / steps) ** 1.3
        for j in range(len(edges) - 1):
            cell = shapely.Polygon([corner(j, i), corner(j, i + 1), corner(j + 1, i + 1), corner(j + 1, i)]).buffer(0).intersection(wall)
            name = "blue" if j > 1 and i < canton * steps else "white" if j % 2 else "red"
            fr.sheet(fr.f, cell, 0.012, color=tuple(int(min(c * shade, 235)) for c in colors[name]), mat=PAINT)
    turn = np.pi / 2 - 0.12 + np.arange(10) * np.pi / 5
    star = 0.52 * np.where(np.arange(10) % 2, 0.42, 1.0)[:, None] * np.stack([np.cos(turn), np.sin(turn)], 1)
    for up, places in ((2.75, (1.1, 2.1, 3.02)), (4.05, (1.55, 2.5, 3.2)), (5.35, (1.95, 2.85))):
        for k in places:
            fr.sheet(fr.f, shapely.Polygon(star + (fold * k - lean * up, y0 + up)).intersection(wall), 0.018, color=(206, 208, 206), mat=PAINT)


def police(bl):
    """The precinct on Beale: red brick, a tiled pent roof, a flag over the whole east wall, a low annex before it."""
    S = SITE["police"]
    wall, cream, navy, pale = (138, 74, 58), (180, 170, 150), (32, 40, 70), (176, 166, 146)
    top_ = 11.2
    mass(bl, "police", S["roof"], top_, wall, coping=(92, 62, 50), back=(146, 88, 72))
    b, f = bl.m, bl.f
    fr = Front.of(bl, "police")
    L = fr.length
    y = S["pavement"]
    up = row(fr, [1.4, L / 2, L - 1.4], 5.0, 1.15, 2.4, frame=(40, 44, 50), sill=0.1, trim=cream, hood="flat", use=WAREHOUSE, level=0.05, blinds=0.6)
    fr.shops(top_, up, [(0.6, L - 0.6)], 3.0, wall, worn=0.6)
    shopfront(fr, 0.6, L - 0.6, 3.0, [("W", 1.7), ("F", 1.2), ("W", 1.7), ("W", 1.5)], "police", "kitchen", (40, 44, 52), glass=(0.7, 2.4))
    fr.band(4.35, 0.16, 0.07, color=cream, mat=STONE)
    for k in range(3):
        fr.band(9.1 + 0.22 * k, 0.11, 0.05 + 0.05 * k, color=wall, mat=BRICK)
    # Pent roof of red tiles over the cornice
    for x in np.arange(0.0, L, 0.3):
        fr.beam(b if int(x / 0.3) % 2 else f, (x + 0.15, 9.92, 0.78), (x + 0.15, 10.68, 0.02), 0.3, 0.07, color=(132, 56, 42), mat=STONE)
    fr.box(b, 0, L, 9.78, 9.9, 0, 0.75, color=(60, 48, 42), mat=WOOD, skip=())
    fr.box(b, L - 0.45, L, 10.2, 12.2, -0.55, 0.0, color=wall, mat=BRICK, skip=())
    awning(fr, 0.4, L - 0.4, 3.45, out=1.2, drop=0.75, colors=(navy,), stripe=2.0, valance=0.3, scallop=False)
    fr.part(0, L, 1.2).text(f, L / 2, 2.48, "ENTERTAINMENT DISTRICT UNIT", 0.17, "archivo-black", out=0.006, depth=0.004, color=(232, 230, 222), mat=PAINT)
    # East wall: plaster below, the painted flag above
    a, c = S["roofs"][0]["ring"][7:9]
    east = Front(bl, a, c, y)
    E = east.length
    ends = [float(decks("police")[0][1](q)) + 0.5 for q in (a, c)]
    east.sheet(b, rect(0, -1.0, E, 4.75), 0.03, color=pale, mat=MATTE)
    east.box(b, 0, 0.03, -1.0, 4.75, 0, 0.03, color=pale, mat=MATTE)
    LIT.append((east.part(0, E, 0.03), [], pale, False, 0.0, 4.75))
    flag_mural(east, E - 0.1, 4.75, ends)
    # Annex with the blue doors towards the garden
    ring = [(924.8, -616.9), (927.38, -617.39), (928.55, -608.6), (925.95, -608.25)]
    mass(bl, "police", 3.75, 4.0, pale, mat=MATTE, ring=ring, skip=(), coping=(84, 56, 44), roof_color=(150, 148, 142))
    for i, g in enumerate((Front(bl, ring[0], ring[1], y), Front(bl, ring[1], ring[2], y))):
        g.moulding(b, [(0, 0), (0.1, 0.05), (0.22, 0.2), (0.22, 0.32), (0, 0.36)], 3.66, color=(84, 56, 44), mat=WOOD)
        if i == 0:
            g.box(b, 0.35, 1.5, 0.0, 2.75, -0.02, 0.015, color=(60, 60, 58), mat=PAINT)
            g.sheet(f, rect(0.5, 0.55, 1.35, 2.5), 0.02, color=(24, 28, 30), mat=GLASS)
            lantern(g, 0.95, 3.0, 0.0)
            continue
        for s0, s1 in ((1.7, 4.3), (5.3, 7.9)):
            g.box(b, s0 - 0.1, s1 + 0.1, 0.0, 3.2, -0.02, 0.03, color=(58, 60, 66), mat=PAINT)
            g.sheet(f, rect(s0, 2.5, s1, 3.1), 0.036, color=(62, 80, 150), mat=PAINT)
            for k in range(2):
                m = s0 + (s1 - s0) / 2 * k
                g.sheet(f, rect(m + 0.04, 0.05, m + (s1 - s0) / 2 - 0.04, 2.42), 0.036, color=(50, 66, 136), mat=PAINT)
                g.sheet(f, rect(m + 0.3, 1.2, m + (s1 - s0) / 2 - 0.3, 2.2), 0.04, color=(28, 34, 40), mat=GLASS)
    # North of it a wing whose roof climbs to the height of the house
    p = bl.rel([(925.95, -608.25), (927.48, -608.36), (928.51, -600.68), (926.95, -600.9)])
    hs = np.array([4.6, 4.6, 8.95, 8.95])
    for i in range(4):
        j = (i + 1) % 4
        b.flat([arch.up(p[i], y - SUNK), arch.up(p[j], y - SUNK), arch.up(p[j], y + hs[j]), arch.up(p[i], y + hs[i])], [(0, 1, 2, 3)], color=pale, mat=MATTE)
    b.flat([arch.up(q, y + h) for q, h in zip(p, hs)], [(0, 1, 2, 3)], color=(70, 66, 64), mat=METAL)
    b.beam(arch.up(p[1], y + 4.62), arch.up(p[2], y + 8.97), 0.2, 0.16, color=(66, 48, 42), mat=METAL)
    # Two big coolers on red frames stand above the flag, smaller ones behind; places and heights from the survey.
    for (e, n), (w, d), low, high in (((922.75, -614.8), (2.0, 1.9), 10.9, 12.3), ((921.6, -610.8), (2.0, 1.9), 10.8, 12.25), ((920.6, -597.2), (2.2, 1.6), 9.3, 10.95), ((923.5, -600.3), (2.4, 1.5), 9.5, 11.15)):
        q = np.array([e, n]) - bl.origin
        b.box((q[0], y + (low + high) / 2, -q[1]), (w, high - low, d), yaw=fr.yaw, color=(150, 160, 166), mat=PAINT)
        f.box((q[0], y + high + 0.03, -q[1]), (w * 0.7, 0.06, d * 0.7), yaw=fr.yaw, color=(60, 62, 62), mat=PAINT)
        base = roof_at("police", e, n)
        for u in (-0.42, 0.42):
            for v in (-0.42, 0.42):
                k = q + fr.t * w * u + fr.o * d * v
                b.beam(arch.up(k, y + base), arch.up(k, y + low), 0.12, 0.12, color=(120, 50, 38), mat=PAINT)
        b.box((q[0], y + low - 0.08, -q[1]), (w + 0.5, 0.14, d + 0.4), yaw=fr.yaw, color=(120, 50, 38), mat=PAINT)
    speaker(fr, 0.5, 4.6)
    se.police(fr)
    for x in (0.55, L - 0.55):
        lantern(fr, x, 2.2, 0.0)
    bl.place("police", "Police, Entertainment District Unit", "Police station for the Beale Street district at 340 Beale, a flag painted over its whole east wall.", top=11.2)
    # Link and shed
    S = SITE["police_link"]
    mass(bl, "police_link", S["roof"], 4.9, wall, coping=cream)
    fr = Front.of(bl, "police_link")
    fr.box(b, 0.6, fr.length - 0.6, 0.0, 2.8, 0, 0.05, color=(60, 64, 68), mat=CORRUGATED)
    bl.place("police_link", "Yard gate", "Low building between the theatre and the police station.", top=4.9)
    S = SITE["shed"]
    y = S["pavement"]
    bl.ground(y)
    # A lean-to that opens towards the yard: the survey shows its roof fall from 2.6 m to 2 m, away from the yard.
    sw, se_, ne, nw = (936.3, -618.0), (940.9, -618.4), (941.9, -606.4), (937.3, -606.1)
    zinc, dull = (128, 134, 136), (112, 116, 116)
    for a, c, h0, h1 in ((sw, se_, 2.52, 1.96), (se_, ne, 1.96, 1.96), (ne, nw, 1.96, 2.52)):
        a, c = bl.rel(a), bl.rel(c)
        out = [arch.up(a, y - 0.5), arch.up(c, y - 0.5), arch.up(c, y + h1), arch.up(a, y + h0)]
        b.flat(out, [(0, 1, 2, 3)], color=dull, mat=CORRUGATED)
        b.flat(out, [(3, 2, 1, 0)], color=(70, 70, 68), mat=CORRUGATED, ao=0.5)
    over = [bl.rel(q) for q in ((935.9, -618.3), (941.3, -618.75), (942.3, -606.1), (936.95, -605.75))]
    top_side = [np.array(arch.up(q, y + h)) for q, h in zip(over, (2.66, 2.0, 2.0, 2.66))]
    b.flat(top_side, [(0, 1, 2, 3)], color=zinc, mat=CORRUGATED)
    b.flat([v - [0, 0.05, 0] for v in top_side], [(3, 2, 1, 0)], color=(64, 64, 62), mat=CORRUGATED, ao=0.4)
    for i in range(4):
        b.beam(top_side[i] - [0, 0.03, 0], top_side[(i + 1) % 4] - [0, 0.03, 0], 0.05, 0.12, color=dull, mat=METAL)
    for t in np.linspace(0.02, 0.98, 5):
        q = bl.rel(np.array(sw) * (1 - t) + np.array(nw) * t)
        b.beam(arch.up(q, y - 0.3), arch.up(q, y + 2.55), 0.11, 0.11, color=(92, 80, 68), mat=WOOD)
    fence(f, bl, [(927.5, -617.45), (931.5, -617.7), (935.9, -618.05)], y, h=1.85, posts=2.1)
    fence(f, bl, [(928.6, -605.3), (932.6, -605.3), (937.2, -605.6)], y, h=1.85, posts=2.1)
    bl.place("shed", "Yard shelter", "Open lean-to beside the fenced yard of the police station.", top=2.6)


def handy_house(bl):
    """The two-room house in which W. C. Handy raised his family, moved here from Jennette Place in 1985."""
    S = SITE["handy_house"]
    y = 18.72
    bl.ground(y)
    b, f = bl.m, bl.f
    blue, white, roof = (112, 136, 166), (216, 216, 210), (112, 108, 104)
    ring = np.array(arch.ccw(bl.rel(S["ring"])))
    # Corners: SW, SE, NE, NW; the ridge runs from the porch to the garden
    s = np.lexsort((ring[:, 0], ring[:, 1]))
    south, north = ring[s[:2]], ring[s[2:]]
    sw, se_ = south[np.argsort(south[:, 0])]
    nw, ne = north[np.argsort(north[:, 0])]
    floor_ = 0.55
    eave, ridge, porch = 3.75, 5.05, 1.9
    o = np.array(bl.origin, float)
    pw, pe = sw + (nw - sw) / np.hypot(*(nw - sw)) * porch, se_ + (ne - se_) / np.hypot(*(ne - se_)) * porch
    front = Front(bl, pw + o, pe + o, y)
    L = front.length
    m = L / 2
    dx, wx = L * 0.3, L * 0.72
    holes = [rect(dx - 0.46, floor_ + 0.02, dx + 0.46, floor_ + 2.1), rect(wx - 0.45, floor_ + 0.55, wx + 0.45, floor_ + 2.15)]
    clap = lambda g, y0, y1, cut=(): [g.sheet(f, rect(0, h, g.length, h + 0.012).difference(shapely.union_all(cut)) if cut else rect(0, h, g.length, h + 0.012), 0.016, thick=0.016, color=(88, 110, 138), mat=PAINT) for h in np.arange(y0, y1, 0.14)]
    gable = shapely.Polygon([(0, floor_ - 0.1), (L, floor_ - 0.1), (L, eave), (m, ridge), (0, eave)])
    front.sheet(b, gable.difference(shapely.union_all(holes)), 0.0, both=True, thick=0.12, color=blue, mat=PAINT)
    clap(front, floor_, eave, holes)
    side_e = Front(bl, pe + o, ne + o, y)
    rear = Front(bl, ne + o, nw + o, y)
    side_w = Front(bl, nw + o, pw + o, y)
    for g, xs in ((side_e, (1.6, 4.6, 8.0, 11.0)), (side_w, (1.8, 4.8, 8.2, 10.9))):
        cut = [rect(x - 0.42, floor_ + 0.6, x + 0.42, floor_ + 2.15) for x in xs]
        g.wall(floor_ - 0.1, eave, cut, 0.08, color=blue, mat=PAINT)
        clap(g, floor_, eave, cut)
        for x in xs:
            _glazing(g, x, floor_ + 0.6, 0.84, 1.55, white)
        for x in np.arange(0.2, g.length, 1.9):  # brick piers under the sills
            g.box(b, x - 0.2, x + 0.2, -0.6, floor_ - 0.1, -0.35, -0.02, color=(140, 84, 68), mat=BRICK, skip=())
    rear.sheet(b, gable, 0.0, both=True, thick=0.1, color=blue, mat=PAINT)
    clap(rear, floor_, eave)
    b.prism(shapely.Polygon([pw, pe, ne, nw]), y + floor_ - 0.25, y + floor_ - 0.1, color=(96, 92, 88), mat=WOOD, bottom=True)
    _glazing(front, wx, floor_ + 0.55, 0.9, 1.6, white)
    front.sheet(b, holes[0], -0.08, color=(126, 60, 48), mat=PAINT)
    front.box(f, dx - 0.4, dx + 0.4, floor_ + 0.05, floor_ + 2.05, -0.08, -0.05, color=(70, 72, 74), mat=LATTICE)
    for h in holes:
        front.sheet(f, h.buffer(0.1, join_style="mitre").difference(h), 0.03, thick=0.03, color=white, mat=PAINT)
    # Roof with white boards along its edges
    over = 0.3
    A = Front(bl, sw + o, se_ + o, y)
    depth = float(np.hypot(*(nw - sw)))
    h0 = eave - over * (ridge - eave) / m
    for s0 in (-over, L + over):
        q = [A.at(s0, h0, -porch + 0.25), A.at(s0, h0, -depth - 0.2), A.at(m, ridge, -depth - 0.2), A.at(m, ridge, -porch + 0.25)]
        q = q[::-1] if s0 > 0 else q
        b.flat(q[::-1], [(0, 1, 2, 3)], color=roof, mat=STONE)
        b.flat([p - [0, 0.07, 0] for p in q], [(0, 1, 2, 3)], color=white, mat=PAINT, ao=0.6)
        for d in (-porch + 0.27, -depth - 0.22):
            A.beam(b, (s0, h0 + 0.0, d), (m, ridge + 0.0, d), 0.05, 0.16, color=white, mat=PAINT)
        A.beam(b, (s0, h0, -porch + 0.25), (s0, h0, -depth - 0.2), 0.05, 0.14, color=white, mat=PAINT)
    # Porch: low hipped roof on turned posts, steps with white handrails
    py = 3.2
    q = [A.at(-0.15, py, 0.15), A.at(L + 0.15, py, 0.15), A.at(L + 0.15, py + 0.55, -porch), A.at(-0.15, py + 0.55, -porch)]
    b.flat(q, [(0, 1, 2, 3)], color=roof, mat=STONE)
    b.flat([p - [0, 0.06, 0] for p in q], [(3, 2, 1, 0)], color=white, mat=PAINT, ao=0.7)
    A.beam(b, (-0.15, py - 0.05, 0.13), (L + 0.15, py - 0.05, 0.13), 0.06, 0.2, color=white, mat=PAINT)
    for s in (-0.15, L + 0.15):
        A.beam(b, (s, py - 0.05, 0.13), (s, py + 0.48, -porch), 0.05, 0.16, color=white, mat=PAINT)
    b.prism(shapely.Polygon([sw, se_, pe, pw]), y - 0.6, y + floor_, color=(132, 128, 122), mat=WOOD)
    for s in (0.1, L * 0.5 + 0.25, L - 0.1):
        b.lathe([(0.075, 0), (0.075, 0.5), (0.05, 0.6), (0.06, 1.3), (0.05, 2.0), (0.075, 2.1), (0.075, py - floor_ - 0.1)], center=A.at(s, floor_, -0.12), sides=8, color=white, mat=PAINT)
    for k in range(3):
        A.box(b, dx - 0.65, dx + 0.65, -0.3, floor_ - 0.18 * (k + 1), 0.28 * k, 0.28 * (k + 1), color=(150, 146, 138), mat=WOOD)
    for s in (dx - 0.7, dx + 0.7):
        A.beam(b, (s, floor_ + 0.85, -0.05), (s, 0.85, 0.95), 0.06, 0.08, color=white, mat=PAINT)
        A.box(b, s - 0.05, s + 0.05, -0.2, 0.95, 0.9, 1.0, color=white, mat=PAINT, skip=())
    for s in np.linspace(dx + 0.9, L - 0.15, 14):
        A.box(f, s - 0.02, s + 0.02, floor_, floor_ + 0.75, -0.14, -0.1, color=white, mat=PAINT, skip=())
    A.beam(f, (dx + 0.8, floor_ + 0.78, -0.12), (L - 0.1, floor_ + 0.78, -0.12), 0.05, 0.06, color=white, mat=PAINT)
    c = bl.rel([(951.8, -585.0)])[0]
    b.box((c[0], y + 5.0, -c[1]), (0.75, 1.7, 0.6), yaw=A.yaw, color=(140, 84, 68), mat=BRICK)
    b.box((c[0], y + 5.85, -c[1]), (0.9, 0.12, 0.75), yaw=A.yaw, color=(120, 72, 60), mat=BRICK)
    # Board beside the porch, picket fence round the garden
    u = Front(bl, np.array([955.6, -593.4]), np.array([957.4, -593.5]), y)
    u.box(b, 0, 1.75, 0.5, 2.1, -0.04, 0.04, color=(38, 92, 150), mat=PAINT, skip=())
    for x in (0.05, 1.7):
        u.box(f, x - 0.05, x + 0.05, -0.4, 2.2, -0.07, 0.07, color=white, mat=PAINT, skip=())
    u.text(f, 0.87, 1.72, "W. C. HANDY", 0.17, "bevan", out=0.042, depth=0.0, color=(234, 232, 224), mat=PAINT)
    u.text(f, 0.87, 1.42, "HOME & MUSEUM", 0.12, "archivo-black", out=0.042, depth=0.0, color=(234, 232, 224), mat=PAINT)
    ground = bl.floor
    path = [(946.4, -577.5), (944.9, -597.2), (949.6, -598.3)], [(951.6, -598.6), (961.4, -599.8), (965.6, -597.4)]
    for pts in path:
        for p0, p1 in zip(pts, pts[1:]):
            p0, p1 = np.array(p0), np.array(p1)
            d = float(np.hypot(*(p1 - p0)))
            n = int(d / 0.17)
            y0 = float(ground(*p0))
            y1 = float(ground(*p1))
            g = Front(bl, p0, p1, 0.0)
            for h in (0.28, 0.72):
                g.beam(b, (0, y0 + h, -0.03), (d, y1 + h, -0.03), 0.03, 0.07, color=white, mat=PAINT)
            for k in range(n):
                x = (k + 0.5) * d / n
                h = y0 + (y1 - y0) * x / d
                g.sheet(f, shapely.Polygon([(x - 0.045, h + 0.05), (x + 0.045, h + 0.05), (x + 0.045, h + 0.9), (x, h + 0.98), (x - 0.045, h + 0.9)]), 0.0, both=True, color=white, mat=PAINT)
            for x in np.arange(0, d + 0.01, d / max(1, round(d / 2.4))):
                h = y0 + (y1 - y0) * x / d
                g.box(b, x - 0.05, x + 0.05, h - 0.4, h + 1.02, -0.12, -0.02, color=white, mat=PAINT, skip=())
    glow = Sign("handy_porch", "handy-house", "dark")
    glow.floor = y
    glow.lamp(A.world(m, py - 0.15, -0.9), 500, "bulb")
    glow.tube([A.world(m, py - 0.2, -0.9)], "bulb", 0.05)
    bl.place("handy_house", "W. C. Handy House", "Two-room house in which the composer lived with his family in the 1910s; brought here from Jennette Place in the mid-1980s and open as a museum.", top=5.2)


def _glazing(fr, x, y0, w, h, white):
    part = pane(fr.m, w, h, white, mull=(1, 1), bar=0.035, level=0.01, blinds=0.8)
    p, q = fr.plan(x - w / 2, -0.06), fr.plan(x + w / 2, -0.06)
    fr.m.wall((p[0], -p[1]), (q[0], -q[1]), fr.y + y0, fr.y + y0 + h, part=part, cols=1, rows=1, color=white, mat=PAINT)
    o = rect(x - w / 2, y0, x + w / 2, y0 + h)
    fr.sheet(fr.f, o.buffer(0.1, join_style="mitre").difference(o), 0.03, thick=0.03, color=white, mat=PAINT)


def build(bl):
    for make in (kiosk_west, kiosk_east, stage, handy_park, docks, coyote, new_daisy, police, handy_house):
        t = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        make(bl)
        u = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        print(f"  {make.__name__:<14} {u[0] - t[0]:>7} main {u[1] - t[1]:>7} fine")
