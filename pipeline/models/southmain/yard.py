"""The raised yard of Central Station: five metres above South Main Street, held by a concrete wall of more than two hundred
metres. The survey took the edge of the yard for a building, so the raster of the ground slopes away under it. The wall, the
strip of grass behind it and the edge of the car park are therefore drawn here, at the heights of the 2017 lidar."""
from mesh_format import LATTICE, TURF
from southmain.kit import *  # noqa: F403
from southmain.site import landmark

CONC = dict(color=(134, 128, 116), mat=CONCRETE)
STAIN = dict(color=(84, 79, 72), mat=CONCRETE)
RUST = paint(136, 50, 40)
SETS = 4.9  # metres from one bracket to the next, scaled in a street picture
BACK = 0.95  # the slab along the edge hangs this far over the wall

# Metres from the south end: level of the slab, of the car park near the edge and well inside, and how far west the ground starts to fall.
SECTIONS = [(0.0, 4.97, 4.98, 5.0, 7.0), (12.0, 5.03, 5.08, 5.1, 7.5), (42.0, 5.16, 4.9, 4.9, 9.0), (57.0, 5.2, 4.78, 4.7, 11.0), (72.0, 5.24, 4.75, 4.68, 12.0), (102.0, 5.3, 4.78, 4.72, 13.5),
            (132.0, 5.38, 4.78, 4.68, 17.0), (162.0, 5.4, 4.86, 4.8, 19.0), (177.0, 5.5, 4.86, 4.76, 19.5), (198.0, 5.56, 5.1, 4.95, 19.5), (199.5, 5.56, 5.5, 5.5, 19.5), (225.05, 5.56, 5.52, 5.5, 19.5)]


def signs():
    """Plain marks of our own, each about two metres high, in the place of the painted signs along this wall."""
    ring = shapely.Point(0, 0).buffer(1.0, quad_segs=5).difference(shapely.Point(0, 0).buffer(0.72, quad_segs=5))
    dot = shapely.Point(0, 0).buffer(0.26, quad_segs=3)
    bar = lambda x: box(x - 0.13, -1, x + 0.13, 1)
    zig = poly([(-0.1, 1.05), (0.55, 1.05), (0.12, 0.2), (0.6, 0.2), (-0.45, -1.05), (-0.1, -0.12), (-0.55, -0.12)])
    x = np.linspace(-1, 1, 11)
    wave = [poly([*zip(x, y + 0.22 * np.sin(x * np.pi)), *zip(x[::-1], y + 0.24 + 0.22 * np.sin(x[::-1] * np.pi))]) for y in (-0.75, -0.12, 0.5)]
    drop = poly([(0, 1.05), (0.45, 0.2), (0.6, -0.4), (0.35, -0.95), (0, -1.08), (-0.35, -0.95), (-0.6, -0.4), (-0.45, 0.2)])
    steps = poly([(-0.95, -0.95), (0.95, -0.95), (0.95, 0.95), (0.4, 0.95), (0.4, 0.3), (-0.25, 0.3), (-0.25, -0.35), (-0.95, -0.35)])
    star = poly([(np.cos(np.pi / 2 + k * np.pi / 4) * (1.05 if k % 2 == 0 else 0.4), np.sin(np.pi / 2 + k * np.pi / 4) * (1.05 if k % 2 == 0 else 0.4)) for k in range(8)])
    rails = shapely.union_all([box(-0.62, -1, -0.42, 1), box(0.42, -1, 0.62, 1), *[box(-0.85, y - 0.1, 0.85, y + 0.1) for y in (-0.66, 0.0, 0.66)]])
    house_ = poly([(-0.8, -0.95), (0.8, -0.95), (0.8, 0.2), (0, 1.0), (-0.8, 0.2)]).difference(box(-0.2, -0.95, 0.2, -0.1))
    return [shapely.union_all([ring, dot]), shapely.union_all(wave), zig, star, shapely.union_all([bar(-0.55), bar(0), bar(0.55)]), steps, drop, rails, house_]


