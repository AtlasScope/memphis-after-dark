"""Exchange Building, 1910: brown brick over a base of cream terra cotta, a white balcony near the top and two copper mansards.

Storeys, balcony, cornice and the light court from photographs of 2023 and 2026 and rectified aerial imagery of the east side,
plan and roof from lidar.
"""
import numpy as np
import shapely

from arch import arch_shape, cut_wall, equipment
from mesh_format import BRICK, CONCRETE, FLATS, GLASS, METAL, OFFICE, PAINT, STONE

from .parts import Site, deck, tip, urn

BROWN, SPANDREL, TERRA, BASE, WHITE = (146, 123, 109), (131, 111, 98), (232, 226, 210), (224, 216, 198), (236, 238, 236)
COPPER, DARK, STUCCO, ROOF = (128, 184, 164), (52, 92, 84), (232, 230, 222), (222, 219, 214)
# The two strips of worn copper on the river side, from north to south, as in the drone photograph of February 2026.
WORN = (
    [(121, 168, 145), (144, 162, 147), (136, 143, 135), (135, 150, 136), (108, 108, 104), (115, 116, 107), (118, 114, 114), (98, 98, 95),
     (110, 114, 109), (128, 146, 127), (113, 150, 125), (66, 149, 121), (63, 138, 120), (86, 171, 152), (91, 165, 146), (116, 190, 166)],
    [(121, 162, 144), (153, 183, 165), (170, 197, 172), (168, 198, 172), (167, 178, 163), (185, 194, 170), (159, 161, 157), (148, 154, 149),
     (134, 144, 141), (125, 136, 131), (140, 162, 149), (137, 195, 174), (123, 191, 168), (140, 202, 181), (131, 180, 160), (137, 194, 174)],
)
S, ROW0 = 3.45, 62.75
ROW = lambda k: ROW0 - k * S     # middle of the k-th row of windows from the top
LINE = lambda k: ROW(k) + S / 2  # floor line above it
U0, V0, U1, V1 = -12.0, -23.2, 11.4, 22.6
COURT = (-8.4, 7.1)              # light court in the west side
H = 1.95                         # height of a sash window
# Windows as (middle, width, lights, terra cotta below).
LONG = [(3.95, 2.65, 3, 0), (8.38, 2.65, 3, 0), (12.8, 2.65, 3, 0), (17.6, 3.3, 3, 1), (22.9, 4.7, 4, 1), (28.2, 3.3, 3, 1), (33.0, 2.65, 3, 0), (37.42, 2.65, 3, 0), (41.85, 2.65, 3, 0)]
SHORT = [(3.05, 2.35, 2, 0), (7.2, 2.6, 3, 0), (11.7, 2.6, 3, 0), (16.2, 2.6, 3, 0), (20.35, 2.35, 2, 0)]


def windows(b):
    kw = dict(frame=WHITE, glass=(28, 29, 32), blinds=0.6, use=FLATS, bar=0.055, recess=0.14)
    g = {w: b.glazing(bay=w + 0.3, storey=S, w=w, h=H, mull=(w / n if n % 2 == 0 else 0, H / 2), seed=0.21 + 0.02 * i, **kw) for i, (w, n) in enumerate(((2.65, 3), (3.3, 3), (4.7, 4), (2.35, 2), (2.6, 3)))}
    g["one"] = b.glazing(bay=2.0, storey=S, w=1.25, h=1.9, mull=(0, 0.95), seed=0.31, **kw)
    g["slim"] = b.glazing(bay=0.84, storey=1.9, w=0.8, h=1.86, mull=(0, 0.93), seed=0.39, **{**kw, "frame": (96, 88, 82), "recess": 0.2})
    g["court"] = b.glazing(bay=2.21, storey=S, w=1.15, h=1.9, mull=(0, 0.95), seed=0.33, **kw)
    brown = dict(frame=(58, 42, 36), glass=(30, 30, 32), bar=0.05, recess=0.05)
    g["hall"] = b.glazing(bay=2.4, storey=6.2, w=2.36, h=6.15, mull=(0.79, 1.55), blinds=0.1, seed=0.35, level=0.006, use=FLATS, **brown)
    g["shop"] = b.glazing(bay=3.0, storey=4.3, w=2.95, h=4.2, mull=(0, 2.9), blinds=0.8, seed=0.37, shop=True, level=0.008, **brown)
    return g


# 1 where a dressed front goes round the corner, 0 where it ends beside the plain west side.
ENDS = {"E": (1, 1), "N": (1, 0), "S": (0, 1)}


def street(b, fine, w, g, cols, k0, k1, z0, z1, ends):
    """Brick piers with windows between them; white dots and a cartouche on every spandrel."""
    brick = dict(color=BROWN, mat=BRICK)
    a = np.array([c - q / 2 for c, q, _, _ in cols])
    e = np.array([c + q / 2 for c, q, _, _ in cols])
    w.wall(b, 0, w.length, z0, z1, d=-0.02, **brick)
    left, right = np.r_[0, e + 0.12], np.r_[a - 0.12, w.length]
    w.boxes(b, [(p, q, z0, z1, 0, 0.3) for p, q in zip(left[1:-1], right[1:-1])], skip="TB", **brick)
    w.boxes(b, [(-0.3 * ends[0], right[0], z0, z1, 0, 0.3), (left[-1], w.length + 0.3 * ends[1], z0, z1, 0, 0.3)], skip="TB", **brick)
    rows = k1 - k0 + 1
    for c, q, n, terra in cols:
        s0, s1 = c - q / 2 - 0.12, c + q / 2 + 0.12
        w.wall(b, s0, s1, LINE(k1) - S, LINE(k0), part=g[q], cols=1, rows=rows, color=SPANDREL, mat=BRICK)
        face = dict(color=TERRA, mat=CONCRETE) if terra else dict(color=SPANDREL, mat=BRICK)
        low = [(ROW(k) + H / 2 + 0.02, ROW(k - 1) - H / 2 - 0.14) for k in range(k0 + 1, k1 + 1)] + [(LINE(k0) - 0.73, LINE(k0)), (LINE(k1) - S, ROW(k1) - H / 2 - 0.14)]
        w.boxes(b, [(s0, s1, p, r, 0, 0.09) for p, r in low], skip="LR", **face)
        w.boxes(b, [(s0, s1, ROW(k) - H / 2 - 0.14, ROW(k) - H / 2 + 0.01, 0, 0.17) for k in range(k0, k1 + 1)], skip="LR", color=WHITE, mat=PAINT)
        if n == 3:
            m = q * 0.19
            w.boxes(fine, [(c + i * m - 0.07, c + i * m + 0.07, ROW(k) - H / 2, ROW(k) + H / 2 + 0.02, 0, 0.07) for i in (-1, 1) for k in range(k0, k1 + 1)], skip="TB", color=WHITE, mat=PAINT)
        mid = [ROW(k) - S / 2 for k in range(k0, k1)]
        if terra:
            shield = shapely.box(-0.55, -0.34, 0.55, 0.34).difference(shapely.box(-0.44, -0.24, 0.44, 0.24))
            frame = shapely.box(-q / 2 + 0.05, -0.62, q / 2 - 0.05, 0.62).difference(shapely.box(-q / 2 + 0.2, -0.47, q / 2 - 0.2, 0.47))
            gem = shapely.Polygon([(-0.3, 0), (0, -0.2), (0.3, 0), (0, 0.2)])
            at = [(c, z) for z in mid]
            for shape, d in ((frame, 0.14), (shield, 0.15), (gem, 0.17)):
                w.plate(fine, shape, 0.09, d, at=at, color=(238, 232, 218), mat=CONCRETE)
        else:
            dots = [(c + i * (q / 2 - 0.05), z + j * 0.52) for z in mid for i in (-1, 1) for j in (-1, 1)]
            w.plate(fine, shapely.box(-0.09, -0.09, 0.09, 0.09), 0.09, 0.12, at=dots, color=TERRA, mat=CONCRETE)
            if n == 3:
                tile = shapely.box(-0.32, -0.32, 0.32, 0.32).difference(shapely.Point(0, 0).buffer(0.2, quad_segs=2))
                w.plate(fine, tile, 0.09, 0.15, at=[(c, z) for z in mid], color=TERRA, mat=CONCRETE)
    return left, right


