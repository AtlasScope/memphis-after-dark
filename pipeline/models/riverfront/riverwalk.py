"""The Riverwalk on Mud Island: the lower Mississippi from Cairo to the Gulf in concrete, 30 inches to the mile, 1982.

The channel follows the lidar survey, the outlines were read off the lidar and the June 2025 aerial imagery (true to about
half a metre where trees leave a view, guessed between). The fine steps of the river bed are drawn after photographs: their
number and look are right, their single lines are not measured. The street plan of Memphis is made from OpenStreetMap at
the scale of the model and lies where the model river passes the city.
"""
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon
from skimage.measure import find_contours

from .kit import *
from .plants import mound
from .skin import Ground, bevel, edge, lay, rings_of

CHANNEL = np.array(load("channel.json")["channel"])

# Outline of the river model, north to south, west side then east side.
WEST = [(131.5, 523.5), (131, 519), (133, 515), (132, 511), (126, 509.5), (124.5, 506.5), (125, 504), (127, 502.5), (126.8, 498.5), (125, 494.5), (123.6, 490), (124.4, 487.6), (121.4, 486.6), (120.8, 483.6),
        (123.2, 481.2), (119.5, 480), (114.6, 477.8), (112.6, 474.5), (114, 471), (115.4, 468.5), (114.8, 465.5), (110, 461), (105.6, 457.5), (104.8, 452), (105, 447), (101, 445.6), (100.4, 441), (96.6, 438), (94.6, 433.6),
        (91, 429.4), (86.4, 426), (83.6, 421), (82, 414.6), (81.6, 406), (76, 401.4), (69.6, 397.4), (69.8, 392.4), (64.8, 388.6), (62.6, 385), (57.4, 382), (52.4, 378), (51, 372), (51.6, 366), (51.8, 362), (52.2, 358), (49.6, 353.6),
        (51, 349), (52.4, 344), (52, 339), (51.8, 334), (51, 328), (51.4, 322), (51.8, 317), (51.6, 311), (50.8, 306), (50.6, 301), (53, 296.4), (55, 291), (57.6, 287), (57.8, 283), (56.8, 278), (55.6, 272), (53.6, 266),
        (48.6, 262), (42.6, 259.4), (39.6, 256), (39.2, 251.6), (37.4, 247.6), (34.8, 243.6), (33.6, 237), (33, 231), (30.6, 227.4), (26.6, 226), (26.6, 221), (25.6, 215.4), (25.6, 211), (26.2, 207), (25.8, 203),
        (27.4, 198), (28.8, 193.6), (33, 192.6), (37.6, 192), (40.4, 188), (42.6, 184), (44, 178), (44.2, 170), (47, 163.4), (53, 158), (58, 155), (62, 151.4), (65.5, 149.5), (71, 151.5), (77, 152.4), (83, 151.4), (87, 148),
        (93, 147.4), (97, 145.4), (102.6, 143.4), (102.8, 139), (104, 136), (107, 131), (109.5, 128.4), (115, 125.8), (120, 120.8), (124.5, 115.4), (131, 112.8), (134, 110), (136.4, 106)]
EAST = [(134, 525.4), (139, 524.6), (141.4, 525.4), (142.8, 521), (142.6, 517), (144.2, 513.4), (143.4, 510), (138.6, 510.4), (134.6, 508.6), (134, 505.4), (136.4, 504.6), (135.6, 502), (131.4, 500.4), (130, 497), (128.6, 494), (128.6, 489.4), (130, 485),
        (128.8, 481.4), (125.6, 478.4), (126, 474), (123.4, 471.4), (120.6, 468), (119.6, 465), (115, 460.5), (110.6, 456), (109.4, 450), (110.6, 445.4), (109.4, 442), (105.4, 438.6), (103.4, 434), (100.6, 429), (95.6, 424.6),
        (91.4, 420), (88, 415), (87.4, 405), (83.6, 398.4), (77.6, 397.6), (76, 392), (72.6, 386.6), (69.6, 382.6), (64, 379.6), (66, 374), (66.4, 367), (64.4, 362), (60, 359), (59.6, 354), (62, 349), (61.6, 344), (60, 339), (61, 334), (61.8, 326),
        (61.6, 318), (63.6, 312), (63.4, 305), (61, 300), (63, 294.4), (67.4, 290), (69.4, 285), (67.4, 281), (68.4, 276), (65.6, 270), (58, 263.4), (50.6, 257), (50, 251), (47, 247), (44, 243), (41.4, 239), (39.6, 231), (38.6, 225), (36.4, 221),
        (36.4, 216), (34.4, 211), (36, 207), (38, 202), (40.2, 197.4), (43.6, 195), (45.6, 190), (49, 185), (51.4, 179), (51.4, 171), (53.6, 166), (59, 162.4), (64, 160), (67.4, 157.6), (74, 158), (80, 158), (86, 155), (88.6, 153.2), (92, 154),
        (100, 153), (107, 153), (111.6, 149.6), (113, 146), (112, 143), (111, 140), (109.6, 136.4), (112, 132.6), (118, 129.4), (124, 124.4), (128, 119.4), (134, 117), (140, 115.4), (145.6, 111)]
