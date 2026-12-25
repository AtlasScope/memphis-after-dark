"""What stands between the houses: Elvis Presley Plaza, the arches over both ends, figures of light and police cameras on
the lamp posts. The posts themselves belong to the street lamps of the city (pipeline/lights.py)."""
import numpy as np
import shapely

import arch
import signs_east as se
import statues
from common import RAW
from kit import *
from kit import BLACK
from mesh_format import BRICK, CONCRETE, GLASS, METAL, PAINT, STONE
from neon import STROBE, Sign
from signs_west import LIST

TAN = (166, 148, 122)


def post(e, n):
    """The Beale Street lamp post next to a point, or the point itself if the lamps have not been laid out yet."""
    f = RAW / "lights.npz"
    if f.exists():
        z = np.load(f)
        d = np.hypot(z["e"] - e, z["n"] - n) + (z["kind"] != 7) * 1e3
        k = int(np.argmin(d))
        if d[k] < 9:
            return float(z["e"][k]), float(z["n"][k])
    return e, n


def elvis_plaza(bl):
    """Three round steps, a pebble-faced block, a rail, and a striding singer in bronze."""
    b, f = bl.m, bl.f
    flat = lambda e, n: float(bl.floor(e, n))
    centre = np.array([521.5, -557.2])
    y = 24.42
    bl.ground(y)
    q = centre - bl.origin
    ground = shapely.Polygon([(495, -540.5), (508, -539.5), (531.5, -547.6), (545, -553), (536, -559), (528, -563.5), (521, -565), (513, -563), (504, -553)])
    rays = shapely.union_all([shapely.LineString([centre + 4.2 * np.array([np.cos(a), np.sin(a)]), centre + 40 * np.array([np.cos(a), np.sin(a)])]).buffer(0.19, cap_style="flat") for a in np.radians(np.arange(8, 368, 30))])
    ring = shapely.Point(centre).buffer(8.6).difference(shapely.Point(centre).buffer(8.25))
    strips = shapely.union_all([rays, ring]).intersection(ground)
    steps = shapely.Point(centre).buffer(4.1)
    lift = lambda k: lambda e, n: flat(e, n) + k
    paved(f, bl, ground.difference(strips).difference(steps), lift(0.05), 2.4, color=TAN, mat=CONCRETE)
    paved(f, bl, strips.difference(steps), lift(0.055), 2.4, color=(108, 64, 54), mat=BRICK)
    kw = {"color": (150, 134, 110), "mat": CONCRETE}
    for k, r in enumerate((4.3, 3.9, 3.5)):
        b.lathe([(r, -1.0 if k == 0 else 0.17 * k), (r + 0.03, 0.17 * (k + 1) - 0.03), (r, 0.17 * (k + 1)), (r - 0.45 if k < 2 else 0.0, 0.17 * (k + 1))], center=(q[0], y, -q[1]), sides=48, **kw)
    top = y + 0.51
    face = np.array([0.36, 0.93])
    face /= np.hypot(*face)
    s = np.array([face[1], -face[0]])
    block = lambda w, d, r: shapely.Polygon([q + s * w + face * d, q - s * w + face * d, q - s * w - face * d, q + s * w - face * d]).buffer(-r).buffer(r, quad_segs=5)
    pebble = {"color": (150, 116, 84), "mat": STONE}
    b.prism(block(1.32, 0.98, 0.34), top - 0.1, top + 1.24, **pebble)
    b.prism(block(1.38, 1.04, 0.36), top + 1.24, top + 1.33, color=(128, 86, 66), mat=STONE)
    statues.stand(b, "singer", (*q, top + 1.33), face, 1.66, 3600)
    # Dark rail in eight sides
    rail = {"color": (40, 48, 58), "mat": PAINT}
    pts = [q + 2.95 * np.array([np.cos(a), np.sin(a)]) for a in np.radians(np.arange(22.5, 382.5, 45)) + np.arctan2(face[1], face[0])]
    for p, r in zip(pts, [*pts[1:], pts[0]]):
        for h, w in ((1.08, 0.07), (0.98, 0.03), (0.1, 0.04)):
            b.beam(arch.up(p, top + h), arch.up(r, top + h), w, w * 0.8, **rail)
        b.beam(arch.up(p, top), arch.up(p, top + 1.08), 0.07, 0.07, **rail)
        n = 15
        for k in range(1, n):
            c = p + (r - p) * k / n
            wide = 0.16 if k in (5, 10) else 0.028
            f.box((c[0], top + 0.54, -c[1]), (wide, 0.88, 0.022), yaw=float(np.arctan2((r - p)[1], (r - p)[0])), **rail)
    # Low walls to sit on, round the south side
    for a0, a1 in ((188, 252), (288, 352)):
        a = np.radians(np.linspace(a0, a1, 12))
        out = [centre + 8.6 * np.array([np.cos(t), np.sin(t)]) for t in a]
        inn = [centre + 8.15 * np.array([np.cos(t), np.sin(t)]) for t in a[::-1]]
        g = shapely.Polygon(bl.rel([*out, *inn]))
        base = min(flat(*c) for c in out)
        b.prism(shapely.geometry.polygon.orient(g), base - 0.6, base + 0.55, color=(172, 166, 150), mat=CONCRETE)
    fr = Front(bl, centre - s * 0.9 + face * 1.0, centre + s * 0.9 + face * 1.0, top)
    if (fr.right[0] * s[0] - fr.right[2] * s[1]) < 0:
        fr = Front(bl, centre + s * 0.9 + face * 1.0, centre - s * 0.9 + face * 1.0, top)
    glow = Sign("elvis_lamps", "street", "dusk")
    glow.floor = top
    for d in (-1, 1):  # two ground lamps before the block
        p = centre + s * 1.7 * d + face * 2.3
        aim = np.array([centre[0], top + 2.9, -centre[1]]) - [p[0], top + 0.15, -p[1]]
        aim /= np.linalg.norm(aim)
        c = p - bl.origin
        f.tube([np.array([c[0], top + 0.12, -c[1]]), np.array([c[0], top + 0.12, -c[1]]) + aim * 0.2], 0.08, sides=8, color=BLACK, mat=METAL)
        glow.tube([np.array([p[0], top + 0.12, -p[1]]) + aim * 0.21], "bulb", 0.05)
        glow.lamp(np.array([p[0], top + 0.12, -p[1]]) + aim * 0.25, 1100, "bulb", face=aim)
    bl.place("elvis_plaza", "Elvis Presley Plaza", "Bronze of the singer in mid-stride, put up in 1997 in place of an older statue that had suffered from souvenir hunters; this figure is a stand-in in the same place and size.", ring=[centre + 4.2 * np.array([np.cos(t), np.sin(t)]) for t in np.linspace(0, 2 * np.pi, 13)[:-1]], top=5.0)


