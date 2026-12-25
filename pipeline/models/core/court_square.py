"""Around Court Square and up Second Street: hotels, Lowenstein's wholesale house, banks of the 1950s and 60s."""
import numpy as np
import shapely

from .kit import *  # noqa: F403
from .site import rect


def moxy(p):
    """Long white hotel over a dark glass ground floor, glazed gap in the middle, small tower with a hipped roof behind."""
    b, d = p.b, p.d
    white, dark = matte(226, 225, 220), paint(52, 54, 58)
    u0, v0, u1, v1, top = -5.5, -27.5, 9.8, 28.3, 17.0
    S, E, N, W = p.faces((u0, v0, u1, v1))
    first = 4.2
    win = dict(w=1.25, h=1.75, recess=0.12, mull=(0, 0.6), bar=0.045, frame=(58, 60, 64), use=HOTEL, blinds=0.5)
    gap = (23.5, 29.5)
    for q, r, n in ((0, gap[0], 7), (gap[1], E.L, 8)):
        E.win(q, r, first, top, 4, n, win, **white)
        g = E.lowest(q, r)
        w = (r - q) / 5
        E.blocks([(q + w * k - (0.3 if k else 0), q + w * k + (0.3 if k < 5 else 0), g - 1, first) for k in range(6)], 0.0, -0.4, faces="flr", **white)
        for k in range(5):
            E.shop(q + w * k + 0.3, q + w * (k + 1) - 0.3, first - 0.5, 0.35, 0.35, 0.6, 3, None, (40, 42, 45), dark, white, use=HOTEL + ONE_ROOM, level=0.016)
        E.blocks([(q, r, first - 0.5, first)], 0.0, -0.4, faces="fb", **white)
        E.run([(0, 0), (0.1, 0), (0.1, 0.22), (0, 0.26)], first - 0.05, q, r, **matte(212, 210, 204))
    E.hollow(*gap, E.lowest(*gap) - 1, 16.5, 1.4, "lrt", **white).wall(*gap, 16.5, top, **white)
    E.sub(*gap, -1.4).pane(0, 6, first, 16.5, 0, (4, 4), bar=0.08, frame=(44, 46, 50), use=HOTEL, level=0.02, blinds=0.2)
    E.sub(*gap, -1.4).pane(0, 6, E.lowest(*gap), first, 0, (4, 1), bar=0.08, frame=(44, 46, 50), use=HOTEL + ONE_ROOM, seed=LOBBY, level=0.03, shop=True, blinds=0.0)
    for f, n in ((W, 16), (S, 4), (N, 4)):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, first - 1.0, **matte(206, 204, 198))
        f.win(0, f.L, first - 1.0, top, 4, n, win | dict(w=1.15), **white)
    for f in (S, E, N, W):
        f.wall(0, f.L, top, top + 0.14, **white)
        f.run([(0, 0), (0.18, 0.08), (0.18, 0.3), (-0.25, 0.34)], top + 0.12, caps=False, **matte(232, 231, 226))
    roof(b, rect(u0, v0, u1, v1), 16.7, top + 0.45, 0.25, (96, 98, 104), white)
    tower = (-7, -12, 3, -2.5)
    T = p.faces(tower)
    for i, f in enumerate(T):
        f.wall(0, f.L, -1.5 if i == 3 else 16.3, 21.8, **white)
        f.win(0, f.L, 17.6, 20.6, 1, 3, dict(w=1.3, h=1.5, recess=0.15, frame=(58, 60, 64), use=HOTEL), out=0.01, **white)
    tent(b, rect(*tower), 21.8, 24.6, 0.55, **metal(112, 116, 122) | {"mat": PAINT})
    letters(T[3], "moxy", T[3].L / 2, 13.2, 1.9, paint(40, 40, 44), "damion", 0.22, out=0.12, depth=0.08)
    house(b, rect(3.0, -10, 5.6, -3), 16.6, 19.5, white)
    equipment(d, rect(-4.5, 4, 9, 26), 16.7, 5, 0.9, big=False)
    equipment(d, rect(-4.5, -26, 9, -13), 16.7, 6, 0.7, big=False)
    # Steel arch over the entrance and a slatted pergola over the tables.
    steel = paint(48, 50, 54)
    a = np.linspace(0, np.pi, 9)
    for u in (10.1, 12.0, 13.9):
        line = [up((u, 1.0 - 2.9 * np.cos(k)), 3.6 + 2.1 * np.sin(k)) for k in a]
        d.tube(line, 0.07, sides=5, **steel)
        for v in (-1.9, 3.9):
            d.beam(up((u, v), p.low(u, v) - 0.3), up((u, v), 3.6), 0.12, 0.12, up=(1, 0, 0), **steel)
    for k, e in zip(a, a[1:]):  # canvas over it, seen from above and from below
        (v0_, y0), (v1_, y1) = [(1.0 - 2.9 * np.cos(t), 3.62 + 2.1 * np.sin(t)) for t in (k, e)]
        sheet_ = [up((13.9, v0_), y0), up((13.9, v1_), y1), up((10.1, v1_), y1), up((10.1, v0_), y0)]
        quads(b, [sheet_], **paint(74, 78, 84))
        quads(b, [sheet_[::-1]], ao=0.6, **paint(74, 78, 84))
    for v in np.arange(-20, -7.9, 4.0):
        for u in (10.4, 13.6):
            d.beam(up((u, v), p.low(u, v) - 0.3), up((u, v), 3.0), 0.1, 0.1, up=(1, 0, 0), **steel)
    for u in (10.4, 13.6):
        d.beam(up((u, -20.2), 3.05), up((u, -7.8), 3.05), 0.1, 0.14, caps=True, **steel)
    for v in np.arange(-20, -7.7, 0.5):
        d.beam(up((10.1, v), 3.16), up((13.9, v), 3.16), 0.05, 0.1, caps=True, **steel)
    p.place((-6.5, v0, u1, v1), 24)


