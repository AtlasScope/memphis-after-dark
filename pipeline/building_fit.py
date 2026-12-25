"""Measures the shape of every building once and keeps the result, block by block of the city.

    python pipeline/building_fit.py [--fresh] [--jobs 2] [--area e0 n0 e1 n1]

The cache (MAD_RAW/cache/buildings) holds one file per 1.28 km tile. A tile is measured again when the lidar,
the outlines or VERSION change. How buildings look is decided later, in buildings.py.
"""
import argparse
import collections
import functools
import json
import multiprocessing as mp
import pickle
import sys
import time
import zlib

import cv2
import numpy as np
import rasterio
import rasterio.enums
import rasterio.windows
import shapely

import building_parts as bp
import building_roofs as br
import building_rounds as rounds
from building_looks import DOWNTOWN
from building_sources import R0, Ground, Lidar, buildings, without_doubles
from common import GAUGE_ZERO, RAW, ROOT_MIN, tile_size

VERSION = 12  # of the shapes fitted to lidar
RECORDS = 9  # of the shapes made up from records alone
COARSE = 2  # of the way the cells of the city-wide survey are read
LEVEL = 6
CACHE = RAW / "cache/buildings"
HOMES = ("house", "detached", "semidetached_house", "bungalow", "static_caravan", "trailer", "shed", "garage", "garages", "carport", "cabin")


def is_home(rec, area, centre):
    """One- and two-family houses and their outbuildings."""
    occ, cls = rec["nsi_occ"] or "", rec["class"] or ""
    if cls not in HOMES and DOWNTOWN.covers(centre):
        return False
    if cls in ("apartments", "church", "school", "retail", "commercial", "industrial", "warehouse", "office", "hotel", "hospital"):
        return False
    if occ[:3] in ("COM", "IND", "GOV", "EDU", "REL", "AGR") and cls not in HOMES and not (occ == "REL1" and area < 180 and not rec["subtype"]):
        return False
    if occ[:4] in ("RES1", "RES2") or occ[:5] in ("RES3A", "RES3B") or cls in HOMES:
        return area < 900
    return area < 330 and (rec["subtype"] in (None, "residential", "outbuilding"))


def is_tank(rec):
    """Whether a round building would be a tank or a bin for grain rather than something with windows."""
    occ = (rec["nsi_occ"] or "")[:3]
    return occ not in ("REL", "EDU", "GOV", "RES", "COM") and rec["class"] in (None, "industrial", "warehouse", "agricultural", "farm") and not rec["name"]


def known_height(rec, lean, area, home):
    """Height above ground from records when the lidar saw nothing, and where it comes from."""
    flats = rec["class"] in ("apartments", "dormitory") or (rec["nsi_occ"] or "")[:4] == "RES3"
    if rec["built"]:
        return float(rec["built"][0]), "research"
    # The lean of a wall in the aerial picture is hard to read for low buildings; two storeys is the least for flats.
    least = 7.2 if flats and area > 180 else 3.4 if area > 150 else 2.4
    if lean.get(rec["id"], 0) >= least:
        return float(lean[rec["id"]]), "lean"
    if rec["tagged_height_m"]:
        return float(rec["tagged_height_m"]), "tag"
    if rec["num_floors"]:
        return rec["num_floors"] * (3.0 if home else 3.6) + (1.6 if home else 0.8), "tag"
    if rec["nga_h_mean"] and (rec["nga_cov"] or 0) > 0.4 and least - 0.6 < rec["nga_h_mean"] < 40:
        return float(rec["nga_h_mean"] + (1.0 if home else 0.0)), "nga"
    if rec["ml_height_m"] and least < rec["ml_height_m"] < 60:
        return float(rec["ml_height_m"]), "ml"
    if flats and area > 180:
        return 9.6, "guess"
    if rec["nsi_story"] and (rec["nsi_dist"] or 99) < 25:
        return rec["nsi_story"] * (3.0 if home else 3.8) + (1.8 if home else 0.8), "nsi"
    return (3.2 if area < 60 else 5.4 if area < 500 else 7.5), "guess"


