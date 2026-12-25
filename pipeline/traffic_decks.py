"""Cars on the open top decks of garages.

Where a top deck is and how high it lies is read from what has been published: the building tiles and the models made by hand.
So the cars stand on what is drawn, and this part has to run again after the buildings have changed. The rows follow the
long side of a garage in the usual modules; the aerial picture of 2025, corrected for the lean of tall buildings, says how
many of the stalls are taken around noon.
"""
import gzip
import importlib.util
import json
import struct

import duckdb
import numba
import numpy as np
import pyproj
import rasterio
import rasterio.windows
import shapely

import building_format as F
from common import LOCAL_CRS, OUT, RAW, tile_bounds, tile_size
from roads.source import SHIFT, Raster, raster

CELL = 0.5
STALL, DEPTH, MODULE = 2.65, 5.3, 17.6
#: Their builders have put cars on these decks already (pipeline/models/peabody/cars.py): east, north
OWN = ((352, -365), (847, -478), (757, -812))
PARKING = 15  # kind of building, see building_looks.py


class Reader:
    def __init__(self, data):
        self.data, self.at = data, 0

    def u8(self, n):
        self.at += n
        return np.frombuffer(self.data, np.uint8, n, self.at - n).astype(np.int64)

    def i8(self, n):
        v = self.u8(n)
        return np.where(v > 127, v - 256, v)

    def u16(self, n):
        lo = self.u8(n)
        return lo + (self.u8(n) << 8)

    def zig(self, n):
        v = self.u16(n)
        return (v >> 1) ^ -(v & 1)

    def delta(self, n):
        v = np.cumsum(self.zig(n)) & 0xFFFF
        return v


def signed(v):
    return np.where(v > 32767, v - 65536, v)


def tile(path):
    """Garages of one building tile: [(polygon, function of points that gives the height)]."""
    x, y = map(int, path.stem.split("_"))
    data = path.read_bytes()
    r = Reader(gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data)
    magic, n, blocks, parts, rings, corners, *_, colours = struct.unpack_from("<9I", r.data)
    assert magic == F.MAGIC
    r.at = 36 + 3 * colours
    size = tile_size(6)
    b0, m = tile_bounds(6, x, y), F.BLEED["near"] * size
    unit = (size + 2 * m) / 65535
    ox, oy = b0[0] - m + r.delta(n) * unit, b0[1] - m + r.delta(n) * unit
    base = signed(r.delta(n)) * F.STEP + F.Z_OFFSET
    r.u8(n)
    ang = r.u16(n) / 65535 * np.pi / 2
    form, count, _, kind = r.u8(n), r.u8(n), r.u8(n), r.u8(n)
    r.at += n * 15  # use, three colours, material, roof, year, floor, ground, front, tilt, cell
    r.at += blocks * (2 + 2 + 2 + 2 + 1 + 2 + 1)
    part_rings, pz, pb, pc, _ = r.u8(parts), r.zig(parts) * F.STEP, r.i8(parts) / 100, r.i8(parts) / 100, r.u8(parts)
    ring = r.u16(rings)
    u, v = signed(r.delta(corners)) * F.STEP, signed(r.delta(corners)) * F.STEP
    first_part = np.cumsum(np.where((form & 3) == F.PARTS, count, 0)) - np.where((form & 3) == F.PARTS, count, 0)
    first_ring, first_corner = np.cumsum(part_rings) - part_rings, np.cumsum(ring) - ring
    out = []
    for i in np.flatnonzero((kind == PARKING) & ((form & 3) == F.PARTS)):
        c, s = np.cos(ang[i]), np.sin(ang[i])
        for p in range(first_part[i], first_part[i] + count[i]):
            lines = []
            for k in range(first_ring[p], first_ring[p] + part_rings[p]):
                q = slice(first_corner[k], first_corner[k] + ring[k])
                lines.append(np.c_[ox[i] + c * u[q] - s * v[q], oy[i] + s * u[q] + c * v[q]])
            if len(lines[0]) < 3:
                continue
            u0, v0 = u[first_corner[first_ring[p]]], v[first_corner[first_ring[p]]]

            def height(e, o, i=i, p=p, c=c, s=s, u0=u0, v0=v0):
                a, b = c * (e - ox[i]) + s * (o - oy[i]), -s * (e - ox[i]) + c * (o - oy[i])
                return base[i] + pz[p] + pb[p] * (a - u0) + pc[p] * (b - v0)

            out.append((shapely.make_valid(shapely.Polygon(lines[0], lines[1:])), height))
    return out