def arches(bl, key, inward, name):
    """Lattice arch across the street on its two surveyed posts; inward: direction from the outside into the district."""
    posts = [np.array(p, float) for p in LIST[key]["posts"]]
    d = np.asarray(inward, float) / np.hypot(*inward)
    left = np.array([-d[1], d[0]])
    a, c = sorted(posts, key=lambda p: -(p @ left))
    y = float(bl.floor(*((a + c) / 2))) + 0.02
    se.arch_sign(bl, key, a, c, y)
    w = (a - c) / np.hypot(*(a - c)) * 0.2
    ring = [a + w + d * 0.4, c - w + d * 0.4, c - w - d * 0.4, a + w - d * 0.4]
    bl.place(key, name, "Steel arch with the street's name in lit blue letters, one of two set up at the ends of the district in 2018.", ring=ring, top=7.4, base=y + 5.0)


def figures(bl, spots):
    """Guitars and players in white rope light, hung on the street side of the posts."""
    for k, (e, n, dx, dy) in enumerate(spots):
        e, n = post(e, n)
        se.post_figure(bl, f"figure_{int(e)}", (e, n), float(bl.floor(e, n)), (dx, dy), "guitar" if k % 2 == 0 else "player")


def cameras(bl, spots):
    """White boxes of the police with two blue flashes on top, on posts at the crossings."""
    f = bl.f
    for k, (e, n) in enumerate(spots):
        e, n = post(e, n)
        y = float(bl.floor(e, n)) + 5.2
        q = np.array([e, n]) - bl.origin
        g = Sign(f"camera_{int(e)}", "police", "always")
        g.floor = y - 5.2
        a = -0.11 if e > 750 else -0.31
        t, s = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        at = lambda u, h, v: np.array([q[0] + t[0] * u + s[0] * v, y + h, -(q[1] + t[1] * u + s[1] * v)])
        f.box(at(0.42, 0, 0), (0.5, 0.42, 0.3), yaw=a, color=(206, 208, 208), mat=PAINT)
        f.beam(at(0, 0.05, 0), at(0.2, 0.05, 0), 0.05, 0.05, color=(120, 124, 124), mat=METAL)
        f.beam(at(0, -0.12, 0), at(0.2, -0.12, 0), 0.05, 0.05, color=(120, 124, 124), mat=METAL)
        f.lathe([(0.0, -0.15), (0.075, -0.11), (0.1, 0.0), (0.1, 0.06), (0, 0.06)], center=at(0.42, -0.27, 0), sides=10, color=(30, 32, 36), mat=GLASS)
        f.box(at(0.42, 0.235, 0), (0.44, 0.05, 0.16), yaw=a, color=(40, 42, 46), mat=PAINT)
        o = np.array([bl.origin[0], 0, -bl.origin[1]])
        for j, u in enumerate((0.29, 0.55)):
            f.lathe([(0.055, 0), (0.05, 0.09), (0.0, 0.11)], center=at(u, 0.255, 0), sides=8, color=(60, 90, 190), mat=GLASS)
            g.tube([at(u, 0.31, 0) + o], "blue", 0.06, STROBE, (k * 3 + j) % 16)
            g.lamp(at(u, 0.31, 0) + o, 90, "blue")


