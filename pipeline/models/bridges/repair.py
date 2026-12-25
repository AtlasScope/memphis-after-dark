"""The repair of 2021 on the north tie girder of the east arch, in stages the app shows by date.

Known: the place of the fracture (WJE report of October 2021); a platform hung from the bridge deck (Kiewit); two 30-foot
plates on both sides of the girder, done by May 25; eight 3-inch rods between weldments in June and July; permanent plates
bolted over the place, which are still there. A photograph of the Arkansas department of transportation shows the platform
with a stair tower at either end and the machines on the closed lanes: their places were measured in it, with the joints
and hangers of the truss for a ruler, to about a metre near the camera and three on the far side. The machines themselves
are of the kinds in the photograph, not the very models."""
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
    p.add("booth_grey", [84, 92, 100], rough=0.6, rust=0.0, chalk=0.1)
    p.add("machine_glass", [18, 21, 24], rough=0.06, rust=0.0, chalk=0.0)
    p.add("tail_red", [150, 18, 16], rough=0.25, rust=0.0, chalk=0.0)
    p.add("tank_green", [34, 118, 72], rough=0.45, rust=0.05, chalk=0.1)
    p.add("tank_red", [178, 34, 30], rough=0.45, rust=0.05, chalk=0.1)
    p.add("plank", [156, 128, 92], rough=0.95, rust=0.0, chalk=0.2)


def at(dx, dy, dz):
    return AT + np.array([dx, dy, dz])


class Machine:
    """Something that stands on the road, in its own axes: forward along the bridge, up, to the right."""

    def __init__(self, q, x, z, ahead=1, y=ROAD):
        self.q, self.o, self.f = q, np.array([x, y, z]), X * ahead
        self.r = T * ahead

    def p(self, x, y, z):
        return self.o + self.f * x + UP * y + self.r * z

    def block(self, x0, x1, y0, y1, z0, z1, paint, cut=0.05):
        """A box with its upright edges and the rim of its top broken, as sheet metal is."""
        def ring_(y, e):
            a, b, c, d = x0 + e, x1 - e, z0 + e, z1 - e
            return np.array([self.p(x, y, z) for x, z in ((b, c + cut), (b - cut, c), (a + cut, c), (a, c + cut), (a, d - cut), (a + cut, d), (b - cut, d), (b, d - cut))])

        self.q.prism(ring_(y0, 0), ring_(y1 - cut, 0), PAINTED, paint, top=False, bottom=y0 > 0.2)
        self.q.prism(ring_(y1 - cut, 0), ring_(y1, cut), PAINTED, paint)

    def bar(self, a, b, w, h, paint):
        """A straight beam from one point to another, w wide to the side and h high."""
        a, b = self.p(*a), self.p(*b)
        d = unit(b - a)
        side = unit(np.cross(d, UP)) if abs(d[1]) < 0.95 else self.r
        self.q.box((a + b) / 2, d * np.linalg.norm(b - a) / 2, np.cross(side, d) * h / 2, side * w / 2, PAINTED, paint)

    def hull(self, side_, half, paint, cut=0.09):
        """A body from its outline seen from the right, points (forward, up) in the order that keeps it on the left."""
        import shapely

        shape = shapely.Polygon(side_)
        rim = shapely.geometry.polygon.orient(shape)
        small = shapely.geometry.polygon.orient(shape.buffer(-cut, join_style="mitre", mitre_limit=8))
        outer, inner = (np.array(s.exterior.coords)[:-1] for s in (rim, small))
        inner = np.array([inner[np.argmin(((inner - v) ** 2).sum(1))] for v in outer])
        n = len(outer)
        rows = [(outer, half - cut), (inner, half)]
        for sign in (1, -1):
            at_ = lambda pts, z: np.array([self.p(x, y, sign * z) for x, y in pts])
            ring0, ring1 = at_(*rows[0]), at_(*rows[1])
            for i in range(n):
                j = (i + 1) % n
                q = [ring0[i], ring0[j], ring1[j], ring1[i]]
                self.q.quad(*(q if sign > 0 else q[::-1]), PAINTED, paint)
            fan = [[0, i, i + 1] for i in range(1, n - 1)]
            self.q.raw(ring1, self.r * sign, outer, fan if sign > 0 else [f[::-1] for f in fan], PAINTED, paint)
        for i in range(n):
            (x0, y0), (x1, y1) = outer[i], outer[(i + 1) % n]
            z = half - cut
            self.q.quad(self.p(x0, y0, -z), self.p(x1, y1, -z), self.p(x1, y1, z), self.p(x0, y0, z), PAINTED, paint)

    def wheels(self, xs, z, size, wide, hub="machine_white"):
        """Tyres turned around their axles, with a rim set back in them."""
        r, n = size / 2, 14
        a = np.linspace(0, 2 * np.pi, n + 1)
        for x in xs:
            for e in (-1, 1):
                sheet = [(0.58 * r, 0.38, "tyre"), (0.62 * r, 0.5, "tyre"), (0.92 * r, 0.5, "tyre"), (r, 0.36, "tyre"), (r, -0.5, None)]
                for (r0, w0, paint), (r1, w1, _) in zip(sheet[:-1], sheet[1:]):
                    ring_ = lambda r_, w: np.array([self.p(x + r_ * np.cos(t), r + r_ * np.sin(t), e * (z + w * wide)) for t in a])
                    k0, k1 = ring_(r0, w0), ring_(r1, w1)
                    d = unit(np.array([(w1 - w0) * wide, r1 - r0, 0]))
                    nrm = np.array([(self.f * np.cos(t) + UP * np.sin(t)) * -d[0] + self.r * e * d[1] for t in a])
                    i = np.arange(n)
                    tri = np.stack([i, i + 1, i + n + 2, i, i + n + 2, i + n + 1], 1).reshape(-1, 3)
                    P = np.vstack([k0, k1])
                    if np.dot(np.cross(P[tri[0, 1]] - P[tri[0, 0]], P[tri[0, 2]] - P[tri[0, 0]]), nrm[0]) < 0:
                        tri = tri[:, ::-1]
                    self.q.raw(P, np.vstack([nrm, nrm]), np.zeros((2 * n + 2, 2)), tri, PAINTED, paint)
                for size_, w, face, paint in ((0.6 * r, 0.36, e, hub), (r, -0.5, -e, "tyre")):
                    disc = np.array([self.p(x + size_ * np.cos(t), r + size_ * np.sin(t), e * (z + w * wide)) for t in a[:-1]])
                    fan = [[0, i, i + 1] for i in range(1, n - 1)]
                    if np.dot(np.cross(disc[1] - disc[0], disc[2] - disc[0]), self.r * face) < 0:
                        fan = [f[::-1] for f in fan]
                    self.q.raw(disc, self.r * face, np.zeros((n, 2)), fan, PAINTED, paint)


