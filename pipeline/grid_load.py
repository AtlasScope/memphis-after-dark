"""How much electricity Memphis draws: the numbers behind src/city/power.ts.

    python pipeline/grid_load.py days     data/grid/days.bin, highs and lows of every day since 1948
    python pipeline/grid_load.py fit      prints the hourly shape in src/city/powerTables.ts and how well it holds
    python pipeline/grid_load.py scarce   prints the days on which the TVA area was short of power

Raw files, all public domain, are kept in MAD_RAW/power and fetched when missing:
  ghcn_<station>.csv    daily highs and lows, NOAA Global Historical Climatology Network
  eia930_ops.parquet    hourly demand of every grid area in the country, EIA form 930, in the copy of Catalyst Cooperative
                        (PUDL, CC BY 4.0), because the original is one large file per half year
MLGW does not publish its hourly demand. What it does publish are the energy and the highest hour of every year. So the
shape of a day comes from the TVA area around Memphis, whose demand is measured hour by hour, and the level from MLGW.
"""
import argparse
import datetime as dt
import urllib.request
from zoneinfo import ZoneInfo

import duckdb
import numpy as np

from common import OUT, RAW, gz

HOME = RAW / "power"
NOAA = "https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_station/USW000{}.csv"
PUDL = "https://s3.us-west-2.amazonaws.com/pudl.catalyst.coop/stable/core_eia930__hourly_operations.parquet"
MEMPHIS = "13893"
# The five cities TVA itself watches, with their share of its demand (assumed from population).
CITIES = {MEMPHIS: 0.22, "13897": 0.32, "13891": 0.18, "13882": 0.14, "03856": 0.14}
START = np.datetime64("1948-01-01")
END = np.datetime64("2026-12-23")
# MLGW: energy in GWh and highest hour in MW of each year (Integrated Resource Plan 2020, exhibit 32; request for proposals 2021; Facts and Figures 2023, 2024).
ENERGY = {1999: 14323, 2000: 14898, 2001: 14629, 2002: 14927, 2003: 14540, 2004: 14866, 2005: 15446, 2006: 15374, 2007: 15869, 2008: 15164, 2009: 14364, 2010: 15434, 2011: 14863, 2012: 14660, 2013: 14443, 2014: 14297, 2015: 14231, 2016: 14396, 2017: 13795, 2018: 14415, 2019: 13998, 2020: 13246}
PEAK = {1999: 3234, 2000: 3334, 2001: 3174, 2002: 3211, 2003: 3264, 2004: 3269, 2005: 3390, 2006: 3466, 2007: 3533, 2008: 3336, 2009: 3287, 2010: 3444, 2011: 3507, 2012: 3256, 2013: 3195, 2014: 3062, 2015: 3226, 2016: 3155, 2017: 3086, 2018: 3097, 2019: 3161, 2020: 3043, 2023: 3258, 2024: 3090}
WINTER_PEAK = 2000  # "winter/summer normal peak demands are ~2000MW/3000MW", City of Memphis, July 2024


def raw(name, url):
    f = HOME / name
    if not f.exists():
        HOME.mkdir(parents=True, exist_ok=True)
        q = urllib.request.Request(url, headers={"User-Agent": "memphis-3d-research/1.0"})
        with urllib.request.urlopen(q, timeout=600) as r:
            f.write_bytes(r.read())
    return str(f)


def daily(station):
    """Highs and lows in Celsius for every day from START to END, not a number where missing."""
    f = raw(f"ghcn_{station}.csv", NOAA.format(station))
    rows = duckdb.sql(f"select DATE, ELEMENT, DATA_VALUE from read_csv('{f}', all_varchar=true) where ELEMENT in ('TMAX', 'TMIN') and Q_FLAG is null").fetchall()
    out = np.full(((END - START).astype(int) + 1, 2), np.nan)
    for d, element, v in rows:
        i = (np.datetime64(f"{d[:4]}-{d[4:6]}-{d[6:]}") - START).astype(int)
        if 0 <= i < len(out):
            out[i, 0 if element == "TMAX" else 1] = int(v) / 10
    return out


