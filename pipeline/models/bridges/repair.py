"""The repair of 2021 on the north tie girder of the east arch, in stages the app shows by date.

Known: the place of the fracture (WJE report of October 2021); a platform hung from the bridge deck (Kiewit); two 30-foot
plates on both sides of the girder, done by May 25; eight 3-inch rods between weldments in June and July; permanent plates
bolted over the place, which are still there. A photograph of the Arkansas department of transportation shows the platform
with a stair tower at either end and the machines on the closed lanes: their places were measured in it, with the joints
and hangers of the truss for a ruler, to about a metre near the camera and three on the far side. The machines themselves
are simple shapes."""
import numpy as np

from .kit import *

# Middle of the tie girder where it tore, and its section: 26 by 32 inches
AT = np.array([-130.0, 37.11, -912.03])
WIDE, DEEP = 26 * FT / 12, 32 * FT / 12
X, T = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
WEST, EAST = -169.6, -97.0
OUTER, INNER = -915.2, -907.0  # edges of the platform
FLOOR = 35.9
ROAD = 40.3


def paints(p):
    p.add("new_plate", [122, 112, 102], rough=0.6, metal=0.3, rust=0.25, chalk=0.0)
    p.add("lift_orange", [206, 78, 34], rough=0.5, rust=0.05, chalk=0.1)
    p.add("truck_yellow", [232, 158, 26], rough=0.35, rust=0.0, chalk=0.0)
    p.add("machine_white", [214, 214, 208], rough=0.5, rust=0.05, chalk=0.1)
    p.add("machine_dark", [38, 38, 40], rough=0.6, rust=0.1, chalk=0.1)
    p.add("boom_cream", [206, 186, 142], rough=0.5, rust=0.05, chalk=0.1)
    p.add("tyre", [26, 26, 27], rough=0.95, rust=0.0, chalk=0.1)
    p.add("booth_teal", [40, 128, 124], rough=0.6, rust=0.0, chalk=0.1)
    p.add("plank", [156, 128, 92], rough=0.95, rust=0.0, chalk=0.2)


def at(dx, dy, dz):
    return AT + np.array([dx, dy, dz])


class Machine:
    """Something that stands on the road, built from boxes in its own axes: forward along the bridge, up, to the right."""

    def __init__(self, s, x, z, ahead=1, y=ROAD):
        self.s, self.o, self.f = s, np.array([x, y, z]), X * ahead
        self.r = T * ahead

    def p(self, x, y, z):
        return self.o + self.f * x + UP * y + self.r * z

    def box(self, x0, x1, y0, y1, z0, z1, paint, cls=FINE, **k):
        y, z = (y0 + y1) / 2, (z0 + z1) / 2
        self.s.bars([self.p(x0, y, z)], [self.p(x1, y, z)], T, z1 - z0, y1 - y0, paint=paint, cls=cls, **k)

    def beam(self, a, b, w, d, paint, cls=FINE, **k):
        self.s.bars([self.p(*a)], [self.p(*b)], T, w, d, paint=paint, cls=cls, **k)

    def wheels(self, xs, z, size, wide):
        for x in xs:
            for e in (-1, 1):
                self.s.bars([self.p(x, size / 2, e * z - wide / 2)], [self.p(x, size / 2, e * z + wide / 2)], UP, size, size, shape=ROUND, paint="tyre", cls=FINE)


def pickup(s, x, z, paint, ahead=1, box=False):
    m = Machine(s, x, z, ahead)
    m.wheels((1.95, -1.75), 0.86, 0.82, 0.28)
    m.box(-2.95, 2.9, 0.55, 1.05, -0.99, 0.99, paint, MINOR)
    m.box(1.45, 2.8, 1.05, 1.25, -0.9, 0.9, paint)
    m.box(-0.45, 1.05, 1.05, 1.72, -0.86, 0.86, "machine_dark", MINOR)
    m.beam((1.0, 1.74, 0), (1.72, 1.2, 0), 1.66, 0.06, "machine_dark")
    m.box(-0.45, 0.95, 1.72, 1.9, -0.8, 0.8, paint)
    for e in (-1, 1):
        m.box(-2.95, -0.45, 1.05, 1.36, e * 0.93 - 0.06, e * 0.93 + 0.06, paint)
        m.beam((0.35, 1.05, e * 0.84), (0.35, 1.76, e * 0.84), 0.06, 0.1, paint)
    if box:  # a service body with lockers
        m.box(-2.95, -0.55, 1.05, 1.62, -1.0, 1.0, paint)
    m.box(2.88, 2.98, 0.5, 0.78, -0.95, 0.95, "machine_dark")


