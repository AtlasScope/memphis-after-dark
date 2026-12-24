"""The Pyramid (Bass Pro Shops at the Pyramid), 1991: steel skin, open ridge channels, glass cap, decks and signs.

Plan and heights come from the 2011, 2014 and 2017 lidar points, which also show the joints: the polished sheets send no
pulse back, their raised battens do. The signs are traced from a photograph set square on the measured south face.
Axes: u to the right of someone looking north at the entrance, v into the building; heights above the plaza (69.3 m NAVD88).
"""
import numpy as np
from shapely.geometry import LineString, Polygon, box

from .kit import *

APEX, SLOPE = 98.236, 1.2801  # height where the four faces would meet, rise of the faces per metre
SIN = SLOPE / np.hypot(1, SLOPE)
COS = 1 / np.hypot(1, SLOPE)
FOOT, FRAME, CAP, LINE = 11.2, 15.4, 76.19, 81.7  # lower edge of the steel, top of the corner frames, glass, white bar
JOINT = 3.65  # twelve feet between battens
CUT = 2 * np.sqrt(2)  # a channel four metres wide takes this off one side of a face
SHEET = 1.263

FACES = {"south": ((1, 0), (0, -1)), "east": ((0, 1), (1, 0)), "north": ((-1, 0), (0, 1)), "west": ((0, -1), (-1, 0))}
OPEN = {"south": (0, 1), "east": (1, 0), "north": (0, 1), "west": (1, 0)}  # left or right edge runs along a channel

STEEL = (198, 199, 205)
TRIM = (236, 237, 238)
BRONZE = (178, 160, 146)
BRONZE_SIDE = (74, 61, 52)
PANE = (30, 50, 72)
TEAL = (38, 128, 140)
GLOW = (20, 62, 26)  # by day the same dark as the edges of the letters, by night it burns green


def out_at(z):
    return (APEX - z) / SLOPE


def spot(face, s, o, z):
    """A point of the building's own space: s to the right along a face, o outwards from the axis, z up."""
    (ru, rv), (ou, ov) = FACES[face]
    return (ru * s + ou * o, z, -(rv * s + ov * o))


def limits(face, z):
    o = out_at(z)
    a, c = OPEN[face]
    return -o + a * CUT, o - c * CUT


class Slope:
    """Drawing board on one face: x to the right, t up the slope, so that t = height / SIN."""

    def __init__(self, face):
        (ru, rv), (ou, ov) = FACES[face]
        self.face = face
        self.right = np.array([ru, 0, -rv], float)
        self.up = np.array([-ou * COS, SIN, ov * COS])
        self.out = np.cross(self.right, self.up)
        self.zero = np.array(spot(face, 0, out_at(0), 0))

    def at(self, x, t, d=0.0):
        return self.zero + self.right * x + self.up * t + self.out * d

    def sheet(self, b, shape, front=0.0, back=None, **kw):
        return sheet(b, shape, self.zero, self.right, self.up, front, back, **kw)

    def bar(self, b, x0, t0, x1, t1, wide, proud, base=0.0, **kw):
        """A straight strip standing on the face."""
        a, c = np.array([x0, t0]), np.array([x1, t1])
        d = (c - a) / np.linalg.norm(c - a)
        n = np.array([-d[1], d[0]]) * wide / 2
        return self.sheet(b, Polygon([a - n, c - n, c + n, a + n]), base + proud, base, **kw)


