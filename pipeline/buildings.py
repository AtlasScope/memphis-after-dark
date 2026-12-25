"""Builds every building that is not modelled by hand: measured shapes, streets, ages and materials into tiles.

    python pipeline/buildings.py [--jobs 2] [--most 4] [--fresh] [--as-is] [--area e0 n0 e1 n1]

Steps: building_sources (outlines and records), building_fit (shapes from lidar, cached), building_site (fronts, walls,
ground), building_looks (what it is made of), building_format (tiles). Writes near/ (everything, 1.28 km tiles),
far/ (large and tall buildings only, 5.12 km tiles), names.bin and index.json.
Finished blocks of 5 km are kept in MAD_RAW/cache, so a second run only builds what has changed: a block whose lidar,
aerial picture, notes or hand-made neighbours (models/replaced) are newer, and in it only the tiles that are touched. --most stops early (exit code 1) and leaves the
rest to the next run, so that others get the machine in between. --fresh builds everything again, --as-is uses
only shapes already measured, --area builds a sample of the city into MAD_OUT.
"""
import argparse
import collections
import functools
import gc
import hashlib
import json
import multiprocessing as mp
import pickle
import re
import sys
import time
import traceback
import zlib

import numpy as np
import rasterio
import shapely
from scipy.spatial import cKDTree

import building_fit as fitting
import building_format as F
import building_looks as L
import building_parts as bp
import building_roofs as br
from building_site import INNER, Streets, Surroundings, node, outer_edges, plain, side_of
from building_sources import R0, Ground, buildings, database, osm_tags, replaced, researched, streets, without_doubles
from common import OUT, RAW, ROOT_MIN, fresh_dir, gz, linear_to_srgb, srgb_to_linear, tile_bounds, tile_size, write_index

NEAR, FAR = 6, 4
VERSION = 7  # raise it when a change below should reach blocks that are already built
PIECES = RAW / "cache/building_tiles"
S = {}


@functools.lru_cache(maxsize=12)
def _fits(tile):
    return fitting.load(tile)


