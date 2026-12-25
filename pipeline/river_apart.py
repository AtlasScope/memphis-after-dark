"""Keeps recorded boats out of each other, out of moored rafts and off the bridge piers.

Positions scatter by five to ten metres, nobody sends where on the boat the antenna stands, and two tows out of three are
guesses. Drawn as recorded, a tug that came alongside a tow would stand in the middle of its barges. So the heaviest keep
their recorded paths, and each lighter boat finds the cheapest way around everything that is there already: moved over by as
little as will do, at the pace of somebody who fends off, and around the end of a tow if she has to get to its other side.
"""

import math

import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter1d

from river_places import DOCKS, FLEETS

TICK = 5.0  # seconds: in that time no boat covers half the width of a tow
ROOM = 2.0  # metres kept between two hulls, for fenders, ropes and the rounding of the published path
SIDE = 24  # steps to every side that are tried; one step to a tick is the pace at which she moves over
# Metres to a step, metres added to every outline, and seconds over which the way around is smoothed: first gently, then
# quicker, farther, and with more room for the corners that the smoothing cuts.
TRIES = ((3.0, 0.0, 30.0), (6.0, 3.0, 20.0), (6.0, 5.0, 12.0), (8.0, 4.0, 8.0))
BEFORE = 180  # ticks before and after a meeting in which she may leave her recorded path
SIZES = {"hopper": (60.1, 10.82), "tank": (91.5, 16.62), "deck": (59.9, 10.82)}


class Body:
    """One boat on the common clock with the barges she has at each moment, or something that never moves."""

    def __init__(self, parts=None, fixed=None, name=""):
        self.name, self.parts = name, parts or []
        if fixed:
            e, n, heading, long, wide = fixed
            self.first, self.mass, self.reach = None, math.inf, math.hypot(long, wide) / 2
            h = math.radians(heading)
            self.boxes = np.array([[[e, n, math.sin(h), math.cos(h), long / 2, wide / 2]]])
            return
        rows = []
        for k, (path, boat, tow) in enumerate(self.parts):
            # Where a boat left her barges two parts of her record overlap; the later one counts from the moment between them.
            begin = path["t"][0] if k == 0 else path["meets"][0]
            end = path["t"][-1] if k == len(self.parts) - 1 else path["meets"][-1] - TICK
            t = np.arange(math.ceil(begin / TICK), math.floor(end / TICK) + 1) * TICK
            rows.append(np.stack([t, *(np.interp(t, path["t"], path[key]) for key in ("e", "n", "h")), *(np.full(len(t), v) for v in (*boat, *tow, k))]))
        t, self.e, self.n, h, ahead, astern, half, far, wide, self.part = np.concatenate(rows, axis=1)
        self.first, h = round(t[0] / TICK), np.radians(h)
        self.sin, self.cos = np.sin(h), np.cos(h)
        start = ahead + 0.5
        long = np.maximum(far - start, 0)
        # Each hull: middle ahead of the antenna, half length, half width. A boat without barges has a second one of no size.
        self.hulls = np.stack([np.stack([(ahead - astern) / 2, (ahead + astern) / 2, half], 1), np.stack([start + long / 2, long / 2, np.where(long > 0, wide, 0)], 1)], 1)
        self.reach = float(np.hypot(np.maximum(far, astern), np.maximum(wide, half)).max())
        self.mass = float(np.max((ahead + astern) * half * 2 + long * wide * 2))
        self.de, self.dn = np.zeros(len(t)), np.zeros(len(t))
        self.near = np.zeros(len(t), bool)

    def place(self):
        """Fixes her outlines where she is now, for the boats that come after her."""
        e, n = self.e + self.de, self.n + self.dn
        self.boxes = np.stack([np.stack([e + self.sin * m, n + self.cos * m, self.sin, self.cos, long, wide], 1) for m, long, wide in np.moveaxis(self.hulls, 0, 2)], 1)

    def finish(self):
        """Writes the way she moved over into the dense paths, and marks where the published path has to be exact. Returns the largest move."""
        clock = (self.first + np.arange(len(self.e))) * TICK
        for path, _, _ in self.parts:
            de, dn = np.interp(path["t"], clock, self.de), np.interp(path["t"], clock, self.dn)
            path["e"], path["n"] = path["e"] + de, path["n"] + dn
            step = path["t"][1] - path["t"][0]
            path["still"] &= np.hypot(np.gradient(de, step), np.gradient(dn, step)) < 0.003
            path["ve"], path["vn"] = np.gradient(path["e"], step), np.gradient(path["n"], step)
            path["ve"][path["still"]] = path["vn"][path["still"]] = 0
            path["close"] = path.get("close", False) | (np.interp(path["t"], clock, self.near) > 0)
        return float(np.hypot(self.de, self.dn).max())


