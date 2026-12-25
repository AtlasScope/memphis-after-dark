"""The river's traffic: recorded AIS days, cleaned and smoothed into motion the page can play forwards and backwards.

    python pipeline/river_traffic.py fetch 2024-12-24 2024-12-25     # keep the Memphis box of a national day
    python pipeline/river_traffic.py build [2024-12-24 ...]          # public/data/river/
    python pipeline/river_traffic.py places                          # only the index: fleets, docks, landing, lines

Positions come about once a minute and scatter by five to ten metres. A tow of 35 barges turns two degrees a minute,
so a Kalman smoother that knows how sluggish each kind of vessel is finds the real path between them.
Source: MarineCadastre.gov (NOAA Office for Coastal Management, BOEM, U.S. Coast Guard), CC0 1.0.
"""

import datetime as dt
import io
import json
import math
import sys
import time
import zlib
from zoneinfo import ZoneInfo

import numpy as np
import pyarrow.parquet as pq
from numba import njit
from scipy.ndimage import gaussian_filter1d

from common import OUT, RAW, gz, to_local
from river_afloat import Water, ease_off
from river_apart import Body, among, keep_apart, overlap
from river_landing import berth, moor
from river_places import piers, places
from river_tows import MODELS, compose, outline_of, pare, smaller

AIS = RAW / "river" / "ais"
CITY = ZoneInfo("America/Chicago")
KNOT = 0.514444
STEP = 15  # seconds between the points of the dense path

# The recorded evenings the page can play: noon to noon at Memphis. `opening` is the towboat that is on her way up to
# the M bridge as the evening begins; the day is set to the clock by her (see src/sim/river.ts). `lowest` is the lowest
# stage, in feet, on which the page plays the day for dates of other years: nothing may lie dry then.
DAYS = {
    "2024-12-24": {"opening": "SALLY ARCHER", "lowest": 8.5, "note": "Christmas Eve"},
    "2026-09-26": {"lowest": -1, "note": "a Saturday with the excursion boats out"},
    "2023-10-17": {"lowest": -12, "note": "the lowest water ever recorded at Memphis"},
    "2019-03-04": {"lowest": 38, "note": "high water"},
    "2021-05-12": {"closed": True, "lowest": 9, "note": "the river closed under the cracked I-40 bridge"},
}


# ---------------------------------------------------------------- the national files

def fetch(day):
    """Streams one national day and writes only what lies in the Memphis box."""
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.csv as csv
    import requests
    import zstandard

    pa.set_cpu_count(1)
    url = f"https://noaaocm.blob.core.windows.net/ais/csv2/csv{day[:4]}/ais-{day}.csv.zst"
    south, north, west, east = (34.9, 35.35, -90.35, -89.95) if day.startswith("2021-05") else (35.02, 35.25, -90.22, -90.0)
    for attempt in range(4):
        try:
            answer = requests.get(url, stream=True, timeout=120, headers={"User-Agent": "python-requests"})
            answer.raise_for_status()
            stream = io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(answer.raw, read_size=1 << 20), 1 << 22)
            table = csv.open_csv(stream, read_options=csv.ReadOptions(block_size=1 << 24), convert_options=csv.ConvertOptions(strings_can_be_null=True))
            names = {n.lower(): n for n in table.schema.names}
            lat, lon = names.get("latitude") or names["lat"], names.get("longitude") or names["lon"]
            keep = []
            for batch in table:
                inside = pc.and_(pc.and_(pc.greater_equal(batch[lat], south), pc.less_equal(batch[lat], north)), pc.and_(pc.greater_equal(batch[lon], west), pc.less_equal(batch[lon], east)))
                part = batch.filter(inside)
                if part.num_rows:
                    keep.append(part)
            AIS.mkdir(parents=True, exist_ok=True)
            pq.write_table(pa.Table.from_batches(keep, schema=table.schema), AIS / f"{day}.parquet", compression="zstd")
            print(day, sum(k.num_rows for k in keep), "positions")
            return
        except (requests.RequestException, OSError) as error:
            print(day, "try", attempt + 1, type(error).__name__)
            time.sleep(5 * 2**attempt)
    raise SystemExit(f"could not fetch {day}")


def numbers(column):
    out = np.full(len(column), np.nan)
    for i, value in enumerate(column):
        try:
            out[i] = float(value)
        except (TypeError, ValueError):
            pass
    return out


def read(days):
    """All vessels of some days: MMSI -> arrays of time, place, speed, course and heading, and what they say of themselves."""
    parts = []
    for day in days:
        table = pq.read_table(AIS / f"{day}.parquet")
        names = {n.lower(): n for n in table.schema.names}

        def column(*keys):
            return next((table[names[k]].to_pylist() for k in keys if k in names), [None] * table.num_rows)

        stamp = np.array([np.datetime64(str(a)[:19].replace(" ", "T")) for a in column("base_date_time", "basedatetime")]).astype("datetime64[s]").astype("int64")
        east, north = to_local(numbers(column("longitude", "lon")), numbers(column("latitude", "lat")))
        parts.append((np.array(column("mmsi"), dtype="int64"), stamp, east, north, np.array([a or "" for a in column("vessel_name", "vesselname")], dtype=object), *(numbers(column(k)) for k in ("length", "width", "sog", "cog", "heading", "draft")), numbers(column("vessel_type", "vesseltype"))))
    mmsi, stamp, east, north, name, length, width, sog, cog, heading, draft, kind = (np.concatenate(p) for p in zip(*parts, strict=True))
    vessels = []
    for m in np.unique(mmsi):
        k = np.flatnonzero(mmsi == m)
        k = k[np.argsort(stamp[k], kind="stable")]
        k = k[np.r_[True, np.diff(stamp[k]) > 0]]
        if len(k) < 4:
            continue
        said = [n for n in name[k] if n]
        best = lambda c: float(np.nanmax(np.r_[0.0, c[k]]))  # noqa: E731
        vessels.append({"name": max(sorted(set(said)), key=said.count).strip() if said else "", "length": best(length), "width": best(width), "draft": best(draft), "kind": int(best(kind)),
                        "t": stamp[k], "e": east[k], "n": north[k], "sog": sog[k] * KNOT, "cog": np.radians(cog[k]), "hdg": np.where(heading[k] < 360, heading[k], np.nan)})
    return vessels


