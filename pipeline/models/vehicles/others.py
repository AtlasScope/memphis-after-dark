"""The slow ones and the narrow ones: motorcycle with its rider, horse carriage, pedicab, bicycle-high things."""
import numpy as np

from mesh_format import BRAKE, CARPAINT, HEAD, LAMP, MATTE, METAL, PAINT, RUBBER, TAIL, TURN_LEFT, TURN_RIGHT, MeshBuilder

from .cars import FAR, MIDDLE, NEAR
from .saloon import AMBER, RED, WHITE, lamp
from .skin import Skin
from .wheels import turned

SKIN = (120, 82, 60)
STEEL = dict(color=(170, 172, 175), mat=METAL)
BLACK = dict(color=(20, 20, 21), mat=PAINT)

# Parts the shader moves: 1 to 8 are wheels (front left, front right, second axle ...), 9 to 12 the upper legs of a
# walking animal, 13 to 16 its lower legs, 17 and 18 the feet on a crank.


def limb(b, pts, rx, ry=None, n=8, lod=0, crease=70, power=2.0, **look):
    """Closed tube along points with its own width and height at every point: bodies, necks, legs, tanks, seats."""
    pts = np.asarray(pts, float)
    m = len(pts)
    rx = np.broadcast_to(np.asarray(rx, float), m)
    ry = rx if ry is None else np.broadcast_to(np.asarray(ry, float), m)
    n = {NEAR: n, MIDDLE: max(n // 2, 4), FAR: 3}[lod]
    d = np.gradient(pts, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    side = np.cross(d, [0, 1.0, 0])
    k = np.linalg.norm(side, axis=1, keepdims=True)
    side = np.where(k > 0.15, side / np.maximum(k, 1e-9), np.array([1.0, 0, 0]))
    side *= np.where(side[:, :1] < 0, -1, 1)
    up = np.cross(side, d)
    a = np.linspace(0, 2 * np.pi, n + 1)
    q = lambda v: np.sign(v) * np.abs(v) ** (2 / power)
    rings = [pts[i] + side[i] * rx[i] * q(np.cos(a))[:, None] + up[i] * ry[i] * q(np.sin(a))[:, None] for i in range(m)]
    P = np.stack([np.broadcast_to(pts[0], rings[0].shape)] + rings + [np.broadcast_to(pts[-1], rings[0].shape)])

    def middle(c):
        s = c.reshape(-1, 3)
        j = np.argmin(((s[:, None] - pts[None]) ** 2).sum(2), 1)
        return pts[j].reshape(c.shape)

    Skin(middle=middle, crease=crease).grid(P, **look).write(b)


def ball(b, c, r, lod=0, n=8, **look):
    t = np.linspace(-1, 1, 5)
    c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), 3)
    pts = c + np.stack([np.zeros(5), t * r[1] * 0.999, np.zeros(5)], 1)
    w = np.sqrt(np.maximum(1 - t**2, 0)) + 0.02
    n = {NEAR: n, MIDDLE: 5, FAR: 4}[lod]
    a = np.linspace(0, 2 * np.pi, n + 1)
    P = np.stack([p + np.stack([r[0] * k * np.cos(a), np.zeros(n + 1), r[2] * k * np.sin(a)], 1) for p, k in zip(pts, w)])
    Skin(middle=lambda m: np.broadcast_to(c, m.shape), crease=80).grid(P, **look).write(b)


def spoked(b, x, z, r, part, lod, tyre=0.022, spokes=14, color=(60, 60, 62), mat=METAL, wide=0.05):
    """Wheel with thin spokes. Far away only the disc of its tyre is left."""
    c = (x, r, z)
    n = {NEAR: 22, MIDDLE: 10, FAR: 6}[lod]
    for s in (1, -1):
        turned(b, [(r - 2 * tyre, wide / 2), (r, wide * 0.4), (r, 0.0)], c, n, s, color=(26, 26, 27), mat=RUBBER, part=part)
    if lod == NEAR:
        for k in range(spokes):
            a = 2 * np.pi * k / spokes
            b.beam((x, r + 0.05 * np.cos(a), z + 0.05 * np.sin(a)), (x, r + (r - tyre) * np.cos(a), z + (r - tyre) * np.sin(a)), 0.016 if wide > 0.055 else 0.006, 0.016 if wide > 0.055 else 0.006, color=color, mat=mat, part=part)
        for s in (1, -1):
            turned(b, [(0.0, wide * 0.8), (0.055, wide * 0.7), (0.055, 0.0)], c, 8, s, color=color, mat=mat, part=part)


def person(b, seat, lod, look, shirt=(60, 72, 96), trousers=(38, 42, 54), hands=None, feet=None, lean=0.06, head=True, hat=None, crank=None):
    """Seated figure. seat: where the hips are, facing -z."""
    x, y, z = seat
    sh = np.array([x, y + 0.50, z - 0.50 * lean * 2])
    limb(b, [(x, y - 0.06, z), (x, y + 0.14, z - 0.10 * lean), (x, y + 0.34, z - 0.62 * lean), sh], (0.155, 0.16, 0.19, 0.15), (0.12, 0.125, 0.13, 0.09), 8, lod, color=shirt, mat=MATTE)
    if lod == FAR:
        ball(b, sh + (0, 0.22, -0.03), (0.09, 0.12, 0.10), lod, **(hat or dict(color=SKIN, mat=MATTE)))
        return
    limb(b, [sh, sh + (0, 0.10, -0.02)], 0.055, None, 6, lod, color=SKIN, mat=MATTE)
    if head:
        ball(b, sh + (0, 0.205, -0.035), (0.078, 0.115, 0.095), lod, color=SKIN, mat=MATTE)
        if hat:
            ball(b, sh + (0, 0.225, -0.025), (0.105, 0.125, 0.125), lod, **hat)
        else:
            ball(b, sh + (0, 0.235, -0.012), (0.085, 0.095, 0.098), lod, color=(24, 18, 14), mat=MATTE)
    for m in (1, -1):
        a = sh + np.array([m * 0.185, -0.03, 0])
        h = np.array(hands or (0.16, y + 0.12, z - 0.34)) * np.array([m, 1, 1]) + np.array([x, 0, 0])
        e = (a + h) / 2 + np.array([m * 0.06, -0.09, 0.05])
        limb(b, [a, e, h], (0.05, 0.042, 0.034), None, 6, lod, color=shirt, mat=MATTE)
        if lod == NEAR:
            ball(b, h, 0.045, lod, n=5, color=SKIN, mat=MATTE)
        f = np.array(feet or (0.13, y - 0.42, z - 0.40)) * np.array([m, 1, 1]) + np.array([x, 0, 0])
        hip = np.array([x + m * 0.10, y, z])
        k = (hip + f) / 2 + np.array([m * 0.03, 0.20, -0.17])
        limb(b, [hip, k, f], (0.085, 0.062, 0.045), None, 6, lod, color=trousers, mat=MATTE)
        if lod == NEAR:
            b.box(f + np.array([0, -0.03, -0.06]), (0.09, 0.08, 0.25), color=(22, 20, 19), mat=MATTE)


def motorcycle(lod):
    """A big cruiser as they line Beale Street on Wednesday nights, with one rider."""
    b = MeshBuilder(f"motorcycle.{lod}")
    L, r = 2.34, 0.325
    z0 = -L / 2
    f, k = z0 + r + 0.02, -z0 - r - 0.10
    paint = dict(color=(255, 255, 255), mat=CARPAINT)
    for z, w, part in ((f, 0.13, 1), (k, 0.19, 3)):
        n = {NEAR: 20, MIDDLE: 10, FAR: 6}[lod]
        for s in (1, -1):
            turned(b, [(r * 0.70, w * 0.42), (r * 0.86, w / 2), (r * 0.98, w * 0.34), (r, 0.0)], (0, r, z), n, s, color=(24, 24, 25), mat=RUBBER, part=part)
            if lod < FAR:
                turned(b, [(0.0, w * 0.30), (r * 0.16, w * 0.30), (r * 0.70, w * 0.16)], (0, r, z), n, s, color=(120, 122, 124), mat=METAL, part=part)
    if lod < FAR:
        for m in (1, -1):
            limb(b, [(m * 0.115, r, f), (m * 0.115, 0.98, f + 0.34)], 0.028, None, 6, lod, **STEEL)
        # Handlebar, lamp, tank, seat, engine, exhausts, mudguards
        limb(b, [(-0.42, 1.12, f + 0.66), (-0.20, 1.14, f + 0.44), (0.20, 1.14, f + 0.44), (0.42, 1.12, f + 0.66)], 0.016, None, 5, lod, **STEEL)
        limb(b, [(0, 0.92, f + 0.12), (0, 0.92, f + 0.17), (0, 0.92, f + 0.34)], (0.085, 0.10, 0.05), None, 10, lod, **STEEL)
        turned_front(b, (0, 0.92, f + 0.115), 0.085, 10 if lod == NEAR else 6, lamp(WHITE, 8.0, HEAD))
        limb(b, [(0, 0.60, f + 0.95), (0, 0.58, f + 0.55), (0, 0.50, f + 0.42)], (0.20, 0.22, 0.12), (0.17, 0.20, 0.14), 8, lod, color=(74, 76, 79), mat=METAL)
        for m, dy in ((1, 0), (1, 0.09)):
            limb(b, [(m * 0.19, 0.52 - dy, f + 0.70), (m * 0.24, 0.34 - dy * 0.6, f + 0.95), (m * 0.24, 0.32 - dy * 0.6, k + 0.30)], 0.042, None, 8, lod, **STEEL)
        for m in (1, -1):
            limb(b, [(m * 0.13, r + 0.30, k - 0.30), (m * 0.14, r + 0.02, k)], 0.025, None, 5, lod, **STEEL)
        for z, w, a0, a1 in ((f, 0.075, 0.25, 2.5), (k, 0.11, 0.1, 2.3)):
            a = np.linspace(a0, a1, 7 if lod == NEAR else 4)
            R = r + 0.035
            Skin(middle=lambda c, z=z: np.broadcast_to(np.array([0, r, z]), c.shape), crease=70).grid(np.stack([np.stack([np.full(len(a), x), r + (R - 0.03 * (abs(x) / w) ** 2) * np.sin(a), z + (R - 0.03 * (abs(x) / w) ** 2) * np.cos(a)], 1) for x in (-w, -w * 0.5, 0, w * 0.5, w)]), **paint).write(b)
        for m, turn in ((1, TURN_RIGHT), (-1, TURN_LEFT)):
            b.box((m * 0.20, 0.86, f + 0.22), (0.05, 0.05, 0.05), **lamp(AMBER, 2.0, turn))
            b.box((m * 0.16, 0.66, k + 0.30), (0.05, 0.05, 0.05), **lamp(AMBER, 2.0, turn))
        # Windscreen
        b.flat([(-0.22, 1.06, f + 0.26), (0.22, 1.06, f + 0.26), (0.19, 1.42, f + 0.40), (-0.19, 1.42, f + 0.40)], [(1, 0, 3, 2), (0, 1, 2, 3)], color=(150, 156, 160), mat=METAL)
        # Saddle bags
        for m in (1, -1):
            limb(b, [(m * 0.26, 0.56, k - 0.32), (m * 0.27, 0.56, k - 0.25), (m * 0.27, 0.56, k + 0.24), (m * 0.26, 0.56, k + 0.31)], (0.07, 0.10, 0.10, 0.07), (0.12, 0.16, 0.16, 0.12), 8, lod, power=3.2, **paint)
    limb(b, [(0, 0.80, f + 0.42), (0, 0.84, f + 0.58), (0, 0.80, f + 0.95)], (0.08, 0.15, 0.08), (0.08, 0.13, 0.07), 8, lod, **paint)
    limb(b, [(0, 0.70, f + 0.92), (0, 0.70, f + 1.20), (0, 0.78, f + 1.52)], (0.10, 0.17, 0.12), (0.05, 0.06, 0.05), 8, lod, color=(18, 17, 17), mat=MATTE)
    b.box((0, 0.74, k + 0.33), (0.16, 0.09, 0.05), **lamp(RED, 2.4, BRAKE))
    b.box((0, 0.76, k + 0.335), (0.17, 0.03, 0.052), **lamp(RED, 0.5, TAIL))
    person(b, (0, 0.82, f + 1.14), lod, NEAR, shirt=(22, 21, 22), trousers=(30, 34, 46), hands=(0.40, 1.13, f + 0.66), feet=(0.24, 0.34, f + 0.58), lean=0.02, hat=dict(color=(16, 16, 17), mat=PAINT))
    return b, dict(size=(L, 0.92, 1.50), axles=[f, k], r=r, track=0.0, steer=1, cabin=None, lamps=((0.0, 0.92, f + 0.1), (0.0, 0.74, k + 0.36)))


def turned_front(b, c, r, n, look, front=True):
    a = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    p = np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(n, c[2])], 1)
    t = [(0, k + 1, k) if front else (0, k, k + 1) for k in range(1, n - 1)]
    b.add(p, np.tile([0, 0, -1 if front else 1], (n, 1)), t, **look)


