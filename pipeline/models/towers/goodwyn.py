"""Goodwyn building, 1909: red brick between white terra cotta at the foot and under a heavy cornice, 127 Madison Avenue.

Rows and bays are measured in a street photograph of 2023 fitted to the window grid (error under 2 pixels), plan and roof
from lidar. The south side and the lower balconies of the west side are assumed.
"""
import numpy as np
import shapely

from arch import arch_shape, awning, cut_wall, equipment, railing
from mesh_format import BRICK, CONCRETE, FLATS, GLASS, METAL, PAINT, STONE

from .parts import Site, deck, tip

BROWN, DEEP, WHITE, BASE, FOOT = (146, 107, 90), (126, 91, 77), (222, 220, 211), (216, 210, 195), (176, 168, 154)
S, ROW0 = 3.325, 54.75
ROW = lambda k: ROW0 - k * S   # 13 rows of windows in the brick, middle heights from the top
U0, V0, U1, V1 = -11.3, -8.0, 12.4, 7.6
EAST = [3.3, 7.8, 12.3]
NORTH = [2.65, 7.25, 11.85, 16.45, 21.05]
W, H, OFF = 1.1, 1.9, 0.79
LOW, HIGH = 13.9, 57.0         # brick shaft


def windows(b):
    kw = dict(frame=(236, 236, 230), glass=(44, 46, 48), blinds=0.65, use=FLATS, bar=0.05, recess=0.24)
    dark = dict(frame=(40, 40, 42), glass=(30, 30, 32), bar=0.05, recess=0.05)
    return {
        "pair": b.glazing(bay=2 * OFF, storey=S, w=W, h=H, mull=(0, H / 2), seed=0.11, **kw),
        "one": b.glazing(bay=2.2, storey=S, w=W, h=H, mull=(0, H / 2), seed=0.13, **kw),
        "fit": b.glazing(bay=W, storey=1.5, w=W - 0.02, h=1.48, mull=(0, 0.74), seed=0.15, **{**kw, "recess": 0.14}),
        "tall": b.glazing(bay=W, storey=1.8, w=W - 0.02, h=1.78, mull=(0, 0.89), seed=0.16, **{**kw, "recess": 0.14}),
        "mezz": b.glazing(bay=2.1, storey=1.95, w=2.08, h=1.92, mull=(0, 0), seed=0.17, **{**kw, "recess": 0.05, "blinds": 0.3}),
        "hall": b.glazing(bay=2.66, storey=6.2, w=2.6, h=6.1, mull=(1.3, 2.3), blinds=0.0, seed=0.19, use=FLATS, level=0.03, **dark),
        "door": b.glazing(bay=2.4, storey=S, w=2.1, h=2.4, mull=(0.7, 0), seed=0.21, blinds=0.5, use=FLATS, **dark),
    }


