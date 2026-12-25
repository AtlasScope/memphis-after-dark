"""Paint near junctions, put in order in finished tiles, because the two that meet may belong to neighbours.

Where crosswalks meet at a corner, painters stop each at the rim of the other, and the square between them stays bare:
two sets of bars never lie across each other. And lane lines end at the last crosswalk before a junction.
"""
import numpy as np
import shapely
from scipy.spatial import cKDTree

from .pack import COLUMNS, decode, encode
from .paint import LADDER, ZEBRA

GAP = 0.2  # metres between the bars of one and the rim of the other
MOST = 5.5  # a corner never takes more than this from a crosswalk
REST = 8.0  # metres of street between a crosswalk and a junction that need no lines of their own


def meet(tiles):
    """Shortens the crosswalks in a set of tiles {(x, y): bytes}, in place. Returns how many."""
    opened, lines, wide, where = {}, [], [], []
    for key, raw in tiles.items():
        head, cols = decode(raw)
        c = dict(zip(COLUMNS, cols))
        first = np.r_[0, np.cumsum(c["mark.n"])]
        for i in np.flatnonzero(np.isin(c["mark.kind"], (ZEBRA, LADDER)) & (c["mark.n"] > 1)):
            k = slice(first[i], first[i + 1])
            lines.append(shapely.LineString(np.c_[head[0] + c["mark.x"][k] * head[3], head[1] + c["mark.y"][k] * head[3]]))
            wide.append(c["mark.width"][i] * 0.05)
            where.append((key, i))
            opened[key] = head, c
    if len(lines) < 2:
        return 0
    line = np.array(lines, dtype=object)
    band = shapely.buffer(line, np.array(wide) / 2 + GAP, cap_style="square")  # they may just miss each other's ends
    way = np.array([np.subtract(g.coords[-1], g.coords[0]) for g in lines])
    way /= np.maximum(np.hypot(*way.T), 1e-6)[:, None]
    rest, changed = {}, {}
    for i, j in shapely.STRtree(band).query(band, predicate="intersects").T:
        if i == j or abs(way[i] @ way[j]) > 0.9:
            continue
        g = rest.get(i, line[i])
        q = max((x for x in shapely.get_parts(shapely.difference(g, band[j])) if x.geom_type == "LineString"), key=lambda x: x.length, default=None)
        if q is not None and 0.05 < g.length - q.length < MOST and q.length > 3:
            rest[i] = q
    for i, q in rest.items():
        changed.setdefault(where[i][0], {})[where[i][1]] = [shapely.line_locate_point(line[i], shapely.Point(q.coords[k])) / line[i].length for k in (0, -1)]
    for key, cut in changed.items():
        head, c = opened[key]
        first, out = np.r_[0, np.cumsum(c["mark.n"])], []
        v = np.stack([c["mark.x"], c["mark.y"], c["mark.h"]], 1).astype(float)
        n = c["mark.n"].copy()
        for i in range(len(n)):
            p = v[first[i]:first[i + 1]]
            if i in cut:
                s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
                s /= s[-1]
                a, b = sorted(cut[i])
                t = np.r_[a, s[(s > a + 0.01) & (s < b - 0.01)], b]
                p = np.stack([np.interp(t, s, p[:, k]) for k in range(3)], 1)
                n[i] = len(p)
            out.append(p)
        w = np.round(np.concatenate(out)).astype(np.int64)
        c.update({"mark.n": n, "mark.x": w[:, 0], "mark.y": w[:, 1], "mark.h": w[:, 2]})
        tiles[key] = encode(head, [c[k] for k in COLUMNS])
    return len(rest)


def clear(tiles):
    """Takes away the lane lines that would begin again between a crosswalk and the junction behind it, in place. Returns how many."""
    opened, ends, size, lined, where = {}, [], [], [], []
    for key, raw in tiles.items():
        head, cols = decode(raw)
        c = dict(zip(COLUMNS, cols))
        opened[key] = head, c
        if not len(c["piece.n"]):
            continue
        last = np.cumsum(c["piece.n"])
        first = last - c["piece.n"]
        p = np.stack([head[0] + c["station.x"] * head[3], head[1] + c["station.y"] * head[3]], 1)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        ends.append(np.stack([p[first], p[last - 1]], 1))
        size.append(s[last - 1] - s[first])
        lined.append(c["piece.lines"] > 0)
        where += [(key, i) for i in range(len(last))]
    if not ends:
        return 0
    ends, size, lined = np.concatenate(ends), np.concatenate(size), np.concatenate(lined)
    near = cKDTree(ends.reshape(-1, 2)).query_ball_point(ends.reshape(-1, 2), 0.15)
    beside = [[q // 2 for q in v if q // 2 != k // 2] for k, v in enumerate(near)]
    gone = {}
    for i in np.flatnonzero(lined & (size < REST)):
        a, b = beside[2 * i], beside[2 * i + 1]
        if len(a) + len(b) == 1 and not lined[k := (a or b)[0]] and size[k] < 4.6:
            gone.setdefault(where[i][0], []).append(where[i][1])
    for key, v in gone.items():
        head, c = opened[key]
        n = c["piece.lines"].copy()
        keep = np.ones(len(n), bool)
        keep[v] = False
        rows = np.repeat(keep, n)
        n[v] = 0
        c.update({"piece.lines": n, **{k: c[k][rows] for k in ("line.kind", "line.a", "line.m", "line.b")}})
        tiles[key] = encode(head, [c[k] for k in COLUMNS])
    return sum(map(len, gone.values()))