def sloping(rec):
    """Whether the records speak of a pitched roof, or at least not of a level one."""
    _, roof = rec.get("told") or (None, None)
    return roof not in ("flat", "parapet") if roof else rec["nga_roof"] != "Flat"


def hipped(rec):
    """Whether a house that nobody saw clearly from above gets hips: as the register has it, else as often as the survey finds them."""
    _, roof = rec.get("told") or (None, None)
    return any(w in roof for w in ("hip", "pyramid", "mansard")) if roof else rec["id"][0] < "9"


def from_records(poly, uvp, rec, lean, ground, area, home, c, ang):
    """A plausible shape for a building that the lidar did not see."""
    h, why = known_height(rec, lean, area, home)
    storeys, _ = rec.get("told") or (None, None)
    flats = rec["class"] in ("apartments", "dormitory") or (rec["nsi_occ"] or "")[:4] == "RES3"
    pitched = (home or flats and area < 1500 and h < 13) and sloping(rec)
    if pitched:
        rects, cover, _ = br.rectangles(uvp)
        if rects and cover > 0.8:
            s = np.tan(np.radians(np.clip(rec["nga_slope"] or 24.0, 12, 42)))
            if storeys and storeys % 1:
                s = max(s, 0.62)  # the half storey lies under the roof
            blocks = []
            for k, r in enumerate(rects):
                wide = r[2] - r[0] >= r[3] - r[1]
                half = min(r[2] - r[0], r[3] - r[1]) / 2
                blocks.append(np.r_[r, br.GABLE_U if wide else br.GABLE_V, 3 if k == 0 and hipped(rec) else 0, 0.0, s if half > 1.2 else 0.25])
            top = br.ridge_height(blocks[0])
            eave = max(2.5, min(h - top, 10.0 if flats else 7.5))
            if home and storeys and storeys < 4:
                eave, why = 0.6 + 3.1 * int(storeys), "register"
            for b in blocks:
                b[6] = ground + eave
            return dict(path="blocks", blocks=np.array(blocks), units=[], src=why)
    p = dict(poly=uvp, a=ground + max(h, 2.6), b=0.0, c=0.0, lip=0.0, area=area)
    return dict(path="parts", parts=[p], units=[], src=why)


def body_of(blocks):
    """Index of the largest block."""
    return int(np.argmax((blocks[:, 2] - blocks[:, 0]) * (blocks[:, 3] - blocks[:, 1])))


def pitch(blocks, rec):
    """
    Cells of two metres often cannot tell a low gable from a level roof, and a tree beside it tilts what they see.
    Houses here have gables and hips: gives them one of the same volume. Lower roofs, such as porches, stay as they are.
    """
    s = np.tan(np.radians(np.clip(rec["nga_slope"] or 24.0, 14, 40)))
    out, body = blocks.copy(), body_of(blocks)
    across = np.where(np.isin(out[:, 4], (br.SHED_U0, br.SHED_U1)), out[:, 2] - out[:, 0], out[:, 3] - out[:, 1])
    mean = out[:, 6] + np.where(out[:, 4] < br.FLAT, out[:, 7] * across / 2, 0.0)
    for k, b in enumerate(out):
        wide, half = b[2] - b[0] >= b[3] - b[1], min(b[2] - b[0], b[3] - b[1]) / 2
        if b[4] >= br.SHED_U0 and half > 1.6 and mean[k] > mean[body] - 1.2:
            hips = 3 if k == body and hipped(rec) else 0
            b[4:] = [br.GABLE_U if wide else br.GABLE_V, hips, mean[k] - s * half * (0.4 if hips else 0.5), s]
    return out


def seated(shape, uv, z, ground, q):
    """Moves a shape made up from records up or down to the few cells of its roof that the survey did hit."""
    if shape["path"] != "blocks" or len(z) < 3:
        return shape
    top = br.union(uv[:, 0].copy(), uv[:, 1].copy(), shape["blocks"], -1e3, q)[0]
    on = top > -500
    if on.sum() >= 3:
        eave = shape["blocks"][:, 6].min()
        shape["blocks"][:, 6] += np.clip(np.median(z[on] - top[on]), max(-1.5, ground + 2.3 - eave), 1.5) if eave > ground + 2.3 else 0.0
    return shape