def steel(b):
    """The skin in rows of sheets. The uv counts sheets of 1.6 by 3.3, the pattern of the mirror material."""
    rows = [(FOOT, 14.14), (14.14, FRAME), (FRAME, 17.79)] + [(17.79 + JOINT * k, 17.79 + JOINT * (k + 1)) for k in range(16)]
    uv = lambda x, z, dirty: ((x + 80) / SHEET * 1.6 + dirty * 1024, (z - 14.14) / JOINT * 3.3 + 9.9)
    # rain carries dust down from the deck and from behind the signs: (left, right, top, bottom, strength at the top)
    dirt = {"south": [(-12.5, 12.5, 75.0, 52.0, 0.85), (-19.0, 13.0, 47.5, 38.0, 0.6), (-19.5, 19.0, 28.7, 13.0, 0.75)], "west": [(-12.5, 12.5, 75.0, 40.0, 0.7)]}
    for face in FACES:
        for z0, z1 in rows:
            (l0, r0), (l1, r1) = limits(face, z0), limits(face, z1)
            if z0 < FRAME:
                l0, l1, r0, r1 = -39.3, -39.3, 39.3, 39.3
            cuts = [(l0, l1, r0, r1, 0.0, 0.0)]
            for a, c, top, bottom, k in dirt.get(face, ()):
                if z0 >= bottom - 1 and z1 <= top + 2 and l1 < a and r1 > c:
                    s = lambda z: k * np.clip((z - bottom) / (top - bottom), 0, 1) ** 0.6
                    m = 3.0
                    cuts = [(l0, l1, a, a, 0, 0), (a, a, a + m, a + m, 0, 1), (a + m, a + m, c - m, c - m, 1, 1), (c - m, c - m, c, c, 1, 0), (c, c, r0, r1, 0, 0)]
                    dust = (s(z0), s(z1))
            for x0, x1, x2, x3, kl, kr in cuts:
                d = kl + kr > 0
                ao = 1.0 - (np.array([kl * dust[0], kr * dust[0], kr * dust[1], kl * dust[1]]) if d else np.zeros(4))
                p = [spot(face, x0, out_at(z0), z0), spot(face, x2, out_at(z0), z0), spot(face, x3, out_at(z1), z1), spot(face, x1, out_at(z1), z1)]
                quad(b, p, uv=[uv(x0, z0, d), uv(x2, z0, d), uv(x3, z1, d), uv(x1, z1, d)], color=STEEL, mat=MIRROR, ao=ao)


def ridges(b, fine):
    """Two of the four ridges are open channels, four metres wide with a ribbed floor; the other two are plain edges."""
    clean = dict(color=(226, 228, 232), mat=MIRROR, uv=(0.8, 1.65))
    for su, sv in ((1, -1), (-1, 1)):
        d, c = np.array([su, sv]) / np.sqrt(2), np.array([-sv, su]) / np.sqrt(2)  # along the ridge outwards, across it
        rise = SLOPE / np.sqrt(2)
        at = lambda along, across, drop: (*(d * along + c * across)[:1], APEX - rise * along - drop, -(d * along + c * across)[1])
        top, foot = 2.35, (APEX - 14.3) / rise
        edge, floor = 2.0 * rise, 2.0 * rise + 0.86
        lay = lambda q, **kw: quad(b, q, **kw)
        # ribbed floor, darker under the lip, then the polished cheeks with their bright upper edge
        n = 40
        for k in range(n):
            a0, a1 = foot + (top - foot) * k / n, foot + (top - foot) * (k + 1) / n
            lay([at(a0, -2, floor), at(a0, 2, floor), at(a1, 2, floor), at(a1, -2, floor)], color=(126, 131, 134), mat=METAL, ao=0.55, uv=[(0, 0), (4, 0), (4, 3), (0, 3)])
        for s in (-1, 1):
            q = [at(foot, 2 * s, floor), at(top, 2 * s, floor), at(top, 2 * s, edge), at(foot, 2 * s, edge)]
            lay(q if s > 0 else q[::-1], uv=[(0.8, 1.65)] * 4, color=clean["color"], mat=MIRROR)
            e = [at(foot, 2 * s, edge - 0.10), at(top, 2 * s, edge - 0.10)]
            b.beam(e[0], e[1], 0.34, 0.16, up=(d[0], 1.1, -d[1]), color=TRIM, mat=METAL)
        q = [at(top, -2, floor + 0.1), at(top, 2, floor + 0.1), at(top, 2, edge - 0.6), at(top, -2, edge - 0.6)]
        lay(q, color=(120, 124, 128), mat=METAL)
        length = (foot - top) * np.hypot(1, rise)
        for k in range(int(length / 0.762)):
            a = foot - (k + 0.5) * 0.762 / np.hypot(1, rise)
            b.beam(at(a, -1.98, floor - 0.05), at(a, 1.98, floor - 0.05), 0.09, 0.11, up=(d[0], 1.1, -d[1]), color=(168, 172, 174), mat=METAL)
        # the flat gap between the tips, with the twin lamp that warns aircraft
    b.block([(-1.7, 1.7), (1.7, 1.7), (1.7, -1.7), (-1.7, -1.7)], 94.2, 95.35, color=(120, 126, 132), mat=METAL, roof_color=(120, 124, 126))
    fine.tube([(0, 95.3, 0), (0, 96.6, 0)], 0.05, sides=6, color=(180, 180, 178), mat=PAINT)
    fine.beam((-0.35, 96.55, 0), (0.35, 96.55, 0), 0.05, 0.05, color=(180, 180, 178), mat=PAINT)
    for x in (-0.33, 0.33):
        b.lathe([(0.0, 96.55), (0.13, 96.6), (0.15, 96.8), (0.08, 96.98), (0.0, 97.0)], (x, 0, 0), sides=8, color=(200, 24, 18), mat=LAMP, light=1.2, prog=ALWAYS)


