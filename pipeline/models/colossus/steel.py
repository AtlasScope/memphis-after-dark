"""Open steelwork: substations, bus ducts, pipe racks, frames of the dry coolers, pylons, cranes.

Outlines, rows and heights of the big things are measured; which insulator hangs where is typical for a 161 kV yard and
not surveyed.
"""
import numpy as np

from . import plan
from .kit import BLACK, C, DARK, GALV, LOUVRE, PANEL, RIBBED, fillet, rail, xbrace
from arch import ccw, up
from mesh_format import MATTE, PAINT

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


def bus_duct(b, fine, path, y, h=7.0, width=2.5, tubes=4, color=None, step=9.0, tray=False, frame=None, tube=0.15, base=None):
    """Overhead bus: parallel painted tubes on a steel frame, a post every `step` metres. base(p) gives the ground height."""
    color = color or C["bus_red"]
    p = np.asarray(path, float)
    q3 = np.array([up(a, y + h) for a in p])
    line = fillet(q3, 1.2, 3) if len(p) > 2 else q3
    flat = np.stack([line[:, 0], -line[:, 2]], 1)
    fkw = dict(color=frame or C["steel_galv"], mat=GALV if frame is None else PAINT)
    at = [(k - (tubes - 1) / 2) * (width - 0.5) / max(1, tubes - 1) for k in range(tubes)]
    if tray:
        at = [s for s in at if abs(s) > width * 0.12]
    for s in at:
        o = plan.offset(flat, s)
        b.tube([up(a, y + h) for a in o], tube, sides=6, color=color, mat=PAINT)
    if tray:
        for a, c in zip(flat, flat[1:]):
            b.beam(up(a, y + h - 0.02), up(c, y + h - 0.02), width * 0.26, 0.16, color=(52, 54, 56), mat=PAINT)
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


def crane(b, p, heading, y, boom=35.0, angle=64.0, color=None):
    """Crawler crane with a lattice boom."""
    color = color or C["stair_yellow"]
    p = np.asarray(p, float)
    a = np.radians(heading)
    d, s = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    for k in (-1, 1):
        q = p + s * k * 2.4
        b.box(up(q, y + 0.6), (0.9, 1.2, 7.4), yaw=a, color=(44, 44, 46), mat=MATTE, skip=("-y",))
    b.box(up(p, y + 1.5), (3.6, 0.7, 3.6), yaw=a, color=DARK, mat=PAINT)
    b.box(up(p - d * 1.6, y + 2.9), (3.3, 2.1, 6.4), yaw=a, color=color, mat=PAINT)
    b.box(up(p - d * 4.9, y + 2.7), (3.9, 1.7, 1.5), yaw=a, color=(56, 58, 60), mat=PAINT)
    b.box(up(p + d * 2.2 + s * 1.5, y + 3.0), (1.0, 2.0, 2.1), yaw=a, color=(36, 46, 52), mat=PAINT)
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