def among(body, others):
    """Every moment in which the middle of another boat stands among her barges as recorded: the part of her record, metres ahead
    of her antenna, metres to the side."""
    rows = [np.zeros((0, 3))]
    for o in others:
        low, high = max(body.first, o.first), min(body.first + len(body.e), o.first + len(o.e))
        if o is body or high <= low:
            continue
        mine, hers = slice(low - body.first, high - body.first), slice(low - o.first, high - o.first)
        middle = o.hulls[hers, 0, 0]
        de, dn = o.e[hers] + o.sin[hers] * middle - body.e[mine], o.n[hers] + o.cos[hers] * middle - body.n[mine]
        ahead, side = de * body.sin[mine] + dn * body.cos[mine], np.abs(de * body.cos[mine] - dn * body.sin[mine])
        at, long, wide = body.hulls[mine, 1].T
        rows.append(np.stack([body.part[mine], ahead, side], 1)[(np.abs(ahead - at) < long) & (side < wide)])
    return np.concatenate(rows)


def fixtures(piers):
    """Everything in the river that does not give way."""
    out = [Body(fixed=(e, n, heading, rows * SIZES[kind][0], abreast * SIZES[kind][1]), name=f"raft {k} of {owner}") for k, (owner, e, n, heading, rows, abreast, kind, _) in enumerate(FLEETS)]
    out += [Body(fixed=(e, n, heading, 73, 25), name="dock") for model, e, n, heading, _ in DOCKS if model.startswith("cover")]
    return out + [Body(fixed=(e, n, 45, r * 1.8, r * 1.8), name="pier") for e, n, r in piers]


def around(body, others):
    """The outlines of everything that comes near her, tick by tick: which rows belong to each tick, and the rows themselves."""
    ticks, rows = [], []
    margin = body.reach + SIDE * TRIES[-1][0] * 1.5
    size = len(body.e)
    for o in others:
        if o.first is None:
            k = np.arange(size)
            boxes = np.broadcast_to(o.boxes, (size, *o.boxes.shape[1:]))
        else:
            low, high = max(body.first, o.first), min(body.first + size, o.first + len(o.boxes))
            if high <= low:
                continue
            k = np.arange(low, high) - body.first
            boxes = o.boxes[low - o.first : high - o.first]
        near = np.hypot(boxes[:, 0, 0] - body.e[k], boxes[:, 0, 1] - body.n[k]) < margin + o.reach * 2
        for b in range(boxes.shape[1]):
            real = near & (boxes[:, b, 5] > 0)
            ticks.append(k[real])
            rows.append(boxes[real, b])
    ticks, rows = np.concatenate(ticks), np.concatenate(rows)
    order = np.argsort(ticks, kind="stable")
    return np.searchsorted(ticks[order], np.arange(size + 1)), rows[order]


@njit(cache=True)
def inside(e, n, sin, cos, long, wide, box):
    """How deep one outline stands in another, metres; negative when there is room between them."""
    be, bn, bs, bc, bl, bw = box
    de, dn = be - e, bn - n
    along, across = abs(sin * bs + cos * bc), abs(sin * bc - cos * bs)
    return min(
        long + bl * along + bw * across - abs(de * sin + dn * cos),
        wide + bl * across + bw * along - abs(de * cos - dn * sin),
        bl + long * along + wide * across - abs(de * bs + dn * bc),
        bw + long * across + wide * along - abs(de * bc - dn * bs),
    )


@njit(cache=True)
def deepest(e, n, sin, cos, hulls, starts, boxes):
    """For every tick how deep she stands in anything at all, metres."""
    out = np.full(len(e), -99.0)
    for i in range(len(e)):
        for m, long, wide in hulls[i]:
            if wide <= 0:
                continue
            for r in range(starts[i], starts[i + 1]):
                out[i] = max(out[i], inside(e[i] + sin[i] * m, n[i] + cos[i] * m, sin[i], cos[i], long, wide, boxes[r]))
    return out