@numba.njit(cache=True)
def highest(T, x0, y0, H):
    """Rasterises triangles (east, north, up) that look up: the highest surface over each cell."""
    for t in range(len(T)):
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = T[t]
        area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(area) < 1e-4:
            continue
        i0, i1 = max(0, int((min(ax, bx, cx) - x0) / CELL)), min(H.shape[1] - 1, int((max(ax, bx, cx) - x0) / CELL) + 1)
        j0, j1 = max(0, int((min(ay, by, cy) - y0) / CELL)), min(H.shape[0] - 1, int((max(ay, by, cy) - y0) / CELL) + 1)
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                px, py = x0 + (i + 0.5) * CELL, y0 + (j + 0.5) * CELL
                w1 = ((px - ax) * (cy - ay) - (cx - ax) * (py - ay)) / area
                w2 = ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / area
                if w1 >= -1e-6 and w2 >= -1e-6 and w1 + w2 <= 1 + 1e-6:
                    z = az + w1 * (bz - az) + w2 * (cz - az)
                    if not H[j, i] >= z:
                        H[j, i] = z


def meshes(path):
    """(name, corners of all triangles in the space of the mesh) of a published bundle, see mesh_format.pack."""
    data = path.read_bytes()
    data = gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data
    _, n = struct.unpack_from("<II", data)
    at = 8
    for _ in range(n):
        size = data[at]
        name = data[at + 1 : at + 1 + size].decode()
        at += 1 + size
        nv, ni, form, *lo, scale = struct.unpack_from("<IIB3ff", data, at)
        assert form == 2
        at += 26 + 96 * data[at + 25]
        p = np.empty((nv, 3))
        for k in range(4):
            v = np.frombuffer(data, np.uint8, 2 * nv, at).astype(np.int64)
            at += 2 * nv
            if k < 3:
                z = v[:nv] + (v[nv:] << 8)
                p[:, k] = (np.cumsum((z >> 1) ^ -(z & 1)) & 0xFFFF) * scale + lo[k]
        at += 12 * nv + 4 * nv
        v = np.frombuffer(data, np.uint8, 4 * ni, at).reshape(4, ni).astype(np.int64)
        at += 4 * ni
        code = v[0] + (v[1] << 8) + (v[2] << 16) + (v[3] << 24)
        fresh = np.r_[0, np.cumsum(code == 0)[:-1]]
        yield name, p[fresh - code].reshape(-1, 3, 3)


def garages():
    """Plans of all garages with several decks that the maps know, and of those that the building tiles draw as such."""
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial")
    to = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    rows = con.execute(f"select st_aswkb(geometry) from read_parquet('{RAW}/osm/osm_buildings.parquet') where tags['building'] = 'parking' or tags['parking'] = 'multi-storey'").fetchall()
    out = [shapely.transform(shapely.from_wkb(bytes(g)), lambda p: np.stack(to.transform(p[:, 0], p[:, 1]), 1) + SHIFT) for (g,) in rows]
    return [shapely.make_valid(g) for g in out]


