"""Centrelines and edges of every deck: roads, tracks, paths and the monorail.

A loft is an array (stations, 3, 3): the centre line, the right and the left edge of the surface, looking along the
listing order, in scene metres (x east, y above gauge zero, z south).
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
S = json.loads((HERE / "survey.json").read_text())["bridges"]
WEST = json.loads((HERE / "west.json").read_text())
DECKS = json.loads((HERE / "decks.json").read_text())["decks"]

ORIGIN = np.array([-1160.0, 0.0, 2090.0])
AXIS = np.array([-0.72279, 0.0, -0.69107])  # Memphis toward Arkansas
UP = np.array([0.0, 1.0, 0.0])
SIDE = np.array([0.69107, 0.0, -0.72279])  # upstream, to the right of someone walking to Arkansas

M = S["hernando_de_soto"]
MEDIAN = -897.87
VIADUCT_WEST, VIADUCT_EAST = -4236.6, -3468.0  # joints of the relief viaduct
SPANS_WEST = -1657.0  # abutment of the concrete girder spans
PIER_A, PIER_B, PIER_C = (M["frame"]["pier_X"][k] for k in "ABC")


def uv(u, v, y=0.0):
    """Shared frame of the three older bridges to scene metres."""
    u, v, y = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float), np.asarray(y, float))
    return ORIGIN + u[..., None] * AXIS + v[..., None] * SIDE + y[..., None] * UP


def to_uv(p):
    d = np.asarray(p, float) - ORIGIN
    return d @ AXIS, d @ SIDE


def directions(p):
    """Level unit direction of travel along points (n, 3)."""
    t = np.gradient(np.asarray(p, float)[:, [0, 2]], axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    return np.stack([t[:, 0], np.zeros(len(t)), t[:, 1]], 1)


def right_of(t):
    return np.stack([-t[:, 2], np.zeros(len(t)), t[:, 0]], 1)


def loft(line, right, left, bank=0.0, crown=0.0):
    """Edges from distances: bank is the rise per metre toward the right, crown the fall per metre from the line."""
    line = np.asarray(line, float)
    r = right_of(directions(line))
    n = len(line)
    right, left, bank, crown = (np.broadcast_to(np.asarray(a, float), n)[:, None] for a in (right, left, bank, crown))
    return np.stack([line, line + r * right + UP * (bank - crown) * right, line - r * left - UP * (bank + crown) * left], 1)


def along(k):
    c = k[:, 0] if k.ndim == 3 else k
    return np.r_[0, np.cumsum(np.hypot(np.diff(c[:, 0]), np.diff(c[:, 2])))]


def resample(k, step=None, at=None):
    s = along(k)
    q = np.asarray(at, float) if at is not None else np.linspace(0, s[-1], max(2, int(round(s[-1] / step)) + 1))
    flat = k.reshape(len(k), -1)
    return np.stack([np.interp(q, s, flat[:, i]) for i in range(flat.shape[1])], 1).reshape(len(q), *k.shape[1:])


def outline(k, extra=0.0):
    """Closed polygon in east, north, widened by the parapets."""
    r, l = k[:, 1], k[:, 2]
    d = r - l
    d[:, 1] = 0
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    p = np.r_[r + d * extra, (l - d * extra)[::-1]]
    return np.stack([p[:, 0], -p[:, 2]], 1)


def measured(name):
    a = np.array(DECKS[name]).reshape(-1, 3, 3)  # east, height, north
    return a * [1, 1, -1]


def west(name, skip=0.45):
    """I-40 west of the river; the table holds outer deck widths, the parapet takes 0.45 m on each side."""
    a = np.array(WEST[name])
    return loft(np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1), a[:, 3] - skip, a[:, 4] - skip, a[:, 5], a[:, 6])


def arches():
    p = np.array(M["alignment"]["points"])
    x = PIER_A + 11.43 * np.arange(49)
    edge = M["deck"]["cross_section"]["outer_edges_Z"]
    return loft(np.stack([x, np.interp(x, p[:, 0], p[:, 1]), np.full(49, MEDIAN)], 1), edge[0] - MEDIAN - 0.45, MEDIAN - edge[1] - 0.45, 0, 0.011)


def deso():
    v, e = west("viaduct"), west("embankment", 0.0)
    g, t = measured("girders"), measured("trunk")
    a = arches()
    v[-1, :, 0] = VIADUCT_EAST
    join = lambda row, x: row * [0, 1, 1] + [x, 0, 0]
    e = np.r_[[join(v[-1], VIADUCT_EAST)], e, [join(g[0], SPANS_WEST)]]
    g[-1] = a[0]
    t[0] = a[-1]
    out = {"i40_relief_viaduct": v, "i40_embankment": e, "i40_girders": g, "i40_arches": a, "i40_trunk": t}
    for k in DECKS:
        if k not in ("girders", "trunk"):
            out["i40_" + k] = measured(k)
    return out


def track(name, v=None):
    """Track centreline at the top of the rails; Harahan carries two tracks, told apart by v."""
    p = np.array(S[name]["alignment"]["points"])
    if v is not None:
        u, _ = to_uv(p)
        q = uv(u, v)
        p = np.stack([q[:, 0], p[:, 1], q[:, 2]], 1)
    return loft(p, 1.6, 1.6)


def i55():
    """Roadway between the curbs. The line lies midway between the trusses, the median beside it."""
    return loft(np.array(S["memphis_arkansas"]["alignment"]["points"]), 7.7, 8.0, 0, 0.01)


def crossing():
    """Big River Crossing: 2.3 m inside the wagonway brackets of the river spans, 4 m on the trestle."""
    p = np.array(S["harahan"]["big_river_crossing"]["path"])
    u, _ = to_uv(p)
    half = np.where(u > 725, 2.0, 1.15)
    return loft(p, half, half)


# The boardwalk goes on under both railways to a wide deck on the Arkansas batture. Traced from the 2025 aerial photo;
# its height comes from lidar (17.0 m above gauge zero).
LANDING = {
    "walk": [[(-2202.5, -1018.5), (-2229, -1030.5), (-2250, -1051), (-2261, -1060.5), (-2276, -1068.5)],
             [(-2207, -1024), (-2225.5, -1034.5), (-2235.3, -1044.3), (-2245, -1062.5), (-2264, -1077.5)]],
    "branch": [[(-2235.3, -1044.3), (-2231, -1042.4), (-2226, -1041.2), (-2220, -1040.4), (-2214.5, -1040.2)],
               [(-2245, -1062.5), (-2238, -1054), (-2230, -1049), (-2221, -1046.6), (-2209, -1046.6)]],
    "deck": [[(-2276, -1068.5), (-2288, -1074.5), (-2303, -1079), (-2320, -1080.6), (-2337, -1081.4)],
             [(-2264, -1077.5), (-2280, -1085), (-2295, -1089.6), (-2310, -1093), (-2338.5, -1094)]],
}
CANOPIES = [
    [(-2216, -1014.5), (-2203.5, -1015), (-2199.5, -1021), (-2204, -1026.5)],
    [(-2229, -1026.5), (-2224, -1022), (-2218, -1027.5), (-2224, -1032.5)],
    [(-2260, -1058), (-2253, -1053), (-2244.5, -1064), (-2250, -1068)],
    [(-2271.5, -1067.5), (-2267, -1063), (-2257, -1073), (-2264, -1078)],
]


def landing():
    out = {}
    for k, (north, south) in LANDING.items():
        n, s = (np.array([[e, 17.0, -m] for e, m in side]) for side in (north, south))
        out["crossing_landing_" + k] = np.stack([(n + s) / 2, n, s], 1)
    return out


def monorail():
    """Walkway on top of the trusses, between the railings."""
    p = np.array(S["mud_island"]["alignment"]["points"])
    keep = np.r_[True, np.hypot(*np.diff(p[:, [0, 2]], axis=0).T) > 0.01]
    return loft(p[keep], 3.3, 3.3)


def lofts():
    out = deso()
    out["harahan_track_south"] = track("harahan", 37.2)
    out["harahan_track_north"] = track("harahan", 41.55)
    out["big_river_crossing"] = crossing()
    out.update(landing())
    out["frisco_track"] = track("frisco")
    out["i55"] = i55()
    out["mud_island"] = monorail()
    return out
