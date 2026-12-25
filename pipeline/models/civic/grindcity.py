"""Grind City Brewing at 76 Waterworks Avenue: a shed of blue-grey sheet metal with the taproom and its deck, and the
brewhouse in a Quonset hut beside it.

Masses from lidar (2017): the hut is a half circle of 6.7 m radius to within 7 cm. Deck, umbrellas, paving and yard from the
aerial of June 2025. Doors, louvres, colours and strings of bulbs along the deck measured in a photograph shown by the
Downtown Memphis Commission; the other sides are reconstructed. Zero is 78 m above sea level.
"""
from town import *

SLATE, CREAM = dict(color=(112, 120, 134), mat=CORRUGATED), dict(color=(216, 208, 194), mat=METAL)
WHITE, BLACK_ = dict(color=(218, 219, 214), mat=CORRUGATED), dict(color=(34, 35, 38), mat=PAINT)
# What stands under the strings of bulbs is lit by them.
DECK, TABLE = dict(color=(118, 82, 70), mat=WOOD), dict(color=(230, 229, 222), mat=PAINT, light=0.0002)
Y = 1.6  # deck and taproom floor
HUT, R = 19.15, 6.69


def shed(m, r, eave, ridge):
    """A low gable of metal sheets, ridge north to south, with pale trim along the sloping edges."""
    u0, v0, u1, v1 = r[0][0], r[0][1], r[2][0], r[2][1]
    k = (u0 + u1) / 2
    for a, c, ya, yc in ((u0, k, eave, ridge), (k, u1, ridge, eave)):
        m.flat([up((a, v0), ya), up((c, v0), yc), up((c, v1), yc), up((a, v1), ya)], [(0, 1, 2, 3)], color=MEMBRANE, mat=METAL)
        for v, s in ((v0, -1), (v1, 1)):
            face = [up((a, v), eave), up((c, v), eave), up((k, v), ridge)]
            m.flat(face if s < 0 else face[::-1], [(0, 1, 2)], **SLATE)
            trim = [up((a, v + 0.05 * s), ya - 0.42), up((c, v + 0.05 * s), yc - 0.42), up((c, v + 0.05 * s), yc + 0.03), up((a, v + 0.05 * s), ya + 0.03)]
            m.flat(trim if s < 0 else trim[::-1], [(0, 1, 2, 3)], **CREAM)
    for i in (1, 3):
        rails(m, *side(r, i), [eave - 0.25], 0.27, 0.08, ends=False, **CREAM)


def hut(m, f, v0, v1, y=0.87):
    """The half cylinder with its flat ends and the dormers along its foot."""
    a = np.linspace(0, np.pi, 19)
    rim = np.stack([HUT + R * np.cos(a), y + R * np.sin(a)], 1)
    n = np.stack([np.cos(a), np.sin(a)], 1)
    pos = np.concatenate([np.stack([rim[:, 0], rim[:, 1], np.full(len(a), -v)], 1) for v in (v0, v1)])
    nrm = np.tile(np.stack([n[:, 0], n[:, 1], np.zeros(len(a))], 1), (2, 1))
    uv = np.concatenate([np.stack([np.full(len(a), v - v0), a * R], 1) for v in (v0, v1)])
    k = len(a)
    tri = [t for i in range(k - 1) for t in ((i, k + i, k + i + 1), (i, k + i + 1, i + 1))]
    m.add(pos, nrm, tri, uv=uv, **WHITE)
    for p, q in (((HUT + R, v0), (HUT + R, v1)), ((HUT - R, v1), (HUT - R, v0))):
        wall(m, p, q, FOOT, y + 0.05, color=(176, 172, 162), mat=CONCRETE)
    face = Polygon([(R, -2.0), *[(R * np.cos(x), R * np.sin(x)) for x in a], (-R, -2.0)])
    door = m.glazing(4.0, 3.9, 3.6, 3.5, lift=-0.15, recess=0.1, mull=(0, 0.58), bar=0.03, frame=(150, 152, 150), glass=(170, 172, 170), use=WAREHOUSE, level=0.0)
    for (p, q) in (((HUT - 1, v0), (HUT + 1, v0)), ((HUT + 1, v1), (HUT - 1, v1))):
        sheet(m, face, *on_wall(p, q, 1.0, y), (0, 1, 0), **WHITE)
        t, o, _ = axes(p, q)
        c = np.asarray(p, float) + t + o * 0.05
        wall(m, tuple(c - t * 2), tuple(c + t * 2), 0.6, 4.5, part=door, cols=1, rows=1, **CREAM)
    pane = m.glazing(1.3, 1.5, 0.9, 0.9, recess=0.06, mull=(0.45, 0), frame=(150, 152, 150), use=WAREHOUSE)
    for v, w in ((-20.4, 1.3), (-13.0, 1.3), (-6.4, 3.0), (2.8, 1.3), (10.0, 1.3)):
        r = rect(12.15, v - w / 2, 14.3, v + w / 2)
        wall(m, *side(r, 3), FOOT, 2.0, **WHITE)
        wall(m, *side(r, 3), 2.0, 3.4, part=pane, cols=1 if w < 2 else 2, rows=1, **WHITE)
        for i in (0, 2):
            wall(m, *side(r, i), FOOT, 3.4, **WHITE)
        lid(m, r, 3.4, color=MEMBRANE, mat=METAL)
    blk(m, 25.4, 28.0, -11.3, -8.1, FOOT, 3.3, **WHITE)
    for v in (-19.0, -4.6, 2.8, 17.6):
        f.lathe([(0.3, 6.2), (0.3, 6.9), (0.42, 6.9), (0.02, 7.15)], (22.9, 0.0, -v), sides=8, smooth=False, color=(170, 170, 166), mat=METAL)


