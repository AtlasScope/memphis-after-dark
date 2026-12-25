"""The landing of the Memphis Riverboats at the cobblestones, and how it moves with the river.

The landing floats: when the river rises it is hauled up the stones, when it falls it is let out again. Two arrangements
were measured in NAIP aerial photographs (U.S. Department of Agriculture, public domain). Until 2024 all barges lay in one
line along the bank (3 May 2023 at 9.4 ft on the Memphis gauge; the same at -1.4 ft on 8 October 2021). Since then the long
barge has stood out from the bank like an arm (10 June 2025 at 18.7 ft). The bows always lie to the stones, the wheels out
in the harbor.

How far the landing moves is worked out from the ground: the end of the gangway stays half a metre above the water. Put to
the test with the berths of the Island Queen on eleven recorded days, that rule was right to about three metres for the new
arrangement; for the old one at low water the photograph of 2021 and the recordings of October 2023 give a shorter way.
"""

from functools import cache

import numpy as np

from common import GAUGE_ZERO, RAW

STAGES = tuple(range(-14, 51, 2))
GANGWAY = 15.5  # metres
# The new arrangement ends where its long barge would lie on the mud; then it is laid along the bank as it used to be.
ARM_ABOVE = -7

# Middle and heading of everything that floats, at the stage of the photograph. The walkway's place is that of its head. The gangway: hinge,
# heading, height of the deck it hangs on.
LANDINGS = [
    {
        "until": "2024-07-01",
        "photo": 9.4,
        "way": 293,
        "gangway": (275.4, -34.4, 113, 0.78),
        "parts": [("landing_old", 288.0, 3.0, 201.4), ("landing_walk", 278.9, -18.9, 21.2), ("landing_work", 302.4, 41.1, 20.8)],
        # Name, model, paint, middle, heading, scale. Which hull is which boat was read from photographs taken on the ground.
        "boats": [
            ("Island Queen", "island", "island", 259.2, -20.3, 108.5, 1.0),
            ("Memphis Showboat", "showboat", "showboat", 252.6, -31.4, 112, 1.0),
            ("Memphis Queen III", "queen", "queen", 246.8, -43.0, 109, 1.05),
            ("Memphis Queen II", "little", "island", 244.4, -66.1, 105, 1.05),
            ("", "yacht", "viking", 295.0, 45.4, 23, 1.0),
            ("", "flybridge", "craft", 275.9, 9.8, 21.5, 1.0),
        ],
        # Metres that the landing had moved out at lower stages: from the photograph of 2021 and the berths of October 2023.
        "seen": [(-12.0, 20.6), (-1.4, 11.5), (9.4, 0.0)],
    },
    {
        "photo": 18.66,
        "way": 290,
        "gangway": (311.9, 7.1, 98.5, 1.12),
        "parts": [("landing_long", 290.0, 10.3, 98.5), ("landing_walk", 299.0, 4.0, 8.4), ("landing_work", 315.4, 30.0, 9), ("landing_shed", 278.3, -44.6, 97)],
        "boats": [
            ("Island Queen", "island", "island", 277.5, -12.5, 97, 1.0),
            ("Memphis Showboat", "showboat", "showboat", 283.0, 25.2, 99.4, 1.0),
            ("Memphis Queen III", "queen", "queen", 306.2, 34.0, 189, 0.95),
            ("Belle of Memphis", "queen", "belle", 276.4, -31.4, 97, 0.83),
            ("Memphis Queen II", "little", "island", 287.0, 46.5, 97, 1.0),
            ("", "yacht", "viking", 282.6, 36.4, 279, 0.97),
            ("", "houseboat", "craft2", 278.6, -39.2, 97, 1.0),
            ("", "flybridge", "craft", 276.2, -50.4, 97, 1.0),
        ],
        "seen": [],
    },
]
# Outlines of the barges: half width, half length, and where the middle lies ahead of the given place.
HULLS = {"landing_old": (4.25, 22, 0), "landing_long": (4.25, 22, 0), "landing_walk": (3.6, 31.3, -31.3), "landing_work": (4, 18.4, 0), "landing_shed": (2.2, 8.3, 0)}


