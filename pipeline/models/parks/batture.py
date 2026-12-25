"""Middle and south of Tom Lee Park: the memorial to the rescue of 1925, the listening circle, the overlook on its mound.

Places are read from the aerial picture of June 2025, shapes from photographs by the landscape architects.
"""
from .figures import bronze
from .kit import *
from .play import bench, boulders, handrail, spline, stand, wood_fence
import tom_lee  # noqa: E402

BASALT, BASALT_TOP = (58, 57, 58), (40, 40, 42)
GRANITE = (52, 50, 50)
PATINA = (96, 74, 55)  # brown bronze: a skin of patina with some shine of the metal below


def skin(b, lo, hi, way, **kw):
    """A strip between two lines of points, smooth along its length, that looks towards `way`."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    n = np.cross(np.gradient((lo + hi) / 2, axis=0), hi - lo)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    n *= np.sign((n * way).sum(1).mean()) or 1.0
    k = len(lo)
    tri = [q for i in range(k - 1) for q in ((i, i + 1, k + i + 1), (i, k + i + 1, k + i))]
    p = np.concatenate([lo, hi])
    if np.dot(np.cross(p[tri[0][1]] - p[tri[0][0]], p[tri[0][2]] - p[tri[0][0]]), n[0]) < 0:
        tri = [q[::-1] for q in tri]
    b.add(p, np.concatenate([n, n]), tri, mat=CLADDING, **kw)


def skiff(b, L=4.5, W=1.22, H=0.52):
    """Flat-bottomed boat along x with the bow at +x, gunwale at y = 0: three planks to a side, each lapped over the one below."""
    n = 17
    t = np.linspace(-1, 1, n)
    half = W / 2 * np.where(t < 0, 0.80 + 0.20 * np.cos(t * 1.5), np.cos(t * np.pi / 2 * 0.985) ** 0.62)
    top = 0.03 + 0.24 * np.maximum(t, 0) ** 2.2 + 0.06 * np.maximum(-t, 0) ** 2
    foot = -H + 0.30 * np.maximum(t, 0) ** 3.0
    x = t * L / 2
    line = lambda s, f, lap, tight=1.0: np.stack([x + 0.12 * f * np.maximum(t, 0) ** 3, foot + (top - foot) * f, s * (half * (0.80 + 0.20 * f) * tight + lap)], 1)
    for s in (-1, 1):
        out, up_ = np.array([0, 0.1, s]), np.array([0.0, 1, 0])
        for r, (f0, f1) in enumerate(((0.0, 0.34), (0.34, 0.67), (0.67, 1.0))):
            lap = 0.014 * r
            skin(b, line(s, f0, lap), line(s, f1, lap), out, color=(88, 67, 49), ao=0.62 + 0.18 * r)
            skin(b, line(s, f0, lap, 0.94), line(s, f1, lap, 0.94), -out, color=(74, 57, 43), ao=0.42 + 0.2 * r)
            if r:  # the lap itself, below outside and above inside
                skin(b, line(s, f0, lap - 0.014), line(s, f0, lap), -up_, color=(60, 47, 36), ao=0.5)
                skin(b, line(s, f0, lap - 0.014, 0.94), line(s, f0, lap, 0.94), up_, color=(74, 57, 43), ao=0.5)
        rail = line(s, 1.0, 0.014)
        b.tube(rail + [0, 0.012, 0], 0.03, sides=6, color=(112, 87, 62), mat=CLADDING)
    skin(b, line(-1, 0.0, 0), line(1, 0.0, 0), (0, -1.0, 0), color=(66, 51, 39), ao=0.5)
    skin(b, line(-1, 0.0, 0) + [0, 0.03, 0], line(1, 0.0, 0) + [0, 0.03, 0], (0, 1.0, 0), color=(70, 54, 41), ao=0.45)
    a, c = line(-1, 0.0, 0)[0], line(1, 0.0, 0)[0]
    e, d = line(-1, 1.0, 0.028)[0], line(1, 1.0, 0.028)[0]
    quad(b, [a, c, d, e], both=True, color=(88, 67, 49), mat=CLADDING)
    bow0, bow1 = np.array([x[-1] - 0.02, foot[-1] - 0.03, 0]), np.array([x[-1] + 0.16, top[-1] + 0.09, 0])
    b.beam(bow0, bow1, 0.12, 0.09, up=(1, 0, 0), caps=True, color=(100, 78, 57), mat=CLADDING)
    for c_, w in ((-1.55, 0.26), (-0.35, 0.24), (1.15, 0.24)):
        h = np.interp(c_, x, half) * 0.9
        b.box((c_, -0.13, 0), (w, 0.035, h * 2), color=(98, 76, 55), mat=CLADDING)
    return b


def swell(b, a, c, w, h, seed, n=26, m=9, color=(104, 91, 69)):
    """Bronze water: a low heap of waves from a to c (x, z), w wide, h high in the middle."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a
    L = np.linalg.norm(d)
    d /= L
    s = np.array([-d[1], d[0]])
    g = np.zeros((n, m, 3))
    for i in range(n):
        for j in range(m):
            u, v = i / (n - 1), j / (m - 1) * 2 - 1
            r = np.clip(1 - (2 * u - 1) ** 4, 0, 1) * np.clip(1 - v * v, 0, 1)
            half = w / 2 * np.sqrt(np.clip(1 - (2 * u - 1) ** 6, 0.02, 1))
            crest = 0.5 + 0.5 * np.sin(u * L * 3.4 + v * 1.7 + seed) * np.cos(v * 2.2 + u * L * 0.9)
            p = a + d * u * L + s * v * half
            g[i, j] = (p[0], h * r ** 0.6 * (0.45 + 0.62 * crest), p[1])
    nr = np.zeros_like(g)
    du, dv = np.gradient(g, axis=0), np.gradient(g, axis=1)
    nr = np.cross(dv, du)
    nr[nr[..., 1] < 0] *= -1
    nr /= np.maximum(np.linalg.norm(nr, axis=2, keepdims=True), 1e-9)
    tri = []
    for i in range(n - 1):
        for j in range(m - 1):
            p, q = i * m + j, (i + 1) * m + j
            tri += [(p, p + 1, q + 1), (p, q + 1, q)]
    v = g.reshape(-1, 3)
    e = np.cross(v[tri[0][1]] - v[tri[0][0]], v[tri[0][2]] - v[tri[0][0]])
    k = len(tri) // 2 + 3
    e = np.cross(v[tri[k][1]] - v[tri[k][0]], v[tri[k][2]] - v[tri[k][0]])
    if e[1] < 0:
        tri = [t[::-1] for t in tri]
    b.add(v, nr.reshape(-1, 3), tri, color=color, mat=CLADDING, ao=np.clip(0.6 + v[:, 1] / max(h, 0.1) * 0.4, 0.5, 1))