def register(poly, lidar, alone):
    """
    Outlines of tall buildings were often traced along the leaning walls of an aerial picture and stand metres away from the
    building. Finds how far to slide one so that it covers what the survey saw. alone: no other outline touches it.
    """
    res, reach, rim = lidar.res, 9.0, 2.5
    e0, n1 = lidar.dsm.e0, lidar.dsm.n1
    b = poly.bounds
    x0, x1 = int((b[0] - reach - rim - e0) / res), int((b[2] + reach + rim - e0) / res) + 1
    y0, y1 = int((n1 - b[3] - reach - rim) / res), int((n1 - b[1] + reach + rim) / res) + 1
    h, w = lidar.dsm.a.shape
    if x0 < 0 or y0 < 0 or x1 > w or y1 > h or (x1 - x0) * (y1 - y0) > 1.5e6:
        return None
    rise = lidar.dsm.a[y0:y1, x0:x1] - lidar.dtm.a[y0:y1, x0:x1]
    cls = lidar.cls.a[y0:y1, x0:x1]
    xy = [np.round(((np.asarray(r.coords) - (e0, n1)) * (1, -1) / res - (x0, y0)) * 256 - 128).astype(np.int32) for r in [poly.exterior, *poly.interiors]]
    inside = np.zeros((y1 - y0, x1 - x0), np.uint8)
    cv2.fillPoly(inside, xy, 1, lineType=cv2.LINE_8, shift=8)
    got = (inside > 0) & (cls == 6) & np.isfinite(rise)
    if got.sum() < 60:
        return None
    tall = float(np.median(rise[got]))
    if tall < 9 or not alone and tall < 20:
        return None
    up = (np.nan_to_num(rise) > 0.5 * tall) & (cls != 5)
    k = 2 * int(round(rim / res)) - 1
    ring = cv2.dilate(inside, np.ones((k, k), np.uint8)) - inside
    m = int(round(reach / res))
    t = inside / inside.sum() - ring / ring.sum()
    score = cv2.matchTemplate(up.astype(np.float32), t[m:-m, m:-m].astype(np.float32), cv2.TM_CCORR)
    dy, dx = np.mgrid[-m : score.shape[0] - m, -m : score.shape[1] - m] * res
    score = score - 0.006 * np.hypot(dx, dy)
    j, i = np.unravel_index(int(np.argmax(score)), score.shape)
    if score[j, i] - score[m, m] < 0.07 or np.hypot(dx[j, i], dy[j, i]) < 0.9:
        return None
    return float(dx[j, i]), float(-dy[j, i])


def raised(parts, units):
    """
    Things that cover a good share of a level part, all about as high, are the real roof of it: the survey looked through
    an unfinished roof onto the floor below. Lifts the part and drops them.
    """
    keep = list(units)
    for p in parts:
        if p.get("crown"):
            # What is left of the crown is no machine on the roof either.
            keep = [q for q in keep if q["h"] < 1.6 or not p["poly"].contains(shapely.Point(q["u"], q["v"]))]
            continue
        if p["b"] or p["c"] or p["area"] < 60:
            continue
        on = [q for q in keep if q["h"] > 1.6 and p["poly"].contains(shapely.Point(q["u"], q["v"]))]
        if not on:
            continue
        size = np.array([4 * q["hu"] * q["hv"] for q in on])
        high = np.array([q["h"] for q in on])
        mid = float(np.average(high, weights=size))
        same = np.abs(high - mid) < 1.0
        if size[same].sum() > 0.42 * p["area"]:
            p["a"] += mid
            p["h"] += mid
            keep = [q for q in keep if not any(q is o for o in on)]
    return keep


