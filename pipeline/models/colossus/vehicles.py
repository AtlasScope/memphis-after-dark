"""Parked cars and pickups, and the machines that work in the yards. Drawn from general knowledge of such vehicles, no make."""
import numpy as np

from .kit import BLACK
from mesh_format import CARPAINT, GLASS, MATTE, METAL, PAINT, RUBBER

YELLOW, ORANGE = (222, 164, 28), (214, 88, 28)


def slab(b, side, w, color=(255, 255, 255), mat=CARPAINT, tuck=0.0, **kw):
    """Side outline [(z, y)...] drawn out to width w; tuck pulls the upper points in, as car bodies do."""
    p = np.asarray(side, float)
    y0, y1 = p[:, 1].min(), p[:, 1].max()
    x = w / 2 - tuck * (p[:, 1] - y0) / max(y1 - y0, 1e-6)
    left, right = np.column_stack([-x, p[:, 1], p[:, 0]]), np.column_stack([x, p[:, 1], p[:, 0]])
    n = len(p)
    v = np.concatenate([left, right])
    b.flat(v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], color=color, mat=mat, **kw)


def turn_out(b, k):
    """Makes every triangle added since builder state k face away from the middle of what was added."""
    pts = np.concatenate([q[:, :3] for q in b.p[k:]])
    c = (pts.min(0) + pts.max(0)) / 2
    for i in range(k, len(b.p)):
        p, nn = b.p[i][:, :3], b.n[i]
        if ((p.mean(0) - c) @ nn[0]) < 0:
            b.n[i] = -nn
            b.i[i] = b.i[i][:, ::-1]


def body(b, side, w, **kw):
    k = len(b.p)
    slab(b, side, w, **kw)
    turn_out(b, k)


def wheels(b, zs, x, r=0.36, w=0.24):
    for z in zs:
        for s in (-1, 1):
            b.tube([(s * (x - w), r, z), (s * x, r, z)], r, sides=9, caps=False, color=(30, 30, 32), mat=RUBBER)
            for q, k, color, mat in ((0, 1.0, (24, 24, 26), RUBBER), (0.012, 0.62, (112, 114, 118), PAINT)):
                ring = [(s * (x + q), r + k * r * np.sin(t), z + k * r * np.cos(t)) for t in np.linspace(0, 2 * np.pi, 10)[:-1]]
                b.flat(ring, [tuple(range(9)) if s < 0 else tuple(range(8, -1, -1))], color=color, mat=mat)


def lights(b, z0, z1, w, y):
    for s in (-1, 1):
        b.box((s * w * 0.40, y, z0 - 0.005), (w * 0.17, 0.13, 0.03), color=(214, 218, 222), mat=GLASS)
        b.box((s * w * 0.42, y + 0.06, z1 + 0.005), (w * 0.12, 0.2, 0.03), color=(140, 24, 22), mat=PAINT)


def car(b, fine, L=4.75, W=1.92, H=1.72, hood=0.95, tail=0.12):
    """Sport utility vehicle or, with a lower roof and a boot, a sedan. Front towards -z."""
    z0, z1 = -L / 2, L / 2
    a, c = z0 + L * 0.27, z1 - tail * L
    if not fine:
        b.box((0, 0.62, 0), (W, 0.76, L), color=(255, 255, 255), mat=CARPAINT, skip=("-y",))
        b.box((0, (0.98 + H) / 2, (a + c) / 2 + 0.2), (W * 0.82, H - 0.98, (c - a) * 0.8), color=(40, 44, 50), mat=PAINT, skip=("-y",))
        return
    body(b, [(z0 + 0.04, 0.3), (z1 - 0.04, 0.3), (z1, 0.62), (z1 - 0.04, hood + 0.06), (a, hood + 0.02), (z0 + 0.25, hood - 0.12), (z0, 0.62)], W)
    body(b, [(a - 0.05, hood), (c + 0.32, hood + 0.03), (c, H - 0.05), (a + 0.78, H - 0.05)], W * 0.94, tuck=W * 0.09, color=(26, 30, 34), mat=GLASS)
    body(b, [(a + 0.72, H - 0.07), (c + 0.04, H - 0.07), (c - 0.06, H), (a + 0.95, H)], W * 0.80, tuck=0.04)
    for z in ((a + c) / 2 + 0.25,):
        for s in (-1, 1):
            b.beam((s * W * 0.465, hood, z), (s * W * 0.385, H - 0.05, z), 0.09, 0.05, color=(255, 255, 255), mat=CARPAINT)
    wheels(b, (z0 + L * 0.19, z1 - L * 0.2), W / 2 + 0.01)
    b.box((0, 0.27, 0), (W * 0.9, 0.18, L * 0.92), color=BLACK, mat=MATTE, skip=("+y",))
    lights(b, z0, z1, W, 0.70)


