"""Colours of the roofs as the aerial pictures show them: python pipeline/models/southmain/roofs.py [names...] measures them.

Whoever flies over South Main sees roofs first, and a roof is darker than its paint card: dust, tar and rain. So every flat or
sloping top of the finished models is laid over the albedo picture of June 2025, from which shadows and the lean of the
houses were taken out with the survey of 2017, and gets the middle colour of its area. What was built after the survey still
leans in that picture, and small roofs are blurred in it; there the photograph itself is read, moved by the lean of a roof of
that height, without the places that a taller part of the house hides. The result is
roofs.json, {building: {"r,g,b,material": {level: [r, g, b]}}}, where the level counts half metres above the plot's zero and
"any" stands for slopes and small pieces; weathered() gives the colours to a finished building.
"""
import functools
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
if __name__ == "__main__":
    sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]

from mesh_format import CLADDING, CONCRETE, CORRUGATED, MATTE, METAL, PAINT, STONE  # noqa: E402

CELL = 0.5
SOLID = (MATTE, PAINT, METAL, CONCRETE, CORRUGATED, STONE, CLADDING)
LEAN = lambda h: (0.9 + 0.49 * h, 1.0)  # metres east and north by which a roof of height h stands off its walls in the photograph
LUMA = np.array((0.2126, 0.7152, 0.0722))
WHITE = np.array((1.078, 0.988, 0.90))  # hue of the white membranes on old roofs, luminance 1
# Red, green and blue of the photograph on sunlit roofs, and what the albedo picture shows there: medians of 72,000 cells on
# houses that stood when the survey was flown.
SUN = (0, 119, 136, 153, 167, 185, 202, 217, 229, 255)
BARE = ((20, 90, 99, 110, 119, 133, 153, 186, 208, 212), (20, 88, 96, 105, 114, 128, 154, 184, 200, 204), (20, 87, 93, 100, 108, 123, 147, 173, 192, 196))


@functools.lru_cache(None)
def table():
    f = HERE / "roofs.json"
    return json.loads(f.read_text()) if f.exists() else {}


def weathered(p):
    """Gives the tops of a finished plot the colours of roofs.json."""
    looks = {tuple(map(int, k.split(","))): v for k, v in table().get(p.id, {}).items()}
    if not looks:
        return
    for m in (p.b, p.d):
        for q, c, n in zip(m.p, m.c, m.n):
            up = n[:, 1] > 0.6
            if up.any():
                key, level = np.round(c).astype(int), np.round(q[:, 1] * 2).astype(int)
                for k, colours in looks.items():
                    own = up & (key == k).all(1)
                    if own.any():
                        c[own, :3] = [colours.get(str(h), colours["any"]) for h in level[own]]


def linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)


def coded(c):
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - 0.055)


def read(name, e, n, bands=3):
    """Values of a raster at places in town."""
    import rasterio
    from common import RAW
    from rasterio.windows import from_bounds

    with rasterio.open(RAW / name) as f:
        w = from_bounds(e.min() - 3, n.min() - 3, e.max() + 3, n.max() + 3, f.transform).round_offsets().round_lengths()
        a = f.read(list(range(1, bands + 1)), window=w, boundless=True).astype(float)
        c, r = ~f.window_transform(w) * (e, n)
    return a[:, np.clip(r.astype(int), 0, a.shape[1] - 1), np.clip(c.astype(int), 0, a.shape[2] - 1)]


