"""How a building meets its surroundings: which side is the front, what every wall looks at, where the ground lies."""
import re

import numpy as np
import shapely

import building_parts as bp
import building_roofs as br
from building_format import ALLEY, FRONT, HIDDEN, INNER, PARTY, STREET, YARD

ABBREVIATIONS = dict(street="st", avenue="ave", boulevard="blvd", drive="dr", road="rd", lane="ln", place="pl", court="ct", circle="cir", cove="cv", parkway="pkwy", north="n", south="s", east="e", west="w", highway="hwy", terrace="ter")


def plain(name):
    """'South Main Street' and 'S Main St' become the same words."""
    words = re.sub(r"[^a-z0-9 ]", "", str(name or "").lower()).split()
    return " ".join(ABBREVIATIONS.get(w, w) for w in words)


class Streets:
    def __init__(self, lines, weight, kind, names):
        self.lines, self.weight, self.kind = lines, weight, kind
        self.names = np.array([plain(n) for n in names], dtype=object)
        self.tree = shapely.STRtree(lines)

    def fronts(self, cen, size, addresses):
        """
        The street each building faces and, on a corner, the second one. Returns unit vectors towards them, (0, 0) where
        there is none, and the distance to the first.
        """
        n = len(cen)
        first, second, dist = np.zeros((n, 2)), np.zeros((n, 2)), np.full(n, 999.0)
        for a in range(0, n, 40000):
            b = min(a + 40000, n)
            pts = shapely.points(cen[a:b])
            i, j = self.tree.query(pts, predicate="dwithin", distance=np.minimum(size[a:b] + 60, 160))
            if not len(i):
                continue
            d = shapely.distance(pts[i], self.lines[j])
            on = shapely.line_interpolate_point(self.lines[j], shapely.line_locate_point(self.lines[j], pts[i]))
            way = shapely.get_coordinates(on) - cen[a:b][i]
            way /= np.maximum(np.hypot(way[:, 0], way[:, 1]), 1e-6)[:, None]
            near = np.maximum(d - size[a:b][i] * 0.7, 2.0)
            named = np.array([addresses[a + p] is not None and addresses[a + p] == self.names[q] for p, q in zip(i, j)])
            score = near * self.weight[j] * np.where(named, 0.12, 1.0)
            o = np.lexsort((score, i))
            i, j, d, way, score = i[o], j[o], d[o], way[o], score[o]
            head = np.r_[True, i[1:] != i[:-1]]
            at = a + i[head]
            first[at], dist[at] = way[head], d[head]
            # A corner: another real street, about square to the first and about as close.
            turned = np.abs((way * first[a + i]).sum(1)) < 0.6
            close = (self.kind[j] == 0) & turned & (d < size[a:b][i] + 34)
            i2, w2 = i[close], way[close]
            head = np.r_[True, i2[1:] != i2[:-1]] if len(i2) else np.zeros(0, bool)
            second[a + i2[head]] = w2[head]
        return first, second, dist


def side_of(way, ang):
    """Which side of the frame a direction leaves by: 0 +u, 1 +v, 2 -u, 3 -v."""
    u = way[0] * np.cos(ang) + way[1] * np.sin(ang)
    v = -way[0] * np.sin(ang) + way[1] * np.cos(ang)
    if abs(u) >= abs(v):
        return 0 if u >= 0 else 2
    return 1 if v >= 0 else 3


def height_at(fit, e, n):
    """Top of a measured building at a point, above gauge zero, or None outside its roof."""
    q = bp.rotate(np.array([[e, n]]), fit["c"], fit["ang"])[0]
    if fit["path"] == "tank":
        return fit["eave"]
    if fit["path"] == "blocks":
        z, own = br.union(q[:1], q[1:], fit["blocks"], -1e3)
        return float(z[0]) if own[0] >= 0 else None
    p = shapely.Point(q)
    top = None
    for r in fit["parts"]:
        if r["poly"].buffer(0.05).covers(p):
            z = r["a"] + r["b"] * q[0] + r["c"] * q[1]
            top = z if top is None else max(top, z)
    return top


def blunt(p):
    """The ring without repeated corners and without spikes, places where it runs back along the way it came."""
    while len(p) >= 3:
        a, b = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p
        spike = (a[:, 0] * b[:, 1] == a[:, 1] * b[:, 0]) & ((a * b).sum(1) <= 0)
        if not spike.any():
            break
        # One at a time: with the tip gone, the corners beside it may turn out to be the next.
        p = np.delete(p, np.argmax(spike), 0)
    return p


def ring_points(ring, ccw):
    p = blunt(np.round(np.asarray(ring.coords)[:-1] / 0.05).astype(np.int64))
    if len(p) < 3:
        return None
    a = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    if a == 0:
        return None
    return p if (a > 0) == ccw else p[::-1]


