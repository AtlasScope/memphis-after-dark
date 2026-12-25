"""What drives and stands around parked freighters: tractors, dollies with containers, main deck loaders, tankers, stairs.

Generic machines with the sizes common in the trade, not copies of single makes. Origins are on the ground, fronts point
to -Z. The loader's two platforms are moving parts that the renderer lifts.
"""
import numpy as np
import shapely

from mesh_format import GLASS, LAMP, MATTE, METAL, PAINT, RUBBER, ALWAYS

from . import parts as p
from .parts import Craft

WHITE, YELLOW, GREY, DARK, ALU = (236, 237, 238), (222, 168, 30), (120, 124, 128), (44, 46, 50), (186, 190, 194)
PURPLE = (77, 20, 140)
BRIDGE, PLATFORM = p.FLAP_OUT, p.FLAP_IN


def solid(b, x, z, y0, y1, w, l, r=0.12, top=0.08, **kw):
    """A box with rounded corners in plan and a sloping edge around its top."""
    plan = shapely.box(x - w / 2, -z - l / 2, x + w / 2, -z + l / 2).buffer(-r).buffer(r, quad_segs=2)
    b.prism(plan, y0, y1 - top, top=False, **kw)
    a, c = np.asarray(plan.exterior.coords)[:-1], np.asarray(plan.buffer(-top, join_style="mitre").exterior.coords)[:-1]
    if len(a) != len(c):
        b.prism(plan, y1 - top, y1, **kw)
        return
    k = np.argmin(np.linalg.norm(c - a[0], axis=1))
    c = np.roll(c, -k, 0)
    n = len(a)
    if np.linalg.norm(c[1] - a[1]) > np.linalg.norm(c[-1] - a[1]):
        c = np.roll(c[::-1], 1, 0)
    ccw = np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1]) > 0
    up = lambda q, y: (q[0], y, -q[1])
    v = [up(q, y1 - top) for q in a] + [up(q, y1) for q in c]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    b.flat(v, [t if ccw else t[::-1] for t in f], **kw)
    b.flat([up(q, y1) for q in c], [tuple(range(n)) if ccw else tuple(range(n))[::-1]], **kw)


def wheels(b, xs, zs, r, w, sides=12):
    for x in xs:
        for z in zs:
            p.wheel(b, x, r, z, r, w, sides)


def lamps(b, x, y, z, size=(0.18, 0.12), back=False):
    """A pair of lamps on the front or the rear."""
    for way in (-1, 1):
        b.box((way * x, y, z), (size[0], size[1], 0.05), color=(200, 30, 24) if back else (244, 244, 238), mat=LAMP, light=0.4 if back else 6.0, skip=("-z",) if back else ("+z",))


def tug():
    """A heavy pushback tractor: low and wide, with a cab in front."""
    b = Craft("tug@0")
    solid(b, 0, 0, 0.42, 1.28, 2.9, 7.6, 0.25, 0.1, color=WHITE, mat=PAINT)
    b.box((0, 0.5, 0), (2.7, 0.3, 7.2), color=DARK, mat=PAINT, skip=("+y",))
    solid(b, 0, -2.7, 1.25, 2.28, 2.2, 1.7, 0.18, 0.12, color=WHITE, mat=PAINT)
    b.box((0, 1.82, -2.7), (2.24, 0.5, 1.74), color=(30, 34, 38), mat=GLASS, skip=("+y", "-y"))
    solid(b, 0, 1.2, 1.25, 1.5, 2.3, 4.2, 0.2, 0.08, color=GREY, mat=PAINT)
    wheels(b, (-1.2, 1.2), (-2.4, 2.4), 0.62, 0.44, 14)
    lamps(b, 1.1, 0.85, -3.82)
    lamps(b, 1.1, 0.85, 3.82, back=True)
    b.box((0, 0.55, -4.1), (0.9, 0.12, 0.7), color=YELLOW, mat=PAINT)
    b.lathe([(0.09, 0.0), (0.1, 0.12), (0.0, 0.17)], center=(0, 2.28, -2.4), sides=8, color=(255, 150, 20), mat=LAMP, light=5.0, prog=ALWAYS)
    return b


