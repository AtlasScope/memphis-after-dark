"""The blocks at the foot of Beale Street: the two Hyatt houses, the old Ellis machine shop, the Landing flats, the Mobility
Center, the MLGW headquarters and the Candy Factory. All but the last two are newer than the lidar survey of 2017: their
heights come from the lean and the shadows in the aerial of June 2025, the bays were counted in photographs."""
from mesh_format import CORRUGATED, TURF
from southmain.kit import *  # noqa: F403
from southmain.site import landmark

BLACK_ = paint(30, 32, 35)
WHITEB = dict(color=(206, 202, 194), mat=BRICK)
LEDS = (182, 204, 255)  # white by day, a cold blue white at night


def dice(*k):
    """A number from 0 to 1 that is always the same for the same place in the façade."""
    h = 2166136261
    for i in k:
        h = ((h ^ (int(i) + 7919)) * 16777619) & 0xFFFFFFFF
        h ^= h >> 13
    return ((h * 2654435761) & 0xFFFFFFFF) / 2**32


def slots(L, rows, seed, lead=0.0):
    """Windows of the Hyatt: every 3.9 m room has one, left or right, so that no column lines up; some run over two floors."""
    n = max(1, int(round((L - lead) / 3.9)))
    w = (L - lead) / n
    out = []
    for r in range(n):
        side, k = int(dice(seed, r, 0) * 2), 0
        while k < rows:
            tall = 1 + (dice(seed, r, k, 5) < 0.34 and k + 1 < rows)
            s = lead + r * w + (0.35 if side == 0 else w - 1.75)
            out.append((s, k, tall, dice(seed, r, k, 9) < 0.42))
            if dice(seed, r, k, 11) < 0.2:
                out.append((lead + r * w + (w - 1.75 if side == 0 else 0.35), k, 1, False))
            k += tall
            side = 1 - side if dice(seed, r, k, 3) < 0.72 else side
    return out


def slab_face(f, lo, top, rows, seed, first=5.0, storey=3.1, corner=None, led=True, wall=None, bars=True):
    """One face of the white slab. lo: list of (s, height) of its lower edge; corner: 'l' or 'r' for the double windows there."""
    wall = wall or cladding(198, 198, 194)
    pane = dict(use=HOTEL, level=0.015, blinds=0.3)
    L, W, H = f.L, 1.4, 2.3
    lead = 4.2 if corner == "l" else 0.0
    L_ = L - (4.2 if corner == "r" else 0.0)
    win = [(s, first + storey * k, W, storey * (t - 1) + H, t, b) for s, k, t, b in slots(L_, rows, seed, lead)]
    if corner:
        s = 0.55 if corner == "l" else L - 3.65
        win += [(s, first + storey * k, 3.1, storey + H, 2, corner and k != 2) for k in range(0, rows, 2)]
    holes = [(s, s + w, y, y + h) for s, y, w, h, *_ in win]
    skin = poly([(0, top), *[(0, lo[0][1])], *lo, (L, lo[-1][1]), (L, top)]).buffer(0)
    skin = skin.difference(shapely.union_all([box(a, c, b, d) for a, b, c, d in holes]))
    f.sheet(skin, 0.0, 0.0, **wall)
    for a, b, c, d in holes:
        f.hollow(a, b, c, d, 0.16, **BLACK_)
    for s, y, w, h, t, b in win:
        for k in range(t):
            glass(f, s, s + w, y + storey * k, y + storey * k + H, -0.12, 2 if w > 2 else 1, 1, BLACK_["color"], NIGHT, bar=0.09, **pane)
        if t > 1:
            f.blocks([(s, s + w, y + H, y + storey)], -0.06, -0.14, faces="f", **BLACK_)
        f.blocks([(s - 0.05, s, y - 0.05, y + h + 0.05), (s + w, s + w + 0.05, y - 0.05, y + h + 0.05), (s, s + w, y - 0.05, y), (s, s + w, y + h, y + h + 0.05)], 0.05, faces="flrtb", fine=True, **BLACK_)
        if b and bars:
            x = s + w + 0.09
            f.b.beam(f.at(x, y, 0.07), f.at(x, y + h, 0.07), 0.07, 0.07, color=LEDS, mat=LAMP, light=1.5, prog=WITH_POWER)
    # Planks in two greys, over the white: broken bands that never cross a window.
    clear = shapely.union_all([box(a - 0.12, c - 0.12, b + 0.12, d + 0.12) for a, b, c, d in holes])
    strips = [box(x, y, x + 0.5, y + 2.6 + 1.6 * dice(seed, i, j, 2)) for i, x in enumerate(np.arange(0.25, L - 0.6, 0.5)) for j, y in enumerate(np.arange(first - 0.8, top - 3, 4.1)) if dice(seed, i, j) < 0.2]
    grey = shapely.union_all(strips).difference(clear).intersection(box(0, first - 0.6, L, top - 0.2))
    f.sheet(grey, 0.012, 0.012, fine=True, **cladding(182, 183, 181))
    for s, y, w, h, _, b in win:
        if b and bars:  # every strip of light brushes over the wall beside it
            x = s + w + 0.13
            glow = box(x, y, min(x + 0.8, L), y + h).difference(clear)
            along = lambda q: (q[:, 0] - f.a[0]) * f.t[0] - (q[:, 2] + f.a[1]) * f.t[1]
            if not glow.is_empty:
                f.sheet(glow, 0.02, 0.02, fine=True, **lit(wall, lambda q: 0.0016 * np.clip(1 - (along(q) - x) / 0.8, 0, 1), WITH_POWER))
    return win