def measure(rec, poly, lidar, lean, drawn, alone=True):
    """The shape of one building: a dict, or None when nothing stands there. drawn: height of the ground in the scene."""
    area = poly.area
    shift = register(poly, lidar, alone) if lidar.ok and lidar.level == 0 and area > 90 and not rec["built"] else None
    if shift:
        poly = shapely.transform(poly, lambda q: q + shift)
    home = is_home(rec, area, poly.centroid)
    p = poly.simplify(0.12)
    if p.geom_type != "Polygon" or p.is_empty or not p.is_valid:
        p = poly
    c = np.array(p.centroid.coords[0])
    around = 4 * np.pi * area / max(p.exterior.length**2, 1e-6)
    tank = rec["class"] in ("storage_tank", "silo") or (around > 0.93 and len(p.exterior.coords) > 9 and area > 12)
    ang = bp.frame_of(p)
    uvp = shapely.transform(p, lambda q: bp.rotate(q, c, ang))
    out = dict(c=c, ang=ang, area=area, home=home)
    if shift:
        out["shift"] = shift
    if not lidar.ok or rec["built"]:
        return dict(out, **from_records(p, uvp, rec, lean, drawn, area, home, c, ang), ground=drawn, err=9.0)
    xy = np.asarray(p.exterior.coords)
    k = br.gather(lidar.dsm.a, lidar.cls.a, lidar.dtm.a, lidar.dsm.e0, lidar.dsm.n1, lidar.res, xy[:, 0].copy(), xy[:, 1].copy(), c[0], c[1], np.cos(ang), np.sin(ang))
    k[:, 2] -= GAUGE_ZERO
    k[:, 4] -= GAUGE_ZERO
    q = 0.0
    if lidar.level:
        # Cells of the city-wide survey hold their highest return: on a slope one from the upper corner, and never one that is too low.
        q = 0.38 * lidar.res * (abs(np.cos(ang)) + abs(np.sin(ang)))
        k[:, 2] -= 0.05
    k[:, 4] = np.where(np.isfinite(k[:, 4]), k[:, 4], drawn)
    rise = k[:, 2] - k[:, 4]
    ground = float(np.median(k[:, 4])) if len(k) else drawn
    roof = (k[:, 3] == 6) & (rise > 1.8)
    open_ground = ((k[:, 3] == 2) | (k[:, 3] == 1) | (k[:, 3] == 0)) & (rise < 1.8)
    out["ground"] = ground
    if lidar.level == 1 and len(k) and (k[:, 3] == 0).mean() > 0.5:
        # South of the state line nobody has flown a survey that this one could be made of.
        return dict(out, **from_records(p, uvp, rec, lean, ground, area, home, c, ang), err=9.0)
    if len(k) >= 4 and open_ground.mean() > 0.72 or len(k) == 0:
        # The survey shows bare ground. Either it was built since, or nothing stands here.
        if len(k) and rec["presence"] == "check" and not lean.get(rec["id"]):
            return None
        return dict(out, **from_records(p, uvp, rec, lean, ground, area, home, c, ang), err=9.0)
    if tank:
        top = float(np.median(k[roof, 2])) if roof.sum() >= 3 else ground + known_height(rec, lean, area, home)[0]
        r = np.hypot(k[:, 0], k[:, 1])
        R = np.sqrt(area / np.pi)
        rim, mid = k[roof & (r > 0.6 * R) & (r < 0.92 * R), 2], k[roof & (r < 0.3 * R), 2]
        dome = float(np.clip(np.median(mid) - np.median(rim), 0, 0.6 * R)) if len(rim) > 2 and len(mid) > 0 else 0.0
        eave = float(np.median(rim)) if len(rim) > 2 else top
        return dict(out, path="tank", radius=R, eave=eave, dome=dome if dome > 0.35 else 0.0, units=[], src="lidar", err=0.1)
    use = roof if roof.sum() >= max(6, 0.12 * len(k)) else (rise > 1.8) & (k[:, 3] != 5)
    if use.sum() < 5:
        return dict(out, **from_records(p, uvp, rec, lean, ground, area, home, c, ang), err=9.0)
    canopy = rec["class"] == "roof"
    uv, z, w = k[use, :2], k[use, 2], np.ones(int(use.sum()))
    if home:
        # Points in the crowns of trees beside a house can carry the class of a building.
        top = np.median(z) + 4.5
        z_ok = z < top
        uv, z, w = uv[z_ok], z[z_ok], w[z_ok]
    a = b = None
    if area < 2600 and not canopy and len(p.interiors) == 0:
        rects, cover, over = br.rectangles(uvp, gap=1.2 if area < 400 else 1.6)
        if rects and cover > (0.8 if home else 0.9) and over < (0.25 if home else 0.12):
            blocks, _ = br.fit(uv, z, w, rects, lidar.res, q)
            if blocks is not None:
                if home and lidar.level == 1 and blocks[body_of(blocks), 4] >= br.SHED_U0 and sloping(rec):
                    blocks = pitch(blocks, rec)
                blocks = br.cross_gables(uv, z, w, blocks, lidar.res, q)
                blocks = plausible(blocks, ground, home, rec)
                if lidar.level == 1 and not home:
                    blocks = uncrowned(blocks, k)
                if len(blocks):
                    a = dict(path="blocks", blocks=blocks, err=br.error(uv[:, 0].copy(), uv[:, 1].copy(), z, w, blocks, q))
    level = a is None or np.all(a["blocks"][:, 4] == br.FLAT)
    # Everything that is not a plain house also gets a try with free outlines and level or tilted parts.
    # Not so houses in the 2 m survey: what looks like steps in their roofs are the crowns of trees.
    if a is None or not home and (level or a["err"] > 0.16 or area > 700) or home and lidar.level == 0 and (a["err"] > 0.42 and area > 160 or level and area > 120):
        cell = lidar.res if lidar.level == 0 else 1.0 if area < 3000 else 2.0
        if area > 24000 and lidar.level == 0:
            cell = 1.0
        g = bp.Grid(p, lidar.sample, cell, ang)
        g.z -= GAUGE_ZERO
        g.ground -= GAUGE_ZERO
        parts = bp.borrowed(g, bp.cut(g, detail=1.0 if lidar.level == 0 else 0.6))
        disc = rounds.find(g, is_tank(rec)) if parts and not home else []
        if disc:
            if len(disc) == 1 and is_tank(rec) and not disc[0].get("crown") and 0.75 < np.pi * disc[0]["r"] ** 2 / area < 1.3:
                r = disc[0]
                h = np.interp([0.0, r["r"]], r["knots"], r["heights"]) if r["knots"] else np.repeat(r["heights"], 2)
                return dict(out, c=bp.unrotate(np.array([[r["u"], r["v"]]]), c, ang)[0], path="tank", radius=r["r"], eave=r["ground"] + h[1], dome=float(h[0] - h[1]), units=[], src="lidar", err=r["miss"])
            parts = rounds.put(g, parts, disc)
        if parts:
            bp.parapets(g, parts)
            top = bp.surface(g, parts)
            ok = np.isfinite(top) & (g.cls != 5) & (g.z - g.ground > 1.8)
            err = float(np.minimum(np.abs(g.z[ok] - top[ok]), 0.9).mean()) if ok.any() else 9.0
            units = bp.rooftop(g, top) if lidar.level == 0 else bp.rooftop(g, top, least=0.9, most=24)
            b = dict(path="parts", parts=parts, err=err, units=raised(parts, units))
    if a is None and b is None:
        return dict(out, **from_records(p, uvp, rec, lean, ground, area, home, c, ang), err=9.0)
    if a is not None and b is not None:
        sa = a["err"] + 0.006 * len(a["blocks"]) + (0.05 if level and not home else 0.0)
        sb = b["err"] + 0.01 * (sum("round" not in r for r in b["parts"]) + len(disc)) + (0.05 if home else 0.0)
        got = a if sa <= sb else b
    else:
        got = a or b
    if home and got["err"] > (0.55 if lidar.level == 0 else 0.7):
        # What was measured are the trees above it.
        return dict(out, **seated(from_records(p, uvp, rec, lean, ground, area, home, c, ang), uv, z, ground, q), err=got["err"])
    if got is b and lidar.level == 1 and not home and (k[:, 3] == 5).mean() > 0.5:
        size = np.array([r["area"] for r in parts])
        ragged = np.array([r.get("rough", 0) > 0.8 and not r.get("crown") for r in parts])
        if size[ragged].sum() > 0.5 * size.sum():
            # Where forest stood when the survey flew stands a building today, or it hides under its trees.
            return dict(out, **from_records(p, uvp, rec, lean, ground, area, home, c, ang), err=got["err"])
    if lidar.level == 1 and not home and (k[:, 3] == 5).mean() > 0.35:
        top = max((r["h"] for r in parts if not r.get("crown")), default=0.0) if got is b else float((a["blocks"][:, 6] - ground).max())
        if top > max(10.0, 0.9 * np.sqrt(area)):
            return dict(out, **from_records(p, uvp, rec, lean, ground, area, home, c, ang), err=got["err"])  # one tree, not a tower
    if got is b and lidar.level:
        for r in parts:
            if "round" in r:
                r["a"] -= 0.05 + 0.48 * lidar.res * r["round"]  # the same for the whole roof, so that its wedges still meet
                continue
            r["a"] -= 0.05 + 0.38 * lidar.res * (abs(r["b"] * np.cos(ang) - r["c"] * np.sin(ang)) + abs(r["b"] * np.sin(ang) + r["c"] * np.cos(ang)))
    if got is a:
        a["units"] = []
        if lidar.level == 0:
            g = bp.Grid(p, lidar.sample, 0.5, ang)
            g.z -= GAUGE_ZERO
            top, own = br.union(g.gu.ravel(), g.gv.ravel(), a["blocks"], -1e3)
            top = np.where(own >= 0, top, np.nan).reshape(g.h, g.w)
            a["units"] = bp.rooftop(g, top, least=0.7, most=4 if home else 12, pitched=home)
    return dict(out, **got, src="lidar", canopy=canopy)


