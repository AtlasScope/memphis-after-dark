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
        top, foot = 1.0, (APEX - 14.3) / rise
        edge, floor = 2.0 * rise, 2.0 * rise + 0.86
        lay = lambda q, **kw: quad(b, q, **kw)
        # ribbed floor, darker under the lip, then the polished cheeks with their bright upper edge
        n = 40
        for k in range(n):
            a0, a1 = foot + (top - foot) * k / n, foot + (top - foot) * (k + 1) / n
            k0, k1 = (0.24 * np.exp(-(APEX - rise * a - 14.0) / 14.0) for a in (a0, a1))  # a lamp at its foot
            lay([at(a0, -2, floor), at(a0, 2, floor), at(a1, 2, floor), at(a1, -2, floor)], color=(138, 142, 144), mat=MIRROR, ao=0.8, uv=washed(0.75, k0, k0, k1, k1))
        for s in (-1, 1):
            q = [at(foot, 2 * s, floor), at(top, 2 * s, floor), at(top, 2 * s, edge), at(foot, 2 * s, edge)]
            lay(q if s < 0 else q[::-1], uv=[(0.8, 1.65)] * 4, color=clean["color"], mat=MIRROR)
            e = [at(foot, 2 * s, edge - 0.10), at(top, 2 * s, edge - 0.10)]
            b.beam(e[0], e[1], 0.34, 0.16, up=(d[0], 1.1, -d[1]), color=TRIM, mat=METAL)
        length = (foot - top) * np.hypot(1, rise)
        for k in range(int(length / 0.762)):
            a = foot - (k + 0.5) * 0.762 / np.hypot(1, rise)
            b.beam(at(a, -1.98, floor - 0.05), at(a, 1.98, floor - 0.05), 0.09, 0.11, up=(d[0], 1.1, -d[1]), color=(176, 180, 181), mat=PAINT)
        # the flat gap between the tips, with the twin lamp that warns aircraft
    b.block([(-1.35, 1.35), (1.35, 1.35), (1.35, -1.35), (-1.35, -1.35)], 94.0, 94.85, color=(120, 126, 132), mat=METAL, roof_color=(120, 124, 126))
    fine.tube([(0, 94.8, 0), (0, 96.6, 0)], 0.05, sides=6, color=(180, 180, 178), mat=PAINT)
    fine.beam((-0.35, 96.55, 0), (0.35, 96.55, 0), 0.05, 0.05, color=(180, 180, 178), mat=PAINT)
    for x in (-0.33, 0.33):
        b.lathe([(0.0, 96.55), (0.13, 96.6), (0.15, 96.8), (0.08, 96.98), (0.0, 97.0)], (x, 0, 0), sides=8, color=(200, 24, 18), mat=LAMP, light=1.2, prog=ALWAYS)


DECK = dict(half=13.1, floor=76.85, reach=20.7, radius=24.5, head=79.3, wide=10.7)


def deck_edge(s, d=0.0):
    r = DECK["radius"]
    return DECK["reach"] - r + np.sqrt(np.maximum((r + d) ** 2 - np.square(s), 0))