@landmark("hyatt_centric", "beale")
def hyatt_centric(p):
    """White slab on round columns, 2021. u north-east along Front Street, v towards the river; the Beale front runs off at an angle."""
    top, white = 25.5, cladding(198, 198, 194)
    dark = paint(58, 60, 62)
    along, inward = np.array([-0.280, 0.960]), np.array([-0.960, -0.280])
    C = np.array([55.6, -0.5])
    P = lambda s, w: tuple(C + along * s + inward * w)
    end, inner = P(58.0, 0), P(58.0, 17.0)
    knee = (inner[0] + (inner[1] - 17.5) * 0.2917, 17.5)
    ring = [(5.0, -0.5), tuple(C), end, inner, knee, (5.0, 17.5)]
    front, beale, river, court_b, court_f, south = p.faces(ring)
    folds = [(0, 4.3), (22, 3.95), (front.L, 4.75)], [(0, 4.75), (34, 4.0), (beale.L, 4.3)]
    slab_face(front, folds[0], top, 6, 3, corner="r")
    slab_face(beale, folds[1], top, 6, 8, corner="l")
    slab_face(river, [(0, 3.6), (river.L, 3.6)], top, 6, 21, corner="r")
    # Towards the court white fields stand between dark recesses.
    for f, seed in ((court_b, 31), (court_f, 44)):
        n = 3
        for k in range(n):
            a, b = f.L * k / n, f.L * (k + 1) / n
            g = f.sub(a + 0.0, b - 2.4, 0.0)
            slab_face(g, [(0, 3.6), (g.L, 3.6)], top, 6, seed + k, bars=False)
            f.win(b - 2.4, b, 5.0, 5.0 + 3.1 * 6, 6, 1, dict(w=1.3, h=2.2, recess=0.1, bar=0.08, frame=BLACK_["color"], use=HOTEL, level=0.015), **dark)
            f.wall(b - 2.4, b, 3.6, 5.0, 0.0, **dark)
            f.wall(b - 2.4, b, 23.6, top, 0.0, **dark)
    south.wall(0, south.L, 3.9, top, 0.0, **white)
    for f in (front, beale, river, court_b, court_f, south):
        f.blocks([(0, f.L, top - 0.02, top + 0.1)], 0.02, -0.3, faces="ftb", **paint(120, 122, 122))
    lid(p.b, ring, top - 0.6, color=(206, 208, 208), mat=MATTE)
    # Glass ground floor behind round concrete columns.
    base = [(6.6, 2.2), (30.0, 2.6), P(4.6, 4.8), P(9.0, 3.4), P(54.0, 3.4), P(54.0, 14.5), (32.0, 15.6), (6.6, 15.6)]
    ceiling = dict(color=(206, 200, 188), mat=PAINT)
    hem = [(5.0, 0.5), P(1.28 / 0.96, 1.0), P(58.0, 1.0)]
    underside(p.b, [*hem, *ring[3:]], 4.0, base, ao=0.75, **ceiling)
    for f, fold, a, b in ((front, folds[0], *hem[:2]), (beale, folds[1], *hem[1:])):  # the folded lower edge of the white skin runs back into the level ceiling
        at = lambda s: up(np.array(a) + np.subtract(b, a) * s / f.L, 4.0)
        q = [[f.at(s, h, 0.0), at(s), at(t), f.at(t, g, 0.0)] for (s, h), (t, g) in zip(fold, fold[1:])]
        quads(p.b, q, ao=0.75, light=np.tile(np.array((0.35, 0.5, 0.5, 0.35)) * 0.0011 * luma(ceiling["color"]), len(q)), prog=WARM, **ceiling)
    glow = dict(frame=(96, 98, 100), use=SHOP, level=0.018, blinds=0.04, bar=0.05)
    for f in p.faces(base):
        if f.L > 1:
            f.win(0, f.L, 0.02, 4.7, 1, max(1, int(round(f.L / 1.55))), dict(w=1.5, h=4.6, mull=(0, 0.72), recess=0.0) | glow, color=(96, 98, 100), mat=PAINT)
    for q in [(8.0 + 6.4 * k, 0.6) for k in range(7)] + [P(1.6, 1.4)] + [P(7.0 + 6.6 * k, 1.2) for k in range(8)]:
        p.b.tube([up(q, -1.5), up(q, 4.9)], 0.36, sides=14, caps=False, color=(150, 148, 143), mat=CONCRETE)
    # Pool court towards the river on its brick wall.
    o = p.outline()
    y = 0.15
    walls(p.b, o, -9.5, y, part=None, **brick(126, 72, 56))
    lid(p.b, o, y, color=(142, 134, 122), mat=CONCRETE)
    walls(p.b, [(0.7, 37), (30.9, 45), (30.5, 61.4), (0.4, 59.4)], y, y + 1.05, **brick(126, 72, 56))
    pool = shapely.union_all([shapely.Point(12.5, 41.5).buffer(3.1, 8), box(10.4, 29.5, 15.0, 41.5), shapely.Point(13.0, 30.5).buffer(2.6, 8)]).buffer(-0.8, 4).buffer(0.8, 4)
    kerb = pool.buffer(0.35, 4)
    walls(p.b, np.array(kerb.exterior.coords)[:-1], y - 0.1, y + 0.1, color=(188, 180, 164), mat=STONE)
    lid(p.b, np.array(kerb.exterior.coords)[:-1], y + 0.1, holes=[np.array(pool.exterior.coords)[:-1]], color=(188, 180, 164), mat=STONE)
    lid(p.b, np.array(pool.exterior.coords)[:-1], y + 0.02, color=(70, 186, 196), mat=POOL, light=0.0035, prog=WITH_POWER)
    lid(p.b, [(2.5, 49.5), (19.0, 53.5), (20.0, 60.5), (2.0, 58.8)], y + 0.03, color=(74, 104, 48), mat=TURF)
    c = (16.8, 50.0)
    p.b.lathe([(4.2, 3.0), (4.3, 3.15), (2.2, 3.5), (0.0, 3.55)], center=up(c, y), sides=20, color=(150, 142, 130), mat=METAL)
    for a in np.arange(5) * 2 * np.pi / 5:
        p.b.tube([up((c[0] + 3.4 * np.cos(a), c[1] + 3.4 * np.sin(a)), y), up((c[0] + 3.4 * np.cos(a), c[1] + 3.4 * np.sin(a)), y + 3.1)], 0.07, sides=6, caps=False, **BLACK_)
    house(p.b, rect(20.5, 31.0, 26.5, 45.0), y, 5.2, paint(66, 68, 70), (206, 206, 204), 0.3)
    p.face((20.5, 45.0), (20.5, 31.0)).win(0.5, 13.5, y, 3.6, 1, 7, dict(w=1.7, h=3.3, recess=0.05) | glow, color=(66, 68, 70), mat=PAINT)
    # Lounge on the roof of the Beale wing: lean-to roof with a cedar underside, low over Beale Street, high over the court.
    q0, q1, q2, q3 = P(-1.2, -0.5), P(43.0, -0.5), P(43.0, 15.6), (P(0, 15.6)[0] + 0.0, -1.7)
    lo, hi = 25.9, 30.3
    Q = [np.array(q) for q in (q0, q1, q2, q3)]
    a, b, c_, d = Q
    y0 = [lo, lo, hi, hi]
    for t, look in ((0.9, dict(color=(200, 198, 190), mat=MATTE)), (0.0, dict(color=(132, 82, 46), mat=WOOD, light=0.001, prog=WITH_POWER))):
        v = [up(q, h + t) for q, h in zip(Q, y0)]
        order = [0, 1, 2, 3] if t else [3, 2, 1, 0]
        quads(p.b, [[v[i] for i in order]], [[(0, 0), (43, 0), (43, 16), (0, 16)]], **look)
    for i in range(4):
        j = (i + 1) % 4
        quads(p.b, [[up(Q[j], y0[j]), up(Q[i], y0[i]), up(Q[i], y0[i] + 0.9), up(Q[j], y0[j] + 0.9)]][::1], color=(46, 48, 50), mat=METAL)
        quads(p.b, [[up(Q[i], y0[i]), up(Q[j], y0[j]), up(Q[j], y0[j] + 0.9), up(Q[i], y0[i] + 0.9)]], color=(46, 48, 50), mat=METAL)
    lounge = [P(7.0, 2.2), P(42.0, 2.2), P(42.0, 14.6), P(6.0, 14.6)]
    for i, f in enumerate(p.faces(lounge)):
        h = [26.2, 28.6, 29.9, 28.6][i]
        n = max(1, int(f.L / 2.4))
        if i == 2:
            f.wall(0, f.L, 24.9, h, 0.0, **BLACK_)
            continue
        f.win(0, f.L, 24.9, h, 1, n, dict(w=f.L / n - 0.12, h=h - 25.1, recess=0.03, bar=0.06, mull=(0, 0.7), frame=BLACK_["color"], use=SHOP, level=0.020, blinds=0.0), **BLACK_)
    fin = [P(42.6, 15.3), (P(0, 15.3)[0], -1.5), (P(0, 15.6)[0], -1.5), P(42.6, 15.62)]
    walls(p.b, fin, 24.9, hi + 0.2, **BLACK_)
    f = p.face(P(42.6, 15.62), (d[0], d[1] + 0.4))
    # Broad bands of colour on the stair box towards the river, drawn anew and not after the painting that is there.
    s = np.linspace(0.6, 13.4, 30)
    waves = [(shapely.LineString(np.stack([s, 27.3 + 0.95 * k + 0.55 * np.sin(s * 0.8 + k)], 1)).buffer(0.34, quad_segs=2).intersection(box(0.4, 25.2, 13.6, hi)), paint(*look)) for k, look in enumerate(((38, 92, 140), (196, 74, 48), (222, 168, 62)))]
    painted(f, waves, 0.02)
    pts = [P(44, 0.25), P(57.6, 0.25), P(57.6, 16.7), P(44, 16.7)]
    railing(p.d, [(*q, top + 0.05) for q in pts], 1.1, 1.8, "glass", (150, 154, 156), METAL)
    # Names in white letters.
    white_ = dict(color=(232, 232, 228), mat=PAINT, light=0.55, prog=WITH_POWER, depth=0.12)
    for f, x in ((front, front.L - 5.2), (beale, 5.4), (river, 6.2)):
        f.text("HYATT CENTRIC", x, 23.75, 0.92, 0.12, "josefin-sans", weight=600, wide=9.0, spacing=0.06, curve=2, **white_)
    canopy(p.face((5.0, -0.5), tuple(C)), 26.0, 34.0, 3.7, 1.6, 0.25, BLACK_, lamps=4)
    for k in range(6):
        c = (8.5 + 4.6 * k, -2.6)
        p.b.box(up(c, 0.35), (1.5, 0.9, 0.5), yaw=0.0, color=(150, 148, 143), mat=CONCRETE)
    equipment(p.b, ((8, 1.5), (40, 1.5), (33, 16), (8, 16)), top - 0.6, 5, 0.6)
    p.place(ring, 30.3)
    p.clear(o)


