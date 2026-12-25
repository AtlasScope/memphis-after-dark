"""Lorries and loaders of the building sites, and the people who work there. General knowledge of such machines, no make."""
import numpy as np

from .kit import BLACK, TINTED
from .vehicles import YELLOW, body, wheels
from mesh_format import GLASS, MATTE, METAL, PAINT

# Programs of the parts that swing when somebody walks: src/render/chunks/plant_place.glsl
LEG_LEFT, LEG_RIGHT, ARM_LEFT, ARM_RIGHT = 101, 102, 103, 104


def cab(b, z, w, color, h=2.9):
    """Lorry cab with its nose at z, short bonnet, dark windows."""
    body(b, [(z, 0.75), (z + 2.5, 0.75), (z + 2.5, 1.85), (z + 0.95, 1.85), (z + 0.08, 1.62)], w * 0.92, color=color, mat=PAINT)
    body(b, [(z + 0.95, 1.83), (z + 2.5, 1.83), (z + 2.5, h), (z + 1.35, h)], w * 0.9, tuck=0.16, color=color, mat=PAINT)
    body(b, [(z + 0.98, 1.95), (z + 1.05, 1.92), (z + 1.4, h - 0.14), (z + 1.3, h - 0.12)], w * 0.78, tuck=0.1, color=(24, 27, 30), mat=GLASS)
    for s in (-1, 1):
        b.box((s * w * 0.435, 2.3, z + 1.95), (0.05, 0.62, 0.8), color=(24, 27, 30), mat=GLASS)
        b.box((s * (w * 0.5 + 0.12), 2.2, z + 1.25), (0.1, 0.5, 0.2), color=BLACK, mat=PAINT)
        b.tube([(s * w * 0.42, 1.9, z + 2.62), (s * w * 0.42, h + 0.35, z + 2.62)], 0.08, sides=6, color=(170, 172, 174), mat=METAL)
        b.box((s * w * 0.36, 1.12, z - 0.01), (0.26, 0.2, 0.04), color=(216, 220, 224), mat=GLASS)
    b.box((0, 0.85, z - 0.08), (w * 0.94, 0.34, 0.2), color=(160, 162, 164), mat=METAL)
    b.box((0, 1.3, z + 0.0), (w * 0.5, 0.5, 0.05), color=(40, 42, 44), mat=PAINT)


def chassis(b, z0, z1, axles, w=2.45):
    b.box((0, 0.86, (z0 + z1) / 2), (0.95, 0.28, z1 - z0), color=(36, 38, 40), mat=PAINT)
    wheels(b, axles, w / 2, r=0.52, w=0.46)
    b.box((-0.85, 0.75, z0 + 3.4), (0.5, 0.5, 1.0), color=(150, 152, 154), mat=METAL)


def mixer(b, paint=(196, 42, 34), stripe=(226, 176, 30)):
    """Concrete mixer: the drum lies on its chassis, its mouth over the tail."""
    chassis(b, -4.4, 4.2, (-3.2, 1.7, 3.1))
    cab(b, -4.6, 2.45, paint)
    a, c = np.array([0, 2.05, -1.75]), np.array([0, 3.25, 3.55])
    at = lambda t: a + (c - a) * t
    ts, rs = [0.0, 0.06, 0.3, 0.55, 0.8, 1.0], [0.42, 0.86, 1.16, 1.2, 0.86, 0.5]
    for k in range(5):
        for h in (0, 1):
            t0, t1 = ts[k] + (ts[k + 1] - ts[k]) * h / 2, ts[k] + (ts[k + 1] - ts[k]) * (h + 1) / 2
            r0, r1 = rs[k] + (rs[k + 1] - rs[k]) * h / 2, rs[k] + (rs[k + 1] - rs[k]) * (h + 1) / 2
            b.tube([at(t0), at(t1)], [r0, r1], sides=14, caps=False, color=(232, 232, 228) if (k * 2 + h) % 3 else stripe, mat=PAINT)
    b.tube([at(0.995), at(1.0)], [0.5, 0.46], sides=14, color=(40, 42, 44), mat=PAINT)
    b.box((0, 1.5, -1.6), (1.5, 1.1, 0.3), color=paint, mat=PAINT)
    for s in (-1, 1):
        b.beam((s * 0.75, 1.0, 3.3), (s * 0.55, 3.0, 3.45), 0.14, 0.14, color=paint, mat=PAINT)
    b.beam((0, 2.75, 3.75), (0.1, 1.5, 4.75), 0.5, 0.12, caps=True, color=(150, 152, 152), mat=METAL)