@cache
def survey():
    """Ground and river bed around the landing, one metre apart: heights, west edge, north edge."""
    import rasterio
    from rasterio.windows import from_bounds

    with rasterio.open(RAW / "ground" / "r0_1m.tif") as r:
        z = r.read(1, window=from_bounds(140, -190, 460, 190, r.transform)).astype(float)
    return z - GAUGE_ZERO, 140.0, 190.0


def ground(e, n):
    z, west, north = survey()
    x, y = np.clip(np.asarray(e) - west - 0.5, 0, z.shape[1] - 1.001), np.clip(north - np.asarray(n) - 0.5, 0, z.shape[0] - 1.001)
    i, j = x.astype(int), y.astype(int)
    u, v = x - i, y - j
    return (z[j, i] * (1 - u) + z[j, i + 1] * u) * (1 - v) + (z[j + 1, i] * (1 - u) + z[j + 1, i + 1] * u) * v


def turn(heading):
    h = np.radians(heading)
    return np.sin(h), np.cos(h)


def outline(e, n, heading, half, long, ahead, step=2.0):
    """Points along the edge of a hull."""
    s, c = turn(heading)
    y = np.arange(-long, long + 0.1, step)
    x = np.arange(-half, half + 0.1, step)
    p = np.r_[np.c_[np.full(len(y), -half), y], np.c_[np.full(len(y), half), y], np.c_[x, np.full(len(x), -long)], np.c_[x, np.full(len(x), long)]]
    p[:, 1] += ahead
    return e + p[:, 0] * c + p[:, 1] * s, n - p[:, 0] * s + p[:, 1] * c


def slide(landing):
    """For each stage the metres out from the photograph's place, and the height of the ground under the end of the gangway."""
    s, c = turn(landing["way"])
    e, n, heading, _ = landing["gangway"]
    gs, gc = turn(heading)
    e, n = e + gs * GANGWAY, n + gc * GANGWAY
    k = np.arange(-80, 80.1, 0.5)
    foot = ground(e + s * k, n + c * k)
    foot = np.convolve(np.pad(foot, 4, "edge"), np.ones(9) / 9, "valid")  # stones and kerbs are no reason to jump
    # Highest ground under any barge, for each way out.
    under = np.full(len(k), -99.0)
    for model, pe, pn, h in landing["parts"]:
        x, y = outline(pe, pn, h, *HULLS[model])
        z = ground((x[:, None] + s * k).ravel(), (y[:, None] + c * k).ravel()).reshape(len(x), -1)
        under = np.maximum(under, np.percentile(z, 97, axis=0))
    out, height = [], []
    for stage in STAGES:
        water = stage * 0.3048
        want = k[np.argmin(np.abs(np.minimum.accumulate(foot) - water - 0.55))]
        if landing["seen"] and stage < landing["photo"]:
            want = min(want, np.interp(stage, *np.array(landing["seen"]).T))
        afloat = k[(k >= want) & (under < water + 0.15)]
        out.append(float(afloat[0] if len(afloat) else want))
        height.append(float(np.interp(out[-1], k, foot)))
    return out, height


def landings():
    """The entry for the river's index."""
    rows = []
    for landing in LANDINGS:
        out, foot = slide(landing)
        row = {"way": landing["way"], "stages": list(STAGES), "out": [round(v, 1) for v in out], "foot": [round(v, 2) for v in foot], "gangway": list(landing["gangway"]), "parts": [list(p) for p in landing["parts"]], "boats": [list(b) for b in landing["boats"]]}
        rows.append({**({"until": landing["until"]} if "until" in landing else {"above": ARM_ABOVE}), **row})
    return rows


