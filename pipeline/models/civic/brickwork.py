"""Parts of old churches, shops and warehouses: pointed windows with coloured glass, buttresses, corbels, shopfronts."""
import zlib

import numpy as np
import shapely

from classic import *

COLOURS = [(44, 66, 148), (142, 34, 38), (206, 150, 58), (50, 106, 74), (188, 178, 140), (104, 58, 122), (60, 110, 150)]


def lancet(s, w, y0, y1, steps=4, sharp=1.0):
    """Pointed opening centred s metres along a wall. sharp: radius of its two arcs as a multiple of the width."""
    r = w * sharp
    end = np.arccos((r - w / 2) / r)
    a = np.linspace(0, end, steps + 1)
    y = y1 - r * np.sin(end)
    right = [(s + w / 2 - r + r * np.cos(k), y + r * np.sin(k)) for k in a]
    left = [(2 * s - x, z) for x, z in right[::-1][1:]]
    return shapely.Polygon([(s - w / 2, y0), (s + w / 2, y0), *right, *left])


def stained(b, shape, at, right, front, level=0.0045, pane=(0.5, 0.62), seed=1, gap=0.05):
    """Coloured glass: the shape cut into panes between bars. By night the lamps of the nave show through it."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = shape.bounds
    n, k = max(1, int(round((x1 - x0) / pane[0]))), max(1, int(round((y1 - y0) / pane[1])))
    main = rng.integers(len(COLOURS))
    for j in range(k):
        for i in range(n):
            q = shapely.box(x0 + (x1 - x0) * i / n + gap / 2, y0 + (y1 - y0) * j / k + gap / 2, x0 + (x1 - x0) * (i + 1) / n - gap / 2, y0 + (y1 - y0) * (j + 1) / k - gap / 2).intersection(shape)
            if q.is_empty or q.area < 0.02:
                continue
            c = COLOURS[(main + (0 if (i + j) % 2 else int(rng.integers(1, len(COLOURS))))) % len(COLOURS)]
            sheet(b, q, at, right, (0, 1, 0), front=front, color=c, mat=GLASS, light=level * rng.uniform(0.5, 1.5), prog=WITH_LAMPS)
    return b


def pierced(b, a, c, shape, holes, depth=0.35, **kw):
    """A wall of any outline, given in metres along a-c and in height, with openings whose sides go `depth` metres in."""
    at, right = on_wall(a, c, 0.0, 0.0)
    sheet(b, shape.difference(shapely.union_all(list(holes))) if holes else shape, at, right, (0, 1, 0), **kw)
    t, o, _ = axes(a, c)
    r, n = np.array([t[0], 0, -t[1]]), np.array([o[0], 0, -o[1]])
    lay = lambda q, d: np.asarray(at) + np.outer(q[:, 0], r) + np.outer(q[:, 1], (0, 1, 0)) - n * d
    for h in holes:
        for g in getattr(h, "geoms", [h]):
            k = ccw(g)
            for e in (np.array([p, q]) for p, q in zip(k, np.roll(k, -1, 0))):
                b.flat(np.concatenate([lay(e, 0.0), lay(e[::-1], depth)]), [(0, 1, 2, 3)], **(kw | {"ao": 0.6}))
    return b


def church_wall(m, f, a, c, shape, holes, depth=0.35, seed=1, level=0.0045, surround=None, pane=(0.5, 0.62), **kw):
    """Wall with windows of coloured glass. shape: its outline as for pierced(), or its two heights.

    surround: (metres wide, colour) of a stone or brick frame round each window.
    """
    if not hasattr(shape, "geom_type"):
        shape = shapely.box(0, shape[0], axes(a, c)[2], shape[1])
    pierced(m, a, c, shape, holes, depth, **kw)
    at, right = on_wall(a, c, 0.0, 0.0)
    for k, h in enumerate(holes):
        sheet(m, h, at, right, (0, 1, 0), front=-depth, color=(74, 62, 66), mat=GLASS, light=level * 0.75, prog=WITH_LAMPS)
        if f is not None:
            stained(f, h, at, right, 0.04 - depth, level, pane, seed * 31 + k)
        if surround:
            ring = h.buffer(surround[0], join_style="mitre").difference(h)
            sheet(m, ring, at, right, (0, 1, 0), front=0.06, back=0.0, color=surround[1], mat=MATTE)
    return m


def arcade(b, a, c, y0, y1, step=0.6, rise=0.6, out=0.12, steps=4, **kw):
    """A row of small hanging arches under the edge of a wall, the corbel table of round-arched churches."""
    n = axes(a, c)[2]
    k = max(1, int(round(n / step)))
    w = n / k
    cuts = shapely.union_all([arch_shape((i + 0.5) * w, w * 0.66, y0 - 0.1, y0 + rise, steps=steps) for i in range(k)])
    at, right = on_wall(a, c, 0.0, 0.0)
    return sheet(b, shapely.box(0, y0, n, y1).difference(cuts), at, right, (0, 1, 0), front=out, back=0.0, **kw)


def pinnacle(b, p, y, h=2.3, r=0.36, **kw):
    """Eight-sided stone finial on a square foot."""
    b.box(up(p, y + h * 0.1), (r * 2.3, h * 0.2, r * 2.3), **kw)
    prof = [(0.92, 0.2), (0.92, 0.52), (1.15, 0.56), (1.15, 0.62), (0.62, 0.74), (0.2, 0.93), (0.3, 0.96), (0.0, 1.05)]
    return b.lathe([(a * r, e * h) for a, e in prof], center=up(p, y), sides=8, **kw)


def buttress(b, a, c, at, w, stages, y0, stone, slope=1.4, lap=0.06, **kw):
    """Buttresses at the distances `at` from a. stages: [(top, depth) ...] from the lowest; a sloping stone caps each."""
    t, o, _ = axes(a, c)
    a = np.asarray(a, float)
    for s in at:
        low = y0
        for i, (y1, d) in enumerate(stages):
            ribs(b, a, a + t, [s], low, y1, w, d, top=False, **kw)
            d1 = stages[i + 1][1] if i + 1 < len(stages) else 0.0
            h = (d - d1) * slope
            p = [a + t * (s + k * (w / 2 + lap)) for k in (-1, 1)]
            e = o * (d + lap)
            g = o * d1
            v = [up(p[0] + e, y1), up(p[1] + e, y1), up(p[1] + g, y1 + h), up(p[0] + g, y1 + h), up(p[0] + g, y1), up(p[1] + g, y1), up(p[0] + e, y1 - 0.14), up(p[1] + e, y1 - 0.14)]
            b.flat(v, [(0, 1, 2, 3), (4, 0, 3), (1, 5, 2), (6, 7, 1, 0)], color=stone, mat=MATTE)
            low = y1
    return b


def corbels(f, a, c, y, step=0.6, w=0.22, h=0.4, d=0.18, band=0.2, **kw):
    """Small blocks under a projecting course, as below the eaves of brick churches and shops."""
    n = axes(a, c)[2]
    k = max(1, int(round(n / step)))
    ribs(f, a, c, [(i + 0.5) * n / k for i in range(k)], y, y + h, w, d, top=False, foot=True, **kw)
    return rails(f, a, c, [y + h], band, d, **kw)


def hood(f, a, c, at, w, y, rise=0.16, thick=0.24, out=0.05, steps=6, **kw):
    """Low brick arches over flat-topped windows: at, distances along the wall; w, width of the opening; y, its head."""
    q, r = on_wall(a, c, 0.0, 0.0)
    for s in at:
        x = np.linspace(-1, 1, steps + 1)
        low = [(s + k * (w / 2 + 0.02), y + rise * (1 - k * k) - 0.02) for k in x]
        high = [(s + k * (w / 2 + thick * 0.75), y + thick + rise * (1 - k * k)) for k in x[::-1]]
        sheet(f, blob(low + high), q, r, (0, 1, 0), front=out, back=0.0, **kw)
    return f


def shopfront(m, f, a, c, y0, y1, bays, frame=(58, 60, 58), base=(92, 62, 50), sign=None, post=(66, 70, 66), level=0.02, cool=0.0, use=SHOP, seed=None):
    """Shop windows between iron posts, over a low bulkhead and under a beam. sign: colour of the board above; seed: a number
    that decides what is on show, else drawn from the place."""
    seed = zlib.crc32(np.round([*a, *c], 1).tobytes()) % 97 / 97 if seed is None else seed
    n = axes(a, c)[2]
    h = y1 - y0
    glass = m.glazing(n / bays, h - 0.55, n / bays - 0.22, h - 0.72, recess=0.32, mull=((n / bays - 0.22) / 2, (h - 0.72) * 0.72), bar=0.04, frame=frame, use=use, shop=True, level=level, cool=cool, blinds=0.12, seed=seed)
    wall(m, a, c, y0, y0 + 0.55, color=base, mat=PAINT)
    wall(m, a, c, y0 + 0.55, y1, part=glass, cols=bays, rows=1, color=frame, mat=PAINT)
    ribs(f, a, c, grid(0.12, n - 0.12, bays), y0, y1, 0.17, 0.14, top=False, color=post, mat=PAINT)
    rails(m, a, c, [y1], 0.5, 0.14, color=sign or post, mat=PAINT)
    return m


__all__ = [n for n in dir() if not n.startswith("__")]
