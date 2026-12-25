"""Where the families stay: The Domino's Village with its gables, and Tri Delta Place across Third Street."""
import numpy as np
import shapely

from kit import *  # noqa: F403

BRICKS = {"color": (172, 118, 92), "mat": BRICK}
LIME = {"color": (208, 202, 186), "mat": STONE}
COPING = {"color": (226, 222, 210), "mat": CONCRETE}
SIGNAL = {"color": (184, 30, 40), "mat": PAINT}
METAL_ROOF = {"color": (78, 90, 108), "mat": CORRUGATED}
GABLE = 33.4
EAVE = 29.2


def sills(f, a, c, y0, y1, cols, rows, w, h, lift=0.0, out=0.09, **kw):
    """Pale stone under every window of a wall drawn with `cols` by `rows` cells of a pattern w wide and h high."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a
    ln = float(np.hypot(*d))
    t = d / ln
    n = out_of(t)
    for j in range(rows):
        y = y0 + (y1 - y0) * (j + 0.5) / rows + lift - h / 2 - 0.09
        for i in range(cols):
            m = a + d * (i + 0.5) / cols + n * out / 2
            f.box(up(m, y), (w + 0.35, 0.2, out + 0.02), yaw=-float(np.arctan2(d[1], d[0])), skip=("-z",), **(COPING | kw))


class Village:
    """Heights and window patterns of the Domino's Village, and how its walls and gables are put together."""

    def __init__(self, S, F, g):
        self.S, self.F, self.g = S, F, g
        b = S.main
        self.win = b.glazing(bay=4.0, storey=3.55, w=1.35, h=1.8, recess=0.16, mull=(0.675, 0.9), bar=0.07, frame=(92, 34, 38), glass=(44, 68, 62), mirror=0.35, blinds=0.5, use=HOTEL, seed=0.31)
        self.base = b.glazing(bay=4.0, storey=4.6, w=1.5, h=2.1, recess=0.2, mull=(0.75, 1.05), bar=0.08, frame=(150, 34, 42), glass=(26, 40, 40), mirror=0.3, blinds=0.35, use=HOTEL, seed=0.36)
        self.sheet = b.glazing(bay=1.0, storey=1.42, w=1.0, h=1.42, recess=0.0, mull=(0, 0), bar=0.09, frame=(184, 30, 40), glass=(60, 104, 92), mirror=0.5, blinds=0.35, use=HOTEL, seed=0.21, level=0.02)
        self.black = b.glazing(bay=1.1, storey=1.5, w=1.1, h=1.5, recess=0.0, mull=(0, 0), bar=0.1, frame=(184, 30, 40), glass=(14, 18, 24), mirror=0.12, blinds=0.1, use=HOTEL, seed=0.23, level=0.02)

    def wall(self, a, c, gables=(), tall=False, court=False):
        """One side: stone to 11.4 m, four brick floors, pale band, attic and coping; gables: where bays stand forward."""
        S, g = self.S, self.g
        b, f = S.main, S.fine
        a, c = np.asarray(a, float), np.asarray(c, float)
        ln = float(np.hypot(*(c - a)))
        t = (c - a) / ln
        cut = [0.0] + [e for s in sorted(gables) for e in (max(0.0, s - 3.6), min(ln, s + 3.6))] + [ln]
        for i in range(0, len(cut), 2):
            s0, s1 = cut[i], cut[i + 1]
            if s1 - s0 < 0.4:
                continue
            p, q = a + t * s0, a + t * s1
            n = max(1, int(round((s1 - s0) / 4.0)))
            part = self.win if s1 - s0 > 2.6 else 0
            front(b, [p, q], g - 1.5, g + 1.4, **LIME)
            front(b, [p, q], g + 1.4, g + 6.4, part=self.base if part and not court else 0, cols=n, rows=1, **LIME)
            front(b, [p, q], g + 6.4, g + 11.0, part=self.base if part else 0, cols=n, rows=1, **LIME)
            ledge(b, [p, q], g + 11.0, g + 11.5, 0.12, **COPING)
            front(b, [p, q], g + 11.5, g + 25.7, part=part, cols=n, rows=4, **BRICKS)
            if part:
                sills(f, p, q, g + 11.5, g + 25.7, n, 4, 1.35, 1.8)
            ledge(b, [p, q], g + 25.7, g + 26.2, 0.12, **COPING)
            front(b, [p, q], g + 26.2, g + EAVE - 0.6, **BRICKS)
            ledge(b, [p, q], g + EAVE - 0.6, g + EAVE, 0.28, 0.5, rear=True, **COPING)
        for s in gables:
            self.gable(a + t * s, t, tall)

    def gable(self, m, t, tall=False):
        """Bay with a tall red-framed window under a stepped gable and a ring of pale stone."""
        S, g = self.S, self.g
        b = S.main
        n = out_of(t)
        o = 0.75
        at = lambda s, k: m + t * s + n * k
        w, v = 3.6, 1.55
        for s0, s1, k0, k1 in ((-w, -w, 0.0, o), (w, w, o, 0.0)):
            for y0, y1, look in ((-1.5, 11.5, LIME), (11.5, EAVE, BRICKS)):
                front(b, [at(s0, k0), at(s1, k1)], g + y0, g + y1, **look)
        for s0, s1 in ((-w, -v), (v, w)):
            front(b, [at(s0, o), at(s1, o)], g - 1.5, g + 11.5, **LIME)
            front(b, [at(s0, o), at(s1, o)], g + 11.5, g + 26.0, **BRICKS)
        foot = 1.0 if tall else 6.4
        front(b, [at(-v, o), at(v, o)], g - 1.5, g + foot, **LIME)
        front(b, [at(-v, o - 0.25), at(v, o - 0.25)], g + foot, g + 10.6, part=self.black, cols=3, rows=6 if tall else 3, **SIGNAL)
        front(b, [at(-v, o), at(v, o)], g + 10.6, g + 12.0, **LIME)
        front(b, [at(-v, o - 0.25), at(v, o - 0.25)], g + 12.0, g + 17.7, part=self.sheet, cols=3, rows=4, **SIGNAL)
        front(b, [at(-v, o - 0.2), at(v, o - 0.2)], g + 17.7, g + 19.1, **SIGNAL)
        front(b, [at(-v, o - 0.25), at(v, o - 0.25)], g + 19.1, g + 24.8, part=self.sheet, cols=3, rows=4, **SIGNAL)
        for y0, y1, look in ((foot, 10.6, LIME), (12.0, 24.8, BRICKS)):
            front(b, [at(-v, o), at(-v, o - 0.25)], g + y0, g + y1, **look)
            front(b, [at(v, o - 0.25), at(v, o)], g + y0, g + y1, **look)
            sill = [up(at(-v, o), g + y0), up(at(v, o), g + y0), up(at(v, o - 0.25), g + y0), up(at(-v, o - 0.25), g + y0)]
            head = [(x, h + y1 - y0, z) for x, h, z in sill]
            b.flat([*sill, *head], [(0, 1, 2, 3), (7, 6, 5, 4)], **look)
        front(b, [at(-v, o), at(v, o)], g + 24.8, g + 26.0, **BRICKS)
        ledge(b, [at(-w, o), at(w, o)], g + 25.7, g + 26.2, 0.12, **COPING)
        ledge(b, [at(-w, o), at(w, o)], g + 11.0, g + 11.5, 0.12, **COPING)
        # The gable itself, a wall with shoulders; a thin roof runs back from it into the slope behind.
        p = [(-w, EAVE - 0.1), (-w, 26.0), (w, 26.0), (w, EAVE - 0.1), (w - 1.3, EAVE - 0.1), (0, GABLE - 0.35), (-w + 1.3, EAVE - 0.1)]
        v3 = [up(at(s, o), g + y) for s, y in p]
        b.flat(v3, [(1, 2, 3, 4), (1, 4, 5, 6), (1, 6, 0)], **BRICKS)
        b.flat([up(at(s, o - 0.5), g + y) for s, y in p], [(4, 3, 2, 1), (6, 5, 4, 1), (0, 6, 1)], **BRICKS)
        top = [(-w - 0.25, EAVE), (-w + 1.2, EAVE), (0, GABLE), (w - 1.2, EAVE), (w + 0.25, EAVE)]
        for (s0, y0), (s1, y1) in zip(top, top[1:]):
            b.beam(up(at(s0, o - 0.22), g + y0 - 0.22), up(at(s1, o - 0.22), g + y1 - 0.22), 1.05, 0.5, caps=True, **COPING)
        for s in (-1, 1):
            q = [up(at(s * (w - 1.3), o - 0.4), g + EAVE - 0.2), up(at(0, o - 0.4), g + GABLE - 0.5), up(at(0, -4.6), g + GABLE - 0.5), up(at(s * (w - 1.3), -1.2), g + EAVE - 0.2)]
            b.flat(q[::-1] if s > 0 else q, [(0, 1, 2, 3)], **METAL_ROOF)
        r = shapely.Point(0, 0).buffer(0.95, quad_segs=5).difference(shapely.Point(0, 0).buffer(0.62, quad_segs=5))
        plate(b, r, up(at(0, o), g + 28.6), (t[0], 0, -t[1]), depth=0.08, side=(200, 196, 184), **COPING)

    def roof(self, ring, flat):
        """Metal slopes rising from the coping to a kerb, and the sunken white roof inside it."""
        b, g = self.S.main, self.g
        r = ccw(ring)
        inner = grow(r, -4.7)
        for i in range(len(r)):
            j = (i + 1) % len(r)
            q = [up(r[i], g + EAVE - 0.55), up(r[j], g + EAVE - 0.55), up(inner[j], g + 31.6), up(inner[i], g + 31.6)]
            b.flat(q, [(0, 1, 2, 3)], **METAL_ROOF)
            b.wall((inner[j][0], -inner[j][1]), (inner[i][0], -inner[i][1]), g + 30.2, g + 31.6, color=(214, 212, 204), mat=PAINT, ao=0.8)
        lid(b, inner, g + 30.2, color=(228, 226, 218), ao=0.9)
        return inner


