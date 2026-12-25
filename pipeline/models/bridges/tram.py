"""A car of the Mud Island tram. Its size was measured in a photograph of 2008 taken along the bridge, with the brackets
above the car as the ruler: 18.2 m long, give or take 0.7, 2.2 m wide and 2.8 m high. Three stiff sections hang on one
beam; the vertex shader bends the car between them where the beam curves."""
import numpy as np

from .kit import *
from .roads import *
from .site import outward_fan

SECTION = 5.23  # the same number stands in src/world/Bridges.ts
HALF = 9.1  # from the middle of the car to the belt of its nose
JOINT = SECTION / 2
ARC, R = 3, 0.15  # steps and radius of the corners beside the windscreen
# Height above the middle of the beam, half width, how far the nose stands back there
LEVELS = [(-3.54, 0.935, 0.50), (-3.25, 1.08, 0.0), (-2.78, 1.08, 0.0), (-2.60, 1.057, 0.07), (-1.34, 0.897, 0.54), (-1.17, 0.875, 0.60), (-1.09, 0.80, 0.70)]
GLASS_BAND = 3  # the windows lie between this level and the next


def outline(w, back):
    """Half a nose section seen from above: place and plan normal of its points, from the right joint around the nose."""
    z = -(HALF - back)
    t = np.linspace(0, np.pi / 2, ARC + 1)
    c, s = np.cos(t), np.sin(t)
    right = np.stack([w - R + R * c, z + R - R * s, c, -s], 1)
    left = np.stack([-w + R - R * s, z + R - R * c, -s, -c], 1)
    end = -(JOINT + 0.05)
    return np.vstack([[w, end, 1, 0], right, left, [-w, end, -1, 0]])