def node(parts, tidy=0.12):
    """
    Rings of all parts on a 5 cm grid, with a corner wherever another part has one on the same line, so that every
    piece of wall has exactly one neighbour. Returns a list of lists of integer arrays.
    """
    out = []
    for p in parts:
        poly = p["poly"]
        rings = [ring_points(poly.exterior, True)] + [ring_points(r, False) for r in poly.interiors]
        out.append([r for r in rings if r is not None] if rings[0] is not None else [])
    every = [r for rr in out for r in rr]
    if not every:
        return out
    pts = np.unique(np.concatenate(every), axis=0)
    for k, rr in enumerate(out):
        done = []
        for r in rr:
            a, b = r, np.roll(r, -1, 0)
            d = b - a
            l2 = (d * d).sum(1)
            # Parameter and offset of every corner along every edge.
            w = pts[None] - a[:, None]
            t = (w * d[:, None]).sum(2) / np.maximum(l2, 1)[:, None]
            off = np.abs(w[..., 0] * d[:, None, 1] - w[..., 1] * d[:, None, 0]) / np.sqrt(np.maximum(l2, 1))[:, None]
            on = (off < 1.0) & (t > 0) & (t < 1) & ((w * w).sum(2) > 1) & (((pts[None] - b[:, None]) ** 2).sum(2) > 1)
            ring = []
            for i in range(len(r)):
                ring.append(r[i])
                h = np.nonzero(on[i])[0]
                if len(h):
                    ring.extend(pts[h[np.argsort(t[i, h])]])
            # A corner taken from next door may lie on both sides of a sliver, which closes it.
            ring = blunt(np.array(ring))
            if len(ring) >= 3:
                done.append(ring)
        out[k] = done
    return out


def outer_edges(rings):
    """Marks the edges that no other part of the building shares: per ring a list of the neighbour part or -1."""
    at = {}
    for k, rr in enumerate(rings):
        for r in rr:
            q = np.roll(r, -1, 0)
            for a, b in zip(map(tuple, r), map(tuple, q)):
                at[(a, b)] = k
    return [[np.array([at.get((tuple(b), tuple(a)), -1) for a, b in zip(r, np.roll(r, -1, 0))]) for r in rr] for rr in rings]


class Surroundings:
    """Looks out of walls: onto streets, alleys, yards or the side of the next building."""

    def __init__(self, streets, geo, fit_of):
        self.streets, self.geo, self.fit_of = streets, geo, fit_of
        self.tree = shapely.STRtree(geo)
        self.area = shapely.area(geo)

    def look(self, own, mid, nor, length):
        """
        own: building of each wall, mid: its middle, nor: outward normal, length. Returns for each wall
        (street index or -1, distance to it, height of the building it touches or nan).
        """
        n = len(own)
        reach = 46.0
        a = mid + nor * 0.35
        rays = shapely.linestrings(np.stack([a, mid + nor * reach], 1))
        i, j = self.streets.tree.query(rays, predicate="intersects")
        street, dist = np.full(n, -1), np.full(n, 1e3)
        if len(i):
            x = shapely.intersection(rays[i], self.streets.lines[j])
            d = shapely.distance(shapely.points(a[i]), x)
            cost = d * self.streets.weight[j]
            o = np.lexsort((cost, i))
            i, j, d = i[o], j[o], d[o]
            head = np.r_[True, i[1:] != i[:-1]]
            street[i[head]], dist[i[head]] = j[head], d[head]
        # Another building in between takes the street away.
        far = np.minimum(dist, reach)
        seg = shapely.linestrings(np.stack([a, mid + nor * np.maximum(far, 1.0)[:, None]], 1))
        i, j = self.tree.query(seg, predicate="intersects")
        block = (j != own[i]) & (self.area[j] > 45)
        i, j = i[block], j[block]
        if len(i):
            gap = shapely.distance(shapely.points(a[i]), self.geo[j])
            blocked = np.full(n, 1e3)
            np.minimum.at(blocked, i, gap)
            street[blocked < dist - 4] = -1
        # Touching neighbours: probe just outside at three places along the wall.
        along = np.stack([-nor[:, 1], nor[:, 0]], 1)
        foot = np.full(n, np.inf)
        for k in (-0.35, 0.0, 0.35):
            p = mid + nor * 0.75 + along * (length * k)[:, None]
            i, j = self.tree.query(shapely.points(p), predicate="intersects")
            here = np.full(n, -np.inf)
            for q, b in zip(i, j):
                if b == own[q]:
                    continue
                f = self.fit_of(b)
                z = height_at(f, *p[q]) if f else None
                if z is not None:
                    here[q] = max(here[q], z)
            foot = np.minimum(foot, here)
        return street, dist, np.where(np.isfinite(foot), foot, np.nan)

    def roles(self, own, mid, nor, length, top, address, first):
        """Roles of outer walls and the height their foot stands on where that is a neighbour's roof."""
        street, dist, foot = self.look(own, mid, nor, length)
        kind = np.where(street >= 0, self.streets.kind[street], -1)
        role = np.where(kind == 0, STREET, np.where((kind > 0) & (dist < 26), ALLEY, YARD))
        # The front of a building is its best street: the one of the address, else the busier and nearer one.
        named = np.array([street[k] >= 0 and address[own[k]] is not None and self.streets.names[street[k]] == address[own[k]] for k in range(len(own))], bool)
        ahead = np.maximum((nor * first[own]).sum(1), 0)
        score = np.where(role == STREET, length**0.5 * np.where(named, 5.0, 1.0) * (0.35 + ahead) / np.where(street >= 0, self.streets.weight[street], 9.0), 0.0)
        for b in np.unique(own):
            w = np.nonzero((own == b) & (role == STREET))[0]
            if len(w) == 0:
                continue
            # Walls looking the same way count together.
            way = np.round(np.arctan2(nor[w, 1], nor[w, 0]) / (np.pi / 4)).astype(int) % 8
            total = {k: score[w[way == k]].sum() for k in np.unique(way)}
            best = max(total, key=total.get)
            role[w[way == best]] = FRONT
        touch = np.isfinite(foot)
        role[touch & (foot >= top - 0.35)] = HIDDEN
        role[touch & (foot < top - 0.35)] = PARTY
        return role, foot, street, dist


__all__ = ["INNER", "Streets", "Surroundings", "height_at", "node", "outer_edges", "plain", "side_of"]