def lift(s, x, z):
    """A telescopic boom lift with the boom laid down over the road."""
    m = Machine(s, x, z)
    m.wheels((1.45, -1.45), 1.12, 1.1, 0.42)
    m.box(-1.7, 1.7, 0.5, 0.95, -0.7, 0.7, "machine_dark")
    m.box(-2.7, 1.5, 1.12, 2.05, -1.2, 1.2, "lift_orange", MINOR)
    m.beam((-2.3, 2.45, 0), (4.4, 2.25, 0), 0.46, 0.56, "boom_cream", MINOR)
    m.beam((4.0, 2.26, 0), (8.0, 2.15, 0), 0.34, 0.42, "boom_cream")
    for z_ in (-1.2, 1.2):
        m.box(8.1, 9.0, 0.5, 1.6, z_ - 0.02, z_ + 0.02, "lift_orange", shape=SCREEN, pat=(PICKETS,) * 3, period=0.45)
    for x_ in (8.1, 9.0):
        s.bars([m.p(x_, 1.05, -1.2)], [m.p(x_, 1.05, 1.2)], X, 0.03, 1.1, shape=SCREEN, pat=(PICKETS,) * 3, period=0.6, paint="lift_orange", cls=FINE)
    m.box(8.1, 9.0, 0.46, 0.54, -1.2, 1.2, "lift_orange")


def machines(s):
    pickup(s, -177.3, -908.3, "truck_yellow")
    pickup(s, -194.3, -908.4, "truck_yellow")
    pickup(s, -163.9, -892.0, "machine_white", box=True)
    lift(s, -186.0, -902.1)
    m = Machine(s, -173.0, -900.6)  # a trailer with racks and tool boxes
    m.wheels((-0.45, 0.45), 0.98, 0.72, 0.24)
    m.box(-2.7, 2.7, 0.62, 0.8, -1.05, 1.05, "machine_dark", MINOR)
    m.box(-2.6, -0.7, 0.8, 1.75, -0.95, 0.95, "machine_dark")
    for z in (-1.02, 1.02):
        for y in (1.2, 1.6, 2.05):
            m.box(-2.6, 2.6, y - 0.03, y + 0.03, z - 0.03, z + 0.03, "machine_dark")
        for x in (-2.6, -0.7, 1.0, 2.6):
            m.beam((x, 0.8, z), (x, 2.05, z), 0.05, 0.05, "machine_dark")
    for x, z in ((-152.7, -888.3), (-147.3, -894.6)):  # generators
        m = Machine(s, x, z)
        m.wheels((-0.4, 0.4), 0.78, 0.66, 0.2)
        m.box(-1.7, 1.7, 0.62, 2.0, -0.62, 0.62, "machine_white", MINOR)
        m.beam((1.7, 0.6, 0), (2.9, 0.5, 0), 0.1, 0.1, "machine_dark")
    m = Machine(s, -199.4, -895.6)  # a booth and its trailer
    m.box(-0.58, 0.58, 0.45, 2.65, -0.58, 0.58, "machine_dark", MINOR)
    m.box(-0.62, 0.62, 2.6, 2.78, -0.62, 0.62, "booth_teal")
    m.box(-0.54, 0.54, 0.55, 2.55, -0.63, -0.55, "booth_teal")
    m.box(-1.3, 1.9, 0.3, 0.45, -0.75, 0.75, "machine_dark")
    m = Machine(s, -191.7, -896.2)  # a small open car
    m.wheels((1.05, -1.05), 0.62, 0.62, 0.24)
    m.box(-1.6, 1.6, 0.42, 0.85, -0.68, 0.68, "lift_orange")
    m.box(-1.0, 0.8, 1.9, 1.98, -0.66, 0.66, "machine_dark")
    for x in (-1.0, 0.8):
        for z in (-0.6, 0.6):
            m.beam((x, 0.8, z), (x, 1.95, z), 0.05, 0.05, "machine_dark")
    # Timber, a red tank between trestles, boxes, and steps over the wall in the middle
    for x, z, long, high, wide, paint in ((-192.6, -900.2, 2.6, 0.95, 1.0, "lift_orange"), (-194.9, -900.5, 1.7, 0.75, 1.2, "plank"), (-196.2, -900.4, 0.9, 0.5, 1.1, "plank"),
                                          (-160.6, -899.3, 1.3, 0.6, 1.0, "plank"), (-158.4, -899.4, 1.2, 0.5, 1.0, "plank"), (-204.6, -904.2, 1.4, 0.9, 0.8, "lift_orange")):
        Machine(s, x, z).box(-long / 2, long / 2, 0.05, high, -wide / 2, wide / 2, paint)
    m = Machine(s, -197.4, -898.6)
    for k in range(4):
        m.box(-0.6, 0.6, 0.0, 0.24 * (4 - k), -0.3 - 0.3 * k - 0.3, -0.3 - 0.3 * k, "plank")


