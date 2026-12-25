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
DECKS = json.loads((HERE / "decks.json").read_text())
DECKS, ABOVE_SURVEY = DECKS["decks"], np.array(DECKS["arches"])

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


def settle(bridge, low=2.0, guess=1.35):
    """No lidar sees the lower chord of the Memphis & Arkansas Bridge under its deck, so the survey hung it 1.35 m below
    the road. Its diagonals, which lie open to the lidar, aim at a point 0.64 m further down (median of 129). A photograph
    from the river (2023) puts the chord 2.0 to 2.1 m below the road, and only there does the lowest steel leave the
    published clearance of 112 feet. Every end of a member that sits on the chord moves along."""
    road = np.array(bridge["alignment"]["points"], float)
    u, _ = to_uv(road)
    for g in bridge["members"]:
        if g["name"] in ("bottom_chord", "end_posts", "diagonals", "verticals", "pier_posts", "floorbeams"):
            m = np.array(g["members"], float)
            for i in (0, 3):
                on = np.abs(np.interp(to_uv(m[:, i:i + 3])[0], u, road[:, 1]) - guess - m[:, i + 1]) < 0.4
                m[on, i + 1] -= low - guess
            g["members"] = m.tolist()


settle(S["memphis_arkansas"])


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
    y = np.interp(x, p[:, 0], p[:, 1]) + np.interp(x, *ABOVE_SURVEY.T)
    return loft(np.stack([x, y, np.full(49, MEDIAN)], 1), edge[0] - MEDIAN - 0.45, MEDIAN - edge[1] - 0.45, 0, 0.011)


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


# The tracks on the bluff, where they curve toward the bridges: metres along and across, top of the rails. The Harahan
# ones follow the rail heads in the lidar points, the Frisco the 2025 aerial photo and OpenStreetMap.
BLUFF_TRACKS = {
    "harahan_north": [(-60, 50.1, 34.11), (-51, 48.15, 34.17), (-45, 46.98, 34.21), (-39, 45.93, 34.23), (-33, 44.98, 34.26), (-27, 44.15, 34.30), (-21, 43.43, 34.34), (-15, 42.83, 34.38),
                      (-9, 42.36, 34.43), (-3, 42.0, 34.48), (3, 41.7, 34.52), (9, 41.47, 34.56), (15, 41.33, 34.60), (21, 41.25, 34.63), (30, 41.2, 34.67), (45, 41.2, 34.77)],
    "harahan_south": [(-60, 46.05, 34.19), (-51, 44.0, 34.23), (-45, 42.75, 34.26), (-39, 41.68, 34.29), (-33, 40.77, 34.32), (-27, 39.97, 34.35), (-21, 39.28, 34.38), (-15, 38.65, 34.42),
                      (-9, 38.12, 34.45), (-3, 37.68, 34.49), (3, 37.35, 34.53), (9, 37.12, 34.57), (15, 36.97, 34.61), (21, 36.88, 34.64), (30, 36.86, 34.68), (45, 36.87, 34.77)],
    "frisco": [(-60, -16.7, 34.98), (-50, -18.2, 34.98), (-40, -19.45, 34.98), (-30, -20.4, 34.97), (-21, -21.05, 34.95), (-12, -21.55, 34.93), (-3, -21.85, 34.93), (6, -21.92, 34.94), (15, -21.9, 34.95), (45, -21.87, 35.0)],
}
# Across the bridges, from the same fit: metres along, metres across.
TRACKS_ACROSS = {
    "harahan_north": [(45, 41.2), (375, 41.25), (900, 41.42)],
    "harahan_south": [(45, 36.87), (225, 36.92), (375, 37.0), (825, 37.1)],
    "frisco": [(45, -21.87), (450, -21.8), (675, -21.73)],
}
# Top of the rails on the trusses of the Frisco, which follow the camber of the spans: medians of the ties in the lidar
# surveys of 2014, 2017 and 2023, every twenty metres, and 0.175 m for plate and rail.
RAIL_HEIGHTS = {
    "frisco": [(40, 34.94), (60, 34.947), (100, 34.948), (160, 34.962), (180, 34.988), (200, 34.987), (220, 34.971), (260, 34.944), (300, 34.897), (320, 34.858), (360, 34.857), (400, 34.865),
               (440, 34.872), (480, 34.88), (520, 34.905), (560, 34.935), (600, 34.983), (640, 35.004), (680, 34.998), (700, 34.965), (720, 34.927), (732, 34.93)],
}


