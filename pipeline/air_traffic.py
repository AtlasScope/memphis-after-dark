"""Recorded nights of aircraft over Memphis, packed for the browser, with a simulated ground part.

Input (MAD_RAW/air): observed_<date>.json, four archive days of positions that adsb.lol publishes (ODbL 1.0), the
airport survey, the taxi network and the hourly weather reports. Output (public/data/air):

  nights.json          what each night is, its counts by ten minutes, wind, credits
  <date>.bin           every aircraft within 90 km for 24 hours from 18:00
  <date>-s.bin         the same, thinner, for phones
  <date>-ground.bin    stands, taxi routes and progress at the airport (simulated)

All files are gzip. Layout in src/world/air/night.ts.
"""

import csv
import json
import struct
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from math import atan2, cos, hypot, sin

import numpy as np

import air_ground
from air_places import BIG_JET, CITY, KIND_MODEL, KING, LOW_WING, TWIN, TYPES
from air_taxi import Taxiways
from common import GAUGE_ZERO, OUT, RAW, gz

SRC = RAW / "air"
DST = OUT / "air"
NIGHTS = [
    ("2026-12-22", "south", "Clear, south wind. Everyone lands from the north, down the eastern sky."),
    ("2026-12-15", "north", "Clear, north wind. Landings come from the south and the departing bank climbs past downtown."),
    ("2026-12-16", "calm", "Calm air. Three landing streams until midnight, then the airport turns round."),
    ("2026-12-04", "storm", "A thunderstorm. Landings stop for 28 minutes and aircraft circle until it has passed."),
]
KINDS = "ADLadlO"
RUNWAYS = ["18L", "36R", "18C", "36C", "18R", "36L", "09", "27"]
OPPOSITE = {"18L": "36R", "36R": "18L", "18C": "36C", "36C": "18C", "18R": "36L", "36L": "18R", "09": "27", "27": "09"}
# Height of the reporting antenna above the wheels, by class, metres.
ANTENNA = {"heavy": 6.5, "narrow": 5.0, "regional": 3.6, "turboprop": 3.2, "bizjet": 3.0, "mil": 4.0, "ga": 1.8, "heli": 2.0}
FEEDERS = {"FDX", "MTN", "BVN"}
MAGIC = 0x4144414D


class Field:
    """Runway geometry and the ground around the airport."""

    def __init__(self):
        j = json.loads((SRC / "mem_airport.json").read_text())
        self.ends, self.profile = {}, {}
        for r in j["runways"]:
            a, b = r["ends"]
            z = np.array(r["profile_z"])
            for end, other, prof in ((a, b, z), (b, a, z[::-1])):
                long = hypot(other["e"] - end["e"], other["n"] - end["n"])
                self.ends[end["name"]] = (end["e"], end["n"], (other["e"] - end["e"]) / long, (other["n"] - end["n"]) / long, long)
                self.profile[end["name"]] = prof
        self.stands = {s[0]: s for s in j["stands"]["items"]}

    def frame(self, rw, x, y):
        e, n, ux, uy, _ = self.ends[rw]
        return (x - e) * ux + (y - n) * uy, (x - e) * uy - (y - n) * ux

    def back(self, rw, along, across):
        e, n, ux, uy, _ = self.ends[rw]
        return e + along * ux + across * uy, n + along * uy - across * ux

    def surface(self, rw, along):
        p = self.profile[rw]
        return np.interp(along, np.linspace(0, self.ends[rw][4], len(p)), p)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def kind_of(f):
    """Name, model and relative length. Without a public operator only the kind of aircraft is given."""
    ty, c = f.get("ty"), f.get("c") or "ga"
    if f.get("op") or c == "heavy":
        if ty in TYPES:
            return TYPES[ty]
        return KIND_MODEL.get(c, KIND_MODEL["ga"])
    if c == "mil":
        return ("Military aircraft", TYPES[ty][1], TYPES[ty][2]) if ty in ("C17", "C130", "C30J") else ("Helicopter", "ec30", 1.4) if ty == "H60" else KIND_MODEL["mil"]
    if c == "heli":
        return KIND_MODEL["heli"]
    if ty in KING or c == "turboprop":
        return ("Turboprop", "b350", 1)
    if ty in TWIN:
        return ("Light aircraft", "be58", 1)
    if ty in LOW_WING:
        return ("Light aircraft", "pa28", 1)
    if c in ("bizjet", "narrow", "regional"):
        return ("Business jet", "c680", 1.3 if ty in BIG_JET else 0.85)
    return KIND_MODEL["ga"]