DECK = dict(half=13.1, floor=76.85, reach=20.7, radius=24.5, head=79.3, wide=10.7)


def deck_edge(s, d=0.0):
    r = DECK["radius"]
    return DECK["reach"] - r + np.sqrt(np.maximum((r + d) ** 2 - np.square(s), 0))


def cap(b, fine):
    """Glass above 76 m: white bars every 1.26 m up the slope, level bars every 1.95 m and one broad white bar."""
    low = b.glazing(bay=SHEET, storey=1.95, w=SHEET - 0.13, h=1.85, recess=0.12, frame=TRIM, glass=PANE, mirror=0.62, blinds=0.0, level=0.016, cool=0.0, use=SHOP, shop=True, bar=0.05)
    high = b.glazing(bay=SHEET, storey=1.95, w=SHEET - 0.13, h=1.85, recess=0.12, frame=TRIM, glass=PANE, mirror=0.62, blinds=0.0, level=0.0014, cool=0.35, use=SHOP, shop=True, bar=0.05)
    for face in FACES:
        p = Slope(face)
        tip = 0.5 * sum(limits(face, APEX - CUT / 2 * SLOPE))
        a, c = limits(face, CAP)
        t0, t1, t2 = CAP / SIN, LINE / SIN, (APEX - CUT / 2 * SLOPE) / SIN
        whole = Polygon([(a, t0), (c, t0), (tip, t2)])
        hole = Polygon([(-DECK["half"], t0 - 0.1), (DECK["half"], t0 - 0.1), (DECK["wide"], DECK["head"] / SIN), (-DECK["wide"], DECK["head"] / SIN)]) if face in ("south", "west") else Polygon()
        first = tip - round((tip - a) / SHEET + 1) * SHEET  # a bar runs into the tip
        for part, y0, y1 in ((low, t0, t1), (high, t1, t2)):
            g = whole.intersection(box(a - 1, y0, c + 1, y1)).difference(hole)
            start = len(b.uv)
            p.sheet(b, g, color=TRIM, mat=PAINT, part=part)
            for k in range(start, len(b.uv)):  # bars and bays share one count across the pieces
                pos = b.p[k][:, :3] - p.zero
                b.uv[k] = np.stack([pos @ p.right - first, pos @ p.up - (t1 - 3 * 1.95 if y0 < t1 else t1)], 1) + [0, 0]
        # the frame: both edges, the foot and the broad bar
        steel_bar = dict(color=TRIM, mat=PAINT)
        for x0, y0, x1, y1, w in ((a + 0.12, t0, tip - 0.02, t2 - 0.1, 0.34), (c - 0.12, t0, tip + 0.02, t2 - 0.1, 0.34)):
            p.bar(b, x0, y0, x1, y1, w, 0.2, **steel_bar)
        l, r = limits(face, LINE)
        p.bar(b, l + 0.2, t1, r - 0.2, t1, 0.36, 0.24, **steel_bar)
        for x0, x1 in ((a, c),) if hole.is_empty else ((a, -DECK["half"]), (DECK["half"], c)):
            p.bar(b, x0, t0 + 0.08, x1, t0 + 0.08, 0.26, 0.2, **steel_bar)
        # glazing bars that stand proud, for whoever flies up to them
        for k in range(1, 40):
            x = first + k * SHEET
            line = LineString([(x, t0), (x, t2)]).intersection(whole).difference(hole)
            for g in getattr(line, "geoms", [line]):
                if g.length > 0.4:
                    (x0, y0), (x1, y1) = g.coords[0], g.coords[-1]
                    p.bar(fine, x0, y0, x1, y1, 0.10, 0.17, color=TRIM, mat=PAINT)
        behind(b, p, face)


