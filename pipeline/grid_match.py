"""How well a kind of support explains the points a survey found where it stands.

Every kind is turned into the room its steel, its insulators and the first metres of its wires take up, counted down from
its top. A place and a height are good when many points lie in that room although it is small, so the measure is how much
more likely the points are than points strewn over the whole neighbourhood. Below its waist a tower only gets longer legs
at the same slope, which is why one room fits all heights; where the bracing lies down there is unknown, so the faces of
the body count as a room of their own.

A few metres farther out the wires still run where the arms hold them. Seen along the line each is a tight spot, and how
many spots fall on places for wires counts too. That finds the kind even in surveys with few points on steel.
"""
import numpy as np
from scipy.ndimage import binary_dilation, uniform_filter

STEP = 0.25
ACROSS, DEEP, ALONG = 136, 452, 36  # cells: 17 m to either side, 18 m above the top to 95 m below, 4.5 m to either side
ABOVE = 72
BOX = 11.0  # metres to either side in which points are counted
NEAR, REACH = 4.5, 4.4  # points nearer than this along the line show steel, up to twice as far wires
FALL = 0.055  # how steeply wires leave a support
LOW = 5.0  # metres above ground from which points count: below are slopes, cars and shrubs
BALL = np.ones((3, 3, 3), bool)


class Room:
    """One kind, seen from one side, with its strings hanging or pulled into the line."""

    def __init__(self, kind, flip=1, pull=False):
        self.name, self.flip, self.pull = kind.name, flip, pull
        steel = np.zeros((ACROSS, DEEP, ALONG), bool)
        long = 95.0
        more = long - kind.height
        grow = 1 + more / kind.waist if kind.waist > 0 else 1.0

        def low(p):
            """A point of the lower part on the tallest tower of this kind."""
            f = 1 - p[1] / kind.waist
            wide = (kind.neck + (kind.foot - kind.neck) * grow * f) / (kind.neck + (kind.foot - kind.neck) * f)
            return np.array([p[0] * wide, long - p[1] * grow, p[2] * wide])

        lattice = False
        for x0, y0, z0, _, x1, y1, z1, _, _, level, _ in kind.bars:
            if level not in (0, 1):
                continue
            a, b = np.array([x0, y0, z0]), np.array([x1, y1, z1])
            if min(y0, y1) < kind.waist - 0.01:
                if level != 0:
                    continue
                lattice |= y0 < 0.01 and abs(z0) > 0.8
                a, b = (low(p) if p[1] < kind.waist else np.array([p[0], kind.height - p[1], p[2]]) for p in (a, b))
            else:
                a, b = (np.array([p[0], kind.height - p[1], p[2]]) for p in (a, b))
            self.draw(steel, a, b)
        wires = np.zeros((ACROSS, DEEP), bool)
        self.holds = []
        for x, y, z, n, what in kind.holds:
            d = kind.height - y + (0.0 if pull else n)
            for side in (-1, 1):
                self.draw(steel, np.array([x, d, z]), np.array([x, d + FALL * 4.4, z + side * 4.4]))
            self.spot(wires, x, d + (FALL * n if pull else 0))
            if what == 0:
                self.holds.append((flip * x, d))
        steel = binary_dilation(steel, BALL)
        cls = steel.astype(np.uint8)
        if lattice:
            d = np.arange(DEEP) * STEP - ABOVE * STEP + STEP / 2 - (kind.height - kind.waist)
            w = kind.neck + (kind.foot - kind.neck) / kind.waist * d
            x, z = np.abs(np.arange(ACROSS) * STEP - 17 + STEP / 2), np.abs(np.arange(ALONG) * STEP - 4.5 + STEP / 2)
            for j in np.flatnonzero(d > 0):
                face = ((np.abs(x[:, None] - w[j]) < 0.3) & (z[None] < w[j] + 0.3)) | ((np.abs(z[None] - w[j]) < 0.3) & (x[:, None] < w[j] + 0.3))
                cls[:, j][face & (cls[:, j] == 0)] = 2
        self.cls, self.lattice = cls.ravel(), lattice
        self.size = [np.concatenate([[0], np.cumsum((cls == k).sum((0, 2)))]) for k in (1, 2)]
        self.wires, self.spots = wires.ravel(), int(wires.sum())

    def draw(self, grid, a, b):
        n = max(2, int(np.abs(b - a).max() / 0.1))
        p = a + (b - a) * np.linspace(0, 1, n)[:, None]
        i, j, k = np.floor((self.flip * p[:, 0] + 17) / STEP).astype(int), np.floor(p[:, 1] / STEP).astype(int) + ABOVE, np.floor((p[:, 2] + 4.5) / STEP).astype(int)
        ok = (i >= 0) & (i < ACROSS) & (j >= 0) & (j < DEEP) & (k >= 0) & (k < ALONG)
        grid[i[ok], j[ok], k[ok]] = True

    def spot(self, grid, x, d):
        i, j = np.meshgrid(np.arange(ACROSS), np.arange(DEEP), indexing="ij")
        grid |= np.hypot((i + 0.5) * STEP - 17 - self.flip * x, (j - ABOVE + 0.5) * STEP - d) < 0.5


