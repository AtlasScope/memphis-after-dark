"""The side towards the arena: the backs of the clubs between B.B. King and Rufus Thomas Boulevard.

No photograph shows them well. Masses, roofs, sheds, the sail and the machines are measured in the lidar of 2017 and the
imagery of 2025; doors, lamps, pipes and piers are what such walls have.
"""
import numpy as np
import shapely

import arch
from kit import *
from kit import BLACK, SITE, WHITE
from mesh_format import BRICK, CLADDING, CONCRETE, CORRUGATED, LAMP, MATTE, METAL, PAINT, WITH_LAMPS, WOOD
from neon import Sign
from south import table

STUCCO, RED = (186, 174, 150), (150, 44, 46)


def turned(p, u, v, deg):
    """Plan point u metres along and v metres across from p, in a frame turned by deg."""
    a = np.radians(deg)
    return np.array([p[0] + u * np.cos(a) - v * np.sin(a), p[1] + u * np.sin(a) + v * np.cos(a)])


def condenser(b, f, c, y, size, yaw, color=(168, 170, 168)):
    """Cooling machine with a round fan on top; c: plan point of the block."""
    b.box((c[0], y + size[1] / 2 + 0.12, -c[1]), size, yaw=yaw, color=color, mat=PAINT)
    b.box((c[0], y + 0.06, -c[1]), (size[0] * 0.8, 0.12, size[2] * 0.8), yaw=yaw, color=(80, 80, 78))
    r = min(size[0], size[2]) * 0.36
    f.lathe([(r, 0.0), (r, 0.1), (r * 0.9, 0.1), (r * 0.9, 0.02), (0.0, 0.02)], center=(c[0], y + size[1] + 0.12, -c[1]), sides=12, color=(52, 54, 56), mat=METAL)