@landmark("caption_hyatt", "beale")
def caption_hyatt(p):
    """Dark brick tower of 2022 behind the white front of the Ellis machine shop of 1878. u towards Front Street, v north-east."""
    coal, trim_ = brick(58, 56, 57), paint(84, 82, 80)
    tower = rect(-0.4, 5.2, 30.4, 29.9)
    top, y0 = 31.0, 4.0
    for f in p.faces(tower):
        n = max(1, int(round(f.L / 3.53)))
        w = f.L / n
        f.win(0, f.L, y0, y0 + 27.0 - 0.6, 9, n, dict(w=1.85, h=1.95, recess=0.16, mull=(0.925, 0.78), bar=0.06, frame=(96, 104, 100), glass=(70, 88, 90), use=HOTEL, level=0.015, blinds=0.35), **coal)
        f.wall(0, f.L, -1.5, y0, 0.0, **coal)
        f.wall(0, f.L, y0 + 26.4, top, 0.0, **coal)
        f.blocks([(max(0, w * k - 0.62), min(f.L, w * k + 0.62), y0, top - 0.5) for k in range(n + 1)], 0.09, faces="flr", **coal)
        f.blocks([(0, f.L, y0 + 2.933 * k - 0.24, y0 + 2.933 * k + 0.24) for k in range(10)], 0.1, faces="ftb", **coal)
        f.blocks([(0, f.L, y0 + 2.933 * k - 0.06, y0 + 2.933 * k + 0.06) for k in range(10)], 0.12, faces="ftb", fine=True, **trim_)
    roof(p.b, tower, top - 0.9, top + 0.1, 0.25, (206, 208, 206), coal, paint(150, 152, 152))
    for q in ((9, 21, 5.6, 3.2, 2.6), (9, 13.5, 5.6, 3.2, 2.6), (19, 17, 3.0, 2.2, 1.6), (20, 24, 2.2, 1.8, 1.4), (4, 26, 3.6, 3.6, 3.2)):
        unit(p, *q[:4], top - 0.9, top - 0.9 + q[4])
    # Low black glass front in the old yard, two storeys, with a roof garden's worth of planting.
    hall_ = rect(9.0, -0.3, 30.3, 32.4)
    for i, f in enumerate(p.faces(hall_)):
        if i == 1:
            shopfront(f, 0.3, f.L - 0.3, 3.4, [("G", 2), ("G", 2), ("D", 1), ("G", 2), ("G", 2), ("D", 1), ("G", 2), ("G", 2)], depth=0.1, transom=1.1, lights=22, frame=BLACK_["color"], use=SHOP, level=0.026, blinds=0.0)
            opened(f, [(0.3, f.L - 0.3, -3, 3.4)], -1.5, 4.2, 0.0, **BLACK_)
        else:
            f.wall(0, f.L, -1.5, 4.2, 0.0, **BLACK_)
    lid(p.b, hall_, 4.2, color=(120, 118, 114), mat=MATTE)
    # The old front: two storeys of white painted brick with nothing but the sky behind the upper openings.
    U, V0, V1, H = 35.2, -0.6, 32.8, 10.3
    f, back = p.face((U, V0), (U, V1)), p.face((U - 0.5, V1), (U - 0.5, V0))
    L = f.L
    S = (1.6, 4.45, 6.85, 9.3, 11.75, 14.3, 17.9, 20.4, 22.8, 25.2, 27.5, 29.9)
    arch = [arch_shape(s, 0.98, 5.2, 7.85, 0.16, 4) for s in S]
    low = [(3.95 + 2.45 * k, 6.1 + 2.45 * k, -2, 3.35) for k in range(10)] + [(1.0, 2.5, -2, 3.0), (29.2, 31.0, -2, 3.35)]
    red = brick(122, 66, 50)
    for g, look, at in ((f, WHITEB, lambda x: x), (back, red, lambda x: shapely.affinity.scale(x, -1, 1, origin=(L / 2, 0)))):
        skin = box(0, -1.6, L, H).difference(shapely.union_all([*arch, *[box(a, c, b, d) for a, b, c, d in low]]))
        g.sheet(at(skin), 0.0, 0.0, **look)
    for a in arch:
        x0, y_, x1, y1 = a.bounds
        f.hollow(x0, x1, y_, y1 - 0.12, 0.5, sides="lrb", **WHITEB)
        f.sheet(box(x0, y1 - 0.3, x1, y1 + 0.02).difference(a), -0.1, -0.4, **WHITEB)
    for a, b, _, d in low:
        f.hollow(a, b, -1.6, d, 0.5, sides="lrt", **WHITEB)
    sills(f, [(s - 0.49, s + 0.49, 5.2, 7.8) for s in S], WHITEB, 0.1)
    f.blocks([(0, L, H, H + 0.12)], 0.06, -0.56, faces="flrtb", **WHITEB)
    f.blocks([(0, L, 9.55, 9.75), (0, L, 4.75, 4.95), (0, L, 3.4, 3.55)], 0.1, faces="flrtb", **WHITEB)
    f.studs(f.row(0.42), 0.2, 9.32, 9.55, 0.08, faces="flrb", **WHITEB)
    piers = [0.35, *[(a + b) / 2 for a, b in zip(S, S[1:])][1::2], L - 0.35]
    f.studs(piers, 0.55, 4.95, 9.32, 0.09, faces="flrb", **WHITEB)
    frames = [box(a + 0.42, 7.95 + 0.25, b - 0.42, 9.1) for a, b in zip(piers, piers[1:])]
    for g in frames:
        f.sheet(g.difference(g.buffer(-0.09, join_style="mitre")), 0.04, fine=True, **WHITEB)
    ink = dict(color=(118, 134, 146), mat=PAINT, depth=0.0, curve=3)
    f.text("WM. C. ELLIS & SONS", L / 2, 3.72, 0.8, 0.015, "alfa-slab-one", wide=15.5, **ink)
    f.text("MACHINISTS", 4.6, 4.15, 0.42, 0.015, "league-gothic", spacing=0.12, wide=4.4, **ink)
    f.text("FOUNDERS", 28.6, 4.25, 0.36, 0.015, "league-gothic", spacing=0.12, wide=3.4, **ink)
    f.text("WELDERS", 28.6, 3.72, 0.36, 0.015, "league-gothic", spacing=0.12, wide=3.1, **ink)
    f.text("245", 32.2, 2.3, 0.2, 0.02, "josefin-sans", weight=700, fine=True, color=(40, 40, 42), mat=PAINT, depth=0.02, curve=2)
    for a, b, *_ in low[:10]:
        f.blocks([(a, b, -1.5, 0.75)], -0.12, -0.2, faces="ft", **BLACK_)
        f.d.beam(f.at(a, 1.0, -0.15), f.at(b, 1.0, -0.15), 0.05, 0.05, **BLACK_)
    for a, b, *_ in low[10:]:
        glass(f, a, b, 0.05, 2.95, -0.3, 2, 3, BLACK_["color"], NIGHT, use=SHOP, level=0.020)
    f.blocks([(0.4, 3.4, 3.1, 4.05)], 0.95, faces="flrtb", color=(226, 224, 216), mat=PAINT, light=0.12, prog=WITH_POWER)
    f.blocks([(0.32, 3.48, 3.02, 3.1), (0.32, 3.48, 4.05, 4.13)], 1.02, faces="flrtb", **BLACK_)
    for k, words in enumerate(("GOOD EVENING", "MEMPHIS")):
        f.text(words, 1.9, 3.68 - 0.36 * k, 0.22, 0.97, "league-gothic", spacing=0.1, fine=True, color=(28, 28, 30), mat=PAINT, depth=0.0, curve=2)
    f.text("Caption", 1.9, 4.35, 0.62, 0.75, "pacifico", wide=2.0, color=(240, 238, 232), mat=PAINT, light=0.8, prog=WITH_POWER, depth=0.06, curve=3)
    for z in (4.0, 12.0, 20.0, 28.0):
        s = np.linspace(0, 1, 9)
        q = [((U - 0.6) + (30.5 - U + 0.6) * t, z + 3.0 * t - V0 * 0) for t in s]
        pips(p.d, [up(c, 6.4 - 0.4 * np.sin(np.pi * t)) for c, t in zip(q, s)], 0.04, (255, 214, 150), 5.0, WITH_POWER, 0.05)
        p.b.beam(up((U - 0.4, z), 9.0), up((30.3, z), 9.0), 0.16, 0.24, **BLACK_)
    lid(p.b, rect(30.3, -0.4, U - 0.5, 32.6), 0.1, color=(132, 128, 122), mat=CONCRETE)
    for q in ((31.2, 9.0), (31.2, 16.0), (31.2, 23.0)):
        p.b.box(up(q, 0.45), (0.9, 0.8, 1.6), skip=("-y",), color=(150, 146, 140), mat=CONCRETE)
        p.b.box(up(q, 1.0), (0.8, 0.5, 1.4), skip=("-y",), color=(60, 92, 40), mat=PLANTING)
    p.place(tower, top, basis="reconstructed")
    p.clear(rect(-2.0, -0.6, 35.2, 32.8))
    ellis_hall(p)
    amelia(p)


