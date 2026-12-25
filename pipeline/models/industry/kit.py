"""One site of industry: where it stands, what it collects, and the parts of a refinery, a terminal or a mill.

Places are metres east and north on the map, heights metres above the ground at the spot unless a name says `level`.
Three builders take the shapes: `b` what makes the outline, `m` what is seen within two or three kilometres, `d` what only
somebody on foot or in a low helicopter sees. A fourth, `f`, gets the same outline in very few faces and a little slimmer:
all sites share it as one light mesh that is there from the start, and it vanishes inside the others once they have come. When all is in place, `finish` works out how much sky every corner sees
between its neighbours and how the lamps fall on the steel, which is what gives a mass of pipes its depth by day and night.
"""
import functools
import sys
import zlib
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
for q in (HERE, HERE.parent, HERE.parent.parent):
    if str(q) not in sys.path:
        sys.path.insert(0, str(q))

from arch import ccw, gable, grow, walls  # noqa: E402
from common import RAW  # noqa: E402
from mesh_format import BRICK, CLADDING, CONCRETE, CORRUGATED, GLASS, MATTE, METAL, PAINT, OFFICE, WITH_POWER, MeshBuilder  # noqa: E402
from shapes import bars, boxes, capsules, offset, pipe, quads, shell, tubes  # noqa: E402

GAUGE = 56.092  # height of the scene's zero, the river gauge's, in NAVD88

ALU, OLD_ALU, SILVER, WHITE = (176, 179, 179), (156, 157, 152), (190, 192, 190), (219, 220, 214)
STEEL, GALV, DARK, RUST = (112, 118, 121), (152, 157, 158), (58, 60, 62), (118, 78, 58)
CONC, OLD_CONC, YELLOW, GRATE = (172, 167, 156), (150, 146, 136), (196, 158, 58), (122, 126, 127)
CREAM, TAN, SHEET, ROOF = (212, 206, 190), (196, 180, 152), (178, 182, 182), (206, 206, 200)


@functools.lru_cache(maxsize=8)
def _terrain(e, n):
    """Ground round a kilometre square, from the 4 m map."""
    with rasterio.open(RAW / "ground/r1_4m.tif") as r:
        w = from_bounds(e - 1300, n - 1300, e + 2300, n + 2300, r.transform).round_offsets().round_lengths()
        z = r.read(1, window=w, boundless=True, fill_value=np.nan).astype(float)
        t = r.window_transform(w)
    if not np.isfinite(z).any():  # beyond the city's map: the coarse one of the whole region
        with rasterio.open(RAW / "ground/r2_30m.tif") as r:
            w = from_bounds(e - 1300, n - 1300, e + 2300, n + 2300, r.transform).round_offsets().round_lengths()
            z, t = r.read(1, window=w, boundless=True, fill_value=np.nan).astype(float), r.window_transform(w)
    return np.where(np.isfinite(z), z, np.nanmedian(z)) - GAUGE, t


def level(e, n):
    """Height of the ground in the scene at places given as numbers or arrays."""
    e, n = np.broadcast_arrays(np.asarray(e, float), np.asarray(n, float))
    ke, kn = np.floor(e / 1000) * 1000, np.floor(n / 1000) * 1000
    out = np.zeros(e.shape)
    for a, c in {(float(x), float(y)) for x, y in zip(ke.ravel(), kn.ravel())}:
        k = (ke == a) & (kn == c)
        z, t = _terrain(a, c)
        x, y = (e[k] - t.c) / t.a - 0.5, (n[k] - t.f) / t.e - 0.5
        i, j = np.clip(np.floor(x).astype(int), 0, z.shape[1] - 2), np.clip(np.floor(y).astype(int), 0, z.shape[0] - 2)
        u, v = np.clip(x - i, 0, 1), np.clip(y - j, 0, 1)
        out[k] = (z[j, i] * (1 - u) + z[j, i + 1] * u) * (1 - v) + (z[j + 1, i] * (1 - u) + z[j + 1, i + 1] * u) * v
    return out if out.ndim else float(out)


def sheets(b, ring, y0, y1, color, bay=8.5, seed=0, mat=CORRUGATED):
    """Walls of sheet metal. Every bay and every length of sheet has aged a little differently, and mud splashes the lowest:
    without that a wall of a hundred metres looks like cardboard."""
    r = np.asarray(ccw(ring), float)
    c, rnd = np.asarray(color, float), np.random.default_rng(zlib.crc32(repr((np.round(r, 1).tolist(), seed)).encode()))
    rows = 1 if y1 - y0 < 5 else 2 if y1 - y0 < 18 else 3 if y1 - y0 < 30 else 4
    for p, q in zip(r, np.roll(r, -1, 0)):
        L = float(np.linalg.norm(q - p))
        if L < 0.2:
            continue
        k, d = max(1, int(round(L / bay))), (q - p) / L
        s, y = np.linspace(0, L, k + 1), np.linspace(y0, y1, rows + 1)
        i, j = (v.ravel() for v in np.meshgrid(np.arange(k), np.arange(rows), indexing="ij"))
        S, Y = np.stack([s[i], s[i + 1], s[i + 1], s[i]], 1), np.stack([y[j], y[j], y[j + 1], y[j + 1]], 1)
        P_ = np.stack([p[0] + d[0] * S, Y, -(p[1] + d[1] * S)], -1).reshape(-1, 3)
        tone = 1 + rnd.normal(0, 0.028, k)[i] + rnd.normal(0, 0.012, k * rows)
        tone = np.repeat(tone[:, None], 4, 1) * np.where(Y < y0 + 0.1, 0.90, np.where(Y > y1 - 0.1, 0.97, 1.0))
        n = np.tile((d[1], 0.0, d[0]), (len(P_), 1))
        t = np.arange(len(i))[:, None] * 4
        b.add(P_, n, np.concatenate([t + (0, 1, 2), t + (0, 2, 3)]), color=np.clip(c * tone.reshape(-1, 1), 0, 255), mat=mat, uv=np.stack([S, Y - y0], -1).reshape(-1, 2))


def circle(e, n, r, k=24):
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    return [(e + r * np.cos(t), n + r * np.sin(t)) for t in a]