@njit(cache=True)
def route(e, n, sin, cos, hulls, starts, boxes, free, step, deep, west, north, cell):
    """The cheapest offsets, tick by tick, in steps to the east and north. `free` marks the ticks in which she may leave her path."""
    side = 2 * SIDE + 1
    states, size = side * side, len(e)
    total, last, cost = np.zeros(states), np.zeros(states), np.zeros(states)
    back = np.zeros((size, states), np.int8)
    home = SIDE * side + SIDE

    def dry(i, x, y):
        out = 0
        for m, long, wide in hulls[i]:
            if wide <= 0:
                continue
            for a in (-0.95, 0.0, 0.95):
                for b in (-0.9, 0.9):
                    u, v = m + a * long, b * wide
                    r = int((north - (n[i] + y + cos[i] * u - sin[i] * v)) / cell)
                    c = int((e[i] + x + sin[i] * u + cos[i] * v - west) / cell)
                    if 0 <= r < deep.shape[0] and 0 <= c < deep.shape[1] and not deep[r, c]:
                        out += 1
        return out

    for i in range(size):
        if free[i]:
            known = dry(i, 0.0, 0.0)
            for s in range(states):
                x, y = (s // side - SIDE) * step, (s % side - SIDE) * step
                c = (x * x + y * y) / 100 * TICK / 60
                for m, long, wide in hulls[i]:
                    if wide <= 0:
                        continue
                    for r in range(starts[i], starts[i + 1]):
                        d = inside(e[i] + x + sin[i] * m, n[i] + y + cos[i] * m, sin[i], cos[i], long, wide, boxes[r])
                        if d > 0:
                            c += 200 + 20 * d
                        elif d > -ROOM:
                            c += 4 * (1 + d / ROOM)
                if s != home:
                    c += 40 * max(0, dry(i, x, y) - known)
                cost[s] = c
        else:
            cost[:] = 1e9
            cost[home] = 0.0
        if i == 0:
            total[:] = cost
            continue
        last[:] = total
        for s in range(states):
            p, q = s // side, s % side
            best, least = 0, np.inf
            for j in range(9):
                a, b = p + j // 3 - 1, q + j % 3 - 1
                if a < 0 or b < 0 or a >= side or b >= side:
                    continue
                reach = last[a * side + b] + (0.0 if j == 4 else 0.12)
                if reach < least:
                    best, least = j, reach
            back[i, s], total[s] = best, least + cost[s]
        if total.min() > 1e6:
            total -= total.min()
    out = np.zeros((size, 2))
    s = np.argmin(total)
    for i in range(size - 1, -1, -1):
        out[i, 0], out[i, 1] = (s // side - SIDE) * step, (s % side - SIDE) * step
        j = back[i, s]
        if i:
            s = s + (j // 3 - 1) * side + j % 3 - 1
    return out


def overlap(body, others, since):
    """How deep a boat stands in others at most from the moment `since` on, metres, everybody where the paths say."""
    for o in others:
        o.place()
    starts, boxes = around(body, others)
    late = np.arange(len(body.e)) + body.first >= since / TICK
    deep = deepest(body.e, body.n, body.sin, body.cos, body.hulls, starts, boxes)[late]
    return float(deep.max()) if len(deep) else 0.0


def make_room(body, others, water):
    """Finds her way around everything that was placed before her. Returns how deep she still stands in something, and when."""
    from river_afloat import CELL as SQUARE, NORTH, WEST

    starts, boxes = around(body, others)
    body.near = deepest(body.e, body.n, body.sin, body.cos, body.hulls, starts, boxes) > -ROOM
    if not body.near.any():
        body.place()
        return 0.0, 0
    ticks = np.flatnonzero(body.near)
    k = np.arange(len(body.e))
    i = np.searchsorted(ticks, k)
    away = np.minimum(np.abs(k - ticks[np.clip(i - 1, 0, None)]), np.abs(ticks[np.clip(i, None, len(ticks) - 1)] - k))
    free, best = away < BEFORE, None
    rows = np.flatnonzero(free)
    for step, room, ease in TRIES:
        wider = boxes + np.array([0, 0, 0, 0, room, room])
        move = np.zeros((len(k), 2))
        for run in np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1):
            # One tick of the recorded path on either side ties the way around to it, unless her record begins or ends there.
            a, b = max(run[0] - 1, 0), min(run[-1] + 2, len(k))
            move[a:b] = route(body.e[a:b], body.n[a:b], body.sin[a:b], body.cos[a:b], body.hulls[a:b], starts[a : b + 1], wider, free[a:b], step, water.deep, WEST, NORTH, SQUARE)
        de, dn = (gaussian_filter1d(move[:, c], ease / TICK, mode="nearest") for c in (0, 1))
        left = deepest(body.e + de, body.n + dn, body.sin, body.cos, body.hulls, starts, boxes)
        bad = np.maximum(left, 0).sum()
        if best is None or bad < best[0] * 0.7:
            best = bad, de, dn, left
        if left.max() < 0.5:
            break
    _, body.de, body.dn, left = best
    body.near = away < 24
    body.place()
    return float(left.max()), int(left.argmax()) + body.first


def keep_apart(bodies, piers, water):
    """Places everybody, the heaviest first. Returns who still stands in something, how deep in metres, and when."""
    placed, left = fixtures(piers), []
    for body in sorted(bodies, key=lambda b: -b.mass):
        deep, tick = make_room(body, placed, water)
        if deep > 0.3:
            left.append((body, deep, tick * TICK))
        placed.append(body)
    return left
