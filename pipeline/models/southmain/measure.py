"""Reads the storefronts of South Main out of the 2017 lidar: python pipeline/models/southmain/measure.py

Writes row.json, which build.py uses, so this only has to run again when a building is added here. Every building gets its
own axes: the street front lies on v = 0 from u = 0 at its left end, seen from the street, and the house stands behind it.
Its roof is cut into level pieces wherever a cut saves the most error against the survey, what sticks out of them (lift
heads, chimneys, air handlers) is kept as boxes, and every piece gets the colour it has in the aerial survey of June 2025.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq
import pyproj
import rasterio
import shapely
from rasterio.windows import from_bounds
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import LOCAL_CRS, RAW, to_local  # noqa: E402

HERE = Path(__file__).resolve().parent
BOX = (-420, -1800, 560, -440)
MOVE = (0.65, -0.55)  # from OpenStreetMap and Overture to the lidar
CELL = 0.5
ROUGH = {"g136": 1.2, "g153": 3.2, "m410": 2.2, "m451": 2.0}  # outlines whose fronts jump back and forth: metres to smooth away
EAST, WEST = (0.87, -0.5), (-0.87, 0.5)  # which way fronts look where Main Street still follows the old town grid
NORTH, SOUTH = (0.5, 0.87), (-0.5, -0.87)

# Name in this package: first characters of the Overture id, and the side the street is on.
ROW = {
    "m263": ("6bde7a42", EAST), "m275": ("ec871ed6", EAST), "m285": ("84ba1f35", EAST), "m299": ("ba9044ed", EAST), "m303": ("7474a00e", EAST),
    "m311": ("f07b18a0", EAST), "m321": ("de735aa6", EAST), "m327": ("6b9b8f5b", EAST), "m335": ("45424b72", EAST), "m341": ("c4878667", EAST),
    "m345": ("39bdccba", EAST), "ambassador": ("ecf4a3bf", NORTH), "v85": ("2ee735ef", NORTH), "m361": ("1502afbf", EAST), "m363": ("adbed9f1", EAST),
    "m371": ("7a146eb8", EAST), "m383": ("734da865", EAST), "m385": ("c8ac8c2a", EAST), "m387": ("04d4a084", EAST), "m409": ("5e605d6e", EAST),
    "m413": ("5289c5a1", EAST), "m417": ("50a24655", EAST), "m421": ("adb864fc", EAST), "m431": ("f1476355", EAST), "h44": ("5ed21a57", NORTH), "h46": ("145064c0", NORTH),
    "m300": ("f0d9cbd6", WEST), "m302": ("b6d4ce30", WEST), "m310": ("e62108f1", WEST), "m314": ("71745cfb", WEST), "m316": ("836824ef", WEST),
    "m322": ("ba65372a", WEST), "v104": ("7d063b07", NORTH), "m338": ("27689d9a", WEST), "m340": ("5b0442c1", WEST), "m344": ("f2778ab1", WEST),
    "m346": ("995f6b35", WEST), "m372": ("b03de42a", WEST), "m376": ("a46a0f2c", WEST), "m378": ("4de2168a", WEST), "m382": ("19c256dc", WEST),
    "m390": ("e36e187d", WEST), "m396": ("19d5fe84", WEST), "m410": ("8c9dc711", WEST), "m414": ("36a4fc20", WEST), "m416": ("4a59c4f1", WEST),
    "legacy": ("f26ad634", WEST), "h115": ("7532ca55", NORTH),
    "m451": ("94e92138", (0.96, 0.28)), "arrive": ("401a4978", (1, 0)), "m481": ("4e618e01", (1, 0)), "m487": ("5fd5c881", (1, 0)), "m493": ("1e18c3e7", (1, 0)),
    "m495": ("35cb97a6", (1, 0)), "m505": ("43c275e2", (1, 0)), "m509": ("11825f4f", (1, 0)), "m511": ("5b500d01", (1, 0)), "m515": ("17167cbb", (1, 0)),
    "m517": ("0d39e326", (1, 0)), "m523": ("abac9f71", (1, 0)), "m525": ("09717546", (1, 0)), "m531": ("96c7fc94", (1, 0)),
    "m492": ("aebfb32d", (-1, 0)), "m496": ("9bab3ad9", (-1, 0)), "m498": ("a7440a26", (-1, 0)), "m500": ("13a88fa0", (-1, 0)), "m502": ("4519b4f1", (-1, 0)),
    "m506": ("64e001b2", (-1, 0)), "m508": ("f03e048b", (-1, 0)), "m510": ("971f111f", (-1, 0)), "m514": ("7e9d37ac", (-1, 0)), "m516": ("485212ab", (-1, 0)),
    "m518": ("d7904a08", (-1, 0)), "m520": ("10891a1b", (-1, 0)), "m522": ("778277d8", (-1, 0)), "m524": ("a133927c", (-1, 0)), "m530": ("3b43f833", (-1, 0)),
    "g106": ("b3fb0220", (0, -1)), "g116": ("653663e7", (0, -1)), "g124": ("10471fa1", (0, -1)), "vault": ("649d9c99", (0, -1)), "g136": ("d9bbd835", (0, -1)),
    "g125": ("3c3fb2b1", (0, 1)), "g137": ("3f772c1c", (0, 1)), "g153": ("ecfbbec0", (0, 1)), "g154": ("37083014", (0, -1)), "g78": ("3d13dae1", (0, -1)),
    "g80": ("7ccf857b", (0, -1)), "firehouse": ("e3cd8109", (-1, 0)), "arcaderow": ("776e50f1", (-1, 0)), "m574": ("04bbc7db", (-1, 0)), "m580": ("f011163f", (-1, 0)),
    "m608": ("09d6fae3", (-1, 0)), "m612": ("f3202fea", (-1, 0)), "m618": ("66ad7ac3", (-1, 0)), "stpaul": ("6a025343", (0, -1)), "bbq": ("fc3b2f01", (0, 1)),
    "f408": ("c761037f", WEST), "f420": ("cd530444", WEST), "f436": ("6cf0730c", WEST), "f415": ("4e796f72", EAST), "f345": ("4a056f69", EAST), "f485": ("1aed4199", (1, 0)),
    "f352": ("8b544d0d", WEST), "f364": ("ce6d8e60", WEST), "f374": ("47d32eb8", WEST),
}


def window(path, box):
    with rasterio.open(RAW / path) as f:
        w = from_bounds(*box, f.transform).round_offsets().round_lengths()
        z = f.read(1, window=w).astype(float)
        z[z == f.nodata] = np.nan
        return z, f.window_transform(w)


def sample(grid, e, n):
    z, t = grid
    c, r = ~t * (np.asarray(e, float), np.asarray(n, float))
    r, c = np.floor(r).astype(int), np.floor(c).astype(int)
    ok = (r >= 0) & (c >= 0) & (r < z.shape[0]) & (c < z.shape[1])
    return np.where(ok, z[np.clip(r, 0, z.shape[0] - 1), np.clip(c, 0, z.shape[1] - 1)], np.nan)


def outlines(prefixes):
    """Building outlines by the first characters of their id, moved onto the lidar."""
    inv = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True).transform
    lo, la = inv([BOX[0], BOX[2]], [BOX[1], BOX[3]])
    t = pq.read_table(RAW / "overture" / "building.parquet", columns=["id", "bbox", "geometry"])
    b = t["bbox"].combine_chunks()
    f = lambda k: pc.struct_field(b, k)
    t = t.filter(pc.and_(pc.and_(pc.greater(f("xmax"), lo[0]), pc.less(f("xmin"), lo[1])), pc.and_(pc.greater(f("ymax"), la[0]), pc.less(f("ymin"), la[1]))))
    out = {}
    for i, g in zip(t["id"].to_pylist(), t["geometry"].to_pylist()):
        if i[:8] in prefixes:
            g = shapely.transform(shapely.from_wkb(g), lambda c: np.stack(to_local(c[:, 0], c[:, 1]), 1) + MOVE)
            out[i[:8]] = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
    return out


def colours():
    """Roof colours: reads the 1.2 m picture where the aeroplane saw a point at a given height above the ground."""
    sys.path.insert(0, str(RAW / "imagery"))
    from lean_reader import Lean

    lean = Lean("2025")
    with rasterio.open(RAW / "imagery" / "r1_albedo.tif") as f:
        w = from_bounds(*BOX, f.transform).round_offsets().round_lengths()
        rgb, t = f.read([1, 2, 3], window=w), f.window_transform(w)

    def look(e, n, h):
        x, y = lean.image(e, n, h)
        c, r = ~t * (x, y)
        q = rgb[:, np.clip(r.astype(int), 0, rgb.shape[1] - 1), np.clip(c.astype(int), 0, rgb.shape[2] - 1)]
        return [int(k) for k in np.median(q, axis=1)]

    return look


def front(g, away, rough=0.5):
    """The long straight side that looks away from the house in a given direction, left end first."""
    r = np.asarray(shapely.geometry.polygon.orient(g).simplify(rough).exterior.coords)[:-1]
    e = np.roll(r, -1, 0) - r
    long = np.hypot(*e.T)
    n = np.stack([e[:, 1], -e[:, 0]], 1) / long[:, None]
    good = np.where(n @ np.asarray(away, float) / np.hypot(*away) > 0.85, long, 0)
    k = max((j for j in range(len(r)) if good[j] > 0.45 * good.max()), key=lambda j: float((r[j] + r[(j + 1) % len(r)]) @ np.asarray(away)))
    return r[k], r[(k + 1) % len(r)]


def cost(v):
    return float(np.sum(np.abs(v - np.median(v)))) * CELL**2 if len(v) else 0.0


def pieces(h, box, least=10.0, wide=3):
    """Cuts a height field into level rectangles (row0, row1, column0, column1), best cut first."""
    done, todo = [], [box]
    while todo:
        r0, r1, c0, c1 = todo.pop()
        q = h[r0:r1, c0:c1]
        whole, best = cost(q[np.isfinite(q)]), (least, None)
        if len(done) + len(todo) < 26:
            for axis, n in ((0, r1 - r0), (1, c1 - c0)):
                for k in range(wide, n - wide + 1):
                    a, b = (q[:k], q[k:]) if axis == 0 else (q[:, :k], q[:, k:])
                    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
                    if min(len(a), len(b)) < 16:
                        continue
                    gain = whole - cost(a) - cost(b)
                    if gain > best[0] and abs(np.median(a) - np.median(b)) > 0.4:
                        best = (gain, (axis, k))
        if best[1] is None:
            done.append((r0, r1, c0, c1))
        else:
            axis, k = best[1]
            todo += [(r0, r0 + k, c0, c1), (r0 + k, r1, c0, c1)] if axis == 0 else [(r0, r1, c0, c0 + k), (r0, r1, c0 + k, c1)]
    return done


def survey(g, away, dsm, dtm, look, rough):
    a, c = front(g, away, rough)
    width = float(np.hypot(*(c - a)))
    t = (c - a) / width
    # Some outlines include an awning or the pavement: the front is where the house begins.
    s, d = np.meshgrid(np.arange(0.75, width - 0.5, 0.5), np.arange(0.0, 7.0, 0.25))
    e, n = a[0] + t[0] * s - t[1] * d, a[1] + t[1] * s + t[0] * d
    line = np.nanmedian(sample(dsm, e, n) - np.nanmedian(sample(dtm, a[0] + t[0] * s[0] + t[1] * 1.6, a[1] + t[1] * s[0] - t[0] * 1.6)), axis=1)
    back = float(d[np.argmax(line > 0.7 * np.median(line[14:])), 0])
    if 0.8 < back < 4:
        print(f"  front lies {back:.2f} m behind the outline, {line[1]:.1f} m high there")
        a, c = a + np.array([-t[1], t[0]]) * back, c + np.array([-t[1], t[0]]) * back
    m = np.array([[t[0], t[1]], [-t[1], t[0]]])  # world to (u, v)
    plan = shapely.transform(g, lambda p: (p - a) @ m.T).simplify(max(0.35, rough / 2)).intersection(shapely.box(-99, 0, 99, 99))
    plan = max(getattr(plan, "geoms", [plan]), key=lambda q: q.area)
    u0, v0, u1, v1 = plan.bounds
    u, v = np.meshgrid(np.arange(u0 - 1, u1 + 1, CELL) + CELL / 2, np.arange(v0 - 1.5, v1 + 1, CELL) + CELL / 2)
    p = np.stack([u.ravel(), v.ravel()], 1) @ m + a
    pave = float(np.nanmedian(sample(dtm, *(np.stack([np.linspace(1, width - 1, 20), np.full(20, -1.6)], 1) @ m + a).T)))
    z = sample(dsm, p[:, 0], p[:, 1]).reshape(u.shape) - pave
    inside = shapely.contains_xy(plan.buffer(-0.7), u, v)
    h = np.where(inside, ndimage.median_filter(np.nan_to_num(z), 3), np.nan)
    box = lambda r0, r1, c0, c1: shapely.box(u[0, 0] - CELL / 2 + c0 * CELL, v[0, 0] - CELL / 2 + r0 * CELL, u[0, 0] - CELL / 2 + c1 * CELL, v[0, 0] - CELL / 2 + r1 * CELL)
    cuts = pieces(h, (0, h.shape[0], 0, h.shape[1]))
    levels = [[box(*q).intersection(plan), float(np.nanmedian(h[q[0]:q[1], q[2]:q[3]]))] for q in cuts if np.isfinite(h[q[0]:q[1], q[2]:q[3]]).sum() > 4]
    levels = [q for q in levels if q[0].area > 1.0]
    # Neighbours of nearly the same height become one piece again.
    k = 0
    while k < len(levels):
        for j in range(k + 1, len(levels)):
            if abs(levels[k][1] - levels[j][1]) < 0.3 and levels[k][0].buffer(0.05).intersection(levels[j][0]).area > 0.1:
                x, y = levels[k], levels.pop(j)
                levels[k] = [shapely.union_all([x[0], y[0]]).buffer(0.01).buffer(-0.01), (x[1] * x[0].area + y[1] * y[0].area) / (x[0].area + y[0].area)]
                k = -1
                break
        k += 1
    out, things = [], []
    for shape, y in levels:
        for s in getattr(shape, "geoms", [shape]):
            if s.area < 1.5:
                continue
            here = shapely.contains_xy(s, u, v) & inside
            edge = here & ~shapely.contains_xy(s.buffer(-1.3), u, v)
            lip = float(np.percentile(z[edge], 70)) - y if edge.sum() > 6 else 0.3
            ring = np.asarray(shapely.geometry.polygon.orient(s.simplify(0.12)).exterior.coords)[:-1]
            out.append({"ring": np.round(ring, 2).tolist(), "h": round(y, 2), "lip": round(float(np.clip(lip, 0.15, 1.6)), 2)})
            top = shapely.contains_xy(s.buffer(-1.0), u, v) & inside
            if top.sum() > 4:
                q = np.stack([u[top], v[top]], 1) @ m + a
                out[-1]["roof"] = look(q[:, 0], q[:, 1], y)
            over = here & shapely.contains_xy(s.buffer(-1.0), u, v) & (z > y + 0.8)
            lab, n = ndimage.label(over)
            for i in range(1, n + 1):
                q = lab == i
                if q.sum() * CELL**2 < 1.4:
                    continue
                x0, x1, y0, y1 = u[q].min() - CELL / 2, u[q].max() + CELL / 2, v[q].min() - CELL / 2, v[q].max() + CELL / 2
                fill = q.sum() * CELL**2 / ((x1 - x0) * (y1 - y0))
                things.append([round(float(k), 2) for k in ((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) * min(1, fill**0.5 + 0.1), (y1 - y0) * min(1, fill**0.5 + 0.1), y, np.percentile(z[q], 75))])
    things.sort(key=lambda q: -q[2] * q[3])
    line = (v > -0.6) & (v < 1.1)
    crown = [round(float(np.nanmax(np.where(line & (np.abs(u - k) < 0.3), z, np.nan))), 1) for k in np.arange(0.25, width, 0.5)]
    e, n = a
    return {"e": round(float(e), 2), "n": round(float(n), 2), "turn": round(float(np.degrees(np.arctan2(t[1], t[0]))), 2), "ground": round(pave, 2), "width": round(width, 2),
            "crown": crown, "levels": out, "things": things[:14]}


def main():
    dsm, dtm = window("lidar/r0_dsm_050.tif", BOX), window("lidar/r0_dtm_050.tif", BOX)
    shapes = outlines({i for i, _ in ROW.values()})
    look, rows = colours(), {}
    for name, (i, away) in ROW.items():
        if i not in shapes:
            print("no outline:", name, i)
            continue
        rows[name] = survey(shapes[i], away, dsm, dtm, look, ROUGH.get(name, 0.5))
        r = rows[name]
        print(f"{name:10s} {r['width']:5.1f} m  ground {r['ground']:.1f}  top {max(r['crown']):.1f}  " + " ".join(f"{q['h']:.1f}+{q['lip']:.1f}" for q in r["levels"]) + f"  things {len(r['things'])}", flush=True)
    text = ",\n".join(f"{json.dumps(k)}: {json.dumps(v, separators=(',', ':'))}" for k, v in rows.items())
    (HERE / "row.json").write_text("{\n" + text + "\n}\n")


if __name__ == "__main__":
    main()
