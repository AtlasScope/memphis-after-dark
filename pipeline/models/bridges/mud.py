"""Mud Island bridge (1981 and 1982): a covered walkway inside the trusses, two suspended cars on parallel beams below."""
import numpy as np

from . import lines as L
from .kit import *
from .roads import *
from .site import *

M = L.S["mud_island"]
CAR = (12.0, 2.55, 2.75)  # length, width, height of a car, estimated from photos and the 180 seats and standing places


def paints(p):
    p.add("mud_steel", [178, 144, 88], rough=0.62, rust=0.25, chalk=0.45)
    p.add("mud_dark", [62, 50, 41], rough=0.8, rust=0.35)
    p.add("mud_roof", [154, 147, 140], rough=0.6, metal=0.2, rust=0.12)
    p.add("mud_roof_pale", [168, 166, 161], rough=0.55, metal=0.2, rust=0.05)
    p.add("mud_rail", [140, 34, 52], rough=0.55, rust=0.1)
    p.add("mud_rail_top", [198, 34, 40], rough=0.4, rust=0.05)
    p.add("mud_concrete", [178, 160, 129], rough=0.92)
    p.add("mud_floor", [120, 112, 102], rough=0.9)
    p.add("tram_red", [186, 26, 34], rough=0.28, rust=0.0)
    p.add("tram_white", [222, 220, 214], rough=0.4, rust=0.0)
    p.add("tram_glass", [22, 26, 30], rough=0.08, rust=0.0)
    p.add("tram_grey", [92, 94, 96], rough=0.6, metal=0.4, rust=0.1)
    p.add("globe", [238, 236, 226], rough=0.4, rust=0.0)


def frames(line, s):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    p = np.stack([np.interp(s, d, line[:, i]) for i in range(3)], 1)
    return p, L.right_of(L.directions(p))


def build(site):
    paints(site.paints)
    s, q = site.steel, site.solid
    s.zone([185, 0, -475.6], [0.984, 0, 0.18], [-0.18, 0, 0.984], "mud")
    h = dict(shape=IBEAM, paint="mud_steel", cls=MAIN)
    table = {
        "chords": h, "verticals": h, "diagonals": h, "roof_struts": dict(h, cls=BRACE), "floorbeams": dict(shape=IBEAM, paint="mud_dark", cls=BRACE),
        "tram_track_beams": dict(shape=IBEAM, paint="mud_dark", cls=MAIN), "tram_cross_brackets": dict(paint="mud_dark", cls=BRACE),
    }
    # the normal of a truss turns with the bridge, so it is taken from each member
    for g in M["members"]:
        m = np.array(g["members"], float)
        sec = M["sections"][g["section"]]
        a, b = m[:, :3], m[:, 3:]
        line = L.monorail()[:, 0]
        mid = (a + b) / 2
        i = np.argmin(((line[:, None, [0, 2]] - mid[None][:, :, [0, 2]]) ** 2).sum(2), 0)
        t = L.directions(line)[i]
        n = t if g["normal"] == "x" else L.right_of(t)
        s.bars(a, b, n, sec["w"], sec["d"], **table[g["name"]])
    line = L.monorail()[:, 0]
    total = L.along(line[:, None])[-1]
    at = np.linspace(0, total, int(total / 4.2) + 1)
    p, r = frames(line, at)
    # Floor
    q.sweep(p, r, [[-3.05, 0.0], [3.05, 0.0], [3.05, -0.14], [-3.05, -0.14]], [PLANKS, CONCRETE, CONCRETE, CONCRETE], ["mud_floor", "mud_dark", "mud_dark", "mud_dark"], closed=True)
    # Roof: a very shallow gable of corrugated metal, dark inside too
    ridge = np.array(M["roof"]["ridge"], float)
    keep = np.r_[True, np.hypot(*np.diff(ridge[:, [0, 2]], axis=0).T) > 0.01]
    ridge = ridge[keep]
    y = np.interp(at, L.along(ridge[:, None]) * total / L.along(ridge[:, None])[-1], ridge[:, 1]) - p[:, 1]
    w, e = M["roof"]["half_width"], M["roof"]["eave_below_ridge"]
    prof = np.stack([np.stack([np.full(len(at), a), y - b], 1) for a, b in ((-w, e + 0.28), (-w, e), (0, 0), (w, e), (w, e + 0.28))], 1)
    third = len(at) // 3
    for i, j, sheet in ((0, third, "mud_roof"), (third, 2 * third, "mud_roof_pale"), (2 * third, len(at) - 1, "mud_roof")):  # newer sheets over the harbour
        q.sweep(p[i:j + 1], r[i:j + 1], prof[i:j + 1], [PAINTED, ROOF, ROOF, PAINTED], ["mud_dark", sheet, sheet, "mud_dark"])
    q.sweep(p, r, prof[:, 1:4] - [0, 0.06], ROOF, "mud_dark", flip=True)
    # Railing: burgundy mesh, bright red rail
    for side in (1, -1):
        c = p + r * side * 2.98
        s.bars(c[:-1] + UP * 0.56, c[1:] + UP * 0.56, r[:-1], 0.04, 1.0, shape=SCREEN, pat=(MESH,) * 3, period=2.1, paint="mud_rail", cls=BRACE)
        s.bars(c[:-1] + UP * 1.12, c[1:] + UP * 1.12, UP, 0.075, 0.075, shape=ROUND, paint="mud_rail_top", cls=BRACE)
    # Globe lamps under the roof, along one side
    k = np.arange(4.2, total - 3, 8.4)
    c, n = frames(line, k)
    top = np.interp(k, at, y)
    for a, b, t in zip(c, n, top):
        g = a + b * 2.45 + UP * (t - 0.62)
        s.bars([g + UP * 0.1], [g + UP * 0.4], b, 0.03, 0.03, shape=ROUND, paint="mud_dark", cls=CLOSE)
        s.bars([g - UP * 0.15], [g + UP * 0.15], b, 0.3, 0.3, shape=ROUND, paint="globe", cls=FINE, group=DARK)
        site.light("globe", g)
        site.lamps.append([*g.tolist(), 260.0, a[1]])
    # Haul cables and sheaves between the beams
    a, n = frames(line, np.linspace(0, total, int(total / 8.4) + 1))
    for o in (-0.55, 0.55):
        c = a + n * o - UP * 1.62
        s.bars(c[:-1], c[1:], UP, 0.035, 0.035, shape=ROUND, paint="tram_grey", cls=MINOR)
        s.bars(c - n * 0.06, c + n * 0.06, UP, 0.3, 0.3, shape=ROUND, paint="tram_grey", cls=FINE)
    # Piers: twin chamfered shafts with a recessed wall between them
    for pier in M["piers"]:
        ax = np.array(pier["axis_app"], float)
        for part in pier["parts"]:
            x, z, y0, y1 = part["X"], part["Z"], part["y0"], part["y1"]
            if part["type"] == "chamfered_box":
                a, b, ch = part["size_along"] / 2, part["size_across"] / 2, part["chamfer"]
                g = sample_ground(site.ground, x, z)
                lo = min(y0, g - 1)
                block(q, x, z, lo, y1 - 0.35, a, b, "mud_concrete", ax=(ax[0], ax[2]), chamfer=ch)
                q.prism(rect(x, z, y1 - 0.35, a, b, (ax[0], ax[2]), ch), rect(x, z, y1, a * 0.55, b * 0.55, (ax[0], ax[2]), ch * 0.5), CONCRETE, "mud_concrete")
            elif part["type"] == "steel_pedestal":
                n = np.array([-ax[2], 0, ax[0]])
                o = np.array([x, 0, z])
                for f in (-1, 1):
                    s.bars([o + ax * f * 0.6 + UP * y0], [o + UP * (y1 + 0.1)], n, 0.3, 0.25, shape=IBEAM, paint="mud_dark", cls=BRACE)
            else:
                g = sample_ground(site.ground, x, z)
                block(q, x, z, min(y0, g - 1), y1, part["size_along"] / 2, part["size_across"] / 2, "mud_concrete", ax=(ax[0], ax[2]))