def cap(b, fine):
    """Glass above 76 m: white bars every 1.26 m up the slope, level bars every 1.95 m and one broad white bar."""
    pane = dict(bay=SHEET, storey=1.95, w=SHEET - 0.085, h=1.90, recess=0.12, frame=TRIM, glass=PANE, mirror=0.5, blinds=0.0, use=SHOP, shop=True, bar=0.05)
    low, high, bright = (b.glazing(level=k, cool=c, **pane) for k, c in ((0.0009, 0.5), (0.0004, 0.6), (0.016, 0.8)))
    for face in FACES:
        p = Slope(face)
        tip = 0.5 * sum(limits(face, APEX - CUT / 2 * SLOPE))
        a, c = limits(face, CAP)
        t0, t1, t2 = CAP / SIN, LINE / SIN, (APEX - CUT / 2 * SLOPE) / SIN
        whole = Polygon([(a, t0), (c, t0), (tip, t2)])
        hole = Polygon([(-DECK["half"], t0 - 0.1), (DECK["half"], t0 - 0.1), (DECK["wide"], DECK["head"] / SIN), (-DECK["wide"], DECK["head"] / SIN)]) if face in ("south", "west") else Polygon()
        first = tip - round((tip - a) / SHEET + 1) * SHEET  # a bar runs into the tip
        lit = box(-16.4, t0 - 1, -DECK["wide"], 79.6 / SIN) if face == "south" else Polygon()  # the one room beside the deck with its lights on
        for part, y0, y1, only in ((low, t0, t1, None), (high, t1, t2, None), (bright, t0, t1, lit)):
            g = whole.intersection(box(a - 1, y0, c + 1, y1)).difference(hole)
            g = g.difference(lit) if only is None else g.intersection(only)
            start = len(b.uv)
            p.sheet(b, g, color=TRIM, mat=PAINT, part=part)
            for k in range(start, len(b.uv)):  # bars and bays share one count across the pieces
                pos = b.p[k][:, :3] - p.zero
                b.uv[k] = np.stack([pos @ p.right - first, pos @ p.up - (t1 - 3 * 1.95 if y0 < t1 else t1)], 1) + [0, 0]
        # the frame: both edges, the foot and the broad bar
        steel_bar = dict(color=TRIM, mat=PAINT)
        start = len(b.uv)
        for x0, y0, x1, y1, w in ((a + 0.12, t0, tip - 0.02, t2 - 0.1, 0.34), (c - 0.12, t0, tip + 0.02, t2 - 0.1, 0.34)):
            p.bar(b, x0, y0, x1, y1, w, 0.2, **steel_bar)
        wash(b, start, 0.12 if face in ("south", "east") else 0.6, 0.2)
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
                    p.bar(fine, x0, y0, x1, y1, 0.075, 0.17, color=TRIM, mat=PAINT)
        behind(b, p, face)
        if face == "south":  # a single green lamp hangs inside, high on the right
            p.sheet(b, box(5.1, 108.9, 5.8, 109.3), 0.06, color=(140, 255, 96), mat=LAMP, light=0.02, prog=WITH_POWER)


