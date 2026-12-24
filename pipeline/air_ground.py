"""What happens on the ground at Memphis between a recorded landing and the recorded take-off.

Aircraft report too rarely while taxiing for a replay, so this part is computed and labelled as simulated: every
aircraft gets a stand that fits, a route over the real taxi lines, and moves along it second by second, keeping its
distance, holding short of runways in use and queueing for its recorded take-off.
"""

from collections import defaultdict
from math import atan2, cos, hypot, pi, sin, sqrt

import numpy as np
from numba import njit

STEP = 4.0
FAR = 1e9
# Metres: nose to main gear, wheelbase, length, half span of the models.
SHAPE = {
    "b763": (28.4, 22.8, 55.0, 23.8), "b752": (24.0, 18.3, 47.3, 19.0), "b77l": (33.4, 25.9, 63.7, 32.4), "a306": (26.3, 18.6, 54.1, 22.4), "md11": (34.3, 24.6, 61.6, 26.0),
    "at72": (12.6, 10.8, 27.2, 13.5), "c408": (8.0, 6.2, 16.8, 11.0), "c208": (4.9, 3.5, 12.7, 7.9), "b738": (19.6, 15.6, 39.5, 17.9), "a320": (17.7, 12.6, 37.6, 17.9),
    "b712": (20.2, 17.6, 37.8, 14.2), "e75l": (14.6, 11.4, 31.7, 14.3), "crj9": (20.5, 17.3, 36.2, 12.4), "b744": (32.0, 25.6, 70.7, 30.0), "c17": (22.5, 18.8, 53.0, 25.9),
    "c680": (9.5, 8.4, 21.0, 10.5), "b350": (5.6, 4.6, 14.2, 8.8), "c172": (2.4, 1.7, 8.3, 5.5), "pa28": (2.6, 1.9, 7.3, 5.0), "be58": (3.4, 2.7, 9.1, 5.8), "ec30": (5.0, 4.0, 10.7, 5.3),
}
FITS = {
    "b752": ("757", "767", "MD11"), "b763": ("767", "MD11", "777"), "a306": ("767", "MD11", "777"), "md11": ("MD11", "777"), "b77l": ("777", "MD11"), "b744": ("777", "MD11"),
    "at72": ("ATR", "757"), "c408": ("ATR", "757"), "c208": ("ATR", "757"),
}
# Stands read from the June 2025 aerial photograph: position of the aircraft and the point where it leaves the taxi line.
OTHER_STANDS = {
    "S1": ((7147, -10026), (7164, -9972)), "S2": ((7181, -10032), (7172, -9973)), "S3": ((7118, -10030), (7164, -9972)), "S4": ((7210, -10030), (7172, -9973)),
    "S5": ((7090, -10026), (7164, -9972)), "S6": ((7162, -10042), (7168, -9973)), "S7": ((7236, -10014), (7172, -9973)), "S8": ((7064, -10020), (7164, -9972)),
    "A1": ((8349, -9994), (8311, -9959)), "A2": ((8374, -9990), (8406, -9956)), "A3": ((8400, -9915), (8406, -9956)), "A4": ((8374, -9915), (8406, -9956)),
    "A5": ((8432, -9912), (8406, -9956)), "A6": ((8470, -9915), (8488, -9959)), "A7": ((8330, -9915), (8311, -9959)), "A8": ((8352, -9912), (8311, -9959)),
    "U1": ((8276, -10458), (8200, -10540)), "U2": ((8330, -10478), (8200, -10540)), "U3": ((8330, -10548), (8200, -10540)),
    "G1": ((8452, -13103), (8501, -13103)), "G2": ((8456, -13040), (8501, -13103)), "G3": ((8456, -13170), (8501, -13103)),
}


def spot_of(stand):
    if stand[0] == "B":
        return "gate"
    return {"S": "private", "A": "private", "U": "cargo", "G": "guard"}.get(stand[0]) if stand in OTHER_STANDS else "hub"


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


def followed(line, wheelbase, heading0):
    """Main gear and heading when the nose wheel follows `line` (points STEP apart), as a towed bar does."""
    out, h = [], heading0
    for i, n in enumerate(line):
        if i:
            d = line[i] - line[i - 1]
            step = hypot(*d)
            if step > 1e-6:
                h += sin(atan2(d[0], d[1]) - h) * step / wheelbase
        out.append((n[0] - wheelbase * sin(h), n[1] - wheelbase * cos(h), h))
    a = np.array(out)
    return a[:, :2], a[:, 2]


