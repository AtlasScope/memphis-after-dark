"""People on the evenings that fill a place: a football crowd round the field, a summer audience on the lawn of the Shell.

They belong to the building as light belongs to it, and are there only while the programme of their area runs (see SHOWS in
build.py). How many come and who sits where is invented; the seats, stairs and openings are those of the stadium's model. A
stadium holds so many that each may cost ten triangles: coat, trousers, face and hair are what tells people from afar.
"""
from . import shell, stadium
from .kit import *  # noqa: F403

DUSKY = [(26, 28, 32), (34, 37, 44), (48, 50, 54), (62, 58, 54), (40, 46, 40), (74, 66, 58)]
TIGERS = [(22, 48, 122), (18, 38, 98), (30, 62, 150), (24, 46, 112), (112, 118, 126), (150, 154, 158), (196, 196, 192)]
VISITORS = [(134, 26, 34), (118, 22, 30), (150, 36, 42), (190, 186, 180), (40, 38, 40)]
SUMMER = [(196, 192, 184), (170, 60, 54), (44, 62, 104), (92, 128, 156), (62, 92, 66), (206, 176, 92), (40, 40, 44), (150, 110, 128), (128, 132, 136), (204, 200, 196), (184, 120, 74)]
TROUSERS = [(44, 54, 76), (52, 64, 90), (30, 31, 34), (92, 84, 70), (36, 42, 58)]
SHORTS = [(140, 124, 98), (62, 74, 98), (98, 100, 104), (48, 52, 60), (168, 160, 146)]
SKIN = [(206, 164, 134), (190, 144, 114), (150, 102, 76), (112, 74, 54), (84, 56, 42), (68, 46, 36)]
HAIR = [(26, 22, 20), (30, 25, 22), (44, 33, 26), (76, 56, 38), (120, 96, 66), (132, 128, 124)]
CAPS = [(26, 52, 128), (22, 40, 100), (150, 152, 156), (36, 38, 42), (190, 190, 186)]
COAT, LEGS, FACE, HEAD, SEAT = range(5)
GRID = 256.0  # corners stand on a grid of 1/256 m and look one of 72 ways, so that like figures repeat byte for byte in the file


