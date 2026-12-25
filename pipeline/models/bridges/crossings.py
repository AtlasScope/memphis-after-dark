"""Writes src/city/crossings.json: lanes, tracks, paths and clearances on the river bridges, for everything that moves on them."""
import json

import numpy as np

from . import lines as L
from .kit import unit
from .lines import smooth
from .mud import BEAM, WALLS


def thin(p, tol=0.03):
    """Drops points that a straight line between their neighbours replaces (Douglas and Peucker)."""
    keep = np.zeros(len(p), bool)
    keep[[0, -1]] = True
    todo = [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = p[b] - p[a]
        n = np.dot(d, d)
        q = p[a + 1:b] - p[a]
        t = np.clip(q @ d / max(n, 1e-9), 0, 1)
        e = np.linalg.norm(q - t[:, None] * d, axis=1)
        i = int(np.argmax(e))
        if e[i] > tol:
            i += a + 1
            keep[i] = True
            todo += [(a, i), (i, b)]
    return p[keep]


def rows(p, tol=0.03):
    """Scene points to east, north, up."""
    q = thin(np.asarray(p, float), tol)
    return np.round(np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1), 2).tolist()


def chain(D, names):
    """Several decks end to end as one loft at 5 m steps, with the name of the deck at each station."""
    out, tag = [], []
    for n in names:
        k = L.resample(D[n], 5.0)
        out.append(k if not out else k[1:])
        tag += [n] * len(out[-1])
    return np.concatenate(out), np.array(tag)


def lane(k, offset, blend=9):
    """A line at `offset` metres to the right of the centre line; steps in the offset become gentle lane shifts."""
    o = np.broadcast_to(np.asarray(offset, float), len(k)).copy()
    if blend and np.ptp(o) > 0:
        w = np.hanning(blend * 2 + 1)
        o = np.convolve(np.pad(o, blend, mode="edge"), w / w.sum(), mode="valid")
    c, r, l = k[:, 0], k[:, 1], k[:, 2]
    t = L.right_of(L.directions(c))
    wr, wl = np.sum((r - c) * t, 1), np.sum((c - l) * t, 1)
    y = np.where(o > 0, c[:, 1] + (r[:, 1] - c[:, 1]) * o / np.maximum(wr, 1), c[:, 1] - (l[:, 1] - c[:, 1]) * o / np.maximum(wl, 1))
    p = c + t * o[:, None]
    p[:, 1] = y
    return p


def edges(k):
    """Distances from the centre line to the right and the left curb."""
    c, r, l = k[:, 0], k[:, 1], k[:, 2]
    t = L.right_of(L.directions(c))
    return np.sum((r - c) * t, 1), np.sum((c - l) * t, 1)


def metres_on(points, p):
    """How far along a line the place nearest to p lies."""
    q = np.asarray(points, float)
    a, d = q[:-1], np.diff(q, axis=0)
    n = np.linalg.norm(d, axis=1)
    t = np.clip(np.sum((p - a) * d, 1) / np.maximum(n * n, 1e-9), 0, 1)
    i = int(np.argmin(np.linalg.norm(a + d * t[:, None] - p, axis=1)))
    return round(float(n[:i].sum() + n[i] * t[i]), 1)