# Kinds whose strings always lie in the line, and those where they can only hang
PULLED = {"strain", "corner", "three115", "three161", "singleend"}
# How low and how high each kind was seen or can sensibly be
RANGE = dict(double=(21, 62), doubleslim=(20, 62), strain=(19, 62), angle=(21, 62), anglewide=(21, 62), doubletall=(55, 95), waist=(14, 45), umbrella=(16, 45), umbrellathree=(16, 45), hframe115=(11, 24), hframe161=(11, 27), hframeopen=(11, 27), hframe230=(20, 40), three115=(11, 24), three161=(11, 27), single=(16, 48), singlestrut=(16, 48), singleend=(16, 48), post=(16, 42), tripost=(14, 36), tee=(12, 28), davit=(20, 52), delta=(24, 62), deltaend=(24, 62), corner=(24, 62), deltatall=(62, 100))
ONE_SIDED = {"single", "singlestrut", "singleend", "post", "tripost", "tee", "umbrellathree"}


def rooms(kinds):
    return {k.name: [Room(k, side, k.name in PULLED) for side in ((1, -1) if k.name in ONE_SIDED else (1,))] for k in kinds}


def gain(shares, sizes, whole):
    """Information per point: shares of the points in each room against the shares of space the rooms take."""
    rest, room, out = 1.0, 1.0, 0.0
    for f, v in zip(shares, sizes):
        v = np.clip(v / whole, 1e-5, 0.9)
        part = f * np.log(np.maximum(f, 1e-4) / v)
        out = out + np.where(f > v, part, 0)
        rest, room = rest - np.where(f > v, f, 0), room - np.where(f > v, v, 0)
    rest = np.maximum(rest, 1e-4)
    return out + rest * np.log(rest / room)