def plausible(blocks, ground, home, rec):
    """Pulls back pieces that were fitted to a tree or to the ground instead of a roof."""
    out = []
    size = (blocks[:, 2] - blocks[:, 0]) * (blocks[:, 3] - blocks[:, 1])
    # The body is the largest piece whose height makes sense for a house.
    good = [i for i in range(len(blocks)) if not home or 1.7 < blocks[i, 6] - ground < 8.6]
    body = blocks[max(good, key=lambda i: size[i])] if good else None
    known = (rec["nga_cov"] or 0) > 0.4 and rec["nga_h_top"] or None
    for i, b in enumerate(blocks):
        b = b.copy()
        eave = b[6] - ground
        ridge = br.ridge_height(b) - ground
        if home:
            wrong = eave > 8.6 or eave < 1.5 or ridge > 14 or (body is not None and size[i] < 0.8 * size.max() and b[6] > br.ridge_height(body) + 1.2)
            if known and ridge > known + 4 and ridge > 7:
                wrong = True
            if wrong:
                if body is not None and b is not body and not np.array_equal(b, body):
                    b[6], b[7] = body[6], min(body[7], 0.7) if b[4] != br.FLAT else 0.0
                else:
                    b[6], b[7] = ground + 2.8, 0.45 if b[4] != br.FLAT else 0.0
        elif eave < 1.6:
            continue
        out.append(b)
    return np.array(out).reshape(-1, 8)