def table(f, u, v, turn):
    """A round picnic table with four benches."""
    f.lathe([(0.02, Y + 0.7), (0.62, Y + 0.7), (0.62, Y + 0.76), (0.02, Y + 0.76)], (u, 0.0, -v), sides=10, smooth=False, **TABLE)
    f.box((u, Y + 0.35, -v), (0.14, 0.7, 0.14), skip=["+y", "-y"], **TABLE)
    for k in range(4):
        a = turn + k * np.pi / 2
        x, z = u + 0.98 * np.cos(a), v + 0.98 * np.sin(a)
        f.box((x, Y + 0.43, -z), (0.28, 0.06, 1.05), yaw=-a, **TABLE)
        for s in (-0.42, 0.42):
            f.box((x - s * np.sin(a), Y + 0.2, -(z + s * np.cos(a))), (0.26, 0.4, 0.06), yaw=-a, skip=["+y", "-y"], **TABLE)


def deck(m, f):
    """The terrace of brown boards with its prow towards the lawn, and the paved part beside it."""
    plan = Polygon([(-14.4, -8.8), (-14.4, -16.9), (-1.6, -16.9), (-1.6, -17.5), (3.5, -22.1), (8.2, -17.5), (8.2, -8.8)])
    m.prism(plan, -1.0, Y, bottom=False, top=False, **DECK)
    lid(m, plan, Y, light=0.00035, **DECK)
    blk(m, -22.6, -14.4, -19.2, -8.8, -1.0, 1.3, color=(196, 190, 178), mat=CONCRETE)
    for line in ([(-14.3, -9.0), (-14.3, -16.8), (-4.6, -16.8)], [(-1.5, -16.6), (-1.5, -17.5), (3.5, -21.95), (8.1, -17.45), (8.1, -9.0)]):
        railing(m, [(u, v, Y) for u, v in line], h=1.05, post=2.2, kind="solid", color=(222, 220, 212))
    stairs(m, (-3.1, -18.8), (-3.1, -16.9), 0.5, Y, 2.8, color=(150, 116, 100), mat=WOOD)
    for i, (u, v) in enumerate([(-11.0, -11.8), (-7.0, -11.6), (-9.0, -14.4), (1.6, -12.6), (4.6, -12.5), (2.6, -16.2), (5.4, -16.8)]):
        m.lathe([(1.45, Y + 2.3), (0.03, Y + 2.95)], (u, 0.0, -v), sides=8, smooth=False, color=(232, 231, 226), mat=MATTE, light=0.0004)
        m.lathe([(0.03, Y + 2.93), (1.45, Y + 2.28)], (u, 0.0, -v), sides=8, smooth=False, color=(200, 198, 192), mat=MATTE, ao=0.6, light=0.00012)
        m.tube([(u, Y, -v), (u, Y + 2.9, -v)], [0.03, 0.03], sides=5, color=(120, 118, 112), mat=METAL)
        table(f, u, v, 0.4 + i)
    for i, (u, v) in enumerate([(-2.6, -11.0), (-2.4, -14.4), (-12.4, -15.2)]):
        table(f, u, v, i)
    # Strings of bulbs from the wall to posts along the railing.
    posts = [(-14.2, -16.7), (-8.0, -16.7), (-1.6, -16.9), (3.5, -21.9), (8.0, -17.4)]
    for u, v in posts:
        f.tube([(u, Y, -v), (u, 5.3, -v)], [0.045, 0.04], sides=5, **BLACK_)
    for p, q in zip(posts, posts[1:]):
        festoon(f, [(*p, 5.2), (*q, 5.2)], sag=0.45, step=0.9)
    for p, q in zip([(-13.8, -8.95), (-8.0, -8.95), (-1.6, -8.95), (3.6, -8.95), (8.0, -8.95)], posts):
        festoon(f, [(*p, 5.35), (*q, 5.2)], sag=0.4, step=0.9)
    festoon(f, [(-14.0, -9.1, 5.3), (-8.0, -9.1, 5.3), (-1.6, -9.1, 5.3), (3.8, -9.1, 5.3), (9.6, -9.1, 5.3)], sag=0.25, step=0.9)