def platform(s):
    """The hung scaffold: a floor of planks on both sides of the girder, lattice beams, three rails outside, tubes that
    reach past the floor, and stairs from the deck at either end."""
    z = AT[2]
    x = np.arange(WEST, EAST - 1, 2.14)
    n = len(x)
    row = lambda xs, y, dz: np.stack([xs, np.full(len(xs), y), np.full(len(xs), dz)], 1)
    long = np.arange(WEST, EAST - 1, 6.42)
    pier = (-154.4, -149.2)  # the bearing stands here: only the outer walkway goes past it
    for a, b, k in ((OUTER, z - 1.75, long), (z - 1.75, z - 0.55, long), (z + 0.55, INNER, long)):
        e = np.minimum(k + 6.4, EAST)
        if a > OUTER:
            k, e = np.r_[k, pier[1]], np.r_[e, k[k > pier[1]].min() - 0.02]
            e = np.where((k < pier[0]) & (e > pier[0]), pier[0], e)
            free = (k < pier[0]) | (k >= pier[1])
            k, e = k[free], e[free]
        s.bars(row(k, FLOOR, (a + b) / 2), row(e, FLOOR, (a + b) / 2), T, b - a, 0.05, paint="plank", pat=(PLAIN, TIES, PLAIN), period=0.25, cls=MINOR)
    for dz in (OUTER, INNER):
        s.bars(row(long, FLOOR - 0.27, dz), row(np.minimum(long + 6.4, EAST), FLOOR - 0.27, dz), T, 0.06, 0.45, shape=BARS, pat=(ZIGZAG, PLAIN, PLAIN), period=0.45, paint="galvanised", cls=MINOR)
    a = row(x[::3], FLOOR - 0.27, OUTER)
    s.bars(a, a + T * (INNER - OUTER), X, 0.06, 0.4, shape=BARS, pat=(ZIGZAG, PLAIN, PLAIN), period=0.45, paint="galvanised", cls=FINE)
    for y in (0.5, 1.02, 1.6):
        s.bars(row(x, FLOOR + y, OUTER), row(np.minimum(x + 2.16, EAST), FLOOR + y, OUTER), T, 0.048, 0.048, shape=ROUND, paint="galvanised", cls=FINE)
    # Every third tube goes up to the deck and hangs through the floor
    far = np.arange(n) % 3 == 0
    foot = row(x, FLOOR - 0.3, OUTER)
    foot[far, 1] -= (0.9 + 1.9 * (np.arange(far.sum()) * 0.618 % 1)) * (abs(x[far] + 151.8) > 5)
    head = row(x, FLOOR + 1.95, OUTER)
    head[far, 1] = ROAD + 1.9
    s.bars(foot, head, T, 0.048, 0.048, shape=ROUND, paint="galvanised", cls=FINE)
    a = row(x[far], ROAD + 1.15, OUTER)
    s.bars(a, a + T * 5.2, X, 0.1, 0.1, shape=ROUND, paint="galvanised", cls=FINE)
    # The two stair towers
    for x0 in (WEST - 0.6, EAST - 6.0):
        w0, w1 = OUTER - 0.1, OUTER - 1.5
        for i in (0.0, 2.1, 4.2, 6.3):
            for w in (w0, w1):
                p = np.array([x0 + i, 0, w])
                s.bars([p + UP * (FLOOR - 0.4)], [p + UP * (ROAD + 3.6)], X, 0.05, 0.05, shape=ROUND, paint="galvanised", cls=FINE)
        for y in np.arange(FLOOR, ROAD + 3.4, 1.07):
            for w in (w0, w1):
                s.bars([[x0, y, w]], [[x0 + 6.3, y, w]], UP, 0.045, 0.045, shape=ROUND, paint="galvanised", cls=FINE)
            for i in (0.0, 2.1, 4.2, 6.3):
                s.bars([[x0 + i, y, w0]], [[x0 + i, y, w1]], UP, 0.045, 0.045, shape=ROUND, paint="galvanised", cls=CLOSE)
        m = (w0 + w1) / 2
        for k, y in enumerate(np.arange(FLOOR, ROAD + 1.0, 1.8)):
            lo, hi = (x0 + 1.4, x0 + 4.7)[:: 1 if k % 2 else -1]
            s.bars([[lo, y, m]], [[hi, y + 1.8, m]], T, 0.85, 0.07, paint="galvanised", pat=(PLAIN, TIES, PLAIN), period=0.24, cls=FINE)
            s.bars([[lo, y + 0.95, w1]], [[hi, y + 2.75, w1]], UP, 0.045, 0.045, shape=ROUND, paint="galvanised", cls=FINE)
        s.bars([[x0, ROAD + 1.3, m + 0.4]], [[x0 + 6.3, ROAD + 1.3, m + 0.4]], T, 2.2, 0.05, paint="plank", pat=(PLAIN, TIES, PLAIN), period=0.25, cls=FINE)
    machines(s)