# ---------------------------------------------------------------- the path between the positions

@njit(cache=True)
def rts(t, p, v, sp, sv, q):
    """Kalman filter and Rauch-Tung-Striebel smoother for one axis: place and speed, pushed by random acceleration."""
    n = len(t)
    x, px = np.zeros((n, 2)), np.zeros((n, 2, 2))
    xf, pf = np.zeros((n, 2)), np.zeros((n, 2, 2))
    first = 0
    while np.isnan(p[first]):
        first += 1
    a, b = p[first], 0.0 if np.isnan(v[first]) else v[first]
    paa, pab, pbb = 1e4, 0.0, 4.0
    for i in range(n):
        if i:
            h = t[i] - t[i - 1]
            a += b * h
            paa, pab, pbb = paa + 2 * h * pab + h * h * pbb + q[i] * h**3 / 3, pab + h * pbb + q[i] * h * h / 2, pbb + q[i] * h
        x[i, 0], x[i, 1], px[i, 0, 0], px[i, 0, 1], px[i, 1, 0], px[i, 1, 1] = a, b, paa, pab, pab, pbb
        if not np.isnan(p[i]):
            s = paa + sp[i] ** 2
            r = p[i] - a
            ka, kb = paa / s, pab / s
            a, b = a + ka * r, b + kb * r
            paa, pab, pbb = paa * (1 - ka), pab * (1 - ka), pbb - kb * pab
        if not np.isnan(v[i]):
            s = pbb + sv[i] ** 2
            r = v[i] - b
            if r * r < 25 * s:
                ka, kb = pab / s, pbb / s
                a, b = a + ka * r, b + kb * r
                paa, pab, pbb = paa - ka * pab, pab * (1 - kb), pbb * (1 - kb)
        xf[i, 0], xf[i, 1], pf[i, 0, 0], pf[i, 0, 1], pf[i, 1, 0], pf[i, 1, 1] = a, b, paa, pab, pab, pbb
    for i in range(n - 2, -1, -1):
        h = t[i + 1] - t[i]
        d = px[i + 1, 0, 0] * px[i + 1, 1, 1] - px[i + 1, 0, 1] ** 2
        # gain = P F' inv(P')
        f00, f01 = pf[i, 0, 0] + h * pf[i, 0, 1], pf[i, 0, 1]
        f10, f11 = pf[i, 1, 0] + h * pf[i, 1, 1], pf[i, 1, 1]
        c00 = (f00 * px[i + 1, 1, 1] - f01 * px[i + 1, 1, 0]) / d
        c01 = (-f00 * px[i + 1, 0, 1] + f01 * px[i + 1, 0, 0]) / d
        c10 = (f10 * px[i + 1, 1, 1] - f11 * px[i + 1, 1, 0]) / d
        c11 = (-f10 * px[i + 1, 0, 1] + f11 * px[i + 1, 0, 0]) / d
        r0, r1 = xf[i + 1, 0] - x[i + 1, 0], xf[i + 1, 1] - x[i + 1, 1]
        xf[i, 0] += c00 * r0 + c01 * r1
        xf[i, 1] += c10 * r0 + c11 * r1
    return xf


class Line:
    """The river's own coordinates: metres upstream along the centreline, metres toward Tennessee."""

    def __init__(self):
        for feature in json.load(open(RAW / "river" / "sailing_line.geojson"))["features"]:
            if "centreline" in feature["properties"]["kind"]:
                lon, lat = np.array(feature["geometry"]["coordinates"]).T
        e, n = to_local(lon, lat)
        s = np.r_[0, np.cumsum(np.hypot(np.diff(e), np.diff(n)))]
        if n[-1] < n[0]:
            e, n, s = e[::-1], n[::-1], s[-1] - s[::-1]
        grid = np.arange(0, s[-1], 100.0)
        e, n = np.interp(grid, s, e), np.interp(grid, s, n)
        keep = (n > -19000) & (n < 17000) & (e > -17500) & (e < 9000)
        self.e, self.n = e[keep], n[keep]
        self.s = np.arange(len(self.e)) * 100.0
        ue, un = np.gradient(self.e), np.gradient(self.n)
        size = np.hypot(ue, un)
        self.ue, self.un = ue / size, un / size

    def to(self, e, n):
        e, n = np.atleast_1d(e), np.atleast_1d(n)
        k = np.argmin((e[:, None] - self.e) ** 2 + (n[:, None] - self.n) ** 2, axis=1)
        de, dn = e - self.e[k], n - self.n[k]
        return self.s[k] + de * self.ue[k] + dn * self.un[k], de * self.un[k] - dn * self.ue[k]

    def at(self, s, d=0.0):
        ue, un = np.interp(s, self.s, self.ue), np.interp(s, self.s, self.un)
        size = np.hypot(ue, un)
        return np.interp(s, self.s, self.e) + d * un / size, np.interp(s, self.s, self.n) - d * ue / size


class Current:
    """Surface current of the modelled river at one stage (research layer, reconstructed)."""

    STAGES = (-10, -5, 0, 5, 11, 18, 25, 32, 38, 44)

    def __init__(self, stage):
        import rasterio

        self.file = rasterio.open(RAW / "river" / "currents_r1_20m.tif")
        upper = int(np.clip(np.searchsorted(self.STAGES, stage), 1, len(self.STAGES) - 1))
        low, high = self.STAGES[upper - 1], self.STAGES[upper]
        self.mix = float(np.clip((stage - low) / (high - low), 0, 1))
        self.bands = [2 * upper - 1, 2 * upper, 2 * upper + 1, 2 * upper + 2]

    def at(self, e, n):
        rows = np.array([v for v in self.file.sample(zip(e, n, strict=True), indexes=self.bands)], dtype=float)
        rows[rows < -30000] = 0
        return (rows[:, :2] * (1 - self.mix) + rows[:, 2:] * self.mix) / 1000


