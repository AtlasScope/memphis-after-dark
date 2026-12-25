"""Pulls the hand drawn plan onto the edges in the aerial picture and writes plan.json.

    python pipeline/ground_detail/trace.py [preview folder]

Only needed after a change to the drawings: the result is committed, the picture is not. Along every edge the colours are
sampled a metre to both sides; the strongest step wins unless it strays from its neighbours or from the drawing, and the
found line is smoothed, because park paths are poured in long curves.
"""
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from common import RAW  # noqa: E402

# The picture lies this far from the lidar survey even at ground level: metres east and north.
SHIFT = (0.82, -0.10)
STEP = 0.4
REACH = np.arange(-1.6, 1.61, 0.1)


class Picture:
    """Colour of the ground at any place, as four smooth numbers: brightness, warmth, blueness, greenness."""

    def __init__(self, bounds):
        w, s, e, n = bounds
        with rasterio.open(RAW / "imagery" / "r0_2025_030.tif") as f:
            win = rasterio.windows.from_bounds(w + SHIFT[0], s + SHIFT[1], e + SHIFT[0], n + SHIFT[1], f.transform).round_offsets().round_lengths()
            a = f.read(window=win).astype(np.float32)
            t = f.window_transform(win)
        self.t = ~t
        r, g, b, i = [nd.gaussian_filter(x, 0.6) for x in a]
        self.rgb = np.stack([r, g, b])
        self.f = np.stack([(0.3 * r + 0.59 * g + 0.11 * b) / 60, (r - b) / 40, (b - g) / 25, (i - r) / np.maximum(i + r, 1) / 0.16])

    def at(self, p, what=None):
        """p (..., 2) in metres east and north to (channels, ...)."""
        c, r = self.t * (p[..., 0] + SHIFT[0], p[..., 1] + SHIFT[1])
        return np.stack([nd.map_coordinates(x, [r - 0.5, c - 0.5], order=1, mode="nearest") for x in (self.f if what is None else what)])


def follow(points, closed):
    """A smooth curve through drawn points, every STEP metres; points marked sharp stay corners. Returns points and corner flags."""
    p = np.array([q[:2] for q in points], float)
    sharp = np.array([len(q) > 2 for q in points])
    n = len(p)
    if not closed:
        sharp[[0, -1]] = True
    out, flag = [], []
    spans = n if closed else n - 1
    for k in range(spans):
        a, b = p[k], p[(k + 1) % n]
        before = a if sharp[k] else p[k - 1]
        after = b if sharp[(k + 1) % n] else p[(k + 2) % n]
        L = np.linalg.norm(b - a)
        m = max(1, int(round(L / STEP)))
        # Tangents after Catmull and Rom, scaled to the span so that uneven spacing makes no loops
        ta, tb = b - before, after - a
        ta, tb = [v / max(np.linalg.norm(v), 1e-9) * L for v in (ta, tb)]
        for j in range(m):
            t = j / m
            h = np.array([2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2])
            out.append(h[0] * a + h[1] * ta + h[2] * b + h[3] * tb)
            flag.append(j == 0 and sharp[k])
    if not closed:
        out.append(p[-1])
        flag.append(True)
    return np.array(out), np.array(flag)


def normals(p, closed):
    d = np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    return np.stack([d[:, 1], -d[:, 0]], 1)  # to the right


def snap(pic, p, out, reach, closed, flag=None, even=1.4):
    """Moves points along their outward normals onto the clearest edge within `reach` metres. even: over how many metres the
    move is smoothed."""
    if reach <= 0 or len(p) < 5:
        return p
    o = REACH[np.abs(REACH) <= reach + 0.3]
    c = pic.at(p[:, None] + out[:, None] * o[None, :, None])  # channels, points, offsets
    g = np.sqrt((((np.roll(c, -3, 2) - np.roll(c, 3, 2))[:, :, 3:-3]) ** 2).sum(0))
    o = o[3:-3]
    if len(o) < 3:
        return p
    cost = -np.minimum(g, 1.6) + 0.5 * (o / reach) ** 2
    if flag is not None:
        cost[flag] = 0.2 * (o / 0.3) ** 2
    n, m = cost.shape
    move = 6.0 * (o[None] - o[:, None]) ** 2 / STEP
    best, back = cost[0].copy(), np.zeros((n, m), int)
    for k in range(1, n):
        s = best[:, None] + move
        back[k] = s.argmin(0)
        best = s.min(0) + cost[k]
    j = int(best.argmin())
    path = np.zeros(n, int)
    for k in range(n - 1, -1, -1):
        path[k] = j
        j = back[k][j]
    d = o[path]
    d = nd.gaussian_filter1d(d, even / STEP, mode="wrap" if closed else "nearest")
    return p + out * d[:, None]