def car(paint_book):
    """Forward is -Z, to the right +X, and the origin lies in the middle of the beam."""
    q = Solid(paint_book)
    turn = lambda v, s: np.asarray(v, float) * [s, 1, s]  # the other end is the same, turned by half a circle

    def band(a, b, pa, pb, edges, mat, paint, s):
        """One strip of the skin between two levels, in one piece, so that it stays when small parts are left out."""
        (y0, w0, b0), (y1, w1, b1) = a, b
        pos, nrm, uv, tri = [], [], [], []
        for i in edges:
            j = i + 1
            for k, ring_, y in ((i, pa, y0), (j, pa, y0), (j, pb, y1), (i, pb, y1)):
                p = ring_[k]
                nx, nz = p[2:]
                out = (w1 - w0) * nx * nx - (b1 - b0) * nz * nz
                pos.append([p[0], y, p[1]])
                nrm.append([nx * (y1 - y0), -out, nz * (y1 - y0)])
                uv.append([p[1] + p[0], y])
            n = len(pos)
            tri += [n - 4, n - 3, n - 2, n - 4, n - 2, n - 1]
        q.raw(turn(pos, s), turn(nrm, s), uv, tri, mat, paint)

    def lid(ring_, y, n, paint, s):
        pos = np.stack([ring_[:, 0], np.full(len(ring_), y), ring_[:, 1]], 1)
        q.raw(turn(pos, s), n, pos[:, [0, 2]], outward_fan(turn(pos, s), np.asarray(n)), PAINTED, paint)

    def block(x0, x1, y0, y1, z0, z1, mat, paint, s=1):
        q.box(turn([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2], s), [(x1 - x0) / 2, 0, 0], [0, (y1 - y0) / 2, 0], [0, 0, (z1 - z0) / 2], mat, paint)

    def pane(corners, paint, s, mat=PAINTED):
        q.quad(*turn(corners, s), mat, paint)

    def side_posts(places, wide, s, sides=(1, -1)):
        """Posts between the windows: strips a finger in front of the glass."""
        (y0, w0, _), (y1, w1, _) = LEVELS[GLASS_BAND], LEVELS[GLASS_BAND + 1]
        for e in sides:
            for z, half in zip(places, wide):
                a, b = (e * (w0 + 0.012), y0), (e * (w1 + 0.012), y1)
                f = half * e
                pane([[a[0], a[1], z + f], [a[0], a[1], z - f], [b[0], b[1], z - f], [b[0], b[1], z + f]], "tram_red", s)

    for s in (1, -1):  # nose sections
        rings = [outline(w, b) for _, w, b in LEVELS]
        n = len(rings[0])
        for k in range(len(LEVELS) - 1):
            args = LEVELS[k], LEVELS[k + 1], rings[k], rings[k + 1]
            if k == GLASS_BAND:
                band(*args, (0, n // 2 - 1, n - 2), GLASS, "tram_glass", s)
                band(*args, [i for i in range(n - 1) if i not in (0, n // 2 - 1, n - 2)], PAINTED, "tram_red", s)
            else:
                band(*args, range(n - 1), PAINTED, "tram_red", s)
        lid(rings[-1], LEVELS[-1][0], UP, "tram_roof", s)
        lid(rings[0], LEVELS[0][0], -UP, "tram_grey", s)
        side_posts([-JOINT - 0.12, *(-JOINT - 1.25 * np.arange(1, 5))], [0.07, 0.03, 0.03, 0.03, 0.03], s)
        # The box on the roof, with the machinery, ends before the nose does
        block(-0.88, 0.88, -1.06, -0.74, -1.5 * SECTION, -JOINT - 0.04, PAINTED, "tram_red", s)
        z, y = -HALF - 0.012, -3.0
        for e in (1, -1):
            # Lamps in a hollow of the belt: amber around the corner, white towards the middle
            x = lambda a, b: (e * b, e * a) if e > 0 else (e * a, e * b)
            for a, b, h, d, paint in ((0.665, 0.95, 0.07, 0.0, "tram_dark"), (0.69, 0.79, 0.052, 0.006, "tram_white")):
                l, r = x(a, b)
                pane([[l, y - h, z - d], [r, y - h, z - d], [r, y + h, z - d], [l, y + h, z - d]], paint, s)
            ring_ = rings[1][1:ARC + 2] if e > 0 else rings[1][ARC + 2:-1]
            o = np.stack([ring_[:, 0] + ring_[:, 2] * 0.014, ring_[:, 1] + ring_[:, 3] * 0.014], 1)
            low, high = (np.stack([o[:, 0], np.full(len(o), y + v), o[:, 1]], 1) for v in (-0.055, 0.055))
            for i in range(len(o) - 1):
                pane([low[i], low[i + 1], high[i + 1], high[i]], "tram_amber", s)
        pane([[0.10, -1.29, -HALF + 0.55], [-0.10, -1.29, -HALF + 0.55], [-0.10, -1.20, -HALF + 0.575], [0.10, -1.20, -HALF + 0.575]], "tram_lamp", s)
    # Middle section
    for k in range(len(LEVELS) - 1):
        (y0, w0, _), (y1, w1, _) = LEVELS[k], LEVELS[k + 1]
        z = JOINT - 0.05
        look = (GLASS, "tram_glass") if k == GLASS_BAND else (PAINTED, "tram_red")
        for e in (1, -1):
            pane([[e * w0, y0, e * z], [e * w0, y0, -e * z], [e * w1, y1, -e * z], [e * w1, y1, e * z]], look[1], 1, look[0])
    w = LEVELS[-1][1]
    pane([[w, LEVELS[-1][0], JOINT], [w, LEVELS[-1][0], -JOINT], [-w, LEVELS[-1][0], -JOINT], [-w, LEVELS[-1][0], JOINT]], "tram_roof", 1)
    w = LEVELS[0][1]
    pane([[-w, LEVELS[0][0], JOINT], [-w, LEVELS[0][0], -JOINT], [w, LEVELS[0][0], -JOINT], [w, LEVELS[0][0], JOINT]], "tram_grey", 1)
    side_posts([-JOINT + 0.12, -1.3, 0, 1.3, JOINT - 0.12], [0.07, 0.03, 0.03, 0.03, 0.07], 1)
    block(-0.88, 0.88, -1.06, -0.74, -JOINT + 0.04, JOINT - 0.04, PAINTED, "tram_red")
    # Bellows
    skin = [(-3.50, 0.88), (-3.22, 1.03), (-2.75, 1.03), (-1.14, 0.83)]
    for at in (-JOINT, JOINT):
        for (y0, w0), (y1, w1) in zip(skin[:-1], skin[1:]):
            for e in (1, -1):
                pane([[e * w0, y0, at + e * 0.2], [e * w0, y0, at - e * 0.2], [e * w1, y1, at - e * 0.2], [e * w1, y1, at + e * 0.2]], "tram_dark", 1)
    # Carriages on the lower flange of the beam, held by arms that reach around the ends of the brackets: how it is done
    # cannot be seen in any photograph, but there is no other way past them, and the photograph shows a dark shape there
    top = -0.74
    for v in (-1.32, -0.68, -0.32, 0.32, 0.68, 1.32):
        z = v * SECTION
        q.box([0.1, top + 0.05, z], [0.42, 0, 0], [0, 0.05, 0], [0, 0, 0.3], PAINTED, "tram_grey")
        q.box([0.47, top + 0.42, z], [0.05, 0, 0], [0, 0.42, 0], [0, 0, 0.2], PAINTED, "tram_grey")
        q.box([0.29, top + 0.72, z], [0.13, 0, 0], [0, 0.13, 0], [0, 0, 0.42], PAINTED, "tram_grey")
    return q
