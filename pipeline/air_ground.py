"""What happens on the ground at Memphis between a recorded landing and the recorded take-off.

Aircraft report too rarely while taxiing for a replay, so this part is computed and labelled as simulated: every
aircraft gets a stand that fits, a route over the real taxi lines, and moves along it second by second, keeping its
distance, holding short of runways in use and queueing for its recorded take-off.
"""

from collections import defaultdict
from math import atan, atan2, cos, exp, hypot, pi, sin, sqrt, tan

import numpy as np
from numba import njit

from air_places import AHEAD, MORE_STANDS

STEP = 4.0
FAR = 1e9
# Metres: nose to main gear, wheelbase, length, half span of the models.
SHAPE = {
    "b763": (27.31, 22.76, 54.9, 23.8), "b752": (24.18, 18.29, 47.3, 19.0), "b77l": (31.78, 25.89, 63.7, 32.4), "a306": (25.27, 18.6, 54.1, 22.4), "md11": (33.1, 24.6, 61.6, 26.0),
    "at72": (12.6, 10.8, 27.2, 13.5), "c408": (8.0, 6.2, 16.8, 11.0), "c208": (4.9, 3.5, 12.7, 7.9), "b738": (19.69, 15.6, 39.5, 17.9), "a320": (17.71, 12.64, 37.6, 17.9),
    "b712": (19.9, 17.6, 37.8, 14.2), "e75l": (15.53, 11.4, 31.7, 14.3), "crj9": (19.5, 17.3, 36.2, 12.4), "b744": (33.35, 25.6, 70.7, 32.2), "c17": (22.13, 18.78, 53.0, 25.9),
    "c680": (9.5, 8.4, 21.0, 10.5), "b350": (5.6, 4.6, 14.2, 8.8), "c172": (2.4, 1.7, 8.3, 5.5), "pa28": (2.6, 1.9, 7.3, 5.0), "be58": (3.4, 2.7, 9.1, 5.8), "ec30": (5.0, 4.0, 10.7, 5.3),
}
FITS = {
    "b752": ("757", "767", "MD11"), "b763": ("767", "MD11", "777"), "a306": ("767", "MD11", "777"), "md11": ("MD11", "777"), "b77l": ("777", "MD11"), "b744": ("777", "MD11"),
    "at72": ("ATR", "757"), "c408": ("C208", "ATR", "757"), "c208": ("C208", "ATR", "757"),
}
# Stands read from the June 2025 aerial photograph: position of the aircraft and the point where it leaves the taxi line.
OTHER_STANDS = {
    "S1": ((7138, -10025), (7138, -9975)), "S2": ((7166, -10029), (7164, -9972)), "S3": ((7111, -10023), (7111, -9979)), "S4": ((7194, -10029), (7194, -9977)),
    "S5": ((7084, -10026), (7084, -9984)), "S6": ((7250, -10028), (7250, -9988.6)), "S7": ((7222, -10028), (7222, -9986.4)), "S8": ((7057, -10026), (7057, -9984)),
    "A1": ((8374, -9980), (8374, -9932)), "A2": ((8399, -9980), (8399, -9932)), "A3": ((8374, -9899), (8374, -9932)), "A4": ((8399, -9899), (8399, -9932)),
    "A5": ((8424, -9899), (8424, -9932)), "A6": ((8343, -10030), (8311, -9959)), "A7": ((8326, -9900), (8326, -9947)), "A8": ((8350, -9899), (8350, -9936)),
    # The south cargo ramp: two rows, nose out, on the painted lines.
    "U1": ((8274.3, -10456), (8287.7, -10519)), "U2": ((8338.5, -10461), (8347.6, -10503.6)), "U3": ((8305, -10584), (8288.8, -10518.9)), "U4": ((8376.3, -10568.7), (8360.4, -10500.7)),
    # The Guard's jets stand on painted lines across their ramp and leave straight ahead, over the third point.
    "G1": ((8440, -13104.2), (8501, -13103), (8375, -13105)), "G2": ((8440, -13018.8), (8500, -13018), (8374, -13020)), "G3": ((8440, -13185.3), (8503, -13184), (8377, -13187)),
    **{name: (spot, lane, AHEAD[name]) if name in AHEAD else (spot, lane) for name, (_, spot, lane) in MORE_STANDS.items()},
}


def spot_of(stand):
    if stand[0] == "B":
        return "gate"
    return {"S": "private", "A": "private", "U": "cargo", "G": "guard", "R": "gate"}.get(stand[0], "hub") if stand in OTHER_STANDS else "hub"


def pool_of(f):
    if f["fedex"]:
        return "hub"
    if f["cls"] == "mil":
        return "guard"
    if f["op"] in ("UPS", "CKS", "TSU", "ABX", "GTI", "ATN"):
        return "cargo"
    return "gate" if f["op"] else "private"


def resample(p, step=STEP):
    p = np.asarray(p, float)
    keep = np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 1e-6]
    p = p[keep]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(2, int(round(d[-1] / step)) + 1)
    s = np.linspace(0, d[-1], n)
    return np.c_[np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], d[-1]