MODEL = Polygon(WEST + [(141, 101), (147, 103)] + EAST[::-1]).buffer(0).buffer(0.5).buffer(-0.5)

# Hard ground around it: plazas and the walk.
PLAZAS = [
    [(113, 524.5), (117, 527), (133, 528), (150, 523), (156.6, 511), (156, 503), (137.4, 505), (129.4, 499), (127.6, 489), (128.6, 481), (144, 476), (143, 467.4), (134, 461.4), (125, 455), (124.4, 451.6), (125.6, 441), (120.6, 433.4),
     (110, 430), (96, 428), (88, 436), (96, 447), (103.4, 458.6), (98.6, 466), (99, 478), (104, 494), (109, 509)],
    [(50, 385), (45.4, 375), (43.6, 365), (46, 360), (47.4, 355.6), (43, 351), (41, 343), (40.6, 336.4), (44.4, 329.6), (47.4, 322), (48.4, 316), (49.4, 304), (52, 294), (55, 283), (56, 275), (60, 270), (74, 268), (79.4, 270), (79.4, 276), (76, 289),
     (71.6, 300), (69.4, 312), (67, 317), (66, 325), (72, 329), (80, 333), (80, 336.4), (74, 341), (66.6, 345), (66.6, 357), (68.4, 364), (68, 377), (76, 380), (78, 390), (70, 396), (60, 388)],
    [(38.4, 261), (34, 257), (29, 238), (20.6, 210), (25, 195.6), (30.4, 190), (37.6, 187.4), (44.6, 176), (49, 176), (52, 186), (47, 197), (43, 206), (42, 215), (43, 228), (45, 238), (50, 245), (56, 250), (53, 258)],
    [(61.6, 157), (60.6, 151), (65.6, 144.6), (70, 138), (78, 137), (86, 130), (84, 120), (79.4, 111), (69, 108.6), (67.6, 103.6), (85, 97.6), (91, 98.5), (88, 112.5), (91.5, 114.6), (99.4, 101), (102, 105), (118, 111), (131, 106), (146, 114), (138, 119), (128, 127), (128.6, 130),
     (136, 131), (143, 137), (134.6, 155), (127, 146), (117, 148), (115, 153), (130, 162), (137, 166), (134, 173), (118, 171), (108, 174), (92, 175), (78, 176), (76, 170), (86, 168), (86, 160)],
]
# Memphis and New Orleans, laid flat into the paving where the river passes them; Lake Pontchartrain is a basin.
CITY = [(110.4, 455), (114, 454), (118, 450), (122.6, 449), (124.2, 441), (121, 434.6), (112.6, 431.6), (105.6, 432.6), (106, 437.4), (109.8, 441.8), (111, 445.6), (110, 450)]
RED = [(110.8, 456.6), (118, 455.4), (124.6, 451.6), (125.4, 441), (121.6, 433), (113, 430.2), (104.6, 431), (105.2, 437.6), (109.2, 442), (110.6, 445.6), (109.4, 450)]
CRESCENT = [(89, 153.4), (92, 154.2), (100, 153.2), (107, 153.2), (111.4, 149.6), (108, 148.6), (104, 149.4), (101.4, 147.6), (98, 149), (94, 151), (89, 151)]
LAKE = [(87, 163), (87.6, 158.6), (91, 156), (97, 154.6), (103, 154.4), (109, 155.8), (112.4, 158), (113.4, 161), (112.6, 165), (110, 169), (105, 172), (99, 173.4), (94, 172), (90, 168.6)]
MARSH = [
    [(126, 144.6), (129, 151), (133, 154.6), (138.4, 145), (141.6, 136.4), (137, 134.6), (131, 131), (127, 129), (124.6, 136)],
    [(103, 105.8), (115, 110.4), (118, 113), (116, 121), (108, 122.4), (101.6, 119)],
    [(134, 91), (136, 104), (131.6, 112.6), (138.6, 116.6), (146.6, 114.4), (151, 109), (155.6, 104), (154.4, 101), (148.6, 92.6), (145, 96.4), (140, 94.6)],
]
# The Gulf: outer edge of the pool, then the coast that stands in it.
BASIN = [(137, 162), (160, 121), (170, 92), (163, 70), (160, 64), (141, 56), (111, 65), (100, 82), (87, 111.4), (91, 114), (99.2, 101), (102, 105), (115, 111), (131, 105), (135, 96), (134, 89.4), (140, 94), (145, 96), (149, 92), (155, 101), (156, 105),
        (151, 109), (147, 115), (140, 117), (131, 120), (127, 127), (130, 129.6), (135, 130), (137, 135), (142.4, 136.4), (139, 145), (133, 155), (129, 151), (126, 144), (121, 145), (120, 149), (116, 148), (115, 152), (117, 154), (121, 154), (124, 157), (130, 161)]