def sawhorse(bl, c, along, board=False):
    """White wooden barrier with the street's name; along: unit vector of its length."""
    b, f = bl.m, bl.f
    c, along = np.asarray(c, float), np.asarray(along, float)
    fr = Front(bl, c - along * 1.3, c + along * 1.3, float(bl.floor(*c)))
    white = {"color": (206, 204, 196), "mat": PAINT}
    fr.box(b, 0, 2.6, 0.82, 0.99, -0.025, 0.02, skip=(), **white)
    for x in (0.16, 2.44):
        for d in (-1, 1):
            fr.beam(b if d > 0 else f, (x, 0.0, d * 0.3), (x, 0.95, d * 0.03), 0.09, 0.035, **white)
        fr.box(f, x - 0.02, x + 0.02, 0.3, 0.38, -0.2, 0.2, **white)
    back = Front(bl, c + along * 1.3, c - along * 1.3, fr.y)
    for g, out in ((fr, 0.023), (back, 0.028)):
        g.text(f, 1.3, 0.865, "BEALE ST.", 0.1, "league-gothic", out=out, depth=0.0, spacing=0.012, color=BLACK, mat=PAINT)
        for x in (0.3, 0.48, 0.66, 1.88, 2.06, 2.24):
            g.sheet(f, shapely.Polygon([(x, 0.82), (x + 0.09, 0.82), (x + 0.15, 0.99), (x + 0.06, 0.99)]), out, color=BLACK, mat=PAINT)
        if board:
            g.box(f, 0.76, 1.84, 0.36, 1.02, out, out + 0.015, color=(214, 212, 204), mat=PAINT)
            g.text(f, 0.98, 0.56, "NO", 0.3, "league-gothic", out=out + 0.017, depth=0.0, color=(178, 34, 34), mat=PAINT)
            for k, words in enumerate(("VEHICLES", "BICYCLES", "SKATES", "SKATEBOARDS", "GLASS CONTAINERS", "ANIMALS/REPTILES")):
                g.text(f, 1.22, 0.9 - 0.095 * k, words, 0.055, "archivo-black", out=out + 0.017, depth=0.0, align="left", color=(30, 30, 32), mat=PAINT)