def village(S):
    F = S.frame(1176.5, 1014.5, -17.7)
    g = level(70.2)
    b, f = S.on(g)
    V = Village(S, F, g)
    y = lambda k: g + k
    # Plan of an H turned on its side, clockwise corners numbered as in the comments below.
    n0, n1, s0, s1 = 26.5, 44.5, -39.5, -21.5
    w, e, c0, c1 = -47.0, 38.4, -6.0, 14.0
    V.wall(F(e, n1), F(w, n1), gables=(e - 21.0, e + 3.0, e + 27.0))
    V.wall(F(w, n1), F(w, n0), gables=(8.0,))
    V.wall(F(w, n0), F(c0, n0), gables=(19.0,))
    V.wall(F(c0, n0), F(c0, s1), gables=(n0 - 14.0, n0 + 10.0))
    V.wall(F(c0, s1), F(w, s1), gables=(c0 + 27.0,))
    V.wall(F(w, s1), F(w, s0), gables=(10.0,))
    V.wall(F(w, s0), F(e, s0), gables=(-26.0 - w, -4.0 - w, 20.0 - w))
    V.wall(F(e, s0), F(e, s1), gables=(10.0,), tall=True)
    V.wall(F(e, s1), F(c1, s1), gables=(e - 23.0,))
    V.wall(F(c1, s1), F(c1, n0), gables=(-11.0 - s1, 14.0 - s1), court=True)
    V.wall(F(c1, n0), F(e, n0), gables=(22.0 - c1,))
    V.wall(F(e, n0), F(e, n1), gables=(8.0,), tall=True)
    ring = [F(*p) for p in ((e, n1), (w, n1), (w, n0), (c0, n0), (c0, s1), (w, s1), (w, s0), (e, s0), (e, s1), (c1, s1), (c1, n0), (e, n0))]
    V.roof(ring, None)
    equipment(f, F.rect(-40, 31.5, 30, 39.5), y(30.2), seed=61, density=1.1)
    equipment(f, F.rect(-40, -34.5, 6, -26.5), y(30.2), seed=62, density=1.1)
    for k in range(4):
        fans(b, F, 9.0 + k * 4.6, -33.6, 13.0 + k * 4.6, -27.4, y(30.4), 2, 1, r=1.5, h=2.2)
    equipment(f, F.rect(-1.2, -20, 9.0, 25), y(30.2), seed=63, density=1.2, big=False)
    entrance(S, F, g, y)
    court(S, F, y)
    bridge(S, F, y)
    S.place("sj-dominos", "The Domino’s Village", "Opened in autumn 2023 with 140 furnished homes. Patients and their families stay here free of charge; a bridge leads to the campus.", ring, g, y(33.5), also=[F.rect(-48, -45, 44, 41)])


