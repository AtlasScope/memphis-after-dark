"""The eastern edge: the Medical Arts Building and the YMCA on Madison, the bank operations center, the garage on Court."""
import numpy as np
import shapely

from .kit import *  # noqa: F403
from .site import rect


def commonwealth(p):
    """The Medical Arts Building of 1926: glazed white terracotta with Gothic canopies over the second and the top floors."""
    b, d = p.b, p.d
    glaze = stone(236, 233, 225)
    brown, red = brick(128, 104, 88), brick(142, 86, 68)
    u0, v0, u1, v1 = -22.9, -9.3, 22.9, 9.2
    S, E, N, W = p.faces((u0, v0, u1, v1))
    base, step, top = 6.2, 3.66, 33.0
    floor = [base + step * k for k in range(8)]  # floor[0] is the second floor, floor[7] the foot of the parapet
    frame = (74, 60, 50)
    w = 1.42
    win = dict(w=w, h=2.16, mull=(w / 3, 1.08), bar=0.04, recess=0.26, frame=frame, use=FLATS, blinds=0.4, lift=0.1)
    # Windows on Madison: a close pair at either end, the rest singly between broad piers.
    singles = np.linspace(4.62, S.L - 4.62, 14)
    madison = [1.36, 2.99, *singles, S.L - 2.99, S.L - 1.36]
    fourth = list(np.linspace(2.35, E.L - 2.35, 6))
    for f, C in ((S, madison), (E, fourth)):
        L = f.L
        g = f.lowest(0, L)
        cells = [0.0, *[(x + y) / 2 for x, y in zip(C, C[1:])], L]
        # Each window sits in a strip of its own set back between the piers.
        deep = 0.24
        half = w / 2 + 0.07
        piers = [(0, C[0] - half), *[(x + half, y - half) for x, y in zip(C, C[1:])], (C[-1] + half, L)]
        f.blocks([(q, r, base, top - 0.5) for q, r in piers], 0.0, -deep, faces="flr", **glaze)
        for c in C:
            f.win(c - half, c + half, floor[1], floor[5], 4, 1, win, out=-deep, **(glaze | {"ao": 0.9}))
            f.win(c - half, c + half, base, floor[1], 1, 1, win | dict(h=2.3, arch=0.42, lift=-0.28), out=-deep, **(glaze | {"ao": 0.9}))
            f.win(c - half, c + half, floor[5], floor[7], 2, 1, win | dict(arch=0.34, lift=-0.05), out=-deep, **(glaze | {"ao": 0.9}))
            f.wall(c - half, c + half, floor[7], top - 0.5, -deep, **(glaze | {"ao": 0.9}))
        SPANDREL.press(d, f, [c for c in C for _ in range(4)], [y + 0.02 for _ in C for y in floor[2:6]], -deep)
        f.blocks([(c - half, c + half, y + 0.68, y + 0.78) for c in C for y in floor[1:7]], -deep + 0.12, -deep, faces="ftb", fine=True, **glaze)
        CANOPY.press(b, f, C, floor[1] - 1.42, 0.0)
        OGEE.press(d, f, C, floor[6] - 0.72, -deep + 0.02, 0.92)
        OGEE.press(b, f, C, floor[7] - 0.86, -deep + 0.06, 1.12)
        TIP.press(d, f, [(x + y) / 2 for x, y in zip(C, C[1:]) if y - x > 2], base + 1.35, 0.0)
        # Strings below the second, third and eighth floors; the one in the middle carries the canopies.
        f.run([(0, 0), (0.1, 0.04), (0.1, 0.16), (0.02, 0.22), (0.02, 0.7), (0.2, 0.84), (0.2, 0.98), (0, 1.08)], base - 0.98, caps=(f is S, f is E), **glaze)
        f.run([(0, 0), (0.12, 0.05), (0.12, 0.17), (0, 0.24)], floor[1] + 0.02, caps=(f is S, f is E), **glaze)
        f.run([(0, 0), (0.12, 0.05), (0.12, 0.17), (0, 0.24)], floor[6] - 0.02, caps=(f is S, f is E), **glaze)
        # Parapet: slim ribs run up from every pier, cusped panels between them, a crest of small leaves.
        ribs = [x for a, c in zip(C, C[1:]) for x in ((a + c) / 2 - 0.36, (a + c) / 2, (a + c) / 2 + 0.36) if c - a > 2] + [0.4, L - 0.4]
        f.studs(ribs, 0.14, floor[7] - 0.6, top + 0.05, 0.14, 0.0, "flrt", True, **glaze)
        f.blocks([(0, L, top - 0.62, top - 0.4), (0, L, top - 0.12, top + 0.06)], 0.16, -0.25, faces="ftb", **glaze)
        f.wall(0, L, top - 0.5, top, **glaze)
        crest(f, top - 0.42, "arch", 0.02, tall=0.32, step=0.36, wide=0.14, look=glaze)
        LEAF.press(d, f, f.row(0.72), top + 0.06, 0.02)
        # Street level as restored: glass between dark granite piers under the white band.
        granite = paint(58, 40, 38)
        shops = [(max(cells[k] + 0.35, 0.46), min(cells[k + 2] - 0.35, L - 0.46)) for k in range(0, len(cells) - 1, 2)]  # end piers as wide as they are deep
        edge = [0.0, *[x for q in shops for x in q], L]
        f.blocks([(edge[i], edge[i + 1], g - 1, base - 0.95) for i in range(0, len(edge), 2)], 0.0, -0.45, faces="flr", **granite)
        f.blocks([(0, L, 4.35, base - 0.95)], 0.0, -0.45, faces="fb", **granite)
        for i, (q, r) in enumerate(shops):
            mid = f is S and i == 4
            f.shop(q, r, 4.35, 0.42, 0.35, 0.75, 3, ((q + r) / 2, 1.9) if mid or i % 3 == 1 else None, (28, 28, 30), granite, granite, use=FLATS + ONE_ROOM if mid else SHOP, level=0.03, number="240" if mid else None)
    m = S.L / 2
    S.blocks([(m - 3.0, m + 3.0, 4.0, 4.4)], 1.7, 0.0, faces="flrtb", **paint(34, 34, 36))
    S.text("THE COMMONWEALTH", m, 4.1, 0.24, 1.72, "josefin-sans", weight=700, spacing=0.12, color=(236, 232, 222), light=0.35, prog=WITH_POWER, depth=0.03)
    # Party walls: grey-brown brick to the west with the old painted name, red brick to the north.
    sashes = sash(1.02, 1.8, frame=(222, 218, 208), use=FLATS, blinds=0.5)
    W.wall(0, W.L, W.lowest(0, W.L) - 1, base, **brown)
    W.win(0, W.L, base, floor[6], 6, 6, sashes, **brown)
    W.win(0, W.L / 2, floor[6], floor[7], 1, 3, sashes, **brown).wall(W.L / 2, W.L, floor[6], floor[7], **brown).wall(0, W.L, floor[7], top, **brown)
    q, r = W.L - 9.6, W.L - 0.9
    board = shapely.box(q, 28.0, r, 32.5)
    painted(W, [(board, matte(206, 200, 188)), (board.buffer(-0.16, join_style="mitre"), matte(54, 50, 50))])
    for words, y in (("HICKMAN", 30.55), ("BUILDING", 28.55)):
        W.text(words, (q + r) / 2, y, 1.34, 0.02, "archivo-black", wide=8.0, color=from_photo(214, 208, 196), mat=MATTE, depth=0.0)
    N.wall(0, N.L, N.lowest(0, N.L) - 1, 5.0, **red)
    N.win(0, 1.7, 5.0, top, 7, 1, dict(w=0.9, h=1.7, mull=(0, 0.85), bar=0.045, recess=0.16, frame=(222, 218, 208), use=FLATS, blinds=0.5), **red)
    N.win(1.7, N.L, 5.0, floor[7], 7, 15, sashes, **red).wall(1.7, N.L, floor[7], top, **red)
    roof(b, rect(u0, v0, u1, v1), 32.0, top, 0.35, (196, 194, 188), brown, glaze)
    # The small ninth floor with its white quoins.
    nine = rect(-18, -2.2, 17.5, v1 - 0.1)
    for f, cols in zip(p.faces(nine), (10, 3, 10, 3)):
        f.win(0, f.L, 32.0, 36.5, 1, cols, pair(1.9, 1.8, frame=(222, 218, 208), use=FLATS, blinds=0.5, lift=0.1), **brown)
        f.blocks([(x, y, k, k + 0.42) for k in np.arange(32.1, 36, 0.84) for x, y in ((0, 0.5), (f.L - 0.5, f.L))], 0.05, 0.0, faces="ft", fine=True, **glaze)
    roof(b, nine, 36.0, 36.5, 0.25, (186, 184, 178), brown, glaze)
    house(b, rect(1.4, 1.0, 5.6, 5.2), 36.0, 41.8, brown, (150, 146, 140), 0.3, coping=glaze)
    equipment(d, rect(-16, 0, 0, 8), 36.0, 40, 1.0, big=False)
    mast(d, (-3.0, v0 + 1.4), 32.0, 41.0, 0.07)
    p.place((u0, v0, u1, v1), 42)