def days():
    t = daily(MEMPHIS)
    # The climate archive is two weeks behind; the last days come from the airport's hourly reports.
    f = RAW / "air/metar_mem_2026-12.csv"
    if f.exists():
        z, seen = ZoneInfo("America/Chicago"), {}
        for stamp, v in duckdb.sql(f"select valid, tmpf from read_csv('{f}', all_varchar=true) where tmpf <> 'M'").fetchall():
            local = dt.datetime.fromisoformat(stamp).replace(tzinfo=dt.timezone.utc).astimezone(z)
            seen.setdefault(local.date(), []).append((float(v) - 32) / 1.8)
        for d, v in seen.items():
            i = (np.datetime64(d) - START).astype(int)
            if 0 <= i < len(t) and np.isnan(t[i]).any() and len(v) >= 20:
                t[i] = max(v), min(v)
    f8 = np.where(np.isnan(t), -128, np.round(t * 1.8 + 32)).astype(np.int8)
    head = np.array([(START - np.datetime64("1970-01-01")).astype(int)], np.int32).tobytes()
    b = gz(head + f8.tobytes())
    (OUT / "grid").mkdir(parents=True, exist_ok=True)
    (OUT / "grid/days.bin").write_bytes(b)
    print("days.bin", len(b), "bytes,", int((f8 == -128).any(1).sum()), "days without a reading, last", START + np.timedelta64(len(t) - 1, "D"))


# ---- the fit ----------------------------------------------------------------------------------------------------

WARM, COLD, NOW = 20, 14, 0.35  # found by trying neighbours: degrees where cooling and heating begin, weight of the present hour


def ease(a, b, x):
    return a + (b - a) * (0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0, 1)))


def hours(t, day, h):
    """Temperature and `felt` temperature at hour h of a day, the same rule as temperatureC and wantedMW in power.ts."""
    hi, lo = t[:, 0], t[:, 1]
    now = np.where(h < 6, ease(hi[day - 1], lo[day], (h + 8.5) / 14.5), np.where(h < 15.5, ease(lo[day], hi[day], (h - 6) / 9.5), ease(hi[day], lo[day + 1], (h - 15.5) / 14.5)))
    m = (hi + lo) / 2
    return NOW * now + (1 - NOW) * (m[day - 1] * (1 - h / 24) + m[day] * h / 24)


def soft(x):
    return 1.5 * np.log1p(np.exp(np.clip(x / 1.5, -40, 40)))


def area_demand():
    """Hourly demand of the TVA area in local time: day since START, hour, weekday, year, MW."""
    f = raw("eia930_ops.parquet", PUDL)
    q = duckdb.sql(f"select datetime_utc, demand_adjusted_mwh from '{f}' where balancing_authority_code_eia = 'TVA' and demand_adjusted_mwh between 9000 and 36500 order by 1").fetchall()
    z, out = ZoneInfo("America/Chicago"), []
    for t, v in q:  # the stamp is the end of the hour
        l = (t.replace(tzinfo=dt.timezone.utc) - dt.timedelta(minutes=30)).astimezone(z)
        out.append(((np.datetime64(l.date()) - START).astype(int), l.hour + 0.5, l.weekday(), l.year, v))
    return np.array(out, float)


