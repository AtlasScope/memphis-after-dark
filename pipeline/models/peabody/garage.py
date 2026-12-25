"""The Peabody Place garage behind Beale Street: open decks between cream piers, brick stair towers under white barrel
roofs, and two storeys of brick shops towards Handy Park.

Heights and plan come from the 2017 lidar, the bays of the east wall from the leaning aerial picture of 2025, the south
front from a photograph taken over Handy Park. The north and west walls repeat what the south front shows."""
from cars import rows
from kit import *
from offices import shopfront

DECK, SLOPE, RIM, MIDDLE, EAST = 14.8, 1.55, 16.0, 17.1, 14.45
LOW = -3.0  # foot of the walls: the streets fall by three metres round the block
CREAM = {"color": (196, 180, 148), "mat": CONCRETE}
RED = {"color": (134, 70, 52), "mat": BRICK}
WHITE = {"color": (206, 206, 200), "mat": PAINT}
GREEN = {"color": (48, 84, 72), "mat": PAINT}
OPEN = dict(deck=True, use=PARKING, frame=(150, 140, 120), mull=(0, 0))


def level(u, v=0.0):
    """Height of the top deck: level in the west, falling towards the east end."""
    return DECK - SLOPE * float(np.clip((u - 30) / 40, 0, 1))


def strip(b, p, q, lo, hi, **kw):
    """An upright quad from p to q whose lower and upper edges may slope. Seen from the right of the way from p to q."""
    b.flat([up(p, lo[0]), up(q, lo[1]), up(q, hi[1]), up(p, hi[0])], [(0, 1, 2, 3)], **kw)


def front(f, piers, rim=RIM, drop=0.0, seed=0.2, wide=(), slots=False, foot=LOW):
    """One wall of decks. piers: distances along the wall; every bay between two of them has four openings, or one if it is
    listed in wide or the wall has slots. drop: how much lower than usual the decks lie here."""
    for i, (a, c) in enumerate(zip(piers, piers[1:])):
        w, m = c - a, (a + c) / 2
        one = slots or i in wide
        n = 1 if one or w < 6 else 4
        clear = w - (3.9 if i in wide else 1.3 if slots else 1.5)
        at = [(m - clear / 2 + clear / n * (j + 0.5), clear / n - (0 if n == 1 else 0.62)) for j in range(n)]
        y0, y1 = 3.73 - drop, 13.63 - drop
        rows = 3
        if foot > 5:  # hidden behind the shops
            y0, rows = 3.73 + 6.6 - drop, 1
        f.bays(y0, y1, at, rows, 1.95, 0.45, a, c, sill=0.6, win=OPEN | {"seed": seed + 0.03 * i}, cell=(i * 4, 0), **CREAM)
        f.plane(y1, rim, a, c, **CREAM)
        if foot <= 5:
            f.cut([box(m - clear / 2, 0.95 - drop, m + clear / 2, 2.95 - drop)], foot, y0, a, c, depth=0.6, behind=dict(win=OPEN | dict(bay=round(clear * 16) / 16, storey=2.0, w=clear, h=2.0, recess=0.05, seed=seed + 0.03 * i), cols=1, rows=1, cell=(i, 9), color=(40, 42, 44)), **CREAM)
    lo = min(foot, 9.0)
    for k, s in enumerate(piers):
        m = min(max(s, 0.5), f.n - 0.5)
        f.block(m - 0.5, m + 0.5, lo, rim - 0.5, 0.24, 0.0, "tb", **CREAM)
        f.block(m - 0.62, m + 0.62, rim - 0.9, rim - 0.5, 0.36, 0.0, b=f.d, **CREAM)
    s0, s1 = piers[0], piers[-1]
    f.moulding([(0, 0), (0.14, 0.05), (0.26, 0.2), (0.26, 0.42), (0, 0.42)], rim - 0.42, s0, s1, **CREAM)