def tractor():
    """The small tractor that pulls trains of dollies."""
    b = Craft("tractor@0")
    solid(b, 0, -0.55, 0.35, 1.0, 1.42, 1.9, 0.12, 0.08, color=WHITE, mat=PAINT)
    solid(b, 0, 0.95, 0.35, 0.86, 1.42, 1.1, 0.1, 0.05, color=WHITE, mat=PAINT)
    b.box((0, 0.42, 0.1), (1.2, 0.2, 2.9), color=DARK, mat=PAINT)
    b.box((0, 0.95, 0.55), (1.0, 0.5, 0.14), color=DARK, mat=RUBBER)
    for x in (-0.62, 0.62):
        for z in (-0.35, 1.15):
            p.pipe(b, (x, 0.9, z), (x * 0.95, 1.98, z), 0.035, sides=5, color=DARK)
    solid(b, 0, 0.4, 1.96, 2.06, 1.46, 1.8, 0.1, 0.04, color=WHITE, mat=PAINT)
    b.box((0, 1.5, -0.38), (1.2, 0.8, 0.02), color=(40, 46, 50), mat=GLASS)
    wheels(b, (-0.62, 0.62), (-1.0, 0.95), 0.32, 0.22, 11)
    lamps(b, 0.5, 0.72, -1.52, (0.16, 0.14))
    lamps(b, 0.55, 0.7, 1.52, (0.12, 0.1), True)
    b.lathe([(0.07, 0.0), (0.08, 0.1), (0.0, 0.14)], center=(0, 2.06, 0.6), sides=7, color=(255, 150, 20), mat=LAMP, light=4.0, prog=ALWAYS)
    return b


def dolly():
    """A container dolly for a main deck container, with its tow bar in front."""
    b = Craft("dolly@0")
    b.box((0, 0.46, 0), (2.44, 0.1, 3.3), color=GREY, mat=METAL)
    for x in (-1.2, 1.2):
        b.box((x, 0.5, 0), (0.06, 0.2, 3.3), color=YELLOW, mat=PAINT)
    wheels(b, (-0.9, 0.9), (-1.05, 1.05), 0.2, 0.14, 8)
    b.box((0, 0.36, -1.95), (0.1, 0.08, 0.75), color=YELLOW, mat=PAINT)
    return b


def can():
    """A main deck container with the slanted upper edges that follow the body of the aircraft."""
    b = Craft("can@0")
    prof = [(-1.21, 0.02), (1.21, 0.02), (1.21, 1.7), (0.98, 2.22), (0.62, 2.42), (-0.62, 2.42), (-0.98, 2.22), (-1.21, 1.7)]
    n = len(prof)
    z0, z1 = -1.58, 1.58
    v = [(x, y, z0) for x, y in prof] + [(x, y, z1) for x, y in prof]
    b.flat(v, [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(1, n)], color=ALU, mat=METAL)
    b.flat(v, [tuple(range(n))[::-1], tuple(range(n, 2 * n))], color=WHITE, mat=PAINT)
    # Frame rails and the door curtain.
    for x in (-1.2, 1.2):
        for z in (z0, z1):
            b.box((x, 0.86, z), (0.07, 1.7, 0.07), color=ALU, mat=METAL)
    for x in (-1.216, 1.216):
        b.box((x, 0.95, 0), (0.012, 0.62, 1.7), color=PURPLE, mat=PAINT)
    b.box((0, 0.1, 0), (2.48, 0.12, 3.24), color=ALU, mat=METAL)
    return b


def full():
    """A dolly with its container on it, one model because hundreds of them move at once."""
    b = Craft("full@0")
    b.merge(dolly())
    b.merge(can(), offset=(0, 0.53, 0))
    return b


