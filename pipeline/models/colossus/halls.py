"""Big sheds: walls, sloping roofs, trims, docks, offices, tents and what stands on their roofs."""
import numpy as np
import shapely

from .kit import (BLACK, C, FABRIC, LOUVRE, MEMBRANE, PANEL, RIBBED, deck, quad)
from arch import ccw, grow, sweep, up
from mesh_format import LAMP, MATTE, PAINT, WITH_LAMPS

FOOT = lambda y0, k=0.62, h=3.5: (lambda p: np.clip(k + (1 - k) * (p[:, 1] - y0) / h, k, 1))


def shade(rgb, k):
    return tuple(int(min(255, c * k)) for c in rgb)


def ridged(b, f, u0, v0, u1, v1, base, line, wall=None, wall_mat=PANEL, roof=None, roof_mat=MEMBRANE, trim=None, deep=2.0, skip="", trim_h=0.34, out=0.12):
    """Shed over a rectangle of frame f whose roof height changes along u: line = [(u, height above base)...]."""
    wall, roof = wall or C["wall_cream_metal"], roof or C["roof_cream"]
    trim = trim or shade(wall, 0.92)
    lu, lh = np.array([p[0] for p in line], float), np.array([p[1] for p in line], float)
    us = [u0, *[u for u in lu if u0 + 0.5 < u < u1 - 0.5], u1]
    h = [float(np.interp(u, lu, lh)) + base for u in us]
    y0 = base - deep
    kw = dict(color=wall, mat=wall_mat, ao=FOOT(base))
    for name, u, y, order in (("w", u0, h[0], 1), ("e", u1, h[-1], -1)):
        if name in skip:
            continue
        a, c = (f(u, v1), f(u, v0)) if order > 0 else (f(u, v0), f(u, v1))
        b.wall((a[0], -a[1]), (c[0], -c[1]), y0, y, **kw)
    for name, v, s in (("s", v0, 1), ("n", v1, -1)):
        if name in skip:
            continue
        pts = [(u, y) for u, y in zip(us, h)] if s > 0 else [(u, y) for u, y in zip(us, h)][::-1]
        L0 = pts[0][0]
        for (ua, ya), (ub, yb) in zip(pts, pts[1:]):
            q = [up(f(ua, v), y0), up(f(ub, v), y0), up(f(ub, v), yb), up(f(ua, v), ya)]
            n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))
            n /= np.linalg.norm(n)
            b.add(q, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(abs(ua - L0), 0), (abs(ub - L0), 0), (abs(ub - L0), yb - y0), (abs(ua - L0), ya - y0)], **kw)
    for (ua, ya), (ub, yb) in zip(zip(us, h), list(zip(us, h))[1:]):
        q = [up(f(ua, v0), ya), up(f(ub, v0), yb), up(f(ub, v1), yb), up(f(ua, v1), ya)]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))
        n /= np.linalg.norm(n)
        b.add(q, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(ua - u0, 0), (ub - u0, 0), (ub - u0, v1 - v0), (ua - u0, v1 - v0)], color=roof, mat=roof_mat)
    # Trim along every edge, a hand's breadth above the roof
    edge = [(u, v0, y) for u, y in zip(us, h)] + [(u, v1, y) for u, y in zip(us[::-1], h[::-1])]
    o = {(u, v): f(u + (out if u == u1 else -out if u == u0 else 0), v + (out if v == v1 else -out)) for u, v, _ in edge}
    i = {(u, v): f(u - (0.25 if u == u1 else -0.25 if u == u0 else 0), v - (0.25 if v == v1 else -0.25)) for u, v, _ in edge}
    for (ua, va, ya), (ub, vb, yb) in zip(edge, edge[1:] + edge[:1]):
        a, c, ia, ic = o[ua, va], o[ub, vb], i[ua, va], i[ub, vb]
        b.flat([up(a, ya - trim_h), up(c, yb - trim_h), up(c, yb + 0.1), up(a, ya + 0.1)], [(0, 1, 2, 3)], color=trim, mat=PAINT)
        b.flat([up(a, ya + 0.1), up(c, yb + 0.1), up(ic, yb + 0.1), up(ia, ya + 0.1)], [(0, 1, 2, 3)], color=trim, mat=PAINT)
        b.flat([up(ic, yb), up(ia, ya), up(ia, ya + 0.1), up(ic, yb + 0.1)], [(0, 1, 2, 3)], color=trim, mat=PAINT)
    return lambda u: float(np.interp(u, lu, lh)) + base


