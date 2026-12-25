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
# Lawns that OpenStreetMap lacks, traced in the aerial photograph of June 2025.
TRACED = {
    "music.overton": [[(6043.5, 346.5), (6073.0, 402.0), (6110.5, 443.0), (6170.0, 454.0), (6207.0, 439.5), (6210.5, 395.0), (6236.5, 343.0), (6214.5, 313.0), (6218.0, 276.0), (6236.5, 253.5),
                       (6236.5, 120.0), (6080.5, 120.0), (6043.5, 179.5), (6040.0, 224.0), (6028.5, 291.0)]],
    "music.pinkpalace": [[(9075.0, -2160.0), (9153.0, -2158.5), (9154.5, -2243.0), (9133.0, -2273.0), (9118.0, -2295.0), (9091.0, -2293.5), (9078.0, -2266.0), (9071.0, -2232.0), (9071.0, -2188.0)]],
    "music.campus": [[(11070.5, -2923.0), (11101.0, -2923.0), (11101.0, -2941.0), (11073.0, -2941.0)], [(11135.5, -2924.5), (11162.5, -2924.5), (11162.5, -2943.0), (11135.5, -2943.0)],
                     [(11046.0, -2953.0), (11137.0, -2953.0), (11138.5, -2972.0), (11136.5, -2996.0), (11118.0, -3008.0), (11096.0, -3006.5), (11089.0, -2996.0), (11074.0, -2969.0)]],
    "music.central": [[(3577.0, -1155.0), (3676.0, -1155.0), (3676.0, -1197.0), (3607.0, -1198.0), (3607.0, -1262.0), (3577.0, -1262.0)]],
}


def lawns(area, places, reach=REACH):
    """Mown ground of an area: what was traced for it, and what the map has within reach of its places (east, north), cut off there."""
    db = duckdb.connect()
    db.execute("LOAD spatial")
    rows = db.execute(f"select ST_AsWKB(geometry) from '{RAW}/osm/osm_areas.parquet' where {RULE}").fetchall()
    g = shapely.from_wkb([bytes(r[0]) for r in rows])
    g = shapely.transform(g, lambda p: np.column_stack(to_local(p[:, 0], p[:, 1])) + SHIFT)
    near = shapely.union_all([shapely.box(e - reach, n - reach, e + reach, n + reach) for e, n in places])
    return [shapely.intersection(x.buffer(0), near) for x in g[shapely.intersects(g, near)]] + [shapely.Polygon(r) for r in TRACED.get(area, ())]


def outlines(shapes, slack=0.3, least=6.0, gap=1.6):
    """One polygon for all ground that touches, as rings of corners. Strips narrower than twice the gap close: between a walk
    and a lawn runs a mown edge, and a small bed has its own plants already."""
    if not len(shapes):
        return []
    whole = shapely.union_all([shapely.make_valid(s).buffer(gap, join_style="mitre") for s in shapes]).buffer(-gap, join_style="mitre").simplify(slack)
    out = []
    for g in getattr(whole, "geoms", [whole]):
        if g.geom_type == "Polygon" and g.area > least:
            out.append([np.asarray(g.exterior.coords)[:-1], *(np.asarray(r.coords)[:-1] for r in g.interiors if shapely.Polygon(r).area > least)])
    return out