def far(name, shapes):
    """A few boxes that stand in for a machine more than a hundred metres away: (middle, size, colour), or for something that
    slopes (from, to, (width, depth), colour)."""
    b = Craft(f"{name}@1")
    for s in shapes:
        if len(s) == 3:
            b.box(s[0], s[1], color=s[2], mat=PAINT, skip=("-y",))
        else:
            b.beam(s[0], s[1], *s[2], color=s[3], mat=PAINT)
    return b


def bags():
    """A covered cart for suitcases, open at the sides behind curtains."""
    b = Craft("bags@0")
    b.box((0, 0.48, 0), (1.55, 0.12, 3.1), color=GREY, mat=METAL)
    b.box((0, 1.98, 0), (1.6, 0.07, 3.2), color=(64, 92, 150), mat=PAINT)
    for z in (-1.5, 1.5):
        b.box((0, 1.24, z), (1.5, 1.42, 0.05), color=(170, 174, 178), mat=METAL)
    b.box((0, 1.24, 0), (0.05, 1.42, 3.0), color=(150, 154, 158), mat=METAL)
    rng = np.random.default_rng(12)
    for x in (-0.4, 0.4):
        z = -1.35
        while z < 1.2:
            d, h = rng.uniform(0.28, 0.5), rng.uniform(0.4, 0.95)
            b.box((x, 0.54 + h / 2, z + d / 2), (0.55, h, d - 0.03), color=[(38, 40, 46), (96, 32, 36), (44, 62, 92), (120, 116, 108), (60, 66, 60)][rng.integers(5)], mat=PAINT, skip=("-y",))
            z += d
    b.box((0, 0.4, -1.95), (0.09, 0.07, 0.85), color=DARK, mat=PAINT)
    wheels(b, (-0.62, 0.62), (-1.05, 1.05), 0.2, 0.13, 8)
    return b


def belt():
    """A belt loader: a low truck with a conveyor that reaches up to the hold."""
    b = Craft("belt@0")
    solid(b, 0, 0.3, 0.4, 0.92, 1.9, 6.4, 0.15, 0.06, color=WHITE, mat=PAINT)
    b.box((0, 0.42, 0.3), (1.5, 0.2, 6.0), color=DARK, mat=PAINT)
    lo, hi = (0.42, 1.0, 3.9), (0.42, 2.05, -3.9)
    b.beam(lo, hi, 0.86, 0.22, color=YELLOW, mat=PAINT)
    b.beam((0.42, 1.125, 3.8), (0.42, 2.175, -3.8), 0.66, 0.02, color=(28, 28, 30), mat=RUBBER)
    p.pipe(b, (0.1, 0.9, -1.7), (0.1, 1.62, -1.9), 0.05, sides=6)
    p.pipe(b, (0.74, 0.9, -1.7), (0.74, 1.62, -1.9), 0.05, sides=6)
    b.box((-0.5, 1.12, 0.9), (0.6, 0.4, 0.16), color=DARK, mat=RUBBER)
    wheels(b, (-0.82, 0.82), (-1.9, 2.4), 0.34, 0.24, 10)
    lamps(b, 0.7, 0.72, -2.92, (0.16, 0.12))
    lamps(b, 0.75, 0.72, 3.52, (0.12, 0.1), True)
    b.lathe([(0.07, 0.0), (0.08, 0.1), (0.0, 0.14)], center=(-0.75, 0.92, 2.9), sides=7, color=(255, 150, 20), mat=LAMP, light=4.0, prog=ALWAYS)
    return b