WATER = 69.62 - NAVD

BRIDGES = [((130, 511.4), 11.6, -19), ((97, 432.9), 11, -19), ((58, 333.8), 10, -22), ((62.8, 282.2), 10.4, -18), ((42.2, 248.6), 10.4, -17), ((39.4, 195.6), 8.4, 60), ((74.9, 154.8), 8.6, 62), ((106.6, 139.8), 8.6, -20), ((114.8, 161), 12.4, 72)]
# White globes and planters seen from the air, and what the same spacing gives under the trees.
SEEN = [(134, 524.6), (144.7, 523.4), (132.9, 513.5), (141.1, 510.4), (135.4, 504), (120.9, 484.5), (113.3, 476.7), (125.9, 475.1), (114.1, 471.3), (111.8, 455.2), (106.3, 447), (102.8, 440.3), (72.4, 384.7), (55.3, 369.1), (51.1, 351.9), (57.9, 340.1), (53.2, 330.7),
        (61.1, 303.4), (55.6, 292.7), (68.4, 287.4), (43.7, 242.8), (37, 241.1), (28.8, 232.8), (36.9, 217.9), (26.3, 207.9), (33.9, 206.9), (32.5, 193), (87.3, 155.9), (79.2, 152.4), (99.4, 145.8), (112.4, 142.2), (109.7, 130.3), (119.1, 127.5), (126, 117.3), (135.9, 112.2)]
HIDDEN = [(94, 424), (80.4, 412), (90, 408), (78.6, 392.6), (68, 356), (49.4, 341), (63.4, 322), (50, 312), (54.4, 276.6), (69.4, 268), (47, 264), (41, 184), (53, 174), (45.4, 164), (60.4, 164), (56.4, 152.4), (103.6, 498), (110, 486), (118, 514)]

CREAM, BENCH, BED, DEEP, LIP = (205, 186, 162), (190, 165, 134), (160, 128, 92), (138, 108, 74), (138, 112, 88)
MAUVE, PAVER = (152, 134, 130), (126, 111, 110)
STEP = 0.024  # one contour step of the model, metres


def waves(x, y, seed):
    """Smooth random surface from -1 to 1, one bump per unit."""
    rng = np.random.default_rng(seed)
    t = rng.uniform(-1, 1, (64, 64))
    from scipy.ndimage import map_coordinates
    return map_coordinates(t, [np.mod(y, 64), np.mod(x, 64)], order=3, mode="grid-wrap")


