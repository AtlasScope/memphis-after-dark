"""St. Patrick, the ruin of Clayborn Temple, the I AM A MAN Plaza and the Reflection Park.

Clayborn Temple is shown as it was documented after the fire of 28 April 2025: tower, both big gables, the round stair turret and
the rear wing standing, roof, west front and one chimney fallen, steel shores and fences round it (aerial of June 2025, press
photographs of April 2025 and February 2026). Nothing found says how much of the debris is left in December 2026.
The sculptures of both parks are protected works; what stands here in their place is plain and our own.
"""
from kit import *

ROCK = {"color": (136, 125, 105), "mat": STONE}
SMOOTH = {"color": (150, 139, 118), "mat": STONE}
SOOTY = {"color": (84, 58, 48), "mat": BRICK}
CHAR = (26, 24, 23)
TAN = {"color": (120, 94, 72), "mat": BRICK}
PALE = {"color": (176, 160, 136), "mat": STONE}


# St. Patrick --------------------------------------------------------------------------------------------------------------
def tower_tiers(S, ring, tiers, wall, louvre=None, n=3, w=0.95, gap=1.35):
    """Triple arched openings on all four sides of a tower, one group for every (foot, head)."""
    for f in S.faces(ring):
        holes = [arched(f.n / 2 + (k - (n - 1) / 2) * gap, w, y0, y1) for y0, y1 in tiers for k in range(n)]
        yield f, holes


def covered_walk(S):
    """Shingled roof on slim posts along the school next door and across the garden to the sacristy, as the lidar has it."""
    b = S.b
    roofs = [[(-25.7, -11.4, 4.25), (-25.7, -11.95, 4.1), (-22.5, -15.6, 3.1), (-15.4, -15.6, 3.1), (-15.4, -11.4, 4.25)],
             [(-25.7, -11.95, 4.1), (-25.7, -41.0, 4.1), (-22.5, -41.0, 3.1), (-22.5, -15.6, 3.1)],
             [(-25.7, -41.0, 4.85), (-25.7, -47.5, 4.85), (-22.5, -47.5, 3.9), (-22.5, -41.0, 3.9)]]
    for r in roofs:
        top, under = [up(q[:2], q[2]) for q in r], [up(q[:2], q[2] - 0.2) for q in r]
        n = len(r)
        b.flat(top, [tuple(range(n))], color=(104, 104, 110), mat=MATTE)
        b.flat(under, [tuple(range(n))[::-1]], color=(120, 112, 100), mat=WOOD, ao=0.7)
        for i in range(n):
            j = (i + 1) % n
            b.flat([under[i], under[j], top[j], top[i]], [(0, 1, 2, 3)], **PALE)
    posts = [(-22.75, v, 3.0) for v in np.arange(-15.8, -41, -4.2)] + [(-22.75, v, 3.8) for v in (-41.4, -44.3, -47.2)] + [(u, -15.35, 3.0) for u in (-19.2, -15.6)]
    for u, v, y in posts:
        b.box(up((u, v), y / 2 - 0.25), (0.26, y + 0.5, 0.26), skip=("-y", "+y"), **PALE)
    solid(b, rect(-15.4, -15.6, -14.7, -11.4), FOOT, 5.6, top=True, top_kw=PALE, **TAN)
    solid(b, rect(-14.7, -15.5, -11.7, -11.5), 4.1, 4.45, top=True, bottom=True, top_kw=dict(color=(120, 134, 150), mat=METAL), **PALE)