def sock():
    """A lit wind cone of the larger size, 3.7 m long, on its mast. The cloth points to -Z and hangs when there is no wind."""
    b = Craft("sock@0")
    p.pipe(b, (0, 0, 0), (0, 5.6, 0), 0.06, sides=8, color=(232, 120, 40))
    b.box((0, 0.08, 0), (0.7, 0.16, 0.7), color=(170, 168, 160), mat=PAINT, skip=("-y",))
    p.pipe(b, (0, 5.55, 0), (0, 5.9, -0.9), 0.03, sides=5, color=(200, 200, 200))
    b.lathe([(0.2, 0.0), (0.24, 0.08), (0.0, 0.18)], center=(0, 5.86, -0.9), sides=8, color=(255, 244, 214), mat=LAMP, light=2.4)
    b.piece = BRIDGE
    a = np.linspace(0, 2 * np.pi, 15)
    z = np.array([-0.12, -0.7, -1.5, -2.4, -3.2, -3.78])
    r = np.interp(-z, [0.12, 3.78], [0.46, 0.2])
    P = np.array([[(ri * np.cos(t), 5.35 + ri * np.sin(t), zi) for t in a] for ri, zi in zip(r, z)])
    N = np.array([[(np.cos(t), np.sin(t), -0.07) for t in a] for _ in z])
    n = len(a)
    tri = [q for i in range(len(z) - 1) for k in range(n - 1) for o in [i * n + k] for q in ((o, o + n, o + n + 1), (o, o + n + 1, o + 1))]
    if np.cross(P[1, 0] - P[0, 0], P[1, 1] - P[0, 0]) @ N[0, 0] < 0:
        tri = [q[::-1] for q in tri]
    kw = dict(color=(255, 104, 24), mat=MATTE, light=0.012)
    b.add(P.reshape(-1, 3), N.reshape(-1, 3), tri, **kw)
    b.add(P.reshape(-1, 3), -N.reshape(-1, 3), [q[::-1] for q in tri], **kw)
    b.piece = p.STILL
    return b


def radar():
    """The antenna on the control tower that watches the ground: a bar of 5.6 metres that turns on its drum."""
    b = Craft("radar@0")
    b.lathe([(0.26, 0.0), (0.26, 0.35), (0.12, 0.45), (0.12, 0.62)], sides=8, color=(150, 150, 148), mat=PAINT)
    b.box((0, 0.98, 0.06), (5.6, 0.74, 0.16), color=(214, 214, 210), mat=PAINT)
    b.box((0, 0.98, 0.3), (4.6, 0.12, 0.34), color=(150, 150, 148), mat=PAINT)
    b.box((0, 0.72, -0.42), (0.18, 0.12, 0.9), color=(150, 150, 148), mat=PAINT)
    return b


def loader():
    """A main deck loader: the wide platform rides up and down, the bridge stays at the height of the door."""
    b = Craft("loader@0")
    for x in (-1.75, 1.75):
        b.box((x, 0.55, 0.6), (0.4, 0.5, 9.2), color=YELLOW, mat=PAINT)
        for z in (-3.7, 5.0):
            b.box((x, 2.2, z), (0.22, 3.6, 0.22), color=GREY, mat=METAL)
    b.box((0, 0.22, 5.1), (3.6, 0.24, 0.4), color=YELLOW, mat=PAINT)
    b.box((0, 0.5, -3.9), (3.6, 0.36, 0.4), color=YELLOW, mat=PAINT)
    wheels(b, (-1.65, 1.65), (-3.3, 3.2, 4.2), 0.42, 0.34, 11)
    lamps(b, 1.6, 0.8, 5.36, (0.2, 0.14), True)
    b.piece = PLATFORM
    b.box((0, 0.38, 1.4), (3.06, 0.16, 6.6), color=GREY, mat=METAL)
    for z in np.arange(-1.6, 4.6, 0.55):
        p.pipe(b, (-1.4, 0.49, z), (1.4, 0.49, z), 0.05, sides=5, color=ALU, mat=METAL)
    for x in (-1.5, 1.5):
        b.box((x, 0.56, 1.4), (0.07, 0.24, 6.6), color=YELLOW, mat=PAINT)
    b.piece = BRIDGE
    b.box((0, 0.72, -3.4), (3.3, 0.16, 2.6), color=GREY, mat=METAL)
    for z in np.arange(-4.4, -2.2, 0.55):
        p.pipe(b, (-1.45, 0.83, z), (1.45, 0.83, z), 0.05, sides=5, color=ALU, mat=METAL)
    # The operator stands at the left of the bridge behind a rail.
    b.box((-2.05, 0.72, -3.2), (0.8, 0.1, 1.6), color=GREY, mat=METAL)
    for z in (-3.95, -3.2, -2.45):
        p.pipe(b, (-2.42, 0.74, z), (-2.42, 1.85, z), 0.025, sides=5, color=YELLOW)
    p.pipe(b, (-2.42, 1.84, -3.95), (-2.42, 1.84, -2.45), 0.025, sides=5, color=YELLOW)
    b.box((-2.1, 1.35, -3.85), (0.5, 0.5, 0.2), color=DARK, mat=PAINT)
    b.box((1.5, 1.5, -4.4), (0.12, 0.1, 0.1), color=(244, 244, 238), mat=LAMP, light=8.0)
    b.piece = p.STILL
    return b