def kitchens(bl):
    """The long back building: a wall of 27 m, over it a steep metal roof and behind that a red monitor on the flat roof."""
    y = SITE["alfreds_back"]["pavement"]
    bl.ground(y)
    b, f = bl.m, bl.f
    sw, se_, ne = (762.32, -648.87), (789.28, -651.80), (790.3, -642.11)
    fr = Front(bl, sw, se_, y)
    L, eave, ridge, deep, flat = fr.length, 9.9, 14.2, 6.6, 11.2
    wall, slate, white = (164, 128, 106), (104, 112, 122), (206, 202, 192)
    P = lambda s, o: fr.plan(s, o) + bl.origin
    # Doors to the yard and the kitchens, small windows of the stores above
    gate, doors = rect(9.7, -0.3, 13.0, 3.5), [rect(5.6, -0.3, 6.7, 2.25), rect(14.5, -0.3, 15.6, 2.25), rect(16.0, -0.3, 17.4, 2.4)]
    up = [sash(fr, x, 5.7, 1.05, 1.5, frame=(120, 116, 108), sill=0.08, level=0.004, seed=0.13 * k, boarded=(96, 88, 78) if k in (1, 5) else None) for k, x in enumerate((2.5, 6.0, 7.9, 10.4, 12.3, 15.8, 20.2, 24.6))]
    holes = [gate, *doors, *up]
    fr.weather(eave - 0.62, holes, wall, 0.5)
    fr.wall(-SUNK, eave, holes, 0.25, color=wall, mat=BRICK, behind={"color": (58, 54, 52), "mat": MATTE})
    fr.sheet(b, rect(9.7, 0, 13.0, 3.5), -0.18, color=(150, 152, 150), mat=CORRUGATED)
    for d in doors:
        s0, _, s1, top = d.bounds
        fr.sheet(b, rect(s0, 0, s1, top), -0.14, color=(94, 70, 60), mat=PAINT)
        fr.box(f, s0 + 0.1, s1 - 0.1, top + 0.32, top + 0.4, 0, 0.75, color=(70, 74, 78), mat=PAINT, skip=())
        fr.rod(f, [(s1 - 0.16, 0.95, -0.12), (s1 - 0.16, 1.2, -0.12)], 0.02, color=(150, 140, 110), mat=METAL)
    for s in np.linspace(0.3, L - 0.3, 7):
        fr.box(b, s - 0.3, s + 0.3, -SUNK, eave - 0.5, 0, 0.11, color=wall, mat=BRICK)
    fr.band(eave - 0.62, 0.14, 0.13, color=wall, mat=BRICK)
    for s in (4.2, 13.1, 22.0):
        downpipe(fr, s, 0.2, eave - 0.1, (120, 118, 112), out=0.17)
    for s, h in ((7.6, 0.9), (8.05, 1.1), (8.5, 0.9), (18.6, 1.2)):  # meters and switch boxes
        fr.box(f, s - 0.18, s + 0.18, h, h + 0.6, 0, 0.18, color=(132, 136, 136), mat=PAINT)
        fr.rod(f, [(s, h + 0.6, 0.08), (s, h + 2.4, 0.08)], 0.025, color=(120, 122, 122), mat=METAL)
    # Gutter, the metal roof with its standing seams, the gables
    fr.box(b, -0.1, L + 0.1, eave - 0.18, eave, 0.02, 0.3, color=white, mat=PAINT, skip=())
    q = [fr.at(-0.15, eave, 0.3), fr.at(L + 0.15, eave, 0.3), fr.at(L + 0.15, ridge, -deep), fr.at(-0.15, ridge, -deep)]
    b.flat(q, [(0, 1, 2, 3)], color=slate, mat=CLADDING)
    for s in np.arange(0.2, L, 0.6):
        fr.beam(f, (s, eave + 0.02, 0.3), (s, ridge + 0.02, -deep), 0.035, 0.07, color=slate, mat=PAINT)
    west, east = Front(bl, (762.97, -641.54), sw, y), Front(bl, se_, ne, y)
    W, E = west.length, east.length
    west.sheet(b, shapely.Polygon([(0, -SUNK), (W, -SUNK), (W, eave), (W - deep, ridge), (0, ridge)]), 0.0, color=wall, mat=BRICK)
    east.sheet(b, shapely.Polygon([(0, -SUNK), (E, -SUNK), (E, flat + 0.4), (deep, flat + 0.4), (deep, ridge), (0, eave)]), 0.0, color=wall, mat=BRICK)
    p, r = fr.plan(L, -deep), fr.plan(0, -deep)
    b.wall((p[0], -p[1]), (r[0], -r[1]), y + flat, y + ridge, color=white, mat=PAINT)
    deck = shapely.Polygon(bl.rel([P(0, -deep), P(L, -deep), ne, (790.88, -636.73), (783.13, -635.87), (774.98, -635.01), (763.9, -633.71), (762.97, -641.54)]))
    b.prism(shapely.geometry.polygon.orient(deck), y + flat - 0.02, y + flat, color=(200, 200, 196), mat=MATTE, ao=0.85)
    # Red monitor: upright to the north, sloping to the south
    c, deg = (776.0, -645.0), -6.2
    m = Front(bl, turned(c, -10.2, 3.0, deg), turned(c, 10.6, 3.0, deg), y)
    M, back = m.length, -3.7
    b.flat([m.at(-0.1, 12.2, 0.15), m.at(M + 0.1, 12.2, 0.15), m.at(M + 0.1, ridge, back), m.at(-0.1, ridge, back)], [(0, 1, 2, 3)], color=(146, 52, 50), mat=CLADDING)
    for s in np.arange(0.3, M, 0.6):
        m.beam(f, (s, 12.22, 0.15), (s, ridge + 0.02, back), 0.035, 0.07, color=(146, 52, 50), mat=PAINT)
    m.box(b, 0, M, flat - 0.1, 12.15, -0.05, 0, color=white, mat=PAINT)
    for g, o in ((Front(bl, m.plan(0, back) + bl.origin, m.plan(0) + bl.origin, y), 1), (Front(bl, m.plan(M) + bl.origin, m.plan(M, back) + bl.origin, y), 0)):
        w = g.length
        low, high = ((w, 12.2), (0, ridge)) if o else ((0, 12.2), (w, ridge))
        g.sheet(b, shapely.Polygon([(0, flat - 0.1), (w, flat - 0.1), *([low, high] if o else [high, low])]), 0.0, color=white, mat=PAINT)
    p, r = m.plan(M, back), m.plan(0, back)
    b.wall((p[0], -p[1]), (r[0], -r[1]), y + flat, y + ridge, color=white, mat=PAINT)
    for u, v, size in ((8.8, 8.4, (1.9, 1.5, 1.5)), (6.4, 8.2, (1.5, 1.2, 1.3)), (-3.0, 8.3, (1.6, 1.1, 1.4)), (12.6, 4.4, (1.2, 1.0, 1.2))):
        condenser(b, f, turned(c, u, v, deg) - bl.origin, y + flat, size, 0.108)
    # Lower part at the side street, all machines on top
    ring = [(781.47, -650.95), (789.28, -651.80), (788.77, -656.66), (780.97, -655.85)]
    mass(bl, "alfreds_back", 4.35, 4.8, wall, ring=ring, skip=(), coping=(150, 146, 138), roof_color=(170, 170, 166))
    for k, (e, n) in enumerate(((782.6, -652.4), (784.7, -652.7), (786.9, -652.9), (782.4, -654.5), (784.5, -654.8), (786.7, -655.0))):
        condenser(b, f, np.array([e, n]) - bl.origin, y + 4.35, (1.5, 1.25 if k % 2 else 1.05, 1.25), 0.108, (60, 62, 66) if k in (1, 2, 4) else (178, 180, 178))
    south = Front(bl, ring[3], ring[2], y)
    south.sheet(f, rect(1.4, 0, 2.5, 2.2), 0.02, thick=0.02, color=(94, 70, 60), mat=PAINT)
    south.box(f, 3.6, 5.6, 2.4, 3.2, 0, 0.05, color=(90, 94, 96), mat=PAINT)  # louvre
    for h in np.arange(2.46, 3.2, 0.1):
        south.box(f, 3.65, 5.55, h, h + 0.03, 0.05, 0.09, color=(120, 124, 126), mat=PAINT)
    # Lamps over the doors; they burn all night
    g = Sign("backs", "street", "dusk")
    g.floor = y
    for wall_, s, h in ((fr, 6.15, 3.0), (fr, 11.35, 4.1), (fr, 15.05, 3.0), (fr, 16.7, 3.2), (south, 1.95, 2.8)):
        wall_.box(f, s - 0.16, s + 0.16, h, h + 0.2, 0, 0.2, color=(60, 62, 64), mat=PAINT)
        wall_.box(f, s - 0.13, s + 0.13, h - 0.02, h, 0.03, 0.19, color=(255, 214, 160), mat=LAMP, light=6.0, prog=WITH_LAMPS, skip=())
        g.lamp(wall_.world(s, h - 0.03, 0.14), 700, "bulb", face=np.array([0.0, -1.0, 0.0]) * 0.9 + wall_.face * 0.4)
    bl.place("alfreds_back", "Kitchens of the clubs", "Back building between Beale Street and the arena with stores, kitchens and loading doors.", top=ridge - 1)