def ellis_hall(p):
    """The hall beside it towards the Hyatt: white painted fronts on Front Street, brick behind."""
    u0, v0, u1, v1 = -26.6, 33.0, 35.2, 48.7
    f = p.face((u1, v0), (u1, v1))
    L = f.L
    win = [(1.2 + 2.55 * k, 2.35 + 2.55 * k, 4.4, 6.0) for k in range(4)]
    door_ = [(0.9 + 3.3 * k, 2.6 + 3.3 * k, 0.0, 2.9) for k in range(3)]
    opened(f, win + door_, -1.5, 7.3, 0.25, s0=0, s1=10.9, **WHITEB)
    hung(f, win, -0.22, (40, 42, 44), 2, 2, use=SHOP, level=0.015)
    for a, b, c, d in door_:
        glass(f, a, b, c, d, -0.22, 2, 3, BLACK_["color"], NIGHT, use=SHOP, level=0.017)
    sills(f, win, WHITEB, 0.08)
    f.blocks([(0, 10.9, 6.6, 6.75), (0, 10.9, 7.3, 7.42)], 0.1, -0.1, faces="flrtb", **WHITEB)
    red = brick(118, 66, 52)
    f.wall(10.9, L, -1.5, 7.2, -0.6, **red)
    for g in p.faces((u0, v0, u1, v1)):
        if g.plan(g.L / 2)[0] < u1 - 0.1:
            n = int(g.L / 5.2)
            g.win(0, g.L, 0.6, 6.4, 1, n, dict(w=1.5, h=2.6, lift=0.6, recess=0.2, arch=0.14, mull=(0.5, 0.65), bar=0.05, frame=(60, 62, 62), use=SHOP, level=0.015), **red)
            g.wall(0, g.L, -4.5, 0.6, 0.0, **red)
            g.wall(0, g.L, 6.4, 7.3, 0.0, **red)
    roof(p.b, rect(u0, v0, u1, v1), 7.0, 7.45, 0.3, (208, 208, 204), red, paint(150, 150, 148))
    for q in ((8, 41, 5.5, 2.0, 1.5), (-10, 41, 3.0, 2.0, 1.5), (22, 38, 1.8, 1.5, 1.2)):
        unit(p, *q[:4], 7.0, 7.0 + q[4])
    p.place(rect(u0, v0, u1, v1), 7.6, id="ellis_hall", basis="measured")


def amelia(p):
    """The southern Ellis building, a restaurant today: painted brick, three bays, a low yard strip on both sides."""
    wall = brick(150, 140, 126)
    u0, v0, u1, v1 = 2.4, -18.6, 35.2, -0.9
    f = p.face((u1, -13.4), (u1, -4.9))
    ground(f, [(0.8, 3.2, 3.2, [("g", 1), ("g", 1)], dict(depth=0.3, frame=BLACK_["color"], stall=wall, use=SHOP, level=0.020)), (3.7, 5.2, 3.2, [("D", 1)], dict(depth=0.3, frame=BLACK_["color"], use=SHOP, level=0.020)), (5.7, 8.0, 3.2, [("g", 1), ("g", 1)], dict(depth=0.3, frame=BLACK_["color"], stall=wall, use=SHOP, level=0.020))], 4.4, wall)
    holes = [(1.1, 2.4, 4.9, 6.6), (3.7, 5.0, 4.9, 6.6), (6.3, 7.6, 4.9, 6.6)]
    opened(f, holes, 4.4, 7.9, 0.2, **wall)
    hung(f, holes, use=SHOP, level=0.012)
    sills(f, holes, CREAM_)
    cornice(f, 7.4, 0.4, 0.25, CREAM_)
    for g in p.faces((u0, -13.4, u1, -4.9))[0::2] + [p.faces((u0, -13.4, u1, -4.9))[3]]:
        g.wall(0, g.L, 0, 7.9, 0.0, **wall)
    roof(p.b, rect(u0, -13.4, u1, -4.9), 7.6, 8.1, 0.3, (200, 198, 190), wall, CREAM_)
    for v0_, v1_ in ((-18.7, -13.4), (-4.9, -0.8)):
        for g in p.faces((u0, v0_, u1, v1_)):
            g.wall(0, g.L, -1.5, 5.3, 0.0, **wall)
        g = p.face((u1, v0_), (u1, v1_))
        shopfront(g, 0.7, g.L - 0.7, 3.0, [("g", 1), ("g", 1)], depth=0.02, frame=BLACK_["color"], stall=wall, use=SHOP, level=0.017, out=0.03)
        roof(p.b, rect(u0, v0_, u1, v1_), 4.9, 5.4, 0.3, (198, 196, 188), wall, CREAM_)
    p.place(rect(u0, v0, u1, v1), 8.0, id="amelia", basis="measured")


CREAM_ = stone(188, 180, 160)


def mass(p, ring, y0, floors, storey, seed, top, bays=3.6, base=None):
    """Flats in three materials that change every bay or two: tan brick, white brick, charcoal metal with narrow windows;
    recessed balconies in pairs between them."""
    tan, pale, coal = brick(156, 128, 104), brick(190, 182, 168), dict(color=(78, 84, 92), mat=CORRUGATED)
    slab, rail, grey = paint(186, 184, 178), paint(40, 42, 45), paint(150, 152, 152)
    frame = BLACK_["color"]
    for i, f in enumerate(p.faces(ring)):
        L = f.L
        if L < 1.2:
            f.wall(0, L, -3.0, top, 0.0, **coal)
            continue
        n = max(1, int(round(L / bays)))
        w = L / n
        k = 0
        while k < n:
            kind = "coal" if L < 5 else ("tan", "porch", "pale", "coal", "porch")[int((dice(seed, i) * 5 + k * 0.62) % 5)]
            m = min(n - k, 2 if kind in ("porch", "tan", "pale") else 1)
            a, b = k * w, (k + m) * w
            h1 = y0 + floors * storey
            if kind == "porch":
                deep = 1.7
                f.hollow(a, b, y0, h1, deep, sides="lr", **coal)
                f.win(a, b, y0, h1, floors, m, dict(w=min(2.5, w - 0.6), h=2.3, lift=-0.1, recess=0.05, mull=(0.85, 0), bar=0.07, frame=frame, use=FLATS, blinds=0.35), out=-deep, **coal)
                for j in range(floors):
                    y = y0 + j * storey
                    f.blocks([(a, b, y - 0.28, y)], 0.25, -deep, faces="ftb", **slab)
                    railing(p.d, [(*f.plan(s, 0.12), y) for s in (a + 0.05, b - 0.05)], 1.05, 1.8, "cables", rail["color"], METAL)
                f.blocks([(a, b, h1 - 0.1, top)], 0.0, -deep, faces="fb", **coal)
                f.blocks([(x - 0.1, x + 0.1, y0, h1) for x in ([(a + b) / 2] if m == 2 else [])], 0.22, 0.0, faces="flr", **grey)
                f.wall(a, b, h1 - 0.1, top, 0.0, **coal)
            else:
                look = dict(tan=tan, pale=pale, coal=coal)[kind]
                g = dict(w=0.75, h=2.0, recess=0.08, bar=0.06, frame=frame, use=FLATS, blinds=0.4) if kind == "coal" else dict(w=1.75, h=1.65, recess=0.18, mull=(0.875, 0.82), bar=0.07, frame=frame, use=FLATS, blinds=0.4)
                f.win(a, b, y0, h1, floors, m, g, **look)
                f.wall(a, b, h1, top, 0.0, **look)
                if kind != "coal":
                    f.blocks([(a + (j + 0.5) * w - 0.95, a + (j + 0.5) * w + 0.95, y0 + q * storey + 0.62, y0 + q * storey + 0.72) for j in range(m) for q in range(floors)], 0.06, faces="ftb", fine=True, **tone(look, 0.85))
            if base:
                base(f, a, b, y0, kind, dict(tan=tan, pale=pale, coal=coal, porch=pale)[kind])
            else:
                f.wall(a, b, -6.0, y0, 0.0, **pale)
            k += m
        f.blocks([(0, L, top - 0.25, top)], 0.35, 0.0, faces="flrtb", **slab)