def cab(b, front, back, y0, y1, half, lean=0.5):
    """Upper part of a truck's cab from `front` to `back`: a sloping windscreen, side windows, all a little narrower at the top."""
    low = [(-half, y0, front), (half, y0, front), (half, y0, back), (-half, y0, back)]
    top = [(-half + 0.13, y1, front + lean), (half - 0.13, y1, front + lean), (half - 0.13, y1, back - 0.05), (-half + 0.13, y1, back - 0.05)]
    v = np.array(low + top)
    sides = [(1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)]
    b.flat(v, [*sides, (7, 6, 5, 4)], color=WHITE, mat=PAINT)
    solid(b, 0, (front + lean + back) / 2 - 0.02, y1 - 0.03, y1 + 0.12, 2 * half - 0.2, back - front - lean + 0.1, 0.12, 0.08, color=WHITE, mat=PAINT)
    for k, f in enumerate((sides[0], sides[1], sides[3])):
        q = v[list(f)]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        n /= np.linalg.norm(n)
        at = lambda s, t: (q[0] * (1 - s) + q[1] * s) * (1 - t) + (q[3] * (1 - s) + q[2] * s) * t + n * 0.012
        s0, s1 = (0.05, 0.95) if k == 0 else (0.24, 0.92) if k == 1 else (0.08, 0.76)
        b.flat([at(s0, 0.1), at(s1, 0.1), at(s1, 0.9), at(s0, 0.9)], [(0, 1, 2, 3)], color=(30, 34, 38), mat=GLASS)


