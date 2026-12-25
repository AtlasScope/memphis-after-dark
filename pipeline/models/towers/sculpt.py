"""Cast figures: rounded limbs melted into one skin, so that shoulders, necks and cloth join like metal, not like pipes."""
import itertools

import numpy as np


class Clay:
    """A distance field put together from tapering limbs; mesh() draws its skin. Axes: x to the figure's left, y up, z forward."""

    def __init__(self, soft=0.014):
        self.soft, self.limbs, self.folds = soft, [], []

    def limb(self, a, b, ra, rb=None, flat=None):
        """From a to b with the radii ra and rb. flat: a direction in which the limb is only that much of its width."""
        self.limbs.append((np.asarray(a, float), np.asarray(b, float), ra, ra if rb is None else rb, flat))
        return self

    def chain(self, pts, radii, flat=None):
        for a, b, ra, rb in zip(pts, pts[1:], radii, radii[1:]):
            self.limb(a, b, ra, rb, flat)
        return self

    def ball(self, c, r, flat=None):
        return self.limb(c, np.asarray(c, float) + [0, 1e-4, 0], r, r, flat)

    def fold(self, fn):
        """fn(p) -> metres to push the skin outwards, for cloth and hair."""
        self.folds.append(fn)
        return self

    def __call__(self, p):
        out = []
        for a, b, ra, rb, flat in self.limbs:
            d = b - a
            t = np.clip(((p - a) @ d) / max(d @ d, 1e-12), 0, 1)
            q = p - a - t[..., None] * d
            if flat is not None:
                n, k = np.asarray(flat[0], float), flat[1]
                n = n / np.linalg.norm(n)
                q = q + (q @ n)[..., None] * n * (1 / k - 1)
            out.append(np.linalg.norm(q, axis=-1) - (ra + t * (rb - ra)))
        d = np.array(out)
        low = d.min(0)
        v = low - self.soft * np.log(np.exp(-(d - low) / self.soft).sum(0))
        for f in self.folds:
            v = v - f(p)
        return v

    def mesh(self, cell):
        """Vertices, normals and triangles of the skin (surface nets, drawn onto the field)."""
        ends = np.array([[a - max(ra, rb), a + max(ra, rb), b - max(ra, rb), b + max(ra, rb)] for a, b, ra, rb, _ in self.limbs]).reshape(-1, 3)
        lo, hi = ends.min(0) - 3 * cell, ends.max(0) + 3 * cell
        n = np.ceil((hi - lo) / cell).astype(int) + 1
        axes = [lo[i] + cell * np.arange(n[i]) for i in range(3)]
        d = self(np.stack(np.meshgrid(*axes, indexing="ij"), -1))
        s = d < 0
        m = tuple(n - 1)
        total, hits = np.zeros(m + (3,)), np.zeros(m, int)
        at = lambda c: tuple(slice(o, o + k) for o, k in zip(c, m))
        for c in itertools.product((0, 1), repeat=3):
            for ax in range(3):
                if c[ax]:
                    continue
                e = list(c)
                e[ax] = 1
                da, db = d[at(c)], d[at(e)]
                cut = s[at(c)] != s[at(e)]
                t = np.where(cut, da / np.where(cut, da - db, 1), 0)
                pos = np.broadcast_to(np.array(c, float), m + (3,)).copy()
                pos[..., ax] = t
                total += pos * cut[..., None]
                hits += cut
        on = hits > 0
        index = np.full(m, -1)
        index[on] = np.arange(on.sum())
        p = lo + cell * (np.argwhere(on) + total[on] / hits[on][:, None])
        tri = []
        for ax in range(3):
            u, w = (ax + 1) % 3, (ax + 2) % 3
            a = np.moveaxis(s, (ax, u, w), (0, 1, 2))
            i = np.moveaxis(index, (ax, u, w), (0, 1, 2))
            cut = np.argwhere(a[:-1, 1:-1, 1:-1] != a[1:, 1:-1, 1:-1])
            x, y, z = cut.T
            quad = np.stack([i[x, y, z], i[x, y + 1, z], i[x, y + 1, z + 1], i[x, y, z + 1]], 1)
            out = a[x, y + 1, z + 1]
            quad[~out] = quad[~out][:, ::-1]
            tri += [quad[:, [0, 1, 2]], quad[:, [0, 2, 3]]]
        for _ in range(2):  # onto the skin
            g = self.slope(p, 0.3 * cell)
            p = p - np.clip(self(p), -cell, cell)[:, None] * g
        return p, self.slope(p, 0.35 * cell), np.concatenate(tri)

    def slope(self, p, h):
        g = np.stack([self(p + h * e) - self(p - h * e) for e in np.eye(3)], -1)
        return g / (np.linalg.norm(g, axis=-1, keepdims=True) + 1e-12)

    def cast(self, b, origin, facing, scale=1.0, cell=0.02, **kw):
        """Adds the figure to a mesh. facing: degrees from east towards north; the mesh has x east, y up, z south."""
        a = np.radians(facing)
        axes = np.array([[-np.sin(a), 0, -np.cos(a)], [0, 1, 0], [np.cos(a), 0, -np.sin(a)]])
        p, n, tri = self.mesh(cell)
        b.add(np.asarray(origin, float) + scale * p @ axes, n @ axes, tri, uv=p[:, :2] * scale, **kw)
        return self


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def hebe():
    """Hebe after Canova, 1.2 m: stepping forward, a pitcher raised in her right hand, a cup in the left, the skirt blown back."""
    c = Clay(0.016)
    c.chain([(0.055, 0.63, -0.04), (0.065, 0.34, -0.03), (0.055, 0.07, -0.13)], [0.088, 0.062, 0.04])
    c.chain([(-0.055, 0.63, -0.05), (-0.06, 0.35, -0.12), (-0.05, 0.1, -0.34)], [0.088, 0.062, 0.04])
    c.limb((0.055, 0.035, -0.13), (0.06, 0.015, -0.03), 0.032, 0.02)
    c.limb((-0.05, 0.06, -0.35), (-0.05, 0.015, -0.27), 0.03, 0.02)
    # Skirt: wide cloth round both legs that streams away behind her and curls at the feet.
    c.chain([(0, 0.72, -0.01), (0, 0.58, -0.07), (0, 0.36, -0.14), (0, 0.12, -0.27)], [0.092, 0.115, 0.115, 0.1], ((1, 0, 0), 1.15))
    c.chain([(0.02, 0.6, -0.14), (0.02, 0.4, -0.25), (0, 0.2, -0.38), (0, 0.08, -0.47)], [0.05, 0.075, 0.07, 0.03])
    c.chain([(-0.09, 0.62, -0.08), (-0.11, 0.4, -0.2), (-0.09, 0.22, -0.36), (-0.12, 0.13, -0.47)], [0.03, 0.045, 0.045, 0.012])
    c.chain([(0.1, 0.62, -0.06), (0.12, 0.42, -0.2), (0.11, 0.26, -0.33), (0.15, 0.2, -0.46)], [0.03, 0.045, 0.04, 0.012])
    c.chain([(-0.1, 0.69, 0.02), (0.02, 0.665, 0.075), (0.11, 0.69, 0.0), (0.04, 0.7, -0.1), (-0.1, 0.69, -0.05)], [0.024] * 5)  # rolled hem
    c.limb((0, 0.0, -0.22), (0, 0.05, -0.24), 0.17, 0.09)  # ground she steps on
    c.chain([(0, 0.7, -0.01), (0, 0.79, 0.02), (0, 0.9, 0.05), (0, 0.98, 0.07)], [0.086, 0.072, 0.088, 0.066], ((0, 0, 1), 0.8))
    for x in (0.042, -0.042):
        c.ball((x, 0.91, 0.105), 0.036)
        c.limb((x * 1.5, 0.99, 0.065), (x * 2.35, 0.985, 0.065), 0.036, 0.034)
    c.limb((0, 0.99, 0.07), (0, 1.07, 0.1), 0.033, 0.03)
    c.limb((0, 1.125, 0.125), (0, 1.085, 0.155), 0.055, 0.032)
    c.ball((0, 1.145, 0.105), 0.06)
    c.limb((0, 1.15, 0.06), (0, 1.155, 0.025), 0.038, 0.03)
    c.chain([(-0.1, 0.98, 0.065), (-0.165, 0.93, 0.19), (-0.13, 1.1, 0.3)], [0.034, 0.028, 0.019])
    c.chain([(-0.125, 1.1, 0.305), (-0.12, 1.145, 0.315), (-0.115, 1.19, 0.32), (-0.11, 1.225, 0.34)], [0.02, 0.034, 0.018, 0.02])
    c.chain([(0.1, 0.98, 0.065), (0.155, 0.83, 0.05), (0.06, 0.83, 0.2)], [0.034, 0.028, 0.018])
    c.chain([(0.05, 0.83, 0.215), (0.05, 0.875, 0.22), (0.05, 0.9, 0.22)], [0.012, 0.018, 0.032])

    def cloth(p):
        w = (1 - smooth(p[..., 1], 0.6, 0.7)) * smooth(p[..., 1], 0.03, 0.1)
        lean = p[..., 2] + 0.55 * (0.7 - p[..., 1])  # follows the wind
        a = np.arctan2(p[..., 0], lean + 0.12)
        return w * (0.011 * np.sin(13 * a + 5 * p[..., 1]) + 0.006 * np.sin(27 * a - 9 * p[..., 1] + 1))

    c.fold(cloth)
    c.fold(lambda p: 0.004 * np.sin(150 * p[..., 0]) * smooth(p[..., 1], 1.13, 1.17) * (1 - smooth(p[..., 2], 0.12, 0.16)))
    return c