class Decks:
    """Height of the top surface of every garage on a grid of half metres."""

    def __init__(self):
        self.drawn = [q for f in sorted((OUT / "buildings/near").glob("*.bin")) for q in tile(f)]
        self.tree = shapely.STRtree([g for g, _ in self.drawn])
        plans = [g for g in garages() if g.area > 700]
        # Garages of the tiles that no map calls one
        far = np.ones(len(self.drawn), bool)
        far[self.tree.query(shapely.union_all(plans), predicate="intersects")] = False
        plans += [g for (g, _), new in zip(self.drawn, far) if new and g.area > 1200]
        self.plans = [g for g in plans if min(np.hypot(g.centroid.x - e, g.centroid.y - n) for e, n in OWN) > 60]
        self.models = []
        whole = shapely.STRtree(self.plans)
        for f in sorted((OUT / "models").glob("*.area.json")):
            at = {e["name"]: e["at"] for e in json.loads(f.read_text())["meshes"]}
            path = f.with_name(f.name.replace(".area.json", ".bin"))
            for name, T in meshes(path) if path.exists() else ():
                if name not in at or len(T) == 0:
                    continue
                e, y, n = at[name]
                T = np.stack([e + T[:, :, 0], n - T[:, :, 2], y + T[:, :, 1]], 2)
                lo, hi = T.min((0, 1)), T.max((0, 1))
                if len(whole.query(shapely.box(*lo[:2], *hi[:2]), predicate="intersects")) == 0:
                    continue
                nz = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
                T = T[np.abs(nz[:, 2]) > 0.8 * np.linalg.norm(nz, axis=1)]
                if len(T):
                    self.models.append((T, np.c_[T[:, :, :2].min(1), T[:, :, :2].max(1)]))

    def surface(self, g):
        x0, y0, x1, y1 = g.bounds
        H = np.full((int((y1 - y0) / CELL) + 1, int((x1 - x0) / CELL) + 1), np.nan)
        e, n = np.meshgrid(x0 + (np.arange(H.shape[1]) + 0.5) * CELL, y0 + (np.arange(H.shape[0]) + 0.5) * CELL)
        for k in self.tree.query(g, predicate="intersects"):
            p, height = self.drawn[k]
            inside = shapely.contains_xy(p, e, n)
            H[inside] = np.fmax(H[inside], height(e[inside], n[inside]))
        for T, box in self.models:
            near = (box[:, 0] < x1) & (box[:, 2] > x0) & (box[:, 1] < y1) & (box[:, 3] > y0)
            if near.any():
                highest(T[near], x0, y0, H)
        return x0, y0, H


def stalls(g, x0, y0, H):
    """Rows of stalls on level parts of the top deck: middle, direction towards the wall, height, row, place in the row."""
    r = shapely.get_coordinates(shapely.minimum_rotated_rectangle(g))
    a, b = r[1] - r[0], r[2] - r[1]
    if np.hypot(*a) < np.hypot(*b):
        a, b, r = b, a, np.roll(r[:4], -1, 0)
    L, W = np.hypot(*a), np.hypot(*b)
    u, v = a / L, b / W
    o = r[0]
    inner = g.buffer(-0.5)
    m = max(1, round((W - 1.0) / MODULE))
    wide = (W - 1.0) / m
    # Half a module holds one row and its aisle
    rows = [(0.5 + k * wide + DEPTH / 2, -1) for k in range(m)] + ([(0.5 + (k + 1) * wide - DEPTH / 2, 1) for k in range(m)] if wide > 15.4 else [])
    count = int((L - 2.0) / STALL)

    def height(p):
        i, j = ((p[..., 0] - x0) / CELL).astype(int), ((p[..., 1] - y0) / CELL).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < H.shape[1]) & (j < H.shape[0])
        return np.where(ok, H[np.clip(j, 0, H.shape[0] - 1), np.clip(i, 0, H.shape[1] - 1)], np.nan)

    out = []
    s, t = np.meshgrid(np.linspace(-1.1, 1.1, 5), np.linspace(-2.4, 2.4, 9))
    for row, (across, out_) in enumerate(rows):
        for k in range(count):
            c = o + u * ((L - count * STALL) / 2 + (k + 0.5) * STALL) + v * across
            if not inner.contains(shapely.Point(c)):
                continue
            z = height(c + u * s[..., None] + v * t[..., None])
            aisle = height(c - v * out_ * np.array([4.2, 5.4, 6.6])[:, None])
            if np.isnan(z).any() or np.ptp(z) > 0.5 or np.isnan(aisle).any() or np.abs(aisle - z.mean()).max() > 0.6:
                continue
            out.append((*c, *(v * out_), z.mean(), row, k))
    return np.array(out).reshape(-1, 7)