def ymca(p):
    """The YMCA of 1909: orange brick between a rusticated arcade and a two-storey loggia of terracotta."""
    b, d = p.b, p.d
    front, side = brick(202, 146, 92), brick(150, 98, 78)
    terra, low = stone(161, 147, 128), stone(148, 136, 119)
    white = (232, 230, 222)
    ring = [(-7.0, -9.0), (17.0, -9.0), (17.0, 10.0), (20.0, 10.0), (20.0, 23.0), (-9.0, 23.0), (-9.0, 10.0), (-7.0, 10.0)]
    F = p.faces(ring)
    N = F[4]
    L = N.L
    base, arch0, top = 7.2, 19.6, 28.6
    q0, q1 = 3.5, L - 3.5
    w = (q1 - q0) / 5
    C = [q0 + w * (k + 0.5) for k in range(5)]
    g = N.lowest(0, L)
    # Ground floor: five deep round arches in banded blocks, scrolls that carry the balcony.
    holes = [arch_shape(c, 2.95, N.low(c) + 0.1, 5.35, 1.475, 12) for c in C]
    N.blocks([(0, q0 - 0.1, g - 1, base), (q1 + 0.1, L, g - 1, base)], 0.0, faces="f", **front)
    for y in (1.6, 3.3, 5.0):
        N.blocks([(0, q0 - 0.1, y, y + 0.42), (q1 + 0.1, L, y, y + 0.42)], 0.03, faces="ftb", **low)
    N.cut(holes, g - 1, base - 0.5, 1.0, q0 - 0.1, q1 + 0.1, 0.25, reveal=tone(low, 0.9), **low)
    N.blocks([(q0 - 0.1, q0 - 0.1, g - 1, base - 0.5)], 0.25, 0.0, faces="l", **low).blocks([(q1 + 0.1, q1 + 0.1, g - 1, base - 0.5)], 0.25, 0.0, faces="r", **low)
    for i, (c, h) in enumerate(zip(C, holes)):
        y0 = h.bounds[1]
        door = i == 2
        N.pane(c - 1.47, c + 1.47, y0, 5.35, -0.72, (2 if door else 3, 3), bar=0.1, frame=(66, 54, 44), use=CIVIC + ONE_ROOM, seed=LOBBY, shop=True, level=0.02, color=(66, 54, 44))
        N.hood(h, 0.42, 0.34, above=3.7, back=0.25, **tone(low, 1.05))
        for t in np.linspace(0.25, np.pi - 0.25, 9):  # wedge stones round the arch
            a = np.array([c + 1.92 * np.cos(t), 3.875 + 1.92 * np.sin(t)])
            e = np.array([c + 2.12 * np.cos(t), 3.875 + 2.12 * np.sin(t)])
            d.beam(N.at(*a, 0.32), N.at(*e, 0.32), 0.3, 0.12, up=tuple(N.away), **tone(low, 0.9))
    for y in np.arange(0.9, 6.3, 0.62):
        N.blocks([(q, r, y, y + 0.06) for q, r in zip([q0 - 0.1, *[c + 1.5 for c in C]], [*[c - 1.5 for c in C], q1 + 0.1]) if y < 3.8], 0.262, faces="f", fine=True, **tone(low, 0.55))
    SCROLL.press(b, N, [q0 + w * k for k in range(6)], base - 2.1, 0.25)
    N.run([(0.25, 0), (1.05, 0.12), (1.05, 0.3), (1.3, 0.42), (1.3, 0.62), (0, 0.74)], base - 0.45, q0 - 0.75, q1 + 0.75, **low)
    crest(N, base - 0.72, "dentil", 0.45, tall=0.26, step=0.3, wide=0.15, s0=q0 - 0.1, s1=q1 + 0.1, look=low)
    # Four floors of paired windows with bands of stone, a slim row at each end with ornament between the floors.
    r4 = (arch0 - base) / 4
    glass = dict(mull=(0, 1.05), bar=0.06, recess=0.18, frame=(210, 204, 190), use=HOTEL, blinds=0.5)
    N.win(q0, q1, base, arch0, 4, 5, dict(w=3.0, h=2.1, lift=-0.05, mull=(1.5, 1.05), bar=0.06, recess=0.18, frame=(210, 204, 190), use=HOTEL, blinds=0.5), **front)
    N.studs(C, 0.52, base, arch0, 0.012, -0.0, "f", False, **front)
    for k in range(4):
        y = base + r4 * (k + 0.5) - 0.05
        N.blocks([(q0, q1, y - 1.05 - 0.34, y - 1.05), (q0, q1, y + 1.05, y + 1.05 + 0.3)], 0.03, 0.0, faces="ftb", **tone(terra, 0.92))
    for s in (1.75, L - 1.75):
        N.win(s - 1.75, s + 1.75, base, top - 3.2, 6, 1, glass | dict(w=1.05, h=2.1, lift=-0.05), **front)
        y = [base + (top - 3.2 - base) / 6 * k for k in range(1, 6)]
        N.blocks([(s - 0.62, s + 0.62, k - 0.5, k + 0.42) for k in y], 0.06, 0.0, faces="flrtb", **tone(terra, 0.95))
        PLAQUE.press(d, N, s, [k - 0.04 for k in y], 0.06)
        N.wall(s - 1.75, s + 1.75, top - 3.2, top, **front)
    N.blocks([(0, 3.4, top - 1.2, top - 1.0), (L - 3.4, L, top - 1.2, top - 1.0)], 0.08, 0.0, faces="ftb", **terra)
    # Loggia: five dark arches between fluted piers, balusters below, lion heads under the piers, a deep bracketed cornice.
    a1, y1 = 25.05, 25.9
    great = [arch_shape(c, 2.9, arch0 + 1.15, a1 - 0.15, 1.45, 14) for c in C]
    N.cut(great, arch0, y1, 0.75, q0, q1, 0.3, reveal=tone(terra, 0.92), **terra)
    N.blocks([(q0, q0, arch0, y1)], 0.3, 0.0, faces="l", **terra).blocks([(q1, q1, arch0, y1)], 0.3, 0.0, faces="r", **terra).blocks([(q0, q1, arch0, arch0)], 0.3, 0.0, faces="b", **terra)
    for c, h in zip(C, great):
        N.pane(c - 1.45, c + 1.45, arch0 + 1.15, a1 - 0.15, -0.44, (4, 5), bar=0.07, frame=(58, 46, 38), use=HOTEL, level=0.04, color=(58, 46, 38), glass=(20, 18, 18))
        N.hood(h, 0.3, 0.46, above=a1 - 1.6, back=0.3, **tone(terra, 1.06))
        crest(N, arch0 + 0.3, "baluster", 0.42, tall=0.72, step=0.24, wide=0.12, s0=c - 1.45, s1=c + 1.45, look=tone(terra, 0.96))
        N.blocks([(c - 1.45, c + 1.45, arch0 + 1.0, arch0 + 1.16), (c - 1.45, c + 1.45, arch0 + 0.14, arch0 + 0.3)], 0.5, 0.3, faces="ftb", **terra)
    P = [q0 + 0.4, *[q0 + w * k for k in range(1, 5)], q1 - 0.4]
    N.studs(P, 0.74, arch0 + 0.1, a1 - 1.75, 0.52, 0.3, "flrb", False, **terra)
    N.studs([s + x for s in P for x in (-0.22, -0.07, 0.08, 0.23)], 0.07, arch0 + 1.3, a1 - 2.0, 0.55, 0.5, "f", True, **tone(terra, 0.6))
    N.studs(P, 0.9, a1 - 1.75, a1 - 1.45, 0.62, 0.3, "flrtb", False, **tone(terra, 1.05))
    LION.press(b, N, P, arch0 - 0.62, 0.0)
    ROSE.press(d, N, [q0 + w * k for k in range(1, 5)], a1 - 0.62, 0.3)
    N.blocks([(q0, q1, y1, y1 + 0.75)], 0.34, 0.0, faces="flrb", **terra)
    N.blocks([(q0, q1, y1 + 0.75, y1 + 1.5)], 0.33, 0.0, faces="flr", **terra).wall(q0, q1, y1 + 2.3, top, **terra)
    ROSE.press(d, N, N.row(0.95, q0 + 0.4, q1 - 0.4), y1 + 0.38, 0.34, 0.8)
    crest(N, y1 + 0.75, "dentil", 0.42, tall=0.24, step=0.28, wide=0.14, s0=q0, s1=q1, look=terra)
    BRACKET.press(b, N, N.row(0.92, q0 + 0.1, q1 - 0.1), y1 + 0.95, 0.34)
    N.run([(0.34, 0), (0.42, 0.06), (1.25, 0.2), (1.25, 0.42), (1.45, 0.6), (1.45, 0.78), (0, 0.95)], y1 + 1.45, q0 - 0.3, q1 + 0.3, **terra)
    N.blocks([(0, L, top, top + 0.16)], 0.08, -0.35, faces="flrtbi", **tone(terra, 0.95))
    # Side and back: red-brown brick, white windows in close groups, the old name painted near the corner.
    plain = sash(1.0, 1.75, frame=white, use=HOTEL, blinds=0.5)
    for i, f in enumerate(F):
        if f is N:
            continue
        lo = f.lowest(0, f.L) - 1
        f.wall(0, f.L, lo, 8.0, **side)
        f.wall(0, f.L, 25.6, top, **side)
        if i == 1:  # the long east side: four groups of three
            z = f.L / 4
            for k in range(4):
                a, c = z * (k + 0.5) - 1.75, z * (k + 0.5) + 1.75
                f.win(a, c, 8.0, 25.6, 5, 3, sash(0.98, 2.1, frame=white, use=HOTEL, blinds=0.5), **side)
            f.blocks([(q, r, 8.0, 25.6) for q, r in zip([0, *[z * (k + 0.5) + 1.75 for k in range(4)]], [*[z * (k + 0.5) - 1.75 for k in range(4)], f.L])], 0.0, faces="f", **side)
        elif f.L < 3.5:
            f.wall(0, f.L, 8.0, 25.6, **side)
        else:
            f.win(0, f.L, 8.0, 25.6, 5, max(2, int(f.L / 3.3)), plain, **side)
    E = F[3]
    board = shapely.box(4.2, 23.2, E.L - 0.8, 27.6)
    E.sheet(board, 0.015, **matte(62, 58, 58))
    E.text("YMCA", 4.2 + (E.L - 5.0) / 2, 24.05, 2.7, 0.03, "archivo-black", wide=7.6, color=from_photo(216, 212, 202), mat=MATTE, depth=0.0)
    ladder(E, 2.3, 2.6, 8.4, 25.2, 3.36)
    roof(b, ring, 28.0, top, 0.35, (222, 221, 216), side, terra)
    house(b, rect(-2.5, 2.4, 4.6, 12.6), 28.0, 31.0, side, (206, 204, 198), 0.3)
    equipment(d, rect(6, -7, 16, 20), 28.0, 45, 0.9, big=False)
    # The gymnasium behind and the low wing whose corner is rounded.
    gym = rect(-8.6, -23.6, 19.0, -9.0)
    for i, f in enumerate(p.faces(gym)):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 3.0, **side)
        if i in (0, 1):
            f.win(0, f.L, 3.0, 12.6, 1, max(3, int(f.L / 4)), dict(w=2.2, h=6.4, mull=(0.73, 1.07), bar=0.07, recess=0.2, arch=0.6, frame=white, use=HOTEL, level=0.04, blinds=0.0), **side)
        else:
            f.wall(0, f.L, 3.0, 12.6, **side)
        f.wall(0, f.L, 12.6, 17.3, **side)
        f.blocks([(0, f.L, 12.8, 13.1), (0, f.L, 17.1, 17.35)], 0.08, 0.0, faces="ftb", **terra)
    roof(b, gym, 16.8, 17.35, 0.3, (132, 104, 88), side, terra)
    equipment(d, rect(-6, -21, 16, -11), 16.8, 46, 1.0, big=False)
    t = np.linspace(0.0, np.pi / 2, 8)
    corner = [(-13.0 - 6.2 * np.sin(k), 12.6 + 6.3 * np.cos(k)) for k in t]
    low = [(-25.4, -23.0), (-8.7, -23.0), (-8.7, -9.0), (-7.1, -9.0), (-7.1, 10.0), (-9.1, 10.0), (-9.1, 19.4), *corner, (-19.2, 11.0), (-25.4, 11.0)]
    cream = stone(196, 184, 166)
    for f in p.faces(low):
        if f.o[0] > 0.9:
            continue
        lo = f.lowest(0, f.L) - 1
        if f.o[1] > -0.2 and f.L < 7:  # the rounded front on Madison
            f.wall(0, f.L, lo, 0.9, **stone(120, 112, 104))
            f.win(0, f.L, 0.9, 9.0, 2, max(1, int(f.L / 2.2)), dict(w=min(1.5, f.L - 0.35), h=2.5, mull=(0, 1.25), bar=0.06, recess=0.14, frame=(70, 66, 62), use=HOTEL, blinds=0.3), **cream)
            f.wall(0, f.L, 9.0, 10.7, **cream)
        else:
            f.wall(0, f.L, lo, 10.7, **side)
    line = [(-9.1, 19.4), *corner, (-19.2, 11.0), (-25.4, 11.0)]
    run(b, line, [(0, 0), (0.2, 0.08), (0.2, 0.3), (0.36, 0.42), (0.36, 0.6), (0, 0.7)], 9.6, **cream)
    run(b, line, [(0, 0), (0.12, 0.05), (0.12, 0.2), (0, 0.28)], 4.8, **cream)
    roof(b, low, 10.0, 10.7, 0.3, (226, 225, 220), side, cream)
    house(b, rect(-18.6, -18, -13.4, -13), 10.0, 14.6, side, (170, 166, 158))
    equipment(d, rect(-24, -8, -10, 8), 10.0, 47, 1.1)
    p.place([*[tuple(q) for q in low[:3]], (17.0, -9.0), (17.0, 10.0), (20.0, 10.0), (20.0, 23.0), (-9.0, 23.0), *low[6:]], 31)
    p.clear((-8.6, -23.6, 19.0, -9.0))