def entrance(S, F, g, y):
    """Stone block with the child, glass canopy with a red edge, the gatehouse and the fence of the forecourt."""
    b, f = S.main, S.fine
    c1 = 14.0
    q = [F(c1, -6.5), F(c1 + 1.6, -6.5), F(c1 + 1.6, 9.5), F(c1, 9.5)]
    bay = b.glazing(bay=1.0, storey=1.4, w=1.0, h=1.4, recess=0.0, bar=0.09, frame=(184, 30, 40), glass=(40, 62, 58), mirror=0.35, blinds=0.35, use=HOTEL, seed=0.27, level=0.02)
    at = lambda v: F(c1 + 1.6, v)
    front(b, [q[0], q[1]], y(0), y(16.5), **LIME)
    front(b, [q[2], q[3]], y(0), y(16.5), **LIME)
    for v0, v1, glass in ((-6.5, -4.2, 0), (-4.2, -1.2, 1), (-1.2, 4.2, 0), (4.2, 7.2, 1), (7.2, 9.5, 0)):
        front(b, [at(v0), at(v1)], y(0), y(6.9), **LIME)
        if glass:
            front(b, [at(v0), at(v1)], y(6.9), y(9.7), part=bay, cols=3, rows=2, **SIGNAL)
            front(b, [at(v0), at(v1)], y(9.7), y(12.3), **SIGNAL)
            front(b, [at(v0), at(v1)], y(12.3), y(15.1), part=bay, cols=3, rows=2, **SIGNAL)
            front(b, [at(v0), at(v1)], y(15.1), y(16.5), **LIME)
        else:
            front(b, [at(v0), at(v1)], y(6.9), y(16.5), **LIME)
    ledge(b, [q[0], q[1], q[2], q[3]], y(16.2), y(16.7), 0.12, **COPING)
    lid(b, q, y(16.5), color=(210, 206, 196))
    right = (F.v[0], 0, -F.v[1])
    plate(b, child(3.6), F.at(c1 + 1.62, 1.5, y(10.2)), right, depth=0.22, side=(120, 22, 30), color=(206, 36, 44), mat=LAMP, light=0.08, prog=WITH_LAMPS)
    # Canopy: white lattice under glass, a red fascia, red posts on stone feet.
    for box in ((c1, -21.0, c1 + 5.0, 20.5), (c1 + 5.0, -21.3, 38.0, -17.6)):
        u0, v0, u1, v1 = box
        b.prism(shapely.Polygon(ccw(F.rect(*box))), y(5.55), y(5.75), bottom=True, color=(176, 184, 186), mat=PAINT)
        n = int((v1 - v0) / 2.2) if v1 - v0 > u1 - u0 else int((u1 - u0) / 2.2)
        for k in range(n + 1):
            if v1 - v0 > u1 - u0:
                v = v0 + (v1 - v0) * k / n
                f.beam(F.at(u0, v, y(5.8)), F.at(u1, v, y(5.8)), 0.16, 0.12, color=(236, 236, 232), mat=PAINT)
            else:
                u = u0 + (u1 - u0) * k / n
                f.beam(F.at(u, v0, y(5.8)), F.at(u, v1, y(5.8)), 0.16, 0.12, color=(236, 236, 232), mat=PAINT)
    ledge(b, [F(19.0, -17.6), F(19.0, 20.5)], y(5.3), y(6.4), 0.35, 0.1, **SIGNAL)
    ledge(b, [F(19.0, 20.5), F(14.0, 20.5)], y(5.3), y(6.4), 0.35, 0.1, **SIGNAL)
    ledge(b, [F(38.0, -17.6), F(19.0, -17.6)], y(5.3), y(6.4), 0.35, 0.1, **SIGNAL)
    ledge(b, [F(38.0, -21.4), F(38.0, -17.6)], y(5.3), y(6.4), 0.35, 0.1, **SIGNAL)
    for u, v in [(18.4, k) for k in (-12, -4, 4, 12, 19.5)] + [(26, -18.2), (32, -18.2), (37.3, -18.2)]:
        b.box(F.at(u, v, y(1.2)), (1.1, 2.8, 1.1), yaw=F.heading, **LIME)
        b.tube([F.at(u, v, y(2.6)), F.at(u, v, y(5.4))], 0.2, sides=8, caps=False, **SIGNAL)
        f.box(F.at(u - 1.8 if u < 20 else u, v if u < 20 else v - 1.6, y(5.5)), (0.5, 0.06, 0.5), yaw=F.heading, color=(255, 228, 190), mat=LAMP, light=1.1, prog=WITH_LAMPS)
    f.text("The Domino’s", F.at(19.36, -0.6, y(5.5)), right=right, cap=0.62, font="open-sans", weight=700, depth=0.08, color=(244, 240, 234), mat=LAMP, light=0.12, prog=WITH_LAMPS)
    f.text("Village", F.at(19.36, 4.6, y(5.5)), right=right, cap=0.62, font="open-sans", weight=700, depth=0.08, color=(244, 240, 234), mat=LAMP, light=0.12, prog=WITH_LAMPS)
    # Gatehouse "361" with a hipped metal roof.
    q = F.rect(35.0, -3.2, 38.6, 0.4)
    front(b, [*q, q[0]], y(-0.8), y(1.0), **BRICKS)
    gate = b.glazing(bay=1.8, storey=1.9, w=1.5, h=1.7, recess=0.05, mull=(0.75, 0), bar=0.06, frame=(60, 62, 64), glass=(40, 52, 54), mirror=0.2, use=HOTEL, seed=0.9, level=0.05, cool=0.2)
    front(b, [*q, q[0]], y(1.0), y(2.9), part=gate, rows=1, **BRICKS)
    hip(b, q, y(2.9), 1.5, over=0.9, **METAL_ROOF)
    f.text("361", F.at(38.65, -1.4, y(2.98)), right=right, cap=0.3, font="open-sans", weight=700, depth=0.03, color=(240, 238, 230))
    b.tube([F.at(41.6, -9.0, y(-0.3)), F.at(41.6, -9.0, y(10.5))], [0.09, 0.05], sides=7, color=(196, 198, 198), mat=METAL)
    flag(f, F(41.6, -9.0), y(10.3), w=2.4, h=1.5, heading=0.4)
    line = lambda v0, v1: [F(43.2, v0), F(43.2, v1)]
    for v0, v1 in ((-20.8, -9.6), (7.4, 25.8)):
        n = max(1, int(round((v1 - v0) / 7.0)))
        for k in range(n + 1):
            v = v0 + (v1 - v0) * k / n
            b.box(F.at(43.2, v, y(1.1)), (0.95, 3.0, 0.95), yaw=F.heading, **LIME)
            b.box(F.at(43.2, v, y(2.66)), (1.15, 0.14, 1.15), yaw=F.heading, **COPING)
            ball(b, F.at(43.2, v, y(3.12)), 0.42, **SIGNAL)
            if k < n:
                fence(f, line(v + 0.5, v + (v1 - v0) / n - 0.5), y(0.0), h=2.0)
    for v in (-6.0, 5.0, 16.0, 24.0):
        lantern(f, F(41.0, v), y(0), h=4.8)