def lowenstein_wh(p):
    """B. Lowenstein & Brothers, 1886: rough stone below, red brick and white arches above, a two-storey arch for a door."""
    b, d = p.b, p.d
    tan, white = stone(176, 156, 126), stone(224, 220, 206)
    red, terra = brick(150, 78, 64), stone(146, 66, 52)
    u, v = 22.55, 11.8
    S, E, N, W = p.faces((-u, -v, u, v))
    frame = (226, 224, 214)
    L = W.L
    pier = [(0, 1.15), (6.15, 7.35), (L - 7.35, L - 6.15), (L - 1.15, L)]
    bay = [(1.15, 6.15), (7.35, L - 7.35), (L - 6.15, L - 1.15)]
    s1, s2, s4, s5, fr, top = 5.0, 10.2, 18.9, 19.7, 23.0, 25.9  # heights where the storeys and bands start
    g = W.lowest(0, L)
    # Rough stone piers of the lower storeys with carved capitals.
    W.blocks([(q, r, g - 1, s1 - 0.7) for q, r in pier] + [(q, r, s1 + 0.9, s2 - 0.6) for q, r in pier], 0.12, -0.75, faces="flr", **tan)
    for q, r in pier:
        W.blocks([(q + 0.04, r - 0.04, h, h + 0.42) for h in np.arange(0.5, s1 - 0.9, 0.56)] + [(q + 0.04, r - 0.04, h, h + 0.42) for h in np.arange(s1 + 1.0, s2 - 0.9, 0.56)], 0.2, 0.12, fine=True, **tone(tan, 1.06))
    W.blocks([(q - 0.08, r + 0.08, s1 - 0.7, s1) for q, r in pier], 0.24, -0.75, **tone(tan, 1.08))
    LEAVES.press(d, W, [(q + r) / 2 for q, r in pier], s1 - 0.68, 0.25, 1.0)
    for i in (0, 2):
        q, r = bay[i]
        m = (q + r) / 2
        # Street level: two tall windows parted by a white column.
        W.blocks([(q, r, g - 1, 0.75)], -0.35, -0.75, faces="ft", **tan)
        W.pane(q, m - 0.2, 0.75, 3.3, -0.7, (1, 1), bar=0.07, frame=frame, shop=True, use=OFFICE, level=0.014)
        W.pane(m + 0.2, r, 0.75, 3.3, -0.7, (1, 1), bar=0.07, frame=frame, shop=True, use=OFFICE, level=0.014)
        for a, c in ((q, m - 0.2), (m + 0.2, r)):
            W.pane(a, c, 3.3, s1, -0.7, (2, 1), bar=0.06, frame=frame, use=OFFICE)
        W.blocks([(m - 0.2, m + 0.2, 0.75, s1)], -0.64, -0.75, faces="flr", **paint(*frame))
        POST.press(b, W, [m], g, -0.42, (s1 - g) / 5.0)
        W.blocks([(q, r, s1, s1 + 0.9)], 0.05, -0.75, faces="fbt", **tan)
        # Second storey: two arches in white surrounds.
        arches(W, [q + 1.33, r - 1.33], 1.7, 8.0, s1 + 0.9, s2 - 0.55, s1 + 1.05, 0.35, white, dict(mull=(1, 2), bar=0.07, frame=frame, use=OFFICE, color=white["color"]), (0.2, 0.09, tone(white, 1.03)), s0=q, s1=r, reveal=white, out=-0.25)
        # Third and fourth storeys: paired windows under one great arch.
        W.blocks([(q, r, s2 + 0.05, s2 + 0.5)], -0.1, -0.5, faces="ft", **white)
        for a, c in ((q + 0.42, m - 0.28), (m + 0.28, r - 0.42)):
            W.pane(a, c, s2 + 0.5, 13.6, -0.42, (2, 2), bar=0.06, frame=frame, use=OFFICE)
        W.blocks([(q, q + 0.42, s2 + 0.5, 13.6), (m - 0.28, m + 0.28, s2 + 0.5, 13.6), (r - 0.42, r, s2 + 0.5, 13.6), (q, r, 13.6, 14.35)], -0.12, -0.5, faces="flrtb", **white)
        arches(W, [m], 4.1, 16.0, 14.35, s4 - 0.05, 14.55, 0.35, white, dict(mull=(2, 2), bar=0.12, frame=frame, use=OFFICE, color=white["color"]), (0.34, 0.12, tone(white, 1.04)), s0=q, s1=r, steps=14, reveal=white, out=-0.12)
        CARVED.press(d, W, [q + 0.42, r - 0.42], 17.75, -0.1, 0.62)
    # The middle: an arch over two storeys with glass doors in it, its corners carved.
    q, r = bay[1]
    m, w = (q + r) / 2, 7.2
    arch = arch_shape(m, w, g + 0.02, 9.3, w / 2, 18)
    W.cut([arch], g - 1, s2 - 0.55, 0.9, q, r, -0.1, reveal=white, **tone(white, 0.97))
    W.hood(arch, 0.55, 0.1, above=5.7, back=-0.1, **white)
    W.hood(arch.buffer(0.62, join_style="mitre"), 0.14, 0.18, above=5.7, back=0.0, fine=True, **tone(white, 1.04))
    inner = W.sub(m - w / 2, m + w / 2, -0.95)
    inner.pane(0, w, g + 0.02, 9.35, 0.0, (6, 6), bar=0.07, frame=(222, 222, 216), shop=True, use=OFFICE + ONE_ROOM, seed=LOBBY, level=0.02, blinds=0.0)
    inner.pane(w / 2 - 1.0, w / 2 + 1.0, g + 0.02, 2.5, 0.08, (2, 1), bar=0.12, frame=(232, 232, 226), shop=True, use=OFFICE + ONE_ROOM, seed=LOBBY, level=0.03, blinds=0.0)
    inner.blocks([(0, w, 3.05, 3.35)], 0.12, 0.0, **paint(226, 226, 220))
    CARVED.press(d, W, [m - 3.45, m + 3.45], 8.35, -0.08, 0.95)
    n = 3
    step = (r - q) / n
    for k in range(n):
        a = q + step * k
        W.blocks([(a, a + 0.3, s2 + 0.05, s4), (a + step - 0.3, a + step, s2 + 0.05, s4), (a + step / 2 - 0.13, a + step / 2 + 0.13, s2 + 0.05, s4)], -0.12, -0.5, faces="flr", **white)
        for h0, h1 in ((s2 + 0.45, 13.8), (14.6, s4 - 0.35)):
            W.pane(a + 0.3, a + step - 0.3, h0, h1, -0.42, (2, 2), bar=0.06, frame=frame, use=OFFICE)
        W.blocks([(a, a + step, s2 + 0.05, s2 + 0.45), (a, a + step, 13.8, 14.6), (a, a + step, s4 - 0.35, s4)], -0.2, -0.5, faces="ftb", **white)
    # Red brick piers with terracotta panels and white bands between.
    W.blocks([(q, r, s2, s4) for q, r in pier], 0.1, -0.5, faces="flr", **red)
    W.blocks([(q - 0.03, r + 0.03, h, h + 0.32) for q, r in pier for h in (13.55, 15.1)], 0.13, 0.0, **white)
    for h, t in ((11.0, 2.2), (15.7, 2.6)):
        W.blocks([(q + 0.16, r - 0.16, h, h + t) for q, r in pier], 0.15, 0.1, **terra)
        CARVED.press(d, W, [(q + r) / 2 for q, r in pier], h + t * 0.55, 0.16, 0.7, (126, 52, 42))
        CARVED.press(d, W, [(q + r) / 2 for q, r in pier], h + t * 0.12, 0.16, 0.7, (126, 52, 42))
    W.blocks([(q - 0.1, r + 0.1, s4 - 0.55, s4) for q, r in pier], 0.24, 0.0, **terra)
    # Bands, bracketed cornices, the arcade of the top storey.
    line = [(-u, v), (-u, -v)]
    run(b, line, [(0, 0), (0.12, 0), (0.4, 0.3), (0.55, 0.36), (0.55, 0.6), (0.7, 0.78), (0.7, 0.92), (0, 1.0)], s1, **tan)
    W.studs(W.row(0.52), 0.24, s1 + 0.08, s1 + 0.34, 0.5, 0.1, **tone(tan, 0.9))
    run(b, line, [(-0.3, 0), (0.12, 0), (0.3, 0.2), (0.45, 0.28), (0.45, 0.5), (0.6, 0.62), (-0.22, 0.74)], s2 - 0.6, **tan)
    run(b, line, [(-0.2, 0), (0.1, 0), (0.15, 0.25), (0.45, 0.45), (0.65, 0.5), (0.65, 0.72), (0.75, 0.85), (-0.12, 1.0)], s4 - 0.1, **white)
    for (q, r), n in zip(bay, (3, 6, 3)):
        w = (r - q) / n
        c = [q + w * (k + 0.5) for k in range(n)]
        arches(W, c, w - 0.42, 21.35, s5 + 0.1, fr, s5 + 0.45, 0.45, white, dict(mull=(1, 2), bar=0.06, frame=frame, use=OFFICE, color=white["color"]), (0.13, 0.08, tone(white, 1.04)), s0=q, s1=r, steps=8, reveal=white, out=-0.1)
        SLIM.press(d, W, [q + w * k for k in range(1, n)], s5 + 0.42, -0.08)
    W.blocks([(q, r, s5 + 0.1 + 0.55 * k, s5 + 0.1 + 0.55 * (k + 1)) for q, r in pier for k in range(0, 6, 2)], 0.08, -0.5, faces="flr", **red)
    W.blocks([(q, r, s5 + 0.1 + 0.55 * k, s5 + 0.1 + 0.55 * (k + 1)) for q, r in pier for k in range(1, 6, 2)], 0.08, -0.5, faces="flr", **white)
    W.wall(0, L, fr, 24.2, 0.02, **tone(white, 0.88))
    run(b, line, [(-0.12, 0), (0, 0), (0.16, 0.04), (0.16, 0.18), (0, 0.22)], fr, **white)
    letters(W, "B.LOWENSTEIN & BROS", L / 2, 23.35, 0.62, tone(white, 1.05), "alfa-slab-one", 0.0, spacing=0.03, out=0.14, depth=0.13, side=(168, 160, 144))
    W.wall(0, L, 24.2, top, **red)
    run(b, line, [(0, 0), (0.12, 0.03), (0.12, 0.2), (-0.35, 0.25), (-0.35, 0.0)], top - 0.08, **tone(tan, 0.95))
    # Jefferson Avenue: the same storeys in plainer brick; the alley side painted.
    N.wall(0, N.L, N.lowest(0, N.L) - 1, 1.0, **tan)
    for h0, h1, rows, w_, h_ in ((1.0, s1, 1, 1.5, 2.7), (s1, s2 - 0.1, 1, 1.5, 2.9), (s2 - 0.1, s4, 2, 1.5, 2.7), (s4, fr + 0.3, 1, 1.4, 2.4)):
        N.win(0, N.L, h0, h1, rows, 14, sash(w_, h_, arch=0.35, frame=frame, use=OFFICE), **red)
    N.wall(0, N.L, fr + 0.3, top, **red)
    for h in (s1, s2 - 0.3, s4, fr + 0.3):
        N.run([(0, 0), (0.14, 0.04), (0.14, 0.3), (0, 0.36)], h, **white)
    faded = brick(196, 176, 164)
    E.wall(0, E.L, E.lowest(0, E.L) - 1, 1.0, **faded)
    E.win(0, E.L, 1.0, 24.0, 5, 8, sash(1.3, 2.4, arch=0.3, frame=frame, use=OFFICE), **faded)
    E.wall(0, E.L, 24.0, top, **faded)
    S.wall(0, S.L, S.lowest(0, S.L) - 1, 4.0, **red)
    S.win(0, S.L, 4.0, 24.0, 4, 11, sash(1.2, 2.2, arch=0.3, frame=frame, use=OFFICE), **red)
    S.wall(0, S.L, 24.0, top, **red)
    roof(b, rect(-u, -v, u, v), 25.1, top, 0.35, (150, 152, 152), red)
    equipment(d, rect(-18, -9, 20, 10), 25.1, 13, 0.7, big=False)
    p.place((-u, -v, u, v), 26)