def behind(b, p, face):
    """What shows through the glass by day: two teal-walled floors around the lift head, darker steel above them."""
    for x0, x1, y0, y1, k in ((-5.0, 5.0, 104.3, 107.3, 0.0035), (-4.2, 4.2, 108.2, 109.6, 0.0028), (-1.9, 1.9, 109.9, 111.4, 0.0035)):
        shape = Polygon([(x0, y0), (x1, y0), (x1 - 0.7, y1), (x0 + 0.7, y1)])
        p.sheet(b, shape, 0.03, color=TEAL if face != "east" else (30, 92, 108), mat=PAINT, light=k, prog=WITH_POWER)


def decks(b, fine):
    """The two bowed observation decks, on the south and west faces only."""
    s = np.linspace(-DECK["half"], DECK["half"], 25)
    y = DECK["floor"]
    wall = b.glazing(bay=1.26, storey=2.45, w=1.12, h=2.2, recess=0.1, mull=(0, 1.1), frame=TRIM, glass=(34, 48, 56), mirror=0.25, blinds=0.0, level=0.024, cool=0.0, use=SHOP, shop=True)
    for face in ("south", "west"):
        P = lambda a, o, z: spot(face, a, o, z)
        back = np.minimum(out_at(y), 40)
        o = np.maximum(deck_edge(s), back - 0.05)
        o[0] = o[-1] = back
        for k in range(len(s) - 1):
            i, j = k, k + 1
            inner = 14.75
            quad(b, [P(s[i], o[i], y), P(s[j], o[j], y), P(s[j], inner, y), P(s[i], inner, y)], color=(176, 178, 176), mat=CONCRETE, uv=[(0, 0), (1, 0), (1, 4), (0, 4)])
            quad(b, [P(s[j], o[j], y - 0.42), P(s[i], o[i], y - 0.42), P(s[i], back, y - 0.42), P(s[j], back, y - 0.42)], color=(104, 106, 106), mat=PAINT, ao=0.5)
            quad(b, [P(s[i], o[i] + 0.12, y - 0.62), P(s[j], o[j] + 0.12, y - 0.62), P(s[j], o[j] + 0.12, y + 0.12), P(s[i], o[i] + 0.12, y + 0.12)], color=TRIM, mat=PAINT)
            quad(b, [P(s[i], o[i] + 0.12, y + 0.12), P(s[j], o[j] + 0.12, y + 0.12), P(s[j], o[j] - 0.1, y + 0.12), P(s[i], o[i] - 0.1, y + 0.12)], color=TRIM, mat=PAINT)
        # brackets: plates hung between the bow and the steel below it
        for a in np.linspace(-11.2, 11.2, 20):
            e = float(deck_edge(a)) - 0.1
            low = 1.15 + 1.5 * (e - back) / 4.0
            r = np.array(FACES[face][0])
            t = np.array([r[0], 0, -r[1]]) * 0.07
            tri = np.array([P(a, e, y - 0.42), P(a, e, y - 0.75), P(a, out_at(y - 0.42 - low), y - 0.42 - low), P(a, out_at(y - 0.42), y - 0.42)])
            quad(b, tri + t, color=(196, 198, 198), mat=PAINT, ao=0.7)
            quad(b, (tri - t)[::-1], color=(150, 152, 152), mat=PAINT, ao=0.6)
        # glazed front and cheeks of the room behind, under a broad white beam
        h, w = DECK["head"], DECK["wide"]
        c = lambda a, o: (P(a, o, 0)[0], P(a, o, 0)[2])
        b.wall(c(-w, 14.8), c(w, 14.8), y, h, part=wall, cols=17, rows=1, color=TRIM, mat=PAINT)
        for k in (-1, 1):
            q = [P(k * DECK["half"], out_at(y), y), P(k * w, 14.8, h), P(k * w, 14.8, y)]
            quad(b, q if k > 0 else q[::-1], color=PANE, mat=GLASS)
            b.beam(P(k * DECK["half"], out_at(y) + 0.1, y), P(k * w, out_at(h) + 0.1, h), 0.3, 0.3, color=TRIM, mat=PAINT)
        b.beam(P(-w - 0.3, out_at(h) + 0.12, h), P(w + 0.3, out_at(h) + 0.12, h), 0.42, 0.42, color=TRIM, mat=PAINT)
        # railing with cables, posts cut like leaping fish
        rail = [P(a, float(deck_edge(a)) - 0.02, y + 0.12) for a in np.linspace(-12.2, 12.2, 33)]
        for p0, p1 in zip(rail, rail[1:]):
            for q in (1.08, 0.9, 0.72, 0.54, 0.36, 0.18):
                fine.beam(np.add(p0, (0, q, 0)), np.add(p1, (0, q, 0)), 0.05 if q > 1 else 0.012, 0.05 if q > 1 else 0.012, color=(196, 200, 202), mat=METAL)
        r = np.array([FACES[face][1][0], 0, -FACES[face][1][1]], float)
        for q in rail[::2]:
            fish = Polygon([(-0.07, 0), (0.07, 0), (0.05, 0.35), (0.17, 0.62), (0.13, 0.95), (0.0, 1.22), (-0.09, 1.0), (-0.10, 0.65), (-0.03, 0.35)])
            sheet(fine, fish, q, r, (0, 1, 0), 0.02, -0.02, color=(150, 156, 158), mat=METAL)
            sheet(fine, fish, q, -r, (0, 1, 0), 0.02, color=(150, 156, 158), mat=METAL)


