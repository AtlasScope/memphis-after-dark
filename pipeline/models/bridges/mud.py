"""Mud Island bridge (1981 and 1982): a covered walkway inside the trusses, two suspended cars on parallel beams below."""
import numpy as np

from . import lines as L
from .kit import *
from .roads import *
from .site import *

M = L.S["mud_island"]
# Length, width and height of a car. It hangs right under its beam; in a photograph from the axis of the bridge it is 0.62 as
# wide as the brackets above it, and only so narrow a car clears the piers. The length is a guess from its 180 places.
CAR = (12.0, 2.2, 2.75)
BEAM = 1.65  # from the middle of the bridge to the beam each car runs on


def paints(p):
    # Against the concrete in the same sun, from two photographs of 2008
    p.add("mud_steel", [188, 153, 103], rough=0.62, rust=0.25, chalk=0.45)
    p.add("mud_dark", [62, 50, 41], rough=0.8, rust=0.35)
    p.add("mud_soffit", [140, 120, 102], rough=0.9)
    p.add("mud_roof", [154, 147, 140], rough=0.6, metal=0.2, rust=0.12)
    p.add("mud_roof_pale", [168, 166, 161], rough=0.55, metal=0.2, rust=0.05)
    p.add("mud_rail", [140, 34, 52], rough=0.55, rust=0.1)
    p.add("mud_rail_top", [186, 48, 56], rough=0.4, rust=0.05)
    p.add("mud_concrete", [173, 146, 117], rough=0.92)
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


def bracket(solid, middle, across, along):
    """The arm that ties both beams of the tram together: its ends are cut away below, so that the hangers can pass. Size
    and spacing from sight lines through a photograph from below."""
    import shapely

    shape = shapely.Polygon([(1.78, 0.18), (1.44, -0.18), (-1.44, -0.18), (-1.78, 0.18)])
    framework(solid, middle, across, UP, shape, along, "mud_steel", half=0.075)


def globe(solid, middle, radius):
    """A ball of white glass, smooth to the light."""
    rings, slices = 5, 8
    a, b = np.linspace(0, 2 * np.pi, slices + 1), np.linspace(np.pi / 2, -np.pi / 2, rings)
    n = np.stack([np.cos(b)[:, None] * np.cos(a), np.broadcast_to(np.sin(b)[:, None], (rings, slices + 1)), np.cos(b)[:, None] * np.sin(a)], 2).reshape(-1, 3)
    at = lambda i, j: i * (slices + 1) + j
    faces = [f for i in range(rings - 1) for j in range(slices) for f in ([at(i, j), at(i, j + 1), at(i + 1, j + 1)], [at(i, j), at(i + 1, j + 1), at(i + 1, j)])]
    faces = [f for f in faces if len({tuple(np.round(n[k], 6)) for k in f}) == 3]
    solid.raw(middle + n * radius, n, [[9, 9, 9, 9]] * len(n), faces, PAINTED, "globe")


