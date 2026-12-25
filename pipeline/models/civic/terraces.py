"""What lies round Civic Center Plaza: the sunken court east of Main Street, the terraced steps down to Second Street,
the lawn and the hedge that end it above the lanes behind, City Hall's planters along Adams Avenue, and all low plants.

Heights are above the plaza's own zero. Levels, risers and walls come from lidar (2017), surfaces from the aerial
photograph of June 2025. The kinds of plants and the copings are assumed; the tall grasses beside Main Street stand as in
photographs of September 2010. What the high wall beside the sunken court is for could not be found out.
"""
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

from kit import *

CAST = dict(color=(196, 188, 172), mat=CONCRETE)
WALL = dict(color=(176, 168, 156), mat=CONCRETE)
RED = dict(color=(176, 138, 126), mat=BRICK)
GRASS = dict(color=(92, 98, 66), mat=TURF)
SOIL = dict(color=(70, 62, 50), mat=MATTE)
ASPHALT = dict(color=(112, 111, 110), mat=MATTE)
SLABS = ((0.0, 0.0), (1.2, 1.2))


def drape(b, land, y, cell=3.0, **kw):
    """A surface that follows the ground, cut into squares small enough to bend with it."""
    u0, v0, u1, v1 = land.bounds
    for u in np.arange(np.floor(u0 / cell) * cell, u1, cell):
        for v in np.arange(np.floor(v0 / cell) * cell, v1, cell):
            lid(b, box(u, v, u + cell, v + cell).intersection(land), y, **kw)
    return b