def fit_of(i):
    c = S["cen"][i]
    s = tile_size(NEAR)
    t = (int((c[0] - ROOT_MIN) // s), int((c[1] - ROOT_MIN) // s))
    return _fits(t).get(S["key"][i])


# ---------------------------------------------------------------------------------------------------- colours of roofs


class Pictures:
    """Aerial colour of roofs, moved by the lean of the picture where that is known."""

    def __init__(self):
        d = RAW / "imagery"
        self.albedo = [rasterio.open(d / f) for f in ("r0_albedo.tif", "r1_albedo.tif") if (d / f).exists()]
        self.raw = [rasterio.open(d / f) for f in ("r0_2025_030.tif", "r1_2025.tif") if (d / f).exists()]
        self.lean = None
        if (d / "lean_reader.py").exists() and (d / "lean_field.npz").exists():
            import importlib.util

            spec = importlib.util.spec_from_file_location("lean_reader", d / "lean_reader.py")
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            self.lean = m.Lean("2025")

    def window(self, bounds):
        """Reads the block of pixels over one tile once: [(array, e0, n1, res, kind)] finest first."""
        out = []
        for kind, sets in (("albedo", self.albedo), ("naip", self.raw)):
            for d in sets:
                b = d.bounds
                if b.left >= bounds[2] or b.right <= bounds[0] or b.bottom >= bounds[3] or b.top <= bounds[1]:
                    continue
                k = max(1, int(round(0.6 / d.res[0])))
                w = rasterio.windows.from_bounds(*bounds, d.transform).round_offsets().round_lengths()
                a = d.read([1, 2, 3, 4], window=w, boundless=True, fill_value=0, out_shape=(4, max(1, int(w.height) // k), max(1, int(w.width) // k)))
                t = d.window_transform(w)
                out.append((a, t.c, t.f, d.res[0] * w.width / a.shape[2], kind))
        return out

    def roof(self, wins, poly, c, h):
        """Median colour of the sunlit, bare part of a roof as sRGB albedo, and how much of it was seen."""
        b = poly.bounds
        step = float(np.clip(np.sqrt(poly.area) / 9, 0.5, 6))
        gx, gy = np.meshgrid(np.arange(b[0] + step / 2, b[2], step), np.arange(b[1] + step / 2, b[3], step))
        inner = poly.buffer(-0.8)
        p = np.stack([gx.ravel(), gy.ravel()], 1)
        if not inner.is_empty:
            shapely.prepare(inner)
            p = p[shapely.contains_xy(inner, p[:, 0], p[:, 1])]
        if len(p) < 4:
            p = np.array([[poly.representative_point().x, poly.representative_point().y]])
        for a, e0, n1, res, kind in wins:
            q = p
            if kind == "naip" and self.lean is not None and res < 1.0:
                x, y = self.lean.image(p[:, 0], p[:, 1], h)
                q = np.stack([x, y], 1)
            col = ((q[:, 0] - e0) / res).astype(int)
            row = ((n1 - q[:, 1]) / res).astype(int)
            ok = (col >= 0) & (row >= 0) & (col < a.shape[2]) & (row < a.shape[1])
            if ok.sum() < max(1, 0.6 * len(p)):
                continue
            v = a[:, row[ok], col[ok]].astype(np.float32)
            if v[:3].max() == 0:
                continue
            if kind == "naip":
                ndvi = (v[3] - v[0]) / np.maximum(v[3] + v[0], 1)
                green = ndvi > 0.16
                rgb = v[:3] / 255
                lin = srgb_to_linear(rgb)
                haze = np.array([0.018, 0.024, 0.032], np.float32)[:, None]
                rgb = linear_to_srgb(np.clip((lin - haze) * np.array([0.60, 0.575, 0.53], np.float32)[:, None], 0.004, 0.75)) * 255
            else:
                green = v[3] > 90
                rgb = v[:3]
            bare = ~green
            if bare.sum() < max(2, 0.12 * len(green)):
                return None, 0.0
            lum = rgb.sum(0)
            t = np.percentile(lum[bare], 60)
            sun = bare & (lum > 0.62 * t) & (lum < 1.5 * t)
            if not sun.any():
                sun = bare & (lum >= t)  # half in the sun, half in the shade
            return np.median(rgb[:, sun], axis=1), float(bare.mean())
        return None, 0.0


# --------------------------------------------------------------------------------------------- what research found out


def notes(cen, area):
    """Colours, windows and names of single buildings: {row: dict}, see building_notes.py."""
    facts, out, tree = researched(), {}, cKDTree(cen)
    for b in facts["buildings"]:
        p = shapely.Point(b["e"], b["n"])
        near = [i for i in tree.query_ball_point((p.x, p.y), 90) if S["geo"][i].distance(p) < 6]
        if near:
            o = out[max(near, key=lambda i: (S["geo"][i].covers(p), area[i]))] = dict(b)
            o |= {k: (L.brick if k == "wall" and b.get("material") == "brick" else L.surface)(b[k]) for k in ("wall", "trim") if k in b}
    row = {k: i for i, k in enumerate(S["tab"]["id"])}
    for b in facts["facades"]:
        if b["id"] not in row:
            continue
        o = out.setdefault(row[b["id"]], dict(name=b["name"]))
        for k in ("floor", "bay"):
            if k in b:
                o.setdefault(k, b[k])
        if "wall" in b and "wall" not in o:
            # Reflectance seen from the air: the hue is good, the brightness less so, and glare adds colour.
            v = np.array(b["wall"]) * min(1.0, 0.62 / max(b["wall"]))
            o["wall"] = tuple(int(q) for q in np.round(linear_to_srgb(v.mean() + 0.8 * (v - v.mean())) * 255))
    return out


def looks_like(name):
    """A hint from the name where the records are silent."""
    n = (name or "").lower()
    for words, kind in ((("garage", "parking"), "parking"), (("hospital", "clinic", "medical center"), "hospital"), (("church", "cathedral", "temple", "chapel", "tabernacle"), "church"), (("school", "academy"), "school"), (("hotel", "inn ", "suites"), "hotel"), (("warehouse",), "loft")):
        if any(w in n for w in words):
            return kind
    return None


# ---------------------------------------------------------------------------------------------------------- one building


def lean_to(b, side, mean, slope, top):
    """The same rectangle under a roof that rises towards `side` (0 +u, 1 +v, 2 -u, 3 -v), no higher there than `top`."""
    width = (b[2] - b[0]) if side in (0, 2) else (b[3] - b[1])
    slope = min(slope, 1.6 / max(width, 0.5))
    eave = min(mean, top - slope * width / 2) - slope * width / 2
    return np.r_[b[:4], [br.SHED_U0, br.SHED_V0, br.SHED_U1, br.SHED_V1][side], 0, eave, slope]


def settle(B, body, front, porches):
    """
    Lean-tos that lean on nothing were fitted to a tree or to a piece of another roof: each gets the slope that a carpenter
    would have given it, at the height that was measured. Roofs of porches shed their rain towards the street or face it with a gable.
    """
    out = [b.copy() for b in B]
    for k, b in enumerate(B):
        if k == body or b[4] == br.FLAT or b[4] > br.FLAT:
            continue
        shed = br.SHED_U0 <= b[4] <= br.SHED_V1
        if not shed and not (k in porches and b[4] != [br.GABLE_U, br.GABLE_V][front & 1]):
            continue
        others = np.array([o for j, o in enumerate(B) if j != k])
        q = np.array([0.2, 0.5, 0.8])
        touch = []
        for side in range(4):
            u = np.full(3, b[2] + 0.2 if side == 0 else b[0] - 0.2) if side in (0, 2) else b[0] + (b[2] - b[0]) * q
            v = np.full(3, b[3] + 0.2 if side == 1 else b[1] - 0.2) if side in (1, 3) else b[1] + (b[3] - b[1]) * q
            z, own = br.union(u, v, others, -1e3)
            touch.append(float(np.median(z)) if (own >= 0).sum() > 1 else -1e3)
        width = (b[2] - b[0]) if b[4] in (br.SHED_U0, br.SHED_U1) else (b[3] - b[1])
        if shed:
            high = {br.SHED_U0: 0, br.SHED_V0: 1, br.SHED_U1: 2, br.SHED_V1: 3}[int(b[4])]
            if touch[high] > b[6] + b[7] * width - 0.9 and not (k in porches and high == front):
                continue
            mean = b[6] + b[7] * width / 2
        else:
            mean = (b[6] + 2 * br.ridge_height(b)) / 3
        house = (front + 2) % 4 if k in porches else int(np.argmax(touch))
        if touch[house] > mean - 0.6:
            out[k] = lean_to(b, house, mean, 0.28 if k in porches else 0.4, touch[house] + 0.4)
        else:
            out[k] = np.r_[b[:4], br.FLAT, 0, mean, 0]
    return np.array(out)


def blocks_of(f, base, front, floor0, tall):
    """Blocks of a house with their roles, heights above the base. tall: a kind of house that has porches on both floors."""
    B = f["blocks"]
    size = (B[:, 2] - B[:, 0]) * (B[:, 3] - B[:, 1])
    ends = [B[:, 2].max(), B[:, 3].max(), -B[:, 0].min(), -B[:, 1].min()]
    body = int(np.argmax(size))
    top = br.ridge_height(B[body])
    role = [F.BODY] * len(B)
    for k, b in enumerate(B):
        if not f["home"] or k == body:
            continue
        reach = [b[2], b[3], -b[0], -b[1]][front]
        deep = (b[2] - b[0]) if front in (0, 2) else (b[3] - b[1])
        stand = b[6] - base - floor0
        if deep <= 4.4 and reach > ends[front] - 1.2 and 1.6 < stand < 3.7 and br.ridge_height(b) < top - 0.25 and size[k] < 0.5 * size[body]:
            role[k] = F.PORCH
        elif tall and deep <= 3.3 and reach > ends[front] - 0.6 and 4.6 < stand < 7.4 and size[k] < 0.32 * size[body] and size[k] / deep > 0.5 * size[body] / ((B[body, 2] - B[body, 0]) if front in (0, 2) else (B[body, 3] - B[body, 1])):
            role[k] = F.PORCH
        elif stand < 3.2 and size[k] < 0.35 * size[body] and deep > 4.4 and b[4] == br.FLAT and 14 < size[k] < 48:
            role[k] = F.CARPORT
    if len(B) > 1:
        B = settle(B, body, front, {k for k, r in enumerate(role) if r == F.PORCH})
    return [(b[0], b[1], b[2], b[3], b[4], b[5], max(b[6] - base, floor0 + 2.1 if r == F.PORCH else 1.6), b[7], r) for b, r in zip(B, role)], F.PORCH in role


def beside(f, q, reach=1.1):
    """The highest roof of the building that comes close to a thing standing on another of its roofs."""
    if f["path"] == "blocks":
        x, y = q["hu"] + reach, q["hv"] + reach
        u = q["u"] + np.array([-x, 0, x, -x, x, -x, 0, x])
        v = q["v"] + np.array([-y, -y, -y, 0, 0, y, y, y])
        return float(br.union(u, v, f["blocks"], -1e3)[0].max())
    box = shapely.box(q["u"] - q["hu"], q["v"] - q["hv"], q["u"] + q["hu"], q["v"] + q["hv"])
    top = -1e3
    for p in f["parts"]:
        if p["poly"].distance(box) < reach:
            top = max(top, p["a"] + p["b"] * q["u"] + p["c"] * q["v"])
    return top


FLUES = {L.K[k] for k in ("loft", "mainstreet", "factory")}
SHEDS = {L.K[k] for k in ("metalshed", "tiltup", "bigbox", "parking", "canopy", "tank")}


def pitch_at(f, q):
    """How steep the drawn roof is where a thing stands on it."""
    if f["path"] != "parts":
        return 0.0
    at = shapely.Point(q["u"], q["v"])
    near = min(f["parts"], key=lambda p: p["poly"].distance(at))
    return float(np.hypot(near["b"], near["c"]))


def units_of(f, base, kind, home, peak):
    """What stands on the roof, heights above the base. peak: the highest roof, above the base."""
    out = []
    units = f.get("units", [])
    # Several thin things high above a low roof are the wires and branches that cross it.
    wires = peak < 22 and sum(min(q["hu"], q["hv"]) < 0.65 and q["h"] > 3.2 for q in units) > 2
    for q in units:
        big = max(q["hu"], q["hv"])
        small = min(q["hu"], q["hv"])
        k = F.BOX
        h = q["h"]
        leaf = q.get("leaf", 0)
        if peak < 22 and h > 2 and leaf > 0.15 and not (kind == L.K["church"] and leaf < 0.25 and q["rough"] > 3 and q["taper"] < 0.5):
            continue  # the edge of a crown; a steeple is ragged too, but has no leaves beside it
        if not home and h > 1.0:
            # Along the wall of a higher roof the measured surface climbs before the drawn one does: that is no thing of its own.
            rise = beside(f, q) - q["base"] - h
            if rise > -1.2 and (small < 0.8 or h > 4 or rise < 1.0):
                continue
        if h > 3 and q.get("rough", 0) > 0.9 and peak < 22 and kind != L.K["church"]:
            continue  # the crown of a tree that hangs over the roof
        pitch = pitch_at(f, q)
        if pitch > 0.15 and small > 0.65 and h < 2.5:
            continue  # a dormer or a small gable which the drawn planes pass over: no machine stands on a pitched roof
        if q["round"]:
            k = F.DRUM
        elif home:
            # A chimney clears the ridge by a metre; anything larger is a tree or a wire that the survey hung over the roof.
            h = min(h, peak + 1.2 - (q["base"] - base))
            if small > 0.65 or big > 1.2 or h < 0.5:
                continue
            k = F.CHIMNEY
        elif kind == L.K["church"] and q["peak"] > 5 and 0.8 < small < 5:
            if q.get("rough", 0) < 0.4 and q["base"] - base < peak - 1.5:
                continue  # steeples ride the ridge
            k, h = F.SPIRE, q["peak"]
        elif small < 0.65 and h > 3.2:
            if big > 1.6 or wires:
                continue  # the edge of a sign or of a wall
            k, h = F.MAST, min(q["peak"], 14)
        elif h > 9 and (q.get("rough", 0) > 1.5 or small < 1.6 or q.get("taper", 1) < 0.35):
            # No box is so slender or so ragged: these are aerials, of which the survey met some bars.
            if h > 60 or peak < 14:
                continue
            k, h = F.MAST, min(q["peak"], 14)
        elif h > 2.3 and small > 1.6:
            k = F.PENTHOUSE
        elif big < 1.0 and h > 0.9 and (kind in FLUES or pitch > 0.25 and kind not in SHEDS):
            k = F.CHIMNEY
        z = q["base"] - base - 0.05
        while k == F.PENTHOUSE and h > 25:
            # A height has one byte in the file, 25.5 m at most: a tower on a roof comes in pieces.
            out.append(dict(u=q["u"], v=q["v"], z=z, hu=q["hu"], hv=q["hv"], h=25, kind=k))
            z, h = z + 25, h - 25
        out.append(dict(u=q["u"], v=q["v"], z=z, hu=q["hu"], hv=q["hv"], h=min(h, 25), kind=k))
    return out


def far_parts(rec):
    """The same building in a few large pieces, for the distance."""
    if rec["form"] == F.TANK:
        return rec
    out = dict(rec, units=[q for q in rec["units"] if q["h"] > 2.5 and min(q["hu"], q["hv"]) > 2.0], extra=rec.get("extra"))
    if rec["form"] == F.BLOCKS:
        size = [(b[2] - b[0]) * (b[3] - b[1]) for b in rec["blocks"]]
        keep = [b for b, a in zip(rec["blocks"], size) if a > 0.12 * max(size) and b[8] == F.BODY]
        return dict(out, blocks=keep or rec["blocks"][:1], units=[])
    groups = []
    for p in sorted(rec["_flat"], key=lambda p: -p[1]):
        poly, z = p
        for g in groups:
            if abs(g["z"] - z) < 1.6:
                g["polys"].append(poly)
                g["z"] = (g["z"] * g["a"] + z * poly.area) / (g["a"] + poly.area)
                g["a"] += poly.area
                break
        else:
            groups.append(dict(z=z, a=poly.area, polys=[poly]))
    total = sum(g["a"] for g in groups)
    parts = []
    for g in groups:
        if g["a"] < 0.04 * total and g["a"] < 60:
            continue
        u = shapely.union_all([p.buffer(0.06, join_style="mitre") for p in g["polys"]]).simplify(0.8)
        for p in getattr(u, "geoms", [u]):
            if p.geom_type != "Polygon" or p.area < 12:
                continue
            rings = []
            for r, ccw in [(p.exterior, True)] + [(q, False) for q in p.interiors if shapely.Polygon(q).area > 60]:
                c = np.asarray(r.coords)[:-1]
                if (np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]) > 0) != ccw:
                    c = c[::-1]
                rings.append([(x, y, F.STREET, 0.0) for x, y in c])
            parts.append(dict(rings=rings, z=g["z"], b=0.0, c=0.0, lip=0.0))
    return dict(out, parts=parts) if parts else None


def _tile(job):
    (tx, ty), rows = job
    tab, geo, cen, area = S["tab"], S["geo"], S["cen"], S["area"]
    b = tile_bounds(NEAR, tx, ty)
    pad = 60.0
    box = (b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad)
    ground = Ground(box)
    wins = S["pictures"].window(box)
    fits = _fits((tx, ty))
    rows = [i for i in rows if fits.get(S["key"][i]) is not None]
    # Walls of buildings with free outlines, all of them at once.
    own, mid, nor, length, top, where = [], [], [], [], [], []
    shapes = {}
    for i in rows:
        f = fits[S["key"][i]]
        if f["path"] != "parts":
            continue
        rings = node(f["parts"])
        side = outer_edges(rings)
        shapes[i] = (rings, side)
        for k, rr in enumerate(rings):
            p = f["parts"][k]
            for r, ring in enumerate(rr):
                q = ring * F.STEP
                nxt = np.roll(q, -1, 0)
                d = nxt - q
                l = np.hypot(d[:, 0], d[:, 1])
                for e in np.nonzero(side[k][r] < 0)[0]:
                    m = (q[e] + nxt[e]) / 2
                    ca, sa = np.cos(f["ang"]), np.sin(f["ang"])
                    nu, nv = d[e][1] / max(l[e], 1e-6), -d[e][0] / max(l[e], 1e-6)
                    own.append(i)
                    mid.append(bp.unrotate(m[None], f["c"], f["ang"])[0])
                    nor.append((nu * ca - nv * sa, nu * sa + nv * ca))
                    length.append(l[e])
                    top.append(p["a"] + p["b"] * m[0] + p["c"] * m[1])
                    where.append((i, k, r, e))
    role_at, foot_at, front_wall = {}, {}, {}
    if own:
        own, mid, nor, length, top = np.array(own), np.array(mid), np.array(nor), np.array(length), np.array(top)
        role, foot, _, _ = S["around"].roles(own, mid, nor, length, top, S["address"], S["first"])
        for w, r, z, m, l in zip(where, role, foot, mid, length):
            role_at[w], foot_at[w] = int(r), z
            if r == F.FRONT:
                front_wall.setdefault(w[0], []).append((l, m))
    out, far, names, listed, stats = [], [], [], [], collections.Counter()
    for i in rows:
        f = fits[S["key"][i]]
        rec = {k: v[i] for k, v in tab.items()}
        tags = S["tags"].get(rec["osm_ref"] or "", {})
        note = S["notes"].get(i)
        c, ang = f["c"], f["ang"]
        e, n = float(cen[i, 0]), float(cen[i, 1])
        home = f["home"]
        r = np.random.default_rng([int(abs(e) * 10), int(abs(n) * 10), 77]).random(8)
        taste = S["taste"][:, i]
        year = float(S["year"][i])
        old_town = bool(S["old_town"][i])
        # Ground along the outline, and the plane that fits it best in the building's frame.
        line = np.asarray(shapely.segmentize(geo[i].exterior, 6.0).coords)[:-1]
        z = ground.at(line[:, 0], line[:, 1])
        z = np.where(np.isfinite(z), z, f["ground"])
        uv = bp.rotate(line, c, ang)
        base = float(np.percentile(z, 4))
        A = np.c_[np.ones(len(z)), uv]
        fall = np.linalg.lstsq(A, z, rcond=None)[0] if len(z) >= 4 and np.ptp(z) > 0.15 else np.array([z.mean(), 0, 0])
        first = S["first"][i]
        front = side_of(first, ang) if first.any() else 3
        if f["path"] == "blocks":
            body, under = br.tidy(f["blocks"], front)
            f = dict(f, blocks=body, under=under)
        second = S["second"][i]
        corner = 0
        if second.any():
            s2 = side_of(second, ang)
            corner = 1 if s2 == (front + 1) % 4 else 2 if s2 == (front + 3) % 4 else 0
        flags = (F.MEASURED if f["src"] == "lidar" else 0) | (F.FINE if f["src"] == "lidar" and f["level"] == 0 else 0) | (F.OLD_TOWN if old_town else 0)
        span_u, span_v = np.ptp(uv[:, 0]), np.ptp(uv[:, 1])
        width = float(span_v if front in (0, 2) else span_u)
        # The entrance: ground at the front plus a step or a crawl space.
        if i in front_wall:
            l, m = max(front_wall[i], key=lambda q: q[0])
            entry = float(ground.at(np.array([m[0]]), np.array([m[1]]))[0])
            entry = entry if np.isfinite(entry) else base
        else:
            ahead = (uv * np.array([(1, 0), (0, 1), (-1, 0), (0, -1)][front])).sum(1)
            entry = float(np.median(z[ahead > ahead.max() - 1.5]))
        step = (0.5 if year < 1948 else 0.2) if home and area[i] > 60 else 0.12
        floor0 = float(np.clip(entry - base + step, 0, 25))
        # Main wall height above the entrance.
        if f["path"] == "blocks":
            size = (f["blocks"][:, 2] - f["blocks"][:, 0]) * (f["blocks"][:, 3] - f["blocks"][:, 1])
            high = float(f["blocks"][int(np.argmax(size)), 6])
            peak = max(br.ridge_height(q) for q in f["blocks"])
        elif f["path"] == "parts":
            a = np.array([p["area"] for p in f["parts"]])
            t = np.array([p["a"] + p["b"] * p["poly"].centroid.x + p["c"] * p["poly"].centroid.y for p in f["parts"]])
            o = np.argsort(t)
            high = float(t[o][np.searchsorted(np.cumsum(a[o]), 0.7 * a.sum())]) if len(t) > 1 else float(t[0])
            peak = float(t.max())
        else:
            high = peak = f["eave"]
        h = high - base - floor0
        dated = 0
        past, said = S["past"].get(i), WALLS[S["said"][i]] if S["said"][i] >= 0 else None
        if S["decade"][i] >= 0:
            lo, hi = L.DECADES[S["decade"][i]][1:]
            if not lo <= year < hi:
                year = lo + (hi - lo) * (0.35 * r[7] + 0.65 * taste[2])
        start = L.first_year(tags.get("start_date") or tags.get("construction_date"))
        if note and note.get("year"):
            year, dated = note["year"], 2
        elif rec["built"]:
            year, dated = rec["built"][2], 2
        elif past:
            year, dated = past["year_built"], 1 if past["circa"] else 2
        elif start:
            year, dated = start, 2
        elif S["period"].get(i):
            lo, hi = S["period"][i]
            fits_period = not (rec["class"] in ("apartments", "parking") and area[i] > 900) and peak - base < 45
            if fits_period and not lo <= year <= hi:
                year = lo + (hi - lo) * (0.35 * r[7] + 0.65 * taste[2])
        kind, use = L.classify(rec, tags, f, area[i], peak - base - floor0 if f["path"] == "parts" else h, year, e, n, old_town, width)
        guess = looks_like((note or {}).get("name") or tags.get("name") or rec["name"])
        if guess and kind not in ("church", "school", "hospital", "parking", "tank") and not home:
            kind = guess if guess != "loft" or year < 1950 else kind
            use = dict(parking="garage", hospital="hospital", church="church", school="school", hotel="hotel", loft=use)[guess]
        if past and use == "house":
            kind = L.styled(past["style"], h, area[i]) or kind
        if kind in ("hotel", "tower_flats", "hospital") and year and year < 1946 and h > 12:
            kind = "office_early"  # tall houses of that time looked alike: a stone base, brick above, a cornice
        roof, seen = S["pictures"].roof(wins, geo[i], c, max(high - base, 2.5))
        if roof is None and rec["roof_r"]:
            lin = srgb_to_linear(np.array([rec["roof_r"], rec["roof_g"], rec["roof_b"]], np.float32) / 255)
            if (rec["veg_frac"] or 0) < 0.5:
                roof = linear_to_srgb(np.clip((lin - np.array([0.018, 0.024, 0.032])) * np.array([0.60, 0.575, 0.53]), 0.004, 0.75)) * 255
        known = roof is not None
        roof = tuple(roof) if known else (112 + 30 * (r[6] - 0.5), 106 + 30 * (r[6] - 0.5), 100 + 30 * (r[6] - 0.5))
        d = L.dress(kind, use, rec, year, h, area[i], e, n, r, taste, roof, old_town, width, said, past)
        roof = L.roof_colour(roof if known else (0, 0, 0), kind, d["roofmat"], r[6])
        extra = None
        if past and use == "house" and past["windows"]:
            extra = dict(window=SASHES.get(int(past["windows"].split("/")[0]), 3))
        if note:
            extra = extra or {}
            for k in ("wall", "trim"):
                if k in note:
                    d[k] = note[k]
            if "material" in note:
                d["wallmat"] = note["material"]
            if "glass" in note:
                extra["glass"] = note["glass"]
            if note.get("floor") and 2.4 < note["floor"] < 9:
                d["floor"] = note["floor"]
            if note.get("bay") and 0.9 < note["bay"] < 12.5:
                extra["bay"] = note["bay"]
            if note.get("w") and note.get("h"):
                extra["w"], extra["h"] = note["w"], note["h"]
            if "lit" in note:
                extra["night"] = 1
            if "dark" in note:
                use = "vacant"
            elif use == "hospital" and re.search("office|outpatient|research", note.get("name") or "", re.I):
                use = "office"  # nobody stays the night
        name = (note or {}).get("name") or tags.get("name") or rec["name"] or S["listed"].get(i)
        porch = 0
        blocks, parts, flat = [], [], []
        if f["path"] == "blocks":
            form = F.BLOCKS
            blocks, has = blocks_of(f, base, front, floor0, kind in ("harbor", "villa"))
            if has:
                porch = 2
            elif home and f["under"] and kind not in ("shed", "trailer", "new_flats"):
                porch = 1
            elif past and past["porch"]:
                porch = 1 if past["porch"] in OPEN_PORCH else 0
            elif r[7] < PORCHES.get(kind, 0):
                porch = 1
        elif f["path"] == "parts":
            form = F.PARTS
            rings, side = shapes[i]
            for k, rr in enumerate(rings):
                p = f["parts"][k]
                rows_ = []
                for q, ring in enumerate(rr):
                    m = ring * F.STEP
                    en = bp.unrotate(m, c, ang)
                    zz = ground.at(en[:, 0], en[:, 1])
                    zz = np.where(np.isfinite(zz), zz, base) - base
                    row = []
                    for v in range(len(m)):
                        a = role_at.get((i, k, q, v), INNER)
                        g = zz[v]
                        if a in (F.PARTY, F.HIDDEN):
                            g = max(min(foot_at[(i, k, q, v)] - base - 0.3, 25.5), zz[v])
                        row.append((m[v, 0], m[v, 1], a, max(g, 0.0)))
                    rows_.append(row)
                if not rows_:
                    continue
                # The file has slopes in hundredths: what that rounds away is spread evenly over the part.
                q = np.array([o[:2] for o in rows_[0]])
                slope = np.round([p["b"], p["c"]], 2)
                pa = float(np.mean(p["a"] + q @ [p["b"], p["c"]] - (q - q[0]) @ slope)) - base
                parts.append(dict(rings=rows_, z=pa, b=slope[0], c=slope[1], lip=p["lip"]))
                cc = p["poly"].centroid
                flat.append((p["poly"], p["a"] + p["b"] * cc.x + p["c"] * cc.y - base))
            if not parts:
                stats["empty"] += 1
                continue
        else:
            form = F.TANK
            blocks = [(-f["radius"], -f["radius"], f["radius"], f["radius"], 7, 0, f["eave"] - base, min(f["dome"] / f["radius"], 1.6), 0)]
        units = units_of(f, base, L.K[kind], home, peak - base)
        if use == "hospital":
            flags |= F.GENERATOR
        if dated == 2:
            flags |= F.EXACT_YEAR
        if name:
            flags |= F.NAMED
        if f["src"] == "lean":
            flags |= F.MEASURED
        garage = 0
        if kind in ("ranch", "suburb") and width > 13 and porch != 2:
            garage = (1 if r[5] < 0.5 else 2) if r[4] < (0.45 if kind == "ranch" else 0.75) else 0
        cell = (int((e - ROOT_MIN) // tile_size(NEAR)) & 3) | (int((n - ROOT_MIN) // tile_size(NEAR)) & 3) << 2
        q = dict(
            c=c, ang=ang, base=base, floor0=floor0, form=form, flags=flags, tilt=(float(fall[1]), float(fall[2])), kind=L.K[kind], use=L.USE[use],
            wall=d["wall"], trim=d["trim"], accent=d["accent"], roof=roof, wallmat=L.WALL[d["wallmat"]], roofmat=L.ROOF[d["roofmat"]],
            year=int(np.clip(round(year), 1801, 2054)) if year else 0, floor=d["floor"], ground=d["ground"], front=front | corner << 2 | porch << 4 | garage << 6, cell=0,
            blocks=blocks, parts=parts, units=units, extra=extra, _flat=flat, _name=name, _dated=dated, _en=(e, n), _past=past,
        )  # fmt: skip
        stats[kind] += 1
        stats["src " + f["src"]] += 1
        out.append(q)
        tall = peak - base
        if tall > 12.5 or area[i] > 1700 or tall > 8.5 and area[i] > 700 or form == F.TANK and area[i] > 250:
            g = far_parts(q)
            if g:
                q["cell"] = 1  # in a near tile: this one also stands in the city-wide set
                far.append((tall * np.sqrt(area[i]), dict({k: v for k, v in g.items() if k != "_flat"}, cell=cell)))
    # Neighbours follow each other in the file: close in the scene, close in memory, small steps between numbers.
    size = tile_size(NEAR)
    key = lambda q: _morton(int((q["_en"][0] - b[0]) / size * 64), int((q["_en"][1] - b[1]) / size * 64))
    out.sort(key=key)
    for q in out:
        if q["_name"]:
            names.append((round(q["c"][0] * 10), round(q["c"][1] * 10), q["_name"], q["year"] if q["_dated"] == 2 else 0))
        if q["_past"]:
            v = q["_past"]
            listed.append((round(q["c"][0] * 10), round(q["c"][1] * 10), v["year_built"], int(v["circa"]), v["style"] or "", v["district"]))
    data = F.encode_tile(out, NEAR, tx, ty, "near") if out else b""
    return data, far, names, listed, stats, len(out)


def _morton(x, y):
    k = 0
    for b in range(7):
        k |= ((x >> b) & 1) << (2 * b) | ((y >> b) & 1) << (2 * b + 1)
    return k


def survey():
    """What needs the whole city at once: ages, spread over each block group, and tastes shared by neighbours."""
    c = database()
    r = c.sql(f"select id, e, n, area_m2, acs_bg, nsi_bg_med_year from '{RAW}/structures/buildings_r1_joined.parquet' order by id").fetchnumpy()
    cen, area = np.stack([r["e"], r["n"]], 1), np.asarray(r["area_m2"], float)
    med = np.ma.filled(np.ma.masked_invalid(np.ma.asarray(r["nsi_bg_med_year"], float)), 0)
    year, _ = L.years(dict(acs_bg=r["acs_bg"], nsi_bg_med_year=med), cen, cen, area)
    taste = np.stack([L.ranks(L.Noise(100 + k, [70, 45, 160, 120, 90][k]).at(cen[:, 0], cen[:, 1])) for k in range(5)])
    ids = numbers(r["id"])
    o = np.argsort(ids)
    W["ids"] = ids[o]
    # What is known or estimated of single houses. Only buildings that are drawn have an entry.
    decade, said = np.full(len(ids), -1, np.int8), np.full(len(ids), -1, np.int8)
    p = RAW / "structures/house_style.parquet"
    if p.exists():
        v = c.sql(f"select id, decade, wall from '{p}'").fetchall()
        at = np.searchsorted(W["ids"], numbers([x[0] for x in v]))
        named = {d[0]: k for k, d in enumerate(L.DECADES)} | {"2020s": len(L.DECADES) - 1}
        decade[at], said[at] = [named.get(x[1], -1) for x in v], [WALLS.index(x[2]) for x in v]
    p, past = RAW / "structures/historic_buildings.parquet", {}
    if p.exists():
        t = c.sql(f"select id, year_built, circa, style, wall, brick_colour, storeys, roof_material, porch, windows, terra_cotta, district from '{p}' where not may_be_replaced")
        past = {x[0]: dict(zip(t.columns, x)) for x in t.fetchall()}
    W.update(decade=decade, said=said, past=past)
    W.update(year=year.astype(np.float32)[o], taste=taste.astype(np.float32)[:, o], districts=L.districts())
    s = tile_size(FAR)
    return sorted({(int(x), int(y)) for x, y in np.unique(np.floor((cen - ROOT_MIN) / s).astype(int), axis=0)})


W = {}
WALLS = ["brick", "wood", "siding", "stucco", "stone"]  # as house_style.parquet calls them
# Panes of the upper and the lower sash, and the window types of src/workers/buildings.looks.ts.
SASHES = {1: 1, 2: 2}  # and 3 for all with more
# Share of houses with a porch, as the nominations to the National Register count them; for the kinds after 1955 an estimate.
PORCHES = dict(shotgun=0.95, bungalow=0.95, foursquare=0.95, villa=0.9, harbor=0.9, cottage=0.72, tudor=0.47, ranch=0.4, suburb=0.5)
OPEN_PORCH = "full half partial 3/4 three-quarter portico screened recessed inset wraparound wrap-around".split() + ["wrap around"]


def numbers(ids):
    """Building ids as numbers: their first sixteen hexadecimal digits. Ids of our own making give 0."""
    return np.array([int(i.replace("-", "")[:16], 16) if len(i) > 30 else 0 for i in ids], np.uint64)


def prepare(tab, geo, bounds):
    """Fronts, ages and names of one block of the city."""
    S.clear()
    _fits.cache_clear()
    cen = shapely.get_coordinates(shapely.centroid(geo))
    area = shapely.area(geo)
    at = np.minimum(np.searchsorted(W["ids"], numbers(tab["id"])), len(W["ids"]) - 1)
    S.update(tab=tab, geo=geo, cen=cen, area=area, key=[fitting._key({"id": tab["id"][i]}, geo[i]) for i in range(len(geo))])
    for i in np.lexsort((cen // tile_size(NEAR)).T):  # tile by tile, so that each file of shapes is read once
        f = fit_of(i)
        if f and f.get("shift"):
            geo[i] = shapely.transform(geo[i], lambda p, d=f["shift"]: p + d)
    S["year"], S["taste"] = W["year"][at].astype(float), W["taste"][:, at]
    same = W["ids"][at] == numbers(tab["id"])  # what we added ourselves is not in the table
    S["decade"], S["said"] = np.where(same, W["decade"][at], -1), np.where(same, W["said"][at], -1)
    S["past"] = {i: W["past"][k] for i, k in enumerate(tab["id"]) if k in W["past"]}
    S["tags"] = osm_tags(tab["osm_ref"])
    S["address"] = [plain(S["tags"].get(r or "", {}).get("addr:street")) or None for r in tab["osm_ref"]]
    S["old_town"] = shapely.contains_xy(L.DOWNTOWN, cen[:, 0], cen[:, 1])
    harbor = shapely.contains_xy(L.HARBOR_TOWN, cen[:, 0], cen[:, 1])
    S["year"][harbor] = 1990 + 16 * S["taste"][2][harbor]
    period, listed = {}, {}
    tree = shapely.STRtree(shapely.points(cen))
    for g, name, kind, _ in W["districts"]:
        if kind == "district" and g.geom_type != "Point":
            p = L.period_of(name)
            if p:
                for i in tree.query(g, predicate="contains"):
                    if i not in period or p[1] - p[0] < period[i][1] - period[i][0]:
                        period[int(i)] = p
        elif kind == "building":
            near = tree.query(g.centroid.buffer(70))
            spot = g.centroid if g.geom_type == "Point" else g.representative_point()
            best = [i for i in near if geo[i].distance(spot) < 14 and area[i] > 60]
            if best:
                listed[int(max(best, key=lambda i: area[i]))] = name
    S.update(period=period, listed=listed)
    st = Streets(*streets((bounds[0] - 300, bounds[1] - 300, bounds[2] + 300, bounds[3] + 300)))
    S["first"], S["second"], _ = st.fronts(cen, np.sqrt(area) * 0.62, S["address"])
    S["around"] = Surroundings(st, geo, fit_of)
    S["notes"] = notes(cen, area)
    S["pictures"] = W.setdefault("pictures", None) or Pictures()
    W["pictures"] = S["pictures"]


def _block(job):
    """A block, or None when it went wrong: hours of work on the others must not be lost for one."""
    try:
        return job[0], block(*job)
    except Exception:
        traceback.print_exc()
        return job[0], None


def block(tile, area, measure, stamp, fresh=False):
    """One far tile and the sixteen near tiles inside it. Tiles that would come out as they did last time are taken from there."""
    fx, fy = tile
    if stamp:
        stamp = stamps([tile])[tile]  # a survey may have arrived since the start
    b = tile_bounds(FAR, fx, fy)
    m = 160
    got = dict(stamp=stamp, near={}, far=None, names=[], listed=[], stats=collections.Counter(), tiles={})
    tab, geo = buildings([b[0] - m, b[1] - m, b[2] + m, b[3] + m])
    if len(geo):
        tab, geo, _ = without_doubles(tab, geo)
        if measure:
            only = b if area is None else (max(b[0], area[0]), max(b[1], area[1]), min(b[2], area[2]), min(b[3], area[3]))
            fitting.run(tab, geo, 1, only=only, quiet=True)
        s = tile_size(NEAR)
        cen = shapely.get_coordinates(shapely.centroid(geo))
        tiles = collections.defaultdict(list)
        for i, (e, n) in enumerate(cen):
            if b[0] <= e < b[2] and b[1] <= n < b[3] and not (area and not (area[0] < e < area[2] and area[1] < n < area[3])):
                tiles[(int((e - ROOT_MIN) // s), int((n - ROOT_MIN) // s))].append(i)
        made = marks(tiles) if stamp else {}
        last = ((piece(tile) or {}).get("tiles") or {}) if stamp and not fresh else {}
        todo = [t for t in sorted(tiles) if t not in last or last[t]["mark"] != made[t]]
        if todo:
            c = np.array([tile_bounds(NEAR, *t) for t in todo])
            c = [*(c[:, :2].min(0)), *(c[:, 2:].max(0))]
            use = np.flatnonzero((cen[:, 0] > c[0] - m) & (cen[:, 0] < c[2] + m) & (cen[:, 1] > c[1] - m) & (cen[:, 1] < c[3] + m))
            at = {int(i): k for k, i in enumerate(use)}
            prepare({k: [v[i] for i in use] for k, v in tab.items()}, geo[use], c)
        for t, rows in sorted(tiles.items()):
            if t in todo:
                one = dict(mark=made.get(t), near=None, far=[], names=[], listed=[], stats=collections.Counter())
                if (fitting.CACHE / f"{t[0]}_{t[1]}.pkl").exists():
                    data, far, names, listed, stats, n = _tile((t, [at[i] for i in rows]))
                    if n:
                        one.update(near=(data, n), far=far, names=names, listed=listed, stats=stats)
            else:
                one = last[t]
            got["tiles"][t] = one
            if one["near"]:
                got["near"][t] = one["near"]
            for k in ("names", "listed", "stats"):
                got[k] += one[k]
        far = sorted((f for t in sorted(got["tiles"]) for f in got["tiles"][t]["far"]), key=lambda v: -v[0])
        if far:
            got["far"] = (F.encode_tile([v[1] for v in far], FAR, fx, fy, "far"), len(far))
        got["built"] = len(todo)
    if stamp:
        PIECES.mkdir(parents=True, exist_ok=True)
        tmp = PIECES / f"{fx}_{fy}.tmp"
        tmp.write_bytes(pickle.dumps(got, protocol=5))
        tmp.rename(PIECES / f"{fx}_{fy}.pkl")
    return got


def stamps(todo):
    """What each block is made from, in short: when this changes, the block is built again."""
    hand, facts = replaced(), researched()
    out = {}
    for t in todo:
        near = [(4 * t[0] + x, 4 * t[1] + y) for x in range(4) for y in range(4)]
        made = [VERSION, [fitting.stamp_of(n) for n in near], *surroundings(tile_bounds(FAR, *t), hand, facts)]
        out[t] = hashlib.sha1(json.dumps(made).encode()).hexdigest()
    return out


def marks(tiles):
    """The same for near tiles, with the measured shapes themselves in the place of the lidar. Walls know their neighbours, so those count too."""
    hand, facts = replaced(), researched()
    shapes = functools.lru_cache(None)(lambda x, y: zlib.crc32(p.read_bytes()) if (p := fitting.CACHE / f"{x}_{y}.pkl").exists() else 0)
    out = {}
    for x, y in tiles:
        made = [VERSION, [shapes(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)], *surroundings(tile_bounds(NEAR, x, y), hand, facts)]
        out[(x, y)] = hashlib.sha1(json.dumps(made).encode()).hexdigest()
    return out


def surroundings(b, hand, facts):
    """What besides the lidar goes into the buildings of an area: what is modelled by hand, notes, and the state of the other sources."""
    mark = lambda n: int((RAW / n).stat().st_mtime) if (RAW / n).exists() else 0
    box = shapely.box(b[0] - 160, b[1] - 160, b[2] + 160, b[3] + 160)
    core = box.intersects(shapely.box(*R0))
    said = []
    for rows in facts.values():
        for r in rows:
            at = shapely.Polygon(r["ring"]) if "ring" in r else shapely.Point(r["e"], r["n"]) if "e" in r else None if isinstance(r, dict) or isinstance(r[0], str) else shapely.Point(r[:2])
            if core if at is None else box.intersects(at):
                said.append(r)
    files = ["imagery/r1_albedo.tif", "ground/r1_4m.tif", *(f"structures/{n}.parquet" for n in ("buildings_r1_joined", "house_style", "historic_buildings"))] + (["imagery/r0_albedo.tif", "imagery/r0_2025_030.tif", "ground/r0_1m.tif"] if core else [])
    return [[g.wkt for g in hand if box.intersects(g)], said, [mark(n) for n in files]]


def piece(t):
    p = PIECES / f"{t[0]}_{t[1]}.pkl"
    try:
        return pickle.loads(p.read_bytes())
    except (OSError, EOFError, pickle.UnpicklingError):
        return None


def register(rows):
    """Buildings in the nominations of historic districts, column by column: places in steps of 10 cm from one to the next."""
    rows = sorted(rows, key=lambda v: (v[5], v[1] // 1000, v[0]))
    said = lambda v: re.sub(r"\s*\(.*\)", "", v.replace("--", "-").replace("Additon", "Addition"))
    styles, areas = sorted({v[4] for v in rows}), sorted({said(v[5]) for v in rows})
    e, n = (np.diff([v[k] for v in rows], prepend=0).tolist() for k in (0, 1))
    return dict(e=e, n=n, year=[v[2] for v in rows], circa=[v[3] for v in rows], style=[styles.index(v[4]) for v in rows], area=[areas.index(said(v[5])) for v in rows], styles=styles, areas=areas)


def publish(pieces):
    """Writes all finished blocks into a new folder and swaps it in."""
    stats, names, listed = collections.Counter(), [], []
    near, far = {}, {}
    with fresh_dir(OUT / "buildings") as out:
        (out / "near").mkdir()
        (out / "far").mkdir()
        for t, got in pieces:
            for (x, y), (data, n) in got["near"].items():
                (out / f"near/{x}_{y}.bin").write_bytes(data)
                near[(x, y)] = (len(data), n)
            if got["far"]:
                (out / f"far/{t[0]}_{t[1]}.bin").write_bytes(got["far"][0])
                far[t] = (len(got["far"][0]), got["far"][1])
            names += got["names"]
            listed += got.get("listed", [])
            stats += got["stats"]
        text = gz(json.dumps(dict(names=sorted(names), register=register(listed)), separators=(",", ":"), ensure_ascii=False).encode())
        (out / "names.bin").write_bytes(text)
        idx = {}
        for name, level, store in (("near", NEAR, near), ("far", FAR, far)):
            write_index(out / "tmp.json", {level: set(store)})
            idx[name] = json.loads((out / "tmp.json").read_text())
        (out / "tmp.json").unlink()
        idx["count"] = sum(v[1] for v in near.values())
        (out / "index.json").write_text(json.dumps(idx, separators=(",", ":")))
    print(dict(stats.most_common()))
    print(idx["count"], "buildings,", len(near), "near tiles", round(sum(v[0] for v in near.values()) / 1e6, 2), "MB, largest", max(v[0] for v in near.values()) // 1000, "kB;",
          sum(v[1] for v in far.values()), "far buildings", round(sum(v[0] for v in far.values()) / 1e6, 2), "MB; names", len(text) // 1000, "kB")  # fmt: skip


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--jobs", type=int, default=2)
    a.add_argument("--area", type=float, nargs=4)
    a.add_argument("--fresh", action="store_true")
    a.add_argument("--as-is", action="store_true")
    a.add_argument("--most", type=int, default=1000, help="stop after this many blocks; the next run goes on from there")
    q = a.parse_args()
    t0 = time.time()
    todo = survey()
    if q.area:
        todo = [t for t in todo if (lambda b: b[2] > q.area[0] and b[3] > q.area[1] and b[0] < q.area[2] and b[1] < q.area[3])(tile_bounds(FAR, *t))]
    sample = bool(q.area or q.as_is)  # not worth keeping
    made = {t: "" for t in todo} if sample else stamps(todo)
    have = {} if sample or q.fresh else {t: p["stamp"] for t in todo if (p := piece(t))}
    work = [t for t in todo if sample or have.get(t) != made[t]]
    # What was never built first, then downtown, then the rest from the middle outwards: so there is a whole city early on.
    rank = lambda t: 1 if not piece(t) else 2 if shapely.box(*tile_bounds(FAR, *t)).intersects(shapely.box(*R0)) else 3
    work.sort(key=lambda t: (rank(t), np.hypot(*(np.array(tile_bounds(FAR, *t)[:2]) + 2560))))
    print("prepared", f"{time.time() - t0:.0f}s,", len(work), "of", len(todo), "blocks to build", flush=True)
    left = max(0, len(work) - q.most)
    work = work[: q.most]
    gc.collect()
    gc.freeze()
    done, count, failed = {}, 0, []
    if work:
        with mp.get_context("fork").Pool(q.jobs, maxtasksperchild=4) as pool:
            for t, got in pool.imap_unordered(_block, [(t, q.area, not q.as_is, made[t], q.fresh) for t in work]):
                if got is None:
                    failed.append(t)
                    continue
                n = sum(v[1] for v in got["near"].values())
                count += n
                if sample:
                    done[t] = got
                print(t, n, "buildings,", got["far"][1] if got["far"] else 0, "far,", got.get("built", 0), "tiles built,", f"{count} done, {time.time() - t0:.0f}s", flush=True)
    if failed:
        sys.exit(f"not built: {failed}")
    if left:
        sys.exit(f"{left} blocks left")
    publish(sorted(done.items()) if sample else ((t, p) for t in sorted(todo) if (p := piece(t))))
    print(f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