def signs(b, fine):
    """The oval with the leaping bass and the Ducks Unlimited sign, on the south face only. At night a green rim lights the steel behind."""
    d = load("signs.json")
    p = Slope("south")
    poly = lambda rings: Polygon(rings[0], rings[1:]).buffer(0)
    join = lambda rows: shapely.unary_union([poly(r) for r in rows])
    face = dict(color=BRONZE, mat=PAINT, side=BRONZE_SIDE)
    glow = dict(color=GLOW, mat=PAINT, prog=WITH_LAMPS)

    def solid(shape, back, front, halo=0.16, light=0.10):
        p.sheet(b, shape, front, back, **face)
        if halo:
            p.sheet(b, shape.buffer(halo, quad_segs=1).difference(shape.buffer(-0.05)).simplify(0.03), back + 0.02, light=light, **glow)

    u, t, ra, rb, w = d["ring"]
    a = np.linspace(0, 2 * np.pi, 97)[:-1]
    oval = lambda k: np.stack([u + (ra + k) * np.cos(a), t + (rb + k) * np.sin(a)], 1)
    fish = join(d["fish"])
    ring = Polygon(oval(0), [oval(-w)])
    solid(ring.difference(fish.buffer(-0.3)), 0.22, 0.72, 0.18, 0.12)
    solid(fish, 0.30, 1.05, 0.16, 0.10)
    p.sheet(b, shapely.unary_union([join(g) for g in d["grooves"]]), 1.065, color=(52, 42, 36), mat=PAINT)
    for k in d["letters"]:
        solid(join(k), 0.22, 0.85, 0.14, 0.14)
    solid(join(d["duck"]), 0.2, 0.62, 0.14, 0.10)
    lines = [("D", "cinzel", 800, -11.55, -9.05, 39.83, 42.85), ("UCKS", "cinzel", 800, -8.76, 0.38, 39.76, 42.36), ("U", "cinzel", 800, 1.12, 4.22, 39.72, 42.84),
             ("NLIMITED", "cinzel", 800, 4.26, 20.56, 39.78, 42.34), ("WATERFOWLING", "josefin-sans", 700, -19.56, -1.82, 36.66, 38.62),
             ("HERITAGE", "josefin-sans", 700, -0.4, 10.3, 36.66, 38.58), ("CENTER", "josefin-sans", 700, 11.4, 20.0, 36.66, 38.58)]
    for s, font, weight, x0, x1, y0, y1 in lines:
        for g in word(s, font, weight, x0, x1, y0, y1):
            solid(g, 0.16, 0.45, 0.09, 0.10)


def battens(fine):
    """The raised joints themselves, seen from close by."""
    for face in FACES:
        p = Slope(face)
        for k in range(17):
            z = 14.14 + JOINT * k
            l, r = limits(face, z)
            if z < FRAME:
                l, r = -39.3, 39.3
            p.sheet(fine, box(l, z / SIN - 0.075, r, z / SIN + 0.075), 0.05, 0.0, color=(212, 214, 216), mat=METAL)


def build():
    """The steel part as a main and a fine builder in the building's own axes."""
    b, fine = MeshBuilder("pyramid"), MeshBuilder("pyramid-fine")
    b.ground = fine.ground = 0.0
    steel(b)
    ridges(b, fine)
    cap(b, fine)
    decks(b, fine)
    signs(b, fine)
    battens(fine)
    return b, fine