def horse(b, z, lod, coat=(214, 208, 198), mane=(120, 112, 104)):
    """A draught horse at a walk, nose towards -z. z: the middle of its back. Returns the hinges of the legs."""
    c = dict(color=coat, mat=MATTE)
    limb(b, [(0, 1.18, z + 0.86), (0, 1.24, z + 0.74), (0, 1.24, z + 0.42), (0, 1.17, z), (0, 1.18, z - 0.42), (0, 1.22, z - 0.70), (0, 1.16, z - 0.86)], (0.10, 0.25, 0.32, 0.31, 0.29, 0.25, 0.10), (0.12, 0.30, 0.34, 0.34, 0.34, 0.31, 0.12), 12, lod, **c)
    # Neck, head, ears, mane, tail
    limb(b, [(0, 1.24, z - 0.62), (0, 1.50, z - 0.94), (0, 1.80, z - 1.14), (0, 1.96, z - 1.22)], (0.20, 0.14, 0.10, 0.085), (0.31, 0.22, 0.15, 0.12), 10, lod, **c)
    limb(b, [(0, 2.02, z - 1.16), (0, 1.96, z - 1.28), (0, 1.80, z - 1.46), (0, 1.62, z - 1.64), (0, 1.56, z - 1.70)], (0.06, 0.105, 0.085, 0.065, 0.045), (0.08, 0.135, 0.105, 0.075, 0.05), 8, lod, **c)
    if lod == NEAR:
        for m in (1, -1):
            limb(b, [(m * 0.055, 2.04, z - 1.20), (m * 0.065, 2.12, z - 1.21), (m * 0.065, 2.18, z - 1.22)], (0.028, 0.03, 0.006), None, 5, lod, **c)
            ball(b, (m * 0.082, 1.90, z - 1.37), 0.018, 0, n=5, color=(14, 12, 11), mat=PAINT)
        limb(b, [(0, 2.06, z - 1.16), (0, 1.84, z - 0.98), (0, 1.60, z - 0.76), (0, 1.48, z - 0.58)], (0.03, 0.035, 0.035, 0.02), (0.06, 0.10, 0.10, 0.05), 6, lod, color=mane, mat=MATTE)
        # Harness: collar, belly bands, traces, reins, blinkers
        for zz, rx, ry in ((z - 0.52, 0.335, 0.395), (z - 0.12, 0.335, 0.375)):
            b.tube([(rx * np.cos(t), 1.19 + ry * np.sin(t), zz + 0.10 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 17)], 0.028, sides=5, caps=False, color=(24, 17, 13), mat=MATTE)
        for m in (1, -1):
            b.beam((m * 0.34, 1.10, z - 0.52), (m * 0.40, 0.92, z + 1.7), 0.03, 0.05, color=(24, 17, 13), mat=MATTE)
            b.beam((m * 0.11, 1.86, z - 1.42), (m * 0.16, 1.66, z + 2.1), 0.012, 0.02, color=(24, 17, 13), mat=MATTE)
            b.box((m * 0.115, 1.90, z - 1.36), (0.012, 0.09, 0.09), color=(24, 17, 13), mat=MATTE)
    limb(b, [(0, 1.34, z + 0.86), (0, 1.22, z + 1.00), (0, 0.80, z + 1.04), (0, 0.62, z + 1.02)], (0.04, 0.06, 0.055, 0.01), None, 6, lod, color=mane, mat=MATTE)
    hips = []
    for i, (m, zz, front) in enumerate(((-1, z - 0.56, 1), (1, z - 0.56, 1), (-1, z + 0.58, 0), (1, z + 0.58, 0))):
        x, y1 = m * 0.17, 1.02 if front else 1.06
        knee = (x, 0.52, zz - 0.02) if front else (x, 0.56, zz + 0.13)
        limb(b, [(x, y1 + 0.14, zz - (0 if front else 0.08)), (x, y1 - 0.10, zz - (0 if front else 0.03)), knee], (0.13, 0.10, 0.058), (0.15, 0.12, 0.062), 7, lod, part=9 + i, **c)
        limb(b, [knee, (x, 0.30, zz + (0 if front else 0.09)), (x, 0.12, zz + (0 if front else 0.07)), (x, 0.09, zz - 0.02)], (0.055, 0.045, 0.062, 0.06), None, 7, lod, part=13 + i, **c)
        b.lathe([(0.055, 0.10), (0.078, 0.0)], center=(x, 0, zz + (-0.01 if front else 0.05)), sides=7 if lod == NEAR else 4, color=(40, 34, 28), mat=MATTE, part=13 + i)
        hips.append((y1, zz, knee[1], knee[2]))
    return hips