def shaft(b, fine, w, g, at, single):
    """Brick between LOW and HIGH: ribs run up between the bays, white panels sit between the windows of a bay."""
    brick, white = dict(color=BROWN, mat=BRICK), dict(color=WHITE, mat=CONCRETE)
    z0, z1 = ROW(12) - S / 2, ROW(0) + S / 2
    halves = [1.1 if i in single else 2 * OFF for i in range(len(at))]
    for i, (c, q) in enumerate(zip(at, halves)):
        w.wall(b, c - q, c + q, z0, z1, d=0, part=g["one" if i in single else "pair"], cols=1 if i in single else 2, rows=13, **brick)
        w.wall(b, c - q, c + q, LOW, z0, d=0, **brick)
        w.wall(b, c - q, c + q, z1, HIGH, d=0, **brick)
        mids = [ROW(k) - S / 2 + 0.02 for k in range(12)]
        if i in single:
            w.boxes(b, [(c - 0.75, c + 0.75, ROW(k) - H / 2 - 0.14, ROW(k) - H / 2, 0, 0.1) for k in range(13)], **white)
            w.plate(fine, shapely.Polygon([(-0.1, 0), (0.1, 0), (0.15, 0.42), (-0.15, 0.42)]), 0.0, 0.07, at=[(c, ROW(k) + H / 2 + 0.05) for k in range(13)], **white)
            continue
        w.boxes(b, [(c - 1.3, c + 1.3, z - 0.31, z + 0.31, 0, 0.07) for z in mids], **white)
        frame = shapely.box(-1.3, -0.31, 1.3, 0.31).difference(shapely.box(-1.2, -0.21, 1.2, 0.21))
        w.plate(fine, frame, 0.07, 0.12, at=[(c, z) for z in mids], **white)
        reeds = shapely.union_all([shapely.box(q - 0.035, -0.19, q + 0.035, 0.19) for q in np.arange(-1.1, 1.15, 0.11) if abs(q) > 0.3])
        w.plate(fine, reeds, 0.07, 0.11, at=[(c, z) for z in mids], **white)
        disc = shapely.Point(0, 0).buffer(0.27, quad_segs=3)
        w.plate(fine, disc, 0.07, 0.17, at=[(c, z) for z in mids], **white)
        w.plate(fine, disc.difference(shapely.Point(0, 0).buffer(0.19, quad_segs=3)), 0.17, 0.21, at=[(c, z) for z in mids], **white)
        blocks = [(c + i * 1.47, z + j * 0.42) for z in mids for i in (-1, 1) for j in (-1, 1)] + [(c, z + j * 0.43) for z in mids for j in (-1, 1)]
        w.boxes(b, [(x - 0.13, x + 0.13, z - 0.12, z + 0.12, 0, 0.06) for x, z in blocks], color=WHITE, mat=PAINT)
        # Moulded brick frame round the whole bay, closed at the top.
        for d0, e in ((0.1, 0.0), (0.2, 0.17)):
            w.boxes(b, [(c - q - e - 0.17, c - q - e, LOW, HIGH - 0.55 + e, 0, d0), (c + q + e, c + q + e + 0.17, LOW, HIGH - 0.55 + e, 0, d0), (c - q - e, c + q + e, HIGH - 0.72 + e, HIGH - 0.55 + e, 0, d0)], skip="B", color=DEEP, mat=BRICK)
    edges = [(a, c) for a, c in zip([0.0] + [c + q for c, q in zip(at, halves)], [c - q for c, q in zip(at, halves)] + [w.length])]
    for i, (a, c) in enumerate(edges):
        x0, x1 = (w.over(0.3)[0] if i == 0 else a + (0.34 if i - 1 not in single else 0.0)), (c - (0.34 if i not in single and i < len(at) else 0.0) if i < len(at) else w.over(0.3)[1])
        w.wall(b, a if i else 0.0, c, LOW, HIGH, d=0.0, **brick)
        w.boxes(b, [(x0, x1, LOW, HIGH, 0, 0.3)], skip="TB", **brick)