def courtyard(p):
    """Hotel of stucco with red bays, a glazed drum at the corner, white cornices of several heights and a small pool court."""
    b, d = p.b, p.d
    cream, white, red = matte(208, 194, 164), paint(232, 230, 222), matte(180, 96, 74)
    stone_ = stone(188, 176, 156)
    top, first, step = 26.0, 4.4, 3.08
    win = dict(w=1.75, h=1.65, recess=0.12, mull=(0.87, 0), bar=0.05, frame=(226, 224, 214), use=HOTEL, blinds=0.5)
    ring = [(-26, -4), (8, -4), (8, -13), (21, -13), (21, 11.6), (17.6, 15.6), (13.4, 16.8), (13.4, 18.8), (-26, 18.8)]
    F = p.faces(ring)
    E, N, W, S1, S2, S3 = F[3], F[7], F[8], F[0], F[1], F[2]
    # Main Street: a middle bay of glass under a curved pediment, red bays beside it.
    g = E.lowest(0, E.L)
    cuts = [(0, 4.2, red, 1), (4.2, 9.0, cream, 1), (9.0, 13.2, red, 1), (13.2, 17.4, None, 1), (17.4, 21.6, red, 1), (21.6, E.L, cream, 1)]
    for q, r, look, n in cuts:
        out = 0.45 if look is red else 0.0
        if look is None:
            E.pane(q, r, first, top - 1.0, -0.25, (3, 14), bar=0.07, frame=(214, 214, 206), use=HOTEL, level=0.012, blinds=0.1)
            E.hollow(q, r, first, top - 1.0, 0.25, "lrt", **cream)
            m = (q + r) / 2
            head = arch_shape(m, 6.0, top - 1.0, top + 2.4, 1.5, 12)
            E.sheet(head, 0.35, -0.5, **white)
            flatten(b, head, lambda x: E.at(x[:, 0], x[:, 1], -0.5), -E.away, True, **white)
            E.sheet(shapely.Point(m, top + 0.7).buffer(0.75, quad_segs=6), 0.42, 0.3, **paint(70, 110, 84))
            letters(E, "COURTYARD", m, top - 0.75, 0.42, paint(60, 104, 74), "montserrat", 0.16, weight=700, out=0.37, depth=0.05)
            continue
        E.win(q, r, first, top - 0.9, 7, n, win, out=out, **look)
        crown = 1.0 if q > 19 else 1.0 if q < 9 else 3.1
        E.wall(q, r, top - 0.9, top + crown, out=out, **white)
        if out:
            E.blocks([(q, r, first, top - 0.9)], out, 0.0, faces="lr", **look)
            E.blocks([(q, r, top - 0.9, top + crown)], out, -0.3, faces="lrti", **white)
            E.blocks([(q, r, first, first)], out, 0.0, faces="b", **look)
            E.run([(0, 0), (0.22, 0.1), (0.22, 0.4), (-0.75, 0.45), (-0.75, 0.2)], top + crown - 0.3, q, r, out=out, **white)
    n = 7
    w = E.L / n
    E.blocks([(w * k - (0.35 if k else 0), w * k + (0.35 if k < n else 0), g - 1, first - 0.6) for k in range(n + 1)], 0.0, -0.4, faces="flr", **stone_)
    E.blocks([(0, E.L, first - 0.6, first)], 0.12, -0.4, faces="ftb", **stone_)
    for k in range(n):
        E.shop(w * k + 0.35, w * (k + 1) - 0.35, first - 0.6, 0.35, 0.45, 0.7, 3, ((k + 0.5) * w, 2.0) if k == 3 else None, (70, 78, 72), stone_, stone_, use=HOTEL + ONE_ROOM, level=0.02, number="75")
        if k != 3:
            E.awning(w * k + 0.4, w * (k + 1) - 0.4, 3.0, 1.0, 0.7, (52, 92, 72), 0.2)
    # The other sides.
    for f, cols in ((N, 10), (W, 6), (S1, 9), (S2, 2), (S3, 3), (F[4], 1), (F[5], 1), (F[6], 0)):
        gg = f.lowest(0, f.L)
        f.wall(0, f.L, gg - 1, first, **stone_)
        if cols:
            f.win(0, f.L, first, top - 0.9, 7, cols, win, **cream)
        else:
            f.wall(0, f.L, first, top - 0.9, **cream)
        f.wall(0, f.L, top - 0.9, top + 1.0, **white)
    for q in (8.5, 24.0):
        N.blocks([(q, q + 4.0, first, top + 1.6)], 0.4, 0.0, faces="lrtbi", **red)
        N.win(q, q + 4.0, first, top + 1.6, 7, 1, win, out=0.4, **red)
    sweep(b, ring, [(0, 0), (0.25, 0.12), (0.25, 0.42), (0, 0.5)], top + 0.5, **white)
    roof(b, ring, top - 0.3, top + 1.0, 0.3, (222, 222, 218), white)
    for a, c, h in (((13.4, 18.8), (2.8, 18.8), 3.1), ((21, 11.6), (21, 2.0), 3.1)):  # the taller stretches near the corner drum
        f = p.face(a, c) if a[0] == 13.4 else p.face(c, a)
        f.blocks([(0, f.L, top + 0.9, top + h)], 0.0, -0.4, faces="flrt", **white)
        r = p.face(f.plan(f.L, -0.4), f.plan(0, -0.4))
        r.wall(0, r.L, top - 0.3, top + h, **white)
        f.run([(0, 0), (0.25, 0.12), (0.25, 0.42), (-0.4, 0.5), (-0.4, 0.3)], top + h - 0.4, **white)
    # Round glazed drum at the corner of Main and the lane.
    drum = ngon((16.4, 13.8), 3.7, 18)
    for f in p.faces(drum):
        f.win(0, f.L, first, first + 7 * step, 7, 1, dict(w=1.12, h=2.3, recess=0.05, bar=0.05, frame=(214, 214, 206), use=HOTEL, blinds=0.4), **white)
        f.wall(0, f.L, f.low(0) - 1, first, **stone_)
        f.wall(0, f.L, first + 7 * step, 30.2, **white)
    cone(b, (16.4, 13.8), [(3.7, 30.0), (4.1, 30.25), (4.1, 30.6), (3.6, 30.7), (3.4, 31.0), (0, 31.2)], 24, **white)
    for r, h in ((rect(-9, 9.5, 2, 15), 29), (rect(-18, 10, -13, 13), 29), (rect(13, 2, 20.6, 5.5), 29), (rect(-25.6, 1, -22, 10), 29), (rect(-9, -3.6, -2.5, 0), 29.6)):
        house(b, r, top - 0.6, h, white, (222, 222, 218))
    # Low parts to the south, with the pool behind the lobby.
    for r, h in ((rect(-5, -22, 8, -4), 10.2), (rect(-13, -19, -5, -4), 5.4), (rect(8, -19, 21, -13), 10.6)):
        for f in p.faces(r):
            f.wall(0, f.L, f.lowest(0, f.L) - 1.2, 1.2, **stone_)
            f.win(0, f.L, 1.2, h - 0.2, max(1, int(h / 4.4)), max(2, int(f.L / 3.6)), win | dict(h=2.0), **cream).wall(0, f.L, h - 0.2, h + 0.1, **white)
        roof(b, r, h - 0.6, h + 0.1, 0.25, (214, 214, 210), white)
    lid(b, rect(-11.6, -16.5, -8.6, -11.5), 4.86, color=(96, 168, 178), mat=GLASS)
    lid(b, rect(-12.4, -17.4, -7.6, -10.6), 4.84, [rect(-11.6, -16.5, -8.6, -11.5)], **matte(206, 190, 168))
    equipment(d, rect(-24, -3, 7, 9), top - 0.5, 17, 1.2, keep=[rect(-9, -3.6, -2.5, 0), rect(-25.6, 1, -22, 10)], big=False)
    p.place(ring, 31)
    p.clear((-13, -22, 21, 19))