def balcony(b, fine, w, heads, seed, ends):
    """White balcony on scrolled brackets; part of its balustrade has gone and shows the wood behind."""
    white = dict(color=TERRA, mat=CONCRETE)
    over = lambda q: (-q * ends[0], w.length + q * ends[1])
    scroll = [(0.0, 0.0), (0.22, 0.05), (0.3, 0.5), (0.24, 0.8), (0.5, 1.25), (0.74, 1.4), (0.74, 1.62), (0.0, 1.62)]
    heads = np.asarray(heads)
    w.moulds(b, heads - 0.26, heads + 0.26, 51.95, scroll, **white)
    for c in heads:
        tip(b, w, c, 51.95, 0.2, 0.0, 0.26, -0.5, lean=0.3, **white)
    rng = np.random.default_rng(seed)
    w.boxes(b, [(*over(0.9), 55.05, 55.2, 0.72, 0.92)], skip="", color=(214, 200, 172), mat=PAINT)
    s0, s1 = over(0.8)
    n = int((s1 - s0) / 0.34)
    s = s0 + (np.arange(n) + 0.5) * (s1 - s0) / n
    here = rng.random(n) > 0.3
    w.boxes(fine, [(x - 0.08, x + 0.08, 54.3, 55.06, 0.76, 0.9) for x in s[here]], skip="TB", color=(236, 230, 214), mat=CONCRETE)
    w.boxes(fine, [(x - 0.03, x + 0.03, 54.3, 55.06, 0.8, 0.86) for x in s[~here]], skip="TB", color=(196, 160, 108), mat=PAINT)
    w.boxes(b, [(c - 0.24, c + 0.24, 54.3, 55.3, 0.62, 0.96) for c in heads], **white)


def running(b, s):
    """What runs round the tower: the cornice of the base, the moulding of the ornamented storey, the balcony, the moulding over
    the storey behind it and the copper cornice, black underneath. That one turns both western corners and ends two metres on;
    between its ends the river side has a flat copper band in two strips."""
    street = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
    d, terra, copper = 0.42, dict(color=TERRA, mat=CONCRETE), dict(color=COPPER, mat=PAINT)
    s.mould(b, street, 13.3, [(d, 0), (d + 0.12, 0.05), (d + 0.12, 0.35), (d + 0.28, 0.42), (d + 0.28, 0.8), (d + 0.62, 0.92), (d + 0.75, 1.15), (d + 0.75, 1.32), (0.3, 1.45)], color=BASE, mat=STONE)
    s.mould(b, street, 19.65, [(0.36, 0), (0.6, 0.12), (0.6, 0.35), (0.3, 0.45)], **terra)
    s.mould(b, street, 53.55, [(0, 0), (0.35, 0.0), (0.45, 0.25), (0.85, 0.32), (0.95, 0.42), (0.95, 0.72), (0, 0.78)], **terra)
    s.mould(b, street, 57.1, [(0.3, 0), (0.42, 0.0), (0.42, 0.35), (0.62, 0.45), (0.75, 0.62), (0.75, 0.85), (0.3, 1.0)], **terra)
    path = [(U0, V0 + 2.0), *street, (U0, V1 - 2.0)]
    soffit, front = [(0.0, 0.0), (0.4, 0.05), (0.4, 0.5), (0.86, 0.62)], [(0.86, 0.62), (0.9, 0.92), (0.98, 1.14), (0.98, 1.24), (0.0, 1.4)]
    s.mould(b, path, 64.65, soffit, ends=False, color=DARK, mat=PAINT, ao=0.7)
    s.mould(b, path, 64.65, front, ends=False, **copper)
    for p, q in ((V0 + 2.02, V0 + 2.0), (V1 - 2.0, V1 - 2.02)):
        s.mould(b, [(U0, p), (U0, q)], 64.65, soffit + front[1:], **copper)
    w = s.faces(U0, V0, U1, V1)["W"]
    at = np.array([0.35, 1.55, w.length - 1.55, w.length - 0.35])
    w.moulds(b, at - 0.2, at + 0.2, 63.75, [(0.0, 0.0), (0.48, 0.1), (0.44, 0.6), (0.8, 1.15), (0.8, 1.5), (0.0, 1.5)], color=DARK, mat=PAINT)
    x = np.linspace(2.0, w.length - 2.0, len(WORN[0]))
    for tones, foot, section in zip(WORN, (64.72, 63.95), ([(0.06, 0.0), (0.34, 0.06), (0.34, 0.24), (0.0, 0.93)], [(0.0, 0.0), (0.08, 0.0), (0.08, 0.79)])):
        for (d0, h0), (d1, h1) in zip(section, section[1:]):
            n = w.out * (h1 - h0) - np.array([0, d1 - d0, 0])
            for x0, x1, c0, c1 in zip(x, x[1:], tones, tones[1:]):
                q = np.array([w.pts(x0, foot + h0, d0), w.pts(x1, foot + h0, d0), w.pts(x1, foot + h1, d1), w.pts(x0, foot + h1, d1)])
                b.add(q, np.tile(n / np.linalg.norm(n), (4, 1)), [(0, 1, 2), (0, 2, 3)], color=[c0, c1, c1, c0], mat=PAINT)


def eaves(b, fine, w, heads):
    """Brackets and small blocks under the copper cornice."""
    heads = np.asarray(heads)
    w.moulds(b, heads - 0.2, heads + 0.2, 63.75, [(0.3, 0.0), (0.48, 0.1), (0.44, 0.6), (0.8, 1.15), (0.8, 1.5), (0.3, 1.5)], color=DARK, mat=PAINT)
    n = int(w.length / 0.72)
    x = (np.arange(n) + 0.5) * w.length / n
    w.boxes(fine, [(q - 0.13, q + 0.13, 65.02, 65.28, 0.4, 0.84) for q in x], skip="", color=(74, 122, 110), mat=PAINT)