def cover(b, r, y, h, seed=1, cell=0.75, color=(58, 76, 44)):
    """A mat of low evergreen shrubs with drawn leaves, falling to the soil round its edge. r: (u0, v0, u1, v1); y may be a function of u and v."""
    rng = np.random.default_rng(seed)
    nu, nv = (max(2, int(round((r[k + 2] - r[k]) / cell))) for k in (0, 1))
    u, v = np.meshgrid(np.linspace(r[0], r[2], nu + 1), np.linspace(r[1], r[3], nv + 1), indexing="ij")
    rise = h * rng.uniform(0.7, 1.15, u.shape)
    rise[[0, -1]] = rise[:, [0, -1]] = -0.04
    du, dv = np.gradient(rise, u[1, 0] - u[0, 0], v[0, 1] - v[0, 0])
    n = np.stack([-du, np.ones_like(du), dv], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    i, j = (k.ravel() for k in np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij"))
    q = lambda i, j: i * (nv + 1) + j
    tri = np.concatenate([np.stack([q(i, j), q(i + 1, j), q(i + 1, j + 1)], 1), np.stack([q(i, j), q(i + 1, j + 1), q(i, j + 1)], 1)])
    p = np.stack([u, (y(u, v) if callable(y) else y) + rise, -v], -1).reshape(-1, 3)
    tone = np.array(color) * rng.choice([0.78, 0.9, 1.0], (len(p), 1))
    b.add(p, n.reshape(-1, 3), tri, uv=LEAFY + np.stack([u - r[0], v - r[1]], -1).reshape(-1, 2), color=tone, mat=PLANTING)
    return b


def tuft(m, f, p, y, r, h, seed, plumes=8):
    """Tall ornamental grass: a ragged sheaf of stalks, blades that arch out of it and hang over, pale plumes above."""
    rng = np.random.default_rng(seed)
    foot, n = np.array(up(p, y)), 30
    straw = np.array([150, 144, 98])
    a = 2 * np.pi * (np.arange(n) + rng.uniform(-0.25, 0.25, n)) / n
    out = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
    # Every second fold lies back, so that light and shadow run along the stalks.
    fold = np.where(np.arange(n) % 2, 0.74, 1.0)
    tone = np.where(np.arange(n) % 2, 0.6, 0.98) * rng.uniform(0.85, 1.1, n)
    rows = [(0.36, 0.0, 0.35, 0.0), (0.52, 0.34, 0.65, 0.1), (0.8, 0.68, 0.9, 0.4), (1.06, 0.94, 1.0, 0.9)]
    ragged = np.where(np.arange(n) % 2, 0.84, 1.0) * rng.uniform(0.9, 1.1, n)
    v = np.concatenate([foot + out * (r * w * fold)[:, None] + np.stack([0 * a, h * t * (ragged if t > 0.9 else np.ones(n)), 0 * a], 1) for w, t, _, _ in rows] + [foot[None] + (0, 0.74 * h, 0)])
    d = np.concatenate([out + (0, e, 0) for *_, e in rows] + [[(0, 1.0, 0)]])
    i, j = (k.ravel() for k in np.meshgrid(np.arange(len(rows) - 1), np.arange(n), indexing="ij"))
    q = lambda i, j: i * n + j % n
    top = np.arange(n)
    tri = np.concatenate([np.stack([q(i, j), q(i + 1, j + 1), q(i, j + 1)], 1), np.stack([q(i, j), q(i + 1, j), q(i + 1, j + 1)], 1), np.stack([q(3, top), np.full(n, 4 * n), q(3, top + 1)], 1)])
    m.add(v, d / np.linalg.norm(d, axis=1, keepdims=True), tri, color=straw * np.append(np.tile(tone, 4), 0.6)[:, None], mat=MATTE, ao=np.append(np.repeat([k for *_, k, _ in rows], n), 0.6))
    for _ in range(36):
        x, k, reach, high = rng.uniform(0, 2 * np.pi), rng.random() ** 0.8, rng.uniform(0.9, 1.1) * r, rng.uniform(0.88, 1.1) * h
        d, s = np.array([np.cos(x), 0, np.sin(x)]), np.array([-np.sin(x), 0, np.cos(x)]) * rng.uniform(0.014, 0.026)
        c = [foot + d * reach * g + (0, high * t, 0) for g, t in ((0.62, 0.42), (0.5 + 0.4 * k, 0.88), (0.58 + 0.62 * k, 1.1 - 0.08 * k), (0.7 + 0.8 * k, 1.1 - 0.26 * k), (0.8 + 0.92 * k, 0.98 - 0.5 * k))]
        blade = np.array([c[0] + s, c[0] - s, c[1] + s, c[1] - s, c[2] + s, c[2] - s, c[3] + 0.7 * s, c[3] - 0.7 * s, c[4]])
        arch = [(2, 3, 5), (2, 5, 4), (4, 5, 7), (4, 7, 6), (6, 7, 8)]
        f.add(blade, np.tile((0.6 * d[0], 0.8, 0.6 * d[2]), (9, 1)), [(0, 1, 3), (0, 3, 2), *arch, *[t[::-1] for t in arch]], color=straw * rng.choice([0.78, 0.92, 1.08, 1.2]), mat=MATTE)
    for _ in range(plumes):
        x, lean = rng.uniform(0, 2 * np.pi), rng.uniform(0.1, 0.8)
        d = np.array([np.cos(x), 0, np.sin(x)])
        low, high = foot + d * r * lean * 0.7 + (0, h * 0.8, 0), foot + d * r * lean * 1.3 + (0, h * rng.uniform(1.32, 1.62), 0)
        for s in (np.array([0.05, 0, 0]), np.array([0, 0, 0.05])):
            stem, mid = low + (high - low) * 0.42, low + (high - low) * 0.68
            pts = np.array([low - 0.12 * s, low + 0.12 * s, stem + 0.12 * s, stem - 0.12 * s, mid + s, mid - s, high])
            one = [(0, 1, 2), (0, 2, 3), (3, 2, 4), (3, 4, 5), (5, 4, 6)]
            f.add(np.concatenate([pts, pts]), np.tile((0.4 * d[0], 0.9, 0.4 * d[2]), (14, 1)), [*one, *[(k[2] + 7, k[1] + 7, k[0] + 7) for k in one]], color=(222, 210, 180), mat=MATTE)


def dish(m, p, y, r=1.22, h=0.9):
    """A wide shallow bowl of glass fibre, as they stand along Front Street and Adams Avenue."""
    pr = [(0.45, -0.44), (0.51, 0.0), (0.61, 0.47), (0.97, 0.87), (1.0, 1.0), (0.86, 1.0), (0.78, 0.8), (0, 0.8)]
    return m.lathe([(r * a, h * b) for a, b in pr], center=up(p, y), sides=14, color=(150, 146, 138), mat=CONCRETE)


def bed(m, r, foot, top, wide=0.35, deep=0.1, kerb=WALL):
    """A low wall round a planter; returns what lies inside it. r: (u0, v0, u1, v1)."""
    ring = ccw(rect(*r))
    walls(m, ring, foot, top, **kerb)
    cap(m, ring, top, wide, **kerb)
    inner = grow(ring, -wide)
    for a, c in zip(inner, np.roll(inner, -1, 0)):
        m.wall((c[0], -c[1]), (a[0], -a[1]), top - deep, top, **kerb)
    return r[0] + wide, r[1] + wide, r[2] - wide, r[3] - wide


def grasses(m, f, r, seed):
    """A long planter beside Main Street with a row of tall grasses among low shrubs."""
    q = bed(m, r, -0.4, 0.62)
    lid(m, rect(*q), 0.54, **SOIL)
    cover(m, q, 0.54, 0.34, seed)
    mid, rng = (q[0] + q[2]) / 2, np.random.default_rng(seed)
    for k, v in enumerate(np.arange(q[1] + 1.0, q[3] - 0.7, 1.55)):
        tuft(m, f, (mid + rng.uniform(-0.45, 0.45), v + rng.uniform(-0.2, 0.2)), 0.54, rng.uniform(0.62, 0.85), rng.uniform(1.25, 1.6), seed * 100 + k)


def boxes(m, f, y):
    """Along Adams Avenue City Hall's platform holds five planters, whose trees were gone by 2025, three pairs of bowls between them, and a lawn in its corner."""
    for k, u in enumerate((-94.0, -82.0, -70.0, -57.8, -45.2)):
        q = bed(m, (u, -110.1, u + 5.6, -106.1), -0.4, y + 0.55, wide=0.5)
        lid(m, rect(*q), y + 0.45, **SOIL)
        cover(m, q, y + 0.45, 0.26, 70 + k, color=(66, 78, 48))
    for k, p in enumerate([(-97.4, -107.8), (-95.2, -107.8), (-73.4, -107.9), (-71.2, -107.9), (-49.0, -107.8), (-46.7, -107.8)]):
        dish(m, p, y, 1.02, 1.0)
        bush(f, p, y + 0.72, 0.8, 0.42, 80 + k, sprays=40)
    lid(m, rect(*bed(m, (-104.8, -110.6, -99.8, -104.4), -0.4, y + 0.14, wide=0.2, deep=0.05)), y + 0.1, **GRASS)


def cheek(m, a, c, y0, y1, wide=0.35, above=0.16, deep=0.5, **kw):
    """The sloping wall beside a flight of steps, its middle running from a at the foot up to c."""
    d = np.asarray(c, float) - a
    n = np.linalg.norm(d)
    side_ = Polygon([(0, y0 - deep), (n, y0 - deep), (n, y1 + above), (0, y0 + above)])
    sheet(m, side_, up(a, 0.0), (d[0], 0, -d[1]), (0, 1, 0), wide / 2, -wide / 2, **kw)
    sheet(m, shapely.affinity.scale(side_, -1, 1, origin=(n / 2, 0)), up(c, 0.0), (-d[0], 0, d[1]), (0, 1, 0), wide / 2, **kw)


def court(m, f, paving):
    """The sunken court: grass terraces behind low walls lead down round two sides of a paved floor, with a long stair at either end."""
    us, vs = [11.8, 13.5, 15.0, 16.6, 18.1], [-68.2, -69.9, -71.4, -73.0, -74.6]
    level = [0.16, -0.40, -0.89, -1.34, -1.76, -2.08]
    east, south, wide = 33.75, -86.2, 0.45
    foot, end = (19.1, -75.6), 31.3  # where the two stairs arrive; the northern terraces end beside the second one
    area = lambda u, v: box(u, south, end, v)
    for k, (u, v) in enumerate(zip(us, vs)):
        lid(m, area(u - wide, v + wide).difference(area(u, v)), level[k], slabs=SLABS, **CAST)
        if k:
            # The grass is banked up against the wall behind it.
            hi, lo = (us[k - 1], vs[k - 1]), (u - wide, v + wide)
            up_, down = level[k] + 0.18, level[k] - 0.02
            lid(m, [(hi[0], south), (lo[0], south), lo, hi], lambda u, v: np.interp(u, [hi[0], lo[0]], [up_, down]), **GRASS)
            lid(m, [hi, lo, (end, lo[1]), (end, hi[1])], lambda u, v: np.interp(v, [lo[1], hi[1]], [down, up_]), **GRASS)
        for a, c in (((u, south), (u, v)), ((u, v), (end, v))):
            wall(m, a, c, level[k + 1] - 0.4, level[k], **CAST)
    # The terraces end at the cheeks of the two stairs.
    cheek(m, (foot[0], south - 0.2), (us[0] - wide, south - 0.2), level[-1], level[0], above=0.2, deep=0.7, **WALL)
    cheek(m, (end + 0.17, foot[1]), (end + 0.17, vs[0] + wide), level[-1], level[0], above=0.2, deep=0.7, **WALL)
    stairs(m, (foot[0], -88.2), (us[0], -88.2), level[-1], level[0], 3.2, **CAST)
    stairs(m, ((end + 0.35 + east) / 2, foot[1]), ((end + 0.35 + east) / 2, vs[0]), level[-1], level[0], east - end - 0.35, **CAST)
    lid(m, shapely.union_all([box(us[0] - wide, -90.3, us[0], south), box(end, vs[0], east + 0.1, vs[0] + wide)]), level[0], slabs=SLABS, **CAST)
    blk(m, us[0] - wide, foot[0], -90.3, -89.8, -2.8, level[0] + 0.06, **WALL)
    floor = box(us[-1], -90.3, east, vs[-1]).difference(shapely.union_all([box(us[-1], -90.3, foot[0], south), box(end, foot[1], east, vs[-1])]))
    paving(m, floor, lambda u, v: level[-1] - 0.1, us[-1], vs[-1], sheer=floor.buffer(1))
    # A bench and a bed for the trees run along the wall of the house to the south.
    blk(m, foot[0], 21.6, -90.5, -89.2, -2.8, -1.72, **CAST)
    q = bed(m, (21.6, -90.5, east, -88.6), -2.8, -1.72)
    lid(m, rect(*q), -1.8, **SOIL)
    cover(m, q, -1.8, 0.4, 90)
    # A wall a metre and a half thick stands between the court and the lower yard behind the Fire Museum, a parapet north of it.
    for u0, u1, v0, v1, top in ((east, 35.35, -90.4, -69.4, 3.42), (35.35, 36.6, -69.8, -69.4, 1.3), (36.0, 36.6, -69.4, -61.4, 1.3)):
        blk(m, u0, u1, v0, v1, -2.8, top, **WALL)
        blk(f, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, top, top + 0.08, skip="", **CAST)
    lid(m, box(35.35, -82.0, 42.9, -69.8), lambda u, v: np.interp(v, [-80.0, -73.0, -69.8], [0.1, 0.0, -0.32]), slabs=SLABS, **CAST)


def steps(m, f):
    """Six short flights of brick with terraces between them, planted banks up to the county's podium, a stepped wall to the south."""
    south = -1.1
    # From, to, upper and lower level of each flight; how far north the terrace below it reaches.
    # Their feet lie a little further out than in the survey, which rounds every step into a slope.
    flights = [(58.3, 59.3, 0.12, -0.32), (62.8, 63.9, -0.49, -0.80), (67.2, 68.4, -1.02, -1.43), (71.9, 73.2, -1.67, -2.02), (76.5, 77.8, -2.31, -2.80), (81.0, 82.2, -2.95, -3.31)]
    reach = [2.1, 3.8, 5.2, 7.0, 8.4, 9.4]
    # Soil of the bank north of each terrace, at its front and at the podium's wall.
    soil = [(0.3, 0.42, 14.3), (-0.26, 0.2, 14.3), (-0.8, 0.05, 14.3), (-1.45, -0.6, 14.3), (-1.95, -1.2, 13.5)]
    for k, (u0, u1, hi, lo) in enumerate(flights):
        north = reach[max(k - 1, 0)]
        stairs(m, (u1, (south + north) / 2), (u0, (south + north) / 2), lo, hi, north - south, **RED)
        if k == len(flights) - 1:
            break
        end, down = flights[k + 1][0], flights[k + 1][2]
        lid(m, rect(u1, south, end, reach[k]), lambda u, v: np.interp(u, [u1, end], [lo, down]), slabs=((u1, south), (1.12, 1.3)), **CAST)
        a, c, (y0, y1, back) = u1 - (1.0 if k == 0 else 0.0), flights[k + 1][1], soil[k]
        y = lambda u, v: np.interp(v, [reach[k] + 0.3, back - 1.0], [y0, y1])
        # Its walls stand free towards the steps and towards the next bank; both are capped.
        wall(m, (a, reach[k]), (c, reach[k]), lo - 1.0, y0 + 0.12, **WALL)
        line = np.array([reach[k], reach[k] + 0.3, back - 1.0, back])
        tops = y(0, line) + 0.12
        sheet(m, Polygon([(0, lo - 1.0), (back - line[0], lo - 1.0), *zip((line - line[0])[::-1], tops[::-1])]), up((c, line[0]), 0.0), (0, 0, -1), (0, 1, 0), **WALL)
        for v0, v1, t0, t1 in zip(line, line[1:], tops, tops[1:]):
            m.flat([up((c - 0.3, v0), t0), up((c, v0), t0), up((c, v1), t1), up((c - 0.3, v1), t1)], [(0, 1, 2, 3)], **WALL)
        lid(m, rect(a, reach[k], c - 0.3, reach[k] + 0.3), y0 + 0.12, **WALL)
        r = (a, reach[k] + 0.3, c - 0.3, back)
        drape(m, box(*r), y, **SOIL)
        cover(m, r, y, 0.55, 40 + k)
    lid(m, rect(82.2, south, 88.0, 13.5), lambda u, v: np.interp(u, [82.2, 88.0], [-3.31, -3.50]) + np.interp(v, [9.4, 13.5], [0, 0.4]), slabs=((82.2, south), (1.4, 1.4)), **CAST)
    for u0, u1, top in ((59.5, 63.4, 0.45), (63.4, 69.4, -0.05), (69.4, 73.8, -0.62), (73.8, 78.0, -1.2), (78.0, 83.0, -1.9)):
        blk(m, u0, u1, south - 0.4, south, -4.2, top, **WALL)
        blk(m, u0 - 0.04, u1 + 0.04, south - 0.45, south + 0.05, top, top + 0.09, skip="", **RED)


def edges(m, f):
    """The lawn along the east side with the wall that holds it above the lane, and the hedge on the south side."""
    q = bed(m, (54.9, -61.0, 59.6, -3.8), -0.4, 0.94, deep=0.06, kerb=CAST)
    lid(m, rect(*q), 0.88, **GRASS)
    blk(m, 59.6, 60.1, -61.4, -1.5, -4.4, 1.04, **WALL)
    blk(m, 36.0, 60.1, -61.4, -61.0, -2.4, 0.42, **WALL)
    lid(m, rect(36.0, -61.0, 54.9, -59.0), 0.26, **SOIL)
    cover(m, (36.2, -60.9, 54.8, -59.2), 0.26, 0.72, 60, cell=0.65)
    # Under the trees north of it the paving ends at a planter level with the lawn.
    q = bed(m, (54.6, 3.1, 58.3, 10.6), -0.6, 0.62)
    lid(m, rect(*q), 0.54, **SOIL)
    cover(m, q, 0.54, 0.4, 61)


def lanes(m, ground):
    """The ground behind the wall: the drive from Second Street, the lane to the yard between the old police station and the Fire Museum."""
    y = lambda u, v: ground(u, v) + 0.1
    drape(m, shapely.union_all([box(62.0, -54.0, 68.0, -4.4), box(68.0, -16.6, 88.0, -4.4)]), y, **ASPHALT)
    drape(m, shapely.union_all([box(36.6, -69.4, 42.9, -61.4), box(42.9, -67.9, 62.0, -61.4), box(62.0, -64.3, 81.0, -54.0)]), y, slabs=SLABS, **WALL)
    drape(m, box(62.0, -4.4, 88.0, -1.1), y, slabs=SLABS, **CAST)
    # At the foot of the wall the ground rises in a narrow bank, overgrown with evergreens.
    us, vs = np.array([60.1, 60.6, 61.1, 61.6, 62.05]), np.arange(-61.5, -0.5, 0.5)
    h = np.array([[y(u, v) for v in vs] for u in us])
    top = RegularGridInterpolator((us, vs), gaussian_filter1d(maximum_filter1d(h, 5, axis=1), 2.0, axis=1), bounds_error=False, fill_value=None)
    cover(m, (60.1, -61.0, 62.05, -1.2), lambda u, v: top(np.stack([u, v], -1)), 0.34, 62, cell=0.65)
    # An island between the drive and the parked cars.
    drape(m, box(72.8, -13.7, 82.2, -10.9), lambda u, v: y(u, v) + 0.1, **WALL)
    drape(m, box(73.1, -13.4, 81.9, -11.2), lambda u, v: y(u, v) + 0.13, **GRASS)
