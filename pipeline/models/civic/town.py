"""Plain town buildings: brick boxes with sloping roofs behind parapets, and fronts whose windows stand where they really do."""
from brickwork import *


def shell(m, ring, foot, roof_, top, color, skip=(), cover=MEMBRANE, coping=(196, 190, 180), thick=0.32, mat=BRICK, across=False):
    """Outer walls and the roof behind them.

    ring: rect(). roof_, top: height of the roof and of the parapet, or (at one end, at the other) for a roof that falls
    along u, or along v if `across`. skip: sides (0 south, 1 east, 2 north, 3 west) whose wall the caller draws.
    """
    k = 1 if across else 0
    lo, hi = min(p[k] for p in ring), max(p[k] for p in ring)
    pair_ = lambda h: h if isinstance(h, tuple) else (h, h)
    at = lambda h, p: pair_(h)[0] + (pair_(h)[1] - pair_(h)[0]) * (p[k] - lo) / (hi - lo)
    r, inner = ccw(ring), grow(ring, -thick)
    kw = dict(color=color, mat=mat)
    for i in range(4):
        a, c = side(ring, i)
        ha, hc = at(top, a), at(top, c)
        if i not in skip:
            wall(m, a, c, foot, min(ha, hc), **kw)
            if abs(ha - hc) > 0.02:
                m.flat([up(a, min(ha, hc)), up(c, min(ha, hc)), up(c if hc > ha else a, max(ha, hc))], [(0, 1, 2)], **kw)
        p, q = inner[i], inner[(i + 1) % 4]
        m.flat([up(q, at(roof_, q)), up(p, at(roof_, p)), up(p, at(top, p)), up(q, at(top, q))], [(0, 1, 2, 3)], ao=0.8, **kw)
        m.flat([up(r[i], at(top, r[i])), up(r[(i + 1) % 4], at(top, r[(i + 1) % 4])), up(q, at(top, q)), up(p, at(top, p))], [(0, 1, 2, 3)], color=coping, mat=mat if coping == color else CONCRETE)
    lid(m, inner, lambda u, v: at(roof_, (u, v)), color=cover, mat=MATTE, ao=0.92)
    return m


def cells(m, a, c, y0, y1, marks, **kw):
    """One storey of wall. marks: [(metres along of the middle, width of the cell, window pattern)...]; bare wall between."""
    t, _, n = axes(a, c)
    P = lambda s: tuple(np.asarray(a, float) + t * s)
    at = 0.0
    for s, w, part in sorted(marks):
        if s - w / 2 > at + 1e-3:
            wall(m, P(at), P(s - w / 2), y0, y1, **kw)
        wall(m, P(s - w / 2), P(s + w / 2), y0, y1, part=part, cols=1, rows=1, **kw)
        at = s + w / 2
    if at < n - 1e-3:
        wall(m, P(at), c, y0, y1, **kw)
    return m


def sash(m, bay, storey, w, h, lift=0.0, frame=(206, 200, 190), rail=True, **kw):
    """A pair of sliding sashes, one above the other."""
    kw = dict(recess=0.16, blinds=0.5, use=OFFICE, bar=0.05) | kw
    return m.glazing(bay, storey, w, h, lift=lift, mull=kw.pop("mull", (0, h / 2 if rail else 0)), frame=frame, **kw)


def weatherboards(m, f, a, c, shape, holes=(), pitch=0.14, color=(226, 226, 220), low=None):
    """A wall of painted boards. shape: its outline in metres along the wall and in height; holes: left free for windows.

    The main mesh has soft level bands, the ribs of CORRUGATED laid on their side, which last from afar without flicker;
    the fine one adds the thin shadow under the edge of every board.
    """
    at, right = on_wall(a, c, 0.0, 0.0)
    q = shape.difference(shapely.union_all(holes)) if holes else shape
    low = q.bounds[1] if low is None else low
    for g in getattr(q, "geoms", [q]):
        flat, k = cut(g)
        lay = lambda s, y, d: np.asarray(at) + np.outer(s, right) + np.outer(y, (0, 1, 0)) + np.array([-right[2], 0, right[0]]) * d
        n = np.array([-right[2], 0, right[0]])
        m.add(lay(flat[:, 0], flat[:, 1], 0), np.tile(n, (len(flat), 1)), k, uv=np.stack([(flat[:, 1] - low) * 0.28 / pitch, flat[:, 0]], 1), color=color, mat=CORRUGATED)
        x0, y0, x1, y1 = g.bounds
        for y in np.arange(low + pitch, y1 - 0.02, pitch):
            if y < y0:
                continue
            cross = g.intersection(shapely.LineString([(x0 - 1, y), (x1 + 1, y)]))
            for e in getattr(cross, "geoms", [cross]):
                if e.length > 0.05 and e.geom_type == "LineString":
                    s0, s1 = sorted(p[0] for p in e.coords)
                    f.add(lay(np.array([s0, s1, s1, s0]), np.array([y - 0.006] * 2 + [y + 0.006] * 2), 0.003), np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], color=color, mat=PAINT, ao=0.42)
    return m


