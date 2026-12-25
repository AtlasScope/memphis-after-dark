"""Open steelwork: substations, bus ducts, pipe racks, frames of the dry coolers, pylons, cranes.

Outlines, rows and heights of the big things are measured; which insulator hangs where is typical for a 161 kV yard and
not surveyed.
"""
import numpy as np

from . import plan
from .kit import BLACK, C, DARK, GALV, LOUVRE, PANEL, RIBBED, fillet, rail, xbrace
from arch import ccw, up
from mesh_format import GLASS, MATTE, PAINT

G = dict(color=C["steel_galv"], mat=GALV)
PORCELAIN = (128, 84, 70)
GREY_INS = (150, 156, 160)


def insulator(b, p, h, r=0.14, color=GREY_INS, sides=6, sheds=5):
    """Post insulator standing at (x, y, z)."""
    y = np.linspace(0, h, sheds * 2)
    b.lathe([(r if k % 2 else r * 0.55, v) for k, v in enumerate(y)], center=p, sides=sides, color=color, mat=PAINT)


def aframe(b, a, c, y, h, legs=2.6, color=None, coarse=False):
    """Dead-end structure: two A-shaped columns at a and c, a beam between them, masts on top."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = (c - a) / np.linalg.norm(c - a)
    o = np.array([t[1], -t[0]])
    kw = G if color is None else dict(color=color, mat=GALV)
    for p in (a, c):
        for s in (-1, 1):
            b.beam(up(p + o * s * legs / 2, y), up(p + o * s * 0.16, y + h), 0.26, 0.26, up=(1, 0, 0.01), **kw)
        if not coarse:
            for k in (0.3, 0.55, 0.78):
                w = legs / 2 * (1 - k) + 0.16 * k
                b.beam(up(p - o * w, y + h * k), up(p + o * w, y + h * k), 0.14, 0.14, **kw)
        b.beam(up(p, y + h), up(p, y + h + 4.2), 0.12, 0.12, up=(1, 0, 0.01), **kw)
    for dy in (0.0, -0.9):
        b.beam(up(a, y + h * 0.94 + dy), up(c, y + h * 0.94 + dy), 0.24, 0.2, **kw)
    if not coarse:
        L = np.linalg.norm(c - a)
        n = max(3, int(L / 1.6))
        for k in range(n):
            p, q = a + (c - a) * k / n, a + (c - a) * (k + 1) / n
            b.beam(up(p, y + h * 0.94 - (0.9 if k % 2 else 0)), up(q, y + h * 0.94 - (0 if k % 2 else 0.9)), 0.08, 0.08, **kw)


def mast(b, p, y, h, r=0.22):
    b.tube([up(p, y), up(p, y + h * 0.55), up(p, y + h)], [r, r * 0.62, 0.05], sides=6, caps=False, **G)


def bus_run(b, fine, a, c, y, h, gap=2.6, supports=5, phases=3):
    """Rigid three-phase bus: aluminium tubes on insulators on steel posts."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = (c - a) / np.linalg.norm(c - a)
    o = np.array([t[1], -t[0]])
    for k in range(phases):
        s = (k - (phases - 1) / 2) * gap
        b.beam(up(a + o * s, y + h), up(c + o * s, y + h), 0.13, 0.13, color=(196, 200, 202), mat=GALV)
    for i in range(supports):
        p = a + (c - a) * (i + 0.5) / supports
        w = (phases - 1) / 2 * gap + 0.4
        hh = h - 1.6
        for s in (-w * 0.72, w * 0.72):
            b.beam(up(p + o * s, y), up(p + o * s, y + hh), 0.2, 0.2, up=(1, 0, 0.01), **G)
        b.beam(up(p - o * w, y + hh), up(p + o * w, y + hh), 0.22, 0.18, **G)
        for k in range(phases):
            s = (k - (phases - 1) / 2) * gap
            insulator(fine, up(p + o * s, y + hh + 0.09), 1.45)