def crown(b, fine, w, g, at, single, middle):
    """Terra cotta storey with paired consoles, the great cornice, a brick attic and a parapet with a cartouche."""
    white, brick = dict(color=WHITE, mat=CONCRETE), dict(color=BROWN, mat=BRICK)
    L, o = w.length, w.over
    w.moulds(b, *o(0.3), 57.0, [(0.0, 0), (0.42, 0.0), (0.42, 0.3), (0.6, 0.45), (0.6, 0.62), (0.1, 0.7)], **white)
    w.wall(b, 0, L, 57.4, 60.4, d=0.12, **white)
    w.boxes(b, [(o(0.12)[0], 0.0, 57.4, 60.4, 0, 0.12), (L, o(0.12)[1], 57.4, 60.4, 0, 0.12)], skip="TB", **white)
    scroll = [(0.12, 0.0), (0.4, 0.05), (0.46, 0.25), (0.36, 0.5), (0.4, 1.3), (0.62, 1.9), (1.02, 2.2), (1.12, 2.45), (1.12, 2.7), (0.12, 2.7)]
    piers = [0.55, *[(p + q) / 2 for p, q in zip(at, at[1:])], L - 0.55]
    for c in piers:
        for i in (-0.36, 0.36):
            w.moulds(b, c + i - 0.2, c + i + 0.2, 57.75, scroll, **white)
            w.boxes(fine, [(c + i - 0.05, c + i + 0.05, 58.1, 59.3, 0.3, 0.5)], skip="", **white)
            tip(fine, w, c + i, 57.95, 0.16, 0.12, 0.5, -0.45, lean=0.3, **white)
        w.boxes(b, [(c - 0.66, c + 0.66, 57.62, 57.8, 0.12, 0.62)], skip="", **white)
    for i, c in enumerate(at):
        spots = [c] if i in single else [c - OFF, c + OFF]
        for x in spots:
            w.wall(b, x - W / 2, x + W / 2, 58.02, 59.52, d=0.13, part=g["fit"], cols=1, rows=1, color=WHITE, mat=PAINT)
        for x in (c - 1.55, c, c + 1.55) if len(spots) == 2 else (c - 0.85, c + 0.85):  # leafy strips
            w.boxes(b, [(x - 0.17, x + 0.17, 57.75, 59.95, 0.12, 0.26)], skip="", **white)
            leaf = shapely.Polygon([(-0.12, 0.0), (0.0, -0.13), (0.12, 0.0), (0.0, 0.13)])
            w.plate(fine, leaf, 0.26, 0.32, at=[(x, z) for z in np.arange(57.95, 59.9, 0.24)], color=(204, 201, 190), mat=CONCRETE)
    # Cornice: coffered soffit, blocks, gutter.
    out = 1.36
    w.moulds(b, *o(0.12), 60.0, [(0.12, 0), (0.26, 0.05), (0.26, 0.2), (0.4, 0.3), (0.4, 0.42), (0.12, 0.42)], **white)
    w.moulds(b, *o(out), 60.42, [(0.12, 0.05), (1.16, 0.05), (1.16, 0.0), (1.22, 0.0), (1.22, 0.24), (1.36, 0.42), (1.36, 0.62), (0.0, 0.72)], **white)
    n = int(round(L / 0.76))
    x = (np.arange(n) + 0.5) * L / n
    w.boxes(b, [(q - 0.15, q + 0.15, 60.22, 60.48, 0.38, 1.08) for q in x], skip="", **white)
    # Attic.
    w.wall(b, 0, L, 61.0, 63.85, d=0.0, **brick)
    for i, c in enumerate(at):
        for q in ([c] if i in single else [c - OFF, c + OFF]):
            w.wall(b, q - W / 2, q + W / 2, 62.45, 63.65, d=0.02, part=g["fit"], cols=1, rows=1, color=(236, 236, 230), mat=PAINT)
            w.boxes(b, [(q - 0.62, q + 0.62, 62.32, 62.45, 0, 0.1)], **white)
    w.moulds(b, 0, L, 63.82, [(0, 0), (0.12, 0.02), (0.12, 0.26), (0, 0.32)], **white)
    w.wall(b, 0, L, 64.1, 64.5, d=0.0, **brick)
    w.moulds(b, 0, L, 64.46, [(0, 0), (0.1, 0.03), (0.1, 0.34), (0.3, 0.6), (0.42, 0.66), (0.42, 0.86), (0, 1.0)], **white)
    w.boxes(b, [(0, L, 65.4, 66.72, -0.4, -0.06)], skip="B", **brick)
    w.boxes(b, [(0, 0.95, 66.72, 66.88, -0.46, 0.0), (L - 0.95, L, 66.72, 66.88, -0.46, 0.0)], skip="", **white)
    w.boxes(b, [(0.95, L - 0.95, 66.72, 67.02, -0.4, -0.06)], skip="TB", **brick)
    w.boxes(b, [(0.95, L - 0.95, 67.02, 67.2, -0.46, 0.0)], skip="", **white)
    if middle is not None:
        shield = shapely.union_all([shapely.Point(0, 66.6).buffer(0.62, quad_segs=5), shapely.box(-0.6, 66.3, 0.6, 67.6)])
        leaves = shapely.union_all([shield.buffer(0.18, quad_segs=2), *[shapely.Point(i * 0.72, z).buffer(r, quad_segs=3) for i in (-1, 1) for z, r in ((67.55, 0.34), (66.9, 0.26), (66.2, 0.3), (65.75, 0.22))], shapely.box(-0.85, 67.6, 0.85, 67.95), shapely.box(-0.5, 67.95, 0.5, 68.2), shapely.Polygon([(-0.4, 66.0), (0.4, 66.0), (0.0, 65.3)])])
        w.plate(b, leaves, -0.3, 0.22, at=((middle, 0),), **white)
        w.plate(fine, shapely.Point(0, 66.75).buffer(0.5, quad_segs=5), 0.22, 0.36, at=((middle, 0),), **white)