def st_patrick():
    """Front, aisle and tower after one small photograph; heights from the lidar. Bays along the aisles are estimated."""
    S = Site("st_patrick")
    b, d = S.b, S.d
    tile = {"color": (138, 96, 78), "mat": CORRUGATED}
    glass = dict(mull=(0.45, 0.7), bar=0.05, frame=(66, 60, 54), glass=(44, 46, 54), use=CHURCH, level=0.02, blinds=0)
    # Front block with its pediment to the north
    N, W, E = 18.4, -7.2, 7.2
    f = S.face((E, N), (W, N))
    m = f.n / 2
    door, window = arched(m, 2.3, 0.4, 6.2), box(m - 0.85, 8.3, m + 0.85, 11.3)
    f.cut([door, window], FOOT, 14.0, depth=0.8, **TAN)
    f.poly(arched(m, 2.4, 0.2, 6.3), out=-0.7, color=(58, 46, 40), mat=WOOD)
    f.poly(arched(m, 2.3, 4.2, 6.2), out=-0.62, color=(38, 42, 50), mat=GLASS, light=0.01, prog=WITH_LAMPS)
    f.block(m - 1.15, m + 1.15, 4.0, 4.25, -0.4, -0.7, "lr", **PALE)
    f.block(m - 0.04, m + 0.04, 0.4, 4.0, -0.62, -0.7, "tb", color=(30, 24, 22), mat=WOOD)
    ring_ = arched(m, 3.1, 0.2, 6.65).difference(arched(m, 2.3, 0.0, 6.2))
    f.poly(ring_, out=0.14, back=0.0, **PALE)
    f.plane(8.3, 11.3, m - 0.85, m + 0.85, -0.6, win=glass | dict(bay=1.6875, storey=3.0, w=1.5, h=2.8, seed=0.2), cols=1, rows=1, color=(50, 44, 40))
    f.poly(box(m - 1.25, 8.0, m + 1.25, 11.7).difference(window), out=0.12, back=0.0, **PALE)
    f.poly(Polygon([(m - 1.6, 11.7), (m + 1.6, 11.7), (m, 12.7)]), out=0.25, back=0.0, **PALE)
    f.block(m - 1.7, m + 1.7, 7.55, 7.9, 0.95, 0.0, b=b, **PALE)
    railing(d, [(*f.p(m - 1.6, 0.0), 7.9), (*f.p(m - 1.6, 0.85), 7.9), (*f.p(m + 1.6, 0.85), 7.9), (*f.p(m + 1.6, 0.0), 7.9)], 0.95, 1.2, "bars", color=(40, 38, 36))
    for s in (1.0, 2.55, f.n - 2.55, f.n - 1.0):  # paired pilasters on stone pedestals
        f.block(s - 0.72, s + 0.72, FOOT, 0.9, 0.55, 0.0, "b", b=b, **PALE)
        f.block(s - 0.6, s + 0.6, 0.9, 3.0, 0.42, 0.0, "tb", b=b, **TAN)
        f.block(s - 0.68, s + 0.68, 3.0, 3.45, 0.52, 0.0, "", b=b, **PALE)
        f.block(s - 0.48, s + 0.48, 3.45, 12.0, 0.34, 0.0, "tb", b=b, color=(134, 106, 82), mat=BRICK)
        f.block(s - 0.6, s + 0.6, 12.0, 12.7, 0.42, 0.0, "", b=b, **PALE)
    body = rect(W, 10.8, E, N)
    for g in S.faces(body):
        if g.a[1] == N and g.c[1] == N:
            continue
        g.plane(FOOT if g.a[1] != 10.8 or g.c[1] != 10.8 else 13.0, 14.0, **TAN)
    sweep(b, ccw(body), [(0, 12.7), (0.32, 12.75), (0.32, 13.3), (0.42, 13.35), (0.42, 13.7), (0.95, 14.05), (0.95, 14.5), (0.0, 14.6)], 0, **PALE)
    peak = 18.0
    for v, flip in ((N, 1), (10.8, -1)):
        g = S.face((E, v), (W, v)) if flip > 0 else S.face((W, v), (E, v))
        g.poly(Polygon([(0, 14.5), (g.n, 14.5), (g.n / 2, peak - 0.35)]), out=0.0, **TAN)
    for s in (-1, 1):  # roof slopes with a thick raking cornice
        q = [(s * 8.15, 10.0), (s * 8.15, 19.3), (0, 19.3), (0, 10.0)]
        ys = (14.35, 14.35, peak, peak)
        for lift, kw, up_side in ((0.22, tile, True), (-0.3, PALE, False)):
            v = [up(p, y + lift) for p, y in zip(q, ys)]
            order = (0, 1, 2, 3) if (s > 0) == up_side else (3, 2, 1, 0)
            b.flat(v, [order], **kw)
        for i, j in ((1, 2), (3, 0), (0, 1)):
            v = [up(q[i], ys[i] - 0.3), up(q[j], ys[j] - 0.3), up(q[j], ys[j] + 0.22), up(q[i], ys[i] + 0.22)]
            b.flat(v if s > 0 else v[::-1], [(0, 1, 2, 3)], **PALE)
    for p, y in (((0, 18.3), 18.2), ((-7.4, 18.3), 14.8), ((7.4, 18.3), 14.8)):  # blocks for statues at the corners of the pediment
        b.box(up(p, y + 0.35), (1.0, 1.0, 1.0), skip=("-y",), **PALE)
    # Aisle ends with a blind niche, a balustrade corner and a scroll up to the front
    for s in (-1, 1):
        a, c = ((-7.2, 18.0), (-10.3, 18.0)) if s < 0 else ((10.3, 18.0), (7.2, 18.0))
        f = S.face(a, c)
        f.cut([arched(f.n / 2, 1.3, 1.1, 5.6)], FOOT, 8.0, depth=0.35, behind=dict(color=(112, 88, 68), mat=BRICK), **TAN)
        f.poly(arched(f.n / 2, 1.8, 0.9, 5.9).difference(arched(f.n / 2, 1.3, 0.0, 5.6)), out=0.1, back=0.0, **PALE)
        g = S.face((-10.3, 18.0), (-10.3, 10.8)) if s < 0 else S.face((10.3, 10.8), (10.3, 18.0))
        g.cut([arched(g.n / 2, 1.3, 1.9, 5.6)], FOOT, 8.0, depth=0.35, behind=dict(win=glass | dict(bay=1.3125, storey=3.75, w=1.2, h=3.7, seed=0.3), color=(58, 50, 44)), **TAN)
        g.poly(arched(g.n / 2, 1.8, 1.6, 5.9).difference(arched(g.n / 2, 1.3, 1.9, 5.6)), out=0.1, back=0.0, **PALE)
        wing = [(-10.3, 10.8), (-7.2, 10.8), (-7.2, 18.0), (-10.3, 18.0)] if s < 0 else [(7.2, 10.8), (10.3, 10.8), (10.3, 18.0), (7.2, 18.0)]
        sweep(b, ccw(wing), [(0, 6.9), (0.12, 6.95), (0.12, 7.4), (0.45, 7.75), (0.45, 8.1), (0.1, 8.15), (0.1, 8.75), (-0.3, 8.75), (-0.3, 8.2)], 0, **PALE)
        lid(b, wing, 8.2, **tile)
        for v in (17.4, 11.4):
            k = np.linspace(0, np.pi / 2, 7)
            scroll = [(7.2 * s, 8.2), *[(s * (7.2 + 2.4 * (1 - np.sin(t))), 8.2 + 4.6 * (1 - np.cos(t))) for t in k]]
            h = S.face((s * 7.2, v), (s * 9.6, v))
            for w, o in ((h, 0.25), (S.face((s * 9.6, v), (s * 7.2, v)), 0.25)):
                shape = Polygon([((abs(x) - 7.2) if w is h else 2.4 - (abs(x) - 7.2), y) for x, y in scroll]).buffer(0)
                w.poly(shape, out=o, back=0.0, **PALE)
        for p in ((s * 9.7, 17.4), (s * 9.7, 11.5)):
            b.box(up(p, 9.0), (0.8, 0.9, 0.8), skip=("-y",), **PALE)
            d.lathe([(0.3, 0), (0.34, 0.5), (0.2, 1.1), (0.28, 1.35), (0.12, 1.55), (0.16, 1.75), (0.0, 1.9)], center=up(p, 9.45), sides=8, color=(190, 150, 70) if s < 0 else (176, 160, 136), mat=STONE)
    # Aisles, clerestory and nave
    for s in (-1, 1):
        f = S.face((-10.1, 10.8), (-10.1, -10.0)) if s < 0 else S.face((10.1, -10.0), (10.1, 10.8))
        at = [f.n / 6 * (k + 0.5) for k in range(6)]
        f.cut([arched(x, 1.25, 2.4, 5.6) for x in at], FOOT, 6.6, depth=0.3, behind=dict(win=glass | dict(bay=3.46875, storey=3.25, w=1.3, h=3.2, seed=0.35), cols=6, rows=2, color=(58, 50, 44)), **TAN)
        for x in at:
            f.block(x - 0.85, x + 0.85, 2.15, 2.4, 0.14, 0.0, "b", b=d, **PALE)
        f.ribs([f.n / 6 * k for k in range(7)], FOOT, 6.6, 0.75, 0.16, 0.0, "tb", **TAN)
        f.moulding([(0, 0), (0.18, 0.04), (0.18, 0.9), (0.42, 1.2), (0.42, 1.45), (0.0, 1.5)], 6.6, ends=False, **PALE)
        v = [up(p, y) for p, y in (((s * 10.5, -10.0), 8.05), ((s * 10.5, 10.8), 8.05), ((s * 5.8, 10.8), 9.45), ((s * 5.8, -10.0), 9.45))]
        b.flat(v if s > 0 else v[::-1], [(0, 1, 2, 3)], **tile)
        g = S.face((-5.8, 10.8), (-5.8, -11.3)) if s < 0 else S.face((5.8, -11.3), (5.8, 10.8))
        g.strips(9.2, 13.2, [g.n / 6 * (k + 0.5) for k in range(6)], 1.125, glass | dict(bay=1.125, storey=4.0, w=1.05, h=1.9, lift=0.35, mull=(0.52, 0.65), seed=0.4), 1, **TAN)
        g.moulding([(0, 0), (0.3, 0.15), (0.3, 0.4), (0, 0.42)], 12.9, ends=False, **PALE)
        v = [up(p, y) for p, y in (((s * 6.3, -11.6), 13.2), ((s * 6.3, 10.8), 13.2), ((0, 10.8), 15.95), ((0, -11.6), 15.95))]
        b.flat(v if s > 0 else v[::-1], [(0, 1, 2, 3)], **tile)
    f = S.face((-5.8, -11.3), (5.8, -11.3))
    f.poly(Polygon([(0, 7.0), (f.n, 7.0), (f.n, 13.3), (f.n / 2, 15.7), (0, 13.3)]), **TAN)
    for s in (-1, 1):
        S.face(*(((-10.1, -10.0), (-5.8, -10.0)) if s < 0 else ((5.8, -10.0), (10.1, -10.0)))).plane(FOOT, 8.6, **TAN)
    q = arc((-0.4, -11.3), 4.4, 180, 360, 8)
    sector(b, (-0.4, -11.3), [(4.4, FOOT), (4.4, 7.7), (4.7, 7.9), (4.7, 8.1)], np.linspace(180, 360, 13), **TAN)
    sector(b, (-0.4, -11.3), [(4.7, 8.1), (0.0, 11.2)], np.linspace(180, 360, 13), **tile)
    sac = rect(-11.7, -17.0, -4.2, -10.0)
    for f in S.faces(sac):
        f.strips(FOOT, 8.5, [f.n / 3, f.n * 2 / 3], 1.0, glass | dict(bay=1.0, storey=4.0, w=0.9, h=1.9, lift=0.6, seed=0.5), 2, **TAN)
    roof(b, sac, 8.5, 0.5, 0.3, (150, 146, 138), (176, 160, 136), STONE)
    # Bell tower
    t = rect(4.2, -17.7, 11.4, -10.4)
    tiers = [(14.6, 18.0), (19.4, 22.8), (24.2, 27.6)]
    for f, holes in tower_tiers(S, t, tiers, TAN):
        f.cut(holes, FOOT, 28.6, depth=0.7, **TAN)
        for y0, _ in tiers:
            f.block(1.2, f.n - 1.2, y0 - 0.3, y0, 0.14, 0.0, "b", b=b, **PALE)
        f.rails([13.6, 18.55, 23.35], 0.25, 0.1, **PALE)
        for y0, y1 in tiers:
            for k in (-0.5, 0.5):
                b.lathe([(0.17, 0), (0.17, y1 - y0 - 0.9), (0.26, y1 - y0 - 0.6), (0.26, y1 - y0 - 0.45)], center=f.at(f.n / 2 + k * 1.35, y0, -0.2), sides=7, color=(176, 160, 136), mat=STONE)
        inner = S.face(f.p(f.n - 0.7, -0.7), f.p(0.7, -0.7))
        inner.cut([shapely.affinity.translate(h, -0.7) for h in holes], 13.8, 28.6, color=(58, 46, 38), mat=BRICK, ao=0.6)
    for y in (14.2, 19.0, 23.8):
        lid(b, grow(t, -0.7), y, color=(70, 58, 48), ao=0.5)
    sweep(b, ccw(t), [(0, 28.3), (0.2, 28.4), (0.2, 28.9), (0.85, 29.3), (0.85, 29.55)], 0, **PALE)
    lid(b, grow(t, 0.85), 29.3, down=True, color=(110, 92, 74), ao=0.6)
    spire(b, grow(t, 0.95), 29.5, 33.0, **tile)
    c = (7.8, -14.05)
    b.lathe([(0.45, 0), (0.45, 0.35), (0.25, 0.5), (0.25, 0.7)], center=up(c, 32.6), sides=8, **PALE)
    white = {"color": (232, 230, 222), "mat": PAINT}
    b.box(up(c, 34.35), (0.26, 2.5, 0.26), **white)
    b.box(up(c, 34.75), (1.7, 0.26, 0.26), **white)
    for o, h in (((-0.85, 0), 34.75), ((0.85, 0), 34.75), ((0, 0), 35.55)):
        d.box(up((c[0] + o[0], c[1]), h), (0.42, 0.42, 0.2), **white)
    covered_walk(S)
    for k in range(3):  # steps to the door
        w = 3.2 + 0.5 * k
        b.box(up((0, 18.9 + 0.35 * (2 - k)), 0.1 - 0.17 * k - 0.6), (2 * w, 1.2, 1.6), skip=("-y",), **PALE)
    S.place([(-10.3, -10), (-11.7, -10), (-11.7, -17), (4.2, -17), (4.2, -17.7), (11.4, -17.7), (11.4, -10), (10.3, -10), (10.3, 18), (7.2, 18.4), (-7.2, 18.4), (-10.3, 18)], 33)
    return S


