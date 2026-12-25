"""Victorian Village on Adams Avenue: four houses of the 1840s to 1880s, set out from photographs, the 2017 survey and, for
the James Lee House, the measured drawings of the Historic American Buildings Survey."""
import numpy as np
import shapely

import planting
from kit import *  # noqa: F403

STREET = -16.7  # Adams Avenue runs downhill to the west at this angle


def windows(b, frame, glass=(26, 32, 36), blinds=0.6, seed=0.3, **over):
    """Tall sash windows with a round head or a flat one, one to a panel."""
    kw = dict(recess=0.16, bar=0.045, frame=frame, glass=glass, mirror=0.12, blinds=blinds, use=CIVIC, level=0.012, cool=0.0, seed=seed) | over

    def make(w, h, arch=0.0, mull=None):
        return b.glazing(bay=w + 0.04, storey=h + 0.04, w=w, h=h, arch=arch, mull=mull or (0, h * 0.5), **kw)

    return make


def pane(b, face, s, y, w, h, part, **kw):
    """One window as a panel just in front of the wall: s is its middle, y its sill."""
    a, c = face.span(s - w / 2 - 0.02, s + w / 2 + 0.02, 0.02)
    return front(b, [a, c], y - 0.02, y + h + 0.02, part=part, rows=1, cols=1, **(face.skin | kw))


def block(b, F, u0, v0, u1, v1, y0, y1, sides="senw", **kw):
    """Plain walls of a rectangular part; sides that touch another part are left out."""
    r = {"s": ((u0, v0), (u1, v0)), "e": ((u1, v0), (u1, v1)), "n": ((u1, v1), (u0, v1)), "w": ((u0, v1), (u0, v0))}
    for k in sides:
        front(b, [F(*p) for p in r[k]], y0, y1, **kw)


def porch(b, f, F, line, posts, floor, y1, stone, trim, skirt, arch=True, slim=0.2, rail=True, pierced=False, bow=None, high=0.86, vases=False):
    """Open verandah: line is its outer edge (left to right from outside), posts the distances along it that carry columns.

    pierced: solid panels with a row of quatrefoils between the columns instead of balusters. bow: rise of round arches that
    spring from the capitals; high: height of the rail; vases: turned balusters.
    """
    p = [F(*q) for q in line]
    d = length(p)
    front(b, p, floor - 3.0, floor, **skirt)
    ledge(b, p, floor - 0.12, floor + 0.05, 0.1, **trim)
    ledge(b, p, y1 - 0.75, y1 - 0.25, 0.0, 0.3, **trim)
    ledge(b, p, y1 - 0.25, y1, 0.38, **trim)
    for s in posts:
        q, t = along(p, float(np.clip(s, 0.12, d - 0.12)))
        q = q - out_of(t) * 0.2
        yaw = -float(np.arctan2(t[1], t[0]))
        b.box(up(q, (floor + y1 - 0.7) / 2), (slim, y1 - 0.7 - floor, slim), yaw=yaw, **trim)
        bands = ((y1 - 0.85 - bow, slim + 0.16), (y1 - 0.72 - bow, slim + 0.24)) if bow else ((floor + 1.05, slim + 0.1), (y1 - 1.35, slim + 0.14), (y1 - 0.85, slim + 0.2))
        for h, w in ((floor + 0.45, slim + 0.12), *bands):
            f.box(up(q, h), (w, 0.14 if h > floor + 1.2 else 0.2, w), yaw=yaw, **trim)
    order = sorted(posts)
    for s0, s1 in zip(order, order[1:]):
        a, t0 = along(p, float(np.clip(s0 + 0.1, 0, d - 1e-3)))
        c, t1 = along(p, float(np.clip(s1 - 0.1, 0, d - 1e-3)))
        if t0 @ t1 < 0.9 or s1 - s0 < 0.8:
            continue
        w = float(np.hypot(*(c - a)))
        a, c = a - out_of(t0) * 0.14, c - out_of(t0) * 0.14
        right = (t0[0], 0, -t0[1])
        if arch:
            rise = bow or min(0.75, w * 0.32)
            head = shapely.box(0, 0, w, rise + 0.12).difference(shapely.affinity.scale(shapely.Point(w / 2, 0).buffer(1, quad_segs=6), w / 2 - 0.02, rise))
            plate(b, head, up(a, y1 - 0.75 - rise), right, depth=0.1, **trim)
            if bow:
                f.box(up((a + c) / 2 + out_of(t0) * 0.08, y1 - 0.68), (0.2, 0.34, 0.16), yaw=-float(np.arctan2(t0[1], t0[0])), **trim)
        if pierced:
            yaw = -float(np.arctan2(t0[1], t0[0]))
            b.box(up((a + c) / 2, floor + 0.49), (w, 0.84, 0.09), yaw=yaw, **trim)
            b.beam(up(a, floor + 0.94), up(c, floor + 0.94), 0.17, 0.08, **trim)
            n = max(1, int(round(w / 0.4)))
            for k in range(n):
                m = a + (c - a) * (k + 0.5) / n + out_of(t0) * 0.05
                for x, z in ((0, 0.12), (0.1, 0), (0, -0.12), (-0.1, 0)):
                    f.flat([up(m + t0 * (x + i), floor + 0.5 + z + j) for i, j in ((0, -0.065), (0.055, 0), (0, 0.065), (-0.055, 0))], [(0, 1, 2, 3)], color=(82, 72, 68), mat=MATTE, ao=0.4)
        elif rail and not any(q0 < (s0 + s1) / 2 < q1 for q0, q1 in (rail if isinstance(rail, (list, tuple)) else ())):
            for h in (0.14, high):
                b.beam(up(a, floor + h), up(c, floor + h), 0.12, 0.1, **trim)
            n = max(2, int(w / (0.24 if vases else 0.2)))
            tall = high - 0.22
            for k in range(n):
                q = a + (c - a) * (k + 0.5) / n
                if vases:
                    f.lathe([(0.035, 0.0), (0.075, 0.28 * tall), (0.03, 0.62 * tall), (0.045, 0.8 * tall), (0.04, tall)], center=up(q, floor + 0.17), sides=6, **trim)
                else:
                    f.box(up(q, floor + high / 2 + 0.07), (0.09, tall, 0.09), yaw=-float(np.arctan2(t0[1], t0[0])), **trim)