def carriage(lod):
    """White open carriage with red seats, two passengers and a driver, one horse. The small lamps along it are warm white."""
    b = MeshBuilder(f"carriage.{lod}")
    L = 6.35
    z0 = -L / 2
    hips = horse(b, z0 + 1.76, lod)
    white, seat = dict(color=(236, 234, 228), mat=PAINT), dict(color=(116, 16, 22), mat=MATTE)
    f, k, rf, rk = z0 + 3.55, -z0 - 0.75, 0.46, 0.60
    # Tub: low doors in the middle, high rounded ends
    zz = np.linspace(f + 0.02, k + 0.62, 13 if lod == NEAR else 7)
    u = (zz - zz[0]) / (zz[-1] - zz[0])
    rim = 1.12 + 0.42 * np.abs(2 * u - 1) ** 2.2
    floor = 0.62 + 0.38 * np.abs(2 * u - 1) ** 3
    w = 0.66 - 0.05 * np.abs(2 * u - 1) ** 2
    P = np.stack([np.stack([w * s, floor + (rim - floor) * v, zz], 1) for s, v in ((0.0, 0.0), (0.78, 0.0), (0.96, 0.25), (1.0, 0.62), (0.97, 1.0))])
    s = Skin(middle=lambda c: np.stack([np.zeros(c.shape[:-1]), np.full(c.shape[:-1], 1.1), c[..., 2] * 0.8], -1), crease=60)
    s.grid(P, mirror=True, **white)
    s.write(b)
    s = Skin(middle=lambda c: np.stack([c[..., 0] * 4, np.full(c.shape[:-1], 3.0), c[..., 2]], -1), crease=60)
    s.grid(P * np.array([0.97, 1, 1]) + np.array([0, 0.012, 0]), mirror=True, flip=None, color=(120, 20, 26), mat=MATTE)
    s.write(b)
    for zc, m in ((f + 0.42, 1), (k + 0.16, -1)):  # two benches face to face
        b.box((0, 0.94, zc), (1.10, 0.16, 0.46), **seat)
        if lod < FAR:
            b.box((0, 1.28, zc - m * 0.30), (1.12, 0.56, 0.12), **seat)
    # Driver's box
    b.box((0, 1.42, f - 0.22), (0.95, 0.12, 0.42), **seat)
    if lod < FAR:
        b.box((0, 1.02, f - 0.20), (0.80, 0.66, 0.36), **white)
        b.box((0, 0.86, f - 0.56), (0.80, 0.04, 0.42), **white)
        for m in (1, -1):
            b.tube([(m * 0.40, 0.72, f + 0.1), (m * 0.44, 0.90, f - 0.6), (m * 0.42, 0.96, z0 + 1.6)], 0.028, sides=5, color=(200, 198, 190), mat=PAINT)  # shafts
            for z, rr in ((f, rf), (k, rk)):
                b.beam((m * 0.60, rr, z), (m * 0.40, 0.66, z), 0.05, 0.05, **BLACK)
            # Lanterns
            b.box((m * 0.56, 1.52, f - 0.02), (0.13, 0.22, 0.13), **BLACK)
            b.box((m * 0.56, 1.52, f - 0.02), (0.135, 0.13, 0.135), color=(255, 196, 120), mat=LAMP, light=1.2, prog=TAIL)
        for z, rr in ((f, rf), (k, rk)):
            b.beam((-0.62, rr, z), (0.62, rr, z), 0.05, 0.05, **BLACK)
    if lod == NEAR:  # a string of small lamps along the rim
        for i in range(len(zz) - 1):
            for t in (0.25, 0.75):
                for m in (1, -1):
                    q = (m * ((w[i] * (1 - t) + w[i + 1] * t) * 0.985), rim[i] * (1 - t) + rim[i + 1] * t + 0.012, zz[i] * (1 - t) + zz[i + 1] * t)
                    b.box(q, (0.022, 0.022, 0.022), color=(255, 214, 150), mat=LAMP, light=6.0, prog=TAIL)
    for i, (x, z, rr) in enumerate(((-0.68, f, rf), (0.68, f, rf), (-0.70, k, rk), (0.70, k, rk))):
        spoked(b, x, z, rr, 1 + i, lod, tyre=0.03, spokes=12, color=(236, 234, 228), mat=PAINT, wide=0.06)
    b.box((0, 0.80, -z0 - 0.10), (0.30, 0.08, 0.02), **lamp(RED, 0.4, TAIL))
    person(b, (0, 1.50, f - 0.18), lod, NEAR, shirt=(24, 24, 28), trousers=(26, 26, 30), hands=(0.16, 1.68, f - 0.55), feet=(0.14, 0.92, f - 0.56), hat=dict(color=(26, 22, 20), mat=MATTE))
    if lod < FAR:
        for x, c in ((-0.26, (150, 60, 60)), (0.26, (70, 90, 130))):
            person(b, (x, 1.04, k + 0.10), lod, NEAR, shirt=c, hands=(0.10, 1.22, k - 0.24), feet=(0.10, 0.68, k - 0.36), lean=-0.05)
    return b, dict(size=(L, 1.52, 2.2), axles=[f, k], r=rf, r2=rk, track=1.36, steer=0, cabin=None, legs=hips, lamps=((0.56, 1.52, f - 0.1), (0.0, 0.8, -z0 - 0.08)))


