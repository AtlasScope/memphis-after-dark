"""The two gas plants of the Tennessee Valley Authority beside the city, Allen, on the lake south of downtown, and
Southaven, and the solar fields: one beside the plant in Allen, one at the Agricenter.

Plans and heights are measured: aerial photographs of June and August 2025, lidar of 2017 and 2018. Allen was still being
built when the lidar was flown, so the steam turbine hall and the stacks of its boilers take their height from how far they
lean in the photograph. Pipes, ladders, railings and the small machines stand where the photographs show machines, but
their shapes are typical and not surveyed.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE.parent, HERE.parent.parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from arch import Frame, gable, slab, up, walls  # noqa: E402
from common import RAW  # noqa: E402
import yard  # noqa: E402
from mesh_format import CONCRETE, CORRUGATED, LAMP, MATTE, METAL, PAINT, WITH_LAMPS, MeshBuilder, save_area, save_replaced  # noqa: E402

CREAM, TAN, ROOF = (214, 208, 192), (206, 188, 158), (226, 222, 210)
CASING, STEEL, GALV, DARK = (186, 184, 174), (124, 132, 138), (164, 168, 168), (54, 57, 60)
SILVER, WHITE, GREEN = (196, 198, 194), (222, 222, 216), (120, 134, 124)


def foot(y, low=0.55, h=2.5):
    """Less sky near the ground and between machines."""
    return lambda p: np.clip(low + (1 - low) * (p[:, 1] - y) / h, low, 1)


def lit(lamps, kcd=0.0011, reach=7.0):
    """Light that the lamps of a plant leave on the steel round them, falling off with distance."""
    q = np.array(lamps, float)

    def f(p):
        d = np.linalg.norm(p[:, None, :] - q[None], axis=2)
        return np.minimum(kcd * np.exp(-((d / reach) ** 2)).sum(1), kcd * 1.6)

    return f


class Plant:
    """One plant: its frame, the level of its ground, and the two meshes everything goes into."""

    def __init__(self, name, east, north, turn, ground):
        self.name, self.east, self.north, self.y = name, east, north, 0.0
        self.f = Frame(0, 0, turn)
        self.level = ground
        self.b, self.d = MeshBuilder(name), MeshBuilder(name + ".fine")
        self.b.ground = self.d.ground = 0.0
        self.lamps = []

    # Small parts ------------------------------------------------------------------------------------
    def box(self, u0, v0, u1, v1, y0, y1, b=None, **kw):
        (b or self.b).box(self.f.at((u0 + u1) / 2, (v0 + v1) / 2, (y0 + y1) / 2), (abs(u1 - u0), y1 - y0, abs(v1 - v0)), yaw=self.f.heading,
                          **({"skip": ("-y",) if y0 <= 0.01 else (), "ao": foot(0)} | kw))

    def bar(self, a, c, w=0.3, h=None, b=None, **kw):
        a, c = self.f.at(*a), self.f.at(*c)
        steep = abs(a[1] - c[1]) > 0.9 * np.linalg.norm(np.subtract(a, c))
        (b or self.b).beam(a, c, w, h or w, up=(1, 0, 0.01) if steep else (0, 1, 0), **({"color": STEEL, "mat": PAINT} | kw))

    def pipe(self, pts, r, b=None, bend=None, sides=8, **kw):
        q = [np.array(self.f.at(*p)) for p in pts]
        out = [q[0]]
        for a, c, e in zip(q, q[1:], q[2:]):
            la, le = np.linalg.norm(a - c), np.linalg.norm(e - c)
            k = min(bend or r * 2.5, la * 0.48, le * 0.48)
            s, t = c + (a - c) / la * k, c + (e - c) / le * k
            out += [(1 - x) ** 2 * s + 2 * x * (1 - x) * c + x * x * t for x in (0, 0.33, 0.67, 1)]
        out.append(q[-1])
        (b or self.b).tube(out, r, sides=sides, **({"color": SILVER, "mat": METAL} | kw))

    def lamp(self, u, v, y, b=None, warm=True):
        """A floodlight on the steel: a small glowing glass that lights what is near it."""
        self.lamps.append(self.f.at(u, v, y))
        (b or self.d).box(self.f.at(u, v, y), (0.4, 0.22, 0.4), color=(255, 214, 160) if warm else (240, 244, 255), mat=LAMP, light=7.0, prog=WITH_LAMPS)

    def rail(self, pts, b=None, color=(214, 178, 62)):
        """Handrail: three thin bars from post to post."""
        b = b or self.d
        for a, c in zip(pts, pts[1:]):
            a, c = np.array(a, float), np.array(c, float)
            n = max(1, int(round(np.linalg.norm((c - a)[:2]) / 2.6)))
            for h in (0.55, 1.1):
                b.beam(self.f.at(*(a + (0, 0, h))), self.f.at(*(c + (0, 0, h))), 0.06, 0.06, color=color, mat=PAINT)
            for k in range(n + 1):
                q = a + (c - a) * k / n
                b.beam(self.f.at(*q), self.f.at(*(q + (0, 0, 1.1))), 0.06, 0.06, up=(1, 0, 0.01), color=color, mat=PAINT)

    def platform(self, u0, v0, u1, v1, y, legs=False, color=(214, 178, 62)):
        self.box(u0, v0, u1, v1, y - 0.18, y, color=GALV, mat=PAINT, ao=0.8)
        self.rail([(u0, v0, y), (u1, v0, y), (u1, v1, y), (u0, v1, y), (u0, v0, y)], color=color)
        if legs:
            for u in (u0 + 0.2, u1 - 0.2):
                for v in (v0 + 0.2, v1 - 0.2):
                    self.bar((u, v, 0), (u, v, y), 0.22)

    def stairs(self, u, v, y0, y1, run=5.0, w=1.0, along=0, color=(214, 178, 62)):
        """Open zig-zag stair tower; along: 0 runs along u, 1 along v."""
        n = max(1, int(round((y1 - y0) / 3.4)))
        rise = (y1 - y0) / n
        at = lambda s, t, y: (u + s, v + t, y) if along == 0 else (u + t, v + s, y)
        for s in (-1, 1):
            for t in (-1, 1):
                self.bar(at(s * (run / 2 + 0.9), t * w * 1.15, y0), at(s * (run / 2 + 0.9), t * w * 1.15, y1 + 1.1), 0.16, color=color)
        for k in range(n):
            s, t = 1 if k % 2 else -1, (0.55 if k % 2 else -0.55) * w
            lo, hi = y0 + k * rise, y0 + (k + 1) * rise
            self.d.flat([self.f.at(*at(-s * run / 2, t - w / 2, lo)), self.f.at(*at(-s * run / 2, t + w / 2, lo)), self.f.at(*at(s * run / 2, t + w / 2, hi)), self.f.at(*at(s * run / 2, t - w / 2, hi))],
                        [(0, 1, 2, 3), (3, 2, 1, 0)], color=GALV, mat=PAINT, ao=0.7)
            for e in (-w / 2, w / 2):
                self.bar(at(-s * run / 2, t + e, lo + 1.0), at(s * run / 2, t + e, hi + 1.0), 0.06, b=self.d, color=color)
            c = at(s * (run / 2 + 0.45), 0, hi)
            self.d.box(self.f.at(*c), (1.0, 0.08, w * 2.2) if along == 0 else (w * 2.2, 0.08, 1.0), yaw=self.f.heading, color=GALV, mat=PAINT)
            for tt in (-1, 1):
                self.bar(at(-run / 2 - 0.9, tt * w * 1.15, hi + 1.0), at(run / 2 + 0.9, tt * w * 1.15, hi + 1.0), 0.06, b=self.d, color=color)

    def frame(self, us, vs, ys, w=0.34, brace=True, color=STEEL, deck=()):
        """Steel skeleton with columns at us x vs and floors at ys; deck: floors with grating."""
        for u in us:
            for v in vs:
                self.bar((u, v, 0), (u, v, ys[-1]), w, color=color)
        for y in ys:
            for v in vs:
                self.bar((us[0], v, y), (us[-1], v, y), w * 0.8, color=color)
            for u in us:
                self.bar((u, vs[0], y), (u, vs[-1], y), w * 0.8, color=color)
        if brace:
            for v in (vs[0], vs[-1]):
                for k in range(0, len(us) - 1, 2):
                    for a, c in zip([0.0, *ys], ys):
                        self.bar((us[k], v, a), (us[k + 1], v, c), w * 0.5, color=color)
        for y in deck:
            self.platform(us[0], vs[0], us[-1], vs[-1], y)

    # Large parts --------------------------------------------------------------------------------------
    def hall(self, u0, v0, u1, v1, h, wall=CREAM, roof=ROOF, pitch=0.6, doors=(), vents=0, stripe=None, ridge=0):
        """Metal-clad hall with a low gable roof, trim, roller doors [(side, place, width, height)] and roof vents."""
        f, b = self.f, self.b
        ring = f.rect(u0, v0, u1, v1)
        walls(b, ring, 0.9, h, color=wall, mat=CORRUGATED, ao=foot(0, 0.7))
        walls(b, ring, 0.0, 0.9, color=(150, 146, 138), mat=CONCRETE, ao=0.6)
        long = (u1 - u0) >= (v1 - v0) if ridge == 0 else ridge == 1
        rect = [f(u0, v0), f(u1, v0), f(u1, v1), f(u0, v1)] if long else [f(u1, v0), f(u1, v1), f(u0, v1), f(u0, v0)]
        gable(b, rect, h, pitch, over=0.35, thick=0.3, wall=(wall, CORRUGATED), color=roof, mat=CORRUGATED)
        for side, at, w, tall in doors:
            p, q = {"s": ((at - w / 2, v0), (at + w / 2, v0)), "n": ((at + w / 2, v1), (at - w / 2, v1)), "e": ((u1, at - w / 2), (u1, at + w / 2)), "w": ((u0, at + w / 2), (u0, at - w / 2))}[side]
            p, q = np.array(f(*p)), np.array(f(*q))
            o = np.array([(q - p)[1], -(q - p)[0]]) / np.linalg.norm(q - p) * 0.06
            p, q = p + o, q + o
            b.wall((p[0], -p[1]), (q[0], -q[1]), 0, tall, color=(150, 150, 146), mat=CORRUGATED)
            m = (p + q) / 2 + o * 6
            self.lamps.append(up(m, tall + 0.6))
            self.d.box(up(m, tall + 0.6), (0.5, 0.2, 0.5), color=(255, 226, 184), mat=LAMP, light=6.0)
        for k in range(vents):
            t = (k + 0.5) / vents
            c = (u0 + (u1 - u0) * t, (v0 + v1) / 2) if long else ((u0 + u1) / 2, v0 + (v1 - v0) * t)
            self.box(c[0] - 1.3, c[1] - 1.1, c[0] + 1.3, c[1] + 1.1, h + pitch * 0.6, h + pitch + 1.2, color=(176, 172, 160), mat=PAINT)
        return ring

    def tank(self, u, v, r, h, dome=0.9, color=WHITE, sides=36):
        c = self.f.at(u, v, 0)
        self.b.lathe([(r, 0), (r, h)], center=c, sides=sides, color=color, mat=PAINT, ao=foot(0, 0.7))
        n = 5
        prof = [(r * np.cos(t), h + dome * np.sin(t)) for t in np.linspace(0, np.pi / 2, n)]
        prof[-1] = (0.02, h + dome)
        self.b.lathe(prof, center=c, sides=sides, color=color, mat=PAINT)
        for y in (h * 0.33, h * 0.66, h):
            self.d.lathe([(r, -0.08), (r + 0.1, -0.08), (r + 0.1, 0.08), (r, 0.08)], center=self.f.at(u, v, y), sides=sides, color=tuple(int(k * 0.92) for k in color), mat=PAINT)
        # Spiral stair and rail round the roof
        steps, last = int(h / 0.45), None
        for k in range(steps + 1):
            t = -2.2 + k * 0.45 / (r + 0.5) * 1.05
            q = (u + np.cos(t) * (r + 0.5), v + np.sin(t) * (r + 0.5), h * k / steps)
            if last is not None and k % 2 == 0:
                self.bar((*last[:2], last[2] + 1.0), (*q[:2], q[2] + 1.0), 0.06, b=self.d, color=GALV)
                self.bar(last, q, 0.5, 0.1, b=self.d, color=GALV)
            if k % 2 == 0:
                last = q
        ring = [(u + np.cos(t) * (r - 0.1), v + np.sin(t) * (r - 0.1), h) for t in np.linspace(0, 2 * np.pi, 19)]
        self.rail(ring, color=GALV)

    def stack(self, u, v, r, h, y0=0.0, color=SILVER, platforms=(0.62, 0.86), sides=28):
        """Steel stack with stiffening rings, a black mouth and round platforms with railings."""
        c = self.f.at(u, v, 0)
        b = self.b
        b.lathe([(r, y0), (r, h)], center=c, sides=sides, color=color, mat=PAINT, ao=foot(0, 0.7))
        b.lathe([(r + 0.14, h - 0.5), (r + 0.14, h), (r - 0.12, h)], center=c, sides=sides, color=tuple(int(k * 0.8) for k in color), mat=PAINT)
        b.lathe([(r - 0.12, h), (r - 0.12, h - 3.5), (0.02, h - 3.5)], center=c, sides=sides, color=(34, 31, 29), ao=0.3)
        n = max(3, int((h - y0) / 6))
        for k in range(1, n):
            b.lathe([(r, -0.09), (r + 0.13, -0.09), (r + 0.13, 0.09), (r, 0.09)], center=self.f.at(u, v, y0 + (h - y0) * k / n), sides=sides, color=color, mat=PAINT)
        for t in platforms:
            y = y0 + (h - y0) * t
            b.lathe([(r + 0.05, 0), (r + 1.5, 0), (r + 1.5, 0.16), (r + 0.05, 0.16)], center=self.f.at(u, v, y), sides=20, color=GALV, mat=PAINT)
            self.rail([(u + np.cos(a) * (r + 1.42), v + np.sin(a) * (r + 1.42), y + 0.16) for a in np.linspace(0, 2 * np.pi, 13)])
            for a in (0.6, 0.6 + np.pi):
                self.lamp(u + np.cos(a) * (r + 0.5), v + np.sin(a) * (r + 0.5), y + 2.3)
        # Caged ladder on the side away from the boiler
        a = 0.9
        for s in (-0.25, 0.25):
            p = (u + np.cos(a) * (r + 0.25) - np.sin(a) * s, v + np.sin(a) * (r + 0.25) + np.cos(a) * s)
            self.bar((*p, y0), (*p, h - 1), 0.07, b=self.d, color=GALV)
        for y in np.arange(y0 + 2.5, h - 1, 1.4):
            q = [(u + np.cos(a) * (r + 0.25) + np.cos(a) * 0.75 * np.sin(t) - np.sin(a) * 0.4 * np.cos(t), v + np.sin(a) * (r + 0.25) + np.sin(a) * 0.75 * np.sin(t) + np.cos(a) * 0.4 * np.cos(t), y) for t in np.linspace(0, np.pi, 5)]
            for m, n2 in zip(q, q[1:]):
                self.bar(m, n2, 0.05, b=self.d, color=GALV)

    def ribs(self, u0, u1, v0, v1, y0, y1, step=2.6, color=CASING, w=0.26):
        """Stiffeners round a sheet-metal casing."""
        n = max(1, int(round((u1 - u0) / step)))
        for k in range(n + 1):
            u = u0 + (u1 - u0) * k / n
            for v in (v0 - 0.08, v1 + 0.08):
                self.bar((u, v, y0), (u, v, y1), w, color=color)
            self.bar((u, v0, y1 + 0.1), (u, v1, y1 + 0.1), w, color=color)
        for y in np.arange(y0 + 5.5, y1 - 2, 5.5):
            for v in (v0 - 0.1, v1 + 0.1):
                self.bar((u0, v, y), (u1, v, y), w * 0.9, color=color)

    def wedge(self, u0, a, u1, c, color=CASING):
        """Duct between two rectangles standing across u: a and c are (v0, v1, y0, y1)."""
        f = self.f
        p = [f.at(u0, a[0], a[2]), f.at(u0, a[1], a[2]), f.at(u0, a[1], a[3]), f.at(u0, a[0], a[3]), f.at(u1, c[0], c[2]), f.at(u1, c[1], c[2]), f.at(u1, c[1], c[3]), f.at(u1, c[0], c[3])]
        faces = [(0, 4, 7, 3), (5, 1, 2, 6), (3, 7, 6, 2), (1, 5, 4, 0), (0, 3, 2, 1), (4, 5, 6, 7)]
        v = np.array(p)
        mid = v.mean(0)
        good = []
        for q in faces:
            m = v[list(q)]
            good.append(q if np.dot(np.cross(m[1] - m[0], m[2] - m[0]), m.mean(0) - mid) > 0 else q[::-1])
        self.b.flat(p, good, color=color, mat=PAINT, ao=foot(0, 0.6))

    def filters(self, u0, u1, v0, v1, y0, y1, color=WHITE, tiers=3, legs=True):
        """Air inlet house on legs with rows of weather hoods towards the wind, at its low u side."""
        self.box(u0, v0, u1, v1, y0, y1, color=color, mat=PAINT, ao=1.0)
        n = tiers
        for k in range(n):
            lo = y0 + (y1 - y0) * (k + 0.12) / n
            hi = y0 + (y1 - y0) * (k + 0.92) / n
            p = [self.f.at(u0, v1 - 0.4, hi), self.f.at(u0, v0 + 0.4, hi), self.f.at(u0 - 1.7, v0 + 0.4, lo + 0.5), self.f.at(u0 - 1.7, v1 - 0.4, lo + 0.5)]
            self.b.flat(p, [(0, 1, 2, 3), (3, 2, 1, 0)], color=color, mat=PAINT)
            self.box(u0 - 0.06, v0 + 0.5, u0, v1 - 0.5, lo, hi - 0.4, color=(70, 74, 78), mat=MATTE, ao=0.5)
        self.ribs(u0, u1, v0, v1, y0, y1, step=3.0, color=color, w=0.16)
        if legs:
            for u in (u0 + 0.4, u1 - 0.4):
                for v in np.linspace(v0 + 0.4, v1 - 0.4, 4):
                    self.bar((u, v, 0), (u, v, y0), 0.4)
            for v0_, v1_ in ((v0 + 0.4, v0 + (v1 - v0) / 3), (v1 - (v1 - v0) / 3, v1 - 0.4)):
                self.bar((u0 + 0.4, v0_, 0), (u0 + 0.4, v1_, y0), 0.2)
                self.bar((u0 + 0.4, v1_, 0), (u0 + 0.4, v0_, y0), 0.2)

    def rack(self, u0, v0, u1, v1, tiers, step=7.0, pipes=6, seed=1, color=STEEL):
        """Pipe bridge: portal frames, tiers of beams and the pipes on them."""
        along = (u1 - u0) >= (v1 - v0)
        L, W = (u1 - u0, v1 - v0) if along else (v1 - v0, u1 - u0)
        at = (lambda s, t, y: (u0 + s, v0 + t, y)) if along else (lambda s, t, y: (u0 + t, v0 + s, y))
        n = max(1, int(round(L / step)))
        for k in range(n + 1):
            s = L * k / n
            for t in (0, W):
                self.bar(at(s, t, 0), at(s, t, tiers[-1]), 0.36, color=color)
            for y in tiers:
                self.bar(at(s, 0, y - 0.25), at(s, W, y - 0.25), 0.3, 0.45, color=color)
        for t in (0, W):
            for y in tiers:
                self.bar(at(0, t, y), at(L, t, y), 0.26, 0.36, color=color)
            for k in range(0, n, 3):
                self.bar(at(L * k / n, t, 0.2), at(L * (k + 1) / n, t, tiers[0]), 0.18, color=color)
        g = np.random.default_rng(seed)
        for j, y in enumerate(tiers):
            for i in range(pipes):
                t = W * (i + 0.6) / (pipes + 0.2)
                r = float(g.choice([0.12, 0.18, 0.25, 0.36, 0.5]))
                a, c = sorted(g.uniform(0, 1, 2))
                a, c = (0, 1) if g.random() < 0.6 else (a * 0.4, 0.6 + c * 0.4)
                shade = [(196, 198, 194), (172, 176, 174), (150, 152, 148), (112, 120, 126)][int(g.integers(4))]
                self.pipe([at(L * a, t, y + r), at(L * c, t, y + r)], r, sides=7, color=shade, mat=METAL if r > 0.2 else PAINT, b=self.b if r > 0.2 else self.d)

    def coolers(self, u0, v0, u1, v1, deck, rim, rows, cols, r, color=(188, 186, 172), side=(150, 158, 152), step=1.45, fan=(196, 194, 182)):
        """Cooling tower: louvred basin sides, a deck with a railing and a ring of blades in every cell."""
        f, b = self.f, self.b
        ring = f.rect(u0, v0, u1, v1)
        long = v1 - v0
        # Air goes in through sloping louvres above the basin
        walls(b, f.rect(u0 - 0.5, v0 - 0.5, u1 + 0.5, v1 + 0.5), 0, 1.2, color=(156, 152, 144), mat=CONCRETE, ao=0.7)
        slab(b, f.rect(u0 - 0.5, v0 - 0.5, u1 + 0.5, v1 + 0.5), 1.18, 1.2, color=(70, 84, 86), ao=0.4)
        walls(b, ring, 1.2, deck * 0.62, color=(58, 62, 62), ao=0.35)
        walls(b, ring, deck * 0.62, deck, color=color, mat=CORRUGATED)
        slab(b, ring, deck - 0.05, deck, color=(166, 164, 154))
        for y in np.arange(1.6, deck * 0.62, step):
            for a, c in (((u0 - 0.35, v0), (u0 - 0.35, v1)), ((u1 + 0.35, v0), (u1 + 0.35, v1))):
                self.bar((*a, y), (*c, y), 0.9, 0.08, color=side)
        n = max(2, int(round(long / 6)))
        for k in range(n + 1):
            v = v0 + long * k / n
            for u in (u0 - 0.1, u1 + 0.1):
                self.bar((u, v, 1.2), (u, v, deck), 0.3, color=side)
        self.rail([(u0, v0, deck), (u1, v0, deck), (u1, v1, deck), (u0, v1, deck), (u0, v0, deck)], color=GALV)
        for i in range(rows):
            for j in range(cols):
                u, v = u0 + (u1 - u0) * (j + 0.5) / cols, v0 + long * (i + 0.5) / rows
                c = f.at(u, v, deck)
                h = rim - deck
                b.lathe([(r + 0.55, 0), (r + 0.16, h * 0.4), (r + 0.1, h), (r - 0.05, h)], center=c, sides=28, color=fan, mat=PAINT)
                b.lathe([(r - 0.05, h), (r - 0.05, 0.1), (0.05, 0.1)], center=c, sides=28, color=(26, 28, 28), ao=0.35)
                b.lathe([(0.9, h * 0.35), (0.9, h * 0.75), (0.02, h * 0.95)], center=c, sides=10, color=(90, 94, 94), mat=PAINT)
                for k in range(8):
                    a = 2 * np.pi * k / 8 + 0.3 * i + 0.17 * j
                    d, s = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
                    q = [(u, v) + d * 0.7 - s * 0.2, (u, v) + d * (r - 0.35) - s * 0.42, (u, v) + d * (r - 0.35) + s * 0.42, (u, v) + d * 0.7 + s * 0.2]
                    y = deck + h * 0.6
                    b.flat([f.at(*q[0], y - 0.12), f.at(*q[1], y - 0.1), f.at(*q[2], y + 0.12), f.at(*q[3], y + 0.12)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(150, 152, 148), mat=PAINT)
                self.bar((u, v, deck + h * 0.3), (u + r * (1 if j else -1), v, deck + h * 0.3), 0.25, b=self.d, color=DARK)
        for i in range(0, rows + 1, 2):
            v = v0 + long * i / rows
            for u in (u0, u1):
                self.bar((u, v, deck), (u, v, deck + 3.2), 0.1, b=self.d, color=GALV)
                self.lamp(u, v, deck + 3.2)
        self.stairs((u0 + u1) / 2, v0 - 1.9, 0, deck, along=0)

    def transformer(self, u, v, w=8.0, d=5.0, h=5.2, color=(150, 156, 156)):
        self.box(u - w / 2, v - d / 2, u + w / 2, v + d / 2, 0.4, h * 0.78, color=color, mat=PAINT)
        self.box(u - w / 2 - 1.2, v - d / 2 - 1.2, u + w / 2 + 1.2, v + d / 2 + 1.2, 0, 0.35, color=(158, 154, 146), mat=CONCRETE)
        for s in (-1, 1):
            for k in range(7):
                x = u - w * 0.42 + w * 0.84 * k / 6
                self.box(x - 0.22, v + s * (d / 2 + 0.2), x + 0.22, v + s * (d / 2 + 1.0), 0.8, h * 0.72, b=self.d if k % 2 else self.b, color=(132, 140, 142), mat=PAINT)
        self.pipe([(u - w * 0.35, v + d * 0.2, h), (u + w * 0.35, v + d * 0.2, h)], 0.5, sides=10, color=color, mat=PAINT)
        for k in (-1, 0, 1):
            a = np.array([u - w * 0.2, v + k * 1.3, h * 0.78])
            for j in range(5):
                self.d.lathe([(0.3, 0), (0.14, 0.18), (0.14, 0.4)], center=self.f.at(a[0] - j * 0.12, a[1] * 1.0, a[2] + j * 0.42), sides=8, color=(124, 82, 66), mat=PAINT)
            self.bar(tuple(a), (a[0] - 0.55, a[1], a[2] + 2.4), 0.14, color=(124, 82, 66))

    def finish(self):
        """Lets the lamps shine on everything that was modelled near them."""
        f = lit(self.lamps) if self.lamps else None
        for b in (self.b, self.d):
            for k, p in enumerate(b.p):
                if f is None or (b.g[k][:, 0] > 0).any():
                    continue
                from mesh_format import glow

                v = f(p[:, :3])
                b.g[k][:, 0] = [glow(x) if x > 2e-5 else 0 for x in v]
        return self


def gas_train(s, v, allen=True, tall=None):
    """One gas turbine with the boiler that uses its exhaust, along u from the air inlet to the stack."""
    if allen:
        s.filters(-62, -51.5, v - 10, v + 10, 9.5, 26.2, color=(224, 220, 206))
        s.wedge(-51.5, (v - 7.5, v + 7.5, 9.5, 23), -42.5, (v - 4.5, v + 4.5, 7.0, 16.5), color=(214, 210, 198))
        s.box(-45, v - 5.2, -21, v + 5.2, 0, 8.6, color=(206, 202, 188), mat=PAINT)
        s.ribs(-45, -21, v - 5.2, v + 5.2, 0, 8.6, step=3.4, color=(196, 192, 178))
        s.box(-41, v - 2.6, -31, v + 2.6, 8.6, 10.6, color=(180, 180, 172), mat=PAINT)
        s.box(-71, v - 4.2, -53, v + 0.6, 0, 6.4, color=(196, 192, 178), mat=PAINT)  # generator under the inlet house
        s.pipe([(-21, v, 5.2), (-6, v, 5.2)], 3.6, sides=18, color=CASING, mat=PAINT)
        s.stack(-15.8, v, 4.3, 45.6, color=(206, 204, 194), platforms=(0.55, 0.9))
        s.box(-21.5, v - 6, -10.5, v + 6, 0, 11.2, color=CASING, mat=PAINT)
        s.wedge(-8, (v - 4.6, v + 4.6, 1.0, 10.2), 5, (v - 8.0, v + 8.0, 2.0, 26.0))
        s.box(5, v - 8.0, 35, v + 8.0, 1.5, 28.6, color=CASING, mat=PAINT)
        s.ribs(5, 35, v - 8.0, v + 8.0, 1.5, 28.6, step=3.0, color=(172, 170, 160), w=0.34)
        for u in np.linspace(6, 34, 6):
            for q in (v - 7.2, v + 7.2):
                s.bar((u, q, 0), (u, q, 1.6), 0.5)
        # Steam drums, their platforms and the pipes between them
        for u, h in ((9.5, 30.4), (18.5, 32.2), (29, 34.6)):
            s.pipe([(u, v - 6.8, h), (u, v + 6.8, h)], 1.0, sides=14, color=(200, 200, 192), mat=PAINT)
            s.platform(u - 2.6, v - 8.6, u + 2.6, v + 8.6, h - 1.4)
            for q in (v - 7, v + 7):
                s.bar((u - 2.4, q, 28.6), (u - 2.4, q, h + 2.6), 0.24)
                s.bar((u + 2.4, q, 28.6), (u + 2.4, q, h + 2.6), 0.24)
                s.bar((u - 2.4, q, h + 2.6), (u + 2.4, q, h + 2.6), 0.24)
            for q in (v - 4, v, v + 4):
                s.pipe([(u, q, h - 0.8), (u, q, 28.6)], 0.22, sides=6, b=s.d, color=GALV)
            s.lamp(u, v - 8.2, h + 1.4)
            s.lamp(u, v + 8.2, h + 1.4)
        for q, side in ((v - 9.4, -1), (v + 9.4, 1)):
            for y in (9.5, 19):
                s.platform(6, min(q, q + side * 1.3), 34, max(q, q + side * 1.3), y)
                s.lamp(12, q + side * 0.4, y + 2.4)
                s.lamp(27, q + side * 0.4, y + 2.4)
            for u in (10, 16, 23, 30):
                s.pipe([(u, q + side * 0.5, 0.4), (u, q + side * 0.5, 27), (u, v + side * 6.5, 30)], 0.3 if u != 16 else 0.45, sides=7)
        s.stairs(37.2, v - 6.8, 0, 31, along=1, run=4.6)
        s.wedge(35, (v - 7.5, v + 7.5, 3, 27), 38.5, (v - 3.6, v + 3.6, 3, 20), color=CASING)
        s.stack(41.2, v, 3.8, 51.5, color=(206, 204, 194), platforms=(0.42, 0.7, 0.92))
        s.transformer(-77.5, v - 6.6)
        for k in range(3):
            s.pipe([(-73.5, v - 8.0 + k * 1.3, 6.8), (-55, v - 8.0 + k * 1.3, 6.8), (-55, v - 4, 5.5)], 0.42, sides=8, color=(222, 222, 214), mat=PAINT)
        for u in (-71, -64, -57):
            s.bar((u, v - 8.6, 0), (u, v - 8.6, 6.3), 0.24)
            s.bar((u, v - 4.6, 0), (u, v - 4.6, 6.3), 0.24)
            s.bar((u, v - 8.6, 6.3), (u, v - 4.6, 6.3), 0.24)
        for u0, u1, h in ((-60, -46, 4.2), (-44, -34, 3.6), (-30, -24, 3.0)):
            s.box(u0, v + 12.5, u1, v + 15.8, 0.3, h, color=(224, 220, 208), mat=CORRUGATED)
        return
    # Southaven: the turbine stands in the open, the steam set in a hall beside it
    s.filters(-33, -27.4, v - 7.2, v + 7.2, 7.0, 19.8, color=(226, 214, 188), tiers=3)
    s.wedge(-27.4, (v - 6.6, v + 6.6, 7.0, 18.5), -23.5, (v - 5.6, v + 5.6, 7.0, 14.3), color=(214, 200, 172))
    s.box(-23.5, v - 5.6, -10, v + 5.6, 6.6, 14.3, color=(208, 204, 190), mat=PAINT)
    s.ribs(-23.5, -10, v - 5.6, v + 5.6, 6.6, 14.3, step=2.2, color=(194, 190, 176))
    for u in (-22, -11):
        for q in (v - 5, v + 5):
            s.bar((u, q, 0), (u, q, 6.6), 0.4)
    s.box(-24, v - 3.0, 7, v + 3.0, 0, 6.2, color=(196, 188, 168), mat=PAINT)
    s.pipe([(-10, v, 6.8), (7, v, 6.8)], 2.4, sides=16, color=CASING, mat=PAINT)
    s.wedge(7, (v - 3.2, v + 3.2, 2.0, 9.4), 17, (v - 5.6, v + 5.6, 2.0, 17.5), color=(188, 182, 164))
    s.box(17, v - 5.6, 43, v + 5.6, 1.5, 27.4, color=(184, 178, 160), mat=PAINT)
    s.ribs(17, 43, v - 5.6, v + 5.6, 1.5, 27.4, step=2.9, color=(168, 160, 142), w=0.32)
    TANNED = (196, 172, 118)
    s.frame([17.2, 25.6], [v - 6.6, v + 1, v + 9], [8, 16, 24, 32, 40.4], w=0.36, color=TANNED, deck=(24, 32))
    s.frame([28, 35, 42.4], [v - 7.6, v + 7.6], [27.8, 32.4], w=0.3, color=TANNED, brace=False)
    for u, h in ((21.5, 37.2), (31, 30.0), (38.5, 30.0)):
        s.pipe([(u, v - 5.6, h), (u, v + 5.6, h)], 0.95, sides=14, color=(204, 200, 186), mat=PAINT)
        for q in (v - 3, v + 3):
            s.pipe([(u, q, h - 0.8), (u, q, 27.4)], 0.24, sides=6, b=s.d, color=GALV)
        s.platform(u - 2.2, v - 7.4, u + 2.2, v + 7.4, h - 1.3, color=TANNED)
        s.lamp(u, v - 7, h + 1.5)
        s.lamp(u, v + 7, h + 1.5)
    for q, side in ((v - 6.8, -1), (v + 6.6, 1)):
        for y in (9, 18):
            s.platform(18, min(q, q + side * 1.3), 42, max(q, q + side * 1.3), y, color=TANNED)
            s.lamp(24, q + side * 0.5, y + 2.3)
            s.lamp(37, q + side * 0.5, y + 2.3)
        for u in (20, 27, 33, 40):
            s.pipe([(u, q + side * 0.6, 0.4), (u, q + side * 0.6, 25.5), (u, v + side * 4.2, 28.6)], 0.28, sides=7)
    s.wedge(43, (v - 5.2, v + 5.2, 2, 26), 44.8, (v - 3.0, v + 3.0, 2, 16), color=(184, 178, 160))
    s.stack(47.6, v, 2.9, 46.0, color=(204, 198, 180), platforms=(0.5, 0.88))
    s.stairs(45.5, v + 6.6, 0, 27.4, run=4.4)
    # Steam turbine hall, its lower bay and the bus to the transformers
    s.hall(6, v + 19, 51, v + 40.2, 18.2, wall=(222, 206, 172), roof=(232, 212, 178), pitch=0.7, vents=4, doors=(("e", v + 27, 5, 6), ("s", 12, 5, 5.5)))
    s.box(-9.6, v + 7.4, 6.2, v + 24.6, 0, 10.2 if tall else 5.8, color=(214, 200, 170), mat=CORRUGATED)
    for k in range(4):
        s.pipe([(-30, v + 25.4 + k * 1.05, 8.6), (6, v + 25.4 + k * 1.05, 8.6)], 0.42, sides=8, color=(226, 226, 220), mat=PAINT)
        s.pipe([(-19.6 + k * 1.05, v + 26, 8.0), (-19.6 + k * 1.05, v + 4, 8.0)], 0.38, sides=8, color=(226, 226, 220), mat=PAINT)
    for u in (-28, -21, -14, -7):
        for q in (v + 24.8, v + 29.4):
            s.bar((u, q, 0), (u, q, 8.1), 0.28, color=TANNED)
        s.bar((u, v + 24.8, 8.1), (u, v + 29.4, 8.1), 0.28, color=TANNED)
    for q in (v + 10, v + 17):
        for u in (-20.4, -15.2):
            s.bar((u, q, 0), (u, q, 7.5), 0.28, color=TANNED)
        s.bar((-20.4, q, 7.5), (-15.2, q, 7.5), 0.28, color=TANNED)
    s.transformer(-34, v + 26.5, 7, 5)
    s.transformer(-34, v + 9.0, 7, 5)
    s.box(-42, v + 16.4, -28, v + 16.9, 0, 7.5, color=(176, 170, 160), mat=CONCRETE)
    yard.gantry(s, *yard.over_plant(v), yard.OVER, r=0.27, peak=4.7)


def allen(ground):
    s = Plant("grid.allen", -7800, -8650, -5.4, ground)
    for v in (29.3, -15.9):
        gas_train(s, v)
    s.rack(-8, 11, 37, 20.4, (9.0, 13.5, 17.4), seed=3)
    s.rack(-8, -34, 35, -25, (9.0, 13.5, 17.4), seed=4)
    s.rack(-7.6, -25, 2.4, 11, (8.5, 13.0), seed=5)
    s.rack(-7.6, -50, 2.4, -34, (9.0, 14.0, 20.8), seed=6)
    for v in (15.7, -29.5):
        for u in (2, 16, 30):
            s.lamp(u, v, 12.4)
            s.lamp(u, v, 7.8)
    s.hall(-64, -82.5, -8, -51.5, 27.4, pitch=1.2, doors=(("w", -72, 7, 8), ("s", -50, 6, 7), ("s", -20, 5, 5)), vents=5)
    s.hall(-8, -82.5, 4.4, -51.5, 21.0, pitch=0.8, ridge=1)
    s.hall(4.4, -73, 21.6, -52, 12.0, wall=(208, 200, 182), pitch=0.5, doors=(("e", -62, 4.5, 5),))
    s.hall(11, -89, 22, -74.4, 5.9, pitch=0.5, doors=(("e", -82, 3.5, 3.6),))
    s.transformer(-85, -64.5, 9, 5.5)
    for k in range(3):
        s.pipe([(-81, -67 + k * 1.6, 7.5), (-64, -67 + k * 1.6, 7.5)], 0.5, sides=8, color=(222, 222, 214), mat=PAINT)
    s.coolers(84.0, -67.8, 118.0, 78.2, 15.6, 16.6, 8, 2, 6.3)
    # Pump house and the pipes of the cooling water
    s.box(86, -88, 101, -76, 0.2, 5.4, color=(150, 158, 160), mat=PAINT)
    for u in (90, 96):
        s.pipe([(u, -92, 1.4), (u, -76, 1.4), (u, -70, 1.4)], 1.0, sides=12, color=WHITE, mat=PAINT)
    for u, v in ((-28.0, 108.4), (-4.0, 109.4), (19.6, 108.3), (43.7, 107.8)):
        s.tank(u, v, 7.3, 14.6, dome=1.7, color=(214, 212, 202))
    s.hall(-55.8, 68, -17.8, 88, 8.0, pitch=0.7, doors=(("s", -46, 4, 4.5), ("e", 78, 4, 4.5)))
    s.hall(138.6, 17.4, 176.6, 37.4, 8.0, pitch=0.7, doors=(("w", 24, 4, 4.5),))
    s.hall(137.8, -25, 158.8, 12, 8.0, pitch=0.7, doors=(("w", -4, 4, 4.5),))
    s.hall(122.3, 110, 146.3, 122, 4.2, pitch=0.5)
    for u, v, w, d, h in ((62, 14, 8, 20, 4.6), (66, -13, 8, 6, 4.2), (66, -27, 7, 9, 4.4), (66, -40, 9, 6, 4.0), (-12, 74, 9, 6, 3.4), (-92, 84, 5, 9, 3.6), (30, 84, 18, 11, 4.4)):
        s.box(u - w / 2, v - d / 2, u + w / 2, v + d / 2, 0.2, h, color=(214, 208, 194), mat=CORRUGATED)
    # Hydrogen in two long tanks beside the hall
    for u in (36.8, 42.2):
        s.pipe([(u, -82, 2.8), (u, -61, 2.8)], 1.7, sides=16, color=(232, 232, 226), mat=PAINT)
        for v in (-78, -65):
            s.box(u - 1.5, v - 0.4, u + 1.5, v + 0.4, 0, 1.6, color=(158, 154, 146), mat=CONCRETE)
    for u, v in ((-100, 50), (-100, -40), (60, 60), (60, -60), (128, 40), (128, -40), (0, 96), (-60, 96), (-30, -95), (40, -95)):
        s.bar((u, v, 0), (u, v, 9), 0.16, color=GALV)
        s.lamp(u, v, 9)
    return s.finish()


def southaven(ground):
    s = Plant("grid.southaven", 1935, -16770, 0.0, ground)
    for v, tall in ((52.4, True), (-2.1, True), (-56.6, False)):
        gas_train(s, v, allen=False, tall=tall)
    s.coolers(90.5, -84, 109.5, 93.8, 10.4, 13.6, 12, 1, 5.7, color=(196, 180, 150), side=(168, 152, 126), step=1.2, fan=(176, 172, 160))
    for v in (78, 28, -26, -66):
        for k in (0, 2.6):
            s.pipe([(79 + k, v, 3.2), (79 + k, v, 1.0), (90, v, 1.0)], 0.7, sides=10, color=(206, 202, 190), mat=PAINT)
        s.box(80, v - 14, 83.4, v - 5, 0.2, 3.4, color=(198, 180, 148), mat=CORRUGATED)
    s.hall(-61, -105.4, -8.6, -88.6, 5.2, wall=(214, 200, 170), roof=(228, 212, 182), pitch=0.6, doors=(("n", -50, 4, 4), ("n", -20, 4, 4)))
    s.hall(-1.4, -105.4, 26, -88.6, 9.0, wall=(214, 200, 170), roof=(228, 212, 182), pitch=0.6, doors=(("n", 10, 4, 4.5),))
    s.tank(49, -89, 5.0, 10.2, dome=1.2, color=(222, 214, 196))
    s.tank(32, -113, 7.6, 13.4, dome=1.6, color=(222, 214, 196))
    s.tank(48.4, -113, 7.6, 13.4, dome=1.6, color=(222, 214, 196))
    s.tank(18, -85.6, 2.0, 5.6, dome=0.5, color=(214, 206, 188), sides=20)
    s.box(-75.2, -16.5, -70, -6, 0.3, 4.0, color=(206, 196, 172), mat=CORRUGATED)
    s.box(-110, -24, -102, -17.6, 0.3, 3.8, color=(214, 214, 206), mat=CORRUGATED)
    for u, v in ((-50, 60), (-50, 10), (-50, -45), (70, 60), (70, 0), (70, -60), (-30, -80), (40, -76), (-128, 34), (-100.4, -25), (-100.4, 1.5), (-62, 24), (-134, -44)):
        s.bar((u, v, 0), (u, v, 9), 0.16, color=GALV)
        s.lamp(u, v, 9)
    s.given = yard.build(s)
    return s.finish()


# Rows of solar modules beside the plant in Allen: west and east end, read from the photograph. Two modules deep, they have
# room for the 3,116 that the authority counts
ALLEN_ROWS = (
    (-8056.8, -8528.1, -7862.8, -8520.6), (-8057.5, -8535.0, -7863.6, -8527.4), (-8057.9, -8541.6, -7864.3, -8533.9), (-8058.7, -8548.2, -7903.9, -8542.1),
    (-8059.1, -8554.8, -7904.5, -8548.7), (-8059.9, -8561.4, -7904.9, -8555.3), (-8060.4, -8567.9, -7905.4, -8561.9), (-8061.2, -8574.5, -7925.8, -8569.4),
    (-8051.9, -8580.8, -7936.6, -8576.5), (-8059.1, -8587.5, -7942.9, -8583.2), (-8060.8, -8594.1, -8041.6, -8593.6),
)
LEAN, AXIS = 20.0, 1.55  # degrees and metres, usual values
POST = (118, 122, 122)
# Fence of the solar farm at the Agricenter, read from the photograph
FENCE = ((22509, -1375), (22511, -1316), (22527, -1309), (22649, -1318), (22652, -1323), (22645, -1359), (22634, -1385), (22619, -1431), (22595, -1477), (22578, -1515), (22459, -1508), (22464, -1446), (22498, -1446), (22500, -1414), (22505, -1401), (22509, -1379))


def along(row, ground, step):
    """Cuts a row into pieces of about `step` metres that follow the ground: list of (e0, n0, e1, n1, y0, y1)."""
    e0, n0, e1, n1 = row
    k = max(1, round(np.hypot(e1 - e0, n1 - n0) / step))
    e, n = np.linspace(e0, e1, k + 1), np.linspace(n0, n1, k + 1)
    y = ground(e, n)
    # Where the ground rises between two ends, both are lifted by as much
    mid = ground((e[1:] + e[:-1]) / 2, (n[1:] + n[:-1]) / 2) - (y[1:] + y[:-1]) / 2
    up = np.maximum(np.r_[mid, 0], np.r_[0, mid]).clip(0)
    y = y + up
    return [(e[q], n[q], e[q + 1], n[q + 1], y[q], y[q + 1]) for q in range(k)]


def allen_field(p, ground):
    """Fixed rows that lean south: posts for the plant's fine mesh, and the rows themselves for the page."""
    out = []
    lean = np.radians(LEAN)
    for row in ALLEN_ROWS:
        for e0, n0, e1, n1, y0, y1 in along(row, ground, 31.4):
            d = np.array([e1 - e0, n1 - n0])
            length = np.hypot(*d)
            d /= length
            south, half = np.array([d[1], -d[0]]), 0.99
            for side in (-1, 1):
                o, h = south * side * half * np.cos(lean), AXIS - side * half * np.sin(lean)
                out.append([e0 + o[0], n0 + o[1], e1 + o[0], n1 + o[1], y0 + h, y1 + h, 1.19, LEAN])
            for t in np.linspace(1.5, length - 1.5, max(2, round(length / 5))):
                q, y = np.array([e0, n0]) + d * t, y0 + (y1 - y0) * t / length - p.level
                for side in (-0.75, 0.75):
                    x, z = q[0] + south[0] * side - p.east, -(q[1] + south[1] * side - p.north)
                    p.d.beam((x, y - 0.9, z), (x, y + AXIS - side * np.tan(lean) - 0.1, z), 0.12, 0.12, up=(1, 0, 0.01), color=POST, mat=PAINT)
    return out