def berth(rows, day, name, stage):
    """Middle and heading of a boat at her berth on a day of the past, or nothing if she had none."""
    row = next((r for r in rows if day < r.get("until", "9999")), None)
    if row and stage < row.get("above", -99):
        row = rows[0]
    boat = next((b for b in row["boats"] if b[0].lower() == name.lower()), None) if row else None
    if not boat:
        return None
    s, c = turn(row["way"])
    k = float(np.interp(stage, row["stages"], row["out"]))
    return boat[3] + s * k, boat[4] + c * k, boat[5]


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def moor(path, ahead, place):
    """Brings an excursion boat to her berth whenever she rests near it, bow to the stones: her positions scatter by some metres and
    no heading is sent. She backs out by her own length and comes round to her course in two minutes; on the way home she turns in
    over the last hundred metres. `ahead` is how far the antenna stands ahead of her middle. Returns the largest move, metres."""
    e, n, heading = place
    s, c = turn(heading)
    e, n = e + s * ahead, n + c * ahead
    near = path["still"] & (np.hypot(path["e"] - e, path["n"] - n) < 90)
    if not near.any():
        return 0.0
    travel = np.r_[0, np.cumsum(np.hypot(np.diff(path["e"]), np.diff(path["n"])))]
    edge = np.flatnonzero(np.diff(np.r_[0, near, 0]))
    rests = [(edge[0], edge[1] - 1)]
    for a, b in zip(edge[2::2], edge[3::2] - 1, strict=True):
        if travel[a] - travel[rests[-1][1]] < 70:  # shifting her lines
            rests[-1] = (rests[-1][0], b)
        else:
            rests.append((a, b))
    e0, n0, course, lie = path["e"].copy(), path["n"].copy(), np.radians(path["h"]), np.radians(heading)
    wrap = lambda x: (x + np.pi) % (2 * np.pi) - np.pi  # noqa: E731
    for a, b in rests:
        path["e"][a : b + 1], path["n"][a : b + 1], course[a : b + 1] = e, n, lie
        path["still"][a : b + 1] = True
    for i in range(len(rests) + 1):
        start, end = rests[i - 1][1] if i else 0, rests[i][0] if i < len(rests) else len(travel) - 1
        k = np.arange(start, end + 1)
        gone = travel[k] - travel[start] if i else np.full(len(k), 1e6)
        left = travel[end] - travel[k] if i < len(rests) else np.full(len(k), 1e6)
        # The way from the recorded place to the berth fades out over the water; on a short trip the one passes into the other.
        for key, to, old in (("e", e, e0), ("n", n, n0)):
            first, then = (to - old[start]) * (1 - ease(gone / 260)), (to - old[end]) * (1 - ease(left / 260))
            path[key][k] = old[k] + (first * left + then * gone) / np.maximum(gone + left, 1e-6)
        away = 0
        if i:
            away = min(int(np.searchsorted(gone, 28)), len(k) - 1)
            clear = min(away + 8, len(k) - 1)
            by = wrap(course[k[clear]] - lie)
            course[k[:clear]] = lie + by * ease(np.clip(np.arange(clear) - away + 1, 0, None) / max(clear - away, 1))
            away = clear
        if i < len(rests):
            home = max(away, int(np.argmax(left < 100)))
            by = wrap(lie - course[k[home]])
            course[k[home:]] = course[k[home]] + by * ease(1 - left[home:] / max(left[home], 1e-6))
    path["h"] = np.degrees(np.unwrap(course))
    return float(np.hypot(path["e"] - e0, path["n"] - n0).max())


if __name__ == "__main__":
    for row in landings():
        print(row.get("until", "now"))
        print("  stage", *(f"{v:6d}" for v in row["stages"]))
        print("  out  ", *(f"{v:6.1f}" for v in row["out"]))
        print("  foot ", *(f"{f - st * 0.3048:6.2f}" for f, st in zip(row["foot"], row["stages"], strict=True)))
