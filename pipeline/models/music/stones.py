"""The gravestones of Elmwood, each where it stands: small pale things in the grass of the June 2025 photograph, with the
height the lidar of 2017 measured there. Which form a stone has is chosen by its height and size, not known.
"""
import os
from functools import lru_cache
from pathlib import Path

from .kit import *  # noqa: F403

AREA = (2505, -2863, 3000, -2289)  # the cemetery; the raster ends at 3000 m east
KEEP = 3000  # of the low stones: the clearest ones
HALF = -2575.0  # the grounds are drawn in two halves


@lru_cache(maxsize=1)
def find():
    """East, north, height above ground, length, thickness, heading of the long side and paleness of every stone."""
    import rasterio
    from rasterio.windows import from_bounds
    from scipy import ndimage as nd
    from scipy.spatial import cKDTree

    raw = Path(os.environ["MAD_RAW"])

    def load(name, bands):
        with rasterio.open(raw / name) as f:
            w = from_bounds(*AREA, f.transform).round_offsets().round_lengths()
            return f.read(bands, window=w).astype("f4"), f.window_transform(w)

    photo, t = load("imagery/r0_2025_030.tif", [1, 2, 3, 4])
    top, s = load("lidar/r0_dsm_050.tif", 1)
    soil, _ = load("lidar/r0_dtm_050.tif", 1)
    tall = np.nan_to_num(top - soil)
    # Trees are tall and wide; what is tall and thin is a monument, unless it hangs near a crown.
    crowns = nd.binary_dilation(nd.binary_opening(tall > 2.2, iterations=2), iterations=2)
    boughs = nd.binary_dilation(crowns, iterations=5)
    tall[boughs & (tall > 1.4)] = 0
    rows, cols = np.mgrid[0 : photo.shape[1], 0 : photo.shape[2]]
    e, n = t.c + (cols + 0.5) * t.a, t.f + (rows + 0.5) * t.e
    look = lambda a: nd.map_coordinates(a, [(s.f - n) / -s.e - 0.5, (e - s.c) / s.a - 0.5], order=0, mode="nearest")
    light = photo[:3].mean(0)
    green = (photo[3] - photo[0]) / np.maximum(photo[3] + photo[0], 1)
    grass = nd.median_filter(light[::3, ::3], 7).repeat(3, 0).repeat(3, 1)[: light.shape[0], : light.shape[1]]
    grass = np.pad(grass, [(0, light.shape[0] - grass.shape[0]), (0, light.shape[1] - grass.shape[1])], mode="edge")
    paved = nd.binary_dilation(nd.binary_opening(nd.uniform_filter(green, 3) < 0.10, iterations=4), iterations=7)
    pale = (light - grass > 24) & (green < 0.22) & ~paved & ~look(crowns.astype("f4")).astype(bool)
    label, count = nd.label(pale)
    index = np.arange(1, count + 1)
    size = nd.sum(pale, label, index) * t.a * -t.e
    boxes = nd.find_objects(label)
    crest = (light == nd.maximum_filter(light, 5)) & pale
    out = []
    for i in index[(size > 0.17) & (size < 40.0)]:
        box = boxes[i - 1]
        mine = label[box] == i
        y, x = np.nonzero(mine)
        if len(x) * t.a * -t.e > 2.6:
            # A family plot in which stones, slabs and kerbs run together: one stone on every bright spot.
            y, x = np.nonzero(mine & crest[box])
            for j, k in zip(y, x):
                out.append((t.c + (k + box[1].start + 0.5) * t.a, t.f + (j + box[0].start + 0.5) * t.e, 0.0, 0.0, 0.0, 0.0, light[box][j, k]))
            continue
        w = light[box][y, x] - 60
        x, y = (x + box[1].start + 0.5) * t.a, -(y + box[0].start + 0.5) * -t.e
        cx, cy = np.average(x, weights=w), np.average(y, weights=w)
        C = np.atleast_2d(np.cov(np.stack([x, y]), aweights=w, bias=True)) + np.eye(2) * 0.3**2 / 12
        val, vec = np.linalg.eigh(C)
        out.append((t.c + cx, t.f + cy, 0.0, np.sqrt(val[1] * 12), np.sqrt(val[0] * 12), np.arctan2(vec[1, 1], vec[0, 1]), np.percentile(light[box][mine], 80)))
    A = np.array(out)
    # Height: the highest point of the lidar within 0.7 m of the pale spot.
    peak = nd.maximum_filter(np.where(tall < 9, tall, 0), 3)
    at = lambda q, e, n: nd.map_coordinates(q, [(s.f - n) / -s.e - 0.5, (e - s.c) / s.a - 0.5], order=0, mode="nearest")
    A[:, 2] = at(peak, A[:, 0], A[:, 1])
    # Monuments too dark or too shaded to stand out in the photograph.
    label, count = nd.label((tall > 1.0) & (tall < 9))
    index = np.arange(1, count + 1)
    y, x = np.array(nd.center_of_mass(np.maximum(tall, 0), label, index)).T
    m = np.stack([s.c + (x + 0.5) * s.a, s.f + (y + 0.5) * s.e, nd.maximum(tall, label, index)], 1)
    photo_at = lambda q: nd.map_coordinates(q, [(t.f - m[:, 1]) / -t.e - 0.5, (m[:, 0] - t.c) / t.a - 0.5], order=0, mode="nearest")
    ok = (nd.sum(tall > 1.0, label, index) * 0.25 < 3.0) & (photo_at(nd.uniform_filter(green, 3)) < 0.2) & ~photo_at(paved.astype("f4")).astype(bool)
    ok &= cKDTree(A[:, :2]).query(m[:, :2])[0] > 1.4
    A = np.concatenate([A, np.concatenate([m[ok], np.zeros((ok.sum(), 3)), photo_at(light)[ok, None]], 1)])
    # Stones too small to show which way they lie follow their neighbours.
    sure = (A[:, 3] > 1.4 * A[:, 4]) & (A[:, 3] > 0.7)
    tree = cKDTree(A[sure, :2])
    d, i = tree.query(A[:, :2], k=9)
    a = A[sure, 5][i] * 2
    mean = np.arctan2((np.sin(a) / (d + 2)).sum(1), (np.cos(a) / (d + 2)).sum(1)) / 2
    A[:, 5] = np.where(sure, A[:, 5], mean)
    low = A[:, 2] < 0.45
    clear = A[:, 6] + 12 * np.minimum(A[:, 3], 1.5)
    keep = ~low
    keep[np.nonzero(low)[0][np.argsort(-clear[low])[:KEEP]]] = True
    return A[keep]