def thomas_bldg(p):
    """First National Bank's operations center of 1971 by Francis Mah: an egg-crate of precast concrete, empty and dark.

    Levels, bays, the low wall and its boards are measured in a photograph of May 2026, its camera solved from the survey.
    """
    b, d = p.b, p.d
    cast, pale = concrete(166, 151, 128), concrete(176, 162, 140)
    ledge = concrete(118, 107, 91)  # tops of the sills, dark with dirt
    ink, white = paint(26, 26, 28), dict(color=(236, 234, 228), mat=PAINT)
    u, v = 26.7, 26.45
    head, foot, first, step, rows, under, top = 2.85, 5.53, 7.55, 3.944, 5, 27.05, 28.35  # `first`: the slot under the lowest sills
    n, edge, c, proud = 24, 0.44, 0.42, 0.15
    F = p.faces((-u, -v, u, v))
    for e, f in zip([F[3], *F[:3]], F):  # the piers at the corners are cut off at 45 degrees, a groove parts them from the frames
        A, B = e.plan(e.L - c, proud), f.plan(c, proud)
        b.prism(shapely.Polygon([A, B, f.plan(c, -0.4), e.plan(e.L - c, -0.4)]), min(e.lowest(e.L - 1, e.L), f.lowest(0, 1)) - 1, under, **cast)
        side = p.face(A, B)
        side.blocks([(0, side.L, y, y + 0.03) for y in (head, *(first + 0.2 + step * np.arange(rows)))], 0.005, faces="f", fine=True, **tone(cast, 0.5))
    for i, f in enumerate(F):
        L, g = f.L, f.lowest(0, f.L)
        w = (L - 2 * edge) / n
        X = edge + w * np.arange(n + 1)
        mid = (X[:-1] + X[1:]) / 2
        pier = np.concatenate([[edge + 0.15], *[(x - 0.15, x + 0.15) for x in X[1:-1]], [L - edge - 0.15]])
        level = first + step * np.arange(rows)
        glass = dict(frame=(40, 38, 36), glass=(20, 20, 20), use=OFFICE, level=0.0, blinds=0.1, bar=0.05)
        # Every window fills its box from pier to pier; the lowest row sits nearly flush, the others deep behind their sills.
        f.win(edge, L - edge, foot, 7.44, 1, n, dict(w=w - 0.5, h=1.64, lift=0.02, recess=0.06, **glass), out=-0.2, **cast)
        f.win(edge, L - edge, first + 0.8, first + 0.8 + step * rows, rows, n, dict(w=w - 0.5, h=2.2, lift=0.03, recess=0.05, **glass), out=-0.53, **(cast | {"ao": 0.72}))
        f.blocks([(edge, L - edge, 7.2, first + 0.12)], 0.0, -0.2, faces="fb", **cast)
        f.blocks([(edge, L - edge, y + 3.0, min(y + step + 0.12, under)) for y in level], 0.0, -0.53, faces="fb", **cast)
        f.blocks([(x - w / 2 + 0.25, x + w / 2 - 0.25, y - 0.1, y + 0.1) for x in mid for y in level], 0.006, faces="f", fine=True, **tone(cast, 0.36))
        cell = [(x - w / 2 + 0.25, x + w / 2 - 0.25, y) for x in mid for y in level]
        f.blocks([(q, r, y + 0.12, y + 0.27) for q, r, y in cell], 0.1, 0.0, faces="fb", **pale)
        quads(b, [[f.at(q, y + 0.27, 0.1), f.at(r, y + 0.27, 0.1), f.at(r, y + 0.85, -0.53), f.at(q, y + 0.85, -0.53)] for q, r, y in cell], **ledge)
        f.studs(pier, 0.2, foot, under, proud, -0.53, "flr", False, **cast)
        f.studs(X[1:-1], 0.12, foot, under, 0.03, 0.0, "f", False, **tone(cast, 0.62))
        for q, r in ((c, edge + 0.06), (L - edge - 0.06, L - c)):
            f.wall(q, r, g - 1, under, -0.12, **tone(cast, 0.6))
        f.blocks([(edge + 0.05, L - edge - 0.05, head, foot)], proud, -0.5, faces="ftblr", **cast)
        f.blocks([(edge, L - edge, under - 0.07, under)], proud + 0.004, 0.0, faces="f", fine=True, **tone(cast, 0.45))
        # Ground floor: a bay takes four frames; a fin stands before every pier and leans back into the wall over the openings.
        X = X[::4]
        ends = [edge + 0.05, 1.27, *[x + e for x in X[1:-1] for e in (-0.57, 0.57)], L - 1.27, L - edge - 0.05]
        f.blocks([(q, r, g - 1, head) for q, r in zip(ends[::2], ends[1::2])], proud, -0.5, faces="flr", **cast)
        fins, o = [], proud + 0.36
        for x in X[1:-1]:
            q, r, y0, y1 = x - 0.32, x + 0.32, 3.32, 3.72
            fins += [[f.at(q, g - 1, o), f.at(r, g - 1, o), f.at(r, y0, o), f.at(q, y0, o)], [f.at(q, y0, o), f.at(r, y0, o), f.at(r, y1, proud), f.at(q, y1, proud)],
                     [f.at(q, g - 1, proud), f.at(q, g - 1, o), f.at(q, y0, o), f.at(q, y1, proud)], [f.at(r, g - 1, o), f.at(r, g - 1, proud), f.at(r, y1, proud), f.at(r, y0, o)]]
        quads(b, fins, **cast)
        for k, (q, r) in enumerate(zip(ends[1::2], ends[2::2])):
            if i in (0, 1):  # dark glass
                f.pane(q, r, g, head, -0.5, (6, 1), bar=0.09, frame=(30, 30, 32), glass=(16, 17, 18), use=OFFICE, level=0.0, blinds=0.0, color=(30, 30, 32))
            elif k in (1, 3):  # gates that stand open
                f.win(q, r, g, head, 1, 1, dict(w=r - q - 0.02, h=head - g - 0.02, recess=1.2, bar=0.002, frame=(58, 55, 50), deck=True, use=PARKING), out=-0.5, color=(58, 55, 50))
            else:
                first_ = len(b.uv)
                f.wall(q, r, g - 1, head, -0.5, color=from_photo(150, 136, 122), mat=CORRUGATED)
                for j in range(first_, len(b.uv)):
                    b.uv[j] = b.uv[j][:, ::-1]  # the ribs of a shutter lie level
    F[0].blocks([(1.27, 2.36, F[0].low(2), head)], -0.44, -0.5, faces="fr", color=from_photo(150, 98, 52), mat=WOOD)  # a pane closed with plywood
    k = c + 0.02
    crown = [(-u - 0.2, -v + k), (-u + k, -v - 0.2), (u - k, -v - 0.2), (u + 0.2, -v + k), (u + 0.2, v - k), (u - k, v + 0.2), (-u + k, v + 0.2), (-u - 0.2, v - k)]
    for q, r in zip(crown, np.roll(crown, -1, 0)):
        f = p.face(q, tuple(r))
        f.blocks([(0, f.L, under, top)], 0.0, -0.4, faces="fb", **cast)
    roof(b, crown, 27.35, top, 0.75, (72, 76, 82), cast, pale)
    tar = matte(104, 108, 112)
    rng = np.random.default_rng(1971)
    for x in np.arange(-u + 1.2, u - 1.5, 1.05):  # streaks where the roofing was patched
        q, h = rng.uniform(-v + 1, 10), rng.uniform(5, 24)
        lid(d, rect(x, q, x + rng.uniform(0.2, 0.5), min(q + h, v - 1)), 27.37, **tone(tar, rng.uniform(0.7, 1.15)))
    grey = (150, 148, 142)
    lv = louvre(b, (128, 126, 120), 1.8, 2.6)
    house(b, rect(-16.4, -8.4, -13.3, -1.6), 27.35, 31.5, matte(*grey), (120, 118, 114), 0.3)
    house(b, rect(-13.0, -8.4, -5.8, -2.4), 27.35, 31.8, matte(*grey), (108, 108, 108), 0.3, part=lv)
    house(b, rect(-5.6, -8.6, 8.5, -1.7), 27.35, 31.5, matte(140, 138, 134), (110, 110, 112), 0.3, part=lv)
    house(b, rect(-1.6, -5.5, 0.6, -3.6), 31.2, 33.0, matte(*grey), (150, 150, 148), 0.1)
    house(b, rect(-10.2, -16.6, -4.4, -11.5), 27.35, 31.2, matte(*grey), (118, 118, 118), 0.3, part=lv)
    for q, y in (((-11.2, -5.4), 31.5), ((-7.7, -5.4), 31.5), ((-8.8, -14.0), 30.9), ((-5.9, -14.0), 30.9)):
        cone(b, q, [(1.15, y), (1.15, y + 0.7), (0.98, y + 0.7), (0.98, y + 0.35), (0.0, y + 0.35)], 12, **metal(140, 142, 142))
    hood = matte(204, 202, 196)  # skylight whose roof climbs to the south
    q = [up(x, y) for x, y in (((13.8, -8.6), 30.7), ((18.4, -8.6), 30.7), ((18.4, -2.4), 28.5), ((13.8, -2.4), 28.5))]
    low_ = [up(x, 27.35) for x in ((13.8, -8.6), (18.4, -8.6), (18.4, -2.4), (13.8, -2.4))]
    b.flat(q + low_, [(0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)], **hood)
    # Low wall of buff brick along Court Avenue that turns into the yard; boards with the name and the ways in stand on it.
    buff, cope, rim = brick(196, 178, 146), stone(186, 180, 168), 0.8
    corner = (-u - 1.7, -v - 5.2)
    street, yard = p.face(corner, (u + 0.4, corner[1])), p.face((corner[0], -v + 8.85), corner)
    for f in (street, yard):
        S = np.linspace(0, f.L, max(3, round(f.L / 5)))
        f.blocks([(q, r, f.lowest(q, r) - 0.8, rim) for q, r in zip(S, S[1:])], 0.0, -0.3, faces="fi", **buff)
        f.blocks([(0, f.L, rim, rim + 0.06)], 0.02, -0.32, faces="ftbi", **cope)
    street.blocks([(street.L, street.L, street.low(street.L) - 0.8, rim)], 0.0, -0.3, faces="r", **buff)
    yard.blocks([(0, 0, yard.low(0) - 0.8, rim)], 0.0, -0.3, faces="l", **buff)
    at = lambda s: 8.85 - s  # measured from the corner of the building, northward
    yard.blocks([(at(1.88), at(-5.18), 0.86, 1.14)], -0.06, -0.12, faces="flrti", **ink)
    yard.text("300 / COURT - THOMAS BUILDING", at(-1.32), 0.9, 0.19, -0.055, "archivo-black", fine=True, wide=5.44, depth=0.0, **white)
    yard.blocks([(at(-3.96), at(-5.18), 1.14, 1.82)], -0.06, -0.12, faces="flrti", **ink)
    for words, h in (("EMPLOYEE", 1.66), ("ENTRANCE", 1.49)):
        yard.text(words, at(-4.57), h, 0.12, -0.055, "archivo-black", fine=True, wide=1.0, depth=0.0, **white)
    arrow = shapely.Polygon([(-0.09, 0), (0, -0.09), (0.09, 0), (0, 0.09)])
    move = shapely.affinity.translate
    yard.sheet(move(arrow.difference(shapely.affinity.scale(arrow, 0.6, 0.6)), at(-4.57), 1.34), -0.055, fine=True, **white)
    yard.blocks([(at(-4.48), at(-4.72), 0.9, 1.12)], -0.052, faces="f", fine=True, **white)
    yard.blocks([(at(-4.48), at(-4.76), 0.62, 0.79)], 0.006, faces="f", fine=True, **white)
    # Hazard placard and a second one for the gas that puts out fires.
    for s, look in ((-2.27, ((60, 96, 170), (232, 230, 224), (214, 176, 44), (190, 48, 40))), (-3.26, ((232, 230, 224),) * 4)):
        for k, col in enumerate(look):  # left, below, right, above
            e = np.radians(180 + 90 * k)
            q = shapely.Polygon([(0.12 * np.cos(e) + 0.112 * x, 0.54 + 0.12 * np.sin(e) + 0.112 * y) for x, y in ((-1, 0), (0, -1), (1, 0), (0, 1))])
            yard.sheet(move(q, at(s), 0), 0.012, fine=True, **paint(*col))
    street.blocks([(53.0, 54.6, 0.86, 1.62)], -0.06, -0.12, faces="flrti", **ink)
    for words, h in (("VISITOR", 1.4), ("ENTRANCE", 1.23)):
        street.text(words, 53.8, h, 0.12, -0.055, "archivo-black", fine=True, wide=1.0, depth=0.0, **white)
    # White steel fence that shuts the yard.
    q = [(-u - 1.95 - 1.9 * k, -v + 10.4) for k in range(5)]
    railing(d, [(*x, p.low(*x)) for x in q], h=1.7, post=1.9, kind="bars", color=(214, 212, 206), step=0.16)
    p.place((-u, -v, u, v), 33)