def clear_wall(m, f, a, c, shape, holes, depth=0.3, pane=(0.5, 0.7), frame=(206, 200, 190), bar=0.06, **kw):
    """A wall with openings of any outline, filled with plain glass between bars. shape: as for pierced(), or two heights."""
    if not hasattr(shape, "geom_type"):
        shape = shapely.box(0, shape[0], axes(a, c)[2], shape[1])
    pierced(m, a, c, shape, holes, depth, **kw)
    at, right = on_wall(a, c, 0.0, 0.0)
    for h in holes:
        sheet(m, h, at, right, (0, 1, 0), front=-depth, color=(96, 104, 112), mat=GLASS)
        x0, y0, x1, y1 = h.bounds
        n, k = max(1, int(round((x1 - x0) / pane[0]))), max(1, int(round((y1 - y0) / pane[1])))
        w, t = (x1 - x0) / n, (y1 - y0) / k
        light = shapely.union_all([shapely.box(x0 + i * w + bar / 2, y0 + j * t + bar / 2, x0 + (i + 1) * w - bar / 2, y0 + (j + 1) * t - bar / 2) for i in range(n) for j in range(k)])
        sheet(f, h.difference(light.intersection(h.buffer(-bar))), at, right, (0, 1, 0), front=0.05 - depth, color=frame, mat=PAINT)
    return m


def lintels(f, a, c, at, w, y0, y1, color=(202, 196, 184), sill=0.16, head=0.24, d=0.07, mat=STONE):
    """A stone over and a sill under every window: y0 and y1 are the window's lower and upper edge."""
    ribs(f, a, c, at, y1, y1 + head, w + 0.36, d, foot=True, color=color, mat=mat)
    ribs(f, a, c, at, y0 - sill, y0, w + 0.26, d + 0.05, foot=True, color=color, mat=mat)
    return f


def equipment_on(m, spots, y):
    """Cooling units on a flat roof. spots: [(u, v, length, depth, height)...]; y: the roof, a height or a function of u and v."""
    for u, v, w, d, h in spots:
        g = y(u, v) if callable(y) else y
        blk(m, u - w / 2, u + w / 2, v - d / 2, v + d / 2, g - 0.05, g + h, color=(176, 178, 176), mat=METAL)
    return m


def festoon(f, points, sag=0.5, step=1.1, kcd=2.2, r=0.05):
    """A string of warm bulbs from one point to the next. points: [(u, v, height)...]"""
    for p, q in zip(points, points[1:]):
        p, q = np.asarray(p, float), np.asarray(q, float)
        n = max(3, int(np.linalg.norm(q - p) / step))
        s = np.linspace(0, 1, n + 1)
        way = p + np.outer(s, q - p) - np.outer(4 * sag * s * (1 - s), (0, 0, 1))
        f.tube([(x[0], x[2], -x[1]) for x in way], [0.012] * len(way), sides=3, color=(30, 30, 30), mat=PAINT)
        for x in way[:-1]:
            y = x[2] - 0.11
            v = [(x[0], y + r, -x[1]), (x[0], y - r, -x[1]), *[(x[0] + np.cos(a) * r, y, -x[1] + np.sin(a) * r) for a in np.linspace(0, 2 * np.pi, 4, endpoint=False)]]
            f.flat(v, [(0, 3, 2), (0, 4, 3), (0, 5, 4), (0, 2, 5), (1, 2, 3), (1, 3, 4), (1, 4, 5), (1, 5, 2)], color=(255, 196, 120), mat=LAMP, light=kcd, prog=WITH_LAMPS)
    return f


__all__ = [n for n in dir() if not n.startswith("__")]
