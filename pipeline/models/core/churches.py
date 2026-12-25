"""Calvary, Trinity Lutheran, and the Magevney cottage on Adams Avenue."""
import numpy as np
import shapely

from .kit import *  # noqa: F403
from .site import rect

STAINED = dict(color=(46, 52, 78), mat=GLASS, light=0.018, prog=WITH_LAMPS)  # lit from inside on the evening before Christmas
PLAIN = dict(color=(40, 43, 48), mat=GLASS)


def stained(f, c, w, h0, h1, out, lights=3, rise=None, kcd=0.03):
    """Coloured panes of a large window, faintly lit from the nave: bands of blue, red and gold between the bars."""
    g = gothic(c, w, h0, h1, rise)
    hue = [(58, 74, 132), (128, 52, 58), (176, 132, 64), (64, 104, 92), (92, 66, 120)]
    n = max(3, int((h1 - h0) / 1.15))
    f.sheet(g, out, color=(40, 46, 74), mat=GLASS, light=kcd * 0.7, prog=WITH_LAMPS)
    step, side = (h1 - h0) / n, w / lights
    for i in range(n):
        for k in range(lights):
            x = c - w / 2 + side * (k + 0.5)
            pane = shapely.Polygon([(x - side * 0.33, h0 + step * (i + 0.5)), (x, h0 + step * (i + 0.1)), (x + side * 0.33, h0 + step * (i + 0.5)), (x, h0 + step * (i + 0.9))]).intersection(g)
            f.sheet(pane, out + 0.008, fine=True, color=hue[(i * 2 + k * 3) % 5], mat=GLASS, light=kcd, prog=WITH_LAMPS)


