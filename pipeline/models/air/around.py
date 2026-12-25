"""What belongs to the sky but stands on the ground, all over the region: lit masts, hospital pads, small airfields.

Writes public/data/air/lights.json, read by src/world/air/around.ts, and the areas "airpads" and "airpads.east" with the pads as shapes.
"""
import json
import math

import numpy as np
import rasterio
import shapely
import shapely.affinity
from rasterio.windows import Window

from common import GAUGE_ZERO, OUT, RAW
from mesh_format import CONCRETE, MATTE, PAINT, MeshBuilder, lettering, save_area

FT = 0.3048
# Inside this box the tall buildings are modelled by hand and carry their own red lamps.
DOWNTOWN = (250, -750, 1400, 1300)
WHITE, RED, GREY = (232, 232, 226), (158, 36, 34), (150, 149, 144)


def ground(points):
    """Terrain height at places, from the finest raster that covers each."""
    out = np.full(len(points), np.nan)
    for name in ("r1_4m", "r2_30m"):
        with rasterio.open(RAW / "ground" / f"{name}.tif") as f:
            for i, (e, n) in enumerate(points):
                if not np.isnan(out[i]):
                    continue
                r, c = f.index(e, n)
                if 0 <= r < f.height and 0 <= c < f.width:
                    v = float(f.read(1, window=Window(c, r, 1, 1))[0, 0])
                    if v > -100 and v != f.nodata:
                        out[i] = v
    return out


# The control tower carries four steady lamps on its upper railing, as photographs show, not one that flashes.
CONTROL_TOWER = (7153.9, -10578.2, 101.3)


def masts(j):
    """[east, north, height of the ground, height above it, code, what it is]; heights in the scene."""
    rows = []
    for e, n, z, top, code, kind, _ in j["obstruction_lights"]["rows"]:
        tall = top - z
        inside = DOWNTOWN[0] < e < DOWNTOWN[2] and DOWNTOWN[1] < n < DOWNTOWN[3]
        if kind == "BRIDGE" or inside or code in "NF" or code in "UL" and tall < 46:
            continue
        if math.hypot(e - CONTROL_TOWER[0], n - CONTROL_TOWER[1]) < 30:
            rows += [[round(CONTROL_TOWER[0] + 4.3 * math.cos(a), 1), round(CONTROL_TOWER[1] + 4.3 * math.sin(a), 1), z, CONTROL_TOWER[2], "R", "navaid"] for a in (0.6, 2.17, 3.74, 5.31)]
            continue
        what = "mast" if kind in ("TOWER", "MET") and tall > 24 else "navaid" if kind == "NAVAID" else "top"
        rows.append([e, n, z, round(tall, 1), "R" if code in "UL" else code, what])
    z = ground([r[:2] for r in rows])
    for r, g in zip(rows, z):
        r[2] = round((r[2] if np.isnan(g) else g) - GAUGE_ZERO, 1)
    return rows


def rim(e, n, across, along, turn):
    """Green lamps around the landing area, no more than 25 feet apart."""
    a = math.radians(turn)
    ring = shapely.box(-across / 2 - 0.4, -along / 2 - 0.4, across / 2 + 0.4, along / 2 + 0.4).exterior
    k = 4 * math.ceil(ring.length / 7.6 / 4)
    pts = [ring.interpolate(i / k, normalized=True) for i in range(k)]
    return [[round(e + p.x * math.cos(a) + p.y * math.sin(a), 1), round(n - p.x * math.sin(a) + p.y * math.cos(a), 1)] for p in pts]