def lattice(b, f, F, line, posts, y0, y1, stone, color=(76, 86, 102)):
    """Painted lattice under the edge of a porch, between stone piers below its columns."""
    p = [F(*q) for q in line]
    d = length(p)
    order = sorted(posts)
    for s in order:
        q, t = along(p, float(np.clip(s, 0.3, d - 0.3)))
        b.box(up(q - out_of(t) * 0.17, (y0 + y1) / 2), (0.52, y1 - y0, 0.44), yaw=-float(np.arctan2(t[1], t[0])), **stone)
    for s0, s1 in zip(order, order[1:]):
        a, t0 = along(p, s0 + 0.05)
        c, t1 = along(p, min(s1, d) - 0.05)
        if t0 @ t1 < 0.9 or s1 - s0 < 0.8:
            continue
        a, c = a + out_of(t0) * 0.02, c + out_of(t0) * 0.02
        w, h = float(np.hypot(*(c - a))) * 4.4, (y1 - y0) * 4.4
        f.add([up(a, y0), up(c, y0), up(c, y1), up(a, y1)], np.tile(up(out_of(t0), 0.0), (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (w, 0), (w, h), (0, h)], color=color, mat=LATTICE)


def steps(b, F, u, v, w, rise, ground, n, stone, cheeks=True, run=0.32):
    """Stone steps in front of a door, going down to the south, between low cheeks."""
    for k in range(n):
        y = ground + rise * (n - k) / n
        b.box(F.at(u, v - run * (k + 0.5), (y + ground - 0.6) / 2), (w, y - ground + 0.6, run), yaw=F.heading, **stone)
    if cheeks:
        for s in (-1, 1):
            b.box(F.at(u + s * (w / 2 + 0.28), v - run * n * 0.32, ground + rise * 0.36), (0.55, rise * 0.95, run * n * 0.62), yaw=F.heading, **stone)
            b.box(F.at(u + s * (w / 2 + 0.28), v - run * n * 0.85, ground + rise * 0.18), (0.62, rise * 0.62, 0.62), yaw=F.heading, **stone)


def quoins(b, face, s0, s1, y0, y1, out, step=0.62, **kw):
    """Corner of dressed blocks: a flat pier whose joints are cut as gaps between the blocks."""
    n = max(1, int(round((y1 - y0) / step)))
    face.pier(b, s0, s1, y0, y1, out * 0.55, **(kw | {"ao": 0.75}))
    for k in range(n):
        a = y0 + (y1 - y0) * k / n
        face.pier(b, s0 - 0.02, s1 + 0.02, a + 0.04, a + (y1 - y0) / n - 0.04, out, **kw)


def chimney(b, F, u, v, y0, y1, w=0.9, d=0.6, color=(150, 98, 80), cap=(196, 182, 160)):
    b.box(F.at(u, v, (y0 + y1) / 2), (w, y1 - y0, d), yaw=F.heading, color=color, mat=BRICK)
    b.box(F.at(u, v, y1 + 0.1), (w + 0.25, 0.3, d + 0.25), yaw=F.heading, color=cap, mat=STONE)
    b.box(F.at(u, v, y1 - 0.55), (w + 0.14, 0.16, d + 0.14), yaw=F.heading, color=cap, mat=STONE)


def woodruff(S):
    """Woodruff-Fontaine House, 1870-71: red brick between tan stone corners, white mansards with rose-coloured flowers."""
    F = S.frame(2016.5, -12.5, STREET)
    g = level(81.3)
    b, f = S.on(g)
    y = lambda k: g + k
    brick = {"color": (166, 110, 90), "mat": BRICK}
    stone = {"color": (186, 162, 134), "mat": STONE}
    trim = {"color": (226, 219, 206), "mat": PAINT}
    slate = {"color": (184, 187, 185), "mat": MATTE}
    clay = {"color": (142, 58, 40), "mat": MATTE}
    win = windows(b, (228, 224, 212), seed=0.41)
    tall, dormer = win(0.95, 2.7, 1.0), win(0.85, 1.7, 1.0)
    # Body, rear wing and the two-storey bay on the east side.
    front(b, [F(-8.3, -5.6), F(-8.3, 6.2)][::-1], g - 1.5, y(10.6), **brick)
    block(b, F, -8.3, -5.6, -2.2, 6.2, g - 1.5, y(10.6), "s", **brick)
    block(b, F, 2.2, -6.6, 8.4, 6.2, g - 1.5, y(10.6), "sen", **brick)
    block(b, F, -8.3, -5.6, 2.2, 6.2, g - 1.5, y(10.6), "n", **brick)
    block(b, F, -6.0, 6.2, 7.4, 11.0, g - 1.5, y(8.6), "enw", **brick)
    block(b, F, -0.8, 11.0, 6.6, 15.0, g - 1.5, y(8.6), "enw", **brick)
    red = {"color": (150, 54, 50), "mat": CORRUGATED}
    slopes(b, F.rect(-6.3, 6.1, 7.7, 11.3), y(8.6), y(9.9), 2.2, **red)
    slopes(b, F.rect(-1.1, 10.6, 6.9, 15.3), y(8.6), y(9.8), 2.0, **red)
    bay = [(8.4, -4.2), (10.3, -2.6), (10.3, 1.8), (8.4, 3.4)]
    front(b, [F(*p) for p in bay], g - 1.5, y(10.6), **brick)
    # Main cornice: a white shelf on paired brackets round everything but the tower.
    plan = [(-8.3, -5.6), (-2.2, -5.6), (-2.2, -6.6), (8.4, -6.6), (8.4, -4.2), (10.3, -2.6), (10.3, 1.8), (8.4, 3.4), (8.4, 6.2), (-8.3, 6.2)]
    ring = ccw([F(*p) for p in plan])
    sweep(b, ring, [(0.0, -0.75), (0.1, -0.75), (0.1, -0.1), (0.7, 0.05), (0.7, 0.3), (0.82, 0.42), (-0.3, 0.42)], y=y(10.75), **trim)
    drawn_in(b, ring, [(0.15, y(11.15)), (0.55, y(12.4)), (1.0, y(13.5)), (1.5, y(14.2))], cap={"color": (74, 82, 92), "mat": MATTE}, **slate)
    edge = grow(ring, -1.5)
    sweep(b, edge, [(0.0, -0.1), (0.12, -0.1), (0.12, 0.14), (-0.1, 0.14)], y=y(14.2), **trim)
    cresting(f, [*edge, edge[0]], y(14.32), **trim)
    # Tower with its own steep mansard.
    T = {k: Face(F, k, c, brick) for k, c in (("s", -8.9), ("e", 2.2), ("w", -2.2), ("n", -4.4))}
    front(b, [F(-2.2, -4.4), F(-2.2, -8.9), F(2.2, -8.9), F(2.2, -4.4)], g - 1.5, y(16.0), **brick)
    front(b, [F(2.2, -4.4), F(-2.2, -4.4)], y(13), y(16.0), **brick)
    for k, face in T.items():
        lo, hi = {"s": (-2.2, 2.2), "e": (-8.9, -4.4), "w": (-8.9, -4.4), "n": (-2.2, 2.2)}[k]
        base = g - 0.4 if k == "s" else y(6.2) if k in "ew" else y(14.2)
        for s0, s1 in ((lo, lo + 0.95), (hi - 0.95, hi)):
            quoins(b, face, s0, s1, base, y(15.2), 0.12, **stone)
            if k != "n":
                brackets(f, face, (s0 + s1) / 2, (s0 + s1) / 2, y(16.0), 1, h=1.5, out=0.6, w=0.24, pair=0.42, **trim)
        face.ledge(b, lo, hi, y(10.9), y(11.15), 0.16, **stone)
        m = (lo + hi) / 2
        if k != "n":
            pane(b, face, m, y(12.1), 0.95, 2.4, win(0.95, 2.4, 1.0))
            hood(b, face, m, y(12.1), 1.0, 2.45, **clay)
            face.ledge(b, lo + 0.95, hi - 0.95, y(11.35), y(11.65), 0.08, **clay)
            for s in (m - 0.85, m + 0.85):
                hood(f, face, s, y(12.4), 0.5, 1.9, band=0.12, out=0.1, sill=False, **clay)
    top = F.rect(-2.2, -8.9, 2.2, -4.4)
    sweep(b, top, [(0.0, -0.5), (0.12, -0.5), (0.12, 0.0), (0.85, 0.12), (0.85, 0.4), (1.0, 0.55), (-0.3, 0.55)], y=y(16.0), **trim)
    drawn_in(b, top, [(-0.05, y(16.55)), (0.35, y(17.7)), (0.65, y(19.0)), (0.88, y(20.6))], cap={"color": (92, 98, 104), "mat": MATTE}, **slate)
    sweep(b, grow(top, -0.88), [(0.0, -0.2), (0.22, -0.1), (0.22, 0.2), (-0.1, 0.2)], y=y(20.6), **trim)
    for k, face in T.items():
        lo, hi = (-2.2, 2.2) if k in "sn" else (-8.9, -4.4)
        dormers(b, f, face, (lo + hi) / 2, y(16.75), 0.9, 1.9, 0.0, 0.9, dormer, trim)
    # Mansard windows, the arched windows of the upper floor and their red clay hoods.
    south, right = Face(F, "s", -5.6, brick), Face(F, "s", -6.6, brick)
    dormers(b, f, south, -5.0, y(11.4), 0.9, 1.7, 0.1, 1.2, dormer, trim)
    dormers(b, f, right, 5.4, y(11.4), 0.9, 1.7, 0.1, 1.2, dormer, trim)
    west, east = Face(F, "w", -8.3, brick), Face(F, "e", 8.4, brick)
    for s in (-3.0, 3.0):
        dormers(b, f, west, s, y(11.4), 0.9, 1.7, 0.1, 1.2, dormer, trim)
    for face, where in ((south, (-6.7, -4.3)), (right, (4.8, 6.0)), (T["s"], (-0.62, 0.62)), (west, (-3.6, 0.0, 3.6)), (east, (4.8, -5.4))):
        for s in where:
            pane(b, face, s, y(6.9), 0.95, 2.7, tall)
            hood(b, face, s, y(6.9), 1.0, 2.72, **clay)
    for a, c in zip(bay, bay[1:]):
        m, t = (np.array(F(*a)) + F(*c)) / 2, np.subtract(F(*c), F(*a))
        t = t / np.hypot(*t)
        for h in (2.0, 6.9):
            p = m + out_of(t) * 0.02
            front(b, [p - t * 0.495, p + t * 0.495], y(h), y(h + 2.74), part=tall, rows=1, cols=1, **brick)
    quoins(b, south, -8.3, -7.4, g - 0.4, y(9.9), 0.12, **stone)
    quoins(b, right, 7.5, 8.4, g - 0.4, y(9.9), 0.12, **stone)
    quoins(b, west, -5.6, -4.7, g - 0.4, y(9.9), 0.12, **stone)
    # Loggia of tan stone under the right wing, with a gable over the big window.
    log = Face(F, "s", -8.0)
    holes = [arch_shape(1.1, 1.1, y(1.5), y(4.9)), arch_shape(5.1, 1.1, y(1.5), y(4.9)), shapely.box(2.0, y(1.4), 4.2, y(5.0))]
    cut_wall(b, *log.span(2.2, 8.4), g - 1.0, y(5.6), holes, depth=0.45, behind={"color": (70, 44, 36), "mat": BRICK, "ao": 0.35}, **stone)
    front(b, [F(8.4, -8.0), F(8.4, -6.6)], g - 1.0, y(5.6), **stone)
    big = b.glazing(bay=1.1, storey=3.6, w=0.95, h=3.4, recess=0.05, mull=(0, 1.7), arch=1.0, bar=0.08, frame=(232, 228, 218), glass=(40, 46, 46), mirror=0.12, blinds=0.5, use=CIVIC, level=0.012, cool=0.0, seed=0.7)
    front(b, log.span(4.2, 6.4, -0.3), y(1.4), y(5.0), part=big, rows=1, cols=2, **trim)
    sweep(b, F.rect(2.2, -8.0, 8.4, -6.5), [(0.0, 0.0), (0.08, 0.0), (0.4, 0.3), (0.4, 0.6), (-0.4, 0.6)], y=y(5.5), **trim)
    lid(b, F.rect(2.2, -8.2, 8.4, -6.5), y(6.12), color=(92, 90, 86))
    gable(b, [F(5.3 + a, v) for a, v in ((1.5, -8.4), (1.5, -7.6), (-1.5, -7.6), (-1.5, -8.4))], y(6.05), 0.75, over=0.15, thick=0.16, wall=((226, 219, 206), PAINT), **trim)
    # Door in the foot of the tower under a white hood, stone steps with balls on their cheeks.
    plate(b, shapely.box(-1.05, 0, 1.05, 3.0).union(shapely.Point(0, 3.0).buffer(1.05, quad_segs=6)), T["s"].at(0, y(1.35)), T["s"].right, depth=0.03, color=(34, 28, 26), mat=PAINT, ao=0.3)
    f.box(T["s"].at(0, y(3.9), 0.1), (0.16, 0.3, 0.16), color=(255, 214, 160), mat=LAMP, light=0.6, prog=WITH_LAMPS)
    hood(b, T["s"], 0, y(1.35), 2.2, 4.1, band=0.3, out=0.18, sill=False, **stone)
    T["s"].ledge(b, -1.9, 1.9, y(5.7), y(6.15), 0.95, **trim)
    brackets(f, T["s"], -1.35, 1.35, y(5.7), 2, h=1.1, out=0.8, w=0.3, **trim)
    steps(b, F, 0, -8.95, 2.6, 1.85, y(-0.5), 11, stone)
    for s in (-1, 1):
        b.box(F.at(s * 1.58, -11.94, y(0.46)), (0.76, 0.12, 0.76), yaw=F.heading, **stone)
        f.lathe([(0.22, 0.0), (0.13, 0.06), (0.12, 0.12)], center=F.at(s * 1.58, -11.94, y(0.52)), sides=10, **stone)
        ball(f, F.at(s * 1.58, -11.94, y(0.87)), 0.25, sides=12, **stone)
    # White wooden porch on the west side of the tower.
    porch(b, f, F, [(-9.3, -5.0), (-9.3, -8.3), (-2.3, -8.3)], [0.15, 1.6, 3.3, 3.9, 6.3, 6.9, 9.7, 10.1], y(1.35), y(6.1), stone, trim, {"color": (164, 112, 92), "mat": BRICK}, pierced=True)
    lid(b, [F(*p) for p in ((-9.3, -8.3), (-2.2, -8.3), (-2.2, -5.6), (-8.3, -5.6), (-8.3, -5.0), (-9.3, -5.0))], y(6.1), color=(96, 98, 100))
    lid(b, [F(*p) for p in ((-9.3, -8.3), (-2.2, -8.3), (-2.2, -5.6), (-8.3, -5.6), (-8.3, -5.0), (-9.3, -5.0))], y(1.37), color=(122, 112, 104), mat=WOOD)
    for s in (-6.7, -4.3):
        pane(b, south, s, y(1.7), 1.05, 3.2, win(1.05, 3.2))
    for u, v in ((8.0, -4.0), (-7.6, 1.5), (6.6, 4.6)):
        chimney(b, F, u, v, y(11.5), y(16.4))
    # Rose-coloured flowers in the slates.
    for face, s in ((south, -6.9), (south, -3.2), (right, 3.6), (right, 7.0)):
        flower = shapely.union_all([shapely.Point(0.2 * np.cos(a), 0.2 * np.sin(a)).buffer(0.17, quad_segs=2) for a in (0, 1.57, 3.14, 4.71)])
        plate(f, flower, face.at(s, y(12.75), -0.62), face.right, upward=(F.v[0] * 0.38, 1, -F.v[1] * 0.38), depth=0.05, color=(196, 132, 126))
    planting.woodruff(S, F, g)
    S.place("vv-woodruff", "Woodruff-Fontaine House", "Built in 1870 and 1871 for the carriage maker Amos Woodruff, later the home of the cotton merchant Noland Fontaine. A museum today.", F.rect(-9.3, -8.9, 10.3, 11), g, y(21))


def dormers(b, f, face, s, y, w, h, back, depth, part, trim):
    """Arched window that stands out of a mansard: a white front with cheeks and a small round roof."""
    r = w / 2
    a, c = face.span(s - r - 0.16, s + r + 0.16, -back)
    d = np.subtract(c, a)
    n = out_of(d / np.hypot(*d))
    for p, q in ((c, np.subtract(c, n * depth)), (np.subtract(a, n * depth), a)):
        front(b, [p, q], y - 0.1, y + h + 0.05, **trim)
    front(b, [a, c], y - 0.1, y + h + 0.05, part=part, rows=1, cols=1, **trim)
    arcs = [(np.cos(t) * (r + 0.3), h + 0.02 + np.sin(t) * 0.5) for t in np.linspace(np.pi, 0, 7)]
    m = (np.add(a, c)) / 2
    t = d / np.hypot(*d)
    for (x0, h0), (x1, h1) in zip(arcs, arcs[1:]):
        p, q = m + t * x0 + n * 0.2, m + t * x1 + n * 0.2
        b.flat([up(p, y + h0), up(q, y + h1), up(q - n * (depth + 0.3), y + h1), up(p - n * (depth + 0.3), y + h0)], [(0, 1, 2, 3)], **trim)
    shape = shapely.Polygon([*arcs, (r + 0.3, h - 0.12), (-r - 0.3, h - 0.12)]).difference(shapely.Point(0, h - r).buffer(r, quad_segs=5))
    plate(b, shape, up(m + n * 0.0, y), (t[0], 0, -t[1]), depth=0.2, side=trim["color"], **trim)


def lee(S):
    """James Lee House (Goyer-Lee House): sandstone walls, a tower beside the front, red metal roofs, three older wings behind."""
    F = S.frame(2053.7, -48.7, STREET)
    g = level(81.3)
    b, f = S.on(g)
    y = lambda k: g + k
    stone = {"color": (198, 158, 118), "mat": STONE}
    trim = {"color": (206, 200, 188), "mat": STONE}
    grey = {"color": (142, 140, 134), "mat": PAINT}
    white = {"color": (206, 204, 197), "mat": PAINT}
    red = {"color": (138, 44, 44), "mat": CORRUGATED}
    plaster = {"color": (196, 164, 130), "mat": MATTE}
    win = windows(b, (222, 218, 206), seed=0.52, use=HOTEL)
    sash, small, arched = win(1.0, 2.35), win(0.9, 1.65, 1.0), win(1.05, 2.55, 1.0)
    # Main block of 1873, then the wings of 1853 and 1848, each a little lower.
    block(b, F, -8.47, 1.1, 1.86, 13.1, g - 1.5, y(11.9), **stone)
    block(b, F, -8.2, 13.1, 1.9, 19.1, g - 1.5, y(9.8), "enw", **plaster)
    block(b, F, -8.1, 19.1, 1.7, 30.8, g - 1.5, y(8.75), "enw", **plaster)
    ring = ccw(F.rect(-8.47, 1.1, 1.86, 13.1))
    sweep(b, ring, [(0.0, -0.3), (0.16, -0.3), (0.16, 0.0), (0.95, 0.15), (0.95, 0.45), (1.1, 0.6), (-0.3, 0.6)], y=y(11.88), **grey)
    slopes(b, F.rect(-9.0, 0.6, 2.4, 13.6), y(12.42), y(15.2), 4.6, **red)
    sweep(b, F.rect(-8.2, 13.1, 1.9, 19.1), [(0, 0), (0.4, 0.05), (0.4, 0.3), (-0.2, 0.3)], y=y(9.6), **grey)
    slopes(b, F.rect(-8.4, 12.6, 2.1, 19.3), y(9.9), y(11.6), 3.0, **red)
    roof(b, F.rect(-8.1, 19.1, 1.7, 30.8), y(8.3), parapet=0.45, wall=(196, 164, 130), mat=MATTE, color=(226, 226, 222))
    # Two-storey bay on the east side.
    bay = [(1.86, 7.9), (3.7, 7.9), (5.44, 9.6), (5.44, 14.3), (3.7, 16.0), (1.86, 16.0)]
    p = [F(*q) for q in bay]
    front(b, p, g - 1.5, y(9.9), **trim)
    for h0, h1, out in ((5.1, 5.45, 0.55), (9.5, 9.95, 0.6)):
        ledge(b, p, y(h0), y(h1), out, **white)
    skirt = {"color": (138, 44, 44), "mat": CORRUGATED}
    m = F(1.9, 12.0)
    for a, c in zip(p, p[1:]):
        b.flat([up(a, y(9.95)), up(c, y(9.95)), up(m, y(10.7))], [(0, 1, 2)], **skirt)
    panes = b.glazing(bay=1.35, storey=4.4, w=0.95, h=2.7, lift=0.0, arch=1.0, recess=0.16, mull=(0, 1.35), bar=0.05, frame=(222, 218, 206), glass=(30, 34, 38), mirror=0.15, blinds=0.5, use=HOTEL, level=0.012, cool=0.0, seed=0.14)
    for a, c, n in zip(p[1:4], p[2:5], (2, 3, 2)):
        t = np.subtract(c, a) / np.hypot(*np.subtract(c, a))
        q = [np.add(a, out_of(t) * 0.03) + t * 0.1, np.add(c, out_of(t) * 0.03) - t * 0.1]
        for h in (1.2, 5.6):
            front(b, q, y(h), y(h + 3.8), part=panes, rows=1, cols=n, **trim)
    south, west, east = Face(F, "s", 1.1, stone), Face(F, "w", -8.47, stone), Face(F, "e", 1.86, stone)
    # Upper floor and the small arched windows that push the eaves up into gables.
    for s in (-6.7, -3.9):
        pane(b, south, s, y(6.2), 1.0, 2.35, sash)
        hood(b, south, s, y(6.2), 1.05, 2.4, "gable", band=0.2, **trim)
        pane(b, south, s, y(1.35), 1.0, 2.9, win(1.0, 2.9))
        eave(b, f, south, s, y, small, stone, grey, red)
    for s in (10.0, 6.6, 7.7, 3.2):
        pane(b, west, s, y(6.2), 0.95, 2.35, win(0.95, 2.35))
        hood(b, west, s, y(6.2), 1.0, 2.4, "flat", band=0.14, **trim)
    for s in (6.6, 8.0):
        eave(b, f, west, s, y, small, stone, grey, red, single=False)
    for s in (3.4, 11.3):
        eave(b, f, east, s, y, small, stone, grey, red)
        pane(b, east, 3.4, y(6.2), 0.95, 2.35, sash)
    for face, runs in ((south, ((-8.2, -5.4), (-5.2, -2.3))), (west, ((1.5, 5.4), (9.2, 12.8))), (east, ((4.6, 10.0),))):
        for s0, s1 in runs:
            brackets(f, face, s0, s1, y(11.86), 3, h=1.4, out=0.75, w=0.2, **grey)
    for face, where in ((Face(F, "w", -8.2, plaster), (14.6, 17.4)), (Face(F, "w", -8.1, plaster), (20.7, 22.6, 26.2, 29.0)), (Face(F, "e", 1.7, plaster), (21.0, 24.5, 28.6))):
        for s in where:
            for h in (1.8, 5.6):
                pane(b, face, s, y(h), 0.95, 2.0, win(0.95, 2.0))
                hood(b, face, s, y(h), 0.95, 2.0, "flat", band=0.1, out=0.08, **trim)
    # Tower: a round-arched door between heavy blocks, a gabled cornice on scrolls, a flared mansard of pale and red slate.
    front(b, [F(-1.86, 1.1), F(-1.86, -1.86), F(1.86, -1.86), F(1.86, 1.1)], g - 1.5, y(13.3), **stone)
    front(b, [F(1.86, 1.86), F(-1.86, 1.86)], y(11), y(13.3), **stone)
    top = F.rect(-1.86, -1.86, 1.86, 1.86)
    faces = {k: Face(F, k, c, stone) for k, c in (("s", -1.86), ("e", 1.86), ("w", -1.86), ("n", 1.86))}
    for k, face in faces.items():
        for h0, h1, out in ((5.2, 5.5, 0.12), (6.0, 6.25, 0.12), (9.9, 10.05, 0.08)):
            if k != "n":
                face.ledge(b, -1.86, 1.1 if k in "ew" else 1.86, y(h0), y(h1), out, **trim)
        if k != "n":
            m = 0.0 if k == "s" else -0.3
            pane(b, face, m, y(6.35), 1.05, 2.55, arched)
            hood(b, face, m, y(6.35), 1.15, 2.6, band=0.3, out=0.2, **trim)
        pane(b, face, 0, y(10.2), 1.0, 2.35, win(1.0, 2.35, 1.0))
        face.ledge(b, -0.6, 0.6, y(10.1), y(10.6), 0.1, **white)
        brackets(f, face, -1.38, 1.38, y(13.3), 2, h=2.9, out=0.75, w=0.3, pair=0.0, **grey)
        # Cornice with a low gable over the window.
        a, c = face.span(-2.75, 2.75, 0.9)
        d = np.subtract(c, a)
        t = d / np.hypot(*d)
        n = out_of(t)
        line = [(0.0, 13.45), (1.2, 13.5), (2.75, 14.15), (4.3, 13.5), (5.5, 13.45)]
        for (s0, h0), (s1, h1) in zip(line, line[1:]):
            q0, q1 = np.add(a, t * s0), np.add(a, t * s1)
            r0, r1 = q0 - n * 0.9, q1 - n * 0.9
            b.flat([up(q0, y(h0)), up(q1, y(h1)), up(q1, y(h1 + 0.42)), up(q0, y(h0 + 0.42))], [(0, 1, 2, 3)], **grey)
            b.flat([up(r0, y(h0 - 0.25)), up(r1, y(h1 - 0.25)), up(q1, y(h1)), up(q0, y(h0))], [(0, 1, 2, 3)], **(grey | {"ao": 0.5}))
            b.flat([up(q0, y(h0 + 0.42)), up(q1, y(h1 + 0.42)), up(q1 - n * 1.0, y(h1 + 0.42)), up(q0 - n * 1.0, y(h0 + 0.42))], [(0, 1, 2, 3)], **red)
    b.prism(shapely.Polygon(ccw(top)), y(13.2), y(14.12), **stone)
    drawn_in(b, top, [(-0.15, y(14.2)), (0.25, y(15.4)), (0.5, y(16.6)), (0.68, y(18.1))], cap={"color": (120, 122, 122), "mat": MATTE}, color=(188, 184, 176), mat=MATTE)
    sweep(b, grow(top, -0.68), [(0.0, -0.35), (0.12, -0.3), (0.3, 0.0), (0.42, 0.15), (0.42, 0.35), (-0.1, 0.5)], y=y(18.1), **grey)
    lid(b, grow(top, -0.3), y(18.58), color=(120, 122, 122))
    for face in faces.values():
        dormers(b, f, face, 0.0, y(14.75), 0.95, 2.0, -0.05, 0.75, win(0.95, 2.0, 1.0), grey)
        for s in (-1.35, 1.35):
            f.box(face.at(s, y(15.05), 0.1), (0.4, 0.9, 0.4), yaw=F.heading, **grey)
    door = shapely.box(-0.85, 0, 0.85, 2.9).union(shapely.Point(0, 2.9).buffer(0.85, quad_segs=6))
    plate(b, door, faces["s"].at(0, y(1.17)), faces["s"].right, depth=0.03, color=(26, 24, 24), mat=PAINT, ao=0.3)
    f.box(faces["s"].at(0, y(3.6), 0.08), (0.14, 0.26, 0.14), color=(255, 214, 160), mat=LAMP, light=0.6, prog=WITH_LAMPS)
    hood(b, faces["s"], 0, y(1.17), 1.75, 3.75, band=0.5, out=0.22, sill=False, **trim)
    for s in (-1.12, 1.12):
        quoins(b, faces["s"], s - 0.25, s + 0.25, y(1.0), y(4.0), 0.2, step=0.75, **trim)
    steps(b, F, 0, -1.9, 1.9, 1.34, y(-0.17), 8, trim)
    # Verandahs: round the south-west corner, and a short one beside the tower on the east.
    skirt = trim
    porch(b, f, F, [(-10.1, 5.3), (-10.1, -1.2), (-1.86, -1.2)], [0.15, 2.6, 4.6, 6.35, 7.6, 8.2, 11.1, 11.7, 14.5], y(1.17), y(5.45), trim, white, skirt, vases=True)
    for h, c in ((5.45, (128, 52, 50)), (1.19, (132, 126, 118))):
        lid(b, [F(*q) for q in ((-10.1, -1.2), (-1.86, -1.2), (-1.86, 1.1), (-8.47, 1.1), (-8.47, 5.3), (-10.1, 5.3))], y(h), color=c)
    porch(b, f, F, [(1.86, 1.6), (3.95, 1.6), (3.95, 7.9)], [0.2, 1.95, 2.25, 5.0, 5.6, 8.2], y(1.17), y(5.45), trim, white, skirt, vases=True)
    porch(b, f, F, [(3.95, 16.0), (3.95, 22.3), (1.9, 22.3)], [0.2, 3.0, 6.0, 8.2], y(1.17), y(5.45), trim, white, skirt, vases=True)
    for v0, v1 in ((1.6, 7.9), (16.0, 22.3)):
        lid(b, F.rect(1.8, v0, 3.95, v1), y(5.45), color=(128, 52, 50))
        lid(b, F.rect(1.8, v0, 3.95, v1), y(1.19), color=(132, 126, 118))
    front(b, [F(*q) for q in ((-8.47, 9.3), (-10.4, 9.3), (-10.4, 5.3), (-8.47, 5.3))], g - 1.0, y(5.4), **trim)
    lid(b, F.rect(-10.4, 5.3, -8.47, 9.3), y(5.42), color=(128, 52, 50))
    front(b, Face(F, "w", -10.4).span(9.0, 5.6, 0.03), y(1.2), y(5.0), part=panes, rows=1, cols=2, **trim)
    for u, v, h in ((-7.4, 4.0, 16.0), (-7.4, 10.4, 16.0), (0.8, 8.8, 15.8), (-7.0, 18.0, 13.4)):
        chimney(b, F, u, v, y(11.0), y(h), color=(176, 148, 120))
    # Low wall of rough stone along the pavement.
    for u0, u1 in ((-20.0, -1.9), (1.9, 9.0)):
        post(b, F(u0, -8.6), F(u1, -8.6), g - 0.8, y(0.55), 0.0, 0.45, rear=True, color=(150, 142, 130), mat=STONE)
        post(b, F(u0, -8.6), F(u1, -8.6), y(0.55), y(0.75), 0.06, 0.55, rear=True, color=(190, 184, 172), mat=STONE)
    for u in (-1.6, 1.6):
        b.box(F.at(u, -8.8, y(0.45)), (0.7, 1.3, 0.7), yaw=F.heading, **trim)
    planting.lee(S, F, g)
    S.place("vv-lee", "James Lee House", "Begun in 1848 and given its tower and sandstone front in 1873. Empty for half a century, it reopened as an inn in 2014.", F.rect(-10.1, -1.9, 5.4, 30.8), g, y(18.7))


def eave(b, f, face, s, y, part, stone, grey, red, single=True):
    """Small arched window under a gable that breaks through the eaves."""
    face.pier(b, s - 0.85, s + 0.85, y(9.95), y(12.3), 0.12, **stone)
    pane(b, Face(face.F, face.side, face.line + face.out * 0.12, stone), s, y(10.15), 0.9, 1.65, part)
    a = face.span(s - 1.25, s + 1.25, 1.1)
    t = np.subtract(a[1], a[0]) / np.hypot(*np.subtract(a[1], a[0]))
    n = out_of(t)
    p, q = np.asarray(a[0]), np.asarray(a[1])
    m = (p + q) / 2
    for c, d, h0, h1 in ((p, m, 12.5, 13.25), (m, q, 13.25, 12.5)):
        b.flat([up(c, y(h0 - 0.35)), up(d, y(h1 - 0.35)), up(d, y(h1)), up(c, y(h0))], [(0, 1, 2, 3)], **grey)
        b.flat([up(c - n * 1.1, y(h0 - 0.45)), up(d - n * 1.1, y(h1 - 0.45)), up(d, y(h1 - 0.35)), up(c, y(h0 - 0.35))], [(0, 1, 2, 3)], **(grey | {"ao": 0.55}))
        b.flat([up(c, y(h0)), up(d, y(h1)), up(d - n * 3.0, y(h1)), up(c - n * 3.0, y(h0))], [(0, 1, 2, 3)], **red)
    b.flat([up(p - n * 0.95, y(12.0)), up(q - n * 0.95, y(12.0)), up(m - n * 0.95, y(12.95))], [(0, 1, 2)], **stone)


def mallory(S):
    """Mallory-Neely House: a villa in rose-coloured stucco with brown trim and a square tower under a slate pyramid.

    Widths and roofs from the survey of 2017, heights and bays from the front in the photograph of 2021: +-0.2 m.
    """
    F = S.frame(1959.5, 20.5, STREET)
    g = level(81.3)
    b, f = S.on(g)
    y = lambda k: g + k
    stucco = (200, 160, 141)
    rose, wall = {"color": stucco, "mat": MATTE}, (stucco, MATTE)
    tan = {"color": (170, 138, 112), "mat": PAINT}
    pale = {"color": (190, 159, 132), "mat": MATTE}
    slate = {"color": (94, 105, 111), "mat": MATTE}
    iron = {"color": (40, 42, 46), "mat": PAINT}
    win = windows(b, (70, 50, 44), glass=(36, 44, 48), blinds=0.92, seed=0.63)
    sash, tall = win(1.13, 2.55), win(1.1, 3.0, 1.0)
    W, E, N, front_v = -8.1, 8.1, 8.1, -8.4
    u0, u1, v0, v1 = -2.65, 2.35, -11.05, -6.05
    mid, floor = (u0 + u1) / 2, 1.38
    south, west, east, north = Face(F, "s", front_v, rose), Face(F, "w", W, rose), Face(F, "e", E, rose), Face(F, "n", N, rose)
    block(b, F, W, front_v, u0 + 0.05, N, g - 1.5, y(12.5), "sw", **rose)
    block(b, F, u1 - 0.05, front_v, E, N, g - 1.5, y(12.5), "se", **rose)
    block(b, F, W, N - 1, E, N, g - 1.5, y(12.5), "n", **rose)
    # The cornice stops at the foot of the front gable: there it turns into the house.
    ring = ccw([F(*p) for p in ((W, front_v), (-7.45, front_v), (-7.45, -6.0), (-3.3, -6.0), (-3.3, front_v), (E, front_v), (E, N), (W, N))])
    sweep(b, ring, [(0.0, -0.6), (0.08, -0.6), (0.08, 0.0), (0.42, 0.12), (0.42, 0.38), (0.55, 0.5), (-0.3, 0.5)], y=y(12.1), **tan)
    slopes(b, F.rect(W - 0.5, front_v - 0.5, E + 0.5, N + 0.5), y(12.6), y(20.2), 8.1, **slate)
    gable(b, [F(*p) for p in ((u0, front_v), (u0, -1.0), (W, -1.0), (W, front_v))], y(12.45), 3.0, over=0.6, thick=0.3, wall=wall, **tan)
    gable(b, [F(*p) for p in ((W, -4.0), (-1.0, -4.0), (-1.0, -0.4), (W, -0.4))], y(12.45), 2.8, over=0.45, thick=0.25, wall=wall, **tan)
    gable(b, [F(*p) for p in ((3.3, 1.0), (3.3, N), (-2.5, N), (-2.5, 1.0))], y(12.45), 3.1, over=0.5, thick=0.25, wall=wall, **tan)
    # West part of the front: a pair of windows and a pierced cross in the gable.
    c = (W + u0) / 2
    plate(b, shapely.union_all([shapely.box(-0.42, -0.14, 0.42, 0.14), shapely.box(-0.14, -0.36, 0.14, 0.36), shapely.box(-0.27, -0.25, 0.27, 0.25)]), south.at(c, y(13.75)), south.right, depth=0.08, color=(96, 66, 52), side=(96, 66, 52))
    for s in (c - 0.63, c + 0.63):
        pane(b, south, s, y(10.7), 0.85, 2.2, win(0.85, 2.2, 1.0))
        hood(b, south, s, y(10.7), 0.9, 2.25, band=0.2, **pale)
    for s in (-6.5, -3.85, 3.45, 6.05):
        pane(b, south, s, y(6.62), 1.13, 2.55, sash)
        if s < 0:
            hood(b, south, s, y(6.62), 1.13, 2.62, "flat", band=0.2, out=0.3, **tan)
        # Behind the porch the windows reach down to its floor.
        pane(b, south, s, y(1.5), 1.1, 3.0, tall)
        hood(b, south, s, y(1.5), 1.16, 3.05, band=0.26, out=0.1, sill=False, color=(146, 108, 92), mat=MATTE)
    # East part: a pent of slate on brackets, on it a dormer with its own gable.
    south.ledge(b, 2.4, 7.35, y(9.9), y(10.05), 0.75, **tan)
    a, d = south.span(2.4, 7.35, 0.75)
    e, h = south.span(2.4, 7.35, 0.0)
    b.flat([up(a, y(10.05)), up(d, y(10.05)), up(h, y(10.6)), up(e, y(10.6))], [(0, 1, 2, 3)], **slate)
    brackets(f, south, 2.7, 7.05, y(9.9), 4, h=0.6, out=0.55, **tan)
    block(b, F, 3.6, front_v - 0.55, 5.8, -7.0, y(10.2), y(13.0), "sew", **rose)
    dormer = Face(F, "s", front_v - 0.55, rose)
    pane(b, dormer, 4.7, y(11.0), 1.2, 2.15, win(1.2, 2.15, 1.0))
    hood(b, dormer, 4.7, y(11.0), 1.24, 2.2, band=0.16, **tan)
    for s in (3.74, 5.66):
        dormer.pier(b, s - 0.17, s + 0.17, y(10.4), y(12.95), 0.1, **tan)
        f.box(dormer.at(s, y(12.75), 0.14), (0.44, 0.24, 0.3), yaw=F.heading, **tan)
    gable(b, [F(*p) for p in ((6.45, front_v - 0.55), (6.45, -4.0), (2.95, -4.0), (2.95, front_v - 0.55))], y(12.95), 1.75, over=0.3, thick=0.22, wall=wall, **tan)
    quoins(b, south, W - 0.02, W + 0.72, y(6.5), y(11.45), 0.1, step=0.55, **pale)
    quoins(b, west, front_v - 0.02, front_v + 0.72, y(6.5), y(11.45), 0.1, step=0.55, **pale)
    quoins(b, south, E - 0.72, E + 0.02, y(6.5), y(11.45), 0.1, step=0.55, **pale)
    quoins(b, east, front_v - 0.02, front_v + 0.72, y(6.5), y(11.45), 0.1, step=0.55, **pale)
    for face, where in ((west, (-6.2, 3.3)), (east, (-5.6, 5.2)), (north, (-6.0, -2.6))):
        for s in where:
            pane(b, face, s, y(6.62), 1.13, 2.55, sash)
            hood(b, face, s, y(6.62), 1.13, 2.62, "flat", band=0.16, **tan)
            if face is not north:
                pane(b, face, s, y(1.6), 1.1, 3.0, tall)
    # Bay on the west side: two floors, the lower one wider and cut off at the corners.
    low = [(W, 0.6), (-8.9, 0.6), (-9.8, -1.0), (-9.8, -3.5), (-8.9, -4.3), (W, -4.3)]
    front(b, [F(*p) for p in low], g - 1.5, y(5.5), **rose)
    sweep(b, [F(*p) for p in low], [(0.0, -0.5), (0.08, -0.5), (0.08, 0.0), (0.3, 0.1), (0.3, 0.4), (-0.6, 0.4)], y=y(5.55), **tan)
    lid(b, [F(*p) for p in low], y(5.96), color=(96, 94, 92))
    for p, q in zip(low[1:-1], low[2:]):
        a, d = np.array(F(*p)), np.array(F(*q))
        t = (d - a) / np.hypot(*(d - a))
        m = (a + d) / 2 + out_of(t) * 0.02
        front(b, [m - t * 0.4, m + t * 0.4], y(1.75), y(4.5), part=win(0.76, 2.71, 1.0), rows=1, cols=1, **rose)
    block(b, F, -9.1, -3.9, W, -0.6, y(5.5), y(9.2), "swn", **rose)
    sweep(b, F.rect(-9.1, -3.9, W + 0.5, -0.6), [(0.0, -0.4), (0.07, -0.4), (0.07, 0.0), (0.28, 0.1), (0.28, 0.36), (-0.5, 0.36)], y=y(9.25), **tan)
    lid(b, F.rect(-9.1, -3.9, W, -0.6), y(9.62), color=(96, 94, 92))
    for s in (-3.05, -1.45):
        pane(b, Face(F, "w", -9.1, rose), s, y(6.6), 0.95, 2.2, win(0.95, 2.2))
    # Round turret on the east side with a witch's hat of slate, a storey higher than the eaves.
    t = [F(8.6 + 2.3 * np.cos(k), 2.3 * np.sin(k)) for k in np.linspace(0, 2 * np.pi, 10, endpoint=False) + np.pi / 10]
    front(b, [*t, t[0]], g - 1.5, y(13.7), **rose)
    sweep(b, t, [(0.0, -0.5), (0.08, -0.5), (0.08, 0.0), (0.45, 0.1), (0.45, 0.4), (-0.3, 0.4)], y=y(13.7), **tan)
    spire(b, grow(t, 0.52), y(14.1), y(19.6), **slate)
    f.lathe([(0.2, -0.3), (0.12, 0.0), (0.16, 0.12), (0.05, 0.3), (0.1, 0.46), (0.0, 0.8)], center=F.at(8.6, 0.0, y(19.55)), sides=8, color=(74, 80, 84), mat=METAL)
    for k in (7, 8, 9, 0, 1):
        a, d = np.array(t[k]), np.array(t[(k + 1) % 10])
        d = (d - a) / np.hypot(*(d - a))
        for h, w, part in ((1.6, 2.8, win(0.95, 2.8, 1.0)), (6.62, 2.45, win(0.95, 2.45)), (10.7, 2.0, win(0.9, 2.0, 1.0))):
            m = (a + np.array(t[(k + 1) % 10])) / 2 + out_of(d) * 0.03
            front(b, [m - d * 0.49, m + d * 0.49], y(h), y(h + w), part=part, rows=1, cols=1, **rose)
    # Tower.
    top = F.rect(u0, v0, u1, v1)
    front(b, [*ccw(top), ccw(top)[0]], g - 1.5, y(19.6), **rose)
    faces = {"s": (Face(F, "s", v0, rose), mid, u0, u1), "e": (Face(F, "e", u1, rose), (v0 + v1) / 2, v0, v1), "w": (Face(F, "w", u0, rose), (v0 + v1) / 2, v0, v1), "n": (Face(F, "n", v1, rose), mid, u0, u1)}
    for face, m, lo, hi in faces.values():
        # Corbels in small arches, a sill course, three round-headed openings below the eaves.
        for j in range(9):
            f.box(face.at(lo + (hi - lo) * (j + 0.5) / 9, y(14.6), 0.06), (0.26, 0.4, 0.26), yaw=F.heading, **pale)
        face.ledge(b, lo, hi, y(14.85), y(15.05), 0.12, **rose)
        face.ledge(b, lo, hi, y(15.5), y(15.88), 0.18, **tan)
        for s in (-1.26, 0.0, 1.26):
            pane(b, face, m + s, y(16.6), 0.82, 1.55, win(0.82, 1.55, 1.0))
            hood(b, face, m + s, y(16.6), 0.86, 1.6, band=0.2, out=0.12, **pale)
        brackets(f, face, lo + 0.15, hi - 0.15, y(19.4), 10, h=0.4, out=0.42, w=0.16, **tan)
    face = faces["s"][0]
    for s in (-0.42, 0.42):
        pane(b, face, mid + s, y(11.4), 0.76, 2.3, win(0.76, 2.3, 1.0))
        pane(b, face, mid + s, y(7.1), 0.78, 2.4, win(0.78, 2.4, 1.0))
    hood(b, face, mid, y(11.4), 1.72, 2.72, band=0.22, out=0.12, sill=False, **pale)
    hood(b, face, mid, y(7.1), 1.78, 2.86, band=0.3, out=0.14, sill=False, **pale)
    face.ledge(b, mid - 1.25, mid + 1.25, y(10.95), y(11.35), 0.78, **tan)
    brackets(f, face, mid - 1.0, mid + 1.0, y(10.95), 2, h=0.6, out=0.7, w=0.22, **tan)
    b.beam(face.at(mid - 1.2, y(11.92), 0.72), face.at(mid + 1.2, y(11.92), 0.72), 0.12, 0.1, **tan)
    for k in range(9):
        f.lathe([(0.04, 0.0), (0.075, 0.16), (0.03, 0.34), (0.045, 0.52)], center=face.at(mid - 1.12 + k * 0.28, y(11.35), 0.72), sides=6, **tan)
    face.ledge(b, mid - 1.3, mid + 1.3, y(6.45), y(7.02), 0.14, **pale)
    for k in range(8):
        f.box(face.at(mid - 1.05 + k * 0.3, y(6.74), 0.15), (0.12, 0.36, 0.05), yaw=F.heading, **tan)
    sweep(b, top, [(0.0, -0.9), (0.08, -0.9), (0.08, -0.05), (0.2, 0.0), (0.55, 0.08), (0.55, 0.4), (0.66, 0.55), (-0.3, 0.55)], y=y(19.45), **tan)
    spire(b, grow(top, 0.64), y(20.0), y(25.5), **slate)
    f.lathe([(0.32, -0.45), (0.2, -0.1), (0.24, 0.1), (0.12, 0.25), (0.16, 0.5), (0.07, 0.75), (0.13, 0.95), (0.0, 1.2)], center=F.at(mid, (v0 + v1) / 2, y(25.4)), sides=8, color=(70, 76, 80), mat=METAL)
    # Foot of the tower in dressed blocks, the door under heavy wedge stones.
    gate = Face(F, "s", v0 - 0.25)
    cut_wall(b, *gate.span(u0 - 0.1, u1 + 0.1), g - 1.2, y(5.8), [arch_shape(2.6, 1.6, y(floor), y(5.16))], depth=0.4, behind={"color": (92, 36, 26), "mat": WOOD, "ao": 0.6}, **rose)
    for s, k in ((u0 - 0.1, -1), (u1 + 0.1, 1)):
        front(b, [F(s, v0 - 0.25), F(s, v0 + 0.6)][::k], g - 1.2, y(5.8), **rose)
    ledge(b, [F(u0 - 0.1, -10.6), F(u0 - 0.1, v0 - 0.25), F(u1 + 0.1, v0 - 0.25), F(u1 + 0.1, -10.6)], y(5.72), y(6.3), 0.24, 0.3, **tan)
    for s0, s1, h in ((u0 - 0.1, u0 + 0.72, 5.7), (u1 - 0.72, u1 + 0.1, 5.7), (mid - 1.38, mid - 0.82, 4.4), (mid + 0.82, mid + 1.38, 4.4)):
        quoins(b, gate, s0, s1, y(floor + 0.05), y(h), 0.12, step=0.55, **pale)
    for a0 in np.linspace(0, 180, 10)[:-1]:  # nine wedges with open joints
        k = np.radians([a0 + 1.5, a0 + 10, a0 + 18.5])
        wedge = shapely.Polygon([(r * np.cos(q), r * np.sin(q)) for r, qs in ((0.82, k), (1.38, k[::-1])) for q in qs])
        plate(b, wedge, gate.at(mid, y(4.36)), gate.right, depth=0.16, side=pale["color"], **pale)
    for s in (-1, 1):  # the doors: a tall pane of etched glass in each leaf, a fanlight above them
        plate(f, shapely.box(-0.2, 0.0, 0.2, 1.5), F.at(mid + s * 0.4, v0 + 0.13, y(floor + 0.75)), gate.right, depth=0.02, color=(52, 64, 66), mat=GLASS)
    plate(f, shapely.Point(0, 0).buffer(0.62, quad_segs=5).intersection(shapely.box(-1, 0, 1, 1)), F.at(mid, v0 + 0.13, y(4.3)), gate.right, depth=0.02, color=(60, 72, 74), mat=GLASS)
    f.box(gate.at(mid, y(4.7), -0.2), (0.18, 0.3, 0.18), color=(255, 214, 160), mat=LAMP, light=0.6, prog=WITH_LAMPS)
    # Porch: two bays west of the tower, three east of it and round the corner.
    skirt = {"color": (34, 36, 42), "mat": MATTE}
    for line, where, plans in (
        ([(-8.0, front_v), (-8.0, -10.7), (u0 - 0.05, -10.7)], [0.15, 2.15, 2.45, 4.95, 7.4], [(-8.0, -10.7, u0, front_v)]),
        ([(u1 + 0.05, -10.7), (9.9, -10.7), (9.9, -3.2)], [0.2, 2.6, 5.05, 7.35, 7.65, 10.1, 12.6, 14.85], [(u1, -10.7, 9.9, front_v), (E, front_v, 9.9, -3.2)]),
    ):
        porch(b, f, F, line, where, y(floor), y(6.1), pale, tan, skirt, slim=0.26, bow=0.95, high=0.64, vases=True)
        lattice(b, f, F, line, where, g - 0.7, y(floor - 0.14), pale)
        for r in plans:
            lid(b, F.rect(*r), y(6.1), color=(92, 90, 88))
            lid(b, F.rect(*r), y(floor + 0.02), color=(126, 108, 96), mat=WOOD)
            b.flat([up(p, y(5.4)) for p in F.rect(*r)[::-1]], [(0, 1, 2, 3)], color=(176, 160, 140), mat=PAINT, ao=0.5)
    b.beam(F.at(-5.7, -10.75, y(6.95)), F.at(u0 - 0.1, -10.75, y(6.95)), 0.12, 0.1, **tan)
    for k in range(10):
        f.lathe([(0.04, 0.0), (0.08, 0.22), (0.03, 0.46), (0.05, 0.76)], center=F.at(-5.6 + k * 0.31, -10.75, y(6.14)), sides=6, **tan)
    # Landing and eleven steps between stepped pedestals with sunk panels; two black urns at the door.
    b.box(F.at(mid, -11.62, y((floor - 1.2) / 2)), (4.24, floor + 1.2, 0.64), yaw=F.heading, **pale)
    steps(b, F, mid, -11.9, 2.4, floor + 0.6, y(-0.6), 11, pale, cheeks=False, run=0.29)
    for s in (-1, 1):
        for v, h in ((-12.4, 1.78), (-13.42, 1.08), (-14.44, 0.4)):
            m = mid + s * 1.66
            b.box(F.at(m, v, y((h - 1.3) / 2)), (0.88, h + 1.3, 1.02), yaw=F.heading, **pale)
            b.box(F.at(m, v, y(h + 0.04)), (0.98, 0.13, 1.12), yaw=F.heading, **tan)
            frame = shapely.box(-0.34, -0.25, 0.34, 0.25).difference(shapely.box(-0.26, -0.17, 0.26, 0.17))
            plate(f, frame, F.at(m, v - 0.51, y(h - 0.36)), south.right, depth=0.04, side=pale["color"], **pale)
        f.lathe([(0.12, 0.0), (0.07, 0.08), (0.18, 0.22), (0.24, 0.48), (0.28, 0.52), (0.0, 0.5)], center=F.at(mid + s * 0.98, -11.6, y(floor)), sides=10, color=(38, 42, 50), mat=PAINT)
        rail = [F.at(mid + s * 1.1, v, y(h)) for v, h in ((-11.85, floor + 0.9), (-15.0, 0.32), (-15.0, -0.6))]
        f.tube(rail, 0.022, sides=5, **iron)
        f.tube([F.at(mid + s * 1.1, -11.85, y(floor)), rail[0]], 0.022, sides=5, **iron)
    mast(b, F(-5.8, -13.2), y(-0.7), y(11.9), r=0.06, color=(220, 220, 216))
    for u, v, y0, y1 in ((5.5, 2.5, 14, 19.2), (-7.6, 0.7, 12, 17.3), (-7.5, 5.9, 12, 17.5), (7.9, 13.4, 8, 11.5), (7.9, 19.1, 8, 11.4)):
        chimney(b, F, u, v, y(y0), y(y1), color=(176, 130, 110))
    # Behind the house a flat-roofed storey and a long wing under a red roof with lean-tos.
    block(b, F, -7.5, N, 1.4, 11.1, g - 1.5, y(5.7), "wn", **rose)
    ledge(b, [F(2.0, 11.1), F(-7.5, 11.1), F(-7.5, N)], y(5.45), y(5.85), 0.12, 0.2, **tan)
    lid(b, F.rect(-7.5, N, 2.0, 11.1), y(5.8), color=(150, 148, 142))
    for s in (-5.8, -3.0, -0.4):
        pane(b, Face(F, "n", 11.1, rose), s, y(1.6), 1.0, 2.3, win(1.0, 2.3))
    block(b, F, 2.0, N, 8.3, 21.6, g - 1.5, y(8.9), "enw", **rose)
    slopes(b, F.rect(1.6, 7.7, 8.7, 22.0), y(8.9), y(10.9), 3.4, color=(156, 58, 62), mat=CORRUGATED)
    for r, line in (((0.8, 11.1, 2.0, 21.6), [(0.9, 21.5), (0.9, 11.2)]), ((1.8, 21.6, 8.1, 22.9), [(8.0, 22.8), (1.9, 22.8)])):
        lid(b, F.rect(*r), y(4.4), color=(150, 62, 64), mat=CORRUGATED)
        ledge(b, [F(*p) for p in line], y(4.15), y(4.42), 0.08, 0.1, **tan)
        for s in np.linspace(0.1, length([F(*p) for p in line]) - 0.1, 5):
            q, _ = along([F(*p) for p in line], float(s))
            b.box(up(q, y(1.7)), (0.14, 5.0, 0.14), yaw=F.heading, **tan)
    for face, where in ((Face(F, "e", 8.3, rose), (11.0, 15.0, 17.4)), (Face(F, "w", 2.0, rose), (12.6, 15.6, 18.6))):
        for s in where:
            for h in (1.5, 5.4):
                pane(b, face, s, y(h), 1.0, 2.1, win(1.0, 2.1))
    planting.mallory(S, F, g, mid)
    S.place("vv-mallory", "Mallory-Neely House", "Built about 1852 and enlarged to 25 rooms by the cotton merchant James Neely, who bought it in 1883. Most of the furniture is still the family’s own.", F.rect(-9.9, -11.1, 10.9, 22.9), g, y(26.5))


def massey(S):
    """The oldest house of the row: one clapboard storey behind a white portico, under a roof of pale metal."""
    from adams import IRON, balustrade, dentils, urn

    F = S.frame(1986.0, 12.0, STREET)
    g = level(81.3)
    b, f = S.on(g)
    y = lambda k: g + k
    c, floor = 2.3, 0.95  # middle of the door and of the portico; height of the porch
    wood = {"color": (170, 160, 140), "mat": CLADDING}
    white = {"color": (234, 232, 224), "mat": PAINT}
    metal = {"color": (178, 182, 184), "mat": CORRUGATED}
    green = {"color": (38, 72, 64), "mat": PAINT}
    brick = {"color": (148, 92, 80), "mat": BRICK}
    glass = {"color": (34, 38, 40), "mat": GLASS}
    win = windows(b, (236, 234, 226), glass=(44, 50, 46), blinds=0.95, seed=0.74)
    sash = win(1.15, 2.6)
    # House, its white frieze and the low roof; behind it a flat-roofed wing of our own time.
    house = F.rect(-4.4, -5.2, 11.2, 4.6)
    block(b, F, -4.4, -5.2, 11.2, 4.6, y(0.6), y(4.1), **wood)
    block(b, F, -4.4, -5.2, 11.2, 4.6, g - 1.2, y(0.6), **brick)
    sweep(b, house, [(0.0, -0.7), (0.05, -0.7), (0.05, -0.14), (0.3, 0.0), (0.3, 0.1), (-0.2, 0.1)], y=y(4.7), **white)
    gable(b, house, y(4.7), 1.5, over=0.36, thick=0.05, wall=(wood["color"], CLADDING), **white)
    gable(b, house, y(4.76), 1.5, over=0.4, thick=0.08, **metal)
    block(b, F, 0.7, 4.6, 10.3, 11.6, g - 1.2, y(4.3), "enw", **wood)
    roof(b, F.rect(0.7, 4.6, 10.3, 11.6), y(3.9), parapet=0.4, wall=wood["color"], mat=CLADDING, color=(226, 226, 222))
    south = Face(F, "s", -5.2, wood)
    for s in (c - 5.6, c - 3.3, c + 3.3, c + 5.6, c + 7.6):
        pane(b, south, s, y(1.25), 1.15, 2.6, sash)
        plate(b, shapely.box(-0.74, -0.1, 0.74, 2.78).difference(shapely.box(-0.575, 0, 0.575, 2.6)), south.at(s, y(1.25)), south.right, depth=0.06, side=white["color"], **white)
        south.ledge(b, s - 0.8, s + 0.8, y(1.1), y(1.18), 0.12, **white)
    for face, where in ((Face(F, "w", -4.4, wood), (-3.0, 0.2, 3.0)), (Face(F, "e", 11.2, wood), (-3.0, 0.2, 3.0)), (Face(F, "n", 11.6, wood), (3.0, 5.6, 8.2)), (Face(F, "e", 10.3, wood), (7.0, 9.6))):
        for s in where:
            pane(b, face, s, y(1.45), 1.0, 2.1, win(1.0, 2.1))
            plate(b, shapely.box(-0.64, -0.1, 0.64, 2.26).difference(shapely.box(-0.5, 0, 0.5, 2.1)), face.at(s, y(1.45)), face.right, depth=0.05, side=white["color"], **white)
    # Porch across the middle, the portico one bay further out: a dark green floor on brick piers.
    V0, V1 = -7.9, -9.15
    plan = [(c - 5.0, -5.2), (c - 5.0, V0), (c - 3.1, V0), (c - 3.1, V1), (c + 3.1, V1), (c + 3.1, V0), (c + 5.0, V0), (c + 5.0, -5.2)]
    line = [F(*p) for p in plan]
    ledge(b, line, y(floor - 0.36), y(floor), 0.0, 0.3, **green)
    lid(b, line, y(floor), color=(70, 84, 84), mat=PAINT)
    front(b, [F(*p) for p in ((c - 4.7, -5.2), (c - 4.7, V0 + 0.3), (c - 2.8, V0 + 0.3), (c - 2.8, V1 + 0.3), (c + 2.8, V1 + 0.3), (c + 2.8, V0 + 0.3), (c + 4.7, V0 + 0.3), (c + 4.7, -5.2))], g - 1.0, y(floor - 0.3), color=(40, 38, 36), ao=0.4)
    for p in ((c - 4.8, V0 + 0.2), (c - 2.8, V1 + 0.25), (c - 1.2, V1 + 0.25), (c + 1.2, V1 + 0.25), (c + 2.8, V1 + 0.25), (c + 4.8, V0 + 0.2)):
        b.box(F.at(*p, y(-0.2)), (0.46, 1.7, 0.46), yaw=F.heading, **brick)
    for p in ((c - 4.8, V0 + 0.2), (c - 2.8, V0 + 0.2), (c + 2.8, V0 + 0.2), (c + 4.8, V0 + 0.2), (c - 2.8, V1 + 0.25), (c - 1.2, V1 + 0.25), (c + 1.2, V1 + 0.25), (c + 2.8, V1 + 0.25)):
        column(b, F(*p), y(floor), y(4.07), r=0.15, style="doric", sides=14, **white)
    for s in (c - 4.8, c + 4.8):
        south.pier(b, s - 0.14, s + 0.14, y(floor), y(4.07), 0.08, **white)
    # Entablature with small blocks, flat roofs over the side bays behind balustrades, the pediment in the middle.
    ledge(b, line, y(4.07), y(4.42), 0.0, 0.34, rear=True, **white)
    ledge(b, line, y(4.42), y(4.62), 0.05, 0.0, **white)
    ledge(b, line, y(4.62), y(4.8), 0.3, 0.0, **white)
    lid(b, line, y(4.8), color=(206, 206, 200), mat=PAINT)
    b.flat([up(F(*p), y(4.09)) for p in ((c - 5.0, -5.2), (c + 5.0, -5.2), (c + 5.0, V0), (c - 5.0, V0))], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(214, 212, 202), mat=PAINT, ao=0.5)
    b.flat([up(F(*p), y(4.09)) for p in ((c - 3.1, V0), (c + 3.1, V0), (c + 3.1, V1), (c - 3.1, V1))], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(214, 212, 202), mat=PAINT, ao=0.5)
    deep = Face(F, "s", V1)
    for face, s0, s1 in ((deep, c - 3.1, c + 3.1), (Face(F, "s", V0), c - 5.0, c - 3.1), (Face(F, "s", V0), c + 3.1, c + 5.0), (Face(F, "w", c - 3.1), V1, V0), (Face(F, "e", c + 3.1), V1, V0), (Face(F, "w", c - 5.0), V0, -5.2), (Face(F, "e", c + 5.0), V0, -5.2)):
        dentils(f, face, s0, s1, y(4.5), 0.1, 0.13, w=0.08, step=0.16, **white)
    ends = [F(*p) for p in ((c + 3.1, V1), (c + 3.1, -0.3), (c - 3.1, -0.3), (c - 3.1, V1))]
    gable(b, ends, y(4.8), 1.5, over=0.3, thick=0.1, wall=((214, 208, 190), PAINT), **white)
    gable(b, ends, y(4.9), 1.5, over=0.34, thick=0.08, **metal)
    for k in range(1, 19):
        for a in (-1, 1):
            s = 0.16 * k
            f.box(deep.at(c + a * s, y(4.8 + 1.5 - s * 1.5 / 3.1 - 0.09), 0.1), (0.08, 0.1, 0.2), yaw=F.heading, **white)
    for a in (-1, 1):
        p, q, r = F(c + a * 3.35, V0 + 0.12), F(c + a * 4.88, V0 + 0.12), F(c + a * 4.88, -5.35)
        balustrade(b, f, p, q, y(4.8), 0.75, step=0.17, balls=True, **white)
        balustrade(b, f, q, r, y(4.8), 0.75, step=0.17, posts=(False, True), balls=True, **white)
    # Door between side lights under a flat fan of glass.
    half = lambda r, k, h: shapely.affinity.scale(shapely.Point(0, 0).buffer(1, quad_segs=10), r, k).intersection(shapely.box(-3, 0, 3, 3))
    at = lambda h, out=0.0: south.at(c, y(floor + h), out)
    plate(b, shapely.box(-1.36, 0, 1.36, 2.33).union(shapely.affinity.translate(half(1.36, 0.64, 0), 0, 2.33)), at(0), south.right, depth=0.08, side=white["color"], **white)
    plate(b, shapely.affinity.translate(half(1.08, 0.42, 0), 0, 2.42), at(0), south.right, depth=0.1, **glass)
    for s0, s1, h0, h1 in ((-1.1, -0.72, 0.72, 2.2), (0.72, 1.1, 0.72, 2.2), (-0.36, 0.36, 0.8, 2.1)):
        plate(b, shapely.box(s0, h0, s1, h1), at(0), south.right, depth=0.1, **glass)
    for s in (-0.91, 0.91):
        f.beam(south.at(c + s - 0.19, y(floor + 1.45), 0.11), south.at(c + s + 0.19, y(floor + 1.45), 0.11), 0.05, 0.03, **white)
        plate(f, shapely.box(-0.17, 0.14, 0.17, 0.56).difference(shapely.box(-0.13, 0.18, 0.13, 0.52)), south.at(c + s, y(floor)), south.right, depth=0.1, side=white["color"], **white)
    for s in (-1.24, -0.58, 0.58, 1.24):
        south.pier(b, c + s - 0.09, c + s + 0.09, y(floor), y(floor + 2.3), 0.13, **white)
    south.ledge(b, c - 1.46, c + 1.46, y(floor + 2.27), y(floor + 2.39), 0.18, **white)
    for t in np.radians([20, 45, 68, 90, 112, 135, 160]):
        f.beam(at(2.42, 0.11), south.at(c + 1.06 * np.cos(t), y(floor + 2.42 + 0.41 * np.sin(t)), 0.11), 0.02, 0.03, **white)
    f.box(at(1.0, 0.13) + np.array(south.right) * 0.45, (0.05, 0.22, 0.05), yaw=F.heading, **IRON)
    # Bronze board, urns with ferns, five concrete steps between sloping cheeks.
    plate(f, shapely.box(-0.36, -0.28, 0.36, 0.28), south.at(c + 2.05, y(floor + 1.55)), south.right, depth=0.05, side=(66, 48, 34), color=(84, 62, 44), mat=METAL)
    for k, words in enumerate(("HOME OF THE", "MEMPHIS CITY BEAUTIFUL", "COMMISSION")):
        f.text(words, south.at(c + 2.05, y(floor + 1.66 - 0.115 * k), 0.052), right=south.right, cap=0.045, font="sorts-mill-goudy", weight=400, depth=0.006, color=(196, 168, 110), mat=PAINT)
    for s in (c - 4.0, c + 4.0):
        urn(f, F(s, V0 + 0.55), y(floor), 0.24, 0.72, plant=(74, 104, 52), color=(212, 212, 208), mat=STONE)
    stone = {"color": (190, 184, 174), "mat": CONCRETE}
    steps(b, F, c, V1, 2.0, floor + 0.4, y(-0.4), 7, stone, cheeks=False, run=0.32)
    for a in (-1, 1):
        u = c + a * 1.2
        q = [F.at(u + o, v, h) for o in (-0.18, 0.18) for v, h in ((V1, y(-0.9)), (V1 - 2.4, y(-0.9)), (V1 - 2.4, y(-0.2)), (V1 - 0.25, y(floor + 0.06)), (V1, y(floor + 0.06)))]
        b.flat(q, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (6, 7, 2, 1), (7, 8, 3, 2), (8, 9, 4, 3)], **stone)
    planting.massey(S, F, c)
    S.place("vv-massey", "Massey House", "A cottage of the 1840s, the oldest house on this stretch of Adams Avenue. Memphis City Beautiful keeps its office here.", [F(*p) for p in ((-4.4, -5.2), (c - 5.0, -5.2), (c - 5.0, V0), (c - 3.1, V0), (c - 3.1, V1), (c + 3.1, V1), (c + 3.1, V0), (c + 5.0, V0), (c + 5.0, -5.2), (11.2, -5.2), (11.2, 11.6), (-4.4, 11.6))], g, y(6.5))


def build(S):
    mallory(S)
    massey(S)
    woodruff(S)
    lee(S)
    planting.garden(S)
