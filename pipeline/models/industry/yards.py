"""What src/world/Industry.ts needs to know besides meshes: containers and cranes of the two yards, water towers, flares,
the furnace and the docks, as public/data/models/industry.sites.json.

yards.json, kept beside this file, holds every container, trailer and bare chassis that was found in the aerial picture of
10 June 2025 by looking for rectangles of one colour with the width and the lengths that exist. Heights of the stacks were
read from their shadows, roughly. The rail cars standing between them belong to the trains.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

import units
from common import OUT
from kit import MeshBuilder, level
from mesh_format import linear, save_bundle
from refinery_plan import FLARES
from shapes import shell, tubes

HERE = Path(__file__).resolve().parent
TALL = 2.9        # a box, metres
RIDE = 1.2        # floor of a chassis

# The yard on Lamar Avenue: t runs along its tracks to the south-east, s across them to the south-west. Where each of the
# eight cranes stood that morning, metres along t; the trolley's place, metres along s.
LAMAR = (14545.0, -12965.0, np.radians(134.45))
BIG = [(-1135, 22.0), (-837, 24.0), (-296, 38.5), (143, 24.0), (352, 41.0)]
SMALL = [(-937, 74.0), (33, 72.0), (797, 60.0)]
MIDDLE = {"big": 10.55, "small": 64.7}       # half way between the two rails, metres along s
REACH = {"big": (-24.5, 44.0), "small": (37.5, 78.5)}
LANE = {"big": 22.0, "small": 71.0}          # where the trucks wait
JOBS = 5

# Water towers: (east, north, kind, height in metres, how it is known, paint). Places from OpenStreetMap, heights from the
# laser survey of 2017 ("l"), from the FAA's list of obstacles ("f") or assumed ("a"); kinds from the aerial picture of June 2025
# where it reaches, otherwise assumed as well ("?").
WHITE, CREAM, BLUE, OLD, RUST, STEEL = (226, 228, 226), (222, 216, 200), (176, 200, 220), (178, 182, 180), (120, 84, 66), (150, 156, 158)
TOWERS = [
    (10292.3, 14721.9, "legs", 48.1, "f?", WHITE), (18598.8, 12582.2, "legs", 44, "a?", WHITE), (16088.9, 10930.9, "stem", 45.2, "l", WHITE), (19285.9, 10118.9, "stem", 43.7, "l", WHITE),
    (21071.2, 9304.9, "legs", 43.5, "l", WHITE), (26128.5, 9179.5, "legs", 44, "a?", WHITE), (12297.5, 9134.0, "stem", 40.1, "l", WHITE), (16660.6, 8392.6, "stem", 43, "a", WHITE),
    (26426.2, 7902.4, "stem", 43, "a?", WHITE), (-12296.6, 7853.7, "old", 38.0, "l", RUST), (18799.1, 7455.4, "legs", 44.8, "l", WHITE), (21070.5, 7138.0, "legs", 46.4, "l", WHITE),
    (22866.6, 7088.6, "legs", 53.5, "l", WHITE), (26777.2, 6904.1, "legs", 44, "a?", WHITE), (17085.7, 6845.5, "old", 41.9, "l", OLD), (1626.3, 6730.9, "legs", 43.5, "l", WHITE),
    (-12140.3, 5777.0, "stem", 38.9, "l", WHITE), (-14577.7, 5511.7, "old", 37.7, "l", WHITE), (-17980.6, 5004.4, "old", 38, "a?", WHITE), (-14092.6, 4248.1, "wide", 43.7, "l", WHITE),
    (-11582.3, 1328.7, "legs", 43.3, "l", CREAM), (-8594.2, 979.4, "stem", 43.5, "l", BLUE), (7687.8, 383.5, "old", 32.0, "l", CREAM), (-10776.2, 142.0, "old", 43.7, "l", STEEL),
    (-11368.9, -1380.2, "old", 39.1, "l", WHITE), (-13127.6, -2119.6, "wide", 45.6, "l", CREAM), (-4365.4, -5153.8, "legs", 52.4, "l", WHITE), (22910.0, -6656.4, "old", 50.9, "l", WHITE),
    (22954.1, -6676.4, "legs", 55.1, "l", WHITE), (51.7, -6807.5, "old", 39.6, "l", WHITE), (-259.4, -6839.9, "old", 33.9, "l", OLD), (27630.1, -9153.6, "legs", 44, "a?", WHITE),
    (15626.0, -15349.7, "old", 45.9, "l", WHITE), (3472.3, -15496.2, "legs", 48.5, "l", WHITE), (22821.9, -15535.7, "stem", 48.9, "l", WHITE), (22663.3, -17005.6, "legs", 45, "a", WHITE),
    (2320.6, -17102.1, "legs", 46.7, "f", WHITE), (18205.0, -17501.1, "old", 30, "a", WHITE), (10813.7, -17789.4, "wide", 44, "a", WHITE), (24234.3, -17828.9, "legs", 45, "a", WHITE),
    (7392.2, -17863.5, "stem", 38.4, "f", WHITE), (4336.2, -18141.4, "legs", 45, "a", WHITE), (17698.5, -18917.5, "legs", 45, "a?", WHITE), (6439.9, -19116.4, "legs", 45, "a?", WHITE),
    (14567.8, -19209.8, "legs", 45, "a?", WHITE), (25750.9, -19670.1, "legs", 50.6, "f?", WHITE), (4837.9, -19843.1, "legs", 45, "a?", WHITE), (-4444.3, -20188.6, "old", 38, "a?", WHITE),
    (1013.3, -20420.3, "legs", 45, "a?", WHITE),
]
KINDS = {"legs": 45.2, "old": 39.4, "stem": 43.7, "wide": 43.8}
# The town each of them stands in, from the boundaries in Overture Maps
SHELBY, BARTLETT, MEMPHIS, MARION, CRITTENDEN, WEST, GERMANTOWN, OLIVE, SOUTHAVEN, HORN = (
    "Shelby County", "Bartlett", "Memphis", "Marion", "Crittenden County", "West Memphis", "Germantown", "Olive Branch", "Southaven", "Horn Lake")
TOWNS = [SHELBY, BARTLETT, SHELBY, BARTLETT, BARTLETT, SHELBY, MEMPHIS, SHELBY, BARTLETT, MARION, BARTLETT, BARTLETT, BARTLETT, "Lakeland", BARTLETT, MEMPHIS, MARION, CRITTENDEN, MARION, WEST, WEST, WEST,
         MEMPHIS, WEST, WEST, WEST, MEMPHIS, GERMANTOWN, GERMANTOWN, MEMPHIS, MEMPHIS, GERMANTOWN, MEMPHIS, MEMPHIS, SHELBY, OLIVE, SOUTHAVEN, OLIVE, SOUTHAVEN, OLIVE, SOUTHAVEN, SOUTHAVEN, OLIVE,
         SOUTHAVEN, OLIVE, OLIVE, HORN, "DeSoto County", HORN]

# Docks: name, what is handled, lamps that burn while a barge is worked (east, height, north), mouth of the loading spout
DOCKS = [
    ("growmark", "grain", [(-4060, 37.5, -5603), (-4052, 29.5, -5613), (-4036, 18, -5571)], (-4051.7, 12.6, -5613.3)),
    ("fertilizer", "bulk", [(-3394, 15.5, -5075), (-3480, 15.5, -5125)], None),
    ("amrize", "cement", [(-4562, 14, -6548), (-4570, 14, -6566)], None),
    ("macrosource", "bulk", [(-4662, 13, -6722), (-4668, 13, -6712)], None),
    ("river-cement", "cement", [(-6057, 25.5, -7349)], None),
    ("memphis-cement", "cement", [(-5687, 13, -7281), (-5700, 12, -7287)], None),
    ("growmark-b", "liquid", [(-4262, 17.5, -5983), (-4288, 17.5, -6037)], None),
    ("adm", "liquid", [(-3113, 24.5, -4951), (-3211, 17.5, -4956)], None),
    ("valero", "liquid", [(-2685, 17.5, -6532), (-2761, 17.5, -6594)], None),
    ("terminals", "liquid", [(-1572, 18, -2428), (-1747, 18, -2588), (-1967, 18, -2850)], None),
    ("stone", "stone", [(-3114, 11, -3358), (-3380, 11, -3336)], None),
    ("martin-marietta", "stone", [(-5423, 11, -7120)], None),
    ("west-upper", "grain", [(-10709, 34.0, -3352), (-10718, 41.4, -3350)], (-10709.4, 23.6, -3352.2)),
    ("west-interstate", "grain", [(-8058, 28.0, -1122.7), (-8060.5, 35.2, -1114)], (-8058.1, 17.4, -1122.7)),
    ("west-rice", "grain", [(-11107, 17.0, -4782), (-11111, 21.6, -4779)], (-11107.2, 8.7, -4782.3)),
    ("west-dreyfus", "grain", [(-11230.5, 35.0, -5176), (-11239, 42.3, -5173)], (-11230.5, 24.5, -5175.9)),
]

# Where the light of the arc gets out of the melt shop: louvres along both sides of the ridge, a door in the east wall and one
# in the south wall. East, height above the ground, north; metres wide and high; which way it looks, degrees from north.
FURNACE = [(-9513.3, 39.9, -10706, 96, 1.2, 90), (-9522.7, 39.9, -10706, 96, 1.2, 270), (-9504.7, 0.3, -10704, 9, 7.5, 90), (-9527.0, 0.3, -10760.3, 11, 9, 180)]


def lin(c):
    return [round(float(v), 3) for v in linear(c)]


def district(e, n):
    """Share of the city that is dark when the power fails here: the same picture that darkens lamps and windows."""
    path = OUT / "light/feeders.png"
    if not path.exists():
        return 0.5
    a = np.asarray(Image.open(path))
    a = a[..., 0] if a.ndim == 3 else a
    h, w = a.shape
    i, j = int((n + 20480) / 40960 * h), int((e + 20480) / 40960 * w)
    return round(float(a[min(max(i, 0), h - 1), min(max(j, 0), w - 1)]) / 255, 3)


def beams(half, ends, **_):
    """Where the lamps under the girders of a crane hang: across the tracks, up, along them."""
    n = 5 if half > 18 else 4
    return [[round(float(x), 1), round(units.TOP - 3.2, 1), s * units.GIRDER] for s in (-1, 1) for x in np.linspace(ends[0] + 3.5, ends[1] - 3.5, n)]


def far_towers():
    """Each water tower as it looks from kilometres away, with its place, for the light meshes. The full models hide them."""
    out = []
    for (e, n, kind, h, _, c) in TOWERS:
        b = MeshBuilder("tower")
        y, k = float(level(e, n)), h / KINDS[kind]
        q = lambda x, u, z: (x * k, y + u * k, z * k)
        ring = lambda r, u, m, a0: [q(r * np.cos(a), u, r * np.sin(a)) for a in np.arange(m) * 2 * np.pi / m + a0]
        prof = lambda rows: [(r * k, u * k) for r, u in rows]
        if kind in ("legs", "old"):
            m, foot, head, thick, rows = (6, 11.4, 8.3, 0.36, [(0.8, 36.6), (8.3, 37.8), (8.3, 40.2), (5.0, 43.0), (0.02, 43.9)]) if kind == "legs" else (4, 6.9, 4.6, 0.18, [(0.02, 27.6), (3.0, 28.4), (4.3, 30.7), (4.3, 35.0), (0.02, 38.3)])
            tubes(b, ring(foot, 0, m, 0.26 if m == 6 else np.pi / 4), ring(head, 37.6 if m == 6 else 31.2, m, 0.26 if m == 6 else np.pi / 4), thick * k, sides=4, color=c)
            tubes(b, [q(0, 0, 0)], [q(0, 37 if m == 6 else 28, 0)], (0.8 if m == 6 else 0.36) * k, sides=6, color=c)
            shell(b, (0, y, 0), prof(rows), 12, color=c, stain=0.03)
        elif kind == "stem":
            shell(b, (0, y, 0), prof([(4.0, 0), (2.5, 4.2), (1.55, 10), (1.55, 28), (4.3, 32.8), (7.8, 35.7), (8.05, 37.4), (6.4, 40.8), (2.9, 42.4), (0.02, 42.7)]), 12, color=c, stain=0.03)
        else:
            shell(b, (0, y, 0), prof([(4.85, 0), (4.85, 28.2), (10.6, 32.9), (11.6, 35), (11.6, 38.6), (8.2, 41.7), (0.02, 42.7)]), 14, color=c, stain=0.03)
        out.append((b, e, n))
    return out


def lamar(d):
    """Boxes of the yard in scene metres, and what each crane moves."""
    e0, n0, h = LAMAR
    al, ri = np.array([np.sin(h), np.cos(h)]), np.array([np.cos(h), -np.sin(h)])
    spot = lambda t, s: np.array([e0, n0]) + np.multiply.outer(t, al) + np.multiply.outer(s, ri)
    rows, stacks = [], d["stacks"]
    slant = np.degrees(h) + d["slant"]
    for t, s, long_, paint, tiers in stacks:
        rows.append((*spot(t / 10, s / 10), np.degrees(h), long_, paint, tiers))
    for t, s, long_, paint in d["lots"]:
        rows.append((*spot(t / 10, s / 10), slant, long_, paint, 0))
    bare = [(*spot(t / 10, s / 10), slant, long_, paint) for t, s, long_, paint in d["chassis"]]
    cranes, used = [], set()
    for kind, group in (("big", BIG), ("small", SMALL)):
        at = sorted(t for t, _ in group)
        for t, s in group:
            i = at.index(t)
            lo = max(t - 78, (at[i - 1] + t) / 2 + 17 if i else -1e9)
            hi = min(t + 78, (at[i + 1] + t) / 2 - 17 if i + 1 < len(at) else 1e9)
            pool = [k for k, q in enumerate(stacks) if k not in used and lo < q[0] / 10 < hi and REACH[kind][0] < q[1] / 10 < REACH[kind][1] and abs(q[1] / 10 - LANE[kind]) > 3.4]
            pool.sort(key=lambda k: abs(stacks[k][0] / 10 - t))
            # A box below another one of a neighbouring row may stay; two boxes of one crane need room beside each other in the lane.
            mine = sorted(pool[:JOBS], key=lambda k: stacks[k][0])
            used |= set(mine)
            lane, jobs = [], []
            for k in mine:
                x = stacks[k][0] / 10
                x = max(x, lane[-1] + 18.6) if lane else x
                lane.append(x)
            shift = (np.mean([stacks[k][0] / 10 for k in mine]) - np.mean(lane)) if mine else 0
            y = float(level(*spot(t, MIDDLE[kind])))
            for k, x in zip(mine, lane):
                a, c, x = stacks[k][0] / 10, stacks[k][1] / 10, x + shift
                roof, low = float(level(*spot(a, c))) + stacks[k][4] * TALL - y, float(level(*spot(x, LANE[kind]))) + RIDE + TALL - y
                jobs.append([k, round(a, 1), round(c, 1), round(roof, 2), round(x, 1), LANE[kind], round(low, 2)])
            cranes.append({"kind": kind, "t": t, "s": s, "middle": MIDDLE[kind], "y": round(y, 2), "jobs": jobs})
            for j in jobs:  # a chassis waits at every place in the lane
                bare.append((*spot(j[4], j[5]), np.degrees(h), stacks[j[0]][2], 0 if j[0] % 3 else 3))
    return rows, bare, cranes


def pack(rows, mid):
    """Whole numbers only: decimetres from the middle, centimetres of height, tenths of a degree."""
    a = np.array([r[:2] for r in rows], float)
    y = level(a[:, 0], a[:, 1])
    out = []
    for r, h in zip(rows, y):
        out += [round((r[0] - mid[0]) * 10), round((r[1] - mid[1]) * 10), round(float(h) * 100), round(r[2] * 10) % 3600, *(int(v) for v in r[3:])]
    return out


def sites():
    d = json.loads((HERE / "yards.json").read_text())
    rows, bare, cranes = lamar(d["lamar"])
    g = d["gateway"]
    gate = [(e / 10, n / 10, h / 10, long_, paint, tiers) for e, n, h, long_, paint, tiers in g["stacks"]] + [(e / 10, n / 10, h / 10, long_, paint, 0) for e, n, h, long_, paint in g["lots"]]
    # The two halves of the big yard are drawn from one list; its middle is where the picture was measured from.
    yards = []
    for name, r, b in (("lamar", rows, bare), ("gateway", gate, [])):
        a = np.array([q[:2] for q in r + b])
        mid = np.round((a.min(0) + a.max(0)) / 2)
        yards.append({"name": name, "mid": mid.tolist(), "radius": round(float(np.linalg.norm(a - mid, axis=1).max())), "feeder": district(*mid), "boxes": pack(r, mid), "chassis": pack(b, mid) if b else []})
    kinds = list(KINDS)
    t = np.array([q[:2] for q in TOWERS])
    ground = level(t[:, 0], t[:, 1])
    towers = [[round(e, 1), round(n, 1), round(float(y), 1), kinds.index(k), round(h / KINDS[k], 3), how, lin(c), town] for (e, n, k, h, how, c), y, town in zip(TOWERS, ground, TOWNS, strict=True)]
    base = float(level(-9420, -10700))  # the same as in steel.py
    return {
        "paints": [lin(c) for c in d["paints"]], "frames": [lin(c) for c in d["frames"]],
        "yards": yards,
        "crane": {"at": list(LAMAR[:2]), "heading": round(float(LAMAR[2]), 5), "lamps": {"big": beams(**units.BIG), "small": beams(**units.SMALL)}, "all": cranes},
        "towers": towers,
        "flares": [{"name": name, "at": [e, round(float(level(e, n)) + top, 1), n], "feeder": min(district(*f[1:3]) for f in FLARES)} for name, e, n, top in FLARES],  # one refinery: both go together
        "furnace": {"feeder": district(-9513, -10706), "openings": [[e, round(base + y, 1), n, *size] for e, y, n, *size in FURNACE], "vent": [-9518, round(base + 41, 1), -10700]},
        "docks": [{"name": name, "kind": kind, "feeder": district(lamps[0][0], lamps[0][2]), "lamps": [list(q) for q in lamps], "spout": list(tip) if tip else None} for name, kind, lamps, tip in DOCKS],
    }


def publish():
    path = OUT / "models/industry.sites.json"
    s = json.dumps(sites(), separators=(",", ":"), allow_nan=False)
    path.write_text(s)
    print(f"{path.name}: {len(s) / 1000:.1f} KB")
    save_bundle(OUT / "models/industry.kit.bin", units.builders())
