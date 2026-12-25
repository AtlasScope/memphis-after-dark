"""The street graph: ways cut at junctions, smooth centre lines and a lane layout for every piece."""
import re

import numpy as np

# class: (code, rank, lane width, default lanes per direction, speed limit mph, kerb radius)
CLASSES = {
    "motorway": (0, 9, 3.66, 2, 55, 12),
    "motorway_link": (1, 7, 4.2, 1, 40, 12),
    "trunk": (2, 8, 3.5, 2, 45, 9),
    "trunk_link": (3, 6, 4.0, 1, 35, 9),
    "primary": (4, 7, 3.3, 2, 40, 8),
    "primary_link": (5, 5, 4.0, 1, 30, 9),
    "secondary": (6, 6, 3.3, 2, 40, 7),
    "secondary_link": (7, 4, 4.0, 1, 30, 9),
    "tertiary": (8, 5, 3.3, 1, 35, 6.5),
    "tertiary_link": (9, 4, 4.0, 1, 30, 8),
    "unclassified": (10, 4, 3.3, 1, 30, 6),
    "residential": (11, 3, 3.3, 1, 25, 5.5),
    "living_street": (12, 2, 3.0, 1, 15, 4),
    "service": (13, 1, 3.0, 1, 15, 4),
    "alley": (14, 1, 2.0, 1, 10, 2.5),
    "driveway": (15, 0, 2.4, 1, 10, 3),
    "parking_aisle": (16, 0, 3.3, 1, 10, 3),
    "busway": (17, 2, 3.5, 1, 20, 6),
    "pedestrian": (18, 2, 3.3, 1, 5, 4),
    "trail": (19, 0, 1.25, 1, 10, 3),  # cycle and foot paths of the wider city, see wide.py; no part of the network
}
CODE = {k: v[0] for k, v in CLASSES.items()}
NAMES = {v[0]: k for k, v in CLASSES.items()}


def number(v, default=None):
    m = re.match(r"\s*(-?\d+(?:\.\d+)?)", v or "")
    return float(m.group(1)) if m else default


def metres(v):
    if not v:
        return None
    m = re.match(r"\s*(\d+)'\s*(\d+)?", v)
    if m:
        return int(m.group(1)) * 0.3048 + int(m.group(2) or 0) * 0.0254
    x = number(v)
    return None if x is None else x * 0.3048 if "ft" in v else x


def road_class(t):
    h = t.get("highway")
    if h == "service":
        s = t.get("service")
        return s if s in ("alley", "driveway", "parking_aisle") else "driveway" if s in ("drive-through",) else "service"
    if h == "road":
        return "unclassified"
    return h if h in CLASSES else None


def turns(v, n):
    """turn:lanes as one set of directions per lane, left to right in the direction of travel."""
    if not v:
        return [frozenset()] * n
    out = [frozenset(x for x in p.split(";") if x and x != "none") for p in v.split("|")]
    return out if len(out) == n else (out + [frozenset()] * n)[:n]