def calvary(p):
    """Calvary Episcopal, 1843, the oldest public building in the city: pink-brown brick, a battlemented tower, grey metal roofs."""
    b, d = p.b, p.d
    red, old = brick(149, 110, 97), brick(160, 103, 82)
    white, stucco, chalk = stone(200, 189, 170), matte(196, 184, 162), paint(234, 233, 228)  # weathered stone; the great window and the louvres are painted
    steel = metal(122, 126, 128) | {"mat": PAINT}
    mid, half, eave, ridge = 4.0, 8.35, 7.4, 17.0
    u0, u1 = -17.0, 13.5
    v0, v1 = mid - half, mid + half
    # Nave: seven bays of lancets between buttresses with white caps.
    for f in (p.face((u0, v0), (u1, v0)), p.face((u1, v1), (u0, v1))):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 1.1, **stucco).wall(0, f.L, 1.1, eave + 0.2, **red)
        n = 7
        w = f.L / n
        for k in range(n):
            lancet(f, w * (k + 0.5), 1.15, 2.0, 6.3, white, STAINED, 1, hood=(0.2, 0.1), rails=(3.1, 4.2, 5.2), bar=0.05)
        at = [w * k for k in range(n + 1)]
        f.blocks([(x - 0.38, x + 0.38, g - 1, 3.4) for x in at], 0.85, 0.0, faces="flr", **red)
        f.blocks([(x - 0.38, x + 0.38, 3.4, 6.2) for x in at], 0.5, 0.0, faces="flr", **red)
        for h, o0, o1, t in ((3.4, 0.9, 0.5, 0.45), (6.2, 0.55, 0.0, 0.7)):
            quads(b, [[f.at(x - 0.42, h, o0), f.at(x + 0.42, h, o0), f.at(x + 0.42, h + t, o1), f.at(x - 0.42, h + t, o1)] for x in at], **white)
            for s_, order in ((-0.42, 1), (0.42, -1)):
                for x in at:
                    b.flat([f.at(x + s_, h, o1), f.at(x + s_, h, o0), f.at(x + s_, h + t, o1)][::order], [(0, 1, 2)], **white)
        for i in range(3):  # stepped brick under the eaves
            f.blocks([(0, f.L, eave - 0.45 + 0.15 * i, eave - 0.3 + 0.15 * i)], 0.06 * (i + 1), 0.0, faces="fb", **red)
    gable(b, u0, v0, u1, v1, eave, ridge, "u", lip=0.55, over=0.0, thick=0.2, **steel)
    k = (ridge - eave) / half
    for side in (-1, 1):  # raised seams of the metal roof
        for x in np.arange(u0 + 0.6, u1, 0.62):
            a, c = up((x, mid + side * (half + 0.5)), eave - 0.5 * k + 0.03), up((x, mid), ridge + 0.03)
            d.beam(a, c, 0.035, 0.05, up=(0, 1, 0), **tone(steel, 1.06))
    d.beam(up((u0, mid), ridge + 0.03), up((u1, mid), ridge + 0.03), 0.24, 0.1, **tone(steel, 0.95))
    # Gables: brick to the west, weathered boards above the chancel.
    west = p.face((u0, v1), (u0, v0))
    peak = lambda f, lo: shapely.Polygon([(0, lo), (f.L, lo), (f.L, eave), (f.L / 2, ridge - 0.05), (0, eave)])
    west.sheet(peak(west, -1.5), 0.0, **red)
    east = p.face((u1, v0), (u1, v1))
    east.sheet(peak(east, 7.2), 0.0, **wood(150, 92, 54))
    # Chancel: steep roof in the middle, flatter ones over the sides, and the great three-light window.
    c1, h_mid, h_side = 21.6, 10.2, 7.9
    a = [(v0 - 0.45, h_side), (mid - 3.9, h_mid), (mid, 14.1), (mid + 3.9, h_mid), (v1 + 0.45, h_side)]
    E = p.face((c1, a[0][0]), (c1, a[-1][0]))
    prof = shapely.Polygon([(0, -1.5), (E.L, -1.5), *[(v_ - a[0][0], h_ - 0.12) for v_, h_ in a[::-1]]])
    big = gothic(E.L / 2, 3.9, 4.2, 11.9, 3.3)
    flatten(b, prof.difference(big), lambda q: E.at(q[:, 0], q[:, 1], 0.0), E.away, **red)
    ring = np.asarray(big.exterior.coords)
    quads(b, [[E.at(*q0, 0.0), E.at(*q0, -0.4), E.at(*q1, -0.4), E.at(*q1, 0.0)] for q0, q1 in zip(ring, ring[1:])], ao=0.75, **chalk)
    stained(E, E.L / 2, 3.9, 4.2, 11.9, -0.38, 3, 3.3, 0.04)
    E.sheet(tracery(E.L / 2, 3.9, 4.2, 11.9, 3, 3.3, 0.2, steps=8), -0.2, -0.38, **chalk)
    E.hood(big, 0.42, 0.1, above=4.2, **chalk)
    E.blocks([(E.L / 2 - 2.45, E.L / 2 + 2.45, 3.95, 4.2)], 0.2, 0.0, **chalk)
    for x in (2.1, 4.6, E.L - 4.6, E.L - 2.1):
        lancet(E, x, 1.25, 2.6, 6.2, white, stucco, 1, hood=(0.17, 0.12))
    for x in (1.7, 4.4, E.L - 4.4, E.L - 1.7):
        E.sheet(arch_shape(x, 0.95, 0.0, 1.5, 0.2, 4), 0.02, **paint(60, 58, 56))
    for (v_, h_), (w_, g_) in zip(a, a[1:]):
        quads(b, [[up((u1 - 0.1, v_), h_), up((c1 + 0.4, v_), h_), up((c1 + 0.4, w_), g_), up((u1 - 0.1, w_), g_)]], **steel)
        quads(b, [[up((c1 + 0.4, v_), h_ - 0.2), up((c1 + 0.4, w_), g_ - 0.2), up((c1 + 0.4, w_), g_), up((c1 + 0.4, v_), h_)]], **tone(steel, 0.6))
        for x in np.arange(u1 + 0.4, c1 + 0.4, 0.62):
            d.beam(up((x, v_), h_ + 0.03), up((x, w_), g_ + 0.03), 0.035, 0.05, up=(0, 1, 0), **tone(steel, 1.06))
    for f in (p.face((u1, a[0][0]), (c1, a[0][0])), p.face((c1, a[-1][0]), (u1, a[-1][0]))):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 1.1, **stucco).wall(0, f.L, 1.1, h_side, **red)
        for x in (1.6, 3.2, 4.9, 6.5):
            lancet(f, x, 0.8, 2.4, 6.2, white, STAINED, 1, hood=(0.15, 0.1))
        for i in range(3):
            f.blocks([(0, f.L, h_side - 0.55 + 0.15 * i, h_side - 0.4 + 0.15 * i)], 0.06 * (i + 1), 0.0, faces="fb", **red)
    # Tower.
    t = (-22.2, 0.45, -15.3, 8.35)
    F = p.faces(t)
    walls_top, corn, para = 25.0, 25.7, 27.4
    door_h = 5.4
    for i, f in enumerate(F):
        m, g = f.L / 2, f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 1.1, **stucco)
        lo = 13.2 if i == 1 else 1.1
        f.wall(0, f.L, lo, walls_top, **old)
        f.wall(0, f.L, walls_top, corn + 0.2, **white)
        for h in ((8.2, 14.2, 20.5) if i != 1 else (20.5,)):
            f.blocks([(0, f.L, h - 0.1, h + 0.12)], 0.12, 0.0, faces="ftb", **white)
        # Louvred belfry window, a blank round disc in a moulded ring, white cornice, stepped battlements.
        lancet(f, m, 1.75, 15.2, 19.8, white, matte(150, 146, 136), 2, hood=(0.28, 0.14), bar=0.12)
        for y in np.arange(15.4, 18.7, 0.24):
            f.blocks([(m - 0.78, m - 0.1, y, y + 0.05), (m + 0.1, m + 0.78, y, y + 0.05)], 0.07, 0.0, faces="ftb", fine=True, **matte(222, 220, 212))
        disc = shapely.Point(m, 22.75).buffer(1.25, quad_segs=7)
        f.sheet(disc, 0.04, **matte(158, 152, 142))
        f.hood(disc, 0.2, 0.15, **white)
        f.run([(0, 0), (0.12, 0.05), (0.12, 0.25), (0.4, 0.42), (0.4, 0.62), (0, 0.7)], corn - 0.45, caps=False, **white)
        f.blocks([(1.1, f.L - 1.1, corn + 0.2, para)], 0.05, -0.35, faces="fb", **old)
        f.blocks([(m - 0.55, m + 0.55, para, 28.9), (1.35, 2.15, para, 28.3), (f.L - 2.15, f.L - 1.35, para, 28.3)], 0.05, -0.35, faces="flr", **old)
        f.blocks([(m - 0.62, m + 0.62, 28.9, 29.04), (1.28, 2.22, 28.3, 28.44), (f.L - 2.22, f.L - 1.28, 28.3, 28.44), (2.22, m - 0.62, para, para + 0.12), (m + 0.62, f.L - 2.22, para, para + 0.12)], 0.12, -0.42, faces="flrtb", **white)
        back = p.face(f.plan(f.L - 1, -0.35), f.plan(1, -0.35))
        back.wall(0, back.L, 26.8, para, **old)
    lid(b, rect(*t), 26.85, **matte(120, 116, 110))
    for q in ((t[0], t[1]), (t[2], t[1]), (t[2], t[3]), (t[0], t[3])):  # eight-sided turrets at the corners
        c = (q[0] + 0.35 * np.sign(-18.75 - q[0]), q[1] + 0.35 * np.sign(4.4 - q[1]))
        prism(b, c, 0.84, 12.4, 28.4, **old)
        for h in (14.2, 20.5, corn + 0.1):
            prism(b, c, 0.98, h - 0.1, h + 0.14, cap=True, **white)
        prism(b, c, 0.98, 28.4, 28.64, cap=True, **white)
        for f in p.faces(ngon(c, 0.84, 8, np.pi / 8)):
            f.blocks([(f.L * 0.16, f.L * 0.84, 28.64, 29.4)], 0.0, -0.22, faces="flrt", **old)
    for i, f in enumerate(F):  # square buttresses below them, every step under a small white gable
        for s0 in (-0.28, f.L - 0.92):
            s1 = s0 + 1.2
            for h0, h1, o in ((-1.5, 5.2, 1.05), (5.2, 9.4, 0.78), (9.4, 13.0, 0.52)):
                f.blocks([(s0, s1, h0, h1)], o, 0.0, faces="flr", **old)
                q = [f.at(s0 - 0.05, h1, o + 0.05), f.at(s1 + 0.05, h1, o + 0.05), f.at((s0 + s1) / 2, h1 + 0.95, o + 0.05)]
                b.flat(q, [(0, 1, 2)], **white)
                k = [f.at(s0 - 0.05, h1, 0.0), f.at(s1 + 0.05, h1, 0.0), f.at((s0 + s1) / 2, h1 + 0.95, 0.0)]
                quads(b, [[q[1], k[1], k[2], q[2]], [k[0], q[0], q[2], k[2]]], **white)
                b.flat([k[0], k[1], q[1], q[0]], [(0, 1, 2, 3)], **(white | {"ao": 0.5}))
    # West door under its white moulded arch, window with crossing tracery, brick cross, steps and rails.
    W = F[3]
    m = W.L / 2
    g = W.low(m, 1.5)
    frame = gothic(m, 3.7, g, door_h + 0.5, 1.5)
    W.sheet(frame, 0.22, 0.0, **white)
    for k_, (w_, h_) in enumerate(((3.1, 5.35), (2.6, 4.95))):
        W.hood(gothic(m, w_, g, h_, 1.2), 0.12, 0.3 - 0.03 * k_, **tone(white, 0.94))
    W.sheet(gothic(m, 2.3, g + 0.9, 4.6, 1.0), 0.24, **paint(126, 34, 32))
    W.blocks([(m - 0.03, m + 0.03, g + 0.9, 4.4), (m - 1.1, m + 1.1, 3.35, 3.5)], 0.28, 0.24, **paint(84, 24, 24))
    W.blocks([(m + e * 0.28 - 0.03, m + e * 0.28 + 0.03, 2.1, 2.5) for e in (-1, 1)], 0.32, 0.24, fine=True, **metal(196, 170, 110))
    W.blocks([(m - 0.1, m + 0.1, 6.35, 7.7), (m - 0.48, m + 0.48, 7.1, 7.3)], 0.08, 0.0, **white)
    lancet(W, m, 2.1, 9.2, 13.0, white, STAINED, 2, hood=(0.42, 0.16), bar=0.14, rails=(10.4,))
    n = 6
    W.blocks([(m - 1.9, m + 1.9, g - 1, g + 0.15 * (n - k)) for k in range(n)], [0.3 + 0.32 * (k + 1) for k in range(n)], 0.0, faces="flrt", **stone(184, 178, 166))
    for s in (m - 1.8, m + 1.8):
        a_, c_ = W.plan(s, 0.35), W.plan(s, 2.3)
        railing(d, [(*a_, g + 0.9), (*c_, g + 0.1)], 0.95, 0.8, "bars", (30, 30, 32))
    # Doors into the aisles beside the tower, each under a small gabled hood.
    for s0, s1 in ((0.0, v1 - t[3]), (v1 - t[1], west.L)):
        c = (s0 + s1) / 2 + (0.3 if s0 == 0 else -0.3)
        q = west.low(c)
        west.sheet(gothic(c, 1.5, q, 3.2, 0.9), 0.03, **paint(110, 32, 30))
        west.hood(gothic(c, 1.5, q, 3.2, 0.9), 0.2, 0.12, above=1.0, **white)
        for e in (-1, 1):
            b.beam(west.at(c + e * 1.15, 3.2, 0.3), west.at(c, 4.35, 0.3), 0.55, 0.14, up=(0, 1, 0), **white)
        west.blocks([(s0, s1, 7.0, 7.2)], 0.12, 0.0, faces="ftb", **white)
        west.blocks([(c - 0.06, c + 0.06, 7.2, 8.4), (c - 0.32, c + 0.32, 7.85, 7.98)], 0.1, 0.0, **white)
    house_ring = _parish_house(p, old, white)
    # Low iron fence along the pavement of Second Street.
    line = [(-24.6, 13.5), (-24.6, 7.2)], [(-24.6, 1.2), (-24.6, -4.5)]
    for q0, q1 in line:
        railing(d, [(*q0, p.low(*q0)), (*q1, p.low(*q1))], 1.0, 1.6, "bars", (28, 28, 30))
    p.place([(t[0], t[1]), (u0, t[1]), (u0, v0), (u1, v0), (c1, a[0][0]), (c1, a[-1][0]), (u1, v1), (u0, v1), (u0, t[3]), (t[0], t[3])], 29)
    p.place(house_ring, 19, "Calvary Parish House", "Parish house of 1903 beside the church, with a Celtic cross on its gable.", "calvary-parish-house", "Footprint and height measured, front reconstructed from photographs")