def barrel(b, r, y, rise, along, over=0.45, color=(210, 210, 204)):
    """A shallow white metal vault over the plan r = (u0, v0, u1, v1); along: the axis it runs in, "u" or "v"."""
    u0, v0, u1, v1 = r
    k = np.radians(np.linspace(0, 180, 9))
    if along == "u":
        m, h, a, c = (v0 + v1) / 2, (v1 - v0) / 2 + 0.25, u0 - over, u1 + over
        line = [(m - h * np.cos(t), y + rise * np.sin(t)) for t in k]
        at = lambda s, q, z: (s, z, -q)
    else:
        m, h, a, c = (u0 + u1) / 2, (u1 - u0) / 2 + 0.25, v0 - over, v1 + over
        line = [(m + h * np.cos(t), y + rise * np.sin(t)) for t in k]
        at = lambda s, q, z: (q, z, -s)
    kw = dict(color=color, mat=PAINT)
    for (q0, z0), (q1, z1) in zip(line, line[1:]):
        b.flat([at(a, q0, z0), at(c, q0, z0), at(c, q1, z1), at(a, q1, z1)], [(0, 1, 2, 3)], **kw)
        b.flat([at(a, q1, z1 - 0.12), at(c, q1, z1 - 0.12), at(c, q0, z0 - 0.12), at(a, q0, z0 - 0.12)], [(0, 1, 2, 3)], color=(120, 118, 112), mat=PAINT, ao=0.5)
    ends = [at(a + over, q, z) for q, z in line]
    fars = [at(c - over, q, z) for q, z in line]
    n = tuple(range(len(line)))
    b.flat(ends, [n[::-1]], **kw)
    b.flat(fars, [n], **kw)
    return b


def tower(S, r, top, along, street, slot, words=None):
    """Brick round a stair that shows through a tall slot towards the street: landings with solid cream parapets, one flight
    between each pair. street: which face of the plan has the slot. slot: (from, to) along that face."""
    b, d = S.b, S.d
    for i, f in enumerate(S.faces(r)):
        if i != street:
            f.plane(LOW, top, **RED)
            continue
        s0, s1 = slot
        floors = [y for y in (14.8, 11.5, 8.2, 4.9) if y < top - 2.0]
        high = floors[0] + 2.6
        f.cut([box(s0, 0.2, s1, high)], LOW, top, depth=0.5, **RED)
        f.plane(0.2, high, s0, s1, -2.6, color=(66, 64, 60), mat=CONCRETE, ao=0.45, light=0.004, prog=WITH_LAMPS)
        for e, back in ((s0, -0.5), (s1, -0.5)):
            S.face(f.p(e, back), f.p(e, -2.6)).plane(0.2, high, color=(110, 60, 46), mat=BRICK, ao=0.5) if e == s0 else S.face(f.p(e, -2.6), f.p(e, back)).plane(0.2, high, color=(110, 60, 46), mat=BRICK, ao=0.5)
        for y in floors:
            f.block(s0, s1, y - 0.2, y + 0.65, -0.12, -0.42, "lr", **CREAM)
            f.block(s0, s1, y - 0.3, y - 0.2, -0.12, -2.6, "lrt", color=(150, 144, 130), mat=CONCRETE)
            a, c = f.at(s0, y - 1.45, -0.9), f.at(s1, y - 2.6, -0.9)
            d.beam(a, c, 1.1, 0.3, color=(186, 176, 154), mat=CONCRETE)
            for o in (-0.36,):
                p = [f.at(s0, y - 1.3, o), f.at(s1, y - 2.45, o), f.at(s1, y - 1.5, o), f.at(s0, y - 0.35, o)]
                d.flat(p, [(0, 1, 2, 3)], color=(150, 148, 140), mat=LATTICE)
                d.beam(p[3], p[2], 0.07, 0.07, color=(150, 148, 140), mat=PAINT)
        shopfront(f, s0, s1, 0.2, floors[-1] - 0.3, 1.25, out=-0.5, color=(46, 82, 76), seed=0.35, level=0.02)
        f.block(s0 - 1.6, s0 - 0.25, 6.3, 12.3, 0.5, 0.0, **CREAM)
    for f in S.faces(r):
        f.moulding([(0, 0), (0.1, 0.05), (0.2, 0.18), (0.2, 0.3), (0, 0.3)], top - 0.3, **CREAM)
    barrel(b, r, top, 1.05, along)