def track(name):
    """Track centreline at the top of the rails, from the bluff to the bank in Arkansas."""
    p = np.array(S[name.split("_")[0]]["alignment"]["points"])
    u, _ = to_uv(p)
    q = np.unique(np.r_[np.arange(-60, 46, 5.0), u[u > 50]])
    east, across = np.array(BLUFF_TRACKS[name]), np.array(TRACKS_ACROSS[name])
    k = np.clip((q - 35) / 10, 0, 1)
    v = np.interp(q, east[:, 0], east[:, 1]) * (1 - k) + np.interp(q, across[:, 0], across[:, 1]) * k
    high = np.interp(q, u, p[:, 1])
    if name in RAIL_HEIGHTS:
        t = np.array(RAIL_HEIGHTS[name])
        on = (q >= t[0, 0]) & (q <= t[-1, 0])
        high[on] = np.interp(q[on], t[:, 0], t[:, 1])
    y = np.interp(q, east[:, 0], east[:, 2]) * (1 - k) + high * k
    return loft(uv(q, v, y), 1.6, 1.6)


def h_show(p0, p1):
    """Places in the light show of the Harahan: along the bridge from Memphis to Arkansas, and height in 30 m."""
    def at(p):
        u, _ = to_uv(p)
        return (u + 60) / 1560, np.clip((p[:, 1] - 34) / 30, 0, 1)

    a, b = at(p0)
    c, d = at(p1)
    return np.stack([a, b, c, d], 1)


# I-55 on the ground in Memphis: metres along; across: centre line, right (north) and left curb, from the 2025 aerial photo.
BLUFF_ROAD = np.array([(-60, -81.2, -69.5, -95.2), (-50, -81.75, -70.8, -95.0), (-40, -82.2, -72.5, -94.8), (-31, -82.5, -73.6, -94.6), (-25, -82.65, -74.3, -91.2), (-12, -82.8, -75.1, -90.8), (-4, -82.8, -75.1, -90.8)], float)


def i55():
    """Roadway between the curbs. The line lies midway between the trusses, the median beside it."""
    k = loft(np.array(S["memphis_arkansas"]["alignment"]["points"]), 7.7, 8.0, 0, 0.01)
    u, _ = to_uv(k[:, 0])
    y = np.interp(BLUFF_ROAD[:, 0], u, k[:, 0, 1])
    east = np.stack([uv(BLUFF_ROAD[:, 0], BLUFF_ROAD[:, 1 + i], y - drop) for i, drop in enumerate((0, 0.08, 0.08))], 1)
    return np.concatenate([east, k[u > -3]])


# The path from the bluff to the first truss: metres along, across, height. Lidar points of 2017.
BLUFF_PATH = [(-1.6, 58.6, 33.42), (5, 57.8, 33.64), (10, 57.35, 33.87), (15, 57.0, 34.05), (20, 56.35, 34.2), (23, 55.45, 34.29), (26, 54.15, 34.35), (29, 52.55, 34.43),
              (32, 51.15, 34.48), (35, 49.95, 34.58), (38, 49.0, 34.66), (41, 48.2, 34.76), (44, 47.75, 34.86), (47, 47.5, 34.95)]
WALK = S["harahan"]["big_river_crossing"]
LANDING = WALK["west_landing"]
TURN = 1505.0  # west end of the boardwalk, where people turn south under the tracks


