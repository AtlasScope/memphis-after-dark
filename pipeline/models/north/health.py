"""Shelby County Health Department, 2022: three stacked boxes of tilted metal panels with a stair drawn across the front.

It is younger than the lidar. Heights and rhythm were measured on photographs of the south and east fronts (panels of four
feet, sixteen feet from floor to floor), widths on the outline in OpenStreetMap and the photograph of June 2025. No picture
shows the north and west sides, which repeat the other two without their glass corners.
"""
import numpy as np
import shapely

from kit import *  # noqa: F403

SKIN = {"color": (184, 167, 157), "mat": CLADDING}
CLAY_SKIN = {"color": (180, 150, 131), "mat": CLADDING}
WHITE = {"color": (228, 228, 224), "mat": PAINT}
TPO = {"color": (218, 216, 210), "mat": PAINT}
OAK = {"color": (172, 98, 50), "mat": WOOD}

# Floors in metres over the entrance, each with the band of panels that hides its slab.
L2, L3, TOP, CROWN = 4.88, 9.78, 14.6, 19.43
HEAD1, HEAD2, HEAD3 = 3.6, 8.48, 13.33
EAST, NORTH, BACK, WEST = 67.5, 41.5, 2.7, 2.77  # the main front stands BACK behind the stair, the ground floor starts at WEST
# Upper edge of the stair's housing: over the third floor, down to the second, down to the entrance.
RIDGE = [(0.0, TOP), (21.7, TOP), (30.5, L3), (40.0, L3), (48.9, 4.95), (65.34, 4.95)]


def clad(b, face, s0, s1, h0, h1, y, rng, step=1.22, loose=0.0, skip=None, **look):
    """Panels in a grid, some of them hinged out by a hand's breadth, which is what makes these walls flicker in the sun.

    loose: share of the hinged ones. skip: function of (s, h) that is true where nothing can be seen."""
    left, right = (min(s0, s1), max(s0, s1)) if face.sign > 0 else (max(s0, s1), min(s0, s1))
    n, m = max(1, round(abs(s1 - s0) / step)), max(1, round((h1 - h0) / 1.22))
    look = {**SKIN, **look}
    for i in range(n):
        for j in range(m):
            s = [left + (right - left) * k / n for k in (i, i + 1)]
            h = [h0 + (h1 - h0) * k / m for k in (j, j + 1)]
            corner = [(s[0], h[0]), (s[1], h[0]), (s[1], h[1]), (s[0], h[1])]
            if skip and all(skip(*c) for c in corner):
                continue
            out = np.zeros(4)
            if rng.random() < loose:
                out[list(((0, 1), (0, 1), (1, 2), (0, 3), (2, 3))[int(rng.integers(5))])] = rng.uniform(0.08, 0.17)
            P = [np.array(face.at(a, y(k), o)) for (a, k), o in zip(corner, out)]
            q = np.cross(P[1] - P[0], P[3] - P[0])
            c, r = int(rng.integers(0, 90)) * 1.25, int(rng.integers(0, 40)) * 2.6  # one sheet of the pattern for each panel
            b.add(P, np.tile(q / np.linalg.norm(q), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(c, r), (c + 1.25, r), (c + 1.25, r + 2.6), (c, r + 2.6)], **look)
            for k in range(4):
                e = (k + 1) % 4
                rim = [np.array(face.at(a, y(t), 0.0)) for a, t in (corner[k], corner[e])]
                if out[k] and out[e]:
                    b.flat([*rim, P[e], P[k]], [(0, 1, 2, 3)], color=look["color"], mat=PAINT, ao=0.7)
                elif out[k] or out[e]:
                    b.flat([*rim, P[e] if out[e] else P[k]], [(0, 1, 2)], color=look["color"], mat=PAINT, ao=0.7)