def uncrowned(blocks, k):
    """Pieces of a larger building that were fitted to the crown of a tree get the height of the rest."""
    size, leaf = (blocks[:, 2] - blocks[:, 0]) * (blocks[:, 3] - blocks[:, 1]), np.zeros(len(blocks))
    for i, b in enumerate(blocks):
        on = (k[:, 0] > b[0]) & (k[:, 0] < b[2]) & (k[:, 1] > b[1]) & (k[:, 1] < b[3])
        leaf[i] = (k[on, 3] == 5).mean() if on.sum() >= 4 else 0.0
    calm = leaf <= 0.3
    if calm.any():
        body = max(np.flatnonzero(calm), key=lambda i: size[i])
        usual = np.average(blocks[calm, 6], weights=size[calm])
        for i in np.flatnonzero(~calm & (blocks[:, 6] > usual + 3.0)):
            blocks[i, 6:8] = blocks[body, 6], min(blocks[i, 7], blocks[body, 7])
    return blocks


_STATE = {}


def _tile(job):
    (tx, ty), rows = job
    path = CACHE / f"{tx}_{ty}.pkl"
    t = time.time()
    out = measured((tx, ty), rows)
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(pickle.dumps(dict(stamp=_STATE["stamp"], fits=out), protocol=5))
    tmp.rename(path)
    n = collections.Counter("none" if v is None else v["path"] + ":" + v["src"] for v in out.values())
    return (tx, ty), len(rows), time.time() - t, n


