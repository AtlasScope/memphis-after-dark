"""Streets that no rule would guess: rebuilt after the map was last drawn, or with a promenade that looks like a lane.

Riverside Drive between Beale Street and Georgia Avenue reopened on 8 September 2025: one lane each way on the bluff
side, and beside them a lane that only leads to the car parking on the park side. The map still shows two carriageways
with two lanes each. The kerbs were read from the aerial picture of June 2025, the lines from press photographs
(traffic/riverside_drive_layout.json). Where along the road the groups of slanted stalls stand is assumed; their
number is not: 88.

Further north, from Adams Avenue to Beale Street, the concrete promenade above the landing lies hardly higher than the
street and is as bare as it, so that the kerb was taken for the top of the river wall. Its lines are written down in
riverside.json.
"""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely

from common import RAW

SOURCE = RAW / "traffic" / "riverside_drive_layout.json"
NORTH, WEST, EAST = 157920695, 1558987268, 180730801  # the mapped ways that are replaced
CROSSINGS = {589002149, 624402472, 1214360476}  # broad concrete ones, without paint
NEW = 9_000_000_000_000  # numbers of ways and nodes that the map does not have
PARTS = [(-50, 100, "plain"), (100, 155, "parallel"), (155, 167, "crossing"), (167, 300, "parallel"), (300, 439, "slanted"), (439, 452, "crossing"), (452, 735, "slanted"), (735, 748, "crossing"), (748, 882, "slanted"), (882, 1500, "plain")]
MEDIAN = (1187, 1372)  # the old planted strip still parts the road here
TONE = np.array([0.072, 0.075, 0.080])  # the new asphalt where the picture of June 2025 already shows it
LANES = [("drive", -1, 3.15), ("drive", 1, 2.95), ("buffer", 0, 1.6), ("drive", 1, 3.6), ("park", 0, 4.6)]
FROM_YELLOW = np.array([-3.15, 0.0, 2.95, 4.55, 8.15, 12.75])  # the same as offsets to the right, going south


@lru_cache
def plan():
    d = json.loads(SOURCE.read_text())
    line = lambda v: np.array(v, float)
    return dict(yellow=line(d["lines_xy"]["double_yellow_centre"]), inner=line(d["lines_xy"]["yellow_solid"]), outer=line(d["lines_xy"]["white_edge"]), west=line(d["measured"]["west_curb_xy"]), east=line(d["measured"]["east_curb_xy"]))


def along(line, m):
    """Point of a line of the plan, whose points lie 4 m apart, at a distance from Beale Street."""
    k = np.clip(np.asarray(m, float) / 4, 0, len(line) - 1)
    i = np.arange(len(line))
    return np.stack([np.interp(k, i, line[:, 0]), np.interp(k, i, line[:, 1])], -1)


