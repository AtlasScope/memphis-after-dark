"""The buses of MATA: every trip of the published timetable on the lanes of our street network.

The shape of each line is only a string of points. Which lanes a bus uses follows from a search for the most plausible
way (hidden Markov model after Newson and Krumm, 2009): near the points, in the right direction, from lane to lane along
real links. Where our network has no lanes, in the bays of a transit center or on small streets far out, the bus keeps
to the shape.
"""
import functools
import heapq
import json
import pickle

import numpy as np
import shapely

import traffic_routes
from common import RAW
from roads.source import Raster
from traffic_net import BACK, CLASSES, net, write_columns

SHIFT = np.array([0.65, -0.55])  # from the frame of the feed to that of lidar and pictures
STEP = 18.0
NEAR = 24.0
OFF, SWITCH = 3.2, 7.0  # cost of a sample away from all lanes, and of leaving or finding them
WORK = RAW / "work" / "traffic_buses.pkl"
DAYS = ["weekday", "saturday", "sunday"]


@functools.lru_cache(1)
def feed():
    return json.loads((RAW / "transit" / "mata_schedule.json").read_text())


class Lanes:
    def __init__(self):
        N = self.N = net()
        self.drive = N.kind == 0
        lines = np.array([shapely.LineString(N.line(s)[:, :2]) for s in range(N.streets)], object)
        self.lines, self.tree = lines, shapely.STRtree(lines)
        self.of = [[] for _ in range(N.streets)]
        for l in np.flatnonzero(self.drive):
            self.of[N.street[l]].append(l)
        c = N.c
        self.head = c["lane.first"]
        self.tail = c["lane.last"]
        self.length = N.lane_length
        self.reach = functools.lru_cache(None)(self._reach)

    def metre(self, lane, along):
        """Place on a lane for metres along the middle of its street."""
        total = self.N.length[self.N.street[lane]]
        m = total - along - self.tail[lane] if self.N.back[lane] else along - self.head[lane]
        return float(np.clip(m, 0, self.length[lane]))

    def _reach(self, lane, far=170.0):
        """Lanes that follow within some metres: {lane: (metres from the end of this one to its start, ways between)}."""
        N = self.N
        out, heap = {}, [(0.0, 0, lane, ())]
        n = 0
        while heap:
            d, _, a, way = heapq.heappop(heap)
            for k in range(N.first[a], N.first[a + 1]):
                b = int(N.to[k])
                e = d + 14.0 + (60 if N.turn[k] == BACK else 0)
                if b in out or e > far:
                    continue
                out[b] = (e, way)
                n += 1
                heapq.heappush(heap, (e + self.length[b], n, b, way + (b,)))
        return out

    def near(self, p, d):
        """Lanes beside a point that lead the same way: (lane, metre, cost)."""
        N, out = self.N, []
        for s in self.tree.query(shapely.Point(p), predicate="dwithin", distance=NEAR):
            g = self.lines[s]
            along = shapely.line_locate_point(g, shapely.Point(p))
            a, b = (shapely.get_coordinates(shapely.line_interpolate_point(g, x))[0] for x in (max(along - 4, 0), min(along + 4, g.length)))
            u = (b - a) / max(np.hypot(*(b - a)), 1e-6)
            off = shapely.distance(g, shapely.Point(p))
            same = float(u @ d)
            lanes = self.of[s]
            for l in lanes:
                c = -same if N.back[l] else same
                if c < 0.35:
                    continue
                # Buses keep right, that is where the stops are; the lanes of a street are numbered from the middle out
                side = [q for q in lanes if N.back[q] == N.back[l]]
                rank = len(side) - 1 - side.index(l)
                out.append((l, self.metre(l, along), (off / 7) ** 2 + 2.2 * (1 - c) + 0.22 * rank))
        return out


