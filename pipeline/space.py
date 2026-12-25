"""What passes above Memphis: Starlink satellites, the space station and the strings of lights of 6 May 2021.

Inputs under MAD_RAW:
  starlink/starlink_gp_20261224.csv   mean elements of 11,134 satellites, 24 December 2026. Orbital data: USSPACECOM via
                                      Space-Track.org, obtained from CelesTrak
  space/gcat/satcat.tsv, satcat100k.tsv, launch.tsv   General Catalog of Artificial Space Objects, Jonathan McDowell,
                                      https://planet4589.org/space/gcat, CC BY 4.0, as of 24 December 2026
  space/iss/ISS.OEM_J2K_EPH.txt       NASA's own ephemeris of the station, 18 December 2026 to 2 January 2027, public domain
Outputs:
  public/data/space/starlink.bin      gzip: header length (uint32), JSON header, then one array after the other
  src/geo/orbits.json                 station, strings, how many satellites were up in each month, and the last light
Run:
  pip install sgp4 (MIT); MAD_RAW=... python pipeline/space.py
"""
import collections
import csv
import datetime as dt
import json
import re
import struct
import zoneinfo

import numpy as np

from common import OUT, RAW, REPO, gz
from space_orbits import DAY, RE, TAU, fit, node_rate, place, size, to_teme, wobble

UTC = dt.timezone.utc
EPOCH = dt.datetime(2026, 12, 24, 18, tzinfo=UTC)  # noon in Memphis, so that the seam between two periods falls by day
DAYS = 3  # the snapshot holds this long either side
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SHELLS = [30.5, 43, 53.1, 70, 97.6]  # inclinations of the groups of orbits
KINDS = ["V1.0", "VisorSat", "V1.5", "V2 Mini", "V2 Mini direct to cell", "V3"]
FROZEN = 0.0011725  # half the ratio of the third to the second harmonic of the Earth's field: the pear shape


def julian(t):
    return t.timestamp() / DAY + 2440587.5


def sidereal(jd):
    d = np.asarray(jd) - 2451545.0
    return np.radians((280.46061837 + 360.98564736629 * d + 0.000387933 * (d / 36525) ** 2) % 360)


# --- the catalogue: who was launched when, and who is still up -------------------------------------------------------


def day(text):
    p = text.split()
    return dt.date(int(p[0]), MONTHS.index(p[1]) + 1, int(p[2].rstrip("?"))) if len(p) > 2 and p[1] in MONTHS else None


def local_day(text):
    """The day in Memphis of a time such as 2021 Apr 29 0344:30: many rockets rise at midnight, and people there say the day before."""
    hour = text.split()[3]
    at = dt.datetime.combine(day(text), dt.time(int(hour[:2]), int(hour[2:4])), UTC)
    return str(at.astimezone(zoneinfo.ZoneInfo("America/Chicago")).date())


def table(name):
    rows = [line.rstrip("\n").split("\t") for line in open(RAW / "space/gcat" / name, errors="replace")]
    names = [c.strip().lstrip("#") for c in rows[0]]
    return [dict(zip(names, map(str.strip, r))) for r in rows[1:] if len(r) > 20]


def catalogue():
    """Every Starlink satellite launched since May 2019; the two trial craft of 2018 are left out."""
    out = []
    for r in table("satcat.tsv") + table("satcat100k.tsv"):
        if not r["Bus"].startswith("Starlink"):
            continue
        launched, mass = day(r["LDate"]), int(r["Mass"])
        if r["Bus"] == "Starlink":
            kind = 2 if mass > 280 else 1 if launched >= dt.date(2020, 8, 1) else 0
        else:
            kind = {"Starlink V2MD": 4, "Starlink V3": 5}.get(r["Bus"], 3)
        incl = float(r["Inc"]) if r["Inc"] not in ("", "-") else 53.0
        shell = int(np.argmin([abs(incl - s) for s in SHELLS]))
        out.append(dict(id=int(r["Satcat"]) if r["Satcat"].isdigit() else 0, launch=r["Launch_Tag"], launched=launched, down=None if r["Status"] == "O" else day(r["DDate"]), kind=kind, shell=shell))
    return out


