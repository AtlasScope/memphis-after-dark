"""The landing of the Memphis Riverboats at the cobblestones, and how it moves with the river.

The landing floats: when the river rises it is hauled up the stones, when it falls it is let out again. Two arrangements
were measured in NAIP aerial photographs (U.S. Department of Agriculture, public domain). Until 2024 all barges lay in one
line along the bank (3 May 2023 at 9.4 ft on the Memphis gauge; the same at -1.4 ft on 8 October 2021). Since then the long
barge has stood out from the bank like an arm (10 June 2025 at 18.7 ft). The bows always lie to the stones, the wheels out
in the harbor.

How far the landing moves is worked out from the ground: the end of the gangway stays half a metre above the water. Put to
the test with the berths of the Island Queen on recorded days, that rule misses them by 3 to 8 m in 2026, by 5 to 9 m in
2021 and October 2023, by 11 m in November 2024, and by 25 m in March 2019, when the barges must have lain otherwise.
"""

from functools import cache

import numpy as np
from scipy.ndimage import gaussian_filter1d

from common import GAUGE_ZERO, RAW

STAGES = tuple(range(-14, 49, 2))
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
# Outlines of the barges and the boats: half width, half length, and where the middle lies ahead of the given place.
HULLS = {"landing_old": (4.25, 22, 0), "landing_long": (4.25, 22, 0), "landing_walk": (3.6, 31.3, -31.3), "landing_work": (4, 18.4, 0), "landing_shed": (2.2, 8.3, 0)}
HULLS |= {"island": (4.6, 15.5, 0), "queen": (4.5, 15.5, 0), "showboat": (6.35, 16.6, -1.4), "little": (4.25, 11.6, -0.9), "yacht": (3.6, 16.1, 0.1), "flybridge": (2.7, 10.7, 0.1), "houseboat": (2.2, 7.5, 0)}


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
    """Middle and heading of a boat at her berth on a day of the past, and how far out she is free to swing, or nothing if she had none."""
    row = next((r for r in rows if day < r.get("until", "9999")), None)
    if row and stage < row.get("above", -99):
        row = rows[0]
    boat = next((b for b in row["boats"] if b[0].lower() == name.lower()), None) if row else None
    if not boat:
        return None
    s, c = turn(row["way"])
    k = float(np.interp(stage, row["stages"], row["out"]))
    return boat[3] + s * k, boat[4] + c * k, boat[5], free(row, boat)


def free(row, boat):
    """Metres that a boat has to back out before her bow may swing to port and to starboard. She turns about her middle: no hull
    beside her berth may reach into the circle of her bow on the one side, nor into that of her stern on the other."""
    _, mine, _, e0, n0, heading, size = boat
    s, c = turn(heading)
    circle = np.hypot(*HULLS[mine][:2]) * size + 1
    out = [14.0, 14.0]
    for model, e, n, h, scale in [(*part, 1) for part in row["parts"]] + [(b[1], *b[3:]) for b in row["boats"] if b is not boat]:
        x, y = outline(e - e0, n - n0, h, *(v * scale for v in HULLS[model]))
        aside, astern = x * c - y * s, -x * s - y * c
        for side in (0, 1):
            near = (np.abs(aside) < circle) & ((aside > 0) == side)
            if near.any():
                out[side] = max(out[side], float((astern[near] + np.sqrt(circle**2 - aside[near] ** 2)).max()))
                out[1 - side] = max(out[1 - side], float(astern[near].max()))
    return out


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def lane(place, stage, long=15.5):
    """How far a boat can back straight out of her berth before she swings: until her bow is well clear of the boats beside her,
    or until her stern comes to the shallow side of the harbor."""
    e, n, heading, _ = place
    s, c = turn(heading)
    far = np.arange(30, 44, 1.0)
    deep = stage * 0.3048 - ground(e - s * (far + long), n - c * (far + long)) > 0.9
    return float(far[deep].max()) if deep.any() else 30.0


