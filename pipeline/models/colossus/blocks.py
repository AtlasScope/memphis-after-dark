"""Plainest versions of the machines that stand in hundreds, for views from more than a kilometre away, and lamp posts."""
from .kit import BLACK, C, CABINET, DARK, FANTOP, LOUVRE, chiller_shell
from mesh_format import CARPAINT, LAMP, PAINT, RUBBER, WITH_LAMPS


def crate(b, x, y, z, color, mat=PAINT, top=None, **kw):
    """Box given by its limits, without a floor; top: (colour, material) of another lid."""
    c, s = [(k[0] + k[1]) / 2 for k in (x, y, z)], [k[1] - k[0] for k in (x, y, z)]
    b.box(c, s, color=color, mat=mat, skip=("-y",) if top is None else ("-y", "+y"), **kw)


def fan_lid(b, half, y, color, cells=((0, 0),)):
    """Square with a fan drawn on it: four units of uv across, whatever its size."""
    for x, z in cells:
        b.add([(x - half, y, z + half), (x + half, y, z + half), (x + half, y, z - half), (x - half, y, z - half)], [(0, 1, 0)] * 4, [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (4, 0), (4, 4), (0, 4)], color=color, mat=FANTOP)


def cooler(s, y0, y1, side):
    def make(b, _):
        crate(b, (-s, s), (y0, y1), (-s, s), side, mat=PAINT, top=True, ao=0.8)
        fan_lid(b, s, y1, C["cowl_beige"])
    return make


def chiller(b, _):
    chiller_shell(b, 14.0, 2.4, 0.4, 3.98)


def battery(x0, x1, half, roof, tanks):
    """Two cabinets from x0 to x1 on either side of a gap that nobody sees into from here, and their transformers, each
    (limits along z, half width, colour). The fans are too small to draw: `roof` is the white of the lid with their black."""
    n = round(2 * half / 1.1) * 1.1

    def make(b, _):
        for s in (-1, 1):
            b.box((s * (x0 + x1) / 2, 1.49, 0), (x1 - x0, 2.62, 2 * half), skip=("-y", "-x", "+x"), color=roof, mat=PAINT)
            x, z = s * x1, s * half
            b.add([(x, 0.18, z), (x, 0.18, -z), (x, 2.8, -z), (x, 2.8, z)], [(s, 0, 0)] * 4, [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (n, 0), (n, 2.62), (0, 2.62)], color=C["battery_white"], mat=CABINET, ao=[0.6, 0.6, 1, 1])
        for z, w, color in tanks:
            crate(b, (-w, w), (0, 2.4), z, color, ao=0.8)
    return make


def car(length, width, height):
    return lambda b, _: crate(b, (-width / 2, width / 2), (0.25, height * 0.86), (-length / 2, length / 2), (232, 232, 232), mat=CARPAINT)


BLOCKS = {
    "battery_module_c2": battery(0.45, 2.1, 4.4, (226, 228, 228), [((-9.0, -6.4), 1.2, C["transformer_white"])]),
    "battery_dense": battery(0.55, 2.5, 4.65, (230, 232, 232), [(z, 1.65, C["transformer_dark"]) for z in ((-7.9, -5.3), (5.3, 7.9))]),
    "battery_pair": battery(0.02, 2.0, 4.9, (231, 233, 233), [((-8.2, -5.6), 1.3, C["transformer_dark"])]),
    "fan_small_dry": cooler(2.45, 12.4, 15.9, (124, 127, 122)),
    "fan_large_dry": cooler(4.42, 11.2, 16.9, (112, 115, 112)),
    "fan_small_evap": cooler(2.0, 0.0, 6.6, (120, 126, 128)),
    "chiller_trailer": chiller,
    "crossover": car(4.63, 1.86, 1.68),
    "suv": car(5.35, 2.04, 1.92),
    "sedan": car(4.88, 1.84, 1.44),
    "pickup": car(5.9, 2.03, 1.7),
    "worktruck": car(5.8, 2.03, 1.6),
    "van": car(5.98, 2.06, 2.7),
    "angular": car(5.68, 2.03, 1.6),
}


# Lamp posts ------------------------------------------------------------------------

def pole_twin(b, fine):
    """Square black post with two flat heads, as along the fences and in the staff lot."""
    kw = dict(color=(30, 31, 33), mat=PAINT)
    b.beam((0, 0, 0), (0, 9.4, 0), 0.16, 0.16, up=(1, 0, 0.01), **kw)
    if not fine:
        b.box((0, 9.42, 0), (2.2, 0.1, 0.34), **kw)
        return
    b.box((0, 0.35, 0), (0.55, 0.7, 0.55), color=(168, 166, 158), skip=("-y",))
    b.beam((-0.55, 9.36, 0), (0.55, 9.36, 0), 0.07, 0.07, **kw)
    for s in (-1, 1):
        b.box((s * 0.86, 9.44, 0), (0.62, 0.10, 0.34), **kw)
        b.flat([(s * 0.86 - 0.24, 9.385, -0.13), (s * 0.86 + 0.24, 9.385, -0.13), (s * 0.86 + 0.24, 9.385, 0.13), (s * 0.86 - 0.24, 9.385, 0.13)], [(0, 1, 2, 3)], color=(255, 238, 214), mat=LAMP, light=9.0, prog=WITH_LAMPS)