def yard(bl):
    """Walled yard behind Alfred's terrace: sheds, a canopy and the green press for the rubbish."""
    y = 17.6
    bl.ground(y)
    b, f = bl.m, bl.f
    line = [(741.75, -639.3), (741.2, -643.1), (740.6, -646.7), (749.1, -651.6), (754.0, -652.6), (761.5, -653.2), (762.25, -649.0)]
    for k, (p, q) in enumerate(zip(line, line[1:])):
        fr = Front(bl, p, q, y)
        L = fr.length
        gap = [rect(L - 4.6, -2, L - 0.7, 4)] if k == 4 else []
        shape = rect(0, -SUNK, L, 3.0)
        fr.sheet(b, shape.difference(gap[0]) if gap else shape, 0.0, both=True, thick=0.24, edge=RED, color=STUCCO, mat=CONCRETE)
        for s0, s1 in ([(0, L)] if not gap else [(0, L - 4.6), (L - 0.7, L)]):
            fr.box(b, s0, s1, 3.0, 3.1, -0.3, 0.06, color=RED, mat=PAINT, skip=())
            fr.box(f, s0, s1, 0.85, 0.95, 0, 0.03, color=RED, mat=PAINT)
        if gap:  # iron gate for the cart
            for s in np.arange(L - 4.55, L - 0.7, 0.13):
                fr.box(f, s, s + 0.03, 0.06, 2.5, -0.14, -0.11, color=BLACK, mat=PAINT, skip=())
            for h in (0.12, 1.3, 2.45):
                fr.box(b, L - 4.6, L - 0.7, h, h + 0.06, -0.15, -0.1, color=BLACK, mat=PAINT, skip=())
    paved(b, bl, shapely.Polygon([*line, (762.0, -641.6), (746.8, -639.8)]).buffer(-0.12), lambda e, n: float(bl.floor(e, n)) + 0.05, 1.5, color=(128, 124, 116), mat=CONCRETE)
    # Green press, 7 m long, ribs on its sides
    c, yaw = np.array([746.9, -646.0]) - bl.origin, np.radians(-29)
    green = (44, 128, 84)
    b.box((c[0], y + 1.42, -c[1]), (6.3, 2.3, 2.3), yaw=yaw, color=green, mat=CORRUGATED)
    b.box((c[0], y + 0.16, -c[1]), (6.1, 0.22, 1.5), yaw=yaw, color=(40, 42, 44), mat=METAL)
    t = np.array([np.cos(yaw), np.sin(yaw)])
    for k in range(8):
        q = c + t * (-2.8 + 0.8 * k)
        f.box((q[0], y + 1.42, -q[1]), (0.08, 2.32, 2.42), yaw=yaw, color=(38, 110, 72), mat=PAINT)
    # Sheds under dark roofs, the light one with machines on it
    for ring, h, wall, roof in (
        ([(750.4, -645.4), (759.6, -646.4), (758.9, -652.4), (749.7, -651.0)], 3.0, (120, 92, 76), (74, 78, 84)),
        ([(749.4, -641.0), (754.0, -641.5), (753.6, -644.9), (749.0, -644.4)], 4.9, (168, 164, 154), (176, 176, 172)),
        ([(755.0, -641.6), (760.2, -642.2), (759.8, -645.9), (754.6, -645.3)], 3.6, (120, 92, 76), (74, 78, 84)),
    ):
        p = arch.ccw(bl.rel(ring))
        arch.walls(b, p, y - 1.0, y + h, color=wall, mat=WOOD if h < 4 else PAINT)
        arch.slab(b, arch.grow(p, 0.25), y + h, y + h + 0.16, bottom=True, color=roof, mat=MATTE)
    for e, n in ((750.6, -642.2), (752.3, -643.4)):
        condenser(b, f, np.array([e, n]) - bl.origin, y + 5.06, (1.3, 0.9, 1.1), 0.108)
    # White awning over the way to the kitchen door
    a = [bl.rel([p])[0] for p in ((752.6, -644.4), (754.2, -644.2), (759.0, -650.4), (755.4, -650.9))]
    top = [arch.up(p, y + h) for p, h in zip(a, (5.0, 5.0, 3.5, 3.5))]
    b.flat(top[::-1], [(0, 1, 2, 3)], color=(214, 214, 208))
    b.flat(top, [(0, 1, 2, 3)], color=(150, 150, 146), ao=0.6)