def court(S, F, y):
    """Garden court on the quiet side: lawn, a red running path, a blue star of sailcloth over the playground."""
    b, f = S.main, S.fine
    t = 0.12
    lid(b, [F(*p) for p in ((-46.5, -21.0), (-6.5, -21.0), (-6.5, 26.0), (-46.5, 26.0))], y(t), color=(196, 188, 172), ao=0.9)
    lid(b, [F(*p) for p in smooth([(-39, -6), (-25, -8), (-22, 0), (-23, 7), (-38, 7), (-41, 0)], 2.5, closed=True)], y(t + 0.05), color=(88, 114, 60), mat=PLANTING)
    lid(b, [F(*p) for p in arc((-27.5, -14.5), 5.0, 0, 340, 2.0)], y(t + 0.05), color=(88, 114, 60), mat=PLANTING)
    p = np.asarray([F(*q) for q in smooth([(-40, 24), (-44, 17), (-42, 8), (-43.5, -1), (-43, -8), (-37, -12), (-32, -13.5), (-29.0, -20.0)], 2.0)])
    d = np.gradient(p, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)
    lid(b, [tuple(q) for q in np.concatenate([p + n, (p - n)[::-1]])], y(t + 0.08), color=(196, 82, 88))
    # Sail with a six-pointed star on four masts.
    c = np.array([-31.0, 14.5])
    sail = [(-42.0, 20.0), (-32.0, 21.5), (-20.0, 20.8), (-21.5, 9.5), (-31.0, 7.5), (-41.0, 9.0)]
    h = [4.2, 5.2, 4.2, 4.2, 5.2, 4.2]
    v = [F.at(*q, y(k)) for q, k in zip(sail, h)] + [F.at(*c, y(5.6))]
    faces = [(i, (i + 1) % 6, 6) for i in range(6)]
    b.flat(v, [q[::-1] for q in faces] + faces, color=(86, 156, 206), mat=PAINT)
    star = []
    for k in range(12):
        a, r = k * np.pi / 6, 5.4 if k % 2 == 0 else 1.7
        star.append(F.at(c[0] + r * np.cos(a), c[1] + r * np.sin(a), y(5.66 - 0.16 * r)))
    b.flat([*star, F.at(*c, y(5.7))], [(i, (i + 1) % 12, 12) for i in range(12)], color=(24, 62, 140), mat=PAINT)
    for q, k in zip(sail, h):
        b.tube([F.at(*q, y(0)), F.at(*q, y(k + 0.3))], 0.09, sides=6, color=(210, 212, 210), mat=PAINT)
    for u, w, col in ((-35, 12, (228, 196, 60)), (-28, 16, (60, 150, 90)), (-25, 11, (214, 70, 60))):
        f.lathe([(0.9, 0.2), (0.9, 1.5), (0.0, 2.6)], center=F.at(u, w, y(0.1)), sides=8, color=col, mat=PAINT)
        f.beam(F.at(u + 0.8, w, y(1.5)), F.at(u + 3.2, w - 0.6, y(0.35)), 0.6, 0.08, color=(60, 130, 200), mat=PAINT)
    # Pool terrace south of the building.
    q = [F(*p) for p in arc((-21.0, -44.6), 4.6, 0, 360, 1.6, ry=1.9)[:-1]]
    lid(b, F.rect(-34, -48.6, -10, -40.2), y(0.1), color=(212, 206, 192))
    lid(b, q, y(0.16), color=(60, 170, 170), mat=POOL)