def dormer(b, fine, w, s, middle, g):
    """Round-headed window in a copper frame; towards the streets the middle one of three carries a pediment."""
    copper, deep = dict(color=(120, 176, 156), mat=PAINT), 1.75
    frame = arch_shape(0, 2.6, 67.5, 71.05, steps=8).difference(arch_shape(0, 1.7, 67.3, 70.6, steps=8))
    w.plate(b, frame, -deep, 0.12, at=((s, 0.0),), **copper)
    w.boxes(b, [(s - 0.95, s + 0.95, 66.75, 67.6, -0.12, 0.03)], color=WHITE, mat=PAINT)
    w.plate(b, arch_shape(0, 1.7, 66.85, 70.6, steps=8), 0.02, 0.04, at=((s, 0.0),), color=(46, 48, 52), mat=GLASS, light=0.0)
    w.boxes(b, [(s - 0.85, s + 0.85, 68.6, 68.75, 0.04, 0.09), (s - 0.05, s + 0.05, 68.75, 70.55, 0.04, 0.08), (s - 0.85, s - 0.74, 66.85, 69.8, 0.04, 0.09), (s + 0.74, s + 0.85, 66.85, 69.8, 0.04, 0.09)], color=WHITE, mat=PAINT)
    ring = shapely.Point(0, 69.75).buffer(1.66, quad_segs=6).difference(shapely.Point(0, 69.75).buffer(1.25, quad_segs=6)).intersection(shapely.box(-2, 69.75, 2, 72))
    w.plate(b, ring, -deep, 0.5, at=((s, 0.0),), **copper)
    w.boxes(b, [(s + i * 1.56 - 0.27, s + i * 1.56 + 0.27, 69.5, 69.82, -deep, 0.5) for i in (-1, 1)], skip="", **copper)
    # Scrolls that lean against both sides.
    for i in (-1, 1):
        q = shapely.Polygon([(i * 1.3, 67.5), (i * 1.86, 67.5), (i * 1.9, 67.95), (i * 1.56, 68.5), (i * 1.46, 69.55), (i * 1.3, 69.55)])
        w.plate(b, q, -0.5, 0.1, at=((s, 0.0),), **copper)
    if middle:
        w.boxes(b, [(s - 1.75, s + 1.75, 71.3, 71.55, -deep, 0.56)], skip="", **copper)
        for i in (-1, 1):
            w.plate(b, shapely.Polygon([(i * 1.75, 71.55), (i * 0.4, 72.4), (i * 0.4, 72.08), (i * 1.3, 71.55)]), -deep, 0.56, at=((s, 0.0),), **copper)
        w.plate(b, shapely.Polygon([(-1.6, 71.55), (1.6, 71.55), (0.4, 72.2), (-0.4, 72.2)]), -deep, 0.3, at=((s, 0.0),), **copper)
        urn(fine, w.pts(s, 72.15, 0.2), 0.8, 0.22, (120, 176, 156), mat=PAINT)


def mansard(b, fine, s, v0, v1, g, dormers):
    """Green tiles in square courses, streaked by the weather, copper rolls on the hips and a crest along the top."""
    foot, head = (U0, v0, U1, v1), (U0 + 1.5, v0 + 1.6, U1 - 1.9, v1 - 1.4)
    if v0 > 0:
        foot, head = (U0, v0, U1, v1), (U0 + 1.5, v0 + 1.0, U1 - 1.9, v1 - 1.4)
    else:
        head = (U0 + 1.5, v0 + 1.6, U1 - 1.9, v1 - 1.1)
    z0, z1 = 67.5, 75.75
    ring = lambda q: [(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])]
    lo, hi = ring(foot), ring(head)
    rng = np.random.default_rng(1910 + int(v0))
    copper = dict(color=(118, 172, 152), mat=PAINT)
    for i in range(4):
        j = (i + 1) % 4
        a, c, p, q = (np.array(r, float) for r in (lo[i], lo[j], hi[i], hi[j]))
        length = np.linalg.norm(c - a)
        n, m = max(6, int(round(length / 0.9))), 9
        streak = rng.normal(0, 1, n + 1)
        warm = 1.0 if i == 3 and v0 > 0 else 0.35  # the north pavilion's river side has turned yellowish
        pt = lambda t, h: s.at(*((a + (c - a) * t) * (1 - h) + (p + (q - p) * t) * h), z0 + (z1 - z0) * h)
        for r in range(m):
            for k in range(n):
                tone = 1 + 0.022 * streak[k] * (0.4 + r / m) + 0.018 * rng.normal()
                x, y = (k + 0.5) / n, (r + 0.5) / m
                worn = np.clip(1.15 - ((x - 0.5) / 0.52) ** 2 - ((y - 0.62) / 0.6) ** 2, 0, 1)
                base = np.array(COPPER) * tone + np.array([35, 8, -42]) * warm * worn
                b.flat([pt(k / n, r / m), pt((k + 1) / n, r / m), pt((k + 1) / n, (r + 1) / m), pt(k / n, (r + 1) / m)], [(0, 1, 2, 3)], color=np.clip(base, 0, 255), mat=PAINT)
        nrm = np.cross(np.array(s.at(*c, z0)) - s.at(*a, z0), np.array(s.at(*p, z1)) - s.at(*a, z0))
        nrm /= np.linalg.norm(nrm)
        for r in range(1, 2 * m):
            h = r / (2 * m)
            fine.beam(np.array(pt(0, h)), np.array(pt(1, h)), 0.035, 0.03, up=nrm, color=(96, 146, 130), mat=PAINT)
        for k in range(1, 2 * n):
            t = k / (2 * n)
            fine.beam(np.array(pt(t, 0)), np.array(pt(t, 1)), 0.03, 0.025, up=nrm, color=(100, 150, 134), mat=PAINT)
        b.beam(np.array(pt(0, 0)), np.array(pt(0, 1)), 0.34, 0.3, up=nrm, **copper)
        w = s.face(tuple(p), tuple(q))
        w.boxes(b, [(-0.2, w.length + 0.2, z1 - 0.35, z1 + 0.25, -0.4, 0.2)], skip="B", **copper)
        w.boxes(b, [(-0.28, w.length + 0.28, z1 + 0.25, z1 + 0.4, -0.4, 0.28)], skip="", color=DARK, mat=PAINT)
        x = np.arange(0.8, w.length - 0.5, 1.5)
        w.plate(fine, shapely.Polygon([(-0.55, 0.1), (-0.3, -0.12), (0, 0.02), (0.3, -0.12), (0.55, 0.1), (0.25, 0.12), (0, 0.26), (-0.25, 0.12)]), 0.2, 0.28, at=[(k, z1 - 0.1) for k in x], color=(150, 200, 180), mat=PAINT)
        urn(b, s.at(*a, z0 - 0.1), 1.1, 0.28, (118, 172, 152), mat=PAINT)
        urn(b, s.at(*p, z1 + 0.2), 1.0, 0.24, (118, 172, 152), mat=PAINT)
    deck(b, s, ring(head), z1 + 0.2, color=ROOF)
    for side, centres in dormers.items():
        w = s.faces(*foot)[side]
        for k, c in enumerate(centres):
            dormer(b, fine, w, c, k == 1 and side != "W", g)


def shaft(b, fine, s, g):
    f = s.faces(U0, V0, U1, V1)
    brick = dict(color=BROWN, mat=BRICK)
    for side in "ENS":
        w, cols = f[side], LONG if side == "E" else SHORT
        left, right = street(b, fine, w, g, cols, 3, 12, 20.0, 54.0, ENDS[side])
        heads = np.clip((left + right) / 2, 0.45, w.length - 0.45)
        street(b, fine, w, g, cols, 2, 2, 54.3, 57.4, ENDS[side])
        if side == "E":
            top_middle(b, fine, w, g)
            for part in (cols[:3], cols[6:]):
                _storeys(b, fine, w, g, part, 0, 1, ENDS[side])
        else:
            _storeys(b, fine, w, g, cols, 0, 1, ENDS[side])
        balcony(b, fine, w, heads, seed=len(cols) + ord(side), ends=ENDS[side])
        eaves(b, fine, w, heads)
        w.wall(b, -0.0, w.length, 65.9, 67.4, d=0.0, **brick)
        w.boxes(b, [(0, w.length, 67.35, 67.55, -0.4, 0.12)], skip="", color=COPPER, mat=PAINT)


