"""Mud Island bridge (1981 and 1982): a covered walkway inside the trusses, two suspended cars on parallel beams below."""
import numpy as np

from . import lines as L
from .kit import *
from .roads import *
from .site import *

M = L.S["mud_island"]
WALLS = 2.54, 1.58  # from the ends of the trusses to the floors of the stations on the island and at Front Street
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
    p.add("tram_red", [178, 24, 32], rough=0.24, rust=0.0, chalk=0.05)
    p.add("tram_roof", [142, 40, 42], rough=0.6, rust=0.0, chalk=0.4)
    p.add("tram_dark", [62, 24, 28], rough=0.6, rust=0.0, chalk=0.0)
    p.add("tram_white", [222, 220, 214], rough=0.3, rust=0.0, chalk=0.0)
    p.add("tram_amber", [226, 150, 40], rough=0.3, rust=0.0, chalk=0.0)
    p.add("tram_lamp", [214, 30, 34], rough=0.2, rust=0.0, chalk=0.0)
    p.add("tram_glass", [22, 26, 30], rough=0.08, rust=0.0)
    p.add("tram_grey", [92, 94, 96], rough=0.6, metal=0.4, rust=0.1)
    p.add("mud_void", [13, 12, 11], rough=1.0, rust=0.0, chalk=0.0)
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


def globe(solid, middle):
    """A ball of white glass, 42 centimetres across. Only half of it is built, in its own frame: bridge.globe.glsl turns it
    toward the eye. Gives the middle, which must lie where the shader looks for it."""
    middle = np.round(np.asarray(middle) / 0.05) * 0.05
    a, k = np.arange(16) * np.pi / 8, np.arange(16)
    ring = lambda t: np.stack([np.cos(a) * np.sin(t), np.sin(a) * np.sin(t), np.full(16, np.cos(t))], 1)
    n = np.concatenate([[[0, 0, 1]], ring(np.radians(55)), ring(np.pi / 2)])
    b = (k + 1) % 16
    faces = np.concatenate([np.stack(f, 1) for f in ([0 * k, 1 + k, 1 + b], [1 + k, 17 + k, 17 + b], [1 + k, 17 + b, 1 + b])])
    solid.raw(middle + n * 0.21, n, [[9, 9, 9, 9]] * len(n), faces, GLOBE, "globe")
    return middle


def shoe(q, s, o, along, out, seat, chord, low, high):
    """A bearing: two plates lean against each other below the posts, each with a flange along its edges and a rib. low and
    high: places of flange, rib and flange across the bridge, at the foot and at the chord."""
    for f in (-1, 1):
        a = [o + along * f * 0.48 + out * v + UP * (seat + 0.02) for v in low]
        b = [o + along * f * 0.11 + out * v + UP * chord for v in high]
        face = np.cross(a[2] - a[0], b[0] - a[0])
        corners = [a[0], a[2], b[2], b[0]]
        face = face if np.dot(face, along) * f > 0 else -face
        q.raw(corners, face, [[9, 9, 9, 9]] * 4, outward_fan(corners, face), PLATE, "mud_steel")
        s.bars(a, b, along, 0.12, 0.03, paint="mud_steel", cls=MINOR)


