"""Gardens of the campus: the pavilion with the gold dome, the saint, red lanterns, flags, fences and new paving."""
import numpy as np
import shapely

from kit import *  # noqa: F403

IVORY = {"color": (232, 222, 200), "mat": STONE}
GOLD = (206, 160, 72)


def ogee(w, h, spring, steps=7):
    """Pointed arch of the pavilion's windows as a shape: width, full height, height where the curve starts."""
    a = w / 2
    side = [(a, 0.0), (a, spring)]
    for k in range(1, steps):
        t = k / steps
        side.append((a * (1 - t**2.2), spring + (h - spring) * (1 - (1 - t) ** 1.6)))
    side.append((0.0, h))
    return shapely.Polygon(side + [(-x, y) for x, y in side[-2::-1]])


def pavilion(S):
    """Danny Thomas ALSAC Pavilion: a star of ivory stone with pointed arches and a gilded dome over its middle."""
    b, f = S.main, S.fine
    F = S.frame(1459, 852.3, 0)
    g = level(70.4)
    S.on(g)
    y = lambda k: g + k
    # Outline read from the June 2025 photograph, brought to the ground plan with the 2017 lidar.
    star = [(1.4, 16.6), (-0.4, 10.8), (-3.0, 9.8), (-7.6, 13.4), (-13.6, 6.4), (-9.0, 2.6), (-9.6, -0.2), (-23.8, -4.8), (-20.6, -13.2), (-6.4, -8.4), (-4.6, -10.4), (-5.6, -16.0), (3.2, -17.4), (4.2, -11.4), (7.0, -10.8), (11.4, -14.6), (16.2, -11.0), (13.2, -5.0), (13.8, 0.0), (21.6, 1.8), (19.0, 10.2), (10.2, 7.2), (8.2, 9.0), (9.6, 15.2)]
    q = ccw([F(*p) for p in star])
    n = len(q)
    front(b, [*q, q[0]], g - 1.5, y(6.4), **IVORY)
    band_ = {"color": (52, 112, 138), "mat": PAINT}
    for i in range(n):
        a, c = np.asarray(q[i]), np.asarray(q[(i + 1) % n])
        ln = float(np.hypot(*(c - a)))
        t = (c - a) / ln
        ledge(b, [a, c], y(5.4), y(5.75), 0.05, **band_)
        ledge(b, [a, c], y(6.0), y(6.5), 0.28, 0.4, **IVORY)
        k = int((ln - 1.2) / 2.6)
        for j in range(k):
            m = (a + c) / 2 + t * (j - (k - 1) / 2) * 2.6 + out_of(t) * 0.03
            r = (t[0], 0, -t[1])
            plate(b, ogee(1.35, 3.7, 2.3), up(m, y(0.9)), r, depth=0.0, color=(66, 78, 74), mat=GLASS)
            ring = ogee(1.75, 4.05, 2.35).difference(shapely.affinity.translate(ogee(1.35, 3.7, 2.3), 0, 0.14))
            plate(b, ring, up(m, y(0.76)), r, depth=0.10, side=(214, 204, 182), color=(240, 232, 214), mat=STONE)
            for s in (-0.34, 0.0, 0.34):
                f.beam(up(m + t * s + out_of(t) * 0.03, y(0.95)), up(m + t * s + out_of(t) * 0.03, y(4.2)), 0.05, 0.05, up=(r[2], 0, -r[0]), color=GOLD, mat=METAL)
            f.box(up(m + out_of(t) * 0.02, y(1.1)), (1.2, 0.06, 0.05), yaw=-float(np.arctan2(t[1], t[0])), color=GOLD, mat=METAL)
    roof(b, q, y(6.0), parapet=0.5, thick=0.45, wall=IVORY["color"], color=(120, 124, 132), mat=STONE)
    c = F.at(0.8, -1.0, y(6.0))
    b.lathe([(7.3, 0.0), (7.3, 0.9), (7.0, 1.0), (7.0, 2.2), (7.2, 2.35), (7.2, 2.6), (6.9, 2.7)], center=c, sides=40, **IVORY)
    b.lathe([(7.03, 1.25), (7.03, 1.95)], center=c, sides=40, color=(40, 104, 140), mat=PAINT)
    a = np.linspace(0, np.pi / 2, 14)
    prof = [(6.75 * np.cos(k) ** 0.96, 2.7 + 5.2 * np.sin(k)) for k in a]
    turned(b, [*prof[:-1], (0.0, 7.9)], c, 48, color=GOLD, mat=METAL)
    for i in range(24):
        k = i * np.pi / 12
        pts = [(c[0] + (r + 0.03) * np.cos(k), c[1] + h, c[2] + (r + 0.03) * np.sin(k)) for r, h in prof[:-2]]
        f.tube(pts, 0.045, sides=4, color=(222, 178, 90), mat=METAL)
    b.lathe([(0.0, 7.85), (0.26, 7.95), (0.26, 8.3), (0.08, 8.5), (0.2, 8.75), (0.03, 9.1), (0.03, 9.7), (0.0, 9.75)], center=c, sides=10, color=GOLD, mat=METAL)
    # Dim light through the drum and on the dome: restrained, nothing is recorded about it.
    for i in range(12):
        k = i * np.pi / 6 + 0.13
        f.box((c[0] + 7.6 * np.cos(k), c[1] + 0.5, c[2] + 7.6 * np.sin(k)), (0.3, 0.2, 0.3), yaw=k, color=(255, 220, 160), mat=LAMP, light=1.6, prog=WITH_LAMPS)
    b.lathe([(1.4, 0.0), (1.4, 0.5), (1.1, 0.9), (0.0, 1.25)], center=F.at(13.4, 3.2, y(6.0)), sides=14, color=(96, 168, 172), mat=GLASS)
    door = b.glazing(bay=2.0, storey=3.6, w=1.8, h=3.2, recess=0.1, mull=(0.9, 2.3), bar=0.08, frame=(150, 116, 60), glass=(40, 46, 44), mirror=0.15, use=CIVIC, seed=0.4, level=0.04, cool=0.0)
    p0, p1 = np.asarray(F(21.6, 1.8)), np.asarray(F(19.0, 10.2))
    t = (p1 - p0) / np.linalg.norm(p1 - p0)
    m = (p0 + p1) / 2
    post(b, m - t * 2.6, m + t * 2.6, g - 1.0, y(7.4), 0.9, rear=True, **IVORY)
    front(b, [m - t * 1.6 + out_of(t) * 0.94, m + t * 1.6 + out_of(t) * 0.94], y(0.1), y(3.7), part=door, cols=2, rows=1, **IVORY)
    plate(b, ogee(3.6, 5.2, 3.4).difference(ogee(3.0, 4.7, 3.2)), up(m + out_of(t) * 0.92, y(0.1)), (t[0], 0, -t[1]), depth=0.1, side=(200, 160, 80), color=GOLD, mat=METAL)
    S.place("sj-pavilion", "Danny Thomas ALSAC Pavilion", "Museum of the hospital’s beginnings under a gilded dome. Its founder Danny Thomas and his wife Rose Marie are buried in the garden beside it.", q, g, y(15.5))