def decode(f):
    p = np.array(f["p"], float).reshape(-1, 4).cumsum(0)
    p[:, 1:] /= 10
    return p


def cleaned(f, field, ground):
    """One flight ready to publish: wheels instead of antenna, on the centre line where it lands or takes off."""
    p = decode(f)
    name, model, scale = kind_of(f)
    k = f["k"]
    at_mem = k in "ADL" and f.get("rw")
    out = dict(kind=k, name=name, model=model, scale=scale, cls=f.get("c") or "ga", op=f.get("op"), cs=f.get("cs") if f.get("op") else None, reg=f.get("reg"), rw=f.get("rw"), od=f.get("od"),
               ev=f.get("ev"), roll=f.get("roll"), ob=f["ob"], arrives=k == "A", fedex=f.get("op") in FEEDERS, role=f.get("role"), brand=f.get("brand"), pads=f.get("pads"), stay=f.get("stay"), ga=f.get("ga"))
    lift = ANTENNA.get(out["cls"], 3.0)
    t = p[:, 0]
    if at_mem and k in "AD":
        rw, ev = f["rw"], f["ev"]
        along, across = field.frame(rw, p[:, 1], p[:, 2])
        long = field.ends[rw][4]
        straight = (np.abs(across) < 260) & (along > -9000) & (along < long + 200)
        near = (ev - t) if k == "A" else (t - ev)
        # Position reports scatter by several metres sideways; aircraft on short final do not.
        keep = np.where(near < 0, 0.12, 0.12 + 0.88 * smooth(6, 75, near))
        if k == "A":
            across = np.where(straight, across * keep, across)
            p[:, 1], p[:, 2] = field.back(rw, along, across)
        else:
            shift = np.interp(0, near, across) if len(p) > 1 else 0
            across = np.where(near < 0, across * 0.12, across - shift * 0.88 * (1 - smooth(0, 40, near)) * straight)
            p[:, 1], p[:, 2] = field.back(rw, along, across)
        over = field.surface(rw, np.clip(along, 0, long))
        air = near > 0
        p[:, 3] = np.where(air, np.maximum(p[:, 3] - lift * smooth(0, 9, near), over), over)
        if k == "A":
            i = len(p) - 1
            dt = t[i] - t[i - 1] if i else 1
            out.update(stop_t=float(t[i]), stop_along=float(along[i]), stop_across=float(across[i]), stop_speed=float(np.clip((along[i] - along[i - 1]) / max(dt, 0.5), 6, 40)))
        else:
            out["roll_along"] = float(along[0])
            # Now and then the start of the run was not heard.
            if out["roll"] is None:
                out["roll"] = float(max(t[0], ev - 38))
        out["along"] = along
    else:
        p[:, 3] -= lift
    floor = ground(p[:, 1], p[:, 2])
    if not at_mem:
        p[:, 3] = np.maximum(p[:, 3], floor + 1.0)
    out["p"] = p
    return out


