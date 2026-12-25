"""Where the buildings stand: plots in their own axes, the pavement in front of them, and what is published."""
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import from_bounds

from common import RAW
from mesh_format import MeshBuilder, save_area, save_replaced

from .kit import Face, Frame, ccw, grow, seal

HERE = Path(__file__).resolve().parent
NAVD = 56.092  # NAVD88 height of the scene's zero
PLOTS = {r["id"]: r for r in json.loads((HERE / "plots.json").read_text())}

# Neighbours share a mesh: few draw calls, and each group can be culled as a whole. One mesh holds at most 255 window patterns.
GROUPS = {
    "west": "falls mad60 metro67 madhotel brinkley shrine brinkley_gar union88 main10",
    "north": "moxy lowenstein_wh courtyard comfort claridge front_garage springhill kress porter",
    "second": "bpj mbt welcomewagon leader indigo_h dermon jeffplaza aloft",
    "adams": "calvary stpeter magevney trinity omp_gar",
    "third": "rambler toof toyota_gar toyota_main madison200 att9 cbank comm_gar williamlen",
    "east": "commonwealth ymca thomas_bldg",
}
FINE_FROM = 430.0  # metres at which railings, sills and letter edges have dissolved


class Terrain:
    """Heights of the bare ground from the 2017 survey, read once for this part of town."""

    def __init__(self, box=(420, -330, 1520, 480)):
        self.z, self.t = self._read("ground/r0_1m.tif", box)
        top, self.half = self._read("lidar/r0_dsm_050.tif", box)
        base, _ = self._read("lidar/r0_dtm_050.tif", box)
        self.free = ~(top - base > 2.2)

    @staticmethod
    def _read(name, box):
        with rasterio.open(RAW / name) as f:
            w = from_bounds(*box, f.transform).round_offsets().round_lengths()
            return f.read(1, window=w).astype(float), f.window_transform(w)

    def open(self, e, n):
        """Whether nothing taller than a person stood here in 2017."""
        c, r = ~self.half * (e, n)
        return bool(self.free[int(np.clip(r, 0, self.free.shape[0] - 1)), int(np.clip(c, 0, self.free.shape[1] - 1))])

    def __call__(self, e, n):
        c, r = ~self.t * (e, n)
        c, r = np.clip(c - 0.5, 0, self.z.shape[1] - 1.001), np.clip(r - 0.5, 0, self.z.shape[0] - 1.001)
        i, j = int(r), int(c)
        f, g = r - i, c - j
        q = self.z[i : i + 2, j : j + 2]
        return float((q[0, 0] * (1 - g) + q[0, 1] * g) * (1 - f) + (q[1, 0] * (1 - g) + q[1, 1] * g) * f)


class Plot:
    """One building in its own axes. b holds what is seen from afar, d what is lost beyond a few hundred metres."""

    def __init__(self, id, terrain):
        self.row = PLOTS[id]
        self.id = id
        self.b, self.d = MeshBuilder(id), MeshBuilder(id + "-fine")
        self.b.ground = self.d.ground = 0.0
        self.frame = Frame(self.row["e"], self.row["n"], self.row["turn"])
        self.terrain = terrain
        self.places, self.plans, self.lamps = [], [], {}

    def low(self, u, v):
        """Height of the pavement at a point of the plan, above this building's own ground."""
        return self.terrain(*self.frame(u, v)) - self.row["ground"]

    def face(self, a, c):
        """The side from a to c, left to right seen from outside."""
        return Face(self.b, self.d, a, c, self.low)

    def faces(self, ring):
        """All sides of a plan: for a rectangle (u0, v0, u1, v1) they come as south, east, north, west."""
        r = rect(*ring) if np.ndim(ring) == 1 else ccw(ring)
        return [self.face(p, q) for p, q in zip(r, np.roll(r, -1, 0))]

    def place(self, ring, top, name=None, detail=None, id=None, basis="reconstructed", base=0.0):
        """Makes the building something to point at. Name and sentence come from plots.json unless given."""
        g = self.row["ground"] - NAVD
        r = rect(*ring) if np.ndim(ring) == 1 else ccw(ring)
        world = [self.frame(*q) for q in r]
        self.places.append({"id": id or self.id, "name": name or self.row["name"], "detail": detail or self.row["detail"], "basis": basis, "ring": world, "base": base + g, "top": top + g})
        self.clear(r)

    def lamp(self, u, v, h, candela=900.0, tint="led"):
        """A lamp on private ground that is seen as a point of light from any distance; its post is modelled apart."""
        e, n = self.frame(u, v)
        self.lamps.setdefault((tint, candela), []).append([round(float(e), 2), round(self.row["ground"] - NAVD + h, 2), round(float(n), 2)])

    def clear(self, ring, more=0.6):
        """Takes the city's generic stand-in off this plan."""
        r = rect(*ring) if np.ndim(ring) == 1 else ccw(ring)
        self.plans.append([self.frame(*q) for q in grow(r, more)])


def rect(u0, v0, u1, v1):
    return np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], float)


def gather(plots):
    """The plots of every group in one mesh for afar and one for near."""
    meshes = []
    for name, ids in GROUPS.items():
        group = [p for p in plots if p.id in ids.split()]
        if not group:
            continue
        o = np.round(np.mean([p.frame.c for p in group], 0))
        for key, fine in (("b", False), ("d", True)):
            m = MeshBuilder(f"core-{name}{'-near' if fine else ''}")
            for p in group:
                if getattr(p, key).p:
                    m.merge(getattr(p, key), offset=(p.frame.c[0] - o[0], p.row["ground"] - NAVD, o[1] - p.frame.c[1]), yaw=p.frame.heading)
            if m.p:
                if not fine:
                    seal(m)
                meshes.append({"mesh": m, "at": (o[0], 0.0, o[1]), "fine": fine} | ({"near": FINE_FROM} if fine else {}))
    return meshes


def publish(plots):
    meshes, lamps = gather(plots), {}
    for p in plots:
        for kind, at in p.lamps.items():
            lamps.setdefault(kind, []).extend(at)
    save_area("core", meshes, [q for p in plots for q in p.places], near=FINE_FROM, lamps=[{"tint": t, "candela": c, "at": at} for (t, c), at in lamps.items()])
    save_replaced("core", [q for p in plots for q in p.plans])
    return meshes