def flat_hall(b, ring, base, h, wall=None, wall_mat=PANEL, roof=None, roof_mat=MEMBRANE, turn=0.0, parapet=0.0, trim=None, deep=2.0, holes=(), trim_h=0.4, foot=True):
    """Shed with a level roof over any outline. parapet: height of the wall above the roof."""
    r = ccw(ring)
    wall, roof = wall or C["wall_cream_metal"], roof or C["roof_white"]
    top = base + h
    for p, q in zip(r, np.roll(r, -1, 0)):
        b.wall((p[0], -p[1]), (q[0], -q[1]), base - deep, top + parapet, color=wall, mat=wall_mat, ao=FOOT(base) if foot else 1.0)
    inner = grow(r, -0.3) if parapet else r
    deck(b, shapely.Polygon(inner, [ccw(k)[::-1] for k in holes]), top, turn, color=roof, mat=roof_mat, ao=0.95 if parapet else 1.0)
    if parapet:
        for p, q in zip(inner, np.roll(inner, -1, 0)):
            b.wall((q[0], -q[1]), (p[0], -p[1]), top, top + parapet, color=shade(wall, 0.95), mat=PAINT, ao=0.85)
    t = trim or shade(wall, 0.9)
    sweep(b, r, [(0.0, -trim_h), (0.08, -trim_h), (0.08, 0.05), (-0.34, 0.05), (-0.34, 0.0)] if parapet else [(0, -trim_h), (0.12, -trim_h), (0.12, 0.08), (-0.25, 0.08), (-0.25, 0.0)], top + parapet, color=t, mat=PAINT)
    return top


def on_wall(b, p, t, w, y0, y1, out=0.03, **kw):
    """Panel w metres wide centred at (east, north) p on a wall that runs along the unit vector t, seen left to right."""
    p, t = np.asarray(p, float), np.asarray(t, float)
    a, c = p - t * w / 2, p + t * w / 2
    return quad(b, (a[0], -a[1]), (c[0], -c[1]), y0, y1, out=out, **kw)


def dock(b, fine, p, t, sill, door=(2.6, 3.0), shelter=(3.8, 3.6), color=None, open_door=False):
    """Truck dock with a black foam shelter standing off the wall. t: direction along the wall, left to right from outside."""
    p, t = np.asarray(p, float), np.asarray(t, float)
    o = np.array([t[1], -t[0]])
    w, h = shelter
    yaw = float(np.arctan2(-t[1], t[0]))
    y = sill - 0.15
    for s in (-1, 1):
        b.box(up(p + t * s * (w / 2 - 0.3) + o * 0.3, y + h / 2), (0.6, h, 0.6), yaw=yaw, color=(24, 25, 27), mat=MATTE)
    b.box(up(p + o * 0.36, y + h - 0.3), (w, 0.6, 0.72), yaw=yaw, color=(28, 29, 31), mat=MATTE)
    on_wall(b, p, t, w - 1.1, sill, y + h - 0.5, out=0.05, color=color or (188, 190, 188), mat=RIBBED, ao=0.7)
    if fine is not None:
        for s in (-1, 1):
            fine.box(up(p + t * s * 1.1 + o * 0.12, sill - 0.35), (0.25, 0.5, 0.24), yaw=yaw, color=BLACK)
        fine.box(up(p + o * 0.10, sill - 0.12), (2.0, 0.22, 0.18), yaw=yaw, color=C["stair_yellow"], mat=PAINT)
    return b


def door(b, p, t, y, w=1.1, h=2.2, color=(120, 124, 126), light=True):
    """Steel door with a small canopy lamp over it."""
    on_wall(b, p, t, w + 0.16, y, y + h + 0.08, out=0.02, color=shade(color, 0.7), mat=PAINT)
    on_wall(b, p, t, w, y, y + h, out=0.035, color=color, mat=PAINT)
    if light:
        wallpack(b, p, t, y + h + 0.7)
    return b


WALL_LAMPS = []  # (builder, (east, north), direction it faces, height) of every lamp modelled on a wall, for lamps.py