def hermite(p, t):
    """Positions on the published curve, as the browser draws it."""
    T, V = p[:, 0], p[:, 1:]
    n = len(T)
    if n < 2:
        return np.repeat(V, len(t), 0)
    d = np.diff(V, axis=0) / np.diff(T)[:, None]
    m = np.empty_like(V)
    m[0], m[-1] = d[0], d[-1]
    if n > 2:
        h = np.diff(T)[:, None]
        m[1:-1] = (d[:-1] * h[1:] + d[1:] * h[:-1]) / (h[:-1] + h[1:])
    i = np.clip(np.searchsorted(T, t, side="right") - 1, 0, n - 2)
    h = (T[i + 1] - T[i])[:, None]
    s = ((t - T[i]) / h[:, 0])[:, None]
    return (2 * s**3 - 3 * s**2 + 1) * V[i] + (s**3 - 2 * s**2 + s) * m[i] * h + (3 * s**2 - 2 * s**3) * V[i + 1] + (s**3 - s**2) * m[i + 1] * h


def thinned(p, flat, high, fixed=()):
    """Drops knots the curve does not need, keeping the error under `flat` metres sideways and `high` metres in height.

    Those limits hold near downtown and the airport and widen with distance, where nobody can tell.
    """
    ease = 1 + np.minimum(np.hypot(p[:, 1], p[:, 2]), np.hypot(p[:, 1] - 7400, p[:, 2] + 11500)) / 14000
    keep = list(range(len(p)))
    if len(p) < 4:
        return p
    go = True
    while go and len(keep) > 3:
        go = False
        k = 1
        while k < len(keep) - 1:
            if keep[k] in fixed:
                k += 1
                continue
            a, b = max(k - 3, 0), min(k + 3, len(keep) - 1)
            t0, t1 = p[keep[max(k - 2, 0)], 0], p[keep[min(k + 2, len(keep) - 1)], 0]
            t = np.linspace(t0, t1, 25)
            trial = keep[a:k] + keep[k + 1: b + 1]
            e = hermite(p[trial], t) - hermite(p, t)
            k_ = ease[keep[k]]
            if np.hypot(e[:, 0], e[:, 1]).max() < flat * k_ and np.abs(e[:, 2]).max() < high * k_:
                keep.pop(k)
                go = True
                k += 1
            k += 1
    return p[keep]


class Columns:
    """A row of integer columns, each written as zigzag varints."""

    def __init__(self):
        self.data = bytearray()

    def add(self, values):
        for v in values:
            v = int(v)
            u = v * 2 if v >= 0 else -v * 2 - 1
            while u > 127:
                self.data.append(u & 127 | 128)
                u >>= 7
            self.data.append(u)