def interstate(D):
    """Lanes of I-40 with the ramps, in the middle between the painted lines of deso.py."""
    out = {}

    def add(name, pts, direction, after=(), width=3.6, speed=55, kind="through", leaves=None, joins=None):
        out[name] = {"id": name, "bridge": "hernando_de_soto", "road": "I-40", "direction": direction, "kind": kind, "width": width, "mph": speed, "next": list(after), "points": smooth(pts)}
        if leaves:
            out[name]["leaves"] = leaves
        if joins:
            out[name]["joins"] = joins

    main, tag = chain(D, ["i40_relief_viaduct", "i40_embankment", "i40_girders", "i40_arches", "i40_trunk", "i40_main_a", "i40_main_b", "i40_main_c"])
    x = main[:, 0, 0]
    dr, dl = edges(main)
    here = lambda *names: np.isin(tag, names)
    s = np.zeros(len(x))  # metres along the deck each station lies on, as in the tables of painted lines
    for n in dict.fromkeys(tag):
        i = np.nonzero(tag == n)[0]
        i = np.r_[max(i[0] - 1, 0), i]
        s[i[1:]] = (np.cumsum(np.linalg.norm(np.diff(main[i, 0][:, [0, 2]], axis=0), axis=1)) if i[0] != i[1] else np.r_[0, np.cumsum(np.linalg.norm(np.diff(main[i[1:], 0][:, [0, 2]], axis=0), axis=1))])
    trunk, a_, c_ = here("i40_trunk"), here("i40_main_a"), here("i40_main_c")
    add("i40-e1", lane(main, 2.96), "east")
    add("i40-e2", lane(main, 6.82), "east")
    # Exit 1: the right lane leaves, and the middle one offers a choice
    m = x < 348.5
    line = np.where(trunk, np.interp(s, [0, 42, 82, 132], [8.67, 9.15, 11.5, 13.2]), 8.67)
    third = np.where(trunk, np.where(s < 132, (line + dr - 0.95) / 2, dr - 2.95), 10.5)
    add("i40-e3", lane(main[m], third[m]), "east", ["i40-exit-right"])
    m = trunk & (s > 55)
    opens = np.clip((s - 60) / 75, 0, 1)
    opens = opens * opens * (3 - 2 * opens)
    add("i40-exit-option", lane(main[m], (6.82 + (dr - 6.97 - 6.82) * opens)[m], 3), "east", ["i40-exit-left"], kind="exit", leaves="i40-e2")
    add("i40-w1", lane(main, -2.85)[::-1], "west")
    add("i40-w2", lane(main, -6.52)[::-1], "west")
    # Two lanes come up from the harbour front; the outer one ends before the arches
    m = x < 408.5
    inner = np.where(a_, -((8.5 + s * 3.5 / 58) + (dl - 5.85)) / 2, np.where(trunk, np.interp(s, [0, 110, 226], [-10.12, -10.15, -10.85]), -10.12))
    add("i40-w3", lane(main[m], inner[m])[::-1], "west")
    m = (a_ | trunk) & (x < 408.5) & ~(trunk & (s < 88))
    ends = np.clip((190 - s) / 95, 0, 1) * trunk
    ends = ends * ends * (3 - 2 * ends)
    outer = -(dl - 3.5)
    add("i40-w4", lane(main[m], (outer + (inner - outer) * ends)[m], 3)[::-1], "west", kind="entrance", joins="i40-w3")

    mid = lambda k, t: k[:, 2] + (k[:, 1] - k[:, 2]) * t  # t from left curb 0 to right curb 1
    k, tag_e = chain(D, ["i40_eb_exit_a", "i40_eb_exit_b"])
    r, l = edges(k)
    se = L.along(k)
    b_ = tag_e == "i40_eb_exit_b"
    sb = se - se[b_][0]
    dash = np.interp(sb, [0, 16, 46, 104], [7.9, 7.9, 6.0, 3.9])  # the dashed line, from the left curb
    left = np.where(b_, (1.6 + dash) / 2 - l, r - 6.75)
    add("i40-exit-left", lane(k, left), "east", ["i40-front-left"], speed=35, kind="exit")
    add("i40-exit-right", lane(k, r - 2.95), "east", ["i40-riverside-south"], speed=35, kind="exit")
    f = L.resample(D["i40_eb_front"], 5.0)
    fr, fl = edges(f)
    add("i40-front-left", lane(f, (0.9 - fl - 0.5) / 2), "east", speed=30, kind="exit")
    # the third lane begins between them where the deck widens, and turns to Front Street as well
    m = b_ & (sb > 50)
    opens = np.clip((sb - 52) / 60, 0, 1)
    opens = opens * opens * (3 - 2 * opens)
    q = lane(k[m], ((r - 2.95) * (1 - opens) + (dash - l + 1.85) * opens)[m], 3)
    g = lane(f, (fr - 1.5 - 0.5) / 2)
    add("i40-front-right", np.concatenate([q[:-1], g[1:]]), "east", speed=30, kind="exit", leaves="i40-exit-right")
    add("i40-riverside-south", mid(L.resample(D["i40_eb_exit_c"], 4.0), 0.5), "south", speed=25, kind="exit")

    # Entrances to I-40 westbound: Riverside Drive from below, Front Street and A. W. Willis Avenue from the north.
    # Westbound decks are stored from the river to the city.
    c = L.resample(D["i40_wb_common"], 5.0)
    r, l = edges(c)
    add("i40-in-left", lane(c, (6.3 - l + r - 0.9) / 2)[::-1], "west", ["i40-w3"], speed=45, kind="entrance")
    add("i40-in-right", lane(c, 3.85 - l)[::-1], "west", ["i40-w4"], speed=45, kind="entrance")
    add("i40-riverside-in", mid(L.resample(D["i40_wb_loop"], 4.0), 0.55)[::-1], "west", ["i40-in-left"], speed=25, kind="entrance")
    n, _ = chain(D, ["i40_wb_north_a", "i40_wb_north_b"])
    add("i40-north-in", mid(n, 0.5)[::-1], "west", ["i40-in-right"], speed=35, kind="entrance")
    # East of the harbour a third lane joins on one side and leaves on the other
    k = L.resample(D["i40_main_c"], 5.0)
    r, l = edges(k)
    sc = L.along(k)
    line = np.interp(sc, [0, 60, 85, 126], [13.2, 9.8, 9.0, 8.65])
    add("i40-e5", lane(k, (line + r - np.interp(sc, [0, 60, 110], [1.9, 1.9, 3.4])) / 2), "east", kind="entrance")
    add("i40-riverside-east", mid(L.resample(D["i40_eb_entrance"], 4.0), 0.52), "east", ["i40-e5"], speed=35, kind="entrance")
    line = np.interp(sc, [0, 53, 95, 157], [17.4, 10.7, 8.6, 8.7])
    add("i40-w5", lane(k, -(line + l - np.interp(sc, [0, 60, 137], [1.6, 1.7, 3.4])) / 2)[::-1], "west", ["i40-riverside-south-2"], kind="exit")
    add("i40-riverside-south-2", mid(L.resample(D["i40_wb_exit"], 4.0), 0.5), "south", speed=25, kind="exit")
    # Ends that meet meet exactly
    for v in out.values():
        for after in v["next"][:1]:
            p = v["points"]
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            k = np.clip((s - s[-1]) / 45 + 1, 0, 1)
            v["points"] = p + (out[after]["points"][0] - p[-1]) * (k * k * (3 - 2 * k))[:, None]
    for v in out.values():
        v["points"] = rows(v["points"])
    for v in out.values():
        if "leaves" in v:
            v["leaves"] = {"id": v["leaves"], "metres": metres_on(out[v["leaves"]]["points"], np.array(v["points"][0]))}
        if "joins" in v:
            v["joins"] = {"id": v["joins"], "metres": metres_on(out[v["joins"]]["points"], np.array(v["points"][-1]))}
    return list(out.values())