def omp_gar(p):
    """Parking decks of 1985 behind One Memphis Place, with a footbridge to the tower."""
    b, d = p.b, p.d
    cast = concrete(192, 187, 178)
    u0, v0, u1, v1 = -28.4, -19.0, 28.2, 19.0
    S, E, N, W = p.faces((u0, v0, u1, v1))
    dark = dict(recess=0.8, bar=0.002, frame=(150, 146, 138), deck=True, use=PARKING)
    for f in (S, N):
        h = 13.6
        n = 7
        w = f.L / n
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 1.6, **cast)
        f.win(0, f.L, 1.6, h, 4, n, dark | dict(w=w - 1.1, h=1.55, lift=0.45), **cast)
        f.studs(f.row(w, 0, f.L, 0.9, True), 0.9, g - 1, h + 1.0, 0.22, 0.0, "flrt", False, **cast)
        f.blocks([(0, f.L, 1.6 + 3.0 * k - 0.05, 1.6 + 3.0 * k + 0.06) for k in range(1, 4)], 0.05, 0.0, faces="ftb", **tone(cast, 0.85))
    for f in (E, W):  # tall slots between fins at the ends of the ramps
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 2.0, **cast)
        for q, r in ((0.0, f.L * 0.49), (f.L * 0.51, f.L)):
            f.win(q, r, 2.0, 13.4, 1, 7, dark | dict(w=1.35, h=9.6), **cast)
        f.blocks([(f.L * 0.49, f.L * 0.51, 2.0, 13.4)], 0.0, faces="f", **cast)
        f.studs(f.row(3.0), 0.5, 13.7, 14.2, 0.012, 0.0, "f", True, **tone(cast, 0.4))
    # Roof: the northern half falls to the east, the southern one climbs to meet a level deck over the end.
    u2, r = 17.0, 1.05
    deck = matte(172, 168, 160)
    x = [u0, u2, u1]
    ns, nn = [14.0, 16.0, 16.0], [14.0, 13.0, 16.0]
    quads(b, [[up((x[0], v0), ns[0]), up((x[1], v0), ns[1]), up((x[1], 0), ns[1]), up((x[0], 0), ns[0])], [up((x[1], v0), 16.0), up((u1, v0), 16.0), up((u1, v1), 16.0), up((x[1], v1), 16.0)],
              [up((x[0], 0), nn[0]), up((x[1], 0), nn[1]), up((x[1], v1), nn[1]), up((x[0], v1), nn[0])]], **deck)
    quads(b, [[up((x[1], 0), 13.0), up((x[0], 0), 14.0), up((x[0], 0), 14.0 + r), up((x[1], 0), 16.0 + r)], [up((x[0], 0), 13.9), up((x[1], 0), 15.9), up((x[1], 0), 16.0 + r), up((x[0], 0), 14.0 + r)],
              [up((x[1], v1), 13.0), up((x[1], 0), 13.0), up((x[1], 0), 16.0 + r), up((x[1], v1), 16.0 + r)], [up((x[1], 0), 15.9), up((x[1], v1), 15.9), up((x[1], v1), 16.0 + r), up((x[1], 0), 16.0 + r)]], **cast)
    for a, c, h0, h1 in (((u0, v0), (u2, v0), 14.0, 16.0), ((u2, v0), (u1, v0), 16.0, 16.0), ((u1, v0), (u1, v1), 16.0, 16.0), ((u1, v1), (u2, v1), 16.0, 16.0), ((u2, v1), (u0, v1), 13.0, 14.0), ((u0, v1), (u0, v0), 14.0, 14.0)):
        f = p.face(a, c)
        L = f.L
        lo = 13.4 if f.o[0] else 13.5
        quads(b, [[f.at(0, lo, 0.1), f.at(L, lo, 0.1), f.at(L, h1 + r, 0.1), f.at(0, h0 + r, 0.1)], [f.at(L, h1 - 0.2, -0.15), f.at(0, h0 - 0.2, -0.15), f.at(0, h0 + r, -0.15), f.at(L, h1 + r, -0.15)],
                  [f.at(0, h0 + r, 0.1), f.at(L, h1 + r, 0.1), f.at(L, h1 + r, -0.15), f.at(0, h0 + r, -0.15)]], **cast)
        f.blocks([(0, L, lo, lo)], 0.1, 0.0, faces="b", **cast)
    line = matte(226, 224, 216)
    q = []
    for v0_, v1_, h in ((v0 + 0.6, v0 + 5.6, ns), (-5.8, -0.8, ns), (0.8, 5.8, nn), (v1 - 5.6, v1 - 0.6, nn)):
        for a in np.arange(u0 + 3, u2 - 1, 2.65):
            y = h[0] + (h[1] - h[0]) * (a - u0) / (u2 - u0) + 0.03
            q.append([up((a, v0_), y), up((a + 0.1, v0_), y), up((a + 0.1, v1_), y), up((a, v1_), y)])
    quads(d, q, **line)
    for r_ in (rect(-29.2, v0 - 1.9, -22.5, v0 + 0.8), rect(12.2, v0 - 1.9, 17.6, v0 + 0.8)):  # stair towers
        for i, f in enumerate(p.faces(r_)):
            f.wall(0, f.L, f.lowest(0, f.L) - 1, 19.0, **cast)
            if i == 0:
                f.pane(f.L / 2 - 0.8, f.L / 2 + 0.8, 1.0, 17.4, 0.012, (2, 11), bar=0.06, frame=(120, 118, 112), use=PARKING, level=0.4, blinds=0.0, color=cast["color"])
        roof(b, r_, 18.7, 19.0, 0.2, (160, 156, 148), cast)
    # Footbridge to the tower.
    for f in (p.face((-39.5, -9.0), (u0, -9.0)), p.face((u0, -5.2), (-39.5, -5.2))):
        f.win(0, f.L, 7.6, 10.7, 1, 4, dict(w=f.L / 4 - 0.12, h=1.9, recess=0.04, bar=0.05, frame=(150, 146, 138), use=OFFICE, level=0.1, blinds=0.0, lift=0.2), **cast)
    p.face((-39.5, -5.2), (-39.5, -9.0)).wall(0, 3.8, 7.6, 10.7, **cast)
    lid(b, rect(-39.5, -9.0, u0, -5.2), 10.7, **deck)
    flatten(b, shapely.Polygon(rect(-39.5, -9.0, u0, -5.2)), lambda q: np.stack([q[:, 0], np.full(len(q), 7.6), -q[:, 1]], 1), -UP, True, **(cast | {"ao": 0.5}))
    for u_ in (-20, -4, 11):
        for v in (-9.5, 9.5):
            h = 15.0 if v < 0 else 13.5
            d.beam(up((u_, v), h), up((u_, v), h + 5.5), 0.12, 0.12, up=(1, 0, 0), **metal(150, 152, 154))
            d.box(up((u_, v), h + 5.55), (1.4, 0.12, 0.34), color=(150, 152, 154), mat=METAL)
            d.box(up((u_, v), h + 5.46), (1.2, 0.05, 0.26), color=(255, 240, 214), mat=LAMP, light=5.0, prog=WITH_LAMPS)
            p.lamp(u_, v, h + 5.4)
    p.place((u0, v0, u1, v1), 19)