def shape():
    """Least squares for every hour of the day: base, Saturday, Sunday, trend, warmth, cold."""
    parts = np.stack([daily(s) for s in CITIES])
    w = np.array(list(CITIES.values()))[:, None, None]
    have = ~np.isnan(parts)
    t = (np.where(have, parts, 0) * w).sum(0) / np.maximum((have * w).sum(0), 1e-9)
    t[~have.any(0)] = np.nan
    r = area_demand()
    r = r[(r[:, 3] >= 2018) & (r[:, 0] < len(t) - 2)]
    day = r[:, 0].astype(int)
    felt = hours(t, day, r[:, 1])
    r, felt = r[~np.isnan(felt)], felt[~np.isnan(felt)]
    keep, c = np.ones(len(r), bool), None
    for _ in range(3):
        left, c = np.zeros(len(r)), []
        for h in range(24):
            i = np.where(np.floor(r[:, 1]) == h)[0]
            x = np.stack([np.ones(len(i)), r[i, 2] == 5, r[i, 2] == 6, r[i, 3] - 2022, soft(felt[i] - WARM), soft(COLD - felt[i])], 1).astype(float)
            c.append(np.linalg.lstsq(x[keep[i]], r[i, 4][keep[i]], rcond=None)[0])
            left[i] = r[i, 4] - x @ c[-1]
        keep = np.abs(left) < 5 * np.std(left[keep])
    print(f"shape of the TVA area: off by {np.std(left[keep]):.0f} MW of {r[keep, 4].mean():.0f} on average")
    return np.array(c) / r[keep, 4].mean()


def fit():
    from scipy.optimize import least_squares

    c, t, part = shape(), daily(MEMPHIS), {}
    for y in sorted(set(ENERGY) | set(PEAK)):
        d = np.arange((np.datetime64(f"{y}-01-01") - START).astype(int), (np.datetime64(f"{y}-12-31") - START).astype(int) + 1)
        felt = hours(t, d[:, None], np.arange(24)[None] + 0.5)
        wd = (START + d).astype("datetime64[D]").astype(int)
        wd = (wd + 3) % 7
        part[y] = c[None, :, 0] + (wd == 5)[:, None] * c[None, :, 1] + (wd == 6)[:, None] * c[None, :, 2], c[None, :, 4] * soft(felt - WARM), c[None, :, 5] * soft(COLD - felt), (START + d).astype("datetime64[M]").astype(int) % 12

    def model(p, y):
        base, cool, heat, _ = part[y]
        a = p[0] * (1 + p[1] * np.clip(y - 2008, -9, 0) / 10 + p[2] * max(y - 2008, 0) / 10)
        return a * base + p[3] * (1 + p[4] * max(y - 2008, 0) / 10) * cool + p[5] * heat

    def off(p):
        winter = [model(p, y)[np.isin(part[y][3], (11, 0, 1))].max() for y in range(2009, 2021)]
        return np.array([(model(p, y).sum() / 1000 / e - 1) / 0.015 for y, e in ENERGY.items()] + [(model(p, y).max() / k - 1) / 0.025 for y, k in PEAK.items()] + [(np.median(winter) / WINTER_PEAK - 1) / 0.03])

    p = least_squares(off, [1550, 0, 0, 1550, 0, 900]).x
    print("level of 2008", p[[0, 3, 5]].round(1), "change in ten years: base before 2008, base after, cooling after", p[[1, 2, 4]].round(3))
    for name, i, s, digits in (("base", 0, p[0], 0), ("saturday", 1, p[0], 0), ("sunday", 2, p[0], 0), ("cooling", 4, p[3], 1), ("heating", 5, p[5], 1)):
        print(f"  {name}:", (c[:, i] * s).round(digits).tolist())
    for y in PEAK:
        print(y, "highest hour", round(model(p, y).max()), "published", PEAK[y], "| energy", round(model(p, y).sum() / 1000), "published", ENERGY.get(y, "-"))


def scarce():
    """The fifteen days of 2026 up to 31 August with the highest demand, and every day since May 2025 that reached the same."""
    r = area_demand()
    top = {}
    for d, h, _, _, v in r:
        if v > top.get(d, (0, 0))[0]:
            top[d] = v, h
    date = lambda d: START + np.timedelta64(int(d), "D")
    line = sorted((v for d, (v, _) in top.items() if np.datetime64("2026-01-01") <= date(d) < np.datetime64("2026-09-01")), reverse=True)[14]
    print("line", line, "MW, record ends", date(max(top)))
    for d in sorted(top):
        if date(d) >= np.datetime64("2025-05-01") and top[d][0] >= line:
            print(date(d), int(top[d][0]), "MW at", top[d][1])


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=["days", "fit", "scarce"])
    {"days": days, "fit": fit, "scarce": scarce}[a.parse_args().what]()