def build(m, f):
    warm = dict(use=SHOP + ONE_ROOM, shop=True, cool=0.0, blinds=0.0, level=0.026)
    hall = rect(-20.4, -8.8, 10.3, 21.9)
    rollup = m.glazing(3.3, 3.75, 3.05, 3.4, lift=-0.165, recess=0.12, mull=(3.05 / 3, 3.4 / 6), bar=0.07, frame=(226, 222, 212), **warm)
    front = m.glazing(3.7, 3.75, 3.4, 3.45, lift=-0.14, recess=0.08, mull=(0.85, 0), bar=0.07, frame=(30, 31, 33), **warm)
    # South side: two glazed fronts with doors, three glass doors that roll up, two louvres above.
    a, c = side(hall, 0)
    s = lambda u: u + 20.4
    wall(m, a, c, FOOT, Y, **SLATE)
    cells(m, a, c, Y, Y + 3.75, [(s(-16.6), 3.7, front), (s(-11.3), 3.3, rollup), (s(-4.85), 3.3, rollup), (s(1.4), 3.3, rollup), (s(6.1), 3.7, front)], **SLATE)
    wall(m, a, c, Y + 3.75, 6.55, **SLATE)
    for u in (-16.6, 6.1):
        p, q = [(u + d, -8.8) for d in (-1.7, 1.7)]
        rails(m, p, q, [Y + 0.66, Y + 2.05, Y + 2.72], 0.07, 0.03, back=0.08, **BLACK_)
        rails(m, p, q, [Y - 0.02, Y + 3.42], 0.1, 0.04, **BLACK_)
        ribs(m, p, q, [0.05, 2.52, 3.35], Y, Y + 3.45, 0.11, 0.04, top=False, **BLACK_)
    for u in (-9.35, -2.45):
        for y in np.arange(5.5, 6.5, 0.14):
            rails(f, (u - 0.6, -8.8), (u + 0.6, -8.8), [y], 0.07, 0.07, color=(214, 212, 204), mat=METAL)
    high = m.glazing(6.1, 1.8, 2.4, 1.0, recess=0.08, mull=(0.6, 0), frame=(150, 152, 150), use=WAREHOUSE)
    gate = m.glazing(4.6, 4.2, 3.4, 3.6, lift=-0.2, recess=0.1, mull=(0, 0.6), bar=0.03, frame=(150, 152, 150), glass=(166, 168, 166), use=WAREHOUSE, level=0.0)
    for i in (1, 2, 3):
        a, c = side(hall, i)
        wall(m, a, c, FOOT, 0.7, **SLATE)
        cells(m, a, c, 0.7, 4.9, [(9.0, 4.6, gate), (21.0, 4.6, gate)] if i == 2 else [], **SLATE)
        wall(m, a, c, 4.9, 6.55, part=high, cols=5, rows=1, **SLATE)
    shed(m, hall, 6.55, 7.65)
    hut(m, f, -22.1, 21.2)
    # Between them, and the wing to the west.
    for i in (0, 2):
        wall(m, *side(rect(10.3, 13.6, 14.0, 18.8), i), FOOT, 5.5, **WHITE)
    lid(m, rect(10.3, 13.6, 14.4, 18.8), 5.5, color=MEMBRANE, mat=METAL)
    r = rect(-27.1, 9.0, -20.4, 17.7)
    for i in (0, 2, 3):
        wall(m, *side(r, i), FOOT, 6.3, **SLATE)
    lid(m, r, 6.3, color=MEMBRANE, mat=METAL)
    # Malt bins, pipes and chillers in the yard on the parking side.
    steel = dict(color=(190, 194, 198), mat=METAL)
    for u, v, rad, y in ((28.6, 7.6, 1.25, 8.2), (29.0, 10.6, 0.95, 6.0)):
        m.lathe([(0.2, 1.4), (rad, 2.7), (rad, y), (0.1, y + 0.8)], (u, 0.0, -v), sides=16, smooth=False, **steel)
        for du, dv in ((-0.7, -0.7), (0.7, -0.7), (-0.7, 0.7), (0.7, 0.7)):
            m.beam((u + du * rad, 0.0, -v + dv * rad), (u + du * rad, 3.0, -v + dv * rad), 0.14, 0.14, **steel)
    m.tube([(28.6, 9.0, -7.6), (28.4, 9.5, -8.4), (26.8, 9.3, -12.6), (24.4, 6.0, -13.4)], [0.11] * 4, sides=6, **steel)
    m.tube([(29.0, 6.8, -10.6), (28.6, 7.6, -11.4), (25.2, 6.4, -12.2)], [0.11] * 3, sides=6, **steel)
    for u, v in ((31.4, 6.2), (31.4, 8.8), (30.9, 12.8)):
        blk(m, u - 1.0, u + 1.0, v - 0.9, v + 0.9, 0.0, 2.2, color=(168, 170, 168), mat=METAL)
    deck(m, f)
    plan = shapely.union_all([Polygon(hall), Polygon(rect(HUT - R, -22.1, HUT + R, 21.2)), Polygon(rect(10.0, 13.6, 14.0, 18.8)), Polygon(r)])
    return dict(places={"grindcity": ([tuple(p) for p in plan.exterior.coords[:-1]], 7.65)}, extra=[rect(-22.6, -19.2, 8.4, -8.8)])
