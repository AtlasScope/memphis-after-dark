"""Where the buildings stand: plots in their own axes, the pavement in front of them, and what is published.

A plot holds two meshes: b is seen from across the river, d (railings, brackets, door handles, letter edges) only from near.
Its axes are u and v in metres; for the storefronts the street front is v = 0 and the house stands behind it.
"""
import json
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.windows import from_bounds

from common import RAW
from mesh_format import LAMP, LIGHTBOX, MATTE, METAL, PAINT, WITH_LAMPS, MeshBuilder, save_area, save_replaced

from core.kit import Frame, ccw, grow
from southmain.kit import WARM, Face, rect

HERE = Path(__file__).resolve().parent
NAVD = 56.092  # NAVD88 height of the scene's zero
FINE_FROM = 420.0  # metres at which railings and letter edges have dissolved
WORDS = json.loads((HERE / "words.json").read_text())  # name and one true sentence for everything that can be pointed at
ROW = json.loads((HERE / "row.json").read_text())
SITES = json.loads((HERE / "sites.json").read_text())
PLANS = json.loads((HERE / "plans.json").read_text())  # outlines of the larger buildings, east and north

LANDMARKS = {}  # name: (mesh group, function that draws it)

# Neighbours share a mesh, so that each can be culled as a whole. The origin is somewhere in its middle.
GROUPS = {"beale": (330, -600), "row": (250, -850), "lorraine": (190, -1130), "station": (90, -1400), "bluffs": (-400, -1330), "south": (-1050, -2050)}


class Terrain:
    """Heights of the bare ground from the 2017 survey, read once for this part of town."""

    def __init__(self, box=(-1460, -2480, 580, -430)):
        with rasterio.open(RAW / "ground" / "r0_1m.tif") as f:
            w = from_bounds(*box, f.transform).round_offsets().round_lengths()
            self.z, self.t = f.read(1, window=w).astype(np.float32), f.window_transform(w)

    def __call__(self, e, n):
        c, r = ~self.t * (e, n)
        c, r = np.clip(c - 0.5, 0, self.z.shape[1] - 1.001), np.clip(r - 0.5, 0, self.z.shape[0] - 1.001)
        i, j = int(r), int(c)
        f, g = r - i, c - j
        q = self.z[i : i + 2, j : j + 2]
        return float((q[0, 0] * (1 - g) + q[0, 1] * g) * (1 - f) + (q[1, 0] * (1 - g) + q[1, 1] * g) * f)

    def nearest(self, e, n):
        """Heights at many places at once, to half a metre on plan."""
        c, r = ~self.t * (e, n)
        return self.z[np.clip(r.astype(int), 0, self.z.shape[0] - 1), np.clip(c.astype(int), 0, self.z.shape[1] - 1)]


class Builder(MeshBuilder):
    """A mesh builder whose signs keep their colour by night.

    The night picture is exposed for the street: in the plain lamp material everything above about 0.01 kcd/m2 turns white.
    A neon tube, a lit letter, a board or the globe of a lamp must not, so whatever glows evenly goes into the light-box
    material, which burns out at a fixed level and keeps the hue.
    """

    def add(self, pos, nrm, tri, color=(200, 200, 200), mat=MATTE, light=0.0, prog=WITH_LAMPS, **kw):
        if mat in (PAINT, METAL, LAMP) and prog != WARM and not callable(light) and np.any(light):
            mat = LIGHTBOX
        return super().add(pos, nrm, tri, color=color, mat=mat, light=light, prog=prog, **kw)

    def text(self, *a, mat=PAINT, light=0.0, **kw):
        return super().text(*a, mat=LIGHTBOX if light and mat in (PAINT, METAL, LAMP) else mat, light=light, **kw)