def pillow(b, p, ax, ay, y, w, l, h, color):
    """A low weathered marker: eight corners that share their normals, which is all a hand-high stone needs."""
    c = np.array([[-w, 0, -l], [w, 0, -l], [w, 0, l], [-w, 0, l], [-w * 0.92, h, -l * 0.9], [w * 0.92, h, -l * 0.9], [w * 0.92, h, l * 0.9], [-w * 0.92, h, l * 0.9]]) * [0.5, 1, 0.5]
    n = c * [1, 0, 1] / np.array([w, 1, l]) * 1.2 + [0, 0.1, 0]
    n[4:, 1] = 1.0
    put = lambda q: ax * q[:, :1] + UP * q[:, 1:2] + ay * q[:, 2:]
    pos, nrm = put(c) + [p[0], y, -p[1]], put(n)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    tri = [(4, 7, 6), (4, 6, 5), (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2), (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)]
    b.add(pos, nrm, tri, color=color)


def body(b, p, ax, ay, y, h, bottom, top, color, close=True):
    """A block with a rectangular foot `bottom` and head `top`, both (long, thick)."""
    (w0, l0), (w1, l1) = bottom, top
    q = lambda w, l, z: [p3 + ax * i * w / 2 + ay * j * l / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] if (p3 := np.array([p[0], z, -p[1]])) is not None else None
    lo, hi = q(w0, l0, y), q(w1, l1, y + h)
    sides = [[lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]] for i in range(4)]
    facing(b, sides, np.array([-ay, ax, ay, -ax]), color=color)
    if close:
        facing(b, [hi], UP, color=color)


def tablet(b, p, ax, ay, y, w, l, h, color, round_):
    """An upright slab, its head cut to an arch."""
    if round_:
        a = np.linspace(0, np.pi, 6)
        q = np.concatenate([[[-w / 2, 0], [w / 2, 0]], np.stack([np.cos(a) * w / 2, h - w * 0.3 + np.sin(a) * w * 0.3], 1)])
    else:
        q = np.array([[-w / 2, 0], [w / 2, 0], [w / 2, h * 0.94], [w * 0.3, h], [-w * 0.3, h], [-w / 2, h * 0.94]])
    c = np.array([p[0], y, -p[1]])
    pts = lambda o: c + ax * q[:, :1] + UP * q[:, 1:] + ay * o
    front, back = pts(l / 2), pts(-l / 2)
    n = len(q)
    fan = np.array([(0, k, k + 1) for k in range(1, n - 1)])
    side = np.sign(np.dot(np.cross(front[1] - front[0], front[2] - front[0]), ay))
    b.add(front, np.tile(ay, (n, 1)), fan if side > 0 else fan[:, ::-1], color=color)
    b.add(back, np.tile(-ay, (n, 1)), fan[:, ::-1] if side > 0 else fan, color=color)
    k = np.arange(1, n)
    j = (k + 1) % n
    mid = (front[k] + front[j]) / 2 - c - UP * h * 0.5
    facing(b, np.stack([front[k], front[j], back[j], back[k]], 1), mid - ay * (mid @ ay)[:, None], color=color)