# Ornaments -----------------------------------------------------------------------------------------------------------
GLAZE = dict(color=from_photo(232, 228, 219), mat=STONE)
SHADE = dict(color=from_photo(176, 170, 158), mat=STONE)
EARTH = dict(color=from_photo(163, 149, 130), mat=STONE)


def _ribbon(b, line, wide, z0, z1, **look):
    """A flat band along a line on the wall, z0 to z1 in front of it."""
    g = shapely.geometry.polygon.orient(shapely.LineString(line).buffer(wide / 2, cap_style="flat", join_style="mitre", quad_segs=2).simplify(0.008))
    flatten(b, g, lambda q: np.stack([q[:, 0], q[:, 1], np.full(len(q), z1)], 1), np.array([0, 0, 1.0]), **look)
    for r in [g.exterior, *g.interiors]:
        q = np.asarray(r.coords)
        P = lambda k, z: np.stack([k[:, 0], k[:, 1], np.full(len(k), z)], 1)
        a, c = q[:-1], q[1:]
        quads(b, np.stack([P(a, z0), P(c, z0), P(c, z1), P(a, z1)], 1), **(look | {"ao": 0.8}))


def _ogee(r, h, n=5):
    """Curve of an ogee arch of half width r that ends in a point h above its springing."""
    t = np.linspace(0, 1, n * 2 + 1)
    x = r * (1 - t) ** 0.75 * (1 - 0.32 * np.sin(np.pi * t))
    left = [(-a, h * k) for a, k in zip(x, t)]
    return left + [(-a, k) for a, k in left[:-1]][::-1]