def _storeys(b, fine, w, g, cols, k0, k1, ends):
    """The two storeys under the cornice: flush brick, no piers."""
    z0, z1 = 57.9, 64.7
    lo, hi = cols[0][0] - 3.1, cols[-1][0] + 3.1
    lo, hi = (0.0 if cols[0][0] < 5 else lo + 0.85), (w.length if cols[-1][0] > w.length - 5 else hi - 0.85)
    w.boxes(b, [(lo - (0.3 * ends[0] if lo == 0 else 0), hi + (0.3 * ends[1] if hi == w.length else 0), z0, z1, -0.1, 0.3)], skip="TB", color=BROWN, mat=BRICK)
    for c, q, n, _ in cols:
        for k in range(k0, k1 + 1):
            a, z = q / 2 + 0.15, ROW(k)
            w.wall(b, c - a, c + a, z - S / 2 + 0.55, z + S / 2 - 0.55, d=0.31, part=0, color=WHITE, mat=PAINT)
            w.wall(b, c - q / 2, c + q / 2, z - H / 2, z + H / 2, d=0.32, part=g[("fit", q)], cols=1, rows=1, color=WHITE, mat=PAINT)
            w.boxes(b, [(c - a, c + a, z - H / 2 - 0.16, z - H / 2, 0.3, 0.42)], color=WHITE, mat=PAINT)
            if n == 3:
                w.boxes(fine, [(c + i * q * 0.19 - 0.07, c + i * q * 0.19 + 0.07, z - H / 2, z + H / 2, 0.32, 0.37) for i in (-1, 1)], skip="TB", color=WHITE, mat=PAINT)


def top_middle(b, fine, w, g):
    """Middle of the street front: engaged columns through two storeys, white stucco storey above the cornice."""
    white = dict(color=TERRA, mat=CONCRETE)
    z0, z1 = 58.3, 64.7
    a, c = 15.0, 30.8
    w.wall(b, a, c, 57.3, z1, d=0.02, **white)
    for m, q, n, _ in LONG[3:6]:
        for k in (0, 1):
            w.wall(b, m - q / 2, m + q / 2, ROW(k) - H / 2, ROW(k) + H / 2, d=0.03, part=g[("fit", q)], cols=1, rows=1, color=WHITE, mat=PAINT)
            if n == 3:
                w.boxes(fine, [(m + i * q * 0.19 - 0.07, m + i * q * 0.19 + 0.07, ROW(k) - H / 2, ROW(k) + H / 2, 0.03, 0.1) for i in (-1, 1)], skip="TB", color=WHITE, mat=PAINT)
        w.boxes(b, [(m - q / 2, m + q / 2, ROW(1) + H / 2 + 0.2, ROW(0) - H / 2 - 0.2, 0.02, 0.14)], **white)
    for x in (15.45, 19.37, 20.27, 25.53, 26.43, 30.35):
        p = w.pts(x, 58.3, 0.12)
        b.lathe([(0.5, 0), (0.5, 0.18), (0.4, 0.3), (0.38, 0.4), (0.33, 5.0), (0.36, 5.05), (0.52, 5.6)], center=p, sides=12, **white)
        w.boxes(b, [(x - 0.5, x + 0.5, 63.9, 64.15, 0, 0.66)], skip="", **white)
    w.boxes(b, [(a, c, 64.15, 64.7, 0, 0.6)], skip="T", **white)
    # Later storey between the mansards.
    stucco = dict(color=STUCCO, mat=PAINT)
    w = Site.face(w.site, (9.9, -8.6), (9.9, 8.4))
    w.wall(b, 0, w.length, 65.7, 71.2, **stucco)
    for m in (3.2, 8.5, 13.8):
        w.boxes(b, [(m - 1.15, m + 1.15, 66.9, 69.4, 0, 0.05)], color=(70, 72, 74), mat=PAINT)
        w.wall(b, m - 1.05, m + 1.05, 67.0, 69.3, d=0.06, part=g[("fit", 2.35)], cols=1, rows=1, color=(70, 72, 74), mat=PAINT)


def rear(b, fine, s, g):
    """West side: plain brick, and the white light court that the top storeys bridge."""
    f = s.faces(U0, V0, U1, V1)["W"]
    brick, white = dict(color=(132, 114, 103), mat=BRICK), dict(color=(226, 226, 222), mat=PAINT)
    at = lambda v: V1 - v
    base, k1 = -1.5, 17
    lo = LINE(k1) - S
    columns = {"N": (V1, COURT[1], (19.5, 16.1, 13.8, 10.2)), "S": (COURT[0], V0, (-11.0, -14.5, -16.8, -20.1))}
    for v0, v1, middles_ in columns.values():
        a, c = at(v0), at(v1)
        f.wall(b, a, c, base, lo, **brick)
        edges = [a]
        for m in middles_:
            q = at(m)
            f.wall(b, edges[-1], q - 0.8, lo, 64.7, **brick)
            f.wall(b, q - 0.8, q + 0.8, lo, LINE(0), part=g["one"], cols=1, rows=k1 + 1, **brick)
            f.wall(b, q - 0.8, q + 0.8, LINE(0), 64.7, **brick)
            edges.append(q + 0.8)
        f.wall(b, edges[-1], c, lo, 64.7, **brick)
        f.wall(b, a, c, 64.7, 67.4, **brick)
        x = [at(m) for m in middles_]
        f.boxes(b, [(q - 0.7, q + 0.7, ROW(k) - 1.13, ROW(k) - 0.97, 0, 0.08) for q in x for k in range(k1 + 1)], skip="LR", color=WHITE, mat=PAINT)
        f.boxes(b, [(a - (0.3 if a == 0 else 0), c + (0.3 if c > 40 else 0), 53.7, 54.3, 0, 0.35)], skip="", color=TERRA, mat=CONCRETE)
        f.moulds(b, a - (0.3 if a == 0 else 0), c + (0.3 if c > 40 else 0), 57.0, [(0, 0), (0.12, 0), (0.12, 0.4), (0.3, 0.62), (0.3, 0.85), (0, 1.0)], color=TERRA, mat=CONCRETE)
    # The court: open below, bridged from the 17th floor up.
    a, c, d = at(COURT[1]), at(COURT[0]), 6.4
    back = s.face((U0 + d, COURT[1]), (U0 + d, COURT[0]))
    back.wall(b, 0, back.length, base, 59.9, part=0, **white)
    back.wall(b, 0, back.length, lo, LINE(1), d=0.01, part=g["court"], cols=7, rows=k1, **white)
    for p, q in (((U0, COURT[1]), (U0 + d, COURT[1])), ((U0 + d, COURT[0]), (U0, COURT[0]))):
        w = s.face(p, q)
        w.wall(b, 0, w.length, base, lo, **white)
        w.wall(b, 0, w.length, lo, LINE(1), part=g["court"], cols=2, rows=k1, **white)
    f.wall(b, a, c, 59.9, 67.4, **brick)
    f.wall(b, at(8.42), at(COURT[0] - 0.42), 67.4, 70.6, **brick)  # up to the feet of both mansards
    for p, q in (((U0, COURT[0] - 0.4), (9.9, COURT[0] - 0.4)), ((9.9, 8.4), (U0, 8.4))):  # towards the slopes of the mansards
        s.face(p, q).wall(b, 0, 9.9 - U0, 66.4, 70.35, **brick)
    f.boxes(b, [(a - 0.2, c + 0.2, 59.75, 60.15, -0.4, 0.12)], skip="", color=(206, 196, 178), mat=STONE)
    b.prism(s.polygon((U0, COURT[0]), (U0 + d, COURT[0]), (U0 + d, COURT[1]), (U0, COURT[1])), s.y(59.89), s.y(59.9), top=False, bottom=True, color=(150, 146, 140), ao=0.4)
    m = (a + c) / 2
    for z in (62.9, 67.6):
        for q in (m - 4.7, m, m + 4.7):
            for i in (-0.55, 0.55):
                f.wall(b, q + i - 0.42, q + i + 0.42, z - 0.95, z + 0.95, d=0.03, part=g["slim"], cols=1, rows=1, color=(150, 140, 130), mat=PAINT)
            f.boxes(b, [(q - 1.05, q + 1.05, z - 1.1, z - 0.96, 0, 0.1)], color=(196, 190, 178), mat=STONE)
        # Round windows between the pairs.
        f.plate(b, shapely.Point(0, 0).buffer(0.56, quad_segs=4), 0.0, 0.07, at=[(m - 2.35, z + 0.35), (m + 2.35, z + 0.35)], color=(196, 190, 178), mat=STONE)
        f.plate(b, shapely.Point(0, 0).buffer(0.38, quad_segs=4), 0.07, 0.08, at=[(m - 2.35, z + 0.35), (m + 2.35, z + 0.35)], color=(40, 40, 42), mat=GLASS)
    for p, q, tone in ((at(8.42), 28.7, (120, 96, 92)), (28.7, at(COURT[0] - 0.42), (150, 204, 186))):
        f.boxes(b, [(p, q, 70.4, 70.7, -0.4, 0.15)], skip="", color=tone, mat=PAINT)


