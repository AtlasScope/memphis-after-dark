"""Reads what is known about every building: outline, records, streets around it and the lidar over it."""
import json

import duckdb
import numpy as np
import pyproj
import rasterio
import shapely
from rasterio.windows import Window

from common import GAUGE_ZERO, LOCAL_CRS, RAW, REPO

R0 = (-3500.0, -4500.0, 3000.0, 3500.0)  # the half-metre lidar box
COLUMNS = """id source osm_ref name subtype class num_floors osm_roof tagged_height_m ml_height_m nga_cov nga_h_mean nga_h_top
nga_slope nga_roof occ_cls prim_occ nsi_n nsi_occ nsi_story nsi_sqft nsi_frame nsi_found nsi_bg_med_year nsi_dist acs_bg
roof_r roof_g roof_b veg_frac ndvi_med low_last_2017 open_roof_2017 presence""".split()


def database():
    """A small database engine of its own: several of these builders share a machine."""
    return duckdb.connect(config=dict(threads=1, memory_limit="400MB"))


def researched():
    """Facts about single buildings, see building_notes.py."""
    return json.loads((REPO / "pipeline/building_notes.json").read_text())


def registered():
    """Storeys and form of the roof of buildings that nominations to the National Register describe: {id: (storeys, roof)}."""
    p = RAW / "structures/historic_buildings.parquet"
    if not p.exists():
        return {}
    return {i: (s, r) for i, s, r in database().sql(f"select id, storeys, roof_form from '{p}' where not may_be_replaced").fetchall()}


def replaced():
    """Areas whose buildings are modelled by hand."""
    files = sorted((REPO / "pipeline/models/replaced").glob("*.json"))
    return [shapely.Polygon(a) for p in files for a in json.loads(p.read_text()) if len(a) > 2]


def buildings(bounds=None):
    """
    Table of buildings that stand today: dict of column arrays, and their outlines in local metres,
    moved to where the 2017 lidar sees them. Parts of a multi-part outline become rows of their own.
    The column "built" holds (height, storeys, year) of buildings known to be newer than that survey.
    """
    c = database()
    where = "" if bounds is None else f"where j.e between {bounds[0]} and {bounds[2]} and j.n between {bounds[1]} and {bounds[3]}"
    cols = ", ".join(f'j."{k}"' for k in COLUMNS)
    q = f"""select {cols}, b.geometry g from '{RAW}/structures/buildings_r1_joined.parquet' j
            join '{RAW}/overture/building.parquet' b on b.id = j.id {where} order by j.id"""
    r = c.sql(q).to_arrow_table()
    geo = shapely.from_wkb(np.array([bytes(v) for v in r["g"].to_pylist()], dtype=object))
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    geo = shapely.transform(geo, lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1))
    tab = {k: r[k].to_pylist() for k in COLUMNS}
    keep = [i for i, p in enumerate(tab["presence"]) if p != "gone"]
    shift = json.loads((RAW / "imagery/footprint_shift_r0.json").read_text())
    # Mapped outlines sit about 0.9 m off everywhere; the machine-drawn ones are already in place.
    usual = {True: shift["default"][:2], False: (0.10, 0.03)}
    rows, out, built = [], [], []
    facts = researched()
    empty = np.array([g[:3] for g in facts["gone"]], float)
    new = [(*b[:3], tuple(b[3:6])) for b in facts["built"] if not isinstance(b[0], str)]
    ids = {b[0]: tuple(b[3:6]) for b in facts["built"] if isinstance(b[0], str)}
    new += [(b["e"], b["n"], 0.0, (b["height"], b.get("floors"), b.get("year"))) for b in facts["buildings"] if "height" in b]
    spots = np.array([b[:2] for b in new])
    gone = replaced()
    tree = shapely.STRtree(gone) if gone else None
    for i in keep:
        g = geo[i]
        c0 = g.centroid
        own = shift["shift"].get(tab["id"][i]) if R0[0] < c0.x < R0[2] and R0[1] < c0.y < R0[3] else None
        dx, dy = (own or usual[tab["source"][i] == "OpenStreetMap"])[:2]
        parts = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 9]
        parts.sort(key=lambda p: -p.area)
        for k, p in enumerate(parts):
            if k and p.area < 40:
                continue
            p = shapely.transform(p, lambda q: q + (dx, dy))
            if not p.is_valid:
                p = p.buffer(0)
                p = max(getattr(p, "geoms", [p]), key=lambda v: v.area)
            if p.is_empty or p.geom_type != "Polygon":
                continue
            if tree is not None:
                hit = tree.query(p, predicate="intersects")
                if len(hit) and any(gone[j].covers(p.centroid) or gone[j].intersection(p).area > 0.5 * p.area for j in hit):
                    continue
            m = p.centroid
            lost = np.nonzero(np.hypot(empty[:, 0] - m.x, empty[:, 1] - m.y) < empty[:, 2])[0]
            if any(tab["source"][i].startswith(facts["gone"][j][3]) for j in lost):
                continue
            away = np.hypot(spots[:, 0] - m.x, spots[:, 1] - m.y)
            fresh = [new[j][3] for j in np.nonzero(away < 200)[0] if (p.covers(shapely.Point(spots[j])) if new[j][2] == 0 else away[j] < new[j][2])]
            rows.append(i)
            out.append(p)
            built.append(fresh[0] if fresh else ids.get(tab["id"][i]))
    tab = {k: [v[i] for i in rows] for k, v in tab.items()}
    tab["built"] = built
    told = registered()
    tab["told"] = [told.get(i) for i in tab["id"]]
    for k, b in enumerate(facts["added"]):
        p = shapely.Polygon(b["ring"])
        m = p.centroid
        if any(g.covers(m) for g in gone):  # modelled by hand since the note was written
            continue
        if bounds is None or bounds[0] <= m.x <= bounds[2] and bounds[1] <= m.y <= bounds[3]:
            own = dict(id=f"added-{k}", source="aerial picture", presence="standing", built=(b["height"], b["floors"], b["year"]) if "height" in b else None, name=b.get("name"), **{"class": b["class"]})
            for c in tab:
                tab[c].append(own.get(c))
            out.append(p)
    return tab, np.array(out, dtype=object)


