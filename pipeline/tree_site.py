"""What surrounds a tree: buildings, carriageways, water and land use. Decides where it may stand and what it is likely to be.

Vector data from OpenStreetMap and Overture lies 0.65 m west and 0.55 m north of the lidar and the aerial pictures
(measured on downtown buildings), so everything is moved by that much first. Buildings come from the city builder, which
knows what was torn down and has fitted each outline on its own.
"""
from __future__ import annotations

import numpy as np
import shapely

from building_sources import buildings, replaced
from common import LOCAL_CRS, RAW

SHIFT = (0.65, -0.55)
# Half the width of the carriageway in metres where nothing better is tagged.
HALF = {
    "motorway": 6.5, "motorway_link": 3.4, "trunk": 6.5, "trunk_link": 3.4, "primary": 6.6, "primary_link": 3.2, "secondary": 6.0, "secondary_link": 3.2,
    "tertiary": 5.2, "tertiary_link": 3.0, "residential": 4.2, "unclassified": 3.8, "living_street": 3.4, "service": 2.4, "busway": 3.4, "track": 1.6,
    "footway": 0.9, "cycleway": 1.6, "path": 0.6, "pedestrian": 2.5, "steps": 1.0,
}
STREET = ("residential", "tertiary", "secondary", "primary", "unclassified", "living_street", "trunk")


def _db():
    import duckdb

    c = duckdb.connect()
    c.execute("LOAD spatial")
    c.execute("SET memory_limit='1500MB'; SET threads=2")
    return c


def _local(wkb):
    import pyproj

    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    g = shapely.from_wkb([bytes(w) for w in wkb])
    return shapely.transform(g, lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1) + SHIFT)


def water_share(box, cell):
    """Share of every cell of a rectangle that is mapped water, rows from the north."""
    from rasterio.features import rasterize
    from rasterio.transform import from_origin

    w, s, e, n = _box(box)
    g = _db().execute(
        f"select ST_AsWKB(geometry) g from '{RAW}/overture/water.parquet' where bbox.xmax > {w} and bbox.xmin < {e} and bbox.ymax > {s} and bbox.ymin < {n} "
        "and ST_GeometryType(geometry) in ('POLYGON','MULTIPOLYGON') and class not in ('swimming_pool', 'shoal')"
    ).fetchnumpy()["g"]
    k = 3
    H, W = round((box[3] - box[1]) / cell), round((box[2] - box[0]) / cell)
    a = rasterize([(p, 1) for p in _local(g)], out_shape=(H * k, W * k), transform=from_origin(box[0], box[3], cell / k, cell / k), dtype="uint8")
    return a.reshape(H, k, W, k).mean((1, 3), dtype=np.float32)


def _box(box):
    """The local rectangle in longitude and latitude, a little enlarged."""
    import pyproj

    t = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True)
    x, y = t.transform([box[0], box[2], box[0], box[2]], [box[1], box[1], box[3], box[3]])
    return min(x) - 0.001, min(y) - 0.001, max(x) + 0.001, max(y) + 0.001


def _walls(box, mapped):
    """Outlines of the buildings as the city draws them; under a hand-made model the mapped ones."""
    drawn = np.array(buildings((box[0] - 120, box[1] - 120, box[2] + 120, box[3] + 120))[1], dtype=object)
    by_hand = shapely.STRtree(replaced()).query(shapely.centroid(mapped), predicate="within")[0]
    return np.concatenate([drawn, mapped[np.unique(by_hand)]])


