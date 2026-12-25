"""Overhead line of the trolley: poles, bracket arms, the contact wire, and shelters at the stops.

The survey shows only a handful of the poles, so their places are reconstructed after photographs: one about
every 30 m, closer in curves; between the tracks where the Main Street mall leaves room for them, elsewhere
at the kerb or beside the ballast, with an arm that reaches over both tracks.
"""
import numpy as np
import shapely
from scipy.spatial import cKDTree

from . import rail
from .graph import CLASSES
from .sections import arc, normals
from .source import CORE

SPACING = 30.0
WIRE = 5.75  # contact wire above the rails
ARM = 0.62  # arm above the wire
POLE, SHELTER = 0, 1
ROOM = 4.0  # metres between two tracks that let a pole stand between them


def lines(R):
    """Trolley tracks in the core: number and line."""
    x0, y0, x1, y1 = CORE
    ok = lambda l: rail.kind(R.edges[l["who"][0]]["tags"]) == rail.TRAM and l["s"][-1] > 12 and (l["p"].min(0) > (x0, y0)).all() and (l["p"].max(0) < (x1, y1)).all()
    return {k: l for k, l in enumerate(R.lines) if ok(l)}


def supports(R):
    """Places along the tracks that need a pole: line, arc length, and the parallel track served by the same one.

    A place is worked out from the whole line, so that every block of the city finds the same ones."""
    L = lines(R)
    if not L:
        return []
    P = np.vstack([l["p"] for l in L.values()])
    K = np.concatenate([np.full(len(l["p"]), k) for k, l in L.items()])
    J = np.concatenate([np.arange(len(l["p"])) for l in L.values()])
    N = np.vstack([normals(l["p"], 1.0) for l in L.values()])
    tree = cKDTree(P)
    out = []
    for k, l in L.items():
        p, s, n = l["p"], l["s"], normals(l["p"], 1.0)
        other, off, at_ = np.full(len(p), -1), np.zeros(len(p)), np.zeros(len(p), int)
        led = np.zeros(len(p), bool)  # another track looks after this stretch
        for i, near in enumerate(tree.query_ball_point(p, 7.5)):
            for j in near:
                if K[j] == k or abs(N[j] @ n[i]) < 0.96:
                    continue
                d = float((P[j] - p[i]) @ n[i])
                if abs((P[j] - p[i]) @ [-n[i][1], n[i][0]]) > 1.2:
                    continue
                if abs(d) < 1.8:
                    led[i] |= K[j] < k
                elif other[i] < 0 or abs(d) < abs(off[i]):
                    other[i], off[i], at_[i] = K[j], d, J[j]
        led |= (other >= 0) & (other < k)
        head = np.unwrap(np.arctan2(*np.gradient(p, axis=0).T[::-1]))
        bend = np.abs(np.gradient(head, np.maximum(s, 0))) if len(p) > 2 else np.zeros(len(p))
        z = min(6.0, s[-1] / 2)
        while z < s[-1] - 1:
            i = int(np.clip(np.searchsorted(s, z), 0, len(p) - 1))
            if not led[i]:
                out.append(dict(line=k, s=float(z), other=int(other[i]), off=float(off[i])))
            ahead = bend[(s >= z) & (s <= z + 20)]
            z += float(np.clip(np.sqrt(8 * 0.3 / max(ahead.max() if len(ahead) else 0, 1e-3)), 8, SPACING))
    return out


def place(l, s):
    p, n = l["p"], normals(l["p"], 1.0)
    f = lambda v: float(np.interp(s, l["s"], v))
    m = np.array([f(n[:, 0]), f(n[:, 1])])
    return np.array([f(p[:, 0]), f(p[:, 1])]), m / max(np.hypot(*m), 1e-9), f(l["h"]) + rail.HEAD