def _canopy(b):
    """Projecting Gothic canopy over a window of the second floor: two cusped arches, a fringe and three finials."""
    w = 0.95
    b.box((0, 1.5, 0.2), (2 * w, 0.14, 0.4), **GLAZE)
    for x0, x1, z0, z1 in ((-w, -w, 0.0, 0.36), (w, w, 0.36, 0.0)):
        b.flat([(x0, 0.35, z0), (x1, 0.35, z1), (x1, 1.45, z1), (x0, 1.45, z0)], [(0, 1, 2, 3)], **SHADE)
    b.flat([(-w, 0.75, 0.2), (w, 0.75, 0.2), (w, 1.45, 0.36), (-w, 1.45, 0.36)], [(0, 1, 2, 3)], **SHADE)
    for c in (-0.48, 0.48):
        _ribbon(b, [(c + x * 0.98, 0.28 + y) for x, y in _ogee(0.45, 1.05, 3)], 0.12, 0.2, 0.42, **GLAZE)
    _ribbon(b, [(x, -0.12 + y) for x, y in _ogee(0.86, 0.95, 4)], 0.13, 0.0, 0.2, **GLAZE)
    for x in (-w, 0.0, w):
        b.box((x, 0.95, 0.4), (0.13, 1.5, 0.13), **GLAZE)
        b.lathe([(0.09, 1.7), (0.1, 1.8), (0.0, 2.2)], sides=4, center=(x, 0, 0.4), **GLAZE)
        b.lathe([(0.0, 0.0), (0.12, 0.14), (0.1, 0.26)], sides=4, center=(x, 0, 0.4), **GLAZE)