def roofs(b, fine, s):
    brick, white = dict(color=(150, 142, 134), mat=BRICK), dict(color=(222, 222, 218), mat=PAINT)
    ring = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
    deck(b, s, ring, 66.6, color=(130, 128, 122))
    # Everything up here is white and nearly bare: laser returns of 2011 and 2017, aerial image of June 2025.
    brown = dict(color=(150, 112, 94), mat=METAL)
    deck(b, s, [(U0, COURT[0] - 0.4), (9.9, COURT[0] - 0.4), (9.9, 8.4), (U0, 8.4)], 70.3, color=ROOF)
    s.box(b, -5.5, -9.6, 2.2, 9.4, 70.3, 76.1, **white)  # links the two mansards
    for u in (-5.5, 1.95):
        s.box(b, u - 0.04, -9.6, u + 0.29, 9.4, 76.1, 76.5, **brown)
    east = s.face((2.2, -9.4), (2.2, 9.4))
    east.boxes(b, [(v + 9.4 - 0.32, v + 9.4 + 0.32, 73.1, 74.1, 0, 0.03) for v in (-6.2, -3.7, -1.4, 0.9, 3.2, 5.4, 7.9)], skip="BLRT", color=(58, 60, 60), mat=PAINT)
    unit = dict(color=(206, 210, 208), mat=PAINT)
    s.box(b, -10.0, -1.6, -6.9, 2.8, 70.3, 74.25, **unit)
    b.lathe([(1.25, 0), (1.25, 0.12), (1.1, 0.12), (1.1, 0.02), (0.0, 0.02)], center=s.at(-8.4, 0.6, 74.25), sides=16, color=(70, 76, 78), mat=PAINT)
    s.box(b, -8.0, 4.5, -5.5, 8.4, 70.3, 74.65, **unit)
    s.box(b, -12.0, 6.5, -9.0, 8.4, 70.3, 74.0, **white)
    s.box(b, 9.2, -8.6, 9.88, 8.4, 70.3, 71.2, **white)
    s.box(b, 9.16, -8.6, 9.93, 8.4, 71.2, 71.32, **brown)
    b.tube([s.at(-7.4, 12.0, 75.9), s.at(-7.4, 12.0, 78.0)], 0.1, sides=6, color=(170, 172, 170), mat=PAINT)