def lower_floor(f, a, b, y0, storey, look):
    """One more floor below, where the ground falls towards the river."""
    n = max(1, int(round((b - a) / 3.6)))
    f.win(a, b, y0 - storey, y0, 1, n, dict(w=1.75, h=1.65, recess=0.18, mull=(0.875, 0.82), bar=0.07, frame=BLACK_["color"], use=FLATS, blinds=0.4), **look)
    f.wall(a, b, -7.0, y0 - storey, 0.0, **look)


def shops_below(f, a, b, y0, kind, look):
    """Tall black shop windows between brick piers on Front Street."""
    opened(f, [(a + 0.5, b - 0.5, -3, y0 - 0.7)], -2.0, y0, 0.3, s0=a, s1=b, **look)
    n = max(2, int((b - a - 1) / 1.6))
    y = f.lowest(a, b)
    f.win(a + 0.5, b - 0.5, y, y0 - 0.7, 1, n, dict(w=(b - a - 1) / n - 0.06, h=y0 - 0.8 - y, mull=(0, 0.72), recess=0.0, bar=0.07, frame=BLACK_["color"], use=SHOP, level=0.012, blinds=0.15), out=-0.28, **BLACK_)


def corner_balconies(p, c, a, b, floors, storey, y0, wide=5.2, deep=2.4):
    """White slabs round a corner on V struts of orange timber. a, b: directions along the two sides, away from the corner."""
    slab, wood_ = paint(196, 194, 188), dict(color=(164, 92, 40), mat=WOOD)
    c, a, b = np.array(c, float), np.array(a, float), np.array(b, float)
    outer = c - a * deep - b * deep
    pts = [c + a * wide - b * deep, outer, c - a * deep + b * wide]
    ring = ccw([c, c + a * wide, pts[0], outer, pts[2], c + b * wide])
    for k in range(floors + 1):
        y = y0 + k * storey
        t = 0.32 if k < floors else 0.4
        walls(p.b, ring, y - t, y, **slab)
        lid(p.b, ring, y, **slab)
        flatten(p.b, poly(ring), lambda q, y=y, t=t: np.stack([q[:, 0], np.full(len(q), y - t), -q[:, 1]], 1), -UP, True, ao=0.7, **slab)
        if k == floors:
            continue
        railing(p.d, [(*q, y) for q in pts], 1.05, 1.7, "cables", (40, 42, 45), METAL)
        foot = up(outer + (a + b) * 0.35, y + 0.02)
        for d in (a, b):
            p.b.beam(foot, up(outer + (a + b) * 0.35 + d * 1.5, y + storey - t), 0.24, 0.24, **wood_)


@landmark("landing_residences", "beale")
def landing_residences(p):
    """Flats of 2021 round a parking deck, above the freight railway. u towards Front Street, v north-east along Wagner Place."""
    y0, storey, top = 5.5, 3.1, 22.0
    ring = p.outline()
    north = [(28.6, 49.5), (40.5, 49.5), (40.7, 98.4), (3.0, 98.6), (2.9, 78.3), (19.2, 78.2), (19.1, 59.8), (1.8, 59.8), (1.7, 36.2), (15.7, 36.3), (15.6, 22.6), (0.3, 22.6), (0.2, -0.8), (113.4, -1.6), (113.4, 0.8), (121.6, 0.8), (121.6, 26.6), (107.4, 26.6), (107.4, 37.6), (121.4, 37.8), (121.4, 53.2), (101.8, 53.4), (101.9, 44.4), (92.4, 44.5), (92.3, 16.9), (86.3, 16.9), (86.3, 10.3), (28.7, 10.6)]
    mass(p, north, y0, 5, storey, 7, top - 0.9, base=lambda f, a, b, y, kind, look: shops_below(f, a, b, y, kind, look) if f.plan(1)[0] > 107 or f.t[0] > 0.9 and f.plan(1)[0] > 60 else lower_floor(f, a, b, y, storey, look))
    lid(p.b, north, top - 0.95, color=(210, 210, 206), mat=MATTE)
    # Parking deck and pool court in the middle, two silver barrel roofs at its ends.
    deck = [(28.9, 10.6), (86.3, 10.3), (86.3, 16.9), (92.3, 16.9), (92.4, 49.6), (28.6, 49.5)]
    lid(p.b, deck, 18.4, color=(150, 142, 128), mat=CONCRETE)
    for f in p.faces(deck):
        if f.t[0] < -0.9:
            f.win(0, f.L, -1.0, 18.4, 6, int(f.L / 7.5), dict(w=6.8, h=1.7, lift=0.4, recess=0.9, deck=True, use=PARKING), color=(150, 148, 142), mat=CONCRETE)
            f.blocks([(0, f.L, 18.4, 19.5)], 0.05, -0.2, faces="flrtb", color=(150, 148, 142), mat=CONCRETE)
    pool = rect(34.6, 21.5, 43.2, 31.0)
    lid(p.b, grow(rect(33.0, 16.0, 46.5, 36.0), 0.0), 18.6, holes=[pool], color=(196, 192, 184), mat=STONE)
    lid(p.b, pool, 18.5, color=(70, 186, 196), mat=POOL, light=0.0035, prog=WITH_POWER)
    house(p.b, rect(48.0, 14.5, 53.5, 37.0), 18.4, 22.2, brick(190, 182, 168), (208, 208, 204), 0.2)
    lamp = [(60 + 9 * k, 31.0) for k in range(3)]
    for q in lamp:
        p.b.beam(up(q, 18.4), up(q, 23.0), 0.12, 0.12, **BLACK_)
        p.d.box(up((q[0], q[1] + 0.5), 23.0), (0.3, 0.1, 0.9), color=(255, 250, 240), mat=LAMP, light=6.0, prog=WITH_LAMPS)
        p.lamp("led", 250, up((q[0], q[1] + 0.5), 22.9))
    for (u0, u1, v0, v1) in ((36.5, 57.0, 37.2, 54.6), (38.0, 46.5, 90.8, 99.2)):
        n = 12
        t = np.linspace(0, np.pi, n + 1)
        c, r = (v0 + v1) / 2, (v1 - v0) / 2
        v, h = c - r * np.cos(t), 18.8 + 4.6 * np.sin(t) * (r / 8.7) ** 0.5
        steel = dict(color=(158, 162, 166), mat=METAL)
        quads(p.b, [[up((u1, v[k]), h[k]), up((u1, v[k + 1]), h[k + 1]), up((u0, v[k + 1]), h[k + 1]), up((u0, v[k]), h[k])] for k in range(n)], **steel)
        shape = poly([(v0, 17.0), *zip(v, h), (v1, 17.0)])
        p.face((u1, 0), (u1, 100)).sheet(shape, 0.0, **paint(150, 154, 156))
        p.face((u0, 100), (u0, 0)).sheet(shapely.affinity.scale(shape, -1, 1, origin=(50, 0)), 0.0, **paint(150, 154, 156))
        for g in p.faces((u0, v0, u1, v1)):
            if v0 > 60 or g.plan(1)[1] > v1 - 0.1 or g.plan(1)[0] > u1 - 0.1:
                g.wall(0, g.L, 0.0 if v0 > 60 else 12.0, 18.9, 0.0, **paint(150, 154, 156))
    corner_balconies(p, (121.6, 53.2), (-1, 0), (0, -1), 5, storey, y0 + storey)
    corner_balconies(p, (0.3, -0.8), (1, 0), (0, 1), 5, storey, y0 + storey)
    corner_balconies(p, (3.0, 98.5), (1, 0), (0, -1), 5, storey, y0 + storey)
    corner_balconies(p, (121.6, 0.8), (-1, 0), (0, 1), 5, storey, y0 + storey)
    # Curved steel roof on brick piers beside the railway.
    n = 8
    t = np.linspace(0, np.pi, n + 1)
    v, h = 104.0 - 3.6 * np.cos(t), 3.6 + 1.7 * np.sin(t)
    for s in (1, -1):
        quads(p.b, [[up((16.0, v[k]), h[k]), up((16.0, v[k + 1]), h[k + 1]), up((4.0, v[k + 1]), h[k + 1]), up((4.0, v[k]), h[k])][::s] for k in range(n)], **BLACK_)
    for u in (4.6, 8.2, 11.8, 15.4):
        for w in (100.8, 107.2):
            p.b.box(up((u, w), 1.0), (0.7, 5.2, 0.7), skip=("-y",), **brick(150, 122, 100))
    rng = np.random.default_rng(5)
    for u, w in [(u, 5.0) for u in np.arange(6, 116, 4.2)] + [(34.5, w) for w in np.arange(16, 94, 4.2)] + [(u, w) for u in (8, 12) for w in (5, 9, 13, 17, 41, 45, 49, 53, 83, 87, 91)] + [(u, w) for u in (98, 103) for w in (15, 20, 25, 30, 35, 40)]:
        q = up((u, w + rng.uniform(-0.5, 0.5)), top - 0.55)
        p.d.box(q, (0.9, 0.8, 0.9), skip=("-y",), color=(108, 106, 102), mat=METAL)
        p.d.box(q + np.array([1.3, 0, 0]), (0.9, 0.8, 0.9), skip=("-y",), color=(108, 106, 102), mat=METAL)
    p.place(ring, top)
    p.place([(28.7, -1.6), (121.6, -1.6), (121.6, 53.4), (28.7, 49.5)], top, id="landing_south")