def measured(tile, rows):
    """The shapes of some buildings of a tile, by the name of each."""
    (tx, ty), tab, geo, lean = tile, _STATE["tab"], _STATE["geo"], _STATE["lean"]
    s = tile_size(LEVEL)
    e0, n0 = ROOT_MIN + tx * s, ROOT_MIN + ty * s
    pad = 40.0
    for i in rows:
        b = geo[i].bounds
        pad = max(pad, e0 - b[0] + 10, n0 - b[1] + 10, b[2] - e0 - s + 10, b[3] - n0 - s + 10)
    box = (e0 - pad, n0 - pad, e0 + s + pad, n0 + s + pad)
    out, sources, ground = {}, {}, Ground(box)
    for i in rows:
        rec = {k: v[i] for k, v in tab.items()}
        b = geo[i].bounds
        line = shapely.get_coordinates(geo[i].exterior)
        drawn = ground.at(line[:, 0], line[:, 1])
        drawn = float(np.median(drawn[np.isfinite(drawn)])) if np.isfinite(drawn).any() else 20.0
        fine = b[0] > R0[0] + 3 and b[1] > R0[1] + 3 and b[2] < R0[2] - 3 and b[3] < R0[3] - 3
        if fine not in sources:
            w = (max(box[0], R0[0]), max(box[1], R0[1]), min(box[2], R0[2]), min(box[3], R0[3])) if fine else box
            sources[fine] = Lidar(w, fine)
        try:
            alone = len(_STATE["tree"].query(geo[i], predicate="dwithin", distance=0.5)) < 2
            m = measure(rec, geo[i], sources[fine], lean, drawn, alone)
        except Exception as e:  # one odd outline must not stop the city
            print("failed", rec["id"], repr(e), file=sys.stderr)
            m = None
        if m is not None:
            m["level"] = sources[fine].level if sources[fine].ok else 2
        out[_key(rec, geo[i])] = m
    return out


def _key(rec, g):
    """A name for a building that survives a new download of the outlines."""
    return f"{rec['id']}:{g.centroid.x:.0f},{g.centroid.y:.0f}"