def figure(b, at, sections, sides=20, folds=0.05, seed=0.0, **kw):
    """A draped standing figure from slices: (height, half width, half depth, shift to the front). at(right, front, up)."""
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    rows = []
    for h, w, d, z in sections:
        k = 1 + folds * np.sin(9 * a + 2.6 * h + seed) * (1 - h / sections[-1][0]) + folds * 0.5 * np.sin(4 * a - 5 * h)
        rows.append(np.array([at(w * q * np.cos(t), z + d * q * np.sin(t), h) for t, q in zip(a, k)]))
    v = np.concatenate(rows)
    n = np.zeros_like(v)
    tri = []
    for i in range(len(rows) - 1):
        for j in range(sides):
            k = (j + 1) % sides
            p, q, r, t = i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j
            tri += [(p, r, q), (p, t, r)]
    tri = np.array(tri)
    face = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    if np.sum(face * (v[tri[:, 0]] - v.mean(0)) * (1, 0, 1)) < 0:
        tri, face = tri[:, ::-1], -face
    for k in range(3):
        np.add.at(n, tri[:, k], face)
    return b.add(v, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), tri, **kw)


def saint(b, p, y, front):
    """St. Jude Thaddeus as he stands at the hospital's door: flame, medallion, club and mantle in white marble.

    front: plan direction he looks to.
    """
    front = np.asarray(front, float) / np.linalg.norm(front)
    right = np.array([-front[1], front[0]])
    at = lambda r, d, h: up(np.asarray(p) + right * r + front * d, y + h)
    yaw = -float(np.arctan2(right[1], right[0]))
    stone = {"color": (226, 222, 214), "mat": STONE}
    marble = {"color": (238, 236, 230), "mat": MATTE}
    b.box(at(0, 0, 0.17), (0.98, 0.34, 0.98), yaw=yaw, **stone)
    b.box(at(0, 0, 0.83), (0.80, 0.98, 0.80), yaw=yaw, **stone)
    b.box(at(0, 0, 1.39), (0.64, 0.15, 0.62), yaw=yaw, **marble)
    q = lambda r, d, h: at(r, d, 1.46 + h)
    figure(b, q, [(0.0, 0.29, 0.23, 0.0), (0.05, 0.27, 0.22, 0.0), (0.35, 0.26, 0.20, 0.0), (0.75, 0.28, 0.20, 0.01), (1.0, 0.30, 0.21, 0.01), (1.2, 0.29, 0.20, 0.0), (1.42, 0.30, 0.18, 0.0), (1.55, 0.27, 0.16, -0.01), (1.62, 0.14, 0.12, -0.01), (1.66, 0.075, 0.08, 0.0), (1.74, 0.07, 0.075, 0.01)], **marble)
    ball = lambda c, r, k, sides=10: figure(b, lambda x, d, h: q(c[0] + x, c[1] + d, c[2] + h), [(k * np.sin(t), max(r * np.cos(t), 0.004), max(r * 1.1 * np.cos(t), 0.004), 0.0) for t in np.linspace(-1.5, 1.5, 7)], sides=sides, folds=0.0, **marble)
    ball((0, 0.02, 1.86), 0.095, 0.145)
    ball((0, -0.035, 1.885), 0.125, 0.14)
    ball((0, 0.075, 1.755), 0.05, 0.075, 8)
    figure(b, lambda x, d, h: q(x, -0.01 + d, 1.98 + h), [(0.0, 0.05, 0.04, 0.0), (0.06, 0.045, 0.035, 0.0), (0.13, 0.02, 0.016, 0.0), (0.18, 0.003, 0.003, 0.0)], sides=7, folds=0.2, **marble)
    b.tube([q(-0.27, 0.0, 1.46), q(-0.36, 0.05, 1.12), q(-0.06, 0.24, 1.27)], [0.10, 0.09, 0.05], sides=8, **marble)
    b.tube([q(0.27, 0.0, 1.46), q(0.37, 0.05, 1.12), q(0.22, 0.24, 1.30)], [0.10, 0.09, 0.05], sides=8, **marble)
    b.tube([q(0.23, 0.26, 1.42), q(0.27, 0.22, 0.05)], [0.04, 0.05], sides=7, **marble)
    disc = shapely.Point(0, 0).buffer(0.15, quad_segs=5)
    r = (right[0], 0, -right[1])
    plate(b, disc, q(0.0, 0.225, 1.40), r, depth=0.05, side=(222, 220, 212), **marble)
    # Mantle from the shoulder across the body: three soft folds.
    for k in range(3):
        b.tube([q(0.25, 0.10, 1.40 - 0.13 * k), q(0.02, 0.215, 1.06 - 0.16 * k), q(-0.25, 0.10, 0.72 - 0.16 * k)], [0.025, 0.035, 0.03], sides=6, **marble)
    ink = {"color": (132, 122, 110), "depth": 0.004, "right": r, "font": "cinzel"}
    for s, h, cap in (("ST. JUDE", 1.12, 0.10), ("HOSPITAL", 0.96, 0.10), ("DANNY THOMAS", 0.76, 0.055), ("FOUNDER", 0.66, 0.055), ("1960", 0.56, 0.055)):
        b.text(s, at(0, 0.402, h), cap=cap, **ink)