def rock(c, r, h):
    c.limb((0, 0.0, 0.0), (0, h * 0.75, -0.02), r, r * 0.6)
    c.limb((0.08, 0.02, 0.08), (0.03, h * 0.5, 0.06), r * 0.6, r * 0.4)
    c.limb((-0.1, 0.02, 0.05), (-0.04, h * 0.5, 0.02), r * 0.55, r * 0.35)
    return c


def boy(c, seat, lean, knees, feet, hands, look, size=1.0):
    """A small boy sitting: chubby limbs and a big head."""
    k = size
    hip = np.array([0, seat, 0.0])
    chest, neck = hip + [0, 0.2 * k, lean * 0.55], hip + [0, 0.31 * k, lean]
    c.chain([hip + [0, 0.04 * k, 0], hip + [0, 0.12 * k, lean * 0.4], chest, neck], [0.082 * k, 0.078 * k, 0.076 * k, 0.034 * k])
    head = neck + [0, 0.075 * k, look * 0.04]
    c.ball(head, 0.064 * k)
    c.limb(head + [0, 0.012 * k, -0.02 * k], head + [0, 0.02 * k, -0.03 * k], 0.062 * k)
    c.limb(head + np.array([0, -0.02 - 0.02 * look, 0.035]) * k, head + np.array([0, -0.03, 0.045]) * k, 0.036 * k, 0.03 * k)
    for s, knee, foot, hand in zip((1, -1), knees, feet, hands):
        knee, foot, hand = (np.array(q, float) * k for q in (knee, foot, hand))
        c.chain([hip + [0.05 * k * s, 0.02, 0.02], hip + knee, hip + foot], [0.056 * k, 0.043 * k, 0.024 * k])
        c.limb(hip + foot, hip + foot + np.array([0, -0.012, 0.06]) * k, 0.024 * k, 0.017 * k)
        sh = neck + np.array([0.078 * s, -0.035, 0]) * k
        elbow = (sh + hip + hand) / 2 + np.array([0.05 * s, -0.045, 0.0]) * k
        c.chain([sh, elbow, hip + hand], [0.034 * k, 0.029 * k, 0.018 * k])
    c.fold(lambda p: 0.004 * k * np.sin(95 * p[..., 0] / k) * np.sin(85 * p[..., 2] / k + 1) * smooth(np.linalg.norm(p - head, axis=-1), 0.09 * k, 0.07 * k) * smooth(p[..., 1], head[1], head[1] + 0.03 * k))
    return head