def build(path):
    D = L.deso()
    lanes = interstate(D)
    k = L.resample(L.i55(), 5.0)
    for name, o, d in (("i55-w1", 2.15, "west"), ("i55-w2", 5.55, "west"), ("i55-e1", -2.15, "east"), ("i55-e2", -5.55, "east")):
        p = lane(k, o)
        lanes.append({"id": name, "bridge": "memphis_arkansas", "road": "I-55", "direction": d, "kind": "through", "width": 3.4, "mph": 55, "next": [], "points": rows(p if d == "west" else p[::-1])})
    tracks = [{"id": i, "bridge": b, "railroad": r, "points": rows(L.track(n)[:, 0], 0.01)} for i, b, r, n in (
        ("harahan-south", "harahan", "Union Pacific", "harahan_south"), ("harahan-north", "harahan", "Union Pacific", "harahan_north"), ("frisco", "frisco", "BNSF", "frisco"))]
    walk, west = L.crossing()[:, 0], L.landing_path()[:, 0]
    walk = walk[L.to_uv(walk)[0] < 1489]  # then the turn toward the south, on the wide deck
    trail = smooth(np.concatenate([L.bluff_path()[:-1, 0], walk, west, L.loop_path()[1:, 0]]), 3.0, 1.0)
    mud = L.monorail()
    t = L.right_of(L.directions(mud[:, 0]))
    out = lambda c, a, b: np.vstack([c[0] - unit(c[1] - c[0]) * a, c, c[-1] + unit(c[-1] - c[-2]) * b])
    paths = [
        {"id": "big-river-crossing", "bridge": "harahan", "width": 3.1, "points": rows(trail)},
        {"id": "mud-island-walkway", "bridge": "mud_island", "width": 5.6, "points": rows(out(mud[:, 0], *WALLS), 0.02)},
    ]
    # The beams of the tram run on into both stations
    beams = [out(mud[:, 0] + t * o - [0, 1.2, 0], 23, 23) for o in (BEAM, -BEAM)]
    trams = [{"id": f"tram-{i + 1}", "bridge": "mud_island", "points": rows(c, 0.02)} for i, c in enumerate(beams)]
    out = {
        "note": "Lines on the river bridges in metres east, north and above the zero of the Memphis gauge, in the direction of travel. Tracks run from Memphis to Arkansas at the top of the rails. Made by pipeline/models/bridges.py.",
        "lanes": lanes, "tracks": tracks, "paths": paths, "trams": trams, "spans": spans(),
    }
    text = json.dumps(out, separators=(",", ":"))
    path.write_text(text + "\n")
    return len(text)