class Overhead:
    """Poles and wires of one block. `c` is the block with its pavement, houses and heights."""

    def __init__(self, c):
        self.c, self.poles, self.held, self.bars = c, [], [], []
        L = lines(c.rails)
        todo = [x for x in c.supports if c.mine(place(L[x["line"]], x["s"])[0])]
        cross = np.array([shapely.LineString(e["p"]).buffer(5.5) for e in c.E.values() if e["level"] == 0 and CLASSES[e["cls"]][1] >= 2 and e["cls"] != "pedestrian"], dtype=object)
        self.cross = shapely.union_all(cross)
        shapely.prepare(self.cross)
        for x in todo:
            self.pole(L, x)

    def free(self, q, middle):
        g = shapely.Point(q)
        if middle:
            return not self.cross.intersects(g)
        return not self.c.paint.U.dwithin(g, 0.35) and not len(self.c.house_tree.query(g, predicate="dwithin", distance=0.35))

    def spot(self, L, x):
        """Foot of the pole: along the track until it stands free, on the side that needs the shorter arm."""
        l = L[x["line"]]
        other, off = x["other"], x["off"]
        middle = other >= 0 and abs(off) >= ROOM
        best = None
        for step in (0, 3, -3, 6, -6, 9, -9):
            s = x["s"] + step
            if not 0 <= s <= l["s"][-1]:
                continue
            p, n, h = place(l, s)
            if middle and self.free(q := p + n * off / 2, True):
                return s, p, n, h, q
            for sg in (-1, 1):
                past = abs(off) if other >= 0 and off * sg > 0 else 0.0
                for d in np.arange(2.3, 9.5, 0.3):
                    q = p + n * sg * (past + d)
                    if self.free(q, False):
                        cost = past + d + abs(step) * 0.25
                        if best is None or cost < best[0]:
                            best = cost, (s, p, n, h, q)
                        break
            if best and best[0] < 8:
                break
        return best[1] if best else None

    def pole(self, L, x):
        found = self.spot(L, x)
        if found is None:
            return
        s, p, n, h, foot = found
        up = float(self.c.outside(foot[None])[0]) - 0.03
        wires = [(x["line"], s, p, h + WIRE)]
        if x["other"] >= 0:
            o = L[x["other"]]
            q = p + n * x["off"]
            i = int(np.hypot(*(o["p"] - q).T).argmin())
            if np.hypot(*(o["p"][i] - q)) < 2.5:
                wires.append((x["other"], float(o["s"][i]), o["p"][i], float(o["h"][i]) + rail.HEAD + WIRE))
        arm = max(w[3] for w in wires) + ARM
        top = max(up + 8.0, arm + 0.9)
        self.poles.append((foot, up, POLE, float(np.arctan2(n[1], n[0])), top - up))
        self.held += wires
        bar = lambda a, ha, b, hb, r: self.bars.append((*a, ha, *b, hb, r))
        # an arm over the tracks on each side of the pole, tied to its top, and an insulated hanger at every wire
        side = {}
        for _, _, q, z in wires:
            d = float((q - foot) @ n)
            side[np.sign(d)] = max(side.get(np.sign(d), 0), abs(d) + 0.35)
            bar(q, arm, q, z, 0.012)
        for sg, r in side.items():
            tip = foot + n * sg * r
            bar(foot, arm, tip, arm, 0.045)
            bar(foot, top - 0.25, foot + n * sg * r * 0.72, arm + 0.03, 0.010)


def shelters(c):
    """A roof on posts beside the track at every stop on the mall and along South Main, unless the city has a building there."""
    L = lines(c.rails)
    out = []
    for p in c.osm["points"]:
        q = np.asarray(p["g"].coords[0])[:2]
        if p["tags"].get("railway") != "tram_stop" or not c.mine(q):
            continue
        k = min(L, key=lambda k: np.hypot(*(L[k]["p"] - q).T).min(), default=None)
        if k is None or np.hypot(*(L[k]["p"] - q).T).min() > 3:
            continue
        l = L[k]
        s0 = float(l["s"][np.hypot(*(l["p"] - q).T).argmin()])
        for step in (0, 5, -5, 10, -10, 16, -16):
            s = s0 + step
            if not 6 < s < l["s"][-1] - 6:
                continue
            a, n, h = place(l, s)
            u = np.array([-n[1], n[0]])
            done = False
            for sg in (1, -1):
                for d in (3.9, 4.6, 5.4):
                    m = a + n * sg * d
                    g = shapely.Polygon([m + u * x + n * y for x, y in ((-3.6, -1.3), (3.6, -1.3), (3.6, 1.3), (-3.6, 1.3))])
                    if c.paint.U.intersects(g) or len(c.house_tree.query(g, predicate="dwithin", distance=0.8)):
                        continue
                    out.append((m, float(c.outside(m[None])[0]), SHELTER, float(np.arctan2(u[1], u[0])), 0.0))
                    done = True
                    break
                if done:
                    break
            if done:
                break
    return out