def without_doubles(tab, geo):
    """Drops outlines that mostly repeat another one: the larger of the two, or the mapped one, stays."""
    tree = shapely.STRtree(geo)
    a, b = tree.query(geo, predicate="intersects")
    m = a < b
    a, b = a[m], b[m]
    area = shapely.area(geo)
    both = shapely.area(shapely.intersection(geo[a], geo[b]))
    over = both / np.minimum(area[a], area[b])
    drop = set()
    for i, j in zip(a[over > 0.55], b[over > 0.55]):
        if i in drop or j in drop:
            continue
        mapped = [tab["source"][k] == "OpenStreetMap" for k in (i, j)]
        # A drawn building inside a drawn terrace is a part of it; otherwise trust the larger outline.
        lose = i if (area[i] < area[j]) and not (mapped[0] and not mapped[1]) else j
        drop.add(int(lose))
    keep = np.array([k for k in range(len(geo)) if k not in drop])
    return {k: [v[i] for i in keep] for k, v in tab.items()}, geo[keep], len(drop)


class Raster:
    """A window of a raster in local metres, read once and sampled often."""

    def __init__(self, path, bounds, fill=np.nan, dtype=np.float32):
        with rasterio.open(path) as d:
            t = d.transform
            self.res = t.a
            x0, x1 = int(np.floor((bounds[0] - t.c) / t.a)), int(np.ceil((bounds[2] - t.c) / t.a))
            y0, y1 = int(np.floor((t.f - bounds[3]) / t.a)), int(np.ceil((t.f - bounds[1]) / t.a))
            x0, y0 = max(x0, 0), max(y0, 0)
            x1, y1 = min(x1, d.width), min(y1, d.height)
            self.e0, self.n1 = t.c + x0 * t.a, t.f - y0 * t.a
            if x1 <= x0 or y1 <= y0:
                self.a = np.full((1, 1), fill, dtype)
                return
            a = d.read(1, window=Window(x0, y0, x1 - x0, y1 - y0))
            self.a = a.astype(dtype)
            if d.nodata is not None and dtype == np.float32:
                self.a[a == d.nodata] = fill

    def at(self, e, n):
        x = np.clip(((np.asarray(e) - self.e0) / self.res).astype(int), 0, self.a.shape[1] - 1)
        y = np.clip(((self.n1 - np.asarray(n)) / self.res).astype(int), 0, self.a.shape[0] - 1)
        return self.a[y, x]

    def smooth(self, e, n):
        """Bilinear sample."""
        x = np.clip((np.asarray(e) - self.e0) / self.res - 0.5, 0, self.a.shape[1] - 1.001)
        y = np.clip((self.n1 - np.asarray(n)) / self.res - 0.5, 0, self.a.shape[0] - 1.001)
        i, j = x.astype(int), y.astype(int)
        f, g = x - i, y - j
        a = self.a
        j1, i1 = np.minimum(j + 1, a.shape[0] - 1), np.minimum(i + 1, a.shape[1] - 1)
        return (a[j, i] * (1 - f) + a[j, i1] * f) * (1 - g) + (a[j1, i] * (1 - f) + a[j1, i1] * f) * g


