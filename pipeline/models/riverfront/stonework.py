"""Rough fieldstone. From afar a plain core in the mean colour; near by, irregular stones of every shade stand out of dark
joints. Sizes, colours and the way they are laid are read in the drone photograph of the porch, February 2026.
"""
from .kit import *

MEAN, JOINT = (164, 153, 136), (100, 89, 75)
SHADES = [(214, 200, 176), (198, 182, 156), (184, 172, 152), (168, 152, 128), (206, 196, 180), (152, 138, 120), (190, 164, 130), (220, 208, 186), (134, 122, 108), (176, 166, 152)]


def rubble(fine, p, seed, size=0.42, flat=1.55, rough=0.06):
    """Stones over a four-sided upright face; p: its corners, counter-clockwise from outside, starting at the lower left.

    size: mean width of a stone in metres, flat: how much wider than tall, rough: how far they stand out.
    """
    rng = np.random.default_rng(seed)
    p = np.asarray(p, float)
    right = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0])
    out = np.cross(p[1] - p[0], p[3] - p[0])
    out /= np.linalg.norm(out)
    rise = np.cross(out, right)
    shape = Polygon(np.stack([(p - p[0]) @ right, (p - p[0]) @ rise], 1))
    x0, y0, x1, y1 = shape.bounds
    nx, ny = max(int(round((x1 - x0) / size)), 1), max(int(round((y1 - y0) / size * flat)), 1)
    g = np.stack(np.meshgrid(np.arange(-1, nx + 1), np.arange(-1, ny + 1)), -1).reshape(-1, 2).astype(float)
    g[:, 0] += 0.5 * (g[:, 1] % 2)
    g = (g + 0.5 + rng.uniform(-0.36, 0.36, g.shape)) * ((x1 - x0) / nx, (y1 - y0) / ny * flat) + (x0, y0 * flat)
    cells = shapely.voronoi_polygons(shapely.MultiPoint(g))
    quad(fine, p + out * 0.012, color=JOINT, mat=MATTE)
    reach = shape.buffer(rough * 0.7, join_style="mitre")  # stones of two faces meet around the corner
    for cell in cells.geoms:
        s = shapely.affinity.scale(cell, 1, 1 / flat, origin=(0, 0)).intersection(reach).buffer(-0.013)
        s = s.simplify(0.05)
        if s.is_empty or s.geom_type != "Polygon" or s.area < 0.012:
            continue
        ring = np.asarray(shapely.geometry.polygon.orient(s).exterior.coords)[:-1]
        c, n = np.asarray(s.centroid.coords)[0], len(ring)
        stand = rough * rng.uniform(0.55, 1.5)
        lay = lambda q, d: p[0] + np.outer(q[:, 0], right) + np.outer(q[:, 1], rise) + out * d
        away = (ring - c) / np.maximum(np.linalg.norm(ring - c, axis=1), 1e-6)[:, None]
        side = np.outer(away[:, 0], right) + np.outer(away[:, 1], rise)
        tilt = rng.normal(0, 0.16, 2)
        face_ = out + right * tilt[0] + rise * tilt[1]
        unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
        # the face, whose edges turn away as on a worn stone, and the sunk edge
        pos = np.concatenate([lay(c + (ring - c) * 0.84, stand), lay(ring, 0.0)])
        nrm = np.concatenate([unit(face_ + side * 0.5), unit(out * 0.3 + side)])
        j = np.arange(n)
        k = (j + 1) % n
        tri = [(0, a, a + 1) for a in range(1, n - 1)] + [t for a, e in zip(j, k) for t in ((n + a, n + e, e), (n + a, e, a))]
        if not shape.contains(s):  # it juts out past the corner and shows its back there
            tri += [(n, n + a + 1, n + a) for a in range(1, n - 1)]
        tone = np.array(SHADES[rng.integers(len(SHADES))], float) * rng.uniform(0.86, 1.08)
        fine.add(pos, nrm, tri, color=np.concatenate([np.tile(tone, (n, 1)), np.tile(tone * 0.6, (n, 1))]), mat=MATTE)


def pier(b, fine, c, r0, r1, y0, y1, seed, ground=None, **kw):
    """A square pier that tapers from half width r0 to r1. ground: no stones are drawn below this height."""
    at = lambda r, y: [(c[0] + r * a, y, c[1] + r * d) for a, d in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    lo, hi = at(r0, y0), at(r1, y1)
    b.flat(lo + hi, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], color=MEAN, mat=MATTE)
    k = 0.0 if ground is None else (ground - y0) / (y1 - y0)
    lo = [tuple(np.array(p) * (1 - k) + np.array(q) * k) for p, q in zip(lo, hi)]
    for i in range(4):
        j = (i + 1) % 4
        rubble(fine, [lo[i], lo[j], hi[j], hi[i]], seed * 4 + i, **kw)