def build(site):
    paints(site.paints)
    s, q = site.steel, site.solid
    s.zone([185, 0, -475.6], [0.984, 0, 0.18], [-0.18, 0, 0.984], "mud")
    h = dict(shape=IBEAM, paint="mud_steel", cls=MAIN)
    table = {
        "chords": h, "verticals": h, "diagonals": h, "roof_struts": dict(h, cls=BRACE), "floorbeams": dict(h, cls=BRACE), "tram_track_beams": h,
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
        # After dark the light comes from inside: its direction as a share of the full circle, for the shader
        r = L.right_of(t)
        o = np.sum((mid - line[i]) * r, 1)
        d = r * -np.sign(o)[:, None]
        turn = np.where(np.abs(o) > 0.6, np.clip(np.arctan2(d[:, 2], d[:, 0]) / (2 * np.pi) % 1, 0.004, 1), 0)
        show = np.stack([0 * turn, turn, 0 * turn, turn], 1)
        if g["name"] == "tram_cross_brackets":
            # One below every floor beam in the photograph; the survey, not sure of them, has another between
            beams = np.concatenate([np.array(f["members"], float) for f in M["members"] if f["name"] == "floorbeams"])
            beams = (beams[:, :3] + beams[:, 3:]) / 2
            for c, along in zip(mid, t):
                if np.min(np.hypot(*(beams - c)[:, [0, 2]].T)) < 0.5:
                    bracket(q, c - UP * 0.1, L.right_of(along[None])[0], along)
            continue
        if g["name"] == "tram_track_beams":
            a, b = (x + r * (np.sign(o) * BEAM - o)[:, None] for x in (a, b))
        if g["name"] == "verticals":  # turned by a right angle against the other members: a flange faces out
            s.bars(a, b, np.cross(unit(b - a), n), sec["d"], sec["w"], show=show, **table[g["name"]])
            continue
        s.bars(a, b, n, sec["w"], sec["d"], show=show, **table[g["name"]])
    line = L.monorail()[:, 0]
    total = L.along(line[:, None])[-1]
    at = np.linspace(0, total, int(total / 4.2) + 1)
    p, r = frames(line, at)
    # Floor
    q.sweep(p, r, [[-3.05, 0.0], [3.05, 0.0], [3.05, -0.14], [-3.05, -0.14]], [PLANKS, CONCRETE, CONCRETE, CONCRETE], ["mud_floor", "mud_dark", "mud_soffit", "mud_dark"], closed=True)
    # Below it stringers and crossed rods; ribs stiffen the chords where the web members meet them
    beams = np.concatenate([np.array(f["members"], float) for f in M["members"] if f["name"] == "floorbeams"])
    c = (beams[:, :3] + beams[:, 3:]) / 2
    c = c[np.argsort([L.along(line[:, None])[np.argmin(np.hypot(*(line - m)[:, [0, 2]].T))] for m in c])]
    near_ = np.linalg.norm(np.diff(c, axis=0), axis=1)
    b0, b1 = c[:-1][(near_ > 2) & (near_ < 6)], c[1:][(near_ > 2) & (near_ < 6)]
    side_ = L.right_of(unit(b1 - b0))
    for o in (-2.1, -0.7, 0.7, 2.1):
        s.bars(b0 + side_ * o + UP * 0.05, b1 + side_ * o + UP * 0.05, side_, 0.1, 0.2, shape=IBEAM, paint="mud_soffit", cls=FINE)
    for e in (1, -1):
        s.bars(b0 + side_ * e * 3.1 - UP * 0.2, b1 - side_ * e * 3.1 - UP * 0.2, UP, 0.08, 0.08, paint="mud_steel", cls=FINE)
    posts = np.concatenate([np.array(f["members"], float) for f in M["members"] if f["name"] == "verticals"])
    way = L.directions(line)[np.argmin(((line[:, None, [0, 2]] - posts[None][:, :, [0, 2]]) ** 2).sum(2), 0)]
    for end in (posts[:, :3], posts[:, 3:]):
        for e in (-0.13, 0.13):
            m = end + way * e
            s.bars(m - UP * 0.16, m + UP * 0.16, way, 0.014, 0.27, paint="mud_steel", cls=CLOSE)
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
    # A globe hangs from every strut of the roof but those above the piers, two feet beside the middle: places, height
    # and size from two photographs of 2008, one of them with a fitted camera
    struts = np.concatenate([np.array(f["members"], float) for f in M["members"] if f["name"] == "roof_struts"])
    struts = (struts[:, :3] + struts[:, 3:]) / 2
    pillars = np.array([np.mean([[part["X"], part["Z"]] for part in pier["parts"]], axis=0) for pier in M["piers"]])
    way = L.directions(line)[np.argmin(((line[:, None, [0, 2]] - struts[None][:, :, [0, 2]]) ** 2).sum(2), 0)]
    for a, b in zip(struts, L.right_of(way)):
        if np.min(np.hypot(*(pillars - a[[0, 2]]).T)) < 1.0:
            continue
        g = a + b * 0.6 - UP * 0.95
        s.bars([g + UP * 0.19], [g + UP * 0.82], b, 0.035, 0.035, shape=ROUND, paint="mud_dark", cls=CLOSE)
        globe(q, g, 0.21)
        site.light("globe", g)
        site.lamps.append([*g.tolist(), 60.0, 33.86, "globe"])
    # Two pipes stand on the wall of the pier at the foot of the curve and vanish into the floor
    foot = pillars[np.argmin(np.abs(pillars[:, 0] - 476.8))]
    t = L.directions(line)[np.argmin(np.hypot(*(line[:, [0, 2]] - foot).T))]
    for e in (-0.53, -0.32):
        p0 = np.array([foot[0], 28.5, foot[1]]) + t * e
        s.bars([p0], [p0 + UP * 4.9], t, 0.11, 0.11, shape=ROUND, paint="tram_grey", cls=FINE)
    # Haul cables on sheaves beside the inner edge of each beam, on short ties between the beam and a light angle
    a, n = frames(line, np.linspace(2.1, total - 2.1, int((total - 4.2) / 4.2) + 1))
    for o in (-1, 1):
        c = a + n * o * 1.32 - UP * 1.33
        s.bars(c[:-1], c[1:], UP, 0.035, 0.035, shape=ROUND, paint="tram_grey", cls=MINOR)
        s.bars(c - n * 0.05, c + n * 0.05, UP, 0.34, 0.34, shape=ROUND, paint="tram_grey", cls=FINE)
        c = a + n * o * 1.02 - UP * 1.36
        s.bars(c[:-1], c[1:], UP, 0.1, 0.1, paint="mud_steel", cls=MINOR)
        for e in (-0.5, 0.5):  # to both sides of a sheave
            m = c + L.right_of(n) * e
            s.bars(m, m + n * o * 0.55, UP, 0.06, 0.2, paint="mud_steel", cls=CLOSE)
    # Lights for boats hang from the floor on both sides of the harbour span: seen in two photographs of 2008, but by day.
    # Green for the middle of the channel and red for its edges is the federal rule.
    m, n = frames(line, np.array([115.9, 156.5, 197.0]))
    for c, r, sign in zip(m, n, ("red", "green", "red")):
        for e in (1, -1):
            foot = c + r * e * 3.4 - UP * 2.75
            s.bars([foot + UP * 0.15], [c + r * e * 3.4 - UP * 0.3], r, 0.05, 0.05, shape=ROUND, paint="tram_grey", cls=FINE)
            s.bars([foot - UP * 0.12], [foot + UP * 0.15], r, 0.2, 0.2, shape=ROUND, paint="tram_grey", cls=FINE)
            site.light(sign, foot)
    # Piers: twin chamfered shafts with a recessed wall between them. Their joints lie ten feet apart and pass through
    # shafts and wall alike; they serve as a ruler in the photographs of 2008, which put the top of the wall higher than
    # the survey does. The third texture number is the distance of the joints, the fourth the height rain runs down from.
    # The size of a shaft and the shape of its head and bearing were measured in a photograph with a fitted camera: it is
    # 2.1 by 1.55 m and stands two feet outside the truss, so the bearing on top of it leans inward.
    joints, wall = 3.02, 28.5
    shoulder, seat, chord = 31.89, 32.43, 33.45
    for pier in M["piers"]:
        ax = np.array(pier["axis_app"], float)
        middle = np.mean([[part["X"], part["Z"]] for part in pier["parts"] if part["type"] == "chamfered_box"], axis=0)
        for part in pier["parts"]:
            x, z, y0, y1 = part["X"], part["Z"], part["y0"], part["y1"]
            if part["type"] == "chamfered_box":
                g = sample_ground(site.ground, x, z)
                lo = min(y0, g - 1)
                along = (ax[0], ax[2])
                if y1 < 20:
                    a, b, ch = part["size_along"] / 2, part["size_across"] / 2, part["chamfer"]
                    block(q, x, z, lo, y1, a, b, "mud_concrete", ax=along, chamfer=ch, course=joints, top=y1)
                    q.prism(rect(x, z, y1, a, b, along, ch), rect(x, z, y1 + 0.62, 1.2, 0.85, along, ch), CONCRETE, "mud_concrete")
                    continue
                # Below its head a shaft is a foot narrower on the inner side, to let the cars pass
                a, b, ch = 1.05, 0.775, 0.05
                over = np.array([ax[2], -ax[0]])
                over = over * np.sign(np.dot(np.array([x, z]) - middle, over))
                slim = lambda y: rect(x + 0.15 * over[0], z + 0.15 * over[1], y, a, b - 0.15, along, ch)
                full = lambda y: rect(x, z, y, a, b, along, ch)
                more = [[joints, y1]] * 8
                q.prism(slim(lo), slim(shoulder - 1.1), CONCRETE, "mud_concrete", bottom=True, more=more, top=False)
                q.prism(slim(shoulder - 1.1), full(shoulder - 0.56), CONCRETE, "mud_concrete", more=more, top=False)
                q.prism(full(shoulder - 0.56), full(shoulder), CONCRETE, "mud_concrete", more=more, top=False)
                q.prism(full(shoulder), rect(x - 0.16 * over[0], z - 0.16 * over[1], seat, 0.55, 0.49, along, ch), CONCRETE, "mud_concrete")
            elif part["type"] == "steel_pedestal":
                # Two plates lean against each other below the double posts, each with a flange along its edges and a rib
                out = np.array([x - middle[0], 0, z - middle[1]])
                out = unit(out - ax * np.dot(out, ax))
                o = np.array([x, 0, z])
                for f in (-1, 1):
                    low = [o + ax * f * 0.48 + out * v + UP * (seat + 0.02) for v in (0.28, -0.14, -0.58)]
                    high = [o + ax * f * 0.11 + out * v + UP * chord for v in (-0.47, -0.64, -0.80)]
                    face = np.cross(low[2] - low[0], high[0] - low[0])
                    corners = [low[0], low[2], high[2], high[0]]
                    face = face if np.dot(face, ax) * f > 0 else -face
                    q.raw(corners, face, [[9, 9, 9, 9]] * 4, outward_fan(corners, face), PLATE, "mud_steel")
                    s.bars(low, high, ax, 0.12, 0.03, paint="mud_steel", cls=MINOR)
            else:
                g = sample_ground(site.ground, x, z)
                block(q, x, z, min(y0, g - 1), wall, part["size_along"] / 2, part["size_across"] / 2, "mud_concrete", ax=(ax[0], ax[2]), course=joints, top=wall)


def tram(paint_book):
    """One car around its own origin: forward is -Z, the origin sits on its beam, 1.2 m below the walkway."""
    q = Solid(paint_book)
    length, width, height = CAR
    top, x, z = -0.75, width / 2, length / 2  # the roof just clears the brackets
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
    # Two carriages on the lower flange of the beam, held by arms that reach around the ends of the brackets: how it is
    # done cannot be seen in any photograph, but there is no other way past them. The arms are on the right.
    for v in (-z * 0.55, z * 0.55):
        q.box([0.1, top + 0.05, v], [0.42, 0, 0], [0, 0.05, 0], [0, 0, 0.3], PAINTED, "tram_grey")
        q.box([0.47, top + 0.42, v], [0.05, 0, 0], [0, 0.42, 0], [0, 0, 0.2], PAINTED, "tram_grey")
        q.box([0.29, top + 0.72, v], [0.13, 0, 0], [0, 0.13, 0], [0, 0, 0.42], PAINTED, "tram_grey")
    return q