def garland(b, fine, w, g, at, single):
    """Storey of terra cotta blocks with festoons over the windows and shields hanging on the piers."""
    white, orn = dict(color=BASE, mat=STONE), dict(color=(222, 218, 206), mat=CONCRETE)
    L, o = w.length, w.over
    w.boxes(b, [(*o(0.32), 10.2, 13.4, 0, 0.32)], skip="TB", **white)
    for i, c in enumerate(at):
        spots = [c] if i in single else [c - OFF, c + OFF]
        for x in spots:
            w.wall(b, x - W / 2, x + W / 2, 10.6, 12.4, d=0.33, part=g["tall"], cols=1, rows=1, color=(230, 226, 214), mat=PAINT)
        w.boxes(b, [(x - 0.62, x + 0.62, 10.46, 10.6, 0.32, 0.42) for x in spots], **orn)
        if i in single:
            continue
        t = np.linspace(0, np.pi, 9)
        for q in (-0.86, 0.86):
            p = [w.pts(c + q + 0.82 * np.cos(k), 12.98 - 0.3 * np.sin(k), 0.4) for k in t[::-1]]
            fine.tube(p, 0.13, sides=6, caps=True, **orn)
        w.plate(fine, shapely.Point(0, 0).buffer(0.2, quad_segs=2), 0.32, 0.56, at=[(c + q, 13.0) for q in (-1.7, 0, 1.7)], **orn)
    piers = [(p + q) / 2 for p, q in zip(at, at[1:])] + ([1.0, L - 1.0] if len(at) == 3 else [])
    drop = shapely.union_all([shapely.Point(0, 12.35).buffer(0.32, quad_segs=3), shapely.Polygon([(-0.3, 12.5), (0.3, 12.5), (0.36, 11.7), (0.0, 11.25), (-0.36, 11.7)]), shapely.box(-0.1, 10.75, 0.1, 11.4), shapely.Point(0, 10.9).buffer(0.2, quad_segs=2)])
    w.plate(b, drop, 0.32, 0.46, at=[(c, 0) for c in piers], **orn)
    w.plate(fine, shapely.Polygon([(-0.17, 12.3), (0.17, 12.3), (0.2, 11.85), (0.0, 11.55), (-0.2, 11.85)]), 0.46, 0.54, at=[(c, 0) for c in piers], **orn)
    w.moulds(b, *o(0.32), 13.3, [(0.32, 0), (0.4, 0.06), (0.4, 0.2), (0.56, 0.32), (0.56, 0.46), (0.3, 0.62)], **orn)