def solve(pic, s):
    if "line" in s:
        w = s["width"]
        pts = s["line"]
        p, _ = follow(pts, False)
        key = np.array([q[:2] for q in pts], float)
        along = lambda q: np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        kp = [int(np.argmin(((p - q) ** 2).sum(1))) for q in key]
        half = np.interp(np.arange(len(p)), kp, w) / 2 if np.ndim(w) else np.full(len(p), w / 2)
        half = nd.gaussian_filter1d(half, 2.0 / STEP, mode="nearest")
        n = normals(p, False)
        # The sides of a path stand in long forms: shadows and grass that hang over them must not make them wave
        left, right = s["snap"] if isinstance(s["snap"], tuple) else (s["snap"], s["snap"])
        l = snap(pic, p - n * half[:, None], -n, left, False, even=5.0)
        r = snap(pic, p + n * half[:, None], n, right, False, even=5.0)
        g = shapely.Polygon(np.vstack([l, r[::-1]]))
        if not g.is_valid:
            q = [shapely.Polygon([l[i], l[i + 1], r[i + 1], r[i]]) for i in range(len(p) - 1)]
            g = shapely.union_all([x if x.is_valid else shapely.convex_hull(x) for x in q]).buffer(0.02).buffer(-0.02)
        mid = (l + r) / 2
        return g, mid[np.unique(np.r_[np.arange(0, len(mid), 4), len(mid) - 1])], float(np.mean(np.linalg.norm(l - r, axis=1)))
    rings = []
    for k, ring in enumerate([s["ring"], *s["holes"]]):
        p, flag = follow(ring, True)
        n = normals(p, True)
        ccw = shapely.Polygon(p).exterior.is_ccw
        n = n if ccw else -n
        rings.append(snap(pic, p, n if k == 0 else -n, s["snap"], True, flag))
    return shapely.make_valid(shapely.Polygon(rings[0], rings[1:])), None, None


def main():
    import flyway
    import garden
    import landing
    import quay
    import seams
    import tom_lee

    out, shapes = [], []
    pictures = {}
    every = tom_lee.SHAPES + flyway.SHAPES + landing.SHAPES + quay.SHAPES + garden.SHAPES
    # One window of the picture per park: they lie along three kilometres of river
    park = lambda q: 0 if q[0] > 188 else 1 if q[1] > -1600 else 2 if q[1] > -2100 else 3
    for s in every:
        key = park(s.get("line", s.get("ring"))[0])
        if key not in pictures:
            pictures.clear()
            same = [q[:2] for t in every for q in t.get("line", t.get("ring")) if park(q) == key]
            pictures[key] = Picture((*(np.min(same, 0) - 8), *(np.max(same, 0) + 8)))
        pic = pictures[key]
        g, mid, width = solve(pic, s)
        # Whole centimetres, as they are written: rounding afterwards can fold a corner over itself
        g = shapely.set_precision(shapely.make_valid(g.simplify(0.025)), 0.01)
        inner = g.buffer(-0.5)
        rgb = None
        if not inner.is_empty:
            q = np.array([p.coords[0] for p in shapely.get_parts(shapely.points(np.random.default_rng(1).uniform(inner.bounds[:2], inner.bounds[2:], (900, 2)))) if inner.contains(p)])
            if len(q):
                rgb = [int(v) for v in np.median(pic.at(q, pic.rgb), axis=1)]
        e = dict(name=s["name"], material=s["material"], picture=rgb, rings=None)
        if mid is not None:
            e["line"] = np.round(mid, 2).tolist()
            e["width"] = round(width, 2)
        e |= {k: s[k] for k in ("guide", "angle") if k in s}
        out.append(e)
        shapes.append([s["name"], s["material"], g])
        print(f"{s['name']:20} {s['material']:8} {g.area:7.0f} m2  picture {rgb}" + (f"  width {width:.2f}" if width else ""))
    # The land that carries no paving, drawn by nobody, keeps its own edges
    paved = [k for k, q in enumerate(shapes) if q[1] != "land"]
    closed, n = seams.close([shapes[k] for k in paved])
    for k, g in zip(paved, closed):
        shapes[k][2] = g
    print(f"{n} narrow gaps closed")
    for e, (_, _, g) in zip(out, shapes):
        e["rings"] = [[np.round(np.asarray(r.coords)[:-1], 2).tolist() for r in [p.exterior, *p.interiors]] for p in seams.parts(g) if p.area > 0.5]
    (HERE / "plan.json").write_text("[\n" + ",\n".join(json.dumps(e, separators=(",", ":")) for e in out) + "\n]\n")


if __name__ == "__main__":
    main()