def tram(paint_book):
    """One car around its own origin: forward is -Z, the origin sits on the track line at floor level of the bridge."""
    q = Solid(paint_book)
    length, width, height = CAR
    top, x, z = -1.72, width / 2, length / 2  # roof 1.7 m below the walkway floor
    lo = top - height

    def ring_(y, inset, cut=0.42):
        a, b = x - inset, z - inset
        c = cut
        return np.array([[a, y, b - c], [a, y, -b + c], [a - c, y, -b], [-a + c, y, -b], [-a, y, -b + c], [-a, y, b - c], [-a + c, y, b], [a - c, y, b]])

    bands = [(lo, 0.10, "tram_grey"), (lo + 0.22, 0.0, "tram_white"), (lo + 0.52, 0.0, "tram_red"), (lo + 1.12, 0.0, "tram_glass"), (top - 0.52, 0.02, "tram_red"), (top - 0.14, 0.06, "tram_red"), (top, 0.22, None)]
    for (y0, i0, colour), (y1, i1, _) in zip(bands[:-1], bands[1:]):
        q.prism(ring_(y0, i0), ring_(y1, i1), GLASS if colour == "tram_glass" else PAINTED, colour, top=y1 == top, bottom=y0 == lo)
    # posts between the windows, doors in the middle
    for side in (1, -1):
        for v in np.linspace(-z + 0.55, z - 0.55, 9):
            wide = 0.09 if abs(v) > 0.8 else 0.14
            q.box([side * (x + 0.012), (lo + 1.12 + top - 0.52) / 2, v], [0.02, 0, 0], [0, (top - 0.52 - lo - 1.12) / 2, 0], [0, 0, wide], PAINTED, "tram_red")
        q.box([side * (x + 0.014), lo + 1.35, 0], [0.02, 0, 0], [0, 0.83, 0], [0, 0, 0.03], PAINTED, "tram_grey")
    # carriage, hangers and wheels on the beam
    for v in (-z * 0.55, z * 0.55):
        q.box([0, top + 0.25, v], [0.5, 0, 0], [0, 0.1, 0], [0, 0, 0.55], PAINTED, "tram_grey")
        for side in (1, -1):
            q.box([side * 0.32, top + 0.55, v], [0.05, 0, 0], [0, 0.3, 0], [0, 0, 0.3], PAINTED, "tram_grey")
    return q