def dump(b, paint=(178, 38, 32), load=(150, 104, 66)):
    """Dump truck with a load of red-brown earth."""
    chassis(b, -4.2, 4.0, (-3.1, 1.9, 3.3))
    cab(b, -4.5, 2.45, paint)
    grey = (120, 122, 122)
    body(b, [(-1.75, 1.15), (3.9, 1.15), (4.25, 2.55), (-1.75, 2.55)], 2.5, color=grey, mat=PAINT)
    b.box((0, 2.75, -2.1), (2.4, 0.1, 1.0), color=grey, mat=PAINT)
    x, z = np.meshgrid(np.linspace(-1.12, 1.12, 5), np.linspace(-1.6, 4.05, 9))
    y = 2.56 + 0.55 * np.cos(x * 1.35) * np.sin((z + 1.6) / 5.65 * np.pi) ** 0.6 - 0.1
    v = np.stack([x, y, z], -1).reshape(-1, 3)
    b.flat(v, [(i * 5 + j, (i + 1) * 5 + j, (i + 1) * 5 + j + 1, i * 5 + j + 1) for i in range(8) for j in range(4)], color=load, mat=MATTE)


def scoop(b, front, back, high, w, color):
    """Bucket on the ground, open to the front: made of plates, since a hollow body would show only its outside."""
    body(b, [(front, 0.05), (back, 0.05), (back, 0.19), (front + 0.05, 0.09)], w, color=color, mat=PAINT)
    body(b, [(back - 0.08, 0.06), (back + 0.06, 0.06), (back + 0.16, high), (back + 0.02, high)], w, color=color, mat=PAINT)
    for x in (0.03 - w / 2, w / 2 - 0.03):
        b.flat([(x, 0.06, front + 0.12), (x, 0.06, back), (x, high, back + 0.08), (x, high * 0.8, back - 0.2)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=color, mat=PAINT)


def loader(b, paint=YELLOW):
    """Wheel loader with its bucket on the ground."""
    wheels(b, (-1.55, 1.55), 1.35, r=0.78, w=0.56)
    b.box((0, 1.15, -1.0), (1.2, 0.7, 2.0), color=paint, mat=PAINT)
    body(b, [(0.4, 0.9), (3.1, 0.9), (3.1, 1.95), (0.4, 2.2)], 1.9, color=paint, mat=PAINT)
    b.box((0, 2.35, 0.35), (1.5, 1.5, 1.35), color=(30, 34, 38), mat=GLASS)
    b.box((0, 3.14, 0.35), (1.62, 0.1, 1.5), color=paint, mat=PAINT)
    for s in (-1, 1):
        b.beam((s * 0.5, 1.8, -0.7), (s * 0.5, 0.75, -3.2), 0.22, 0.34, caps=True, color=paint, mat=PAINT)
    scoop(b, -4.35, -3.3, 1.15, 2.7, (112, 110, 104))


def skid(b, paint=(232, 232, 228)):
    """Skid-steer loader, no bigger than a car."""
    wheels(b, (-0.55, 0.6), 0.86, r=0.4, w=0.3)
    b.box((0, 0.85, 0.35), (1.05, 0.9, 2.1), color=paint, mat=PAINT)
    b.box((0, 1.55, -0.2), (0.98, 1.0, 1.2), color=(28, 30, 32), mat=GLASS)
    b.box((0, 2.08, -0.15), (1.08, 0.08, 1.4), color=paint, mat=PAINT)
    for s in (-1, 1):
        b.beam((s * 0.7, 1.45, 1.3), (s * 0.7, 0.5, -1.35), 0.16, 0.2, caps=True, color=paint, mat=PAINT)
    scoop(b, -2.15, -1.45, 0.65, 1.75, (96, 95, 92))


def worker(b, fine):
    """Somebody in a high-visibility vest and a helmet; the vest takes the paint of the instance."""
    if not fine:
        b.box((0, 0.46, 0), (0.3, 0.92, 0.2), color=(50, 54, 66), mat=MATTE, skip=("-y", "+y"))
        b.box((0, 1.33, 0), (0.42, 0.82, 0.26), color=(228, 228, 228), mat=TINTED, skip=("-y",))
        return
    jeans, boot, sleeve, skin = (48, 56, 78), (54, 42, 34), (92, 96, 100), (148, 104, 80)
    for s, leg, arm in ((-1, LEG_LEFT, ARM_LEFT), (1, LEG_RIGHT, ARM_RIGHT)):
        b.tube([(s * 0.095, 0.93, 0), (s * 0.105, 0.5, 0.01), (s * 0.11, 0.09, 0.03)], [0.095, 0.072, 0.056], sides=5, caps=False, color=jeans, mat=MATTE, prog=leg)
        b.box((s * 0.11, 0.055, -0.03), (0.1, 0.11, 0.28), color=boot, mat=MATTE, prog=leg, skip=("-y",))
        b.tube([(s * 0.205, 1.43, 0), (s * 0.255, 1.15, 0.03), (s * 0.24, 0.88, -0.05)], [0.062, 0.05, 0.036], sides=5, caps=False, color=sleeve, mat=MATTE, prog=arm)
        b.box((s * 0.24, 0.84, -0.06), (0.06, 0.1, 0.08), color=skin, mat=MATTE, prog=arm)
    first = len(b.p)
    b.tube([(0, 0.86, 0), (0, 1.06, 0), (0, 1.32, 0), (0, 1.47, 0), (0, 1.53, 0)], [0.165, 0.17, 0.2, 0.185, 0.07], sides=8, caps=False, color=(228, 228, 228), mat=TINTED)
    for y in (1.02, 1.2):
        b.tube([(0, y - 0.025, 0), (0, y + 0.025, 0)], [0.178 + (y - 1.02) * 0.12] * 2, sides=8, caps=False, color=(214, 216, 208), mat=PAINT)
    for p in b.p[first:]:
        p[:, 2] *= 0.68
    b.lathe([(0.06, 1.5), (0.1, 1.6), (0.095, 1.7)], sides=7, color=skin, mat=MATTE)
    b.lathe([(0.15, 1.66), (0.128, 1.69), (0.11, 1.77), (0.01, 1.81)], sides=7, color=(232, 232, 226), mat=PAINT)


def dump_truck(b, fine):
    if fine:
        return dump(b)
    b.box((0, 1.5, 0.0), (2.4, 2.0, 8.4), color=(150, 90, 70), mat=PAINT, skip=("-y",))


def mixer_truck(b, fine):
    if fine:
        return mixer(b, paint=(226, 228, 226), stripe=(44, 86, 150))
    b.box((0, 1.7, 0.0), (2.4, 2.4, 9.0), color=(214, 214, 210), mat=PAINT, skip=("-y",))


MODELS = {"worker": (worker, 150), "dump_truck": (dump_truck, 300), "mixer_truck": (mixer_truck, 300)}

# Vests, linear light: yellow-green and orange
VESTS = [((0.52, 0.78, 0.05), 0.68), ((0.85, 0.20, 0.03), 0.32)]