def relief(bounds, cell=0.125):
    """Height of the river model in contour steps on a grid: 0 at the edge of the channel, negative in it."""
    from scipy.ndimage import distance_transform_edt, gaussian_filter

    e = np.arange(bounds[0], bounds[2], cell) + cell / 2
    n = np.arange(bounds[1], bounds[3], cell) + cell / 2
    ee, nn = np.meshgrid(e, n)
    line = np.asarray(shapely.segmentize(LineString(CHANNEL), 0.08).coords)
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    away, near = cKDTree_query(line, ee, nn)
    s = long[near]
    inside = shapely.contains_xy(MODEL, ee, nn)
    rim = distance_transform_edt(inside) * cell
    half = 0.62 + 0.24 * waves(s / 5.0, s * 0 + 3.3, 1)
    g = np.clip((away - half) / np.maximum(away - half + rim, 0.4), 0, 1)
    # Old river arms run along the river: the pattern is stretched along it and squeezed across.
    side = np.sign(waves(ee / 9, nn / 9, 5) + 0.01)
    drift = 0.75 * waves(s / 3.4, away / 0.95 * 1.0 + side * 7, 2) + 0.4 * waves(s / 1.5 + 9, away / 0.5 + side * 5, 3) + 0.35 * waves(ee / 2.2, nn / 2.2, 4)
    land = 0.35 + 2.9 * g ** 0.8 + 1.25 * drift * np.clip((away - half) / 0.7, 0, 1)
    bed = -1.75 * np.clip(1 - away / half, 0, 1) ** 0.8 + 0.3 * drift
    f = np.where(away < half, np.minimum(bed, 0.2), np.maximum(land, 0.2 + 0.2 * (away > half + 0.15)))
    return e, n, gaussian_filter(f, 1.5)


def cKDTree_query(line, ee, nn):
    from scipy.spatial import cKDTree

    d, k = cKDTree(line).query(np.stack([ee.ravel(), nn.ravel()], 1), workers=1)
    return d.reshape(ee.shape), k.reshape(ee.shape)


def above(e, n, f, level, tidy=0.055):
    """The area where a field exceeds a level, as polygons."""
    g = np.pad(f, 1, constant_values=-99.0)
    c = e[1] - e[0]
    lines = []
    for r in find_contours(g, level):
        p = np.stack([e[0] + (r[:, 1] - 1) * c, n[0] + (r[:, 0] - 1) * c], 1)
        if len(p) > 8:
            lines.append(LineString(p).simplify(tidy))
    parts = shapely.get_parts(shapely.build_area(shapely.MultiLineString(lines)))
    return shapely.make_valid(shapely.MultiPolygon([p for p in parts if p.area > 0.45]))


def tone(color, seed=0, amount=0.09):
    """Weathered concrete: the colour drifts from panel to panel."""
    base = np.asarray(color, float)
    return lambda e, n: base * (1 + amount * waves(e / 3.1 + seed, n / 3.1, 11) + amount * 0.7 * waves(e / 0.9, n / 0.9 + seed, 12))[:, None]


def river(b, height, part):
    """The concrete river inside `part`, in steps, from the bed up to its rim."""
    x0, y0, x1, y1 = MODEL.intersection(part).bounds
    e, n, f = relief((x0 - 1, y0 - 1, x1 + 1, y1 + 1))
    here = MODEL.intersection(part)
    levels = [-9, -0.9, 0.0, 1.0, 2.0, 3.0]
    colors = [DEEP, BED, BENCH, CREAM, tuple(np.array(CREAM) + 4), tuple(np.array(CREAM) + 9)]
    areas = [here] + [above(e, n, f, v).intersection(here) for v in levels[1:]]
    low = -0.13 - STEP * 4
    for k, (a, color) in enumerate(zip(areas, colors)):
        band = a.difference(areas[k + 1]) if k + 1 < len(areas) else a
        y = low + STEP * k
        lay(b, band, height, y, color=tone(color, k), uv=None)
        if k:
            for r in rings_of(a):
                # Where the step runs along the rim of the model there is no lip to draw.
                d = shapely.distance(here.boundary, shapely.points(r))
                free = d > 0.03
                for run in np.split(np.arange(len(r)), np.flatnonzero(~free)):
                    run = run[free[run]]
                    if len(run) > 1:
                        bevel(b, r[run], height, y, y - STEP + 0.002, 0.05, LIP if k > 1 else (128, 100, 72))
    edge(b, here, height, low - 0.02, 0.0, out=False, color=(122, 96, 76), ao=0.85)