def entrance(S, F, y):
    """The hospital's front door: white columns, red doors under a sloping glass roof, the saint in front."""
    b, f = S.main, S.fine
    red = {"color": (176, 30, 38), "mat": PAINT}
    doors = b.glazing(bay=1.5, storey=2.7, w=1.36, h=2.5, recess=0.05, mull=(0.7, 0), bar=0.07, frame=(176, 30, 38), glass=(34, 40, 42), mirror=0.2, blinds=0.0, use=HOSPITAL, seed=0.21, level=0.05, cool=0.1)
    a, c = F(-24.6, 4.5), F(-24.6, -4.5)
    front(b, [a, c], y(0.0), y(2.7), part=doors, cols=6, rows=1, color=red["color"], mat=PAINT)
    b.flat([up(a, y(2.7)), up(c, y(2.7)), F.at(-22.9, -4.5, y(3.9)), F.at(-22.9, 4.5, y(3.9))], [(0, 1, 2, 3)], color=(52, 58, 60), mat=GLASS)
    for k in range(7):
        v = 4.5 - 1.5 * k
        f.beam(F.at(-24.65, v, y(2.7)), F.at(-22.9, v, y(3.95)), 0.10, 0.10, **red)
    b.beam(F.at(-24.65, 4.55, y(2.72)), F.at(-24.65, -4.55, y(2.72)), 0.16, 0.26, **red)
    for v in (-3.3, 3.3):
        b.lathe([(0.45, 0.0), (0.45, 8.7)], center=F.at(-25.4, v, y(0.0)), sides=16, color=(232, 228, 220), mat=MATTE)
    for u, v in ((-25.4, 0.0), (-24.4, 2.2), (-24.4, -2.2)):
        f.lathe([(0.0, -0.05), (0.14, -0.05), (0.14, 0.0)], center=F.at(u, v, y(8.68)), sides=8, color=(255, 214, 160), mat=LAMP, light=6.0, prog=WITH_LAMPS)
    p = np.asarray(F(-27.4, 0.0))
    saint(f, p, y(0.02), -F.u)
    S.place("sj-saint", "St. Jude Thaddeus", "Marble statue of the patron saint of hopeless causes. Danny Thomas had promised him a shrine; the plinth is dated 1960.", [p + (0.6, 0.6), p + (-0.6, 0.6), p + (-0.6, -0.6), p + (0.6, -0.6)], y(0), y(3.7), basis="reconstructed")