def tanker():
    """A fuel truck."""
    b = Craft("tanker@0")
    b.box((0, 0.78, 0.2), (1.1, 0.24, 10.0), color=DARK, mat=PAINT)
    solid(b, 0, -3.72, 0.55, 1.56, 2.3, 1.32, 0.1, 0.05, color=WHITE, mat=PAINT)
    solid(b, 0, -4.78, 0.72, 1.52, 1.86, 1.4, 0.2, 0.2, color=WHITE, mat=PAINT)
    cab(b, -4.3, -3.08, 1.54, 2.36, 1.14)
    b.box((0, 1.02, -5.49), (1.1, 0.5, 0.05), color=DARK, mat=METAL)
    b.box((0, 0.6, -5.5), (2.3, 0.26, 0.22), color=(196, 198, 200), mat=METAL)
    for way in (-1, 1):
        # Mudguards, mirrors and the steps behind the front wheels.
        b.box((way * 1.0, 1.12, -4.62), (0.34, 0.12, 1.24), color=WHITE, mat=PAINT)
        b.box((way * 1.36, 1.86, -4.16), (0.2, 0.42, 0.07), color=DARK, mat=PAINT)
        b.box((way * 1.0, 0.5, -3.7), (0.34, 0.1, 0.8), color=GREY, mat=METAL)
    # The tank: an oval on its side.
    a = np.linspace(0, 2 * np.pi, 17)
    q = np.stack([1.2 * np.cos(a), 1.85 + 0.82 * np.sin(a)], 1)
    n = len(a)
    P = np.concatenate([np.c_[q, np.full(n, z)] for z in (-2.85, 5.0)])
    N = np.stack([np.cos(a) / 1.2, np.sin(a) / 0.82, 0 * a], 1)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    b.add(P, np.r_[N, N], [t for i in range(n - 1) for t in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))][::1], color=WHITE, mat=PAINT) if np.cross(P[1] - P[0], P[n + 1] - P[0]) @ N[0] > 0 else b.add(P, np.r_[N, N], [t[::-1] for i in range(n - 1) for t in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i))], color=WHITE, mat=PAINT)
    for z, s in ((-2.85, -1), (5.0, 1)):
        ring = [(*c, z) for c in q[:-1]]
        b.flat(ring, [tuple(range(16)) if s > 0 else tuple(range(16))[::-1]], color=WHITE, mat=PAINT)
    b.box((0, 2.72, 1.0), (0.7, 0.08, 6.4), color=GREY, mat=METAL)
    b.box((1.05, 1.0, 3.9), (0.4, 0.7, 1.8), color=GREY, mat=PAINT)
    wheels(b, (-1.0, 1.0), (-4.62, 2.7, 3.8), 0.5, 0.32, 12)
    lamps(b, 0.78, 1.0, -5.5)
    lamps(b, 0.95, 0.95, 5.22, back=True)
    b.lathe([(0.08, 0.0), (0.09, 0.12), (0.0, 0.16)], center=(0, 2.48, -3.5), sides=7, color=(255, 150, 20), mat=LAMP, light=4.0, prog=ALWAYS)
    return b


def stairs():
    """Steps for the crew at the left front door; the top lands 4.6 m up."""
    b = Craft("stairs@0")
    top, run = 4.6, 6.2
    for x in (-0.72, 0.72):
        b.beam((x, 0.55, 3.1), (x, top - 0.1, 3.1 - run), 0.08, 0.3, color=WHITE, mat=PAINT)
        p.pipe(b, (x, 1.65, 3.1), (x, top + 1.05, 3.1 - run), 0.03, sides=5, color=ALU, mat=METAL)
        p.pipe(b, (x, top + 1.05, 3.1 - run), (x, top + 1.05, 1.7 - run), 0.03, sides=5, color=ALU, mat=METAL)
        for k in range(6):
            f = k / 5
            y, z = 0.55 + (top - 0.65) * f, 3.1 - run * f
            p.pipe(b, (x, y, z), (x, y + 1.1, z), 0.022, sides=5, color=ALU, mat=METAL)
    for k in range(20):
        f = (k + 0.5) / 20
        b.box((0, 0.55 + (top - 0.65) * f, 3.1 - run * f), (1.4, 0.04, 0.3), color=GREY, mat=METAL)
    b.box((0, top, 1.0 - run + 1.3), (1.6, 0.1, 1.7), color=GREY, mat=METAL)
    for x in (-0.7, 0.7):
        p.pipe(b, (x, 0.3, -2.4), (x, top - 0.1, -2.4), 0.06, sides=6)
    b.box((0, 0.42, 0.2), (1.7, 0.2, 6.2), color=GREY, mat=PAINT)
    wheels(b, (-0.8, 0.8), (-2.4, 2.4), 0.3, 0.2, 10)
    return b


def cart():
    """Ground power unit or air starter: a boxy trailer."""
    b = Craft("cart@0")
    solid(b, 0, 0, 0.42, 1.62, 1.6, 2.9, 0.08, 0.06, color=YELLOW, mat=PAINT)
    b.box((0, 1.0, 1.47), (1.2, 0.7, 0.02), color=DARK, mat=METAL)
    b.box((0, 0.36, -1.9), (0.09, 0.08, 1.0), color=DARK, mat=PAINT)
    wheels(b, (-0.7, 0.7), (-0.9, 0.9), 0.26, 0.18, 8)
    b.box((0.5, 1.66, 0.6), (0.24, 0.08, 0.24), color=(244, 244, 238), mat=LAMP, light=3.0)
    return b