def packed(head, columns):
    text = json.dumps(head, separators=(",", ":"), ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    return gz(struct.pack("<II", MAGIC, len(text)) + text + bytes(columns.data))


def table(values):
    seen = {}
    for v in values:
        if v is not None and v not in seen:
            seen[v] = len(seen)
    return seen


def pack_night(date, flights, meta):
    """Header with the names, then columns: one value per flight, then one per knot."""
    types = table((f["name"], f["model"], f["scale"], f["cls"]) for f in flights)
    ops, ods = table(f["op"] for f in flights), table(f["od"] for f in flights)
    head = dict(date=date, n=len(flights), types=list(types), ops=[[k, meta["operators"].get(k, k)] for k in ops], places=[CITY.get(k, k.lstrip("~")) for k in ods],
                calls=[(f["cs"] or "") for f in flights], medical=[[i, f.get("brand") or ""] for i, f in enumerate(flights) if f["role"] == "medical"],
                stay=[[i, round(f["stay"])] for i, f in enumerate(flights) if f.get("stay")], around=[[i, len(f["ga"])] for i, f in enumerate(flights) if f.get("ga")])
    c = Columns()
    c.add(KINDS.index(f["kind"]) for f in flights)
    c.add(types[(f["name"], f["model"], f["scale"], f["cls"])] for f in flights)
    c.add(ops[f["op"]] + 1 if f["op"] else 0 for f in flights)
    c.add(ods[f["od"]] + 1 if f["od"] else 0 for f in flights)
    c.add(RUNWAYS.index(f["rw"]) + 1 if f["rw"] in RUNWAYS else 0 for f in flights)
    c.add(round((f["ev"] or 0) * 10) for f in flights)
    c.add(round((f["ev"] - f["roll"]) * 10) if f["roll"] else 0 for f in flights)
    q = [np.c_[np.round(f["p"][:, 0]), np.round(f["p"][:, 1:3] * 2), np.round((f["p"][:, 3] - GAUGE_ZERO) * 4)].astype(int) for f in flights]
    for f, k in zip(flights, q):
        k[:, 0] = np.maximum.accumulate(k[:, 0] + 0)
    c.add(round(f["ob"][0]) - k[0, 0] for f, k in zip(flights, q))
    c.add(k[-1, 0] - round(f["ob"][1]) for f, k in zip(flights, q))
    c.add(len(k) for k in q)
    c.add(np.diff([0, *(k[0, 0] for k in q)]))
    for k in q:
        c.add(np.diff(k[:, 0])[: len(k) - 1])
    for axis in (1, 2, 3):
        for k in q:
            dt = np.diff(k[:, 0])
            d = np.diff(k[:, axis])
            guess = np.zeros(len(d), int)
            guess[1:] = np.round(d[:-1] / np.maximum(dt[:-1], 1) * dt[1:]).astype(int)
            c.add([k[0, axis], *(d - guess)])
    return packed(head, c)


def pack_ground(date, flights, placed, movers, spots, sizes, slack=1.0):
    """Stands, then for every visit its two legs: path of the main gear with headings, and progress over time."""
    names = list(spots)
    head = dict(date=date, basis="simulated", stands=[[n, round(spots[n][0][0], 1), round(spots[n][0][1], 1), round(spots[n][1], 4), sizes.get(n, "")] for n in names])
    by_key = {m.key: m for m in movers}
    visits = [v for v in placed]
    c = Columns()
    c.add([len(visits)])
    c.add(names.index(v["stand"]) for v in visits)
    c.add(v["arr"]["m"] + 1 if v["arr"] and ("a", v["arr"]["i"]) in by_key else 0 for v in visits)
    c.add(v["dep"]["m"] + 1 if v["dep"] and ("d", v["dep"]["i"]) in by_key else 0 for v in visits)
    c.add(max(-100000, min(200000, round(v["since"]))) for v in visits)
    c.add(max(-100000, min(200000, round(v["until"]))) for v in visits)
    # The wheels rest a little behind the middle of the fuselage.
    c.add(round((air_ground.SHAPE[v["model"]][0] - air_ground.SHAPE[v["model"]][2] / 2) * 10) for v in visits)
    legs = []
    for v in visits:
        for key, f in (("a", v["arr"]), ("d", v["dep"])):
            m = by_key.get((key, f["i"])) if f else None
            if m:
                legs.append((m, f))
    c.add([len(legs)])
    c.add(len(m.parts) for m, _ in legs)
    paths, runs = [], []
    for m, f in legs:
        for part, log in zip(m.parts, m.log):
            n = max(2, int(round(part.end / air_ground.STEP)) + 1)
            paths.append(air_ground.way_knots(part.xy[:n], part.heading[:n], part.backwards, 0.3 * slack, 0.03 * slack))
            a = np.array(log, float)
            a = a[np.r_[True, np.diff(a[:, 0]) > 0]]
            a = a if len(a) > 1 else np.r_[a, a + [[1, 0]]]
            j = air_ground.progress_knots(a[:, 0], a[:, 1], 1.6 * slack)
            runs.append(np.c_[np.round(a[j, 0]), np.round(a[j, 1] * 2)].astype(int))
    c.add(1 if part.backwards else 0 for m, _ in legs for part in m.parts)
    c.add(len(p) for p in paths)
    # The main gear cannot slip sideways, so its way also gives the heading.
    for i in (0, 3):
        for p in paths:
            c.add(np.diff(p[:, i], prepend=0))
    for i in (0, 1):
        for p in paths:
            c.add([p[0, 1 + i], *air_ground.residuals(p)[:, i]])
    c.add(len(r) for r in runs)
    for i in range(2):
        for r in runs:
            c.add(np.diff(r[:, i], prepend=0))
    head["visits"] = len(visits)
    return packed(head, c)


def fit_take_off(f, field):
    """Starts the recorded take-off run where the simulated line-up ends; the difference is gone at lift-off."""
    begin = f.get("begin_along")
    if begin is None:
        return
    p, along = f["p"], f["along"]
    t = p[:, 0]
    k = 1 - smooth(f["roll"], f["ev"], t)
    new = along + (begin - f["roll_along"]) * k * (t < f["ev"])
    x0, y0 = field.back(f["rw"], along, 0)
    x1, y1 = field.back(f["rw"], new, 0)
    p[:, 1] += x1 - x0
    p[:, 2] += y1 - y0
    first = int(np.argmax(t >= f["roll"] - 4)) if (t >= f["roll"] - 4).any() else 0
    f["p"] = p[max(first - 1, 0):]


def winds(date):
    """Hourly weather reports of the airport for the archive day: direction the wind comes from and knots."""
    start = datetime.fromisoformat(date).replace(tzinfo=timezone.utc)
    got = {}
    for r in csv.DictReader((SRC / "metar_mem_2026-12.csv").open()):
        if r["valid"] and r["drct"] not in ("M", "") and r["sknt"] not in ("M", ""):
            h = (datetime.fromisoformat(r["valid"]).replace(tzinfo=timezone.utc) - start + timedelta(minutes=30)) // timedelta(hours=1)
            if 0 <= h < 24:
                got.setdefault(h, [round(float(r["drct"])), round(float(r["sknt"]))])
    return [got.get(h) for h in range(24)]


def counts(flights):
    """Landings and take-offs at Memphis per ten minutes (cargo of FedEx, airlines, everyone else) and aircraft aloft."""
    arr, dep, up = np.zeros((3, 144), int), np.zeros((3, 144), int), np.zeros(144)
    for f in flights:
        if f["kind"] in "AD" and f["ev"] is not None:
            who = 0 if f["fedex"] else 1 if f["op"] and f["cls"] in ("narrow", "regional") else 2
            (arr if f["arrives"] else dep)[who, min(143, max(0, int(f["ev"] // 600)))] += 1
        a, b = f["p"][0, 0], f["p"][-1, 0]
        a = f["ev"] if f["kind"] == "D" and f["ev"] else a
        b = f["ev"] if f["kind"] == "A" and f["ev"] else b
        k = np.arange(144) * 600
        up += np.clip(np.minimum(b, k + 600) - np.maximum(a, k), 0, 600) / 600
    return arr.tolist(), dep.tolist(), np.round(up, 1).tolist()


def in_use(flights):
    """Runways landed on and left from, per half hour, busiest first."""
    out = {}
    for key, arrives in (("landing", True), ("leaving", False)):
        slots = [Counter() for _ in range(48)]
        for f in flights:
            if f["kind"] in "AD" and f["arrives"] == arrives and f["rw"]:
                slots[min(47, int(f["ev"] // 1800))][f["rw"]] += 1
        out[key] = [" ".join(r for r, _ in s.most_common(3)) for s in slots]
    return out


def ground_heights():
    import rasterio

    src = rasterio.open(RAW / "ground" / "r2_30m.tif")
    band = src.read(1)
    inv = ~src.transform

    def at(e, n):
        c, r = inv * (np.asarray(e), np.asarray(n))
        r = np.clip(r.astype(int), 0, band.shape[0] - 1)
        c = np.clip(c.astype(int), 0, band.shape[1] - 1)
        return band[r, c]

    return at


# Bytes for one night, flights and ground together.
NIGHT_ROOM = 348000


def main():
    only = sys.argv[1:]
    DST.mkdir(parents=True, exist_ok=True)
    field, ground = Field(), ground_heights()
    ways = Taxiways(json.loads((SRC / "mem_taxi.json").read_text()), air_ground.OTHER_STANDS)
    sizes = {k: s[5] for k, s in field.stands.items()}
    ramps = {k: s[1] for k, s in field.stands.items()}
    index = []
    for k, (date, flow, text) in enumerate(NIGHTS):
        j = json.loads((SRC / f"observed_{date}.json").read_text())
        flights = [cleaned(f, field, ground) for f in j["flights"] if len(f["p"]) >= 8]
        flights.sort(key=lambda f: f["p"][0, 0])
        # The phone file leaves flights out, so the ground file counts landings and take-offs only.
        for m, f in enumerate(f for f in flights if f["kind"] in "AD"):
            f["m"] = m
        print(date, len(flights), "flights")
        entry = dict(date=date, flow=flow, text=text, wind=winds(date))
        if not only or date in only:
            placed, movers, info, spots = air_ground.choreograph(flights, ways, sizes, ramps, 11 + k)
            for f in flights:
                if f["kind"] == "D":
                    fit_take_off(f, field)
            fixed = [{i for i, t in enumerate(f["p"][:, 0]) if f["ev"] and abs(t - f["ev"]) < 40} for f in flights]

            def fitted(rows, room, steps):
                """The most exact version of the night that keeps within its share of the budget."""
                for flat in steps:
                    data = pack_night(date, [dict(flights[i], p=thinned(flights[i]["p"], flat, flat * 0.25, fixed[i])) for i in rows], j["meta"])
                    if len(data) <= room:
                        break
                return data, flat

            full, exact = fitted(range(len(flights)), 190000, (8, 14, 20, 28, 38, 50, 65))
            (DST / f"{date}.bin").write_bytes(full)
            far = lambda f: np.hypot(f["p"][:, 1], f["p"][:, 2]).min() > 32000 and np.hypot(f["p"][:, 1] - 7400, f["p"][:, 2] + 11500).min() > 32000
            few = [i for i, f in enumerate(flights) if not (f["cls"] in ("ga", "bizjet") and f["kind"] not in "AD" and far(f))]
            thin, rough = fitted(few, 138000, (40, 55, 75, 100, 135, 180))
            (DST / f"{date}-s.bin").write_bytes(thin)
            for slack in (1.0, 1.4, 1.9, 2.5):
                low = pack_ground(date, flights, placed, movers, spots, sizes, slack)
                if len(full) + len(low) <= NIGHT_ROOM:
                    break
            (DST / f"{date}-ground.bin").write_bytes(low)
            print(f"  {date}: full {len(full)} bytes to {exact} m, phone {len(thin)} to {rough} m ({len(few)} flights), ground {len(low)} (slack {slack})")
        entry["arr"], entry["dep"], entry["aloft"] = counts(flights)
        entry.update(in_use(flights))
        index.append(entry)
    lines = {f"{r['ends'][0]['name']}/{r['ends'][1]['name']}": dict(a=[r["ends"][0]["e"], r["ends"][0]["n"]], b=[r["ends"][1]["e"], r["ends"][1]["n"]], z=[round(z - GAUGE_ZERO, 2) for z in r["profile_z"]]) for r in json.loads((SRC / "mem_airport.json").read_text())["runways"]}
    head = dict(epoch="18:00 Central", strips=lines, nights=index, credit="Contains information from adsb.lol, made available under the Open Database License (ODbL).", licence="ODbL 1.0", runways=RUNWAYS)
    (DST / "nights.json").write_text(json.dumps(head, separators=(",", ":"), ensure_ascii=False))
    print("nights.json", (DST / "nights.json").stat().st_size)


if __name__ == "__main__":
    main()