class Works:
    def __init__(self, name, east, north, mid=2600.0, fine=650.0):
        self.name, self.o, self.near = name, np.array([east, north], float), (mid, fine)
        self.b, self.m, self.d, self.f = (MeshBuilder(name + s) for s in ("", ".mid", ".fine", ".far"))
        self.lamps, self.mass, self.places, self.plans = [], [], [], []
        self.rng = np.random.default_rng(zlib.crc32(name.encode()))
        self.floor = float(level(east, north))
        for b in (self.b, self.m, self.d, self.f):
            b.ground = self.floor

    # Places -----------------------------------------------------------------------------------------
    def p(self, e, n, y):
        """Points for the builders, y a height in the scene."""
        e, n, y = np.broadcast_arrays(np.asarray(e, float), np.asarray(n, float), np.asarray(y, float))
        return np.stack([e - self.o[0], y, self.o[1] - n], -1)

    def here(self, ring):
        return [(e - self.o[0], n - self.o[1]) for e, n in ring]

    def lamp(self, e, n, y, tint="led", cd=420.0):
        self.lamps.append((float(e), float(y), float(n), tint, float(cd)))

    def block(self, shape, top, share=1.0):
        """Remembers a mass that keeps the sky from its neighbours. top: height in the scene; share: how solid it is.
        A solid one also takes the place of the plain building the city data has there."""
        self.mass.append((shape, float(top), share))
        if share >= 0.7 and shape.area > 12 and shape.geom_type == "Polygon":
            self.plans.append([(round(e, 1), round(n, 1)) for e, n in shapely.Polygon(shape.exterior).simplify(0.6).exterior.coords[:-1]])

    def place(self, id, name, detail, basis, ring, top, base=None):
        base = float(np.mean([level(e, n) for e, n in ring])) - 1 if base is None else base
        self.places.append({"id": id, "name": name, "detail": detail, "basis": basis, "ring": [tuple(q) for q in ring], "base": base, "top": top})

    # Small parts ------------------------------------------------------------------------------------
    def rails(self, pts, b=None, color=YELLOW, post=2.6, h=1.07, mid=True):
        """Handrail along points (east, north, height in the scene)."""
        q = np.asarray(pts, float)
        A, C = [], []
        for a, c in zip(q, q[1:]):
            for k in (0.5, 1.0) if mid else (1.0,):
                A.append(a + (0, 0, h * k)), C.append(c + (0, 0, h * k))
            n = max(1, int(round(np.linalg.norm((c - a)[:2]) / post)))
            for k in range(n):
                s = a + (c - a) * k / n
                A.append(s), C.append(s + (0, 0, h))
        A, C = np.array(A), np.array(C)
        tubes(b or self.d, self.p(*A.T), self.p(*C.T), 0.035, sides=3, color=color, mat=PAINT)

    def ladder(self, e, n, out, y0, y1, color=GALV):
        """Ladder with a cage of upright bars; out: direction (east, north) away from what it hangs on."""
        o = np.asarray(out, float)
        t = np.array([-o[1], o[0]])
        A, C = [], []
        for s, k in ((-0.24, 0.0), (0.24, 0.0), (-0.32, 0.6), (0.32, 0.6)):
            q = np.array([e, n]) + t * s + o * k
            lo = y0 if k == 0 else y0 + 2.3
            if lo < y1:
                A.append((*q, lo)), C.append((*q, y1 + 1.0))
        ring = [np.array([e, n]) + t * s + o * k for s, k in ((-0.24, 0.0), (-0.32, 0.6), (0.32, 0.6), (0.24, 0.0))]
        for y in np.arange(y0 + 2.3, y1 + 1.1, 2.8):
            for a, c in zip(ring, ring[1:]):
                A.append((*a, y)), C.append((*c, y))
        A, C = np.array(A), np.array(C)
        tubes(self.d, self.p(*A.T), self.p(*C.T), 0.03, sides=3, color=color, mat=PAINT)

    def deck(self, e, n, y, r0, r1, a0=0.0, a1=2 * np.pi, b=None, color=GRATE, rail=True, rail_color=YELLOW, lamps=0, tint="led", cd=420.0):
        """Ring platform round something upright, angles counter-clockwise from east, y in the scene."""
        k = max(5, int(np.ceil((a1 - a0) / (2 * np.pi) * (12 if r1 < 2.4 else 16 if r1 < 5 else 24))))
        a = np.linspace(a0, a1, k + 1)
        i, o = (np.stack([e + r * np.cos(a), n + r * np.sin(a)], 1) for r in (r0, r1))
        for lo, turn in ((0.0, False), (-0.16, True)):
            q = np.stack([self.p(*i[:-1].T, y + lo), self.p(*o[:-1].T, y + lo), self.p(*o[1:].T, y + lo), self.p(*i[1:].T, y + lo)], 1)
            quads(b or self.b, q[:, ::-1] if turn else q, color=color, ao=0.62 if turn else 1.0)
        quads(b or self.b, np.stack([self.p(*o[:-1].T, y - 0.16), self.p(*o[1:].T, y - 0.16), self.p(*o[1:].T, y), self.p(*o[:-1].T, y)], 1), color=color)
        if rail:
            t = np.linspace(a0, a1, k // 2 + 1 if k > 7 else k + 1)
            ring = [(*q, y) for q in np.stack([e + (r1 - 0.05) * np.cos(t), n + (r1 - 0.05) * np.sin(t)], 1)]
            self.rails(ring, color=rail_color, post=9, mid=False)
        for t in np.linspace(a0, a1, lamps, endpoint=False) + 0.4:
            self.lamp(e + (r1 + 0.1) * np.cos(t), n + (r1 + 0.1) * np.sin(t), y + 2.4, tint, cd)

    def stairs(self, e, n, along, y0, y1, w=1.1, run=4.6, b=None, color=GALV, lamps=True):
        """Open zig-zag stair tower round (e, n); along: direction of its flights as (east, north)."""
        b = b or self.m
        t = np.asarray(along, float) / np.linalg.norm(along)
        s = np.array([-t[1], t[0]])
        k = max(1, int(round((y1 - y0) / 3.6)))
        rise = (y1 - y0) / k
        at = lambda a, c: np.array([e, n]) + t * a + s * c
        posts = [at(a * (run / 2 + 0.9), c * w * 1.1) for a in (-1, 1) for c in (-1, 1)]
        bars(b, [self.p(*q, y0) for q in posts], [self.p(*q, y1 + 1.1) for q in posts], 0.16, color=color)
        Q, A, C = [], [], []
        for i in range(k):
            d, c = (1, 0.55 * w) if i % 2 else (-1, -0.55 * w)
            lo, hi = y0 + i * rise, y0 + (i + 1) * rise
            a0, a1 = -d * run / 2, d * run / 2
            f = [self.p(*at(a0, c - w / 2), lo), self.p(*at(a0, c + w / 2), lo), self.p(*at(a1, c + w / 2), hi), self.p(*at(a1, c - w / 2), hi)]
            Q.append(f)
            x = d * (run / 2 + 0.45)
            Q.append([self.p(*at(x - 0.5, -w * 1.1), hi), self.p(*at(x + 0.5, -w * 1.1), hi), self.p(*at(x + 0.5, w * 1.1), hi), self.p(*at(x - 0.5, w * 1.1), hi)])
            for z in (c - w / 2, c + w / 2):
                A.append((*at(a0, z), lo + 1.0)), C.append((*at(a1, z), hi + 1.0))
            for z in (-w * 1.1, w * 1.1):
                A.append((*at(-run / 2 - 0.9, z), hi + 1.0)), C.append((*at(run / 2 + 0.9, z), hi + 1.0))
            if lamps and i % 2 == 0:
                self.lamp(*at(x, 0), hi + 2.4, cd=260)
        quads(b, Q, color=GRATE, both=True, ao=0.8)
        A, C = np.array(A), np.array(C)
        tubes(self.d, self.p(*A.T), self.p(*C.T), 0.04, sides=3, color=YELLOW, mat=PAINT)

    # Round things -----------------------------------------------------------------------------------
    def column(self, e, n, r, top, foot=2.6, color=ALU, decks=None, over=True, to=None, base=None, neck=None, tint=None):
        """Process column: skirt, jacketed shell, domed head, ring platforms joined by a ladder, and the overhead line that
        comes down its side. neck: (height, radius) above which it is slimmer. to: where the overhead line heads for."""
        g = self.rng
        y0 = float(level(e, n)) if base is None else base
        sides = 9 if r < 0.8 else 12 if r < 1.7 else 16 if r < 3 else 22
        at = self.p(e, n, 0)
        shell(self.b, at, [(r * 1.03, y0 - 0.5), (r * 1.03, y0 + foot)], sides, color=tuple(k * 0.72 for k in color), mat=PAINT)
        r1 = neck[1] if neck else r
        head = 0.5 * r1
        prof = [(r, y) for y in np.linspace(y0 + foot, y0 + (neck[0] if neck else top - head), max(2, int((neck[0] if neck else top) / 5.6)))]
        if neck:
            prof += [(r1, y) for y in np.linspace(y0 + neck[0] + abs(r - r1) * 1.1, y0 + top - head, max(2, int((top - neck[0]) / 5.6)))]
        prof += [(r1 * np.cos(t), y0 + top - head + head * np.sin(t)) for t in (0.5, 1.05)] + [(0.02, y0 + top)]
        shell(self.b, at, prof, sides, color=color, stain=0.05, seed=int(g.integers(1e6)))
        self.block(shapely.Point(e, n).buffer(r), y0 + top)
        if top > 22 and r > 0.8:
            q = (neck[1] if neck else r) - 0.25
            shell(self.f, at, [(r - 0.25, y0), (r - 0.25, y0 + (neck[0] if neck else top - head)), (q, y0 + top - head), (0.05, y0 + top - 0.5)], 7, color=color, mat=PAINT)
        side = np.arctan2(to[1] - n, to[0] - e) if to else g.uniform(0, 2 * np.pi)
        if over and top > 12:
            q = float(np.clip(r1 * 0.17, 0.12, 0.42))
            c, s = np.cos(side), np.sin(side)
            far = r + q + 0.35
            low = max(5.5, min(top * 0.35, 14))
            pts = [(0, top - 0.1), (0, top + 1.0 + q), (far, top + 1.0 + q), (far, low), (far + 3 + r, low)]
            pipe(self.b, [self.p(e + c * a, n + s * a, y0 + y) for a, y in pts], q, color=[SILVER, OLD_ALU, ALU][int(g.integers(3))], sides=6)
            for k in range(int(g.integers(1, 4))):
                t, q = side + (k + 1) * 0.42, float(g.uniform(0.07, 0.2))
                c, s, h = np.cos(t), np.sin(t), top * g.uniform(0.4, 0.95)
                pipe(self.m, [self.p(e + c * a, n + s * a, y0 + y) for a, y in [(r - 0.1, h), (r + q + 0.3, h), (r + q + 0.3, 3.5), (r + 2.5, 3.5)]], q, color=SILVER, sides=5)
        if decks is None:
            decks = list(np.arange(top - 1.6 - head * 0.5, 7, -g.uniform(7.5, 10.5)))
        lad, last = side + np.pi * g.uniform(0.8, 1.2), y0
        for k, h in enumerate(sorted(decks)):
            rr = r1 if neck and h > neck[0] else r
            wide = 1.15 if rr < 3 else 1.4
            span = 2 * np.pi if h > top - 5 and g.random() < 0.6 else g.uniform(2.6, 5.0)
            self.deck(e, n, y0 + h, rr + 0.05, rr + wide, lad - span * 0.5, lad + span * 0.5, lamps=2 if span > 4 or rr > 2.4 else 1, tint=tint or ("sodium" if g.random() < 0.34 else "led"), cd=float(g.choice([220, 320, 460])))
            u = lad + (0.5 if k % 2 else -0.5) * min(span * 0.5, 2.2 / (rr + 0.6))
            self.ladder(e + (r + 0.35) * np.cos(u), n + (r + 0.35) * np.sin(u), (np.cos(u), np.sin(u)), last, y0 + h)
            last = y0 + h

    def stack(self, e, n, r, top, base=None, foot=0.0, color=OLD_ALU, r1=None, decks=(0.55, 0.93), mouth=True, bands=(), rings=5.5, mat=PAINT, tint="sodium"):
        """Chimney of steel or concrete, seen from below as well as from the air. r1: radius at the top. bands: painted
        stripes as (from, to, colour) shares of the height."""
        y0 = float(level(e, n)) if base is None else base
        r1 = r if r1 is None else r1
        at = self.p(e, n, 0)
        ys = np.linspace(foot, top, max(4, int(top / 5)))
        rad = lambda y: r + (r1 - r) * (y - foot) / max(top - foot, 1)
        sides = 14 if r < 1.4 else 20 if r < 3 else 28
        cuts = sorted({0.0, 1.0, *[x for q in bands for x in q[:2]]})
        for a, c in zip(cuts, cuts[1:]):
            col = next((q[2] for q in bands if q[0] <= a and q[1] >= c), color)
            y = [k for k in ys if foot + (top - foot) * a < k < foot + (top - foot) * c]
            shell(self.b, at, [(rad(k), y0 + k - (0.6 if k == 0 else 0)) for k in [foot + (top - foot) * a, *y, foot + (top - foot) * c]], sides, color=col, mat=mat, stain=0.05, seed=int(top * 10))
        if mouth:
            shell(self.b, at, [(r1 + 0.12, y0 + top - 0.6), (r1 + 0.12, y0 + top), (r1 - 0.15, y0 + top), (r1 - 0.15, y0 + top - 2.5), (0.02, y0 + top - 2.5)], sides, color=(66, 62, 58), mat=PAINT, ao=0.7, smooth=False)
        if rings:
            for h in np.arange(foot + rings, top - 1, rings):
                q = rad(h)
                shell(self.m, at, [(q + 0.16, y0 + h - 0.1), (q + 0.16, y0 + h + 0.1), (q, y0 + h + 0.12)], sides, color=color, mat=mat, smooth=False)
        for k in decks:
            h = foot + (top - foot) * k
            self.deck(e, n, y0 + h, rad(h) + 0.05, rad(h) + 1.4, lamps=3, tint=tint)
        a = 0.7
        q = rad(foot) + 0.3
        self.ladder(e + q * np.cos(a), n + q * np.sin(a), (np.cos(a), np.sin(a)), y0 + foot, y0 + top - 1.5)
        self.block(shapely.Point(e, n).buffer(r), y0 + top)
        shell(self.f, at, [(r - 0.2, y0 + foot), (r1 - 0.2, y0 + top - 0.4)], 8, color=color, mat=PAINT)

    def tank(self, e, n, r, wall, roof="cone", rise=None, float_=None, color=WHITE, top_color=None, stair=None, base=None, lamps=1, inner=(112, 92, 78), stain=0.035, girder=True):
        """Storage tank. roof: cone, dome (aluminium), open (a roof that floats on the oil at height float_) or flat.
        stair: where the stair ends (angle), None for anywhere, False for a tank without one."""
        y0 = float(level(e, n)) if base is None else base
        at = self.p(e, n, 0)
        g = np.random.default_rng(int(abs(e * 10) + abs(n * 7)))
        sides = 16 if r < 4 else 24 if r < 9 else 36 if r < 16 else 48
        shade = lambda c, k: tuple(np.clip(np.array(c, float) * k, 0, 255))
        shell(self.b, at, [(r, y0 - 0.6), (r, y0 + wall * 0.3), (r, y0 + wall)], sides, color=color, mat=PAINT, stain=stain, seed=int(g.integers(1e6)))
        if r > 5:
            shell(self.m, at, [(r + 0.6, y0 - 0.3), (r, y0 + 0.35)], sides, color=CONC, mat=CONCRETE)
        cap = top_color or shade(color, 0.97)
        disc = shapely.Point(e, n).buffer(r)
        y1 = y0
        if roof == "open":
            y1 = y0 + (float_ if float_ is not None else wall * 0.5)
            shell(self.b, at, [(r - 0.03, y0 + wall), (r - 0.03, y1)], sides, color=inner, mat=PAINT, stain=0.12, seed=int(g.integers(1e6)))
            shell(self.b, at, [(r - 0.03, y1), (r - 0.03, y1 + 0.02), (r - 0.35, y1 + 0.55), (r - 0.4, y1 + 0.62), (r * 0.82, y1 + 0.5), (r * 0.8, y1 + 0.2), (0.02, y1 + 0.3)], sides, color=cap, mat=PAINT, stain=0.06, seed=int(g.integers(1e6)))
            if girder:
                shell(self.b, at, [(r, y0 + wall - 1.05), (r + 0.75, y0 + wall - 1.0), (r + 0.75, y0 + wall - 0.9), (r, y0 + wall - 0.88)], sides, color=color, mat=PAINT, smooth=False)
            self.block(disc.difference(shapely.Point(e, n).buffer(r - 0.8)), y0 + wall)
            self.block(shapely.Point(e, n).buffer(r - 0.8), y1)
            ts = stair if stair is not None else g.uniform(0, 2 * np.pi)
            c, s = np.cos(ts + 0.16), np.sin(ts + 0.16)
            A, C = [], []
            for w in (-0.45, 0.45):
                lo, hi = (e - s * w + c * r * 0.12, n + c * w + s * r * 0.12, y1 + 0.5), (e - s * w + c * (r - 0.2), n + c * w + s * (r - 0.2), y0 + wall + 0.3)
                A.append(lo), C.append(hi)
            A, C = np.array(A), np.array(C)
            bars(self.m, self.p(*A.T), self.p(*C.T), 0.12, 0.7, color=GALV)
            quads(self.m, [[self.p(*A[0]), self.p(*A[1]), self.p(*C[1]), self.p(*C[0])]], color=GRATE, both=True)
            k = max(5, int(r * 1.1))
            leg = np.array([(e + r * q * np.cos(t), n + r * q * np.sin(t)) for q, m in ((0.9, k), (0.55, k // 2)) for t in np.linspace(0, 2 * np.pi, m, endpoint=False)])
            tubes(self.d, self.p(*leg.T, y1 + 0.3), self.p(*leg.T, y1 + 1.2), 0.06, sides=4, color=STEEL, mat=PAINT)
        elif roof == "dome":
            h = rise or r * 0.28
            R = (r * r + h * h) / (2 * h)
            f = lambda q: y0 + wall + 0.35 + h - R + np.sqrt(np.maximum(R * R - q * q, 0))
            shell(self.b, at, [(r, y0 + wall), (r + 0.25, y0 + wall + 0.1), (r + 0.25, y0 + wall + 0.35), (r, y0 + wall + 0.35)], sides, color=color, mat=PAINT, smooth=False)
            rows, T, N = 6, [], []
            ring = lambda i: [(r * i / rows * np.cos(t), r * i / rows * np.sin(t)) for t in np.linspace(0, 2 * np.pi, max(1, 6 * i), endpoint=False) + (0.1 if i else 0)]
            for i in range(1, rows + 1):
                a, c = ring(i - 1), ring(i)
                for j in range(6):
                    for k in range(i):
                        p, q = c[(j * i + k) % len(c)], c[(j * i + k + 1) % len(c)]
                        T.append((p, q, a[(j * (i - 1) + k) % len(a)]))
                        if k < i - 1:
                            T.append((q, a[(j * (i - 1) + k + 1) % len(a)], a[(j * (i - 1) + k) % len(a)]))
            T = np.array(T)
            V = self.p(e + T[..., 0], n + T[..., 1], f(np.hypot(T[..., 0], T[..., 1]))).reshape(-1, 3)
            tri = np.arange(len(V)).reshape(-1, 3)
            w = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]])
            tri[w[:, 1] < 0] = tri[w[:, 1] < 0][:, ::-1]
            w = np.where((w[:, 1] < 0)[:, None], -w, w)
            tone = np.repeat(g.uniform(0.9, 1.04, len(tri)), 3)[:, None]
            self.b.add(V, np.repeat(w / np.linalg.norm(w, axis=1, keepdims=True), 3, 0), tri, color=np.array((182, 188, 190)) * tone, mat=CLADDING)
            self.block(disc, y0 + wall)
        else:
            h = (r * 0.055 if rise is None else rise) if roof == "cone" else 0.08
            shell(self.b, at, [(r + 0.06, y0 + wall), (r * 0.5, y0 + wall + h * 0.53), (0.02, y0 + wall + h)], sides, color=cap, mat=PAINT, stain=0.03, seed=int(g.integers(1e6)))
            for t, q in ((0.8, 0.0), (2.4, 0.72))[: 1 if r < 6 else 2]:
                c = self.p(e + q * r * np.cos(t), n + q * r * np.sin(t), 0)
                y = y0 + wall + h * (1 - q)
                shell(self.m, c, [(0.28, y - 0.1), (0.45, y + 0.6), (0.02, y + 0.85)], 6, color=cap, mat=PAINT)
            self.block(disc, y0 + wall)
        high = y1 if roof == "open" else y0 + wall + (rise or 0) - 0.4
        shell(self.f, at, [(r - 0.3, y0), (r - 0.3, y0 + wall - 0.4)], 14, color=color, mat=PAINT)
        shell(self.f, at, [(r - 0.3, min(high, y0 + wall - 0.4)), (0.05, high)], 14, color=cap, mat=PAINT)
        if stair is False:
            return
        # A stair winds up the shell to a small landing at the rim.
        a0 = (stair if stair is not None else g.uniform(0, 2 * np.pi)) if roof != "open" else ts
        turn = wall / 0.86 / (r + 0.45)
        k = max(5, int(np.ceil(turn / 0.24)))
        t = a0 - np.linspace(turn, 0, k + 1)
        y = np.linspace(y0 + 0.2, y0 + wall, k + 1)
        i, o = (np.stack([e + q * np.cos(t), n + q * np.sin(t), y], 1) for q in (r + 0.06, r + 0.86))
        dark = shade(color, 0.72)
        quads(self.m, np.stack([self.p(*i[:-1].T), self.p(*o[:-1].T), self.p(*o[1:].T), self.p(*i[1:].T)], 1), color=dark, both=True, ao=0.8)
        w = o.copy()
        w[:, 2] -= 0.28
        quads(self.m, np.stack([self.p(*w[:-1].T), self.p(*w[1:].T), self.p(*o[1:].T), self.p(*o[:-1].T)], 1), color=dark, both=True)
        self.rails(o, color=GALV, post=2.4, mid=False)
        self.deck(e, n, y0 + wall + 0.1, r - 0.1, r + 1.0, a0 - 0.02, a0 + 1.7 / r + 0.05, b=self.m, color=dark, rail_color=GALV)
        b0 = np.linspace(a0 - 0.9 * min(1, 6 / r), a0 + 1.3 * min(1, 9 / r), 6)
        self.rails([(e + (r - 0.15) * np.cos(q), n + (r - 0.15) * np.sin(q), y0 + wall) for q in b0], color=GALV, mid=False)
        if lamps:
            self.lamp(e + (r + 1.0) * np.cos(a0), n + (r + 1.0) * np.sin(a0), y0 + wall + 2.6, "led" if g.random() < 0.7 else "sodium", 380)
            self.lamp(e + (r + 1.2) * np.cos(a0 - turn), n + (r + 1.2) * np.sin(a0 - turn), y0 + 3.0, "led", 260)

    def sphere(self, e, n, r, top, color=WHITE):
        """Ball for gas under pressure on legs with crossed rods."""
        y0 = float(level(e, n))
        c = y0 + top - r
        at = self.p(e, n, 0)
        shell(self.b, at, [(max(0.02, r * np.cos(t)), c + r * np.sin(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, 17)], 32, color=color, mat=PAINT, stain=0.02)
        k = 10
        a = np.linspace(0, 2 * np.pi, k, endpoint=False)
        x, y = e + r * 1.0 * np.cos(a), n + r * 1.0 * np.sin(a)
        tubes(self.b, self.p(x, y, y0 - 0.4), self.p(x, y, c + r * 0.12), 0.42, sides=8, color=color, mat=PAINT)
        lo, hi = self.p(x, y, y0 + 0.8), self.p(x, y, c - r * 0.25)
        for s in (1, -1):
            tubes(self.m, lo, np.roll(hi, s, 0), 0.07, sides=4, color=GALV, mat=PAINT)
        self.deck(e, n, y0 + top + 0.15, 0.1, 2.0, color=GALV, lamps=2)
        # The stair climbs round the ball.
        t = np.linspace(0, 2.4, 13)
        h = np.linspace(y0 + 0.2, y0 + top + 0.1, 13)
        q = np.sqrt(np.maximum(r * r - (h - c) ** 2, 1.5)) * np.where(h < c, 0, 1) + np.where(h < c, r, 0) + 0.3
        i, o = (np.stack([e + (q + w) * np.cos(t), n + (q + w) * np.sin(t), h], 1) for w in (0, 0.8))
        quads(self.m, np.stack([self.p(*i[:-1].T), self.p(*o[:-1].T), self.p(*o[1:].T), self.p(*i[1:].T)], 1), color=GRATE, both=True)
        self.rails(o, color=GALV, mid=False)
        self.block(shapely.Point(e, n).buffer(r), y0 + top, 0.7)
        shell(self.f, at, [(max(0.02, (r - 0.3) * np.cos(t)), c + (r - 0.3) * np.sin(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, 7)], 12, color=color, mat=PAINT)
        for w in (0.0, 1.2, 2.4):
            i = int(w * 5)
            self.lamp(*o[min(i, 12)][:2], o[min(i, 12)][2] + 2.2, cd=300)

    def drums(self, E, N, length, r, heading, up_, b=None, color=SILVER, mat=PAINT, saddles=True, sides=12):
        """Horizontal vessels with round ends side by side: middles (E, N), heading in degrees clockwise from north, middle
        of the drum `up_` metres above the ground."""
        E, N = np.atleast_1d(np.asarray(E, float)), np.atleast_1d(np.asarray(N, float))
        n = len(E)
        length, r, h, up_ = (np.broadcast_to(np.asarray(v, float), (n,)) for v in (length, r, np.radians(heading), up_))
        y0 = level(E, N)
        d = np.stack([np.sin(h), np.cos(h)], 1)
        b = b or self.b
        half = (length / 2 - r * 0.5)[:, None]
        c = np.stack([E, N], 1)
        A, C = c - d * half, c + d * half
        y = y0 + up_
        tubes(b, self.p(*A.T, y), self.p(*C.T, y), r, sides=sides, color=color, mat=mat)
        for q, s in ((A, -1), (C, 1)):
            last, rr = q, r
            for w, k in ((0.28, 0.82), (0.44, 0.5), (0.5, 0.03)):
                nxt = q + d * s * (r * w)[:, None]
                tubes(b, self.p(*last.T, y), self.p(*nxt.T, y), rr, sides=sides, color=color, mat=mat, r1=r * k)
                last, rr = nxt, r * k
        if saddles:
            M = np.concatenate([c - d * half * 0.6, c + d * half * 0.6])
            hh = np.concatenate([up_ - r * 0.6] * 2)
            g0 = np.concatenate([y0] * 2)
            boxes(b, self.p(*M.T, g0 + hh / 2), np.stack([np.concatenate([r * 1.5] * 2), hh, np.full(2 * n, 0.45)], 1), heading=np.concatenate([h] * 2), color=CONC, mat=CONCRETE)
        for i in range(n):
            self.block(shapely.LineString([A[i], C[i]]).buffer(r[i], cap_style="flat"), y[i] + r[i])

    # Steelwork --------------------------------------------------------------------------------------
    def rack(self, line, width, tiers, fill=0.8, step=6.0, lamps=24.0, trays=1, color=STEEL, big=0.5, drops=0.5, tint=None):
        """Pipe bridge along (east, north) points; tiers: its floors in metres above the ground. big: radius of the largest pipe."""
        g = self.rng
        line = np.asarray(line, float)
        gr = level(line[:, 0], line[:, 1])
        seg = np.linalg.norm(np.diff(line, axis=0), axis=1)
        spots = []  # centre, left normal, ground
        for a, c, L, ga, gc in zip(line, line[1:], seg, gr, gr[1:]):
            k = max(1, int(round(L / step)))
            d = (c - a) / L
            for i in range(k + (c is line[-1] or np.allclose(c, line[-1]))):
                spots.append((*(a + d * L * i / k), -d[1], d[0], ga + (gc - ga) * i / k))
        q = np.array(spots)
        side = lambda s: q[:, :2] + q[:, 2:4] * s * width / 2
        top = tiers[-1]
        for s in (-1, 1):
            x = side(s)
            tubes(self.b, self.p(*x.T, q[:, 4] - 0.4), self.p(*x.T, q[:, 4] + top), 0.17, sides=4, color=color, mat=PAINT)
            for h in tiers:
                o = offset(line, s * width / 2)
                bars(self.b, self.p(*o[:-1].T, gr[:-1] + h - 0.3), self.p(*o[1:].T, gr[1:] + h - 0.3), 0.2, 0.36, color=color)
        for h in tiers:
            bars(self.b, self.p(*side(-1).T, q[:, 4] + h - 0.12), self.p(*side(1).T, q[:, 4] + h - 0.12), 0.2, 0.3, color=color)
        k = np.arange(0, len(q) - 1, 4)
        for s in (-1, 1):
            x = side(s)
            bars(self.m, self.p(*x[k].T, q[k, 4]), self.p(*x[k + 1].T, q[k + 1, 4] + tiers[0] - 0.3), 0.14, color=color)
        # Vertices every four bents, so that lamps leave pools of light on the pipes.
        fine = [line[0]]
        for a, c, L in zip(line, line[1:], seg):
            m = max(1, int(round(L / (4 * step))))
            fine += [a + (c - a) * (i + 1) / m for i in range(m)]
        fine = np.array(fine)
        gf = level(fine[:, 0], fine[:, 1])
        shades = np.array([(190, 192, 190), (176, 179, 178), (160, 162, 158), (206, 206, 200), (138, 142, 142), (120, 92, 74), (150, 146, 136)], float)
        odds = np.array([0.32, 0.24, 0.16, 0.1, 0.09, 0.05, 0.04])
        for h in tiers:
            t = -width / 2 + 0.35
            while t < width / 2 - 0.3:
                r = float(g.choice([0.06, 0.09, 0.13, 0.18, 0.25, 0.34, big], p=[0.08, 0.17, 0.24, 0.22, 0.16, 0.09, 0.04]))
                t += r
                if t + r > width / 2 - 0.2:
                    break
                if g.random() < fill:
                    a, c = 0, len(fine)
                    if g.random() < 0.3 and len(fine) > 4:
                        cut = int(g.integers(1, len(fine) - 1))
                        a, c = (0, cut + 1) if g.random() < 0.5 else (cut, len(fine))
                    o = offset(fine, t)[a:c]
                    pts = self.p(*o.T, gf[a:c] + h + 0.04 + r)
                    self.b.tube(pts, r, sides=4 if r < 0.14 else 5 if r < 0.3 else 6, caps=False, color=shades[g.choice(7, p=odds)], mat=METAL if g.random() < 0.3 else PAINT)
                t += r + float(g.uniform(0.1, 0.34))
        if trays:
            for i in range(trays):
                o = offset(line, width / 2 - 0.45 - 0.75 * i)
                bars(self.m, self.p(*o[:-1].T, gr[:-1] + top + 1.15), self.p(*o[1:].T, gr[1:] + top + 1.15), 0.6, 0.12, color=GALV)
        # Branches that leave the bridge and dive to the machines beside it.
        for i in range(int(len(q) * drops)):
            s, k, r = (1 if g.random() < 0.5 else -1), int(g.integers(0, len(q))), float(g.uniform(0.07, 0.2))
            h, reach = tiers[int(g.integers(len(tiers)))] + r + 0.5, g.uniform(1.0, 4.5)
            c, w, y = q[k, :2] + g.uniform(-2, 2) * np.array([q[k, 3], -q[k, 2]]), q[k, 2:4] * s, q[k, 4]
            far = c + w * (width / 2 + reach)
            pipe(self.m, [self.p(*(c + w * width * 0.2), y + h), self.p(*far, y + h), self.p(*far, y + 0.8)], r, color=SILVER, sides=5)
        n = max(1, int(round(seg.sum() / lamps)))
        for i in range(n):
            k = min(len(q) - 1, int((i + 0.5) * len(q) / n))
            s = 1 if i % 2 else -1
            c = q[k, :2] + q[k, 2:4] * s * (width / 2 + 0.5)
            self.lamp(*c, q[k, 4] + top + 1.6, tint or ("sodium" if g.random() < 0.4 else "led"), float(g.choice([260, 360, 480])))
        self.block(shapely.LineString(line).buffer(width / 2, cap_style="flat"), float(gr.mean()) + top, 0.6)
        if width > 4:
            bars(self.f, self.p(*line[:-1].T, gr[:-1] + (tiers[0] + top) / 2), self.p(*line[1:].T, gr[1:] + (tiers[0] + top) / 2), width * 0.8, max(top - tiers[0], 0.8), color=(132, 136, 134))
        return self

    def frame(self, e0, n0, e1, n1, levels, bay=6.0, fill=0.7, color=STEEL, braced=True, lamps=True, stair=None, ground=None):
        """Open steel structure with grated floors at `levels` metres and drums and exchangers on them."""
        g = self.rng
        e0, e1, n0, n1 = min(e0, e1), max(e0, e1), min(n0, n1), max(n0, n1)
        y0 = float(level((e0 + e1) / 2, (n0 + n1) / 2)) if ground is None else ground
        E, N = (np.linspace(a, c, max(2, int(round((c - a) / bay)) + 1)) for a, c in ((e0, e1), (n0, n1)))
        x, z = (v.ravel() for v in np.meshgrid(E, N))
        top = levels[-1]
        bars(self.b, self.p(x, z, y0 - 0.3), self.p(x, z, y0 + top), 0.3, color=color)
        for h in levels:
            bars(self.b, self.p(e0, N, y0 + h - 0.2), self.p(e1, N, y0 + h - 0.2), 0.2, 0.36, color=color)
            bars(self.b, self.p(E, n0, y0 + h - 0.2), self.p(E, n1, y0 + h - 0.2), 0.2, 0.36, color=color)
            boxes(self.b, self.p((e0 + e1) / 2, (n0 + n1) / 2, y0 + h - 0.03), (e1 - e0, 0.06, n1 - n0), color=GRATE, floor=True, ao=0.8)
            self.rails([(e0, n0, y0 + h), (e1, n0, y0 + h), (e1, n1, y0 + h), (e0, n1, y0 + h), (e0, n0, y0 + h)], mid=False)
        if braced:
            lo = np.r_[0, levels[:-1]]
            for a, c in zip(lo, levels):
                for s in (n0, n1):
                    bars(self.b, self.p(E[0], s, y0 + a), self.p(E[1], s, y0 + c), 0.16, color=color)
                for s in (e0, e1):
                    bars(self.b, self.p(s, N[-2], y0 + a), self.p(s, N[-1], y0 + c), 0.16, color=color)
        for a, c in zip([0.0, *levels], [*levels, top + 3.4]):
            room = c - a - 0.8
            for i in range(len(E) - 1):
                for j in range(len(N) - 1):
                    if room < 1.4 or g.random() > fill * (0.55 if a == top else 1):
                        continue
                    m = np.array([(E[i] + E[i + 1]) / 2, (N[j] + N[j + 1]) / 2])
                    if g.random() < 0.6:
                        r = min(room * 0.32, g.uniform(0.35, 0.95))
                        L = min(E[1] - E[0], N[1] - N[0]) * 0.8
                        off = g.uniform(-0.8, 0.8)
                        self._drum(m, (y0 + a) + r + 0.5, r, L, g.random() < 0.5, off)
                        if r < 0.62 and room > 4 * r + 0.8:
                            self._drum(m, (y0 + a) + 3 * r + 0.8, r, L, False, off)
                    else:
                        r = min(g.uniform(0.4, 1.1), room * 0.4)
                        shell(self.b, self.p(*m, 0), [(r, y0 + a + 0.3), (r, y0 + a + room - r * 0.5), (0.02, y0 + a + room)], 9, color=[SILVER, OLD_ALU, WHITE][int(g.integers(3))], mat=PAINT)
            for s in ((e0 + 0.4, n0 + 0.4), (e1 - 0.4, n1 - 0.4), (e0 + 0.4, n1 - 0.4), (e1 - 0.4, n0 + 0.4))[: 4 if (e1 - e0) * (n1 - n0) > 120 else 2]:
                if lamps and a > 0:
                    self.lamp(*s, y0 + a + 2.5, "sodium" if g.random() < 0.3 else "led", float(g.choice([260, 360, 460])))
        for k in range(int((e1 - e0) * (n1 - n0) / 60) + 1):
            r = float(g.uniform(0.08, 0.26))
            c = np.array([g.uniform(e0, e1), g.choice([n0 - 0.5, n1 + 0.5])]) if k % 2 else np.array([g.choice([e0 - 0.5, e1 + 0.5]), g.uniform(n0, n1)])
            pipe(self.m, [self.p(*c, y0 + 0.4), self.p(*c, y0 + top * g.uniform(0.6, 1.05)), self.p((e0 + e1) / 2, (n0 + n1) / 2, y0 + top * g.uniform(0.6, 1.0))], r, color=SILVER, sides=5)
        if stair is None and top > 6:
            stair = (e1 + 1.6, (n0 + n1) / 2, (0, 1)) if g.random() < 0.5 else ((e0 + e1) / 2, n0 - 1.6, (1, 0))
        if stair:
            self.stairs(*stair[:2], stair[2], y0, y0 + top)
        self.block(shapely.box(e0, n0, e1, n1), y0 + top, 0.62)
        if top > 14:
            boxes(self.f, self.p((e0 + e1) / 2, (n0 + n1) / 2, y0 + top / 2), ((e1 - e0) * 0.86, top - 0.6, (n1 - n0) * 0.86), color=(112, 114, 112))

    def _drum(self, m, y, r, L, east, off):
        d = np.array([1.0, 0.0]) if east else np.array([0.0, 1.0])
        c = m + np.array([d[1], d[0]]) * off
        col = [SILVER, OLD_ALU, (166, 158, 140), WHITE][int(self.rng.integers(4))]
        A, C = c - d * L / 2, c + d * L / 2
        capsules(self.b, self.p(*A, y), self.p(*C, y), r, sides=6 if r < 0.55 else 8, color=col)
        boxes(self.b, self.p(*c, y - r - 0.2), (L * 0.55 if east else r * 1.3, 0.6, r * 1.3 if east else L * 0.55), color=CONC, mat=CONCRETE)

    def coolers(self, e0, n0, e1, n1, deck, across=1, fan=None, forced=False, legs=True, ground=None, lamps=10.0):
        """Bank of air coolers, long flat bundles of finned pipe in a frame. Induced ones have their fans on top."""
        g = self.rng
        e0, e1, n0, n1 = min(e0, e1), max(e0, e1), min(n0, n1), max(n0, n1)
        y0 = float(level((e0 + e1) / 2, (n0 + n1) / 2)) if ground is None else ground
        y = y0 + deck
        east = e1 - e0 >= n1 - n0
        L, W = (e1 - e0, n1 - n0) if east else (n1 - n0, e1 - e0)
        at = (lambda s, t: (e0 + s, n0 + t)) if east else (lambda s, t: (e0 + t, n0 + s))
        cell = W / across
        k = max(1, int(round(L / max(cell, 3.2))))
        size = (L, 1.5, W) if east else (W, 1.5, L)
        c = at(L / 2, W / 2)
        boxes(self.b, self.p(*c, y - 0.75), size, color=(150, 154, 152), floor=True)
        for i in range(k):
            q = [at(L * i / k + 0.18, 0.35), at(L * (i + 1) / k - 0.18, 0.35), at(L * (i + 1) / k - 0.18, W - 0.35), at(L * i / k + 0.18, W - 0.35)]
            v = [self.p(*p, y + 0.02) for p in (q if east else q[::-1])]
            quads(self.b, [v], color=(np.array((92, 95, 94)) if forced else np.array((132, 136, 134))) * g.uniform(0.9, 1.1))
            if forced:
                t = np.arange(0.8, W - 0.6, 0.75)
                A, C = (np.array([at(L * (i + u) / k, s) for s in t]) for u in (0.06, 0.94))
                bars(self.d, self.p(*A.T, y + 0.06), self.p(*C.T, y + 0.06), 0.3, 0.08, color=(124, 128, 126))
        if not forced:
            r = fan or min(L / k, cell) * 0.4
            for i in range(k):
                for j in range(across):
                    e, n = at(L * (i + 0.5) / k, cell * (j + 0.5))
                    q = self.p(e, n, 0)
                    shell(self.b, q, [(r + 0.3, y), (r, y + 0.85)], 12, color=SHEET, mat=PAINT)
                    shell(self.b, q, [(r - 0.05, y + 0.84), (r - 0.05, y + 0.12)], 12, color=(96, 98, 96), mat=PAINT, ao=0.6)
                    shell(self.b, q, [(r - 0.1, y + 0.12), (0.02, y + 0.12)], 12, color=(38, 40, 41), mat=PAINT)
                    a = g.uniform(0, np.pi) + np.arange(4) * np.pi / 2
                    d, s = np.stack([np.cos(a), np.sin(a)], 1), np.stack([-np.sin(a), np.cos(a)], 1) * 0.22
                    m = np.array([e, n])
                    quads(self.m, np.stack([self.p(*(m + d * 0.2 - s).T, y + 0.46), self.p(*(m + d * (r - 0.2) - s).T, y + 0.46), self.p(*(m + d * (r - 0.2) + s).T, y + 0.58), self.p(*(m + d * 0.2 + s).T, y + 0.58)], 1), color=(158, 160, 156), both=True)
        for t in (-0.6, W + 0.6):
            m = at(L / 2, t)
            boxes(self.b, self.p(*m, y - 0.4), (L, 0.08, 1.0) if east else (1.0, 0.08, L), color=GRATE, floor=True)
            o = -1.05 if t < 0 else W + 1.05
            self.rails([(*at(0, o), y - 0.36), (*at(L, o), y - 0.36)], mid=False)
            for i in range(max(1, int(L / lamps))):
                self.lamp(*at(L * (i + 0.5) / max(1, int(L / lamps)), t), y + 2.0, "sodium" if g.random() < 0.3 else "led", float(g.choice([260, 380])))
        if legs:
            x = np.array([at(L * i / k, s) for i in range(k + 1) for s in (0.2, W - 0.2)])
            bars(self.b, self.p(*x.T, y0 - 0.3), self.p(*x.T, y - 1.5), 0.26, color=STEEL)
            a = np.array([at(L * i / k, 0.2) for i in range(k)]), np.array([at(L * (i + 1) / k, 0.2) for i in range(k)])
            bars(self.m, self.p(*a[0][::3].T, y0), self.p(*a[1][::3].T, y - 1.5), 0.14, color=STEEL)
        self.block(shapely.box(e0, n0, e1, n1), y, 0.85)
        boxes(self.f, self.p(*c, y - 0.9), (e1 - e0 - 0.5, 1.0, n1 - n0 - 0.5), color=(140, 143, 141), floor=True)

    def heater(self, e0, n0, e1, n1, h, stack=None, color=(136, 134, 128), shoulder=0.62, lift=2.2, decks=2):
        """Box furnace on short legs: radiant box, sloping shoulders, convection box on top. stack: (radius, top) in its middle."""
        e0, e1, n0, n1 = min(e0, e1), max(e0, e1), min(n0, n1), max(n0, n1)
        y0 = float(level((e0 + e1) / 2, (n0 + n1) / 2))
        east = e1 - e0 >= n1 - n0
        c = np.array([(e0 + e1) / 2, (n0 + n1) / 2])
        L, W = (e1 - e0, n1 - n0) if east else (n1 - n0, e1 - e0)
        u, v = (np.array([1.0, 0]), np.array([0, 1.0])) if east else (np.array([0, 1.0]), np.array([-1.0, 0]))
        at = lambda s, t, y: self.p(*(c + u * s + v * t), y)
        y1, y2, y3 = y0 + h * shoulder * 0.86, y0 + h * shoulder, y0 + h
        w2, l2 = W * 0.36 / 2, L * 0.86 / 2
        rings = [(L / 2, W / 2, y0 + lift), (L / 2, W / 2, y1), (l2, w2, y2), (l2, w2, y3)]
        for (a, b, y), (a1, b1, z) in zip(rings, rings[1:]):
            for s, t in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                quads(self.b, [[at(s[0] * a, s[1] * b, y), at(t[0] * a, t[1] * b, y), at(t[0] * a1, t[1] * b1, z), at(s[0] * a1, s[1] * b1, z)]], color=color)
        quads(self.b, [[at(-l2, -w2, y3), at(l2, -w2, y3), at(l2, w2, y3), at(-l2, w2, y3)]], color=color)
        quads(self.b, [[at(-L / 2, W / 2, y0 + lift), at(L / 2, W / 2, y0 + lift), at(L / 2, -W / 2, y0 + lift), at(-L / 2, -W / 2, y0 + lift)]], color=DARK, ao=0.4)
        k = max(2, int(round(L / 2.6)))
        s = np.linspace(-L / 2, L / 2, k + 1)
        for t in (-1, 1):
            q = np.stack([at(a, t * (W / 2 + 0.08), y0 - 0.2) for a in s]), np.stack([at(a, t * (W / 2 + 0.08), y1) for a in s])
            bars(self.b, *q, 0.24, color=tuple(x * 0.86 for x in color))
            s2 = s * (l2 / (L / 2))
            bars(self.b, np.stack([at(a, t * (w2 + 0.08), y2) for a in s2]), np.stack([at(a, t * (w2 + 0.08), y3) for a in s2]), 0.2, color=tuple(x * 0.86 for x in color))
            for i in range(decks):
                y = y0 + lift + 0.4 + (y1 - y0 - lift) * i / max(decks, 1) + 1.2 * i
                boxes(self.b, at(0, t * (W / 2 + 0.75), y), (L, 0.1, 1.2) if east else (1.2, 0.1, L), color=GRATE, floor=True)
                r = [(*(c + u * a + v * t * (W / 2 + 1.3)), y) for a in (-L / 2, L / 2)]
                self.rails(r, mid=False)
                for a in np.arange(-L / 2 + 2, L / 2, 9.0):
                    self.lamp(*(c + u * a + v * t * (W / 2 + 0.9)), y + 2.2, "sodium", 300)
        self.block(shapely.box(e0, n0, e1, n1), y1)
        boxes(self.f, at(0, 0, (y0 + y1) / 2 - 0.3), (e1 - e0 - 0.6, y1 - y0 - 0.6, n1 - n0 - 0.6), color=color)
        boxes(self.f, at(0, 0, (y1 + y3) / 2 - 0.4), (2 * l2 - 0.6, y3 - y1 - 0.4, 2 * w2 - 0.6) if east else (2 * w2 - 0.6, y3 - y1 - 0.4, 2 * l2 - 0.6), color=color)
        self.block(shapely.Point(*c).buffer(1).envelope.buffer(0), y3)
        if stack:
            self.stack(*c, stack[0], stack[1], foot=h - 0.4, base=y0)
            shell(self.b, self.p(*c, 0), [(min(w2 * 1.35, stack[0] * 1.6), y3 - 0.1), (stack[0], y3 + 3.0)], 20, color=color, mat=PAINT)

    def can(self, e, n, r, h, stack=None, color=(140, 138, 130)):
        """Upright round furnace with its convection box and stack on top."""
        y0 = float(level(e, n))
        at = self.p(e, n, 0)
        body = h * 0.68
        shell(self.b, at, [(r, y0 + 2.0), (r, y0 + body * 0.5), (r, y0 + body)], 20, color=color, mat=PAINT, stain=0.05)
        shell(self.b, at, [(r, y0 + body), (r * 0.62, y0 + body + r * 0.5)], 20, color=color, mat=PAINT)
        a = np.linspace(0, 2 * np.pi, 9)[:-1]
        x, z = e + (r - 0.2) * np.cos(a), n + (r - 0.2) * np.sin(a)
        bars(self.b, self.p(x, z, y0 - 0.2), self.p(x, z, y0 + 2.1), 0.3, color=STEEL)
        w = r * 1.15
        boxes(self.b, self.p(e, n, y0 + (body + r * 0.5 + h) / 2), (w, h - body - r * 0.5, w), color=color)
        for y in (body * 0.35, body + 0.2):
            self.deck(e, n, y0 + y, r + 0.05, r + 1.2, lamps=2, tint="sodium", cd=300)
        self.block(shapely.Point(e, n).buffer(r), y0 + body)
        if stack:
            self.stack(e, n, stack[0], stack[1], foot=h - 0.2, base=y0)

    def cooling(self, e, n, length, width, deck, cells, fan, rim, gap, heading=0.0, color=(168, 166, 152), side=(150, 156, 150)):
        """Cooling tower. cells: fans along and across; gap: their distances; rim: top of the fan stacks; heading of its
        length in degrees clockwise from north. The steam rises from the same places in public/data/colossus/plumes.json."""
        y0 = float(level(e, n))
        h = np.radians(heading)
        u, v = np.array([np.sin(h), np.cos(h)]), np.array([np.cos(h), -np.sin(h)])
        at = lambda s, t, y: self.p(*(np.array([e, n]) + u * s + v * t), y)
        box = lambda L, W, a, c, **kw: boxes(self.b, at(0, 0, (a + c) / 2), (W, c - a, L), heading=h, **kw)
        box(length + 1.6, width + 1.6, y0 - 0.4, y0 + 1.1, color=CONC, mat=CONCRETE)
        box(length - 0.6, width - 1.8, y0 + 1.1, y0 + deck * 0.62, color=(50, 54, 54), ao=0.4)
        box(length, width, y0 + deck * 0.62, y0 + deck, color=color, mat=CORRUGATED)
        ys = np.arange(y0 + 1.7, y0 + deck * 0.62, 1.25)
        for t in (-1, 1):
            A, C = (np.stack([at(s * length / 2, t * (width / 2 - 0.2), y) for y in ys]) for s in (-1, 1))
            bars(self.b, A, C, 0.75, 0.07, color=side)
        k = max(2, int(round(length / 5)))
        for t in (-1, 1):
            s = np.linspace(-length / 2, length / 2, k + 1)
            bars(self.b, np.stack([at(a, t * width / 2, y0 + 1.1) for a in s]), np.stack([at(a, t * width / 2, y0 + deck) for a in s]), 0.24, color=side)
        ring = [(*(np.array([e, n]) + u * s * length / 2 + v * t * width / 2), y0 + deck) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
        self.rails(ring, color=GALV)
        gap = gap if np.ndim(gap) else (gap, gap)
        for i in range(cells[0]):
            for j in range(cells[1]):
                s, t = (i - (cells[0] - 1) / 2) * gap[0], (j - (cells[1] - 1) / 2) * gap[1]
                m = np.array([e, n]) + u * s + v * t
                c = self.p(*m, 0)
                a, z = y0 + deck, y0 + rim
                shell(self.b, c, [(fan + 0.75, a), (fan + 0.3, a + (z - a) * 0.35), (fan + 0.16, z), (fan, z)], 28, color=(196, 194, 182), mat=PAINT)
                shell(self.b, c, [(fan, z), (fan, a + 0.2), (0.05, a + 0.2)], 28, color=(30, 32, 32), mat=PAINT, ao=0.5)
                w = self.rng.uniform(0, 1) + np.arange(8) * np.pi / 4
                d, q = np.stack([np.cos(w), np.sin(w)], 1), np.stack([-np.sin(w), np.cos(w)], 1) * 0.32
                y = a + (z - a) * 0.6
                quads(self.m, np.stack([self.p(*(m + d * 0.5 - q).T, y - 0.1), self.p(*(m + d * (fan - 0.3) - q).T, y - 0.1), self.p(*(m + d * (fan - 0.3) + q).T, y + 0.1), self.p(*(m + d * 0.5 + q).T, y + 0.1)], 1), color=(150, 152, 148), both=True)
        for q in ring[:4]:
            self.lamp(*q[:2], q[2] + 3.0, "led", 380)
        self.stairs(*(np.array([e, n]) - u * (length / 2 + 1.8)), v, y0, y0 + deck)
        self.block(shapely.Polygon([q[:2] for q in ring[:4]]), y0 + deck)
        boxes(self.f, at(0, 0, y0 + deck / 2 - 0.3), (width - 0.8, deck - 0.6, length - 0.8), heading=h, color=tuple(k * 0.8 for k in color))

    # Buildings --------------------------------------------------------------------------------------
    def hall(self, ring, h, wall=SHEET, roof=ROOF, pitch=0.0, doors=0, mat=CORRUGATED, base=0.9, windows=None, vents=0, lamps=None, floor=None, over=0.35, stripe=None, door_h=4.4, band=None):
        """Shed or office on a four-cornered plan (or any, with pitch 0). pitch: rise of the ridge, along the longer side.
        doors: loading doors along each long side; windows: (bay, storey, width, height) for offices; band: (metres below the
        eaves, height, cd/m2) of the row of milky panels that lets light in by day and out by night."""
        r = ccw(ring)
        y0 = float(np.mean([level(e, n) for e, n in r])) if floor is None else floor
        q = np.array(self.here(r))
        if windows:
            part = self.b.glazing(*windows, use=OFFICE, frame=(120, 122, 122))
            walls(self.b, q, y0 - 0.6, y0 + h, part=part, margin=1.0, color=wall, mat=mat)
        else:
            if mat == CORRUGATED:
                sheets(self.b, q, y0 + base, y0 + h, wall)
            else:
                walls(self.b, q, y0 + base, y0 + h, color=wall, mat=mat)
            walls(self.b, q, y0 - 0.8, y0 + base, color=OLD_CONC, mat=CONCRETE)
            if stripe:
                walls(self.b, grow(q, 0.05), y0 + h - 1.4, y0 + h - 0.5, color=stripe, mat=PAINT)
        if pitch > 0 and len(q) == 4:
            e = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1)
            q4 = q if e[0] >= e[1] else np.roll(q, -1, 0)
            gable(self.b, q4, y0 + h, pitch, over=over, thick=0.25, wall=(wall, mat), color=roof, mat=CORRUGATED)
        else:
            self.b.prism(shapely.Polygon(q), y0 + h - 0.02, y0 + h, color=roof, mat=MATTE)
            walls(self.b, q, y0 + h, y0 + h + 0.5, color=wall, mat=mat)
        c = q.mean(0)
        for a, z in zip(q, np.roll(q, -1, 0)):
            L = float(np.linalg.norm(z - a))
            t = (z - a) / L
            o = np.array([t[1], -t[0]])
            if mat == CORRUGATED and L > 20:
                # Sheet metal comes in bays: a joint with a downpipe at each frame of the building.
                k = int(round(L / 8.5))
                m = a + t * np.arange(0, k + 1)[:, None] * L / k + o * 0.06
                y1 = y0 + h - 0.1
                boxes(self.m, np.stack([m[:, 0], np.full(k + 1, (y0 + base + y1) / 2), -m[:, 1]], 1), (0.24, y1 - y0 - base, 0.14), heading=-np.arctan2(t[1], t[0]), color=tuple(v * 0.8 for v in wall))
                if band:
                    under, high, glow = band
                    lo, hi = m[:-1] + t * 0.5, m[1:] - t * 0.5
                    f = lambda v, y: np.stack([v[:, 0], np.full(k, y0 + h - under + y), -v[:, 1]], 1)
                    quads(self.b, np.stack([f(lo, 0), f(hi, 0), f(hi, high), f(lo, high)], 1), color=(196, 200, 188), mat=CORRUGATED, light=glow / 1000, prog=WITH_POWER)
            elif mat == BRICK and L > 12:
                k = int(round(L / 6.1))
                m = a + t * np.arange(0, k + 1)[:, None] * L / k + o * 0.1
                boxes(self.b, np.stack([m[:, 0], np.full(k + 1, y0 + h / 2 + 0.1), -m[:, 1]], 1), (0.62, h + 0.8, 0.3), heading=-np.arctan2(t[1], t[0]), color=tuple(v * 0.94 for v in wall), mat=BRICK)
            if doors and L >= 0.9 * max(np.linalg.norm(np.roll(q, -1, 0) - q, axis=1)):
                for i in range(doors):
                    m = a + t * L * (i + 0.5) / doors + o * 0.07
                    p0, p1 = m - t * 2.0, m + t * 2.0
                    self.b.wall((p0[0], -p0[1]), (p1[0], -p1[1]), y0 + 0.1, y0 + door_h, color=(132, 136, 136), mat=CORRUGATED, ao=0.8)
                    if i % 2 == 0:
                        self.lamp(*(m + o * 0.6 + self.o), y0 + door_h + 1.4, "led", 420)
            elif lamps is not False and L > 6:
                m = (a + z) / 2 + o * 0.5
                self.lamp(*(m + self.o), y0 + min(h - 0.6, 5.5), "led", 380)
        if vents:
            u = q[1] - q[0] if np.linalg.norm(q[1] - q[0]) >= np.linalg.norm(q[2] - q[1]) else q[2] - q[1]
            for i in range(vents):
                m = c + u * ((i + 0.5) / vents - 0.5)
                boxes(self.b, (m[0], y0 + h + pitch + 0.5, -m[1]), (2.4, 1.6, 2.4), heading=-np.arctan2(u[1], u[0]), color=GALV)
        self.block(shapely.Polygon(r), y0 + h + pitch * 0.5)
        if shapely.Polygon(r).area > 900:
            small = shapely.Polygon(q).buffer(-0.4, join_style="mitre")
            if not small.is_empty:
                self.f.prism(small, y0, y0 + h - 0.4, color=wall, mat=PAINT, top=False)
                self.f.prism(small, y0 + h - 0.45, y0 + h - 0.4 + pitch * 0.4, color=roof, mat=MATTE)

    def rect(self, e, n, length, width, heading):
        """Corners of a plan given by its middle, its length along a heading (radians clockwise from north) and its width."""
        u, v = np.array([np.sin(heading), np.cos(heading)]) * length / 2, np.array([np.cos(heading), -np.sin(heading)]) * width / 2
        c = np.array([e, n])
        return [tuple(c - u - v), tuple(c - u + v), tuple(c + u + v), tuple(c + u - v)]

    def slab(self, ring, top=0.12, color=(142, 138, 129), mat=CONCRETE, sink=0.8, b=None):
        """Paved ground a hand higher than the terrain, which hides the photograph of the machines that stand on it."""
        r = ccw(ring)
        y = float(np.mean([level(e, n) for e, n in r]))
        (b or self.b).prism(shapely.Polygon(self.here(r)), y - sink, y + top, color=color, mat=mat)

    # Light ------------------------------------------------------------------------------------------
    def finish(self):
        """Works out sky and lamp light for every corner and returns the meshes for save_area."""
        out = []
        if not self.near[0] and self.m.count:  # a small site has two meshes only
            self.b.merge(self.m)
            self.m = MeshBuilder(self.name + ".mid")
        built = [(b, k) for b, k in ((self.b, 0), (self.m, 1), (self.d, 2)) if b.count]
        lo = np.min([np.min([p[:, :3].min(0) for p in b.p], 0) for b, _ in built], 0)
        hi = np.max([np.max([p[:, :3].max(0) for p in b.p], 0) for b, _ in built], 0)
        e0, n1 = np.floor(self.o[0] + lo[0]) - 8, np.ceil(self.o[1] - lo[2]) + 8
        w, h = int(np.ceil(self.o[0] + hi[0] + 8 - e0)), int(np.ceil(n1 - (self.o[1] - hi[2]) + 8))
        # The ground every 8 m is enough here.
        gy, gx = np.meshgrid(n1 - np.arange(0, h + 8, 8), e0 + np.arange(0, w + 8, 8), indexing="ij")
        land = np.repeat(np.repeat(level(gx, gy), 8, 0), 8, 1)[:h, :w]
        rows = [(s, self.floor + (t - self.floor) * k) for s, t, k in self.mass if not s.is_empty]
        rows.sort(key=lambda r: r[1])
        top = rasterize(rows, (h, w), fill=-999.0, transform=from_origin(e0, n1, 1, 1), all_touched=False, dtype="float32") if rows else np.full((h, w), -999.0)
        top = np.maximum(top, land)
        q = np.array([l[:3] for l in self.lamps], float).reshape(-1, 3)
        cd = np.array([l[4] for l in self.lamps], float)
        warm = np.array([l[3] in ("sodium", "amber") for l in self.lamps], bool)
        tree = cKDTree(q) if len(q) else None
        for b, k in built:
            P, N = np.concatenate([p[:, :3] for p in b.p]), np.concatenate(b.n)
            G, C = np.concatenate(b.g), np.concatenate(b.c)
            E, U, S = P[:, 0] + self.o[0], P[:, 1], self.o[1] - P[:, 2]
            sky = self._sky(E, S, U, N, top, e0, n1)
            shut = 1 - (1 - G[:, 2] / 255) * (0.1 + 0.9 * sky)
            G[:, 2] = np.round(np.clip(shut, 0, 0.96) * 255)
            if tree is not None:
                G = self._lit(np.stack([E, U, S], 1), N, C, G, q, cd, warm, tree)
            at = 0
            for i in range(len(b.g)):
                m = len(b.g[i])
                b.g[i] = G[at : at + m]
                at += m
            entry = {"mesh": b, "at": (self.o[0], 0.0, self.o[1])}
            if k:
                entry |= {"fine": True, "near": self.near[k - 1]}
            out.append(entry)
        return out

    def _sky(self, E, N, U, nrm, top, e0, n1):
        """Share of the sky seen from each corner between the masses round it, in ten directions out to 40 m."""
        h, w = top.shape
        q = np.hypot(nrm[:, 0], nrm[:, 2])
        wall = q > 0.35
        se, sn = E + nrm[:, 0] * 0.8, N - nrm[:, 2] * 0.8
        total, weight = np.zeros(len(E)), np.full(len(E), 1e-6)
        for a in np.linspace(0, 2 * np.pi, 10, endpoint=False) + 0.1:
            de, dn = np.cos(a), np.sin(a)
            f = np.where(q > 0.2, np.clip((de * nrm[:, 0] - dn * nrm[:, 2]) / np.maximum(q, 1e-6), 0, 1), 1.0)
            t = np.zeros(len(E))
            for s in (1.2, 2.4, 4.2, 7.0, 11.0, 17.0, 26.0, 40.0):
                i, j = np.clip((se + de * s - e0).astype(int), 0, w - 1), np.clip((n1 - (sn + dn * s)).astype(int), 0, h - 1)
                np.maximum(t, (top[j, i] - U - 0.15) / s, out=t)
            c = np.arctan(t)
            total += f * np.where(wall, 1 - np.sin(c), np.cos(c) ** 2)
            weight += f
        return total / weight

    def _lit(self, P, N, C, G, q, cd, warm, tree, reach=16.0, k=7):
        """Light the lamps leave on the steel round them, as a luminance; program 9 is steel in the light of sodium lamps."""
        d, i = tree.query(P, k=min(k, len(q)), distance_upper_bound=reach)
        d, i = (x.reshape(len(P), -1) for x in (d, i))
        ok = np.isfinite(d)
        i = np.where(ok, i, 0)
        v = q[i] - P[:, None]
        n = np.stack([N[:, 0], N[:, 1], N[:, 2] * -1], 1)
        v = np.stack([v[..., 0], v[..., 1], v[..., 2]], -1)
        f = np.clip((v * n[:, None]).sum(2) / np.maximum(d, 0.3), 0, 1) * 0.85 + 0.1
        down = np.where(v[..., 1] > -0.6, 1.0, 0.22)  # they hang above the gangway they are for
        lux = np.where(ok, cd[i] * f * down / (np.where(ok, d, 1) ** 2 + 2.0) * np.clip(1.6 - d / reach * 1.6, 0, 1), 0)
        rgb = np.clip(C[:, :3] / 255, 0, 1) ** 2.2
        rho = np.clip(rgb @ (0.2126, 0.7152, 0.0722), 0.02, 0.8)
        amber = np.where(warm[i], lux, 0).sum(1)
        white = lux.sum(1) - amber
        L = (amber + white) * rho / np.pi / 1000
        free = (G[:, 0] == 0) & (L > 2e-5) & (C[:, 3] != GLASS)
        G[free, 0] = np.clip(np.round((np.log10(L[free]) + 5) / 6 * 254) + 1, 1, 255)
        G[free, 1] = np.where(amber[free] > white[free], SODIUM, 0)
        return G


SODIUM = 9  # what glows in the light of the site's sodium lamps, see `on` in solid.frag.glsl


def lamp_list(sites):
    """The lamps of several sites grouped the way area.json wants them."""
    rows = {}
    for w in sites:
        for e, y, n, tint, cd in w.lamps:
            rows.setdefault((tint, int(round(cd / 40) * 40)), []).append([round(e, 1), round(y, 1), round(n, 1)])
    return [{"tint": t, "candela": c, "at": a} for (t, c), a in sorted(rows.items())]