def paving(b, height, part):
    """Bands of smooth mauve concrete along the river, brick paving beyond."""
    hard = shapely.union_all([Polygon(p).buffer(0) for p in PLAZAS] + [LineString(CHANNEL).buffer(7.0)]).buffer(1.0, join_style="mitre").buffer(-1.0, join_style="mitre")
    pool = Polygon(BASIN)
    hard = hard.difference(shapely.union_all([pool, MODEL, Polygon(LAKE)])).intersection(part)
    flats = shapely.union_all([Polygon(CITY), Polygon(CRESCENT)] + [Polygon(m).difference(pool) for m in MARSH])
    band = MODEL.simplify(0.9).buffer(1.5, join_style="mitre", mitre_limit=1.6).union(MODEL.buffer(0.35)).intersection(hard).difference(flats)
    lay(b, band, height, color=tone(MAUVE, 3, 0.05), mat=CONCRETE)
    bricks = hard.difference(band).difference(flats).difference(Polygon(RED))
    lay(b, bricks, height, color=tone(PAVER, 5, 0.08), mat=MIRROR, cell=4.0)
    b.uv[-1][:] = (1796.0, 0.0)  # the shader's mixed bricks, which follow the scene's own axes
    edge(b, hard.union(MODEL.intersection(part)).union(Polygon(LAKE).intersection(part)), height, -0.7, 0.0, color=(158, 138, 122), mat=CONCRETE)
    return hard, flats


def city_plan(fine, height, hard):
    """The streets of Memphis at 1:2112 on slate, as the model shows them."""
    import pyarrow.parquet as pq

    from common import RAW, to_local

    red = Polygon(RED).difference(Polygon(CITY)).difference(MODEL).intersection(hard)
    lay(fine, red, height, 0.004, color=tone((166, 110, 108), 2, 0.1), mat=CONCRETE)
    town = Polygon(CITY).difference(MODEL)
    lay(fine, town, height, 0.004, color=tone((142, 148, 152), 7, 0.08), uv=None)
    kinds = {"motorway": 0.10, "trunk": 0.085, "primary": 0.07, "secondary": 0.045}
    t = pq.read_table(RAW / "osm/osm_roads.parquet", columns=["tags", "geometry"], filters=[("xmin", ">", -90.09), ("xmax", "<", -89.72), ("ymin", ">", 34.95), ("ymax", "<", 35.28)])
    found = [(dict(tags).get("highway"), np.asarray(shapely.from_wkb(g).coords)[:, :2]) for tags, g in zip(t["tags"].to_pylist(), t["geometry"].to_pylist())]
    found = [(kind, p) for kind, p in found if kind in kinds]
    x, y = to_local(*np.concatenate([p for _, p in found]).T)
    q = np.stack([109.9 + (np.asarray(x) - 200) / 2112, 444.4 + np.asarray(y) / 2112], 1)
    ends = np.cumsum([len(p) for _, p in found])
    lines = {k: [] for k in kinds}
    for (kind, _), part in zip(found, np.split(q, ends[:-1])):
        lines[kind].append(LineString(part))
    # Cell by cell: one net of all streets with thousands of holes would take minutes to cut up.
    clear = town.buffer(-0.1)
    x0, y0, x1, y1 = town.bounds
    nets = {k: shapely.line_merge(shapely.union_all(v)).simplify(0.03) for k, v in lines.items() if v}
    streets = []
    for x in np.arange(np.floor(x0 / 2.5), np.ceil(x1 / 2.5)) * 2.5:
        for y in np.arange(np.floor(y0 / 2.5), np.ceil(y1 / 2.5)) * 2.5:
            cell = shapely.box(x, y, x + 2.5, y + 2.5).intersection(clear)
            if cell.is_empty:
                continue
            near = shapely.box(x - 0.2, y - 0.2, x + 2.7, y + 2.7)
            parts = [shapely.intersection(net, near).buffer(kinds[k] / 2, quad_segs=1, cap_style="flat") for k, net in nets.items()]
            net = shapely.union_all(parts).buffer(0.012, quad_segs=1).buffer(-0.012, quad_segs=1).simplify(0.01)
            streets += [g for g in shapely.get_parts(net.intersection(cell)) if g.geom_type == "Polygon" and g.area > 0.002]
    streets = shapely.MultiPolygon(streets)
    lay(fine, streets, height, 0.012, color=(206, 208, 204), uv=None)