def wreck(b):
    """What is left of the side of the towboat: planks edge to edge that lean back together, their ends torn into splinters."""
    rng = np.random.default_rng(1925)
    side, w = np.array([0.76, 0, -0.65]), 0.232
    for k in range(11):
        foot = np.array([-3.15, 0.0, -1.70]) + side * w * k
        high = 0.75 + 1.75 * np.exp(-(((k - 3.0) / 3.0) ** 2)) + rng.uniform(-0.22, 0.22)
        lean = np.array([-0.40 + 0.012 * k, 1.0, -0.42]) / np.linalg.norm([-0.40 + 0.012 * k, 1.0, -0.42])
        out = np.cross(side, lean)
        out *= np.sign(out[1]) * 0.034 / np.linalg.norm(out)
        u = np.array([0.0, 0.17, 0.34, 0.52, 0.70, 0.86, 1.0])
        tip = high - np.array([0.10, 0.0, 0.26, 0.06, 0.33, 0.12, 0.30])[:: 1 if k % 2 else -1] * rng.uniform(0.6, 1.5, 7)
        shade = np.array((86, 68, 50)) * rng.uniform(0.80, 1.08)
        at = lambda i, h, o: foot + side * (w - 0.007) * u[i] + lean * h + o
        for i in range(6):
            for o in (out, -out):
                toward(b, [at(i, 0, o), at(i + 1, 0, o), at(i + 1, tip[i + 1], o), at(i, tip[i], o)], o, color=shade, mat=CLADDING, ao=(0.55, 0.55, 1, 1))
            quad(b, [at(i, tip[i], out), at(i + 1, tip[i + 1], out), at(i + 1, tip[i + 1], -out), at(i, tip[i], -out)], both=True, color=shade * 1.35, mat=CLADDING)
        for i, s in ((0, -1), (6, 1)):
            toward(b, [at(i, 0, out), at(i, 0, -out), at(i, tip[i], -out), at(i, tip[i], out)], side * s, color=shade * 0.8, mat=CLADDING, ao=0.7)


