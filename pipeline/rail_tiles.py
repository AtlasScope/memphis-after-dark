"""Gives the rails in finished street tiles the heights that the lines of roads/rail.py have now.

    python pipeline/rail_tiles.py          changes public/data/roads/near and wide in place, in about two minutes

Building the street tiles takes hours, and rails are a small part of them. When only the heights of the lines have changed,
this writes what a full build would write: every piece of rail finds its line again by its place on the map, which stays.
Rails set into streets keep the height of the paving, except where that belongs to a lower street beside or below a trolley.
Running it twice changes nothing more. Needs MAD_RAW and MAD_WORK like roads.py, and rail_paths.py must follow.

The lines are kept in MAD_WORK/city_rails.pkl: delete that file when roads/rail.py has changed, and allow five minutes more.
"""
import numpy as np
from scipy.spatial import cKDTree

from common import OUT
from rail_level import flush
from roads import earthworks, rail
from roads.pack import COLUMNS, decode, encode, thin

CROSSING = 5  # kind of a piece in the panels of a level crossing
OFF = 0.15  # metres that a piece may lie beside its line: the steps of the coarse tiles


class Lines:
    """The lines with their heights, and which of them passes a place."""

    def __init__(self):
        self.all = rail.city().lines
        self.tram = [rail.kind(e["tags"]) == rail.TRAM for e in rail.city().edges]
        dots, who, along = [], [], []
        for i, l in enumerate(self.all):
            t = np.unique(np.r_[np.arange(0, l["s"][-1], 0.5), l["s"][-1]])
            dots.append(self.plan(i, t))
            who.append(np.full(len(t), i))
            along.append(t)
        self.tree, self.who, self.along = cKDTree(np.vstack(dots)), np.concatenate(who), np.concatenate(along)

    def plan(self, i, t):
        l = self.all[i]
        return np.stack([np.interp(t, l["s"], l["p"][:, 0]), np.interp(t, l["s"], l["p"][:, 1])], -1)

    def height(self, i, t):
        return np.interp(t, self.all[i]["s"], self.all[i]["h"])

    def place(self, i, p, guess):
        """Metres along line i nearest to a point, close to a guess, and the distance."""
        t = np.linspace(max(guess - 1.5, 0), min(guess + 1.5, self.all[i]["s"][-1]), 151)
        d = np.hypot(*(self.plan(i, t) - p).T)
        return t[d.argmin()], d.min()

    def find(self, p):
        """The line under a piece of rail and the metres of its first and last point, or None."""
        ends = []
        for q in (p[0], p[-1]):
            at = {}
            for k in sorted(self.tree.query_ball_point(q, 0.8), key=lambda k: -np.hypot(*(self.tree.data[k] - q))):
                at[self.who[k]] = self.along[k]
            ends.append(at)
        found = []
        for i in ends[0].keys() & ends[1].keys():
            (a, x), (b, y) = self.place(i, p[0], ends[0][i]), self.place(i, p[-1], ends[1][i])
            if max(x, y) < OFF and b > a + 0.05:
                found.append((x + y, i, a, b))
        return min(found)[1:] if found else None


def laid(lines, p, h, kind, tolerance):
    """One piece as it must be now: a list of (points, heights, kind), or None where nothing changes or no line is found."""
    hit = lines.find(p)
    if hit is None:
        return None
    i, a, b = hit
    t = np.unique(np.r_[np.arange(a, b, 1.0), b])
    q, v = lines.plan(i, t), lines.height(i, t)
    reach = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    old = np.interp((t - a) / (b - a), reach / reach[-1], h)
    if kind in (rail.STREET, CROSSING):
        if not lines.tram[lines.all[i]["who"][0]]:
            return None
        if np.median(v - old) > 2:
            kind = rail.BRIDGE
        else:
            v = flush(v, old)
    if np.abs(v - old).max() < 1.5 * tolerance[2]:
        return None
    middle, cut = (t[1:] + t[:-1]) / 2, np.array([0, len(t) - 1])
    over = np.zeros(len(middle), bool)
    if kind in (rail.MAIN, rail.YARD):
        over = earthworks.spanned((q[1:] + q[:-1]) / 2, (v[1:] + v[:-1]) / 2)
        if "open" in lines.all[i]:
            over = over | (np.interp(middle, lines.all[i]["s"], lines.all[i]["open"].astype(float)) > 0.5)
        cut = np.r_[0, np.flatnonzero(np.diff(over.astype(int))) + 1, len(middle)]
    out = []
    for x, y in zip(cut, cut[1:]):
        w = np.column_stack([q, v])[x:y + 1]
        w = w[thin(w, np.array(tolerance))]
        out.append((w[:, :2], w[:, 2], rail.BRIDGE if over[x] else kind))
    return out


def relay(tiles, tolerance, lines=None):
    """Lays the rails anew in a set of tiles {(x, y): bytes}, in place. `tolerance`: metres aside twice and in height that a
    piece may be simplified by, as in core.py and wide.py. Returns the metres that have changed."""
    lines, changed = lines or Lines(), 0.0
    for key, raw in tiles.items():
        head, cols = decode(raw)
        c = dict(zip(COLUMNS, cols))
        if not len(c["track.n"]):
            continue
        east, north, low, step, rise = head
        p, h = np.stack([east + c["track.x"] * step, north + c["track.y"] * step], 1), low + c["track.h"] * rise
        ends, new, moved = np.cumsum(c["track.n"]), [], 0.0
        for a, b, kind in zip(np.r_[0, ends[:-1]], ends, c["track.kind"]):
            if b - a > 1 and (parts := laid(lines, p[a:b], h[a:b], int(kind), tolerance)):
                moved += np.hypot(*np.diff(p[a:b], axis=0).T).sum()
                new += [(q, v, k, np.full(len(v), 128)) for q, v, k in parts]
            else:
                new.append((p[a:b], h[a:b], int(kind), c["track.tilt"][a:b]))
        if not moved:
            continue
        changed += moved
        q, v = np.vstack([x[0] for x in new]), np.concatenate([x[1] for x in new])
        whole = lambda x: np.round(x).astype(np.int64)
        c.update({
            "track.n": np.array([len(x[1]) for x in new]), "track.kind": np.array([x[2] for x in new]),
            "track.x": whole((q[:, 0] - east) / step), "track.y": whole((q[:, 1] - north) / step), "track.h": whole((v - low) / rise),
            "track.tilt": np.concatenate([x[3] for x in new]),
        })
        tiles[key] = encode(head, [c[k] for k in COLUMNS])
    return changed


NEAR, WIDE = (0.02, 0.02, 0.012), (0.05, 0.05, 0.04)

if __name__ == "__main__":
    lines = Lines()
    for folder, tolerance in (("near", NEAR), ("wide", WIDE)):
        paths = sorted((OUT / "roads" / folder).glob("*.bin"))
        tiles = {f: f.read_bytes() for f in paths}
        before = dict(tiles)
        metres = relay(tiles, tolerance, lines)
        for f in paths:
            if tiles[f] != before[f]:
                f.with_suffix(".new").write_bytes(tiles[f])
                f.with_suffix(".new").replace(f)
        print(f"{folder}: {metres / 1000:.1f} km of rail laid anew in {sum(tiles[f] != before[f] for f in paths)} of {len(paths)} tiles", flush=True)