def truck(q, x, z, paint, ahead=1):
    """A pickup from the vehicles of the city, at their middle level of detail."""
    from mesh_format import CARPAINT, GLASS as PANE, RUBBER
    from models.vehicles.build import make

    b, _ = make("worktruck.1")
    m = Machine(q, x, z, ahead)
    pos, nrm, look = (np.concatenate(v) for v in (b.p, b.n, b.c))
    tri = np.concatenate(b.i)
    dark = look[:, :3].max(1) < 70
    red = (look[:, 0] > 110) & (look[:, 1] < 70)
    kind = np.select([look[:, 3] == CARPAINT, look[:, 3] == PANE, look[:, 3] == RUBBER, red, dark], [0, 1, 2, 3, 4], 5)
    paints_ = (paint, "machine_glass", "tyre", "tail_red", "machine_dark", "machine_white")
    p = m.o + pos[:, :1] * m.r + pos[:, 1:2] * UP - pos[:, 2:3] * m.f
    n = nrm[:, :1] * m.r + nrm[:, 1:2] * UP - nrm[:, 2:3] * m.f
    for k, name in enumerate(paints_):
        t_ = tri[kind[tri[:, 0]] == k]
        if len(t_):
            used, back = np.unique(t_, return_inverse=True)
            q.raw(p[used], n[used], np.zeros((len(used), 2)), back.reshape(-1, 3), GLASS if k == 1 else PAINTED, name)