def match(L, line):
    """Cheapest way along a line of points: [(lane, sample)] with lane -1 where there is none."""
    g = shapely.LineString(line)
    n = max(2, int(g.length / STEP) + 1)
    s = np.linspace(0, g.length, n)
    P = shapely.get_coordinates(shapely.line_interpolate_point(g, s))
    A = shapely.get_coordinates(shapely.line_interpolate_point(g, np.maximum(s - 9, 0)))
    B = shapely.get_coordinates(shapely.line_interpolate_point(g, np.minimum(s + 9, g.length)))
    D = (B - A) / np.maximum(np.hypot(*(B - A).T), 1e-6)[:, None]
    ds = s[1] - s[0]
    states = []  # per sample: lane, metre, cost so far, index before, lanes between
    for i in range(n):
        new = [(-1, 0.0, OFF)] + L.near(P[i], D[i])
        if i == 0:
            states.append([(l, m, e, -1, ()) for l, m, e in new])
            continue
        old, now = states[-1], []
        for l, m, e in new:
            best = (np.inf, -1, ())
            for j, (a, q, cost, _, _) in enumerate(old):
                if l < 0 or a < 0:
                    c, way = cost + (0 if l == a else SWITCH), ()
                elif l == a:
                    if m < q - 6:
                        continue
                    c, way = cost + abs(m - q - ds) / 9, ()
                else:
                    r = L.reach(a).get(l)
                    if r is None:
                        continue
                    d = L.length[a] - q + r[0] + m
                    c, way = cost + 0.4 + abs(d - ds) / 9, r[1]
                if c < best[0]:
                    best = (c, j, way)
            now.append((l, m, best[0] + e, best[1], best[2]))
        states.append(now)
    k = int(np.argmin([x[2] for x in states[-1]]))
    out = []
    for i in range(n - 1, -1, -1):
        l, m, _, before, way = states[i][k]
        out.append((l, m, way))
        k = before
    return s, P, out[::-1]


def items(found):
    """[lane or [first sample, last sample]] and for each sample the item it lies on."""
    seq, where = [], []
    for i, (l, m, way) in enumerate(found):
        l = int(l)
        if l < 0:
            if seq and isinstance(seq[-1], list):
                seq[-1][1] = i
            else:
                seq.append([i, i])
        elif not seq or seq[-1] != l:
            seq += [int(w) for w in way] + [l]
        where.append((len(seq) - 1, m))
    return seq, where


ROUGH = np.array([3.0 if c in ("service", "alley", "driveway", "parking_aisle") else 1.0 for c in CLASSES])


@functools.lru_cache(None)
def detour(a, b, far=1100.0):
    """Shortest way from lane a to lane b along real links, small streets counted three times: (cost, lanes between)."""
    N = net()
    heap, done, n = [(0.0, 0, a, ())], set(), 0
    while heap:
        d, _, l, way = heapq.heappop(heap)
        if l == b:
            return d, way[:-1]
        if l in done or d > far:
            continue
        done.add(l)
        for k in range(N.first[l], N.first[l + 1]):
            t = int(N.to[k])
            if N.kind[t] == 0 and t not in done:
                n += 1
                heapq.heappush(heap, (d + 12 + (200 if N.turn[k] == BACK else 0) + N.lane_length[t] * ROUGH[N.cls[N.street[t]]], n, t, way + (t,)))
    return np.inf, ()


def linked(a, b):
    N = net()
    return b in N.to[N.first[a] : N.first[a + 1]]


