"""Goodwyn building, 1909: red brick between white terra cotta at the foot and under a heavy cornice, 127 Madison Avenue.

Rows and bays are measured in a street photograph of 2023 fitted to the window grid (error under 2 pixels), the west side in
a drone photograph of 2026, plan and roof from lidar. The south side and the lowest balconies are assumed.
"""
import numpy as np
import shapely

from arch import arch_shape, awning, cut_wall, hip, railing, stairs
from mesh_format import BRICK, CONCRETE, FLATS, PAINT, STONE

from .parts import Site, deck, parapet, tip

BROWN, DEEP, WHITE, BASE, FOOT = (139, 105, 90), (120, 89, 77), (222, 220, 211), (216, 210, 195), (176, 168, 154)
S, ROW0 = 3.325, 54.9
ROW = lambda k: ROW0 - k * S   # 13 rows of windows in the brick, middle heights from the top
U0, V0, U1, V1 = -10.9, -8.0, 11.95, 7.35
EAST = [3.25, 7.68, 12.1]
NORTH = [2.56, 6.99, 11.42, 15.85, 20.28]
W, H, OFF = 1.04, 1.9, 0.775
LOW, HIGH = 13.9, 57.0         # brick shaft


def windows(b):
    kw = dict(frame=(236, 236, 230), glass=(28, 29, 31), blinds=0.65, use=FLATS, bar=0.05, recess=0.24)
    dark = dict(frame=(40, 40, 42), glass=(30, 30, 32), bar=0.05, recess=0.05)
    return {
        "pair": b.glazing(bay=2 * OFF, storey=S, w=W, h=H, mull=(0, H / 2), seed=0.11, **kw),
        "one": b.glazing(bay=2.2, storey=S, w=W, h=H, mull=(0, H / 2), seed=0.13, **kw),
        "fit": b.glazing(bay=W, storey=1.5, w=W - 0.02, h=1.48, mull=(0, 0.74), seed=0.15, **{**kw, "recess": 0.14}),
        "tall": b.glazing(bay=W, storey=1.8, w=W - 0.02, h=1.78, mull=(0, 0.89), seed=0.16, **{**kw, "recess": 0.14}),
        "back": b.glazing(bay=1.4, storey=S, w=1.07, h=2.05, mull=(0, 1.02), seed=0.23, **{**kw, "blinds": 0.35}),
        "glazed": b.glazing(bay=1.9, storey=6.6, w=1.84, h=6.5, mull=(0.95, 2.2), blinds=0.1, seed=0.29, use=FLATS, **dark),
        "terrace": b.glazing(bay=0.81, storey=2.6, w=0.66, h=2.6, blinds=0.3, seed=0.27, use=FLATS, **{**dark, "frame": (226, 226, 220), "bar": 0.03}),
        "mezz": b.glazing(bay=2.1, storey=1.95, w=2.08, h=1.92, mull=(0, 0), seed=0.17, **{**kw, "recess": 0.05, "blinds": 0.3}),
        "hall": b.glazing(bay=2.66, storey=6.2, w=2.6, h=6.1, mull=(1.3, 2.3), blinds=0.0, seed=0.19, use=FLATS, level=0.03, **dark),
        "door": b.glazing(bay=2.02, storey=S, w=1.86, h=2.5, mull=(0.93, 0), seed=0.21, blinds=0.12, use=FLATS, **{**dark, "frame": (166, 163, 156), "bar": 0.07}),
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
    w.wall(b, 0.4, L - 0.4, 57.4, 60.4, d=0.12, **white)
    w.boxes(b, [(o(0.12)[0], 0.4, 57.4, 60.4, 0, 0.12), (L - 0.4, o(0.12)[1], 57.4, 60.4, 0, 0.12)], skip="TB", **brick)  # the corners stay brick
    scroll = [(0.12, 0.0), (0.4, 0.05), (0.46, 0.25), (0.36, 0.5), (0.4, 1.3), (0.62, 1.9), (1.02, 2.2), (1.12, 2.45), (1.12, 2.7), (0.12, 2.7)]
    piers = [0.88, *[(p + q) / 2 for p, q in zip(at, at[1:])], L - 0.88]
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
    n = int(round(L / 0.76))
    x = (np.arange(n) + 0.5) * L / n
    w.boxes(b, [(q - 0.15, q + 0.15, 60.22, 60.48, 0.38, 0.86) for q in x], skip="", **white)
    # Attic.
    w.wall(b, 0, L, 61.0, 64.2, d=0.0, **brick)
    for i, c in enumerate(at):
        for q in ([c] if i in single else [c - OFF, c + OFF]):
            w.wall(b, q - W / 2, q + W / 2, 61.95, 63.75, d=0.02, part=g["tall"], cols=1, rows=1, color=(236, 236, 230), mat=PAINT)
            w.boxes(b, [(q - 0.62, q + 0.62, 61.82, 61.95, 0, 0.1)], **white)
    for a, z in ((0.0, 66.62), (0.5, 66.83), (1.45, 67.12)):  # brick parapet, its coping steps up twice from each corner
        ends = [(a, min(a + 0.95, 1.45)), (L - min(a + 0.95, 1.45), L - a)] if a == 0.5 else [(0, 0.5), (L - 0.5, L)] if not a else [(a, L - a)]
        w.boxes(b, [(x0, x1, 65.3, z, -0.4, -0.06) for x0, x1 in ends], skip="B", back=True, **brick)
        w.boxes(b, [(x0, x1, z, z + 0.2, -0.46, 0.0) for x0, x1 in ends], skip="", back=True, **white)
    if middle is not None:
        half = [(0.0, 65.28), (0.16, 65.5), (0.34, 65.42), (0.42, 65.68), (0.66, 65.78), (0.8, 66.1), (0.74, 66.5), (0.86, 66.85), (0.8, 67.15), (0.9, 67.35), (0.82, 67.6), (0.62, 67.66), (0.62, 67.86), (0.4, 67.86), (0.4, 68.0)]
        frame = shapely.Polygon(half + [(-x, z) for x, z in half[::-1]])
        oval = shapely.Polygon([(0.5 * np.cos(q), 66.6 + 0.66 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 18, endpoint=False)])
        w.plate(b, frame, -0.3, 0.14, at=((middle, 0),), **white)
        w.boxes(b, [(middle - 0.7, middle + 0.7, 65.8, 67.8, -0.5, -0.3)], back=True, **white)
        w.plate(fine, oval, 0.14, 0.24, at=((middle, 0),), **white)
        w.plate(fine, oval.buffer(0.12, quad_segs=2).difference(oval), 0.14, 0.34, at=((middle, 0),), **white)
        w.boxes(fine, [(middle - 0.58, middle + 0.58, 67.38, 67.56, 0.14, 0.3)], skip="", **white)
        for i in (-1, 1):  # scrolls at the shoulders
            w.plate(fine, shapely.Point(i * 0.68, 67.32).buffer(0.17, quad_segs=3), 0.14, 0.3, at=((middle, 0),), **white)
            w.plate(fine, shapely.Point(i * 0.62, 65.98).buffer(0.14, quad_segs=3), 0.14, 0.27, at=((middle, 0),), **white)


def belts(b, s):
    """Everything that runs level round the street corner, from the shopfronts to the coping under the parapet."""
    path = [(U1, V0), (U1, V1), (U0, V1)]
    white, orn = dict(color=WHITE, mat=CONCRETE), dict(color=(222, 218, 206), mat=CONCRETE)
    s.mould(b, path, 8.82, [(0.44, 0), (0.54, 0.04), (0.54, 0.16), (0.44, 0.2)], **orn)
    s.mould(b, path, 9.52, [(0.44, 0), (0.62, 0.04), (0.62, 0.16), (0.86, 0.3), (0.95, 0.52), (0.95, 0.68), (0.0, 0.8)], **orn)
    s.mould(b, path, 13.3, [(0.32, 0), (0.4, 0.06), (0.4, 0.2), (0.56, 0.32), (0.56, 0.46), (0.3, 0.62)], **orn)
    s.mould(b, path, 57.0, [(0.0, 0), (0.42, 0.0), (0.42, 0.3), (0.6, 0.45), (0.6, 0.62), (0.1, 0.7)], **white)
    s.mould(b, path, 60.0, [(0.12, 0), (0.26, 0.05), (0.26, 0.2), (0.4, 0.3), (0.4, 0.42), (0.12, 0.42)], **white)
    s.mould(b, path, 60.42, [(0.12, 0.05), (0.92, 0.05), (0.92, 0.0), (0.98, 0.0), (0.98, 0.24), (1.1, 0.42), (1.1, 0.62), (0.0, 0.72)], **white)
    s.mould(b, path, 64.15, [(0, 0), (0.13, 0.02), (0.13, 0.4), (0.07, 0.46), (0.12, 0.6), (0.3, 0.8), (0.44, 0.84), (0.44, 1.1), (0, 1.2)], **white)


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


def base(b, fine, w, g, at, north):
    """Round arches between fluted pilasters, low windows above them, a dentil cornice."""
    white, orn = dict(color=BASE, mat=STONE), dict(color=(222, 218, 206), mat=CONCRETE)
    L, d, r, o = w.length, 0.3, 1.3, w.over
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
        ring = shapely.Point(0, 5.43 - r).buffer(r + 0.14, quad_segs=8).difference(shapely.Point(0, 5.43 - r).buffer(r + 0.02, quad_segs=8)).intersection(shapely.box(-3, 5.43 - r, 3, 9))
        w.plate(b, ring, d, d + 0.05, at=((c, 0),), **orn)
        if not north:
            w.boxes(b, [(c - r, c + r, 0.35, 0.9, d - 0.55, d - 0.35)], color=(50, 48, 46), mat=PAINT)
    # Pilasters with flutes; at the corner a flat strip stays free.
    mids = [(x + y) / 2 for x, y in zip(at, at[1:])]
    wide = [(c - 0.75, c + 0.75) for c in mids]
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
    w.boxes(b, [(lo, hi, -1.8, 8.9, -0.02, d)], skip="FTB", **white)   # the dressed front is closed at its ends
    # Entablature.
    w.boxes(b, [(*o(d), 8.85, 10.3, 0.0, d + 0.14)], skip="TB", **white)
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
    """The west side with its new balconies, seen over the roof of the Exchange garage, and the plain south wall."""
    brick, white = dict(color=(142, 106, 90), mat=BRICK), dict(color=WHITE, mat=CONCRETE)
    w, rise = f["W"], 0.4            # left end is the north corner; its windows sit a little higher than those of the fronts
    lo, hi = ROW(12) - S / 2 + rise, ROW(0) + S / 2 + rise
    door, one = (1.88, 5.92), (10.18, 11.58)
    for a, c, part, n in ((0.0, door[0], None, 1), (*door, "door", 2), (door[1], one[0], None, 1), (*one, "back", 1), (one[1], w.length, None, 1)):
        w.wall(b, a, c, -1.5, lo, **brick)
        w.wall(b, a, c, lo, hi, **brick, **(dict(part=g[part], cols=n, rows=13) if part else {}))
        w.wall(b, a, c, hi, 65.8, **brick)
    w.boxes(b, [(0.0, w.length, 64.25, 64.8, 0, 0.14), (0.0, w.length, 65.25, 65.8, 0, 0.18), (7.05, w.length, 60.5, 61.05, 0, 0.14), (7.05, w.length, 56.95, 57.85, 0, 0.14)], skip="", **white)
    mid = sum(one) / 2
    for z in (59.1, 62.96):
        w.wall(b, mid - W / 2, mid + W / 2, z - 0.9, z + 0.9, d=0.02, part=g["tall"], cols=1, rows=1, color=WHITE, mat=PAINT)
    w.wall(b, *door, 57.0, 59.6, d=0.02, part=g["door"], cols=2, rows=1, color=WHITE, mat=PAINT)
    w.wall(b, *door, 60.95, 63.55, d=0.02, part=g["terrace"], cols=5, rows=1, color=WHITE, mat=PAINT)
    a, c = 0.6, 7.05
    levels = [ROW(k) + rise - 1.68 for k in range(13)] + [57.0, 60.95]
    w.boxes(b, [(a, c, z - 0.28, z, 0, 1.8) for z in levels], skip="", color=(134, 122, 111), mat=PAINT)
    # The balconies keep the wall beside their doors in the shade. From afar no shadow tells of it, so it is darker there.
    for p, q in ((a, door[0]), (door[1], c)):
        w.wall(b, p, q, levels[12], hi, d=0.012, color=(64, 50, 45), mat=BRICK)
        w.wall(fine, p, q, levels[12], hi, d=0.024, **brick)
    for z in levels:
        ends = [(a + 0.05, 0.05), (a + 0.05, 1.74), (c - 0.05, 1.74), (c - 0.05, 0.05)]
        railing(fine, [(*w.plan(x, d), s.y(z)) for x, d in ends], h=1.05, kind="bars", color=(52, 52, 54), post=2.2, step=0.17)
    w = f["S"]                       # assumed: single windows, sparse; an open stair climbs to the roof behind its top
    lo, hi = ROW(12) - S / 2, ROW(0) + S / 2
    for a, c, part in ((0.0, 5.0, None), (5.0, 7.2, "one"), (7.2, 14.4, None), (14.4, 16.6, "one"), (16.6, w.length, None)):
        w.wall(b, a, c, -1.5, lo, **brick)
        w.wall(b, a, c, lo, hi, **brick, **(dict(part=g[part], cols=1, rows=13) if part else {}))
        w.wall(b, a, c, hi, 65.8, **brick)
    w.boxes(b, [(0, w.length, z, z + 0.5, 0, 0.12) for z in (57.0, 60.5, 65.25)], skip="", **white)


def roof(b, fine, s, g):
    """Flat roof, the brick penthouse flush with the west wall and glazed to the north, and the open escape stair beside it."""
    brick, white, grey = dict(color=(149, 109, 91), mat=BRICK), dict(color=WHITE, mat=CONCRETE), dict(color=(150, 148, 142), mat=CONCRETE)
    z0, z1, foot = 65.8, 72.4, 61.0
    x0, x1, y1 = -5.4, -0.3, -6.0     # the stair well, open to the sky along the south wall
    plan = s.polygon((U0, V0), (U1 - 0.3, V0), (U1 - 0.3, V1 - 0.3), (U0, V1 - 0.3)).difference(s.polygon((x0, V0 + 0.2), (x1, V0 + 0.2), (x1, y1), (x0, y1)))
    s.prism(b, plan, z0 - 0.05, z0, color=(168, 166, 160), mat=CONCRETE)
    s.prism(b, s.polygon((x0, V0), (x1, V0), (x1, y1), (x0, y1)), foot - 0.05, foot, ao=0.6, **grey)
    for a, c in (((x0, y1), (x1, y1)), ((x1, y1), (x1, V0)), ((x0, V0), (x0, y1)), ((x1, V0 + 0.2), (x0, V0 + 0.2))):
        w = s.face(a, c)
        w.wall(b, 0, w.length, foot, z0, ao=0.75, **brick)
    s.box(b, x0, V0 + 0.2, x0 + 0.9, y1, 63.05, 63.2, skip=(), **grey)
    stairs(fine, s.f(x0 + 0.9, -7.2), s.f(x1, -7.2), s.y(63.2), s.y(z0), 1.1, **grey)
    stairs(fine, s.f(x1 - 0.8, -6.45), s.f(x0 + 0.9, -6.45), s.y(foot), s.y(63.2), 0.85, **grey)
    house = [(U0, V0), (x0, V0), (x0, y1), (-1.5, y1), (-1.5, 0.9), (U0, 0.9)]
    deck(b, s, house, z1, color=(196, 194, 186))
    parapet(b, s, house, z1, 0.65, thick=0.3, **brick)
    for a, c in zip(house, house[1:] + house[:1]):
        w = s.face(a, c)
        split = a[0] == U0 and c[0] == U0  # the west wall is greyer up to the height of the old roof edge
        w.wall(b, 0, w.length, z0 + 2.3 * split, z1 + 0.65, **brick)
        if split:
            w.wall(b, 0, w.length, z0, z0 + 2.3, color=(152, 121, 110), mat=BRICK)
    s.face((-1.5, 0.9), (U0, 0.9)).wall(b, 0.1, 9.3, z0, z1, d=0.03, part=g["glazed"], cols=5, rows=1, color=(42, 42, 44), mat=PAINT)
    for u, v, r, h in ((-8.6, -1.2, 0.45, 1.5), (-6.4, -2.4, 0.45, 1.5), (-3.4, -0.9, 0.35, 1.2), (-4.4, -3.6, 0.5, 1.3)):  # white vents
        fine.lathe([(r, 0), (r, h - 0.3), (r + 0.12, h - 0.25), (0.0, h)], center=s.at(u, v, z1), sides=10, color=(222, 222, 216), mat=PAINT)
    # A skylight on its curb and two round vents, where laser returns and the aerial image of June 2025 agree.
    s.box(b, 7.4, -2.6, 10.6, 3.2, z0, z0 + 0.95, color=(170, 172, 168), mat=PAINT)
    s.box(b, 8.05, -1.0, 9.95, 2.3, z0 + 0.95, z0 + 1.2, color=(150, 188, 194), mat=PAINT)
    for v in (0.5, 4.5):
        b.lathe([(0.42, 0), (0.42, 0.5), (0.72, 0.55), (0.72, 0.85), (0.0, 0.95)], center=s.at(4.6, v, z0), sides=12, color=(218, 216, 208), mat=PAINT)
    # Cream shade over the terrace, in the photograph of 2026.
    cream = dict(color=(222, 208, 176), mat=PAINT)
    s.box(b, -8.0, 2.6, -2.2, 5.9, 67.45, 67.8, skip=("+y",), **cream)
    hip(b, s.rect(-8.0, 2.6, -2.2, 5.9), s.y(67.8), 0.55, over=0.0, **cream)
    for u, v in ((-7.8, 2.8), (-2.4, 2.8), (-7.8, 5.7), (-2.4, 5.7)):
        s.box(fine, u - 0.05, v - 0.05, u + 0.05, v + 0.05, z0, 67.5, color=(212, 204, 186), mat=PAINT)


def build(b, fine, origin):
    s = Site("goodwyn", origin)
    s.start(b, fine)
    g = windows(b)
    f = s.faces(U0, V0, U1, V1)
    for side, at, single, mid, ends in (("E", EAST, (), EAST[1], (0, 1)), ("N", NORTH, (0, 4), NORTH[2], (1, 0))):
        # Layers in front of the wall meet at the street corner and stop flush with the party walls.
        f[side].over = lambda d, w=f[side], ends=ends: (-d * ends[0], w.length + d * ends[1])
        shaft(b, fine, f[side], g, at, single)
        crown(b, fine, f[side], g, at, single, mid)
        garland(b, fine, f[side], g, at, single)
        base(b, fine, f[side], g, at, side == "N")
    belts(b, s)
    entrances(b, fine, s, f, g)
    rear(b, fine, s, f, g)
    roof(b, fine, s, g)
    ring = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
    detail = "1909, George Mahan, 18 stories, built for the Central Bank and Trust Company. Now condominiums, 127 Madison Avenue."
    return [s.place("Goodwyn building", detail, ring, 73.0)], [s.world.ring(*ring)]