class Site:
    """Everything a tree must keep clear of within one rectangle."""

    def __init__(self, box):
        c = _db()
        w, s, e, n = _box(box)
        inside = f"bbox.xmax > {w} and bbox.xmin < {e} and bbox.ymax > {s} and bbox.ymin < {n}"
        inside2 = f"xmax > {w} and xmin < {e} and ymax > {s} and ymin < {n}"
        q = lambda sql: c.execute(sql).fetchnumpy()
        self.buildings = _walls(box, _local(q(f"select ST_AsWKB(geometry) g from '{RAW}/overture/building.parquet' where {inside}")["g"]))
        deck = "coalesce(tags['bridge'], 'no') <> 'no'"
        r = q(
            f"select tags['highway'] h, try_cast(tags['lanes'] as double) l, try_cast(regexp_extract(tags['width'], '[0-9.]+') as double) w, tags['oneway'] o, "
            f"{deck} b, tags['tunnel'] is not null t, ST_AsWKB(geometry) g from '{RAW}/osm/osm_roads.parquet' "
            f"where {inside2} and ST_GeometryType(geometry) = 'LINESTRING' and tags['highway'] is not null"
        )
        kinds = np.array([str(k) for k in r["h"]])
        lanes, width = np.ma.filled(r["l"].astype(float), np.nan), np.ma.filled(r["w"].astype(float), np.nan)
        half = np.array([HALF.get(k, 0) for k in kinds], float)
        single = np.isin(kinds, ("motorway", "trunk", "primary", "secondary")) & (np.array([str(o) for o in r["o"]]) == "yes")
        half = np.where(single, half * 0.72, half)
        half = np.where(np.isfinite(lanes) & (half > 2), np.clip(lanes * 1.75 + 0.4, 2.2, 14), half)
        half = np.where(np.isfinite(width) & (width > 1) & (width < 30), width / 2, half)
        t = q(f"select {deck} b, tags['tunnel'] is not null t, ST_AsWKB(geometry) g from '{RAW}/osm/osm_rail.parquet' where {inside2} and ST_GeometryType(geometry) = 'LINESTRING' and tags['railway'] in ('rail', 'tram', 'light_rail', 'monorail')")
        kinds = np.r_[kinds, np.full(len(t["g"]), "rail")]
        half = np.r_[half, np.full(len(t["g"]), 2.4)]
        lines = _local(np.concatenate([r["g"], t["g"]]))
        bridge, tunnel = np.r_[r["b"], t["b"]].astype(bool), np.r_[r["t"], t["t"]].astype(bool)
        level = (half > 0) & ~bridge & ~tunnel
        self.road_kind, self.road_half, self.roads = kinds[level], half[level], lines[level]
        # Bridges with their parapets: a tree beneath would grow through the deck.
        bridge &= half > 0
        self.deck_half, self.decks = half[bridge] + 0.8, lines[bridge]
        water = q(f"select class k, ST_AsWKB(geometry) g from '{RAW}/overture/water.parquet' where {inside} and ST_GeometryType(geometry) in ('POLYGON','MULTIPOLYGON') and class <> 'swimming_pool'")
        self.water = shapely.make_valid(_local(water["g"])) if len(water["g"]) else np.array([])
        use = q(f"select class k, subtype s, ST_AsWKB(geometry) g from '{RAW}/overture/land_use.parquet' where {inside} and ST_GeometryType(geometry) in ('POLYGON','MULTIPOLYGON')")
        self.use_kind, self.use = np.array([str(k) for k in use["k"]]), _local(use["g"])
        land = q(f"select class k, ST_AsWKB(geometry) g from '{RAW}/overture/land.parquet' where {inside} and ST_GeometryType(geometry) in ('POLYGON','MULTIPOLYGON') and class in ('wood','forest','scrub','wetland')")
        self.land_kind, self.land = np.array([str(k) for k in land["k"]]), _local(land["g"])
        self.t_buildings, self.t_roads = shapely.STRtree(self.buildings), shapely.STRtree(self.roads)
        self.t_water, self.t_use, self.t_land = shapely.STRtree(self.water), shapely.STRtree(self.use), shapely.STRtree(self.land)
        self.t_decks = shapely.STRtree(self.decks)

    def clear(self, e, n):
        """Moves trunks out of walls and off the road by the shortest way."""
        e, n = e.copy(), n.copy()
        for _ in range(3):
            p = shapely.points(e, n)
            i, j = self.t_buildings.query(p, predicate="dwithin", distance=0.8)
            i, j = _first(i, j)
            if len(i):
                g = self.buildings[j]
                near = _nearest(shapely.boundary(g), p[i])
                d = np.column_stack([e[i], n[i]]) - near
                inside = shapely.contains(g, p[i])
                l = np.hypot(*d.T) + 1e-6
                step = np.where(inside, -(l + 0.9), np.maximum(0.9 - l, 0)) / l
                e[i] += d[:, 0] * step
                n[i] += d[:, 1] * step
            i, j = self.on_road(e, n, 0.5)
            if len(i):
                p = shapely.points(e[i], n[i])
                near = _nearest(self.roads[j], p)
                d = np.column_stack([e[i], n[i]]) - near
                l = np.hypot(*d.T) + 1e-6
                move = self.road_half[j] + 0.6 - l
                e[i] += d[:, 0] / l * move
                n[i] += d[:, 1] / l * move
        return e, n

    def on_road(self, e, n, more=0.0):
        """Pairs of point and road where the point lies on the carriageway, the deepest one for each point."""
        p = shapely.points(e, n)
        i, j = self.t_roads.query(p, predicate="dwithin", distance=15.0)
        d = shapely.distance(p[i], self.roads[j]) - self.road_half[j] - more
        k = np.lexsort((d, i))
        i, j, d = i[k], j[k], d[k]
        first = np.r_[True, i[1:] != i[:-1]] if len(i) else np.zeros(0, bool)
        ok = first & (d < 0)
        return i[ok], j[ok]

    def blocked(self, e, n):
        p = shapely.points(e, n)
        bad = np.zeros(len(p), bool)
        bad[self.t_buildings.query(p, predicate="dwithin", distance=0.45)[0]] = True
        bad[self.on_road(e, n, 0.1)[0]] = True
        if len(self.decks):
            i, j = self.t_decks.query(p, predicate="dwithin", distance=16.0)
            bad[i[shapely.distance(p[i], self.decks[j]) < self.deck_half[j]]] = True
        return bad

    def room(self, e, n, reach):
        """Whether nothing is built within reach, so that undergrowth may stand as far as that from the trunk. Trails may pass closer."""
        p = shapely.points(e, n)
        ok = np.ones(len(p), bool)
        ok[self.t_buildings.query(p, predicate="dwithin", distance=reach)[0]] = False
        for tree, lines, half in ((self.t_roads, self.roads, self.road_half), (self.t_decks, self.decks, self.deck_half)):
            if len(lines):
                i, j = tree.query(p, predicate="dwithin", distance=20.0)
                ok[i[shapely.distance(p[i], lines[j]) - half[j] < np.where(half[j] > 1.7, reach, 0.6 * reach)]] = False
        return ok

    def street(self, e, n):
        """Distance beyond the kerb of the nearest street, up to 12 m."""
        p = shapely.points(e, n)
        i, j = self.t_roads.query(p, predicate="dwithin", distance=20.0)
        ok = np.isin(self.road_kind[j], STREET)
        i, j = i[ok], j[ok]
        out = np.full(len(p), 12.0)
        np.minimum.at(out, i, np.maximum(shapely.distance(p[i], self.roads[j]) - self.road_half[j], 0))
        return out

    def within(self, e, n, which, kinds):
        p = shapely.points(e, n)
        tree, names = (self.t_use, self.use_kind) if which == "use" else (self.t_land, self.land_kind)
        out = np.zeros(len(p), bool)
        if len(names):
            i, j = tree.query(p, predicate="within")
            out[i[np.isin(names[j], kinds)]] = True
        return out

    def shore(self, e, n, reach=60.0):
        """Distance to the nearest water, negative in it, up to `reach`."""
        p = shapely.points(e, n)
        out = np.full(len(p), reach)
        if len(self.water):
            i, j = self.t_water.query(p, predicate="dwithin", distance=reach)
            np.minimum.at(out, i, shapely.distance(p[i], self.water[j]))
            i, j = self.t_water.query(p, predicate="within")
            np.minimum.at(out, i, -shapely.distance(p[i], shapely.boundary(self.water[j])))
        return out


def _nearest(lines, points):
    """The point of each line closest to each point."""
    return shapely.get_coordinates(shapely.shortest_line(lines, points))[::2]


def _first(i, j):
    k = np.argsort(i, kind="stable")
    i, j = i[k], j[k]
    first = np.r_[True, i[1:] != i[:-1]] if len(i) else np.zeros(0, bool)
    return i[first], j[first]