def mend(seq, where):
    """Closes the small gaps of a way. A turn that our network does not know becomes a curve of its own, a corner that the
    feed cuts becomes the way round it."""
    N = net()
    start = lambda l: N.at([N.street[l]], np.array([1.0 if N.back[l] else 0.0]))[0][0][:2]
    stop = lambda l: N.at([N.street[l]], np.array([0.0 if N.back[l] else 1.0]))[0][0][:2]
    k = 0
    while k < len(seq) - 1:
        if isinstance(seq[k], list):
            k += 1
            continue
        n = k + 1 if not isinstance(seq[k + 1], list) else k + 2
        if n >= len(seq) or (n == k + 1 and linked(seq[k], seq[n])):
            k += 1
            continue
        near = np.hypot(*(stop(seq[k]) - start(seq[n])))
        cut, fill = None, ()
        if near < 75 and seq[k] != seq[n]:
            cut = (k, n)
        else:
            best = max(420.0, 5 * near)
            for i in range(max(k - 6, 0), k + 1):
                for j in range(n, min(n + 7, len(seq))):
                    if any(isinstance(x, list) for x in seq[i : k + 1] + seq[n : j + 1]):
                        continue
                    d, way = detour(seq[i], seq[j])
                    if d + 25 * (k - i + j - n) < best:
                        best, cut, fill = d + 25 * (k - i + j - n), (i, j), way
        if cut is None:
            k += 1
            continue
        i, j = cut
        moved = len(fill) - (j - i - 1)
        # Samples of what has gone sit at the beginning of the first lane after it
        where = [(w, m) if w <= i else (w + moved, m) if w >= j else (i + len(fill) + 1, 0.0) for w, m in where]
        seq = seq[: i + 1] + [int(w) for w in fill] + seq[j:]
        k = i + len(fill) + 1
    return seq, where


@functools.lru_cache(1)
def matched():
    """Every shape of the timetable on lanes. Takes a few minutes, so the answer is kept."""
    key = net().fingerprint()
    if WORK.exists():
        old = pickle.loads(WORK.read_bytes())
        if old[0] == key:
            return {name: (s, P, *mend(seq, where)) for name, (s, P, seq, where) in old[1].items()}
    L, out = Lanes(), {}
    for name, line in feed()["shapes"].items():
        s, P, found = match(L, np.array(line, float) + SHIFT)
        seq, where = items(found)
        free = sum(s[min(x[1] + 1, len(s) - 1)] - s[x[0]] for x in seq if isinstance(x, list))
        out[name] = (s, P, seq, where)
        print(f"{name:12s} {s[-1] / 1000:6.1f} km, {sum(not isinstance(x, list) for x in seq):4d} lanes, {free / s[-1]:.1%} beside them", flush=True)
    WORK.parent.mkdir(exist_ok=True)
    WORK.write_bytes(pickle.dumps((key, out)))
    return {name: (s, P, *mend(seq, where)) for name, (s, P, seq, where) in out.items()}


def inside(G, seq):
    """Runs of lanes in a sequence that lie in the simulated part of the city: (first item, number)."""
    runs, start = [], None
    ok = lambda k: not isinstance(seq[k], list) and G.core[seq[k]]
    for k in range(len(seq) + 1):
        here = k < len(seq) and ok(k)
        if start is not None and not here:
            if sum(G.length[seq[i]] for i in range(start, k)) > 220:
                runs.append((start, k - start))
            start = None
        if here and start is None:
            start = k
    return runs


def lines(G):
    """Trips through the simulated streets for traffic_publish.py: [(lanes, shape, first item, ends)], where the ends say
    1 if the bus comes from outside and 2 if it leaves again."""
    out = []
    for name, (_, _, seq, _) in matched().items():
        for first, n in inside(G, seq):
            out.append((seq[first : first + n], name, first, int(first > 0) + 2 * int(first + n < len(seq))))
    return out


def curves(G):
    """Turns that only buses make: pairs of lanes without a link of the network."""
    return sorted({(a, b) for way, *_ in lines(G) for a, b in zip(way[:-1], way[1:]) if not linked(a, b)})


TROLLEY = 4


