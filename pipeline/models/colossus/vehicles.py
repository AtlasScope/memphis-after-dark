"""Parked vehicles, with bodies from the city's traffic, and the machines that work in the yards. No make."""
import numpy as np

from .kit import BLACK, disc
from mesh_format import CARPAINT, GLASS, LAMP, MATTE, METAL, PAINT, RUBBER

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


def wheels(b, zs, x, r=0.36, w=0.24, sides=14):
    """Pairs of wheels: tyre, its bevelled shoulder, rim and hub."""
    for z in zs:
        for s in (-1, 1):
            b.tube([(s * (x - w), r, z), (s * (x - 0.03), r, z), (s * x, r, z)], [r, r, r * 0.9], sides=sides, caps=False, color=(30, 30, 32), mat=RUBBER)
            for q, k, color, mat in ((0, 0.9, (24, 24, 26), RUBBER), (0.012, 0.58, (112, 114, 118), PAINT), (0.03, 0.2, (70, 72, 74), PAINT)):
                n = sides if k > 0.5 else 6
                ring = [(s * (x + q), r + k * r * np.sin(t), z + k * r * np.cos(t)) for t in np.linspace(0, 2 * np.pi, n + 1)[:-1]]
                b.flat(ring, [tuple(range(n)) if s < 0 else tuple(range(n - 1, -1, -1))], color=color, mat=mat)
            disc(b, s * (x - w), r, z, r, -s, sides, color=(18, 18, 19), mat=RUBBER, ao=0.5)


def lights(b, z0, z1, w, y):
    for s in (-1, 1):
        b.box((s * w * 0.40, y, z0 - 0.005), (w * 0.17, 0.13, 0.03), color=(214, 218, 222), mat=GLASS)
        b.box((s * w * 0.42, y + 0.06, z1 + 0.005), (w * 0.12, 0.2, 0.03), color=(140, 24, 22), mat=PAINT)


def bonnet(b, c):
    """Closes the plainest bodies of the kit between their nose and the windscreen, where they are open to the sky."""
    side = [r for (k, _), r in zip(c.st, c.rim_) if k == "S"]
    p, q = side[0], side[-1]
    z = c.z0 + c.s["cabin"]["base"][1]
    if z <= p[2]:
        return
    y = np.interp(z, (p[2], q[2]), (p[1], q[1])) + 0.03
    x = c.s["cabin"]["wbase"][0]
    b.flat([(-p[0], p[1], p[2]), (p[0], p[1], p[2]), (x, y, z), (-x, y, z)], [(3, 2, 1, 0)], color=(255, 255, 255), mat=CARPAINT)


def parked(name):
    """A body from the city's traffic (pipeline/models/vehicles) at its middle or plainest level, its lamps dark."""
    def make(b, fine):
        from vehicles import saloon
        from vehicles.cars import PLASTIC

        m, c = saloon.car(name, 1 if fine else 2)
        for k, (at, col, g) in enumerate(zip(m.p, m.c, m.g)):
            at[:, 3] = 0  # which wheel it belongs to
            if (col[:, :3] == (38, 39, 40)).all() and (m.n[k][:, 0] * at[:, 0] > 0.5).all():  # the sides of an open bed look inwards
                m.n[k], m.i[k] = -m.n[k], m.i[k][:, ::-1]
            col[(col == (*PLASTIC["color"], PLASTIC["mat"])).all(1)] = (255, 255, 255, CARPAINT)  # so far off the sill is painted, not half the door
            lamp = col[:, 3] == LAMP
            col[lamp, :3] *= 0.7
            col[lamp, 3] = PAINT
            g[:, :2] = 0
        if not fine:
            bonnet(m, c)
        b.merge(m)
        if fine:  # the far wheels seen under the body, and the shade it stands in
            x, w = c.W / 2 - 0.27, c.W / 2 - 0.16
            for z in c.axles:
                for s in (-1, 1):
                    disc(b, s * (x - 0.01), c.r, z, c.r * 0.96, -s, 10, color=(16, 16, 17), mat=RUBBER, ao=0.4)
            z0, z1 = c.z0 + 0.22, -c.z0 - 0.22
            b.flat([(-w, 0.025, z0), (w, 0.025, z0), (w, 0.025, z1), (-w, 0.025, z1)], [(3, 2, 1, 0)], color=(20, 19, 18), mat=MATTE, ao=0.35)
    return make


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