def memorial(b, f):
    """Tom Lee reaches from his skiff. Own axes: he faces -z (outwards), the bow points to -x."""
    top = 1.78  # gunwale above the paving
    for x, w in ((-1.25, 0.72), (0.0, 0.62), (1.25, 0.72)):
        b.box((x, 0.60, 0), (w, 1.24, 0.66), color=GRANITE, mat=STONE)
    b.box((0, 0.07, 0), (3.7, 0.14, 1.15), color=(70, 67, 65), mat=STONE)
    cast = MeshBuilder("cast")
    boat = MeshBuilder("boat")
    skiff(boat)
    cast.merge(boat, offset=(0, top, 0), yaw=np.pi)
    # A sill of bronze water between the stones and the hull
    sill = MeshBuilder("sill")
    swell(sill, (-2.0, 0.0), (2.0, 0.0), 1.30, 0.26, 4.0)
    cast.merge(sill, offset=(0, 1.14, 0))
    cast.box((0, 1.19, 0), (3.5, 0.10, 0.80), color=(92, 78, 56), mat=CLADDING)
    bronze(cast, "lee", 3600, at=(-0.75, top + 0.06, -0.30), scale=1.12, turn=180, color=PATINA, mat=CLADDING)
    # The man in the water, his skin paler and greener, and what is left of the towboat behind him
    swell(cast, (-3.5, -2.35), (0.9, -2.35), 2.1, 0.26, 2.2)
    bronze(cast, "rescued", 3200, at=(-0.80, 0.18, -2.05), scale=1.12, turn=180, color=(114, 101, 80), mat=CLADDING)
    wreck(cast)
    # The satin material draws sheets of facade: one point in the middle of a sheet has neither joint nor change of tone
    cast.uv = [np.tile([0.625, 1.3], (len(u), 1)) for u in cast.uv]
    b.merge(cast)
    # Plates with the bare facts on both long sides
    for z, r in ((0.335, 1), (-0.335, -1)):
        for x, lines in ((-1.25 * r, ("TOM LEE", "1885 - 1952")), (1.25 * r, ("8 MAY 1925", "32 LIVES SAVED"))):
            for k, s in enumerate(lines):
                f.text(s, (x, 0.86 - 0.16 * k, z + 0.004 * r), right=(r, 0, 0), cap=0.075 if k == 0 else 0.052, font="archivo-black", depth=0.006, color=(176, 146, 96), mat=METAL)


def stool(rng, chair=False):
    """Column of basalt, rough at the foot and polished on top."""
    b = MeshBuilder("stool")
    h = 0.86 if not chair else 1.0
    n = 11
    a = np.linspace(0, 2 * np.pi, n + 1)
    prof = [(0.43, 0.0), (0.41, 0.16), (0.37, 0.42), (0.335, h - 0.04), (0.31, h)]
    jag = 1 + rng.uniform(-0.07, 0.07, n)
    jag = np.append(jag, jag[0])
    rings = [np.stack([np.cos(a) * r * (1 + (jag - 1) * (1 - k / 4)), np.full(n + 1, y), np.sin(a) * r * (1 + (jag - 1) * (1 - k / 4))], 1) for k, (r, y) in enumerate(prof)]
    for k in range(4):
        for j in range(n):
            q = [rings[k][j], rings[k + 1][j], rings[k + 1][j + 1], rings[k][j + 1]]
            quad(b, q, color=np.array(BASALT) * (1 + 0.12 * ((j * 5) % 3 - 1)) if k < 2 else BASALT_TOP, mat=MATTE if k < 2 else PAINT, ao=0.75 + 0.06 * k)
    top = np.concatenate([rings[4][:-1], [[0, h - 0.015, 0]]])
    b.add(top, np.tile([0, 1.0, 0], (n + 1, 1)), [(j, n, (j + 1) % n)[:: 1] for j in range(n)], color=BASALT_TOP, mat=PAINT)
    if chair:
        for j in range(6):
            q0, q1 = a[j] + 0.6, a[j + 1] + 0.6
            p = lambda q, r, y: (np.cos(q) * r, y, np.sin(q) * r)
            quad(b, [p(q0, 0.31, h), p(q0, 0.27, h + 0.95), p(q1, 0.27, h + 0.95), p(q1, 0.31, h)], both=True, color=BASALT_TOP, mat=PAINT)
    return b


