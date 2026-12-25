"""Light of lamps that belong to a model, worked out for every corner of it. The street lamps of the city do not reach a roof
or a ball field, and it is the light on a coat, a chair or the grass round a fire that makes them real at night."""
from kit import *
from mesh_format import glow

LUMA = np.array([0.2126, 0.7152, 0.0722])
DIM = 0.25  # lux that are lost in the glow of the town: left out, so that a pool of light ends without an edge


def linear(color):
    c = np.asarray(color, float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def coded(light):
    c = np.clip(light, 0, 1)
    return 255 * np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def reflectance(color):
    """Share of white light that a colour given in sRGB numbers throws back."""
    return linear(color) @ LUMA


def overhead(lux, side=0.45, below=0.2):
    """Many lamps high above an open floor. side, below: the share that walls and undersides get, most of it from the floor."""
    return lambda p, n: (lux * np.where(n[:, 1] > 0, side + (1 - side) * n[:, 1], side + (side - below) * n[:, 1]), None)


class Lamps:
    """Lamps at points: (right, up, back) in metres, candela, colour, and how large they are, which keeps the light near them soft."""

    def __init__(self):
        self.at, self.power, self.tint, self.size = [], [], [], []

    def add(self, at, candela, color=(255, 206, 140), size=0.5):
        c = linear(color)
        self.at.append(at), self.power.append(candela), self.size.append(size)
        self.tint.append(0.45 * np.array([1.0, 1.03, 0.8]) + 0.55 * c / (c @ LUMA))

    def __call__(self, p, n):
        """Lux on faces at p that look along n, and the tint of that light."""
        way = np.array(self.at, float)[None] - np.asarray(p, float)[:, None]
        far = (way ** 2).sum(2)
        slant = (way * np.asarray(n, float)[:, None]).sum(2) / np.sqrt(far + 1e-6)
        lux = np.array(self.power) * np.clip(0.12 + 0.88 * slant, 0, 1) / (far + np.array(self.size) ** 2)
        total = lux.sum(1)
        return np.maximum(0, total - DIM), (lux @ np.array(self.tint) + DIM) / (total + DIM)[:, None]  # where they hardly reach, things keep their colour


def shine(b, light, prog=WITH_LAMPS):
    """Lets light(points, normals) fall on every part of b that does not glow itself."""
    cuts = np.cumsum([len(p) for p in b.p])[:-1]
    p, n, c, g = (np.concatenate(q) for q in (b.p, b.n, b.c, b.g))
    dark = np.flatnonzero(g[:, 0] == 0)
    for i in np.array_split(dark, len(dark) // 800 + 1):
        lux, tint = light(p[i, :3], n[i])
        own = linear(c[i, :3])
        if tint is not None:
            c[i, :3] = coded(own * tint)
        g[i, 0] = [glow(v) if v > 7e-6 else 0 for v in lux * (own @ LUMA) / np.pi / 1000]
    g[dark, 1] = prog
    b.c, b.g = np.split(c, cuts), np.split(g, cuts)
    return b