def rounded(line, reach=4):
    """Turns corners of the network into the wide curves that are painted on taxiways; both ends stay where they are."""
    i = np.arange(len(line))
    k = np.minimum(reach, np.minimum(i, len(line) - 1 - i))
    for _ in range(2):
        c = np.r_[np.zeros((1, 2)), np.cumsum(line, 0)]
        line = (c[i + k + 1] - c[i - k]) / (2 * k + 1)[:, None]
    return line


def followed(line, wheelbase, heading0):
    """Main gear and heading when the nose wheel follows `line` (points STEP apart), as a towed bar does."""
    out, h = [], heading0
    for i, n in enumerate(line):
        if i:
            d = line[i] - line[i - 1]
            step = hypot(*d)
            if step > 1e-6:
                # The exact pull along a straight step: a plain one would swing about where the step is longer than the aircraft.
                way = atan2(d[0], d[1])
                off = atan2(sin(way - h), cos(way - h))
                h += off - 2 * atan(tan(min(max(off, -3.0), 3.0) / 2) * exp(-step / wheelbase))
        out.append((n[0] - wheelbase * sin(h), n[1] - wheelbase * cos(h), h))
    a = np.array(out)
    return a[:, :2], a[:, 2]


def joined(xy, start=None, end=None, over=30):
    """Lets a way begin and end exactly where the parts beside it do; the metre or two of difference melts away along it."""
    k = np.arange(len(xy))
    if start is not None:
        xy = xy + (np.asarray(start) - xy[0]) * np.clip(1 - k / over, 0, 1)[:, None]
    if end is not None:
        xy = xy + (np.asarray(end) - xy[-1]) * np.clip(1 - k[::-1] / over, 0, 1)[:, None]
    return xy


def pushed(p, start=0, reach=5):
    """Main gear and heading of an aircraft that a tug pushes along `p`, tail first, leaving out the first `start` points."""
    line = rounded(resample(p)[0], reach)
    start = max(0, min(start, len(line) - 3))
    return line[start:], np.unwrap(np.arctan2(*np.gradient(line, axis=0).T) + pi)[start:]


def bend(p, a, q, b, pull=1.1, n=81):
    """A smooth curve that leaves `p` in the direction `a` and reaches `q` in the direction `b`."""
    u = np.linspace(0, 1, n)[:, None]
    reach = pull * hypot(*(q - p))
    return (2 * u**3 - 3 * u**2 + 1) * p + (3 * u**2 - 2 * u**3) * q + reach * ((u**3 - 2 * u**2 + u) * a + (u**3 - u**2) * b)


def onward(p, begins, course, wheelbase=0.0, reach=38):
    """The line `p` as somebody takes it who stands at `begins` and looks along `course`.

    Straight ahead until the main gear stands where the nose wheel was, then over to the painted line.
    """
    fore = np.array([sin(course), cos(course)])
    tip = begins + fore * wheelbase
    away = np.hypot(*(p - tip).T)
    there = (away > reach) & ((p - tip) @ fore > 0)
    j = int(np.argmax(there if there.any() else away > reach))
    j = min(max(j, 1), len(p) - 2)
    d = p[j + 1] - p[j - 1]
    return np.r_[[begins], bend(tip, fore, p[j], d / hypot(*d)), p[j + 1:]]


def turned(heading, start, over=8):
    """Lets the headings of a part begin where the part before it ended; what is left of the difference melts away."""
    miss = start - heading[0]
    return heading + atan2(sin(miss), cos(miss)) * np.clip(1 - np.arange(len(heading)) / over, 0, 1)


def settled(xy, heading, goal, course, wheelbase):
    """Takes the last bend the way pilots do: the nose goes wide, so that the main gear ends on the line and straight.

    Where the taxi line leaves too little room behind the bend, a towed nose wheel would leave the aircraft askew.
    """
    miss = goal - xy[-1]
    lean = heading[-1] - course
    if hypot(*miss) < 0.5 and abs(atan2(sin(lean), cos(lean))) < 0.012:
        return xy, heading
    best = None
    for back in range(5, min(46, len(xy) - 2), 2):
        i = len(xy) - 1 - back
        a, b = (np.array([sin(h), cos(h)]) for h in (heading[i], course))
        for pull in (0.8, 1.05, 1.3, 1.6):
            c = bend(xy[i], a, goal, b, pull)
            d = np.diff(c, axis=0)
            step = np.hypot(*d.T)
            h = np.unwrap(np.arctan2(*d.T))
            tight = float(np.abs(np.diff(h) / np.maximum((step[1:] + step[:-1]) / 2, 1e-3)).max())
            away = float(np.sqrt(((c[::4, None] - xy[None, i:]) ** 2).sum(2).min(1)).max())
            cost = 60 * max(0.0, tight * wheelbase - 0.75) + 6 * tight * wheelbase + away + 0.03 * back
            if best is None or cost < best[0]:
                best = (cost, i, c)
    _, i, c = best
    line, _ = resample(c)
    h = np.unwrap(np.r_[heading[i], np.arctan2(*np.gradient(line, axis=0).T)[1:-1], course])
    return np.r_[xy[:i], line], np.unwrap(np.r_[heading[:i], h])