def decks(S, ring):
    """The top deck with its two wells, the ramps in them, lines and lamps."""
    b, d = S.b, S.d
    wells = [(33.0, 0.0, 70.0, 18.5), (33.0, -30.7, 70.0, -18.9)]
    foot = lambda u, v=0.0: 11.25 + (13.22 - 11.25) * (u - 33) / 37  # the ramps climb towards the east
    masts = [(u, v) for v in (18.7, -18.8) for u in (-64.0, -41.5, -20.5, 3.0, 24.5, 46.5, 69.0)]
    top, pit = (Stalls(S, y, masts, 7.4, 19.0, color=(134, 129, 118)) for y in (level, foot))
    for v in (18.7, -0.1, -18.8):
        top.row((-70, v), (30, v), 38, 5.2, both=True)
    top.row((30, 36.4), (-70, 36.4), 38, 5.2).row((-70, -36.5), (30, -36.5), 38, 5.2)
    a, c = 33.2, 33.2 + 13.9 * 2.64
    for own, v, way in ((top, 36.4, -1), (top, 18.8, 1), (pit, 18.2, -1), (pit, 0.3, 1), (top, -0.3, -1), (top, -18.6, 1), (pit, -19.2, -1)):
        own.row((a, v) if way > 0 else (c, v), (c, v) if way > 0 else (a, v), 14, 5.0)
    whole = Polygon(ring).difference(shapely.union_all([box(*w) for w in wells])).buffer(-0.01)
    for u0, u1 in ((-90, 30), (30, 70), (70, 90)):  # it bends at 30 and at 70
        top.deck(whole.intersection(box(u0, -60, u1, 60)))
    for w in wells:
        pit.deck(box(*w))
    wall = dict(color=(178, 168, 146), mat=CONCRETE)
    for u0, v0, u1, v1 in wells:
        sides = [((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))] + ([((u0, v0), (u1, v0))] if v0 > -20 else [])
        for p, q in sides:
            t = np.subtract(q, p) / np.hypot(*np.subtract(q, p))
            o = np.array([t[1], -t[0]]) * 0.25  # away from the well
            y = [level(p[0]) + 1.0, level(q[0]) + 1.0]
            strip(b, q, p, (foot(q[0]), foot(p[0])), y[::-1], ao=0.7, **wall)
            strip(b, np.add(p, o), np.add(q, o), (level(p[0]), level(q[0])), y, **wall)
            b.flat([up(np.add(p, o), y[0]), up(np.add(q, o), y[1]), up(q, y[1]), up(p, y[0])], [(0, 1, 2, 3)], **wall)
    # The few cars of the June 2025 picture, all in the wells
    for own in rows(S, foot, [((a, 18.2), (c, 18.2), (0, -1), "wkg...k......."), ((a, 0.3), (c, 0.3), (0, 1), "bw............"), ((a, -19.2), (c, -19.2), (0, -1), ".wkgbkgk......")]):
        d.merge(own)
    for u, v in masts:
        b.tube([up((u, v), level(u)), up((u, v), 22.0)], 0.09, sides=5, color=(96, 98, 100), mat=PAINT)
        for e in (-0.75, 0.75):
            d.box(up((u, v + e), 22.0), (0.42, 0.16, 0.85), color=(90, 92, 94), mat=PAINT)
            d.box(up((u, v + e), 21.9), (0.34, 0.06, 0.7), color=(255, 240, 214), mat=LAMP, light=5.0, prog=WITH_LAMPS)