def pieces(v, water):
    """The stretches of a record in which it is known where the boat was. Ends without water near them are left out: a crew
    boat on its trailer, or somebody else's position. A long silence breaks the record in two when it lies between two far
    places or when she was under way: a boat that comes back after an hour has been somewhere."""
    # The dredge and the end of her pipe work on the very bar that the survey still shows.
    keep = water.ashore(v["e"], v["n"]) < (2000 if v["name"].startswith("HURLEY") else 60)
    t, e, n, going = v["t"][keep], v["e"][keep], v["n"][keep], np.nan_to_num(v["sog"][keep]) > 1
    gap, far = np.diff(t), np.hypot(np.diff(e), np.diff(n))
    ends = np.flatnonzero((gap > 1500) & np.where(far > 250, far / np.maximum(gap, 1) < 0.6, going[:-1] | going[1:]))
    rows = np.split(np.flatnonzero(keep), ends + 1)
    return [{**v, **{key: v[key][k] for key in ("t", "e", "n", "sog", "cog", "hdg")}} for k in rows if len(k) >= 6]


def shifts(v):
    """Towboats leave their barges in a fleet and run about without them. One that turns on the spot has none: the record is
    cut at the rests between which that happens, and the tow stays with the parts in which she really goes somewhere."""
    reach = v["length"] - 25 if v["length"] > 75 else 130 if v["length"] > 26 else 0
    good = np.flatnonzero(np.isfinite(v["hdg"]))
    if not reach or len(good) < 5:
        return [v]
    t = v["t"]
    h = np.unwrap(np.radians(v["hdg"][good]))
    h[1:-1] = np.median([h[:-2], h[1:-1], h[2:]], 0)  # one wrong heading is not a turn
    turn = np.abs(np.diff(h))
    spins = t[good[1:]][(turn > 0.4) & (turn / np.diff(t[good]) * reach > 3)]
    if not len(spins):
        return [v]
    still = np.nan_to_num(v["sog"], nan=9.0) < 0.15
    runs = np.split(np.arange(len(t)), np.flatnonzero(np.diff(still)) + 1)
    bounds = [-np.inf, *((t[r[0]] + t[r[-1]]) / 2 for r in runs if still[r[0]] and t[r[-1]] - t[r[0]] > 600), np.inf]
    light = []
    for a, b in zip(bounds[:-1], bounds[1:], strict=True):
        k = (t >= a) & (t <= b)
        light.append(bool(((spins > a) & (spins <= b)).any() or np.hypot(np.ptp(v["e"][k]), np.ptp(v["n"][k])) < 4000))
    out, i = [], 0
    while i < len(light):
        j = i
        while j + 1 < len(light) and light[j + 1] == light[i]:
            j += 1
        # Both parts lie at the rest for some minutes, so that the boat herself stays when her barges go.
        k = (t > bounds[i] - 200) & (t < bounds[j + 1] + 200)
        out.append({**v, **{key: v[key][k] for key in ("t", "e", "n", "sog", "cog", "hdg")}, "light": light[i]})
        i = j + 1
    return [p for p in out if len(p["t"]) >= 4]


def compass(v):
    """Some boats send a heading that is off by a constant, because the instrument was never set to the bow, or one that has
    nothing to do with where they go. The first is put right by the courses she makes at speed, the second is not used."""
    k = np.flatnonzero((v["sog"] > 1.5) & np.isfinite(v["hdg"]) & np.isfinite(v["cog"]))
    if len(k) < 20:
        return v
    off = np.radians(v["hdg"][k]) - v["cog"][k]
    mean = math.atan2(np.median(np.sin(off)), np.median(np.cos(off)))
    along = np.abs((np.degrees(off) + 90) % 180 - 90)  # going astern is no fault
    fits = np.abs((np.degrees(off - mean) + 180) % 360 - 180) < 30
    if abs(mean) > 0.6 and fits.mean() > 0.8:
        print(f"  {v['name'] or 'a boat'}: her heading is put right by {-math.degrees(mean):.0f} degrees")
        return {**v, "hdg": (v["hdg"] - math.degrees(mean)) % 360}
    if (along < 40).mean() < 0.65:
        print(f"  {v['name'] or 'a boat'}: her heading is not used")
        return {**v, "hdg": np.full(len(v["hdg"]), np.nan)}
    return v