def sheet(b, face, outline, y, out, part):
    """Glass cut to any outline, given as (along the front, height); its panes keep to the grid of the floors."""
    import mapbox_earcut as earcut

    p = np.asarray(shapely.geometry.polygon.orient(shapely.Polygon(outline)).exterior.coords)[:-1]
    t = earcut.triangulate_float64(p, np.array([len(p)], np.uint32)).reshape(-1, 3)
    a, c, d = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    turned_ = (c[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (c[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0]) < 0
    t = np.where(turned_[:, None], t[:, ::-1], t)
    r = np.asarray(face.right)
    b.add([face.at(s, y(h), out) for s, h in p], np.tile(np.cross(r, (0, 1, 0)), (len(p), 1)), t, uv=[(s + 9.76, h + L2) for s, h in p], part=part, color=(92, 104, 106), mat=PAINT)


def shelf(b, F, u0, v0, u1, v1, y, down=False, **look):
    """A level surface seen from above, or a ceiling seen from below."""
    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    b.flat([F.at(*p, y) for p in (q[::-1] if down else q)], [(0, 1, 2, 3)], **look)


def build(S):
    F = S.frame(2270.22, -233.22, -6.67)
    g = 28.25
    b, f = S.on(g)
    y = lambda k: g + k
    rng = np.random.default_rng(814)
    glass = dict(recess=0.05, bar=0.035, frame=(92, 104, 106), glass=(26, 80, 86), mirror=0.38, blinds=0.3)
    # One room is two panes wide; the stair keeps its light on into the evening.
    band_s = b.glazing(bay=2.44, storey=3.49, w=2.44, h=3.49, mull=(1.22, 1.163), use=CIVIC, seed=0.14, **glass)
    band_e = b.glazing(bay=3.05, storey=3.49, w=3.05, h=3.49, mull=(1.525, 1.163), use=CIVIC, seed=0.18, **glass)
    clear = glass | dict(mirror=0.16, glass=(34, 70, 72), blinds=0.0)
    stair = b.glazing(bay=4.88, storey=L2, w=4.88, h=L2, mull=(1.22, 1.22), use=SHOP, level=0.014, cool=0.25, seed=0.81, **clear)
    low = b.glazing(bay=2.44, storey=3.6, w=2.44, h=3.6, mull=(1.22, 1.2), use=CIVIC, level=0.014, cool=0.35, seed=0.44, **clear)
    front_ = Face(F, "s", 0.0)
    main = Face(F, "s", BACK)
    east, north, west = Face(F, "e", EAST), Face(F, "n", NORTH), Face(F, "w", 0.0)
    ridge = lambda u: float(np.interp(u, *np.array(RIDGE).T))

    # Stair housing: two bands of panels that step down across the front, glass between and below them.
    deep = 0.55
    upper = [(6.3, TOP), *RIDGE[1:], (65.34, HEAD1), (47.3, HEAD1), (39.6, HEAD2), (30.3, HEAD2), (21.1, HEAD3), (6.3, HEAD3)]
    lower = [(6.3, L3), (20.7, L3), (30.5, L2), (38.7, L2), (48.7, -0.2), (44.7, -0.2), (38.5, HEAD1), (29.7, HEAD1), (20.5, HEAD2), (6.3, HEAD2)]
    for p in (upper, lower):
        plate(b, shapely.Polygon(p), front_.at(0.0, y(0.0), -deep), front_.right, depth=deep, side=SKIN["color"], **SKIN)
    between = [(6.3, L3), (20.7, L3), (30.5, L2), (38.7, L2), (48.3, 0.0), (65.34, 0.0), (65.34, HEAD1), (47.3, HEAD1), (39.6, HEAD2), (30.3, HEAD2), (21.1, HEAD3), (6.3, HEAD3)]
    sheet(b, front_, between, y, -0.3, stair)
    glow_ = {"color": (255, 214, 150), "mat": LAMP, "light": 0.02, "prog": WITH_LAMPS}
    for a, c in (((21.1, HEAD3), (30.3, HEAD2)), ((39.6, HEAD2), (47.3, HEAD1)), ((11.0, HEAD3), (21.1, HEAD3)), ((30.3, HEAD2), (39.6, HEAD2))):
        plate(b, shapely.LineString([(a[0], a[1] - 0.09), (c[0], c[1] - 0.09)]).buffer(0.035, cap_style="flat"), front_.at(0.0, y(0.0), -0.28), front_.right, depth=0.0, **glow_)
    clad(b, front_, 0.0, 6.3, HEAD2, TOP, y, rng, loose=0.45)
    sheet(b, front_, [(7.4, L2), (30.5, L2), (23.3, HEAD2 + 0.05), (7.4, HEAD2 + 0.05)], y, -1.4, stair)
    clad(b, front_, WEST, 8.84, 0.0, L2, y, rng, loose=0.3, **CLAY_SKIN)
    front_.wall(b, WEST, 8.84, y(-1.7), y(0.0), **CLAY_SKIN)
    clad(b, front_, 8.84, 27.5, HEAD1, L2, y, rng, **CLAY_SKIN)
    Face(F, "s", 0.06).wall(b, 27.4, 30.6, y(HEAD1), y(L2), **CLAY_SKIN)  # runs on behind the slanting band
    shelf(b, F, 8.84, 0.0, 65.34, 0.85, y(0.0), color=(178, 174, 166), mat=CONCRETE)
    Face(F, "e", 8.84).wall(b, 0.0, 0.85, y(0.0), y(HEAD1), **CLAY_SKIN)
    shelf(b, F, 8.84, 0.0, 30.6, 1.4, y(L2), **CLAY_SKIN)
    shelf(b, F, 8.84, 0.0, 31.5, 1.0, y(HEAD1), down=True, color=(120, 104, 94), mat=PAINT)
    sheet(b, front_, [(8.84, 0.0), (47.1, 0.0), (38.8, HEAD1 + 0.05), (8.84, HEAD1 + 0.05)], y, -0.8, low)
    for face, s0, s1 in ((front_, 8.84, 65.34), (Face(F, "e", 65.34), 0.0, BACK), (Face(F, "e", 65.7), BACK, 18.3)):
        face.wall(b, s0, s1, y(-1.7), y(0.0), color=(150, 148, 142), mat=CONCRETE)
    for (u0, h0), (u1, h1) in zip(RIDGE, RIDGE[1:]):  # its roof
        b.flat([F.at(u0, 0.0, y(h0)), F.at(u1, 0.0, y(h1)), F.at(u1, BACK, y(h1)), F.at(u0, BACK, y(h0))], [(0, 1, 2, 3)], **SKIN)
    lobby = Face(F, "e", 65.34)
    lobby.wall(b, 0.3, BACK, y(0.0), y(HEAD1), part=low, rows=1, color=(92, 104, 106), mat=PAINT)
    clad(b, lobby, 0.0, BACK, HEAD1, 4.95, y, rng)

    # South front of the main block: closed second floor, glass above it, terrace cut out of the corner.
    clad(b, main, 39.0, EAST, L2, L3, y, rng, loose=0.4, skip=lambda u, h: h <= ridge(u) + 0.05)
    clad(b, main, 65.34, EAST, HEAD1, L2, y, rng)
    main.wall(b, 21.7, 51.07, y(L3), y(HEAD3), part=band_s, rows=1, color=(92, 104, 106), mat=PAINT)
    clad(b, main, 21.7, 27.7, HEAD3, TOP, y, rng)
    terrace(b, f, F, y, rng, band_e)

    # East front.
    clad(b, east, BACK, NORTH, HEAD2, L3, y, rng, step=1.525, loose=0.12)
    clad(b, east, 32.15, NORTH, HEAD3, TOP, y, rng, step=1.525)
    clad(b, east, 39.8, NORTH, L3, HEAD3, y, rng, step=1.7)
    east.wall(b, 15.27, 39.8, y(L3), y(HEAD3), part=band_e, rows=1, cols=8, color=(92, 104, 106), mat=PAINT)
    clad(b, east, BACK, 4.6, L2, HEAD2, y, rng, step=1.9)
    east.wall(b, 4.6, 22.95, y(L2), y(HEAD2), part=band_e, rows=1, cols=6, color=(92, 104, 106), mat=PAINT)
    clad(b, east, BACK, 18.3, HEAD1, L2, y, rng, step=1.525, loose=0.3)
    clad(b, east, 18.3, NORTH, 0.0, L2, y, rng, step=1.525, loose=0.28, **CLAY_SKIN)
    east.wall(b, 18.3, NORTH, y(-1.5), y(0.0), **CLAY_SKIN)
    Face(F, "s", 18.3).wall(b, 65.7, EAST, y(-0.5), y(HEAD1), **CLAY_SKIN)
    Face(F, "e", 65.7).wall(b, BACK, 18.3, y(0.0), y(HEAD1), part=low, rows=1, color=(92, 104, 106), mat=PAINT)
    shelf(b, F, 65.3, BACK, EAST, 18.3, y(HEAD1), down=True, color=(196, 192, 184), mat=PAINT)

    # North and west: the same boxes; only their outline is known.
    clad(b, north, 0.0, EAST, HEAD2, L3, y, rng, step=1.525, loose=0.1)
    clad(b, north, 0.0, EAST, HEAD3, TOP, y, rng, step=1.525, loose=0.1)
    clad(b, west, 0.0, NORTH, HEAD2, L3, y, rng, step=1.525, loose=0.1)
    clad(b, west, 0.0, NORTH, HEAD3, TOP, y, rng, step=1.525, loose=0.1)
    for s0, s1, m in ((0.0, 4.6, -1), (62.9, EAST, -1), (4.6, 62.9, 19)):
        if m < 0:
            clad(b, north, s0, s1, L3, HEAD3, y, rng, step=1.525, loose=0.3)
        else:
            north.wall(b, s0, s1, y(L3), y(HEAD3), part=band_e, rows=1, cols=m, color=(92, 104, 106), mat=PAINT)
    clad(b, west, 0.0, 6.1, L3, HEAD3, y, rng, step=1.525, loose=0.3)
    clad(b, west, 35.4, NORTH, L3, HEAD3, y, rng, step=1.525, loose=0.3)
    west.wall(b, 6.1, 35.4, y(L3), y(HEAD3), part=band_e, rows=1, cols=10, color=(92, 104, 106), mat=PAINT)
    clad(b, north, WEST, EAST, 0.0, L2, y, rng, step=1.525, loose=0.25, **CLAY_SKIN)
    clad(b, Face(F, "w", WEST), 0.0, NORTH, 0.0, L2, y, rng, step=1.525, loose=0.25, **CLAY_SKIN)
    for face, s0, s1 in ((north, WEST, EAST), (Face(F, "w", WEST), 0.0, NORTH)):
        face.wall(b, s0, s1, y(-1.7), y(0.0), **CLAY_SKIN)
    # Second floor, drawn in under the third on three sides.
    ring = [(63.9, 22.95), (63.9, 37.6), (4.6, 37.6), (4.6, 3.2), (7.4, 3.2), (7.4, 1.4)]
    front(b, [F(*p) for p in ring], y(L2), y(HEAD2 + 0.05), part=band_e, rows=1, color=(92, 104, 106), mat=PAINT)
    Face(F, "n", 22.95).wall(b, 63.9, EAST, y(L2), y(HEAD2), part=band_e, rows=1, cols=1, color=(92, 104, 106), mat=PAINT)
    for u0, v0, u1, v1 in ((0.0, 0.0, 4.6, NORTH), (4.6, 37.6, EAST, NORTH), (63.9, 22.95, EAST, 37.6), (4.6, 0.0, 23.3, 1.4), (4.6, 1.4, 7.4, 3.2)):
        shelf(b, F, u0, v0, u1, v1, y(HEAD2), down=True, **OAK)
    for u0, v0, u1, v1 in ((WEST, 0.0, 4.6, NORTH), (4.6, 37.6, EAST, NORTH), (63.9, 22.95, EAST, 37.6), (4.6, 0.0, 8.84, 3.2)):
        shelf(b, F, u0, v0, u1, v1, y(L2), color=(196, 192, 184), mat=CONCRETE)
    # Yard for the generator behind the house.
    for face, s0, s1 in ((Face(F, "n", 45.0), 30.8, 52.0), (Face(F, "e", 52.0), NORTH, 45.0), (Face(F, "w", 30.8), NORTH, 45.0)):
        clad(b, face, s0, s1, 0.0, 3.0, y, rng, step=1.525, loose=0.2, **CLAY_SKIN)
        face.wall(b, s0, s1, y(-1.0), y(0.0), **CLAY_SKIN)
    for face, s0, s1 in ((Face(F, "s", 44.9), 30.8, 52.0), (Face(F, "w", 51.9), NORTH, 45.0), (Face(F, "e", 30.9), NORTH, 45.0)):
        face.wall(b, s0, s1, y(2.4), y(3.0), **CLAY_SKIN)
    shelf(b, F, 30.8, NORTH, 52.0, 45.0, y(2.4), color=(150, 156, 158), mat=PAINT)
    for p, q in (((30.85, NORTH), (30.85, 45.0)), ((30.8, 44.95), (52.0, 44.95)), ((51.95, 45.0), (51.95, NORTH))):
        b.beam(F.at(*p, y(3.02)), F.at(*q, y(3.02)), 0.2, 0.06, caps=True, **CLAY_SKIN)

    posts = [(4.0, 0.9, L2, HEAD2), (66.4, 3.8, L3, HEAD3), (66.4, 12.75, L3, HEAD3), (57.0, 3.8, L3, HEAD3), (66.8, 3.8, 0.0, HEAD1), (66.8, 12.75, 0.0, HEAD1), (66.5, 30.7, L2, HEAD2)]
    posts += [(u, 40.6, L2, HEAD2) for u in (3.7, 14.0, 24.4, 34.8, 45.2, 55.8, 66.5)] + [(3.7, v, L2, HEAD2) for v in (11.0, 20.8, 30.6)]
    for u, v, h0, h1 in posts:
        b.lathe([(0.33, h0), (0.33, h1)], center=F.at(u, v, g), sides=14, **WHITE)
    roofs(b, f, F, y, rng)
    entrance(S, b, f, F, y, front_)
    for u in np.arange(1.2, 21.0, 4.2):
        f.lathe([(0.0, -0.03), (0.11, -0.03), (0.11, 0.0)], center=F.at(u, 0.7, y(HEAD2) - 0.01), sides=8, color=(255, 226, 178), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    S.place("mb-health", "Shelby County Health Department", "Three floors of clinics behind tilted metal panels, finished in 2022. The big stair is drawn across the front.", [F(*p) for p in ((0, 0), (EAST, 0), (EAST, NORTH), (0, NORTH))], g, y(CROWN))


def terrace(b, f, F, y, rng, part):
    """Roof terrace in the south-east corner of the third floor, under a wooden ceiling that shines in the evening."""
    shelf(b, F, 51.07, BACK, EAST, 15.27, y(L3 - 1.05), color=(196, 190, 180), mat=CONCRETE, ao=0.7)
    b.flat([F.at(*p, y(HEAD3)) for p in ((51.07, BACK), (51.07, 15.27), (EAST, 15.27), (EAST, BACK))], [(0, 1, 2, 3)], light=0.0011, prog=WITH_LAMPS, **OAK)
    for face, s0, s1 in ((Face(F, "n", BACK), 51.07, EAST), (Face(F, "w", EAST), BACK, 15.27)):  # parapet from inside
        face.wall(b, s0, s1, y(L3 - 1.05), y(L3), ao=0.7, **SKIN)
    clad(b, Face(F, "s", 8.0), 51.07, 57.6, L3 - 1.05, HEAD3, y, rng, step=1.3)
    clad(b, Face(F, "e", 57.6), 8.0, 15.27, L3 - 1.05, HEAD3, y, rng, step=1.45)
    frame = {"color": (92, 104, 106), "mat": PAINT}
    Face(F, "e", 51.07).wall(b, BACK, 8.0, y(L3 - 1.05), y(HEAD3), part=part, rows=1, cols=2, **frame)
    Face(F, "s", 15.27).wall(b, 57.6, EAST, y(L3 - 1.05), y(HEAD3), part=part, rows=1, cols=3, **frame)


def roofs(b, f, F, y, rng):
    """Two levels: the wide roof over the third floor and the walled box for the machines, half of it open to the sky."""
    u0, u1, v1, mid = 27.7, EAST, 32.15, 39.5
    clad(b, Face(F, "s", BACK), u0, u1, HEAD3, CROWN, y, rng, loose=0.42)
    clad(b, Face(F, "e", EAST), BACK, v1, HEAD3, CROWN, y, rng, step=1.525, loose=0.42)
    clad(b, Face(F, "n", v1), u0, u1, TOP - 0.7, CROWN, y, rng, step=1.525, loose=0.3)
    clad(b, Face(F, "w", u0), BACK, v1, TOP - 0.7, CROWN, y, rng, step=1.525, loose=0.3)
    low = [F(*p) for p in ((0.0, 0.0), (21.7, 0.0), (21.7, BACK), (EAST, BACK), (EAST, NORTH), (0.0, NORTH))]
    lid(b, grow(low, -0.05), y(TOP - 0.6), [[F(*p) for p in ((u0, BACK - 1), (u1 + 1, BACK - 1), (u1 + 1, v1), (u0, v1))]], **TPO)
    rim = {"color": (206, 200, 192), "mat": PAINT, "ao": 0.85}
    for face, s0, s1 in ((Face(F, "s", NORTH - 0.25), 0.25, u1), (Face(F, "e", 0.25), 0.0, NORTH - 0.25), (Face(F, "w", u1 - 0.25), v1, NORTH - 0.25), (Face(F, "n", 0.25), 0.25, 21.7)):
        face.wall(b, s0, s1, y(TOP - 0.6), y(TOP), **rim)
    for a in ((0.0, NORTH - 0.25, u1, NORTH), (0.0, 0.0, 0.25, NORTH), (u1 - 0.25, v1, u1, NORTH)):
        shelf(b, F, *a, y(TOP), **SKIN)
    # The box: screens round a yard with a cooling tower, a flat roof beside it.
    shelf(b, F, u0, BACK, mid, v1, y(TOP - 0.6), color=(186, 182, 172), mat=CONCRETE, ao=0.7)
    for face, s0, s1 in ((Face(F, "n", BACK + 0.2), u0, mid), (Face(F, "s", v1 - 0.2), u0, mid), (Face(F, "e", u0 + 0.2), BACK, v1), (Face(F, "w", mid), BACK, v1)):
        face.wall(b, s0, s1, y(TOP - 0.6), y(CROWN), color=(168, 166, 162), mat=CORRUGATED, ao=0.7)
    fans(b, F, 29.4, 6.6, 35.6, 12.6, y(TOP - 0.5), 2, 2, r=1.15, h=2.9)
    f.box(F.at(33.0, 22.0, y(TOP + 0.5)), (4.6, 2.2, 9.0), yaw=F.heading, color=(200, 202, 200), mat=PAINT)
    shelf(b, F, mid, BACK + 0.2, u1 - 0.2, v1 - 0.2, y(CROWN - 0.5), **TPO)
    for face, s0, s1 in ((Face(F, "n", BACK + 0.2), mid, u1 - 0.2), (Face(F, "s", v1 - 0.2), mid, u1 - 0.2), (Face(F, "w", u1 - 0.2), BACK, v1), (Face(F, "e", mid + 0.2), BACK, v1)):
        face.wall(b, s0, s1, y(CROWN - 0.5), y(CROWN), **rim)
    for a in ((u0, BACK, u1, BACK + 0.2), (u0, v1 - 0.2, u1, v1), (u1 - 0.2, BACK, u1, v1), (u0, BACK, u0 + 0.2, v1), (mid, BACK, mid + 0.2, v1)):
        shelf(b, F, *a, y(CROWN), **SKIN)
    for u, v in ((46.7, 28.3), (53.3, 28.1), (64.0, 28.3)):
        b.box(F.at(u, v, y(CROWN - 0.1)), (3.3, 0.8, 2.0), yaw=F.heading, color=(176, 188, 196), mat=PAINT)
    equipment(f, [F(*p) for p in ((44, 6), (64, 6), (64, 25), (44, 25))], y(CROWN - 0.5), seed=22, density=0.3, big=False)
    equipment(f, [F(*p) for p in ((2, 6), (24, 6), (24, 38), (2, 38))], y(TOP - 0.6), seed=23, density=0.25, big=False)


def entrance(S, b, f, F, y, front_):
    """Glass lobby on the corner with its thin roof, two pairs of doors and the name in white letters."""
    roof_ = [(54.7, -1.7), (67.9, -1.7), (67.9, 6.3), (65.7, 6.3), (65.34, 0.1), (54.7, 0.1)]
    b.prism(shapely.Polygon([F(*p) for p in roof_]), y(2.44), y(2.8), bottom=True, **SKIN)
    words, long_ = "SHELBY COUNTY HEALTH DEPARTMENT", 16.5
    k = (long_ - text_length(words, 0.54, "open-sans", 700, 0.0)) / (len(words) - 1)
    b.text(words, front_.at(56.75, y(4.12), 0.1), right=front_.right, cap=0.54, font="open-sans", weight=700, spacing=k, depth=0.07, curve=2, side=(206, 206, 202), color=(246, 246, 242), mat=LAMP, light=0.045, prog=WITH_LAMPS)
    white = {"color": (226, 228, 226), "mat": PAINT}
    lobby = Face(F, "e", 65.34)
    for face, s, out in ((front_, 64.1, -0.24), (lobby, 1.5, 0.05), (Face(F, "e", 65.7), 5.1, 0.05)):
        leaves = shapely.box(-1.0, 0.0, 1.0, 2.36)
        for m in (-0.5, 0.5):
            leaves = leaves.difference(shapely.box(m - 0.36, 0.2, m + 0.36, 2.2))
        plate(b, leaves, face.at(s, y(0.0), out), face.right, depth=0.06, side=white["color"], **white)
    b.text("814", Face(F, "e", 67.92).at(-0.4, y(2.5)), right=lobby.right, cap=0.24, font="open-sans", weight=700, spacing=0.02, depth=0.02, color=(60, 58, 56), mat=PAINT)
    for u, v in ((61.0, -0.9), (64.6, -0.9), (66.8, 1.4), (66.8, 4.6)):
        f.box(F.at(u, v, y(2.42)), (0.5, 0.04, 0.5), yaw=F.heading, color=(255, 238, 206), mat=LAMP, light=1.4, prog=WITH_LAMPS)
    for v in (-0.9, 5.3, 10.9, 16.4, 22.1, 28.6, 35.1, 41.6):  # bollards that glow under their caps
        f.lathe([(0.13, -0.5), (0.13, 0.76)], center=F.at(70.2, v, y(0.0)), sides=10, **WHITE)
        f.lathe([(0.11, 0.76), (0.11, 0.86)], center=F.at(70.2, v, y(0.0)), sides=10, color=(255, 236, 200), mat=LAMP, light=0.6, prog=WITH_LAMPS)
        f.lathe([(0.13, 0.86), (0.13, 0.96), (0.0, 0.97)], center=F.at(70.2, v, y(0.0)), sides=10, **WHITE)