def base(b, fine, s, g):
    """Cream terra cotta: shops, round-arched windows two storeys high, a dentil cornice and an ornamented storey."""
    stone = dict(color=BASE, mat=STONE)
    hall = dict(part=g["hall"], cols=1, rows=1, color=(58, 42, 36), mat=PAINT)
    shop = dict(part=g["shop"], cols=1, rows=1, color=(58, 42, 36), mat=PAINT)
    f = s.faces(U0, V0, U1, V1)
    for side in "ENS":
        w, cols = f[side], LONG if side == "E" else SHORT
        x = [c for c, *_ in cols]
        arched = [c for c, _, n, t in cols if n == 3 and not t]
        plain = [c for c, _, n, t in cols if n == 2]
        d = 0.42
        over = lambda x, e=ENDS[side], w=w: (-x * e[0], w.length + x * e[1])
        p, q = (w.plan(x, d) for x in over(d))
        A = lambda c, e=ENDS[side]: c + d * e[0]  # cut_wall counts from the corner of this layer
        for at, end, hide in zip((0, w.length), ENDS[side], ("FTBR", "FTBL")):
            if not end:
                w.boxes(b, [(at, at, -1.6, 13.5, 0, d)], skip=hide, **stone)
        doors = [m for m in x if side == "E" and abs(m - 22.9) < 1 or side != "E" and abs(m - 11.7) < 1]
        holes = [shapely.box(A(c) - 1.5, s.y(-1.5 if c in doors else 0.25), A(c) + 1.5, s.y(4.5)) for c in x]
        cut_wall(b, p, q, s.y(-1.6), s.y(5.2), holes, depth=0.45, behind=shop, **stone)
        holes = [arch_shape(A(c), 2.4, s.y(6.0), s.y(12.2), steps=12) for c in arched] + [shapely.box(A(c) - 0.95, s.y(6.0), A(c) + 0.95, s.y(10.2)) for c in plain]
        if side == "E":
            holes += [arch_shape(A(c), 2.1, s.y(10.0), s.y(12.0), steps=10) for c in x[3:6]] + [shapely.box(A(c) - 1.05, s.y(6.0), A(c) + 1.05, s.y(9.2)) for c in x[3:6]]
        cut_wall(b, p, q, s.y(5.2), s.y(13.5), holes, depth=0.5, behind=hall, **stone)
        # Brown sign panels over the shops, granite foot, belt and sills.
        for c in x:
            w.boxes(b, [(c - 1.5, c + 1.5, 3.35, 4.5, 0, 0.12)], color=(84, 72, 62), mat=PAINT)
            w.boxes(fine, [(c - 1.3, c + 1.3, 3.5, 4.3, 0.12, 0.15)], color=(100, 86, 74), mat=PAINT)
        w.boxes(b, [(*over(d + 0.08), 4.95, 5.25, d, d + 0.12)], skip="", **stone)
        for c in arched + plain:
            h = 1.55 if c in arched else 1.2
            w.boxes(b, [(c - h, c + h, 5.7, 6.0, d, d + 0.28)], skip="", **stone)
            w.boxes(fine, [(c + i * (h - 0.3) - 0.14, c + i * (h - 0.3) + 0.14, 5.3, 5.7, d, d + 0.2) for i in (-1, 1)], **stone)
        ring = shapely.Point(0, 11.0).buffer(1.62, quad_segs=7).difference(shapely.Point(0, 11.0).buffer(1.22, quad_segs=7)).intersection(shapely.box(-3, 11.0, 3, 14))
        w.plate(fine, ring, d, d + 0.1, at=[(c, 0) for c in arched], **stone)
        w.plate(fine, shapely.Polygon([(-0.18, 12.1), (0.18, 12.1), (0.28, 13.0), (-0.28, 13.0)]), d, d + 0.24, at=[(c, 0) for c in arched], **stone)
        fan = [shapely.LineString([(0, 11.0), (1.2 * np.cos(t), 11.0 + 1.2 * np.sin(t))]).buffer(0.035, cap_style=2) for t in np.linspace(0, np.pi, 7)[1:-1]]
        half = shapely.Point(0, 11.0).buffer(0.55, quad_segs=5).difference(shapely.Point(0, 11.0).buffer(0.47, quad_segs=5))
        w.plate(fine, shapely.union_all([*fan, half, shapely.box(-1.2, 10.93, 1.2, 11.07)]).intersection(shapely.box(-2, 10.9, 2, 13)), d - 0.5, d - 0.42, at=[(c, 0) for c in arched], color=(58, 42, 36), mat=PAINT)
        for c in plain:  # cartouche over the plain windows
            w.plate(fine, shapely.box(-0.85, -0.65, 0.85, 0.65).difference(shapely.box(-0.55, -0.4, 0.55, 0.4)), d, d + 0.1, at=((c, 11.6),), **stone)
        # Dentils of the main cornice.
        s0, s1 = over(d)
        n = int((s1 - s0) / 0.42)
        t = s0 + (np.arange(n) + 0.5) * (s1 - s0) / n
        w.boxes(fine, [(q - 0.11, q + 0.11, 13.75, 14.05, d + 0.12, d + 0.46) for q in t], skip="T", **stone)
        # Ornamented storey.
        w.boxes(b, [(*over(0.36), 14.6, 20.0, -0.1, 0.36)], skip="TB", color=TERRA, mat=CONCRETE)
        for c, q, n, _ in cols:
            w.boxes(b, [(c - q / 2 - 0.2, c + q / 2 + 0.2, 15.55, 18.35, 0.36, 0.44)], color=TERRA, mat=CONCRETE)
            w.wall(b, c - q / 2, c + q / 2, 15.8, 18.1, d=0.45, part=g[("fit", q)], cols=1, rows=1, color=WHITE, mat=PAINT)
            if n == 3:
                w.boxes(fine, [(c + i * q * 0.19 - 0.07, c + i * q * 0.19 + 0.07, 15.8, 18.1, 0.45, 0.5) for i in (-1, 1)], skip="TB", color=WHITE, mat=PAINT)
        gaps = [(cols[0][0] - cols[0][1] / 2) / 2] + [(p0[0] + p0[1] / 2 + p1[0] - p1[1] / 2) / 2 for p0, p1 in zip(cols, cols[1:])] + [w.length - (w.length - cols[-1][0] - cols[-1][1] / 2) / 2]
        strip = shapely.box(-0.26, 15.5, 0.26, 18.3)
        w.plate(fine, strip.difference(shapely.box(-0.18, 15.6, 0.18, 18.2)), 0.36, 0.44, at=[(q, 0) for q in gaps], color=(238, 232, 218), mat=CONCRETE)
        w.plate(fine, shapely.union_all([shapely.Point(0, 15.85 + 0.36 * i).buffer(0.14, quad_segs=2) for i in range(7)]), 0.36, 0.46, at=[(q, 0) for q in gaps], color=(238, 232, 218), mat=CONCRETE)
        w.boxes(b, [(*over(0.45), 18.6, 18.72, 0.3, 0.45)], skip="", color=TERRA, mat=CONCRETE)
        n = int(w.length / 1.05)
        swag = shapely.Polygon([(-0.5, 0.2), (-0.3, -0.12), (0, -0.24), (0.3, -0.12), (0.5, 0.2), (0.3, 0.1), (0, 0.0), (-0.3, 0.1)])
        t = (np.arange(n) + 0.5) * w.length / n
        w.plate(fine, swag, 0.36, 0.5, at=[(q, 19.2) for q in t], color=(214, 206, 188), mat=CONCRETE)
        w.plate(fine, shapely.Point(0, 0.12).buffer(0.13, quad_segs=2), 0.36, 0.54, at=[(q + 0.5 * w.length / n, 19.25) for q in t[:-1]], color=(214, 206, 188), mat=CONCRETE)
    portal(b, fine, f["E"], stone)
    # Flat canopy over the door on Madison Avenue.
    w = f["S"]
    s.box(b, -3.0, -27.3, 1.6, V0, 2.55, 2.95, skip=(), color=(58, 60, 60), mat=PAINT)
    s.box(b, -2.7, -27.0, 1.3, V0 - 0.5, 2.53, 2.56, skip=("+y",), color=(255, 226, 184), mat=PAINT, light=0.02)
    for u in (-2.8, 1.4):
        b.beam(s.at(u, -26.9, 2.95), s.at(u, V0 - 0.4, 5.6), 0.05, 0.05, color=(58, 60, 60), mat=PAINT)


def portal(b, fine, w, stone):
    """Four fluted pilasters round the door on Second Street."""
    d = 0.42
    flute = [(-0.62, d), (-0.62, d + 0.42)] + [(x, d + 0.42 - (0.07 if i % 2 else 0.0)) for i, x in enumerate(np.linspace(-0.5, 0.5, 11))] + [(0.62, d + 0.42), (0.62, d)]
    posts = (15.25, 20.25, 25.55, 30.55)
    w.shafts(b, posts, flute, 1.5, 11.6, top=False, **stone)
    w.boxes(b, [(c - 0.75, c + 0.75, -1.6, 1.5, d, d + 0.55) for c in posts], **stone)
    w.moulds(b, [c - 0.66 for c in posts], [c + 0.66 for c in posts], 11.6, [(d, 0), (d + 0.45, 0.0), (d + 0.5, 0.5), (d + 0.68, 1.0), (d + 0.68, 1.15), (d, 1.15)], **stone)
    leaf = shapely.Polygon([(-0.16, 0), (0.16, 0), (0.2, 0.45), (0, 0.62), (-0.2, 0.45)])
    w.plate(fine, leaf, d + 0.42, d + 0.62, at=[(c + i * 0.4, 11.75) for c in posts for i in (-1, 0, 1)], **stone)
    w.boxes(b, [(14.5, 31.3, 12.75, 13.35, d, d + 0.5)], skip="", **stone)
    w.moulds(b, 14.3, 31.5, 13.35, [(d + 0.5, 0), (d + 0.6, 0.1), (d + 0.6, 0.45), (d + 1.05, 0.6), (d + 1.15, 0.85), (d + 1.15, 1.1), (0.3, 1.25)], **stone)
    x = np.arange(14.75, 31.2, 0.68)
    w.boxes(fine, [(q - 0.16, q + 0.16, 13.5, 13.93, d + 0.55, d + 0.98) for q in x], skip="T", **stone)
    w.boxes(b, [(c - 1.3, c + 1.3, 9.3, 9.9, d, d + 0.1) for c in (17.6, 22.9, 28.2)], skip="", **stone)
    w.boxes(b, [(c - 1.35, c + 1.35, 5.75, 6.0, d, d + 0.25) for c in (17.6, 22.9, 28.2)], skip="", **stone)
    w.boxes(b, [(21.1, 24.7, 2.75, 4.95, d, d + 0.12)], **stone)
    w.text(fine, "EXCHANGE BUILDING", 22.9, 3.08, 0.2, d=d + 0.125, font="cinzel", weight=700, depth=0.02, color=(92, 84, 72))
    w.boxes(b, [(22.0, 23.8, 3.6, 4.6, d + 0.12, d + 0.14)], color=(40, 42, 44), mat=GLASS)
    w.boxes(b, [(21.4, 24.4, 2.35, 2.75, d, d + 1.3)], skip="", color=(38, 40, 42), mat=PAINT)
    w.boxes(b, [(21.6, 24.2, 2.33, 2.36, d + 0.1, d + 1.2)], skip="TFLR", color=(255, 226, 184), light=0.02)