class Plot:
    """One building, or a few that belong together, in its own axes."""

    def __init__(self, id, group, terrain, e, n, turn=0.0, ground=0.0):
        self.id, self.group, self.terrain, self.ground = id, group, terrain, ground
        self.b, self.d = Builder(id), Builder(id + "-fine")
        self.b.ground = self.d.ground = 0.0
        self.frame = self.b.frame = self.d.frame = Frame(e, n, turn)
        self.places, self.plans, self.lamps = [], [], []
        self.skins = []  # sides of measured houses that a recipe draws itself, see close() in row.py

    def low(self, u, v):
        """Height of the ground at a point of the plan, above this plot's own zero."""
        return self.terrain(*self.frame(u, v)) - self.ground

    def local(self, e, n):
        """A place in town in the axes of this plot."""
        q = np.array([e, n], float) - self.frame.c
        return float(q @ self.frame.u), float(q @ self.frame.v)

    def outline(self, key=None):
        """The outline of a building of plans.json in the axes of this plot, counter-clockwise."""
        return ccw([self.local(*q) for q in PLANS[key or self.id]["ring"]])

    def face(self, a, c):
        """The side from a to c, left to right seen from outside."""
        return Face(self.b, self.d, a, c, self.low)

    def faces(self, ring):
        """All sides of a plan: for a rectangle (u0, v0, u1, v1) they come as south, east, north, west."""
        r = rect(*ring) if np.ndim(ring) == 1 else ccw(ring)
        return [self.face(p, q) for p, q in zip(r, np.roll(r, -1, 0))]

    def place(self, ring, top, id=None, basis="reconstructed", base=0.0):
        """Makes the building something to point at; name and sentence stand in words.json."""
        id = id or self.id
        g = self.ground - NAVD
        r = rect(*ring) if np.ndim(ring) == 1 else ccw(ring)
        name, detail = WORDS[id]
        self.places.append({"id": f"sm-{id}", "name": name, "detail": detail, "basis": basis, "ring": [self.frame(*q) for q in r], "base": base + g, "top": top + g})
        self.clear(r)

    def lamp(self, tint, candela, *at):
        """Lamps that are seen as points from any distance, at (u, height, -v) of this plot. tint: a name in TINT of src/render/Lights.ts."""
        for u, h, w in at:
            e, n = self.frame(u, -w)
            self.lamps.append(((tint, candela), [round(float(e), 2), round(float(h) + self.ground - NAVD, 2), round(float(n), 2)]))

    def clear(self, ring, more=0.6):
        """Takes the city's generic stand-in off this plan."""
        r = rect(*ring) if np.ndim(ring) == 1 else ccw(ring)
        self.plans.append([self.frame(*q) for q in (grow(r, more) if more else r)])


def landmark(id, group):
    """Registers the function that draws a building of sites.json."""
    def add(draw):
        LANDMARKS[id] = (group, draw)
        return draw
    return add


def plot(id, group, terrain):
    """Plot of a building of sites.json, or of a house of the row as measured."""
    r = SITES.get(id) or ROW[id]
    return Plot(id, group, terrain, r["e"], r["n"], r["turn"], r["ground"])


def gather(plots, spend=False):
    """The plots of every group in one mesh for afar and one for near. spend: empties them on the way, which saves much memory."""
    meshes, lists = [], ("p", "n", "c", "g", "uv", "i")
    for name, o in GROUPS.items():
        for key, fine in (("b", False), ("d", True)):
            m = MeshBuilder(f"southmain-{name}{'-near' if fine else ''}")
            for p in plots:
                part = getattr(p, key)
                if p.group == name and part.p:
                    m.merge(part, offset=(p.frame.c[0] - o[0], p.ground - NAVD, o[1] - p.frame.c[1]), yaw=p.frame.heading)
                    for k in lists if spend else ():
                        getattr(part, k).clear()
            if m.p:
                for k in lists:
                    setattr(m, k, [np.concatenate(getattr(m, k))])
                print(f"{m.name:28s} {len(m.i[0]):7d} triangles  {len(m.presets):3d} window patterns", flush=True)
                meshes.append({"mesh": m, "at": (o[0], 0.0, o[1]), "fine": fine} | ({"near": FINE_FROM} if fine else {}))
    return meshes


def paved(plots, least=12.0):
    """Ground that the models cover, pavings, lawns and beds: the app must not let weeds grow through it. Polygons as rings of (east, north)."""
    flat = []
    for p in plots:
        for m in (p.b, p.d):
            if not m.p:
                continue
            q, up, t = np.concatenate(m.p)[:, :3], np.concatenate(m.n)[:, 1], np.concatenate(m.i)
            t = t[(up[t] > 0.97).all(1)]
            e = p.frame.c + q[t][:, :, :1] * p.frame.u - q[t][:, :, 2:] * p.frame.v
            high = q[t][:, :, 1] + p.ground - p.terrain.nearest(e[:, :, 0], e[:, :, 1])
            flat.append(shapely.polygons(e[((high > -0.8) & (high < 0.9)).all(1)]))
    flat = np.concatenate(flat)
    whole = shapely.union_all(shapely.buffer(flat[shapely.area(flat) > 0.02], 0.15, join_style="mitre")).buffer(-0.15, join_style="mitre").simplify(0.3)
    rings = lambda g: [g.exterior, *(r for r in g.interiors if shapely.Polygon(r).area > least)]
    return [[np.asarray(r.coords)[:-1] for r in rings(g)] for g in shapely.get_parts(whole) if g.geom_type == "Polygon" and g.area > least]


def publish(plots):
    """Writes the files of the area. The plots are empty afterwards."""
    lamps = {}
    for p in plots:
        for kind, at in p.lamps:
            lamps.setdefault(kind, []).append(at)
    kept = paved(plots)
    save_area("southmain", gather(plots, spend=True), [q for p in plots for q in p.places], near=FINE_FROM, lamps=[{"tint": t, "candela": c, "at": at} for (t, c), at in lamps.items()], kept=kept)
    save_replaced("southmain", [q for p in plots for q in p.plans])