def lake(b, height):
    """Lake Pontchartrain, a brown basin with a deeper round middle."""
    shape = rounded(LAKE)
    edge(b, shape, height, -0.4, 0.02, out=False, color=(150, 128, 108), mat=CONCRETE)
    lay(b, shape, height, -0.16, color=(118, 112, 88), mat=POOL)
    rim = shape.boundary.buffer(0.14).difference(shape.buffer(-0.02))
    lay(b, rim, height, 0.02, color=(196, 178, 156), mat=CONCRETE)


def marshes(b, height, part):
    """The delta: brown reeds and bays cast into the panels."""
    pool = Polygon(BASIN)
    for k, m in enumerate(MARSH):
        m = Polygon(m).difference(pool).difference(MODEL).intersection(part)
        if m.is_empty:
            continue
        x0, y0, x1, y1 = m.bounds
        e, n = np.arange(x0 - 0.5, x1 + 0.5, 0.125), np.arange(y0 - 0.5, y1 + 0.5, 0.125)
        ee, nn = np.meshgrid(e, n)
        f = waves(ee / 1.25, nn / 1.25, 21 + k) + 0.45 * waves(ee / 0.6, nn / 0.6, 31 + k)
        high = above(e, n, f, 0.12, 0.07).intersection(m)
        lay(b, m.difference(high), height, 0.0, color=tone((186, 158, 124) if k != 1 else (170, 150, 108), k), uv=None)
        lay(b, high, height, STEP, color=tone((160, 118, 78) if k != 1 else (140, 118, 70), k + 3), uv=None)
        for r in rings_of(high):
            bevel(b, r, height, STEP, 0.002, 0.045, (112, 84, 58))


def gulf(b, fine, ground, paved):
    """The Gulf of Mexico, a painted pool, with the promenade around it."""
    pool = Polygon(BASIN)
    lay(b, pool, lambda e, n: np.full(len(e), WATER), color=(104, 172, 158), mat=POOL, uv=None, cell=40)
    # The drawn ground slopes up to the edge over a metre or two; a painted apron covers it.
    apron = pool.difference(pool.buffer(-2.6))
    shore = lambda e, n: np.maximum(ground.soil(e, n) + 0.05, WATER - 0.02)
    lay(b, apron, shore, color=lambda e, n: np.where((ground.soil(e, n) > WATER + 0.25)[:, None], (176, 178, 162), (112, 166, 152)), uv=None, cell=1.3)
    lip = pool.buffer(0.3).difference(pool)
    lay(b, lip, ground, 0.1, color=(212, 200, 180), mat=CONCRETE)
    edge(b, pool, ground, -0.9, 0.1, out=False, color=(196, 186, 166), mat=CONCRETE)
    edge(b, pool.buffer(0.3), ground, -0.1, 0.1, color=(202, 190, 170), mat=CONCRETE)
    outer = [(137, 162), (160, 121), (170, 92), (163, 70), (160, 64), (141, 56), (111, 65), (100, 82), (87, 111.4)]
    walk = pool.buffer(4.7, join_style="mitre").difference(pool.buffer(0.3))
    open_side = LineString(outer).buffer(5.6, join_style="mitre")
    walk = walk.intersection(open_side).difference(shapely.union_all([Polygon(PLAZAS[3])]))
    lay(b, walk, ground, color=tone((182, 158, 132), 4, 0.06), mat=CONCRETE)
    edge(b, walk, ground, -0.8, 0.0, color=(176, 154, 130), mat=CONCRETE)
    # What is left between the coast and the plaza, so that no water painted on the aerial picture looks through.
    rest = pool.buffer(3.0, join_style="mitre", mitre_limit=2).difference(shapely.union_all([pool.buffer(0.3), walk, *paved, MODEL, Polygon(LAKE)])).buffer(-0.02).buffer(0.02)
    lay(b, rest, ground, -0.005, color=tone(MAUVE, 6, 0.05), mat=CONCRETE)
    rail = LineString(outer).parallel_offset(4.5, "left", join_style="mitre")
    pts = np.asarray(shapely.segmentize(rail, 6.0).coords)
    railing(fine, [(p[0], p[1], float(ground(*p))) for p in pts], h=1.0, post=2.0, kind="rails", color=(120, 112, 100))


