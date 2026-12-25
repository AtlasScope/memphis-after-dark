"""Between park and street, and up the bluff: bike share stations, stop platforms, cabinets, and the stairs at Huling and Butler.

Places and sizes from the aerial picture of June 2025; the black planters of the new street came a month later and are placed after
a photograph taken from the bluff. The stations are those of Explore Bike Share (OpenStreetMap names them);
how many bicycles stand there on an evening is made up, and so are their colours.
"""
from .cobbles import iron
from .kit import *
from .play import stand

STEP = (190, 186, 174)

# Middle, heading in degrees and length of the pads beside the cycle path; the docks with a bicycle, counted from the north end
# (None where the picture shows a bare pad); where the mast with map and panel stands, metres along and across
STATIONS = [((-56.3, -667.2), 16.7, 14.0, None, (-6.6, 0.3)), ((-300.2, -1041.9), 36.0, 17.4, (5, 6, 9, 11, 12), (8.0, -0.55)), ((-492.8, -1293.0), 39.0, 18.0, (0, 1, 2, 4, 5, 8), (-7.8, -2.8)), ((-575.7, -1392.3), 39.0, 11.2, None, None)]

# Raised platforms at the kerb of Riverside Drive with a ramp to the path: corners from the south-west on against the clock
PLATFORMS = [
    ([(-92.6, -733.4), (-88.4, -735.4), (-85.8, -730.0), (-89.9, -728.2)], [(-89.9, -728.3), (-87.3, -729.3), (-85.2, -725.1), (-87.6, -724.4)]),
    ([(-413.0, -1205.3), (-409.0, -1207.4), (-405.4, -1202.4), (-409.8, -1199.6)], [(-413.0, -1205.3), (-414.8, -1207.4), (-412.6, -1208.5), (-410.6, -1206.2)]),
]

# Concrete pads with cabinets: outline, then (east, north, heading, width, depth, height, colour) of what stands on it
BEIGE, FOREST = (176, 174, 160), (52, 70, 54)
PADS = [
    ([(-573.0, -1363.4), (-565.7, -1364.4), (-564.9, -1367.8), (-572.7, -1367.0)], [(-571.0, -1365.0, 95, 1.3, 1.0, 1.5, BEIGE), (-568.9, -1365.2, 95, 1.5, 1.2, 1.7, BEIGE), (-566.4, -1366.2, 95, 1.2, 1.1, 1.4, FOREST)]),
    ([(-454.3, -1246.4), (-452.0, -1244.9), (-450.6, -1247.6), (-452.8, -1249.4)], [(-452.5, -1247.2, 39, 1.5, 1.3, 1.35, FOREST)]),
    ([(-354.1, -1112.4), (-351.9, -1114.4), (-356.0, -1119.7), (-358.3, -1118.3)], [(-354.4, -1116.1, 38, 1.5, 1.3, 1.5, FOREST), (-356.4, -1118.4, 38, 0.8, 0.7, 1.3, BEIGE)]),
]

# Stairs as nodes (east, north, NAVD88 height above the ground there is taken): flights between them, landings where two are close
HULING = [(-149.0, -873.7), (-142.4, -877.6), (-141.4, -878.2), (-134.2, -882.3)]
HULING_TOP = [(-130.3, -884.2), (-124.5, -887.4)]
BUTLER = [(-317.6, -1115.3), (-307.5, -1122.4), (-306.4, -1123.2), (-300.2, -1128.0), (-299.2, -1128.8), (-293.8, -1132.5)]

# Broad steps of loose slabs at the south gate: middles and the bearing of their long side
SLABS = [(-631.5, -1392.5, 84), (-631.05, -1394.0, 78), (-630.5, -1396.0, 72), (-629.0, -1398.2, 66), (-627.55, -1399.8, 64), (-625.9, -1401.3, 64), (-624.3, -1402.8, 62), (-622.65, -1404.2, 62), (-621.1, -1405.4, 62), (-619.5, -1406.7, 66), (-618.4, -1408.1, 72), (-617.8, -1409.6, 78)]


