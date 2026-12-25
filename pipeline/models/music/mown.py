"""Kept ground: the pavings of the models and, from OpenStreetMap, the lawns, graves, fairways and pitches about them.

The app grows weeds and high grass wherever the aerial photograph is green. It knows better near downtown, where
pipeline/surface.py has mapped the ground, but not here: without this list broomsedge stands on the lawn of Graceland.
"""
import duckdb
import numpy as np
import shapely

from common import RAW, to_local

RULE = "tags['landuse'] in ('grass', 'cemetery') or tags['leisure'] = 'pitch' or tags['golf'] in ('fairway', 'green', 'tee')"
SHIFT = (0.65, -0.55)  # OpenStreetMap to the lidar and the aerial photograph
REACH = 260.0  # metres round the origin of a sheet


def lawns(places, reach=REACH):
    """Mown ground within reach of any of the places (east, north), cut off there."""
    db = duckdb.connect()
    db.execute("LOAD spatial")
    rows = db.execute(f"select ST_AsWKB(geometry) from '{RAW}/osm/osm_areas.parquet' where {RULE}").fetchall()
    g = shapely.from_wkb([bytes(r[0]) for r in rows])
    g = shapely.transform(g, lambda p: np.column_stack(to_local(p[:, 0], p[:, 1])) + SHIFT)
    near = shapely.union_all([shapely.box(e - reach, n - reach, e + reach, n + reach) for e, n in places])
    return [shapely.intersection(x.buffer(0), near) for x in g[shapely.intersects(g, near)]]


def outlines(shapes, slack=0.3, least=6.0):
    """One polygon for all ground that touches, as rings of corners. Small gaps between pavings close: a bed of a square metre
    has its own plants already."""
    if not len(shapes):
        return []
    whole = shapely.union_all([shapely.make_valid(s).buffer(0.15, join_style="mitre") for s in shapes]).buffer(-0.15, join_style="mitre").simplify(slack)
    out = []
    for g in getattr(whole, "geoms", [whole]):
        if g.geom_type == "Polygon" and g.area > least:
            out.append([np.asarray(g.exterior.coords)[:-1], *(np.asarray(r.coords)[:-1] for r in g.interiors if shapely.Polygon(r).area > least)])
    return out