def shop_wall(f, y1, n, foot, seed=0.6, last=False):
    """Two storeys of brick with stone bands: glazed shops below, a wide window between two narrow ones above."""
    w = f.n / n
    f.cut([box(k * w + 0.95, foot + 0.15, (k + 1) * w - 0.95, foot + 3.9) for k in range(n)], LOW, 5.6, depth=0.45, **RED)
    for k in range(n):
        shopfront(f, k * w + 0.95, (k + 1) * w - 0.95, foot + 0.15, foot + 3.9, 2.1, out=-0.45, color=(46, 82, 76), seed=seed + 0.03 * k, level=0.02)
    sash = dict(bay=1.0, storey=2.09375, w=0.97, h=2.05, mull=(0, 1.35), frame=(34, 48, 46), glass=(30, 38, 42), recess=0.03, blinds=0.25, seed=seed)
    holes = []
    for k in range(n):
        m = (k + 0.5) * w
        three = [(-1.55, 0.6), (0, 0.6), (1.55, 0.6)] if last and k == n - 1 else [(-2.0, 0.48), (0, 1.05), (2.0, 0.48)]
        holes += [box(m + e - h, 7.0, m + e + h, 9.05) for e, h in three]
    f.cut(holes, 5.6, y1, depth=0.28, behind=dict(win=sash, color=(34, 48, 46)), **RED)
    f.rails([5.35], 0.3, 0.1, **CREAM)
    f.rails([9.15], 0.14, 0.05, b=f.d, **CREAM)
    f.block(-0.15, f.n + 0.15, y1 - 0.42, y1, 0.2, -0.3, **CREAM)
    f.ribs([k * w for k in range(1, n)], LOW, 9.9, 0.75, 0.12, b=f.d, **RED)


def shops(S):
    """The brick row before the south front, its wedge along B.B. King Boulevard and the vaulted hall at the corner."""
    b, d = S.b, S.d
    south = [(-59.3, -37), (-12, -37), (-12, -39.6), (-15.5, -39.6), (-15.5, -45.2), (-59.3, -50.7)]
    west = [(-75.3, -16.8), (-71.2, -16.8), (-71.2, -37), (-59.3, -37), (-59.3, -41.5), (-72.3, -41.5), (-72.3, -35.0), (-71.7, -32.0)]
    f = S.face(south[5], south[4])
    shop_wall(f, 11.1, 7, 0.1, last=True)
    S.face(south[4], south[3]).plane(LOW, 11.1, **RED)
    f = S.face(south[3], south[2])  # the service door
    f.cut([box(0.35, -0.2, 3.1, 4.3)], LOW, 10.3, depth=0.3, behind=dict(color=(112, 116, 120), mat=CORRUGATED), **RED)
    S.face(south[2], south[1]).plane(LOW, 10.3, **RED)
    f = S.face(west[0], west[7])
    shop_wall(f, 10.4, 3, 1.3, seed=0.7)
    f = S.face(west[6], west[5])
    shop_wall(f, 11.1, 1, 1.0, seed=0.75)
    S.face(west[7], west[6]).plane(LOW, 11.1, **RED)
    S.face(west[5], (-67.5, -41.5)).plane(LOW, 11.1, **RED)
    S.face(west[1], west[0]).plane(LOW, 10.4, **RED)
    for ring in (south, west):
        lid(b, ring, 9.75, color=(196, 194, 188))
        upright(b, grow(ccw(ring), -0.3), 9.75, 10.3, inward=True, color=(150, 120, 100), mat=BRICK)
    # Steel trellises on the roof, three of them along the parapet
    f = S.face(south[5], south[4])
    for s in (5.0, 24.0, 41.0):
        a, c = max(s - 3.5, 0.6), min(s + 3.5, f.n - 0.4)
        for o in (-0.5, -3.4):
            d.beam(f.at(a, 12.05, o), f.at(c, 12.05, o), 0.16, 0.24, **GREEN)
            for e in (a, (a + c) / 2, c):
                d.beam(f.at(e, 9.75, o), f.at(e, 12.0, o), 0.14, 0.14, up=(1, 0, 0), **GREEN)
        for e in np.linspace(a, c, 15):
            d.beam(f.at(e, 12.2, -0.2), f.at(e, 12.2, -3.7), 0.06, 0.12, **GREEN)
    # Corner hall: glass in cream frames under a white vault
    hall = (-67.5, -50.0, -59.3, -41.5)
    ring = [(-67.5, -41.5), (-67.5, -50.0), (-59.3, -50.0), (-59.3, -41.5)]
    for i, (p, q) in enumerate(zip(ring, ring[1:])):
        f = S.face(p, q)
        if i == 2:
            f.plane(9.0, 12.2, **CREAM)
            continue
        f.cut([box(0.9, 1.0, f.n - 0.9, 5.0), box(0.9, 6.0, f.n - 0.9, 11.2)], LOW, 12.2, depth=0.4, **CREAM)
        shopfront(f, 0.9, f.n - 0.9, 1.0, 5.0, 2.1, out=-0.4, color=(46, 82, 76), seed=0.81 + 0.02 * i, level=0.025, use=OFFICE + ONE_ROOM)
        f.plane(6.0, 11.2, 0.9, f.n - 0.9, -0.4, win=dict(bay=2.0, storey=2.59375, w=1.96, h=2.55, mull=(1.0, 0), frame=(46, 82, 76), glass=(32, 44, 48), recess=0.03, level=0.02, use=OFFICE + ONE_ROOM, shop=True, seed=0.84), color=(46, 82, 76))
        f.block(0.4, f.n - 0.4, 4.95, 5.15, 1.7, 0.0, **GREEN)
    barrel(b, hall, 12.15, 1.45, "v", over=0.3)