def listening(b, f, site):
    rng = np.random.default_rng(1130)
    c = np.array([-391.4, -1130.0])
    spots = []
    while len(spots) < 33:
        r, a = 7.0 * np.sqrt(rng.uniform(0.02, 1)), rng.uniform(0, 2 * np.pi)
        p = c + r * np.array([np.cos(a), np.sin(a)])
        if all(np.linalg.norm(p - q) > 1.62 for q in spots):
            spots.append(p)
    for k, p in enumerate(spots):
        stand(b, stool(rng, chair=k == 7), site, p[0], p[1], rng.uniform(0, 360))
    # Broken stone heaped along its outer side, a few large ones among the small
    heap = shapely.Polygon(tom_lee.HEAP)
    rubble(f, site, heap, 9.0, 40, low=0.14, high=0.42)
    for k in range(26):
        while not heap.contains(shapely.Point(p := rng.uniform(heap.bounds[:2], heap.bounds[2:]))):
            pass
        s = rng.uniform(0.40, 0.72)
        boulder(b, site.on(*p, s * 0.16), (s * 1.3, s * 0.72, s), 4000 + k, facets=0)


def timber_bench(b, site, e, n, turn, length=3.2, lift=0.03):
    """Precast blocks with a slatted timber seat, as along the shady walks."""
    m = MeshBuilder("bench")
    for z in (-length / 2 + 0.35, length / 2 - 0.35):
        m.box((0, 0.18, z), (0.42, 0.42, 0.55), color=(158, 152, 142), mat=CONCRETE, skip=("-y",))
    for k in range(4):
        m.beam((-0.225 + k * 0.15, 0.43, -length / 2), (-0.225 + k * 0.15, 0.43, length / 2), 0.13, 0.07, caps=True, color=(136, 108, 80), mat=WOOD)
    stand(b, m, site, e, n, turn, lift)


def grove_table(length):
    """Long table with rounded ends and a bench on either side, all precast."""
    b = MeshBuilder("grove")
    for x, w, y in ((0.0, 0.80, 0.76), (-0.72, 0.36, 0.46), (0.72, 0.36, 0.46)):
        L = length if x == 0 else length - 0.8
        shape = shapely.LineString([(x, -L / 2 + w / 2), (x, L / 2 - w / 2)]).buffer(w / 2, quad_segs=4)
        b.prism(shape, y - 0.09, y, color=(182, 178, 168), mat=CONCRETE)
        for z in np.linspace(-L / 2 + 0.8, L / 2 - 0.8, 3):
            b.box((x, (y - 0.09) / 2 - 0.05, z), (w * 0.5, y, 0.22), color=(140, 136, 128), mat=CONCRETE, skip=("+y", "-y"))
    return b


def overlook(b, f, site):
    """Bridge from the shoulder of the path to the mound, timber sills down its river side, stones along the walk below."""
    a, c = np.array([-429.2, -1169.6]), np.array([-411.4, -1164.5])
    y = 73.32 - NAVD
    d = (c - a) / np.linalg.norm(c - a)
    s = np.array([d[1], -d[0]])
    L = float(np.linalg.norm(c - a))
    w = 1.55
    deck = [a - s * w, c - s * w, c + s * w, a + s * w]
    b.prism(shapely.Polygon(site.ring(deck)), y - 0.12 - site.y, y - 0.03 - site.y, bottom=True, color=(96, 78, 62), mat=MATTE)
    v = [site.p(*p, y) for p in (deck[3], deck[2], deck[1], deck[0])]
    quad(b, v, uv=[(0, 0), (0, L), (2 * w, L), (2 * w, 0)], color=DECK, mat=WOOD)
    for o in (-1.25, 0.0, 1.25):
        p, q = a + s * o, c + s * o
        b.beam(site.p(*p, y - 0.36), site.p(*q, y - 0.36), 0.20, 0.46, color=(70, 54, 46), mat=PAINT)
    for p in (a + d * 1.2, c - d * 1.2):
        head = np.radians(np.degrees(np.arctan2(d[0], d[1])))
        x, _, z = site.p(*p, 0)
        b.box((x, y - 0.6 - 1.6 - site.y, z), (3.5, 3.2, 0.5), yaw=head, color=(170, 164, 152), mat=CONCRETE)
    for o in (-1, 1):
        p, q = a + s * o * (w - 0.06), c + s * o * (w - 0.06)
        railing(f, [(*np.subtract(p, (site.e, site.n)), y - site.y), (*np.subtract(q, (site.e, site.n)), y - site.y)], h=1.07, post=1.5, step=0.12, color=(52, 46, 42))
        b.beam(site.p(*p, y + 1.10), site.p(*q, y + 1.10), 0.16, 0.05, color=(166, 132, 96), mat=WOOD)
    # Sills to sit on, stepping down from the mound to the meadow
    for k in range(9):
        e = -437.0 - k * 1.5
        yy = float(np.interp(k, [0, 8], [73.0, 71.15])) - NAVD
        n0, n1 = -1172.8 - 0.25 * k, -1184.0 + 0.10 * k
        x, _, z = site.p(e, (n0 + n1) / 2, 0)
        b.box((x, yy - site.y - 0.06, z), (0.55, 0.52, n0 - n1), color=(178, 172, 160), mat=CONCRETE, skip=("-y",))
        b.box((x, yy - site.y + 0.24, z), (0.62, 0.08, n0 - n1), color=(150, 122, 92), mat=WOOD, skip=("-y",)) if k % 2 == 0 else None
    boulders(b, site, -420.6, -1171.0, -420.8, -1177.5, 2, 5, 71)
    boulders(b, site, -427.0, -1177.0, -426.2, -1181.0, 2, 3, 72)
    boulders(b, site, -421.8, -1179.0, -422.4, -1184.0, 2, 4, 73)