def cab(b, x, y, z, frame):
    """Driver's cab between limits: glass, corner posts, roof and the sheet below the windows."""
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    sill = y0 + (y1 - y0) * 0.38
    b.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0 - 0.06, y1 - y0, z1 - z0 - 0.06), color=(26, 30, 34), mat=GLASS, skip=("-y", "+y"))
    b.box(((x0 + x1) / 2, (y0 + sill) / 2, (z0 + z1) / 2), (x1 - x0, sill - y0, z1 - z0), color=frame, mat=PAINT, skip=("-y",))
    b.box(((x0 + x1) / 2, y1 + 0.04, (z0 + z1) / 2), (x1 - x0 + 0.08, 0.1, z1 - z0 + 0.1), color=frame, mat=PAINT)
    for px in (x0 + 0.03, x1 - 0.03):
        for pz in (z0 + 0.03, z1 - 0.03):
            b.beam((px, sill, pz), (px, y1, pz), 0.08, 0.08, up=(1, 0, 0.01), color=(38, 40, 42), mat=PAINT)


def ram(b, p, q, r=0.075, reach=0.55):
    """Hydraulic cylinder: barrel from p on, bright rod up to q."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    m = p + (q - p) * reach
    b.tube([p, m], r, sides=8, color=(44, 46, 48), mat=PAINT)
    b.tube([m, q], r * 0.55, sides=6, caps=False, color=(196, 198, 200), mat=METAL)


def telehandler(b, fine):
    """Yellow lift truck with a boom, folded, pallet forks in front."""
    if not fine:
        b.box((0, 1.2, 0), (2.3, 1.2, 5.6), color=YELLOW, mat=PAINT, skip=("-y",))
        return
    grey = (50, 52, 54)
    b.box((0, 0.88, 0.1), (1.25, 0.5, 4.9), color=grey, mat=PAINT)
    cab(b, (-1.14, -0.30), (0.95, 2.52), (-0.55, 1.05), YELLOW)
    body_at(b, 0.80, [(-0.30, 0.95), (2.15, 0.95), (2.15, 1.45), (1.95, 1.62), (0.05, 1.78), (-0.30, 1.55)], 0.74, color=YELLOW, mat=PAINT)
    for z in (0.35, 0.75, 1.15):
        b.box((1.175, 1.25, z), (0.02, 0.36, 0.22), color=(34, 36, 38), mat=PAINT)
    body(b, [(1.95, 0.75), (2.75, 0.75), (2.75, 1.55), (2.5, 1.95), (1.95, 1.95)], 1.1, color=grey, mat=PAINT)
    b.tube([(0.98, 1.7, 1.75), (0.98, 2.15, 1.75), (0.98, 2.22, 1.85)], 0.045, sides=6, color=(96, 84, 74), mat=PAINT)
    # Boom in two lengths, its ram, the head with two forks
    b.beam((0.22, 2.02, 2.45), (0.22, 1.52, -2.25), 0.40, 0.46, caps=True, color=YELLOW, mat=PAINT)
    b.beam((0.22, 1.56, -1.9), (0.22, 1.42, -3.05), 0.28, 0.33, caps=True, color=(196, 146, 24), mat=PAINT)
    b.beam((0.22, 1.52, -2.98), (0.22, 0.42, -3.34), 0.24, 0.24, caps=True, color=grey, mat=PAINT)
    ram(b, (0.22, 1.05, -0.2), (0.22, 1.42, -1.75))
    b.box((0.22, 0.55, -3.45), (1.25, 0.78, 0.08), color=grey, mat=PAINT)
    for x in (-0.18, 0.62):
        b.box((x, 0.21, -4.05), (0.14, 0.06, 1.25), color=(40, 42, 44), mat=PAINT)
    for s in (-1, 1):
        for z in (-1.6, 1.8):
            b.box((s * 1.0, 1.34, z), (0.44, 0.04, 1.05), color=(30, 32, 34), mat=PAINT)
        b.beam((s * 1.14, 1.55, -0.6), (s * 1.42, 1.72, -0.72), 0.03, 0.03, color=(30, 32, 34), mat=PAINT)
        b.box((s * 1.42, 1.8, -0.72), (0.18, 0.28, 0.04), color=(30, 32, 34), mat=PAINT)
    wheels(b, (-1.6, 1.8), 1.2, r=0.62, w=0.4, sides=16)


def body_at(b, x, side, w, **kw):
    """`body` moved sideways."""
    k = len(b.p)
    body(b, side, w, **kw)
    for p in b.p[k:]:
        p[:, 0] += x


def excavator(b, fine):
    """Crawler excavator of twenty tonnes, its bucket resting on the ground."""
    if not fine:
        b.box((0, 1.5, 0.5), (2.6, 2.0, 3.6), color=YELLOW, mat=PAINT, skip=("-y",))
        b.beam((0.2, 2.2, -1.0), (0.2, 4.4, -3.8), 0.5, 0.5, color=YELLOW, mat=PAINT)
        return
    dark = (44, 45, 47)
    for s in (-1.1, 1.1):
        body_at(b, s, [(-1.75, 0.04), (1.75, 0.04), (2.14, 0.24), (2.24, 0.50), (2.10, 0.78), (1.80, 0.90), (-1.80, 0.90), (-2.10, 0.78), (-2.24, 0.50), (-2.14, 0.24)], 0.6, color=dark, mat=RUBBER)
        out = np.sign(s)
        for z, r in ((-1.8, 0.33), (1.8, 0.33), (-1.05, 0.15), (-0.5, 0.15), (0.05, 0.15), (0.6, 0.15), (1.15, 0.15)):
            y = 0.48 if r > 0.2 else 0.24
            b.tube([(s + out * 0.28, y, z), (s + out * 0.325, y, z)], r, sides=10 if r > 0.2 else 6, color=(84, 82, 76), mat=PAINT)
        b.box((s + out * 0.30, 0.52, 0), (0.05, 0.22, 2.7), color=YELLOW, mat=PAINT)
    b.box((0, 0.55, 0), (1.7, 0.4, 1.9), color=dark, mat=PAINT)
    b.lathe([(0.72, 0.75), (0.72, 1.06)], sides=14, color=dark, mat=PAINT)
    # House: deck, engine hood, counterweight, cab on the left
    b.box((0, 1.14, 0.45), (2.6, 0.18, 3.9), color=YELLOW, mat=PAINT)
    body(b, [(0.35, 1.2), (2.05, 1.2), (2.05, 2.12), (1.85, 2.26), (0.62, 2.26), (0.35, 2.10)], 2.5, color=YELLOW, mat=PAINT)
    body(b, [(1.98, 1.02), (2.52, 1.06), (2.74, 1.34), (2.74, 1.86), (2.58, 2.12), (1.98, 2.18)], 2.56, color=(58, 58, 58), mat=PAINT)
    for s in (-1, 1):
        for z in (0.75, 1.30):
            b.box((s * 1.255, 1.70, z), (0.02, 0.56, 0.44), color=(36, 38, 40), mat=PAINT)
    b.box((0.86, 1.56, -0.45), (0.84, 0.72, 1.5), color=YELLOW, mat=PAINT, skip=("-y",))
    cab(b, (-1.30, -0.32), (1.23, 2.92), (-1.52, 0.22), YELLOW)
    b.tube([(0.7, 2.2, 1.35), (0.7, 2.62, 1.35), (0.7, 2.68, 1.45)], 0.055, sides=6, color=(96, 84, 74), mat=PAINT)
    for z in (0.55, 1.8):
        b.beam((1.18, 2.2, z), (1.18, 2.62, z), 0.035, 0.035, up=(1, 0, 0.01), color=(200, 150, 30), mat=PAINT)
    b.beam((1.18, 2.62, 0.55), (1.18, 2.62, 1.8), 0.035, 0.035, color=(200, 150, 30), mat=PAINT)
    # Boom with its bend, arm, bucket and their rams
    for side, w in (([(-0.42, 1.58), (-1.00, 1.42), (-2.58, 3.86), (-2.02, 4.42)], 0.52), ([(-2.02, 4.42), (-2.58, 3.86), (-3.12, 4.10), (-2.88, 4.72)], 0.52), ([(-2.88, 4.72), (-3.12, 4.10), (-4.86, 4.02), (-4.84, 4.38)], 0.46)):
        body_at(b, 0.1, side, w, color=YELLOW, mat=PAINT)
    body_at(b, 0.1, [(-4.34, 4.78), (-4.98, 4.52), (-5.84, 1.46), (-5.48, 1.40)], 0.36, color=YELLOW, mat=PAINT)
    body_at(b, 0.1, [(-5.92, 1.42), (-5.36, 1.50), (-4.86, 0.92), (-4.92, 0.34), (-5.42, 0.10), (-5.98, 0.34)], 1.08, color=(66, 64, 60), mat=PAINT)
    for x in np.linspace(-0.36, 0.56, 5):
        b.beam((x, 0.36, -5.95), (x, 0.14, -6.18), 0.09, 0.06, color=(120, 116, 108), mat=METAL)
    for x in (-0.26, 0.46):
        ram(b, (x, 1.32, -1.22), (x, 3.30, -2.20))
    ram(b, (0.1, 4.62, -2.55), (0.1, 4.92, -4.36), reach=0.6)
    ram(b, (0.1, 4.10, -5.10), (0.1, 1.86, -5.92), r=0.06)


def boom_lift(b, fine):
    """Orange work platform on a folded boom."""
    if not fine:
        b.box((0, 0.9, 0), (2.2, 1.2, 4.2), color=ORANGE, mat=PAINT, skip=("-y",))
        return
    grey, rail = (70, 72, 72), (222, 222, 220)
    body(b, [(-1.45, 0.55), (1.45, 0.55), (1.62, 0.78), (1.45, 1.02), (-1.45, 1.02), (-1.62, 0.78)], 1.7, color=grey, mat=PAINT)
    b.lathe([(0.55, 1.0), (0.55, 1.14)], sides=12, color=(40, 42, 44), mat=PAINT)
    # Turntable: covers left and right of the boom, the heavy tail behind
    for s in (-1, 1):
        body_at(b, s * 0.66, [(-0.62, 1.14), (1.75, 1.14), (1.75, 1.72), (1.5, 1.90), (-0.30, 1.90), (-0.62, 1.60)], 0.52, color=ORANGE, mat=PAINT)
        b.box((s * 0.925, 1.48, 0.55), (0.02, 0.36, 0.9), color=(48, 50, 52), mat=PAINT)
    body(b, [(1.5, 1.12), (1.95, 1.16), (2.12, 1.40), (2.05, 1.82), (1.5, 1.92)], 1.8, color=(60, 62, 62), mat=PAINT)
    # Boom in three lengths, jib, ram and the platform with its rails
    for p, q, w, h, color in (((0, 2.12, 1.70), (0, 2.38, -2.2), 0.32, 0.38, ORANGE), ((0, 2.36, -2.0), (0, 2.46, -3.5), 0.25, 0.30, (232, 226, 214)), ((0, 2.45, -3.4), (0, 2.50, -4.3), 0.19, 0.23, ORANGE), ((0, 2.50, -4.2), (0, 1.42, -4.92), 0.16, 0.18, ORANGE)):
        b.beam(p, q, w, h, caps=True, color=color, mat=PAINT)
    ram(b, (0, 1.40, 0.2), (0, 2.18, -1.5))
    b.box((0, 1.0, -5.45), (1.84, 0.07, 0.94), color=(110, 112, 112), mat=PAINT)
    b.box((0, 1.98, -5.02), (0.42, 0.24, 0.16), color=(44, 46, 48), mat=PAINT)
    for h, w in ((0.10, 0.10), (0.55, 0.045), (1.08, 0.055)):
        for a, c in (((-0.9, -5.0), (0.9, -5.0)), ((-0.9, -5.9), (0.9, -5.9)), ((-0.9, -5.0), (-0.9, -5.9)), ((0.9, -5.0), (0.9, -5.9))):
            b.beam((a[0], 1.03 + h, a[1]), (c[0], 1.03 + h, c[1]), 0.045, w, color=rail, mat=PAINT)
    for x in (-0.9, -0.3, 0.3, 0.9):
        for z in (-5.0, -5.9):
            b.beam((x, 1.03, z), (x, 2.12, z), 0.05, 0.05, up=(1, 0, 0.01), color=rail, mat=PAINT)
    wheels(b, (-1.1, 1.1), 1.12, r=0.46, w=0.34)


MODELS = {
    "crossover": (parked("crossover"), 130), "suv": (parked("suv"), 130), "sedan": (parked("sedan"), 130), "pickup": (parked("pickup"), 140),
    "worktruck": (parked("worktruck"), 140), "van": (parked("van"), 150), "angular": (angular, 220),
     "telehandler": (telehandler, 260), "excavator": (excavator, 280), "boom_lift": (boom_lift, 260),
}

# Paint, linear light, with the share of cars that wear it (white and black lead in the United States)
PAINTS = [((0.74, 0.75, 0.74), 0.30), ((0.012, 0.012, 0.014), 0.20), ((0.13, 0.135, 0.14), 0.18), ((0.38, 0.39, 0.40), 0.11), ((0.05, 0.085, 0.16), 0.08), ((0.24, 0.022, 0.018), 0.07), ((0.30, 0.27, 0.22), 0.04), ((0.05, 0.06, 0.045), 0.02)]