class Seen:
    """How many stalls are taken in the picture."""

    def __init__(self):
        self.f = rasterio.open(raster("imagery/r0_2025_030.tif"))
        spec = importlib.util.spec_from_file_location("lean_reader", RAW / "imagery" / "lean_reader.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        self.lean = m.Lean("2025")
        self.ground = Raster("ground/r1_4m.tif", keep=60)

    def __call__(self, S):
        b = self.f.bounds
        if not (b.left + 60 < S[:, 0].min() and S[:, 0].max() < b.right - 60 and b.bottom + 60 < S[:, 1].min() and S[:, 1].max() < b.top - 60):
            return None
        above = S[:, 4] + 56.092 - np.nan_to_num(self.ground(S[:, 0], S[:, 1]), nan=56.092 + S[:, 4].mean() - 12)
        x, y = self.lean.image(S[:, 0], S[:, 1], np.clip(above, 0, 80))
        w = self.f.window(x.min() - 8, y.min() - 8, x.max() + 8, y.max() + 8).round_offsets().round_lengths()
        px = self.f.read([1, 2, 3], window=w).astype(np.float32)
        back = ~self.f.window_transform(w)
        s, t = np.meshgrid(np.arange(-2.1, 2.11, 0.3), np.arange(-0.7, 0.71, 0.3))
        d = S[:, 2:4]
        e, n = x[:, None, None] + d[:, 0, None, None] * s - d[:, 1, None, None] * t, y[:, None, None] + d[:, 1, None, None] * s + d[:, 0, None, None] * t
        i, j = back * (e, n)
        car = px[:, np.clip(j.astype(int), 0, px.shape[1] - 1), np.clip(i.astype(int), 0, px.shape[2] - 1)]
        bare = np.median(car.reshape(3, -1), 1)
        off = (np.abs(car - bare[:, None, None, None]).max(0) > 32).mean((1, 2))
        steps = np.abs(np.diff(car.mean(0), axis=2)).mean((1, 2))
        return (steps > 9.5) & (off > 0.3)


def runs():
    """Runs of stalls like those of traffic_lots.py: both ends (east, north), their heights, number, heading, rank at both ends."""
    D, seen, rng = Decks(), Seen(), np.random.default_rng(5)
    out, garages_, taken, total = [], 0, 0, 0
    for g in D.plans:
        x0, y0, H = D.surface(g)
        if np.isnan(H).all():
            continue
        S = stalls(g, x0, y0, H)
        if len(S) < 8:
            continue
        cars = seen(S)
        share = 0.3 if cars is None else float(cars.mean())
        garages_, total, taken = garages_ + 1, total + len(S), taken + (0 if cars is None else int(cars.sum()))
        # The top deck fills up last: around noon, when three quarters of a garage are taken, as many as in the picture
        share = min(max(share, 0.05) + 0.25, 1.0)
        order = np.lexsort((S[:, 6], S[:, 5]))
        S = S[order]
        cut = np.flatnonzero((np.diff(S[:, 5]) != 0) | (np.diff(S[:, 6]) != 1) | (np.abs(np.diff(S[:, 4])) > 0.4)) + 1
        for k in np.split(np.arange(len(S)), cut):
            for q in range(0, len(k), 6):
                a, b = S[k[q]], S[k[min(q + 5, len(k) - 1)]]
                n = min(6, len(k) - q)
                if n < 2:
                    continue
                lo = 1 - share * (1 - rng.uniform(0, 0.55))
                hi = 1 - share * (1 - rng.uniform(0.45, 1))
                if rng.random() < 0.5:
                    lo, hi = hi, lo
                # One row in two reverses in
                turn = np.arctan2(a[2], a[3]) + (np.pi if rng.random() < 0.25 else 0)
                out.append((a[0], a[1], b[0], b[1], a[4], b[4], n, turn, min(lo, 0.999), min(hi, 0.999)))
    out = np.array(out)
    print(garages_, "garages of", len(D.plans), "with", total, "stalls on the top deck,", taken, "of them taken in the picture;", int(out[:, 6].sum()), "in", len(out), "runs")
    return out


if __name__ == "__main__":
    runs()