def shaft(b, p, ax, ay, y, h, w, color, kind):
    """What stands higher than a man: an obelisk, a broken or crowned column, or a figure on a pedestal."""
    pillow(b, p, ax, ay, y - 0.15, w * 2.15, w * 2.15, 0.4, color)
    pillow(b, p, ax, ay, y + 0.25, w * 1.7, w * 1.7, 0.25, color)
    die = 0.5 + 0.22 * h
    body(b, p, ax, ay, y + 0.5, die - 0.5, (w * 1.3, w * 1.3), (w * 1.25, w * 1.25), color)
    body(b, p, ax, ay, y + die, 0.16, (w * 1.5, w * 1.5), (w * 1.5, w * 1.5), color)
    foot = die + 0.16
    if kind == 0:
        body(b, p, ax, ay, y + foot, h - foot - w * 0.8, (w, w), (w * 0.62, w * 0.62), color, close=False)
        body(b, p, ax, ay, y + h - w * 0.8, w * 0.8, (w * 0.62, w * 0.62), (0.02, 0.02), color, close=False)
    elif kind == 1:
        turned(b, p, [(w * 0.5, y + foot), (w * 0.42, y + foot + 0.12), (w * 0.34, y + h - 0.7), (w * 0.46, y + h - 0.62), (w * 0.46, y + h - 0.52)], 8, color=color)
        lid(b, arc(p, w * 0.46, 0, 360, 8)[:-1], y + h - 0.52, color=color)
        turned(b, p, [(w * 0.12, y + h - 0.52), (w * 0.3, y + h - 0.3), (w * 0.26, y + h - 0.12), (0.02, y + h)], 8, color=color)
    else:
        figure(b, p, y + foot, h - foot, heading=np.degrees(np.arctan2(-ay[2], ay[0])), color=color)


def build(S, part):
    b = S.fine
    A = find()
    A = A[(A[:, 1] > HALF) == (part == "north")]
    y = GROUND.many(A[:, :2])
    A[:, :2] -= S.origin
    r = np.random.default_rng(1852)
    for (e, n, h, long, thick, a, light), g in zip(A, y):
        p, u = (e, n), r.random(4)
        a = round(np.degrees(a) / 3) * np.radians(3)  # few directions, small file
        ax, ay = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])
        tone = np.clip((light - 118) / 70, 0, 1)
        color = np.round((np.array([104, 104, 102]) * (1 - tone) + np.array([186, 183, 172]) * tone) * (0.9 + 0.2 * u[0]) / 6) * 6
        w = float(np.clip(long or 0.75, 0.5, 1.5)) * (0.86 + 0.2 * u[1])
        if h < 0.45:
            pillow(b, p, ax, ay, g - 0.05, w, float(np.clip(thick or 0.5, 0.3, 0.75)), 0.05 + max(0.09, min(h, 0.42) * 0.9, 0.3 * u[2] ** 2), color)
        elif h < 1.35:
            w = min(w, 1.1)
            if u[2] < 0.55:
                pillow(b, p, ax, ay, g - 0.05, w + 0.3, 0.54, 0.27, color * 0.94)
                body(b, p, ax, ay, g + 0.2, max(h - 0.2, 0.35), (w, 0.26), (w * 0.96, 0.2), color)
            else:
                tablet(b, p, ax, ay, g - 0.05, min(w, 0.75), 0.1, h + 0.05, color, u[3] < 0.75)
        elif h < 2.5:
            w = 0.62 + 0.16 * h
            pillow(b, p, ax, ay, g - 0.1, w * 1.6, w * 1.25, 0.38, color * 0.94)
            body(b, p, ax, ay, g + 0.28, h * 0.72 - 0.28, (w * 1.15, w * 0.8), (w * 1.05, w * 0.74), color)
            body(b, p, ax, ay, g + h * 0.72, 0.14, (w * 1.3, w * 0.95), (w * 1.3, w * 0.95), color, close=False)
            body(b, p, ax, ay, g + h * 0.72 + 0.14, h * 0.28 - 0.14, (w * 1.3, w * 0.95), (0.3, 0.12), color)
        else:
            shaft(b, p, ax, ay, g, h, float(np.clip(0.42 + 0.06 * h, 0.5, 0.85)), color, 0 if u[2] < 0.55 else 1 if u[2] < 0.8 else 2)


def north(S):
    build(S, "north")


def south(S):
    build(S, "south")