def bluff_path():
    b = np.array(BLUFF_PATH)
    return loft(uv(*b.T), 1.7, 1.7)


def crossing():
    """Floor of Big River Crossing on the bridge. Places across come from sections through the lidar points: 3 m wide on
    the trusses; past their end it swings a metre nearer to the tracks and follows the ridge of the canopy."""
    p = np.array(WALK["path"])
    u, _ = to_uv(p)
    ru, rv = to_uv(np.array(WALK["canopy"]["ridge_points"]))
    b = np.array(BLUFF_PATH)
    q = np.unique(np.r_[47.0, 50.0, 55.0, np.arange(60.0, 700, 20), np.arange(700.0, 740, 4), np.arange(740.0, 1480, 20), 1480, 1495, TURN])
    y = np.interp(q, np.r_[b[-1, 0], 50, 53, 56, u[u > 59]], np.r_[b[-1, 2], 35.03, 35.09, 35.15, p[u > 59, 1]])
    k = np.clip((q - 716) / 17, 0, 1)
    k = k * k * (3 - 2 * k)
    v = 47.42 * (1 - k) + np.interp(q, ru, rv) * k + 0.08 * np.clip((50 - q) / 3, 0, 1)
    half = 1.7 - 0.2 * np.clip((q - 47) / 6, 0, 1)
    return loft(uv(q, v, y), half, half)


def strip(rows):
    """A deck of the survey (left and right edge row by row) as a loft."""
    a = np.array(rows, float)
    l, r = a[:, :3], a[:, 3:]
    return np.stack([(l + r) / 2, r, l], 1)


def landing():
    """The wide deck on the batture in Arkansas: the old wagon ramp of 1917 and the slab that joins it to the boardwalk."""
    d = LANDING["deck_strips"]
    return {
        "crossing_landing_turn": strip(d["under_the_tracks"]), "crossing_landing_arm": strip(d["new_arm"]),
        "crossing_landing_old_arm": strip(d["old_arm_closed"]), "crossing_landing_ramp": strip(d["main_ramp"]),
    }


def smooth(p, reach=14.0, step=2.0):
    """Takes the corners out of a line and keeps its ends."""
    p = np.asarray(p, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = max(3, int(s[-1] / step) + 1)
    q = np.stack([np.interp(np.linspace(0, s[-1], n), s, p[:, i]) for i in range(3)], 1)
    m = min(int(reach / step), n - 1)
    w = np.hanning(2 * m + 1)
    pad = np.concatenate([2 * q[0] - q[m:0:-1], q, 2 * q[-1] - q[-2:-m - 2:-1]])
    return np.stack([np.convolve(pad[:, i], w / w.sum(), mode="valid") for i in range(3)], 1)


def landing_path():
    return loft(smooth(LANDING["path"]["points"], 5.0, 1.0), LANDING["path"]["width_m"] / 2, LANDING["path"]["width_m"] / 2)


def loop_path():
    """From the gate down to the ground and out below Interstate 55."""
    return loft(smooth(LANDING["loop_path"]["points"], 6.0, 1.0), 1.75, 1.75)


def monorail():
    """Walkway on top of the trusses, between the railings."""
    p = np.array(S["mud_island"]["alignment"]["points"])
    keep = np.r_[True, np.hypot(*np.diff(p[:, [0, 2]], axis=0).T) > 0.01]
    return loft(p[keep], 3.3, 3.3)


def lofts():
    out = deso()
    out["harahan_track_south"] = track("harahan_south")
    out["harahan_track_north"] = track("harahan_north")
    out["crossing_bluff_path"] = bluff_path()
    out["big_river_crossing"] = crossing()
    out.update(landing())
    out["crossing_loop_path"] = loop_path()
    out["frisco_track"] = track("frisco")
    out["i55"] = i55()
    out["mud_island"] = monorail()
    return out