def mbt(p):
    """Memphis Bank and Trust tower: cream piers and teal glass on two storeys of dark granite, a blank north wall."""
    b, d = p.b, p.d
    cream, granite, steel = stone(238, 231, 210), stone(98, 98, 100), metal(176, 178, 178)
    pale, painted_ = paint(206, 208, 200), brick(198, 189, 158)
    u0, v0, u1, v1 = -13.55, -11.8, 13.55, 11.7
    S, E, N, W = p.faces((u0, v0, u1, v1))
    base, step, top = 8.6, 3.62, 45.4
    glass = dict(w=1.42, h=1.85, recess=0.06, mull=(0, 1.25), bar=0.06, frame=(196, 198, 190), glass=(36, 84, 90), mirror=0.3, use=OFFICE, blinds=0.55, lift=0.35)
    for f, groups in ((S, [3, 4, 4, 3]), (W, [3] * 4)):
        w = f.L / 4
        g = f.lowest(0, f.L)
        f.bays(base, base + 10 * step, 10, groups, 1.46, glass, 0.35, None, cream, pale)
        f.wall(0, f.L, base + 10 * step, top, **cream)
        f.run([(0, 0), (0.18, 0.05), (0.18, 0.55), (0, 0.6)], base - 0.1, caps=(f is W, f is S), **cream)
        f.blocks([(w * k - (0.65 if k else 0), w * k + (0.65 if k < 4 else 0), g - 1, base - 1.0) for k in range(5)], 0.0, -0.6, faces="flr", **granite)
        f.blocks([(0, f.L, base - 1.0, base)], 0.0, -0.6, faces="fb", **granite)
        for k in range(4):
            q, r = w * k + 0.65, w * (k + 1) - 0.65
            if k in (0, 3):  # a door in the outer bays of both fronts, under a canopy
                f.shop(q, r, 3.5, 0.55, 0.1, 0.0, 1, ((q + r) / 2, 1.9), (190, 192, 190), granite, granite, use=OFFICE + ONE_ROOM, level=0.02, number="44" if f is W else None)
                f.blocks([(q, r, 3.5, 4.1)], 0.0, -0.6, faces="fbt", **granite)
                f.pane(q, r, 4.1, base - 1.0, -0.55, (3, 3), bar=0.07, frame=(196, 198, 192), use=OFFICE, blinds=0.8)
            else:
                h = f.highest(q, r)
                f.blocks([(q, r, g - 1, h + 0.5)], -0.3, -0.6, faces="ft", **granite)
                f.pane(q, r, h + 0.5, base - 1.0, -0.55, (3, 5), bar=0.07, frame=(196, 198, 192), use=OFFICE, blinds=0.8)
    # Stainless canopies: one bends round the corner, one stands over the last door of either front.
    for f, q, r, deep in ((S, -2.3, 5.8, 2.3), (W, W.L - 6.2, W.L + 2.3, 2.3), (S, S.L - 6.6, S.L, 1.9), (W, 0.0, 5.6, 1.6)):
        f.blocks([(q, r, 3.45, 3.95)], deep, 0.0, **steel)
        f.blocks([(q, r, y, y + 0.05) for y in (3.55, 3.68, 3.81)], deep + 0.03, deep - 0.01, faces="ftb", fine=True, **tone(steel, 0.7))
    # The sign: a board that stands out from the corner over the crossing.
    c, out = np.array([u0, v0]), np.array([-0.7071, -0.7071])
    for a, e in ((c + out * 0.35, c + out * 3.85), (c + out * 3.85, c + out * 0.35)):
        f = p.face(a, e)
        f.blocks([(0, f.L, 9.2, 14.7)], 0.16, 0.0, faces="flrtb", **paint(232, 234, 230))
        f.text("44", f.L / 2, 11.75, 2.1, 0.17, "old-standard-tt", weight=700, wide=2.75, color=from_photo(44, 62, 60), mat=PAINT)
        f.text("N. Second", f.L / 2, 10.25, 0.56, 0.17, "old-standard-tt", weight=700, wide=2.8, color=from_photo(44, 62, 60), mat=PAINT)
    f = p.face(c, c + out * 3.5)
    f.blocks([(0, 0.5, y, y + 0.14) for y in (9.7, 11.9, 14.2)], 0.1, -0.1, **paint(40, 42, 44))
    # North: painted brick without a window but for the stair by the far end, traces of a neighbour long gone below.
    g = N.lowest(0, N.L)
    x = lambda u: u1 - u
    N.wall(0, x(-11.85), 9.0, top, **painted_)
    N.wall(x(-11.85), N.L, 12.8, top, **tone(cream, 0.72))
    N.wall(x(-11.85), N.L, 9.0, 12.8, **tone(painted_, 1.08))
    N.blocks([(0, N.L, g - 1, 9.0)], 0.05, 0.0, faces="flrt", **brick(180, 168, 138))
    N.blocks([(0, N.L, h, h + 0.18) for h in (8.85, 5.9, 3.0)], 0.1, 0.0, faces="ftb", **matte(150, 136, 108))
    N.win(x(9.7), x(7.35), 13.6, 13.6 + 8 * step, 16, 1, dict(w=2.2, h=1.6, mull=(1.1, 0), bar=0.07, recess=0.05, frame=(206, 210, 204), glass=(36, 60, 64), use=OFFICE, blinds=0.7, level=0.01), out=0.03, **pale)
    E.wall(0, E.L, E.lowest(0, E.L) - 1, base, **tone(cream, 0.9))
    for q, r in ((0, 7.4), (E.L - 7.4, E.L)):
        E.win(q, r, base, base + 10 * step, 10, 3, glass | dict(w=1.5, h=1.7, lift=0.1), **cream)
    E.wall(7.4, E.L - 7.4, base, base + 10 * step, **cream)
    E.wall(0, E.L, base + 10 * step, top, **cream)
    roof(b, rect(u0, v0, u1, v1), 44.9, top, 0.35, (206, 202, 192), cream)
    house(b, rect(-1.1, 5, 6.5, v1), 44.8, 49.6, painted_)
    house(b, rect(-7.2, 8.5, -1.1, v1), 44.8, 47.2, painted_)
    for q, h in (((-12.4, -10.9), 47.6), ((-9.0, -10.9), 47.2), ((-6.4, -10.9), 47.4), ((-12.8, -4), 47.0), ((-12.8, 6), 47.3), ((-0.6, 11.2), 52.0), ((0.6, 11.2), 51.6), ((3.4, 11.2), 51.9), ((5.6, 11.2), 51.7)):
        foot = 49.5 if h > 50 else 44.6
        for k in (-0.35, 0.35):
            b.box(up((q[0] + k, q[1]), (foot + h) / 2 + 0.4), (0.28, h - foot, 0.2), **paint(232, 232, 230))
    equipment(d, rect(-12, -9.5, 12, 4), 44.9, 12, 1.0, big=False)
    # The annex along Court Avenue: dark metal fronts of a law office, with a silver horse on its lower roof.
    dark, panel = paint(66, 78, 92), paint(178, 184, 190)
    for (q0, q1), floors, h in (((u1, 22.4), 3, 12.6), ((22.4, 32.0), 2, 8.9)):
        r = (q0, v0 - 0.1, q1, 0.0 if floors == 3 else 11.4)
        F = p.faces(r)
        f = F[0]
        g = f.lowest(0, f.L)
        n = 3 if floors == 3 else 4
        w = f.L / n
        f.wall(0, f.L, g - 1, 3.9, **paint(44, 48, 54))
        for k in range(n):
            f.pane(w * k + 0.15, w * (k + 1) - 0.15, g + 0.3, 3.3, 0.02, (2, 1), bar=0.06, frame=(58, 68, 80), use=OFFICE, shop=True, level=0.012, color=(44, 48, 54))
            for m in range(1, floors):
                y = 3.9 + 3.9 * (m - 1)
                f.wall(w * k, w * (k + 1), y, y + 3.9, **panel)
                f.pane(w * k + 0.18, w * (k + 1) - 0.18, y + 0.35, y + 2.75, 0.02, (3, 1), bar=0.06, frame=(58, 68, 80), use=OFFICE, blinds=0.2, color=panel["color"])
        f.wall(0, f.L, 3.9 * floors, h, **panel)
        f.blocks([(w * k - 0.09, w * k + 0.09, g, h) for k in range(n + 1)], 0.16, 0.0, faces="flri", **dark)
        f.blocks([(0, f.L, h - 0.35, h + 0.05), (0, f.L, 3.75, 4.05)], 0.2, 0.0, faces="ftbilr", **dark)
        for i in (1, 2, 3):
            if not (i == 3 and floors == 3):
                F[i].wall(0, F[i].L, F[i].lowest(0, F[i].L) - 1, h, **matte(182, 178, 170))
        roof(b, rect(*r), h - 0.6, h, 0.25, (190, 188, 182), matte(182, 178, 170))
        if floors == 3:
            f.blocks([(0.2, 5.6, 3.05, 4.05)], 1.5, 0.0, **paint(28, 28, 30))
            f.sub(0.2, 5.6, 1.5).text("STONE, HIGGS & DREXLER", 2.35, 3.62, 0.24, 0.015, "abril-fatface", depth=0.01, color=from_photo(240, 240, 236), mat=PAINT, light=0.1, prog=WITH_POWER)
            f.sub(0.2, 5.6, 1.5).text("ATTORNEYS AT LAW", 2.35, 3.27, 0.17, 0.015, "abril-fatface", depth=0.01, color=from_photo(240, 240, 236), mat=PAINT, light=0.1, prog=WITH_POWER)
        else:
            HORSE.press(b, f, [1.7], h, -0.8, 1.0)
    low = rect(u1, 0.0, 22.4, 11.4)
    for f in p.faces(low):
        f.wall(0, f.L, -1.5, 9.5, **matte(182, 178, 170))
    roof(b, low, 9.0, 9.5, 0.25, (190, 188, 182), matte(182, 178, 170))
    equipment(d, rect(13.8, -11, 22.2, -0.5), 12.0, 3, 0.8, big=False)
    p.place((u0, v0, u1, v1), 50)
    p.clear((u0, v0, 32, 11.6))