def limits(xy, heading, top, slow=2.2, swing=0.125):
    """Speed the bends allow, looking a little ahead so that braking is gentle."""
    turn = np.abs(np.gradient(np.unwrap(heading))) / STEP
    turn = np.maximum(turn, 1e-5)
    # No faster round a bend than passengers and cargo like it, and never more than seven degrees a second.
    v = np.minimum(top, np.minimum(np.sqrt(0.6 / turn), swing / turn))
    return np.maximum(v, min(slow, top))


def eased(v, start, end, up=0.45, down=0.55):
    """Caps speeds so that they can be reached and left with believable acceleration."""
    v = v.copy()
    if start is not None:
        v[0] = min(v[0], start) if start < v[0] else start
    if end is not None:
        v[-1] = end
    for i in range(1, len(v)):
        v[i] = min(v[i], (v[i - 1] ** 2 + 2 * up * STEP) ** 0.5)
    for i in range(len(v) - 2, -1, -1):
        v[i] = min(v[i], (v[i + 1] ** 2 + 2 * down * STEP) ** 0.5)
    return v


class Mover:
    """One aircraft on its way over the airport: its parts, when it sets off, runways crossed and where it must hold."""

    def __init__(self, key, model, parts, start, cross, hold=None):
        self.key, self.model, self.parts, self.start, self.cross, self.hold = key, model, parts, start, cross, hold
        self.log, self.done, self.roll = [], False, None


class Part:
    def __init__(self, xy, heading, cap, v0=0.0, end=None, dwell=0.0, backwards=False):
        self.xy, self.heading, self.cap, self.v0 = xy, heading, cap, v0
        self.end = (len(xy) - 1) * STEP if end is None else end
        self.dwell, self.backwards = dwell, backwards


def stand_spots(ways):
    out = {}
    for name in ways.stands:
        at, _, lane = ways._stand(name)
        out[name] = (at, atan2(at[0] - lane[0], at[1] - lane[1]) if name not in ways.front else atan2(lane[0] - at[0], lane[1] - at[1]))
    return out


def straight(a, h, m):
    n = max(2, int(m / STEP) + 1)
    d = np.arange(n) * STEP
    return np.c_[a[0] + np.sin(h) * d, a[1] + np.cos(h) * d]