def van():
    """Crew van and general runabout."""
    b = Craft("van@0")
    solid(b, 0, 0.1, 0.42, 1.12, 1.95, 5.2, 0.2, 0.06, color=WHITE, mat=PAINT)
    solid(b, 0, 0.55, 1.08, 2.1, 1.82, 4.1, 0.22, 0.14, color=WHITE, mat=PAINT)
    b.box((0, 1.55, 0.6), (1.86, 0.5, 3.7), color=(30, 34, 38), mat=GLASS, skip=("+y", "-y"))
    b.flat([(-0.8, 1.1, -1.72), (0.8, 1.1, -1.72), (0.72, 1.92, -1.36), (-0.72, 1.92, -1.36)], [(3, 2, 1, 0)], color=(30, 34, 38), mat=GLASS)
    wheels(b, (-0.86, 0.86), (-1.6, 1.75), 0.36, 0.24, 11)
    lamps(b, 0.72, 0.8, -2.52)
    lamps(b, 0.8, 0.9, 2.72, (0.14, 0.24), True)
    return b


ALL = {"tug": tug, "tractor": tractor, "dolly": dolly, "full": full, "can": can, "loader": loader, "tanker": tanker, "stairs": stairs, "cart": cart, "van": van, "belt": belt, "bags": bags, "sock": sock, "radar": radar}

CAN = ((0, 1.7, 0), (2.4, 2.2, 3.1), (206, 209, 213))
DECK = ((0, 0.4, 0), (2.44, 0.3, 3.3), GREY)
FAR = {
    "tractor": [((0, 0.7, 0.2), (1.42, 0.7, 3.0), WHITE), ((0, 1.5, 0.4), (1.3, 1.1, 1.7), GREY)],
    "dolly": [DECK],
    "full": [DECK, CAN],
    "can": [((0, 1.2, 0), (2.4, 2.4, 3.1), (206, 209, 213))],
    "loader": [((0, 0.6, 0.5), (3.7, 0.7, 9.4), YELLOW), ((-1.75, 2.2, 0.6), (0.3, 3.6, 9.0), GREY), ((1.75, 2.2, 0.6), (0.3, 3.6, 9.0), GREY)],
    "tanker": [((0, 1.7, 1.0), (2.4, 1.9, 8.0), WHITE), ((0, 1.5, -3.7), (2.2, 1.9, 1.2), WHITE), ((0, 1.05, -4.8), (1.9, 0.9, 1.4), WHITE)],
    "van": [((0, 1.2, 0.2), (1.95, 1.7, 5.0), WHITE)],
    "bags": [((0, 1.2, 0), (1.5, 1.6, 3.1), (110, 126, 150))],
    "tug": [((0, 0.8, 0), (2.9, 0.96, 7.6), WHITE), ((0, 1.77, -2.7), (2.2, 1.03, 1.7), (92, 96, 100)), ((0, 1.38, 1.2), (2.3, 0.25, 4.2), GREY)],
    "cart": [((0, 0.95, 0), (1.6, 1.34, 2.9), YELLOW)],
    "belt": [((0, 0.6, 0.3), (1.9, 0.64, 6.4), WHITE), ((0.42, 1.0, 3.9), (0.42, 2.05, -3.9), (0.86, 0.3), YELLOW)],
    "stairs": [((0, 0.5, 3.1), (0, 4.5, -3.1), (1.5, 0.3), WHITE), ((0, 4.6, -3.9), (1.6, 0.1, 1.7), GREY), ((0, 0.42, 0.2), (1.7, 0.2, 6.2), GREY)]
    + [((x, 1.62, 3.1), (x, 5.62, -3.1), (0.05, 0.07), ALU) for x in (-0.72, 0.72)] + [((x, 0.4, -2.4), (x, 4.4, -2.4), (0.13, 0.13), GREY) for x in (-0.7, 0.7)],
}