def fields(j):
    """Edge, end and slope lights of the small airfields, laid out by the FAA's rules for their length."""
    out = []
    for a in j["airports"]:
        if a["id"] == "MEM":
            continue
        rows = []
        for r in a["runways"]:
            p, q = ([x["e"], x["n"], x["z"] - GAUGE_ZERO] for x in r["ends"])
            p, q = np.array(p), np.array(q)
            long = np.hypot(*(q - p)[:2])
            d = (q - p)[:2] / long
            side = np.array([d[1], -d[0]])
            wide = r["wid_ft"] * FT / 2 + 2
            k = round(long / 60)
            level = {"HIGH": 3, "MED": 2}.get(r["edge_lights"], 1)
            for i in range(k + 1):
                m = p + (q - p) * i / k
                near = min(i, k - i) * long / k
                for s in (-1, 1):
                    x = m[:2] + side * wide * s
                    rows.append([*np.round(x, 1), round(float(m[2]) + 0.4, 1), "y" if 0 < near < 2000 * FT else "w", level, round(math.degrees(math.atan2(*d)), 1)])
            for end, o, ends in ((p, d, r["ends"][0]), (q, -d, r["ends"][1])):
                for s in np.linspace(-1, 1, 8):
                    if abs(s) < 0.3:
                        continue
                    x = end[:2] + side * (wide - 2) * s - o * 2
                    rows.append([*np.round(x, 1), round(float(end[2]) + 0.4, 1), "e", level, round(math.degrees(math.atan2(*o)), 1)])
                if ends.get("vgsi"):
                    for s in range(int(ends["vgsi"][1])):
                        x = end[:2] + o * 230 + np.array([-o[1], o[0]]) * (wide + 14 + 9 * s)
                        rows.append([*np.round(x, 1), round(float(end[2]) + 0.6, 1), "p", s, round(math.degrees(math.atan2(*o)), 1)])
                if ends.get("reil") == "Y":
                    for s in (-1, 1):
                        x = end[:2] + side * (wide + 12) * s
                        rows.append([*np.round(x, 1), round(float(end[2]) + 0.8, 1), "f", 0, round(math.degrees(math.atan2(*o)), 1)])
        out.append(dict(id=a["id"], lights=[[float(v) if not isinstance(v, str) else v for v in r] for r in rows], beacon=[round(a["e"], 1), round(a["n"], 1), round(a["elev_m"] - GAUGE_ZERO + 18, 1)] if a.get("beacon") else None))
    return out


def pads(j):
    """Lamps of all pads; shapes of those that can be made out in aerial pictures, one mesh each so that paint keeps its height."""
    lit, areas = [], {"airpads": ([], []), "airpads.east": ([], [])}
    for p in j["helipads"]["items"]:
        e, n, y = p["e"], p["n"], p["z"] - GAUGE_ZERO
        across, along = p.get("size", (15.0, 15.0))
        name = p["name"].split(",")[0].replace(" base", "")
        lit.append(dict(y=round(y + 0.25, 1), at=rim(e, n, across, along, p["turn"])))
        # Another area models the deck on the roof of the children's hospital; two pads were never checked.
        if p["id"] == "8TN0" or "size" not in p:
            continue
        meshes, places = areas["airpads.east" if e > 10000 else "airpads"]
        b = MeshBuilder(f"airpad-{p['id'].strip('*').lower()}")
        deck(b, p)
        meshes.append(dict(mesh=b, at=(e, y, n), shadow=False, reflect=False))
        ring = [(e - across / 2, n - along / 2), (e + across / 2, n - along / 2), (e + across / 2, n + along / 2), (e - across / 2, n + along / 2)]
        text = "The base of the city's air ambulances." if p["id"] == "2TN0" else "Air ambulances land here."
        places.append(dict(id=f"airpad-{p['id'].strip('*').lower()}", name=f"Helipad, {name}", detail=text, basis="reconstructed", ring=ring, base=y - 1, top=y + 0.2))
    return lit, areas