def sail(bl):
    """Wet Willie's terrace on the arena side: a gallery under red roofs on three sides, a bar and a white sail on a mast."""
    S = SITE["wet_back"]
    y = S["pavement"]
    bl.ground(y)
    b, f = bl.m, bl.f
    A, C, D, B = (np.array(p) for p in ((788.77, -656.66), (802.9, -658.43), (804.47, -643.65), (790.3, -642.11)))
    brick, tile, violet = (138, 78, 60), (142, 64, 54), (108, 96, 120)
    area = shapely.Polygon([A, C, D, B])
    paved(b, bl, area.buffer(-0.05), lambda e, n: float(bl.floor(e, n)) + 0.05, 1.5, color=(140, 92, 74), mat=BRICK)
    south, east, west = Front(bl, A, C, y), Front(bl, C, D, y), Front(bl, (789.28, -651.80), A, y)
    for fr, n, way in ((south, 4, 2), (east, 4, -1)):
        L = fr.length
        xs = np.linspace(0.3, L - 0.3, n + 1)
        for s in xs:
            fr.box(b, s - 0.3, s + 0.3, -SUNK, 3.45, -0.6, 0, color=brick, mat=BRICK, skip=())
            fr.box(b, s - 0.36, s + 0.36, 3.45, 3.6, -0.66, 0.06, color=(196, 188, 170), mat=CONCRETE, skip=())
        fr.box(b, 0, L, 3.6, 3.85, -0.5, -0.1, color=(196, 188, 170), mat=CONCRETE, skip=())
        q = [fr.at(-0.1, 3.86, 0.2), fr.at(L + 0.1, 3.86, 0.2), fr.at(L + 0.1, 4.2, -2.0), fr.at(-0.1, 4.2, -2.0)]
        b.flat(q, [(0, 1, 2, 3)], color=tile, mat=CORRUGATED)
        b.flat([p - [0, 0.07, 0] for p in q], [(3, 2, 1, 0)], color=(96, 70, 60), mat=WOOD, ao=0.6)
        for s in xs:
            fr.box(b, s - 0.08, s + 0.08, -0.5, 4.05, -1.98, -1.82, color=(70, 52, 44), mat=WOOD, skip=())
        for k, (s0, s1) in enumerate(zip(xs, xs[1:])):
            if k == way:
                continue
            fr.box(b, s0 + 0.3, s1 - 0.3, -SUNK, 0.8, -0.45, -0.15, color=brick, mat=BRICK, skip=())
            fence(f, bl, [fr.plan(s0 + 0.3, -0.3) + bl.origin, fr.plan(s1 - 0.3, -0.3) + bl.origin], y + 0.8, h=1.15, step=0.14)
    # Gallery along the kitchens
    L = west.length
    q = [west.at(0, 3.86, -0.1), west.at(L, 3.86, -0.1), west.at(L, 4.2, -2.1), west.at(0, 4.2, -2.1)]
    b.flat(q, [(0, 1, 2, 3)], color=tile, mat=CORRUGATED)
    # Bar under a flat violet roof, open to the sail
    ring = [turned((797.0, -650.5), u, v, -6.2) for u, v in ((-6.6, -1.6), (-1.0, -1.6), (-1.0, 4.0), (-6.6, 4.0))]
    p = arch.ccw(bl.rel(ring))
    arch.slab(b, arch.grow(p, 0.35), y + 3.75, y + 4.0, bottom=True, color=violet, mat=MATTE)
    bar = Front(bl, ring[1], ring[2], y)
    side = Front(bl, ring[0], ring[1], y)
    for g in (bar, side):
        W = g.length
        g.wall(-SUNK, 3.75, [rect(0.4, 1.08, W - 0.4, 2.7)], 0.2, color=(92, 70, 58), mat=WOOD)
        g.box(b, 0.3, W - 0.3, 1.0, 1.08, -0.2, 0.35, color=(120, 84, 56), mat=WOOD, skip=())
        Rooms.add(g, 0.4, W - 0.4, 1.08, 2.7, -0.1, "wet-willies", "bar", open_=1.0)
        for x in np.arange(0.9, W - 0.5, 0.8):
            f.lathe([(0.17, 0), (0.03, 0.03), (0.03, 0.68), (0.17, 0.7), (0.17, 0.76), (0, 0.76)], center=g.at(x, g.foot(x, 0.75) + 0.05, 0.75), sides=8, color=(150, 152, 154), mat=METAL)
    # Machines on a rack along the house
    rack = [turned((797.0, -650.5), u, v, -6.2) for u, v in ((-0.4, 4.6), (6.6, 4.6), (6.6, 7.0), (-0.4, 7.0))]
    arch.slab(b, bl.rel(rack), y + 3.7, y + 3.85, bottom=True, color=(120, 122, 122), mat=METAL)
    for e, n in rack:
        r = np.array([e, n]) - bl.origin
        b.box((r[0], y + 1.6, -r[1]), (0.14, 4.3, 0.14), yaw=0.108, color=(120, 122, 122), mat=METAL)
    for k in range(4):
        condenser(b, f, turned((797.0, -650.5), 0.7 + 1.65 * k, 5.8, -6.2) - bl.origin, y + 3.85, (1.3, 1.0, 1.3), 0.108, (150, 152, 152) if k % 2 else (90, 92, 94))
    # The sail: steep at the mast, flat at its scalloped edges
    peak, hook = np.array([798.0, -652.2]) - bl.origin, bl.rel([(796.1, -647.1), (789.9, -652.9), (796.4, -656.6), (803.2, -657.2), (803.6, -648.2)])
    high, low, n, m = 7.4, 4.55, 9, 7
    white, under = (226, 226, 220), (176, 176, 172)
    g = Sign("ww_sail", "wet-willies")
    g.floor = y
    o = np.array([bl.origin[0], 0.0, -bl.origin[1]])
    for a, c in zip(hook, np.roll(hook, -1, 0)):
        t = np.linspace(0, 1, n)
        rim = a + (c - a) * t[:, None] + (peak - (a + c) / 2) * (0.42 * t * (1 - t) * 4)[:, None] * 0.55
        rows = []
        for r in np.linspace(0.03, 1, m):
            q = peak + (rim - peak) * r
            h = low + (high - low) * (1 - r) ** 1.9 + 0.22 * np.sin(np.pi * t) * r * r
            rows.append(np.stack([q[:, 0], y + h, -q[:, 1]], 1))
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(n - 1):
                v = [r0[k], r1[k], r1[k + 1], r0[k + 1]]
                up = np.cross(v[1] - v[0], v[2] - v[0])[1]
                v = v if up > 0 else v[::-1]
                b.flat(v, [(0, 1, 2, 3)], color=white)
                b.flat(v[::-1], [(0, 1, 2, 3)], color=under, ao=0.7)
        edge = rows[-1]
        f.tube([p - [0, 0.02, 0] for p in edge], 0.025, sides=5, color=(120, 122, 122), mat=METAL)
        for k in range(1, n - 1, 2):  # bulbs along the cable
            g.tube([edge[k] + o - [0, 0.12, 0]], "bulb", 0.03)
        q = a + (a - peak) / np.hypot(*(a - peak)) * 0.35
        b.tube([(q[0], y - 0.5, -q[1]), (a[0], y + low + 0.1, -a[1])], 0.07, sides=8, color=(196, 198, 198), mat=METAL)
    b.tube([(peak[0], y - 0.5, -peak[1]), (peak[0], y + high + 0.25, -peak[1])], 0.09, sides=10, color=(196, 198, 198), mat=METAL)
    for s, d in ((3.2, -4.4), (6.4, -5.0), (9.6, -3.9), (12.0, -6.2), (8.4, -7.4), (11.6, -9.6)):
        table(f, south, s, d, WHITE, y=south.foot(s, d) + 0.05)
    bl.place("wet_back", "Wet Willie's terrace", "Yard on the arena side with a bar under a white sail.", ring=[tuple(q) for q in (A, C, D, B)], top=5.0)


def build(bl):
    for part in (kitchens, yard, sail):
        t = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        part(bl)
        u = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        print(f"  {part.__name__:<14} {u[0] - t[0]:>7} main {u[1] - t[1]:>7} fine")