def base(b, fine, w, g, at, north):
    """Round arches between fluted pilasters, low windows above them, a dentil cornice."""
    white, orn = dict(color=BASE, mat=STONE), dict(color=(222, 218, 206), mat=CONCRETE)
    L, d, r, o = w.length, 0.3, 1.33, w.over
    lo, hi = o(d)
    p, q = w.plan(lo, d), w.plan(hi, d)
    low = -0.75 if north else 0.35
    holes = [arch_shape(c - lo, 2 * r, w.site.y(low), w.site.y(5.43), steps=14) for c in at]
    cut_wall(b, p, q, w.site.y(-1.8), w.site.y(5.9), holes, depth=0.55, behind=dict(part=g["hall"], cols=1, rows=1, color=(44, 44, 46), mat=PAINT), **white)
    holes = [shapely.box(c - lo - 1.06, w.site.y(6.58), c - lo + 1.06, w.site.y(8.52)) for c in at]
    cut_wall(b, p, q, w.site.y(5.9), w.site.y(8.9), holes, depth=0.4, behind=dict(part=g["mezz"], cols=1, rows=1, color=(222, 220, 212), mat=PAINT), **white)
    for c in at:
        w.boxes(b, [(c - 1.45, c + 1.45, 6.22, 6.52, d, d + 0.2)], skip="", **orn)
        bars = [(c + i * 0.62 - 0.05, c + i * 0.62 + 0.05, 6.6, 8.5, d - 0.4, d - 0.3) for i in (-1, 1)] + [(c - 1.06, c + 1.06, z, z + 0.09, d - 0.4, d - 0.31) for z in (6.95, 7.95)]
        w.boxes(fine, bars, color=(230, 228, 218), mat=PAINT)
        # Keystone: a mask over the arch.
        w.plate(b, shapely.Polygon([(-0.2, 5.4), (0.2, 5.4), (0.32, 6.15), (-0.32, 6.15)]), d, d + 0.22, at=((c, 0),), **orn)
        w.plate(fine, shapely.union_all([shapely.Point(0, 5.92).buffer(0.24, quad_segs=3), shapely.Point(0, 5.62).buffer(0.17, quad_segs=2)]), d + 0.22, d + 0.36, at=((c, 0),), **orn)
        ring = shapely.Point(0, 5.43 - r).buffer(r + 0.16, quad_segs=8).difference(shapely.Point(0, 5.43 - r).buffer(r + 0.02, quad_segs=8)).intersection(shapely.box(-3, 5.43 - r, 3, 9))
        w.plate(b, ring, d, d + 0.05, at=((c, 0),), **orn)
        if not north:
            w.boxes(b, [(c - r, c + r, 0.35, 0.9, d - 0.55, d - 0.35)], color=(50, 48, 46), mat=PAINT)
    # Pilasters with flutes; at the corner a flat strip stays free.
    mids = [(x + y) / 2 for x, y in zip(at, at[1:])]
    wide = [(c - 0.79, c + 0.79) for c in mids]
    ends = [(at[0] - r - 1.42, at[0] - r - 0.16), (at[-1] + r + 0.16, at[-1] + r + 1.42)]
    ends = [(max(lo + 0.1, a), c) if a < L / 2 else (a, min(hi - 0.1, c)) for a, c in ends]
    for a, c in wide + ends:
        w.boxes(b, [(a, c, 0.85, 8.45, d, d + 0.2)], skip="TB", **white)
        w.boxes(b, [(a - 0.07, c + 0.07, 0.45, 0.88, d, d + 0.28), (a - 0.12, c + 0.12, -1.8, 0.45, d, d + 0.33)], skip="B", color=FOOT if not north else BASE, mat=STONE)
        w.moulds(b, a - 0.02, c + 0.02, 8.4, [(d + 0.2, 0), (d + 0.24, 0.12), (d + 0.36, 0.3), (d + 0.36, 0.44), (d, 0.5)], **orn)
        n = max(4, int(round((c - a) / 0.2)))
        step = (c - a) / n
        w.boxes(fine, [(a + (k + 0.5) * step - 0.055, a + (k + 0.5) * step + 0.055, 1.05, 8.2, d + 0.195, d + 0.203) for k in range(n)], color=(168, 161, 146), mat=STONE)
    w.boxes(b, [(*o(d + 0.06), -1.8, 0.32, d, d + 0.06)] if not north else [], color=FOOT, mat=STONE)
    # Entablature.
    w.boxes(b, [(*o(d), 8.85, 10.3, 0.0, d + 0.14)], skip="TB", **white)
    w.moulds(b, *o(d + 0.14), 8.82, [(d + 0.14, 0), (d + 0.24, 0.04), (d + 0.24, 0.16), (d + 0.14, 0.2)], **orn)
    w.moulds(b, *o(0.95), 9.52, [(d + 0.14, 0), (0.62, 0.04), (0.62, 0.16), (0.86, 0.3), (0.95, 0.52), (0.95, 0.68), (0.0, 0.8)], **orn)
    n = int(L / 0.26)
    x = (np.arange(n) + 0.5) * L / n
    w.boxes(fine, [(k - 0.075, k + 0.075, 9.3, 9.54, d + 0.14, d + 0.28) for k in x], skip="", **orn)
    w.plate(fine, shapely.Point(0, 0).buffer(0.09, quad_segs=2), d + 0.14, d + 0.2, at=[(k, 9.16) for k in np.arange(0.4, L, 0.95)], **orn)