def agricenter(ground):
    """The solar farm on Walnut Grove Road: rows from OpenStreetMap without those that the photograph of 2025 no longer
    shows. They run north and turn with the sun; heights are usual ones."""
    from grid_osm import read

    lines, points, areas = read()
    rows = {}
    for a in areas:
        c = a["g"].centroid
        if a["tags"].get("generator:source") != "solar" or not (22440 < c.x < 22680 and -1530 < c.y < -1300) or (c.x < 22580 and c.y > -1380):
            continue
        ring = np.array(a["g"].minimum_rotated_rectangle.exterior.coords)[:3, :2]
        side = max(np.diff(ring, axis=0), key=lambda d: np.hypot(*d))
        side = side if side[1] > 0 else -side
        # The photograph has them a little further west than the map
        rows[round(c.x), round(c.y)] = (c.x - 0.8 - side[0] / 2, c.y - side[1] / 2, c.x - 0.8 + side[0] / 2, c.y + side[1] / 2)
    s = Plant("grid.agricenter", 22550, -1420, 0, float(np.median(ground([r[0] for r in rows.values()], [r[1] for r in rows.values()]))))
    put = lambda b, e, n, y0, y1, w: b.beam((e - s.east, y0 - s.level, s.north - n), (e - s.east, y1 - s.level, s.north - n), w, w, up=(1, 0, 0.01), color=POST, mat=PAINT)
    out = []
    for row in rows.values():
        for e0, n0, e1, n1, y0, y1 in along(row, ground, 40):
            y0, y1 = y0 + 1.4, y1 + 1.4
            out.append([e0, n0, e1, n1, y0, y1, 1.0, None])
            for t in np.linspace(0.02, 0.98, 5):
                y = y0 + (y1 - y0) * t
                put(s.d, e0 + (e1 - e0) * t, n0 + (n1 - n0) * t, y - 2.0, y - 0.05, 0.13)
    for (e0, n0), (e1, n1) in zip(FENCE, FENCE[1:]):
        k = max(1, round(np.hypot(e1 - e0, n1 - n0) / 3))
        e, n = np.linspace(e0, e1, k + 1), np.linspace(n0, n1, k + 1)
        y = ground(e, n)
        for i in range(k):
            put(s.d, e[i], n[i], y[i] - 0.4, y[i] + 2.1, 0.07)
            for h in (0.15, 2.05):
                s.d.beam((e[i] - s.east, y[i] + h - s.level, s.north - n[i]), (e[i + 1] - s.east, y[i + 1] + h - s.level, s.north - n[i + 1]), 0.04, 0.04, color=POST, mat=PAINT)
    # The cabinet at the gate; the house of the inverters is on the map and drawn with the city
    s.box(22501 - s.east, -1385 - s.north, 22505.5 - s.east, -1380.5 - s.north, 0.0, 2.2, color=(176, 182, 180), mat=PAINT)
    return s, out