@landmark("mobility_center", "beale")
def mobility_center(p):
    """Parking deck of 2023 behind perforated fins. u along Beale Street from Front (0) to Main (98.5), v towards Peabody Place."""
    U, V, top = 98.5, 56.4, 20.6
    rust = dict(color=(106, 78, 71), mat=CORRUGATED)
    silver = dict(color=(168, 172, 174), mat=CORRUGATED)
    grey = dict(color=(84, 88, 94), mat=CORRUGATED)
    conc = dict(color=(150, 151, 148), mat=CONCRETE)
    floors, storey, h0 = 5, 3.1, 4.2
    beale, main, peabody, front = p.faces((0, 0, U, V))

    def veil(f, shape, look, k=1.0):
        """The perforated sheet. Lamps under every deck shine through its holes, brightest just below each slab, so it is cut into level bands."""
        k *= min(1.0, 0.25 + 2.0 * float(luma(look["color"])))
        s0, _, s1, _ = shape.bounds
        for i in range(-1, floors + 1):
            y = h0 + storey * i
            for a, c, lo, hi in ((0.0, 0.55, 0.0001, 0.0002), (0.55, 1.0, 0.0002, 0.0011)):
                a, c = y + storey * a, y + storey * c
                part = shape.intersection(box(s0, a, s1, c))
                if not part.is_empty:
                    f.sheet(part, 0.0, 0.0, light=lambda x: k * np.interp(x[:, 1], (a, c), (lo, hi)) * (0.15 if i == floors else 1.0), prog=WARM, **look)

    deck = dict(recess=1.4, deck=True, use=PARKING, bar=0.002)
    for f in (beale, main, peabody, front):
        n = int(round(f.L / 8.2))
        f.win(0, f.L, h0 - 0.4, h0 - 0.4 + storey * floors, floors, n, dict(w=f.L / n - 0.5, h=1.75, lift=0.55) | deck, out=-0.7, **conc)
        f.wall(0, f.L, h0 - 0.4 + storey * floors, top, -0.7, **conc)
        f.blocks([(0, f.L, top - 0.05, top + 0.08)], -0.4, -0.9, faces="ftb", **conc)
    lid(p.b, rect(0.7, 0.7, U - 0.7, V - 0.7), h0 + storey * floors, color=(132, 130, 124), mat=CONCRETE)

    def fins(f, s0, s1, y0, y1, look, step=0.42, out=0.22, slits=None, k=1.0):
        """Folded sheet: a ribbed panel from afar, single blades from near."""
        L = s1 - s0
        n = max(1, int(round(L / step)))
        veil(f, box(s0, y0, s1, y1).difference(slits) if slits is not None else box(s0, y0, s1, y1), look, k)
        f.blocks([(s0 + L * (i + 0.5) / n - 0.035, s0 + L * (i + 0.5) / n + 0.035, y0 - 0.1, y1 + 0.1) for i in range(n)], out, 0.0, faces="flr", fine=True, **(look | dict(mat=PAINT)))

    def dashes(s0, s1, seed):
        """Openings in the screen, staggered from floor to floor."""
        q = [box(s, h0 + storey * k + 0.7, s + 0.55, h0 + storey * k + 2.3) for k in range(floors) for i, s in enumerate(np.arange(s0 + 0.7 + (k % 2) * 0.85, s1 - 1, 1.7)) if dice(seed, i, k) < 0.82]
        return shapely.union_all(q)

    # Main Street and Peabody Place: rust-brown throughout, a slanted cut over the car entrance.
    fins(main, 0.0, main.L, h0 - 0.2, top + 0.2, rust, slits=dashes(0, main.L, 4))
    q = dashes(18.0, 97.0, 6)
    cut = poly([(36.0, h0 - 0.5), (52.0, h0 - 0.5), (46.0, top + 1), (41.5, top + 1)])
    s = box(0, h0 - 0.2, peabody.L - 9.0, top + 0.2).difference(cut).difference(q)
    veil(peabody, s, rust)
    blades = [x for x in np.arange(0.3, peabody.L - 9.2, 0.42)]
    rows = []
    for x in blades:
        g = box(x - 0.035, h0 - 0.3, x + 0.035, top + 0.3).difference(cut)
        rows += [(a, b, c, d) for a, c, b, d in [k.bounds for k in getattr(g, "geoms", [g]) if not k.is_empty]]
    peabody.blocks(rows, 0.22, 0.0, faces="flr", fine=True, **(rust | dict(mat=PAINT)))
    # Front Street: rust, then silver towards Beale. Beale: silver, then strips two metres wide with the open decks between.
    fins(front, 9.0, 38.0, h0 - 0.2, top + 0.2, rust, slits=dashes(9, 38, 9))
    fins(front, 38.0, front.L, h0 - 0.2, top + 0.2, silver, k=1.3)
    fins(beale, 0.0, 9.0, h0 - 0.2, top + 0.2, silver, k=1.3)
    run_ = [(9.8 + 4.0 * k, 11.9 + 4.0 * k) for k in range(15)]
    climb = lambda x: h0 + (top - h0 - 1.5) * np.clip((78.0 - x) / 66.0, 0, 1)
    for a, b in run_:
        y = climb((a + b) / 2)
        fins(beale, a, b, y + 1.0, top + 0.2, rust)
        fins(beale, a, b, 3.3, y - 1.0, grey, k=0.5)
    fins(beale, 78.6, U, h0 + 0.2, top + 0.2, rust, slits=dashes(79, U - 0.5, 12))
    # Bare concrete stair towers with black windows.
    tower(p, (0, V - 9.0, 9.0, V), 24.4, conc, (3, 2), (1.0, 2.2, 2.0))
    beale.blocks([(70.2, 78.4, -1.5, 23.6)], 0.35, -3.5, faces="flrt", **conc)
    holes = [(71.4, 77.2, h0 + 0.9 + storey * k, h0 + 2.3 + storey * k) for k in range(6)]
    for a, b, c, d in holes:
        glass(beale, a, b, c, d, 0.37, 5, 1, BLACK_["color"], NIGHT, bar=0.06, use=OFFICE, level=0.013, blinds=0.0)
    zigzag(p, beale, conc)
    ground_floor(p, beale, main, peabody, front, conc)
    for k in range(5):
        for v in (15.0, 41.0):
            q = (12.0 + 18.5 * k, v)
            p.b.beam(up(q, h0 + storey * floors), up(q, h0 + storey * floors + 7.2), 0.14, 0.14, **paint(196, 198, 198))
            p.b.box(up(q, h0 + storey * floors + 7.2), (1.5, 0.14, 0.36), color=(255, 252, 244), mat=LAMP, light=5.0, prog=WITH_LAMPS)
            p.lamp("led", 900, up(q, h0 + storey * floors + 7.1))
    for f, s0, s1 in ((front, 10.0, front.L - 2.0), (peabody, 3.0, peabody.L - 12.0), (main, 3.0, main.L - 3.0), (beale, 80.0, 96.0)):
        for k in range(floors):  # the lamps themselves, seen through the holes
            for s in np.arange(s0 + 9.0 * (k % 2), s1, 18.0):
                p.lamp("led", 70, f.at(s, h0 + storey * (k + 1) - 0.5, 0.3))
    p.place((0, 0, U, V), top)


