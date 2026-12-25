"""The power network as OpenStreetMap has it, in the local frame. Data (c) OpenStreetMap contributors, ODbL.

read() gives (lines, points, areas), each a list of dict(id, tags, g) with shapely geometry in metres. The first call takes
some twenty seconds and keeps the result in MAD_RAW/power/osm.pkl.
"""
import pickle

import numpy as np
import shapely
from shapely.geometry import Polygon

from common import RAW, to_local

FILE = RAW / "power" / "osm.pkl"
EXTENT = 40900.0  # what the ground reaches
SHIFT = (0.65, -0.55)  # from the map to the aerial photographs and lidar, the same for the whole city
# Towers inside substations that the map lacks, read from the survey of 2017 and seen in the photograph of 2025: east, north,
# metres to keep clear around them, kind, height, which way it looks, and whether the line that ends beside it ends on it
LACKING = (
    (4757.1, -5078.6, 6.0, "strain", 36.75, (0.0, 1.0), False),  # Millbranch: no wires are left on it
    (8698.3, -1126.2, 6.0, "waist", 23.5, (-0.219, -0.976), True),  # Poplar Avenue
    (28608.3, 3374.2, 9.5, None, 85.6, (0.0, 1.0), False),  # Cordova: a radio mast, drawn with the others of the city
)


def _table(rows):
    g = shapely.from_wkb([bytes(r[2]) for r in rows])
    # All points in one call: a transformer is built each time
    g = shapely.transform(g, lambda c: np.stack(to_local(c[:, 0], c[:, 1]), 1) + SHIFT)
    out = []
    for r, q in zip(rows, g):
        if q.geom_type == "LineString" and q.is_ring and r[1].get("power") in ("substation", "plant", "generator"):
            q = Polygon(q)
        out.append(dict(id=int(r[0]), tags=dict(r[1]), g=q))
    return out


def read():
    if FILE.exists():
        return pickle.loads(FILE.read_bytes())
    import duckdb

    db = duckdb.connect()
    db.execute("set memory_limit='1500MB'; set threads=1")
    q = "select id, tags, geometry from '{}/osm/osm_{}.parquet' where tags['power'] {}"
    lines = db.execute(q.format(RAW, "lines", "in ('line', 'minor_line', 'cable')")).fetchall()
    points = db.execute(q.format(RAW, "points", "is not null")).fetchall()
    areas = db.execute(q.format(RAW, "areas", "is not null")).fetchall() + db.execute(q.format(RAW, "lines", "in ('substation', 'plant', 'generator')")).fetchall()
    out = _table(lines), _table(points), _table(areas)
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_bytes(pickle.dumps(out))
    return out


def key(c):
    """Corners of lines and the poles on them have exactly the same coordinates; this makes them comparable."""
    return round(c[0] * 20), round(c[1] * 20)


def volts(tags):
    """Highest voltage of a line or station, kV."""
    v = [float(x) for x in (tags.get("voltage") or "").replace(",", ";").split(";") if x.strip().replace(".", "").isdigit()]
    return max(v, default=0) / 1000


def circuits(tags):
    c = tags.get("circuits")
    if c and c.isdigit():
        return int(c)
    n = tags.get("cables")
    return max(1, int(n) // 3) if n and n.isdigit() else 1


def high_voltage(lines):
    """Overhead lines that carry power over a distance, without the busbars inside stations."""
    return [l for l in lines if l["tags"]["power"] == "line" and l["tags"].get("line") not in ("busbar", "bay") and max(map(abs, l["g"].bounds)) < 2 * EXTENT]


def stations(areas):
    """Substations with an outline, each once."""
    seen, out = set(), []
    for a in areas:
        if a["tags"].get("power") != "substation" or a["id"] in seen or a["g"].geom_type == "Point" or a["g"].area < 5:
            continue
        c = a["g"].centroid
        if any(abs(o["g"].centroid.x - c.x) < 3 and abs(o["g"].centroid.y - c.y) < 3 for o in out):
            continue
        seen.add(a["id"])
        out.append(a)
    return out