def pedicab(lod):
    """Three-wheeled bicycle taxi: rider in front, a bench for two under a small roof."""
    b = MeshBuilder(f"pedicab.{lod}")
    L = 2.75
    z0 = -L / 2
    r = 0.33
    f, k = z0 + r + 0.03, -z0 - 0.52
    paint = dict(color=(255, 255, 255), mat=CARPAINT)
    spoked(b, 0, f, r, 1, lod)
    for i, x in enumerate((-0.52, 0.52)):
        spoked(b, x, k, r, 3 + i, lod)
    if lod < FAR:
        T = lambda *p, rad=0.02: b.tube(p, rad, sides=6 if lod == NEAR else 4, color=(200, 30, 28), mat=PAINT)
        T((0, r, f), (0, 0.80, f + 0.20))
        T((0, 0.72, f + 0.18), (0, 0.36, f + 0.62), (0, 0.36, k - 0.1), rad=0.025)
        T((0, 0.36, f + 0.62), (0, 0.86, f + 0.90))
        T((-0.50, 0.36, k), (0.50, 0.36, k), rad=0.025)
        T((-0.28, 1.00, f + 0.40), (-0.14, 0.98, f + 0.20), (0.14, 0.98, f + 0.20), (0.28, 1.00, f + 0.40), rad=0.014)
        for m in (1, -1):  # posts of the roof
            T((m * 0.50, 0.50, k + 0.42), (m * 0.50, 1.72, k + 0.40), rad=0.016)
            T((m * 0.50, 0.50, k - 0.32), (m * 0.50, 1.70, k - 0.30), rad=0.016)
    b.box((0, 0.90, f + 0.92), (0.16, 0.06, 0.26), color=(18, 18, 18), mat=MATTE)
    # Bench, back, roof
    b.box((0, 0.42, k - 0.30), (1.0, 0.05, 0.55), **paint)
    b.box((0, 0.62, k + 0.10), (1.0, 0.24, 0.50), **paint)
    b.box((0, 0.98, k + 0.38), (1.0, 0.62, 0.08), color=(24, 24, 26), mat=MATTE)
    a = np.linspace(-1, 1, 7 if lod == NEAR else 3)
    P = np.stack([np.stack([np.full(len(a), x), 1.72 + 0.07 * (1 - (x / 0.56) ** 2) + 0.03 * (1 - a**2), k + 0.05 + 0.52 * a], 1) for x in np.linspace(-0.56, 0.56, 5 if lod == NEAR else 2)])
    s = Skin(middle=lambda c: np.zeros_like(c), crease=60)
    s.grid(P, **paint)
    s.write(b)
    b.flat([(-0.56, 1.715, k - 0.47), (0.56, 1.715, k - 0.47), (0.56, 1.715, k + 0.57), (-0.56, 1.715, k + 0.57)], [(0, 1, 2, 3)], color=(30, 30, 32), mat=MATTE)
    if lod == NEAR:  # string of coloured lamps around the roof
        for x in np.linspace(-0.55, 0.55, 9):
            for z in (k - 0.48, k + 0.58):
                b.box((x, 1.70, z), (0.025, 0.025, 0.025), color=(255, 90, 200) if int(round(x * 7)) % 2 else (90, 200, 255), mat=LAMP, light=3.0, prog=TAIL)
    b.box((0, 0.86, f + 0.12), (0.07, 0.07, 0.05), **lamp(WHITE, 2.0, HEAD))
    for m in (1, -1):
        b.box((m * 0.42, 0.52, k + 0.37), (0.07, 0.05, 0.02), **lamp(RED, 1.0, TAIL))
    person(b, (0, 0.98, f + 0.92), lod, NEAR, shirt=(214, 208, 60), trousers=(60, 62, 66), hands=(0.27, 1.01, f + 0.42), feet=(0.10, 0.30, f + 0.62), lean=0.20)
    if lod < FAR:
        for x, c in ((-0.24, (190, 190, 188)), (0.24, (40, 80, 70))):
            person(b, (x, 0.82, k + 0.12), lod, NEAR, shirt=c, hands=(0.10, 0.98, k - 0.22), feet=(0.10, 0.48, k - 0.34), lean=-0.05)
    return b, dict(size=(L, 1.16, 1.82), axles=[f, k], r=r, track=1.04, steer=1, cabin=None, lamps=((0.0, 0.86, f + 0.08), (0.42, 0.52, k + 0.38)))