def layout(t, cls):
    """Lanes from the left kerb to the right kerb, seen along the way: dict(kind, dir, turn, width)."""
    _, _, w, per, _, _ = CLASSES[cls]
    oneway = t.get("oneway") in ("yes", "-1", "1", "true") or t.get("junction") == "roundabout" or cls in ("motorway", "motorway_link") and t.get("oneway") != "no"
    back = t.get("oneway") == "-1"
    total = number(t.get("lanes"))
    total = int(total) if total else None
    both = int(number(t.get("lanes:both_ways"), 0) or 0)
    lane = lambda kind, d, turn=frozenset(), width=w: dict(kind=kind, dir=d, turn=turn, width=width)
    if oneway:
        n = total or (per if cls in ("motorway", "trunk") else 1 if cls.endswith("_link") or cls in ("alley", "driveway", "parking_aisle", "service", "residential", "unclassified") else 2)
        tl = turns(t.get("turn:lanes") or t.get("turn:lanes:forward"), n)
        d = -1 if back else 1
        lanes = [lane("drive", d, x) for x in (tl[::-1] if back else tl)]
    else:
        f, b = number(t.get("lanes:forward")), number(t.get("lanes:backward"))
        if not both and "both_ways" in (t.get("turn:lanes:both_ways", "") + t.get("lanes:both_ways", "")):
            both = 1
        if total is None:
            total = int((f or per) + (b or per) + both) if cls not in ("alley", "driveway") else 1
        if t.get("turn:lanes:both_ways") and not both:
            both = 1
        if f is None and b is None:
            if not both and total % 2 == 1 and total >= 3:
                both = 1  # an odd count on a two-way street here nearly always means a centre turn lane
            f = (total - both) / 2
            b = f
        elif f is None:
            f = total - both - b
        elif b is None:
            b = total - both - f
        f, b = max(0, int(round(f))), max(0, int(round(b)))
        if total == 1 or f + b == 0:
            lanes = [lane("drive", 0, width=2 * w if cls != "alley" else 2 * w)]
        else:
            tf, tb = turns(t.get("turn:lanes:forward"), f), turns(t.get("turn:lanes:backward"), b)
            lanes = [lane("drive", -1, x) for x in tb[::-1]] + [lane("both", 0, frozenset(["left"]), 3.4) for _ in range(both)] + [lane("drive", 1, x) for x in tf]
    for side in ("left", "right"):
        extra = []
        c = t.get(f"cycleway:{side}") or t.get("cycleway:both") or (t.get("cycleway") if t.get("cycleway") in ("lane", "track") else None)
        if c in ("lane", "track"):
            cw = metres(t.get(f"cycleway:{side}:width") or t.get("cycleway:both:width") or t.get("cycleway:width")) or 1.6
            buf = metres(t.get(f"cycleway:{side}:buffer") or t.get("cycleway:both:buffer") or t.get("cycleway:buffer")) or 0
            if buf > 0.2:
                extra.append(lane("buffer", 0, width=buf))
            extra.append(lane("bike", 1 if side == "right" or oneway else -1, width=cw))
        p = t.get(f"parking:lane:{side}") or t.get("parking:lane:both") or t.get(f"parking:{side}") or t.get("parking:both")
        o = t.get(f"parking:{side}:orientation") or t.get("parking:both:orientation") or p
        if p and p not in ("no", "none", "no_parking", "no_stopping", "separate", "no_standing", "fire_lane"):
            pw = metres(t.get(f"parking:lane:{side}:width")) or {"diagonal": 5.2, "perpendicular": 5.4}.get(o, 2.3)
            extra.append(dict(lane("park", 0, width=pw), angle={"diagonal": 45, "perpendicular": 90}.get(o, 0), tagged=True))
        lanes = extra[::-1] + lanes if side == "left" else lanes + extra
    return lanes, oneway


def smooth(p, before=None, after=None, tol=0.03, fixed=True):
    """A curve through the mapped points: straights stay straight, kinks become arcs."""
    p = np.asarray(p, np.float64)
    keep = np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 0.05]
    p = p[keep]
    if len(p) < 2:
        return p
    q = np.vstack([[before if before is not None else 2 * p[0] - p[1]], p, [after if after is not None else 2 * p[-1] - p[-2]]])
    d = np.diff(q, axis=0)
    L = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)
    u = d / L[:, None]
    cos = (u[:-1] * u[1:]).sum(1)
    t = u[:-1] + u[1:]
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-6)[:, None]
    sharp = cos < 0.64  # 50 degrees: a corner, not a bend
    h = 0.36 * np.minimum(L[:-1], L[1:])
    out = [p[:1]]
    for i in range(len(p) - 1):
        a, b = p[i], p[i + 1]
        ta, tb = (u[i + 1] if sharp[i] else t[i]), (u[i + 1] if sharp[i + 1] else t[i + 1])
        bend = max(abs(np.cross(np.r_[ta, 0], np.r_[u[i + 1], 0])[2]), abs(np.cross(np.r_[tb, 0], np.r_[u[i + 1], 0])[2]))
        if bend < 0.004:
            out.append(b[None])
            continue
        n = int(np.clip(np.ceil(np.sqrt(L[i + 1] * bend / (4 * tol))), 1, 24))
        s = (np.arange(1, n + 1) / n)[:, None]
        c0, c1 = a + ta * h[i], b - tb * h[i + 1]
        out.append((1 - s) ** 3 * a + 3 * (1 - s) ** 2 * s * c0 + 3 * (1 - s) * s * s * c1 + s ** 3 * b)
    return np.vstack(out)


def level(t):
    if t.get("tunnel") in ("yes", "culvert"):
        return min(-1, int(number(t.get("layer"), -1)))
    if t.get("bridge") not in (None, "no"):
        return max(1, int(number(t.get("layer"), 1)))
    return 0


