"""Collects the fixed parts of one site into few meshes.

Every part belongs to a phase (a word). The number of the phase travels with each vertex, so that one draw call can show
the place at any date: src/city/colossus.ts says how much of each phase stands, the vertex shader drops the rest.
Models are written in plain (east, north) metres and scene height; the origin of the site is taken off at the end.
"""
import numpy as np

from . import plan  # noqa: F401  (puts the pipeline on the path)
from mesh_format import MeshBuilder

PHASES = ["always"]


def phase(name):
    if name not in PHASES:
        PHASES.append(name)
    return PHASES.index(name)


class Site:
    def __init__(self, name, origin):
        self.name, self.origin = name, origin
        self.parts = {}  # (zone, phase) -> builder; the zone "" is what shows from afar

    def main(self, when="always", zone=""):
        return self._get(zone, when)

    def fine(self, zone, when="always"):
        return self._get(zone, when)

    def _get(self, zone, when):
        key = (zone, when)
        if key not in self.parts:
            self.parts[key] = MeshBuilder(f"{self.name}.{zone or 'main'}")
        return self.parts[key]

    def meshes(self):
        """One builder per zone, with the phase in the upper byte of the window pattern."""
        out = {}
        for (zone, when), b in self.parts.items():
            if not b.count:
                continue
            m = out.setdefault(zone, MeshBuilder(f"{self.name}.{zone or 'main'}"))
            n = len(m.p)
            m.merge(b, offset=(-self.origin[0], 0, self.origin[1]))
            for p in m.p[n:]:
                p[:, 3] += phase(when) * 256
        return out

    def middle(self, zone):
        """Middle and radius of a zone, for deciding by distance."""
        p = np.concatenate([q[:, :3] for (z, _), b in self.parts.items() if z == zone for q in b.p])
        lo, hi = p.min(0), p.max(0)
        c = (lo + hi) / 2
        return c, float(np.linalg.norm((hi - lo)[[0, 2]]) / 2)