def behind(b, p, face):
    """What shows through the glass by day: two teal-walled floors around the lift head, darker steel above them."""
    for x0, x1, y0, y1, k in ((-5.0, 5.0, 104.3, 107.3, 0.0002), (-4.2, 4.2, 108.2, 109.6, 0.00016), (-1.9, 1.9, 109.9, 111.4, 0.0002)):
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
        for i in range(len(s) - 1):
            j, inner = i + 1, 14.75
            quad(b, [P(s[i], o[i], y), P(s[j], o[j], y), P(s[j], inner, y), P(s[i], inner, y)], color=(176, 178, 176), mat=CONCRETE, uv=[(0, 0), (1, 0), (1, 4), (0, 4)])
        # coloured lamps under the floor: green to the south, blue to the west, brightest at the corner between them
        hue, side = (0.0, 1) if face == "south" else (1.0, -1)
        along = lambda pos: side * (pos[:, 0] * FACES[face][0][0] - pos[:, 2] * FACES[face][0][1])
        start = len(b.uv)
        for i in range(len(s) - 1):
            j = i + 1
            quad(b, [P(s[j], o[j], y - 0.42), P(s[i], o[i], y - 0.42), P(s[i], back, y - 0.42), P(s[j], back, y - 0.42)], color=(104, 106, 106), mat=PAINT, ao=0.5)
            quad(b, [P(s[i], o[i] + 0.12, y - 0.62), P(s[j], o[j] + 0.12, y - 0.62), P(s[j], o[j] + 0.12, y + 0.12), P(s[i], o[i] + 0.12, y + 0.12)], color=TRIM, mat=PAINT)
            quad(b, [P(s[i], o[i] + 0.12, y + 0.12), P(s[j], o[j] + 0.12, y + 0.12), P(s[j], o[j] - 0.1, y + 0.12), P(s[i], o[i] - 0.1, y + 0.12)], color=TRIM, mat=PAINT)
        wash(b, start, hue, lambda pos: 0.27 - 0.008 * along(pos))
        # the underside sweeps back to the steel in a crescent; thin brackets stand proud of it
        low = y - 0.55 - 1.75 * np.clip(1 - np.square(s / DECK["half"]), 0, 1)
        start = len(b.uv)
        for i in range(len(s) - 1):
            j = i + 1
            quad(b, [P(s[j], o[j], y - 0.6), P(s[i], o[i], y - 0.6), P(s[i], out_at(low[i]) + 0.05, low[i]), P(s[j], out_at(low[j]) + 0.05, low[j])], color=(112, 116, 116), mat=PAINT, ao=[0.45, 0.45, 0.75, 0.75])
        r = np.array(FACES[face][0])
        t = np.array([r[0], 0, -r[1]]) * 0.09
        for a in np.linspace(-11.6, 11.6, 21):
            e, z = float(deck_edge(a)) - 0.15, float(np.interp(a, s, low))
            tri = np.array([P(a, e, y - 0.6), P(a, e, y - 1.05), P(a, out_at(z) + 0.1, z - 0.12), P(a, out_at(z), z + 0.3)])
            quad(b, tri + t, color=(206, 208, 208), mat=PAINT, ao=0.8)
            quad(b, (tri - t)[::-1], color=(206, 208, 208), mat=PAINT, ao=0.8)
            quad(b, [tri[1] - t, tri[2] - t, tri[2] + t, tri[1] + t], color=(190, 192, 192), mat=PAINT, ao=0.7)
        wash(b, start, hue, lambda pos: 0.2 - 0.005 * along(pos))
        for a in np.linspace(-8.1, 8.1, 8):  # warm lamps let into the underside, between the brackets
            e, z = float(deck_edge(a)), float(np.interp(a, s, low))
            f = lambda k: ((1 - k) * e + k * (out_at(z) + 0.05), (1 - k) * (y - 0.6) + k * z - 0.03)
            (o0, z0), (o1, z1) = f(0.22), f(0.34)
            quad(b, [P(a + 0.17, o0, z0), P(a - 0.17, o0, z0), P(a - 0.17, o1, z1), P(a + 0.17, o1, z1)], color=(255, 206, 140), mat=LAMP, light=0.06, prog=WITH_POWER)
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
        start = len(fine.uv)
        rail = [P(a, float(deck_edge(a)) - 0.02, y + 0.12) for a in np.linspace(-12.2, 12.2, 33)]
        for p0, p1 in zip(rail, rail[1:]):
            for q in (1.08, 0.9, 0.72, 0.54, 0.36, 0.18):
                fine.beam(np.add(p0, (0, q, 0)), np.add(p1, (0, q, 0)), 0.05 if q > 1 else 0.012, 0.05 if q > 1 else 0.012, color=(196, 200, 202), mat=METAL)
        r = np.array([FACES[face][1][0], 0, -FACES[face][1][1]], float)
        for q in rail[::2]:
            fish = Polygon([(-0.07, 0), (0.07, 0), (0.05, 0.35), (0.17, 0.62), (0.13, 0.95), (0.0, 1.22), (-0.09, 1.0), (-0.10, 0.65), (-0.03, 0.35)])
            sheet(fine, fish, q, r, (0, 1, 0), 0.02, -0.02, color=(150, 156, 158), mat=METAL)
            sheet(fine, fish, q, -r, (0, 1, 0), 0.02, color=(150, 156, 158), mat=METAL)
        wash(fine, start, hue, 0.24)