def tops(p):
    """The tops of one plot by colour and level: (colour and material, level, square metres, measured colour, share newer than the survey)."""
    from southmain.check import corners, from_above

    if not p.b.p:
        return []
    t = corners(p)
    tri = np.concatenate(p.b.i)
    n, c = np.concatenate(p.b.n), np.round(np.concatenate(p.b.c)).astype(int)
    x0, y0 = np.floor(t[..., :2].min((0, 1))) - 1
    x1, y1 = np.ceil(t[..., :2].max((0, 1))) + 1
    shape = (int((y1 - y0) / CELL), int((x1 - x0) / CELL))
    z, who = from_above(t, x0, y1, *shape)
    flat = np.ptp(t[..., 2], 1) < 0.02
    level = np.where(flat, np.round((t[:, 0, 2] - p.ground) * 2).astype(int), -999)
    keys, of = np.unique(np.column_stack([c[tri[:, 0]], level]), axis=0, return_inverse=True)
    roof = (n[tri[:, 0], 1] > 0.6) & np.isin(c[tri[:, 0], 3], SOLID)
    area = np.where((who >= 0) & roof[who] & (z > p.ground + 2.5), of.reshape(-1)[who], -1)
    inner = area >= 0
    for s in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # a cell in from every edge
        inner &= np.roll(area, s, (0, 1)) == area
    e, q = np.meshgrid(x0 + (np.arange(shape[1]) + 0.5) * CELL, y1 - (np.arange(shape[0]) + 0.5) * CELL)
    survey = read("lidar/r0_dsm_050.tif", e.ravel(), q.ravel(), 1).reshape(shape)
    hidden = np.zeros(shape, bool)
    for s in range(1, 60):  # taller parts to the west lean over what stands behind them
        hidden[:, s:] |= z[:, :-s] - z[:, s:] > s * CELL / 0.49 + 0.5
    rows = []
    for k in np.unique(area[inner]):
        m = inner & (area == k)
        size = m.sum() * CELL**2
        flat, (r, g, b, mat) = keys[k, 4] > -999, keys[k, :4]
        if size < (30 if flat else 120):  # little slopes tell more about sun and shade than about their colour
            continue
        if flat and mat == PAINT or g > max(r, b) + 10:  # painted steel, whose colour photographs from the street give, and plants
            continue
        old, bare = m & (np.abs(z - survey) < 1.0), m & ~hidden
        if old.sum() * CELL**2 >= 120 and old.sum() > 0.3 * m.sum():
            got = np.median(linear(read("imagery/r0_albedo.tif", e[old], q[old]) / 255), 1)
        elif bare.sum() * CELL**2 < 20:
            continue
        else:
            de, dn = LEAN(z[bare] - p.ground)
            raw = read("imagery/r0_2025_030.tif", e[bare] + de, q[bare] + dn)
            raw = np.median(raw[:, LUMA @ raw >= np.median(LUMA @ raw)], 1)  # the darker half may lie in shadow
            got = linear(np.array([np.interp(v, SUN, b) for v, b in zip(raw, BARE)]) / 255)
        if keys[k, 3] == METAL:  # part of what a metal roof sends up is sky
            got = np.sqrt(got * linear(keys[k, :3] / 255))
        elif LUMA @ got > 0.25 and np.ptp(coded(got)) < 0.14:  # a breath of green or blue on a white roof is haze
            got = 0.3 * got + 0.7 * (LUMA @ got) * WHITE
        rows.append((keys[k, :4], keys[k, 4], size, got, 1 - old.sum() / m.sum()))
    return rows


def measure(plots):
    """What belongs into roofs.json: only colours that are clearly off."""
    from southmain.site import ROW

    out = {}
    for p in plots:
        rows = [] if p.id in ROW else tops(p)  # measure.py took the roofs of the row from the same picture
        for key in sorted({tuple(k.tolist()) for k, *_ in rows}):
            mine = [r for r in rows if tuple(r[0].tolist()) == key]
            was = float(LUMA @ linear(np.array(key[:3]) / 255))
            levels = {}
            for _, h, size, got, new in mine:
                now = float(LUMA @ got)
                rgb = [int(x) for x in np.clip(np.round(coded(got) * 255), 8, 235)]
                keep = 0.87 < now / max(was, 1e-4) < 1.15
                print(f"{p.id:22s} {size:7.0f} m2 {str(list(key)):22s} level {h if h > -999 else 'any':>4} -> {str(rgb):16s} {was:.2f} -> {now:.2f} {'newer' if new > 0.7 else ''} {'' if keep else '*'}", flush=True)
                levels[h] = (size, list(key[:3]) if keep else rgb, keep)
            if all(keep for *_, keep in levels.values()):
                continue
            size, rgb, _ = levels.get(-999) or max(levels.values())
            out.setdefault(p.id, {})[",".join(map(str, key))] = {"any": rgb} | {str(h): v[1] for h, v in levels.items() if h > -999 and v[1] != rgb}
    return out


if __name__ == "__main__":
    from southmain.build import build

    known = {} if not sys.argv[1:] else {k: v for k, v in table().items() if k not in sys.argv[1:]}
    known |= measure(build(sys.argv[1:], weather=False))
    (HERE / "roofs.json").write_text("{\n" + ",\n".join(f' "{k}": {json.dumps(v)}' for k, v in sorted(known.items())) + "\n}\n")