def _parish_house(p, old, white):
    """The Parish House of 1903: a gabled front towards Second Street, longer and lower behind."""
    b = p.b
    u0, u1, um, v0, v1 = -26.0, 14.9, -15.2, -21.3, -7.4
    slate = matte(112, 88, 74)
    win = pair(1.6, 2.0, frame=(226, 222, 212), use=OFFICE, blinds=0.4)
    W = p.face((u0, v1), (u0, v0))
    g = W.lowest(0, W.L)
    L = W.L
    W.wall(3.4, L, g - 1, 1.2, **stone(182, 176, 164)).wall(0, 3.4, g - 1, 1.2, **stone(182, 176, 164))
    front = shapely.Polygon([(3.4, 1.2), (L, 1.2), (L, 13.2), ((3.4 + L) / 2, 19.7), (3.4, 13.2)])
    W.sheet(front, 0.0, **old)
    m = (3.4 + L) / 2
    for h, w_ in ((2.0, 2.0), (5.1, 2.0)):
        for x in (m - 2.7, m + 2.7) if h < 3 else (m - 3.0, m, m + 3.0):
            W.pane(x - 1.0, x + 1.0, h, h + 2.1, 0.012, (3, 2), bar=0.09, frame=(226, 222, 212), use=OFFICE, blinds=0.4, color=old["color"])
            W.blocks([(x - 1.15, x + 1.15, h + 2.1, h + 2.35), (x - 1.12, x + 1.12, h - 0.16, h)], 0.1, 0.0, **white)
    W.sheet(gothic(m, 1.7, g, 3.6, 1.0), 0.05, **paint(112, 34, 32))
    W.hood(gothic(m, 1.7, g, 3.6, 1.0), 0.3, 0.22, above=g + 0.4, **white)
    W.blocks([(3.4, L, 4.35, 4.95)], 0.08, 0.0, **white)
    W.text("CALVARY PARISH HOUSE", m, 4.5, 0.3, 0.09, "cinzel", weight=700, spacing=0.08, depth=0.012, color=(120, 108, 92))
    lancet(W, m, 3.6, 8.4, 13.2, white, dict(color=(40, 44, 52), mat=GLASS), 3, 2.2, hood=(0.3, 0.14), bar=0.14, rails=(10.0,))
    lancet(W, m, 0.7, 15.0, 16.9, white, matte(120, 116, 106), 1, hood=(0.14, 0.08))
    for e in (-1, 1):  # white copings of the gable and the Celtic cross
        b.beam(W.at(m + e * (L - 3.4) / 2, 13.2, -0.1), W.at(m, 19.8, -0.1), 0.5, 0.2, up=(0, 1, 0), **white)
    cross(b, tuple(W.at(m, 19.75, -0.1)), 1.7, white, 0.6, 0.2, W.t)
    ringx = shapely.Point(m, 20.87).buffer(0.42, quad_segs=4)
    W.sheet(ringx.difference(ringx.buffer(-0.12)), 0.0, -0.2, **white)
    # Stair tower with battlements, buttresses with pinnacles.
    T = p.faces((u0 - 0.3, v1 - 3.4, u0 + 4.0, v1 + 0.1))
    for f in T:
        f.wall(0, f.L, 1.2, 14.0, **old)
        f.blocks([(0, f.L, 12.9, 13.1)], 0.1, 0.0, faces="ftb", **white)
        merlons(f, 0, f.L, 14.0, 0.7, 0.55, 0.7, 0.0, -0.3, old, white)
    for y, dx in ((3.0, 0.0), (6.4, 0.0), (9.6, 0.0)):
        for x in (1.1, 2.3):
            lancet(T[3], x, 0.6, y, y + 1.7, white, PLAIN, 1, hood=(0.1, 0.07))
    lid(b, rect(u0 - 0.3, v1 - 3.4, u0 + 4.0, v1 + 0.1), 13.8, **matte(120, 116, 110))
    for s in (3.4, L - 0.1):
        c = W.plan(s, 0.1)
        prism(b, c, 0.5, -1.5, 13.6, **old)
        for h in (4.4, 8.4, 13.6):
            prism(b, c, 0.6, h - 0.1, h + 0.18, cap=True, **white)
        prism(b, c, 0.4, 13.7, 14.7, **white)
        prism(b, c, 0.5, 14.7, 16.6, top=0, **white)
    # Steep front roof; behind it a long wing, flat in the middle and hipped at the far end.
    gable(b, u0 + 0.1, v0, um, v1 - 3.4, 13.2, 19.6, "u", lip=0.0, over=0.0, **slate)
    back_ = p.face((um, v0), (um, v1 - 3.4))
    back_.sheet(shapely.Polygon([(0, 12.6), (back_.L, 12.6), (back_.L, 13.2), (back_.L / 2, 19.55), (0, 13.2)]), 0.0, **old)
    for f, cols, h in ((p.face((u0, v0), (u1, v0)), 13, 14.2), (p.face((u1, v0), (u1, v1)), 4, 13.1), (p.face((u1, v1), (u0 + 4, v1)), 11, 13.1)):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 1.2, **old)
        f.win(0, f.L, 1.2, 11.8, 3, cols, win, **old)
        f.wall(0, f.L, 11.8, h, **old)
        f.blocks([(0, f.L, h - 0.02, h + 0.18)], 0.08, -0.4, faces="fbt", **white)
    flat, h1, vm = 12.8, 15.5, (v0 + v1) / 2 - 1.0
    lid(b, rect(um, v0 + 0.4, u1, v1), flat, **matte(148, 144, 138))
    p.face((u1, v0 + 0.4), (um, v0 + 0.4)).wall(0, u1 - um, flat, 14.2, ao=0.8, **old)
    a, c = (-2.4, v0 + 0.5), (u1 - 0.3, v1 - 0.4)
    r0, r1 = (1.6, vm), (u1 - 4.4, vm)
    for q in ([(*a, 0), (c[0], a[1], 0), (*r1, 1), (*r0, 1)], [(*c, 0), (a[0], c[1], 0), (*r0, 1), (*r1, 1)]):
        quads(b, [[up(k[:2], h1 if k[2] else flat) for k in q]], **slate)
    for q in ([(c[0], a[1], 0), (*c, 0), (*r1, 1)], [(a[0], c[1], 0), (*a, 0), (*r0, 1)]):
        b.flat([up(k[:2], h1 if k[2] else flat) for k in q], [(0, 1, 2)], **slate)
    b.box(up((-9.5, -9.6), 14.2), (1.5, 2.6, 1.5), color=(178, 184, 188), mat=METAL)
    return rect(u0, v0, u1, v1)


