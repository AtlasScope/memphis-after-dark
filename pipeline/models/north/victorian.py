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


def porch(b, f, F, line, posts, floor, y1, stone, trim, skirt, arch=True, slim=0.2, rail=True, pierced=False):
    """Open verandah: line is its outer edge (left to right from outside), posts the distances along it that carry columns.

    pierced: solid panels with a row of quatrefoils between the columns instead of balusters.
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
        for h, w in ((floor + 0.45, slim + 0.12), (floor + 1.05, slim + 0.1), (y1 - 1.35, slim + 0.14), (y1 - 0.85, slim + 0.2)):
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
            rise = min(0.75, w * 0.32)
            head = shapely.box(0, 0, w, rise + 0.12).difference(shapely.affinity.scale(shapely.Point(w / 2, 0).buffer(1, quad_segs=6), w / 2 - 0.02, rise))
            plate(b, head, up(a, y1 - 0.75 - rise), right, depth=0.1, **trim)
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
            for h in (0.14, 0.86):
                b.beam(up(a, floor + h), up(c, floor + h), 0.12, 0.1, **trim)
            n = max(2, int(w / 0.2))
            for k in range(n):
                q = a + (c - a) * (k + 0.5) / n
                f.box(up(q, floor + 0.5), (0.09, 0.64, 0.09), yaw=-float(np.arctan2(t0[1], t0[0])), **trim)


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
    steps(b, F, 0, -8.95, 2.6, 1.35, g, 8, stone)
    for s in (-1, 1):
        b.box(F.at(s * 1.58, -11.13, y(0.7)), (0.76, 0.12, 0.76), yaw=F.heading, **stone)
        f.lathe([(0.22, 0.0), (0.13, 0.06), (0.12, 0.12)], center=F.at(s * 1.58, -11.13, y(0.76)), sides=10, **stone)
        ball(f, F.at(s * 1.58, -11.13, y(1.1)), 0.25, sides=12, **stone)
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
    steps(b, F, 0, -1.9, 1.9, 1.17, g, 7, trim)
    # Verandahs: round the south-west corner, and a short one beside the tower on the east.
    skirt = trim
    porch(b, f, F, [(-10.1, 5.3), (-10.1, -1.2), (-1.86, -1.2)], [0.15, 2.6, 4.6, 6.35, 7.6, 8.2, 11.1, 11.7, 14.5], y(1.17), y(5.45), trim, white, skirt)
    for h, c in ((5.45, (128, 52, 50)), (1.19, (132, 126, 118))):
        lid(b, [F(*q) for q in ((-10.1, -1.2), (-1.86, -1.2), (-1.86, 1.1), (-8.47, 1.1), (-8.47, 5.3), (-10.1, 5.3))], y(h), color=c)
    porch(b, f, F, [(1.86, 1.6), (3.95, 1.6), (3.95, 7.9)], [0.2, 1.95, 2.25, 5.0, 5.6, 8.2], y(1.17), y(5.45), trim, white, skirt)
    porch(b, f, F, [(3.95, 16.0), (3.95, 22.3), (1.9, 22.3)], [0.2, 3.0, 6.0, 8.2], y(1.17), y(5.45), trim, white, skirt)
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
    """Mallory-Neely House: a villa in rose-coloured stucco with brown trim and a square tower under a slate pyramid."""
    F = S.frame(1959.5, 20.5, STREET)
    g = level(81.3)
    b, f = S.on(g)
    y = lambda k: g + k
    rose = {"color": (190, 134, 112), "mat": MATTE}
    tan = {"color": (158, 122, 94), "mat": PAINT}
    pale = {"color": (178, 142, 112), "mat": MATTE}
    slate = {"color": (76, 86, 94), "mat": MATTE}
    win = windows(b, (66, 48, 42), glass=(36, 44, 48), seed=0.63)
    sash, tall = win(1.15, 2.7), win(1.1, 2.9, 1.0)
    block(b, F, -8.4, -9.2, -2.7, 8.4, g - 1.5, y(12.2), "swn", **rose)
    block(b, F, 1.9, -8.6, 8.4, 8.4, g - 1.5, y(12.2), "sen", **rose)
    block(b, F, -8.4, -9.2, 8.4, 8.4, g - 1.5, y(12.2), "n", **rose)
    ring = ccw([F(*p) for p in ((-8.4, -9.2), (-2.7, -9.2), (-2.7, -8.6), (8.4, -8.6), (8.4, 8.4), (-8.4, 8.4))])
    sweep(b, ring, [(0.0, -0.6), (0.1, -0.6), (0.1, 0.0), (0.65, 0.12), (0.65, 0.4), (0.78, 0.55), (-0.3, 0.55)], y=y(12.0), **tan)
    slopes(b, F.rect(-9.0, -9.2, 9.0, 9.0), y(12.5), y(19.4), 8.0, **slate)
    # Cross gables: a broad one over the west part of the front, a small one over a dormer on the east.
    gable(b, [F(*p) for p in ((-2.9, -9.3), (-2.9, -1.0), (-8.5, -1.0), (-8.5, -9.3))], y(12.3), 3.0, over=0.75, thick=0.3, wall=((190, 134, 112), MATTE), **tan)
    gable(b, [F(*p) for p in ((-8.5, 1.5), (-1.0, 1.5), (-1.0, 7.0), (-8.5, 7.0))], y(12.3), 3.0, over=0.75, thick=0.3, wall=((190, 134, 112), MATTE), **tan)
    south, west, right = Face(F, "s", -9.2, rose), Face(F, "w", -8.4, rose), Face(F, "s", -8.6, rose)
    for x, line in ((-5.6, -9.95),):
        plate(b, shapely.box(-0.55, 0, 0.55, 0.3).union(shapely.box(-0.15, -0.35, 0.15, 0.65)), F.at(x, line + 0.7, y(13.3)), south.right, depth=0.08, color=(74, 48, 38), side=(74, 48, 38))
    for s in (-6.35, -4.85):
        pane(b, south, s, y(9.6), 1.0, 2.3, win(1.0, 2.3, 1.0))
        hood(b, south, s, y(9.6), 1.05, 2.35, band=0.2, **pale)
    for s in (-7.0, -4.0):
        pane(b, south, s, y(5.9 + 0.35), 1.15, 2.7, sash)
        hood(b, south, s, y(6.25), 1.15, 2.7, "flat", band=0.2, out=0.25, **tan)
    dormer = Face(F, "s", -8.7)
    dormer.pier(b, 3.9, 6.7, y(9.7), y(12.9), 0.05, **rose)
    gable(b, [F(*p) for p in ((6.9, -8.9), (6.9, -4.0), (3.7, -4.0), (3.7, -8.9))], y(12.9), 1.6, over=0.35, thick=0.25, wall=((190, 134, 112), MATTE), **tan)
    pane(b, Face(F, "s", -8.75, rose), 5.3, y(9.95), 1.45, 2.75, win(1.45, 2.75, 1.0))
    hood(b, Face(F, "s", -8.75, rose), 5.3, y(9.95), 1.5, 2.8, band=0.28, **tan)
    right.ledge(b, 2.1, 7.7, y(8.95), y(9.25), 0.75, **tan)
    a, c = right.span(2.1, 7.7, 0.75)
    e, h = right.span(2.1, 7.7, 0.0)
    b.flat([up(a, y(9.25)), up(c, y(9.25)), up(h, y(9.8)), up(e, y(9.8))], [(0, 1, 2, 3)], **slate)
    brackets(f, right, 2.4, 7.4, y(8.95), 4, h=0.6, out=0.55, **tan)
    for s in (3.4, 6.5):
        pane(b, right, s, y(6.0), 1.2, 2.8, win(1.2, 2.8))
    quoins(b, south, -8.4, -7.7, y(5.9), y(11.4), 0.1, step=0.55, **pale)
    quoins(b, right, 7.75, 8.4, y(5.9), y(11.4), 0.1, step=0.55, **pale)
    quoins(b, west, -9.2, -8.5, y(5.9), y(11.4), 0.1, step=0.55, **pale)
    for s in (-6.0, -2.2, 1.6, 5.4):
        pane(b, west, s, y(6.2), 1.15, 2.7, sash)
        hood(b, west, s, y(6.2), 1.15, 2.7, "flat", band=0.16, **tan)
        pane(b, west, s, y(1.9), 1.1, 2.9, tall)
    for face in (Face(F, "e", 8.4, rose), Face(F, "n", 8.4, rose)):
        for s in (-6.0, 5.0):
            for h in (1.9, 6.2):
                pane(b, face, s, y(h), 1.15, 2.7, sash)
    # Round turret on the east side with a witch's hat of slate.
    t = [F(7.8 + 2.7 * np.cos(k), 0.2 + 2.7 * np.sin(k)) for k in np.linspace(0, 2 * np.pi, 8, endpoint=False) + np.pi / 8]
    front(b, [*t, t[0]], g - 1.5, y(12.2), **rose)
    sweep(b, t, [(0.0, -0.5), (0.1, -0.5), (0.1, 0.0), (0.55, 0.12), (0.55, 0.5), (-0.3, 0.5)], y=y(12.0), **tan)
    spire(b, grow(t, 0.55), y(12.5), y(18.9), **slate)
    for k in (6, 7, 0, 1):
        a, c = np.array(t[k]), np.array(t[(k + 1) % 8])
        d = (c - a) / np.hypot(*(c - a))
        for h, w, part in ((6.2, 2.7, sash), (9.7, 1.9, win(0.95, 1.9, 1.0))):
            m = (a + c) / 2 + out_of(d) * 0.03
            front(b, [m - d * 0.59, m + d * 0.59], y(h), y(h + w), part=part, rows=1, cols=1, **rose)
    # Tower.
    u0, u1, v0, v1 = -2.7, 1.9, -10.9, -6.3
    mid = (u0 + u1) / 2
    top = F.rect(u0, v0, u1, v1)
    front(b, [*ccw(top), ccw(top)[0]], g - 1.5, y(20.2), **rose)
    faces = {"s": (Face(F, "s", v0, rose), mid, u0, u1), "e": (Face(F, "e", u1, rose), (v0 + v1) / 2, v0, v1), "w": (Face(F, "w", u0, rose), (v0 + v1) / 2, v0, v1), "n": (Face(F, "n", v1, rose), mid, u0, u1)}
    for k, (face, m, lo, hi) in faces.items():
        # Corbels in small arches, a sill course, three round-headed openings below the eaves.
        for j in range(8):
            f.box(face.at(lo + (hi - lo) * (j + 0.5) / 8, y(15.35), 0.06), (0.3, 0.3, 0.3), yaw=F.heading, **pale)
        face.ledge(b, lo, hi, y(15.5), y(15.75), 0.12, **rose)
        face.ledge(b, lo, hi, y(16.3), y(16.6), 0.2, **tan)
        for s in (-1.2, 0.0, 1.2):
            pane(b, face, m + s, y(17.1), 0.85, 1.9, win(0.85, 1.9, 1.0))
            hood(b, face, m + s, y(17.1), 0.9, 1.95, band=0.17, out=0.12, **pale)
        if k == "n":
            continue
        for s in (-0.5, 0.5):
            pane(b, face, m + s, y(11.95), 0.85, 2.2, win(0.85, 2.2, 1.0))
        hood(b, face, m, y(11.95), 1.9, 2.75, band=0.2, out=0.12, sill=False, **pale)
    face = faces["s"][0]
    face.ledge(b, mid - 1.25, mid + 1.25, y(11.35), y(11.8), 0.8, **tan)
    brackets(f, face, mid - 1.0, mid + 1.0, y(11.35), 2, h=0.6, out=0.7, w=0.22, **tan)
    for q0, q1 in ((face.at(mid - 1.2, y(12.45), 0.75), face.at(mid + 1.2, y(12.45), 0.75)),):
        b.beam(q0, q1, 0.12, 0.12, **tan)
    for k in range(9):
        f.box(face.at(mid - 1.15 + k * 0.2875, y(12.1), 0.75), (0.09, 0.6, 0.09), yaw=F.heading, **tan)
    for s in (-0.55, 0.55):
        pane(b, face, mid + s, y(7.3), 1.0, 2.6, win(1.0, 2.6, 1.0))
    hood(b, face, mid, y(7.3), 2.15, 3.3, band=0.25, out=0.14, sill=False, **pale)
    face.ledge(b, mid - 1.35, mid + 1.35, y(6.6), y(7.2), 0.14, **pale)
    sweep(b, top, [(0.0, -0.9), (0.1, -0.9), (0.1, -0.35), (0.2, -0.3), (0.2, 0.0), (0.85, 0.12), (0.85, 0.42), (0.98, 0.55), (-0.3, 0.55)], y=y(20.0), **tan)
    spire(b, grow(top, 0.95), y(20.5), y(24.6), **slate)
    f.lathe([(0.32, -0.45), (0.2, -0.1), (0.24, 0.1), (0.12, 0.25), (0.16, 0.5), (0.07, 0.75), (0.13, 0.95), (0.0, 1.2)], center=F.at(mid, (v0 + v1) / 2, y(24.3)), sides=8, color=(70, 76, 80), mat=METAL)
    # Porch across the whole front, its arches level with the door in the tower.
    door = [arch_shape(2.3, 1.7, y(1.7), y(5.0))]
    cut_wall(b, *face.span(u0 - 0.1, u1 + 0.1, 0.35), g - 1.0, y(5.6), door, depth=0.32, behind={"color": (86, 34, 26), "mat": WOOD, "ao": 0.6}, **rose)
    for s in (u0 - 0.1, u1 + 0.1):
        k = -1 if s < mid else 1
        front(b, [F(s, v0 - 0.35), F(s, v0 + 0.5)][:: k], g - 1.0, y(5.6), **rose)
    gate = Face(F, "s", v0 - 0.35)
    for s0, s1 in ((u0 - 0.1, u0 + 0.75), (u1 - 0.75, u1 + 0.1)):
        quoins(b, gate, s0, s1, y(1.6), y(5.5), 0.12, step=0.55, **pale)
    hood(b, gate, mid, y(1.7), 1.75, 3.35, band=0.42, out=0.14, sill=False, **pale)
    skirt = {"color": (34, 36, 42), "mat": MATTE}
    for line, where in (([(-10.4, -4.0), (-10.4, -11.0), (-2.8, -11.0)], [0.15, 3.6, 6.9, 7.2, 10.9, 14.4]), ([(2.0, -11.0), (9.8, -11.0), (9.8, -3.0)], [0.15, 3.7, 7.4, 7.9, 11.5, 15.6])):
        porch(b, f, F, line, where, y(1.7), y(6.0), pale, tan, skirt, slim=0.26)
        lattice(b, f, F, line, where, g - 0.6, y(1.55), pale)
        u = [p[0] for p in line]
        for h, c in ((6.0, (86, 84, 82)), (1.72, (120, 104, 92))):
            lid(b, F.rect(min(u), -11.0, max(u), -8.9), y(h), color=c)
            side = F.rect(-10.4, -8.9, -8.4, -4.0) if u[0] < -5 else F.rect(8.4, -8.9, 9.8, -3.0)
            lid(b, side, y(h), color=c)
    for face, where in ((south, (-7.0, -4.0)), (right, (3.4, 6.5))):
        for s in where:
            pane(b, face, s, y(1.9), 1.2, 3.0, win(1.2, 3.0, 1.0))
            hood(b, face, s, y(1.9), 1.25, 3.05, band=0.25, out=0.1, **pale)
    f.box(gate.at(mid, y(4.3), -0.5), (0.18, 0.3, 0.18), color=(255, 214, 160), mat=LAMP, light=0.6, prog=WITH_LAMPS)
    steps(b, F, mid, v0 - 0.4, 2.1, 1.7, g, 10, pale, cheeks=False)
    for s in (-1, 1):
        for v, h in ((-11.75, 2.12), (-12.7, 1.42), (-13.6, 0.8)):
            b.box(F.at(mid + s * 1.47, v, y(h / 2 - 0.35)), (0.76, h + 0.6, 0.94), yaw=F.heading, **pale)
            b.box(F.at(mid + s * 1.47, v, y(h)), (0.86, 0.12, 1.0), yaw=F.heading, **tan)
        f.lathe([(0.12, 0.0), (0.07, 0.1), (0.2, 0.3), (0.25, 0.52), (0.29, 0.55), (0.0, 0.55)], center=F.at(mid + s * 1.47, -11.75, y(2.18)), sides=10, color=(38, 42, 50), mat=PAINT)
        rail = [F.at(mid + s * 1.0, v, y(h)) for v, h in ((-11.5, 2.6), (-14.4, 0.95), (-14.4, 0.0))]
        f.tube(rail, 0.022, sides=5, color=(40, 42, 46), mat=PAINT)
        f.tube([F.at(mid + s * 1.0, -11.5, y(1.7)), rail[0]], 0.022, sides=5, color=(40, 42, 46), mat=PAINT)
    mast(b, F(-6.3, -13.4), g, y(12.8), r=0.06, color=(220, 220, 216))
    chimney(b, F, 3.2, 4.5, y(14), y(20.6), color=(170, 118, 98))
    chimney(b, F, -6.0, 5.6, y(13), y(18.8), color=(170, 118, 98))
    # Rear wing under a red roof.
    block(b, F, 1.6, 8.4, 9.0, 20.6, g - 1.5, y(8.6), "enw", **rose)
    slopes(b, F.rect(1.2, 8.2, 9.4, 21.0), y(8.6), y(11.2), 3.4, color=(156, 58, 62), mat=CORRUGATED)
    for face, where in ((Face(F, "e", 9.0, rose), (11.0, 14.6, 18.2)), (Face(F, "w", 1.6, rose), (11.0, 14.6, 18.2))):
        for s in where:
            for h in (1.5, 5.4):
                pane(b, face, s, y(h), 1.0, 2.1, win(1.0, 2.1))
    planting.mallory(S, F, g, mid)
    S.place("vv-mallory", "Mallory-Neely House", "Built about 1852 and enlarged to 25 rooms by the cotton merchant James Neely, who bought it in 1883. Most of the furniture is still the family’s own.", F.rect(-10.4, -11.0, 10.4, 20.6), g, y(25.5))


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
    steps(b, F, c, V1, 2.0, floor + 0.2, y(-0.2), 6, stone, cheeks=False, run=0.32)
    for a in (-1, 1):
        u = c + a * 1.2
        q = [F.at(u + o, v, h) for o in (-0.18, 0.18) for v, h in ((V1, y(-0.7)), (V1 - 2.1, y(-0.7)), (V1 - 2.1, y(-0.02)), (V1 - 0.25, y(floor + 0.06)), (V1, y(floor + 0.06)))]
        b.flat(q, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (6, 7, 2, 1), (7, 8, 3, 2), (8, 9, 4, 3)], **stone)
    planting.massey(S, F, c)
    S.place("vv-massey", "Massey House", "A cottage of the 1840s, the oldest house on this stretch of Adams Avenue. Memphis City Beautiful keeps its office here.", [F(*p) for p in ((-4.4, -5.2), (c - 5.0, -5.2), (c - 5.0, V0), (c - 3.1, V0), (c - 3.1, V1), (c + 3.1, V1), (c + 3.1, V0), (c + 5.0, V0), (c + 5.0, -5.2), (11.2, -5.2), (11.2, 11.6), (-4.4, 11.6))], g, y(6.5))


def build(S):
    mallory(S)
    massey(S)
    woodruff(S)
    lee(S)
    planting.garden(S)