def drinker():
    """A boy on a rock who tips a horn to his mouth."""
    c = rock(Clay(0.012), 0.13, 0.24)
    head = boy(c, 0.27, -0.05, [(0.075, 0.03, 0.17), (-0.085, 0.09, 0.15)], [(0.06, -0.17, 0.2), (-0.07, -0.1, 0.22)], [(0.03, 0.44, 0.13), (-0.02, 0.4, 0.13)], 1.2)
    c.chain([head + [0, -0.01, 0.055], head + [0.0, 0.06, 0.1], head + [0.01, 0.13, 0.085], head + [0.015, 0.17, 0.05]], [0.014, 0.026, 0.036, 0.042])
    c.chain([(-0.1, 0.27, -0.06), (0, 0.29, 0.07), (0.1, 0.27, -0.02), (0.13, 0.12, 0.06)], [0.026, 0.032, 0.026, 0.012])
    return c


def bather():
    """A boy bent over his drawn-up knees, one foot over the edge, a cloth round his hips."""
    c = Clay(0.012)
    boy(c, 0.09, 0.09, [(0.07, 0.17, 0.17), (-0.075, 0.13, 0.2)], [(0.06, -0.03, 0.21), (-0.065, -0.2, 0.24)], [(0.06, 0.08, 0.25), (-0.03, 0.1, 0.27)], 0.9, 1.22)
    c.chain([(-0.12, 0.05, -0.05), (-0.02, 0.09, 0.07), (0.1, 0.06, 0.08), (0.15, 0.0, 0.0), (0.02, 0.02, -0.12)], [0.04, 0.045, 0.045, 0.04, 0.05])
    c.fold(lambda p: 0.006 * np.sin(70 * p[..., 0] + 30 * p[..., 2]) * (1 - smooth(p[..., 1], 0.08, 0.14)))
    return c