def tower(p, at, top, conc, sides, win):
    """Stair tower: bare concrete, big black windows one over the other on its street sides."""
    _, w, h = win
    for i, f in enumerate(p.faces(at)):
        if i in (2, 3):
            m = f.L / 2
            ys = [5.0 + 3.15 * k for k in range(6)]
            holes = [(m - w / 2, m + w / 2, y, y + h) for y in ys]
            opened(f, holes + [(1.0, f.L - 1.0, -2, 3.0)], -1.5, top, 0.25, out=0.3, **conc)
            for a, b, c, d in holes:
                glass(f, a, b, c, d, 0.1, 2, 2, BLACK_["color"], NIGHT, bar=0.07, use=OFFICE, level=0.017, blinds=0.0)
            glass(f, 1.0, f.L - 1.0, 0.0, 3.0, 0.1, 4, 1, BLACK_["color"], NIGHT, bar=0.07, use=SHOP, level=0.017, blinds=0.0)
        else:
            f.wall(0, f.L, -1.5, top, 0.0, **conc)
        f.wall(0, f.L, top - 0.3, top, 0.31, **conc)
    q = grow(rect(*at), 0.3)
    roof(p.b, q, top - 0.8, top, 0.3, (150, 148, 142), conc)


def zigzag(p, f, conc):
    """Outside stair up the whole Beale front, a line of light under its edge."""
    steel, soffit = paint(150, 154, 157), paint(120, 124, 128)
    x, y = 82.0, 0.2
    nodes = [(x, y)]
    h = [4.2 + 3.1 * k for k in range(5)] + [18.9]
    for k in range(6):
        rise = h[k] - y
        x -= rise / 0.62
        y = h[k]
        nodes.append((x, y))
        x -= 6.4 if k < 5 else 4.0
        nodes.append((x, y))
    lo, hi = 0.6, 2.9
    for (a, ya), (b, yb) in zip(nodes, nodes[1:]):
        for o in (lo, hi):
            p.b.beam(f.at(a, ya - 0.22, o), f.at(b, yb - 0.22, o), 0.1, 0.5, **steel)
        quads(p.b, [[f.at(b, yb, lo), f.at(a, ya, lo), f.at(a, ya, hi), f.at(b, yb, hi)]], **paint(120, 122, 122))
        quads(p.b, [[f.at(a, ya - 0.3, lo), f.at(b, yb - 0.3, lo), f.at(b, yb - 0.3, hi), f.at(a, ya - 0.3, hi)]], **soffit)
        # Perforated guard and the oversailing metal roof that follows the flights.
        quads(p.d, [[f.at(b, yb + 0.05, hi + 0.05), f.at(a, ya + 0.05, hi + 0.05), f.at(a, ya + 1.1, hi + 0.05), f.at(b, yb + 1.1, hi + 0.05)]], [[(0, 0), (abs(a - b), 0), (abs(a - b), 1), (0, 1)]], color=(150, 154, 157), mat=LATTICE)
        p.d.beam(f.at(a, ya + 1.12, hi + 0.05), f.at(b, yb + 1.12, hi + 0.05), 0.06, 0.06, **steel)
        if ya > 3 or yb > 3:
            for o in (lo - 0.2, hi + 0.35):
                p.b.beam(f.at(a, max(ya, 1.6) + 2.95, o), f.at(b, yb + 2.95, o), 0.1, 0.36, **steel)
            quads(p.b, [[f.at(b, yb + 3.1, lo - 0.2), f.at(a, max(ya, 1.6) + 3.1, lo - 0.2), f.at(a, max(ya, 1.6) + 3.1, hi + 0.35), f.at(b, yb + 3.1, hi + 0.35)]], **steel)
            quads(p.b, [[f.at(a, max(ya, 1.6) + 2.9, lo - 0.2), f.at(b, yb + 2.9, lo - 0.2), f.at(b, yb + 2.9, hi + 0.35), f.at(a, max(ya, 1.6) + 2.9, hi + 0.35)]], light=0.0011, prog=WARM, **soffit)
        p.b.beam(f.at(a, ya - 0.5, hi + 0.06), f.at(b, yb - 0.5, hi + 0.06), 0.05, 0.05, color=(255, 224, 164), mat=LAMP, light=2.2, prog=WITH_LAMPS)
        if abs(yb - ya) < 0.01:
            for s in (a - 0.3, b + 0.3):
                p.b.beam(f.at(s, ya - 0.3, lo + 0.3), f.at(s, ya - 0.3, -0.7), 0.3, 0.4, **conc)
                p.b.beam(f.at(s, ya, hi - 0.1), f.at(s, ya + 3.0, hi - 0.1), 0.1, 0.1, **steel)
    for (a, ya), (b, yb) in zip(nodes[::2], nodes[1::2]):
        n = int(round((yb - ya) / 0.17))
        t = (np.arange(n) + 0.5) / n
        f.blocks([(a + (b - a) * k - 0.14, a + (b - a) * k + 0.14, ya + (yb - ya) * k - 0.04, ya + (yb - ya) * k + 0.05) for k in t], hi - 0.05, lo + 0.05, faces="ft", fine=True, **paint(132, 134, 134))