def rebuilt(osm):
    """The map with the street as it is now."""
    by = {w["id"]: w for w in osm["roads"]}
    if WEST not in by or EAST not in by or not SOURCE.exists():
        return osm
    west, east = by[WEST], by[EAST]
    at = lambda w, k: np.asarray(w["g"].coords)[k, :2]
    P = plan()
    # joints that other streets need: number of the node, its place on the new middle line
    m = np.r_[np.arange(24.0, 1405.0, 4.0)]
    line = np.vstack([at(east, -1), along(P["yellow"], m), at(east, 0)])
    m = np.r_[-20.0, m, 1450.0]
    axis = shapely.LineString(line)
    S = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    joints = {east["nodes"][-1]: 0.0, east["nodes"][0]: S[-1]}
    used = {}
    for w in osm["roads"]:
        if w["id"] in (NORTH, WEST, EAST) or not w["nodes"]:
            continue
        for k, n in enumerate(w["nodes"]):
            used.setdefault(n, []).append((w, k))
    moved = {}
    for w in (west, east):
        for k, n in enumerate(w["nodes"]):
            if n in joints or n not in used or any("crossing" in (x["tags"].get("footway"), x["tags"].get("cycleway")) for x, _ in used[n]):
                continue
            joints[n] = float(shapely.line_locate_point(axis, shapely.Point(at(w, k))))
            moved[n] = np.asarray(shapely.line_interpolate_point(axis, joints[n]).coords[0])
    cuts = {s: n for n, s in joints.items()}
    for i, (a, _, _) in enumerate(PARTS[1:]):
        cuts[float(np.interp(a, m, S))] = NEW + 1000 + i
    order = sorted(cuts)
    tags = {k: v for k, v in east["tags"].items() if k not in ("oneway", "lanes", "maxspeed")}
    ways = []
    for i, (a, b) in enumerate(zip(order, order[1:])):
        kind = next(k for x, y, k in PARTS if x <= np.interp((a + b) / 2, S, m) < y)
        inner = np.arange(np.ceil(a / 12 + 0.4) * 12, b - 4, 12.0)
        p = np.array([shapely.line_interpolate_point(axis, x).coords[0] for x in (a, *inner, b)])
        nodes = [cuts[a], *(NEW + 10000 + 100 * i + k for k in range(len(inner))), cuts[b]]
        ways.append(dict(id=NEW + i, type=east.get("type"), nodes=nodes, g=shapely.LineString(p), tags={**tags, "oneway": "no", "lanes": "3", "lanes:forward": "2", "lanes:backward": "1", "maxspeed": "25 mph", "surface": "concrete" if kind == "crossing" else "asphalt", "rebuilt": kind}))
    out = []
    for w in osm["roads"]:
        if w["id"] in (NORTH, WEST, EAST):
            continue
        if w["id"] in CROSSINGS:
            w = dict(w, tags={**w["tags"], "crossing": "concrete"})
        for end in (0, -1):
            n = w["nodes"][end] if w["nodes"] else None
            if n in moved:
                p, nodes = np.asarray(w["g"].coords)[:, :2], list(w["nodes"])
                if np.hypot(*(p[end] - moved[n])) > 3:  # the old end stays as a bend on the way
                    bend = NEW + 1_000_000 + 2 * len(out) - end
                    p, nodes = (np.vstack([p[:1], p]), [n, bend, *nodes[1:]]) if end == 0 else (np.vstack([p, p[-1:]]), [*nodes[:-1], bend, n])
                p = p.copy()
                p[end] = moved[n]
                w = dict(w, g=shapely.LineString(p), nodes=nodes)
        out.append(w)
    soil = [(x, x + 8) for a, b, k in PARTS if k == "crossing" for x in (a - 9, b + 1)] + [MEDIAN]
    islands = []
    for a, b in soil:
        t = np.r_[np.arange(a, b, 4.0), b]
        i, o = along(P["inner"], t), along(P["outer"], t)
        d = (o - i) / np.hypot(*(o - i).T)[:, None]
        l, r = i + d * 0.15, (o - d * 0.15 if b - a < 20 else i + d * 1.35)
        islands.append(dict(id=NEW + 500 + len(islands), type="way", nodes=None, g=shapely.Polygon(np.vstack([l, r[::-1]])), tags={"area:highway": "traffic_island"}))
    return {**osm, "roads": out + ways, "areas": [*osm.get("areas", []), *islands]}


@lru_cache
def riverside():
    """Sections of Riverside Drive as they were read, and the lines that begin or end between two junctions."""
    d = json.loads((Path(__file__).parent / "riverside.json").read_text())
    for x in d["sections"]:
        x["tracks"], x["kerbs"] = ([shapely.LineString(v) for v in x[k]] for k in ("tracks", "kerbs"))
    return d


def offsets(line, q, n):
    """How far to the right of the places q, with normals n, a line runs. Beyond its ends it keeps its distance."""
    x = shapely.get_coordinates(shapely.line_interpolate_point(line, shapely.line_locate_point(line, shapely.points(q)))) - q
    beside = np.abs(x[:, 0] * n[:, 1] - x[:, 1] * n[:, 0]) < 0.6
    k = np.flatnonzero(beside)
    return np.interp(np.arange(len(q)), k, (x * n).sum(1)[k]) if len(k) else None