def bridge(S, F, y):
    """Glazed bridge over Third Street, its lift tower and the short arm to Tri Delta Place."""
    b = S.main
    side = b.glazing(bay=5.2, storey=4.3, w=3.6, h=2.3, recess=0.12, mull=(1.2, 1.15), bar=0.09, frame=(170, 34, 42), glass=(60, 104, 96), mirror=0.4, blinds=0.0, use=HOTEL, seed=0.41, level=0.025, cool=0.2)
    tan = {"color": (204, 192, 172), "mat": CONCRETE}
    for u0, v0, u1, v1, along_u in ((38.4, 35.4, 78.5, 39.4, True), (90.0, 21.9, 94.0, 36.0, False), (87.5, 36.0, 94.0, 40.0, True)):
        r = F.rect(u0, v0, u1, v1)
        for i in range(4):
            glass = side if (i % 2 == 0) == along_u else 0
            front(b, [r[i], r[(i + 1) % 4]], y(6.3), y(10.6), part=glass, rows=1, **tan)
        b.prism(shapely.Polygon(ccw(r)), y(6.0), y(6.3), bottom=True, **tan)
        lid(b, r, y(10.6), color=(186, 190, 190))
    for u in (45.8, 72.0):
        b.box(F.at(u, 37.4, y(2.3)), (1.6, 7.6, 3.0), yaw=F.heading, **LIME)
    r = F.rect(78.5, 32.5, 87.5, 42.5)
    front(b, [*r, r[0]], y(-1.5), y(5.6), **LIME)
    front(b, [*r, r[0]], y(5.6), y(13.2), color=(214, 172, 146), mat=BRICK)
    ledge(b, [*r, r[0]], y(13.2), y(14.0), 0.3, 0.3, rear=True, **COPING)
    lid(b, r, y(13.6), color=(220, 214, 202))


