"""Where a post can stand: behind the kerbs that the app draws, on the parapets of its bridges, clear of walls, rails and water.

lights.py lays lamps along the lines of OpenStreetMap, with the width of each street by rule. The streets that the app
draws are as wide as the picture of June 2025 shows them, so some posts would end up on the asphalt. Here they move to the
nearest place where a post can stand; the few that find none within nine metres go. The streets are read from
public/data/roads as published. Where that has no tile yet, lamps stay where the rule put them.
"""
import gzip
import struct

import numpy as np
import shapely
from scipy.spatial import cKDTree

from common import OUT
from roads.pack import COLUMNS

DECK, MINOR = 4, 8  # flags of pieces and areas in roads/core.py
DRIVEN = (0, 1, 3, 4, 5, 17)  # asphalt, concrete, brick, pavers, cobblestones, stamped asphalt


def read(path):
    """The columns of a street tile in metres. The layout is that of roads/pack.py."""
    b = path.read_bytes()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    magic, east, north, low, step, step_h, count = struct.unpack("<4s5fI", b[:28])
    if magic != b"MRD2":
        raise ValueError(f"{path}: not a street tile")
    at, c = 28 + 8 * count, {}
    for name, (kind, m) in zip(COLUMNS, struct.iter_unpack("<II", b[28:at])):
        if kind == 0:
            v = np.frombuffer(b, np.uint8, m, at).astype(np.float64)
            at += m
        else:
            z = np.frombuffer(b, np.uint8, m, at).astype(np.int64) | np.frombuffer(b, np.uint8, m, at + m).astype(np.int64) << 8
            at += 2 * m
            v = (np.cumsum(np.where(z & 1, -(z + 1) // 2, z // 2)) & 0xFFFF).astype(np.float64)
        c[name] = east + v * step if name.endswith(".x") else north + v * step if name.endswith(".y") else low + v * step_h if name.endswith(".h") else v
    return c


def pieces(c):
    """Every stretch of carriageway as (outline, surface, flags, points of its middle with their heights)."""
    first = np.r_[0, np.cumsum(c["piece.n"]).astype(int)]
    for i, (a, b) in enumerate(zip(first[:-1], first[1:])):
        p = np.c_[c["station.x"][a:b], c["station.y"][a:b]]
        if b - a < 2:
            continue
        u = np.diff(p, axis=0)
        u /= np.maximum(np.hypot(*u.T), 1e-6)[:, None]
        u = np.vstack([u[:1], u[1:] + u[:-1], u[-1:]])
        u /= np.maximum(np.hypot(*u.T), 1e-6)[:, None]
        right = np.c_[u[:, 1], -u[:, 0]]
        g = shapely.Polygon(np.vstack([p - right * c["station.left"][a:b, None] / 100, (p + right * c["station.right"][a:b, None] / 100)[::-1]]))
        yield g if g.is_valid else shapely.make_valid(g), int(c["piece.surface"][i]), int(c["piece.flags"][i]), np.c_[p, c["station.h"][a:b]]


def areas(c):
    """Junctions and squares as (outline, surface, flags)."""
    ring, first = np.r_[0, np.cumsum(c["ring.n"]).astype(int)], np.r_[0, np.cumsum(c["poly.rings"]).astype(int)]
    v = np.c_[c["vertex.x"], c["vertex.y"]]
    for i in range(len(first) - 1):
        q = [v[ring[j] : ring[j + 1]] for j in range(first[i], first[i + 1])]
        if len(q[0]) > 2:
            g = shapely.Polygon(q[0], [h for h in q[1:] if len(h) > 2])
            yield g if g.is_valid else shapely.make_valid(g), int(c["poly.surface"][i]), int(c["poly.flags"][i])


class Kerbs:
    """The driven ground and the bridge decks that the app draws."""

    def __init__(self, folder=OUT / "roads"):
        road, deck, top = [], [], []
        fine = {tuple(int(v) for v in f.stem.split("_")) for f in (folder / "near").glob("*_*.bin")}
        for kind in ("near", "wide", "decks"):
            for f in sorted((folder / kind).glob("*_*.bin")):
                c = read(f)
                for g, surface, flags, mid in pieces(c):
                    if kind == "decks" or flags & DECK:
                        deck.append(g)
                        top.append(mid)
                    elif surface in DRIVEN and not self.finer(kind, fine, g):
                        road.append(g)
                for g, surface, flags in areas(c):
                    if kind != "decks" and surface in DRIVEN and not flags & (DECK | MINOR) and not self.finer(kind, fine, g):
                        road.append(g)
        self.road = np.array(road, dtype=object)
        self.deck = np.array(deck, dtype=object)
        self.top = np.concatenate(top) if top else np.zeros((0, 3))
        self.roads, self.decks = shapely.STRtree(self.road), shapely.STRtree(self.deck)

    @staticmethod
    def finer(kind, fine, g):
        """Coarse streets give way where there is a fine tile (640 m, counted from 40,960 m south-west of the origin)."""
        c = g.centroid
        return kind == "wide" and not g.is_empty and (int((c.x + 40960) // 640), int((c.y + 40960) // 640)) in fine

    def __len__(self):
        return len(self.road)

    def distance(self, xy, limit=9.0):
        """Metres to the nearest driven ground, 0 on it, and the nearest point of it; infinite beyond `limit`."""
        d, to = np.full(len(xy), np.inf), np.array(xy, np.float64)
        if len(self.road) and len(xy):
            p = shapely.points(xy)
            (i, j), w = self.roads.query_nearest(p, max_distance=limit, return_distance=True, all_matches=False)
            d[i] = w
            to[i] = shapely.get_coordinates(shapely.shortest_line(p[i], self.road[j]))[1::2]
        return d, to


def settle(t, kind, street, kerbs, walls, rails, water, only=None):
    """Moves posts to where they can stand. `t` is the table of lamps, `kind` its kinds by name, `street` those that belong
    to a street. Returns the table without the lamps for which there is no place, and what happened, in words. `only` picks
    out posts that are known to stand on the ground: they keep clear of bridges as well."""
    # A post with two lamps is stored as two lamps back to back. The first leads.
    pair = np.flatnonzero(kind == "twin")
    _, first, of = np.unique(np.round(np.c_[t["e"][pair], t["n"][pair]], 2), axis=0, return_index=True, return_inverse=True)
    lead = np.arange(len(kind))
    lead[pair] = pair[first[of.ravel()]]
    own = ((t["flags"] & 9) == 0) & (lead == np.arange(len(kind)))
    post = own & np.isin(kind, ("cobra", "arterial", "highway", "highmast", "posttop", "acorn", "pendant", "teardrop", "twin", "shoebox", "mast", "path", "globe", "lantern", "yard"))
    if only is not None:
        post &= only
    xy = np.c_[t["e"], t["n"]].astype(np.float64)
    tree = dict(wall=shapely.STRtree(walls), rail=shapely.STRtree(rails), water=shapely.STRtree(water))
    said = []

    def taken(p, kerb, wall, rail):
        q, bad = shapely.points(p), np.zeros(len(p), bool)
        decks = () if only is None else ((kerbs.decks, wall),)
        for of, gap in ((kerbs.roads, kerb), (tree["wall"], wall), (tree["rail"], rail), (tree["water"], 0.0), *decks):
            if len(of.geometries):
                bad[of.query(q, predicate="dwithin", distance=gap)[0]] = True
        return bad

    # Bridges first: their lamps stand on the parapet. What stands on a deck has nothing to do with the street below it.
    deck = np.zeros(len(xy), bool)
    if len(kerbs.deck) and only is None:
        near = np.flatnonzero(post & np.isin(kind, street))
        deck[near[np.unique(kerbs.decks.query(shapely.points(xy[near]), predicate="dwithin", distance=3.0)[0])]] = True

    # A lamp by rule that the true kerb left behind follows it.
    rule = np.flatnonzero(post & ~deck & (t["source"] == 2) & np.isin(kind, street))
    d, to = kerbs.distance(xy[rule], 7.0)
    late = np.isfinite(d) & (d > 2.2)
    rule, d, to = rule[late], d[late], to[late]
    want = 0.75 + 0.6 * np.modf(np.abs(xy[rule, 0] * 7.31 + xy[rule, 1] * 3.17))[0]
    q = to + (xy[rule] - to) * (want / d)[:, None]
    ok = ~taken(q, 0.6, 0.5, 2.0)
    xy[rule[ok]] = q[ok]
    said.append(f"{int(ok.sum())} drawn up to the kerb")

    todo = np.flatnonzero(post & ~deck)
    bad = todo[taken(xy[todo], 0.35, 0.25, 1.6)]
    home, left = xy.copy(), bad
    # Behind the post first, seen from the side its arm points to, then further round.
    turn = np.array(sorted(np.radians(np.arange(-165, 181, 15)), key=abs))
    for r in np.arange(0.3, 9.01, 0.3):
        if not len(left):
            break
        a = t["az"][left][:, None] + np.pi + turn
        q = home[left][:, None] + r * np.stack([np.cos(a), np.sin(a)], -1)
        ok = ~taken(q.reshape(-1, 2), 0.7, 0.55, 2.0).reshape(len(left), -1)
        has, first = ok.any(1), ok.argmax(1)
        xy[left[has]] = q[has, first[has]]
        left = left[~has]
    moved = np.setdiff1d(bad, left)
    # Lamps of the interstates also stand between the carriageways, where there is no room beside them.
    gone = left[~np.isin(kind[left], ("highway", "highmast"))]
    said.append(f"{len(moved)} moved, {np.median(np.hypot(*(xy[moved] - home[moved]).T)) if len(moved) else 0:.1f} m in the middle, {len(gone)} without a place")

    # The arm reaches over the street again.
    turned = moved[np.isin(kind[moved], street)]
    d, to = kerbs.distance(xy[turned], 6.0)
    near = np.isfinite(d) & (d > 0.05)
    turned, to = turned[near], to[near]
    t["az"][turned] = np.arctan2(to[:, 1] - xy[turned, 1], to[:, 0] - xy[turned, 0])
    t["az"] = np.where(lead == np.arange(len(kind)), t["az"], t["az"][lead] + np.pi).astype(t["az"].dtype)
    t["e"], t["n"] = xy[lead, 0], xy[lead, 1]
    keep = ~np.isin(lead, gone)
    return {k: v[keep] for k, v in t.items()}, ", ".join(said)


def below(t, kerbs):
    """Which lamps stand beside or under a bridge and not on it: the deck hangs more than 2 m above their foot."""
    out = np.zeros(len(t["e"]), bool)
    if len(kerbs.deck):
        xy = np.c_[t["e"], t["n"]].astype(np.float64)
        near = np.unique(kerbs.decks.query(shapely.points(xy), predicate="dwithin", distance=3.0)[0])
        far, k = cKDTree(kerbs.top[:, :2]).query(xy[near])
        out[near] = (far < 45) & (kerbs.top[k, 2] > t["base"][near] + 2)
    return out


def parapet(e, n, kerbs, reach=4.0):
    """For lamps that belong to a bridge: their place on the edge of its deck and the height of the deck there, or nan."""
    xy, h = np.c_[e, n].astype(np.float64), np.full(len(e), np.nan)
    if not len(kerbs.deck) or not len(xy):
        return xy, h
    p = shapely.points(xy)
    (i, j), d = kerbs.decks.query_nearest(p, max_distance=reach, return_distance=True, all_matches=False)
    edge = shapely.get_coordinates(shapely.shortest_line(p[i], shapely.boundary(kerbs.deck[j])))[1::2]
    out = xy[i] - edge
    size = np.hypot(*out.T)
    # From outside inwards, from inside outwards: a quarter of a metre in from the edge.
    way = np.where(d > 0, -1.0, 1.0)[:, None] * out / np.maximum(size, 1e-6)[:, None]
    xy[i] = edge + np.where((size > 1e-3)[:, None], way * 0.25, 0)
    far, k = cKDTree(kerbs.top[:, :2]).query(xy[i])
    h[i] = np.where(far < 45, kerbs.top[k, 2], np.nan)
    return xy, h