@functools.lru_cache(8)
def _seen(name, made):
    """What each tile sees of a survey, as a number. A raster that was copied, or mended somewhere else, is no news to a tile."""
    store = CACHE / f"seen_{name}.json"
    if store.exists() and (old := json.loads(store.read_text()))["made"] == list(made):
        return old["tiles"]
    s, tiles = tile_size(LEVEL), {}
    with rasterio.open(RAW / "lidar" / name) as d:
        b = d.bounds
        for y in range(int((b.bottom - ROOT_MIN) // s), int((b.top - ROOT_MIN) // s) + 1):
            for x in range(int((b.left - ROOT_MIN) // s), int((b.right - ROOT_MIN) // s) + 1):
                e, n = ROOT_MIN + x * s, ROOT_MIN + y * s
                q = max(e - 60, b.left), max(n - 60, b.bottom), min(e + s + 60, b.right), min(n + s + 60, b.top)
                if q[0] < q[2] and q[1] < q[3]:
                    w = rasterio.windows.from_bounds(*q, d.transform).round_offsets().round_lengths()
                    tiles[f"{x}_{y}"] = zlib.crc32(d.read(1, window=w).tobytes())
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = store.with_suffix(f".{time.time_ns()}")
    tmp.write_text(json.dumps(dict(made=made, tiles=tiles)))
    tmp.rename(store)
    return tiles


def stamp_of(tile):
    """What a tile was measured from."""
    s = tile_size(LEVEL)
    e0, n0 = ROOT_MIN + tile[0] * s, ROOT_MIN + tile[1] * s
    near = e0 < R0[2] and e0 + s > R0[0] and n0 < R0[3] and n0 + s > R0[1]
    whole = e0 - 60 > R0[0] and n0 - 60 > R0[1] and e0 + s + 60 < R0[2] and n0 + s + 60 < R0[3]
    names = ([] if whole else ["r1_dsm_2m.tif", "r1_class_2m.tif"]) + (["r0_dsm_050.tif", "r0_class_050.tif"] if near else [])
    seen, at = [], [RAW / "lidar" / n for n in names]
    for p in at:
        seen.append(_seen(p.name, (p.stat().st_size, int(p.stat().st_mtime))).get(f"{tile[0]}_{tile[1]}", 0) if p.exists() else 0)
    return (VERSION, *seen) if whole else (VERSION if near or at[0].exists() else RECORDS, COARSE, *seen)


def load(tile):
    p = CACHE / f"{tile[0]}_{tile[1]}.pkl"
    return pickle.loads(p.read_bytes())["fits"] if p.exists() else {}


def complete(path):
    """Whether a raster holds data everywhere: one that is being written still has blank blocks."""
    with rasterio.open(path) as d:
        a = d.read(1, out_shape=(64, 64), resampling=rasterio.enums.Resampling.nearest)
        return bool((np.isfinite(a) & (a != d.nodata)).mean() > 0.97)


def run(tab, geo, jobs=2, fresh=False, only=None, quiet=False):
    """Measures every tile that is missing or out of date."""
    for p in (RAW / "lidar/r0_dsm_050.tif", RAW / "lidar/r0_dtm_050.tif", RAW / "lidar/r1_dsm_2m.tif", RAW / "lidar/r1_dtm_2m.tif"):
        if p.exists() and not complete(p):
            raise RuntimeError(f"{p.name} has blank blocks: is it being rewritten?")
    s = tile_size(LEVEL)
    cen = shapely.get_coordinates(shapely.centroid(geo))
    tiles = collections.defaultdict(list)
    for i in range(len(geo)):
        tiles[(int((cen[i, 0] - ROOT_MIN) // s), int((cen[i, 1] - ROOT_MIN) // s))].append(i)
    lean = {}
    p = RAW / "imagery/heights_from_lean_r0.json"
    if p.exists():
        lean = {b["id"]: b["height_m"] for b in json.loads(p.read_text())["buildings"] if b["height_m"] and b["confidence"] != "low"}
    todo = []
    for t, rows in tiles.items():
        if only and not (ROOT_MIN + (t[0] + 1) * s > only[0] and ROOT_MIN + (t[1] + 1) * s > only[1] and ROOT_MIN + t[0] * s < only[2] and ROOT_MIN + t[1] * s < only[3]):
            continue
        path = CACHE / f"{t[0]}_{t[1]}.pkl"
        if not fresh and path.exists():
            try:
                old = pickle.loads(path.read_bytes())
                if old["stamp"] == stamp_of(t) and set(old["fits"]) >= {_key({"id": tab["id"][i]}, geo[i]) for i in rows}:
                    continue
            except Exception:
                pass
        todo.append((t, rows))
    todo.sort(key=lambda j: -len(j[1]))
    if not quiet:
        print(len(tiles), "tiles,", len(todo), "to measure", flush=True)
    t0, n, total = time.time(), 0, collections.Counter()
    _STATE.update(tab=tab, geo=geo, lean=lean, stamp=None, tree=shapely.STRtree(geo))
    if not todo:
        return
    # The stamp differs between downtown and the rest, so it travels with the job through a small table.
    _STATE["stamps"] = {t: stamp_of(t) for t, _ in todo}
    if jobs == 1:
        for j in todo:
            _stamped(j)
        return
    with mp.get_context("fork").Pool(jobs) as pool:
        for tile, m, dt, kinds in pool.imap_unordered(_stamped, todo):
            n += m
            total += kinds
            if n % 7 == 0 or dt > 60:
                print(tile, m, f"{dt:.0f}s", f"{n} done in {time.time() - t0:.0f}s", flush=True)
    print(dict(total), f"{time.time() - t0:.0f}s", flush=True)


def _stamped(job):
    _STATE["stamp"] = _STATE["stamps"][job[0]]
    return _tile(job)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--fresh", action="store_true")
    a.add_argument("--jobs", type=int, default=2)
    a.add_argument("--area", type=float, nargs=4)
    q = a.parse_args()
    tab, geo = buildings(q.area)
    tab, geo, n = without_doubles(tab, geo)
    print(len(geo), "buildings,", n, "doubles dropped", flush=True)
    run(tab, geo, q.jobs, q.fresh, q.area)
