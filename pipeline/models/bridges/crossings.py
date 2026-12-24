"""Writes src/city/crossings.json: lanes, tracks, paths and clearances on the river bridges, for everything that moves on them."""
import json

import numpy as np

from . import lines as L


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


def interstate(D):
    """Lanes of I-40 with the ramps. Offsets match the painted lines in deso.py."""
    out = []

    def add(name, pts, direction, after=(), width=3.6, speed=55, kind="through"):
        out.append({"id": name, "bridge": "hernando_de_soto", "road": "I-40", "direction": direction, "kind": kind, "width": width, "mph": speed, "next": list(after), "points": rows(pts)})

    main, tag = chain(D, ["i40_relief_viaduct", "i40_embankment", "i40_girders", "i40_arches", "i40_trunk", "i40_main_a", "i40_main_b", "i40_main_c"])
    wide = np.isin(tag, ["i40_relief_viaduct", "i40_embankment"])
    east = np.isin(tag, ["i40_main_a", "i40_main_b", "i40_main_c"])
    off = lambda a, b, c: np.where(wide, a, np.where(east, c, b))
    x = main[:, 0, 0]
    add("i40-e1", lane(main, off(3.35, 2.985, 2.82)), "east")
    add("i40-e2", lane(main, off(7.05, 6.845, 6.55)), "east")
    m = x < 352
    add("i40-e3", lane(main[m], off(10.75, 10.51, 0)[m]), "east", ["i40-exit-left"])
    # the exit widens to two lanes over the last stretch of the trunk
    m = (x > 250) & (x < 352)
    add("i40-e4", lane(main[m], np.interp(x[m], [250, 292], [10.51, 14.1])), "east", ["i40-exit-right"], kind="exit")
    add("i40-w1", lane(main, off(-3.35, -2.84, -2.82))[::-1], "west")
    add("i40-w2", lane(main, off(-7.05, -6.48, -6.55))[::-1], "west")
    m = x < 409
    add("i40-w3", lane(main[m], off(-10.75, -10.04, -13.4)[m])[::-1], "west")
    m = (x > 235) & (x < 409)
    add("i40-w4", lane(main[m], np.interp(x[m], [235, 330, 409], [-10.04, -13.6, -17.0]))[::-1], "west", ["i40-w3"], kind="entrance")

    a, _ = chain(D, ["i40_eb_exit_a", "i40_eb_exit_b"])
    half = lambda k, s: lane(k, 0) + 0 * s
    mid = lambda k, t: k[:, 2] + (k[:, 1] - k[:, 2]) * t  # t from left curb 0 to right curb 1
    add("i40-exit-left", mid(a, 0.32), "east", ["i40-front-left"], speed=35, kind="exit")
    add("i40-exit-right", mid(a, 0.70), "east", ["i40-riverside-south", "i40-front-right"], speed=35, kind="exit")
    f = L.resample(D["i40_eb_front"], 5.0)
    add("i40-front-left", mid(f, 0.30), "east", speed=30, kind="exit")
    add("i40-front-right", mid(f, 0.68), "east", speed=30, kind="exit")
    add("i40-riverside-south", mid(L.resample(D["i40_eb_exit_c"], 4.0), 0.45), "south", speed=25, kind="exit")
    # entrances to I-40 westbound: Riverside Drive from below, Front Street and A. W. Willis Avenue from the north
    # westbound decks are stored from the river to the city
    c = L.resample(D["i40_wb_common"], 5.0)
    add("i40-in-left", mid(c, 0.70)[::-1], "west", ["i40-w3"], speed=45, kind="entrance")
    add("i40-in-right", mid(c, 0.30)[::-1], "west", ["i40-w4"], speed=45, kind="entrance")
    add("i40-riverside-in", mid(L.resample(D["i40_wb_loop"], 4.0), 0.55)[::-1], "west", ["i40-in-left"], speed=25, kind="entrance")
    n, _ = chain(D, ["i40_wb_north_a", "i40_wb_north_b"])
    add("i40-north-in", mid(n, 0.5)[::-1], "west", ["i40-in-right"], speed=35, kind="entrance")
    # east of the harbour a third lane joins and leaves on each side
    k = L.resample(D["i40_main_c"], 5.0)
    add("i40-riverside-east", mid(L.resample(D["i40_eb_entrance"], 4.0), 0.52), "east", ["i40-e5"], speed=35, kind="entrance")
    add("i40-e5", lane(k, np.interp(k[:, 0, 0], [954, 1010], [14.6, 10.3])), "east", kind="entrance")
    add("i40-w5", lane(k, np.interp(k[:, 0, 0], [954, 1010], [-14.6, -10.3]))[::-1], "west", ["i40-riverside-south-2"], kind="exit")
    add("i40-riverside-south-2", mid(L.resample(D["i40_wb_exit"], 4.0), 0.5), "south", speed=25, kind="exit")
    return out