def footbridge(b, at, long, turn, height):
    """Low humped bridge of tan concrete with solid sides."""
    f = Frame(*at, turn)
    y0 = float(height(*at))
    n = 6
    x = np.linspace(-long / 2, long / 2, n + 1)
    top = y0 + 0.08 + 0.75 * (1 - (2 * x / long) ** 2)
    kw = dict(color=(190, 162, 130), mat=CONCRETE)
    for k in range(n):
        for side in (-1, 1):
            u, v = ((x[k], x[k + 1]) if side < 0 else (x[k + 1], x[k])), side * 1.15
            t = (top[k], top[k + 1]) if side < 0 else (top[k + 1], top[k])
            drop = lambda s: max(-0.4, 0.75 * (1 - (2 * s / long) ** 2) - 0.42) if abs(s) < long * 0.36 else -0.4
            q = [f.at(u[0], v, y0 + drop(u[0])), f.at(u[1], v, y0 + drop(u[1])), f.at(u[1], v, t[1] + 0.34), f.at(u[0], v, t[0] + 0.34)]
            quad(b, q, uv=[(u[0] + 9, 0), (u[1] + 9, 0), (u[1] + 9, 1), (u[0] + 9, 1)], **kw)
            w = side * 0.93
            quad(b, [f.at(u[1], w, t[1]), f.at(u[0], w, t[0]), f.at(u[0], w, t[0] + 0.34), f.at(u[1], w, t[1] + 0.34)], **(kw | dict(ao=0.8)))
            quad(b, [f.at(u[0], v, t[0] + 0.34), f.at(u[1], v, t[1] + 0.34), f.at(u[1], w, t[1] + 0.34), f.at(u[0], w, t[0] + 0.34)], color=(206, 182, 152), mat=CONCRETE)
        quad(b, [f.at(x[k], -0.93, top[k]), f.at(x[k + 1], -0.93, top[k + 1]), f.at(x[k + 1], 0.93, top[k + 1]), f.at(x[k], 0.93, top[k])], color=(176, 150, 122), mat=CONCRETE)
        low = [y0 + max(-0.4, 0.75 * (1 - (2 * s / long) ** 2) - 0.42) if abs(s) < long * 0.36 else y0 - 0.4 for s in (x[k], x[k + 1])]
        quad(b, [f.at(x[k], -1.15, low[0]), f.at(x[k], 1.15, low[0]), f.at(x[k + 1], 1.15, low[1]), f.at(x[k + 1], -1.15, low[1])], color=(150, 128, 104), mat=CONCRETE, ao=0.5)
    for s in (-1, 1):  # the ends: a sill below the path, the thickness of the sides next to it
        for v0, v1, h0, h1 in ((-1.15, 1.15, -0.4, 0.08), (-1.15, -0.93, 0.08, 0.42), (0.93, 1.15, 0.08, 0.42)):
            a, c = f.at(s * long / 2, v0 * s, 0), f.at(s * long / 2, v1 * s, 0)
            a, c = (a, c) if v0 * v1 < 0 or s > 0 else (c, a)
            b.wall((a[0], a[2]), (c[0], c[2]), y0 + h0, y0 + h1, **kw)


def globes(b, fine, height, hard):
    """Black poles with white globes, planters beside every other one, reading boards along the river."""
    line, rng = LineString(CHANNEL), np.random.default_rng(1982)
    for i, p in enumerate(SEEN + HIDDEN):
        if not hard.buffer(0.3).contains(shapely.Point(p)):
            continue
        y = float(height(*p))
        lamp_post(b, p, y, h=3.5, globe=0.23, kcd=0.45, color=(30, 31, 32))
        if i % 2 == 0:
            m = np.array(p) + (1.1, -0.5)
            if hard.contains(shapely.Point(m)):
                y = float(height(*m))
                fine.lathe([(0.40, 0.0), (0.50, 0.75), (0.50, 0.82), (0.42, 0.82), (0.40, 0.7), (0.0, 0.7)], up(m, y), sides=14, color=(212, 202, 184), mat=CONCRETE)
                mound(fine, m, y + 0.68, 0.42, 0.52, (72, 82, 50), rng, sides=9, size=0.09, leaves=70)
    for s in np.arange(9.0, line.length, 19.0):
        q, r = np.asarray(line.interpolate(s).coords[0]), np.asarray(line.interpolate(s + 0.5).coords[0])
        t = (r - q) / np.linalg.norm(r - q)
        o = np.array([t[1], -t[0]]) * (1 if int(s / 19) % 2 else -1)
        ray = LineString([q, q + o * 14]).difference(MODEL.buffer(0.5))
        first = np.asarray(shapely.get_parts(ray)[0].coords[0]) if not ray.is_empty else None
        if first is None or not hard.contains(shapely.Point(first)):
            continue
        board(fine, first, float(height(*first)), -o)