def _ogee_hood(b):
    """Ogee hood over the windows of the two upper floors with a shield and a leafy point."""
    _ribbon(b, [(x, y) for x, y in _ogee(0.8, 1.35, 4)], 0.16, 0.0, 0.26, **GLAZE)
    b.flat([(-0.2, 0.62, 0.08), (0, 0.34, 0.1), (0.2, 0.62, 0.08), (0.18, 0.92, 0.12), (-0.18, 0.92, 0.12)], [(0, 1, 2, 3, 4)], **GLAZE)
    b.flat([(-0.6, 0.12, 0.02), (0.6, 0.12, 0.02), (0.0, 1.15, 0.02)], [(0, 1, 2)], **SHADE)
    for s in (-1, 1):  # leaves on the back of the hood
        for x, y in ((0.5, 0.62), (0.28, 0.98)):
            b.flat([(s * x, y, 0.2), (s * (x + 0.2), y + 0.08, 0.3), (s * (x + 0.06), y + 0.26, 0.2)][::s], [(0, 1, 2)], **GLAZE)
    b.lathe([(0.05, 1.3), (0.13, 1.45), (0.06, 1.55), (0.12, 1.68), (0.0, 1.95)], sides=4, center=(0, 0, 0.14), **GLAZE)


def _spandrel(b):
    """Panel of tracery under a window: two crossing curves in a frame."""
    w, h = 0.74, 0.68
    b.flat([(-w, 0, 0.015), (w, 0, 0.015), (w, h, 0.015), (-w, h, 0.015)], [(0, 1, 2, 3)], **SHADE)
    for c in (-0.37, 0.37):
        for s in (-1, 1):
            t = np.linspace(-1, 1, 5)
            line = [(c + s * (0.2 * np.cos(k * np.pi / 2) - 0.02) * (1 if i % 2 == 0 else 1.05), h / 2 + k * h * 0.46) for i, k in enumerate(t)]
            g = shapely.LineString(line).buffer(0.045, cap_style="flat", join_style="mitre", quad_segs=1)
            flatten(b, g, lambda q: np.stack([q[:, 0], q[:, 1], np.full(len(q), 0.07)], 1), np.array([0, 0, 1.0]), **GLAZE)
    for x in (-w + 0.03, 0.0, w - 0.03):
        b.flat([(x - 0.035, 0, 0.08), (x + 0.035, 0, 0.08), (x + 0.035, h, 0.08), (x - 0.035, h, 0.08)], [(0, 1, 2, 3)], **GLAZE)