def signs(b, fine):
    """The oval with the leaping bass and the Ducks Unlimited sign, on the south face only.

    At night the oval is dark against its own light: green diodes at the back of the bronze shine on the steel and along the
    edges of the letters. The sign below it is not lit.
    """
    d = load("signs.json")
    p = Slope("south")
    poly = lambda rings: Polygon(rings[0], rings[1:]).buffer(0)
    join = lambda rows: shapely.unary_union([poly(r) for r in rows])
    face = dict(color=BRONZE, mat=PAINT)
    dark = dict(color=BRONZE_SIDE, mat=PAINT)
    lit = dict(color=BRONZE_SIDE, mat=MIRROR, uv=washed(0.06, 0.62, 0.62, 0.34, 0.34))  # brighter at the back

    def solid(shape, back, front, side=lit):
        p.sheet(b, shape, front, back, side=side, **face)

    u, t, ra, rb, w = d["ring"]
    a = np.linspace(0, 2 * np.pi, 97)[:-1]
    oval = lambda k: np.stack([u + (ra + k) * np.cos(a), t + (rb + k) * np.sin(a)], 1)
    fish = join(d["fish"])
    ring = Polygon(oval(0), [oval(-w)])
    letters = [join(k) for k in d["letters"]]
    solid(ring.difference(fish.buffer(-0.3)), 0.22, 0.72)
    solid(fish, 0.30, 1.05)
    p.sheet(b, shapely.unary_union([join(g) for g in d["grooves"]]), 1.065, color=(52, 42, 36), mat=MIRROR, uv=washed(0.1, 0.3)[0])
    for g in letters:
        solid(g, 0.22, 0.85)
    # The steel within the ring once more, a hand's breadth out, cut along lines of equal distance from what glows.
    source = shapely.unary_union([*letters, fish.buffer(-0.2)]).simplify(0.06)
    inside, last = Polygon(oval(-w / 2)), Polygon()
    level = lambda m: np.interp(m, (0, 0.25, 0.7, 1.6, 3.2), (0.95, 0.62, 0.24, 0.06, 0.03))
    own = lambda q: np.stack([(q[:, 0] + 80) / SHEET * 1.6, (q[:, 1] * SIN - 14.14) / JOINT * 3.3 + 9.9 + 1056], 1)
    for m in (0.0, 0.25, 0.7, 1.6, None):
        whole = inside if m is None else source.buffer(m, quad_segs=2).simplify(0.05).intersection(inside)
        for g in (h for h in getattr(whole.difference(last), "geoms", [whole.difference(last)]) if h.area > 0.002):
            close = lambda pos: 1 - level(shapely.distance(source, shapely.points((pos - p.zero) @ p.right, (pos - p.zero) @ p.up)))
            p.sheet(b, g, 0.07, color=STEEL, mat=MIRROR, uv=own, ao=close)
        last = whole
    solid(join(d["duck"]), 0.2, 0.62, dark)
    lines = [("D", "cinzel", 800, -11.55, -9.05, 39.83, 42.85), ("UCKS", "cinzel", 800, -8.76, 0.38, 39.76, 42.36), ("U", "cinzel", 800, 1.12, 4.22, 39.72, 42.84),
             ("NLIMITED", "cinzel", 800, 4.26, 20.56, 39.78, 42.34), ("WATERFOWLING", "josefin-sans", 700, -19.56, -1.82, 36.66, 38.62),
             ("HERITAGE", "josefin-sans", 700, -0.4, 10.3, 36.66, 38.58), ("CENTER", "josefin-sans", 700, 11.4, 20.0, 36.66, 38.58)]
    for s, font, weight, x0, x1, y0, y1 in lines:
        for g in word(s, font, weight, x0, x1, y0, y1):
            solid(g, 0.16, 0.45, dark)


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


def lamps(fine):
    """Floodlights at the foot of the steel, where the beams on the photograph start."""
    for face, side in (("south", 1), ("west", -1)):
        for x, z in ((-59.0, 15.9), (-45.0, 15.9), (-34.8, 12.0), (-23.6, 12.0), (-13.7, 12.0), (10.7, 12.0), (17.8, 12.0), (28.6, 12.0), (41.8, 12.0), (51.6, 15.5)):
            o = out_at(z) + 0.5
            fine.beam(spot(face, side * x - 0.3, o, z), spot(face, side * x + 0.3, o, z), 0.34, 0.3, color=(44, 46, 48), mat=PAINT)
            fine.beam(spot(face, side * x, o, z - 0.6), spot(face, side * x, o, z), 0.08, 0.08, color=(44, 46, 48), mat=PAINT)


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
    lamps(fine)
    return b, fine