def lift(q, x, z):
    """A telescopic boom lift with the boom laid down over the road."""
    m = Machine(q, x, z)
    m.wheels((1.5, -1.5), 1.02, 1.08, 0.4, "lift_orange")
    m.block(-1.75, 1.75, 0.42, 0.86, -0.72, 0.72, "machine_dark")
    for e in (-1, 1):
        m.block(e * 1.5 - 0.16, e * 1.5 + 0.16, 0.4, 0.68, -0.85, 0.85, "machine_dark")
    m.block(-0.62, 0.62, 0.86, 1.08, -0.62, 0.62, "machine_dark", 0.12)
    m.hull([(-2.75, 1.16), (1.35, 1.1), (1.62, 1.32), (1.35, 1.78), (-0.6, 1.98), (-2.45, 1.98), (-2.82, 1.7)], 1.2, "lift_orange", 0.14)
    m.hull([(-2.7, 1.9), (-1.6, 1.9), (-1.5, 2.5), (-1.9, 2.78), (-2.6, 2.7)], 0.3, "boom_cream", 0.05)
    m.bar((-2.3, 2.5, 0), (4.6, 2.25, 0), 0.42, 0.52, "boom_cream")
    m.bar((4.5, 2.27, 0), (6.4, 2.2, 0), 0.34, 0.42, "boom_cream")
    m.bar((6.3, 2.22, 0), (8.0, 2.16, 0), 0.27, 0.34, "boom_cream")
    m.bar((7.95, 2.16, 0), (8.15, 1.0, 0), 0.2, 0.26, "lift_orange")
    m.block(8.1, 9.05, 0.42, 0.52, -1.22, 1.22, "lift_orange", 0.02)
    for y in (0.95, 1.3, 1.58):
        for a, b in (((8.12, -1.2), (9.03, -1.2)), ((9.03, -1.2), (9.03, 1.2)), ((9.03, 1.2), (8.12, 1.2)), ((8.12, 1.2), (8.12, -1.2))):
            m.bar((a[0], y, a[1]), (b[0], y, b[1]), 0.045, 0.045, "lift_orange")
    for x_ in (8.12, 9.03):
        for z_ in (-1.2, -0.4, 0.4, 1.2):
            m.bar((x_, 0.5, z_), (x_, 1.6, z_), 0.045, 0.045, "lift_orange")