def _tip(b):
    """Leafy point in relief on the piers of the second floor."""
    b.flat([(-0.05, 0, 0.03), (0.05, 0, 0.03), (0.05, 0.8, 0.03), (-0.05, 0.8, 0.03)], [(0, 1, 2, 3)], **SHADE)
    for y, w in ((0.3, 0.13), (0.55, 0.11), (0.8, 0.09)):
        b.flat([(0, y - 0.1, 0.05), (w, y, 0.07), (0, y + 0.12, 0.05), (-w, y, 0.07)], [(0, 1, 2, 3)], **GLAZE)
    b.flat([(-0.05, 0.85, 0.05), (0.05, 0.85, 0.05), (0, 1.2, 0.05)], [(0, 1, 2)], **GLAZE)


def _leaf(b):
    """Crest on the parapet."""
    antefix(b, 0.3, 0.34, GLAZE["color"], z=0.1)


def _scroll(b):
    """Large scrolled console 1.7 m high."""
    console(b, [(0, 0), (0.22, 0.0), (0.34, 0.16), (0.3, 0.42), (0.46, 0.85), (0.78, 1.2), (0.86, 1.5), (0.8, 1.7), (0, 1.7)], 0.3, 0.88, **EARTH)
    for y, z, r in ((0.2, 0.2, 0.2), (1.42, 0.62, 0.27)):
        b.tube([(-0.35, y, z), (0.35, y, z)], r, sides=8, **EARTH)
    quads(b, [[(-0.1, 0.5, 0.36), (0.1, 0.5, 0.36), (0.1, 1.05, 0.68), (-0.1, 1.05, 0.68)]], **(EARTH | {"color": from_photo(182, 168, 147)}))


def _bracket(b):
    """Modillion under the cornice."""
    console(b, [(0, 0), (0.14, 0.02), (0.22, 0.18), (0.62, 0.32), (0.7, 0.5), (0, 0.5)], 0.14, 0.86, **EARTH)


def _lion(b):
    """Mask that carries a pier of the loggia."""
    b.lathe([(0.0, 0.0), (0.2, 0.08), (0.36, 0.3), (0.42, 0.62), (0.4, 0.75), (0.0, 0.78)], sides=8, center=(0, 0, 0.12), **EARTH)
    b.box((0, 0.24, 0.4), (0.24, 0.22, 0.2), **EARTH)
    for x in (-0.14, 0.14):
        b.box((x, 0.5, 0.42), (0.1, 0.07, 0.06), color=from_photo(92, 80, 66), mat=STONE)
    b.box((0, 0.8, 0.26), (0.86, 0.12, 0.52), **EARTH)


def _plaque(b):
    """Ornament between the windows of the end bays: an oval between scrolls."""
    rosette(b, 0.24, 6, 0.06, (178, 164, 142))
    for s in (-1, 1):
        b.flat([(s * 0.26, -0.24, 0.03), (s * 0.5, -0.1, 0.05), (s * 0.5, 0.16, 0.05), (s * 0.28, 0.26, 0.03)][::s], [(0, 1, 2, 3)], color=from_photo(172, 158, 138), mat=STONE)


CANOPY, OGEE, SPANDREL, TIP, LEAF, SCROLL, BRACKET, LION, PLAQUE = (Stamp(f) for f in (_canopy, _ogee_hood, _spandrel, _tip, _leaf, _scroll, _bracket, _lion, _plaque))
ROSE = Stamp(rosette, 0.3, 8, 0.06, (180, 166, 144))
