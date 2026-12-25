"""Ground surfaces painted from noise: concrete, asphalt, gravel, earth, grass, water, with soft and wandering edges.

Everything is a function of world position and a fixed seed, so blocks painted one after the other fit together.
Colours are linear reflectance; the last channel is the vegetation amount the terrain shader grows grass from.
"""
import cv2
import numpy as np

STEP = 0.3


def _hash(ix, iy, seed):
    h = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ np.int64(seed * 83492791 + 1013)
    h &= 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 668265263) & 0xFFFFFFFF
    return ((h ^ (h >> 15)) & 0xFFFFFF).astype(np.float32) / 0xFFFFFF


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Block:
    """A square of ground being painted, first row at the northern edge."""

    def __init__(self, e0, n1, size, step=STEP):
        self.e0, self.n1, self.size, self.step = e0, n1, size, step
        self.rgb = np.zeros((size, size, 3), np.float32)
        self.veg = np.zeros((size, size), np.float32)
        self.alpha = np.zeros((size, size), np.float32)  # how much of the picture underneath is painted over
        self._noise = {}
        self.bounds = (e0, n1 - size * step, e0 + size * step, n1)
        a = (np.arange(size, dtype=np.float32) + 0.5) * step
        self.e, self.n = e0 + a[None, :], n1 - a[:, None]

    # Noise ---------------------------------------------------------------------
    def value(self, seed, scale, turn=0.0, stretch=1.0):
        """Smooth noise -1..1 with cells of `scale` metres; turned (radians) and stretched along the turned axis."""
        key = (seed, scale, turn, stretch)
        if key in self._noise:
            return self._noise[key]
        c, s = np.cos(turn), np.sin(turn)
        sx, sy = scale * stretch, scale
        # lattice coordinates of a pixel (col, row): an affine map, so the lattice can be warped in one call
        k = self.step
        a = np.array([[c * k / sx, -s * k / sx, (c * (self.e0 + k / 2) + s * (self.n1 - k / 2)) / sx],
                      [-s * k / sy, -c * k / sy, (-s * (self.e0 + k / 2) + c * (self.n1 - k / 2)) / sy]])
        corners = np.array([[0, 0, 1], [self.size, 0, 1], [0, self.size, 1], [self.size, self.size, 1]], float).T
        p = a @ corners
        lo = np.floor(p.min(1)).astype(int) - 2
        hi = np.ceil(p.max(1)).astype(int) + 3
        ix, iy = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
        grid = _hash(ix, iy, seed) * 2 - 1
        m = a.copy()
        m[:, 2] -= lo
        out = cv2.warpAffine(grid, m.astype(np.float64), (self.size, self.size), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        if len(self._noise) > 40:
            self._noise.clear()
        self._noise[key] = out
        return out

    def fbm(self, seed, scale, octaves=3, **kw):
        out, amp, total = 0.0, 1.0, 0.0
        for k in range(octaves):
            out = out + self.value(seed + k * 7, scale / 2**k, **kw) * amp
            total += amp
            amp *= 0.55
        return out / total

    def grain(self, seed):
        """White noise per pixel, -1..1."""
        ix = np.round((self.e0 + self.step / 2) / self.step).astype(int) + np.arange(self.size)
        iy = np.round((self.n1 - self.step / 2) / self.step).astype(int) - np.arange(self.size)
        return _hash(*np.meshgrid(ix, iy), seed) * 2 - 1

    # Masks ---------------------------------------------------------------------
    def touches(self, pts, margin=6.0):
        p = np.asarray(pts, float)
        b = self.bounds
        return p[:, 0].max() > b[0] - margin and p[:, 0].min() < b[2] + margin and p[:, 1].max() > b[1] - margin and p[:, 1].min() < b[3] + margin

    def _px(self, pts):
        p = np.asarray(pts, float)
        return np.round(np.stack([(p[:, 0] - self.e0) / self.step - 0.5, (self.n1 - p[:, 1]) / self.step - 0.5], 1) * 64).astype(np.int32)

    def inside(self, rings, holes=()):
        """Signed distance to the outlines in metres, positive inside."""
        m = np.zeros((self.size, self.size), np.uint8)
        for r in rings:
            cv2.fillPoly(m, [self._px(r)], 1, lineType=8, shift=6)
        for r in holes:
            cv2.fillPoly(m, [self._px(r)], 0, lineType=8, shift=6)
        if m.all():
            return np.full(m.shape, 99.0, np.float32)
        if not m.any():
            return np.full(m.shape, -99.0, np.float32)
        return (cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)) * self.step

    def near(self, path):
        """Distance to a polyline in metres."""
        m = np.ones((self.size, self.size), np.uint8)
        cv2.polylines(m, [self._px(path)], False, 0, 1, lineType=8, shift=6)
        if m.all():
            return np.full(m.shape, 99.0, np.float32)
        return cv2.distanceTransform(m, cv2.DIST_L2, 5) * self.step

    # Painting ------------------------------------------------------------------
    def lay(self, cover, kind, seed=1):
        """Blends a surface in with a coverage 0..1. kind: a name, or (name, name, share of the second)."""
        if cover.max() <= 0.002:
            return
        rgb, veg = self.surface(kind, seed)
        k = cover[..., None]
        self.rgb = self.rgb * (1 - k) + rgb * k
        self.veg = self.veg * (1 - cover) + veg * cover
        self.alpha = np.maximum(self.alpha, cover)

    def area(self, rings, kind, soft=0.35, wander=0.0, seed=1, holes=(), alpha=1.0):
        rings = [np.asarray(r, float) for r in rings]
        rings = [r for r in rings if self.touches(r)]
        if not rings:
            return
        d = self.inside(rings, holes)
        if wander:
            d = d + wander * self.fbm(seed + 90, 7.0)
        self.lay(smooth(-soft, soft, d) * alpha, kind, seed)

    def road(self, path, width, kind, soft=0.4, wander=0.0, seed=1, alpha=1.0, ruts=0.0):
        if not self.touches(path, width):
            return
        d = self.near(path)
        if wander:
            d = d + wander * self.fbm(seed + 91, 6.0)
        cover = 1 - smooth(width / 2 - soft, width / 2 + soft, d)
        self.lay(cover * alpha, kind, seed)
        if ruts:
            # Wheels polish and wet two strips per lane.
            lane = np.abs(np.abs(d - width / 4) - 0.95)
            self.shade(cover * (1 - smooth(0.25, 0.7, lane)) * (0.6 + 0.4 * self.fbm(seed + 5, 14.0)), 1 - ruts)

    def shade(self, cover, factor):
        """Darkens or brightens what is there."""
        self.rgb *= (1 + (factor - 1) * np.clip(cover, 0, 1))[..., None]

    def line(self, path, width, rgb, alpha=0.9):
        """Paint on the road, thinner than a pixel is fine."""
        if not self.touches(path, 1):
            return
        d = self.near(path)
        k = np.clip((width / 2 + self.step / 2 - d) / self.step, 0, min(1.0, width / self.step)) * alpha * (0.75 + 0.25 * self.fbm(77, 2.4, 2))
        self.rgb = self.rgb * (1 - k[..., None]) + np.asarray(rgb, np.float32) * k[..., None]

    # Surfaces ------------------------------------------------------------------
    def surface(self, kind, seed=1):
        if isinstance(kind, tuple):
            # Two materials worked into each other by wheels: drifts along both axes of a yard, never quite pure.
            a, va = self.surface(kind[0], seed)
            b, vb = self.surface(kind[1], seed + 3)
            drift = 0.55 * self.fbm(seed + 40, 34.0, 3, turn=0.06, stretch=2.4) + 0.45 * self.fbm(seed + 43, 13.0, 4, turn=1.63, stretch=2.0) + 0.16 * self.fbm(seed + 47, 2.4, 2)
            t = 0.08 + 0.80 * smooth(-0.62, 0.62, drift + (kind[2] - 0.5) * 1.15 + 0.10 * self.grain(seed + 2))
            t = t * (1 - 0.35 * smooth(0.45, 0.8, self.value(seed + 51, 1.1, 0.12, 14.0)))
            return a * (1 - t[..., None]) + b * t[..., None], va * (1 - t) + vb * t
        return getattr(self, "_" + kind)(seed)

    def _tone(self, rgb, k, veg=0.0):
        return np.clip(np.asarray(rgb, np.float32) * k[..., None], 0.004, 0.78), np.full((self.size, self.size), veg, np.float32)

    def _slabs(self, seed, size, turn, joint):
        c, s = np.cos(turn), np.sin(turn)
        u, v = (self.e * c + self.n * s) / size, (-self.e * s + self.n * c) / size
        iu, iv = np.floor(u), np.floor(v)
        tone = _hash(iu.astype(np.int64), iv.astype(np.int64), seed) * 2 - 1
        edge = np.minimum(np.minimum(u - iu, 1 - u + iu), np.minimum(v - iv, 1 - v + iv)) * size
        return tone, np.clip(1 - edge / (self.step * 0.8), 0, 1) * joint

    def _concrete_like(self, rgb, seed, slab, turn=0.0995, wear=1.0):
        tone, joint = self._slabs(seed, slab, -turn, 0.22)
        k = 1 + 0.045 * tone - joint + 0.07 * wear * self.fbm(seed, 22.0) + 0.05 * wear * self.fbm(seed + 1, 3.2) + 0.035 * self.grain(seed)
        k -= 0.20 * wear * smooth(0.42, 0.75, self.fbm(seed + 2, 2.2, 2)) + 0.10 * wear * smooth(0.2, 0.7, self.fbm(seed + 3, 9.0, 3, stretch=3.0))
        return self._tone(rgb, k)

    def _concrete_new(self, seed):
        return self._concrete_like((0.49, 0.475, 0.435), seed, 4.6, wear=0.8)

    def _concrete(self, seed):
        return self._concrete_like((0.285, 0.27, 0.23), seed, 4.6)

    def _concrete_pad(self, seed):
        return self._concrete_like((0.40, 0.39, 0.355), seed, 6.1, turn=0.0, wear=0.7)

    def _asphalt(self, seed):
        k = 1 + 0.10 * self.fbm(seed, 26.0) + 0.07 * self.fbm(seed + 1, 4.0) + 0.06 * self.grain(seed)
        k -= 0.30 * smooth(0.5, 0.8, self.fbm(seed + 2, 3.0, 2)) + 0.16 * smooth(0.25, 0.7, self.fbm(seed + 3, 16.0, 4, stretch=2.5))
        return self._tone((0.135, 0.132, 0.128), k)

    def _asphalt_dark(self, seed):
        k = 1 + 0.10 * self.fbm(seed, 26.0) + 0.06 * self.fbm(seed + 1, 4.0) + 0.06 * self.grain(seed)
        return self._tone((0.072, 0.073, 0.077), k)

    def _stones(self, rgb, seed, rough=1.0):
        k = 1 + rough * (0.12 * self.grain(seed) + 0.09 * self.fbm(seed + 1, 1.3, 2)) + 0.09 * self.fbm(seed + 2, 9.0) + 0.08 * self.fbm(seed + 3, 40.0)
        return self._tone(rgb, k)

    def _gravel(self, seed):
        return self._stones((0.275, 0.272, 0.268), seed)

    def _gravel_blue(self, seed):
        return self._stones((0.262, 0.272, 0.292), seed, 0.8)

    def _gravel_light(self, seed):
        return self._stones((0.385, 0.375, 0.35), seed)

    def _gravel_tan(self, seed):
        return self._stones((0.34, 0.29, 0.225), seed)

    def _gravel_dark(self, seed):
        return self._stones((0.155, 0.145, 0.13), seed)

    def _riprap(self, seed):
        k = 1 + 0.20 * self.grain(seed) + 0.24 * self.value(seed + 1, 0.9) + 0.14 * self.fbm(seed + 2, 7.0) + 0.08 * self.fbm(seed + 3, 30.0)
        return self._tone((0.225, 0.222, 0.215), k)

    def _earth(self, seed):
        k = 1 + 0.10 * self.grain(seed) + 0.13 * self.fbm(seed + 1, 3.0) + 0.16 * self.fbm(seed + 2, 24.0) + 0.10 * self.value(seed + 3, 1.6, 0.4, 6.0)
        rgb, v = self._tone((0.345, 0.225, 0.135), k)
        return rgb, v + 0.04

    def _earth_tan(self, seed):
        k = 1 + 0.09 * self.grain(seed) + 0.12 * self.fbm(seed + 1, 3.0) + 0.14 * self.fbm(seed + 2, 24.0)
        return self._tone((0.41, 0.295, 0.19), k, 0.03)

    def _clay(self, seed):
        k = 1 + 0.10 * self.grain(seed) + 0.16 * self.fbm(seed + 1, 4.0) + 0.16 * self.fbm(seed + 2, 20.0)
        return self._tone((0.36, 0.185, 0.095), k, 0.02)

    def _haul(self, seed):
        """Clay and gravel rolled into a hard brown road."""
        k = 1 + 0.07 * self.grain(seed) + 0.10 * self.fbm(seed + 1, 5.0) + 0.12 * self.fbm(seed + 2, 30.0)
        return self._tone((0.20, 0.15, 0.105), k)

    def _mud(self, seed):
        k = 1 + 0.08 * self.grain(seed) + 0.18 * self.fbm(seed + 1, 6.0)
        return self._tone((0.105, 0.08, 0.06), k, 0.05)

    def _grass(self, seed):
        k = 1 + 0.13 * self.grain(seed) + 0.14 * self.fbm(seed + 1, 2.2) + 0.16 * self.fbm(seed + 2, 18.0)
        t = smooth(-0.1, 0.6, self.fbm(seed + 3, 11.0, 4))[..., None]
        rgb = np.asarray((0.066, 0.098, 0.043), np.float32) * (1 - t) + np.asarray((0.12, 0.13, 0.062), np.float32) * t
        return np.clip(rgb * k[..., None], 0.01, 0.5), np.clip(0.93 - 0.3 * t[..., 0] + 0.05 * self.grain(seed + 4), 0, 1)

    def _meadow(self, seed):
        """Thin new grass on graded soil."""
        g, vg = self._grass(seed)
        s, vs = self._earth_tan(seed + 5)
        t = smooth(-0.15, 0.55, self.fbm(seed + 6, 9.0, 4) + 0.2 * self.grain(seed + 7))
        return g * (1 - t[..., None]) + s * 0.72 * t[..., None], vg * (1 - t) + vs * t

    def _water_green(self, seed):
        return self._tone((0.036, 0.058, 0.03), 1 + 0.12 * self.fbm(seed, 14.0))

    def _water_brown(self, seed):
        return self._tone((0.11, 0.085, 0.05), 1 + 0.08 * self.fbm(seed, 18.0))

    def _black(self, seed):
        return self._tone((0.018, 0.018, 0.02), 1 + 0.1 * self.fbm(seed, 3.0))