def moor(path, ahead, place, stage):
    """Brings an excursion boat to her berth whenever she rests near it, bow to the stones: her positions scatter by some metres and
    no heading is sent. She backs straight out, swings about her middle and falls in with her recorded course; on the way home she
    does the same the other way round. `ahead` is how far the antenna stands ahead of her middle. Returns the largest move, metres."""
    e, n, heading, clear = place
    s, c = turn(heading)
    lie = np.radians(heading)
    e0, n0, course = path["e"].copy(), path["n"].copy(), np.radians(path["h"])
    off, slow = np.hypot(e0 - e - s * ahead, n0 - n - c * ahead), np.hypot(path["ve"], path["vn"]) < 0.15
    near = (path["still"] & (off < 90)) | (slow & (off < 45))  # a record may end as she comes in, before she counts as at rest
    if not near.any():
        return 0.0
    back = lane(place, stage)
    travel = np.r_[0, np.cumsum(np.hypot(np.diff(e0), np.diff(n0)))]
    edge = np.flatnonzero(np.diff(np.r_[0, near, 0]))
    rests = [(edge[0], edge[1] - 1)]
    for a, b in zip(edge[2::2], edge[3::2] - 1, strict=True):
        if travel[a] - travel[rests[-1][1]] < 2 * back + 40:  # shifting her lines
            rests[-1] = (rests[-1][0], b)
        else:
            rests.append((a, b))
    wrap = lambda x: (x + np.pi) % (2 * np.pi) - np.pi  # noqa: E731
    middle = {"e": e0 - np.sin(course) * ahead, "n": n0 - np.cos(course) * ahead}
    berth_at, astern = {"e": e, "n": n}, {"e": -s, "n": -c}
    was = {key: v.copy() for key, v in middle.items()}
    path["close"] = np.zeros(len(e0), bool)
    for a, b in rests:
        for key, v in middle.items():
            v[a : b + 1] = berth_at[key]
        course[a : b + 1] = lie
        path["still"][a : b + 1] = True
    for i in range(len(rests) + 1):
        start, end = rests[i - 1][1] if i else 0, rests[i][0] if i < len(rests) else len(travel) - 1
        k = np.arange(start, end + 1)
        if len(k) < 3:
            continue
        gone = travel[k] - travel[start] if i else np.full(len(k), 1e6)
        left = travel[end] - travel[k] if i < len(rests) else np.full(len(k), 1e6)
        # Beyond the lane she keeps to the recorded way, moved to where the lane ends; the move fades out over the water.
        for key, v in middle.items():
            first = berth_at[key] + astern[key] * back - np.interp(back, gone, was[key][k]) if i else 0.0
            then = berth_at[key] + astern[key] * back - np.interp(-back, -left, was[key][k]) if i < len(rests) else 0.0
            shift = first * (1 - ease((gone - back) / 260)) * left + then * (1 - ease((left - back) / 260)) * gone
            v[k] = was[key][k] + shift / np.maximum(gone + left, 1e-6)
            v[k] = np.where(gone < back, berth_at[key] + astern[key] * gone, v[k])
            v[k] = np.where(left < back, berth_at[key] + astern[key] * left, v[k])
            # The corner at the end of the lane is rounded off outside, not while she is still beside the next boat.
            soft = gaussian_filter1d(v[k], 1.0, mode="nearest")
            v[k] += (soft - v[k]) * np.clip((np.minimum(gone, left) - min(back, max(clear))) / 15, 0, 1)
        path["close"][k] = np.minimum(gone, left) < back + 15
        if i:
            # Her bow begins to swing once it is free on that side, and she is round when she gathers way.
            begin = clear[int(wrap(course[k[min(int(np.searchsorted(gone, back + 45)), len(k) - 1)]] - lie) > 0)]
            away = min(int(np.searchsorted(gone, begin)), len(k) - 1)
            turned = np.clip((np.arange(len(k)) - away) * 15 / 330 + (gone - begin) / (184 - begin), 0, 1)
            by = wrap(course[k[min(int(np.argmax(turned >= 1)) or len(k) - 1, len(k) - 1)]] - lie)
            swing = turned < 1
            course[k] = np.where(swing, lie + by * ease(turned), course[k])
        if i < len(rests):
            home = int(np.argmax(left < back + 90))
            by = wrap(lie - course[k[home]])
            lined_up = max(back - 4, clear[int(by < 0)])
            course[k[home:]] = course[k[home]] + by * ease((left[home] - left[home:]) / max(left[home] - lined_up, 1e-6))
    path["e"], path["n"] = middle["e"] + np.sin(course) * ahead, middle["n"] + np.cos(course) * ahead
    path["h"] = np.degrees(np.unwrap(course))
    return float(np.hypot(path["e"] - e0, path["n"] - n0).max())


if __name__ == "__main__":
    for row in landings():
        print(row.get("until", "now"))
        print("  stage", *(f"{v:6d}" for v in row["stages"]))
        print("  out  ", *(f"{v:6.1f}" for v in row["out"]))
        print("  foot ", *(f"{f - st * 0.3048:6.2f}" for f, st in zip(row["foot"], row["stages"], strict=True)))