def deck(b, p):
    """One pad: slab, border, cross and letter, each a finger higher than the one below so that none flickers."""
    across, along = p["size"]
    a = math.radians(p["turn"])
    c, s = math.cos(a), math.sin(a)
    place = lambda q: [(x * c + z * s, -x * s + z * c) for x, z in q]

    def slab(g, low, high, color, mat=PAINT, **kw):
        for part in getattr(g, "geoms", [g]):
            rings = [place(r.coords) for r in [part.exterior, *part.interiors]]
            b.prism(shapely.Polygon(rings[0], rings[1:]), low, high, bottom=False, top=True, color=color, mat=mat, **kw)

    box = shapely.box(-across / 2, -along / 2, across / 2, along / 2)
    ident = p["id"]
    roof = p["kind"] == "roof"
    base, border, cross, letter = {
        "05TN": (GREY, RED, WHITE, RED), "TN25": (RED, WHITE, WHITE, None), "2TN0": ((166, 152, 141), (190, 181, 171), WHITE, None),
        "28TN": (WHITE, None, RED, None), "SFH*": (WHITE, RED, None, RED),
    }[ident]
    slab(box, -1.1 if roof else -0.4, 0.0, base, PAINT if base in (RED, WHITE) else CONCRETE)
    if border:
        slab(box.buffer(-0.35, join_style="mitre") - box.buffer(-0.75 if ident == "05TN" else -0.95, join_style="mitre"), 0.0, 0.03, border)
    size = {"05TN": 14.0, "TN25": 10.0, "2TN0": 9.0, "28TN": 7.0}.get(ident, 0)
    if cross and size:
        arm = size * 0.32
        g = shapely.unary_union([shapely.box(-arm / 2, -size / 2, arm / 2, size / 2), shapely.box(-size / 2, -arm / 2, size / 2, arm / 2)])
        if ident == "TN25":
            g = shapely.affinity.rotate(g, 45, origin=(0, 0))
        slab(g, 0.0, 0.03, cross)
    if letter:
        k = 3.2 if ident == "05TN" else 2.8
        H = shapely.unary_union([shapely.box(-k * 0.33, -k / 2, -k * 0.15, k / 2), shapely.box(k * 0.15, -k / 2, k * 0.33, k / 2), shapely.box(-k * 0.2, -k * 0.09, k * 0.2, k * 0.09)])
        slab(H, 0.03, 0.06, letter)
    if ident == "TN25":
        # The pad sits behind a pale screen of louvres.
        screen = box.buffer(3.4, join_style="mitre")
        for k in range(5):
            slab(screen - screen.buffer(-0.12, join_style="mitre"), -2.6 + k * 0.62, -2.6 + k * 0.62 + 0.44, (178, 200, 214), MATTE)
    if roof:
        # Net around the deck and the steel it stands on.
        net = box.buffer(1.4, join_style="mitre")
        slab(net - box, -0.5, -0.44, (92, 94, 96), MATTE)
        for x in (-1, 1):
            for z in (-1, 1):
                q = shapely.box(-0.2, -0.2, 0.2, 0.2)
                q = shapely.affinity.translate(q, x * across * 0.4, z * along * 0.4)
                slab(q, -3.2, -1.1, (120, 122, 122), MATTE)
    if ident == "2TN0":
        wing_base(p, slab)


def wing_base(p, slab):
    """The apron of the air ambulances beside their pad, with the name they painted on it, after the aerial picture of 2025."""
    here = lambda g: shapely.affinity.translate(g, -p["e"], -p["n"])
    slab(here(shapely.box(3153.0, -929.0, 3196.6, -895.6)), -0.3, 0.0, (186, 172, 148), CONCRETE)
    for e, n in ((3164.0, -899.5), (3193.4, -900.0), (3163.8, -917.0), (3192.6, -918.0)):
        slab(here(shapely.Point(e, n).buffer(0.6, quad_segs=3)), 0.0, 0.03, WHITE)
    slab(here(shapely.box(3170.1, -917.0, 3186.1, -906.2)), 0.0, 0.03, WHITE)
    # The emblem, a red wing of three feathers, fills the left half; the name stands to its right.
    for k in range(3):
        x, y = 3171.7 + 0.95 * k, -908.3 - 1.75 * k
        feather = shapely.Polygon([(x, y), (x + 2.9, y - 0.75), (3177.3 - 0.1 * k, y - 2.6 + 0.2 * k), (x + 2.6, y - 2.0), (x + 0.9, y - 1.05)])
        slab(here(feather), 0.03, 0.06, (158, 36, 34))
    for text, cap, e, n, color in (("HOSPITAL", 1.02, 3178.4, -910.6, (112, 112, 116)), ("WING", 1.98, 3178.4, -913.4, (128, 34, 40))):
        shapes, _ = lettering(text, "barlow", 700, cap, 0.05, 3)
        for g in shapes:
            slab(here(shapely.affinity.translate(g, e, n)), 0.03, 0.06, color)


def build():
    j = json.loads((RAW / "air" / "airports_heliports_obstructions.json").read_text())
    m = masts(j)
    lit, areas = pads(j)
    data = dict(masts=m, pads=lit, fields=fields(j))
    path = OUT / "air" / "lights.json"
    path.write_text(json.dumps(data, separators=(",", ":")))
    for name, (meshes, places) in areas.items():
        save_area(name, meshes, places, reach=2600 if name == "airpads" else 4000)
    print(f"lights.json: {path.stat().st_size} bytes, {len(m)} lit structures, {sum(len(p['at']) for p in lit)} pad lamps, {sum(len(f['lights']) for f in data['fields'])} lights of {len(data['fields'])} small airfields")