def youth():
    """A tall boy leaning back against the stem, looking down at the cloth in his hands."""
    c = Clay(0.013)
    c.chain([(0.045, 0.52, 0.0), (0.06, 0.28, 0.06), (0.05, 0.04, 0.02)], [0.066, 0.047, 0.027])
    c.chain([(-0.045, 0.52, 0.0), (-0.07, 0.3, 0.1), (-0.06, 0.05, 0.1)], [0.066, 0.047, 0.027])
    c.limb((0.05, 0.025, 0.02), (0.055, 0.015, 0.1), 0.026, 0.018)
    c.limb((-0.06, 0.03, 0.1), (-0.07, 0.015, 0.18), 0.026, 0.018)
    c.chain([(0, 0.55, 0.0), (0, 0.66, 0.0), (0, 0.79, 0.02), (0, 0.87, 0.05)], [0.078, 0.064, 0.08, 0.045], ((0, 0, 1), 0.82))
    c.limb((0, 0.87, 0.05), (0, 0.93, 0.08), 0.032, 0.03)
    c.ball((0, 0.98, 0.1), 0.06)
    c.limb((0, 0.99, 0.085), (0, 1.0, 0.075), 0.062)
    c.limb((0, 0.95, 0.14), (0, 0.94, 0.145), 0.03)
    for s in (1, -1):
        c.chain([(0.085 * s, 0.84, 0.03), (0.13 * s, 0.66, 0.05), (0.035 * s, 0.53, 0.15)], [0.036, 0.029, 0.018])
    c.chain([(0.03, 0.54, 0.14), (0.0, 0.4, 0.15), (0.03, 0.2, 0.14), (0.0, 0.04, 0.15)], [0.024, 0.045, 0.05, 0.055], ((0, 0, 1), 0.6))
    c.fold(lambda p: 0.007 * np.sin(120 * p[..., 0] + 6 * p[..., 1]) * (1 - smooth(p[..., 1], 0.46, 0.52)) * smooth(p[..., 2], 0.1, 0.14) * smooth(np.abs(p[..., 0]), 0.075, 0.05))
    c.fold(lambda p: 0.004 * np.sin(100 * p[..., 0]) * np.sin(90 * p[..., 2]) * smooth(p[..., 1], 0.985, 1.01))
    return c


def swan():
    """A swan with folded-back neck and raised wings."""
    c = Clay(0.012)
    c.chain([(0, 0.2, -0.24), (0, 0.17, -0.1), (0, 0.18, 0.06), (0, 0.28, 0.16)], [0.03, 0.1, 0.1, 0.06])
    c.chain([(0, 0.28, 0.16), (0, 0.45, 0.24), (0, 0.62, 0.2), (0, 0.76, 0.12), (0, 0.85, 0.16), (0, 0.84, 0.25), (0, 0.76, 0.28)], [0.055, 0.038, 0.032, 0.028, 0.028, 0.03, 0.02])
    c.limb((0, 0.76, 0.28), (0, 0.69, 0.29), 0.016, 0.008)
    for s in (1, -1):
        for k in range(5):
            t = k / 4
            c.chain([(0.08 * s, 0.24, 0.08 - 0.08 * k), (0.2 * s, 0.5 - 0.03 * k, 0.05 - 0.09 * k), (0.21 * s, 0.82 - 0.15 * k, -0.02 - 0.11 * k)], [0.03, 0.034, 0.014 + 0.004 * t], ((1, 0, 0), 0.6))
    return c