# Clayborn Temple -----------------------------------------------------------------------------------------------------------
def ragged(rng, points, amp=0.5, step=0.6):
    """Broken upper edge through points (s, y)."""
    out = []
    for (s0, y0), (s1, y1) in zip(points, points[1:]):
        n = max(1, int(abs(s1 - s0) / step))
        for k in range(n):
            t = k / n
            out.append((s0 + (s1 - s0) * t, y0 + (y1 - y0) * t + (rng.uniform(-amp, amp) if k or out else 0)))
    return [*out, points[-1]]


def shell(S, a, c, outline, holes=(), thick=0.75, stone=ROCK, brick=SOOTY):
    """A standing wall seen from both sides: stone outside, brick black with smoke inside."""
    f = S.face(a, c)
    g = Polygon(outline).buffer(0)
    for h in holes:
        g = g.difference(h)
    f.poly(g, out=0.0, back=-thick, **stone)
    r = S.face(f.p(f.n, -thick), f.p(0, -thick))
    r.poly(shapely.affinity.translate(shapely.affinity.scale(g, -1, 1, origin=(0, 0)), f.n), **brick)
    return f


def soot(f, s0, s1, y0, y1, dark=0.75):
    """Smoke stain on the broken stone over an opening, thinning upwards and to the sides."""
    m, r = 7, 5
    s, y = np.meshgrid(np.linspace(s0, s1, m), np.linspace(y0, y1, r))
    h, w = (y - y0) / (y1 - y0), np.abs(2 * (s - s0) / (s1 - s0) - 1)
    k = dark * np.clip(1 - h, 0, 1) ** 0.8 * np.clip(1 - w ** 3, 0, 1)
    col = np.array(ROCK["color"])[None] * (1 - k.ravel()[:, None]) + np.array(CHAR)[None] * k.ravel()[:, None]
    i = (np.arange(r - 1)[:, None] * m + np.arange(m - 1)).ravel()
    f.b.add(f.lay(np.stack([s.ravel(), y.ravel()], 1), 0.02), np.tile(f.normal, (m * r, 1)), np.concatenate([np.stack([i, i + 1, i + m + 1], 1), np.stack([i, i + m + 1, i + m], 1)]), color=col, uv=np.stack([s.ravel() + ROCKFACED, y.ravel() - FOOT], 1), mat=STONE)


def rubble(b, d, rng, c, ru, rv, h, n, colors, y=0.0, size=(0.25, 0.75), mat=STONE):
    """A heap of fallen stone: a rough cone with blocks lying on it."""
    m = 14
    k = np.linspace(0, 2 * np.pi, m, endpoint=False)
    pts, tri = [up(c, y + h)], []
    for j, t in enumerate((0.4, 0.75, 1.0)):
        for a in k:
            q = t * rng.uniform(0.85, 1.12)
            pts.append(up((c[0] + ru * q * np.cos(a), c[1] + rv * q * np.sin(a)), y + h * (1 - t) ** 1.1 * rng.uniform(0.75, 1.25) - (0.4 if j == 2 else 0)))
    for i in range(m):
        i1 = (i + 1) % m
        tri.append((0, 1 + i, 1 + i1))
        for j in range(2):
            a0, b0 = 1 + j * m, 1 + (j + 1) * m
            tri += [(a0 + i, b0 + i, b0 + i1), (a0 + i, b0 + i1, a0 + i1)]
    for t in tri:
        b.flat([pts[e] for e in t], [(0, 1, 2)], color=tuple(np.array(colors[rng.integers(len(colors))]) * rng.uniform(0.55, 0.85)), mat=mat)
    for _ in range(n):
        a, t = rng.uniform(0, 2 * np.pi), np.sqrt(rng.uniform(0, 1.15))
        p = (c[0] + ru * t * np.cos(a), c[1] + rv * t * np.sin(a))
        z = rng.uniform(*size, 3) * (1, 0.6, 0.8)
        d.box(up(p, y + h * max(0, 1 - t) ** 1.1 + z[1] * 0.25), tuple(z), yaw=rng.uniform(0, np.pi), color=tuple(np.array(colors[rng.integers(len(colors))]) * rng.uniform(0.75, 1.05)), mat=mat, skip=("-y",))


def chainlink(S, path, h=2.0):
    """Temporary fence on concrete blocks. Its wire is a veil that src/world/colossus/Fences.ts draws, with a post every 3.05 m."""
    d = S.d
    line = shapely.LineString(path)
    q = np.array([line.interpolate(s).coords[0] for s in [*np.arange(0, line.length - 0.5, 3.05), line.length]])
    g = S.ground(q)
    for i, p in enumerate(q):
        d.tube([up(p, g[i]), up(p, g[i] + h)], 0.03, sides=5, color=(150, 152, 152), mat=PAINT)
        if i % 2 == 0:
            d.box(up(p, g[i] + 0.2), (0.9, 0.4, 0.35), yaw=0.2, color=(150, 146, 138), mat=CONCRETE, skip=("-y",))
    S.fences.append({"height": h, "at": [[round(float(e), 2), round(S.y0 + float(y), 2), round(float(n), 2)] for (e, n), y in zip((S.frame(*p) for p in q), g)]})


def tracery(S, a, c, middle, w, y0, spring, top, thick, color):
    """Burnt frame of the great window: five lights under crossing arches."""
    f = S.face(a, c)
    b = S.b
    bar = {"color": color, "mat": WOOD}
    o = -thick * 0.55
    xs = [middle + w * (k / 5 - 0.5) for k in range(6)]
    for x in xs[1:-1]:
        f.block(x - 0.09, x + 0.09, y0, spring, o + 0.12, o - 0.12, "tb", b=b, **bar)
    f.rails([y0 + (spring - y0) * k for k in (0.0, 0.36, 0.7, 1.0)], 0.16, o + 0.1, middle - w / 2, middle + w / 2, o - 0.1, "lr", b=b, **bar)
    q = lambda x, y: f.at(x, y, o)
    lancet = w / 5
    for k in range(5):  # small pointed heads
        x0, x1 = xs[k], xs[k + 1]
        for s, e in ((x0, x1), (x1, x0)):
            pts = [q(s + (e - s) * (1 - np.cos(t)) * 0.5 * 1.0, spring + lancet * 1.05 * np.sin(t)) for t in np.linspace(0, np.pi / 2, 5)]
            b.tube(pts, 0.075, sides=4, **bar)
    for s in (-1, 1):  # two big crossing curves
        pts = [q(middle + s * w * (0.5 - 0.72 * (1 - np.cos(t))), spring + (top - spring) * 0.98 * np.sin(t)) for t in np.linspace(0, np.pi / 2.35, 8)]
        b.tube(pts, 0.09, sides=4, **bar)