def entrances(b, fine, s, f, g):
    """Stair to the raised door on Second Street, the awning over the door on Madison Avenue."""
    w, d = f["E"], 0.63
    c = EAST[1]
    stone = dict(color=(186, 178, 162), mat=STONE)
    w.boxes(b, [(c - 1.75, c + 1.5, -1.8, 0.02, d, d + 1.55)], **stone)
    for k in range(6):
        w.boxes(b, [(c - 1.75 - 0.3 * (k + 1), c - 1.75 - 0.3 * k, -1.8, 0.02 - 0.17 * (k + 1), d, d + 1.55)], **stone)
    black = dict(color=(36, 36, 38), kind="bars")
    line = [(c - 3.55, -1.0), (c - 1.75, 0.02), (c + 1.45, 0.02)]
    railing(fine, [(*w.plan(x, d + 1.48), s.y(z)) for x, z in line], h=0.95, **black)
    railing(fine, [(*w.plan(c + 1.45, d + 1.48), s.y(0.02)), (*w.plan(c + 1.45, d + 0.05), s.y(0.02))], h=0.95, **black)
    w = f["N"]
    c = NORTH[4]
    awning(b, w.plan(c - 1.6, 0.34), w.plan(c + 1.6, 0.34), s.y(3.5), out=1.9, drop=0.8, color=(38, 40, 44), valance=0.3)