def light_tower(b, fine):
    """Portable light tower: generator under a hood on one axle, telescoping mast behind it, four heads."""
    cream, dark = (208, 202, 184), (46, 48, 50)
    kw = dict(up=(1, 0, 0.01), mat=PAINT)
    if not fine:
        b.box((0, 1.05, -1.05), (1.15, 1.1, 1.8), color=cream, mat=PAINT, skip=("-y",))
        b.beam((0, 0.5, 0), (0, 8.6, 0), 0.14, 0.14, color=(186, 188, 186), **kw)
        b.box((0, 8.9, 0), (1.7, 0.7, 0.2), color=DARK, mat=PAINT)
        return
    # Hood with sloped shoulders, louvred doors, exhaust
    ring = [(-0.56, 0.58), (0.56, 0.58), (0.56, 1.32), (0.40, 1.56), (-0.40, 1.56), (-0.56, 1.32)]
    z0, z1, n = -1.95, -0.16, len(ring)
    v = [(x, y, z) for z in (z1, z0) for x, y in ring]
    b.flat(v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)], color=cream, mat=PAINT)
    for s in (-1, 1):
        for z, w, mat, tone in ((-1.45, 0.72, LOUVRE, (150, 148, 138)), (-0.62, 0.66, PAINT, (196, 190, 172))):
            q = [(s * 0.567, 0.68, z + s * w / 2), (s * 0.567, 0.68, z - s * w / 2), (s * 0.567, 1.26, z - s * w / 2), (s * 0.567, 1.26, z + s * w / 2)]
            b.flat(q, [(0, 1, 2, 3)], color=tone, mat=mat)
        b.box((s * 0.575, 1.0, -0.36), (0.02, 0.12, 0.05), color=BLACK, mat=PAINT)
        # Wheel under its guard, drawbar, legs with their pads
        b.tube([(s * 0.62, 0.33, -1.1), (s * 0.82, 0.33, -1.1)], 0.33, sides=14, color=(28, 28, 30), mat=RUBBER)
        b.tube([(s * 0.815, 0.33, -1.1), (s * 0.83, 0.33, -1.1)], 0.19, sides=10, color=(170, 172, 172), mat=PAINT)
        b.box((s * 0.72, 0.72, -1.1), (0.26, 0.04, 0.80), color=dark, mat=PAINT)
        for d in (-0.42, 0.42):
            b.beam((s * 0.72, 0.72, -1.1 + d), (s * 0.72, 0.50, -1.1 + d * 1.28), 0.04, 0.26, color=dark, **kw)
        b.beam((s * 0.42, 0.50, -1.9), (s * 0.05, 0.50, -2.85), 0.08, 0.10, color=dark, up=(0, 1, 0), mat=PAINT)
        for z in (-0.25, -1.55):
            b.beam((s * 0.4, 0.52, z), (s * 1.42, 0.52, z), 0.08, 0.08, color=dark, up=(0, 1, 0), mat=PAINT)
            b.beam((s * 1.42, 0.06, z), (s * 1.42, 0.86, z), 0.07, 0.07, color=(150, 152, 152), **kw)
            b.box((s * 1.42, 0.03, z), (0.26, 0.05, 0.26), color=dark, mat=PAINT)
        b.box((s * 0.42, 0.62, 0.06), (0.14, 0.09, 0.03), color=(150, 20, 18), mat=PAINT)
    b.box((0, 0.50, -0.95), (0.95, 0.12, 2.05), color=dark, mat=PAINT)
    b.beam((0, 0.05, -2.62), (0, 0.72, -2.62), 0.07, 0.07, color=(150, 152, 152), **kw)
    b.tube([(0.30, 1.50, -1.70), (0.30, 1.74, -1.70), (0.30, 1.80, -1.80)], 0.035, sides=6, color=(120, 96, 80), mat=PAINT)
    # Mast in three lengths with its cable, a bar with four heads
    for y0, y1, w in ((0.40, 3.5, 0.17), (3.3, 6.2, 0.13), (6.0, 8.8, 0.095)):
        b.beam((0, y0, 0), (0, y1, 0), w, w, color=(188, 190, 188), **kw)
    b.tube([(0.13, 1.2, 0.03), (0.16, 4.6, 0.05), (0.09, 8.5, 0.03)], 0.018, sides=4, caps=False, color=BLACK, mat=PAINT)
    b.beam((-0.80, 8.80, 0.03), (0.80, 8.80, 0.03), 0.07, 0.07, up=(0, 1, 0), color=dark, mat=PAINT)
    for s in (-1, 1):
        for dy in (8.55, 9.05):
            b.box((s * 0.48, dy, 0), (0.60, 0.38, 0.09), color=BLACK, mat=PAINT)
            b.box((s * 0.48, dy, 0.07), (0.44, 0.26, 0.07), color=dark, mat=PAINT)
            b.flat([(s * 0.48 + 0.26, dy - 0.15, -0.048), (s * 0.48 - 0.26, dy - 0.15, -0.048), (s * 0.48 - 0.26, dy + 0.15, -0.048), (s * 0.48 + 0.26, dy + 0.15, -0.048)], [(0, 1, 2, 3)], color=(255, 246, 234), mat=LAMP, light=9.0, prog=WITH_LAMPS)


LAMPS = {"pole_twin": (pole_twin, 420), "light_tower": (light_tower, 420)}
