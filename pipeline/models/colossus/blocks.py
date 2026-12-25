"""Plainest versions of the machines that stand in hundreds, for views from more than a kilometre away, and lamp posts."""
import numpy as np

from .kit import BLACK, C, COIL, DARK, FANTOP, TINTED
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
    crate(b, (-1.2, 1.2), (0.5, 4.0), (-7, 7), (120, 120, 112), mat=COIL, top=True, ao=0.8)
    b.flat([(-1.2, 4.0, 7), (1.2, 4.0, 7), (1.2, 4.0, -7), (-1.2, 4.0, -7)], [(0, 1, 2, 3)], color=(196, 196, 190), mat=TINTED)


def car(length, width, height):
    return lambda b, _: crate(b, (-width / 2, width / 2), (0.25, height * 0.86), (-length / 2, length / 2), (232, 232, 232), mat=CARPAINT)


BLOCKS = {
    "fan_small_dry": cooler(2.45, 12.7, 15.9, (96, 98, 90)),
    "fan_large_dry": cooler(3.72, 12.5, 16.9, (112, 114, 108)),
    "fan_small_evap": cooler(2.0, 0.0, 6.6, (120, 126, 128)),
    "chiller_trailer": chiller,
    "suv": car(4.75, 1.92, 1.72),
    "sedan": car(4.7, 1.84, 1.44),
    "pickup": car(5.9, 2.02, 1.7),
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
    """Portable light tower: generator on one axle, mast, four heads."""
    cream = (208, 202, 184)
    b.box((0, 0.98, 0), (1.25, 1.1, 2.3), color=cream, mat=PAINT, skip=("-y",))
    b.beam((0, 1.4, 0), (0, 8.6, 0), 0.14, 0.14, up=(1, 0, 0.01), color=(186, 188, 186), mat=PAINT)
    if not fine:
        b.box((0, 8.9, 0), (1.7, 0.7, 0.2), color=DARK, mat=PAINT)
        return
    for s in (-1, 1):
        b.tube([(s * 0.62, 0.34, 0.1), (s * 0.84, 0.34, 0.1)], 0.34, sides=9, color=(28, 28, 30), mat=RUBBER)
        b.beam((s * 0.6, 0.6, -0.8), (s * 1.5, 0.05, -0.8), 0.07, 0.07, color=DARK, mat=PAINT)
        b.beam((s * 0.6, 0.6, 0.9), (s * 1.5, 0.05, 0.9), 0.07, 0.07, color=DARK, mat=PAINT)
        for dy in (8.55, 9.05):
            b.box((s * 0.48, dy, 0), (0.62, 0.40, 0.16), color=BLACK, mat=PAINT)
            b.flat([(s * 0.48 + 0.26, dy - 0.16, -0.085), (s * 0.48 - 0.26, dy - 0.16, -0.085), (s * 0.48 - 0.26, dy + 0.16, -0.085), (s * 0.48 + 0.26, dy + 0.16, -0.085)], [(0, 1, 2, 3)], color=(255, 246, 234), mat=LAMP, light=9.0, prog=WITH_LAMPS)
    for x in np.linspace(-0.4, 0.4, 5):
        b.box((x, 1.0, -1.16), (0.09, 0.6, 0.02), color=DARK, mat=PAINT)


LAMPS = {"pole_twin": (pole_twin, 420), "light_tower": (light_tower, 420)}