def campus(S, T):
    """Red lanterns with banners along the drives, and shade sails over the play terrace."""
    b, f = S.main, S.fine
    o = np.asarray(S.origin)
    pts = np.asarray(PLANS["lanterns"], float)
    ys = T(pts[:, :2])
    for k, ((e, n, h), y) in enumerate(zip(pts, ys)):
        lantern(f, (e - o[0], n - o[1]), float(y), h=4.9, banner=(238, 206, 82) if k % 3 != 2 else None, heading=np.radians(h + 90), motto=k % 3 == 0)  # across the drive, to be read from it
    F = S.frame(1538.6, 878.9, 19)
    g = level(71.14)
    red, blue = (196, 40, 48), (44, 96, 152)
    for u0, u1, tint in ((8.5, 15.0, red), (15.0, 19.5, blue), (19.5, 26.5, red)):
        v0, v1 = -62.4, -55.8
        c = [(u0, v0, 4.2), (u1, v0, 3.3), (u1, v1, 4.4), (u0, v1, 3.5)]
        n = 5
        P = np.array([[F.at(*(np.array([(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t]) @ np.array(c))[:2], g + float(np.array([(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t]) @ np.array(c)[:, 2]) - 0.5 * 4 * s * (1 - s) * t * (1 - t)) for s in np.linspace(0, 1, n)] for t in np.linspace(0, 1, n)])
        for i in range(n - 1):
            for j in range(n - 1):
                b.flat([P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]], [(0, 1, 2, 3), (3, 2, 1, 0)], color=tint)
        for u, v, h in c:
            f.tube([F.at(u, v, g - 0.2), F.at(u, v, g + h)], 0.08, sides=6, color=(214, 214, 210), mat=PAINT)


def forecourt(S, T=None):
    """Ground around the new towers as a satellite saw it in December 2026: pale paving, a lawn sown in autumn, a planted oval.

    The colours are its reflectances of 15 and 20 December. The oval was dark all over and a third of it green, so it holds
    evergreen ground cover and shrubs over mulch; which plants stand where is invented. The lawn filled the block to the streets
    as far as ten metre pixels tell; the site hut that stood on it in the photograph of 2025 was gone.
    """
    b, f = S.main, S.fine
    T = T or Terrain()
    looks = {"pave": ((150, 138, 126), MATTE), "drive": ((115, 108, 98), MATTE), "walk": ((146, 140, 131), MATTE), "lawn": ((88, 100, 54), TURF), "bed": ((84, 68, 52), MATTE), "soil": ((119, 108, 92), MATTE), "cover": ((78, 80, 52), PLANTING)}
    floor = Drawn.under(np.concatenate([ring for _, _, ring in PLANS["forecourt"]]), (0, 0))
    lifts = {kind: lift for kind, lift, _ in PLANS["forecourt"]}
    plans = {k: shapely.union_all([shapely.Polygon(S.local(ring)).buffer(0.08) for kind, _, ring in PLANS["forecourt"] if kind == k]).buffer(-0.08) for k in lifts}
    for i, (kind, lift) in enumerate(lifts.items()):
        color, mat = looks[kind]
        # Later ones lie in the earlier ones, not on them: two skins a few centimetres apart would pierce each other.
        mine = plans[kind].difference(shapely.union_all(list(plans.values())[i + 1:]))
        carpet(b, mine, floor, S.origin, lift=lift - 0.02, step=3.8 if kind == "pave" else 3.0, color=color, mat=mat, leafy=kind == "cover")
    for kind, lift in (("bed", 0.22), ("soil", 0.22), ("lawn", 0.13)):
        g = plans[kind]
        carpet(f, g.buffer(0.12).difference(g.buffer(-0.12)), floor, S.origin, lift=lift, rim=(176, 168, 156), color=(176, 168, 156), mat=CONCRETE)
    rng = np.random.default_rng(5)
    # A clipped row along the inner edge of the ground cover, and inside it drifts of low shrubs and of tall grass.
    q = np.asarray(PLANS["shrubs"], float)
    for (e, n, r), y in zip(q, T(q[:, :2])):
        bush(f, (e - S.origin[0], n - S.origin[1]), float(y) + 0.1, r, rng, sides=9, leaves=26)
    inner = plans["bed"].buffer(-10.7)
    x0, y0, x1, y1 = inner.bounds

    def drift(step, chosen):
        """Places a step apart, a little out of line, where the soft pattern of the bed falls into the chosen range."""
        q = np.stack(np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step)), -1).reshape(-1, 2)
        q = q + rng.uniform(-0.28 * step, 0.28 * step, q.shape)
        w = np.sin(q[:, 0] * 0.42 + 1.3 * np.sin(q[:, 1] * 0.17)) + 0.6 * np.sin(q[:, 1] * 0.31 + 2.0)
        q = q[shapely.contains_xy(inner, q) & chosen(w)]
        return zip(q, T(q + np.asarray(S.origin)) + 0.1)

    for p, y in drift(1.15, lambda w: w > 0.6):
        bush(f, p, float(y), rng.uniform(0.52, 0.74), rng, sides=8, leaves=24, tall=1.0, rows=5, loose=0.15)
    for p, y in drift(0.9, lambda w: w < -0.62):
        tuft(f, p, float(y), rng, blades=22, tall=0.95)
    # White roof over the arrivals: only its outline and brightness are known.
    A = S.frame(1452.5, 920, -18)
    g = float(T([(1452.5, 920)])[0])
    S.on(g)
    r = A.rect(-5.5, -13, 5.5, 13)
    b.prism(shapely.Polygon(ccw(r)), g + 4.95, g + 5.25, bottom=True, color=(238, 236, 230), mat=PAINT)
    b.prism(shapely.Polygon(grow(ccw(r), -0.45)), g + 4.6, g + 4.95, bottom=True, top=False, color=(206, 202, 194), mat=PAINT)
    for u in (-3.6, 3.6):
        for v in (-10.5, -3.5, 3.5, 10.5):
            b.lathe([(0.17, 0.0), (0.17, 4.6)], center=A.at(u, v, g), sides=10, color=(228, 226, 220), mat=PAINT)
            f.lathe([(0.0, -0.04), (0.16, -0.04), (0.16, 0.0)], center=A.at(u * 0.4, v, g + 4.58), sides=8, color=(255, 236, 206), mat=LAMP, light=5.0, prog=WITH_LAMPS)
    # What still stands here in the maps was torn down for the towers, or was a hut of their site.
    for kind, _, ring in PLANS["forecourt"]:
        if kind in ("pave", "lawn"):
            S.clear(S.local(ring))
    # A brick house at the south end of the oval, and one that is a car park beside the interstate today.
    S.clear(S.local([(1430.9, 894.0), (1425.5, 902.5), (1412.1, 893.9), (1409.7, 897.7), (1405.4, 894.9), (1407.8, 891.2), (1401.0, 886.9), (1406.5, 878.4), (1413.2, 882.7), (1414.2, 881.1), (1418.5, 883.9), (1417.5, 885.5)]))
    S.clear(S.local([(1330.2, 850.9), (1337.5, 873.2), (1301.5, 884.9), (1296.6, 870.0), (1313.9, 864.4), (1311.4, 857.0)]))
    line = S.local(PLANS["hoarding"])
    ys = T(PLANS["hoarding"])
    for (p, q), (y0, y1) in zip(zip(line, line[1:]), zip(ys, ys[1:])):
        v = [up(p, y0), up(q, y1), up(q, y1 + 1.8), up(p, y0 + 1.8)]
        f.flat(v, [(0, 1, 2, 3), (3, 2, 1, 0)], color=(34, 78, 62), mat=PAINT)


def build(S):
    """Everything between the buildings of the hospital's heart."""
    T = Terrain()
    pavilion(S)
    F = S.frame(1538.6, 878.9, 19)
    g = level(71.14)
    S.on(g)
    entrance(S, F, lambda k: g + k)
    campus(S, T)