def welcomewagon(p):
    """The Commercial Appeal's house of 1907: a rusticated arcade, a pair of Ionic columns on Second Street, brick between
    terracotta pavilions along Court Avenue, an attic with cartouches and a small gable with a crest on both fronts."""
    b, d = p.b, p.d
    tc, red, rear = stone(218, 203, 184), brick(162, 97, 84), brick(152, 100, 84)
    u, v = 22.75, 5.55
    S, E, N, W = p.faces((-u, -v, u, v))
    frame = (138, 106, 66)
    belt, order, corn, attic = 5.0, 14.4, 16.4, 19.3
    x = lambda q: N.L - q  # places along Court Avenue are counted from the corner of Second Street
    pane = dict(bar=0.075, frame=frame, use=OFFICE, blinds=0.45)
    dark = pane | dict(frame=(38, 38, 40), glass=(26, 28, 30), blinds=0.1)
    # Ground floor of banded stone. Two arches and the door on Second; on Court arches in the pavilions, square heads between.
    west = [(2.6, 1.85, 1.0, 4.15), (5.55, 1.85, None, 4.15), (8.5, 1.85, 1.0, 4.15)]
    court = [(x(q), w, h, 4.15) for q, w, h in ((2.76, 1.9, 0.95), (19.4, 1.4, 0.95), (23.0, 1.8, None), (26.5, 1.4, 0.95), (43.0, 1.5, 0.95))]
    square = [x(q) for q in (7.17, 9.8, 12.4, 15.0, 30.6, 33.2, 35.8, 38.4)]
    for f, doors in ((W, west), (N, court)):
        holes = []
        for c, w, h, top in doors:
            h0 = f.highest(c - w / 2, c + w / 2) if h is None else h
            g = arch_shape(c, w, h0 - (0.3 if h is None else 0), top, w / 2, 8)
            holes.append(g)
            spring = top - w / 2
            f.hood(g, 0.45, 0.05, above=spring, **tone(tc, 1.05))
            f.blocks([(c - 0.17, c + 0.17, top - 0.05, top + 0.62)], 0.13, 0.0, faces="flrtb", **tone(tc, 1.08))
            f.pane(c - w / 2, c + w / 2, spring, top, -0.38, (3, 1), arch=1.0, **dark, color=tc["color"])
            f.pane(c - w / 2, c + w / 2, h0, spring, -0.38, (2, 1) if h is None else (2, 2), shop=h is None, level=0.012 if h is None else 0.006, **dark)
            if h is None:
                f.blocks([(c - w / 2 - 0.25, c + w / 2 + 0.25, h0 - 1.2, h0)], 0.35, -0.38, faces="flrt", **tone(tc, 0.86))
        if f is N:
            for c in square:
                g = shapely.box(c - 0.65, 1.0, c + 0.65, 4.0)
                holes.append(g)
                f.sheet(shapely.Polygon([(c - 0.65, 4.0), (c + 0.65, 4.0), (c + 0.95, 4.62), (c - 0.95, 4.62)]), 0.05, 0.0, **tone(tc, 1.05))
                f.blocks([(c - 0.15, c + 0.15, 3.95, 4.7)], 0.1, 0.0, faces="flrtb", **tone(tc, 1.08))
                f.pane(c - 0.65, c + 0.65, 1.0, 4.0, -0.38, (2, 2), **pane)
        f.cut(holes, f.lowest(0, f.L) - 1, belt, 0.38, reveal=tone(tc, 0.9), **tc)
        courses(f, np.arange(1.25, 4.95, 0.5), holes, look=tone(tc, 0.55))
    # Mouldings that run round the corner.
    line = [(u, v), (-u, v), (-u, -v), (-u + 1.2, -v)]
    run(b, line, [(0, 0), (0.14, 0), (0.14, 0.12), (0.2, 0.16), (0.2, 0.5), (0.34, 0.58), (0.34, 0.72), (0, 0.76)], belt - 0.02, **tc)
    run(b, line, [(0, 0), (0.06, 0), (0.06, 0.32), (0.11, 0.32), (0.11, 0.64), (0.2, 0.74), (0, 0.8)], order, **tc)
    run(b, line, [(0, 0), (0.12, 0), (0.12, 0.34), (0.34, 0.42), (0.95, 0.5), (0.95, 0.74), (1.08, 0.98), (0, 1.04)], corn - 1.0, **tc)
    run(b, line, [(0, 0), (0.08, 0), (0.08, 0.2), (0.3, 0.34), (0.44, 0.4), (0.44, 0.56), (0, 0.62)], attic, **tc)
    for f in (W, N):
        crest(f, corn - 0.98, "dentil", 0.13, 0.3, 0.34, 0.17, look=tc)
        crest(f, belt + 0.16, "arch", 0.21, 0.32, 0.42, 0.12, look=tc)
        f.wall(0, f.L, order, corn, **tc)
        f.wall(0, f.L, corn, attic + 0.2, **red)
        f.wall(0, f.L, attic - 0.55, attic + 0.02, out=0.05, **tc)
    # Second Street: two free columns before a wall of glass and carved panels, between plain piers with a scrolled bracket.
    foot = belt + 0.7
    W.blocks([(0, 1.6, foot, order), (W.L - 1.6, W.L, foot, order)], 0.0, -0.95, faces="f", **tone(tc, 1.03))
    W.blocks([(1.6, 1.6, foot, order)], 0.0, -0.95, faces="r", **tone(tc, 1.03))
    W.blocks([(W.L - 1.6, W.L - 1.6, foot, order)], 0.0, -0.95, faces="l", **tone(tc, 1.03))
    W.blocks([(1.6, W.L - 1.6, belt, foot)], 0.0, -0.95, faces="t", **tc)
    W.blocks([(1.6, W.L - 1.6, order, order)], 0.0, -0.95, faces="b", **tc)
    W.wall(1.6, W.L - 1.6, foot, order, out=-0.95, **tone(tc, 0.96))
    for c in (2.6, 5.55, 8.5):
        for h0, h1 in ((6.0, 9.25), (10.9, 14.1)):
            W.blocks([(c - 0.9, c + 0.9, h0 - 0.12, h1 + 0.12)], -0.88, -0.95, faces="flrtb", **tone(tc, 1.06))
            W.pane(c - 0.76, c + 0.76, h0, h1, -0.87, (2, 2), **pane, color=tc["color"])
        CARVED_LONG.press(b, W, [c], 9.5, -0.95)
    W.blocks([(c - 0.55, c + 0.55, foot, foot + 0.55) for c in (4.05, 7.05)], -0.02, -0.95, faces="flrt", **tc)
    ANTIS.press(b, W, [4.05, 7.05], foot + 0.55, -0.55)
    CORBEL.press(b, W, [0.8, W.L - 0.8], order - 1.35, 0.0)
    BOSS.press(d, W, [0.8, W.L - 0.8], foot + 0.35, 0.0)
    drops = [0.8, 4.05, 7.05, W.L - 0.8]
    DROP.press(b, W, drops, attic - 2.35, 0.03)
    for c in (2.43, 5.55, 8.67):
        W.blocks([(c - 0.86, c + 0.86, corn + 0.5, attic - 0.5)], 0.06, 0.0, faces="flrb", **tc)
        W.pane(c - 0.66, c + 0.66, corn + 0.62, attic - 0.95, 0.07, (2, 1), **pane, color=tc["color"])
    # Court Avenue: the smooth pier turns the corner, then three pavilions framed in terracotta with four plain bays between.
    N.wall(0, x(1.5), foot - 0.1, order, **red)
    N.wall(x(1.5), N.L, foot - 0.1, order, **tone(tc, 1.03))
    BOSS.press(d, N, [x(0.8)], foot + 0.35, 0.0)
    big = [(x(2.76), 2.05), *[(x(q), 1.55) for q in (19.4, 23.0, 26.5)], (x(43.0), 1.7)]
    for c, w in big:
        N.blocks([(c - w / 2 - 0.24, c + w / 2 + 0.24, foot, order)], 0.12, 0.0, faces="flr", **tc)
        n = 3 if w > 2 else 2
        for h0, h1 in ((6.05, 9.3), (10.95, 14.1)):
            N.pane(c - w / 2, c + w / 2, h0, h1, 0.13, (n, 2), **pane, color=tc["color"])
        CARVED_LONG.press(b, N, [c], 9.5, 0.12)
        N.blocks([(c - w / 2 - 0.12, c + w / 2 + 0.12, corn + 0.5, attic - 0.5)], 0.06, 0.0, faces="flrb", **tc)
        N.pane(c - w / 2 + 0.1, c + w / 2 - 0.1, corn + 0.62, attic - 0.95, 0.07, (2, 1), **pane, color=tc["color"])
    marks = [x(q) for q in (0.8, 4.75, 17.7, 21.2, 24.75, 28.25, 41.4, 44.7)]
    ACRO.press(b, N, marks[1:], foot + 0.02, 0.0)
    CORBEL.press(b, N, marks, order - 1.35, 0.0)
    DROP.press(b, N, marks, attic - 2.35, 0.03)
    for q0, q1 in ((5.8, 16.3), (29.3, 39.8)):
        s0, s1 = x(q1), x(q0)
        N.win(s0, s1, foot, 10.3, 1, 4, sash(1.3, 3.1, frame=frame, lift=-0.1, use=OFFICE), out=0.004, **red)
        N.win(s0, s1, 10.3, order, 1, 4, sash(1.3, 2.9, frame=frame, lift=0.1, use=OFFICE), out=0.004, **red)
        N.win(s0, s1, corn, attic - 0.5, 1, 4, sash(1.15, 1.5, frame=frame, use=OFFICE), out=0.004, **red)
        C = [s0 + (s1 - s0) * (k + 0.5) / 4 for k in range(4)]
        N.blocks([(c - 0.8, c + 0.8, h, h + 0.16) for c in C for h in (6.2, 10.84)], 0.12, 0.0, faces="flrtb", fine=True, **tc)
        N.blocks([(c - 0.14, c + 0.14, h, h + 0.5) for c in C for h in (9.35, 13.95)], 0.1, 0.0, faces="flrtb", fine=True, **tc)
    # Parapets as surveyed: low at the ends, a step up over the bays, a gable with a crest in the middle.
    top = attic + 0.55
    pts = [(0, top), (N.L, top), (N.L, 20.65), (x(5.7), 20.65), (x(5.7), 21.15), (x(17.0), 21.15), (x(17.0), 21.4), (x(23), 22.45), (x(29), 21.4), (x(29), 21.15), (x(40), 21.15), (x(40), 20.65), (0, 20.65)]
    screen(p, N, shapely.Polygon(pts), 0.4, **red)
    m = W.L / 2
    screen(p, W, shapely.Polygon([(0, top), (W.L, top), (W.L, 20.65), (W.L - 1.5, 20.65), (W.L - 1.5, 20.85), (m, 22.0), (1.5, 20.85), (1.5, 20.65), (0, 20.65)]), 0.4, **red)
    for f, q in ((N, pts[2:]), (W, [(W.L, 20.65), (W.L - 1.5, 20.65), (W.L - 1.5, 20.85), (m, 22.0), (1.5, 20.85), (1.5, 20.65), (0, 20.65)])):
        for (s1, h1), (s0, h0) in zip(q, q[1:]):  # stone coping, sloping with the gables
            if s1 - s0 > 0.01:
                quads(b, [[f.at(s0, h0, 0.08), f.at(s1, h1, 0.08), f.at(s1, h1 + 0.14, 0.08), f.at(s0, h0 + 0.14, 0.08)], [f.at(s0, h0 + 0.14, 0.08), f.at(s1, h1 + 0.14, 0.08), f.at(s1, h1 + 0.14, -0.48), f.at(s0, h0 + 0.14, -0.48)],
                          [f.at(s0, h0, -0.05), f.at(s1, h1, -0.05), f.at(s1, h1, 0.08), f.at(s0, h0, 0.08)], [f.at(s0, h0, -0.48), f.at(s1, h1, -0.48), f.at(s1, h1, -0.35), f.at(s0, h0, -0.35)],
                          [f.at(s1, h1, -0.48), f.at(s0, h0, -0.48), f.at(s0, h0 + 0.14, -0.48), f.at(s1, h1 + 0.14, -0.48)]], **tc)
    for f, c, h in ((W, m, 20.6), (N, x(23), 21.0)):
        DROP.press(b, f, [c], h, 0.05)
    # The firewall to the south and the back.
    for f, cols in ((S, 8), (E, 3)):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 5.0, **rear)
        q = 14.0 if f is S else 0.0
        if q:
            f.wall(1.2, q, 5.0, attic, **rear)
            f.wall(0, 1.2, 5.0, attic, **tc)
        f.win(q, f.L, 5.0, attic, 3, cols, sash(1.2, 2.3, arch=0.2, frame=(196, 190, 178), use=OFFICE), **rear)
        f.wall(0, f.L, attic, 21.2 if f is S else 20.75, **rear)
        if f is S:
            f.blocks([(0, f.L, 20.7, 21.2)], 0.0, -0.3, faces="lrti", **rear)
    roof(b, rect(-u + 0.4, -v, u, v - 0.4), 20.45, 20.75, 0.3, (164, 160, 152), rear, tc)
    house(b, rect(-11.5, -5.5, -6, -1.5), 20.4, 23.75, rear)
    house(b, rect(17.2, -5.5, 22.6, -3.4), 20.4, 23.0, rear)
    for r, h in (((-3.6, 1.6, -2.1, 3.4), 22.5), ((4.6, 1.6, 6.0, 3.4), 22.1), ((-0.4, -4.6, 2.2, -2.4), 22.6), ((0.0, 0.2, 2.0, 3.6), 22.5)):
        house(b, rect(*r), 20.4, h, metal(176, 178, 176), (190, 190, 186), 0.05)
    equipment(d, rect(7, -4.5, 16, 4.0), 20.45, 5, 0.8, big=False)
    ink = dict(color=(38, 40, 44), mat=PAINT)
    W.text("BankTennessee", m, belt - 0.52, 0.4, 0.09, "alegreya", weight=700, wide=4.6, **ink)
    W.text("BankTennessee", m, order + 0.98, 0.3, 0.06, "alegreya", weight=700, wide=3.6, fine=True, **ink)
    p.place((-u, -v, u, v), 24)