def wallpack(b, p, t, y, kcd=9.0, size=(0.42, 0.24), tint=(236, 242, 255)):
    """Lamp on a wall: the light on the ground and the glare are separate, see lamps.py."""
    p, t = np.asarray(p, float), np.asarray(t, float)
    o = np.array([t[1], -t[0]])
    WALL_LAMPS.append((b, p + o * 0.3, o, y))
    yaw = float(np.arctan2(-t[1], t[0]))
    b.box(up(p + o * 0.12, y), (size[0], size[1], 0.24), yaw=yaw, color=(60, 62, 64), mat=PAINT)
    q = p + o * 0.245
    on_wall(b, q, t, size[0] * 0.86, y - size[1] * 0.42, y + size[1] * 0.3, out=0.0, color=tint, mat=LAMP, light=kcd, prog=WITH_LAMPS)
    return b


def roof_unit(b, fine, c, size, yaw, y, color=(112, 106, 96), louvre=True):
    """Air handler on a roof: dark box on a curb, lighter lid, louvred ends."""
    sx, sz, h = size
    b.box(up(c, y + h / 2 + 0.1), (sx, h, sz), yaw=yaw, skip=("-y",), color=color, mat=PAINT, ao=lambda p: np.clip(0.6 + 0.4 * (p[:, 1] - y) / 1.0, 0, 1))
    if fine is None:
        return b
    ca, sa = np.cos(yaw), np.sin(yaw)
    at = lambda x, z, dy: (c[0] + x * ca - z * sa, y + dy, -c[1] + x * sa + z * ca)
    fine.box(at(0, 0, h + 0.14), (sx + 0.12, 0.08, sz + 0.12), yaw=yaw, color=shade(color, 1.18), mat=PAINT)
    if sx > 4:
        fine.box(at(sx * 0.5 + 0.45, 0, h * 0.62), (0.9, h * 0.55, sz * 0.8), yaw=yaw, color=shade(color, 0.9), mat=PAINT)
        for s in (-1, 1):
            fine.box(at(-sx * 0.2, s * (sz / 2 + 0.02), h * 0.55), (sx * 0.36, h * 0.6, 0.05), yaw=yaw, color=(52, 54, 54), mat=LOUVRE)
        for k in (0, 1):
            fine.lathe([(0.55, 0), (0.55, 0.22), (0.47, 0.22), (0.46, 0.04), (0.01, 0.04)], center=at(sx * (0.12 + 0.2 * k), 0, h + 0.18), sides=10, color=(64, 66, 66), mat=PAINT)
    return b


def barrel_tent(b, ring, y, h, color=None, bays=None, open_end=None, wall=1.6, long=None, fine=None):
    """Fabric hall with a round roof along its longer side (or the side number `long`)."""
    color = color or C["tent_tan"]
    r = ccw(ring)
    e = np.linalg.norm(r[1] - r[0]), np.linalg.norm(r[2] - r[1])
    if (e[0] < e[1]) if long is None else long == 1:
        r = np.roll(r, -1, 0)
    t = (r[1] - r[0]) / np.linalg.norm(r[1] - r[0])
    L, W = float(np.linalg.norm(r[1] - r[0])), float(np.linalg.norm(r[3] - r[0]))
    s = (r[3] - r[0]) / W
    n, m = bays or max(3, int(round(L / 4.6))), 9
    a = np.linspace(0, np.pi, m + 1)
    prof = [(0.0, 0.0), *[(W / 2 - W / 2 * np.cos(k), wall + (h - wall) * np.sin(k) ** 0.85) for k in a], (W, 0.0)]
    cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))])
    ends = [(r[0], 0.0), (r[0] + t * L, L)]
    for (x0, y0), (x1, y1), c0, c1 in zip(prof, prof[1:], cum, cum[1:]):
        nn = np.array([-(y1 - y0), (x1 - x0)]) / np.hypot(x1 - x0, y1 - y0)
        q, uv = [], []
        for (p, l), (x, yy, c) in ((ends[0], (x0, y0, c0)), (ends[0], (x1, y1, c1)), (ends[1], (x1, y1, c1)), (ends[1], (x0, y0, c0))):
            g = p + s * x
            q.append(up(g, y + yy))
            uv.append((l, c))
        normal = np.array([s[0] * nn[0], nn[1], -s[1] * nn[0]])
        tri = [(0, 1, 2), (0, 2, 3)] if np.dot(np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])), normal) > 0 else [(0, 2, 1), (0, 3, 2)]
        b.add(q, np.tile(normal, (4, 1)), tri, uv=uv, color=color, mat=FABRIC, ao=lambda p: np.clip(0.7 + 0.3 * (p[:, 1] - y) / 2, 0, 1))
    for k, (p, d) in enumerate(((ends[0][0], -t), (ends[1][0], t))):
        ringp = [up(p + s * x, y + yy) for x, yy in prof]
        nn = np.array([d[0], 0, -d[1]])
        order = tuple(range(len(ringp)))
        if np.dot(np.cross(np.subtract(ringp[2], ringp[0]), np.subtract(ringp[5], ringp[0])), nn) < 0:
            order = order[::-1]
        b.flat(ringp, [order], color=shade(color, 0.96), mat=FABRIC)
        dw = min(W * 0.34, 5.5)
        m0 = p + s * W / 2
        td = s if np.dot([s[1], -s[0]], d) > 0 else -s
        on_wall(b, m0, td, dw, y, y + min(h * 0.55, 4.8), out=0.05, color=(38, 40, 42) if open_end == k else (150, 152, 150), mat=MATTE if open_end == k else RIBBED)
    if fine is not None:
        for k in range(n + 1):
            p = r[0] + t * L * k / n
            for (x0, y0), (x1, y1) in zip(prof, prof[1:]):
                fine.beam(up(p + s * x0, y + y0 + 0.02), up(p + s * x1, y + y1 + 0.02), 0.12, 0.10, color=shade(color, 0.9), mat=PAINT)
    return b