def arrival(ways, spots, f, stand, frame):
    """The way from touchdown to a stand, starting on the runway centre line."""
    nose, base, long, _ = SHAPE[f["model"]]
    along, v = f["stop_along"], f["stop_speed"]
    # Metres needed to brake for a turn-off.
    room = max(v * v - 441, 0) / 3 + max(min(v, 21) ** 2 - 100, 0) / 2.8 + 25
    exits = [e for e in ways.exits(f["rw"]) if e[1] > along + room] or ways.exits(f["rw"])[-1:]
    for node, d in exits[:5]:
        legs = ways.arrive(f["rw"], stand, node)
        if legs and sum(len(p) for p, _ in legs) * STEP < 9000:
            break
    else:
        return None
    h = ways.heading(f["rw"])
    x0, y0 = frame["at"]
    short = min(38, 10 + 1.6 * base)
    first = np.array([(x0 + sin(h) * a + cos(h) * f["stop_across"], y0 + cos(h) * a - sin(h) * f["stop_across"]) for a in np.arange(along, max(d - 120, along + 1), STEP)])
    parts = []
    for i, (p, way) in enumerate(legs):
        p = np.array(p)
        if i == 0:
            # Only the start of the route is behind the last recorded point. The stand may well lie closer to the threshold.
            ahead = int(np.argmax(np.hypot(p[:, 0] - x0, p[:, 1] - y0) > along))
            p = np.r_[first, p[ahead:]] if len(first) else p
            a = p[-1] - p[-2]
            hs = atan2(a[0], a[1])
            last = len(legs) == 1
            reach = base + (nose - long / 2 if last else 0) * -1 + 2
            p = np.r_[p, straight(p[-1], hs, max(reach, 0) + 40)[1:]]
            line = rounded(resample(p)[0])
            xy, hd = followed(line, base, h)
            # The nose wheel starts a wheelbase ahead of the main gear.
            skip = int(round(base / STEP))
            xy, hd, line = xy[skip:], hd[skip:], line[skip:]
            goal = np.array(spots[stand][0]) if last else np.array(legs[1][0][0])
            hg = spots[stand][1] if last else hs
            goal = goal - np.array([sin(hg), cos(hg)]) * (nose - long / 2 if last else 0)
            k = int(np.argmin(np.hypot(*(xy - goal).T)[len(xy) // 2:])) + len(xy) // 2
            xy, hd = joined(xy[: k + 1], first[0] if len(first) else None), hd[: k + 1]
            if last:
                xy, hd = settled(xy, hd, goal, hg, base)
            cap = limits(xy, hd, 12.4)
            s = np.arange(len(xy)) * STEP
            left = s[-1] - s
            cap = np.minimum(cap, np.where(left < 30, 1.6, np.where(left < 95, 3.4, np.where(left < 260, 6.5, 99))))
            cap = eased(cap, None, 0.3)
            # Still on the runway it rolls at some forty knots and brakes harder for the turn-off.
            off = min(int(max(0, d - along - 40) / STEP), len(cap) - 1)
            cap[:off] = np.minimum(21.0, np.sqrt(cap[off] ** 2 + 2 * 1.4 * STEP * np.arange(off, 0, -1)))
            parts.append(Part(xy, hd, cap, v0=v))
        else:
            # Tail first onto a stand that is left forwards, once a tug has taken hold.
            parts[-1].dwell = 60
            xy, hd = pushed(onward(p, parts[-1].xy[-1], parts[-1].heading[-1] + pi, 0.0, short), 0, 5 if base > 7 else 2)
            hd = turned(hd, parts[-1].heading[-1])
            at, hg = np.array(spots[stand][0]), spots[stand][1]
            at = at - np.array([sin(hg), cos(hg)]) * (nose - long / 2)
            xy, hd = settled(joined(xy, parts[-1].xy[-1]), hd - pi, at, hg - pi, base)
            hd = hd + pi
            parts.append(Part(xy, hd, limits(xy, hd, 1.3, 0.25, 0.07), backwards=True))
    return parts, d


def departure(ways, spots, f, stand, frame):
    """The way from a stand to the point where the recorded take-off run begins."""
    nose, base, long, _ = SHAPE[f["model"]]
    legs = ways.depart(stand, f["rw"])
    if not legs:
        return None
    h = ways.heading(f["rw"])
    x0, y0 = frame["at"]
    at, hd0 = spots[stand]
    c = nose - long / 2
    # Small aircraft turn onto the line sooner than large ones.
    short = min(38, 10 + 1.6 * base)
    parts = []
    for i, (p, way) in enumerate(legs):
        p = np.array(p)
        if way < 0:
            line, hd = pushed(p, int(round(c / STEP)), 5 if base > 7 else 2)
            hd = turned(hd, hd0)
            line = line + (np.array(at) - np.array([sin(hd0), cos(hd0)]) * c - line[0]) * np.linspace(1, 0, len(line))[:, None]
            parts.append(Part(line, hd, eased(limits(line, hd, 1.35, 0.25, 0.07), 0.2, 0.2, 0.12, 0.2), dwell=135, backwards=True))
        else:
            along = np.array([(q[0] - x0) * sin(h) + (q[1] - y0) * cos(h) for q in p])
            across = np.array([(q[0] - x0) * cos(h) - (q[1] - y0) * sin(h) for q in p])
            on = (np.abs(across) < 4) & (np.arange(len(p)) > len(p) - 60)
            k = int(np.argmax(on)) if on.any() else len(p) - 1
            begin = max(f["roll_along"], along[k] + 45)
            p = np.r_[p[: k + 1], [(x0 + sin(h) * a, y0 + cos(h) * a) for a in np.arange(along[k] + STEP, begin + base + 30, STEP)]]
            if i:
                start_h, begins = parts[-1].heading[-1], parts[-1].xy[-1]
                p = onward(p, begins, start_h, base, short)
            else:
                start_h = hd0
                begins = np.array(at) - np.array([sin(hd0), cos(hd0)]) * c
                p = onward(p, begins, start_h, base)
            line = rounded(resample(p)[0])
            xy, hd = followed(line, base, start_h)
            skip = int(round(base / STEP))
            xy, hd = xy[skip:], hd[skip:]
            goal = np.array([x0 + sin(h) * begin, y0 + cos(h) * begin])
            e = int(np.argmin(np.hypot(*(xy - goal).T)[len(xy) // 2:])) + len(xy) // 2
            xy, hd = joined(xy[: e + 1], begins, goal), turned(hd[: e + 1], start_h)
            xy, hd = settled(xy, hd, goal, h, base)
            cap = eased(np.minimum(limits(xy, hd, 11.8), 99), 0.4, 0.3)
            # Where the way crosses the edge of the runway it waits for the runway to be free.
            across = np.abs((xy[:, 0] - x0) * cos(h) - (xy[:, 1] - y0) * sin(h))
            off = np.nonzero(across > 92 + base)[0]
            hold = (off[-1] if len(off) else 0) * STEP
            parts.append(Part(xy, hd, cap))
            return parts, hold, begin
    return None


def crossings(parts, ways, own):
    """Runways crossed on the way: (part, metres along it, runway pair)."""
    out = []
    for pi_, part in enumerate(parts):
        for name in ("09", "18C", "18L", "18R"):
            x0, y0, x1, y1 = ways.runways[name]["line"]
            long = hypot(x1 - x0, y1 - y0)
            ux, uy = (x1 - x0) / long, (y1 - y0) / long
            a = (part.xy[:, 0] - x0) * ux + (part.xy[:, 1] - y0) * uy
            c = (part.xy[:, 0] - x0) * uy - (part.xy[:, 1] - y0) * ux
            for i in np.nonzero((c[1:] * c[:-1] < 0) & (a[1:] > -20) & (a[1:] < long + 20))[0]:
                if name not in own:
                    out.append((pi_, i * STEP, name))
    return out


PAIR = {"36R": "18L", "36C": "18C", "36L": "18R", "27": "09"}


def use_of_runways(flights):
    busy = defaultdict(list)
    for f in flights:
        name = PAIR.get(f["rw"], f["rw"])
        busy[name].append((f["ev"] - 75, f["ev"] + 28) if f["arrives"] else (f["roll"] - 8, f["ev"] + 6))
    return {k: sorted(v) for k, v in busy.items()}


@njit(cache=True)
def _drive(start, v0, off, xy, head, cap, end, dwell, back, cross, busy_at, busy, hold_s, hold_t, dims, near, at0, many, place, out_s, out_p):
    """Drives one aircraft second by second among others whose ways are already fixed.

    Brakes for whoever will be in the way when it gets there. Returns seconds taken, seconds too close to somebody and
    whether it arrived; progress and part go to `out_s` and `out_p`.
    """
    parts = len(end)
    p, s, v, t, wait, close = 0, 0.0, v0, start, start, 0
    mine = np.zeros((3, 2))
    k = 0
    while k < len(out_s) - 1:
        out_s[k], out_p[k] = s, p
        lo, hi = off[p], off[p + 1]
        here = min(int(s / STEP) + lo, hi - 1)
        # Too close to anyone now? Discs at the nose, the wings and the tail stand for the outline.
        fx, fy = sin(head[here]), cos(head[here])
        for d, e in enumerate((dims[0] - 0.25 * dims[3], 0.0, -(dims[2] - dims[0] - 0.4 * dims[3]))):
            mine[d, 0], mine[d, 1] = xy[here, 0] + fx * e, xy[here, 1] + fy * e
        for j in near:
            q = int(t - at0[j])
            if q < 0 or q >= many[j]:
                continue
            ox, oy = place[j, q, 0], place[j, q, 1]
            if abs(ox - xy[here, 0]) > 150 or abs(oy - xy[here, 1]) > 150:
                continue
            gx, gy = sin(place[j, q, 2]), cos(place[j, q, 2])
            h0, h1, h2 = place[j, -1, 0], place[j, -1, 1], place[j, -1, 2]
            hit = False
            for d in range(3):
                r1 = dims[3] * (0.3 if d == 0 else 0.92 if d == 1 else 0.42)
                for e, r2 in ((h0 - 0.25 * h2, 0.3 * h2), (0.0, 0.92 * h2), (-(h1 - h0 - 0.4 * h2), 0.42 * h2)):
                    if hypot(ox + gx * e - mine[d, 0], oy + gy * e - mine[d, 1]) < r1 + r2:
                        hit = True
            if hit:
                close += 1
        if p == parts - 1 and s >= end[p] - 0.6:
            return k, close, True
        t += 1
        k += 1
        if t <= wait:
            v = 0.0
            continue
        stop = end[p]
        for c in range(len(cross)):
            line = cross[c, 1] - 85
            if int(cross[c, 0]) == p and line > s - 6 and line < stop:
                when = t + max(0.0, line - s) / 8
                r = int(cross[c, 2])
                free = when
                for q in range(busy_at[r], busy_at[r + 1]):
                    if busy[q, 1] < free:
                        continue
                    if busy[q, 0] > free + 26:
                        break
                    free = busy[q, 1]
                if free > when + 1:
                    stop = max(line, s)
        if hold_s >= 0 and p == parts - 1 and s <= hold_s + 1 and t < hold_t:
            stop = min(stop, hold_s)
        if back[p] == 0:
            reach = 70 + v * v / 1.2
            for i in range(here, min(here + int(reach / STEP) + 2, hi)):
                ahead = (i - here) * STEP
                if s + ahead - dims[2] * 0.62 >= stop:
                    break
                when = t + ahead / max(v, 3.5)
                for j in near:
                    q = int(when - at0[j])
                    if q < 0 or q >= many[j]:
                        continue
                    ox, oy = place[j, q, 0], place[j, q, 1]
                    if abs(ox - xy[i, 0]) > 110 or abs(oy - xy[i, 1]) > 110:
                        continue
                    gx, gy = sin(place[j, q, 2]), cos(place[j, q, 2])
                    h0, h1, h2 = place[j, -1, 0], place[j, -1, 1], place[j, -1, 2]
                    wide = max(17.0, 0.6 * (dims[3] + h2))
                    for e in (h0 - 4, 0.0, -(h1 - h0 - 6)):
                        dx, dy = ox + gx * e - xy[i, 0], oy + gy * e - xy[i, 1]
                        # Whoever comes from behind has to look out himself.
                        if dx * dx + dy * dy < wide * wide and dx * sin(head[i]) + dy * cos(head[i]) > -8:
                            stop = min(stop, max(s, s + ahead - dims[2] * 0.62))
                            break
        left = max(stop - s, 0.0)
        want = min(cap[here], cap[min(here + 1, hi - 1)] + 0.4, sqrt(left) + (0.05 if left > 0.5 else 0.0))
        v = min(v + 0.5, want) if want > v else max(want, v - 1.6)
        s = min(s + v, end[p])
        if s >= end[p] - 0.6 and p < parts - 1:
            out_s[k], out_p[k] = end[p], p
            wait = t + dwell[p]
            p += 1
            s = v = 0.0
    return k, close, False


class Yard:
    """Everyone whose way over the airport is settled, second by second."""

    LONG = 5400

    def __init__(self, busy, room):
        self.names = sorted(busy)
        self.busy_at = np.r_[0, np.cumsum([len(busy[k]) for k in self.names])]
        self.busy = np.concatenate([np.array(busy[k], float) for k in self.names])
        self.at0, self.many = np.zeros(room), np.zeros(room, np.int64)
        # The last slot of a row holds nose, length and half span.
        self.place = np.zeros((room, self.LONG + 1, 3), np.float32)
        self.n = 0

    def ready(self, m):
        """The arrays `_drive` wants, made once per aircraft."""
        ps = m.parts
        m.flat = (
            np.r_[0, np.cumsum([len(p.xy) for p in ps])], np.concatenate([p.xy for p in ps]).astype(float), np.concatenate([p.heading for p in ps]).astype(float),
            np.concatenate([p.cap for p in ps]).astype(float), np.array([float(p.end) for p in ps]), np.array([float(p.dwell) for p in ps]), np.array([int(p.backwards) for p in ps]),
            np.array([(c[0], c[1], self.names.index(c[2])) for c in m.cross if c[2] in self.names], float).reshape(-1, 3))

    def drive(self, m, start, hold_s=-1.0, hold_t=0.0):
        near = np.nonzero((self.at0[: self.n] < start + 2400) & (self.at0[: self.n] + self.many[: self.n] > start))[0]
        s, part = np.zeros(self.LONG), np.zeros(self.LONG, np.int64)
        n, close, done = _drive(float(start), float(m.parts[0].v0), *m.flat, self.busy_at, self.busy, float(hold_s), float(hold_t), np.array(SHAPE[m.model]), near, self.at0, self.many, self.place, s, part)
        return n, close, done, s[: n + 1], part[: n + 1]

    def settle(self, m, start, run):
        n, close, done, s, part = run
        off, xy, head = m.flat[:3]
        i = np.minimum(np.round(s / STEP).astype(int) + off[part], off[part + 1] - 1)
        j = self.n
        self.at0[j], self.many[j] = start, len(s)
        self.place[j, : len(s), :2], self.place[j, : len(s), 2] = xy[i], head[i]
        self.place[j, -1] = SHAPE[m.model][0], SHAPE[m.model][2], SHAPE[m.model][3]
        self.n += 1
        t = start + np.arange(len(s))
        m.log = [np.c_[t[part == k], s[part == k]] for k in range(len(m.parts))]
        m.log = [l if len(l) else np.array([[t[-1] + 1.0, 0.0]]) for l in m.log]
        m.start, m.close, m.done = start, close, done


def settle_all(yard, arrivals, departures, say):
    """Plans one aircraft after the other around those before it: landings first, then take-offs in recorded order."""
    for m in arrivals + departures:
        yard.ready(m)
    crowd, late = 0, 0
    for m in arrivals:
        best = None
        for wait in range(0, 361, 20):
            run = yard.drive(m, m.start, m.clear if wait else -1, m.start + 45 + wait)
            cost = run[1] + (0 if run[2] else 5000) + wait * 0.01
            if best is None or cost < best[0]:
                best = (cost, run)
            if run[2] and run[1] == 0:
                break
        yard.settle(m, m.start, best[1])
        crowd += best[1][1] > 0
    for m in departures:
        first = m.start
        best = None
        for go in range(70):
            # The wished moment first, then a little later or earlier in turn.
            start = first + (go + 1) // 2 * 15 * (1 if go % 2 else -1)
            run = yard.drive(m, start, *m.hold)
            over = start + run[0] - (m.roll - 2)
            cost = run[1] * 3 + max(over, 0) * 2 + (0 if run[2] else 5000) + go * 0.02
            if best is None or cost < best[0]:
                best = (cost, start, run, over)
            if cost < 2:
                break
        yard.settle(m, best[1], best[2])
        m.late = best[3]
        late += best[3] > 0
        crowd += best[2][1] > 0
    say(f"  {len(arrivals)} landings, {len(departures)} take-offs: {late} late, {crowd} come close to another")


def plan_stands(visits, spots, sizes, ramps, seed):
    """Gives every visit a stand that fits and is free, filling ramp after ramp as the hub does."""
    rng = np.random.default_rng(seed)
    pools = defaultdict(list)
    for name in spots:
        pools[spot_of(name)].append(name)
    order = {r: k for k, r in enumerate(rng.permutation(sorted(set(ramps.values()))))}
    taken = defaultdict(list)
    # The widest types choose first, whenever they come: few stands take them, and a small one would block it.
    for v in sorted(visits, key=lambda v: (-SHAPE[v["model"]][3], v["since"], v["key"])):
        fits = FITS.get(v["model"], ())
        best = None
        for name in pools[v["pool"]]:
            if any(a < v["until"] + 240 and b > v["since"] - 240 for a, b in taken[name]):
                continue
            size = MORE_STANDS[name][0] if name in MORE_STANDS else sizes.get(name)
            if v["pool"] == "hub":
                if size not in fits:
                    continue
                cost = 3.0 * fits.index(size) + 0.35 * order.get(ramps.get(name), 0) + 2.6 * rng.random()
                if name[0] == "M":
                    # By the maintenance hangars: for those that stay for days, and when the hub is full.
                    cost += -1.5 if v["until"] - v["since"] > 90000 else 5
            else:
                # A gate with a bridge first.
                cost = rng.random() + (name[0] == "R")
            if best is None or cost < best[0]:
                best = (cost, name)
        if best:
            v["stand"] = best[1]
            taken[best[1]].append((v["since"], v["until"]))
    return visits


def steady_slopes(t, v):
    """Slopes between samples: neighbouring differences weighted by distance, never overshooting."""
    d, h = np.diff(v) / np.maximum(np.diff(t), 1e-3), np.diff(t)
    m = np.r_[d[0], (d[:-1] * h[1:] + d[1:] * h[:-1]) / (h[:-1] + h[1:]), d[-1]] if len(d) > 1 else np.array([d[0], d[0]])
    for i, x in enumerate(d):
        if abs(x) <= 1e-4:
            m[i] = m[i + 1] = 0
        else:
            way = 1 if x > 0 else -1
            for k in (i, i + 1):
                m[k] = min(max(m[k] * way, 0), 3 * abs(x)) * way
    return m


def cubic(t, v, m, x):
    i = np.clip(np.searchsorted(t, x, side="right") - 1, 0, len(t) - 2)
    h = np.maximum(t[i + 1] - t[i], 1e-3)
    s = (x - t[i]) / h
    return (2 * s**3 - 3 * s**2 + 1) * v[i] + (s**3 - 2 * s**2 + s) * h * m[i] + (3 * s**2 - 2 * s**3) * v[i + 1] + (s**3 - s**2) * h * m[i + 1]


def progress_knots(t, s, tol=1.6):
    """Few samples of progress over time whose cubic stays within `tol` metres."""
    keep = [0, len(t) - 1]
    while len(keep) < len(t):
        k = np.array(keep)
        off = np.abs(cubic(t[k], s[k], steady_slopes(t[k], s[k]), t) - s) / tol
        off[k] = 0
        more = [a + int(np.argmax(off[a:b])) for a, b in zip(keep[:-1], keep[1:]) if b - a > 1 and off[a:b].max() > 1]
        if not more:
            break
        keep = sorted({*keep, *more})
    return np.array(keep)


def bent(s, x, y, course, at):
    """Points on the cubic through knots with given courses, and the course between them, as the browser draws a way."""
    i = np.clip(np.searchsorted(s, at, side="right") - 1, 0, len(s) - 2)
    h = np.maximum(s[i + 1] - s[i], 1e-3)
    u = (at - s[i]) / h
    a, b, c, d = 2 * u**3 - 3 * u**2 + 1, (u**3 - 2 * u**2 + u) * h, 3 * u**2 - 2 * u**3, (u**3 - u**2) * h
    px, py = (a * v[i] + b * t[i] + c * v[i + 1] + d * t[i + 1] for v, t in ((x, np.sin(course)), (y, np.cos(course))))
    return px, py, cubic(s, course, steady_slopes(s, course), at)


def way_knots(xy, heading, back, tol=0.3, lean=0.03):
    """Few knots (index, east, north, half degrees) that keep to the way within `tol` metres and `lean` radians.

    The course is kept and drawn by itself: taken from the rounded positions it would shiver in tight turns.
    """
    n = len(xy)
    s = np.arange(n) * STEP
    course = np.unwrap(heading) + (pi if back else 0)
    turn = np.round(np.degrees(course) * 2)
    q = np.round(xy * 5) / 5
    keep = [0, n - 1]
    while len(keep) < n:
        k = np.array(keep)
        px, py, h = bent(s[k], q[k, 0], q[k, 1], np.radians(turn[k] / 2), s)
        off = np.maximum(np.hypot(px - xy[:, 0], py - xy[:, 1]) / tol, np.abs(h - course) / lean)
        off[k] = 0
        more = [a + int(np.argmax(off[a:b])) for a, b in zip(keep[:-1], keep[1:]) if b - a > 1 and off[a:b].max() > 1]
        if not more:
            break
        keep = sorted({*keep, *more})
    k = np.array(keep)
    return np.c_[k, np.round(xy[k] * 5), turn[k]].astype(int)


def residuals(w):
    """What is left of each knot's position after the guess that the way bends evenly from the one before."""
    a = np.radians(w[:, 3] / 2)
    ds, da = np.diff(w[:, 0]) * STEP, np.diff(a)
    long = ds * (1 - da * da / 24) * 5
    mid = a[:-1] + da / 2
    guess = np.c_[np.floor(np.sin(mid) * long + 0.5), np.floor(np.cos(mid) * long + 0.5)].astype(int)
    return np.diff(w[:, 1:3], axis=0) - guess


def choreograph(flights, ways, sizes, ramps, seed, log=print):
    """Stands, routes and progress for every movement at Memphis. `flights` are the cleaned recordings."""
    spots = stand_spots(ways)
    frames = {r: {"at": tuple(w["line"][:2])} for r, w in ways.runways.items()}
    by_reg = defaultdict(list)
    for i, f in enumerate(flights):
        f["i"] = i
        if f["kind"] in "AD" and f["rw"]:
            by_reg[f["reg"] or f"?{i}"].append(f)
    visits = []
    for reg, fs in by_reg.items():
        fs.sort(key=lambda f: f["ev"])
        k = 0
        while k < len(fs):
            f = fs[k]
            v = dict(key=f["i"], model=f["model"], pool=pool_of(f), op=f["op"], arr=None, dep=None, since=-FAR, until=FAR)
            if f["arrives"]:
                v["arr"], v["since"] = f, f["ev"]
                if k + 1 < len(fs) and not fs[k + 1]["arrives"]:
                    v["dep"], v["until"] = fs[k + 1], fs[k + 1]["roll"]
                    k += 1
                elif not f["reg"]:
                    v["until"] = f["ev"] + 5400
            else:
                v["dep"], v["until"] = f, f["roll"]
                if not f["reg"]:
                    v["since"] = f["roll"] - 3600
            if v["until"] - v["since"] > 900:
                visits.append(v)
            k += 1
    plan_stands(visits, spots, sizes, ramps, seed)
    placed = [v for v in visits if v.get("stand")]
    log(f"  visits {len(visits)}, with a stand {len(placed)}")
    busy = use_of_runways([f for f in flights if f["kind"] in "AD" and f["rw"]])
    movers, info, held = [], {}, set()
    departures = defaultdict(list)
    for v in placed:
        if v["arr"]:
            f = v["arr"]
            got = arrival(ways, spots, f, v["stand"], frames[f["rw"]])
            if got:
                parts, d = got
                own = {PAIR.get(f["rw"], f["rw"])}
                m = Mover(("a", f["i"]), f["model"], parts, f["stop_t"], crossings(parts, ways, own))
                # Clear of the runway: where it may wait for others to pass.
                m.clear = float(max(0, d - f["stop_along"]) + 150)
                movers.append(m)
                info[m.key] = v
        if v["dep"]:
            f = v["dep"]
            got = departure(ways, spots, f, v["stand"], frames[f["rw"]])
            held.add(f["i"])
            if got:
                parts, hold, begin = got
                own = {PAIR.get(f["rw"], f["rw"])}
                f["begin_along"] = begin
                m = Mover(("d", f["i"]), f["model"], parts, 0, crossings(parts, ways, own), [hold, 0])
                movers.append(m)
                info[m.key] = v
                departures[own.pop()].append((f, m))
    # Take-offs nobody taxies out for still need the runway to themselves.
    for f in flights:
        if f["kind"] == "D" and f["rw"] and f["i"] not in held:
            departures[PAIR.get(f["rw"], f["rw"])].append((f, None))
    rng = np.random.default_rng(seed + 1)
    for q in departures.values():
        q.sort(key=lambda e: e[0]["roll"])
        before = -FAR
        for k, (f, m) in enumerate(q):
            if not m:
                before = f["roll"]
                continue
            drive = sum(STEP / max(c, 0.5) for p in m.parts for c in p.cap[: int(p.end / STEP) + 1]) + sum(p.dwell for p in m.parts[:-1])
            last = m.parts[-1]
            line_up = sum(STEP / max(c, 0.5) for c in last.cap[int(m.hold[0] / STEP):]) + 9
            m.hold[1] = min(max(before + 6, f["roll"] - line_up - 45 * rng.random() - 10), f["roll"] - line_up)
            # In the rush they line up nose to tail; at quiet hours nobody waits long.
            rush = sum(1 for g, _ in q[max(0, k - 12): k] if g["roll"] > f["roll"] - 720)
            m.start = round(m.hold[1] - 1.06 * (drive - line_up) - 30 - 70 * rng.random() - 42 * rush)
            m.roll = f["roll"]
            before = f["roll"]
    yard = Yard(busy, len(movers))
    landed = sorted((m for m in movers if m.key[0] == "a"), key=lambda m: m.start)
    settle_all(yard, landed, sorted((m for m in movers if m.key[0] == "d"), key=lambda m: m.roll), log)
    # The few that are still late hurry a little: the recorded take-off cannot wait.
    for m in movers:
        if m.key[0] != "d":
            continue
        if not m.done:
            m.log[-1] = np.r_[m.log[-1], [[m.log[-1][-1][0] + 60, m.parts[-1].end]]]
        over = m.log[-1][-1][0] - (m.roll - 2)
        if over > 0:
            t0 = m.log[-1][0][0]
            m.log[-1][:, 0] = t0 + (m.log[-1][:, 0] - t0) * (m.roll - 2 - t0) / max(m.log[-1][-1][0] - t0, 1)
    return placed, movers, info, spots