def leader(p):
    """Leader Federal, 1960s: thin precast fins that stand like prongs above the roof, over a recessed floor of glass."""
    b, d = p.b, p.d
    pre, soffit = concrete(198, 196, 190), matte(150, 152, 150)
    bronze = (58, 50, 42)
    u0, v0, u1, v1 = -11.0, -23.4, 7.5, 22.4
    S, E, N, W = p.faces((u0, v0, u1, v1))
    under, open_, top = 5.6, 19.0, 22.7
    for f, n in ((S, 5), (W, 13), (N, 5)):
        w = f.L / n
        slot = 0.85  # the narrow window between the two fins of a pair
        # Blank panels with a joint at every floor; above them the open top storey.
        f.blocks([(w * k + slot, w * (k + 1), under, open_) for k in range(n)], 0.0, -0.35, faces="flrt", **pre)
        f.blocks([(w * k + slot, w * (k + 1), h - 0.03, h + 0.03) for k in range(n) for h in (9.6, 14.2)], 0.008, 0.0, faces="f", fine=True, **tone(pre, 0.5))
        for k in range(n):
            f.win(w * k, w * k + slot, under, open_, 3, 1, dict(w=0.62, h=2.7, recess=0.05, lift=0.2, bar=0.05, frame=bronze, use=OFFICE, level=0.004, blinds=0.6), out=-0.55, **tone(pre, 0.85))
        for x in (0.0, slot):
            f.blocks([(w * k + x - (0.13 if k or x else 0.0), w * k + x + 0.13, under - 0.9, top + 0.95) for k in range(n)], 0.75, -0.55, faces="flrtb", **pre)
        f.blocks([(f.L - 0.13, f.L, under - 0.9, top + 0.95)], 0.75, -0.55, faces="flrtb", **pre)
        f.blocks([(0, f.L, top - 0.5, top)], 0.1, -0.35, faces="fbt", **pre)
        f.sub(0, f.L, -2.6).pane(0 if f is N else 2.6, f.L - (0 if f is S else 2.6), open_, top - 0.5, 0, (n * 2, 1), bar=0.08, frame=bronze, use=OFFICE, level=0.004, blinds=0.2)
        free = (under - 0.9, under), (open_, top + 0.95)  # where the fins stand clear of the wall
        f.blocks([(q, r, *h) for h in free for q, r in [(w * k + x - (0.13 if k or x else 0.0), w * k + x + 0.13) for k in range(n) for x in (0.0, slot)] + [(f.L - 0.13, f.L)]], 0.75, -0.55, faces="i", **pre)
        f.blocks([(w * k, w * k + slot, open_ - 0.25, open_) for k in range(n)], -0.05, -0.55, faces="fb", **pre)
        f.blocks([(0, f.L, top - 0.5, top - 0.5)], -0.35, -2.7, faces="b", **soffit)
    E.wall(0, E.L, under, top, **pre)
    for q, r in ((v0 + 2.6, v0), (v1, v1 - 2.6)):  # its inner side in the open storey
        p.face((u1, q), (u1, r)).wall(0, 2.6, open_, top - 0.4, ao=0.7, **pre)
    slab = rect(u0, v0, u1, v1)
    flatten(b, shapely.Polygon(slab), lambda q: np.stack([q[:, 0], np.full(len(q), under), -q[:, 1]], 1), -UP, True, ao=0.45, **soffit)
    lid(b, slab, open_ - 0.01, **matte(150, 146, 138))
    # Ground floor set back behind bronze frames, number 158 over the door.
    G = p.faces((u0 + 2.2, v0 + 2.2, u1 - 0.3, v1 - 2.2))
    for f, n in zip(G, (6, 16, 6, 16)):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, g + 0.05, **matte(110, 106, 100))
        f.pane(0, f.L, g + 0.05, under, 0, (n, 2), bar=0.1, frame=bronze, glass=(66, 62, 54), shop=True, use=OFFICE + ONE_ROOM, seed=LOBBY, level=0.003, blinds=0.85)
    f = G[0]
    f.blocks([(f.L * 0.5 - 1.25, f.L * 0.5 + 1.25, f.low(8) - 0.2, 2.7)], 0.25, 0.0, faces="flrt", **paint(*bronze))
    f.pane(f.L * 0.5 - 1.0, f.L * 0.5 + 1.0, f.low(8), 2.4, 0.27, (2, 1), bar=0.09, frame=bronze, shop=True, use=OFFICE + ONE_ROOM, seed=LOBBY, level=0.006, blinds=0.0)
    f.text("158", f.L * 0.5, 2.85, 0.32, 0.05, "montserrat", weight=600, color=from_photo(210, 200, 180), mat=PAINT)
    wall_ = p.face((u0 - 0.2, 14), (u0 - 0.2, -14))
    g = wall_.lowest(0, wall_.L)
    wall_.blocks([(0, wall_.L, g - 1, 1.5)], 0.0, -0.3, faces="flrti", **pre)
    roof(b, slab, top - 0.5, top, 0.3, (150, 128, 112), pre)
    house(b, rect(-8.5, -11, 13, 9), top - 0.6, 26.9, concrete(204, 202, 196), (196, 196, 190))
    house(b, rect(-6.5, 15, 1.5, 18), top - 0.6, 26, matte(204, 204, 200))
    for f in p.faces((7.5, -11, 13, 21)):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 7.7, **pre)
    for f in (p.face((13, -11), (13, 9)), p.face((7.5, -11), (13, -11)), p.face((13, 9), (7.5, 9))):
        f.wall(0, f.L, 7.6, top - 0.5, **concrete(204, 202, 196))
    roof(b, rect(7.5, 9, 13, 21), 7.2, 7.7, 0.25, (150, 148, 142), pre)
    equipment(d, rect(-10, -22, 6.5, -12), top - 0.5, 8, 0.9, big=False)
    p.place((u0, v0, 13, v1), 27)