@functools.cache
def bicycle():
    """City bicycle with a basket and a step-through frame, wheels along z, front to -z."""
    b = MeshBuilder("bicycle")
    dark, white, skirt = dict(color=(34, 36, 38), mat=PAINT), dict(color=(206, 208, 206), mat=PAINT), dict(color=(38, 92, 142), mat=PAINT)
    for z in (-0.54, 0.54):
        a = np.linspace(0, 2 * np.pi, 13)
        b.tube([(0, 0.34 + 0.33 * np.sin(t), z + 0.33 * np.cos(t)) for t in a], 0.022, sides=4, caps=False, **dark)
        arc = np.linspace(0.35, 2.7, 6)
        b.tube([(0, 0.34 + 0.375 * np.sin(t), z + 0.375 * np.cos(t)) for t in arc], 0.03, sides=4, **(skirt if z > 0 else white))
    for p, q, r in (((0, 0.34, 0.54), (0, 0.30, 0.10), 0.022), ((0, 0.30, 0.10), (0, 0.52, -0.34), 0.032), ((0, 0.30, 0.10), (0, 0.84, 0.26), 0.026), ((0, 0.34, 0.54), (0, 0.60, 0.20), 0.018), ((0, 0.34, -0.54), (0, 1.02, -0.36), 0.026)):
        b.tube([p, q], r, sides=5, caps=False, **white)
    b.box((0, 0.90, 0.29), (0.17, 0.07, 0.26), **dark)
    b.tube([(-0.29, 1.06, -0.20), (-0.10, 1.05, -0.36), (0.10, 1.05, -0.36), (0.29, 1.06, -0.20)], 0.014, sides=4, **dark)
    b.box((0, 0.86, -0.60), (0.34, 0.22, 0.24), skip=("+y",), **dark)
    b.box((0, 0.30, 0.10), (0.30, 0.03, 0.09), **dark)
    return b


def station(b, f, site, middle, head, length, bikes, mast):
    """Pad beside the cycle path with a row of docks on its far side and a mast that carries a map and a solar panel."""
    a = np.radians(head)
    d, s = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    m = np.array(middle)
    ends = [m - d * length / 2, m + d * length / 2]
    drape(b, site, ends, 2.2, lift=0.10, thick=0.3, step=4.5, color=(196, 192, 180), mat=CONCRETE)
    if bikes is not None:
        count = int((length - 1.6) / 1.05)
        t = np.linspace(0.8 - length / 2, length / 2 - 0.8, count)[::-1]
        for x in t[:-1] + np.diff(t) / 2:
            f.box(site.on(*(m + d * x - s * 0.62), 0.125), (0.34, 0.05, 1.0), yaw=a, color=(150, 152, 154), mat=METAL)
        for k, x in enumerate(t):
            post = site.on(*(m + d * x - s * 0.62), 0.10)
            f.box(np.add(post, (0, 0.42, 0)), (0.22, 0.84, 0.15), yaw=a, color=(196, 198, 198), mat=PAINT)
            f.box(np.add(post, (0, 0.88, 0)), (0.26, 0.10, 0.19), yaw=a, color=(38, 92, 142), mat=PAINT)
            if k in bikes:
                stand(f, bicycle(), site, *(m + d * x + s * 0.34), head - 90, 0.10)
    if mast is None:
        return
    x, y, z = site.on(*(m + d * mast[0] + s * mast[1]), 0.10)
    f.beam((x, y - 0.2, z), (x, y + 2.9, z), 0.10, 0.10, up=(1, 0, 0), color=(60, 64, 68), mat=PAINT)
    f.box((x, y + 1.15, z), (0.86, 1.5, 0.12), yaw=a, color=(38, 92, 142), mat=PAINT)
    f.box((x, y + 1.25, z), (0.74, 1.0, 0.135), yaw=a, color=(206, 204, 190), mat=PAINT)
    w, h = 0.62, 0.42  # the panel leans to the south
    quad(f, [(x - w, y + 2.78, z + h), (x + w, y + 2.78, z + h), (x + w, y + 3.16, z - h), (x - w, y + 3.16, z - h)], both=True, color=(22, 30, 52), mat=GLASS)


def platform(b, site, ring, ramp):
    """Kerb-high slab where a bus or a van can stop, and the slope from it down to the path."""
    top = float(np.mean([ground(p) for p in ring])) + 0.17
    b.prism(shapely.Polygon(ccw(site.ring(ring))), top - 1.2 - site.y, top - site.y, color=(188, 180, 164), mat=CONCRETE)
    p = [np.array(q) for q in ramp]
    low = [float(ground(q)) + 0.05 for q in p]
    v = [site.p(*p[0], top), site.p(*p[1], top if len(ring) == 4 else low[1]), site.p(*p[2], low[2]), site.p(*p[3], low[3])]
    n = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
    quad(b, v if n[1] > 0 else v[::-1], color=(196, 188, 172), mat=CONCRETE)


# Black planters on the hatching to both sides of the broad crossing below Huling: east, north, bearing of the long side
PLANTERS = [(-159.8, -856.7, 30), (-158.0, -856.8, 30), (-158.9, -855.2, 30), (-157.1, -855.3, 30), (-158.0, -853.7, 30), (-156.2, -853.8, 30),
            (-170.1, -874.0, 32), (-169.2, -875.6, 32), (-171.0, -875.5, 32), (-170.1, -877.0, 32), (-172.0, -876.9, 32), (-171.1, -878.5, 33)]