def rect(p, u0, v0, u1, v1):
    return [(p.east + e, p.north + n) for e, n in p.f.rect(u0, v0, u1, v1)]


def places(p, rows):
    out = []
    for i, (u0, v0, u1, v1, h, name, detail) in enumerate(rows):
        out.append({"id": f"{p.name}-{i}", "name": name, "detail": detail, "basis": "observed", "ring": rect(p, u0, v0, u1, v1), "base": p.level, "top": p.level + h})
    return out


def standing(p, u0, v0, u1, v1):
    """Plans of the mapped buildings inside a rectangle of a plant: they are modelled here, so the city leaves them out."""
    import duckdb
    import pyproj
    import shapely

    from common import LOCAL_CRS, RAW, to_local

    ring = np.array(rect(p, u0, v0, u1, v1))
    lon, lat = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True).transform(ring[:, 0], ring[:, 1])
    q = f"select geometry from '{RAW}/overture/building.parquet' where bbox.xmax > {min(lon)} and bbox.xmin < {max(lon)} and bbox.ymax > {min(lat)} and bbox.ymin < {max(lat)}"
    g = shapely.transform(shapely.from_wkb([bytes(r[0]) for r in duckdb.sql(q).fetchall()]), lambda c: np.stack(to_local(c[:, 0], c[:, 1]), 1))
    area = shapely.Polygon(ring)
    return [np.array(h.exterior.coords)[:-1, :2] for k in g for h in getattr(k, "geoms", [k]) if area.contains(k.centroid)]