def rear(b, fine, s, f, g):
    """Party walls: brick with single windows, steel balconies on the west."""
    brick, white, steel = dict(color=(150, 109, 91), mat=BRICK), dict(color=WHITE, mat=CONCRETE), dict(color=(44, 46, 48), mat=METAL)
    lo, hi = ROW(12) - S / 2, ROW(0) + S / 2
    w = f["W"]                       # left end is the north corner
    at = lambda v: V1 - v
    m = at(-3.0)
    door = at(4.6)
    for a, c, part, n in ((0.0, door - 1.2, None, 1), (door - 1.2, door + 1.2, "door", 1), (door + 1.2, m - 1.1, None, 1), (m - 1.1, m + 1.1, "one", 1), (m + 1.1, w.length, None, 1)):
        w.wall(b, a, c, -1.5, lo, **brick)
        w.wall(b, a, c, lo, hi, **brick, **(dict(part=g[part], cols=n, rows=13) if part else {}))
        w.wall(b, a, c, hi, 67.0, **brick)
    for z in (57.0, 60.7, 64.5):
        w.boxes(b, [(0.0, w.length, z, z + 0.6, 0, 0.16)], skip="", **white)
    for z in (58.8, 62.9):
        w.wall(b, m - W / 2, m + W / 2, z - 0.75, z + 0.75, d=0.02, part=g["fit"], cols=1, rows=1, color=WHITE, mat=PAINT)
        w.wall(b, door - 1.05, door + 1.05, z - 1.3, z + 1.0, d=0.02, color=(40, 42, 46), mat=GLASS)
    levels = [ROW(k) - S / 2 + 0.15 for k in range(13)] + [57.4, 61.5]
    for z in levels:
        w.boxes(b, [(at(7.5), at(1.6), z - 0.16, z, 0, 1.95)], skip="", **steel)
        ends = [(at(7.45), 0.05), (at(7.45), 1.9), (at(1.65), 1.9), (at(1.65), 0.05)]
        railing(fine, [(*w.plan(x, d), s.y(z)) for x, d in ends], h=1.05, kind="bars", color=(40, 42, 44), post=1.4, step=0.16)
        for x in (at(7.3), at(1.8)):
            fine.beam(w.pts(x, z - 0.1, 1.8), w.pts(x, z - 1.3, 0.05), 0.08, 0.08, **steel)
    w = f["S"]                       # assumed: single windows, sparse
    for a, c, part in ((0.0, 5.0, None), (5.0, 7.2, "one"), (7.2, 14.4, None), (14.4, 16.6, "one"), (16.6, w.length, None)):
        w.wall(b, a, c, -1.5, lo, **brick)
        w.wall(b, a, c, lo, hi, **brick, **(dict(part=g[part], cols=1, rows=13) if part else {}))
        w.wall(b, a, c, hi, 67.0, **brick)
    w.boxes(b, [(0, w.length, z, z + 0.5, 0, 0.12) for z in (57.0, 60.7, 64.5)], skip="", **white)


def roof(b, fine, s):
    brick, white = dict(color=(150, 109, 91), mat=BRICK), dict(color=WHITE, mat=CONCRETE)
    deck(b, s, [(U0, V0), (U1, V0), (U1, V1), (U0, V1)], 65.8, color=(168, 166, 160))
    s.box(b, -11.15, -7.6, -1.1, 1.7, 65.8, 72.45, **brick)
    s.box(b, -11.25, -7.7, -1.0, 1.8, 72.45, 72.75, skip=(), **white)
    s.box(b, -10.6, -5.0, -7.8, -2.2, 72.75, 74.0, color=(150, 150, 146), mat=PAINT)
    for z in (68.6, 71.0):  # dark steel frame beside the penthouse
        s.box(b, -11.1, 1.9, -7.2, 6.6, z, z + 0.2, skip=(), color=(46, 48, 50), mat=METAL)
    for u, v in ((-11.0, 2.0), (-7.4, 2.0), (-11.0, 6.4), (-7.4, 6.4)):
        s.box(b, u - 0.1, v - 0.1, u + 0.1, v + 0.1, 65.8, 71.0, color=(46, 48, 50), mat=METAL)
    equipment(fine, s.rect(0.5, -6.5, 10.5, 5.5), s.y(65.8), seed=127, density=2.2, big=False)


def build(b, fine, origin):
    s = Site("goodwyn", origin)
    s.start(b, fine)
    g = windows(b)
    f = s.faces(U0, V0, U1, V1)
    for side, at, single, mid, ends in (("E", EAST, (), 7.8, (0, 1)), ("N", NORTH, (0, 4), 11.85, (1, 0))):
        # Layers in front of the wall meet at the street corner and stop flush with the party walls.
        f[side].over = lambda d, w=f[side], ends=ends: (-d * ends[0], w.length + d * ends[1])
        shaft(b, fine, f[side], g, at, single)
        crown(b, fine, f[side], g, at, single, mid)
        garland(b, fine, f[side], g, at, single)
        base(b, fine, f[side], g, at, side == "N")
    entrances(b, fine, s, f, g)
    rear(b, fine, s, f, g)
    roof(b, fine, s)
    ring = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
    detail = "1909, George Mahan, 18 stories, built for the Central Bank and Trust Company. Now condominiums, 127 Madison Avenue."
    return [s.place("Goodwyn building", detail, ring, 67.5)], [s.world.ring(*ring)]