@landmark("station_yard", "station")
def station_yard(p):
    """u runs north along the foot of the wall, v away from the street."""
    t = np.array(SECTIONS)
    L = t[-1, 0]
    top = lambda s: float(np.interp(s, t[:, 0], t[:, 1]))
    f = p.face((0, 0), (L, 0))
    n = int(round(L / SETS))
    w = L / n
    cuts = np.linspace(0, L, 10)
    for a, b in zip(cuts, cuts[1:]):
        quads(p.b, [[f.at(a, -2.0, -BACK), f.at(b, -2.0, -BACK), f.at(b, top(b) - 0.7, -BACK), f.at(a, top(a) - 0.7, -BACK)]], [[(a, -2.0), (b, -2.0), (b, top(b) - 0.7), (a, top(a) - 0.7)]], **CONC)
        # Slab: dark underneath, streaked in front, with the rim that carries the fence.
        quads(p.b, [[f.at(a, top(a) - 0.7, -BACK), f.at(b, top(b) - 0.7, -BACK), f.at(b, top(b) - 0.7, 0), f.at(a, top(a) - 0.7, 0)]], ao=0.45, **STAIN)
        quads(p.b, [[f.at(a, top(a) - 0.7, 0), f.at(b, top(b) - 0.7, 0), f.at(b, top(b) + 0.08, 0), f.at(a, top(a) + 0.08, 0)]], [[(a, 0), (b, 0), (b, 0.78), (a, 0.78)]], **STAIN)
        quads(p.b, [[f.at(a, top(a) + 0.08, 0), f.at(b, top(b) + 0.08, 0), f.at(b, top(b) + 0.08, -0.35), f.at(a, top(a) + 0.08, -0.35)]], **tone(STAIN, 1.3))
    # Brackets under the slab, each on a flat pier.
    for k in range(n + 1):
        s = min(max(k * w, 0.2), L - 0.2)
        y = top(s) - 0.7
        f.blocks([(s - 0.19, s + 0.19, -1.5, y)], -BACK + 0.13, -BACK, faces="flr", **CONC)
        for i in (-1, 1):
            q = [f.at(s + i * 0.17, y - 0.85, -BACK + 0.13), f.at(s + i * 0.17, y - 0.25, -0.08), f.at(s + i * 0.17, y, -0.08), f.at(s + i * 0.17, y, -BACK + 0.13)]
            quads(p.b, [q if i > 0 else q[::-1]], **CONC)
        quads(p.b, [[f.at(s - 0.17, y - 0.85, -BACK + 0.13), f.at(s + 0.17, y - 0.85, -BACK + 0.13), f.at(s + 0.17, y - 0.25, -0.08), f.at(s - 0.17, y - 0.25, -0.08)], [f.at(s - 0.17, y - 0.25, -0.08), f.at(s + 0.17, y - 0.25, -0.08), f.at(s + 0.17, y, -0.08), f.at(s - 0.17, y, -0.08)]], **CONC)
    marks = signs()
    for i, k in enumerate(range(2, n - 2, 2)):
        s = (k + 0.5) * w
        m = shapely.affinity.translate(shapely.affinity.scale(marks[i % len(marks)], 1.05, 1.05, origin=(0, 0)), s, f.low(s) + 2.55)
        f.sheet(m, -BACK + 0.015, **RUST)
    # Fence of blue-black posts with wire mesh.
    blue = paint(38, 46, 66)
    posts = np.linspace(0.1, L - 0.1, int(L / 2.45))
    f.blocks([(s - 0.035, s + 0.035, top(s) + 0.08, top(s) + 1.25) for s in posts], -0.12, -0.19, faces="flrtb", fine=True, **blue)
    for a, b in zip(posts[::4], posts[4::4]):
        q = [f.at(a, top(a) + 0.16, -0.155), f.at(b, top(b) + 0.16, -0.155), f.at(b, top(b) + 1.2, -0.155), f.at(a, top(a) + 1.2, -0.155)]
        uv = [(a, 0), (b, 0), (b, 1.04), (a, 1.04)]
        quads(p.d, [q, q[::-1]], [uv, uv[::-1]], color=blue["color"], mat=LATTICE)
    # Behind the fence: grass, the car park of the station, and by the hotel its paved forecourt.
    grass, lot, stone_ = dict(color=(99, 98, 72), mat=TURF), matte(101, 100, 100), dict(color=(136, 128, 117), mat=STONE)  # as in the picture from the air
    for (a, a0, a1, a2, aw), (b, b0, b1, b2, bw) in zip(SECTIONS, SECTIONS[1:]):
        paved = a > 199
        near, far = (grass, lot) if not paved else (stone_, stone_)
        at = lambda u, v, y: up((u, v), y)
        ground_ = lambda u, v: p.low(u, v) - 0.05
        strips = [((0.3, a0, b0), (4.3, a0 - 0.12, b0 - 0.12), near), ((4.3, a0 - 0.12, b0 - 0.12), (4.7, a1, b1), near), ((4.7, a1, b1), None, far)]
        for (v0, ya, yb), end, look in strips:
            if end is None:
                q = [at(a, v0, ya), at(b, v0, yb), at(b, bw, b2), at(a, aw, a2)]
                quads(p.b, [q], [[(a, v0), (b, v0), (b, bw), (a, aw)]], ao=0.95, **look)
                quads(p.b, [[at(a, aw, a2), at(b, bw, b2), at(b, bw + 3.0, ground_(b, bw + 3.0) - 0.05), at(a, aw + 3.0, ground_(a, aw + 3.0) - 0.05)]], ao=0.95, **look)
            else:
                v1, yc, yd = end
                quads(p.b, [[at(a, v0, ya), at(b, v0, yb), at(b, v1, yd), at(a, v1, yc)]], [[(a, v0), (b, v0), (b, v1), (a, v1)]], ao=0.95, **look)
    level = lambda s: float(np.interp(s, t[:, 0], t[:, 2]))
    for s in np.arange(34.0, 196.0, 2.75):
        q = level(s) + 0.015
        quads(p.d, [[up((s - 0.05, 4.9), q), up((s + 0.05, 4.9), q), up((s + 0.05, 9.7), q - 0.02), up((s - 0.05, 9.7), q - 0.02)]], **paint(176, 174, 168))
    # South end, where the wall turns back to the tracks.
    e = p.face((0, 9.5), (0, 0.0))
    quads(p.b, [[e.at(0, -2.0, -0.4), e.at(e.L - BACK, -2.0, -0.4), e.at(e.L - BACK, 4.9, -0.4), e.at(0, 4.9, -0.4)]], **CONC)
    e.blocks([(0, e.L, 4.3, 5.05)], 0.0, -0.4, faces="flrtb", **STAIN)
    p.place([(0, 0), (L, 0), (L, 4.7), (0, 4.7)], 5.6, basis="measured")
    p.plans.clear()  # nothing generic stands here