def hip_tent(b, ring, y, eave, top, color=None, posts=True):
    """Open canopy tent with a pointed roof."""
    from arch import hip

    color = color or C["tent_white"]
    r = ccw(ring)
    hip(b, r, y + eave, top - eave, over=0.1, color=color, mat=FABRIC)
    for p, q in zip(r, np.roll(r, -1, 0)):
        b.wall((p[0], -p[1]), (q[0], -q[1]), y + eave - 0.45, y + eave, color=color, mat=FABRIC)
        b.wall((q[0], -q[1]), (p[0], -p[1]), y + eave - 0.45, y + eave, color=color, mat=FABRIC)
        if posts:
            b.beam(up(p, y), up(p, y + eave), 0.1, 0.1, up=(1, 0, 0.01), color=(210, 212, 210), mat=PAINT)
    return b


def gabled(b, ring, y, eave, ridge, wall=None, roof=None, wall_mat=RIBBED, along=None, over=0.35, deep=1.5):
    """Metal building with a pitched roof whose ridge follows its longer side."""
    wall, roof = wall or C["battery_white"], roof or C["roof_white"]
    r = ccw(ring)
    if np.linalg.norm(r[1] - r[0]) < np.linalg.norm(r[2] - r[1]) if along is None else along == 1:
        r = np.roll(r, -1, 0)
    for p, q in zip(r, np.roll(r, -1, 0)):
        b.wall((p[0], -p[1]), (q[0], -q[1]), y - deep, y + eave, color=wall, mat=wall_mat, ao=FOOT(y, 0.65, 2.5))
    t = (r[1] - r[0]) / np.linalg.norm(r[1] - r[0])
    s = (r[3] - r[0]) / np.linalg.norm(r[3] - r[0])
    W, L = float(np.linalg.norm(r[3] - r[0])), float(np.linalg.norm(r[1] - r[0]))
    m0, m1 = (r[0] + r[3]) / 2, (r[1] + r[2]) / 2
    b.flat([up(r[1], y + eave), up(r[2], y + eave), up(m1, y + ridge)], [(0, 1, 2)], color=wall, mat=wall_mat)
    b.flat([up(r[3], y + eave), up(r[0], y + eave), up(m0, y + ridge)], [(0, 1, 2)], color=wall, mat=wall_mat)
    drop = over * (ridge - eave) / (W / 2)
    for a, c, o, e, ma, mc in ((r[0], r[1], -s, t, m0, m1), (r[2], r[3], s, -t, m1, m0)):
        q = [up(a - e * over + o * over, y + eave - drop + 0.06), up(c + e * over + o * over, y + eave - drop + 0.06), up(mc + e * over, y + ridge + 0.06), up(ma - e * over, y + ridge + 0.06)]
        n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))
        n /= np.linalg.norm(n)
        w = float(np.linalg.norm(np.subtract(q[3], q[0])))
        b.add(q, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (L, 0), (L, w), (0, w)], color=roof, mat=RIBBED)
        b.flat([up(a - e * over + o * over, y + eave - drop - 0.1), up(c + e * over + o * over, y + eave - drop - 0.1), up(c + e * over + o * over, y + eave - drop + 0.06), up(a - e * over + o * over, y + eave - drop + 0.06)], [(0, 1, 2, 3)], color=shade(wall, 0.86), mat=PAINT)
    return b