def splice(s):
    """Phase one: two 30-foot plates, one on each side, drawn against the girder with some 450 bolts."""
    for side in (-1, 1):
        p = at(0, 0, side * (WIDE / 2 + 0.03))
        s.bars([p - X * 4.57], [p + X * 4.57], T, 0.05, 0.76, paint="new_plate", pat=(BOLTS, PLAIN, PLAIN), cls=MINOR)


def rods(s):
    """Phase two: eight rods, 3 inches thick, between steel weldments on both sides of the tear."""
    for end in (-1, 1):
        for side in (-1, 1):
            p = at(end * 6.4, 0, side * (WIDE / 2 + 0.34))
            s.bars([p - X * 0.7], [p + X * 0.7], T, 0.6, 0.74, paint="new_plate", pat=(BOLTS, BOLTS, BOLTS), cls=MINOR)
    for side in (-1, 1):
        for dy in (-0.24, -0.08, 0.08, 0.24):
            p = at(0, dy, side * (WIDE / 2 + 0.36))
            s.bars([p - X * 7.6], [p + X * 7.6], T, 0.076, 0.076, shape=ROUND, paint="galvanised", cls=MINOR)


def cover(s):
    """What stayed: plates over all four sides, painted, with bolts from end to end."""
    for side in (-1, 1):
        p = at(0, 0, side * (WIDE / 2 + 0.025))
        s.bars([p - X * 5.2], [p + X * 5.2], T, 0.05, 0.74, paint="m_fresh", pat=(BOLTS, PLAIN, PLAIN), cls=MINOR)
        q = at(0, side * (DEEP / 2 + 0.025), 0)
        s.bars([q - X * 5.2], [q + X * 5.2], T, 0.6, 0.05, paint="m_fresh", pat=(PLAIN, BOLTS, BOLTS), cls=MINOR)


STAGES = {"platform": platform, "splice": splice, "rods": rods, "cover": cover}


def build(site, along, across, channel):
    paints(site.paints)
    for name, stage in STAGES.items():
        site.steel.zone([AT[0] - 60, 0, AT[2]], along, across, name, channel)
        stage(site.steel)