def along_river(edges):
    """Riverside Drive from Adams Avenue to Beale Street: kerbs, lanes and lines as they were read."""
    from . import lanes as paint
    from .sections import arc, normals

    sections = riverside()["sections"]
    for e in edges:
        near = [x for x in sections if x["way"] == e["way"]]
        S, p = arc(e["p"]), e["p"]
        if not near or p[0][1] < p[-1][1]:
            continue
        t = np.linspace(0, S[-1], max(2, int(S[-1] / 5) + 1))
        on = lambda v: np.column_stack([np.interp(t, S, v[:, 0]), np.interp(t, S, v[:, 1])])
        q, n = on(p), on(normals(p))
        n /= np.hypot(*n.T)[:, None]
        x = min(near, key=lambda x: x["tracks"][2].distance(shapely.Point(q[len(q) // 2])))
        rows = [offsets(v, q, n) for v in (*x["kerbs"], *x["tracks"])]
        if any(v is None or np.abs(v).max() > 16 for v in rows):
            continue
        e["L"], e["R"] = np.column_stack([t, -rows[0]]), np.column_stack([t, rows[1]])
        e["drawn"] = [np.column_stack([t, v]) for v in rows[2:]]
        b = np.array([np.median(v) for v in rows[2:]])
        way = {"t": "through", "l": "left", "r": "right"}
        e["lanes"] = [dict(kind="buffer" if c == "-" else "drive", dir={"b": -1, "f": 1, "-": 0}[c[0]], turn=frozenset(way[z] for z in c[1:]), width=float(w)) for c, w in zip(x["lanes"].split(), np.diff(b))]
        e["fit"] = dict(b=b, proof=1.0, width=float(np.median(np.diff(b))), W=float(b[-1] - b[0]))
        e["lines"] = [(int(k), getattr(paint, v.upper())) for k, v in x["lines"].items()]
        e["bends"] = list(np.arange(40.0, S[-1] - 20, 40.0))
        e["measured"], e["step"], e["painted"] = [True, True], [0.15, 0.15], True


def strokes():
    """Kind, points and width of the lines on Riverside Drive that no block has from end to end."""
    from . import lanes as paint

    return [(getattr(paint, x["kind"].upper()), np.array(x["line"]), 0.36 if x["kind"] == "double_yellow" else 0.12) for x in riverside()["strokes"]]


def dress(edges):
    """Kerbs, lanes and lines of these streets."""
    from . import lanes as paint
    from .sections import arc, at, normals

    along_river(edges)
    mine = [e for e in edges if "rebuilt" in e["tags"]]
    if not mine:
        return
    P = plan()
    side = {"L": P["east"], "R": P["west"]}
    for e in mine:
        k = e["next"][0]
        f = edges[k[0]] if k else None
        if f is not None and "rebuilt" not in f["tags"] and k[1] == 1:  # from the wider street north of Beale Street
            p, n = f["p"][-1], normals(f["p"])[-1]
            for s, sg in (("L", -1), ("R", 1)):
                side[s] = np.vstack([p + n * sg * float(at(f[s], f["length"])), side[s]])
    for e in mine:
        S, p = arc(e["p"]), e["p"]
        t = np.linspace(0, S[-1], max(2, int(S[-1] / 4) + 1))
        q = shapely.points(np.interp(t, S, p[:, 0]), np.interp(t, S, p[:, 1]))
        for s in "LR":
            e[s] = np.column_stack([t, shapely.distance(q, shapely.LineString(side[s]))])
        kind = e["tags"]["rebuilt"]
        e["lanes"] = [dict(kind=k, dir=d, turn=frozenset(), width=w) for k, d, w in LANES]
        if kind in ("parallel", "slanted"):
            e["lanes"][-1].update(tagged=True, angle=0 if kind == "parallel" else 45, back=True, group=8, gap=32.0)
        else:
            e["lanes"][-1]["kind"] = "buffer"
        e["fit"] = dict(b=FROM_YELLOW.copy(), proof=1.0, width=3.0, W=float(FROM_YELLOW[-1] - FROM_YELLOW[0]))
        e["lines"] = [] if kind == "crossing" else [(1, paint.DOUBLE_YELLOW), (2, paint.SOLID), (3, paint.YELLOW)]
        e["measured"], e["step"], e["painted"], e["tone"] = [True, True], [0.15, 0.15], True, None if kind == "crossing" else TONE