def vehicles(book):
    """What stood on the closed lanes, as one mesh of its own: drawn only while the platform hung there."""
    q = Solid(book)
    truck(q, -177.3, -908.3, "truck_yellow")
    truck(q, -194.3, -908.4, "truck_yellow")
    truck(q, -163.9, -892.0, "machine_white")
    m = Machine(q, -163.9, -892.0)  # its bed carries a tank and lockers
    m.block(-2.75, -0.75, 0.95, 1.45, -0.98, -0.72, "machine_white")
    m.block(-2.75, -0.75, 0.95, 1.45, 0.72, 0.98, "machine_white")
    m.hull([(-2.6, 1.0), (-1.5, 1.0), (-1.32, 1.35), (-1.5, 1.72), (-2.6, 1.72), (-2.78, 1.35)], 0.45, "tank_green", 0.08)
    lift(q, -186.0, -902.1)
    m = Machine(q, -173.0, -900.6)  # a trailer with racks and tool boxes
    m.wheels((-0.45, 0.45), 1.1, 0.72, 0.24)
    m.block(-2.7, 2.7, 0.62, 0.8, -1.05, 1.05, "machine_dark")
    m.block(-2.55, -0.75, 0.8, 1.7, -0.92, 0.92, "machine_dark", 0.08)
    m.block(0.2, 1.0, 0.8, 1.35, -0.8, 0.1, "machine_dark", 0.08)
    m.hull([(1.4, 0.8), (2.1, 0.8), (2.2, 1.15), (2.1, 1.5), (1.4, 1.5), (1.3, 1.15)], 0.4, "tank_green", 0.06)
    m.bar((2.7, 0.7, 0), (4.0, 0.55, 0), 0.12, 0.12, "machine_dark")
    for z in (-1.02, 1.02):
        for y in (1.2, 1.62, 2.05):
            m.bar((-2.62, y, z), (2.62, y, z), 0.055, 0.055, "machine_dark")
        for x in (-2.6, -0.7, 1.0, 2.6):
            m.bar((x, 0.8, z), (x, 2.08, z), 0.055, 0.055, "machine_dark")
    for x, z in ((-152.7, -888.3), (-147.3, -894.6)):  # generators
        m = Machine(q, x, z)
        m.wheels((-0.4, 0.4), 0.76, 0.66, 0.2)
        m.block(-1.7, 1.7, 0.5, 0.68, -0.62, 0.62, "machine_dark")
        m.hull([(-1.72, 0.68), (1.72, 0.68), (1.72, 1.9), (1.5, 2.06), (-1.5, 2.06), (-1.72, 1.9)], 0.62, "machine_white", 0.07)
        for e in (-1, 1):  # grilles and doors
            m.block(-1.5, -0.7, 0.95, 1.75, e * 0.625 - 0.012, e * 0.625 + 0.012, "machine_dark", 0.01)
            m.block(-0.02, 0.0, 0.8, 1.9, e * 0.625 - 0.012, e * 0.625 + 0.012, "machine_dark", 0.005)
        m.bar((1.7, 0.6, 0), (2.9, 0.5, 0), 0.1, 0.1, "machine_dark")
    m = Machine(q, -199.4, -895.6)  # a booth on its trailer
    m.wheels((-0.9,), 0.7, 0.5, 0.16)
    m.block(-1.3, 1.9, 0.3, 0.45, -0.75, 0.75, "machine_dark")
    m.block(-0.58, 0.58, 0.45, 2.5, -0.58, 0.58, "booth_teal", 0.06)
    m.block(-0.6, 0.6, 2.5, 2.74, -0.6, 0.6, "machine_white", 0.14)
    m.block(-0.42, 0.42, 0.6, 2.4, -0.605, -0.575, "booth_grey", 0.01)
    m.block(-0.22, 0.22, 1.7, 2.05, -0.615, -0.6, "machine_white", 0.005)
    m = Machine(q, -191.7, -896.2)  # a small open car
    m.wheels((1.0, -1.05), 0.6, 0.64, 0.24)
    m.block(0.55, 1.6, 0.5, 1.0, -0.62, 0.62, "machine_dark", 0.12)
    m.block(-0.6, 0.6, 0.4, 0.58, -0.68, 0.68, "machine_dark")
    m.block(-0.5, 0.05, 0.58, 0.86, -0.6, 0.6, "machine_dark", 0.08)
    m.block(-0.62, -0.42, 0.8, 1.45, -0.6, 0.6, "machine_dark", 0.06)
    m.block(-1.75, -0.7, 0.62, 1.0, -0.7, 0.7, "lift_orange", 0.05)
    m.block(-0.78, 0.62, 1.9, 1.97, -0.66, 0.66, "machine_dark", 0.03)
    for z in (-0.62, 0.62):
        m.bar((-0.68, 0.6, z), (-0.68, 1.92, z), 0.055, 0.055, "machine_dark")
        m.bar((0.95, 0.95, z), (0.5, 1.92, z), 0.055, 0.055, "machine_dark")
        m.bar((-0.68, 1.35, z), (0.68, 1.3, z), 0.045, 0.045, "machine_dark")
    # Timber, a red tank between trestles, boxes, and steps over the wall in the middle
    for x, z, long, high, wide, paint in ((-192.6, -900.2, 2.6, 0.62, 1.0, "tank_red"), (-194.9, -900.5, 1.7, 0.75, 1.2, "plank"), (-196.3, -900.4, 0.9, 0.5, 1.1, "plank"),
                                          (-160.6, -899.3, 1.3, 0.6, 1.0, "plank"), (-158.4, -899.4, 1.2, 0.5, 1.0, "plank")):
        m = Machine(q, x, z)
        m.block(-long / 2, long / 2, 0.08, high, -wide / 2, wide / 2, paint, 0.02)
        if paint == "plank":  # crates: a lid that stands over, battens on the sides
            m.block(-long / 2 - 0.03, long / 2 + 0.03, high, high + 0.05, -wide / 2 - 0.03, wide / 2 + 0.03, paint, 0.01)
            for u in (-0.38, 0.0, 0.38):
                for e in (-1, 1):
                    m.block(u * long - 0.05, u * long + 0.05, 0.08, high, e * (wide / 2 + 0.012) - 0.012, e * (wide / 2 + 0.012) + 0.012, paint, 0.005)
    for x in (-194.2, -191.0):  # trestles
        m = Machine(q, x, -900.2)
        m.bar((0, 0.82, -0.7), (0, 0.82, 0.7), 0.1, 0.12, "plank")
        for z in (-0.55, 0.55):
            for e in (-1, 1):
                m.bar((e * 0.3, 0.0, z * 1.15), (0, 0.8, z), 0.09, 0.05, "plank")
    m = Machine(q, -197.4, -898.6)
    for k in range(4):
        m.block(-0.6, 0.6, 0.24 * (4 - k) - 0.05, 0.24 * (4 - k), -0.3 - 0.3 * k - 0.3, -0.3 - 0.3 * k, "plank", 0.01)
    for u in (-0.6, 0.6):
        m.bar((u, 0.02, -1.5), (u, 0.98, -0.3), 0.05, 0.24, "plank")
        for z, y in ((-1.45, 0.05), (-0.3, 0.95)):
            m.bar((u, y, z), (u, y + 0.95, z), 0.07, 0.07, "plank")
        m.bar((u, 1.0, -1.45), (u, 1.9, -0.3), 0.06, 0.1, "plank")
    q.size = [v * 0 for v in q.size]  # nothing of it is worth drawing from afar
    return q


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