def magevney(p):
    """The Magevney House of the 1830s as photographed in 1973: white clapboards, green shutters, a kitchen wing with its pergola."""
    b, d = p.b, p.d
    white, trim, green = wood(230, 230, 224), paint(236, 236, 230), paint(44, 62, 53)
    shingle, old = matte(94, 91, 92), brick(150, 98, 82)
    sash_ = dict(frame=(236, 236, 230), use=HOUSE, blinds=0.45, color=white["color"])

    def window(f, c, h0, h1, w=0.88, panes=(3, 4), shutters=True, level=0.0):
        f.pane(c - w / 2, c + w / 2, h0, h1, 0.03, panes, bar=0.035, level=level, **sash_)
        f.blocks([(c - w / 2 - 0.08, c + w / 2 + 0.08, h1, h1 + 0.12), (c - w / 2 - 0.1, c + w / 2 + 0.1, h0 - 0.07, h0)], 0.07, 0.0, **trim)
        f.blocks([(c - w / 2 - 0.08, c - w / 2, h0, h1), (c + w / 2, c + w / 2 + 0.08, h0, h1)], 0.035, 0.0, **trim)
        if shutters:
            k = 0.52 * w
            f.blocks([(c - w / 2 - 0.1 - k, c - w / 2 - 0.1, h0 - 0.03, h1 + 0.05), (c + w / 2 + 0.1, c + w / 2 + 0.1 + k, h0 - 0.03, h1 + 0.05)], 0.06, 0.0, **green)

    u0, u1, v0, v1 = -3.1, 6.9, -6.5, -0.2
    S, E, N, W = p.faces((u0, v0, u1, v1))
    base, eave, ridge = 0.45, 4.15, 7.22
    for f in (S, E, N, W):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, base, **old).wall(0, f.L, base, eave, **white)
        f.blocks([(0, 0.13, base, eave), (f.L - 0.13, f.L, base, eave)], 0.025, 0.0, faces="flr", **trim)
    gable(b, u0, v0, u1, v1, eave, ridge, "u", lip=0.28, over=0.22, wall=white, **shingle)
    m = S.L / 2
    window(S, m - 2.92, 1.25, 3.3, level=0.006)
    window(S, m + 2.92, 1.25, 3.3, level=0.006)
    S.pane(m - 0.48, m + 0.48, base + 0.02, 2.58, 0.05, (1, 1), bar=0.11, frame=(40, 50, 46), glass=(40, 52, 48), use=HOUSE, level=0.0, blinds=0.0, color=white["color"])
    S.pane(m - 0.48, m + 0.48, 2.66, 3.12, 0.05, (3, 1), bar=0.035, level=0.012, **(sash_ | {"blinds": 0.0}))
    S.blocks([(m - 0.6, m - 0.48, base, 3.2), (m + 0.48, m + 0.6, base, 3.2), (m - 0.64, m + 0.64, 3.12, 3.28), (m - 0.48, m + 0.48, 2.58, 2.66)], 0.06, 0.0, **trim)
    g = S.low(m, 1.0)
    S.blocks([(m - 0.75, m + 0.75, g - 0.5, base - 0.03)], 0.62, 0.0, faces="flrt", **stone(166, 160, 150))
    window(N, u1 - 4.65, 1.3, 3.2, level=0.004)
    # Two little windows light each end of the attic, one on either side of the chimney.
    for f in (E, W):
        for c in (f.L / 2 - 1.12, f.L / 2 + 1.12):
            window(f, c, 4.42, 5.42, 0.56, (2, 2))
    for u_, x in ((u1 + 0.34, 1), (u0 - 0.31, -1)):  # chimneys stand outside the gables
        vm = (v0 + v1) / 2 + (0.12 if x > 0 else -0.1)
        y = p.low(u_, vm)
        b.box(up((u_, vm), (y - 0.6 + 4.4) / 2), (0.66, 5.0 - y, 1.36 if x > 0 else 1.0), **old)
        b.box(up((u_, vm), 6.3), (0.62, 3.9, 0.86), **old)
        b.box(up((u_, vm), 8.3), (0.76, 0.2, 1.0), **tone(old, 0.9))
        b.box(up((u_, vm), 8.45), (0.5, 0.1, 0.7), **matte(60, 54, 50))
    # The two rooms added later, with their own chimney on the ridge.
    e0, e1, w1, eh, er = u0, 1.5, 9.0, 2.95, 4.28
    ell = p.faces((e0, v1, e1, w1))
    for f in ell[1:]:
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 0.36, **old).wall(0, f.L, 0.36, eh, **white)
        f.blocks([(0, 0.12, 0.36, eh), (f.L - 0.12, f.L, 0.36, eh)], 0.025, 0.0, faces="flr", **trim)
    gable(b, e0, v1 - 0.2, e1, w1, eh, er, "v", lip=0.24, over=0.2, wall=white, **shingle)
    window(ell[2], ell[2].L / 2, 0.86, 2.58, 0.86, level=0.005)
    window(ell[3], 2.6, 0.95, 2.45, 0.8)
    window(ell[3], 6.6, 0.95, 2.45, 0.8, level=0.004)
    for c in (2.0, 5.6):
        ell[1].pane(c - 0.42, c + 0.42, 0.4, 2.4, 0.04, (1, 1), bar=0.1, frame=(40, 50, 46), glass=(40, 52, 48), use=HOUSE, level=0.0, blinds=0.0, color=white["color"])
        ell[1].blocks([(c - 0.54, c - 0.42, 0.36, 2.5), (c + 0.42, c + 0.54, 0.36, 2.5), (c - 0.56, c + 0.56, 2.4, 2.54)], 0.05, 0.0, **trim)
        ell[1].blocks([(c - 0.7, c + 0.7, -0.4, 0.2)], 0.7, 0.0, faces="flrt", **stone(166, 160, 150))
    b.box(up((-0.92, 4.5), 5.05), (1.12, 2.9, 0.72), **old)
    b.box(up((-0.92, 4.5), 6.55), (1.26, 0.2, 0.86), **tone(old, 0.9))
    # White pergola along the wing, where vines grew.
    P = p.face((e1, v1), (e1, 7.2))
    y = p.low(3.7, 3.5)
    for s in np.linspace(0.25, P.L - 0.1, 5):
        b.box(tuple(P.at(s, (y - 0.3 + 2.5) / 2, 2.2)), (0.12, 2.8 - y, 0.12), **trim)
    b.box(tuple(P.at(P.L / 2, 2.52, 2.2)), (0.1, 0.16, P.L), **trim)
    for s in np.arange(0.12, P.L, 0.3):
        d.beam(P.at(s, 2.9, 0.02), P.at(s, 2.6, 2.5), 0.05, 0.11, up=(0, 1, 0), **trim)
    for o in np.arange(0.3, 2.4, 0.3):
        b.beam(P.at(0.0, 2.93 - 0.12 * o, o), P.at(P.L, 2.93 - 0.12 * o, o), 0.11, 0.03, up=(0, 1, 0), **trim)
    # Low white walls hold the garden above the drive and the car park; a gate closes the passage beside the house.
    for u_, a, c, h in ((-6.75, -1.0, 21.5, 0.88), (16.15, -8.4, 9.8, 0.76)):
        ring = rect(u_ - 0.17, a, u_ + 0.17, c)
        walls(b, ring, -2.0, h, **matte(214, 210, 200))
        lid(b, grow(ccw(ring), 0.05), h, **matte(222, 218, 208))
    railing(d, [(-6.6, -0.9, p.low(-6.4, -0.9)), (u0, -0.9, p.low(u0, -0.9))], 1.35, 1.7, "bars", (234, 234, 228), step=0.13)
    railing(d, [(8.3, v0 + 1.2, p.low(8.3, v0 + 1.2)), (8.3, 0.8, p.low(8.3, 0.8))], 1.0, 1.7, "bars", (234, 234, 228), step=0.13)
    # Boarded fence and capped posts towards Adams Avenue, brick walks through the garden.
    vf, um = -14.3, (u0 + u1) / 2
    for q, r in ((-8.6, um - 0.95), (um + 0.95, 14.0)):
        F = p.face((q, vf), (r, vf))
        n = max(2, round(F.L / 2.6))
        for i in range(n):
            s, t = F.L * i / n, F.L * (i + 1) / n
            h = max(F.low(s, 0.0), F.low(t, 0.0))
            F.blocks([(s, t, h + 0.18, h + 0.56)], 0.03, -0.03, faces="fbt", **trim)
            F.blocks([(s, t, h + 0.56, h + 0.62)], 0.07, -0.07, faces="fbt", **trim)
        for i in range(n + 1):
            s = F.L * i / n
            e_ = 0.19 if (i == n) == (q < um - 1) and i in (0, n) else 0.09
            c, h = F.plan(s, 0.0), F.low(s, 0.0)
            b.box(up(c, h + 0.28), (2 * e_, 0.96, 2 * e_), **trim)
            prism(b, c, e_ * 1.6, h + 0.76, h + 0.76 + e_ * 0.9, 4, top=0, turn=np.pi / 4, **trim)
    for q in ((um - 0.62, vf - 0.2, um + 0.62, v0 - 0.6), (3.95, 0.4, 5.1, 19.6), (-1.6, 10.2, 3.95, 11.3), (5.1, 10.2, 13.4, 11.3)):
        line = np.linspace(0, 1, 7)
        long_u = q[2] - q[0] > q[3] - q[1]
        for a, c in zip(line[:-1], line[1:]):
            r = (q[0] + a * (q[2] - q[0]), q[1], q[0] + c * (q[2] - q[0]), q[3]) if long_u else (q[0], q[1] + a * (q[3] - q[1]), q[2], q[1] + c * (q[3] - q[1]))
            pts = [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])]
            quads(d, [[up(k, p.low(*k) + 0.05) for k in pts]], **brick(140, 96, 84))
    p.place([(u0, v0), (u1, v0), (u1, v1), (e1, v1), (e1, w1), (e0, w1)], 7)