def neighbour(b, fine, s):
    """The Court Square Building, which leans on the west side of the tower. Returns its plan.

    The generic outline reaches under the tower and would take over its height. Front from a photograph of October 1981 in
    the nomination of the historic district, plan, roof and penthouses from lidar; the colour of the brick, the south side
    and the shop fronts are guesses.
    """
    u0, v0, u1, v1, foot, gap = -24.2, 1.2, U0 - 0.02, 22.4, -1.5, 3.09
    brick, trim = dict(color=(122, 92, 80), mat=BRICK), dict(color=TERRA, mat=CONCRETE)
    granite, roof = dict(color=(146, 128, 116), mat=STONE), dict(color=(150, 147, 140))
    kw = dict(frame=WHITE, glass=(38, 41, 45), use=OFFICE)
    four = b.glazing(bay=4.89, storey=gap, w=4.76, h=2.05, recess=0.1, mull=(1.19, 1.025), bar=0.06, blinds=0.45, seed=0.61, **kw)
    one = b.glazing(bay=2.4, storey=gap, w=1.15, h=1.9, recess=0.14, mull=(0, 0.95), bar=0.05, blinds=0.45, seed=0.62, **kw)
    shop = b.glazing(bay=2.3, storey=3.4, w=2.2, h=3.3, recess=0.08, mull=(1.1, 2.4), bar=0.045, blinds=0.3, seed=0.63, shop=True, level=0.012, frame=(70, 64, 58), glass=(34, 36, 38))
    w = s.face((u1, v1), (u0, v1))
    L = w.length
    sills, head = 4.4 + gap * np.arange(5), 19.33
    for a, c in ((0.75, 5.64), (6.54, L - 0.75)):  # two bays of five rows, four sashes wide
        w.wall(b, a, c, head - 5 * gap, head, d=-0.24, part=four, cols=1, rows=5, **brick)
        w.wall(b, a, c, head, 22.0, d=-0.24, **brick)
        w.boxes(b, [(a, c, z - 0.14, z, -0.24, -0.08) for z in sills], skip="LR", **trim)
        w.moulds(b, a, c, 19.4, [(-0.24, 0), (-0.02, 0.1), (0.05, 0.3), (0.05, 0.38), (-0.24, 0.42)], ends=False, **trim)
        w.boxes(b, [(a, c, 21.05, 21.3, -0.24, -0.06)], skip="LR", **trim)
        w.boxes(fine, [(q - 0.09, q + 0.09, 20.87, 21.05, -0.24, -0.09) for q in np.arange(a + 0.22, c - 0.1, 0.36)], skip="T", **trim)
    w.boxes(b, [(0, 0.75, 3.3, 22.0, -0.24, 0), (5.64, 6.54, 3.3, 22.0, -0.24, 0), (L - 0.75, L, 3.3, 22.0, -0.24, 0)], skip="TB", **brick)
    w.boxes(b, [(0, L, 22.0, 22.2, -0.4, 0.05)], skip="", back=True, **trim)
    # Shops behind a front of granite, with a pale moulding over it.
    w.wall(b, 0, L, foot, 0.5, d=-0.4, **granite)
    w.wall(b, 0, L, 0.5, 3.3, d=-0.4, part=shop, cols=5, rows=2.8 / 3.4, color=(60, 55, 50), mat=PAINT)
    w.boxes(b, [(p, q, foot, 3.0, -0.4, 0.04) for p, q in ((0, 0.95), (5.45, 6.75), (L - 0.95, L))], skip="TB", **granite)
    w.boxes(b, [(0, L, 3.0, 3.65, -0.4, 0.04)], skip="", **granite)
    w.moulds(b, 0, L, 3.65, [(0.04, 0), (0.16, 0.06), (0.18, 0.2), (-0.24, 0.27)], **trim)
    w.boxes(fine, [(q - 0.07, q + 0.07, 3.72, 3.84, 0.16, 0.2) for q in np.arange(0.3, L, 0.55)], skip="", **trim)
    # The other sides are plain; the roof falls to the south.
    west, south, east = s.face((u0, v1), (u0, v0)), s.face((u0, v0), (u1, v0)), s.face((u1, v0), (u1, COURT[1] + 0.3))
    west.wall(b, 0, west.length, foot, 22.2, **brick)
    west.boxes(b, [(0.4, west.length, 20.0, 22.2, -0.35, 0)], skip="FB", back=True, **brick)
    east.wall(b, 0, east.length, foot, 21.2, **brick)
    east.boxes(b, [(0, east.length, 20.0, 21.2, -0.35, 0)], skip="FB", back=True, **brick)
    south.wall(b, 0, south.length, foot, 0.8, **brick)
    south.wall(b, 0, south.length, 0.8, 0.8 + 6 * gap, part=one, cols=5, rows=6, **brick)
    south.wall(b, 0, south.length, 0.8 + 6 * gap, 20.8, **brick)
    south.boxes(b, [(0, south.length, 20.0, 20.8, -0.35, 0)], skip="FB", back=True, **brick)
    w.boxes(b, [(0, L, 20.0, 22.0, -0.4, -0.24)], skip="FTB", back=True, **brick)
    b.flat([s.at(u0, v0, 20.3), s.at(u1, v0, 20.3), s.at(u1, v1 - 0.4, 21.57), s.at(u0, v1 - 0.4, 21.57)], [(0, 1, 2, 3)], **roof)
    s.box(b, -15.9, 6.8, u1, 14.8, 20.5, 25.6, **brick)
    s.box(b, -19.0, 13.0, -14.5, 19.0, 21.0, 23.2, color=(168, 164, 154))
    equipment(fine, s.rect(-23.2, 2.6, -16.8, 12.0), s.y(20.75), seed=9, density=1.5, big=False)
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def cast_front(b, fine, s):
    """119 South Court Avenue, the next house: about 1890, its front of cast stone with tall pilasters about 1925. Returns its plan.

    Front rectified from the same set of photographs, walls and roof from lidar. The generic outline lies 3.7 m too far east
    and would stand in the middle of its neighbour. The other sides, the brick and the present shop front are guesses.
    """
    u0, v0, u1, v1, foot = -35.3, -0.4, -24.22, 22.4, -1.5
    cast, black = dict(color=(206, 201, 188), mat=STONE), dict(color=(34, 33, 34), mat=STONE)
    brick, dark, steel = dict(color=(116, 90, 78), mat=BRICK), (70, 66, 62), (194, 196, 196)
    kw = dict(glass=(34, 37, 41), blinds=0.45, use=OFFICE)
    sash = b.glazing(bay=0.92, storey=2.8, w=0.92, h=2.8, recess=0.04, mull=(0, 1.4), bar=0.05, frame=dark, seed=0.64, **kw)
    rear = b.glazing(bay=2.75, storey=4.2, w=1.1, h=2.3, recess=0.14, mull=(0, 1.15), bar=0.05, frame=WHITE, seed=0.65, **kw)
    panes = b.glazing(bay=0.9, storey=2.67, w=0.9, h=2.67, recess=0.03, mull=(0, 0.89), bar=0.03, frame=steel, glass=(30, 33, 36), blinds=0.2, shop=True, level=0.012, seed=0.66)
    w = s.face((u1, v1), (u0, v1))
    L = w.length
    x, rows = (1.62, 4.2, 6.8, 9.42), ((6.9, 9.9), (11.5, 14.3), (15.5, 18.0))
    hole = lambda a, c, lo, hi: shapely.box(a, s.y(lo), c, s.y(hi))
    cut_wall(b, w.plan(0), w.plan(L), s.y(6.3), s.y(19.4), [hole(q - 0.46, q + 0.46, *r) for q in x for r in rows], depth=0.26, behind=dict(part=sash, color=dark, mat=PAINT), **cast)
    w.boxes(b, [(q - 0.62, q + 0.62, lo - 0.16, lo, 0, 0.12) for q in x for lo, _ in rows], skip="", **cast)
    # Five pilasters through three storeys, fluted, on plain blocks and under plain capitals.
    posts = [(c, 0.62) for c in (2.91, 5.51, 8.11)] + [(0.51, 0.5), (L - 0.51, 0.5)]
    for c, h in posts:
        flutes = [(q, 0.2 - 0.06 * (i % 2)) for i, q in enumerate(np.linspace(0.1 - h, h - 0.1, 11))]
        w.shafts(b, c, [(-h, 0), (-h, 0.2), *flutes, (h, 0.2), (h, 0)], 7.0, 17.9, top=False, **cast)
    w.boxes(b, [(c - h - 0.05, c + h + 0.05, 6.5, 7.0, 0, 0.26) for c, h in posts], skip="B", **cast)
    w.moulds(b, [c - h for c, h in posts], [c + h for c, h in posts], 17.9, [(0, 0), (0.2, 0), (0.22, 0.25), (0.32, 0.6), (0.32, 0.95), (0, 0.95)], **cast)
    swag = shapely.union_all([shapely.Point(0, 0.12).buffer(0.13, quad_segs=3)] + [shapely.Point(q, 0.02 + 0.5 * abs(abs(q) - 0.28)).buffer(0.065, quad_segs=2) for q in np.linspace(-0.5, 0.5, 13)])
    w.plate(fine, swag, 0.0, 0.07, at=[(q, 18.25) for q in x], **cast)
    w.moulds(b, 0, L, 18.85, [(0, 0), (0.24, 0), (0.24, 0.28), (0.18, 0.31), (0.18, 0.66), (0.3, 0.7), (0.3, 0.84), (0.62, 0.92), (0.7, 1.12), (0, 1.17)], **cast)
    w.boxes(fine, [(q - 0.06, q + 0.06, 19.56, 19.69, 0.3, 0.38) for q in np.arange(0.12, L, 0.25)], skip="", **cast)
    w.boxes(fine, [(q - 0.09, q + 0.09, 19.8, 20.02, 0.6, 0.74) for q in np.arange(0.2, L, 0.42)], skip="", **cast)
    # Black granite with a door and one large window.
    door, shop = (1.79, 3.65, 0.4, 3.7), (5.44, 9.91, 1.13, 3.8)
    w.boxes(b, [(0, L, 6.27, 6.5, -0.26, 0.16)], skip="", **cast)
    cut_wall(b, w.plan(0), w.plan(L), s.y(foot), s.y(6.27), [hole(*door), hole(*shop)], depth=0.2, **black)
    w.wall(b, *shop, d=-0.2, part=panes, cols=5, rows=1, color=steel, mat=PAINT)
    w.wall(b, *door, d=-0.2, part=panes, cols=2, rows=1, color=steel, mat=PAINT)
    w.boxes(b, [(0.93, 4.38, 3.92, 4.06, 0, 0.35)], skip="", color=steel, mat=PAINT)
    w.boxes(b, [(0, 1.79, foot, 1.05, 0, 0.05), (3.65, 5.44, foot, 1.05, 0, 0.05), (5.44, 9.91, foot, 1.13, 0, 0.05), (9.91, L, foot, 1.05, 0, 0.05)], **cast)
    # Behind it a plain house whose roof falls to the south.
    w.boxes(b, [(0, L, 19.0, 20.02, -0.35, 0)], skip="FB", back=True, **cast)
    b.flat([s.at(u0, v1, foot), s.at(u0, v0, foot), s.at(u0, v0, 18.5), s.at(u0, v1, 19.5)], [(0, 1, 2, 3)], **brick)
    b.flat([s.at(u1, v0, foot), s.at(u1, 1.4, foot), s.at(u1, 1.4, 18.6), s.at(u1, v0, 18.5)], [(0, 1, 2, 3)], **brick)
    south = s.face((u0, v0), (u1, v0))
    south.wall(b, 0, south.length, foot, 0.9, **brick)
    south.wall(b, 0, south.length, 0.9, 17.7, part=rear, cols=4, rows=4, **brick)
    south.wall(b, 0, south.length, 17.7, 18.5, **brick)
    b.flat([s.at(u0, v0, 18.45), s.at(u1, v0, 18.45), s.at(u1, v1, 19.45), s.at(u0, v1, 19.45)], [(0, 1, 2, 3)], color=(146, 143, 136))
    s.box(b, -27.0, 16.0, u1, 20.0, 18.9, 22.4, **brick)
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def build(b, fine, origin):
    s = Site("exchange", origin)
    s.start(b, fine)
    g = windows(b)
    for i, (w, n) in enumerate(((2.65, 3), (3.3, 3), (4.7, 4), (2.35, 2), (2.6, 3))):  # the same sashes without wall round them
        g[("fit", w)] = b.glazing(bay=w, storey=H, w=w - 0.02, h=H - 0.02, mull=(w / n if n % 2 == 0 else 0, H / 2), frame=WHITE, glass=(40, 42, 46), blinds=0.6, use=FLATS, bar=0.05, recess=0.06, seed=0.51 + 0.02 * i)
    shaft(b, fine, s, g)
    running(b, s)
    rear(b, fine, s, g)
    roofs(b, fine, s)
    e = [c for c, *_ in LONG]
    n = [c for c, *_ in SHORT]
    mansard(b, fine, s, V0, COURT[0] - 0.5, g, {"E": [e[0], e[1], e[2]], "S": n[1:4], "W": [3.0, 7.45, 11.9]})
    mansard(b, fine, s, 8.4, V1, g, {"E": [e[6] - 31.6, e[7] - 31.6, e[8] - 31.6], "N": n[1:4], "W": [3.0, 7.45, 11.9]})
    base(b, fine, s, g)
    ring = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
    detail = "1910, N. M. Woods Jr., 19 stories, built for the Memphis Merchants Exchange. Now apartments."
    side = neighbour(b, fine, s)
    next_door = cast_front(b, fine, s)
    small = [
        s.place("Court Square Building", "About 1927, six stories of brick and terra cotta at 123 South Court Avenue.", side, 23.5, key="courtsq_bldg"),
        s.place("119 South Court Avenue", "A house of about 1890 that got its front of cast stone and tall pilasters about 1925.", next_door, 20.5, key="court119"),
    ]
    # One of the maps has a house in the yard behind the tower, drawn perhaps from an aerial image in which the tower leans over
    # it. The lidar of 2017 sees open ground there.
    yard = [(-26.7, -14.0), (-12.2, -14.0), (-12.2, -0.5), (-26.7, -0.5)]
    return [s.place("Exchange Building", detail, ring, 76.5), *small], [s.world.ring(*q) for q in (ring, side, next_door, yard)]
