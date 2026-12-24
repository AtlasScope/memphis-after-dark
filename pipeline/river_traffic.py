"""The river's traffic: recorded AIS days, cleaned and smoothed into motion the page can play forwards and backwards.

    python pipeline/river_traffic.py fetch 2024-12-24 2024-12-25     # keep the Memphis box of a national day
    python pipeline/river_traffic.py build [2024-12-24 ...]          # public/data/river/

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
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pyarrow.parquet as pq
from numba import njit

from common import OUT, RAW, gz, to_local
from river_places import piers, places
from river_tows import MODELS, compose, name_case

AIS = RAW / "river" / "ais"
CITY = ZoneInfo("America/Chicago")
KNOT = 0.514444
STEP = 15  # seconds between the points of the dense path

# The recorded evenings the page can play: noon to noon at Memphis. `opening` is the towboat that is on her way up to
# the M bridge as the evening begins; the day is set to the clock by her (see src/sim/river.ts).
DAYS = {
    "2024-12-24": {"opening": "SALLY ARCHER", "note": "Christmas Eve"},
    "2026-09-26": {"opening": "LCPL PHILLIP C GEORGE", "note": "a Saturday with the excursion boats out"},
    "2023-10-17": {"note": "the lowest water ever recorded at Memphis"},
    "2019-03-04": {"note": "high water"},
    "2021-05-12": {"closed": True, "note": "the river closed under the cracked I-40 bridge"},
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
        vessels.append({"name": max(set(said), key=said.count).strip() if said else "", "length": best(length), "width": best(width), "draft": best(draft), "kind": int(best(kind)),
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
            paa, pab, pbb = paa + 2 * h * pab + h * h * pbb + q * h**3 / 3, pab + h * pbb + q * h * h / 2, pbb + q * h
        x[i, 0], x[i, 1], px[i, 0, 0], px[i, 0, 1], px[i, 1, 0], px[i, 1, 1] = a, b, paa, pab, pab, pbb
        if not np.isnan(p[i]):
            s = paa + sp[i] ** 2
            r = p[i] - a
            if r * r < 36 * s or i < 3:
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


def smooth(v, line):
    """A dense path every STEP seconds: time, east, north, speeds, and the heading in unwrapped degrees where it was sent."""
    t, e, n = v["t"].astype(float), v["e"], v["n"]
    # Single positions that jump away and back belong to somebody else or to a bad fix.
    ok = np.ones(len(t), bool)
    for _ in range(2):
        k = np.flatnonzero(ok)
        go = np.hypot(np.diff(e[k]), np.diff(n[k])) / np.maximum(np.diff(t[k]), 1)
        bad = (np.r_[go, 0] > 18) & (np.r_[0, go] > 18)
        ok[k[bad]] = False
    t, e, n = t[ok], e[ok], n[ok]
    sog, cog, hdg = v["sog"][ok], v["cog"][ok], v["hdg"][ok]
    ve, vn = sog * np.sin(cog), sog * np.cos(cog)
    slow = sog < 0.35
    ve, vn = np.where(slow, 0.0, ve), np.where(slow, 0.0, vn)
    heavy = v["length"] > 75 or v["tow"]
    push = 2.0e-4 if heavy else 1.2e-3 if v["length"] >= 30 else 1.2e-2
    sp = np.full(len(t), 6.0)
    # A long silence while under way is filled along the river, not across the bank.
    add = []
    for i in np.flatnonzero(np.diff(t) > 240):
        far = math.hypot(e[i + 1] - e[i], n[i + 1] - n[i])
        if far < 250:
            continue
        (s0, s1), (d0, d1) = line.to(e[i : i + 2], n[i : i + 2])
        if max(abs(d0), abs(d1)) > 900:
            continue
        m = np.arange(1, int((t[i + 1] - t[i]) // 60)) / ((t[i + 1] - t[i]) / 60)
        pe, pn = line.at(s0 + (s1 - s0) * m, d0 + (d1 - d0) * m)
        add.append(np.c_[t[i] + (t[i + 1] - t[i]) * m, pe, pn])
    extra = np.concatenate(add) if add else np.zeros((0, 3))
    grid = np.arange(math.ceil(t[0] / STEP) * STEP, t[-1] + 1, STEP, dtype=float)
    every = np.unique(np.r_[t, extra[:, 0], grid])
    at = lambda times, values, fill: np.where(np.isin(every, times), fill, np.nan) if values is None else put(every, times, values)  # noqa: E731
    pe, pn = at(t, e, None), at(t, n, None)
    se = np.full(len(every), 6.0)
    if len(extra):
        k = np.searchsorted(every, extra[:, 0])
        free = np.isnan(pe[k])
        pe[k[free]], pn[k[free]], se[k[free]] = extra[free, 1], extra[free, 2], 30.0
    sv = np.full(len(every), 0.2)
    path_e = rts(every, pe, at(t, ve, None), se, sv, push)
    path_n = rts(every, pn, at(t, vn, None), se, sv, push)
    k = np.searchsorted(every, grid)
    out = {"t": grid, "e": path_e[k, 0], "n": path_n[k, 0], "ve": path_e[k, 1], "vn": path_n[k, 1]}
    del sp
    good = np.isfinite(hdg)
    if good.sum() > 5 and good.mean() > 0.3:
        h = np.degrees(np.unwrap(np.radians(hdg[good])))
        both = np.unique(np.r_[t[good], grid])
        turn = 2e-3 if heavy else 2e-2 if v["length"] >= 30 else 2.0
        filt = rts(both, put(both, t[good], h), np.full(len(both), np.nan), np.full(len(both), 0.8), np.full(len(both), 1.0), turn * 1e-2)
        out["h"] = filt[np.searchsorted(both, grid), 0]
    return out


def put(every, times, values):
    out = np.full(len(every), np.nan)
    out[np.searchsorted(every, times)] = values
    return out


def settle(path):
    """A moored boat's position wanders with the satellites. Hold her still while she is."""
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
            ce, cn = np.median(path["e"][i : j + 1]), np.median(path["n"][i : j + 1])
            ease = np.minimum(1, np.minimum(np.arange(j - i + 1) if i else np.full(j - i + 1, 99), np.arange(j - i, -1, -1) if j < n - 1 else np.full(j - i + 1, 99)) / 12)
            ease = ease * ease * (3 - 2 * ease)
            for key, c in (("e", ce), ("n", cn)):
                path[key][i : j + 1] += (c - path[key][i : j + 1]) * ease
            if "h" in path:
                h = np.median(path["h"][i : j + 1])
                path["h"][i : j + 1] += (h - path["h"][i : j + 1]) * ease
            path["still"][i : j + 1] = ease >= 1
        i = j + 1
    path["ve"], path["vn"] = np.gradient(path["e"], STEP), np.gradient(path["n"], STEP)
    path["ve"][path["still"]] = path["vn"][path["still"]] = 0