def breaker(b, p, turn, y):
    """Dead-tank breaker: three horizontal tanks on a frame, six slanted bushings."""
    a = np.radians(turn)
    u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    p = np.asarray(p, float)
    for k in (-1.7, 0, 1.7):
        q = p + v * k
        b.tube([up(q - u * 1.1, y + 2.5), up(q + u * 1.1, y + 2.5)], 0.42, sides=9, color=(170, 176, 178), mat=PAINT)
        for s in (-1, 1):
            m, e = q + u * s * 0.75, q + u * s * 1.7
            n = 8
            b.tube([up(m + (e - m) * i / (n - 1), y + 2.8 + 2.3 * i / (n - 1)) for i in range(n)], [0.19 if i % 2 else 0.1 for i in range(n)], sides=6, caps=False, color=GREY_INS, mat=PAINT)
            b.beam(up(q + u * s * 0.8, y), up(q + u * s * 0.8, y + 2.2), 0.12, 0.12, up=(1, 0, 0.01), **G)
    b.box(up(p + u * 1.9, y + 1.2), (1.0, 1.8, 0.8), yaw=-a, color=(188, 192, 192), mat=PAINT, skip=("-y",))


def switch(b, p, turn, y, h=5.2):
    """Three-pole disconnect switch on a two-legged stand."""
    a = np.radians(turn)
    u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    p = np.asarray(p, float)
    for s in (-1, 1):
        b.beam(up(p + v * s * 2.0, y), up(p + v * s * 2.0, y + h), 0.18, 0.18, up=(1, 0, 0.01), **G)
    for s in (-0.9, 0.9):
        b.beam(up(p - v * 3.1 + u * s, y + h), up(p + v * 3.1 + u * s, y + h), 0.16, 0.16, **G)
    for k in (-2.6, 0, 2.6):
        for s in (-1.0, 0.0, 1.0):
            insulator(b, up(p + v * k + u * s, y + h + 0.1), 1.25, 0.11, sides=5, sheds=4)
        b.beam(up(p + v * k - u * 1.0, y + h + 1.4), up(p + v * k + u * 1.1, y + h + 1.4), 0.07, 0.07, color=(200, 202, 202), mat=GALV)