class Figure:
    """Corners as metres to the right, up and behind the place somebody sits or stands on, and what is worn at each."""

    def __init__(self):
        self.p, self.t, self.worn = [], [], []

    def corners(self, worn, *points):
        first = len(self.p)
        self.p += points
        self.worn += [worn] * len(points)
        return list(range(first, len(self.p)))

    def face(self, *ring):
        """A flat piece, its corners counter-clockwise as seen from outside."""
        self.t += [(ring[0], a, b) for a, b in zip(ring[1:], ring[2:])]

    def limb(self, worn, rings, sides=6, top=None, turn=0.0):
        """A tube through (right, up, back, half width, half depth), from below. worn: one code, or one for every ring."""
        a = np.arange(sides) * 2 * np.pi / sides + turn
        rows = [self.corners(worn if np.isscalar(worn) else worn[k], *[(x + w * np.sin(q), y, z + d * np.cos(q)) for q in a]) for k, (x, y, z, w, d) in enumerate(rings)]
        for lo, hi in zip(rows, rows[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                self.face(lo[i], lo[j], hi[j], hi[i])
        if top:
            c = self.corners(worn if np.isscalar(worn) else worn[-1], top)[0]
            for i in range(sides):
                self.face(rows[-1][i], rows[-1][(i + 1) % sides], c)
        return rows

    def done(self):
        """Smooth normals, each corner's from the pieces that meet there."""
        p, t = np.array(self.p, float), np.array(self.t)
        n = np.zeros_like(p)
        f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        for k in range(3):
            np.add.at(n, t[:, k], f)
        return p, n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None], t, np.array(self.worn)


def far():
    """Somebody on a bench, seen from across the field: eight triangles."""
    f = Figure()
    knees = f.corners(LEGS, (-0.22, -0.12, -0.36), (0.22, -0.12, -0.36))
    left, right, back = f.corners(COAT, (-0.24, 0.57, -0.1), (0.24, 0.57, -0.1), (0.0, 0.55, 0.17))
    f.face(knees[1], knees[0], left, right)
    f.face(knees[0], back, left), f.face(back, knees[1], right), f.face(left, back, right)
    a, c = f.corners(FACE, (-0.1, 0.62, -0.13), (0.1, 0.62, -0.13))
    b, top = f.corners(HEAD, (0.0, 0.64, 0.09), (0.0, 0.93, -0.02))
    f.face(c, a, top), f.face(a, b, top), f.face(b, c, top)
    return f.done()


def close():
    """Somebody in the lower rows: shins and lap, a coat, a head with four sides."""
    f = Figure()
    feet = f.corners(LEGS, (-0.16, -0.42, -0.46), (0.16, -0.42, -0.46))
    knees = f.corners(LEGS, (-0.2, 0.08, -0.48), (0.2, 0.08, -0.48))
    lap = f.corners(COAT, (-0.21, 0.13, -0.08), (0.21, 0.13, -0.08))
    left, right, back = f.corners(COAT, (-0.24, 0.55, -0.07), (0.24, 0.55, -0.07), (0.0, 0.56, 0.16))
    f.face(feet[1], feet[0], knees[0], knees[1]), f.face(knees[1], knees[0], lap[0], lap[1]), f.face(lap[1], lap[0], left, right)
    f.face(lap[0], back, left), f.face(back, lap[1], right), f.face(left, back, right)
    a, c = f.corners(FACE, (0.0, 0.62, -0.14), (0.1, 0.66, -0.02))
    b, d = f.corners(HEAD, (0.0, 0.66, 0.1), (-0.1, 0.66, -0.02))
    top = f.corners(HEAD, (0.0, 0.92, -0.01))[0]
    for p, q in ((a, d), (d, b), (b, c), (c, a)):
        f.face(p, q, top)
    return f.done()


def standing(bulk=1.0):
    """On their feet, from boots to cap; players are broader for their pads."""
    f, w = Figure(), bulk
    for s in (-1, 1):
        f.limb(LEGS, [(0.1 * s, 0.0, 0.0, 0.06, 0.09), (0.1 * s, 0.48, -0.02, 0.07, 0.07), (0.09 * s, 0.88, 0.0, 0.1, 0.1)], 4, turn=np.pi / 4)
    f.limb(COAT, [(0, 0.82, 0.0, 0.18, 0.13), (0, 1.15, 0.0, 0.18 * w, 0.13), (0, 1.38, 0.0, 0.23 * w, 0.13 * w)], 6, (0, 1.5, 0.01))
    for s in (-1, 1):
        f.limb([FACE, COAT, COAT], [(0.27 * s * w, 0.84, -0.08, 0.04, 0.04), (0.27 * s * w, 1.12, 0.0, 0.05, 0.05), (0.2 * s * w, 1.4, 0.0, 0.06, 0.06)], 3)
    skull(f, 0.0, 1.47, 0.0)
    return f.done()


def skull(f, x, y, z):
    """Neck, face and hair; the hair covers the back from the ears up."""
    ring = [f.corners(FACE, *[(x + 0.05 * np.sin(q), y, z + 0.05 * np.cos(q)) for q in np.arange(6) * np.pi / 3 + np.pi / 6])]
    for h, r, d in ((0.1, 0.08, 0.095), (0.2, 0.08, 0.095)):
        row = []
        for q in np.arange(6) * np.pi / 3 + np.pi / 6:
            front = np.cos(q) < -0.3 and h < 0.15
            row += f.corners(FACE if front else HEAD, (x + r * np.sin(q), y + h, z + d * np.cos(q)))
        ring.append(row)
    top = f.corners(HEAD, (x, y + 0.265, z + 0.01))[0]
    for lo, hi in zip(ring, ring[1:]):
        for i in range(6):
            f.face(lo[i], lo[(i + 1) % 6], hi[(i + 1) % 6], hi[i])
    for i in range(6):
        f.face(ring[-1][i], ring[-1][(i + 1) % 6], top)


def camper(lean=0.0):
    """On a folding chair: low seat and back of cloth, somebody at ease in it."""
    f = Figure()
    s = [(-0.27, 0.4, -0.24), (0.27, 0.4, -0.24), (0.27, 0.34, 0.2), (-0.27, 0.34, 0.2)]
    k = [(-0.27, 0.34, 0.2), (0.27, 0.34, 0.2), (0.29, 0.86, 0.36), (-0.29, 0.86, 0.36)]
    for ring, out in ((s, 0.0), (k, 0.012)):
        f.face(*f.corners(SEAT, *ring))
        f.face(*f.corners(SEAT, *[(x, y - 0.01, z + out) for x, y, z in ring[::-1]]))
    for x in (-0.27, 0.27):
        for a, c in (((x, 0.0, -0.26), (x, 0.42, 0.18)), ((x, 0.0, 0.28), (x, 0.42, -0.24))):
            f.limb(HEAD, [(*a, 0.014, 0.014), (*c, 0.014, 0.014)], 3)
    seated(f, 0.42, lean, 0.03, 0.06)
    return f.done()


def sitter(lean=0.0):
    """On a blanket, the legs stretched out to the front."""
    f = Figure()
    seated(f, 0.12, lean, 0.12, -0.02, stretched=True)
    return f.done()


def seated(f, y, lean, x, back, stretched=False):
    for s in (-1, 1):
        if stretched:
            f.limb([FACE, LEGS, LEGS], [(0.13 * s, 0.07, -0.86, 0.05, 0.05), (0.12 * s, 0.24 + 0.1 * (s > 0), -0.44, 0.06, 0.06), (0.1 * s, y, -0.02, 0.09, 0.09)], 4)
        else:
            f.limb([FACE, LEGS, LEGS], [(0.12 * s, 0.04, -0.5, 0.05, 0.08), (0.12 * s, y + 0.07, -0.44, 0.06, 0.07), (0.1 * s, y + 0.06, 0.02, 0.09, 0.09)], 4)
    f.limb(COAT, [(0, y, 0.06, 0.18, 0.13), (lean * 0.4, y + 0.3, back + 0.08, 0.18, 0.12), (lean * 0.8, y + 0.52, back + 0.12, 0.22, 0.11)], 6, (lean, y + 0.63, back + 0.13))
    for s in (-1, 1):
        f.limb([FACE, FACE, COAT], [(0.14 * s, y + 0.2, -0.24, 0.035, 0.035), (0.27 * s, y + 0.24, back + 0.02, 0.04, 0.04), (0.21 * s + lean * 0.8, y + 0.52, back + 0.12, 0.055, 0.055)], 3)
    skull(f, lean, y + 0.6, back + 0.1)


def put(b, figure, at, heading, worn, **look):
    """Copies of one figure. at: (k, 3) scene points; heading: k ways to look, degrees counter-clockwise from east; worn: (k, codes, 3)."""
    p, n, t, code = figure
    at, k = np.asarray(at, float).reshape(-1, 3), len(at)
    if not k:
        return
    a = np.radians(np.round(np.broadcast_to(np.asarray(heading, float), (k,)) / 5) * 5)
    ahead = np.stack([np.cos(a), np.sin(a)], 1)
    right = np.stack([ahead[:, 1], -ahead[:, 0]], 1)
    snap = lambda q: np.round(q * GRID) / GRID

    def turn(q):
        plan = q[None, :, :1] * right[:, None] - q[None, :, 2:] * ahead[:, None]
        return np.stack([plan[..., 0], np.broadcast_to(q[:, 1], plan.shape[:2]), -plan[..., 1]], -1)

    pos = snap(turn(p)) + snap(at)[:, None]
    tri = (t[None] + (np.arange(k) * len(p))[:, None, None]).reshape(-1, 3)
    b.add(pos.reshape(-1, 3), turn(n).reshape(-1, 3), tri, color=np.asarray(worn, float)[:, code].reshape(-1, 3), **(dict(mat=MATTE, ao=0.85) | look))


def dress(rng, k, coats, legs=TROUSERS, caps=0.3, seats=((60, 62, 66),)):
    """What k people wear, by code. coats: a list, or one list for every person."""
    pick = lambda table, n=k: np.array(table, float)[rng.integers(len(table), size=n)]
    hair = np.where(rng.random(k)[:, None] < caps, pick(CAPS), pick(HAIR))
    return np.stack([pick(coats) if np.ndim(coats) == 2 else np.asarray(coats, float), pick(legs), pick(SKIN), hair, pick(seats)], 1)


def frame(b, low, high):
    """Two corners without a face fix how finely the mesh is stored: just the grid the figures stand on."""
    low = np.floor(np.asarray(low, float) * GRID) / GRID
    b.add([low, low + 65535 / GRID], [(0, 1, 0)] * 2, np.zeros((0, 3), int), mat=MATTE)


# The stadium ----------------------------------------------------------------------------------------------------------
def rows(B):
    """Every seat of the bowl: s and t of the oval, height above the field, how close to the field it counts (upper or lower)."""
    o = B.o
    first, last, doors, upper = stadium.openings(B)
    ang = lambda s: np.degrees(np.arctan2(*(o.at(s, 0.0).T[::-1]))) % 360
    hidden = shapely.Polygon([(47.0, 88.6), (36.0, 94.6), (12.0, 101.2), (-10.0, 100.9), (-31.0, 95.2), (-41.6, 89.5), (-48.4, 98.0), (0, 116), (52.6, 97.2)])
    s = np.arange(first + 0.6, last - 0.5, 0.53)
    clear = lambda s, at, w: np.min(np.abs(s[:, None] - np.asarray(at)[None]), 1) > w
    aisle, mouth, over = clear(s, doors, 0.9), clear(s, doors, 1.75), clear(s, [u + k * o.L for u in upper for k in (0, 1)], 1.85)
    for t in np.arange(-1.0, 52.0, 0.8):
        ok = aisle & (t < o.rim(s) - 0.6) & (mouth | (t > 4.7)) & (over | (t < 20.0) | (t > 24.6))
        q = s[ok]
        ok = ~shapely.contains_xy(hidden, *o.at(q, t).T) if len(q) else np.zeros(0, bool)
        yield q[ok], t - 0.14, float(stadium.height(t + 1e-3)) + 0.05, True
    s = np.arange(0.3, o.L, 0.53)
    a = ang(s)
    s, a = (x[clear(s, np.arange(41) * o.L / 40, 0.9)] for x in (s, a))
    chairs = ((a > 62) & (a < 118)) | ((a > 238) & (a < 302))
    wall = np.array([stadium.inner(x) for x in a])
    for t in np.arange(-5.3, -19.0, -0.8):
        h = float(stadium.height(t))
        for kind, dt, dh in ((~chairs, -0.13, 0.05), (chairs, 0.36, 0.44)):
            q = s[kind & (wall + 0.9 < t)]
            yield q, t + dt, h + dh, False


def full(S, B):
    """About half of the seats taken: close together along the sides, thin at the top and behind the goals, in small groups."""
    b, o, rng = S.main, B.o, np.random.default_rng(1965)
    groups = {True: [], False: []}
    for s, t, h, high in rows(B):
        if not len(s):
            continue
        q = o.at(s, t)
        a = np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360
        side = np.abs(np.sin(np.radians(a))) ** 1.5
        room = (0.42 + 0.5 * side) * np.interp(t, [-19, 4, 18, 34, 46], [1.0, 0.95, 0.66, 0.3, 0.12])
        party = np.cumsum(rng.random(len(s)) < 0.36)
        taken = (rng.random(party[-1] + 1)[party] < room) & (rng.random(len(s)) < 0.95)
        s, q, a = s[taken], q[taken], a[taken]
        look = 0.65 * -o._at(o.n, s) - 0.35 * q / np.linalg.norm(q, axis=1)[:, None]
        p = B(q + rng.normal(0, 0.05, q.shape))
        d = B(q + look) - B(q)
        # Colours: the home side, winter coats between them, the visitors in a corner of their own.
        r = rng.random(len(s))
        guests = (a > 22) & (a < 52)
        coat = np.where((r < np.where(guests, 0.7, 0.46))[:, None], np.where(guests[:, None], np.array(VISITORS)[rng.integers(5, size=len(s))], np.array(TIGERS)[rng.integers(7, size=len(s))]), np.array(DUSKY)[rng.integers(6, size=len(s))])
        groups[high].append((np.c_[p[:, 0], np.full(len(p), h + stadium.FIELD), -p[:, 1]], np.degrees(np.arctan2(d[:, 1], d[:, 0])) + rng.normal(0, 9, len(s)), coat))
    count = 0
    for high, figure in ((True, far()), (False, close())):
        at, heading, coat = (np.concatenate(x) for x in zip(*groups[high]))
        put(b, figure, at, heading, dress(rng, len(at), coat, caps=0.42))
        count += len(at)
    return count


def teams(S, B):
    """Both teams at the line of the 38 yards, the officials, and everybody who stands along the side lines."""
    b, rng = S.main, np.random.default_rng(2027)
    y = 0.9144
    line = 12 * y
    home = [(-0.9, 0), (-0.9, 1.4), (-0.9, -1.4), (-0.9, 2.8), (-0.9, -2.8), (-1.2, 4.6), (-1.4, -16.0), (-1.4, 17.5), (-1.9, 9.0), (-4.8, 0.2), (-5.0, 2.0)]
    away = [(0.9, 0.7), (0.9, -0.8), (0.9, 2.5), (0.9, -2.6), (4.4, 1.6), (4.6, -2.2), (4.2, 6.6), (3.0, -15.5), (5.0, 17.0), (12.5, 6.0), (12.0, -7.5)]
    field = stadium.FIELD + 0.18
    way = B(np.array([(1.0, 0.0)])) - B(np.array([(0.0, 0.0)]))
    base = float(np.degrees(np.arctan2(way[0, 1], way[0, 0])))
    spot = lambda q: (lambda p: np.c_[p[:, 0], np.full(len(p), field), -p[:, 1]])(B(np.asarray(q, float) + [0.0, 0.0]))
    pad, plain = standing(1.3), standing()
    for team, face, coat, legs, cap in ((home, 0.0, (24, 54, 140), (178, 182, 186), (150, 156, 164)), (away, 180.0, (196, 194, 188), (130, 26, 34), (134, 28, 36))):
        worn = dress(rng, 11, [coat], [legs])
        worn[:, HEAD] = cap
        put(b, pad, spot([(line + x, v) for x, v in team]), base + face + rng.normal(0, 6, 11), worn)
    worn = dress(rng, 7, [(188, 188, 184)], [(26, 27, 29)])
    worn[:, HEAD] = (24, 24, 26)
    put(b, plain, spot([(line - 11, 3), (line + 0.2, 24.0), (line + 0.2, -24.0), (line + 7, -1), (line + 19, 23.5), (line + 19, -23.5), (line + 24, 2)]), rng.uniform(0, 360, 7), worn)
    for side, coats in ((1, [(24, 54, 140), (22, 46, 118), (34, 36, 42), (120, 124, 130)]), (-1, [(196, 194, 188), (134, 28, 36), (40, 38, 40), (190, 188, 182)])):
        n = 74
        u = np.sort(rng.triangular(-24, 4, 24, n))
        v = side * (24.384 + 2.6 + np.abs(rng.normal(0, 1.1, n)))
        put(b, pad, spot(np.c_[u, v])[: n // 2], base - side * 90 + rng.normal(0, 25, n // 2), dress(rng, n // 2, coats, [(178, 182, 186) if side > 0 else (130, 26, 34)], 0.8))
        put(b, plain, spot(np.c_[u, v])[n // 2:], base - side * 90 + rng.normal(0, 35, n - n // 2), dress(rng, n - n // 2, coats, caps=0.6))


def football(S):
    B = stadium.Bowl(S)
    S.on(stadium.FIELD + 4.4)
    n = full(S, B)
    teams(S, B)
    p = np.concatenate(S.main.p)[:, :3]
    frame(S.main, p.min(0), p.max(0))
    S.fine, S.main = S.main, Builder(S.name)
    print(f"  {n} people in their seats")


# The Shell ------------------------------------------------------------------------------------------------------------
def lawn(S):
    """A summer evening before the Shell: folding chairs and blankets on the slope, a band of five on the stage."""
    F = S.frame(5945, 74, 23.4)
    b, rng = S.fine, np.random.default_rng(1936)
    S.on(float(S.ground(F(0, -30))))
    spill = Flood([F.at(u, -2.0, shell.Y + 6.0) for u in (-4.0, 5.6)], 900.0)
    look = dict(light=spill, prog=SHOW)
    front = np.array(F(shell.MID, -4.0))
    chairs, blankets, cloth = [], [], []
    v = -16.6
    while v > -48.5:
        wide = np.interp(-v, [16, 24, 49], [15.0, 24.0, 28.0])
        u = shell.MID - wide + rng.random() * 1.5
        while u < shell.MID + wide:
            n = int(rng.choice([1, 2, 2, 2, 3, 3, 4, 5]))
            step = 0.74
            free = abs(u + n * step / 2 - 0.5) > n * step / 2 + 1.0
            keen = np.interp(-v, [16, 32, 49], [0.97, 0.9, 0.5]) * np.interp(abs(u - shell.MID), [12, 28], [1.0, 0.6])
            if free and rng.random() < keen:
                if rng.random() < 0.68:
                    chairs += [(u + k * step, v + rng.normal(0, 0.12)) for k in range(n)]
                else:
                    w = max(1.5, n * 0.7 + 0.3)
                    cloth.append((u - 0.3, v - 0.75, u - 0.3 + w, v + 0.95))
                    blankets += [(u + (k + 0.5) * w / n - 0.3, v - 0.25 + rng.normal(0, 0.1)) for k in range(n)]
                    u += w - n * step
            u += n * step + rng.uniform(0.35, 1.2)
        v -= rng.uniform(1.7, 2.0)
    low = lambda q: GROUND.many(np.asarray(q, float) + np.asarray(S.origin))
    for seats, figures in ((chairs, [camper(x) for x in (-0.05, 0.0, 0.06)]), (blankets, [sitter(x) for x in (-0.08, 0.05)])):
        p = np.array([F(*q) for q in seats])
        at = np.c_[p[:, 0], low(p) + 0.03, -p[:, 1]]
        d = front - p
        heading = np.degrees(np.arctan2(d[:, 1], d[:, 0])) + rng.normal(0, 7, len(p))
        worn = dress(rng, len(p), SUMMER, SHORTS, 0.25, [(24, 50, 110), (112, 28, 34), (34, 74, 56), (40, 42, 46), (96, 98, 102)])
        which = rng.integers(len(figures), size=len(p))
        for k, f in enumerate(figures):
            put(b, f, at[which == k], heading[which == k], worn[which == k], **look)
    for i, (u0, v0, u1, v1) in enumerate(cloth):
        q = np.array([F(u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
        c = [(120, 40, 44), (52, 70, 110), (150, 138, 112), (58, 92, 78), (98, 74, 60)][i % 5]
        facing(b, np.c_[q[:, 0], low(q) + 0.05, -q[:, 1]], UP, color=c, mat=MATTE, **look)
    band(S, F, rng)
    print(f"  {len(chairs) + len(blankets)} people on the lawn")


def band(S, F, rng):
    """Drums at the back, a bass, two guitars and a singer, with their amplifiers and microphones."""
    b, y = S.fine, shell.Y + shell.STAGE
    lamps = Flood([F.at(u, -5.5, y + 6.5) for u in (-6.0, 0.8, 7.6)] + [F.at(u, 5.5, y + 4.6) for u in (-1.6, 3.2)], 260.0)
    glow = dict(light=lamps, prog=SHOW)
    man = standing(1.05)
    face = float(np.degrees(np.arctan2(*(np.array(F(0, -1)) - np.array(F(0, 0)))[::-1])))
    for i, (u, v, turn) in enumerate(((shell.MID, -2.8, 0), (-2.6, -1.4, 14), (4.4, -1.5, -12), (-1.4, 1.5, 8))):
        put(b, man, [F.at(u, v, y)], face + turn, dress(rng, 1, [(28, 28, 32), (110, 30, 34), (40, 52, 84), (182, 178, 168)], TROUSERS, 0.2), **glow)
        if i:  # an instrument across the body: its case and its neck
            c = [(150, 82, 34), (120, 24, 26), (196, 186, 160)][i - 1]
            b.box(F.at(u + 0.05, v - 0.17, y + 1.02), (0.42, 0.32, 0.07), yaw=F.heading, color=c, mat=PAINT, **glow)
            b.beam(F.at(u - 0.12, v - 0.19, y + 1.06), F.at(u - 0.85, v - 0.2, y + 1.36), 0.05, 0.05, color=(70, 46, 28), mat=WOOD, **glow)
        else:
            b.tube([F.at(u, v - 0.34, y), F.at(u, v - 0.34, y + 1.4), F.at(u, v - 0.16, y + 1.5)], 0.013, sides=5, color=(60, 62, 66), mat=METAL)
    drums = (2.2, 2.6)
    put(b, camper(), [F.at(drums[0], drums[1] + 0.55, y + 0.1)], face, dress(rng, 1, [(40, 42, 46)], TROUSERS, 0.0), **glow)
    prism(b, F.rect(drums[0] - 1.1, drums[1] - 1.0, drums[0] + 1.1, drums[1] + 1.1), y, y + 0.1, color=(40, 40, 42), mat=PAINT)
    for du, dv, h0, h1, r in ((0.0, -0.45, 0.1, 0.66, 0.28), (-0.5, -0.05, 0.45, 0.62, 0.18), (0.55, 0.0, 0.2, 0.62, 0.21), (-0.2, -0.55, 0.7, 0.92, 0.14), (0.22, -0.55, 0.7, 0.92, 0.15)):
        turned(b, F(drums[0] + du, drums[1] + dv), [(r, y + h0), (r, y + h1), (0.0, y + h1 + 0.005)], 10, color=(120, 24, 28), mat=PAINT, **glow)
    for du, dv, h in ((-0.8, -0.45, 1.05), (0.82, -0.5, 1.2), (-0.72, 0.1, 0.85)):
        turned(b, F(drums[0] + du, drums[1] + dv), [(0.23, y + h), (0.02, y + h + 0.03), (0.0, y + h + 0.03)], 10, color=(170, 130, 60), mat=METAL, **glow)
        b.tube([F.at(drums[0] + du, drums[1] + dv, y + 0.1), F.at(drums[0] + du, drums[1] + dv, y + h)], 0.012, sides=4, color=(150, 152, 154), mat=METAL)
    for u, v, w, h in ((-3.4, 1.6, 0.62, 0.62), (-1.9, 2.7, 0.62, 1.15), (4.9, 1.4, 0.7, 0.6)):
        b.box(F.at(u, v, y + h / 2), (w, h, 0.32), yaw=F.heading, color=(34, 33, 34), mat=MATTE, **glow)
    for u in (-3.0, shell.MID, 4.4):  # monitors on the floor before them
        b.box(F.at(u, -4.0, y + 0.17), (0.6, 0.34, 0.4), yaw=F.heading, color=(26, 26, 28), mat=MATTE, **glow)