def pointed(middle, w, y0, spring, top, n=7):
    """Broad pointed opening."""
    t = np.linspace(0, 1, n)
    side = lambda s: [(middle + s * w / 2 * np.cos(np.pi / 2 * k) ** 0.75, spring + (top - spring) * np.sin(np.pi / 2 * k)) for k in t]
    return Polygon([(middle - w / 2, y0), (middle + w / 2, y0), *side(1), *side(-1)[::-1]]).buffer(0)


def clayborn_temple():
    S = Site("clayborn_temple")
    b, d = S.b, S.d
    rng = np.random.default_rng(1892)
    low = -2.6
    # Tower with stepped corner buttresses
    u0, v0, u1, v1 = -27.8, -15.3, -20.7, -8.2
    core = rect(u0 + 0.35, v0 + 0.35, u1 - 0.35, v1 - 0.35)
    louvre = {"color": (62, 54, 46), "mat": WOOD}
    for i, f in enumerate(S.faces(core)):
        m = f.n / 2
        portal = i in (0, 3)  # south and west, towards the plaza and the street
        three = lambda w, y0, y1, gap, rise=None: [arched(m + k * gap, w, y0, y1) if rise else box(m + k * gap - w / 2, y0, m + k * gap + w / 2, y1) for k in (-1, 0, 1)]
        slits, short, tall, top = three(0.5, 7.9, 10.5, 1.15), three(0.8, 15.2, 18.2, 1.25), three(0.95, 20.4, 23.9, 1.45), three(0.95, 25.0, 28.3, 1.45, True)
        holes = [*slits, *short, *tall, *top] + ([arched(m, 2.9, low, 4.6)] if portal else [])
        f.cut(holes, low, 30.2, depth=0.6, behind=dict(color=(24, 22, 21), ao=0.6), **ROCK)
        for w, y0, y1, gap in ((0.95, 20.4, 23.9, 1.45), (0.95, 25.0, 27.8, 1.45)):
            for k in (-1, 0, 1):
                for y in np.arange(y0 + 0.2, y1, 0.42):
                    if rng.random() < 0.8:
                        d.flat([f.at(m + k * gap - w / 2, y, -0.15), f.at(m + k * gap + w / 2, y, -0.15), f.at(m + k * gap + w / 2, y + 0.22, -0.4), f.at(m + k * gap - w / 2, y + 0.22, -0.4)], [(0, 1, 2, 3)], **louvre)
        for k in (-1, 0, 1):
            f.block(m + k * 1.25 - 0.05, m + k * 1.25 + 0.05, 15.2, 18.2, -0.2, -0.4, "tb", b=b, **SMOOTH)
            f.poly(arched(m + k * 1.45, 1.5, 27.2, 28.65).difference(arched(m + k * 1.45, 0.95, 20, 28.3)), out=0.08, back=0.0, **SMOOTH)
        f.rails([7.1], 0.45, 0.22, b=b, **SMOOTH)
        f.rails([14.9, 20.05], 0.28, 0.1, 1.2, f.n - 1.2, b=b, **SMOOTH)
        f.rails([24.35], 0.3, 0.12, 1.2, f.n - 1.2, b=b, **SMOOTH)
        for k in np.arange(0.35, f.n, 0.55):  # dentils under the belt
            f.block(k - 0.14, k + 0.14, 6.85, 7.1, 0.14, 0.0, "t", b=d, **SMOOTH)
        for k in np.arange(0.5, f.n - 0.2, 0.9):  # corbel arcade
            f.block(k - 0.13, k + 0.13, 28.75, 29.4, 0.2, 0.0, "", b=b, **SMOOTH)
        f.rails([29.4], 0.8, 0.3, b=b, **ROCK)
        if portal:
            f.poly(arched(m, 4.7, 2.9, 5.5).difference(arched(m, 2.9, 0, 4.6)), out=0.12, back=0.0, **SMOOTH)
            for s in (-1.7, 1.7):
                f.block(m + s - 0.27, m + s + 0.27, 2.75, 3.15, 0.2, 0.0, "", b=b, **SMOOTH)
            f.plane(-0.4, 3.0, m - 1.45, m + 1.45, -0.55, color=(150, 122, 86), mat=WOOD)
        soot(f, m - 2.4, m + 2.4, 28.3, 30.1, 0.6)
    for cu, cv, su, sv in ((u0, v0, 1, 1), (u1, v0, -1, 1), (u1, v1, -1, -1), (u0, v1, 1, -1)):
        for w, l, y0, y1 in ((1.75, 0.45, low, 12.5), (1.6, 0.2, 12.5, 19.2), (1.45, 0.0, 19.2, 24.2)):
            q = np.array([(cu - su * l, cv - sv * l), (cu + su * w, cv - sv * l), (cu + su * w, cv + sv * w), (cu - su * l, cv + sv * w)])
            solid(b, q, y0, y1, top=False, **ROCK)
            t = np.array([(cu - su * (l - 0.3), cv - sv * (l - 0.3)), (cu + su * w, cv - sv * (l - 0.3)), (cu + su * w, cv + sv * w), (cu - su * (l - 0.3), cv + sv * w)])
            for i, j in zip(range(4), (1, 2, 3, 0)):
                a, e = (ccw(q), ccw(t))
                b.flat([up(a[i], y1), up(a[j], y1), up(e[j], y1 + 0.75), up(e[i], y1 + 0.75)], [(0, 1, 2, 3)], **SMOOTH)
            lid(b, t, y1 + 0.74, **SMOOTH)
    ring = grow(core, 0.3)
    edge = [(-0.3 - 0.35, 0.0), (0.0, 0.0)]
    sweep(b, ccw(ring), edge, 30.2, **SMOOTH)
    upright(b, grow(core, -0.35), 27.5, 30.2, inward=True, color=(44, 38, 34), mat=BRICK)
    lid(b, grow(core, -0.35), 28.2, color=(26, 24, 23))
    for _ in range(16):  # burnt roof timbers
        p, q = (rng.uniform((u0 + 0.8, v0 + 0.8), (u1 - 0.8, v1 - 0.8)) for _ in range(2))
        b.beam(up(p, rng.uniform(28.3, 30.0)), up(q, rng.uniform(28.6, 31.0)), 0.16, 0.22, color=CHAR, mat=WOOD)
    # The two big gables
    gable_ = [(0, low), (13, low), (13, 11.3), (13.3, 11.4), (13.3, 11.9), (6.5, 18.2), (-0.3, 11.9), (-0.3, 11.4), (0, 11.3)]
    win = pointed(6.5, 7.3, 3.2, 7.6, 12.0)
    slots = [box(s - 0.24, 14.4, s + 0.24, 15.5) for s in (5.3, 6.1, 6.9, 7.7)]
    for a, c, frame_color in (((-19.2, -13.7), (-6.2, -13.7), (112, 104, 94)), ((-6.2, 13.9), (-19.2, 13.9), (40, 37, 34))):
        f = shell(S, a, c, gable_, [win, *slots])
        f.poly(pointed(6.5, 9.0, 6.2, 7.6, 12.9).difference(pointed(6.5, 7.3, 3.0, 7.6, 12.0)), out=0.12, back=0.0, **SMOOTH)
        f.block(2.6, 10.4, 2.85, 3.2, 0.2, 0.0, "", b=b, **SMOOTH)
        f.block(4.7, 8.3, 14.0, 14.35, 0.14, 0.0, "", b=b, **SMOOTH)
        for s0, y0, s1, y1 in ((-0.4, 11.9, 6.5, 18.3), (13.4, 11.9, 6.5, 18.3)):
            b.beam(f.at(s0, y0 + 0.1, -0.35), f.at(s1, y1 + 0.1, -0.35), 1.0, 0.25, **SMOOTH)
        b.lathe([(0.3, 0), (0.18, 0.4), (0.28, 0.6), (0.0, 1.0)], center=f.at(6.5, 18.2, -0.35), sides=6, **SMOOTH)
        for s in (0.55, 12.45):
            f.block(s - 0.6, s + 0.6, low, 9.6, 0.5, 0.0, "tb", b=b, **ROCK)
            b.flat([f.at(s - 0.6, 9.6, 0.5), f.at(s + 0.6, 9.6, 0.5), f.at(s + 0.6, 10.6, 0.0), f.at(s - 0.6, 10.6, 0.0)], [(0, 1, 2, 3)], **SMOOTH)
        soot(f, 3.2, 9.8, 12.05, 14.0, 0.85)
        tracery(S, a, c, 6.5, 7.3, 3.2, 7.6, 12.0, 0.75, frame_color)
        side = 1 if a[1] < 0 else -1
        for x in (-10.0, -6.2):  # raking steel shores down to concrete blocks
            foot = np.array([x + 11.0 * 0.35 - 1.0, side * -22.8 if side > 0 else 24.6])
            g0 = float(S.ground([foot])[0])
            head = np.array([x - 5.6, a[1] - side * 0.15])
            b.beam(up(head, 12.6), up(foot, g0 + 0.5), 0.3, 0.3, color=(142, 148, 150), mat=PAINT)
            b.box(up(foot, g0 + 0.4), (1.6, 0.9, 1.2), yaw=0.3, color=(170, 166, 156), mat=CONCRETE, skip=("-y",))
            f.block((head[0] - a[0]) * side - 0.35, (head[0] - a[0]) * side + 0.35, 11.9, 13.2, 0.12, 0.0, b=b, color=(142, 148, 150), mat=PAINT)
    # South wall with its porch, up to the stair turret
    f = shell(S, (-6.2, -12.2), (7.2, -12.2), [(0, low), (13.4, low), *ragged(rng, [(13.4, 8.4), (8, 8.6), (4, 8.2), (0, 9.4)], 0.25)],
              [box(1.0, 2.6, 2.1, 7.0), box(4.0, 4.6, 5.3, 7.2), box(6.2, 4.6, 7.3, 7.2), box(8.0, 4.6, 9.1, 7.2), arched(9.3, 3.2, low, 2.9), box(4.0, 0.6, 5.6, 2.6)])
    for s0, s1, y in ((0.8, 2.3, 7.0), (3.8, 9.3, 7.2)):
        soot(f, s0, s1, y, 8.1, 0.8)
    f.rails([3.6], 0.3, 0.12, 3.0, 13.4, b=b, **SMOOTH)
    p = S.face((0.8, -14.4), (6.6, -14.4))
    shell(S, (0.8, -14.4), (6.6, -14.4), [(0, low), (5.8, low), (5.8, 4.2), (0, 4.2)], [arched(2.9, 3.4, low, 2.7)], 0.5)
    for a, c in (((0.8, -12.2), (0.8, -14.4)), ((6.6, -14.4), (6.6, -12.2))):
        shell(S, a, c, [(0, low), (2.2, low), (2.2, 4.2), (0, 4.2)], [], 0.4)
    for k in np.arange(0.4, 5.6, 0.95):
        p.block(k - 0.28, k + 0.28, 4.2, 4.75, 0.05, -0.45, "b", b=b, **SMOOTH)
    # Turret, open to the sky
    c, r = np.array([10.2, -10.4]), 3.5
    oct_ = arc(c, r, 22.5, 382.5, 8)[:-1]
    for i, (a, e) in enumerate(zip(oct_, np.roll(oct_, -1, 0))):
        n = float(np.linalg.norm(e - a))
        south = 4 <= i <= 7
        holes = [box(n / 2 - 0.6, 3.6, n / 2 + 0.6, 6.0), box(n / 2 - 0.6, 7.9, n / 2 + 0.6, 10.0)] if south else []
        f = shell(S, a, e, [(0, low), (n, low), *ragged(rng, [(n, 11.4), (0, 11.4)], 0.35)], holes, 0.5)
        f.rails([6.9, 10.6], 0.25, 0.12, b=b, **SMOOTH)
        for s in (0, n):
            f.block(max(0, s - 0.3), min(n, s + 0.3), low, 10.6, 0.06, 0.0, "tb", b=b, **SMOOTH)
        for h in holes:
            x0, y0, x1, y1 = h.bounds
            f.poly(box(x0, y0, x1, y1).difference(box(x0 + 0.1, y0 + 0.1, x1 - 0.1, y1 - 0.1)).union(box(x0, (y0 + y1) / 2 - 0.05, x1, (y0 + y1) / 2 + 0.05)), out=-0.2, color=(196, 192, 182), mat=PAINT, b=d)
    # Rear wing: walls whole, the roof patched with blue-grey sheets, new red boards on its hip
    w = [(13.4, -11.8), (27.2, -11.8), (27.2, -4.3), (13.4, -4.3)]
    for i, f in enumerate(S.faces(w)):
        if i == 3:
            continue
        n = 5 if i in (0, 2) else 2
        at = [f.n / n * (k + 0.5) for k in range(n)]
        f.cut([box(s - 0.5, y0, s + 0.5, y0 + 1.9) for s in at for y0 in (0.4, 4.0)], low - 1, 6.7, depth=0.25, behind=dict(win=dict(bay=1.0, storey=1.9375, w=0.96, h=1.9, mull=(0, 0.95), bar=0.07, frame=(196, 192, 182), glass=(26, 26, 28), use=CHURCH, level=0.0001, seed=0.8), color=(196, 192, 182)), **ROCK)
        f.moulding([(0, 0), (0.2, 0.1), (0.2, 0.3), (0, 0.32)], 6.5, **SMOOTH)
    mid = -8.05
    sheet = {"color": (112, 124, 134), "mat": MATTE}
    b.flat([up((12.6, -12.2), 6.7), up((22.0, -12.2), 6.7), up((22.0, mid), 9.6), up((12.6, mid), 9.6)], [(0, 1, 2, 3)], **sheet)
    b.flat([up((22.0, -3.9), 6.7), up((12.6, -3.9), 6.7), up((12.6, mid), 9.6), up((22.0, mid), 9.6)], [(0, 1, 2, 3)], **sheet)
    red = {"color": (116, 62, 56), "mat": WOOD}
    b.flat([up((22.0, -12.2), 6.7), up((27.6, -12.2), 6.7), up((24.0, mid), 9.6), up((22.0, mid), 9.6)], [(0, 1, 2, 3)], **red)
    b.flat([up((27.6, -12.2), 6.7), up((27.6, -3.9), 6.7), up((24.0, mid), 9.6)], [(0, 1, 2)], **red)
    b.flat([up((27.6, -3.9), 6.7), up((22.0, -3.9), 6.7), up((22.0, mid), 9.6), up((24.0, mid), 9.6)], [(0, 1, 2, 3)], **red)
    # What is left of the north side: a brick wall with the stump of its chimney
    brick = {"color": (128, 80, 64), "mat": BRICK}
    shell(S, (8.6, 9.0), (-3.0, 9.0), [(0, low), (11.6, low), *ragged(rng, [(11.6, 7.2), (8.5, 5.8), (4, 6.6), (0, 3.2)], 0.6)], [box(2.6, 1.2, 3.8, 4.0), box(6.0, 1.2, 7.2, 4.0)], 0.5, brick)
    solid(b, rect(-0.9, 6.9, 0.9, 8.7), low, 9.2, color=(118, 70, 56), mat=BRICK)
    for a, e, hs in (((-6.2, 11.6), (-3.0, 11.6), (3.0, 4.4)), ((-26.0, 11.4), (-19.2, 11.4), (2.4, 5.6)), ((-26.6, 4.0), (-26.6, 1.0), (1.6, 1.2)), ((-26.6, -5.0), (-26.6, -8.2), (1.8, 4.6))):
        n = float(np.linalg.norm(np.subtract(e, a)))
        shell(S, a, e, [(0, low), (n, low), *ragged(rng, [(n, hs[1]), (0, hs[0])], 0.35)])
    # Inside: a floor of ash and charred timber; the west front lies in the street-side corner
    floor = Polygon([(-26.4, -8.4), (-20.4, -8.4), (-20.4, -13.0), (-6.2, -13.0), (-6.2, -11.6), (7.0, -11.6), (8.4, -7.0), (12.6, -4.3), (9.0, 9.0), (-5.6, 11.4), (-6.2, 13.2), (-19.2, 13.2), (-26.4, 11.0)])
    ash = np.random.default_rng(7)
    bump = {}

    def height(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        return np.array([0.35 + bump.setdefault((round(x * 2), round(y * 2)), ash.uniform(0.0, 0.7)) for x, y in zip(u.ravel(), v.ravel())]).reshape(u.shape)

    for i in range(-14, 7):
        for j in range(-8, 8):
            cell = floor.intersection(box(i * 2, j * 2, i * 2 + 2, j * 2 + 2))
            if not cell.is_empty and cell.area > 0.02:
                k = ash.uniform(0.6, 1.3)
                warm = i > -1 and j > -3
                lid(b, cell, height, color=tuple(np.clip(np.array((112, 76, 64) if warm else (44, 41, 40)) * k, 0, 255)), mat=MATTE)
    for _ in range(80):
        p = rng.uniform((-25, -11), (5, 10))
        if not floor.buffer(-1.5).contains(shapely.Point(p)):
            continue
        a, l = rng.uniform(0, np.pi), rng.uniform(2, 6)
        q = p + l * np.array([np.cos(a), np.sin(a)])
        if floor.buffer(-0.5).contains(shapely.Point(q)):
            d.beam(up(p, rng.uniform(0.7, 1.2)), up(q, rng.uniform(0.7, 2.4)), 0.2, 0.28, color=tuple(np.array(CHAR) * rng.uniform(0.8, 1.6)), mat=WOOD)
    stones = [(176, 160, 128), (158, 142, 112), (190, 174, 144), (140, 122, 98)]
    rubble(b, d, rng, (-27.0, 6.8), 5.2, 5.0, 2.6, 110, stones)
    rubble(b, d, rng, (-26.2, -3.0), 3.2, 3.4, 1.4, 45, stones)
    rubble(b, d, rng, (-3.0, -7.0), 3.8, 3.4, 2.0, 60, [(140, 84, 68), (156, 104, 84), (120, 70, 58)], y=0.5, size=(0.15, 0.4), mat=BRICK)
    rubble(b, d, rng, (5.0, 4.0), 6.0, 4.6, 1.2, 70, [(140, 84, 68), (150, 96, 78), (170, 150, 122)], y=0.3, size=(0.15, 0.45), mat=BRICK)
    rubble(b, d, rng, (11.0, -14.0), 2.8, 1.4, 0.8, 24, stones, y=-0.7)
    # Fences, a site box and a camera mast
    chainlink(S, [(-31.0, 13.5), (-32.4, -8.0), (-30.4, -17.4), (-22.0, -19.6), (-13, -20.4)])
    chainlink(S, [(-13, -20.4), (26.5, -21.0), (29.4, -12), (29.6, 12.5), (10, 15.5), (-6, 16.0)])
    path = shapely.LineString([(-12.6, -20.7), (26.2, -21.3)])
    for s in np.arange(0.0, path.length - 2.4, 2.44):  # painted boards in front of it
        p, q = (np.array(path.interpolate(x).coords[0]) for x in (s, s + 2.4))
        g = S.ground([p, q])
        tone = (34, 34, 36) if int(s / 2.44) % 4 else (70, 78, 84)
        v = [up(p, g[0] + 0.05), up(q, g[1] + 0.05), up(q, g[1] + 2.35), up(p, g[0] + 2.35)]
        b.flat(v, [(0, 1, 2, 3), (3, 2, 1, 0)], color=tone, mat=WOOD)
    g = float(S.ground([(21, -14.8)])[0])
    b.box(up((21.2, -14.8), g + 1.6), (7.0, 2.6, 2.4), color=(214, 214, 210), mat=CORRUGATED, skip=("-y",))
    m = np.array([-19.4, -17.6])
    g = float(S.ground([m])[0])
    b.box(up(m, g + 1.1), (2.9, 1.5, 1.6), yaw=0.2, color=(216, 220, 222), mat=PAINT, skip=("-y",))
    b.beam(up(m + (-1.3, -0.5), g + 2.0), up(m + (1.2, -0.9), g + 3.0), 1.3, 0.06, color=(38, 48, 70), mat=GLASS)
    b.tube([up(m + (-1.2, 0.4), g + 1.0), up(m + (-1.2, 0.4), g + 8.6)], [0.09, 0.05], sides=6, color=(64, 132, 138), mat=PAINT)
    rockfaced(b, ROCK["color"])
    d.box(up(m + (-1.2, 0.4), g + 8.6), (0.4, 0.3, 0.4), color=(230, 232, 232), mat=PAINT)
    d.box(up(m + (-1.2, 0.2), g + 8.2), (0.3, 0.12, 0.3), color=(232, 240, 255), mat=LAMP, light=6.0, prog=WITH_POWER)
    S.place([(-28.4, -15.8), (-20.2, -15.8), (-19.2, -14.4), (27.4, -12), (27.4, -4), (9, 9.4), (-6, 14.2), (-19.2, 14.2), (-28.4, 12)], 31)
    return S


# I AM A MAN Plaza ----------------------------------------------------------------------------------------------------------
def ribbon(b, line, height, foot, thick, n=28, flutes=0, **kw):
    """A curved wall whose top sweeps up and down along its length. height and foot: functions of the way along, 0 to 1.
    flutes: long hollows in both faces that follow the sweep and close up towards the low end."""
    line = shapely.LineString(line)
    q = np.array([line.interpolate(k / n, normalized=True).coords[0] for k in range(n + 1)])
    t = np.gradient(q, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    o = np.stack([t[:, 1], -t[:, 0]], 1) * thick / 2
    y0 = foot(q)
    y1 = y0 + np.array([height(k / n) for k in range(n + 1)])
    for i in range(n):
        A, B, Cc, D = q[i] + o[i], q[i + 1] + o[i + 1], q[i] - o[i], q[i + 1] - o[i + 1]
        rows = 2 * flutes or 1
        for k in range(rows):
            l, h = (np.array([y0[i:i + 2] + (y1 - y0)[i:i + 2] * e / rows]).ravel() - (0.4 if e == 0 else 0) for e in (k, k + 1))
            s, t = (1 - (0.12 if flutes and e % 2 else 0) for e in (k, k + 1))  # how far out the face stands there
            face = lambda p, m, r, j: up(q[m] + (p - q[m]) * r, j)
            b.flat([face(A, i, s, l[0]), face(B, i + 1, s, l[1]), face(B, i + 1, t, h[1]), face(A, i, t, h[0])], [(0, 1, 2, 3)], **kw)
            b.flat([face(D, i + 1, s, l[1]), face(Cc, i, s, l[0]), face(Cc, i, t, h[0]), face(D, i + 1, t, h[1])], [(0, 1, 2, 3)], **kw)
        b.flat([up(A, y1[i]), up(B, y1[i + 1]), up(D, y1[i + 1]), up(Cc, y1[i])], [(0, 1, 2, 3)], **kw)
    for i, s in ((0, 1), (n, -1)):
        A, Cc = q[i] + o[i], q[i] - o[i]
        v = [up(Cc, y0[i] - 0.4), up(A, y0[i] - 0.4), up(A, y1[i]), up(Cc, y1[i])]
        b.flat(v if s > 0 else v[::-1], [(0, 1, 2, 3)], **kw)


def curve(points, step=0.6):
    """Even points along a soft line through the given ones."""
    from arena import smooth

    return smooth(points, step)


def i_am_a_man_plaza():
    S = Site("i_am_a_man_plaza")
    b, d = S.b, S.d
    y = float(S.ground([(0, 0)])[0])
    a = np.radians(17)
    k = np.linspace(0, 2 * np.pi, 49)[:-1]
    oval = lambda ru, rv: np.stack([7.2 + ru * np.cos(k) * np.cos(a) - rv * np.sin(k) * np.sin(a), 1.9 + ru * np.cos(k) * np.sin(a) + rv * np.sin(k) * np.cos(a)], 1)
    lawn, path = Polygon(oval(17.3, 9.6)), Polygon(oval(19.7, 12.0))
    S.carpet(lawn.difference(shapely.Point(0, 0).buffer(2.9)), 0.07, 4.0, color=(76, 96, 48), mat=TURF)
    S.carpet(path.difference(lawn), 0.08, 4.0, color=(160, 156, 146), mat=CONCRETE)
    S.carpet(shapely.Point(0, 0).buffer(2.9), 0.1, 4.0, color=(128, 126, 122), mat=CONCRETE)
    fore = Polygon([(-15.6, 11.8), (-11.8, 10.4), (-10.2, 5.0), (-9.0, 8.0), (-4.5, 11.4), (-7.6, 13.6), (-8.6, 18.2), (-17.8, 18.0)]).buffer(0)
    S.carpet(fore.difference(path), 0.06, 4.0, color=(150, 146, 138), mat=CONCRETE)
    # The words of 1968 as two halves back to back, steel towards the church lawn and bronze towards the street
    m = np.array([0.777, 0.629])
    gleam = lambda p: 0.016 + 0.03 * np.exp(-np.clip(p[:, 1] - y, 0, None) / 1.4)
    for s, color in ((1, (198, 200, 203)), (-1, (150, 112, 58))):
        f = S.face(-m * s * 2.15, m * s * 2.15)
        kw = dict(color=color, mat=METAL, light=gleam, prog=WITH_LAMPS)
        for words, y0 in (("I AM", y + 2.42), ("A MAN", y + 0.12)):
            shapes, width = lettering(words, "anton", None, 2.2, 0.01, 4)
            g = shapely.union_all([q.buffer(0) for q in shapes])
            x0, h0, x1, h1 = g.bounds
            g = shapely.affinity.affine_transform(g, [4.3 / (x1 - x0), 0, 0, 2.18 / (h1 - h0), -x0 * 4.3 / (x1 - x0), y0 - h0 * 2.18 / (h1 - h0)])
            f.poly(g, out=0.98, back=0.02, **kw)
        f.block(0, 4.3, y + 2.3, y + 2.42, 0.98, 0.0, "", b=b, **kw)
    d_ring = arc((0, 0), 2.45, 0, 360, 12)
    for p in d_ring[:-1]:
        d.lathe([(0.11, 0.0), (0.11, 0.05), (0.0, 0.05)], center=up(p, y + 0.1), sides=8, color=(255, 246, 230), mat=LAMP, light=6.0)
    # White walls that rise out of the ground like a page turning
    marble = {"color": (196, 195, 190), "mat": PAINT}
    foot = lambda q: S.ground(q)
    wave = lambda t: 0.12 + 2.1 * np.exp(-((t - 0.1) / 0.32) ** 2) + 0.35 * np.exp(-((t - 0.95) / 0.2) ** 2)
    west, north = curve([(-15.2, 10.8), (-13.0, 10.9), (-11.0, 9.2), (-10.6, 5.0), (-12.4, 0.6)]), curve([(-7.6, 17.4), (-7.0, 14.4), (-5.4, 12.8), (-2.4, 12.2), (2.7, 12.9)])
    ribbon(b, west, wave, foot, 0.55, flutes=7, **marble)
    ribbon(b, north, wave, foot, 0.55, flutes=7, **marble)
    for q in (west, north):  # lamps along their feet
        for p in q[1:-1:3]:
            g = float(S.ground([p])[0])
            d.lathe([(0.08, 0.0), (0.08, 0.06), (0.0, 0.06)], center=up(p + (0.9, 0.3), g + 0.06), sides=6, color=(255, 236, 206), mat=LAMP, light=4.0)
    # Square granite posts along the kerb: six seen on the aerial, the others between the beds as in a photograph of 2018
    for p in [(-14.2, v) for v in (22.4, 20.9, 19.4, 17.3, 15.3, 13.3)] + [(-17.2, 8.6 - 2.05 * k) for k in range(8)]:
        g = float(S.ground([p])[0])
        for y0, y1, w in ((-0.2, 0.74, 0.42), (0.74, 0.78, 0.37), (0.78, 1.06, 0.42)):
            d.box(up(p, g + (y0 + y1) / 2), (w, y1 - y0, w), color=(92, 98, 106), mat=CONCRETE, skip=("-y",))
    for bed in ([(-16.2, 0.4), (-12.9, 0.6), (-11.9, 5.0), (-12.8, 8.6), (-15.2, 8.7)], [(-16.4, -4.6), (-14.6, -4.6), (-14.2, -0.4), (-16.2, -0.2)]):
        S.carpet(bed, 0.12, 4.0, color=(70, 56, 46))
        grasses(S, bed)
    # Low wall round the lawn and the black slab at the entrance
    k = np.linspace(2.9, 2 * np.pi + 0.35, 40)
    rim = oval(20.1, 12.4)
    ribbon(b, rim, lambda t: 0.35 + 0.95 * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.8, foot, 0.4, n=34, color=(74, 76, 80), mat=STONE)
    p, t = np.array([-14.3, 14.6]), np.array([0.62, 0.785])
    g = float(S.ground([p])[0])
    for s in (1, -1):
        f = S.face(p + s * t * 0.76 + s * np.array([-t[1], t[0]]) * 0.17, p - s * t * 0.76 + s * np.array([-t[1], t[0]]) * 0.17)
        f.plane(g - 0.4, g + 3.0, color=(22, 22, 24), mat=STONE)
        if s > 0:
            ink = {"color": (236, 236, 232), "mat": PAINT, "light": 0.03, "prog": WITH_LAMPS}
            f.poly(box(0.12, g + 1.12, 1.4, g + 2.88).difference(box(0.17, g + 1.17, 1.35, g + 2.83)), out=0.012, b=d, **ink)
            f.text(0.76, g + 2.28, "I AM", 0.44, 0.012, font="anton", depth=0.0, **ink)
            f.text(0.76, g + 1.72, "A MAN", 0.44, 0.012, font="anton", depth=0.0, **ink)
            f.text(0.76, g + 1.3, "PLAZA", 0.26, 0.012, font="league-gothic", depth=0.0, spacing=0.12, **ink)
        S.face(f.p(f.n, 0.0), f.p(f.n, -0.34)).plane(g - 0.4, g + 3.0, color=(22, 22, 24), mat=STONE)
    lid(b, [p + e * t * 0.76 + h * np.array([-t[1], t[0]]) * 0.17 for e, h in ((1, 1), (-1, 1), (-1, -1), (1, -1))], g + 3.0, color=(22, 22, 24), mat=STONE)
    S.place([(-4, -4), (4, -4), (4, 4), (-4, 4)], 4.8, clear=False)
    return S


# Reflection Park -----------------------------------------------------------------------------------------------------------
def canopy(S, p, q, half=2.4, n=3):
    """Red cloth stretched over bent beams on black posts along one side."""
    b, d = S.b, S.d
    p, q = np.asarray(p, float), np.asarray(q, float)
    t = (q - p) / np.linalg.norm(q - p)
    o = np.array([-t[1], t[0]])
    g = float(np.mean(S.ground([p, q])))
    black = {"color": (28, 28, 30), "mat": PAINT}
    m = 9
    bow = lambda x: 3.0 + 0.95 * (1 - (x / 1.0) ** 2) - 0.35 * x
    xs = np.linspace(-1, 1, m)
    for k in range(n + 1):
        c = p + (q - p) * k / n
        pts = [up(c + o * half * x, g + bow(x)) for x in xs]
        for e0, e1 in zip(pts, pts[1:]):
            b.beam(e0, e1, 0.12, 0.2, **black)
        b.box(up(c - o * half * 0.55, g + 1.55), (0.22, 3.5, 0.22), yaw=-np.arctan2(t[1], t[0]), skip=("-y", "+y"), **black)
        d.box(up(c - o * half * 0.55, g + 0.06), (0.5, 0.12, 0.5), yaw=-np.arctan2(t[1], t[0]), **black)
        d.box(up(c - o * half * 0.4, g + 2.6), (0.18, 0.3, 0.18), color=(255, 220, 176), mat=LAMP, light=2.0)
    for k in range(n):
        for j in range(4):
            s0, s1 = (k + j / 4) / n, (k + (j + 1) / 4) / n
            sag = lambda s: 0.28 * np.sin(np.pi * ((s * n) % 1.0 if abs((s * n) % 1.0) > 1e-9 and abs((s * n) % 1.0 - 1) > 1e-9 else 0.0))
            for x0, x1 in zip(xs, xs[1:]):
                v = [up(p + (q - p) * s + o * half * x, g + bow(x) + 0.12 - sag(s)) for s, x in ((s0, x0), (s1, x0), (s1, x1), (s0, x1))]
                b.flat(v, [(0, 1, 2, 3)], color=(186, 28, 42), mat=MATTE)
                b.flat([(a[0], a[1] - 0.02, a[2]) for a in v], [(3, 2, 1, 0)], color=(196, 36, 50), mat=MATTE, light=0.004, prog=WITH_LAMPS)


def mlk_reflection_park():
    S = Site("mlk_reflection_park")
    b, d = S.b, S.d
    pave = {"color": (170, 166, 158), "mat": CONCRETE}
    cream = {"color": (206, 200, 186), "mat": CONCRETE}
    court = shapely.Point(0, -1).buffer(6.9, 12)
    walk = shapely.LineString(curve([(0.5, 5.0), (-3.6, 12.5), (-3.0, 21.0), (4.0, 27.5), (11.5, 32.5), (14.0, 39.0), (20.5, 43.0)], 1.5)).buffer(3.3)
    walk = shapely.union_all([walk, shapely.LineString([(6, 29), (12, 37)]).buffer(3.6), shapely.LineString([(17, 41), (31, 37.4), (37, 37)]).buffer(1.7)])
    S.carpet(court, 0.07, 4.0, turn=30, **pave)
    S.carpet(walk.difference(court), 0.06, 4.0, turn=30, **pave)
    foot = lambda q: S.ground(q)
    for a0, a1 in ((196, 344), (112, 176), (4, 62)):
        ribbon(b, arc((0, -1), 7.2, a0, a1, 24), lambda t: 0.55, foot, 0.45, n=24, **cream)
    for q in ([(-1.2, 7.6), (-6.4, 11.6), (-7.4, 17.0), (-6.4, 21.6)], [(-6.0, 24.0), (0.0, 29.4), (6.0, 33.6), (8.6, 37.4)], [(4.6, 9.4), (1.8, 13.0), (1.2, 17.0), (4.4, 21.6), (10.6, 26.0), (16.6, 30.6), (18.4, 35.6)], [(9.2, 40.6), (13.0, 44.4), (18.6, 47.4)]):
        ribbon(b, curve(q), lambda t: 0.5, foot, 0.45, n=22, **cream)
    # Name on the wall towards the crossing
    f = S.face((-3.0, -8.75), (3.0, -8.75))
    g = float(S.ground([(0, -9)])[0])
    f.block(0, 6, g + 0.02, g + 0.95, 0.16, -0.3, "b", b=b, **cream)
    f.block(0.2, 5.8, g + 0.2, g + 0.8, 0.2, 0.16, b=b, color=(168, 172, 174), mat=METAL)
    f.text(3.0, g + 0.42, "Dr. Martin Luther King Jr. Reflection Park", 0.19, 0.205, font="inter", weight=600, depth=0.0, color=(24, 24, 26), mat=PAINT)
    for s in (1.0, 3.0, 5.0):
        d.box(f.at(s, g + 0.08, 0.7), (0.3, 0.14, 0.2), yaw=f.yaw, color=(255, 226, 180), mat=LAMP, light=2.5)
    # Our own bronze: a ridge of leaning shafts, highest in the middle
    bronze = {"color": (74, 56, 48), "mat": METAL}
    y = float(S.ground([(0, -1)])[0]) + 0.05
    for (u, v), h, w, turn, lean in (((0.1, -0.9), 5.0, 1.15, 0.3, (0.12, 0.05)), ((-0.9, -1.8), 3.9, 0.95, 0.9, (-0.1, -0.12)), ((0.9, -2.0), 3.2, 0.9, 0.1, (0.2, -0.1)), ((-0.5, 0.4), 3.4, 0.95, 0.6, (-0.12, 0.2)), ((1.1, 0.1), 2.5, 0.85, 1.1, (0.25, 0.15)),
                                     ((-1.5, -0.5), 2.2, 0.8, 0.2, (-0.3, 0.0)), ((-1.2, -3.2), 1.8, 0.75, 0.7, (-0.2, -0.2)), ((0.5, 1.8), 1.6, 0.75, 0.4, (0.1, 0.3)), ((1.7, -3.1), 1.3, 0.7, 0.9, (0.2, -0.2)), ((-0.4, 3.0), 0.9, 0.6, 0.0, (0.0, 0.2))):
        k = turn + np.arange(5) * 2 * np.pi / 5
        lo = [up((u + w * np.cos(e), v + w * np.sin(e)), y - 0.1) for e in k]
        hi = [up((u + lean[0] * h * 0.4 + w * 0.42 * np.cos(e), v + lean[1] * h * 0.4 + w * 0.42 * np.sin(e)), y + h * (0.86 + 0.14 * np.cos(e - turn))) for e in k]
        for i in range(5):
            j = (i + 1) % 5
            b.flat([lo[i], lo[j], hi[j], hi[i]], [(0, 1, 2, 3)], **bronze)
        b.flat(hi, [(0, 1, 2), (0, 2, 3), (0, 3, 4)], **bronze)
    for e in np.arange(0, 2 * np.pi, np.pi / 4):
        d.lathe([(0.12, 0.0), (0.12, 0.06), (0.0, 0.06)], center=up((4.6 * np.cos(e), -1 + 4.6 * np.sin(e)), y + 0.02), sides=8, color=(255, 228, 188), mat=LAMP, light=5.0)
    for p, q, w, n in (((3.6, 17.4), (13.4, 26.6), 2.3, 3), ((4.4, 40.6), (16.4, 46.8), 2.3, 3), ((21.4, 39.6), (29.4, 37.4), 1.7, 2), ((-9.2, 13.2), (-9.8, 24.0), 1.5, 3)):
        canopy(S, p, q, w, n)
    # Text stones: five-sided plates with a red line
    for (u, v), turn, title in (((2.2, 22.6), 0.75, "About This Park"), ((4.6, 25.2), 0.75, "Dr. King in Memphis"), ((7.2, 27.4), 0.75, "Civil Rights"), ((13.4, 35.2), 0.4, "1968"), ((-1.4, 17.6), 1.2, "Memphis"), ((6.0, 33.0), 0.9, "April 4")):
        t = np.array([np.cos(turn), np.sin(turn)])
        g = float(S.ground([(u, v)])[0])
        shape = Polygon([(0.28, 0), (0.82, 0), (1.1, 1.05), (0.55, 1.55), (0.0, 1.05)])
        for s in (1, -1):
            f = S.face(np.array((u, v)) - s * t * 0.55, np.array((u, v)) + s * t * 0.55)
            f.poly(shapely.affinity.translate(shape, 0, g), out=0.11, back=0.0, **cream)
            red = shape.buffer(-0.09)
            f.poly(shapely.affinity.translate(red.difference(shape.buffer(-0.15)), 0, g), out=0.114, b=d, color=(150, 26, 34), mat=PAINT)
            f.poly(shapely.affinity.translate(shape.buffer(-0.15), 0, g), out=0.113, b=d, color=(214, 214, 210), mat=PAINT)
            if s > 0:
                f.text(0.55, g + 1.0, title, 0.062, 0.117, d, font="inter", weight=700, depth=0.0, color=(24, 24, 26), mat=PAINT)
    for (u, v), turn in (((-0.6, 24.4), 0.7), ((9.0, 29.6), 0.7), ((15.6, 37.0), 1.0), ((10.0, 38.4), 0.5)):  # red benches
        g = float(S.ground([(u, v)])[0])
        for o, h, z in ((0.0, 0.45, 0.45), (-0.24, 0.8, 0.06)):
            d.box(up((u - np.sin(turn) * o, v + np.cos(turn) * o), g + h), (1.8, 0.05 if o == 0 else 0.4, z), yaw=-turn, color=(168, 30, 36), mat=PAINT)
        for e in (-0.75, 0.75):
            d.box(up((u + np.cos(turn) * e, v + np.sin(turn) * e), g + 0.24), (0.06, 0.45, 0.4), yaw=-turn, color=(150, 26, 32), mat=PAINT)
    S.place([(-3.5, -5), (3.5, -5), (3.5, 3), (-3.5, 3)], 5.2, clear=False)
    return S
