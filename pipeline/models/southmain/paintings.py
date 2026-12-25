"""Pictures on walls. The murals of South Main are works of living artists, so none of them is copied: what stands here in their
places is drawn anew, plain patterns of the same size and in the same colours, so that a corner keeps its look from down the street."""
from southmain.kit import *  # noqa: F403


def cell(*k):
    """A number from 0 to 1 that is always the same for the same place in a pattern."""
    h = 2166136261
    for i in k:
        h = ((h ^ (int(i) + 131)) * 16777619) & 0xFFFFFFFF
        h ^= h >> 15
    return ((h * 2654435761) & 0xFFFFFFFF) / 2**32


def arrows(f, s0, s1, h0, h1, tip, step=0.72, wide=0.36, gap=None, **look):
    """Broad stripes that point away from the middle of the wall on both sides; gap leaves a span free for a panel."""
    m = (s0 + s1) / 2 if gap is None else (gap[0] + gap[1]) / 2
    frame, out = box(s0, h0, s1, h1), []
    tall = max(h1 - tip, tip - h0) + 1
    for i in (-1, 1):
        half = box(s0, h0, m, h1) if i < 0 else box(m, h0, s1, h1)
        for k in range(int((s1 - s0) / 2 / step) + int(tall / step) + 2):
            x = m + i * k * step
            arm = [poly([(x, tip), (x + i * wide, tip), (x + i * (wide - tall), tip + j * tall), (x - i * tall, tip + j * tall)]) for j in (-1, 1)]
            out += [a.intersection(half) for a in arm]
    shape = shapely.union_all([a for a in out if not a.is_empty]).intersection(frame)
    if gap is not None:
        shape = shape.difference(box(gap[0], h0, gap[1], h1))
    f.sheet(shape, 0.012, **look)


def pixels(f, s0, s1, h0, h1, cols, rows, tones, seed=1, out=0.03):
    """A panel of squares in a few greys, light and dark in slow drifts. From afar only its mean colour is left."""
    f.wall(s0, s1, h0, h1, out - 0.015, **paint(*np.mean(tones, 0)))
    w, h = (s1 - s0) / cols, (h1 - h0) / rows
    kinds = [[] for _ in tones]
    for i in range(cols):
        for j in range(rows):
            x = 0.5 + 0.34 * np.sin(i * 0.62 + j * 0.31 + seed) + 0.2 * np.sin(j * 0.83 - i * 0.24) + 0.24 * (cell(seed, i, j) - 0.5)
            kinds[int(np.clip(x * len(tones), 0, len(tones) - 1))].append((s0 + i * w, s0 + (i + 1) * w, h0 + j * h, h0 + (j + 1) * h))
    for spots_, c in zip(kinds, tones):
        for a, b, y0, y1 in spots_:
            f.wall(a, b, y0, y1, out, fine=True, **paint(*c))


def quilt(f, s0, s1, h0, h1, cols, colors, seed=3, out=0.012):
    """Patchwork of squares, each cut into light and dark triangles: pinwheels, flying geese and plain cloth."""
    w = (s1 - s0) / cols
    rows = max(1, int(round((h1 - h0) / w)))
    h = (h1 - h0) / rows
    parts = {k: [] for k in range(len(colors))}
    for i in range(cols):
        for j in range(rows):
            x, y, r = s0 + i * w, h0 + j * h, cell(seed, i // 2 if cols > 3 else 0, j)
            ground = int(r * len(colors)) % len(colors)
            mark = (ground + 1 + int(cell(seed, i, j, 7) * (len(colors) - 1))) % len(colors)
            q = lambda a, b: (x + a * w, y + b * h)
            parts[ground].append(box(*q(0, 0), *q(1, 1)))
            kind = (i + 2 * j + int(3 * r)) % 3
            if kind == 0:
                parts[mark] += [poly([q(0, 0), q(0.5, 0), q(0.5, 0.5)]), poly([q(1, 0), q(1, 0.5), q(0.5, 0.5)]), poly([q(1, 1), q(0.5, 1), q(0.5, 0.5)]), poly([q(0, 1), q(0, 0.5), q(0.5, 0.5)])]
            elif kind == 1:
                parts[mark] += [poly([q(0.08, k / 3 + 0.03), q(0.92, k / 3 + 0.03), q(0.5, k / 3 + 0.3)]) for k in range(3)]
            else:
                parts[mark].append(poly([q(0.5, 0.08), q(0.92, 0.5), q(0.5, 0.92), q(0.08, 0.5)]))
    squares = [(shapely.MultiPolygon([a for a in v if len(a.exterior.coords) == 5 and abs(a.area - w * h) < 1e-6]), k) for k, v in parts.items()]
    marks = [(shapely.MultiPolygon([a for a in v if abs(a.area - w * h) >= 1e-6]), k) for k, v in parts.items()]
    painted(f, [(shape, paint(*colors[k])) for shape, k in squares + marks if not shape.is_empty], out)


def faded(f, s0, s1, h0, h1, clear=None):
    """Old wall painting, half gone: worn white over the brick, a low sun, hills and beams of light in browns and blues."""
    W, H = s1 - s0, h1 - h0
    q = lambda a, b: (s0 + a * W, h0 + b * H)
    frame = box(s0, h0, s1, h1)
    edge = [q(0, 0.04), q(0.13, 0), q(0.3, 0.05), q(0.52, 0.01), q(0.74, 0.06), q(1, 0.02), q(0.985, 0.3), q(1, 0.62), q(0.98, 1), q(0.7, 0.97), q(0.45, 1), q(0.2, 0.96), q(0.01, 1), q(0.02, 0.5)]
    worn = [poly([q(a, b), q(a + 0.05, b + 0.02), q(a + 0.07, b + 0.07), q(a + 0.02, b + 0.09), q(a - 0.02, b + 0.05)]) for a, b in ((0.1, 0.8), (0.34, 0.86), (0.63, 0.78), (0.9, 0.55), (0.78, 0.2), (0.2, 0.12))]
    ground = poly(edge).difference(shapely.union_all(worn))
    sun = shapely.Point(*q(0.33, 0.52)).buffer(0.36 * H, quad_segs=7)
    hill = lambda a, b, y, up, low=0.0: poly([q(a, low), q(b, low), *[q(b + (a - b) * t, y + up * 4 * t * (1 - t)) for t in np.linspace(0, 1, 9)]])
    beam = lambda a, b, w: poly([q(0.33 + a * 0.12, 0.52 + b * 0.2), q(0.33 + a, 0.52 + b - w), q(0.33 + a, 0.52 + b + w)])
    shapes = [(ground, (186, 178, 162)),
              (shapely.union_all([beam(0.62, 0.44, 0.045), beam(0.66, 0.2, 0.05), beam(-0.3, 0.42, 0.06), beam(-0.32, 0.12, 0.06)]), (142, 152, 166)),
              (sun, (128, 88, 72)),
              (shapely.Point(*q(0.33, 0.52)).buffer(0.25 * H, quad_segs=7).difference(shapely.Point(*q(0.36, 0.56)).buffer(0.17 * H, quad_segs=6)), (92, 66, 60)),
              (hill(-0.05, 0.62, 0.06, 0.3), (66, 74, 98)),
              (hill(0.42, 1.05, 0.04, 0.24), (92, 108, 134)),
              (hill(0.18, 0.86, 0.0, 0.14), (112, 82, 66))]
    keep = poly(edge).buffer(0).intersection(frame)
    keep = keep if clear is None else keep.difference(clear)
    painted(f, [(a.intersection(keep), paint(*c)) for a, c in shapes])