def uplight(b, site, lamps, candela):
    """Light of lamps in the ground (thousands of candela straight up) on all that has been drawn so far, baked into it."""
    at = np.stack([lamps[:, 0] - site.e, ground(lamps) + 0.05 - site.y, site.n - lamps[:, 1]], 1)
    for p, n, c, g in zip(b.p, b.n, b.c, b.g):
        d = p[:, None, :3] - at
        r = np.linalg.norm(d, axis=2)
        up_ = np.maximum(d[:, :, 1] / r, 0)
        klx = (candela * np.where(d[:, :, 1] > 0, 0.25 + 0.75 * up_, 0) * np.maximum(-(d * n[:, None]).sum(2) / r, 0) / r**2).sum(1)
        shine = klx * (((c[:, :3] / 255) ** 2.2) @ (0.2126, 0.7152, 0.0722)) / np.pi * (1 - 0.6 * g[:, 2] / 255)
        k = (shine > 1.5e-5) & (g[:, 0] == 0)
        g[k, 0] = [glow(v) for v in shine[k]]
        g[k, 1] = WITH_LAMPS


def borders(f, site):
    """Bands of small broken stone round the planting islands."""
    for k, (line, width) in enumerate(tom_lee.BORDERS):
        rubble(f, site, shapely.LineString(spline(line, 24)).buffer(width / 2, cap_style="flat"), 13.0, 80 + k)


def build(site):
    b, f = MeshBuilder("batture"), MeshBuilder("batture-fine")
    p, q = MeshBuilder("m"), MeshBuilder("mf")
    memorial(p, q)
    # He looks a little east of south, the bow points down the river
    stand(b, p, site, -427.0, -1074.0, 168, 0.045)
    stand(f, q, site, -427.0, -1074.0, 168, 0.045)
    # Round him 32 lamps let into the paving, one for each person he saved, which light him at night
    ring = np.array([(-426.6 + 4.32 * np.cos(x), -1075.6 + 4.32 * np.sin(x)) for x in 2 * np.pi * np.arange(32) / 32])
    lamp = MeshBuilder("lamps")
    lamp.lathe([(0.13, 0.0), (0.13, 0.012), (0.095, 0.012)], sides=12, color=(150, 122, 74), mat=METAL)
    lamp.lathe([(0.095, 0.011), (0.0, 0.011)], sides=12, color=(255, 228, 184), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    for part in (b, f):
        uplight(part, site, ring, 0.045)
    for p in ring:
        stand(f, lamp, site, *p, 0, 0.045)
    listening(b, f, site)
    borders(f, site)
    overlook(b, f, site)
    for e, n, t in ((-431.2, -1086.8, 100), (-427.2, -1086.4, 94), (-418.0, -1086.2, 90), (-411.8, -1086.6, 84), (-436.8, -1096.6, 118), (-444.0, -1101.0, 122)):
        timber_bench(b, site, e, n, t)
    # Curved seats on the arc plaza over the river
    for t in np.linspace(0.12, 0.88, 6):
        g = shapely.LineString([(-455.0, -1106.0), (-461.4, -1108.0), (-465.6, -1112.6), (-466.8, -1118.0), (-465.4, -1123.0)])
        s = t * g.length
        a, c = [np.array(g.interpolate(x).coords[0]) for x in (s - 1, s + 1)]
        timber_bench(b, site, *((a + c) / 2 + np.array([0.6, -0.4])), np.degrees(np.arctan2(*(c - a))), 1.9)
    for e, n, L in ((-458.3, -1202.2, 5.8), (-464.1, -1210.0, 8.6), (-467.9, -1218.0, 6.0), (-453.1, -1221.2, 6.2)):
        stand(b, grove_table(L), site, e, n, 82)
    stand(f, adirondack((170, 40, 44)), site, -404.4, -1012.2, 285)
    stand(f, adirondack((196, 70, 34)), site, -406.0, -1014.6, 300)
    return b, f