def place_garage():
    S = Site("peabody_place_garage")
    b = S.b
    ring = [(-79.4, 7.3), (-73.7, 7.3), (-73.7, -16.6), (-71.2, -16.6), (-71.2, -37), (33, -37), (33, -31), (79.3, -31), (79.3, 35.3), (68, 35.5), (68, 36.8), (-79.4, 36.8)]
    along = lambda a, *at: [abs(x - a) for x in at]
    # South: hidden to nine metres behind the shops, then the raised middle with its arch, then the bay beyond the tower
    f = S.face((-71.2, -37), (13.4, -37))
    front(f, along(-71.2, -71.2, -59.3, -47.4, -35.4, -23.5), foot=9.0)
    front(f, along(-71.2, -23.5, -10.5, 3.2, 13.4), rim=MIDDLE, seed=0.4, wide=(1,))
    m = 71.2 - 3.65
    f.poly(arched(m, 13.7, MIDDLE - 0.1, 19.5, 2.4, 14), 0.02, -0.6, **CREAM)
    f.poly(arched(m, 13.9, MIDDLE - 0.05, 19.6, 2.45, 14).difference(arched(m, 12.9, MIDDLE - 0.3, 19.05, 2.2, 14)), 0.3, -0.7, **CREAM)
    f.cut([box(m - 4.9, 0.0, m + 4.9, 3.0)], LOW, 3.4, m - 6.3, m + 6.3, out=0.1, depth=0.7, behind=dict(win=OPEN | dict(bay=9.8125, storey=3.0, w=9.8, h=3.0, recess=0.05, seed=0.51), color=(36, 38, 40)), **CREAM)
    f.block(m - 3.6, m + 3.6, 3.5, 4.55, 0.4, 0.0, color=(94, 120, 98), mat=PAINT)
    f.text(m, 3.84, "PEABODY PLACE PARKING", 0.4, 0.42, font="cabin", weight=700, depth=0.02, color=(214, 208, 176), mat=PAINT, light=0.05)
    front(S.face((21.3, -37), (33, -37)), [0, 11.7], seed=0.55)
    S.face((33, -37), (33, -31)).plane(LOW, RIM, **CREAM)
    front(S.face((33, -31), (79.3, -31)), [0, 11.5, 23.1, 34.7, 46.3], rim=EAST, drop=1.55, seed=0.6)
    front(S.face((79.3, -31), (79.3, 35.3)), along(-31, -31, -24.3, -19.5, -14.5, -5.5, -1, 4, 13, 18, 22.7, 35.3), rim=EAST, drop=1.55, seed=0.65, slots=True)
    f = S.face((68, 36.8), (-79.4, 36.8))
    front(f, along(68, 68, 56.2, 44.5, 32.8, 21.2), seed=0.7)
    front(f, along(68, 13, 1.2, -10.5, -22.3, -34, -45.5), seed=0.75)
    front(f, along(68, -59.3, -69, -79.4), seed=0.8)
    S.face((79.3, 35.3), (76, 35.3)).plane(LOW, EAST, **CREAM)
    front(S.face((-79.4, 36.8), (-79.4, 7.3)), [0, 9.8, 19.7, 29.5], seed=0.85)
    S.face((-79.4, 7.3), (-77.0, 7.3)).plane(LOW, RIM, **CREAM)
    front(S.face((-73.7, -0.7), (-73.7, -9.3)), [0, 8.6], rim=15.0, seed=0.9, wide=(0,))
    S.face((-71.2, -16.6), (-71.2, -37)).plane(9.0, RIM, **CREAM)
    decks(S, ring)
    # The parapet stands lower round the east end
    for part, y in (([(-79.4, 7.3), (-73.7, 7.3), (-73.7, -16.6), (-71.2, -16.6), (-71.2, -37), (33, -37), (33, -31)], RIM), ([(33, -31), (79.3, -31), (79.3, 35.3)], EAST), ([(68, 36.8), (-79.4, 36.8), (-79.4, 7.3)], RIM)):
        for p, q in zip(part, part[1:]):
            t = np.subtract(q, p) / np.hypot(*np.subtract(q, p))
            i = np.array([-t[1], t[0]]) * 0.3
            strip(b, np.add(q, i), np.add(p, i), (level(q[0]), level(p[0])), (y, y), color=(176, 164, 138), mat=CONCRETE, ao=0.8)
            b.flat([up(p, y), up(q, y), up(np.add(q, i), y), up(np.add(p, i), y)], [(0, 1, 2, 3)], **CREAM)
    f = S.face((-71.2, -37), (13.4, -37))
    f.plane(RIM, MIDDLE, 47.7, 84.6, -0.3, **CREAM)
    S.face((13.4, -36.7), (-23.5, -36.7)).plane(RIM - 1.2, MIDDLE, **CREAM)
    f.block(47.7, 84.6, MIDDLE - 0.02, MIDDLE, 0.0, -0.3, "f", **CREAM)
    tower(S, (13.4, -40.4, 21.3, -36.0), 19.0, "u", 0, (3.6, 6.1))
    tower(S, (13.0, 34.0, 21.2, 38.3), 18.95, "u", 2, (2.8, 5.3))
    tower(S, (-59.3, 34.0, -45.5, 38.3), 18.95, "u", 2, (5.6, 8.1))
    tower(S, (68.0, 34.0, 76.3, 38.3), 17.4, "u", 2, (2.8, 5.3))
    tower(S, (-77.5, -0.7, -71.6, 6.6), 18.95, "v", 3, (2.4, 4.9))
    tower(S, (-77.5, -16.6, -71.6, -9.3), 18.95, "v", 3, (2.4, 4.9))
    shops(S)
    S.place([(-79.4, 38.3), (-79.4, 7.3), (-77.5, 7), (-75.3, -16.8), (-72.3, -41.5), (-67.5, -50.0), (-59.3, -50.7), (-15.5, -45.2), (-12, -39.6), (21.3, -40.4), (33, -31), (79.3, -31), (79.3, 38.3)], 16)
    return S