class Lidar:
    """Surface, class and ground of one block of the city: half-metre cells downtown, 2 m cells elsewhere."""

    def __init__(self, bounds, inside):
        d = RAW / "lidar"
        names = [d / f"r0_{k}_050.tif" for k in ("dsm", "class", "dtm")] if inside else [d / f"r1_{k}_2m.tif" for k in ("dsm", "class", "dtm")]
        self.level = 0 if inside else 1
        self.ok = all(p.exists() for p in names)
        if self.ok:
            self.dsm = Raster(names[0], bounds)
            self.cls = Raster(names[1], bounds, 0, np.uint8)
            self.dtm = Raster(names[2], bounds)
            self.res = self.dsm.res

    def sample(self, e, n):
        return self.dsm.at(e, n), self.cls.at(e, n), self.dtm.at(e, n)


class Ground:
    """The ground that is drawn: fine downtown, coarser outside."""

    def __init__(self, bounds):
        d = RAW / "ground"
        inside = bounds[0] > R0[0] + 5 and bounds[1] > R0[1] + 5 and bounds[2] < R0[2] - 5 and bounds[3] < R0[3] - 5
        path = d / "r0_1m.tif" if inside else d / "r1_4m.tif"
        self.fine = Raster(path, bounds)
        self.wide = None if inside else Raster(d / "r2_30m.tif", bounds)

    def at(self, e, n):
        """Height above gauge zero."""
        z = self.fine.smooth(e, n)
        if self.wide is not None and not np.isfinite(z).all():
            z = np.where(np.isfinite(z), z, self.wide.smooth(e, n))
        return z - GAUGE_ZERO


STREET = {"motorway": 9, "trunk": 3, "primary": 1, "secondary": 1, "tertiary": 1, "residential": 1, "unclassified": 1.2, "living_street": 1, "pedestrian": 1, "motorway_link": 9, "trunk_link": 6, "primary_link": 4, "secondary_link": 4, "tertiary_link": 3}


def streets(bounds):
    """Centre lines of streets and alleys: (lines, weight, name). A larger weight makes a street a less likely front."""
    c = database()
    c.execute("load spatial")
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    lon, lat = t.transform(np.array(bounds)[[0, 0, 2, 2]], np.array(bounds)[[1, 3, 1, 3]], direction="INVERSE")
    r = c.sql(f"""select tags['highway'] h, tags['service'] s, tags['name'] nm, tags['tunnel'] tn, ST_AsWKB(geometry) g
                      from '{RAW}/osm/osm_roads.parquet' where tags['highway'] is not null and ST_XMax(geometry) > {lon.min()}
                      and ST_XMin(geometry) < {lon.max()} and ST_YMax(geometry) > {lat.min()} and ST_YMin(geometry) < {lat.max()}""").to_arrow_table()
    h, s, nm, tn = [r[k].to_pylist() for k in ("h", "s", "nm", "tn")]
    use = [i for i in range(len(h)) if (h[i] in STREET or (h[i] == "service" and s[i] != "driveway" and s[i] != "drive-through")) and not tn[i]]
    g = r["g"].to_pylist()
    geo = shapely.from_wkb(np.array([bytes(g[i]) for i in use], dtype=object))
    geo = shapely.transform(geo, lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1))
    w = np.array([STREET.get(h[i], 4.0 if s[i] == "alley" else 3.2) for i in use])
    kind = np.array([0 if h[i] in STREET else 2 if s[i] == "alley" else 1 for i in use])
    return geo, w, kind, [nm[i] for i in use]


def osm_tags(refs):
    """Tags of mapped buildings by reference such as 'w742700180', for the few keys that matter here."""
    refs = {r for r in refs if r}
    if not refs:
        return {}
    c = database()
    keys = ["name", "addr:street", "addr:housenumber", "building", "building:levels", "amenity", "shop", "religion", "tourism", "office", "start_date", "construction_date", "nrhp:inscription_date", "ref:nrhp", "man_made", "brand", "leisure", "historic", "healthcare"]
    q = ", ".join(f"tags['{k}'] as \"{k}\"" for k in keys)
    c.execute("create table want as select unnest(?::varchar[]) ref", [sorted(refs)])
    r = c.sql(f"select type, id, {q} from '{RAW}/osm/osm_buildings.parquet' where type[1] || id in (select ref from want)").to_arrow_table()
    ty, ids = r["type"].to_pylist(), r["id"].to_pylist()
    cols = {k: r[k].to_pylist() for k in keys}
    out = {}
    for i in range(len(ids)):
        d = {k: cols[k][i] for k in keys if cols[k][i] is not None}
        out[f"{ty[i][0]}{ids[i]}"] = d
    return out