class Cloud:
    """The points of one support, as cells: along the line from a0, across it and up."""

    def __init__(self, p, a0):
        self.a0 = a0
        z = p[:, 0] - a0
        ok = (np.abs(p[:, 1]) < BOX + 5) & (p[:, 2] > LOW) & (np.abs(z) < NEAR)
        near = np.unique(np.floor(np.stack([(p[ok, 1] + 17) / STEP, p[ok, 2] / STEP, (z[ok] + 4.5) / STEP], 1)).astype(np.int64), axis=0)
        mid = near[(np.abs(near[:, 0] - ACROSS / 2) < 8 / STEP)]
        self.high = float(np.sort(mid[:, 1])[-3] * STEP) if len(mid) > 5 else 0.0
        self.near = near[near[:, 1] * STEP < self.high + 3]
        # Cells from a level upwards, within three metres to either side and two along the line
        n = np.zeros((ACROSS, 480))
        slim = near[(np.abs(near[:, 2] - ALONG / 2) < 2 / STEP) & (near[:, 1] < 480)]
        np.add.at(n, (slim[:, 0], slim[:, 1]), 1)
        self.over = uniform_filter(np.cumsum(n[:, ::-1], 1)[:, ::-1], (25, 1), mode="constant") * 25
        self.few = self.near[np.random.default_rng(len(near)).permutation(len(self.near))[:FEW]]
        self.whole = 2 * BOX / STEP * ALONG * max((self.high + 3 - LOW) / STEP, 1)
        # Wires: cells through which something runs for several metres, in open air
        far = (np.abs(z) > NEAR) & (np.abs(z) < 2 * REACH) & (np.abs(p[:, 1]) < BOX + 5)
        seen = np.unique(np.floor(np.stack([(p[far, 1] + 17) / STEP, (p[far, 2] + FALL * np.abs(z[far])) / STEP, z[far] + 50], 1)).astype(np.int64), axis=0)
        n = np.zeros((ACROSS, 400), np.float32)
        ok = seen[:, 1] < 400
        np.add.at(n, (seen[ok, 0], seen[ok, 1]), 1)
        run = uniform_filter(n, 3, mode="constant") * 9
        full = uniform_filter((n > 0).astype(np.float32), 9, mode="constant") * 81
        i, j = np.nonzero((n > 0) & (run >= 3) & (full < 32) & (np.arange(400) * STEP > 6))
        self.wires, self.runs = np.stack([i, j], 1), n[i, j]

    def rate(self, room, sides, tops, quick=False):
        """Evidence for one room at every place across the line and every height, both in cells."""
        s, h = (q.ravel() for q in np.meshgrid(sides, tops, indexing="ij"))
        # A scanner looks down: the top of a tower is what it sees best, so a top with nothing on it is unlikely
        out = -BARE * min(len(self.near) / 150, 1) * np.clip(h * STEP - self.high - 0.75, 0, 6)
        # ... and nothing of it is higher than its top
        out -= np.minimum(self.over[np.clip(s + ACROSS // 2, 0, ACROSS - 1), np.clip(h + 5, 0, 479)], OVER)
        if len(self.near) >= 12:
            p = self.few if quick else self.near
            at = p[:, 0] * DEEP * ALONG + (ABOVE - p[:, 1]) * ALONG + p[:, 2]
            hit = room.cls.take(at[None] + ((h - s * DEEP) * ALONG)[:, None], mode="clip")
            deep = np.clip(h + ABOVE - int(LOW / STEP), 0, DEEP)
            f = [(hit == k).mean(1) for k in (1, 2)]
            out += STEEL_SAYS * len(self.near) * gain(f, [q[deep] for q in room.size], self.whole)
        if len(self.wires) >= 3:
            p = self.wires
            at = p[:, 0] * DEEP + ABOVE - p[:, 1]
            hit = room.wires.take(at[None] + (h - s * DEEP)[:, None], mode="clip")
            f = (hit * self.runs).sum(1) / self.runs.sum()
            out += WIRES_SAY * self.runs.sum() * gain([f], [room.spots], 2 * BOX / STEP * max((self.high - 6) / STEP, 40))
        return out.reshape(len(sides), len(tops))

    def body(self, side):
        """How thick it is along the line below half its height, where arms and wires do not reach, and how many levels tell:
        a pole is a column, a tower with four legs a metre and more to either side. Levels at which something wider than
        any tower stands beside it are left out, those are trees and cars."""
        x, y, z = ((self.near[:, i] + 0.5) * STEP - o for i, o in ((0, 17 + side), (1, 0), (2, 4.5)))
        wide = []
        for low in np.arange(LOW, 0.5 * self.high, 1.0):
            m = (y >= low) & (y < low + 1)
            own, beside = m & (np.abs(x) < 5), (m & (np.abs(x) > 6) & (np.abs(x) < 10)).sum()
            if own.sum() > 1 and beside <= 0.8 * own.sum() + 2:
                wide.append(np.percentile(np.abs(z[own]), 75))
        return float(np.median(wide)) if wide else 0.0, len(wide)

    def crossed(self, side, top):
        """Whether two poles have a cross between them: 1, -1 for none, 0 where too little was seen of them."""
        x, y = np.abs((self.near[:, 0] + 0.5) * STEP - 17 - side), top - (self.near[:, 1] + 0.5) * STEP
        m = (np.abs((self.near[:, 2] + 0.5) * STEP - 4.5) < 0.9) & (y > 3) & (y < 6.8)
        poles, cross = (m & (np.abs(x - 2.2) < 0.45)).sum(), (m & (x < 1.7) & (np.abs(x - np.abs(4.4 * (y - 2.9) / 3.9 - 2.2)) < 0.45)).sum()
        return 0 if poles < 6 else 1 if cross > 0.3 * poles else -1 if cross < 0.15 * poles else 0


# How much of the evidence counts: neighbouring points say nearly the same, and no two towers are exactly alike
STEEL_SAYS, WIRES_SAY = 0.10, 0.30
BARE = 2.0  # what a metre of tower above the highest point costs
OVER = 15.0  # cells above the top cost one each, up to this many: some towers carry the antennas of a telephone company
SLIM, LEGS = 40.0, 8.0  # what it costs to take one pole for a tower with four legs, and the other way round: trees fool that
POLES = ("single", "singlestrut", "singleend", "post", "tripost", "tee", "davit")
CROSS = 6.0  # what a cross between two poles, or none, is worth
FEW = 260  # cells that are enough to find the place


def match(p, a0, shapes, allowed):
    """Best place and height of every allowed kind, the likeliest first: list of dict(kind, gain, height, side, along, flip,
    pull, strung, points, legs). gain is the evidence for it against mere noise; strung tells for each phase whether a wire
    was seen, legs whether a body with four legs was."""
    c = Cloud(p, a0)
    if len(c.near) < 12 and len(c.wires) < 3:
        return []
    high = max(c.high, float(c.wires[:, 1].max() * STEP) if len(c.wires) else 0)
    tops = np.arange(int(max(high - 13, 9) / STEP), int(min(high + 6, 99) / STEP) + 1, 2)
    sides = np.arange(-20, 21, 2)
    out = []
    for name in allowed:
        best = None
        mine = tops[(tops * STEP >= RANGE[name][0]) & (tops * STEP <= RANGE[name][1])]
        if not len(mine):
            continue
        for room in shapes[name]:
            r = c.rate(room, sides, mine, True)
            i, j = np.unravel_index(np.argmax(r), r.shape)
            fine_s, fine_h = np.arange(sides[i] - 1, sides[i] + 2), np.arange(mine[j] - 1, mine[j] + 2)
            q = c.rate(room, fine_s, fine_h)
            i, j = np.unravel_index(np.argmax(q), q.shape)
            if best is None or q[i, j] > best[0]:
                best = (float(q[i, j]), room, int(fine_s[i]), int(fine_h[j]))
        g, room, s, h = best
        thick, levels = c.body(s * STEP)
        if room.lattice and levels >= 6 and thick < 0.5:
            g -= SLIM
        if name in POLES and levels >= 6 and thick > 0.8:
            g -= LEGS
        if name in ("hframe161", "hframeopen"):
            g += CROSS * c.crossed(s * STEP, h * STEP) * (1 if name == "hframe161" else -1)
        strung = []
        for x, d in room.holds:
            if len(c.wires):
                m = np.hypot((c.wires[:, 0] - ACROSS / 2 + 0.5) * STEP - x - s * STEP, (h - c.wires[:, 1]) * STEP - d) < 0.7
                strung.append(round(min(float(c.runs[m].sum()) / 8.0, 1.0), 2))
            else:
                strung.append(0.0)
        out.append(dict(kind=name, gain=g, height=h * STEP, side=s * STEP, along=a0, flip=room.flip, pull=room.pull, strung=strung, points=len(c.near), legs=levels >= 5 and thick > 0.8))
    return sorted(out, key=lambda b: -b["gain"])