def portal(site, line, post, wall):
    """At its ends the bridge rests on two shafts of the station itself. They stand right below the trusses and have a flat
    head: size and place from the photograph of the tram at Front Street, taken over for the island. post: where the last
    posts of the truss stand along the bridge; wall: where the building of the station begins."""
    s, q = site.steel, site.solid
    k = int(wall > post)
    p, r = (x[k] for x in frames(line, np.array([post, post + 0.5]) - 0.5 * k))
    on = np.cross(UP, r)  # along the bridge towards Front Street
    seat, chord = 32.42, 33.45
    near = post - np.sign(wall - post) * 1.05
    c = p + on * ((near + wall) / 2 - post)
    half = abs(wall - near) / 2
    for e in (1, -1):
        out = r * e
        m = c + out * 3.3
        lo = sample_ground(site.ground, m[0], m[2]) - 1
        along = (on[0], on[2])
        slim = lambda y: rect(m[0] + 0.14 * out[0], m[2] + 0.14 * out[2], y, half, 0.61, along, 0.05)
        full = lambda y: rect(m[0], m[2], y, half, 0.75, along, 0.05)
        more = [[3.02, 32.27]] * 8
        q.prism(slim(lo), slim(31.35), CONCRETE, "mud_concrete", bottom=True, more=more, top=False)
        q.prism(slim(31.35), full(31.8), CONCRETE, "mud_concrete", more=more, top=False)
        q.prism(full(31.8), full(seat), CONCRETE, "mud_concrete", more=more)
        shoe(q, s, np.array([p[0], 0, p[2]]) + out * 3.3, on, out, seat, chord, (0.55, 0.0, -0.55), (0.28, 0.11, -0.06))
    return p * [1, 0, 1], r, on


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
    # The trusses end a little before the stations: floor, railings, roof and beams run on to the walls
    on = np.cross(UP, r[[0, -1]])
    beyond = lambda a, b: np.vstack([p[0] - on[0] * a, p, p[-1] + on[1] * b])
    walk, across = beyond(*WALLS), np.vstack([r[:1], r, r[-1:]])
    walk[[0, -1], 1] += -0.02, 0.05  # to the height of the floors there
    sec = next(M["sections"][g["section"]] for g in M["members"] if g["name"] == "tram_track_beams")
    for e in (1, -1):
        for a, v, n in ((p[0], on[0] * -WALLS[0], r[0]), (p[-1], on[1] * 7.5, r[-1])):
            a = a + n * e * BEAM - UP * 1.2
            s.bars([a], [a + v], n, sec["w"], sec["d"], **h)
    # Floor
    q.sweep(walk, across, [[-3.05, 0.0], [3.05, 0.0], [3.05, -0.14], [-3.05, -0.14]], [PLANKS, CONCRETE, CONCRETE, CONCRETE], ["mud_floor", "mud_dark", "mud_soffit", "mud_dark"], closed=True)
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
    y = np.r_[y[0], y, y[-1]]
    cover = beyond(0.45, 1.2)  # there the roofs of the stations begin
    w, e = M["roof"]["half_width"], M["roof"]["eave_below_ridge"]
    prof = np.stack([np.stack([np.full(len(y), a), y - b], 1) for a, b in ((-w, e + 0.28), (-w, e), (0, 0), (w, e), (w, e + 0.28))], 1)
    third = len(y) // 3
    for i, j, sheet in ((0, third, "mud_roof"), (third, 2 * third, "mud_roof_pale"), (2 * third, len(y) - 1, "mud_roof")):  # newer sheets over the harbour
        q.sweep(cover[i:j + 1], across[i:j + 1], prof[i:j + 1], [PAINTED, ROOF, ROOF, PAINTED], ["mud_dark", sheet, sheet, "mud_dark"])
    q.sweep(cover, across, prof[:, 1:4] - [0, 0.06], ROOF, "mud_dark", flip=True)
    # Railing: burgundy mesh, bright red rail
    for side in (1, -1):
        c = walk + across * side * 2.98
        s.bars(c[:-1] + UP * 0.56, c[1:] + UP * 0.56, across[:-1], 0.04, 1.0, shape=SCREEN, pat=(MESH,) * 3, period=2.1, paint="mud_rail", cls=BRACE)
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
        g = globe(q, a + b * 0.6 - UP * 0.95)
        s.bars([g + UP * 0.19], [g + UP * 0.82], b, 0.035, 0.035, shape=ROUND, paint="mud_dark", cls=CLOSE)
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
                out = np.array([x - middle[0], 0, z - middle[1]])
                out = unit(out - ax * np.dot(out, ax))
                shoe(q, s, np.array([x, 0, z]), ax, out, seat, chord, (0.28, -0.14, -0.58), (-0.47, -0.64, -0.80))
            else:
                g = sample_ground(site.ground, x, z)
                block(q, x, z, min(y0, g - 1), wall, part["size_along"] / 2, part["size_across"] / 2, "mud_concrete", ax=(ax[0], ax[2]), course=joints, top=wall)
    # Both stations: the cars dock inside, one floor below the walkway, between the shafts the bridge ends on
    p, r, on = portal(site, line, 1.0, -2.5)
    a, b = p - on * 3.45 - r * 2.82, p - on * 3.45 + r * 2.82
    q.quad(a + UP * 29.0, b + UP * 29.0, b + UP * 32.19, a + UP * 32.19, PAINTED, "mud_void")  # the dark dock on the island
    p, r, on = portal(site, line, total, total + 1.55)
    # In front of the dock at Front Street a small platform for the mechanics, closed by a railing with a net
    y, a, b = 27.78, p - on * 2.25, p + on * 1.6
    q.box((a + b) / 2 + UP * (y - 0.06), r * 2.8, UP * 0.06, (a - b) / 2, PAINTED, "tram_grey")
    ends = a - r * 2.75, a + r * 2.75
    rail = dict(paint="galvanised", cls=MINOR)
    s.bars([ends[0] + UP * (y + 1.05)], [ends[1] + UP * (y + 1.05)], UP, 0.05, 0.05, shape=ROUND, **rail)
    s.bars([ends[0] + UP * (y + 0.52)], [ends[1] + UP * (y + 0.52)], on, 0.02, 0.98, shape=SCREEN, pat=(MESH,) * 3, period=1.88, **rail)
    m = np.stack([a + r * v for v in (-2.75, -0.86, 1.02, 2.75)])
    s.bars(m + UP * y, m + UP * (y + 1.05), on, 0.05, 0.05, **rail)
    for m in ends:
        s.bars([m + UP * (y + 1.05)], [m + on * 1.2 + UP * (y + 1.05)], UP, 0.05, 0.05, shape=ROUND, **rail)
        s.bars([m + UP * (y - 0.1)], [m + on * 1.2 + UP * (y - 1.3)], r, 0.1, 0.1, **rail)
