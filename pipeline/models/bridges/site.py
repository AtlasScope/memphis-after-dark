"""One place to collect everything the builders make, and small parts several bridges share."""
import numpy as np

from . import lines as L
from .kit import *
from .roads import Layouts, block, column


class Site:
    def __init__(self, first=None):
        """Sites after the first share its colours, lane layouts and steel."""
        self.paints = first.paints if first else Paints()
        self.steel = first.steel if first else Steel(self.paints)
        self.solid = Solid(self.paints)
        self.layouts = first.layouts if first else Layouts()
        self.lamps = []  # x, y, z, candela: they light what stands around them
        self.lights = []  # kind, x, y, z and two numbers of its own, for Bridges.ts
        self.signs = []  # text, corner, along, up
        self.ground = first.ground if first else None

    def light(self, kind, p, a=0.0, b=0.0):
        self.lights.append([kind, *(round(float(v), 2) for v in p), round(float(a), 2), round(float(b), 2)])


def groups(site, survey, table, normals, show=None, skip=()):
    """Survey members as bars. table: group name -> keyword arguments for Steel.bars."""
    for g in survey["members"]:
        name = g["name"]
        if name in skip:
            continue
        if name not in table:
            raise KeyError(f"no entry for member group {name}")
        k = dict(table[name])
        sec = survey["sections"][g["section"]]
        m = np.array(g["members"], float)
        p0, p1 = m[:, :3], m[:, 3:]
        w, d = k.pop("w", sec["w"]), k.pop("d", sec["d"])
        n = normals[k.pop("normal", g["normal"])]
        if show is not None and k.get("group", DARK) != DARK:
            k["show"] = show(p0, p1)
        site.steel.bars(p0, p1, n, w, d, **k)


def plate(solid, center, axis, up, size, mat, paint, normal_out, thick=0.03, cut=0.28, uv0=0.0):
    """An octagonal gusset plate seen from one side, with its rim. uv: metres from the centre and half sizes."""
    a, b = size[0] / 2, size[1] / 2
    c = min(a, b) * cut * 2
    ring = [(a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c), (-a + c, -b), (a - c, -b)]
    o, x, y, n = (np.asarray(v, float) for v in (center, axis, up, normal_out))
    if np.dot(np.cross(x, y), n) < 0:
        ring = [(-u, v) for u, v in ring]
    front = np.array([o + x * u + y * v + n * thick for u, v in ring])
    solid.raw(front, n, [[u, v, a, b] for u, v in ring], [[0, i, i + 1] for i in range(1, 7)], mat, paint)
    back = front - n * thick
    for i in range(8):
        j = (i + 1) % 8
        solid.quad(back[i], back[j], front[j], front[i], mat, paint, uv=[[9, 9], [9, 9], [9, 9], [9, 9]])


def outline_plate(solid, ring, n, mat, paint, half=(1.0, 1.0), center=None):
    """Any flat plate from its outline, facing n."""
    ring = np.asarray(ring, float)
    c = ring.mean(0) if center is None else np.asarray(center, float)
    nn = np.cross(ring[1] - ring[0], ring[2] - ring[1])
    if np.dot(nn, n) < 0:
        ring = ring[::-1]
    x = unit(np.cross(UP, n))
    uv = [[np.dot(p - c, x), p[1] - c[1], *half] for p in ring]
    solid.raw(ring, n, uv, [[0, i, i + 1] for i in range(1, len(ring) - 1)], mat, paint)


def truss_gantry(site, a, b, y0, y1, legs, foot, width=1.0, paint="gantry", cls=BRACE):
    """A sign bridge: four chords with lattice sides from a to b (x, z), on lattice towers standing at `legs` (0..1)."""
    a, b = np.array([a[0], 0, a[1]], float), np.array([b[0], 0, b[1]], float)
    f = unit(b - a)
    side = np.cross(f, UP)
    s = site.steel
    for e in (-width / 2, width / 2):
        for y in (y0, y1):
            s.bars([a + side * e + UP * y], [b + side * e + UP * y], UP, 0.09, 0.09, shape=ROUND, paint=paint, cls=cls)
        s.bars([a + side * e + UP * (y0 + y1) / 2], [b + side * e + UP * (y0 + y1) / 2], side, 0.05, y1 - y0, shape=SCREEN, pat=(ZIGZAG,) * 3, period=y1 - y0, paint=paint, cls=cls)
    for y in (y0, y1):
        s.bars([a + UP * y], [b + UP * y], UP, 0.05, width, shape=SCREEN, pat=(ZIGZAG,) * 3, period=width, paint=paint, cls=MINOR)
    for t in legs:
        c = a + (b - a) * t
        lo = foot(c) if callable(foot) else foot
        for e in (-width / 2, width / 2):
            for g in (-0.25, 0.25):
                q = c + side * e + f * g
                s.bars([q + UP * lo], [q + UP * y1], f, 0.08, 0.08, shape=ROUND, paint=paint, cls=cls)
        for g in (-0.25, 0.25):
            s.bars([c + f * g + UP * lo], [c + f * g + UP * y1], f, 0.05, width, shape=SCREEN, pat=(ZIGZAG,) * 3, period=width, paint=paint, cls=cls)


def sample_ground(ground, x, z):
    """Scene height of the ground below a point; None stands for tests without rasters."""
    return 10.0 if ground is None else ground(x, z)


def bent_parts(site, bent, paint, axis, cap="cap_concrete", n=16):
    """Columns, walls and caps as the survey lists them; `axis` is the direction of the bridge."""
    ax = np.array(bent.get("axis_app") or axis, float)
    for p in bent["parts"]:
        x, z, y0, y1 = p["X"], p["Z"], p["y0"], p["y1"]
        if p["type"] == "cylinder":
            column(site.solid, x, z, y0, y1, p["r0"], p["r1"], paint, n=n, top="lower" in p["part"] or "base" in p["part"])
        elif p["type"] in ("box_oriented", "box"):
            a, b = p.get("size_along", p.get("size_x")), p.get("size_across", p.get("size_z"))
            block(site.solid, x, z, y0, y1, a / 2, b / 2, cap if "cap" in p["part"] else paint, ax=(ax[0], ax[2]))