def closing(bl, rows, posts):
    """Barriers and iron posts that keep cars off the street. rows: (middle, direction of the street, board)."""
    for c, d, board in rows:
        d = np.asarray(d, float) / np.hypot(*d)
        s = np.array([d[1], -d[0]])
        for k in (-1, 0, 1):
            turn = 0.05 * k + (0.03 if k == 0 else 0)
            a = s * np.cos(turn) + d * np.sin(turn)
            sawhorse(bl, np.asarray(c) + s * 3.25 * k + d * 0.25 * abs(k), a, board and k == 0)
    for c, d, n in posts:
        d = np.asarray(d, float) / np.hypot(*d)
        s = np.array([d[1], -d[0]])
        bollards(bl, [np.asarray(c, float) + s * 2.3 * (k - (n - 1) / 2) for k in range(n)])


def bollards(bl, points):
    """Black iron posts, waist high, on a wider foot."""
    for p in points:
        q = np.asarray(p, float) - bl.origin
        bl.f.lathe([(0.2, -0.1), (0.2, 0.09), (0.15, 0.17), (0.11, 0.24), (0.105, 0.8), (0.135, 0.85), (0.135, 0.9), (0.1, 0.95), (0.06, 1.03), (0, 1.05)], center=(q[0], float(bl.floor(*p)), -q[1]), sides=10, color=(28, 29, 31), mat=PAINT)


def build(bl):
    west = bl.origin[0] < 750
    jobs = [
        ("elvis_plaza", lambda: elvis_plaza(bl)),
        ("arch_main", lambda: arches(bl, "arch_main", (0.952, -0.305), "Beale Street arch, Main Street")),
        ("figures", lambda: figures(bl, [(631.0, -563.8, 0.31, -0.95), (657.6, -572.4, 0.31, -0.95), (688.1, -582.4, 0.31, -0.95), (668.9, -589.8, -0.31, 0.95), (712.9, -590.1, 0.31, -0.95)])),
        ("cameras", lambda: cameras(bl, [(602.5, -554.6), (695.5, -598.4)])),
        ("closing", lambda: closing(bl, [((607.4, -563.1), (0.952, -0.306), True), ((733.1, -603.5), (0.952, -0.306), False)], [((730.6, -602.7), (0.952, -0.306), 3)])),
    ] if west else [
        ("arch_fourth", lambda: arches(bl, "arch_fourth", (-0.9937, 0.1122), "Beale Street arch, Fourth Street")),
        ("figures", lambda: figures(bl, [(778.4, -616.8, -0.11, 0.99), (827.4, -610.6, 0.11, -0.99), (891.2, -616.9, 0.11, -0.99), (873.6, -628.0, -0.11, 0.99), (918.0, -621.4, 0.11, -0.99)])),
        ("cameras", lambda: cameras(bl, [(764.0, -601.4), (841.9, -624.1), (935.3, -635.5)])),
        ("closing", lambda: closing(bl, [((752.6, -607.4), (0.994, -0.107), False)], [((755.3, -607.7), (0.994, -0.107), 5)])),
        ("bollards", lambda: bollards(bl, [(940.1, -633.2), (939.2, -632.8), (938.3, -632.5), (939.5, -626.0), (940.3, -625.9), (941.1, -625.9)])),
    ]
    for name, make in jobs:
        t = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        make()
        u = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        print(f"  {name:<14} {u[0] - t[0]:>7} main {u[1] - t[1]:>7} fine")