def mall(p):
    """Main Street between the two ends of the car traffic belongs to walkers and the trolley. The bus that stands in for it
    drives over the track on its right-hand side: points of that track beside the line `p`, or None anywhere else."""
    c = net().c
    first = np.r_[0, np.cumsum(c["track.points"])].astype(int)
    line, best = shapely.LineString(p), None
    for i in np.flatnonzero(c["track.kind"] == TROLLEY):
        a, b = first[i], first[i + 1]
        q = np.c_[c["rail.x"][a:b], c["rail.y"][a:b], c["rail.h"][a:b]]
        if b - a < 2 or np.median(shapely.distance(shapely.LineString(q[:, :2]), shapely.points(p))) > 6:
            continue
        along = shapely.line_locate_point(line, shapely.points(q[:, :2]))
        q, along = q[(along > 1) & (along < line.length - 1)], along[(along > 1) & (along < line.length - 1)]
        if len(q) < 2:
            continue
        q = q[np.argsort(along)]
        x, m = q[len(q) // 2, :2], np.sort(along)[len(q) // 2]
        u = shapely.get_coordinates(shapely.line_interpolate_point(line, [m - 5, m + 5]))
        d, v = u[1] - u[0], x - u.mean(0)
        right = v[0] * d[1] - v[1] * d[0]
        if best is None or right > best[0]:
            best = (right, q)
    return None if best is None else best[1]


#: The feed cuts what the signs on the buses show
HEADS = {
    "AIRWAYS TRANSIT": "Airways Transit Center", "AMERICAN WAY TR": "American Way Transit Center", "CENTRAL STATION": "Central Station",
    "MEMPHIS INTERNA": "Memphis International Airport", "METHODIST HOSPI": "Methodist Hospital", "RIVERDAL @ WINCH": "Riverdale at Winchester",
    "SWTCC": "Southwest Tennessee College", "WILLIAM HUDSON": "Hudson Transit Center", "WOLFCHASE GALLE": "Wolfchase Galleria", "IRS": "IRS",
    "CENTRAL AVE @ U-M CROSSWALK": "University of Memphis", "HUMPHREYS BLD @ WALNUT GROVE R": "Humphreys at Walnut Grove", "YALE RD @ AUSTIN PEAY HW": "Yale at Austin Peay",
}
SHORT = dict(
    RD="Road", AVE="Avenue", AVW="Avenue", BLVD="Boulevard", BLD="Boulevard", DR="Drive", LN="Lane", PL="Place", PKWY="Parkway", PKY="Parkway", HWY="Highway", HW="Highway",
    CV="Cove", CT="Court", CIR="Circle", EXT="Extended", MT="Mt.", JR="Jr.", MKTPL="Marketplace", MLK="M.L. King", GE="G.E.", AW="A.W.", IRS="IRS", IKEA="IKEA", US="US", TN="TN",
    N="North", S="South", E="East", W="West", NGRAHAM="North Graham", NWILLETT="North Willett", EGEORGIA="East Georgia",
    # Slips of the feed
    MADISION="Madison", BULTER="Butler", HARRISION="Harrison", LARMA="Lamar", DRIVEIVE="Drive", STREETREET="Street", WHITINEY="Whitney", MOUTAIN="Mountain",
    KIMBLL="Kimball", SOMERILLE="Somerville", CFAFT="Craft", STANDRIGE="Standridge", WILLET="Willett", RIVERDAL="Riverdale", BRANTLY="Brantley", PROTIA="Portia",
)
WAYS = {"ROAD", "AVENUE", "STREET", "DRIVE", "BOULEVARD", "PARKWAY", "LANE", "PLACE", "CIRCLE", "COVE", "HIGHWAY", "WAY"}


def spoken(text):
    """A name of the feed as a person would write it: "3RD ST @ MCLEMORE AVE" is 3rd Street at McLemore Avenue."""
    parts = []
    for part in text.replace("@", " at ").replace(" AT ", " at ").split(" at "):
        words = part.replace("/", " / ").upper().split()
        out = []
        for i, w in enumerate(words):
            if w == "ST":
                w = "Street" if i and (i == len(words) - 1 or words[i + 1] in ("EXT", "N", "S", "E", "W", "/")) else "St."
            elif w == "DR" and i == 0:
                w = "Dr."
            elif w in "NSEW" and i == len(words) - 1 and i > 0 and words[i - 1] in WAYS:
                w = SHORT[w]
            elif w in SHORT:
                w = SHORT[w]
            elif w[0].isdigit():
                w = w.lower()
            elif w.startswith("MC") and len(w) > 4:
                w = "Mc" + w[2:].capitalize()
            else:
                w = "-".join(x.capitalize() for x in w.split("-"))
            out.append(w)
        parts.append(" ".join(out))
    return " at ".join(x for x in parts if x)


def main(path):
    from traffic_net import columns

    F, M, G = feed(), matched(), traffic_routes.graph()
    info, _ = columns(path.parent / "routes.bin")
    assert info["network"] == G.N.fingerprint(), "build routes first"
    # Counted from the first way of a bus, so that new routes of cars change nothing here
    number = {(name, first): k for k, (_, name, first, _) in enumerate(lines(G))}
    shapes = list(M)
    names, known = [], {}

    def name(text):
        text = " ".join(text.split())
        if text not in known:
            known[text] = len(names)
            names.append(text)
        return known[text]

    ground = Raster("ground/r1_4m.tif", keep=60)
    c = {k: [] for k in "shape.items item free.points free.x free.y free.h shape.runs run.route run.first run.count".split()}
    for k in shapes:
        _, P, seq, _ = M[k]
        c["shape.items"].append(len(seq))
        for x in seq:
            c["item"].append(0 if isinstance(x, list) else x + 1)
            if isinstance(x, list):
                p = P[max(x[0] - 1, 0) : x[1] + 2]
                p = shapely.get_coordinates(shapely.simplify(shapely.LineString(p if len(p) > 1 else np.repeat(p, 2, 0)), 0.8))
                track = mall(p) if x[1] - x[0] > 5 else None
                h = np.nan_to_num(ground(p[:, 0], p[:, 1]) - 56.092) if track is None else track[:, 2]
                p = p if track is None else track
                c["free.points"].append(len(p)), c["free.x"].extend(p[:, 0]), c["free.y"].extend(p[:, 1]), c["free.h"].extend(h)
        runs = [(first, n) for first, n in inside(G, seq)]
        c["shape.runs"].append(len(runs))
        for first, n in runs:
            c["run.route"].append(number[(k, first)]), c["run.first"].append(first), c["run.count"].append(n)

    p = {k: [] for k in "pattern.line pattern.shape pattern.head pattern.stops stop.name stop.item stop.at stop.time".split()}
    order = {r["id"]: i for i, r in enumerate(F["routes"])}
    for q in F["patterns"]:
        s, _, _, where = M[q["shape"]]
        p["pattern.line"].append(order[q["route"]]), p["pattern.shape"].append(shapes.index(q["shape"]))
        p["pattern.head"].append(name(HEADS.get(q["headsign"].strip()) or spoken(q["headsign"])))
        # The feed measures along its own points, a little longer or shorter than the sampled line
        at = np.array(q["dist_m"], float)
        i = np.clip(np.searchsorted(s, at), 0, len(s) - 1)
        p["pattern.stops"].append(len(at))
        for stop, k, m, t in zip(q["stops"], i, at, q["arr_s"]):
            item, metre = where[k]
            p["stop.name"].append(name(spoken(F["stops"][stop]["name"]))), p["stop.item"].append(item)
            p["stop.at"].append(max(metre - (s[k] - m), 0)), p["stop.time"].append(t)
    t = [(d, *x[:2], x[2]) for d, day in enumerate(DAYS) for x in F["trips"][day]]
    write_columns(path, dict(network=G.N.fingerprint(), lines=[[r["short"], r["name"]] for r in F["routes"]], names=names, valid=F["meta"]["valid"]), [
        *[(k, v, 0.1 if k in ("free.x", "free.y", "free.h") else 1) for k, v in c.items()],
        *[(k, v, 0.5 if k == "stop.at" else 1) for k, v in p.items()],
        ("trip.day", [x[0] for x in t], 1), ("trip.pattern", [x[1] for x in t], 1), ("trip.start", [x[2] for x in t], 1), ("trip.bus", [int("".join(ch for ch in str(x[3]) if ch.isdigit()) or 0) for x in t], 1),
    ])
    print(len(shapes), "shapes,", len(F["patterns"]), "patterns,", len(t), "trips,", len(number), "ways through downtown")