def substation(b, fine, ring, y, turn=0.0, bays=3, h=14.0, seed=1, transformers=0, house=True, lines=1, masts=4, keep=()):
    """161 kV yard filling an outline: dead-end frames at the ends, bays of bus, switches and breakers between them."""
    from arch import Frame
    import shapely

    r = ccw(ring)
    c = r.mean(0)
    f = Frame(c[0], c[1], turn)
    q = np.array([[np.dot(p - c, f.u), np.dot(p - c, f.v)] for p in r])
    (u0, v0), (u1, v1) = np.percentile(q[:, 0], [15, 15])[:1].tolist() + np.percentile(q[:, 1], [15])[:1].tolist(), np.percentile(q[:, 0], [85])[:1].tolist() + np.percentile(q[:, 1], [85])[:1].tolist()
    u0, u1, v0, v1 = u0 + 5, u1 - 5, v0 + 6, v1 - 6
    clear = [shapely.Polygon(k) for k in keep]
    free = lambda u, v, d=2.5: all(k.distance(shapely.Point(f(u, v))) > d for k in clear)
    w = (u1 - u0) / bays
    for i in range(bays):
        u = u0 + w * (i + 0.5)
        half = min(w * 0.36, 6.5)
        for v in ((v0, v1) if lines > 1 else (v1,)):
            if free(u, v):
                aframe(b, f(u - half, v), f(u + half, v), y, h)
        vs = np.linspace(v0 + (7 if lines > 1 else 3), v1 - 7, 5)
        for k, v in enumerate(vs):
            if not free(u, v):
                continue
            if k % 2 == 0:
                switch(fine, f(u, v), turn + 90, y)
            else:
                breaker(fine, f(u, v), turn + 90, y)
        if free(u, (v0 + v1) / 2, 0.5):
            bus_run(b, fine, f(u, vs[0] - 2), f(u, vs[-1] + 2), y, 7.6, supports=4)
    for v in (v0 + (v1 - v0) * 0.36, v0 + (v1 - v0) * 0.70):
        bus_run(b, fine, f(u0, v), f(u1, v), y, 9.6, supports=max(3, int((u1 - u0) / 10)))
    for k in range(masts):
        p = f(u0 + (u1 - u0) * (0.12 + 0.76 * (k % 2)), v0 + (v1 - v0) * ((k // 2 + 0.5) / max(1, (masts + 1) // 2)))
        mast(b, p, y, 20.0)
    if house:
        p = f(u0 + 5, v0 + 2)
        b.box(up(p, y + 1.9), (13, 3.8, 5), yaw=-np.radians(turn), color=(206, 208, 202), mat=PANEL, skip=("-y",))
        b.box(up(p, y + 3.9), (13.5, 0.25, 5.5), yaw=-np.radians(turn), color=C["roof_sage"], mat=RIBBED)
        for s in (-4, 0, 4):
            fine.box(up(np.asarray(p) + f.u * s - f.v * 2.62, y + 2.2), (1.1, 1.2, 0.4), yaw=-np.radians(turn), color=(180, 184, 182), mat=LOUVRE)
    return f


def bus_duct(b, fine, path, y, h=7.0, width=2.5, tubes=4, color=None, step=9.0, frame=None, tube=0.15, base=None):
    """Overhead bus: parallel painted tubes on a steel frame, a post every `step` metres. base(p) gives the ground height."""
    color = color or C["bus_red"]
    p = np.asarray(path, float)
    q3 = np.array([up(a, y + h) for a in p])
    line = fillet(q3, 1.2, 3) if len(p) > 2 else q3
    flat = np.stack([line[:, 0], -line[:, 2]], 1)
    fkw = dict(color=frame or C["steel_galv"], mat=GALV if frame is None else PAINT)
    for k in range(tubes):
        o = plan.offset(flat, (k - (tubes - 1) / 2) * (width - 0.5) / max(1, tubes - 1))
        b.tube([up(a, y + h) for a in o], tube, sides=6, color=color, mat=PAINT)
    for s in (-width / 2, width / 2):
        o = plan.offset(flat, s)
        for a, c in zip(o, o[1:]):
            b.beam(up(a, y + h - 0.34), up(c, y + h - 0.34), 0.12, 0.26, **fkw)
    pts, dirs = plan.along(flat, step, 0.6, 0.6)
    for a, t in zip(pts, dirs):
        o = np.array([-t[1], t[0]])
        foot = (base(a) if base else y) - 0.3
        for s in (-width / 2 + 0.1, width / 2 - 0.1):
            b.beam(up(a + o * s, foot), up(a + o * s, y + h - 0.3), 0.2, 0.2, up=(1, 0, 0.01), **fkw)
        b.beam(up(a - o * (width / 2 + 0.1), y + h - 0.45), up(a + o * (width / 2 + 0.1), y + h - 0.45), 0.2, 0.24, **fkw)
        fine.box(up(a, foot + 0.35), (width + 0.7, 0.6, 0.9), yaw=float(np.arctan2(-o[1], o[0])), color=(160, 157, 148), skip=("-y",))
        fine.beam(up(a + o * (width / 2 - 0.1), foot + 1.0), up(a - o * (width / 2 - 0.1), y + h - 0.6), 0.09, 0.09, **fkw)
    pts, dirs = plan.along(flat, 1.5, 0.4, 0.4)
    for a, t in zip(pts, dirs):
        o = np.array([-t[1], t[0]])
        fine.beam(up(a - o * width / 2, y + h - 0.24), up(a + o * width / 2, y + h - 0.24), 0.07, 0.07, **fkw)
    return b


CABLES = ((214, 92, 50), (202, 74, 48), (222, 112, 66), (192, 66, 54), (210, 98, 58))  # orange jackets, weathered differently
BLACK_STEEL, LID, BRIGHT, PIER = (40, 42, 44), (116, 115, 120), (204, 208, 212), (158, 156, 150)
TRAYS = ((0.88, 1.86), (1.98, 2.96))  # inner and outer edge of the trays on one side of the walk, read across the photograph
WALK = 0.6  # half its width


def mitred(path, d):
    """A polyline moved sideways by d metres (positive to the left), its corners cut as two boards would meet."""
    p = np.asarray(path, float)
    t = np.diff(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    m = np.concatenate([n[:1], n[:-1] + n[1:], n[-1:]])
    m /= np.linalg.norm(m, axis=1, keepdims=True)
    near = np.concatenate([n[:1], n])
    return p + m * (d / np.maximum((m * near).sum(1), 0.3))[:, None]


def ribbon(b, path, ys, s0, s1, down=False, **kw):
    """Flat strip between two sideways offsets along a path, at the heights ys of its points; faces up unless `down`."""
    lo, hi = mitred(path, s0), mitred(path, s1)
    for i in range(len(lo) - 1):
        q = [up(lo[i], ys[i]), up(lo[i + 1], ys[i + 1]), up(hi[i + 1], ys[i + 1]), up(hi[i], ys[i])]
        b.flat(q[::-1] if down else q, [(0, 1, 2, 3)], **kw)


def curtain(b, path, ys, s, depth, out, **kw):
    """Upright strip hanging `depth` below the heights ys along a path moved by s; out: +1 faces left, -1 right."""
    o = mitred(path, s)
    for i in range(len(o) - 1):
        q = [up(o[i], ys[i] - depth), up(o[i + 1], ys[i + 1] - depth), up(o[i + 1], ys[i + 1]), up(o[i], ys[i])]
        b.flat(q[::-1] if out > 0 else q, [(0, 1, 2, 3)], **kw)


def cable_trays(b, fine, path, y, h, sides=(1, -1), walk=True, rise=0.0, rise_over=9.0, lidded=0.0, drop=0.0, step=10.67, base=None):
    """Cable bridge as photographed in September 2026: ladder trays full of orange cable, two on each side of a grated walk,
    on pairs of black posts every 35 feet.

    sides: which side of the walk carries trays (+1 left of the direction). rise: metres the last `rise_over` metres climb.
    lidded: metres from the start that lie under aluminium lids. drop: metres the trays hang down at the start."""
    p = np.asarray(path, float)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])

    def cut(at):
        nonlocal p, run
        if at <= run[0] + 0.05 or at >= run[-1] - 0.05 or np.abs(run - at).min() < 0.05:
            return
        k = int(np.searchsorted(run, at))
        q = p[k - 1] + (p[k] - p[k - 1]) * (at - run[k - 1]) / (run[k] - run[k - 1])
        p, run = np.insert(p, k, q, 0), np.insert(run, k, at)

    if rise:
        cut(run[-1] - rise_over)
    if lidded:
        cut(lidded)
    ys = y + h + rise * np.clip((run - (run[-1] - rise_over)) / rise_over, 0, 1) if rise else np.full(len(p), y + h, float)
    open_from = int(np.argmin(np.abs(run - lidded))) if lidded else 0
    flat = dict(color=BLACK_STEEL, mat=PAINT)
    for side in sides:
        for k, (a, c) in enumerate(TRAYS):
            lo, hi = sorted((side * a, side * c))
            w = (hi - lo - 0.08) / len(CABLES)
            q, qy = p[open_from:], ys[open_from:]
            for i in range(len(CABLES)):
                s0 = lo + 0.04 + w * i
                ribbon(b, q, qy + (0.05 if i % 2 else 0.02), s0 + 0.008, s0 + w - 0.008, color=CABLES[(i * 2 + k * 3 + (side > 0)) % len(CABLES)], mat=PAINT)
            ribbon(b, q, qy - 0.05, lo, hi, color=(34, 30, 30), ao=0.6)
            ribbon(b, p, ys - 0.1, lo, hi, down=True, color=(70, 72, 74), mat=PAINT, ao=0.7)
            for s, o in ((lo, -1), (hi, 1)):
                curtain(b, p, ys + 0.08, s, 0.18, o, color=(150, 154, 156), mat=GALV)
                curtain(fine, q, qy + 0.08, s, 0.12, -o, color=(150, 154, 156), mat=GALV)
            if lidded:
                q, qy = p[:open_from + 1], ys[:open_from + 1] + 0.12
                ribbon(b, q, qy, lo + 0.05, hi - 0.05, color=LID, mat=PAINT)
                for s in (lo, hi):
                    ribbon(b, q, qy + 0.02, s - 0.05, s + 0.05, color=BRIGHT, mat=GALV)
            if drop:
                # Down the gable: the cables face both ways, held by pale rungs
                t = (p[1] - p[0]) / run[1]
                n = np.array([-t[1], t[0]])
                m = p[0] - t * 0.12 + n * (lo + hi) / 2
                yaw = float(np.arctan2(-n[1], n[0]))
                for i in range(len(CABLES)):
                    b.box(up(m + n * (i - 2) * w, ys[0] - drop / 2 + 0.1), (w - 0.016, drop, 0.09), yaw=yaw, color=CABLES[(i * 2 + k * 3) % len(CABLES)], mat=PAINT, skip=("+y", "-y"))
                for j in (-1, 1):
                    b.box(up(m + n * j * (hi - lo) / 2, ys[0] - drop / 2 + 0.1), (0.05, drop, 0.16), yaw=yaw, color=BRIGHT, mat=GALV, skip=("-y",))
                for v in np.arange(0.5, drop, 0.55):
                    fine.box(up(m, ys[0] - v), (hi - lo, 0.05, 0.14), yaw=yaw, color=BRIGHT, mat=GALV)
    if walk:
        ribbon(b, p, ys - 0.02, -WALK, WALK, color=(66, 70, 72), mat=GALV, ao=0.8)
        ribbon(b, p, ys - 0.06, -WALK, WALK, down=True, color=(58, 61, 63), mat=GALV, ao=0.7)
        for s in (-WALK, WALK):
            ribbon(b, p, ys + 0.03, s - 0.04, s + 0.04, color=(150, 154, 156), mat=GALV)
    lo, hi = (TRAYS[1][1] if -1 in sides else WALK + 0.1) * -1, TRAYS[1][1] if 1 in sides else WALK + 0.1
    if walk and len(sides) == 1:
        # The walk lies on the outside here and needs its railing
        s = lo if 1 in sides else hi
        for v in (0.55, 1.1):
            curtain(fine, p, ys + v + 0.025, s, 0.05, 1, color=(150, 154, 156), mat=GALV)
            curtain(fine, p, ys + v + 0.025, s, 0.05, -1, color=(150, 154, 156), mat=GALV)
    if sides == (1,):
        lo = TRAYS[0][0] - 0.1
    if sides == (-1,):
        hi = -TRAYS[0][0] + 0.1
    for s, o in ((lo + 0.1, -1), (hi - 0.1, 1)):
        curtain(b, p, ys - 0.1, s, 0.5, o, **flat)
        curtain(fine, p, ys - 0.1, s, 0.5, -o, **flat)
    heights = lambda s: float(np.interp(s, run, ys))
    pts, dirs = plan.along(p, step, 1.0, 1.0)
    n = len(pts)
    for i, (a, t) in enumerate(zip(pts, dirs)):
        o = np.array([-t[1], t[0]])
        top = heights(1.0 + (run[-1] - 2.0) * i / max(1, n - 1)) - 0.5
        foot = base(a) if base else y
        for s in (lo + 0.25, hi - 0.25):
            b.beam(up(a + o * s, foot + 1.4), up(a + o * s, top), 0.36, 0.36, up=(1, 0, 0.01), **flat)
            b.box(up(a + o * s, foot + 0.6), (1.0, 2.0, 1.0), yaw=float(np.arctan2(-o[1], o[0])), color=PIER, skip=("-y",))
        b.beam(up(a + o * (lo - 0.1), top), up(a + o * (hi + 0.1), top), 0.26, 0.36, **flat)
    # Rungs of the walk and pale straps over the cables
    pts, dirs = plan.along(p, 0.9, 0.3, 0.3)
    for i, (a, t) in enumerate(zip(pts, dirs)):
        o = np.array([-t[1], t[0]])
        at = heights(0.3 + (run[-1] - 0.6) * i / max(1, len(pts) - 1))
        if walk:
            fine.beam(up(a - o * WALK, at + 0.01), up(a + o * WALK, at + 0.01), 0.05, 0.05, color=(132, 136, 138), mat=GALV)
            if len(sides) == 1 and i % 2 == 0:
                q = a + o * (lo if 1 in sides else hi)
                fine.beam(up(q, at), up(q, at + 1.12), 0.05, 0.05, up=(1, 0, 0.01), color=(150, 154, 156), mat=GALV)
        if i % 2 == 0 and 0.3 + 0.9 * i > lidded:
            for side in sides:
                fine.beam(up(a + o * side * TRAYS[0][0], at + 0.08), up(a + o * side * TRAYS[1][1], at + 0.08), 0.06, 0.03, color=(196, 192, 188), mat=PAINT)
    return b


def pipe_rack(b, fine, path, y, h=5.0, width=3.0, pipes=((-0.8, 0.45), (0.3, 0.45), (1.1, 0.25)), step=6.0, color=None, frame=None, tiers=1, base=None):
    """Big water mains on a steel rack. pipes: (offset across, radius)."""
    p = np.asarray(path, float)
    line = fillet(np.array([up(a, y + h) for a in p]), 1.6, 3) if len(p) > 2 else np.array([up(a, y + h) for a in p])
    flat = np.stack([line[:, 0], -line[:, 2]], 1)
    fkw = dict(color=frame or C["steel_painted_bluegrey"], mat=PAINT)
    for s, r in pipes:
        o = plan.offset(flat, s)
        b.tube([up(a, y + h + r) for a in o], r, sides=9, color=color or C["pipe_black"], mat=PAINT)
    pts, dirs = plan.along(flat, step, 0.5, 0.5)
    for a, t in zip(pts, dirs):
        o = np.array([-t[1], t[0]])
        foot = (base(a) if base else y) - 0.3
        for s in (-width / 2, width / 2):
            b.beam(up(a + o * s, foot), up(a + o * s, y + h), 0.24, 0.24, up=(1, 0, 0.01), **fkw)
        b.beam(up(a - o * (width / 2 + 0.2), y + h - 0.14), up(a + o * (width / 2 + 0.2), y + h - 0.14), 0.24, 0.28, **fkw)
        if tiers > 1:
            b.beam(up(a - o * (width / 2 + 0.2), y + h * 0.55), up(a + o * (width / 2 + 0.2), y + h * 0.55), 0.2, 0.24, **fkw)
    return b


def cooler_frame(b, fine, ring, y, deck_y, casing_y, turn=0.0, bay=(8.3, 7.5), leg=0.36, color=None, headers=3, rails=True, stair=None, ground=None, brace_every=2):
    """What carries a dry cooler: a grid of braced columns, beams under the deck, black headers, a railed walkway round it."""
    from arch import Frame

    color = color or C["steel_painted_bluegrey"]
    kw = dict(color=color, mat=PAINT)
    r = ccw(ring)
    c = r.mean(0)
    f = Frame(c[0], c[1], turn)
    q = np.array([[np.dot(p - c, f.u), np.dot(p - c, f.v)] for p in r])
    (u0, v0), (u1, v1) = q.min(0), q.max(0)
    nu, nv = max(1, int(round((u1 - u0) / bay[0]))), max(1, int(round((v1 - v0) / bay[1])))
    us, vs = np.linspace(u0 + 0.3, u1 - 0.3, nu + 1), np.linspace(v0 + 0.3, v1 - 0.3, nv + 1)
    foot = lambda p: (ground(p) if ground else y) - 0.3
    for i, u in enumerate(us):
        for j, v in enumerate(vs):
            p = f(u, v)
            b.beam(up(p, foot(p)), up(p, deck_y), leg, leg, up=(1, 0, 0.01), **kw)
            fine.box(up(p, foot(p) + 0.45), (0.9, 0.7, 0.9), yaw=f.heading, color=(168, 165, 156), skip=("-y",))
    for u in us:
        b.beam(f.at(u, v0, deck_y - 0.3), f.at(u, v1, deck_y - 0.3), 0.26, 0.5, **kw)
    for v in vs:
        b.beam(f.at(u0, v, deck_y - 0.32), f.at(u1, v, deck_y - 0.32), 0.26, 0.5, **kw)
    ym = y + (deck_y - y) * 0.52
    for j, v in enumerate(vs):
        edge = j in (0, len(vs) - 1)
        for i in range(nu):
            if i % brace_every == 0:
                m = b if edge else fine
                xbrace(m, f(us[i], v), f(us[i + 1], v), y + 0.4, deck_y - 0.6, 0.15, **kw)
            if edge:
                b.beam(f.at(us[i], v, ym), f.at(us[i + 1], v, ym), 0.18, 0.2, **kw)
    for i in (0, nu):
        for j in range(nv):
            if j % brace_every == 0:
                xbrace(b, f(us[i], vs[j]), f(us[i], vs[j + 1]), y + 0.4, deck_y - 0.6, 0.15, **kw)
    for k in range(headers):
        v = v0 + (v1 - v0) * (k + 0.5) / headers
        for s in (-0.7, 0.7):
            b.tube([f.at(u0 + 0.8, v + s, deck_y - 1.5), f.at(u1 - 0.8, v + s, deck_y - 1.5)], 0.45, sides=8, color=C["pipe_black"], mat=PAINT)
        for u in us[1:-1:2]:
            for s in (-0.7, 0.7):
                fine.tube([f.at(u + 0.8, v + s, deck_y - 1.4), f.at(u + 0.8, v + s, deck_y + 0.2)], 0.2, sides=6, color=C["pipe_black"], mat=PAINT)
        e = f(u0 + 0.8, v - 0.7)
        b.tube([up(e, deck_y - 1.5), up(e, foot(e))], 0.45, sides=8, color=C["pipe_black"], mat=PAINT)
    if rails:
        w = 1.2
        for (a0, b0), (a1, b1) in (((u0 - w, v0 - w), (u1 + w, v0 - w)), ((u1 + w, v0 - w), (u1 + w, v1 + w)), ((u1 + w, v1 + w), (u0 - w, v1 + w)), ((u0 - w, v1 + w), (u0 - w, v0 - w))):
            rail(fine, [(*f(a0, b0), casing_y), (*f(a1, b1), casing_y)], color=C["stair_yellow"] if stair == "yellow" else None)
        import shapely
        from .kit import deck

        ring2 = shapely.Polygon(f.rect(u0 - w, v0 - w, u1 + w, v1 + w), [f.rect(u0, v0, u1, v1)[::-1]])
        deck(b, ring2, casing_y, turn, color=(122, 126, 126), mat=GALV)
        for (a0, b0), (a1, b1) in (((u0 - w, v0 - w), (u1 + w, v0 - w)), ((u1 + w, v0 - w), (u1 + w, v1 + w)), ((u1 + w, v1 + w), (u0 - w, v1 + w)), ((u0 - w, v1 + w), (u0 - w, v0 - w))):
            b.beam(f.at(a0, b0, casing_y - 0.14), f.at(a1, b1, casing_y - 0.14), 0.12, 0.28, **kw)
    return f, (u0, v0, u1, v1)


def extruded(b, at, side, x0, x1, **kw):
    """Convex side outline [(forward, height)...] drawn out between two distances to the right; at(forward, right, height) gives the point."""
    n = len(side)
    v = np.array([at(f, x, h) for x in (x0, x1) for f, h in side])
    mid, faces = v.mean(0), []
    for q in [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]:
        m = v[list(q)]
        faces.append(q if np.cross(m[1] - m[0], m[2] - m[0]) @ (m.mean(0) - mid) > 0 else q[::-1])
    b.flat(v, faces, **kw)


def crane(b, p, heading, y, boom=35.0, angle=64.0, color=None):
    """Crawler crane with a lattice boom."""
    color = color or C["stair_yellow"]
    p = np.asarray(p, float)
    a = np.radians(heading)
    d, s = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    on = lambda f, r, h: up(p + d * f + s * r, y + h)
    dull, tone = tuple(int(c * 0.82) for c in color), dict(color=color, mat=PAINT)
    # Two tracks with their rollers and frames
    belt = [(-3.35, 0.02), (3.35, 0.02), (3.8, 0.3), (3.9, 0.62), (3.75, 0.96), (3.35, 1.18), (-3.35, 1.18), (-3.75, 0.96), (-3.9, 0.62), (-3.8, 0.3)]
    for k in (-1, 1):
        extruded(b, on, belt, k * 1.95, k * 2.85, color=(46, 45, 44), mat=MATTE)
        extruded(b, on, [(-2.9, 0.42), (2.9, 0.42), (2.9, 0.86), (-2.9, 0.86)], k * 2.85, k * 2.92, color=dull, mat=PAINT)
        for f in (-3.3, 3.3):
            b.tube([on(f, k * 2.85, 0.62), on(f, k * 2.95, 0.62)], 0.4, sides=10, color=(84, 82, 78), mat=PAINT)
    extruded(b, on, [(-1.5, 0.5), (1.5, 0.5), (1.5, 1.25), (-1.5, 1.25)], -1.95, 1.95, color=DARK, mat=PAINT)
    b.lathe([(1.25, 1.2), (1.25, 1.62)], center=up(p, y), sides=16, color=DARK, mat=PAINT)
    # Upper works: deck, engine house with louvres, drums of rope, slabs of counterweight, the cab in front on the right
    extruded(b, on, [(-5.0, 1.6), (3.0, 1.6), (3.0, 1.95), (-5.0, 1.95)], -1.5, 1.5, color=DARK, mat=PAINT)
    extruded(b, on, [(-4.7, 1.95), (-1.5, 1.95), (-1.5, 3.95), (-1.8, 4.1), (-4.4, 4.1), (-4.7, 3.9)], -1.6, 1.6, **tone)
    for k in (-1, 1):
        extruded(b, on, [(-4.2, 2.4), (-2.1, 2.4), (-2.1, 3.6), (-4.2, 3.6)], k * 1.6, k * 1.63, color=(60, 62, 62), mat=LOUVRE)
        extruded(b, on, [(-1.3, 1.95), (1.0, 1.95), (0.6, 2.9), (-1.0, 2.9)], k * 0.95, k * 1.05, **tone)
    for f in (-0.75, 0.45):
        b.tube([on(f, -0.94, 2.45), on(f, 0.94, 2.45)], 0.42, sides=12, color=(70, 66, 60), mat=GALV)
    for k in range(4):
        extruded(b, on, [(-6.3, 1.75 + 0.55 * k), (-4.85, 1.75 + 0.55 * k), (-4.85, 2.26 + 0.55 * k), (-6.3, 2.26 + 0.55 * k)], -2.1 + 0.12 * k, 2.1 - 0.12 * k, color=(66, 68, 70), mat=PAINT)
    extruded(b, on, [(1.0, 1.75), (3.0, 1.75), (3.25, 2.5), (2.75, 3.95), (1.0, 3.95)], 1.55, 2.6, **tone)
    extruded(b, on, [(1.25, 2.45), (3.14, 2.45), (3.19, 2.55), (2.76, 3.78), (1.25, 3.78)], 1.53, 2.62, color=(20, 24, 28), mat=GLASS)
    extruded(b, on, [(3.02, 2.02), (3.29, 2.52), (2.82, 3.8), (2.6, 3.8)], 1.66, 2.49, color=(20, 24, 28), mat=GLASS)
    e = np.radians(angle)
    foot, tip = p + d * 1.6, p + d * (1.6 + boom * np.cos(e))
    y0, y1 = y + 2.4, y + 2.4 + boom * np.sin(e)
    n = 14
    at = lambda k, i, j: np.array(up(foot + (tip - foot) * k + s * i * w(k), y0 + (y1 - y0) * k)) + np.array([0, j * w(k) * np.cos(e), 0]) + np.array([-d[0], 0, d[1]]) * j * w(k) * np.sin(e)
    w = lambda k: 0.75 * min(1.0, 0.25 + k * 6, 0.25 + (1 - k) * 6)
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        for k0, k1 in ((0, 0.13), (0.13, 0.87), (0.87, 1.0)):
            b.beam(at(k0, i, j), at(k1, i, j), 0.12, 0.12, color=color, mat=PAINT)
    for k in range(n):
        k0, k1 = k / n, (k + 1) / n
        for (i0, j0), (i1, j1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            m0, m1 = ((i0, j0), (i1, j1)) if k % 2 else ((i1, j1), (i0, j0))
            b.beam(at(k0, *m0), at(k1, *m1), 0.06, 0.06, color=color, mat=PAINT)
    back = p - d * 4.2
    b.beam(up(tip, y1), up(back, y + 8.5), 0.05, 0.05, color=BLACK)
    b.beam(up(back, y + 8.5), up(p - d * 4.4, y + 3.6), 0.14, 0.14, color=color, mat=PAINT)
    b.beam(up(p - d * 0.6, y + 3.9), up(back, y + 8.5), 0.14, 0.14, color=color, mat=PAINT)
    b.beam(up(tip, y1), up(tip, y + 8.0), 0.04, 0.04, color=BLACK, up=(1, 0, 0.01))
    b.box(up(tip, y + 7.6), (0.5, 0.9, 0.5), color=C["stair_yellow"], mat=PAINT)
    return b