def ground_floor(p, beale, main, peabody, front, conc):
    """Glazed shops under a concrete slab at both Beale corners, tall pale fins between them, car entrance on Peabody Place."""
    shop = dict(frame=BLACK_["color"], use=SHOP, level=0.026, blinds=0.02, bar=0.07)
    for f in (beale, main, peabody, front):
        f.blocks([(0, f.L, 3.75, 4.35)], 0.9 if f in (beale, main) else 0.35, -0.7, faces="flrtb", **conc)
    y = min(beale.lowest(82, 98), main.lowest(0, 30)) - 0.1
    beale.win(80.0, 98.5, y, 3.75, 1, 7, dict(w=2.5, h=3.6 - y, mull=(1.25, 0.72), recess=0.0) | shop, out=-0.5, **BLACK_)
    main.win(0.0, 34.0, y, 3.75, 1, 13, dict(w=2.5, h=3.6 - y, mull=(1.25, 0.72), recess=0.0) | shop, out=-0.5, **BLACK_)
    main.win(34.0, main.L, y, 3.75, 1, 3, dict(w=6.0, h=2.3, recess=1.0, deck=True, use=PARKING), out=-0.5, **conc)
    beale.wall(9.0, 80.0, -2.5, 3.75, -0.7, **conc)
    beale.studs(np.arange(9.6, 68.0, 0.78), 0.2, -1.5, 3.4, 0.25, -0.5, faces="flr", color=(176, 178, 176), mat=PAINT)
    beale.win(0.0, 9.0, beale.lowest(0, 9) - 0.1, 3.75, 1, 3, dict(w=2.8, h=4.6, mull=(1.4, 0.72), recess=0.0) | shop, out=-0.5, **BLACK_)
    front.win(30.0, front.L, front.lowest(30, front.L) - 0.1, 3.75, 1, 8, dict(w=3.0, h=4.6, mull=(1.5, 0.72), recess=0.0) | shop, out=-0.5, **BLACK_)
    front.wall(9.0, 30.0, -4.0, 3.75, -0.7, **conc)
    peabody.wall(0.0, 34.0, -4.0, 3.75, -0.7, **conc)
    peabody.wall(54.0, peabody.L, -4.0, 3.75, -0.7, **conc)
    peabody.hollow(34.0, 54.0, -3.0, 3.75, 9.0, sides="lrt", light=0.0009, prog=WARM, **conc)
    peabody.wall(34.0, 54.0, -3.0, 3.75, -9.0, light=0.0009, prog=WARM, **conc)
    for f in (beale, main, front):
        for s in np.arange(1.0, f.L, 8.2):
            f.blocks([(s - 0.35, s + 0.35, -2.5, 3.75)], 0.35, -0.4, faces="flr", **conc)
    peabody.blocks([(36.0, 52.0, 2.95, 3.65)], 0.6, 0.35, faces="flrtb", **BLACK_)
    peabody.text("PUBLIC PARKING ENTRANCE", 44.0, 3.1, 0.42, 0.62, "barlow-condensed", weight=600, color=(240, 240, 236), mat=PAINT, light=0.4, prog=WITH_POWER, fine=True, depth=0.03, curve=2)
    peabody.text("MOBILITY CENTER", 44.0, 4.6, 0.95, 0.24, "barlow-condensed", weight=600, color=(226, 226, 222), mat=PAINT, light=0.3, prog=WITH_POWER, depth=0.0, curve=2)
    for s, words in ((39.0, "EXIT"), (49.0, "ENTER")):
        peabody.text(words, s, 2.45, 0.34, -0.3, "barlow-condensed", weight=600, fine=True, color=(255, 90, 60) if words == "EXIT" else (120, 255, 150), mat=LAMP, light=1.4, prog=WITH_POWER, depth=0.02, curve=2)
    beale.text("60 BEALE ST.", 74.3, 1.3, 0.42, 0.38, "barlow-condensed", weight=600, color=(56, 58, 60), mat=METAL, fine=True, depth=0.05, curve=2)


@landmark("mlgw", "beale")
def mlgw(p):
    """Headquarters of the city's light, gas and water company: five floors behind close-set fins. v runs towards Beale Street."""
    U, V, y0, top = 50.4, 68.8, 3.9, 23.4
    pale, glassy = paint(146, 146, 148), dict(w=1.25, h=3.86, recess=0.12, mull=(0, 0.88), bar=0.05, frame=(70, 74, 80), glass=(46, 54, 62), use=OFFICE, cool=0.7, level=0.018, blinds=0.25)
    ring = rect(0, 0, U, V)
    for f in p.faces(ring):
        n = int(round(f.L / 1.6))
        f.win(0, f.L, y0 + 0.5, top - 0.6, 5, n, glassy, **paint(84, 86, 92))
        f.blocks([(0, f.L, y0, y0 + 0.5), (0, f.L, top - 0.6, top)], 0.32, 0.0, faces="flrtb", **pale)
        f.blocks([(f.L * k / n - 0.13, f.L * k / n + 0.13, y0 + 0.5, top - 0.6) for k in range(n + 1)], 0.42, 0.0, faces="flr", **pale)
        f.blocks([(max(0, f.L * k / 8 - 0.45), min(f.L, f.L * k / 8 + 0.45), -1.5, y0) for k in range(9)], 0.0, -0.9, faces="flr", **pale)
    inner = rect(3.6, 3.6, U - 3.6, V - 3.6)
    for f in p.faces(inner):
        n = int(round(f.L / 2.4))
        f.win(0, f.L, -0.2, y0, 1, n, dict(w=f.L / n - 0.08, h=3.9, mull=(0, 0.68), recess=0.0, bar=0.06, frame=(84, 86, 90), use=OFFICE, level=0.012, blinds=0.1), **paint(84, 86, 90))
    underside(p.b, ring, y0, inner, e=0.0009, color=(176, 172, 162), mat=PAINT, ao=0.7)
    roof(p.b, grow(ring, 0.3), top - 0.5, top + 0.1, 0.4, (160, 164, 166), pale, pale)
    c = (25.2, 34.4)
    house(p.b, rect(c[0] - 8, c[1] - 17, c[0] + 8, c[1] - 1), top - 0.5, 26.0, paint(130, 132, 134), (150, 152, 152), 0.3)
    house(p.b, rect(22.4, 40.0, 26.6, 55.6), top - 0.5, top + 0.5, paint(150, 150, 140), (176, 176, 158), 0.05)  # long low skylight
    for v in np.arange(18.6, 33.0, 1.62):
        unit(p, 15.3, v, 2.7, 1.2, top - 0.5, top + 0.9, paint(186, 186, 182))
    for v in np.arange(22.6, 31.0, 1.62):
        unit(p, 35.0, v, 2.4, 1.2, top - 0.5, top + 0.9, paint(186, 186, 182))
    for u, v in ((20.2, 31.0), (20.0, 27.0), (30.8, 26.0), (30.6, 19.6)):
        cone(p.b, (u, v), [(0.95, 26.0), (0.95, 26.7), (0.7, 26.75), (0.0, 26.6)], 12, **paint(196, 196, 190))
    for u in (20.4, 25.0):
        p.b.box(up((u, 11.6), top - 0.1), (0.6, 0.5, 11.0), skip=("-y",), **paint(176, 176, 170))
    for f in (p.faces(ring)[2], p.faces(ring)[3]):
        f.text("MLGW", 7.0, top - 2.6, 1.7, 0.5, "archivo-black", color=(40, 84, 150), mat=PAINT, light=0.25, prog=WITH_POWER, depth=0.14)
    p.place(ring, top, basis="measured")


@landmark("candy_factory", "beale")
def candy_factory(p):
    """Narrow brick loft house between Wagner Place and Dr. Martin Luther King Jr. Avenue, five floors with segment-headed sash."""
    wall, lime = brick(122, 72, 56), stone(170, 158, 138)
    ring = p.outline()
    top = 19.0
    for f in p.faces(ring):
        n = max(3, int(round(f.L / 3.2)))
        w = f.L / n
        f.win(0, f.L, 0.4, 0.4 + 18.25, 5, n, dict(w=1.24, h=2.0, lift=0.02, recess=0.22, arch=0.16, mull=(0, 1.0), bar=0.05, frame=(196, 192, 180), use=FLATS, blinds=0.4), **wall)
        f.wall(0, f.L, -1.6, 0.4, 0.0, **wall)
        f.wall(0, f.L, 0.4 + 18.25, top + 0.6, 0.0, **wall)
        f.blocks([(w * (k + 0.5) - 0.72, w * (k + 0.5) + 0.72, 0.4 + 3.65 * j + 0.7, 0.4 + 3.65 * j + 0.84) for j in range(5) for k in range(n)], 0.07, faces="flrtb", fine=True, **lime)
        cornice(f, top - 0.2, 0.55, 0.4, wall, dentils=0.5)
    roof(p.b, ring, top, top + 0.75, 0.35, (142, 146, 148), wall, lime)
    c = np.mean(ring, 0)
    house(p.b, rect(c[0] - 3.2, c[1] - 2.6, c[0] + 0.4, c[1] + 1.6), top, 21.5, wall, (142, 146, 148), 0.1)
    for q in ((c[0] + 6, c[1], 2.2, 1.8, 1.4), (c[0] + 6, c[1] - 4, 2.0, 1.6, 1.3)):
        unit(p, *q[:4], top, top + q[4])
    p.place(ring, 19.6, basis="measured")