def trinity(p):
    """Trinity Lutheran: rough pale ashlar, stepped buttresses, a grey shingled roof and a shingled spire with a gilded cross."""
    b, d = p.b, p.d
    rough, trim = stone(166, 158, 145), stone(214, 206, 190)
    shingle, spire_ = matte(118, 122, 128), matte(188, 182, 170)
    stucco = matte(204, 196, 178)
    u0, u1, v0, v1, cu = -1.0, 12.5, -19.6, 3.0, 5.75
    eave, ridge = 9.9, 16.1
    # Long sides: five bays, a pointed window over a pair of small square ones, buttresses with corbelled heads.
    for f in (p.face((u1, v0), (u1, v1)), p.face((u0, v1), (u0, v0))):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, eave, **rough)
        n = 5
        w = f.L / n
        f.blocks([(0, f.L, 0.7, 0.95), (0, f.L, 4.75, 5.05)], 0.12, 0.0, faces="ftb", **trim)
        for k in range(n):
            c = w * (k + 0.5)
            lancet(f, c, 1.15, 5.6, 8.7, trim, STAINED, 2, hood=(0.13, 0.07), bar=0.07, rails=(6.5, 7.5), steps=5)
            for e in (-0.62, 0.62):
                f.pane(c + e - 0.42, c + e + 0.42, 1.7, 3.5, 0.012, (2, 1), bar=0.06, frame=(120, 116, 106), use=CHURCH, color=rough["color"])
                f.blocks([(c + e - 0.42, c + e + 0.42, 3.5, 4.35)], 0.03, 0.0, faces="flrtb", **stucco)
        for k in range(n + 1):
            x = min(max(w * k, 0.45), f.L - 0.45)
            for h0, h1, o in ((g - 1, 4.9, 0.62), (4.9, 8.0, 0.4)):
                f.blocks([(x - 0.45, x + 0.45, h0, h1)], o, 0.0, faces="flr", **rough)
                quads(b, [[f.at(x - 0.48, h1, o + 0.04), f.at(x + 0.48, h1, o + 0.04), f.at(x + 0.48, h1 + 0.45, o - 0.18), f.at(x - 0.48, h1 + 0.45, o - 0.18)]], **trim)
            for i in range(3):
                f.blocks([(x - 0.45 - 0.3 * (i + 1), x + 0.45 + 0.3 * (i + 1), 8.6 + 0.35 * i, 8.95 + 0.35 * i)], 0.4, 0.0, faces="flrb", **rough)
        f.blocks([(0, f.L, 9.6, eave)], 0.4, 0.0, faces="fb", **rough)
        f.blocks([(0, f.L, eave - 0.05, eave + 0.2)], 0.65, 0.0, faces="fb", **paint(214, 208, 194))
    gable(b, u0, v0, u1, v1, eave, ridge, "v", lip=0.75, over=0.35, thick=0.25, wall=rough, **shingle)
    # South front: a tall window either side of the tower, pairs of lancets below.
    S = p.face((u0, v0), (u1, v0))
    S.wall(0, S.L, S.lowest(0, S.L) - 1, eave, **rough)
    for c in (2.15, S.L - 2.15):
        lancet(S, c, 1.35, 5.7, 9.6, trim, STAINED, 2, hood=(0.17, 0.1), bar=0.08, rails=(7.2, 8.6))
        for e in (-0.45, 0.45):
            lancet(S, c + e, 0.6, 1.8, 4.2, trim, PLAIN, 1, hood=(0.09, 0.07), steps=4)
    S.blocks([(0, S.L, 4.75, 5.05)], 0.12, 0.0, faces="ftb", **trim)
    # Tower with stepped corner buttresses, louvred belfry under small gables, eight-sided spire.
    a = 2.55
    t = (cu - a, -21.0, cu + a, -21.0 + 2 * a)
    belfry, cap = 14.2, 18.9
    F = p.faces(t)
    m = a
    for i, f in enumerate(F):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1 if i != 2 else 9, belfry, **rough)
        f.wall(0, f.L, belfry, cap, **rough)
        f.blocks([(0, f.L, belfry - 0.15, belfry + 0.15)], 0.14, 0.0, faces="ftb", **trim)
        lancet(f, m, 1.35, 15.0, 18.2, trim, matte(74, 72, 70), 1, hood=(0.2, 0.14))
        for y in np.arange(15.15, 17.3, 0.26):
            f.blocks([(m - 0.62, m + 0.62, y, y + 0.07)], 0.08, 0.0, faces="ftb", fine=True, **matte(150, 146, 136))
        for e in (-1, 1):  # steep gable over the belfry window
            b.beam(f.at(m + e * 1.35, 18.0, 0.12), f.at(m, 20.1, 0.12), 0.42, 0.22, up=(0, 1, 0), **trim)
        f.sheet(shapely.Polygon([(m - 1.25, 18.0), (m + 1.25, 18.0), (m, 20.0)]).difference(gothic(m, 1.35, 15.0, 18.2)), 0.05, **rough)
        if i in (0, 1, 3):
            lancet(f, m, 0.8, 9.6, 12.6, trim, PLAIN, 1, hood=(0.12, 0.08))
        for x0, x1 in ((-0.35, 0.65), (f.L - 0.65, f.L + 0.35)):
            for h0, h1, o in ((g - 1, 5.0, 0.95), (5.0, 9.6, 0.68), (9.6, 13.8, 0.42)):
                f.blocks([(x0, x1, h0, h1)], o, 0.0, faces="flr", **rough)
                quads(b, [[f.at(x0 - 0.03, h1, o + 0.04), f.at(x1 + 0.03, h1, o + 0.04), f.at(x1 + 0.03, h1 + 0.5, o - 0.2), f.at(x0 - 0.03, h1 + 0.5, o - 0.2)]], **trim)
    for q in ((t[0], t[1]), (t[2], t[1]), (t[2], t[3]), (t[0], t[3])):
        c = (q[0] + 0.15 * np.sign(cu - q[0]), q[1] + 0.15 * np.sign(-18.4 - q[1]))
        for f in p.faces((c[0] - 0.48, c[1] - 0.48, c[0] + 0.48, c[1] + 0.48)):
            f.wall(0, f.L, 13.6, 18.1, **rough)
            f.blocks([(-0.06, f.L + 0.06, 18.0, 18.2)], 0.06, 0.0, faces="ftb", **trim)
            f.sheet(shapely.Polygon([(-0.05, 18.2), (f.L + 0.05, 18.2), (f.L / 2, 18.95)]), 0.05, **trim)
        tent(b, rect(c[0] - 0.52, c[1] - 0.52, c[0] + 0.52, c[1] + 0.52), 18.2, 19.5, **trim)
    c = (cu, -21.0 + a)
    prism(b, c, 2.95, cap - 0.6, 20.0, top=2.32, **spire_)
    prism(b, c, 2.32, 20.0, 27.3, top=0.2, **spire_)
    for h in np.arange(19.2, 27.0, 0.42):  # courses of shingles
        r = 0.2 + (27.3 - h) / 7.3 * 2.1
        d.tube([up((c[0] + r * np.cos(k), c[1] + r * np.sin(k)), h) for k in np.pi / 8 + np.linspace(0, 2 * np.pi, 9)], 0.03, sides=3, caps=False, **tone(spire_, 0.8))
    for k in range(4):
        x, y = np.cos(k * np.pi / 2), np.sin(k * np.pi / 2)
        r = 0.2 + (27.3 - 23.0) / 7.3 * 2.1
        q = np.array([c[0] + x * (r - 0.15), c[1] + y * (r - 0.15)])
        n = np.array([-y, x]) * 0.32
        f = p.face(q - n + np.array([x, y]) * 0.3, q + n + np.array([x, y]) * 0.3)
        f.blocks([(0, f.L, 22.6, 23.7)], 0.0, -0.7, faces="flr", **trim)
        f.sheet(shapely.box(0.12, 22.7, f.L - 0.12, 23.6), 0.02, **matte(74, 72, 70))
        for e in (-1, 1):
            b.beam(f.at(f.L / 2 + e * 0.45, 23.6, -0.2), f.at(f.L / 2, 24.3, -0.2), 0.62, 0.08, up=(0, 1, 0), **trim)
        f.sheet(shapely.Polygon([(0, 23.7), (f.L, 23.7), (f.L / 2, 24.25)]), 0.01, **trim)
    cone(b, c, [(0.2, 27.2), (0.34, 27.35), (0.26, 27.55), (0.1, 27.7)], 8, **trim)
    cross(b, up(c, 27.6), 1.7, metal(206, 168, 84), 0.6, 0.15)
    # Door on Washington Avenue.
    f = F[0]
    g = f.low(m, 1.5)
    f.sheet(gothic(m, 2.4, g + 0.5, 4.7, 1.6), 0.1, 0.0, **trim)
    f.sheet(gothic(m, 1.8, g + 0.5, 4.2, 1.3), 0.12, **paint(120, 36, 32))
    f.blocks([(m - 0.02, m + 0.02, g + 0.5, 4.1)], 0.14, 0.12, **paint(70, 22, 20))
    f.hood(gothic(m, 2.4, g + 0.5, 4.7, 1.6), 0.2, 0.3, above=2.4, **trim)
    f.blocks([(m - 1.7, m + 1.7, g - 1, g + 0.5 - 0.125 * k) for k in range(4)], [0.9 + 0.32 * k for k in range(4)], 0.0, faces="flrt", **stone(188, 182, 170))
    # North end and the flat stucco school wing.
    end = (0.0, v1, 11.4, 5.3)
    for f in p.faces(end):
        f.wall(0, f.L, -1.5, 10.2, **stucco)
    roof(b, rect(*end), 9.9, 10.3, 0.25, (214, 212, 206), stucco)
    p.face((u1, v1), (u0, v1)).wall(0, u1 - u0, 7, eave, **rough)
    wing = [(-12.2, -5.0), (u0 - 0.05, -5.0), (u0 - 0.05, 5.3), (3.0, 5.3), (3.0, 21.2), (-12.2, 21.2)]
    for i, f in enumerate(p.faces(wing)):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 0.8, **stucco)
        cols = max(1, int(f.L / 3.1))
        f.win(0, f.L, 0.8, 7.8, 2, cols, sash(1.3, 1.9, frame=(140, 134, 122), use=OFFICE, blinds=0.5), **stucco)
        f.wall(0, f.L, 7.8, 8.8, **stucco)
    roof(b, wing, 8.3, 8.8, 0.25, (220, 219, 214), stucco)
    equipment(d, rect(-11, 6, 1.5, 20), 8.3, 4, 1.0, big=False)
    p.place([(u0, v0), (t[0], v0), (t[0], t[1]), (t[2], t[1]), (t[2], v0), (u1, v0), (u1, 5.3), (3.0, 5.3), (3.0, 21.2), (-12.2, 21.2), (-12.2, -5.0), (u0, -5.0)], 29)


# Ornaments -----------------------------------------------------------------------------------------------------------