# Room for boats in the main channel by the Coast Guard's Light List, volume V, 2024: number of the entry, feet above the
# zero of the Memphis gauge, feet from pier to pier. On the three old bridges the steel in lidar agrees to 0.2 feet. The
# tie girders of the M Bridge hang nine feet above its figure, which is the record flood plus sixty feet to the inch
LIGHT_LIST = {"hernando_de_soto": (10255, 108.7, 870), "harahan": (10305, 108.3, 770), "frisco": (10310, 109.0, 770), "memphis_arkansas": (10315, 112.8, 770)}


def spans():
    """Lowest steel over the water, span by span. It is measured on the structure; the river below it moves."""
    out = []

    def add(bridge, name, a, b, low, channel, basis, main=False):
        o = {"bridge": bridge, "name": name, "from": a, "to": b, "low": low, "channel": channel, "basis": basis}
        if main:
            entry, feet, wide = LIGHT_LIST[bridge]
            o["official"] = {"entry": entry, "feet": feet, "wide": wide}
        out.append(o)

    flat = lambda p: [round(float(p[0]), 1), round(float(-p[2]), 1)]
    n = -L.MEDIAN
    board = L.M["clearance_boards"][0]
    low = round(board["Y"] + int(board["text"]) * 0.3048, 2)  # the same height as the lower side of the tie girders in lidar
    add("hernando_de_soto", "west arch", [L.PIER_A, n], [L.PIER_B, n], low, True, "lower side of the tie girders in lidar", True)
    add("hernando_de_soto", "east arch", [L.PIER_B, n], [L.PIER_C, n], low, True, "lower side of the tie girders in lidar", True)
    for key, v, names in (("harahan", 39.1, "bottom"), ("frisco", -21.8, "bottom"), ("memphis_arkansas", -82.8, "bottom")):
        s = L.S[key]
        y = [min(m[1], m[4]) for g in s["members"] if g["name"].startswith("bottom_chord") or g["name"] == "floorbeams" for m in g["members"]]
        depth = max(s["sections"][g["section"]]["d"] for g in s["members"] if g["name"].startswith("bottom_chord"))
        # The chords of the youngest of the three hang where its diagonals meet; see settle() in lines.py
        basis = "bottom chord where the diagonals in lidar meet, less half its depth" if key == "memphis_arkansas" else "bottom chord in lidar less half its depth"
        piers = s["frame"]["pier_u"]
        for i in range(3):
            a, b = piers[i], piers[i + 1]
            near = []
            for g in s["members"]:
                if not (g["name"].startswith("bottom_chord") or g["name"] == "floorbeams"):
                    continue
                d = s["sections"][g["section"]]["d"] / 2
                for m in g["members"]:
                    u = L.to_uv(np.array([m[:3]]))[0][0]
                    if a + 15 < u < b - 15:
                        near.append(min(m[1], m[4]) - d)
            low = min(near) if near else min(y) - depth / 2
            add(key, ("east", "middle", "west")[i] + " span", flat(L.uv(a, v)), flat(L.uv(b, v)), round(float(low), 2), i < 2, basis, i == 0)
    m = L.S["mud_island"]
    p = L.monorail()[:, 0]
    s = L.along(p[:, None])
    q = lambda d: [round(float(np.interp(d, s, p[:, 0])), 1), round(float(-np.interp(d, s, p[:, 2])), 1)]
    add("mud_island", "harbour span", q(109.2), q(203.7), 29.12, False, "underside of the suspended cars, from a photograph with the brackets above them as the ruler")
    return out