def board(b, p, y, look):
    """A reading board: a leaning plate on a black post, its low edge towards the river."""
    look = np.asarray(look) / np.linalg.norm(look)
    side = np.array([look[1], -look[0]])
    b.box(up(p, y + 0.42), (0.16, 0.84, 0.1), yaw=float(np.arctan2(-side[1], side[0])), color=(32, 32, 33), mat=PAINT)
    c = np.asarray(p)
    pts = [up(c + look * 0.3 - side * 0.48, y + 0.78), up(c + look * 0.3 + side * 0.48, y + 0.78), up(c - look * 0.3 + side * 0.48, y + 1.02), up(c - look * 0.3 - side * 0.48, y + 1.02)]
    quad(b, pts[::-1] if np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))[1] < 0 else pts, color=(206, 176, 132), mat=PAINT)
    low = [np.subtract(q, (0, 0.03, 0)) for q in pts]
    quad(b, low if np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))[1] < 0 else low[::-1], color=(60, 40, 34), mat=PAINT)


def wedge(b, at, turn, y):
    """Tan concrete block with the park's sign, one side leaning back."""
    f = Frame(*at, turn)
    w, d0, d1, h = 1.25, 0.9, 0.35, 1.75
    kw = dict(color=(186, 160, 128), mat=CONCRETE)
    base, top = f.ring((-w, -d0), (w, -d0), (w, d0), (-w, d0)), f.ring((-w, -d1), (w, -d1), (w, d0), (-w, d0))
    for i in range(4):
        j = (i + 1) % 4
        quad(b, [up(base[i], y - 0.4), up(base[j], y - 0.4), up(top[j], y + h), up(top[i], y + h)], **kw)
    quad(b, [up(p, y + h) for p in top], **kw)
    a, c = np.array(f.at(0, -d0, y)), np.array(f.at(0, -d1, y + h))
    right, upward = np.subtract(f.at(1, 0, 0), f.at(0, 0, 0)), c - a
    mid = a + upward * 0.52
    for r, front, color in ((0.62, 0.012, (38, 112, 110)), (0.54, 0.02, (232, 222, 178))):
        sheet(b, Polygon([(0, -r), (r * 0.82, 0), (0, r), (-r * 0.82, 0)]), mid, right, upward, front, color=color, mat=PAINT)
    b.text("MUD", mid + upward / np.linalg.norm(upward) * 0.02, right, upward, 0.15, "rokkitt", 800, depth=0.026, color=(160, 44, 40), mat=PAINT)
    b.text("ISLAND", mid - upward / np.linalg.norm(upward) * 0.17, right, upward, 0.15, "rokkitt", 800, depth=0.026, color=(160, 44, 40), mat=PAINT)


NORTH = shapely.box(-50, 312.5, 400, 700)
SOUTH = shapely.box(-50, -400, 400, 312.5)


def build(part, bounds):
    """One half of the walk in scene axes: (main, fine). The skins belong to the fine mesh, the poles to the main one."""
    b, fine = MeshBuilder("riverwalk"), MeshBuilder("riverwalk-fine")
    b.ground = fine.ground = 71.0 - NAVD
    town = Polygon(CITY)
    ground = Ground(bounds, deep=[(MODEL, 0.25), (Polygon(LAKE), 0.17), (town, 0.0)])
    river(fine, ground, part)
    hard, flats = paving(fine, ground, part)
    if part is NORTH:
        city_plan(fine, ground, Polygon(PLAZAS[0]))
        wedge(fine, (121.6, 489.4), -62, float(ground(121.6, 489.4)))
    else:
        lay(fine, Polygon(CRESCENT).difference(MODEL), ground, color=tone((206, 204, 196), 2, 0.05), mat=CONCRETE)
        lake(fine, ground)
        marshes(fine, ground, part)
        gulf(fine, fine, ground, (hard, flats))
        wedge(fine, (96.4, 137), 200, float(ground(96.4, 137)))
    for at, long, turn in BRIDGES:
        if part.contains(shapely.Point(at)):
            footbridge(fine, at, long, turn, ground)
    globes(b, fine, ground, hard)
    return b, fine, ground