def build():
    from grid_ground import Ground

    g = Ground()
    level = lambda e, n: float(np.median(g(e + np.linspace(-60, 60, 9), n + np.linspace(-40, 40, 9))))
    a, s = allen(level(-7800, -8650)), southaven(level(1935, -16770))
    panels = allen_field(a, g)
    farm, more = agricenter(g)
    farm_s = "Built in April 2012 with 4,160 panels made by Sharp in Memphis, one megawatt in all. The rows turn with the sun, east in the morning and west in the evening. The photograph of 2025 shows about four fifths of them."
    field_s = "3,116 panels, just under one megawatt, running since August 2017. The gas plant beside them can make a thousand times as much."
    what_a = "Gas plant of the Tennessee Valley Authority, running since April 2018 in place of the coal plant next door. Two gas turbines and one steam turbine, about 1,100 MW at most."
    what_s = "Gas plant of the Tennessee Valley Authority in Mississippi. Three gas turbines, each with a boiler and a steam turbine of its own, about 900 MW at most."
    rows = {
        a.name: [(-64, -26, 46, 40, 34, "Allen Combined Cycle Plant", what_a), (-64, -82.5, 4.4, -51.5, 28, "Allen Combined Cycle Plant, steam turbine hall", what_a), (84, -68, 118, 78, 17, "Allen Combined Cycle Plant, cooling tower", "Sixteen fans cool the water that turns the steam back into water.")],
        farm.name: [(-93, -96, 100, 104, 3, "Solar farm at the Agricenter", farm_s)],
        s.name: [(-34, -70, 52, 93, 33, "Southaven Combined Cycle Plant", what_s), (90, -84, 110, 94, 14, "Southaven Combined Cycle Plant, cooling tower", "Twelve fans in one row.")],
    }
    near = {a.name: 700, s.name: 700, farm.name: 450}
    field = dict(id=f"{a.name}-sun", name="Solar field of the Allen plant", detail=field_s, basis="observed", ring=[(-8063, -8597), (-7940, -8589), (-7860, -8536), (-7860, -8517), (-8059, -8524)], base=a.level, top=a.level + 3)
    for p in (a, s, farm):
        at = (p.east, p.level, p.north)
        more_places = [field] if p is a else []
        save_area(p.name, [{"mesh": p.b, "at": at}, {"mesh": p.d, "at": at, "fine": True, "near": near[p.name]}], places(p, rows[p.name]) + more_places, reach=3000 if p is farm else 16000)
    # From far away a plant at night is a heap of lights; grid.py hands them to the class that draws lights as points. It
    # also has to know where the lines end on the steel of the yard
    lamps = [[round(float(v), 1) for v in (p.east + x, p.north - z, p.level + y)] for p in (a, s) for x, y, z in p.lamps]
    (RAW / "power" / "plants.json").write_text(json.dumps(dict(lamps=lamps, panels=[[None if v is None else round(float(v), 2) for v in r] for r in panels + more], **s.given)))
    save_replaced("grid", standing(a, -74, -93, 182, 125) + standing(s, -62, -122, 112, 98))
    return a, s


if __name__ == "__main__":
    build()