def sedan(b, fine):
    car(b, fine, L=4.7, W=1.84, H=1.44, hood=0.88, tail=0.2)


def suv(b, fine):
    car(b, fine)


def pickup(b, fine):
    """Crew-cab pickup with an open bed, the usual sight in a builders' lot."""
    L, W, H = 5.9, 2.02, 1.96
    z0, z1 = -L / 2, L / 2
    if not fine:
        b.box((0, 0.78, 0), (W, 0.76, L), color=(255, 255, 255), mat=CARPAINT, skip=("-y",))
        b.box((0, 1.52, -0.45), (W * 0.84, 0.8, 2.1), color=(44, 48, 54), mat=PAINT, skip=("-y",))
        return
    body(b, [(z0 + 0.03, 0.42), (z1 - 0.03, 0.42), (z1, 0.75), (z1, 1.16), (-1.45, 1.16), (z0 + 0.2, 1.10), (z0, 0.8)], W)
    body(b, [(-1.6, 1.14), (0.85, 1.16), (0.72, H - 0.05), (-0.75, H - 0.05)], W * 0.92, tuck=W * 0.08, color=(26, 30, 34), mat=GLASS)
    body(b, [(-0.82, H - 0.07), (0.76, H - 0.07), (0.68, H), (-0.62, H)], W * 0.80, tuck=0.04)
    for s in (-1, 1):
        b.beam((s * W * 0.455, 1.14, -0.05), (s * W * 0.385, H - 0.05, -0.05), 0.12, 0.05, color=(255, 255, 255), mat=CARPAINT)
    # Bed: a dark floor just under the rails reads as open
    b.flat([(-W * 0.41, 1.17, z1 - 0.1), (W * 0.41, 1.17, z1 - 0.1), (W * 0.41, 1.17, 1.02), (-W * 0.41, 1.17, 1.02)], [(0, 1, 2, 3)], color=(34, 35, 36), mat=MATTE)
    wheels(b, (z0 + 1.02, z1 - 1.18), W / 2 + 0.01, r=0.41, w=0.28)
    b.box((0, 0.42, 0), (W * 0.86, 0.2, L * 0.92), color=BLACK, mat=MATTE, skip=("+y",))
    lights(b, z0, z1, W, 0.86)


def angular(b, fine):
    """Bare steel pickup made of flat sheets with one ridge over the driver, several of which stand by the second roof."""
    L, W, H = 5.68, 2.03, 1.79
    z0, z1 = -L / 2, L / 2
    steel = (176, 178, 178)
    if not fine:
        b.box((0, 0.76, 0), (W, 0.72, L), color=steel, mat=PAINT, skip=("-y",))
        b.box((0, 1.4, -0.3), (W * 0.7, 0.6, 1.8), color=(70, 74, 78), mat=PAINT, skip=("-y",))
        return
    body(b, [(z0 + 0.1, 0.4), (z1 - 0.1, 0.4), (z1, 0.75), (z1, 1.17), (z0 + 0.9, 1.10), (z0, 0.92)], W, color=steel, mat=METAL)
    body(b, [(z0 + 0.85, 1.09), (1.9, 1.16), (-0.35, H)], W * 0.9, tuck=W * 0.13, color=(24, 27, 30), mat=GLASS)
    body(b, [(0.35, 1.5), (z1 - 0.02, 1.16), (z1 - 0.02, 1.19), (0.3, 1.56)], W * 0.84, color=(150, 152, 152), mat=METAL)
    wheels(b, (z0 + 0.98, z1 - 1.05), W / 2 + 0.02, r=0.44, w=0.3)
    b.box((0, 0.4, 0), (W * 0.9, 0.22, L * 0.9), color=BLACK, mat=MATTE, skip=("+y",))
    b.box((0, 1.02, z0 + 0.03), (W * 0.9, 0.04, 0.03), color=(230, 234, 238), mat=GLASS)
    b.box((0, 1.10, z1 + 0.01), (W * 0.9, 0.05, 0.03), color=(140, 24, 22), mat=PAINT)


