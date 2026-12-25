"""What grows where in the river parks: mown lawns, beds of tall grass and shrubs, and what must stay free of both.

    python pipeline/ground_detail/planting.py [preview.jpg]

writes planting.json for the builders of trees and grass, in metres east and north:
    lawn, bed    polygons [outline, hole, ...] inside the parks and outside all paving
    clear        paving, play areas, buildings and decks: no tree, shrub or blade of grass

In the aerial picture of June 2025 a lawn is even and a bed is speckled, because every plant in it throws a shadow; that
tells the two apart. Trees with a wide crown count as bed. onto() burns the result into the map of ground materials.
"""
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.features import rasterize, shapes
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import flyway  # noqa: E402
import hall  # noqa: E402
import quay  # noqa: E402
from shape import plan  # noqa: E402

# The parks, drawn round what was rebuilt: Tom Lee Park with the slope of Cutbank Bluff, Beale Street Landing, River Garden, Fourth Bluff Park
PARKS = {
    "tom lee": [(4, -574), (34, -574), (62, -600), (84, -622), (30, -690), (-10, -700), (-54, -676), (-150, -826), (-300, -1062), (-420, -1218), (-545, -1372), (-590, -1432), (-622, -1425), (-640, -1390), (-592, -1318), (-540, -1236), (-505, -1160), (-440, -1070), (-372, -958), (-318, -900), (-262, -842), (-204, -772), (-130, -686), (-72, -630), (-30, -580)],
    "landing": [(24, -500), (60, -478), (92, -452), (130, -420), (184, -372), (150, -366), (110, -402), (84, -410), (30, -452), (20, -470)],
    "garden": [(405, 192), (440, 186), (470, 262), (492, 330), (470, 352), (430, 330), (412, 262)],
    "bluff": [(498, 214), (536, 192), (560, 246), (520, 268)],
}
SHIFT = (0.82, -0.10)  # of the picture against the survey, see trace.py
CELL = 0.3
LAWN, ROUGH, ASPHALT, CONCRETE, GRAVEL, PAVERS, LITTER = 1, 2, 9, 10, 11, 12, 3
CODE = dict(asphalt=ASPHALT, court=ASPHALT, fines=GRAVEL, pebbles=GRAVEL, broken=GRAVEL, limestone=GRAVEL, chips=LITTER, mulch=LITTER, setts=PAVERS, brown=PAVERS, rollin=PAVERS, mat=PAVERS, tan=PAVERS, slate=PAVERS, flags=PAVERS)


def paving():
    """Every drawn surface with its material, and the floors at Beale Street Landing."""
    out = [(shapely.union_all([shapely.Polygon(p[0], p[1:]) for p in s["rings"]]).buffer(0), s["material"]) for s in plan() if s["material"] != "land"]
    return out + [(shapely.Polygon(hall.terrace()).buffer(0), "pale"), *[(shapely.Polygon(c).buffer(0), "pale") for c in hall.cuts()]]


def speckle(box):
    """Unevenness and greenness of the picture in a box, and the transform of its cells in ground coordinates."""
    from common import RAW

    w, s, e, n = box
    with rasterio.open(RAW / "imagery" / "r0_2025_030.tif") as f:
        win = rasterio.windows.from_bounds(w + SHIFT[0], s + SHIFT[1], e + SHIFT[0], n + SHIFT[1], f.transform).round_offsets().round_lengths()
        a = f.read(window=win).astype(np.float32)
        t = f.window_transform(win)
    light = a[:3].mean(0)
    mean = nd.gaussian_filter(light, 3.2)
    rough = np.sqrt(np.maximum(nd.gaussian_filter(light**2, 3.2) - mean**2, 0)) / (mean + 20)
    green = (a[3] - a[0]) / np.maximum(a[3] + a[0], 20)
    return rough, nd.gaussian_filter(green, 3.0), rasterio.Affine(t.a, 0, t.c - SHIFT[0], 0, t.e, t.f - SHIFT[1])


def rings(mask, t, least):
    """Outlines of the marked cells as simple polygons of at least so many square metres."""
    out = []
    for g, v in shapes(mask.astype(np.uint8), mask=mask, transform=t):
        p = shapely.Polygon(g["coordinates"][0], [h for h in g["coordinates"][1:] if shapely.Polygon(h).area > 12]).simplify(0.45)
        if v and p.area >= least:
            out.append(p)
    return out


def trace():
    # Shrubs may stand in the mulch below the Flyway, but nothing grows through its deck
    clear = shapely.union_all([*(g for g, m in paving() if m != "mulch"), flyway.deck().buffer(0.6)]).buffer(0.25).buffer(-0.25)
    found = {"lawn": [], "bed": []}
    for name, ring in PARKS.items():
        park = shapely.Polygon(ring)
        rough, green, t = speckle(park.buffer(6).bounds)
        free = rasterize([(shapely.difference(park, clear.buffer(0.35)), 1)], out_shape=rough.shape, transform=t).astype(bool)
        # Next to paving the picture is always uneven: look at the inside first and grow back out
        calm = nd.binary_opening((rough < 0.075) & free, iterations=3)
        lawn = nd.binary_propagation(nd.binary_dilation(calm, iterations=4), mask=free & (rough < 0.13)) & free
        lawn = nd.binary_closing(nd.binary_opening(lawn, iterations=3), iterations=4) & free
        big = nd.label(lawn)
        size = np.bincount(big[0].ravel()) * CELL**2
        lawn &= size[big[0]] > 90
        # Nobody mows the strip over the river bank
        shore = shapely.LineString(ring[13:]).buffer(2) if name == "tom lee" else shapely.Point(0, 0)
        for p in rings(lawn, t, 90):
            narrow = 2 * p.area / p.length < 9 and p.intersection(shore).area > 25
            found["bed" if narrow else "lawn"].append(p)
        found["bed"] += rings(nd.binary_opening(free & ~lawn & (green > 0.0), iterations=2), t, 14)
    found["lawn"] += [shapely.Polygon(p) for p in quay.GRASS.values()]
    pack = lambda p: [[[round(x, 1), round(y, 1)] for x, y in r.coords[:-1]] for r in (p.exterior, *p.interiors)]
    found["bed"] += [p for g, m in paving() if m == "mulch" for p in shapely.get_parts(shapely.difference(g, clear)) if p.geom_type == "Polygon" and p.area > 14]
    found["clear"] = shapely.get_parts(clear.simplify(0.25))
    (HERE / "planting.json").write_text(json.dumps({k: [pack(p) for p in v] for k, v in found.items()}, separators=(",", ":")) + "\n")
    return found


def onto(code, grid):
    """Burns the parks into a map of ground materials (codes of pipeline/surface.py), so that no blade of grass grows on paving."""
    known = json.loads((HERE / "planting.json").read_text())
    poly = lambda p: shapely.Polygon(p[0], p[1:]).buffer(0)
    for kind, value in (("bed", ROUGH), ("lawn", LAWN)):
        rasterize([(poly(p), value) for p in known[kind]], out=code, transform=grid)
    hard = paving()
    rasterize([(g.buffer(0.6), CODE.get(m, CONCRETE)) for g, m in hard if m not in ("chips", "mulch")], out=code, transform=grid, all_touched=abs(grid.a) > 1)
    rasterize([(g, LITTER) for g, m in hard if m in ("chips", "mulch")], out=code, transform=grid)
    return code


if __name__ == "__main__":
    got = trace()
    print({k: (len(v), round(sum(p.area for p in v))) for k, v in got.items()}, (HERE / "planting.json").stat().st_size)