def build(path):
    D = L.deso()
    lanes = interstate(D)
    k = L.resample(L.i55(), 5.0)
    for name, o, d in (("i55-w1", 2.15, "west"), ("i55-w2", 5.55, "west"), ("i55-e1", -2.15, "east"), ("i55-e2", -5.55, "east")):
        p = lane(k, o)
        lanes.append({"id": name, "bridge": "memphis_arkansas", "road": "I-55", "direction": d, "kind": "through", "width": 3.4, "mph": 55, "next": [], "points": rows(p if d == "west" else p[::-1])})
    tracks = [{"id": i, "bridge": b, "railroad": r, "points": rows(L.track(b, v)[:, 0], 0.01)} for i, b, r, v in (
        ("harahan-south", "harahan", "Union Pacific", 37.2), ("harahan-north", "harahan", "Union Pacific", 41.55), ("frisco", "frisco", "BNSF", None))]
    walk = L.crossing()
    e = L.landing()
    trail = np.concatenate([walk[:, 0], e["crossing_landing_walk"][:, 0], e["crossing_landing_deck"][1:, 0]])
    mud = L.monorail()
    t = L.right_of(L.directions(mud[:, 0]))
    paths = [
        {"id": "big-river-crossing", "bridge": "harahan", "width": 2.3, "points": rows(trail)},
        {"id": "mud-island-walkway", "bridge": "mud_island", "width": 5.6, "points": rows(mud[:, 0], 0.02)},
    ]
    trams = [{"id": f"tram-{i + 1}", "bridge": "mud_island", "points": rows(mud[:, 0] + t * o - [0, 1.2, 0], 0.02)} for i, o in enumerate((1.6, -1.6))]
    out = {
        "note": "Lines on the river bridges in metres east, north and above the zero of the Memphis gauge, in the direction of travel. Tracks run from Memphis to Arkansas at the top of the rails. Made by pipeline/models/bridges.py.",
        "lanes": lanes, "tracks": tracks, "paths": paths, "trams": trams, "spans": spans(),
    }
    text = json.dumps(out, separators=(",", ":"))
    path.write_text(text + "\n")
    return len(text)


def spans():
    """Lowest steel over the water, span by span. It is measured on the structure; the river below it moves."""
    out = []

    def add(bridge, name, a, b, low, channel, basis):
        out.append({"bridge": bridge, "name": name, "from": a, "to": b, "low": low, "channel": channel, "basis": basis})

    flat = lambda p: [round(float(p[0]), 1), round(float(-p[2]), 1)]
    n = -L.MEDIAN
    board = L.M["clearance_boards"][0]
    low = round(board["Y"] + int(board["text"]) * 0.3048, 2)  # the board marked 50 hangs 50 feet below the steel
    add("hernando_de_soto", "west arch", [L.PIER_A, n], [L.PIER_B, n], low, True, "clearance boards on the pier, photo and lidar")
    add("hernando_de_soto", "east arch", [L.PIER_B, n], [L.PIER_C, n], low, True, "clearance boards on the pier, photo and lidar")
    for key, v, names in (("harahan", 39.1, "bottom"), ("frisco", -21.8, "bottom"), ("memphis_arkansas", -82.8, "bottom")):
        s = L.S[key]
        y = [min(m[1], m[4]) for g in s["members"] if g["name"].startswith("bottom_chord") or g["name"] == "floorbeams" for m in g["members"]]
        depth = max(s["sections"][g["section"]]["d"] for g in s["members"] if g["name"].startswith("bottom_chord"))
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
            add(key, ("east", "middle", "west")[i] + " span", flat(L.uv(a, v)), flat(L.uv(b, v)), round(float(low), 2), i < 2, "bottom chord in lidar less half its depth")
    m = L.S["mud_island"]
    p = L.monorail()[:, 0]
    s = L.along(p[:, None])
    q = lambda d: [round(float(np.interp(d, s, p[:, 0])), 1), round(float(-np.interp(d, s, p[:, 2])), 1)]
    add("mud_island", "harbour span", q(109.2), q(203.7), 29.4, False, "underside of the suspended cars, estimated")
    return out