def limits(xy, heading, top):
    """Speed the bends allow, looking a little ahead so that braking is gentle."""
    turn = np.abs(np.gradient(np.unwrap(heading))) / STEP
    v = np.minimum(top, np.sqrt(0.55 / np.maximum(turn, 1e-5)))
    return np.maximum(v, 3.6)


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
    room = v * v / (2 * 0.9) + 25
    exits = [e for e in ways.exits(f["rw"]) if e[1] > along + min(room, 190)] or ways.exits(f["rw"])[-1:]
    for node, d in exits[:5]:
        legs = ways.arrive(f["rw"], stand, node)
        if legs and sum(len(p) for p, _ in legs) * STEP < 9000:
            break
    else:
        return None
    h = ways.heading(f["rw"])
    x0, y0 = frame["at"]
    first = np.array([(x0 + sin(h) * a + cos(h) * f["stop_across"], y0 + cos(h) * a - sin(h) * f["stop_across"]) for a in np.arange(along, max(d - 120, along + 1), STEP)])
    parts = []
    for i, (p, way) in enumerate(legs):
        p = np.array(p)
        if i == 0:
            p = np.r_[first, p[np.array([hypot(*(q - np.array([x0, y0]))) > along for q in p])]] if len(first) else p
            a = p[-1] - p[-2]
            hs = atan2(a[0], a[1])
            last = len(legs) == 1
            reach = base + (nose - long / 2 if last else 0) * -1 + 2
            p = np.r_[p, straight(p[-1], hs, max(reach, 0) + 40)[1:]]
            line, total = resample(p)
            xy, hd = followed(line, base, h)
            # The nose wheel starts a wheelbase ahead of the main gear.
            skip = int(round(base / STEP))
            xy, hd, line = xy[skip:], hd[skip:], line[skip:]
            goal = np.array(spots[stand][0]) if last else np.array(legs[1][0][0])
            hg = spots[stand][1] if last else hs
            goal = goal - np.array([sin(hg), cos(hg)]) * (nose - long / 2 if last else 0)
            k = int(np.argmin(np.hypot(*(xy - goal).T)[len(xy) // 2:])) + len(xy) // 2
            xy, hd = xy[: k + 1], hd[: k + 1]
            cap = limits(xy, hd, 12.4)
            s = np.arange(len(xy)) * STEP
            on_runway = s < max(0, d - along - 40)
            cap = np.where(on_runway, np.maximum(cap, 21.0), cap)
            left = s[-1] - s
            cap = np.minimum(cap, np.where(left < 30, 1.6, np.where(left < 95, 3.4, np.where(left < 260, 6.5, 99))))
            parts.append(Part(xy, hd, eased(cap, None, 0.3), v0=v))
        else:
            line, total = resample(p)
            xy = line
            hd = np.unwrap(np.arctan2(*np.gradient(line, axis=0).T) + pi)
            parts.append(Part(xy, hd, np.full(len(xy), 1.3), dwell=50, backwards=True))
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
    parts = []
    for i, (p, way) in enumerate(legs):
        p = np.array(p)
        if way < 0:
            line, _ = resample(p)
            hd = np.unwrap(np.arctan2(*np.gradient(line, axis=0).T) + pi)
            skip = int(round(c / STEP))
            line, hd = line[skip:], hd[skip:]
            line = line + (np.array(at) - np.array([sin(hd0), cos(hd0)]) * c - line[0]) * np.linspace(1, 0, len(line))[:, None]
            parts.append(Part(line, hd, eased(np.full(len(line), 1.35), 0.2, 0.2, 0.12, 0.2), dwell=135, backwards=True))
        else:
            along = np.array([(q[0] - x0) * sin(h) + (q[1] - y0) * cos(h) for q in p])
            across = np.array([(q[0] - x0) * cos(h) - (q[1] - y0) * sin(h) for q in p])
            on = (np.abs(across) < 4) & (np.arange(len(p)) > len(p) - 60)
            k = int(np.argmax(on)) if on.any() else len(p) - 1
            begin = max(f["roll_along"], along[k] + 45)
            p = np.r_[p[: k + 1], [(x0 + sin(h) * a, y0 + cos(h) * a) for a in np.arange(along[k] + STEP, begin + base + 30, STEP)]]
            if i:
                start_h = parts[-1].heading[-1]
                p = p - (p[0] - parts[-1].xy[-1]) * np.clip(1 - np.arange(len(p)) / 30, 0, 1)[:, None]
            else:
                a = p[1] - p[0]
                start_h = atan2(a[0], a[1])
                p = np.r_[[p[0] - np.array([sin(start_h), cos(start_h)]) * c], p]
            line, _ = resample(p)
            xy, hd = followed(line, base, start_h)
            skip = int(round(base / STEP))
            xy, hd = xy[skip:], hd[skip:]
            goal = np.array([x0 + sin(h) * begin, y0 + cos(h) * begin])
            e = int(np.argmin(np.hypot(*(xy - goal).T)[len(xy) // 2:])) + len(xy) // 2
            xy, hd = xy[: e + 1], hd[: e + 1]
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
def _run(start, first, count, hold_s, hold_t, dims, off, xy, head, cap, end, dwell, back, cross_at, cross, busy_at, busy, until, log, spent, begun):
    """The clockwork of `simulate`, compiled. Everyone advances by one second at a time."""
    n = len(start)
    part, s, v = np.zeros(n, np.int64), np.zeros(n), np.zeros(n)
    wait, stuck, state = np.zeros(n), np.zeros(n), np.zeros(n, np.int64)
    pos, fwd = np.zeros((n, 2)), np.zeros((n, 2))
    live = np.zeros(n, np.int64)
    t, nxt, m_live = start[0], 0, 0
    while t < until and (m_live > 0 or nxt < n):
        if m_live == 0 and nxt < n and start[nxt] > t:
            t = start[nxt]
        while nxt < n and start[nxt] <= t:
            live[m_live] = nxt
            m_live += 1
            state[nxt] = 1
            begun[nxt, 0] = t
            v[nxt] = cap[off[first[nxt]]] if dims[nxt, 4] > 0 else 0.0
            nxt += 1
        for a in range(m_live):
            m = live[a]
            p = first[m] + part[m]
            i = min(int(s[m] / STEP), off[p + 1] - off[p] - 1) + off[p]
            pos[m, 0], pos[m, 1] = xy[i, 0], xy[i, 1]
            fwd[m, 0], fwd[m, 1] = sin(head[i]), cos(head[i])
        for a in range(m_live):
            m = live[a]
            p = first[m] + part[m]
            lo, hi = off[p], off[p + 1]
            if t < wait[m]:
                v[m] = 0
                continue
            stop = end[p]
            for c in range(cross_at[m], cross_at[m + 1]):
                line = cross[c, 1] - 85
                if int(cross[c, 0]) == part[m] and line > s[m] - 6 and line < stop:
                    when = t + max(0.0, line - s[m]) / 8
                    k = int(cross[c, 2])
                    free = when
                    for q in range(busy_at[k], busy_at[k + 1]):
                        if busy[q, 1] < free:
                            continue
                        if busy[q, 0] > free + 26:
                            break
                        free = busy[q, 1]
                    if free > when + 1:
                        stop = max(line, s[m])
            last = part[m] == count[m] - 1
            if hold_s[m] >= 0 and last and s[m] <= hold_s[m] + 1 and t < hold_t[m]:
                stop = min(stop, hold_s[m])
            blocked = False
            if stuck[m] <= 60 and (back[p] == 0 or s[m] > 8):
                look = 95 + v[m] * v[m] / 1.1
                i0 = min(int(s[m] / STEP) + lo, hi - 1)
                i1 = min(i0 + int(look / STEP) + 2, hi)
                for b in range(m_live):
                    o = live[b]
                    if o == m or abs(pos[o, 0] - pos[m, 0]) > 230 or abs(pos[o, 1] - pos[m, 1]) > 230:
                        continue
                    wide = max(18.0, 0.62 * (dims[m, 3] + dims[o, 3]))
                    hit = -1
                    for i in range(i0, i1):
                        for e in (0.0, dims[o, 0] - 4, -(dims[o, 2] - dims[o, 0] - 6)):
                            dx = xy[i, 0] - pos[o, 0] - fwd[o, 0] * e
                            dy = xy[i, 1] - pos[o, 1] - fwd[o, 1] * e
                            if dx * dx + dy * dy < wide * wide:
                                hit = i - i0
                                break
                        if hit >= 0:
                            break
                    if hit < 0 or (hit == 0 and hypot(xy[i0, 0] - pos[o, 0], xy[i0, 1] - pos[o, 1]) < 12):
                        continue
                    if o > m:
                        # The other one set off later: it gives way if I am in its way as well.
                        q = first[o] + part[o]
                        j0 = min(int(s[o] / STEP) + off[q], off[q + 1] - 1)
                        mutual = False
                        for i in range(j0, min(j0 + int(95 / STEP) + 2, off[q + 1])):
                            if hypot(xy[i, 0] - xy[i0, 0], xy[i, 1] - xy[i0, 1]) < wide:
                                mutual = True
                                break
                        if mutual:
                            continue
                    gap = s[m] + hit * STEP - dims[m, 2] * 0.75
                    if gap < stop:
                        stop = max(gap, s[m])
                        blocked = True
            i = min(int(s[m] / STEP) + lo, hi - 1)
            left = max(stop - s[m], 0.0)
            want = min(cap[i], cap[min(i + 1, hi - 1)] + 0.4, sqrt(left) + (0.05 if left > 0.5 else 0.0))
            v[m] = min(v[m] + 0.5, want) if want > v[m] else max(want, v[m] - 1.6)
            stuck[m] = stuck[m] + 1 if blocked and v[m] < 0.3 else max(0.0, stuck[m] - 2)
            s[m] = min(s[m] + v[m], end[p])
            k = int(t + 1 - begun[m, part[m]])
            if k < log.shape[2]:
                log[m, part[m], k] = s[m]
                spent[m, part[m]] = k
            if s[m] >= end[p] - 0.6:
                log[m, part[m], min(k, log.shape[2] - 1)] = end[p]
                if not last:
                    part[m] += 1
                    s[m] = v[m] = 0.0
                    wait[m] = t + 1 + dwell[p]
                    begun[m, part[m]] = wait[m]
                else:
                    state[m] = 2
        k = 0
        for a in range(m_live):
            if state[live[a]] == 1:
                live[k] = live[a]
                k += 1
        m_live = k
        t += 1
    return state


def simulate(movers, busy, until):
    """Moves everyone second by second. Whoever set off first has right of way. Fills in `log` and `done`."""
    movers = sorted(movers, key=lambda m: m.start)
    parts = [p for m in movers for p in m.parts]
    names = sorted(busy)
    count = np.array([len(m.parts) for m in movers])
    log = np.full((len(movers), count.max(), 7200), np.nan, np.float32)
    spent, begun = np.zeros((len(movers), count.max()), np.int64), np.zeros((len(movers), count.max()))
    log[:, :, 0] = 0
    cross = [[(c[0], c[1], names.index(c[2])) for c in m.cross if c[2] in names] for m in movers]
    state = _run(
        np.array([float(m.start) for m in movers]), np.r_[0, np.cumsum(count)[:-1]], count,
        np.array([float(m.hold[0]) if m.hold else -1.0 for m in movers]), np.array([float(m.hold[1]) if m.hold else 0.0 for m in movers]),
        np.array([[*SHAPE[m.model], m.parts[0].v0] for m in movers]),
        np.r_[0, np.cumsum([len(p.xy) for p in parts])], np.concatenate([p.xy for p in parts]).astype(float), np.concatenate([p.heading for p in parts]).astype(float),
        np.concatenate([p.cap for p in parts]).astype(float), np.array([float(p.end) for p in parts]), np.array([float(p.dwell) for p in parts]), np.array([int(p.backwards) for p in parts]),
        np.r_[0, np.cumsum([len(c) for c in cross])], np.array([c for l in cross for c in l] or [(0, 0, 0)], float).reshape(-1, 3),
        np.r_[0, np.cumsum([len(busy[k]) for k in names])], np.concatenate([np.array(busy[k], float) for k in names]), float(until), log, spent, begun)
    for i, m in enumerate(movers):
        m.done = state[i] == 2
        m.log = [[(begun[i, k] + j, float(log[i, k, j])) for j in range(spent[i, k] + 1)] for k in range(len(m.parts)) if k == 0 or begun[i, k] > 0]
        while len(m.log) < len(m.parts):
            m.log.append([(m.log[-1][-1][0] + 1, 0.0)])


def plan_stands(visits, spots, sizes, ramps, seed):
    """Gives every visit a stand that fits and is free, filling ramp after ramp as the hub does."""
    rng = np.random.default_rng(seed)
    pools = defaultdict(list)
    for name in spots:
        pools[spot_of(name)].append(name)
    order = {r: k for k, r in enumerate(rng.permutation(sorted(set(ramps.values()))))}
    taken = defaultdict(list)
    for v in sorted(visits, key=lambda v: (v["since"], v["key"])):
        fits = FITS.get(v["model"], ())
        best = None
        for name in pools[v["pool"]]:
            if any(a < v["until"] + 240 and b > v["since"] - 240 for a, b in taken[name]):
                continue
            size = sizes.get(name)
            if v["pool"] == "hub":
                if size not in fits:
                    continue
                cost = 3.0 * fits.index(size) + 0.35 * order.get(ramps.get(name), 0) + 2.6 * rng.random()
            else:
                cost = rng.random()
            if best is None or cost < best[0]:
                best = (cost, name)
        if best:
            v["stand"] = best[1]
            taken[best[1]].append((v["since"], v["until"]))
    return visits


def simplified(t, *cols, tol):
    """Indices of the samples needed so that straight lines between them stay within `tol` of every column."""
    keep = {0, len(t) - 1}
    stack = [(0, len(t) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        x = (t[a + 1: b] - t[a]) / max(t[b] - t[a], 1e-9)
        worst, at = 0, None
        for c, e in zip(cols, tol):
            d = np.abs(c[a] + (c[b] - c[a]) * x - c[a + 1: b]) / e
            k = int(np.argmax(d))
            if d[k] > worst:
                worst, at = d[k], a + 1 + k
        if worst > 1:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return np.array(sorted(keep))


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
    movers, info = [], {}
    departures = defaultdict(list)
    for v in placed:
        if v["arr"]:
            f = v["arr"]
            got = arrival(ways, spots, f, v["stand"], frames[f["rw"]])
            if got:
                parts, d = got
                own = {PAIR.get(f["rw"], f["rw"])}
                m = Mover(("a", f["i"]), f["model"], parts, f["stop_t"], crossings(parts, ways, own))
                movers.append(m)
                info[m.key] = v
        if v["dep"]:
            f = v["dep"]
            got = departure(ways, spots, f, v["stand"], frames[f["rw"]])
            if got:
                parts, hold, begin = got
                own = {PAIR.get(f["rw"], f["rw"])}
                f["begin_along"] = begin
                m = Mover(("d", f["i"]), f["model"], parts, 0, crossings(parts, ways, own), [hold, 0])
                movers.append(m)
                info[m.key] = v
                departures[own.pop()].append((f, m))
    rng = np.random.default_rng(seed + 1)
    for q in departures.values():
        q.sort(key=lambda e: e[0]["roll"])
        before = -FAR
        for f, m in q:
            run = [(p.end, p) for p in m.parts]
            drive = sum(STEP / max(c, 0.5) for p in m.parts for c in p.cap[: int(p.end / STEP) + 1]) + sum(p.dwell for p in m.parts[:-1])
            last = m.parts[-1]
            line_up = sum(STEP / max(c, 0.5) for c in last.cap[int(m.hold[0] / STEP):]) + 6
            m.hold[1] = max(before + 6, f["roll"] - line_up - 45 * rng.random() - 10)
            m.hold[1] = min(m.hold[1], f["roll"] - line_up)
            m.start = round(m.hold[1] - 1.12 * (drive - line_up) - 90 - 260 * rng.random())
            m.roll = f["roll"]
            before = f["roll"]
    for go in range(8):
        simulate(movers, busy, 110000)
        late = 0
        for m in movers:
            if m.key[0] == "d":
                over = (m.log[-1][-1][0] if m.done else m.roll + 400) - (m.roll - 2)
                if over > 0:
                    late += 1
                    m.start -= round(over + 25)
        log(f"  pass {go}: {late} of {len(movers)} not in place in time", flush=True)
        if late < 6:
            break
    # The few that are still late hurry a little: the recorded take-off cannot wait.
    for m in movers:
        if m.key[0] != "d":
            continue
        if not m.done:
            m.log[-1].append((m.log[-1][-1][0] + 60, m.parts[-1].end))
        over = m.log[-1][-1][0] - (m.roll - 2)
        if over > 0:
            t0 = m.log[-1][0][0]
            k = (m.roll - 2 - t0) / max(m.log[-1][-1][0] - t0, 1)
            m.log[-1] = [(t0 + (t - t0) * k, s) for t, s in m.log[-1]]
    return placed, movers, info, spots