def tri_delta(S):
    """Tri Delta Place: five storeys of pale brick, green windows, and a raised middle with ribs and a curved sign."""
    F = S.frame(1176.5, 1014.5, -17.7)
    g = level(69.2)
    b, f = S.on(g)
    y = lambda k: g + k
    brick = {"color": (218, 178, 148), "mat": BRICK}
    trim = {"color": (232, 224, 206), "mat": CONCRETE}
    win = b.glazing(bay=4.4, storey=3.2, w=2.05, h=2.0, recess=0.16, mull=(1.02, 0.95), bar=0.09, frame=(36, 78, 66), glass=(70, 104, 88), mirror=0.35, blinds=0.6, use=HOTEL, seed=0.51)
    ring = [(98.4, -35.3), (100.8, -35.3), (100.8, 18.5), (97.3, 18.5), (97.3, 21.9), (74.0, 21.9), (74.0, 16.3), (76.9, 16.3), (76.9, -0.2), (73.9, -0.2), (73.9, -17.6), (76.9, -17.6), (76.9, -34.8), (73.7, -34.8), (73.7, -39.6), (95.4, -39.6), (95.4, -37.3), (98.4, -37.3)]
    q = [F(*p) for p in ring]
    n = len(q)
    for i in range(n):
        a, c = q[i], q[(i + 1) % n]
        ln = float(np.hypot(*np.subtract(c, a)))
        cols = max(1, int(round(ln / 4.4)))
        part = win if ln > 3.6 else 0
        centre = i == 9
        front(b, [a, c], y(-1.5), y(3.9), part=0 if centre else part, cols=cols, rows=1, **brick)
        ledge(b, [a, c], y(3.9), y(4.6), 0.05, **trim)
        if centre:
            continue
        front(b, [a, c], y(4.6), y(16.0), part=part, cols=cols, rows=4, **brick)
        if part:
            sills(f, a, c, y(4.6), y(16.0), cols, 4, 2.05, 2.0, color=(214, 190, 168))
        ledge(b, [a, c], y(16.0), y(16.5), 0.14, **trim)
        ledge(b, [a, c], y(16.5), y(17.2), 0.42, 0.4, rear=True, **trim)
    lid(b, q, y(16.6), color=(96, 100, 106), ao=0.9)
    # Middle of the street front: two plain bays beside a brick panel with four ribs under a curved sign.
    v = [-0.2, -4.6, -13.2, -17.6]
    for k in (0, 2):
        a, c = F(73.9, v[k]), F(73.9, v[k + 1])
        front(b, [a, c], y(4.6), y(16.0), part=win, cols=1, rows=4, **brick)
        ledge(b, [a, c], y(16.0), y(16.5), 0.14, **trim)
        ledge(b, [a, c], y(16.5), y(17.2), 0.42, 0.4, rear=True, **trim)
    a, c = F(73.4, v[1]), F(73.4, v[2])
    front(b, [F(73.9, v[1]), a, c, F(73.9, v[2])], y(4.6), y(21.0), **brick)
    front(b, [F(73.9, v[2] - 0.4), F(73.9, v[1] + 0.4)], y(16.6), y(22.0), **brick)  # its back, seen over the roof
    for k in range(4):
        s = v[1] - 1.3 - k * 2.0
        post(b, F(73.4, s + 0.18), F(73.4, s - 0.18), y(5.4), y(19.6), 0.42, **trim)
    bow = [F(*p) for p in smooth([(73.5, v[1] + 0.4), (72.5, -6.6), (72.1, -8.9), (72.5, -11.2), (73.5, v[2] - 0.4)], 1.2)]
    ledge(b, bow, y(18.4), y(19.0), 0.1, 1.4, **trim)
    front(b, bow, y(19.0), y(21.4), **brick)
    ledge(b, bow, y(21.4), y(22.0), 0.4, 0.8, **trim)
    lid(b, [*bow, F(73.9, v[2] - 0.4), F(73.9, v[1] + 0.4)], y(21.9), color=(96, 100, 106))
    red = {"color": (206, 36, 44), "mat": LAMP, "light": 0.10, "prog": WITH_LAMPS, "side": (112, 22, 28)}
    bent_text(b, "Tri Delta Place", bow, 2.15, y(19.75), 0.92, font="bitter", weight=700, spacing=0.03, depth=0.12, off=0.05, **red)
    p, t = along(bow, 1.35)
    plate(b, child(1.25), up(p + out_of(t) * 0.05, y(19.6)), (t[0], 0, -t[1]), depth=0.12, **red)
    # Raised roof behind the sign with a steel trellis at its street end.
    r = F.rect(78.5, -14.2, 96.5, -3.6)
    front(b, [*r, r[0]], y(16.6), y(21.4), **brick)
    ledge(b, [*r, r[0]], y(21.4), y(22.0), 0.3, 0.4, rear=True, **trim)
    lid(b, r, y(21.5), color=(96, 100, 106))
    for k in range(9):
        w = -13.9 + k * 1.25
        b.beam(F.at(73.8, w, y(21.6)), F.at(78.5, w, y(21.6)), 0.12, 0.22, color=(120, 70, 60), mat=PAINT)
    for w in (-14.0, -3.8):
        b.beam(F.at(73.8, w, y(21.7)), F.at(78.5, w, y(21.7)), 0.3, 0.45, **trim)
        for k in range(6):
            f.beam(F.at(74.2, w, y(17.5 + k * 0.7)), F.at(78.4, w, y(17.5 + k * 0.7)), 0.07, 0.1, color=(120, 70, 60), mat=PAINT)
    # Doors under a bowed ledge with the child in cream above, "350" beside them.
    bow = [F(*p) for p in smooth([(73.4, -4.2), (72.3, -6.4), (72.0, -8.9), (72.3, -11.4), (73.4, -13.6)], 1.2)]
    door = b.glazing(bay=2.4, storey=3.9, w=1.9, h=3.0, lift=-0.25, recess=0.4, mull=(0.95, 2.3), bar=0.08, frame=(30, 62, 54), glass=(38, 54, 50), mirror=0.2, blinds=0.0, use=HOTEL, seed=0.61, level=0.035, cool=0.15)
    front(b, bow, y(-1.0), y(0.1), **brick)
    front(b, [bow[0], bow[len(bow) // 2], bow[-1]], y(0.1), y(4.0), part=door, rows=1, **brick)
    ledge(b, bow, y(4.0), y(4.7), 0.35, 1.2, **trim)
    left = (-F.v[0], 0, F.v[1])
    plate(b, child(1.9), F.at(73.0, -8.9, y(4.75)), left, depth=0.12, side=(200, 190, 170), color=(238, 230, 210))
    f.text("350", F.at(73.85, -3.4, y(2.9)), right=left, cap=0.35, font="open-sans", weight=700, depth=0.03, color=(40, 40, 42))
    # Campus side: a glazed porch under a flat roof on brick piers, deep enough to drop someone off in the dry.
    porch = F.rect(100.8, -14.3, 111.9, -4.6)
    front(b, [*porch, porch[0]], y(3.9), y(5.3), **trim)
    b.prism(shapely.Polygon(ccw(grow(porch, -0.02))), y(3.9), y(4.1), bottom=True, **trim)
    roof(b, porch, y(4.9), parapet=0.4, wall=trim["color"], color=(96, 100, 106))
    for u in (106.2, 111.2):
        for w in (-13.6, -5.3):
            b.box(F.at(u, w, y(1.6)), (0.9, 5.0, 0.9), yaw=F.heading, **brick)
            b.box(F.at(u, w, y(0.4)), (1.1, 1.0, 1.1), yaw=F.heading, **trim)
        f.box(F.at(u - 1.6, -9.45, y(3.88)), (1.3, 0.05, 1.3), yaw=F.heading, color=(255, 240, 214), mat=LAMP, light=0.9, prog=WITH_LAMPS)
    r = F.rect(100.8, -12.5, 103.5, -6.5)
    front(b, [r[0], r[1], r[2], r[3]], y(-1.0), y(3.9), part=door, rows=1, **brick)
    # Green sunshade and the black fence on the street.
    q = [F.at(70.4, -27.5, y(3.0)), F.at(75.6, -27.5, y(3.0)), F.at(75.6, -20.5, y(3.0)), F.at(70.4, -20.5, y(3.0)), F.at(73.0, -24.0, y(4.2))]
    b.flat(q, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 4), (2, 1, 4), (3, 2, 4), (0, 3, 4)], color=(24, 104, 74), mat=PAINT)
    for u, w in ((70.5, -27.4), (75.5, -27.4), (75.5, -20.6), (70.5, -20.6)):
        f.tube([F.at(u, w, y(-0.2)), F.at(u, w, y(3.0))], 0.05, sides=5, color=(200, 200, 196), mat=PAINT)
    fence(f, [F(67.6, 21.0), F(67.6, -39.0)], y(0.0), h=1.7, color=(32, 33, 36), step=0.2)
    equipment(f, F.rect(77.5, 1, 96, 21), y(16.6), seed=71, density=0.9)
    equipment(f, F.rect(77.5, -37, 95, -18), y(16.6), seed=72, density=0.9)
    S.place("sj-tri-delta", "Tri Delta Place", "Lodging for families of the hospital, named after the sorority that raises money for St. Jude.", [F(*p) for p in ring], g, y(22), also=[F.rect(78, 21.9, 99, 43), grow(porch, 0.4)])


def build(S):
    village(S)
    tri_delta(S)