def history(cat):
    """Satellites in orbit on the first of each month, by group of orbits and by model."""
    out = dict(first=[2019, 6], shells=[], kinds=[])
    for m in range(5, 12 * 8 + 1):
        at = dt.date(2019 + m // 12, m % 12 + 1, 1)
        up = [s for s in cat if s["launched"] <= at and (s["down"] is None or s["down"] > at)]
        for key, field, n in (("shells", "shell", len(SHELLS)), ("kinds", "kind", len(KINDS))):
            c = collections.Counter(s[field] for s in up)
            out[key].append([c[i] for i in range(n)])
    return out


# --- the snapshot ----------------------------------------------------------------------------------------------------


def snapshot(cat):
    from sgp4 import omm
    from sgp4.api import Satrec, SatrecArray

    known = {s["id"]: s for s in cat}
    rows = list(csv.DictReader(open(RAW / "starlink/starlink_gp_20261224.csv")))
    number = lambda r: int(re.match(r"STARLINK-(\d+)", r["OBJECT_NAME"]).group(1))
    rows.sort(key=lambda r: (r["OBJECT_ID"][:8], number(r)))
    models = []
    for r in rows:
        s = Satrec()
        omm.initialize(s, r)
        models.append(s)
    # Moments spread by the golden ratio, so that they fall on every part of the orbit. Those near the epoch count most:
    # there the elements are true, while three days on a satellite under thrust is nowhere near where any model has it.
    t = np.sort(-DAYS + 2 * DAYS * ((np.arange(96) * 0.6180339887) % 1.0))
    weight = 1 / (1 + t * t) ** 2
    jd = julian(EPOCH)
    error, r, v = SatrecArray(models).sgp4(np.full(96, np.floor(jd)), jd % 1 + t)
    fits = error == 0
    short = ~fits.all(1)
    orbit = np.zeros((8, len(rows)))
    orbit[:, ~short] = fit(r[~short], v[~short], t, weight)
    # A few are coming down, and SGP4 gives up on them for some of the days: they are right for a day or so.
    for k in np.flatnonzero(short):
        ok = fits[k]
        orbit[:, k : k + 1] = fit(r[k : k + 1, ok], v[k : k + 1, ok], t[ok], np.exp(-4 * t[ok] ** 2))
    node, i, u, n, dn, ex, ey, bend = orbit

    # Numbers as they are shipped, and what the rounding and the short formula cost. The changes are kept as their roots:
    # those of a falling satellite are a thousand times those of most others.
    turn = 65536 / TAU
    root = lambda x, step: np.clip(np.round(np.sign(x) * np.sqrt(np.abs(x) / step)), -32767, 32767)
    pack = dict(
        node=np.round(node * turn).astype(np.int64) % 65536,
        angle=np.round(u * turn).astype(np.int64) % 65536,
        rate=np.clip(np.round((n - 14.96) / 2.1e-5), 0, 65535),
        change=root(dn, 5e-10),
        bend=root(bend, 2e-10),
        tilt=np.round(np.degrees(i) * 500),
        ex=np.clip(np.round(ex / 3e-5), -127, 127),
        ey=np.clip(np.round(ey / 3e-5), -127, 127),
    )
    square = lambda x, step: x * np.abs(x) * step
    back = (pack["node"] / turn, np.radians(pack["tilt"] / 500), pack["angle"] / turn, 14.96 + 2.1e-5 * pack["rate"], square(pack["change"], 5e-10), 3e-5 * pack["ex"], 3e-5 * pack["ey"], square(pack["bend"], 2e-10))
    print("satellites", len(rows), "that SGP4 gives up on for part of the time", int(short.sum()))
    when = np.linspace(-DAYS, DAYS, 25)
    error, r, _ = SatrecArray(models).sgp4(np.full(25, np.floor(jd)), jd % 1 + when)
    off = np.where(error == 0, np.linalg.norm(place(back, when) - r, axis=2), np.nan)
    for days in (0, 1, 2, 3):
        km = np.nanmax(off[:, np.isclose(np.abs(when), days)], axis=1, initial=0)
        print("  %d days away: off from SGP4 by km, in the middle %.2f, one in a hundred over %.1f, worst %.0f; %d of them over 10" % (days, np.median(km), np.percentile(km, 99), km.max(), (km > 10).sum()))

    launches = []
    flights = {r["Launch_Tag"]: r for r in table("launch.tsv")}
    for r in rows:
        tag = r["OBJECT_ID"][:8]
        if not launches or launches[-1][0] != tag:
            launches.append([tag, local_day(flights[tag]["Launch_Date"]), flights[tag]["Mission"].replace("Starlink ", ""), 0])
        launches[-1][3] += 1
    kind = np.array([known[int(r["NORAD_CAT_ID"])]["kind"] for r in rows])
    head = json.dumps(dict(epoch=int(EPOCH.timestamp() * 1000), days=DAYS, count=len(rows), launches=launches), separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    types = dict(node="<u2", angle="<u2", rate="<u2", change="<i2", bend="<i2", tilt="<u2")
    body = b"".join(pack[k].astype(types[k]).tobytes() for k in types)
    body += np.array([number(r) for r in rows], "<u2").tobytes()
    body += b"".join(pack[k].astype("i1").tobytes() for k in ("ex", "ey")) + kind.astype("u1").tobytes()
    data = gz(struct.pack("<I", len(head)) + head + body)
    (OUT / "space").mkdir(parents=True, exist_ok=True)
    (OUT / "space/starlink.bin").write_bytes(data)
    print("starlink.bin", len(data), "bytes,", len(launches), "launches, models", np.bincount(kind).tolist())
    height = size(n, i) - RE
    for s, name in enumerate(SHELLS):
        m = np.abs(np.degrees(i) - name) < 5
        print(f"  {name} degrees: {m.sum()}, height km", np.percentile(height[m], [5, 50, 95]).round().tolist(), "plane turns %.3f degrees a day" % np.degrees(node_rate(n[m], i[m])).mean())


# --- the station -----------------------------------------------------------------------------------------------------


def station():
    """Ten numbers that follow NASA's ephemeris for its fifteen days."""
    from scipy.optimize import least_squares

    rows = [line.split() for line in open(RAW / "space/iss/ISS.OEM_J2K_EPH.txt") if line[:3] == "202" and line.count(".") > 6]
    when = [dt.datetime.fromisoformat(r[0]).replace(tzinfo=UTC) for r in rows]
    t = np.array([(w - EPOCH).total_seconds() / DAY for w in when])
    jd = julian(EPOCH) + t
    r = to_teme(np.array([[float(x) for x in q[1:4]] for q in rows]), jd)
    v = to_teme(np.array([[float(x) for x in q[4:7]] for q in rows]), jd)

    def path(x, t):
        node, i, u, n, dn, e, peri, turning, bend, slip = x
        pear = FROZEN * RE / size(n, i) * np.sin(i)
        o = [np.array([q]) for q in (0.0, i, u, n, dn, 0.0, 0.0)]
        # The bend of the rate and the slip of the plane are what drag and the finer shape of the Earth add in two weeks.
        o[0], o[2] = node + slip * t[None], u + TAU * bend * t[None] ** 3 / 6
        return place_varying(o, t, e * np.cos(peri + turning * t), e * np.sin(peri + turning * t) + pear)

    def place_varying(o, t, ex, ey):
        node, i, u0, n, dn = o[0][0], o[1][0], o[2][0], o[3][0], o[4][0]
        u = u0 + TAU * (n * t + 0.5 * dn * t * t)
        a = size(n + dn * t, i)
        du, dr, dq, di = wobble(u, i, a)
        q, j = node + node_rate(n, i) * t + dq, i + di
        w, s = u + 2 * (ex * np.sin(u) - ey * np.cos(u)) + du, a * (1 - ex * np.cos(u) - ey * np.sin(u)) + dr
        return np.stack([s * (np.cos(w) * np.cos(q) - np.sin(w) * np.cos(j) * np.sin(q)), s * (np.cos(w) * np.sin(q) + np.sin(w) * np.cos(j) * np.cos(q)), s * np.sin(w) * np.sin(j)], -1)

    node, i, u, n, dn, ex, ey, _ = [float(x[0]) for x in fit(r[None], v[None], t, np.ones(len(t)))]
    pear = FROZEN * RE / size(n, i) * np.sin(i)
    start = np.array([node, i, u, n, dn, np.hypot(ex, ey - pear), np.arctan2(ey - pear, ex), 0.064, 0, 0])
    step = np.array([1e-4, 1e-4, 1e-3, 1e-5, 1e-5, 1e-4, 1e-1, 1e-2, 1e-6, 1e-4])
    best = least_squares(lambda y: (path(start + y * step, t[::3]) - r[::3]).ravel(), np.zeros(10))
    x = start + best.x * step
    off = np.linalg.norm(path(x, t) - r, axis=1)
    print("station off from NASA's ephemeris in km: rms %.2f, worst %.2f" % (np.sqrt((off**2).mean()), off.max()))
    names = ["node", "tilt", "angle", "rate", "change", "e", "perigee", "turning", "bend", "slip"]
    return dict(epoch=int(EPOCH.timestamp() * 1000), first=int(when[0].timestamp() * 1000), last=int(when[-1].timestamp() * 1000), **{k: float(f"{v:.10g}") for k, v in zip(names, x)})


# --- the strings of 6 May 2021 ---------------------------------------------------------------------------------------


def site(lat, lon, km, jd):
    """An observer in the frame of the orbits, with the directions east, north and up."""
    la, th = np.radians(lat), sidereal(jd) + np.radians(lon)
    f = 1 / 298.257
    c = 6378.137 / np.sqrt(1 - f * (2 - f) * np.sin(la) ** 2)
    at = np.array([(c + km) * np.cos(la) * np.cos(th), (c + km) * np.cos(la) * np.sin(th), (c * (1 - f) ** 2 + km) * np.sin(la) + 0 * th])
    east = np.array([-np.sin(th), np.cos(th), 0 * th])
    north = np.array([-np.sin(la) * np.cos(th), -np.sin(la) * np.sin(th), np.cos(la) + 0 * th])
    up = np.array([np.cos(la) * np.cos(th), np.cos(la) * np.sin(th), np.sin(la) + 0 * th])
    return at, east, north, up


def older_string():
    """The 60 satellites launched late on 28 April 2021 (03:44 on the 29th in universal time), from one list of their passes
    over New Jersey on the morning of 6 May.

    Jay Respler, SeeSat-L, 6 May 2021, https://www.satobs.org/seesat/May-2021/0028.html: time (UT 8 h), azimuth,
    elevation, height and distance in miles. Rounding to a degree leaves about 5 km, less than a second of flight.
    """
    lines = [s.strip() for s in open(RAW / "space/strings/respler_2021-05-06.txt") if s.strip()]
    seen = []
    for a, b in zip(lines, lines[1:]):
        if not re.match(r"\d{5} STARLINK-\d+\s+21-36", a):
            continue
        q = b.split()
        k = 3 if float(q[3]) > 180 else 4
        miles = next(m for m in range(k + 3, len(q)) if re.fullmatch(r"19\d", q[m]))
        seen.append([dt.datetime(2021, 5, 6, int(q[0]) + 4, int(q[1]), int(q[2]), tzinfo=UTC), float(q[k]), float(q[k + 1]), float(q[miles + 2]) * 1.609344])
    epoch = dt.datetime(2021, 5, 6, 8, 50, tzinfo=UTC)
    incl = np.radians(53.05)
    points = []
    for when, az, el, km in seen:
        at, e, n, u = site(40.330, -74.445, 0.052, julian(when))
        az, el = np.radians(az), np.radians(el)
        points.append(at + km * (np.cos(el) * np.sin(az) * e + np.cos(el) * np.cos(az) * n + np.sin(el) * u))
    p = np.array(points)
    t = np.array([(s[0] - epoch).total_seconds() / DAY for s in seen])
    radius = np.linalg.norm(p, axis=1)
    south = np.arcsin(p[:, 2] / radius)  # they were on their way south
    u = np.pi - np.arcsin(np.sin(south) / np.sin(incl))
    node = np.arctan2(p[:, 1], p[:, 0]) - np.arctan2(np.cos(incl) * np.sin(u), np.cos(u))
    # The rate that gives the height they were seen at, with the usual pear-shaped offset of the orbit.
    n = 15.9
    for _ in range(20):
        a = size(n, incl)
        ey = FROZEN * RE / a * np.sin(incl)
        now = np.mean(a * (1 - ey * np.sin(u)) + wobble(u, incl, a)[1])
        n *= 1 - 1.5 * (radius.mean() - now) / a
    rate = node_rate(n, incl)
    angle = u + 2 * ey * np.cos(u) - wobble(u, incl, a)[0] - TAU * n * t
    first = angle.max()
    lag = np.round((first - angle) / (TAU * n / DAY), 1)
    node0 = float(np.mean((node - rate * t) % TAU))
    print("older string: %d satellites, height %.0f km, %.1f rounds a day, node %.2f degrees, %d seconds long" % (len(seen), a - RE, n, np.degrees(node0), lag.max()))
    return dict(launch="2021-036", launched="2021-04-28", epoch=int(epoch.timestamp() * 1000), node=round(node0, 5), tilt=round(float(incl), 5), angle=round(float(first % TAU), 5), rate=round(float(n), 5), ey=round(float(ey), 6), lags=sorted(lag.tolist()), spread=0)


def newer_string():
    """The 60 satellites launched on 4 May 2021, from the launch and three dated sightings of the string."""
    from scipy.optimize import least_squares

    launch = dt.datetime(2021, 5, 4, 19, 1, 7, tzinfo=UTC)
    incl = np.radians(53.05)
    # Place, time and height above the horizon at the highest point, and how far each may be off: Richard Cole, SeeSat-L
    # 4 May 2021 (0017.html), and Ron Lee, SeeSat-L 7 May 2021 (0030.html), who gave the times to the minute or the hour.
    seen = [
        ((51.0, -3.0, 0.1), dt.datetime(2021, 5, 4, 20, 55, tzinfo=UTC), 35, 60, 3),
        ((38.93, -104.6, 2.1), dt.datetime(2021, 5, 6, 2, 54, tzinfo=UTC), 13, 60, 1),
        ((38.93, -104.6, 2.1), dt.datetime(2021, 5, 7, 2, 50, tzinfo=UTC), 21, 400, 1),
    ]
    ground = np.arcsin(np.tan(np.radians(28.608)) / np.tan(incl))
    plane = sidereal(julian(launch)) + np.radians(-80.604) - ground

    def orbit(x):
        n = x[2]
        return np.array([plane + x[0]]), np.array([incl]), np.array([x[1]]), np.array([n]), np.zeros(1), np.zeros(1), np.array([FROZEN * RE / size(n, incl) * np.sin(incl)]), np.zeros(1)

    def highest(x, where, when):
        s = np.arange(-1200, 1201, 4.0)
        t = (when - launch).total_seconds() / DAY + s / DAY
        at, _, _, up = site(*where, julian(launch) + t)
        d = place(orbit(x), t)[0].T - at
        h = np.degrees(np.arcsin((d * up).sum(0) / np.linalg.norm(d, axis=0)))
        k = int(np.clip(h.argmax(), 1, len(s) - 2))
        a, b, c = h[k - 1], h[k], h[k + 1]
        shift = 0.5 * (a - c) / (a - 2 * b + c)
        return s[k] + 4 * shift, b - 0.25 * (a - c) * shift

    def miss(y):
        x = y * [0.01, 0.1, 0.002] + [0.05, 0.33, 15.99]
        return [m for where, when, height, ds, dh in seen for s, h in [highest(x, where, when)] for m in (s / ds, (h - height) / dh)]

    best = min((least_squares(miss, [0, a, b], diff_step=1e-2) for a in (-0.5, 0.5) for b in (-3, 0, 3)), key=lambda r: r.cost)
    x = best.x * [0.01, 0.1, 0.002] + [0.05, 0.33, 15.99]
    print("newer string: height %.0f km, plane %.1f degrees from the launch site's, misses" % (size(x[2], incl) - RE, np.degrees(x[0])), np.round(best.fun, 2).tolist())
    # Eight degrees long at 964 km in the second night, and longer in proportion to its age.
    spread = np.radians(8) * 964 / size(x[2], incl) / 1.33 / 59
    return dict(launch="2021-038", launched="2021-05-04", epoch=int(launch.timestamp() * 1000), node=round(float((plane + x[0]) % TAU), 5), tilt=round(float(incl), 5), angle=round(float(x[1] % TAU), 5), rate=round(float(x[2]), 5), ey=round(float(orbit(x)[6][0]), 6), lags=[0] * 60, spread=float(f"{spread:.4g}"))


# --- sunlight at the edge of the Earth's shadow ------------------------------------------------------------------------


def last_light():
    """Colour of the sun for a satellite that sees it graze the Earth, by the height at which the straight line passes.

    That light has crossed the air twice over: it is bent round the Earth and thinned out by the bending, the ozone
    layer takes some yellow and red, the lower air all of the blue. So a satellite goes out first cool, then as an ember.
    Added up over the spectrum and over the sun's disc, then turned into red, green and blue as lost magnitudes.
    """
    wave = np.arange(400, 725, 10.0)
    um = wave / 1000
    # Ozone, 1e-21 cm2 per molecule (Chappuis band, after Serdyuchenko and others 2014, rounded).
    ozone = np.array([0.01, 0.03, 0.04, 0.07, 0.13, 0.17, 0.36, 0.41, 0.72, 0.90, 1.23, 1.62, 1.80, 2.73, 2.95, 3.40, 3.95, 4.72, 4.65, 4.60, 5.10, 4.68, 3.95, 3.45, 2.90, 2.50, 2.07, 1.72, 1.36, 1.11, 0.87, 0.74, 0.62])
    air = 0.008569 * um**-4 * (1 + 0.0113 * um**-2 + 0.00013 * um**-4)  # Rayleigh scattering of one air mass
    # Colour matching curves after Wyman, Sloan and Shirley 2013.
    bell = lambda m, a, b: np.exp(-0.5 * ((wave - m) * np.where(wave < m, a, b)) ** 2)
    x = 1.056 * bell(599.8, 0.0264, 0.0323) + 0.362 * bell(442.0, 0.0624, 0.0374) - 0.065 * bell(501.1, 0.0490, 0.0382)
    y = 0.821 * bell(568.8, 0.0213, 0.0247) + 0.286 * bell(530.9, 0.0613, 0.0322)
    z = 1.217 * bell(437.0, 0.0845, 0.0278) + 0.681 * bell(459.0, 0.0385, 0.0725)
    srgb = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]]) @ np.stack([x, y, z])
    sun = 1 / (wave**5 * (np.exp(1.43877e7 / (wave * 5778)) - 1))
    white = srgb @ sun

    level = np.arange(0, 90, 0.25)
    layer = np.exp(-0.5 * ((level - 22) / np.where(level < 22, 5.5, 6.5)) ** 2) + 0.05 * np.exp(-level / 6)
    layer *= 300 * 2.687e16 / (layer.sum() * 0.25)  # 300 Dobson units
    along = np.arange(0, 1400, 2.0)
    thin = lambda h: np.exp(-h / 8) if h < 11 else np.exp(-11 / 8 - (h - 11) / 6.6)
    limb = 2400  # km from the satellite to where the light grazes the Earth, for an orbit 450 km high

    def ray(straight):
        """Light on one straight line: it really passes higher, by as much as the air bends it."""
        h = max(straight, 0.0)
        for _ in range(60):
            bent = limb * 0.0204 * thin(h)
            h -= (h - bent - straight) / (1 + bent / 7)
        if h < 0:
            return np.zeros(3)
        through = 4 * np.interp(np.sqrt((6378 + h) ** 2 + along**2) - 6378, level, layer).sum()
        dust = 0.15 * np.exp(-(h - 15) / 3.7) * (um / 0.55) ** -1.4
        clouds = 1 / (1 + np.exp((9 - h) / 1.6))  # few tops reach higher than nine kilometres
        kept = np.exp(-air * 71 * thin(h) - ozone * 1e-21 * through - dust)
        return clouds / (1 + bent / 7) * (srgb @ (sun * kept)) / white

    low, step = -42, 3
    rows = []
    for height in range(low, 64, step):
        total, weight = np.zeros(3), 0
        for q in np.linspace(-0.96, 0.96, 25):  # strips of the sun's disc, darker towards its edge
            w = np.sqrt(1 - q * q) * (0.4 + 0.6 * np.sqrt(1 - 0.8 * q * q))
            total += w * ray(height + limb * 0.00465 * q)
            weight += w
        c = np.maximum(total / weight, 1e-9)
        c = np.maximum(c, 0.02 * c.max())  # the deepest reds lie outside what a screen can show
        rows.append(np.minimum(-2.5 * np.log10(c), 15))
    print("last light, magnitudes lost in red, green and blue:")
    for h, r in zip(range(low, 64, step), rows):
        print("  %4d km" % h, r.round(2).tolist())
    return dict(low=low, step=step, lost=[[round(float(v), 2) for v in r] for r in rows])


def main():
    cat = catalogue()
    past = history(cat)
    for m in (7, 20, 31, 43, 55, 67, 79, 91):
        y, k = divmod(5 + m, 12)
        print(f"in orbit on 1 {MONTHS[k]} {2019 + y}:", sum(past["shells"][m]), past["shells"][m], past["kinds"][m])
    snapshot(cat)
    out = dict(station=station(), strings=[older_string(), newer_string()], history=past, shade=last_light())
    path = REPO / "src/geo/orbits.json"
    path.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print("orbits.json", path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