def smooth(v, line, water):
    """A dense path every STEP seconds: time, east, north, speeds, and the heading in unwrapped degrees where it was sent."""
    t, e, n = v["t"].astype(float), v["e"], v["n"]
    # Single positions that jump away and back belong to somebody else or to a bad fix: they lie far beside the line between
    # their neighbours, farther than the boat could have gone at the speed she sent.
    ok = np.ones(len(t), bool)
    for _ in range(3):
        k = np.flatnonzero(ok)
        if len(k) < 6:
            break
        before, after = np.diff(t[k])[:-1], np.diff(t[k])[1:]
        u = before / (before + after)
        off = np.hypot(e[k][1:-1] - e[k][:-2] * (1 - u) - e[k][2:] * u, n[k][1:-1] - n[k][:-2] * (1 - u) - n[k][2:] * u)
        pace = np.maximum(np.maximum(v["sog"][k][:-2], v["sog"][k][1:-1]), v["sog"][k][2:])
        worst = off > 45 + 0.75 * np.nan_to_num(pace, nan=3.0) * np.maximum(before, after)
        # Of two suspects side by side only the worse one goes, then the test is run again.
        score = np.where(worst, off, 0)
        worst &= (score >= np.r_[0, score[:-1]]) & (score >= np.r_[score[1:], 0])
        if not worst.any():
            break
        ok[k[1:-1][worst]] = False
    t, e, n = t[ok], e[ok], n[ok]
    sog, cog, hdg = v["sog"][ok], v["cog"][ok], v["hdg"][ok]
    ve, vn = sog * np.sin(cog), sog * np.cos(cog)
    slow = sog < 0.35
    ve, vn = np.where(slow, 0.0, ve), np.where(slow, 0.0, vn)
    heavy = v["length"] > 75 and not v.get("light")
    push = 2.0e-4 if heavy else 1.2e-3 if v["length"] >= 30 else 1.2e-2
    # A silence is filled along the river or around the point of land, not across it. Left empty, it would send the curve out
    # as fast as she last went and back again.
    add = []
    for i in np.flatnonzero(np.diff(t) > 90):
        a, b, gap = (e[i], n[i]), (e[i + 1], n[i + 1]), t[i + 1] - t[i]
        far = math.dist(a, b)
        m = np.arange(1, int(gap // 45) + 1) / (gap / 45)
        m = m[m < 0.98]
        (s0, s1), (d0, d1) = line.to(e[i : i + 2], n[i : i + 2])
        if gap > 240 and far > 250 and max(abs(d0), abs(d1)) < 900:
            pe, pn = line.at(s0 + (s1 - s0) * m, d0 + (d1 - d0) * m)
            if (water.ashore(pe, pn) < 10).all():
                add.append(np.c_[t[i] + gap * m, pe, pn, np.full(len(m), 30.0)])
                continue
        if far < 120 or not water.blocked(a, b):
            if gap > 180:
                add.append(np.c_[t[i] + gap * m, a[0] + (b[0] - a[0]) * m, a[1] + (b[1] - a[1]) * m, np.full(len(m), 8.0)])
            continue
        x, y = water.way(a, b)
        along = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
        add.append(np.c_[t[i] + gap * m, np.interp(m * along[-1], along, x), np.interp(m * along[-1], along, y), np.full(len(m), 8.0)])
    extra = np.concatenate(add) if add else np.zeros((0, 4))
    grid = np.arange(math.ceil(t[0] / STEP) * STEP, t[-1] + 1, STEP, dtype=float)
    every = np.unique(np.r_[t, extra[:, 0], grid])
    pe, pn = put(every, t, e), put(every, t, n)
    se = np.full(len(every), 6.0)
    if len(extra):
        k = np.searchsorted(every, extra[:, 0])
        free = np.isnan(pe[k])
        pe[k[free]], pn[k[free]], se[k[free]] = extra[free, 1], extra[free, 2], extra[free, 3]
    sv = np.full(len(every), 0.2)
    # Where the speeds she sent change quickly she was allowed to: starting, stopping, turning on the spot.
    known = np.isfinite(ve) & np.isfinite(vn)
    jump = np.hypot(np.diff(ve[known]), np.diff(vn[known]))
    lively = push + np.maximum(0, jump - 0.35) ** 2 / np.maximum(np.diff(t[known]), 5)
    push = lively[np.clip(np.searchsorted(t[known], every) - 1, 0, len(lively) - 1)] if len(lively) else np.full(len(every), push)
    path_e = rts(every, pe, put(every, t, ve), se, sv, push)
    path_n = rts(every, pn, put(every, t, vn), se, sv, push)
    k = np.searchsorted(every, grid)
    out = {"t": grid, "e": path_e[k, 0], "n": path_n[k, 0], "ve": path_e[k, 1], "vn": path_n[k, 1]}
    good = np.isfinite(hdg)
    if good.sum() > 5 and good.mean() > 0.3:
        h = np.degrees(np.unwrap(np.radians(hdg[good])))
        both = np.unique(np.r_[t[good], grid])
        turn = 2e-5 if heavy else 2e-4 if v["length"] >= 30 else 2e-2
        # Where the rate of turn changes at once she put her rudders over; the filter must not lag behind.
        rate = np.diff(h) / np.maximum(np.diff(t[good]), 5)
        change = np.maximum(np.r_[0, np.abs(np.diff(rate))], np.r_[np.abs(np.diff(rate)), 0])
        lively = turn + np.maximum(0, change - 0.06) ** 2 / np.maximum(np.diff(t[good]), 5)
        filt = rts(both, put(both, t[good], h), np.full(len(both), np.nan), np.full(len(both), 0.8), np.full(len(both), 1.0), lively[np.clip(np.searchsorted(t[good], both) - 1, 0, len(lively) - 1)])
        out["h"] = filt[np.searchsorted(both, grid), 0]
    return out


def stray(v, path):
    """How far the path runs from the positions that were sent, metres: the ninety-eighth percentile."""
    inside = (v["t"] >= path["t"][0]) & (v["t"] <= path["t"][-1])
    if not inside.any():
        return 0.0
    t = v["t"][inside]
    return float(np.percentile(np.hypot(np.interp(t, path["t"], path["e"]) - v["e"][inside], np.interp(t, path["t"], path["n"]) - v["n"][inside]), 98))


def put(every, times, values):
    out = np.full(len(every), np.nan)
    out[np.searchsorted(every, times)] = values
    return out


def settle(path):
    """A moored boat's position wanders with the satellites. Hold her still while she is. A dredge at work hauls herself
    along slower than that wandering: she is held to the medians of ten minutes instead."""
    speed = np.hypot(path["ve"], path["vn"])
    still = speed < 0.22
    n = len(still)
    i = 0
    while i < n:
        if not still[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and still[j + 1]:
            j += 1
        if (j - i) * STEP >= 300:
            rows = np.arange(i, j + 1)
            blocks = np.array_split(rows, max(1, round(len(rows) * STEP / 600)))
            middle = [b.mean() for b in blocks]
            medians = {key: [np.median(path[key][b]) for b in blocks] for key in ("e", "n", "h") if key in path}
            creeps = math.hypot(np.ptp(medians["e"]), np.ptp(medians["n"])) > 30
            ease = np.minimum(1, np.minimum(np.arange(j - i + 1) if i else np.full(j - i + 1, 99), np.arange(j - i, -1, -1) if j < n - 1 else np.full(j - i + 1, 99)) / 12)
            ease = ease * ease * (3 - 2 * ease)
            for key, m in medians.items():
                held = np.interp(rows, middle, m) if creeps else np.median(path[key][rows])
                path[key][rows] += (held - path[key][rows]) * ease
            path["still"][rows] = (ease >= 1) & (not creeps)
        i = j + 1
    path["ve"], path["vn"] = np.gradient(path["e"], STEP), np.gradient(path["n"], STEP)
    path["ve"][path["still"]] = path["vn"][path["still"]] = 0


def calm(path, reach):
    """The head of a long tow comes around slowly: where it would move sideways faster than 2.5 m/s its heading is eased, there
    and not elsewhere. Returns over how many steps that had to be done."""
    wide = 0
    for sigma in (1, 1.5, 3, 6, 10, 16, 24):
        fast = np.abs(np.diff(np.radians(path["h"]))) / STEP * reach > 2.5
        if not fast.any():
            break
        wide, at = sigma, np.flatnonzero(fast)
        k = np.arange(len(path["h"]))
        i = np.searchsorted(at, k)
        away = np.minimum(np.abs(k - at[np.clip(i - 1, 0, None)]), np.abs(at[np.clip(i, None, len(at) - 1)] - k))
        share = np.clip(2 - away / (3 * sigma), 0, 1)
        path["h"] = path["h"] + (gaussian_filter1d(path["h"], sigma, mode="nearest") - path["h"]) * share * share * (3 - 2 * share)
    return wide


def headings(path, flow, long):
    """Where no heading was sent: the bow points where the boat drives through the water, not where the river carries her."""
    we, wn = path["ve"] - flow[:, 0], path["vn"] - flow[:, 1]
    through = np.hypot(we, wn)
    if "h" in path:
        return
    h = np.degrees(np.arctan2(we, wn))
    known = (through > 0.7) & ~path["still"]
    if known.sum() < 4:
        # Moored: along the bank, bow into the current.
        k = np.hypot(flow[:, 0], flow[:, 1]) > 0.1
        lie = np.degrees(np.arctan2(-flow[k, 0].mean(), -flow[k, 1].mean())) if k.any() else 20.0
        path["h"] = np.full(len(h), lie)
        return
    i = np.flatnonzero(known)
    un = np.degrees(np.unwrap(np.radians(h[i])))
    # A small boat turns within seconds, a towboat takes minutes.
    path["h"] = gaussian_filter1d(np.interp(np.arange(len(h)), i, un), 0.8 if long < 15 else 3, mode="nearest")


def lean(path, flow, slip):
    """A hull goes ahead or astern through the water and slips sideways a little, by `slip` metres a second at most. Where the
    heading says otherwise it lags behind the turn or was sent wrong, and gives in to the way she makes."""
    we, wn = path["ve"] - flow[:, 0], path["vn"] - flow[:, 1]
    through = np.hypot(we, wn)
    aim = np.degrees(np.arctan2(we, wn))
    off = (path["h"] - aim + 180) % 360 - 180
    most = np.degrees(np.arcsin(np.minimum(1, slip / np.maximum(through, slip))))
    # Nobody backs at more than two metres a second for long.
    astern = (np.abs(off) > 90) & (gaussian_filter1d(through, 4, mode="nearest") < 2.2)
    from_line = np.where(astern, (off + 360) % 360 - 180, off)
    fix = np.clip(from_line, -most, most) - from_line
    path["h"] = path["h"] + gaussian_filter1d(np.where(through > slip, fix, 0), 1.2, mode="nearest")


# ---------------------------------------------------------------- one evening

def window(path, start, end):
    """The part of a vessel's record that belongs to this noon to noon: a passage under way at noon is played whole, by the day it belongs to."""
    t, moving = path["t"], np.hypot(path["ve"], path["vn"]) > 0.6
    inside = (t >= start) & (t <= end)
    if not inside.any():
        return None
    i, j = np.flatnonzero(inside)[[0, -1]]
    here_at_start = t[0] <= start + 600

    def run(k):
        a = b = k
        while a > 0 and moving[max(0, a - 8) : a].any():
            a -= 1
        while b < len(t) - 1 and moving[b + 1 : b + 9].any():
            b += 1
        return a, b

    if here_at_start and moving[i]:
        a, b = run(i)
        i = a if (t[a] + t[b]) / 2 >= start else b
    if t[-1] >= end - 600 and moving[j] and not (here_at_start and not moving[np.flatnonzero(inside)[0]]):
        a, b = run(j)
        j = b if (t[a] + t[b]) / 2 < end else a
    if j - i < 8:
        return None
    return {k: v[i : j + 1] for k, v in path.items()}


def clear_piers(path, tow, pier_list):
    """Moves a tow sideways, over a kilometre of travel, where its outline would touch a pier. Returns the largest move."""
    ahead, astern, half = tow
    worst = 0.0
    for _ in range(4):
        h = np.radians(path["h"])
        fe, fn = np.sin(h), np.cos(h)
        moved = False
        for pe, pn, r in pier_list:
            de, dn = pe - path["e"], pn - path["n"]
            along, across = de * fe + dn * fn, de * fn - dn * fe
            hit = (along < ahead + r + 4) & (along > -astern - r - 4) & (np.abs(across) < half + r + 5)
            if not hit.any():
                continue
            k = np.flatnonzero(hit)
            side = 1 if np.median(across[k]) > 0 else -1
            need = (half + r + 5 - (side * across[k])).max()
            if need > 90:
                continue
            travel = np.r_[0, np.cumsum(np.hypot(np.diff(path["e"]), np.diff(path["n"])))]
            middle = travel[k[len(k) // 2]]
            reach = 700 + (travel[k[-1]] - travel[k[0]]) / 2
            bump = np.clip(1.25 - np.abs(travel - middle) / reach, 0, 1)
            bump = bump * bump * (3 - 2 * bump) * need * -side
            path["e"] = path["e"] + fn * bump
            path["n"] = path["n"] - fe * bump
            worst, moved = max(worst, need), True
        if not moved:
            break
    if worst:
        path["ve"], path["vn"] = np.gradient(path["e"], STEP), np.gradient(path["n"], STEP)
    return worst


def knots(path, near=0.9, turn=0.35, reach=0.0):
    """The fewest times from which cubic pieces give the dense path back within a metre and a third of a degree. Beside another
    hull half a metre has to do, at the head of the tow as well."""
    t, n = path["t"], len(path["t"])
    close = path.get("close", np.zeros(n, bool))
    near = np.where(close, min(near, 0.5), near)
    turn = np.where(close, min(turn, max(0.12, math.degrees(0.6 / max(reach, 1)))), turn)
    fixed = sorted({0, n - 1, *(int(np.searchsorted(t, at)) for at in path.get("meets", ()))})
    keep = set(fixed)
    stack = list(zip(fixed[:-1], fixed[1:], strict=True))
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        k = np.arange(a + 1, b)
        h = t[b] - t[a]
        u = (t[k] - t[a]) / h
        h00, h10, h01, h11 = (1 + 2 * u) * (1 - u) ** 2, u * (1 - u) ** 2, u * u * (3 - 2 * u), u * u * (u - 1)
        gap = 0.0
        for p, v in (("e", "ve"), ("n", "vn")):
            q = h00 * path[p][a] + h10 * h * path[v][a] + h01 * path[p][b] + h11 * h * path[v][b]
            gap = np.maximum(gap, np.abs(q - path[p][k]))
        lag = np.abs(path["h"][a] + (path["h"][b] - path["h"][a]) * u - path["h"][k])
        score = np.maximum(gap / near[k], lag / turn[k])
        if score.max() > 1 or h > 3600 and not path["still"][a:b].all():
            m = a + 1 + int(np.argmax(score)) if score.max() > 1 else (a + b) // 2
            keep.add(m)
            stack += [(a, m), (m, b)]
    return np.array(sorted(keep))


def crossing(path, line, s):
    """When the vessel passes a place along the river, and in which direction."""
    along, off = line.to(path["e"], path["n"])
    if np.abs(off).min() > 700:
        return None
    k = np.flatnonzero((along[:-1] - s) * (along[1:] - s) <= 0)
    k = [i for i in k if abs(off[i]) < 700 and along[i] != along[i + 1]]
    if not k:
        return None
    i = k[len(k) // 2]
    a = (s - along[i]) / (along[i + 1] - along[i])
    return float(path["t"][i] + a * STEP), 1 if along[i + 1] > along[i] else -1, float(off[i])


def stage_on(day):
    for row in open(RAW / "river" / "stage_daily.csv"):
        if row.startswith(day):
            return float(row.split(",")[1])
    raise SystemExit(f"no stage for {day}")


def build(day, line, gates, pier_list, landings):
    about = DAYS[day]
    date = dt.date.fromisoformat(day)
    start = dt.datetime(date.year, date.month, date.day, 12, tzinfo=CITY)
    begin, end = start.timestamp(), (start + dt.timedelta(days=1)).timestamp()
    files = [d for d in (day, str(date + dt.timedelta(days=1))) if (AIS / f"{d}.parquet").exists()]
    stage = stage_on(day)
    flow, water = Current(stage), Water(about["lowest"])
    vessels, rows, opening = [], [], None
    known = []
    for v in read(files):
        inside = (v["t"] >= begin - 4 * 3600) & (v["t"] <= end + 4 * 3600)
        if inside.sum() < 6:
            continue
        for key in ("t", "e", "n", "sog", "cog", "hdg"):
            v[key] = v[key][inside]
        v["roam"], v["boat"] = np.hypot(np.ptp(v["e"]), np.ptp(v["n"])), len(known)
        known += [part for whole in pieces(compass(v), water) for part in shifts(whole)]
    done = []
    for v in known:
        path = smooth(v, line, water)
        if len(path["t"]) < 10:
            continue
        off = stray(v, path)
        if off > 60:
            print(f"  {day}: the path of {v['name'] or 'a boat'} leaves its positions by {off:.0f} m")
        path["still"] = np.zeros(len(path["t"]), bool)
        settle(path)
        path = window(path, begin, end)
        if path is None:
            continue
        path["flow"] = current = flow.at(path["e"], path["n"])
        headings(path, current, v["length"])
        m, s = crossing(path, line, gates["m"]), crossing(path, line, gates["south"])
        through = np.hypot(path["ve"] - current[:, 0], path["vn"] - current[:, 1])
        going = ~path["still"] & (np.hypot(path["ve"], path["vn"]) > 0.8)
        pace = float(np.median(through[going])) if going.any() else 0.0
        way = m[1] if m else s[1] if s else 0
        craft = compose(v, way, pace, stage, v["roam"], about.get("closed", False))
        if craft is None:
            continue
        outline = craft.pop("reach")
        while "tow" in craft and (craft["tow"]["basis"] == "rule" or not way):
            # Barges that nobody sent, or that were sent for another trip, are no reason to leave the recorded path or to turn
            # slower than recorded: fewer of them, until they fit.
            trial = {key: path[key].copy() for key in ("e", "n", "h")}
            if calm(trial, outline[0]) <= 3 and ease_off(trial, outline, water) <= (60 if way or about.get("closed") else 30):
                break
            smaller(craft)
            outline = outline_of(craft)
        long = MODELS[craft["model"]]["length"] * craft["scale"]
        if craft["kind"] != "dredge":  # she hauls herself sideways over the bar with cables
            lean(path, current, 1.7 if "tow" in craft else 0.9)
        # Nobody spins faster than her length and engines allow, with a few barges much slower than without.
        calm(path, max(outline[0], 130.0 if "tow" in craft else long * 2.8))
        home = berth(landings, day, v["name"], stage) if craft["kind"] == "excursion" else None
        recorded = path["e"].copy(), path["n"].copy()
        # The dredge works where the survey still shows the bar that she is taking away.
        aside = 0.0 if craft["kind"] == "dredge" else ease_off(path, outline, water)
        if home:
            # The harbor has silted up and been dug out since it was surveyed; around her landing the boat's own positions count.
            far = np.clip(np.hypot(recorded[0] - home[0], recorded[1] - home[1]) / 200 - 1, 0, 1)
            path["e"], path["n"] = recorded[0] + (path["e"] - recorded[0]) * far, recorded[1] + (path["n"] - recorded[1]) * far
            shape = MODELS[craft["model"]]
            aside = (np.hypot(path["e"] - recorded[0], path["n"] - recorded[1]) * far).max()
            aside = max(aside, moor(path, (shape["length"] / 2 - shape["antenna"]) * craft["scale"], home, stage))
        if aside:
            path["ve"], path["vn"] = np.gradient(path["e"], STEP), np.gradient(path["n"], STEP)
            if not home and "tow" not in craft and craft["kind"] != "dredge":
                lean(path, current, 0.9)  # her bow follows the way around the bank
        craft["moved"] = round(max(aside, clear_piers(path, outline, pier_list)), 1)
        if aside > 45:
            print(f"  {day}: {v['name'] or 'a boat'} is moved {aside:.0f} m off dry ground")
        craft["gates"] = [round(m[0] - begin) if m else None, round(s[0] - begin) if s else None]
        craft["way"] = way
        at = meet(done[-1][2], path) if done and done[-1][0]["boat"] == v["boat"] else None
        if at:
            done[-1][1].setdefault("joins", [None, None])[1] = round(at - begin)
            craft["joins"] = [round(at - begin), None]
        done.append((v, craft, path, round(pace * 3.6, 1)))
    chains = {}
    for row in done:
        chains.setdefault(len(chains) if row[1].get("joins", [None])[0] is None else len(chains) - 1, []).append(row)
    around = [chain for chain in chains.values() if come_round(chain, begin, end)]
    part_company(day, done, pier_list, water)
    for chain in around:
        craft, path = chain[-1][1:3]
        before = {key: value.copy() for key, value in path.items() if isinstance(value, np.ndarray)}, craft["moved"]
        if lay_back(chain, 25) and crowded(craft, done, end - 3600):
            path.update(before[0])  # no room on the way: she fades at noon instead
            craft["moved"] = before[1]
    for v, craft, path, pace in done:
        # Harbour tugs shuffle about all day; a boat's width of tolerance is enough for them.
        ahead = outline_of(craft)[0]
        k = knots(path, reach=ahead) if craft["kind"] == "towboat" and craft["way"] else knots(path, 2.5, 2.0, ahead)
        table = np.c_[path["t"][k] - begin, path["e"][k] * 4, path["n"][k] * 4, path["ve"][k] * 100, path["vn"][k] * 100, path["h"][k] * 10, path["flow"][k] * 100]
        table = np.round(table).astype(int)
        table[1:] -= table[:-1].copy()
        craft["knots"] = table.T.tolist()
        if v["name"] == about.get("opening") and craft["gates"][0] is not None:
            # The moment she stands where the first picture wants her: antenna 260 m short of the bridge.
            north = path["n"]
            j = int(np.flatnonzero((north[:-1] < 632) & (north[1:] >= 632))[0])
            opening = {"vessel": len(vessels), "at": round(float(np.interp(632, north[j : j + 2], path["t"][j : j + 2])) - begin)}
        vessels.append(craft)
        rows.append((craft.get("name") or "-", craft["model"], craft.get("tow", {}).get("rows", 0), craft.get("tow", {}).get("abreast", 0), len(k), craft["moved"], pace, craft["way"]))
    if opening is None:
        opening = nearest(vessels, line, begin)
    body = {"day": day, "from": int(begin), "span": int(end - begin), "stage": stage, "closed": about.get("closed", False), "opening": opening, "vessels": vessels}
    data = gz(json.dumps(body, separators=(",", ":")).encode())
    (OUT / "river" / f"{day}.bin").write_bytes(data)
    up, down = sum(1 for r in rows if r[-1] > 0), sum(1 for r in rows if r[-1] < 0)
    print(f"{day}: stage {stage}, {len(vessels)} vessels, {up} up, {down} down, {sum(r[4] for r in rows)} knots, {len(data) / 1024:.0f} KB, opening {opening}")
    return {"day": day, "file": f"{day}.bin", "from": int(begin), "span": int(end - begin), "stage": stage, "closed": body["closed"], "opening": opening, "note": about["note"], "up": up, "down": down}, rows


def as_bodies(done):
    """The boats of a day for the solver, each with the crafts that her record is made of."""
    parts, owners = [], []
    for _, craft, path, _ in done:
        alone = {key: craft[key] for key in ("model", "scale")}
        ahead, _, half = outline_of(craft)
        piece = (path, outline_of(alone), (ahead, half) if "tow" in craft else (0.0, 0.0))
        if craft.get("joins", [None])[0] is not None:
            parts[-1].append(piece)
            owners[-1].append(craft)
        else:
            parts.append([piece])
            owners.append([craft])
    return [Body(p, name=crafts[0].get("name") or crafts[0]["model"]) for p, crafts in zip(parts, owners, strict=True)], owners


def part_company(day, done, pier_list, water):
    """Moves boats over that would stand in each other, in a moored raft or on a pier."""
    bodies, owners = as_bodies(done)
    for body, crafts in zip(bodies, owners, strict=True):
        met = among(body, bodies) if any(c.get("tow", {}).get("basis") == "rule" for c in crafts) else []
        for k, craft in enumerate(crafts):
            here = met[met[:, 0] == k] if len(met) and craft.get("tow", {}).get("basis") == "rule" else []
            if len(here) and (less := pare(craft, here[:, 1], here[:, 2])):
                left = "{rows} by {abreast}".format(**craft["tow"]) if "tow" in craft else "none are left"
                print(f"  {day}: {body.name} pushes {less} barges less than drawn, others sailed there: {left}")
    bodies, owners = as_bodies(done)
    for body, deep, when in sorted(keep_apart(bodies, pier_list, water), key=lambda row: -row[1]):
        print(f"  {day}: {body.name} still stands {deep:.1f} m inside something at {dt.datetime.fromtimestamp(when, CITY):%H:%M}")
    for body, crafts in zip(bodies, owners, strict=True):
        moved = body.finish()
        for craft, (path, _, _) in zip(crafts, body.parts, strict=True):
            craft["moved"] = round(max(craft["moved"], moved), 1)
            if moved > 3 and "tow" not in craft and craft["kind"] != "dredge":
                lean(path, path["flow"], 0.9)  # her bow follows the way around


def crowded(craft, done, since):
    """Whether the boat of this craft stands in another one after `since`."""
    bodies, owners = as_bodies(done)
    mine = next(i for i, crafts in enumerate(owners) if any(c is craft for c in crafts))
    return overlap(bodies[mine], [b for i, b in enumerate(bodies) if i != mine], since) > 1.0


def come_round(chain, begin, end):
    """The page repeats a recorded day, so a boat that is there at both noons has to be in one place then. What her record has
    beyond a day is cut where its two ends come closest, and if she rests near there she is laid where the day began."""
    first, last = chain[0][2], chain[-1][2]
    if first["t"][0] > begin or last["t"][-1] < end:
        return False
    span = end - begin
    more = round((last["t"][-1] - span - first["t"][0]) / STEP)
    a, b = np.arange(more + 1), len(last["t"]) - 1 - more + np.arange(more + 1)
    ok = (a < len(first["t"]) - 8) & (b > 8)
    a, b = a[ok], b[ok]
    turned = np.abs((first["h"][a] - last["h"][b] + 180) % 360 - 180)
    i = int(np.argmin(np.hypot(first["e"][a] - last["e"][b], first["n"][a] - last["n"][b]) + turned / 3))
    for path, keep in ((last, slice(None, b[i] + 1)), (first, slice(a[i], None))):
        size = len(path["t"])
        for key, value in list(path.items()):
            if isinstance(value, np.ndarray) and len(value) == size:
                path[key] = value[keep]
    return lay_back(chain, 120)


def lay_back(chain, most):
    """Slides a boat over the last hour of rest before noon to where the repeated day finds her. Returns whether that was possible."""
    first, last = chain[0][2], chain[-1][2]
    de, dn = first["e"][0] - last["e"][-1], first["n"][0] - last["n"][-1]
    turn = (first["h"][0] - last["h"][-1] + 180) % 360 - 180
    if math.hypot(de, dn) > most or abs(turn) > 60:
        return False
    slow = np.hypot(last["ve"], last["vn"]) < 0.25
    rest = len(slow) - 1 - np.flatnonzero(np.r_[False, ~slow])[-1] if (~slow).any() else len(slow)
    n = int(min(rest, 3600 / STEP, len(slow) - 1))
    if n * STEP < 12 * math.hypot(de, dn):
        return False
    if n < 2:
        return math.hypot(de, dn) < 0.5 and abs(turn) < 1
    u = np.linspace(0, 1, n)
    ease = u * u * (3 - 2 * u)
    last["e"][-n:] += de * ease
    last["n"][-n:] += dn * ease
    last["h"][-n:] += turn * ease
    if math.hypot(de, dn) > 0.3 or abs(turn) > 0.3:
        last["ve"], last["vn"] = np.gradient(last["e"], STEP), np.gradient(last["n"], STEP)
        last["still"][-n:] = False
        last["ve"][last["still"]] = last["vn"][last["still"]] = 0
        last["ve"][-1] = last["vn"][-1] = 0
    chain[-1][1]["moved"] = round(max(chain[-1][1]["moved"], math.hypot(de, dn)), 1)
    return True


def meet(a, b):
    """Two parts of one boat's record overlap while she rests. Each part was smoothed and cleared of the banks by itself, so they
    may lie some metres apart: here both slide from the one place to the other, and the scene can pass from part to part unseen.
    Returns the time for that."""
    n = round((a["t"][-1] - b["t"][0]) / STEP) + 1
    if n < 4 or n > min(len(a["t"]), len(b["t"])):
        return None
    u = np.linspace(0, 1, n)
    w = u * u * (3 - 2 * u)
    turn = (b["h"][:n] - a["h"][-n:] + 180) % 360 - 180
    for key, off in (("e", b["e"][:n] - a["e"][-n:]), ("n", b["n"][:n] - a["n"][-n:]), ("h", turn)):
        a[key][-n:] += off * w
        b[key][:n] -= off * (1 - w)
    for key, speed in (("e", "ve"), ("n", "vn")):
        slide = np.gradient(a[key][-n:], STEP)
        a[speed][-n:], b[speed][:n] = slide, slide
    a["still"][-n:] = b["still"][:n] = False
    at = b["t"][n // 2]
    a.setdefault("meets", []).append(at)
    b["meets"] = [at]
    return at


def nearest(vessels, line, begin):
    """A day without a named opening boat opens with the upbound tow that passed the bridge closest to sunset."""
    best = None
    for i, v in enumerate(vessels):
        if v["way"] > 0 and v["gates"][0] is not None and v["model"].startswith("line"):
            miss = abs(v["gates"][0] - 6 * 3600)
            if best is None or miss < best[0]:
                best = (miss, i, v["gates"][0])
    return None if best is None else {"vessel": best[1], "at": int(best[2] - 150)}


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "fetch":
        for day in sys.argv[2:]:
            if not (AIS / f"{day}.parquet").exists():
                fetch(day)
        return
    line = Line()
    shared = places(line)
    out = OUT / "river"
    out.mkdir(parents=True, exist_ok=True)
    chosen = [] if sys.argv[1:] == ["places"] else sys.argv[2:] or list(DAYS)
    known = {}
    index = out / "index.json"
    if index.exists():
        known = {d["day"]: d for d in json.loads(index.read_text())["days"]}
    for day in chosen:
        if not (AIS / f"{day}.parquet").exists():
            print("no file for", day)
            continue
        known[day], rows = build(day, line, shared["gates"], piers(), shared["landings"])
        if "-v" in sys.argv or len(chosen) == 1:
            for r in rows:
                print("  ", *r)
    body = {"source": "MarineCadastre.gov AIS (NOAA OCM, BOEM, U.S. Coast Guard), CC0 1.0", "models": MODELS, "days": [known[d] for d in DAYS if d in known], **shared}
    index.write_text(json.dumps(body, separators=(",", ":")))
    print("index", round(index.stat().st_size / 1024), "KB, gzip", round(len(zlib.compress(index.read_bytes(), 9)) / 1024), "KB")


if __name__ == "__main__":
    main()