def pad(b, f, site, ring, boxes):
    y = float(np.quantile([ground(p) for p in ring], 0.7)) + 0.10
    b.prism(shapely.Polygon(ccw(site.ring(ring))), y - 1.6 - site.y, y - site.y, color=(190, 184, 170), mat=CONCRETE)
    for e, n, head, w, d, h, color in boxes:
        x, _, z = site.p(e, n, y)
        a = np.radians(head)
        b.box((x, y - site.y + h / 2, z), (w, h, d), yaw=a, color=color, mat=PAINT)
        f.box((x, y - site.y + h + 0.03, z), (w + 0.08, 0.06, d + 0.08), yaw=a, color=color, mat=PAINT)


def climb(b, f, site, nodes, width):
    """Flights with short landings between them, on the slope that the survey found, and an iron rail on either side."""
    p = np.array(nodes, float)
    y = np.array([float(ground(q)) for q in p]) + 0.10
    for i in range(1, len(p) - 1, 2):
        y[i] = y[i + 1] = (y[i] + y[i + 1]) / 2
    for i, (a, c) in enumerate(zip(p, p[1:])):
        d = (c - a) / np.linalg.norm(c - a)
        s = np.array([d[1], -d[0]])
        if i % 2:
            slab(b, site.ring([a - s * width / 2, c - s * width / 2, c + s * width / 2, a + s * width / 2]), y[i] - 0.8 - site.y, y[i] - site.y, color=(202, 198, 186), mat=CONCRETE)
        else:
            stairs(b, site.ring([a])[0], site.ring([c])[0], y[i] - site.y, y[i + 1] - site.y, width, color=STEP, mat=CONCRETE)
        for e in (-1, 1):
            o, q = s * e * (width / 2), s * e * (width / 2 + 0.22)
            lift = lambda t, k: site.p(*t, y[k] + 0.20)
            deep = lambda t, k: site.p(*t, y[k] - 0.9)
            for v in ([deep(a + q, i), deep(c + q, i + 1), lift(c + q, i + 1), lift(a + q, i)], [lift(a + o, i), lift(c + o, i + 1), lift(c + q, i + 1), lift(a + q, i)], [deep(a + o, i), deep(c + o, i + 1), lift(c + o, i + 1), lift(a + o, i)]):
                quad(b, v, both=True, color=(180, 176, 164), mat=CONCRETE)
            iron(b, f, site, [a + (o + q) / 2, c + (o + q) / 2], [y[i] + 0.2, y[i + 1] + 0.2], 0.92)


def loose_steps(b, site):
    """Pale slabs, each a little askew, that lead from the south gate down to the river."""
    p = np.array([q[:2] for q in SLABS])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    y0, y1 = float(ground(p[0])), float(ground(p[-1]))
    for k, (e, n, head) in enumerate(SLABS):
        y = max(y0 + (y1 - y0) * s[k] / s[-1], float(ground((e, n)))) + 0.09
        x, u, z = site.p(e, n, y - 0.21)
        block(b, (x, u, z), (3.1 if k else 2.3, 0.42, 2.25 if k else 1.4), 90 - head, seed=900 + k, color=(198, 194, 184), mat=CONCRETE, rough=0.02)


def build(site, near):
    """near: whether a place belongs to this group."""
    b, f = MeshBuilder("street"), MeshBuilder("street-fine")
    for row in STATIONS:
        if near(row[0]):
            station(b, f, site, *row)
    for ring, ramp in PLATFORMS:
        if near(ring[0]):
            platform(b, site, ring, ramp)
    for ring, boxes in PADS:
        if near(ring[0]):
            pad(b, f, site, ring, boxes)
    for nodes, width in ((HULING, 2.6), (HULING_TOP, 2.6), (BUTLER, 2.8)):
        if near(nodes[0]):
            climb(b, f, site, nodes, width)
    if near(SLABS[0][:2]):
        loose_steps(b, site)
    for e, n, head in PLANTERS:
        if near((e, n)):
            box = MeshBuilder("planter")
            box.box((0, 0.27, 0), (0.75, 0.74, 1.2), skip=("-y",), color=(26, 27, 29), mat=PAINT)
            box.flat([(-0.30, 0.642, 0.52), (0.30, 0.642, 0.52), (0.30, 0.642, -0.52), (-0.30, 0.642, -0.52)], [(0, 1, 2, 3)], color=(46, 40, 34), mat=MATTE)
            place(b, box, e, n, float(ground((e, n))), head, site)
    return b, f