def telehandler(b, fine):
    """Yellow lift truck with a boom, folded."""
    if not fine:
        b.box((0, 1.2, 0), (2.3, 1.2, 5.6), color=YELLOW, mat=PAINT, skip=("-y",))
        return
    b.box((0, 1.0, 0.2), (1.5, 0.7, 4.8), color=(60, 62, 62), mat=PAINT, skip=("-y",))
    b.box((-0.75, 1.7, 0.3), (0.8, 1.5, 1.5), color=(40, 46, 50), mat=GLASS, skip=("-y",))
    b.box((-0.75, 2.47, 0.3), (0.86, 0.08, 1.6), color=YELLOW, mat=PAINT)
    b.box((0.8, 1.35, 0.6), (0.7, 0.8, 2.4), color=YELLOW, mat=PAINT, skip=("-y",))
    b.beam((0.1, 2.3, 2.6), (0.1, 1.5, -3.0), 0.42, 0.42, caps=True, color=YELLOW, mat=PAINT)
    b.beam((0.1, 1.5, -3.0), (0.1, 0.5, -3.5), 0.3, 0.3, caps=True, color=(50, 52, 52), mat=PAINT)
    for s in (-0.35, 0.55):
        b.box((s, 0.32, -4.1), (0.14, 0.06, 1.3), color=(50, 52, 52), mat=PAINT)
    wheels(b, (-1.6, 1.8), 1.2, r=0.62, w=0.4)


def excavator(b, fine):
    """Crawler excavator, its bucket resting on the ground."""
    if not fine:
        b.box((0, 1.5, 0.5), (2.6, 2.0, 3.6), color=YELLOW, mat=PAINT, skip=("-y",))
        b.beam((0.2, 2.2, -1.0), (0.2, 4.4, -3.8), 0.5, 0.5, color=YELLOW, mat=PAINT)
        return
    for s in (-1.1, 1.1):
        body(b, [(-2.0, 0.1), (2.0, 0.1), (2.3, 0.5), (2.0, 0.92), (-2.0, 0.92), (-2.3, 0.5)], 0.6, color=(44, 44, 46), mat=RUBBER)
        for i in range(len(b.p) - 8, len(b.p)):
            b.p[i][:, 0] += s
    b.box((0.35, 1.75, 0.9), (1.9, 1.3, 2.9), color=YELLOW, mat=PAINT, skip=("-y",))
    b.box((-0.85, 2.0, -0.3), (0.95, 1.9, 1.7), color=(36, 42, 46), mat=GLASS, skip=("-y",))
    b.box((-0.85, 2.98, -0.3), (1.0, 0.08, 1.8), color=YELLOW, mat=PAINT)
    for p, q, w in (((0.2, 1.8, -0.8), (0.2, 4.7, -3.0), 0.5), ((0.2, 4.7, -3.0), (0.2, 4.3, -4.6), 0.45), ((0.2, 4.8, -4.4), (0.2, 1.2, -5.8), 0.36)):
        b.beam(p, q, w * 0.7, w, caps=True, color=YELLOW, mat=PAINT)
    b.box((0.2, 0.55, -5.5), (1.1, 0.9, 0.9), color=(60, 60, 58), mat=PAINT)


def boom_lift(b, fine):
    """Orange work platform on a folded boom."""
    if not fine:
        b.box((0, 0.9, 0), (2.2, 1.2, 4.2), color=ORANGE, mat=PAINT, skip=("-y",))
        return
    b.box((0, 0.85, 0), (1.9, 0.5, 3.0), color=(70, 72, 72), mat=PAINT)
    b.box((0, 1.5, 0.9), (1.7, 0.9, 1.9), color=ORANGE, mat=PAINT)
    b.beam((0, 2.2, 1.6), (0, 2.5, -4.2), 0.34, 0.34, caps=True, color=ORANGE, mat=PAINT)
    b.beam((0, 2.5, -4.2), (0, 1.5, -5.0), 0.2, 0.2, color=ORANGE, mat=PAINT)
    for h in (0.6, 1.1, 1.6):
        for a, c in (((-0.9, -5.0), (0.9, -5.0)), ((-0.9, -5.9), (0.9, -5.9)), ((-0.9, -5.0), (-0.9, -5.9)), ((0.9, -5.0), (0.9, -5.9))):
            b.beam((a[0], 0.5 + h, a[1]), (c[0], 0.5 + h, c[1]), 0.05, 0.05, color=(222, 222, 220), mat=PAINT)
    b.box((0, 0.98, -5.45), (1.8, 0.08, 0.9), color=(110, 112, 112), mat=PAINT)
    wheels(b, (-1.1, 1.1), 1.12, r=0.46, w=0.34)


MODELS = {"suv": (suv, 210), "sedan": (sedan, 210), "pickup": (pickup, 220), "angular": (angular, 220), "telehandler": (telehandler, 260), "excavator": (excavator, 280), "boom_lift": (boom_lift, 260)}

# Paint, linear light, with the share of cars that wear it (white and black lead in the United States)
PAINTS = [((0.74, 0.75, 0.74), 0.30), ((0.012, 0.012, 0.014), 0.20), ((0.13, 0.135, 0.14), 0.18), ((0.38, 0.39, 0.40), 0.11), ((0.05, 0.085, 0.16), 0.08), ((0.24, 0.022, 0.018), 0.07), ((0.30, 0.27, 0.22), 0.04), ((0.05, 0.06, 0.045), 0.02)]