def headings(path, flow):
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
    path["h"] = np.interp(np.arange(len(h)), i, un)
    kernel = np.hanning(17)
    pad = np.pad(path["h"], 8, mode="edge")
    path["h"] = np.convolve(pad, kernel / kernel.sum(), "valid")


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


def knots(path, near=0.9, turn=0.35):
    """The fewest times from which cubic pieces give the dense path back within a metre and a third of a degree."""
    t, n = path["t"], len(path["t"])
    keep = {0, n - 1}
    stack = [(0, n - 1)]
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
        score = np.maximum(gap / near, lag / turn)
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


def build(day, line, gates, pier_list):
    about = DAYS[day]
    date = dt.date.fromisoformat(day)
    start = dt.datetime(date.year, date.month, date.day, 12, tzinfo=CITY)
    begin, end = start.timestamp(), (start + dt.timedelta(days=1)).timestamp()
    files = [d for d in (day, str(date + dt.timedelta(days=1))) if (AIS / f"{d}.parquet").exists()]
    stage = stage_on(day)
    flow = Current(stage)
    vessels, rows, opening = [], [], None
    for v in read(files):
        inside = (v["t"] >= begin - 4 * 3600) & (v["t"] <= end + 4 * 3600)
        if inside.sum() < 6:
            continue
        for key in ("t", "e", "n", "sog", "cog", "hdg"):
            v[key] = v[key][inside]
        roam = np.hypot(np.ptp(v["e"]), np.ptp(v["n"]))
        v["tow"] = None
        path = smooth(v, line)
        if len(path["t"]) < 10:
            continue
        path["still"] = np.zeros(len(path["t"]), bool)
        settle(path)
        path = window(path, begin, end)
        if path is None:
            continue
        current = flow.at(path["e"], path["n"])
        headings(path, current)
        m, s = crossing(path, line, gates["m"]), crossing(path, line, gates["south"])
        through = np.hypot(path["ve"] - current[:, 0], path["vn"] - current[:, 1])
        going = ~path["still"] & (np.hypot(path["ve"], path["vn"]) > 0.8)
        pace = float(np.median(through[going])) if going.any() else 0.0
        way = m[1] if m else s[1] if s else 0
        craft = compose(v, way, pace, stage, roam, about.get("closed", False))
        if craft is None:
            continue
        ahead, astern, half = craft.pop("reach")
        craft["moved"] = round(clear_piers(path, (ahead, astern, half), pier_list), 1)
        k = knots(path)
        table = np.c_[path["t"][k] - begin, path["e"][k] * 4, path["n"][k] * 4, path["ve"][k] * 100, path["vn"][k] * 100, path["h"][k] * 10, current[k] * 100]
        table = np.round(table).astype(int)
        table[1:] -= table[:-1].copy()
        craft["knots"] = table.T.tolist()
        craft["gates"] = [round(m[0] - begin) if m else None, round(s[0] - begin) if s else None]
        craft["way"] = way
        if v["name"] == about.get("opening") and m:
            # The moment she stands where the first picture wants her: antenna 260 m short of the bridge.
            north = path["n"]
            j = int(np.flatnonzero((north[:-1] < 632) & (north[1:] >= 632))[0])
            opening = {"vessel": len(vessels), "at": round(float(np.interp(632, north[j : j + 2], path["t"][j : j + 2])) - begin)}
        vessels.append(craft)
        rows.append((craft.get("name") or "-", craft["model"], craft.get("tow", {}).get("rows", 0), craft.get("tow", {}).get("abreast", 0), len(k), craft["moved"], round(pace * 3.6, 1), way))
    if opening is None:
        opening = nearest(vessels, line, begin)
    body = {"day": day, "from": int(begin), "span": int(end - begin), "stage": stage, "closed": about.get("closed", False), "opening": opening, "vessels": vessels}
    data = gz(json.dumps(body, separators=(",", ":")).encode())
    (OUT / "river" / f"{day}.bin").write_bytes(data)
    up, down = sum(1 for r in rows if r[-1] > 0), sum(1 for r in rows if r[-1] < 0)
    print(f"{day}: stage {stage}, {len(vessels)} vessels, {up} up, {down} down, {sum(r[4] for r in rows)} knots, {len(data) / 1024:.0f} KB, opening {opening}")
    return {"day": day, "file": f"{day}.bin", "from": int(begin), "span": int(end - begin), "stage": stage, "closed": body["closed"], "opening": opening, "note": about["note"], "up": up, "down": down}, rows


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
    chosen = sys.argv[2:] or list(DAYS)
    known = {}
    index = out / "index.json"
    if index.exists():
        known = {d["day"]: d for d in json.loads(index.read_text())["days"]}
    for day in chosen:
        if not (AIS / f"{day}.parquet").exists():
            print("no file for", day)
            continue
        known[day], rows = build(day, line, shared["gates"], piers())
        if "-v" in sys.argv or len(chosen) == 1:
            for r in rows:
                print("  ", *r)
    body = {"source": "MarineCadastre.gov AIS (NOAA OCM, BOEM, U.S. Coast Guard), CC0 1.0", "models": MODELS, "days": [known[d] for d in DAYS if d in known], **shared}
    index.write_text(json.dumps(body, separators=(",", ":")))
    print("index", round(index.stat().st_size / 1024), "KB, gzip", round(len(zlib.compress(index.read_bytes(), 9)) / 1024), "KB")


if __name__ == "__main__":
    main()