def build(osm, box):
    """Edges between junctions. Each: id, key, way, tags, cls, a, b (node ids), p (points), lanes, oneway, level."""
    ways = []
    for w in osm["roads"]:
        c = road_class(w["tags"])
        if c is None or w["tags"].get("area") == "yes" or w["nodes"] is None or len(w["nodes"]) < 2:
            continue
        b = w["g"].bounds
        if b[0] > box[2] or b[2] < box[0] or b[1] > box[3] or b[3] < box[1]:
            continue
        ways.append((w, c))
    use = {}
    for w, _ in ways:
        n = w["nodes"]
        for i, k in enumerate(n):
            use[k] = use.get(k, 0) + (2 if i in (0, len(n) - 1) else 1)
    # a way end that only touches one other way end is not a junction, but tags change there: keep the cut
    edges, at = [], {}
    for w, c in ways:
        n, p = w["nodes"], np.asarray(w["g"].coords)
        cuts = [0] + [i for i in range(1, len(n) - 1) if use[n[i]] > 1] + [len(n) - 1]
        lanes, oneway = layout(w["tags"], c)
        for i, j in zip(cuts, cuts[1:]):
            q = p[i:j + 1]
            if np.hypot(*np.diff(q, axis=0).T).sum() < 0.3:
                continue
            e = dict(id=len(edges), key=(w["id"], n[i], n[j]), way=w["id"], tags=w["tags"], cls=c, a=n[i], b=n[j], ids=tuple(n[i:j + 1]), p=q, lanes=[dict(x) for x in lanes], oneway=oneway, level=level(w["tags"]))
            edges.append(e)
            at.setdefault(n[i], []).append((e["id"], 0))
            at.setdefault(n[j], []).append((e["id"], 1))
    return edges, at


def leaving(e, end, reach=12.0):
    """Unit vector that points away from the node along the edge, averaged over the first metres."""
    p = e["p"] if end == 0 else e["p"][::-1]
    d = np.hypot(*np.diff(p, axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    r = min(reach, s[-1])
    q = np.array([np.interp(r, s, p[:, 0]), np.interp(r, s, p[:, 1])]) - p[0]
    return q / max(np.hypot(*q), 1e-9)


def strokes(edges, at):
    """For every edge end the edge end that carries straight on, or None: (edge, end) -> (edge, end)."""
    out = {}
    for node, ends in at.items():
        if len(ends) < 2:
            continue
        v = [leaving(edges[i], k) for i, k in ends]
        c = []
        for x in range(len(ends)):
            for y in range(x + 1, len(ends)):
                turn = np.degrees(np.arccos(np.clip(-(v[x] @ v[y]), -1, 1)))
                if turn > 42:
                    continue
                a, b = edges[ends[x][0]], edges[ends[y][0]]
                same = a["tags"].get("name") is not None and a["tags"].get("name") == b["tags"].get("name")
                ra, rb = CLASSES[a["cls"]][1], CLASSES[b["cls"]][1]
                c.append((turn + (0 if same else 14) + 6 * abs(ra - rb) - 2 * min(ra, rb), x, y))
        used = set()
        for _, x, y in sorted(c):
            if x in used or y in used:
                continue
            used |= {x, y}
            out[ends[x]], out[ends[y]] = ends[y], ends[x]
    return out


def curves(edges, at, tol=0.03):
    """Replaces the mapped polylines by smooth centre lines that run on through junctions."""
    on = strokes(edges, at)
    far = lambda k: (edges[k[0]]["p"][1] if k[1] == 0 else edges[k[0]]["p"][-2]) if k else None
    for e in edges:
        e["q"] = smooth(e["p"], far(on.get((e["id"], 0))), far(on.get((e["id"], 1))), tol)
    for e in edges:
        e["p"] = e.pop("q")
        e["next"] = (on.get((e["id"], 0)), on.get((e["id"], 1)))
    return on


def phases(edges):
    """Where the pattern of broken lines and slabs stands at the beginning of every street, so that it runs on from one
    to the next: e["phase"], to which the metres along the street are added. The patterns look the same both ways."""
    E = {e["id"]: e for e in edges}
    size = {i: float(np.hypot(*np.diff(e["p"], axis=0).T).sum()) for i, e in E.items()}
    done = set()
    for i in sorted(E):
        if i in done:
            continue
        i0, end, seen = i, 0, {i}
        while (k := E[i0]["next"][end]) and k[0] in E and k[0] not in seen:  # back to where the street begins
            i0, end = k[0], 1 - k[1]
            seen.add(i0)
        s = 0.0
        while i0 not in done:
            done.add(i0)
            E[i0]["phase"] = s if end == 0 else -(s + size[i0])
            s += size[i0]
            k = E[i0]["next"][1 - end]
            if not k or k[0] not in E:
                break
            i0, end = k