def jeffplaza(p):
    """Jefferson Plaza: a thin empty office slab of the 1950s, aluminium and slate-blue panels between plain concrete ends,
    a blank stair tower in the middle of the south side. Below it the tan wall that a demolished garage once covered."""
    b = p.b
    conc, slate, tan = concrete(204, 200, 188), paint(136, 138, 156), brick(188, 175, 149)
    alu, board = paint(182, 186, 188), paint(170, 178, 178)
    u, v = 22.9, 8.8
    S, E, N, W = p.faces((-u, -v, u, v))
    foot, step, eye, top = 5.1, 3.32, 1.95, 42.2
    head = foot + 10 * step + eye  # the wall of glass ends with a row of windows at the top and at the bottom
    glass = dict(h=eye, mull=(0, 0.62), bar=0.05, recess=0.05, frame=alu["color"], glass=(52, 78, 86), use=OFFICE, level=0.0, blinds=0.6)

    def curtain(f, s0, s1, modules, rows=10):
        """modules: a string, w for a strip of windows and s for a solid one."""
        w, h0 = (s1 - s0) / len(modules), foot + (10 - rows) * step
        k = 0
        while k < len(modules):
            n = len(modules[k:]) - len(modules[k:].lstrip(modules[k]))
            q, r = s0 + w * k, s0 + w * (k + n)
            if modules[k] == "s":
                f.wall(q, r, h0, head, **slate)
            else:
                win = glass | dict(w=w - 0.06)
                f.win(q, r, h0, head - eye, rows, n, win | dict(lift=(eye - step) / 2), **slate)
                f.win(q, r, head - eye, head, 1, n, win, **slate)
            k += n
        f.studs([s0 + w * i for i in range(len(modules) + 1)], 0.09, h0, head, 0.13, 0.0, "flr", False, **alu)

    # West end on Second Street: glass between two piers, a boarded door in a plain ground floor.
    g = W.lowest(0, W.L)
    W.blocks([(0, 1.15, foot, top), (W.L - 1.15, W.L, foot, top)], 0.0, -0.3, faces="flr", **conc)
    W.wall(0, W.L, g - 1, foot, **conc)
    curtain(W.sub(1.15, W.L - 1.15, -0.25), 0, W.L - 2.3, "w" * 14)
    W.blocks([(1.15, W.L - 1.15, head, top)], 0.0, -0.3, faces="fb", **conc)
    W.blocks([(0.4, W.L - 0.6, foot - 0.12, foot + 0.12)], 0.22, 0.0, faces="ftblr", **conc)
    W.blocks([(12.0, 16.2, g - 0.5, 2.9), (2.2, 8.4, g - 0.5, 3.2)], 0.03, 0.0, faces="ftlr", **board)
    W.blocks([(12.6, 15.0, 3.0, 3.16)], 0.8, 0.0, **matte(58, 56, 54))
    # North side on Jefferson Avenue.
    g = N.lowest(0, N.L)
    N.wall(0, N.L, g - 1, foot, **conc)
    N.wall(0, 1.3, foot, top, **conc)
    N.wall(N.L - 1.3, N.L, foot, top, **conc)
    N.wall(1.3, N.L - 1.3, head, top, **conc)
    curtain(N, 1.3, N.L - 1.3, ("w" * 6 + "s") * 5 + "w" * 5)
    N.blocks([(0.4, N.L - 0.4, foot - 0.12, foot + 0.12)], 0.2, 0.0, faces="ftblr", **conc)
    N.blocks([(3 + 7.0 * k, 7.6 + 7.0 * k, g + 0.6, 3.6) for k in range(6)], 0.03, 0.0, faces="ftlr", **board)
    # South side: eight storeys of glass over a concrete band and the old party wall, the tower between them.
    s = lambda q: q + u
    S.wall(0, S.L, S.lowest(0, S.L) - 1, 11.8, **tan)
    S.wall(0, S.L, 11.8, foot + 3 * step, **conc)
    for q, r in ((-u, -21.1), (21.5, u)):
        S.wall(s(q), s(r), foot + 3 * step, top, **conc)
    S.wall(s(-21.1), s(21.5), head, top, **conc)
    curtain(S, s(-21.1), s(-3.9), "wwwwwswwwwwwswww", 7)
    curtain(S, s(8.2), s(21.5), "wwwwwwswwwww", 7)
    S.blocks([(s(-3.9), s(8.2), 11.8, 44.1)], 0.45, 0.0, faces="flrtb", **tone(conc, 1.03))
    S.blocks([(s(3.4), s(4.4), foot + step * k + 1.4, foot + step * k + 1.75) for k in range(3, 11)], 0.46, 0.4, faces="f", **matte(52, 54, 56))
    E.wall(0, E.L, E.lowest(0, E.L) - 1, top, **tone(conc, 0.97))
    roof(b, rect(-u, -v, u, v), 41.45, top, 0.3, (216, 212, 204), conc)
    house(b, rect(-0.2, -v - 0.45, 8.2, 0.8), 41.3, 49.4, conc)
    house(b, rect(-3.9, -v - 0.45, -0.2, 0.8), 41.3, 44.1, conc)
    for r, h in (((-7.6, -7.0, -3.9, -1.4), 45.0), ((8.2, -8.4, 17.2, -5.4), 44.4), ((20.6, -7.6, 22.7, 1.6), 44.2)):
        house(b, rect(*r), 41.3, h, matte(178, 176, 170))
    lid(b, ngon((-14, 1.5), 2.6, 12), 41.47, **matte(176, 132, 98))
    lid(b, ngon((14, 3.0), 2.0, 12), 41.47, **matte(184, 146, 112))
    p.place((-u, -v, u, v), 50)


def aloft(p):
    """Hotel in a stripped 1970s slab: white walls with a sparse grid of small windows, glass between fins to the north."""
    b, d = p.b, p.d
    white, joint, blue = matte(236, 240, 239), matte(170, 176, 180), paint(190, 202, 210)
    u, v = 14.3, 17.1
    S, E, N, W = p.faces((-u, -v, u, v))
    base, step, top = 6.4, 3.55, 43.0
    win = dict(w=1.25, h=1.35, recess=0.2, bar=0.04, frame=(120, 128, 134), glass=(34, 40, 46), use=HOTEL, blinds=0.4)
    g = E.lowest(0, E.L)
    E.wall(0, E.L, g - 1, 5.0, **white)
    panel = E.L - 4.3
    # Ten floors of eight windows in the rhythm 1, 2, 2, 2, 1 between fine joints.
    w = panel / 8
    E.win(0, panel, base, base + 10 * step, 10, 8, win, **white)
    E.win(0, panel, 5.0, base, 1, 16, dict(w=0.7, h=0.35, recess=0.2, bar=0.02, frame=(120, 128, 134), use=HOTEL, level=0.0), **white)
    E.wall(0, panel, base + 10 * step, top, **white)
    E.blocks([(w * k - 0.05, w * k + 0.05, 5.0, top) for k in (1, 3, 5, 7)], 0.05, 0.0, faces="flr", **joint)
    E.blocks([(0, panel, base + step * k - 0.03, base + step * k + 0.03) for k in range(11)], 0.008, 0.0, faces="f", fine=True, **joint)
    E.win(panel, E.L, 5.0, top - 0.6, 11, 1, win | dict(w=1.8, h=1.6), **blue)
    E.wall(panel, E.L, top - 0.6, top, **blue)
    g = N.lowest(0, N.L)
    n = 9
    N.pane(0, N.L, g, 4.6, -0.4, (12, 1), bar=0.07, frame=(70, 74, 78), use=HOTEL + ONE_ROOM, seed=LOBBY, shop=True, level=0.03, blinds=0.0)
    N.hollow(0, N.L, g - 1, 4.6, 0.4, "lr", **white)
    N.blocks([(0, N.L, 4.6, 5.2)], 0.3, -0.4, **white)
    N.win(0, N.L, 5.2, top - 0.8, 11, n, dict(w=N.L / n, h=2.5, recess=0.05, mull=(N.L / n / 2, 0), bar=0.05, frame=(180, 186, 190), glass=(44, 54, 60), mirror=0.2, use=HOTEL, blinds=0.4), **white)
    N.wall(0, N.L, top - 0.8, top, **white)
    N.studs(np.linspace(0.2, N.L - 0.2, n + 1), 0.4, 4.6, top, 0.65, 0.0, "flrt", False, **white)
    for f in (W, S):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 5.0, **white)
        q = 3.4 if f is W else 0.0
        if f is W:
            f.win(0, q, 5.0, top - 0.6, 11, 1, win, **white)
            f.wall(0, q, top - 0.6, top, **white)
        f.wall(q, f.L, 5.0, top, **white)
        f.blocks([(q, f.L, 5.0 + step * k, 5.0 + step * k + 0.07) for k in range(1, 11)], 0.008, 0.0, faces="f", fine=True, **joint)
        f.blocks([(q + 5.8 * k, q + 5.8 * k + 0.07, 5.0, top) for k in range(1, 6 if f is W else 5)], 0.008, 0.0, faces="f", fine=True, **joint)
    E.sheet(shapely.box(2.0, 38.6, 7.4, 41.2), 0.02, **paint(40, 44, 52))
    letters(E, "aloft", 4.7, 39.2, 1.5, paint(240, 242, 244), "montserrat", 0.3, weight=600, out=0.1, depth=0.06)
    roof(b, rect(-u, -v, u, v), 42.4, top, 0.3, (226, 228, 228), white)
    for r, h, look in ((rect(-8, 13.6, -2, 16.7), 47.4, blue), (rect(3, 14.2, 9, 16.7), 47, blue), (rect(-3, 8.5, 3.5, 13.5), 47.6, white), (rect(-13.8, -5, -7.5, 0.5), 47, white), (rect(-7, -4.5, -2, 0.5), 46.6, paint(116, 172, 214))):
        house(b, r, 42.3, h, look, (206, 208, 208))
    equipment(d, rect(-12, -16, 12, -6), 42.4, 9, 1.0, big=False)
    # Low lobby wing with a painted terrace on its roof.
    low = [(14.5, -27.2), (31.8, -27.2), (31.8, 0.2), (17.2, 0.2), (17.2, 11), (14.3, 11), (14.3, -17)]
    F = p.faces(low)
    for i, f in enumerate(F):
        if i == 5:  # against the tower
            continue
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, g + 0.4, **paint(70, 74, 78))
        f.pane(0.3, f.L - 0.3, g + 0.4, 3.7, 0.0, (max(2, int(f.L / 1.8)), 1), bar=0.07, frame=(70, 74, 78), use=HOTEL + ONE_ROOM, seed=LOBBY, shop=True, level=0.03, blinds=0.0) if i in (1, 2) else f.wall(0, f.L, g + 0.4, 3.7, **white)
        f.wall(0, 0.3, g + 0.4, 3.7, **white) if i in (1, 2) else None
        f.wall(f.L - 0.3, f.L, g + 0.4, 3.7, **white) if i in (1, 2) else None
        f.wall(0, f.L, 3.7, 4.9, **white)
    roof(b, low, 4.3, 4.9, 0.25, (150, 150, 152), white)
    for shape, hue in ((ngon((23, -14), 6.2, 20), (134, 62, 140)), (ngon((26.5, -9), 3.6, 16), (208, 74, 66)), (ngon((20, -19), 3.0, 16), (232, 142, 62))):
        g_ = shapely.Polygon(shape).intersection(shapely.Polygon(rect(15.2, -26.5, 31.2, -0.6)))
        lid(b, g_, {134: 4.33, 208: 4.35, 232: 4.36}[hue[0]], **matte(*hue))
    railing(d, [(15.2, -26.6, 4.9), (31.3, -26.6, 4.9), (31.3, -0.3, 4.9)], 0.6, 2.0, "glass")
    p.place((-u, -v, u, v), 47)
    p.clear(low)


