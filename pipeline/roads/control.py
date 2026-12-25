"""Who gives way: signals, stop signs, crossings and railway gates at the junctions of the graph."""
import numpy as np
import shapely

from .graph import CLASSES, leaving
from .sections import arc


def rank(e):
    return CLASSES[e["cls"]][1]


def drivable(e):
    return e["cls"] != "pedestrian"


class Control:
    """Junction clusters with their signals, and for every edge end the kind of control and its place."""

    def __init__(self, osm, E, nodes):
        self.E, self.nodes = E, nodes
        self.kind = {}
        for p in osm["points"]:
            t = p["tags"]
            h, r = t.get("highway"), t.get("railway")
            # many junctions have their signals noted only at the crossings for people
            k = "signal" if h == "traffic_signals" or (h == "crossing" and t.get("crossing") == "traffic_signals") else "stop" if h == "stop" else "yield" if h == "give_way" else "rail" if r in ("level_crossing", "tram_level_crossing") else None
            if k:
                self.kind[p["id"]] = (k, t, p["g"])
        self.on = {}  # special nodes inside an edge: (arc length, kind, tags)
        for i, e in E.items():
            for n in e["ids"]:
                if n in self.kind:
                    k, t, g = self.kind[n]
                    s = shapely.line_locate_point(shapely.LineString(e["p"]), g)
                    self.on.setdefault(i, []).append((float(s), k, t, n))
        self.cluster()
        self.ends, self.meets, self.stubs = {}, {}, {}
        for i, e in E.items():
            if not drivable(e):
                continue
            for end in (0, 1):
                self.ends[(i, end)] = self.at_end(e, end)

    def cut(self, E, nodes):
        """What was found out about some streets, without the rest of the city."""
        c = object.__new__(Control)
        c.E, c.nodes, c.kind, c.lit, c.meets, c.stubs = E, nodes, {}, self.lit, {}, {}
        c.on = {i: v for i, v in self.on.items() if i in E}
        c.ends = {k: v for k, v in self.ends.items() if k[0] in E}
        c.group, c.deg = ({n: d[n] for n in nodes} for d in (self.group, self.deg))
        return c

    def junction(self, i, end):
        """The node of the junction that traffic waits for at this end of a street."""
        return self.meets.get((i, end)) or (self.E[i]["a"] if end == 0 else self.E[i]["b"])

    def move(self, old, new):
        """The map cuts the street a few steps before the junction: traffic waits on the piece before."""
        if old == new or not self.ends.get(old):
            return
        self.meets[new] = self.junction(*old)
        self.ends[new], self.ends[old] = self.ends[old], None
        for _ in range(6):  # the pieces between the stop line and the junction belong to the same approach
            if old == new or old is None or old[0] not in self.E:
                break
            self.stubs[old] = new
            old = self.E[old[0]]["next"][1 - old[1]]

    def cluster(self):
        """Nodes of one crossing belong together: twin carriageways, slip lanes, staggered arms."""
        E, nodes = self.E, self.nodes
        root = {n: n for n in nodes}

        def find(x):
            while root[x] != x:
                root[x] = root[root[x]]
                x = root[x]
            return x

        deg = {n: sum(drivable(E[i]) and rank(E[i]) >= 2 for i, _ in v) for n, v in nodes.items()}
        self.deg = deg
        signal = {n for n, (k, _, _) in self.kind.items() if k == "signal"}
        for i, e in E.items():
            S = arc(e["p"])[-1]
            if S > 34 or rank(e) < 4 or e["a"] == e["b"]:
                continue
            busy = deg.get(e["a"], 0) >= 3 and deg.get(e["b"], 0) >= 3
            if busy and (S < 22 or {e["a"], e["b"]} & signal or any(k == "signal" for _, k, *_ in self.on.get(i, []))):
                root[find(e["a"])] = find(e["b"])
        self.group = {n: find(n) for n in nodes}
        # a signal on an approach speaks for the junction it leads to
        self.lit = set()
        for i, marks in self.on.items():
            e = self.E[i]
            S = arc(e["p"])[-1]
            for s, k, t, n in marks:
                if k != "signal":
                    continue
                if n in nodes and (deg.get(n, 0) >= 3 or self.walked(n)):
                    self.lit.add(self.group[n])
                    continue
                d = t.get("traffic_signals:direction")
                a, b = s, S - s
                to = e["a"] if d == "backward" else e["b"] if d == "forward" else (e["a"] if a < b else e["b"])
                if min(a, b) < (25 if t.get("highway") == "crossing" else 40) and deg.get(to, 0) >= 3:
                    self.lit.add(self.group[to])

    def walked(self, node):
        """Whether a street for people crosses a single street for cars here, as the Main Street mall and Beale Street do."""
        return self.deg.get(node) == 2 and any(not drivable(self.E[i]) for i, _ in self.nodes[node] if i in self.E)

    def at_end(self, e, end):
        """Control met by traffic that leaves the edge at this end: 'signal', 'stop', 'yield' or None."""
        node = e["a"] if end == 0 else e["b"]
        if e["oneway"]:
            d = next((x["dir"] for x in e["lanes"] if x["kind"] == "drive"), 1)
            if (d > 0) != (end == 1):
                return None
        arms = [(i, k) for i, k in self.nodes.get(node, []) if i in self.E and drivable(self.E[i]) and i != e["id"]]
        real = [a for a in arms if rank(self.E[a[0]]) >= 2]
        if self.group.get(node) in self.lit and rank(e) >= 2 and len(real) >= (1 if self.walked(node) else 2):
            # inside a cluster only the outer approaches have a stop line
            inner = all(self.group.get(n) == self.group[node] for n in (e["a"], e["b"]))
            return None if inner else "signal"
        S = arc(e["p"])[-1]
        for s, k, t, n in self.on.get(e["id"], []):
            if k in ("stop", "yield") and (S - s if end else s) < 25:
                d = t.get("direction")
                if d in (None, "both") or (d == "forward") == (end == 1):
                    return k
        if not real or e["tags"].get("junction") == "roundabout":
            return None
        ring = any(self.E[i]["tags"].get("junction") == "roundabout" for i, _ in real)
        if ring:
            return "yield"
        if rank(e) <= 1:
            return "stop" if len(real) >= 1 else None
        if len(real) < 2 or e["cls"] in ("motorway", "motorway_link", "trunk") and all(self.E[i]["cls"] in ("motorway", "motorway_link", "trunk") for i, _ in real):
            return None
        best = max(rank(self.E[i]) for i, _ in real)
        on = e["next"][end]
        if on and on[0] in self.E and rank(self.E[on[0]]) >= 2:
            # we carry straight on; whoever crosses decides
            cross = [rank(self.E[i]) for i, k in real if (i, k) != on]
            if not cross or max(cross) < rank(e) or (max(cross) == rank(e) and (len(cross) < 2 or self.senior(e, end, real, on))):
                return None
            return "stop"
        return "stop" if best >= rank(e) else None

    def senior(self, e, end, real, on):
        """Between equals the longer straight street has the right of way; the same answer from all four arms."""
        def reach(i, k):
            seen, total = set(), 0.0
            while i not in seen and total < 900:
                seen.add(i)
                total += arc(self.E[i]["p"])[-1]
                n = self.E[i]["next"][1 - k]
                if not n or n[0] not in self.E:
                    break
                i, k = n
            return total

        own = reach(e["id"], end) + reach(*on)
        other = [a for a in real if a != on]
        theirs = sum(reach(*a) for a in other)
        if abs(own - theirs) < 1:
            return e["way"] < min(self.E[a[0]]["way"] for a in other)
        return own > theirs


def crossings(osm, box):
    """Mapped street crossings: (line, tags)."""
    b = shapely.box(*box)
    out = []
    for w in osm["roads"]:
        t = w["tags"]
        if (t.get("footway") == "crossing" or t.get("cycleway") == "crossing" or t.get("path") == "crossing") and b.intersects(w["g"]):
            out.append((w["g"], t))
    return out


def paths(osm, box):
    """Ways for people that the map leads over a street without calling that a crossing."""
    b = shapely.box(*box)
    named = lambda t: "crossing" in (t.get("footway"), t.get("cycleway"), t.get("path"))
    return [w["g"] for w in osm["roads"] if w["tags"].get("highway") in ("footway", "cycleway", "path") and not named(w["tags"]) and "bridge" not in w["tags"] and "tunnel" not in w["tags"] and b.intersects(w["g"])]