# Ornaments -----------------------------------------------------------------------------------------------------------
def _carved(b):
    """Square of leafy relief, 1 m."""
    c = stone(222, 217, 203)
    b.flat([(-0.42, 0.04, 0.03), (0.42, 0.04, 0.03), (0.42, 0.9, 0.03), (-0.42, 0.9, 0.03)], [(0, 1, 2, 3)], **tone(c, 0.82))
    for a in np.arange(4) * np.pi / 2 + np.pi / 4:
        x, y = np.cos(a), np.sin(a)
        b.flat([(0, 0.47, 0.09), (0.3 * x + 0.16 * y, 0.47 + 0.3 * y - 0.16 * x, 0.06), (0.5 * x, 0.47 + 0.5 * y, 0.05), (0.3 * x - 0.16 * y, 0.47 + 0.3 * y + 0.16 * x, 0.06)], [(0, 1, 2, 3)], **tone(c, 1.05))


def _leaves(b):
    """Capital of a stone pier: a row of leaves, 1.2 m wide."""
    c = stone(188, 168, 138)
    for k, x in enumerate(np.linspace(-0.5, 0.5, 5)):
        b.flat([(x - 0.12, 0.02, 0.02), (x + 0.12, 0.02, 0.02), (x + 0.15, 0.4, 0.1), (x, 0.58, 0.16), (x - 0.15, 0.4, 0.1)], [(0, 1, 2, 3, 4)], **tone(c, 1.04 if k % 2 else 0.86))


def _horse(b):
    """The silver horse that looks down on Court Avenue, drawn as a few round bodies. 2.4 m long."""
    c = metal(196, 200, 204)
    body = lambda q0, q1, r0, r1, n=8: b.tube([q0, tuple(np.add(q0, q1) / 2), q1], [r0, (r0 + r1) / 2 * 1.06, r1], sides=n, **c)
    body((-0.75, 1.45, 0), (0.6, 1.5, 0), 0.32, 0.36)
    body((0.55, 1.6, 0), (1.05, 2.15, 0), 0.27, 0.15)
    body((1.0, 2.2, 0), (1.45, 1.92, 0), 0.15, 0.08)
    for x in (-0.72, 0.55):
        for z in (-0.17, 0.17):
            lean = 0.12 if z > 0 else -0.1
            b.tube([(x, 1.35, z), (x + lean, 0.75, z), (x + lean * 0.4, 0.02, z)], [0.13, 0.075, 0.06], sides=6, **c)
    b.tube([(-1.05, 1.6, 0), (-1.3, 1.25, 0), (-1.28, 0.75, 0)], [0.07, 0.09, 0.03], sides=5, **c)
    for z in (-0.07, 0.07):
        b.flat([(1.0, 2.28, z - 0.03), (1.08, 2.28, z + 0.03), (1.0, 2.46, z)], [(0, 1, 2), (0, 2, 1)], **c)


def _drop(b):
    """Cartouche of an attic: a long shield hanging from scrolls, 0.8 m wide and 2.3 m high."""
    c = stone(216, 205, 187)
    ring = [(-0.26, 0.25), (0.0, 0.0), (0.26, 0.25), (0.3, 1.5), (-0.3, 1.5)]
    for k, z in ((1.0, 0.1), (0.62, 0.18)):
        q = [(x * k, 0.8 + (y - 0.8) * k, z) for x, y in ring]
        b.flat(q, [(0, 1, 2, 3, 4)], **tone(c, 1.0 if k == 1.0 else 1.08))
        back = [(x, y, 0.0 if k == 1.0 else 0.1) for x, y, _ in q]
        quads(b, [[back[i], back[(i + 1) % 5], q[(i + 1) % 5], q[i]] for i in range(5)], **tone(c, 0.86))
    b.box((0, 1.72, 0.14), (0.86, 0.34, 0.28), skip=("-z",), **c)
    b.box((0, 2.02, 0.2), (1.04, 0.28, 0.4), skip=("-z",), **tone(c, 1.05))
    for s in (-1, 1):
        b.tube([(s * 0.42, 1.5, 0.0), (s * 0.42, 1.5, 0.24)], 0.15, sides=8, caps=True, **tone(c, 1.04))


def _acro(b):
    """Small gabled block with a boss that stands on a belt course beside a window, 1 m wide."""
    c = stone(214, 203, 185)
    f = [(-0.5, 0.0), (0.5, 0.0), (0.5, 0.5), (0.24, 0.72), (0.0, 1.05), (-0.24, 0.72), (-0.5, 0.5)]
    b.flat([(x, y, 0.2) for x, y in f], [tuple(range(7))], **c)
    quads(b, [[(*f[i], 0.0), (*f[(i + 1) % 7], 0.0), (*f[(i + 1) % 7], 0.2), (*f[i], 0.2)] for i in range(1, 7)], **tone(c, 0.92))
    b.tube([(0, 0.5, 0.18), (0, 0.5, 0.3)], 0.17, sides=8, caps=True, **tone(c, 1.06))


def _corbel(b):
    """Scrolled bracket with a drop at the head of a pier, 0.7 m wide and 1.35 m high."""
    c = stone(214, 203, 185)
    b.box((0, 1.2, 0.26), (0.74, 0.3, 0.52), skip=("-z",), **c)
    b.box((0, 0.86, 0.17), (0.56, 0.4, 0.34), skip=("-z", "+y"), **tone(c, 0.96))
    b.box((0, 0.42, 0.08), (0.4, 0.5, 0.16), skip=("-z", "+y"), **tone(c, 1.04))
    b.flat([(-0.2, 0.17, 0.1), (0.0, 0.0, 0.05), (0.2, 0.17, 0.1)], [(0, 1, 2)], **c)


def _long(b):
    """Carved panel between two storeys: a frame with a wreath and ribbons, 1.5 m by 1.15 m."""
    c = stone(214, 203, 185)
    b.box((0, 0.57, 0.03), (1.62, 1.2, 0.06), skip=("-z",), **c)
    b.flat([(-0.68, 0.14, 0.065), (0.68, 0.14, 0.065), (0.68, 1.0, 0.065), (-0.68, 1.0, 0.065)], [(0, 1, 2, 3)], **tone(c, 0.72))
    b.tube([(0, 0.57, 0.05), (0, 0.57, 0.15)], 0.22, sides=8, caps=True, **tone(c, 1.06))
    for s in (-1, 1):
        b.flat([(s * 0.24, 0.5, 0.1), (s * 0.6, 0.78, 0.09), (s * 0.6, 0.9, 0.09), (s * 0.24, 0.68, 0.1)][::s], [(0, 1, 2, 3)], **c)
        b.flat([(s * 0.24, 0.42, 0.1), (s * 0.56, 0.26, 0.09), (s * 0.56, 0.4, 0.09), (s * 0.24, 0.54, 0.1)][::s], [(0, 1, 2, 3)], **c)


CARVED, LEAVES, HORSE = (Stamp(f) for f in (_carved, _leaves, _horse))
DROP, ACRO, CORBEL, CARVED_LONG = (Stamp(f) for f in (_drop, _acro, _corbel, _long))
BOSS = Stamp(lambda b: b.tube([(0, 0, 0), (0, 0, 0.16)], 0.27, sides=10, caps=True, **stone(206, 195, 177)))
ANTIS = Stamp(column, 8.15, 0.42, "ionic", 0.2, 18, True, True, stone(212, 200, 182))
POST = Stamp(column, 5.0, 0.24, "corinthian", 0.0, 10, True, True, paint(226, 224, 214))
SLIM = Stamp(column, 1.95, 0.12, "doric", 0.0, 8, False, True, stone(226, 222, 209))
