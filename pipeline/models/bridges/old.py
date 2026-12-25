"""The two railway bridges below the bluff: Harahan (1916) with Big River Crossing on its flank, and Frisco (1892)."""
import numpy as np

from . import lines as L
from . import walk
from .kit import *
from .roads import *
from .site import *

A3, T3 = np.array(L.AXIS, float), np.array(L.SIDE, float)
GAUGE = 1.435
BALLAST = (0.148, 0.123, 0.107, -1.0)  # stones on the bluff, from the aerial photo of June 2025; no traffic
DARK_STONES = (0.128, 0.106, 0.088, -1.0)  # on the viaduct of the Frisco, against its concrete in a photo of 2023
TIE = 0.495  # metres from tie to tie on the ground, as on the tracks that go on from here


def seg(u0, v0, y0, u1, v1, y1):
    return L.uv(u0, v0, y0), L.uv(u1, v1, y1)


def paints(p):
    p.add("harahan", [75, 63, 58], rough=0.95, rust=0.6, chalk=0.3)
    p.add("harahan_post", [90, 62, 54], rough=0.95, rust=0.7, chalk=0.15)  # the end posts are the reddest members of all
    p.add("harahan_chord", [75, 63, 58], rough=0.95, rust=0.6, chalk=0.3, red=0.5)  # brick red toward the sky, unlike the struts between them
    p.add("ladder", [38, 31, 28], rough=0.9, rust=0.2, chalk=0.1)
    p.add("harahan_plate", [78, 62, 56], rough=0.95, rust=0.55, chalk=0.2)
    p.add("harahan_floor", [80, 57, 51], rough=0.95, rust=0.65, chalk=0.05)
    p.add("harahan_web", [70, 60, 56], rough=0.95, rust=0.7, chalk=0.25)
    p.add("eyebar_grey", [92, 92, 94], rough=0.78, rust=0.45, chalk=0.4)
    p.add("red_box", [150, 32, 32], rough=0.6, rust=0.1)
    p.add("mast_red", [180, 66, 40], rough=0.6, rust=0.05)
    p.add("mast_white", [200, 200, 196], rough=0.6, rust=0.05)
    p.add("ashlar", [134, 124, 107], rough=0.95)
    p.add("frisco", [66, 52, 47], rough=0.95, rust=0.6, chalk=0.28)
    p.add("frisco_chord", [66, 52, 47], rough=0.95, rust=0.6, chalk=0.28, red=1.0)
    p.add("frisco_pale", [118, 110, 103], rough=0.92, rust=0.35, chalk=0.6)
    p.add("weathering", [120, 78, 61], rough=0.95, rust=0.6)
    p.add("signal_black", [26, 27, 28], rough=0.6, rust=0.0, chalk=0.3)
    p.add("signal_grey", [112, 114, 114], rough=0.6, rust=0.1, chalk=0.4)
    p.add("silver", [161, 160, 153], rough=0.55, metal=0.0, rust=0.28, chalk=0.35)
    p.add("floor_steel", [112, 106, 96], rough=0.85, rust=0.35, chalk=0.0)  # no rain washes the steel under the road of I-55
    p.add("edge_steel", [148, 146, 138], rough=0.7, rust=0.4, chalk=0.3)
    p.add("brace_brown", [146, 132, 117], rough=0.8, rust=0.4, chalk=0.2)
    p.add("railing_old", [140, 134, 124], rough=0.75, rust=0.75, chalk=0.25)
    p.add("limestone", [154, 142, 121], rough=0.93, rust=0.0)
    p.add("granite", [116, 102, 82], rough=0.95, rust=1.0)
    p.add("coping_brown", [68, 53, 45], rough=0.95, rust=0.4)
    p.add("coping_grey", [104, 97, 88], rough=0.9, rust=0.0)
    p.add("shoe", [140, 119, 106], rough=0.85, rust=0.5, chalk=0.6)
    p.add("viaduct_concrete", [174, 161, 139], rough=0.9)
    p.add("viaduct_column", [194, 191, 184], rough=0.9)
    p.add("rail", [92, 68, 53], rough=0.85, rust=0.0)
    p.add("rail_top", [160, 152, 143], rough=0.36, metal=0.6, rust=0.0)
    p.add("tie", [66, 58, 50], rough=0.92, rust=0.0)
    p.add("tie_dusty", [150, 132, 113], rough=0.95, rust=0.0, red=0.75)  # lying in ballast, almost of its colour from above
    p.add("cast_shoe", [52, 45, 41], rough=0.8, rust=0.5, chalk=0.1)
    p.add("old_boards", [82, 76, 69], rough=0.92, rust=0.0, chalk=0.0)
    p.add("floor_panel", [152, 154, 152], rough=0.85, rust=0.0, chalk=0.5)
    p.add("grey_panels", [72, 71, 71], rough=0.85, rust=0.0, chalk=0.5)
    p.add("brown_planks", [118, 94, 78], rough=0.92, rust=0.0, chalk=0.3)
    p.add("floor_strip", [174, 172, 162], rough=0.85, rust=0.0, chalk=0.5)
    p.add("cable_cover", [44, 46, 50], rough=0.6, rust=0.0)
    p.add("guard_timber", [86, 73, 63], rough=0.92, rust=0.0)
    p.add("new_planks", [130, 112, 92], rough=0.92, rust=0.0)
    p.add("dull_patch", [106, 114, 102], rough=0.85, rust=0.1, chalk=0.4)
    p.add("silver_shoe", [138, 136, 130], rough=0.7, rust=0.6, chalk=0.2)
    p.add("aluminium", [164, 167, 168], rough=0.55, rust=0.0)
    p.add("canopy", [178, 180, 184], rough=0.4, metal=0.55, rust=0.05)
    p.add("frame", [118, 122, 124], rough=0.55, metal=0.4, rust=0.12)
    p.add("canvas", [226, 226, 222], rough=0.8)
    p.add("asphalt_deck", [96, 94, 92], rough=0.9)
    p.add("sidewalk_old", [96, 92, 86], rough=0.95)  # nobody walks or sweeps there
    p.add("deck_edge", [112, 107, 97], rough=0.95)
    p.add("slab_under", [94, 89, 81], rough=0.95)


# --- stone -------------------------------------------------------------------------------------------------------

def outline(shape, length, width, n=9):
    """Plan of a pier in its own axes, counter-clockwise: rounded ends, or two arcs that meet in a cutwater."""
    r = width / 2
    if shape == "stadium":
        t = np.linspace(-np.pi / 2, np.pi / 2, n)
        end = np.stack([length / 2 - r + r * np.cos(t), r * np.sin(t)], 1)
    else:
        nose = min(width * 0.95, length * 0.3)  # pointed arch: each side is an arc of a larger circle
        big = (nose * nose + r * r) / (2 * r)
        a = np.arcsin(nose / big)
        t = np.linspace(0, a, n // 2 + 1)
        side = np.stack([length / 2 - nose + big * np.sin(t), r - big * (1 - np.cos(t))], 1)
        end = np.concatenate([side[:-1] * [1, -1], side[-1:], side[-2::-1]])
    return np.concatenate([end, -end])


# Height of a course, the belt between the two shafts and what has run down the stone, counted in photographs. Rust has
# turned the long sides of the two old bridges red, and the round ends in patterns the app draws; under the trusses of the
# youngest one the stone is black with soot.
STONES = {
    "harahan": {"paint": "granite", "coping": "coping_brown", "course": 0.95, "belt": 1.1, "trusses": 0.0},
    "frisco": {"paint": "granite", "coping": "coping_brown", "course": 0.61, "belt": 0.0, "trusses": 0.0},
    "i55": {"paint": "limestone", "coping": "coping_grey", "course": 0.88, "belt": 1.7, "trusses": 8.8},
}


def stone_pier(site, pier, style, course=None, niches=None):
    """Two tapering shafts of coursed stone with a belt between them and a coping on top. niches: recesses in the face
    toward Arkansas as a list of places along the pier, half width, lower and upper edge, and depth."""
    k = STONES[style]
    paint, course, under = k["paint"], course or k["course"], k["trusses"]
    ax = np.array(pier["long_axis_app"], float)
    ay = np.cross(UP, ax)
    o = np.array([pier["X"], 0, pier["Z"]], float)
    q = site.solid
    between = np.linspace(0, 1, 11)[1:-1, None] if under else np.zeros((0, 1))  # soot changes along the side

    def ring(shape, length, width, y):
        p = outline(shape, length, width)
        p = np.concatenate([p[:9], p[8] + (p[9] - p[8]) * between, p[9:], p[17] + (p[0] - p[17]) * between])
        return p, o + ax * p[:, :1] + ay * p[:, 1:] + UP * y

    def shaft(lower, upper, mat=STONE, colour=paint, dirt=True, **kw):
        """lower, upper: shape, length, width, height."""
        (p, r0), (_, r1) = ring(*lower), ring(*upper)
        x, straight = np.abs(p[:, 0]), abs(p[8, 0])
        if under:
            stain = -(0.12 + 0.88 * np.exp(-(((x - under) / 3.0) ** 2)))
        else:
            stain = np.clip(1 - (x - straight) / (0.28 * lower[2]), 0, 1)
        q.prism(r0, r1, mat, colour, smooth=np.ones(len(p), bool), more=np.stack([np.full(len(p), course), stain * dirt], 1), **kw)
        return p, r0, r1

    for i, s in enumerate(pier["sections"]):
        last = i == len(pier["sections"]) - 1
        lower, upper = [s["shape"], s["L0"], s["W0"], s["y0"]], [s["shape"], s["L1"], s["W1"], s["y1"]]

        def at(y):
            t = (y - s["y0"]) / (s["y1"] - s["y0"])
            return [s["shape"], s["L0"] + (s["L1"] - s["L0"]) * t, s["W0"] + (s["W1"] - s["W0"]) * t, y]

        if last:
            y1 = s["y1"] - 0.95
            open_ = [8] if niches else []
            p, r0, r1 = shaft(lower, at(y1), top=False, skip=open_)
            if niches:
                recesses(site, [lower, at(y1)], o, ax, ay, niches, course, paint)
            wide = lambda c, y: [s["shape"], s["L1"] + 2 * c, s["W1"] + 2 * c, y]
            second = dict(dirt=0.2 if under else True)  # rain keeps the course below the coping of the youngest bridge clean
            shaft(wide(0.14, y1), wide(0.14, y1 + 0.42), bottom=True, top=False, **second)
            shaft(wide(0.14, y1 + 0.42), wide(0.30, y1 + 0.55), top=False, **second)
            shaft(wide(0.36, y1 + 0.55), wide(0.36, s["y1"]), mat=CONCRETE, colour=k["coping"], bottom=True)
        elif k["belt"]:  # the lower shaft slopes up to the narrower one
            t = pier["sections"][i + 1]
            y1 = s["y1"] - 0.15
            shaft(lower, at(y1), top=False)
            shaft(at(y1), [t["shape"], t["L0"], t["W0"], y1 + k["belt"]], top=False)
        else:  # a slab lies on both noses, flush with the long sides
            shaft(lower, upper)
            shaft([s["shape"], s["L1"] + 0.5, s["W1"] - 0.06, s["y1"] - 0.62], [s["shape"], s["L1"] + 0.5, s["W1"] - 0.06, s["y1"] + 0.02], mat=CONCRETE, colour=k["coping"], bottom=True)


def recesses(site, ends, o, ax, ay, niches, course, paint):
    """The side of a shaft toward Arkansas with rectangular recesses, where the trusses of a deck span rest or used to."""
    q = site.solid
    (_, l0, w0, y0), (_, l1, w1, y1) = ends
    lerp = lambda a, b, y: a + (b - a) * (y - y0) / (y1 - y0)
    half = lambda y: lerp(l0 - w0, l1 - w1, y) / 2  # of the flat part between the round ends
    face = lambda x, y, d=0.0: o + ax * x + ay * (lerp(w0, w1, y) / 2 - d) + UP * y
    _, wide, low, high, deep = niches[0]
    rows = [y0, low, high, y1]
    cuts = sorted([c + e * wide for c, *_ in niches for e in (1, -1)], reverse=True)
    n = unit(np.cross(-ax, face(0, y1) - face(0, y0)))
    for i in range(3):
        lo, hi = rows[i], rows[i + 1]
        a, b = [half(lo), *cuts, -half(lo)], [half(hi), *cuts, -half(hi)]
        for j in range(len(a) - 1):
            if i == 1 and j % 2:
                continue
            p = [face(a[j], lo), face(a[j + 1], lo), face(b[j + 1], hi), face(b[j], hi)]
            uv = [[-x, y, course, 1.0] for x, y in ((a[j], lo), (a[j + 1], lo), (b[j + 1], hi), (b[j], hi))]
            q.raw(p, n, uv, [0, 1, 2, 0, 2, 3], STONE, paint)
    for c, *_ in niches:
        l, r = c + wide, c - wide
        back = lerp(w0, w1, low) / 2 - deep
        inner = lambda x, y: o + ax * x + ay * back + UP * y
        for p, m in (
            ([inner(l, low), inner(r, low), inner(r, high), inner(l, high)], ay),
            ([face(l, low), inner(l, low), inner(l, high), face(l, high)], -ax),
            ([face(r, low), inner(r, low), inner(r, high), face(r, high)], ax),
            ([face(l, low), face(r, low), inner(r, low), inner(l, low)], UP),
            ([face(l, high), face(r, high), inner(r, high), inner(l, high)], -UP),
        ):
            uv = [[(x - o) @ (ax + ay), x[1], course, 0.35] for x in p]
            q.raw(p, m, uv, outward_fan(p, m), STONE, paint)
        # Cast shoe with four slots
        foot = o + ax * c + ay * (lerp(w0, w1, low) / 2 - 0.42) + UP * low
        for x in np.linspace(-0.9, 0.9, 5) * wide:
            site.steel.bars([foot + ax * x], [foot + ax * x * 0.86 + UP * 0.5], ax, 0.10, 0.7, paint="shoe", cls=FINE)
        for y, w in ((0.03, 2 * wide), (0.5, 1.75 * wide)):
            site.steel.bars([foot - ax * w / 2 + UP * y], [foot + ax * w / 2 + UP * y], UP, 0.09, 0.78, paint="shoe", cls=FINE)


def ladder(site, pier):
    """An iron ladder up both noses of a pier, from the belt over the coping, held off the stone by short beams."""
    s, steel = pier["sections"][-1], site.steel
    ax = np.array(pier["long_axis_app"], float)
    across = np.cross(UP, ax)
    o = np.array([pier["X"], 0, pier["Z"]], float)
    k = dict(paint="ladder", cls=MINOR)
    for e in (1, -1):
        out = ax * e
        a, b = o + out * (s["L0"] / 2 + 0.75) + UP * (s["y0"] + 1.0), o + out * (s["L1"] / 2 + 0.95) + UP * (s["y1"] + 0.45)
        steel.bars([a], [b], across, 0.5, 0.04, shape=SCREEN, pat=(PICKETS,) * 3, period=0.3, **k)
        steps = np.arange(1.2, s["y1"] - a[1], 3.55) / (b[1] - a[1])
        c = a + (b - a) * steps[:, None]
        for side in (0.23, -0.23):
            steel.bars([a + across * side], [b + across * side], across, 0.055, 0.09, **k)
            steel.bars(c + across * side, c + across * side - out * 1.0, UP, 0.13, 0.09, **k)
            hook = np.array([b + across * side + out * 0.38 * (np.cos(t) - 1) + UP * 0.45 * np.sin(t) for t in np.linspace(0, np.pi, 5)])
            steel.bars(hook[:-1], hook[1:], across, 0.055, 0.055, **k)


# --- tracks ------------------------------------------------------------------------------------------------------

def rails(site, line, guard=True, cls=MINOR):
    """Two running rails, the guard rails between them, on the line of the rail tops."""
    p = np.asarray(line, float)
    r = L.right_of(L.directions(p))
    s = site.steel
    for o in (-GAUGE / 2 - 0.035, GAUGE / 2 + 0.035):
        q = p + r * o
        s.bars(q[:-1] - UP * 0.1, q[1:] - UP * 0.1, r[:-1], 0.07, 0.16, paint="rail", cls=cls)
        s.bars(q[:-1] - UP * 0.17, q[1:] - UP * 0.17, r[:-1], 0.15, 0.025, paint="rail", cls=FINE)
        s.bars(q[:-1] - UP * 0.009, q[1:] - UP * 0.009, r[:-1], 0.066, 0.018, paint="rail_top", cls=cls)
    if guard:
        for o in (-0.42, 0.42):
            q = p + r * o
            s.bars(q[:-1] - UP * 0.1, q[1:] - UP * 0.1, r[:-1], 0.07, 0.15, paint="rail", cls=FINE)


def ties(site, line, a, b, step=0.4, length=2.9, thick=0.24, y=-0.19, off=0.0, ladder=True, paint="tie"):
    """Ties from a to b metres along the line: every single one near by, on open deck one ladder pattern from further away."""
    p = np.asarray(line, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = int((b - a) / step)
    q = a + (np.arange(n) + 0.5) * step
    c = np.stack([np.interp(q, s, p[:, i]) for i in range(3)], 1)
    r = L.right_of(L.directions(c))
    c = c + UP * (y - thick / 2) + r * off
    j = np.sin(np.arange(n) * 12.9898) * 43758.5453
    j = j - np.floor(j)  # no two ties sit quite the same
    site.steel.bars(c - r * (length / 2 - 0.05 * j[:, None]), c + r * (length / 2 - 0.05 * (1 - j[:, None])), UP, thick, 0.229, pat=(TIMBER,) * 3, paint=paint, cls=CLOSE)
    if not ladder:
        return
    m = max(2, int((b - a) / 24) + 1)
    e = np.linspace(a, a + n * step, m)
    c = np.stack([np.interp(e, s, p[:, i]) for i in range(3)], 1)
    r = L.right_of(L.directions(c))
    c = c + UP * (y - 0.06) + r * off
    site.steel.bars(c[:-1], c[1:], UP, 0.05, length, shape=SCREEN, pat=(TIES,) * 3, period=step, paint="tie", cls=MAIN)


def at_uv(line, a, b, step):
    """Points on a line given as (n, 3), between two u values."""
    p = np.asarray(line, float)
    u, _ = L.to_uv(p)
    q = np.linspace(a, b, max(2, int(round((b - a) / step)) + 1))
    return np.stack([np.interp(q, u, p[:, i]) for i in range(3)], 1)


# --- Harahan -----------------------------------------------------------------------------------------------------

H = L.S["harahan"]
HU = [p["u"] for p in H["panel_points"]]
TRESTLE = H["approaches"]["west"]
LEGS = np.array([c + s * TRESTLE["legs_from_centre_m"] for c in TRESTLE["tower_centres_u"] for s in (-1, 1)])
PATH_AXIS = 39.25  # the brackets of the north roadway mirror those of the south one about this line


def cut(p0, p1, longest):
    """Splits long members into pieces, so that each can be culled and drawn in its own detail."""
    p0, p1 = np.atleast_2d(p0), np.atleast_2d(p1)
    n = np.maximum(1, np.ceil(np.linalg.norm(p1 - p0, axis=1) / longest - 1e-6)).astype(int)
    a = [p0[i] + (p1[i] - p0[i]) * j / n[i] for i in range(len(n)) for j in range(n[i])]
    b = [p0[i] + (p1[i] - p0[i]) * (j + 1) / n[i] for i in range(len(n)) for j in range(n[i])]
    return np.array(a), np.array(b)


def harahan_gussets(site):
    """Every joint is held by plates with rounded corners, dark against the sky in every photograph from below."""
    q = site.solid
    of = lambda *names: [g for g in H["members"] if g["name"] in names]
    rows = lambda groups: np.concatenate([np.array(g["members"], float) for g in groups])
    deep = lambda groups: np.concatenate([np.full(len(g["members"]), H["sections"][g["section"]]["d"]) for g in groups])
    # In the trusses: between the plates of the chords, outside the diagonals
    lean = of("diagonal_heavy", "diagonal", "diagonal_thin", "east_end_post", "sub_diagonal")
    bars = lean + of("top_chord_eyebars", "top_chord_suspended", "top_chord_central", "bottom_chord_central", "bottom_chord_suspended", "mid_strut", "verticals", "pier_posts")
    m, d = rows(bars), deep(bars)
    ends = rows(lean)
    north = lambda p: L.to_uv(p[None])[1][0] > 39
    for p, stubs in meeting(joints(ends[:, :3], ends[:, 3:]), m[:, :3], m[:, 3:], d):
        q.show = round(1 + 254 * float(np.clip((p[1] - 34) / 30, 0, 1))) if north(p) else 0
        for side in (1, -1):
            gusset(q, p, A3, UP, stubs, "harahan_plate" if (side > 0) == north(p) else "harahan", reach=1.5, hollow=0.35, planes=(0.705 * side,), smooth=0.05)
    # Heads of the eyebars in the top chord, on both sides of the pack
    chain = rows(of("top_chord_eyebars"))
    for p in joints(chain[:, :3], chain[:, 3:]):
        q.show = round(1 + 254 * float(np.clip((p[1] - 34) / 30, 0, 1))) if north(p) else 0
        for side in (1, -1):
            plate(q, p + T3 * side * 0.99, A3, UP, (0.86, 0.66), PLATE, "harahan", T3 * side, thick=0.05, cut=0.293)
    q.show = 0
    # Between the trusses: crosses of laced struts with a rosette in the middle and a plate in every corner
    m = rows(of("sway_frames"))
    middle = (m[:, :3] + m[:, 3:]) / 2
    bars = of("cross_struts", "verticals", "pier_posts", "deck_truss_posts")
    held = rows(bars)
    wide = np.concatenate([np.full(len(g["members"]), H["sections"][g["section"]]["d" if g["name"] == "cross_struts" else "w"]) for g in bars])
    for i in range(len(m)):
        for j in range(i + 1, len(m)):
            if np.linalg.norm(middle[i] - middle[j]) > 0.35:
                continue
            four = np.concatenate([m[[i, j], :3], m[[i, j], 3:]])
            y = unit(four[four[:, 1] > middle[i, 1]].mean(0) - four[four[:, 1] < middle[i, 1]].mean(0))
            gusset(q, middle[i], T3, y, [(p - middle[i], 0.2, 9.0) for p in four], "harahan", reach=1.05, hollow=0.5, smooth=0.05)
            for p in four:
                near_ = [(w, k, long) for w, k, long in next(meeting([p], held[:, :3], held[:, 3:], wide, near=1.0))[1] if abs(np.dot(unit(w), np.cross(T3, y))) < 0.2]
                gusset(q, p, T3, y, [(middle[i] - p, 0.2, 9.0), *near_], "harahan", reach=1.75, hollow=0.45, smooth=0.05)


def harahan(site):
    s, q = site.steel, site.solid
    P, C_, F_ = "harahan", "harahan_chord", "harahan_floor"
    laced = dict(shape=OPEN, pat=(RIVETED, LATTICE, LATTICE), paint=P, cls=MAIN)
    closed = dict(shape=OPEN, pat=(RIVETED, RIVETED, LATTICE), paint=P, cls=MAIN)
    pair = dict(shape=OPEN, pat=(RIVETED, ZIGZAG, ZIGZAG), paint=P, cls=MAIN, period=0.7)
    frame = dict(shape=OPEN, pat=(LATTICE,) * 3, paint=P, cls=BRACE)
    angle = dict(shape=OPEN, pat=(ZIGZAG,) * 3, paint=P, cls=BRACE, period=0.6)
    batten = dict(shape=OPEN, pat=(BATTENS, PLAIN, PLAIN), paint=P, cls=BRACE, period=1.1)
    web = dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=F_, cls=BRACE, period=1.3)
    long = dict(shape=IBEAM, paint=F_, cls=BRACE, longest=25.0)
    table = {
        # Widths of the eyebars, struts and covered diagonals come from how lidar points spread across them. The packs of
        # the chain are a foot thick and fill two thirds of its width; heavy diagonals are closed on top, laced below
        "top_chord_eyebars": dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint=C_, cls=MAIN, w=2.15, period=0.32),
        "top_chord_suspended": dict(shape=OPEN, pat=(RIVETED, STRIPS, LATTICE), paint=C_, cls=MAIN),
        "top_chord_central": dict(shape=OPEN, pat=(RIVETED, RIVETED, LATTICE), paint=C_, cls=MAIN),
        "bottom_chord_central": laced, "bottom_chord_suspended": laced, "diagonal_heavy": closed, "diagonal": laced, "east_end_post": closed,
        "end_post": dict(closed, paint="harahan_post"), "sub_diagonal": pair, "mid_strut": dict(shape=OPEN, pat=(RIVETED, RIVETED, ZIGZAG), paint=P, cls=MAIN, w=0.74),
        "diagonal_thin": dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint=P, cls=MAIN, w=0.6, d=0.22, period=2.06),
        "verticals": laced, "pier_posts": laced, "top_struts": frame, "cross_struts": frame,
        "top_laterals": angle, "top_centre_struts": angle, "sway_frames": angle,
        "telegraph_racks": dict(paint=P, cls=MINOR), "west_telegraph_beam": dict(paint=P, cls=BRACE, shape=OPEN, pat=(LATTICE,) * 3),
        "deck_truss_top_chord": laced, "deck_truss_bottom_chord": dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint="eyebar_grey", cls=MAIN, period=0.06),
        "deck_truss_diagonals": laced, "deck_truss_posts": laced, "deck_truss_hangers": dict(pair, cls=BRACE, period=0.45), "deck_truss_bottom_laterals": angle,
        "floorbeams": web, "track_stringers": dict(web, period=1.4),
        # w lies along the bridge here: cover plates outside and inside, lacing on the two sides one sees along the track
        "trestle_legs": dict(shape=OPEN, pat=(ZIGZAG, RIVETED, RIVETED), paint=P, cls=MAIN, period=0.62, normal="x"),
        "trestle_struts": frame, "trestle_diagonals": batten, "trestle_cross_bracing": batten,
        "trestle_caps": dict(web, paint=P, cls=MAIN, period=1.05), "trestle_girders": dict(web, paint="harahan_web", cls=MAIN, period=0.92),
        "wagonway_cross_trusses": dict(paint=P, cls=BRACE),
        "wagonway_stringers": long, "path_stringers": long, "wagonway_edge_beams": dict(long, shape=BOX), "path_edge_beams": dict(long, shape=BOX),
        "wagonway_girders": dict(shape=OPEN, pat=(ZIGZAG,) * 3, paint=P, cls=BRACE, period=0.9, longest=36.0),
    }
    thin = {"cross_truss_web": dict(paint=P, cls=MINOR), "hanger": dict(paint=P, cls=MINOR)}
    # Members of the north truss are lit in the shows; the south truss stays dim behind it.
    north = 44.34
    for g in H["members"]:
        if g["name"] == "wagonway_floorbeams":
            brackets(site, np.array(g["members"], float))
            continue
        if g["name"] in ("portals", "portal_knees"):
            continue
        m = np.array(g["members"], float)
        if g["name"] == "diagonal_heavy":  # the two at the western end are the end posts: closed on top
            ends = np.maximum(L.to_uv(m[:, :3])[0], L.to_uv(m[:, 3:])[0]) > 718
            members(site, m[ends], table["end_post"], H["sections"][g["section"]])
            m = m[~ends]
        if g["name"] == "east_end_post":
            members(site, m, table["end_post"], H["sections"][g["section"]])
            continue
        k = dict(thin.get(g["section"]) or table[g["name"]])
        sec = H["sections"][g["section"]]
        a, b = m[:, :3], m[:, 3:]
        longest = k.pop("longest", None)
        if longest:
            a, b = cut(a, b, longest)
        _, v0 = L.to_uv(a)
        _, v1 = L.to_uv(b)
        u, _ = L.to_uv(a)
        lit = (np.abs((v0 + v1) / 2 - north) < 0.8) & (u > 40) & (u < 830)
        n = {"t": T3, "x": A3, "h": UP}[k.pop("normal", g["normal"])]
        w, d = k.pop("w", sec["w"]), k.pop("d", sec["d"])
        s.bars(a, b, n, w, d, group=np.where(lit, NORTH, DARK), show=L.h_show(a, b), **k)
    for k, p in H["portal_plates"].items():  # measured on the outer face of the posts, a second plate on the inner one
        if k in ("west", "east"):
            behind = H["portal_plates"]["second_plate_behind_m"] * (1 if k == "west" else -1)
            plate_frame(site, p, "harahan_plate", 0.0, 0.018)
            plate_frame(site, p, "harahan_plate", behind, 0.018)
    # Lacing holds the two plates of every arm and strut together
    for g in H["members"]:
        if g["name"] == "portals":
            m = np.array(g["members"], float)
            n = unit(np.cross(T3, m[:, 3:] - m[:, :3] - T3 * np.sum((m[:, 3:] - m[:, :3]) * T3, 1, keepdims=True)))
            level = np.abs(m[:, 4] - m[:, 1]) < 0.1
            for i in np.nonzero(level)[0]:  # a strut faces outward like the plates in front of it
                n[i] = unit(np.cross(T3, H["portal_plates"]["west" if m[i, 0] < -1400 else "east"]["up_app"]))
            s.bars(m[:, :3], m[:, 3:], n, 0.9, H["sections"][g["section"]]["d"], shape=OPEN, pat=(NONE, ZIGZAG, ZIGZAG), period=0.5, paint="harahan", cls=MINOR)
    # On the eastern posts plates of bronze and small white signs, toward the approach. The one beside the path can be
    # read in a photograph of 2023; the other has never been photographed from near.
    site.signs.append(["harahan_plaque", L.uv(48.93, 44.34 - 0.61, 38.95).tolist(), (T3 * 1.22).tolist(), [0, 1.6, 0]])
    plate(q, L.uv(48.96, 33.9, 39.75), T3, UP, (1.22, 1.6), PAINTED, "dull_patch", -A3, thick=0.012)
    for v in (33.9, 44.34):
        plate(q, L.uv(48.95, v, 37.2), T3, UP, (0.5, 0.75), PAINTED, "mast_white", -A3, thick=0.02)
    harahan_gussets(site)
    deck_truss = H["frame"]["deck_truss"]
    for u, y in zip(deck_truss["panel_u"], deck_truss["bottom_chord_Y"]):  # round pin heads of the lower eyebars
        for v in (33.9, 44.34):
            for side in (1, -1):
                plate(q, L.uv(u, v, y) + T3 * side * 0.62, A3, UP, (0.9, 0.9), PLATE, "eyebar_grey", T3 * side, cut=0.293, thick=0.08)
    # Big gussets of the towers: at the leg tops and where the struts meet the legs
    legs = np.array(next(g for g in H["members"] if g["name"] == "trestle_legs")["members"], float)
    for m in legs:
        f = unit(m[3:] - m[:3])
        out = unit(np.cross(A3, f))
        out = out if np.dot(out, T3) * (L.to_uv(m[None, :3])[1][0] - 39.2) > 0 else -out
        top, low = m[3:] - f * 0.75, m[:3] + f * 0.7
        for c, size in ((top, (1.5, 1.25)), (low, (1.3, 1.1))):
            plate(q, c + out * 0.40, A3, f, size, PLATE, "harahan_plate", out, cut=0.3)
    # Horizontal gussets at the ends of the top struts, stacked in the lidar points, and where the laterals cross
    struts = np.array(next(g for g in H["members"] if g["name"] == "top_struts")["members"], float)
    u, _ = L.to_uv(struts[:, :3])
    central, hung = (u > 367) & (u < 517), ((u > 162) & (u < 292)) | (u > 592)
    horizontal(q, struts[central], [[-1.15, 0], [-0.85, 0.45], [-0.45, 0.75], [0.45, 0.75], [0.85, 0.45], [1.15, 0]], 0.92, 0.05, "harahan_plate")
    horizontal(q, struts[hung], [[-1.0, 0], [-0.45, 0.75], [0.45, 0.75], [1.0, 0]], 0.72, 0.05, "harahan_plate")
    horizontal(q, struts[~central & ~hung], [[-1.0, 0], [-0.4, 0.9], [0.4, 0.9], [1.0, 0]], 0.72, 0.05, "harahan_plate")
    # Laterals below the floor
    fb = np.array(next(g for g in H["members"] if g["name"] == "floorbeams")["members"], float)
    fb = fb[np.argsort(L.to_uv(fb[:, :3])[0])]
    c = [fb[:, :3] - UP * 0.45, fb[:, 3:] - UP * 0.45]
    near = np.linalg.norm(np.diff(c[0], axis=0), axis=1) > 2
    for a, b in ((c[0][:-1], c[1][1:]), (c[1][:-1], c[0][1:])):
        s.bars(a[near], b[near], UP, 0.25, 0.3, shape=OPEN, pat=(ZIGZAG,) * 3, period=0.5, paint=F_, cls=MINOR)
    tracks(site)
    lattice_rails(site)
    # Masonry
    for i, (p, pin) in enumerate(zip(H["piers"], (33.46, 33.46, 33.46, 33.46, 22.85, 33.46))):
        top = p["sections"][-1]["y1"]
        u = float(L.to_uv(np.array([[p["X"], 0, p["Z"]]]))[0][0])
        for v in (33.9, 44.34):
            shoe(site, u, v, top, pin - 0.5, (2.5, 2.2), (1.5, 1.5))
        deck_span = p["name"] == "Pier 4"  # its trusses bear in the pier, half way up
        stone_pier(site, p, "harahan", course=0.95 if i < 3 else 0.75, niches=[[v, 0.72, 22.0, 25.7, 1.7] for v in (5.1, -5.1)] if deck_span else None)
        if i < 4:
            ladder(site, p)
    w = TRESTLE["pedestals"]
    for x, y, z in w["top_centres"]:
        block(q, x, z, min(w["ground_Y"], sample_ground(site.ground, x, z)) - 0.8, y, w["base_size_m"] / 2, w["base_size_m"] / 2, "cap_concrete", ax=(A3[0], A3[2]), a1=w["top_size_m"] / 2, b1=w["top_size_m"] / 2, bottom=False)
    bent_parts(site, {"parts": TRESTLE["abutment"]["parts"]}, "cap_concrete", A3)
    # The truss end rests on a seat cut into the bluff
    c = L.uv(47.6, 39.1, 0)
    block(q, c[0], c[2], 27.5, 32.9, 1.5, 7.4, "limestone", ax=(A3[0], A3[2]), mat=STONE)
    for sign in ("red", "green"):
        for x in H["lights"]["navigation"][sign]:
            site.light(sign, x, 0, 1)
    for x in H["lights"]["portal_lamps"]["positions"]:  # on a short arm at the outer edge of each eastern post
        x = np.array(x, float)
        inward = np.sign(39.12 - L.to_uv(x[None])[1][0])
        s.bars([x + UP * 0.12], [x + T3 * inward * 0.9 + UP * 0.35], A3, 0.05, 0.05, paint="lamp_head", cls=FINE)
        s.bars([x + UP * 0.12], [x - UP * 0.24], A3, 0.3, 0.3, shape=ROUND, paint="lamp_head", cls=FINE)
        site.light("path", x - UP * 0.26)
        site.lamps.append([*(x - UP * 0.26), 500.0, 33.5])


def members(site, m, kind, sec):
    """Members of the Harahan drawn apart from their group, lit like the rest of the truss they belong to."""
    a, b = m[:, :3], m[:, 3:]
    north = np.abs((L.to_uv(a)[1] + L.to_uv(b)[1]) / 2 - 44.34) < 0.8
    site.steel.bars(a, b, T3, sec["w"], sec["d"], group=np.where(north, NORTH, DARK), show=L.h_show(a, b), **kind)


def plate_frame(site, p, paint, off=0.0, half=0.06):
    """An end frame between two posts, cut from plate: outline and openings from the survey, `off` metres off the plane
    in which they were measured, 2 x half thick at its edges."""
    from shapely import Polygon

    across, up = np.array(p["across_app"]), np.array(p["up_app"])
    n = unit(np.cross(across, up))
    framework(site.solid, np.array(p["origin_app"]) + n * off, across, up, Polygon(p["outline"], p["holes"]), n, paint, half)


def shoe(site, u, v, foot, top, base, head, ribs=6, paint="cast_shoe"):
    """A bearing between the coping of a pier and a truss: a ribbed pyramid of cast steel with a pin on top. base and
    head: its size along the bridge and across it."""
    s, q = site.steel, site.solid
    c, ax = L.uv(u, v, 0), (A3[0], A3[2])
    y = foot + 0.18
    block(q, c[0], c[2], foot - 0.02, y, base[0] / 2, base[1] / 2, paint, ax=ax, mat=PAINTED, bottom=False)
    block(q, c[0], c[2], y, top, base[0] * 0.37, base[1] * 0.42, paint, ax=ax, a1=head[0] * 0.38, b1=head[1] * 0.42, mat=PAINTED, bottom=False)
    for x in np.linspace(-1, 1, ribs):
        for e in (1, -1):
            s.bars([c + T3 * x * (base[1] / 2 - 0.07) + A3 * e * (base[0] / 2 - 0.2) + UP * y], [c + T3 * x * (head[1] / 2 - 0.05) + A3 * e * (head[0] / 2 - 0.12) + UP * top], T3, 0.09, 0.36, paint=paint, cls=MINOR)
    for x in (-0.5, 0.0, 0.5):
        for e in (1, -1):
            s.bars([c + A3 * x * base[0] * 0.8 + T3 * e * (base[1] / 2 - 0.12) + UP * y], [c + A3 * x * head[0] * 0.8 + T3 * e * (head[1] / 2 - 0.08) + UP * top], A3, 0.09, 0.22, paint=paint, cls=MINOR)
    s.bars([c - T3 * head[1] * 0.5 + UP * (top + 0.12)], [c + T3 * head[1] * 0.5 + UP * (top + 0.12)], A3, 0.36, 0.36, shape=ROUND, paint=paint, cls=BRACE)


def bell(site, u, v, foot, top, base, head):
    """A bearing of 1892: ribs of cast steel that spread like a bell over a square foot, dark between them, and on top
    the plates of the truss that hold the pin. base, head: width of the bell at its foot and under the pin."""
    s, q = site.steel, site.solid
    c, ax = L.uv(u, v, 0), (A3[0], A3[2])
    curve = [(0.0, 1.0), (0.3, 0.80), (0.68, 0.62), (1.0, head / base)]
    high = lambda t: foot + 0.12 + (top - foot - 0.12) * t
    block(q, c[0], c[2], foot - 0.02, foot + 0.12, base / 2 + 0.06, base / 2 + 0.06, "cast_shoe", ax=ax, mat=PAINTED, bottom=False)
    for (t0, w0), (t1, w1) in zip(curve[:-1], curve[1:]):
        block(q, c[0], c[2], high(t0), high(t1), base * w0 * 0.41, base * w0 * 0.41, "coping_brown", ax=ax, a1=base * w1 * 0.41, b1=base * w1 * 0.41, mat=PAINTED, bottom=False)
        for out, side in ((A3, T3), (T3, A3)):
            for x in (-0.94, -0.47, 0.0, 0.47, 0.94):
                for e in (1, -1):
                    a, b = (c + (side * x + out * e * 0.93) * base * w / 2 + UP * high(t) for t, w in ((t0, w0), (t1, w1)))
                    s.bars([a], [b], side, 0.10, 0.22, paint="cast_shoe", cls=MINOR if abs(x) > 0.9 else FINE)
    block(q, c[0], c[2], top, top + 0.1, head * 0.56, head * 0.56, "cast_shoe", ax=ax, mat=PAINTED, bottom=False)
    for e in (1, -1):
        plate(q, c + T3 * e * 0.38 + UP * (top + 0.72), A3, UP, (1.5, 1.35), PLATE, "frisco", T3 * e, thick=0.06, cut=0.18)
    s.bars([c - T3 * 0.62 + UP * (top + 0.75)], [c + T3 * 0.62 + UP * (top + 0.75)], A3, 0.24, 0.24, shape=ROUND, paint="cast_shoe", cls=FINE)


def brackets(site, m):
    """Tapered plate beams that carried the wagon roads outside the trusses: a web cut to its true outline and flanges."""
    s, q = site.steel, site.solid
    w = TRESTLE["wagonway"]["floorbeam_outline_from_v_and_stringer_top"]
    shapes = {"bent": np.array(w["at_bents"], float), "span": np.array(w["elsewhere"], float), "truss": np.array([[28.95, -0.4], [28.95, -0.6], [33.3, -2.38], [34.3, -2.4], [34.3, -0.4]])}
    top = np.array(TRESTLE["wagonway"]["stringer_top"] if "stringer_top" in TRESTLE["wagonway"] else [], float)
    tu, _ = L.to_uv(top)
    line = np.array(H["approaches"]["truss_span_wagonway"]["stringer_top"], float)
    lu, _ = L.to_uv(line)
    tu, ty = np.r_[lu[:-1], tu], np.r_[line[:-1, 1], top[:, 1]]
    flange = [[], []]
    core = [[], []]
    for a, b in zip(m[:, :3], m[:, 3:]):
        u, va = (float(x[0]) for x in L.to_uv(a[None]))
        vb = float(L.to_uv(b[None])[1][0])
        south = va + vb < 2 * PATH_AXIS
        tip, root = (min(va, vb), max(va, vb)) if south else (max(va, vb), min(va, vb))
        ring = shapes["truss" if u < 722 else "bent" if np.min(np.abs(LEGS - u)) < 0.4 else "span"]
        k = (ring[:, 0] - ring[0, 0]) / (ring[-1, 0] - ring[0, 0])
        v = tip + (root - tip) * k
        y = np.interp(u, tu, ty) + ring[:, 1]
        p = L.uv(u, v, y)
        uv = np.stack([v - v.mean(), y - y.mean(), np.full(len(v), 9.0), np.full(len(v), 9.0)], 1)
        for side in (1, -1):
            q.raw(p + A3 * side * 0.012, A3 * side, uv, outward_fan(p, A3 * side), PLATE, "harahan_floor")
        core[0].append(L.uv(u, tip, y[0] - 0.3)), core[1].append(L.uv(u, root, y[0] - 0.3))
        for i in range(1, len(p) - 2):
            flange[0].append(p[i]), flange[1].append(p[i + 1])
    s.bars(core[0], core[1], A3, 0.25, 0.6, shape=IBEAM, paint="harahan_floor", cls=BRACE)
    s.bars(flange[0], flange[1], A3, 0.25, 0.04, paint="harahan_floor", cls=MINOR)


def bed(site, left, right, x0, x1, y, colour=BALLAST):
    """A strip of ballast; x0, x1: how far its edges lie to the right of the track, y: metres since the first tie."""
    lines = [(C, 0.0, 2.6, TIE_ROW, *ALL), (C, -0.7535, 0.12, RAIL_LINE, *ALL), (C, 0.7535, 0.12, RAIL_LINE, *ALL)]
    look = site.layouts.add(lines, colour, (C, 0, 3.7, 0))
    look = site.layouts.row(look, look.lines, 0)
    far = np.full(len(y), 9.0)  # no kerb, so no dirt along one
    site.solid.grid(np.stack([left, right], 1), np.stack([np.stack([x0, y, far, far], 1), np.stack([x1, y, far, far], 1)], 1), ASPHALT, look)


def on_ground(site, line, a, b, beside=None):
    """A track on the ground between two places along the bridge: a bed of stones with ties in it. From afar the ties and
    rails are drawn into the bed. beside: the other track of a pair, with which it shares the space between them."""
    u, _ = L.to_uv(line)
    s = L.along(line[:, None])
    s0, s1 = (float(np.interp(x, u, s)) for x in (a, b))
    ties(site, line, s0, s1, step=TIE, length=2.6, thick=0.2, y=-0.165, ladder=False, paint="tie_dusty")
    k = (s >= s0 - 0.1) & (s <= s1 + 0.1)
    p, n, y = line[k], L.right_of(L.directions(line))[k], s[k] - s0
    edge = lambda d, low: (p + n * d - UP * low, np.full(len(p), float(d)))
    z = [edge(-2.9, 0.75), edge(-1.8, 0.21), edge(1.8, 0.21), edge(2.9, 0.75)]
    if beside is not None:
        half = np.sum((beside[k] - p) * n, 1) / 2
        z = [*(z[:2] if half[0] > 0 else z[2:]), (p + n * half[:, None] - UP * 0.21, half)]
        z = z if half[0] > 0 else [z[2], z[0], z[1]]
    for (l, x0), (r, x1) in zip(z[:-1], z[1:]):
        bed(site, l, r, x0, x1, y)


def tracks(site):
    """Both tracks: ties on steel from the bluff to the bank in Arkansas, stones and ties on the ground beyond."""
    s = site.steel
    lines = {k: L.track("harahan_" + k)[:, 0] for k in ("south", "north")}
    end = TRESTLE["abutment"]["u"]
    for p, other in zip(lines.values(), [*lines.values()][::-1]):
        rails(site, p)
        u, _ = L.to_uv(p)
        at = lambda x: float(np.interp(x, u, L.along(p[:, None])))
        ties(site, p, at(48), at(end))
        on_ground(site, p, -60, 48, other)
        on_ground(site, p, end, u[-1], other)
    mid = (lines["south"] + lines["north"]) / 2
    u, _ = L.to_uv(mid)
    on = (u > 49) & (u < end + 5)
    fine = L.resample(np.stack([mid[on], L.right_of(L.directions(mid))[on]], 1), 4.0)
    c, n = fine[:, 0], fine[:, 1]
    u, v = L.to_uv(c)

    def strip(x0, x1, height, paint, first=-1e3, last=1e4, gap=0.015, thick=0.05, cls=MINOR, each=1):
        """Boards or panels along the floor, x0 to x1 metres to the right of the middle between the tracks, in pieces
        of `each` times four metres."""
        k = np.nonzero((u >= first) & (u <= last))[0][::each]
        p = c[k] + n[k] * (x0 + x1) / 2 + UP * (height - thick / 2)
        s.bars(p[:-1] + A3 * gap, p[1:] - A3 * gap, UP, thick, x1 - x0, paint=paint, cls=cls)

    strip(-0.7, 0.7, -0.12, "floor_panel", cls=BRACE)  # panels in two rows with a seam between them
    strip(-0.009, 0.009, -0.118, "cable_cover", thick=0.004, gap=0.0, cls=CLOSE, each=4)
    strip(3.63, 4.5, -0.12, "floor_panel", cls=BRACE, each=2)
    strip(-4.5, -4.08, -0.12, "floor_strip", first=728, cls=BRACE, each=2)
    for x0, x1 in ((-4.15, -3.8), (-3.75, -3.4)):  # two cable troughs beside the ties
        strip(x0, x1, -0.05, "cable_cover", last=722, gap=0.0, thick=0.16, each=4)
    for x in (-3.385, -0.735, 0.735, 3.485):  # timbers bolted over the ties outside the rails
        strip(x - 0.1, x + 0.1, -0.09, "guard_timber", gap=0.0, thick=0.09, each=4)
    for x0, x1 in ((-3.5, -2.98), (-2.78, -1.49), (-1.28, -0.02)):  # planks level with the rails over the last pier
        strip(x0, x1, -0.02, "new_planks", 707, 724)
    # Coils of razor wire along the inner railings of the wagon roads where the trusses end
    k = np.nonzero((u[:-1] > 676) & (u[1:] < 826))[0]
    for v0 in (34.6, 44.7):
        p = c + n * (v0 - v)[:, None] + UP * 0.25
        s.bars(p[k], p[k + 1], T3, 0.03, 0.45, shape=SCREEN, pat=(DIAMONDS,) * 3, period=0.24, paint="galvanised", cls=FINE)
        s.bars(p[k], p[k + 1], UP, 0.03, 0.45, shape=SCREEN, pat=(DIAMONDS,) * 3, period=0.24, paint="galvanised", cls=FINE)
    # Along the trestle a rusty pipe, bare posts and wires stand beside the ties
    on = u > 826
    c, n, v = c[on], n[on], v[on][:, None]
    g = c + n * (34.42 - v) - UP * 0.2
    s.bars(g[:-1], g[1:], UP, 0.25, 0.25, shape=ROUND, paint="harahan_web", cls=BRACE)
    e = L.resample(np.stack([c, n], 1), 4.6)
    v = L.to_uv(e[:, 0])[1][:, None]
    for x, top in ((34.62, 1.05), (43.88, 1.05)):
        g = e[:, 0] + e[:, 1] * (x - v)
        s.bars(g - UP * 0.45, g + UP * top, A3, 0.07, 0.07, paint="harahan_floor", cls=MINOR)
        for y in (0.45, 0.98):
            s.bars(g[:-1] + UP * y, g[1:] + UP * y, UP, 0.014, 0.014, shape=ROUND, paint="rail", cls=CLOSE)
    for x in (921, 1000, 1090, 1174, 1328, 1473):  # red boxes on posts
        i = int(np.argmin(np.abs(L.to_uv(e[:, 0])[0] - x)))
        g = e[i, 0] + e[i, 1] * (34.55 - v[i])
        s.bars([g - UP * 0.4], [g + UP * 1.5], A3, 0.08, 0.08, paint="harahan_floor", cls=MINOR)
        s.bars([g + UP * 1.5], [g + UP * 2.2], A3, 0.45, 0.3, paint="red_box", cls=BRACE)


def lattice_rails(site):
    """Railings of the wagon roads of 1917 on all four edges: a channel, a double lattice, a flat bar and above them a
    pipe on short posts, held at every floorbeam."""
    s = site.steel
    paint = "harahan_floor"
    lines = (H["approaches"]["truss_span_wagonway"]["railings"], TRESTLE["wagonway"]["railings"], H["big_river_crossing"]["old_railings"])
    for part in (r for group in lines for r in group):
        p = np.array(part["top_rail"], float)
        a, b = cut(p[:-1], p[1:], 4.8768 * 4)
        s.bars(a - UP * 0.595, b - UP * 0.595, T3, 0.05, 0.75, shape=SCREEN, pat=(DIAMONDS,) * 3, period=0.42, paint=paint, cls=BRACE)
        s.bars(a - UP * 1.05, b - UP * 1.05, T3, 0.07, 0.16, paint=paint, cls=BRACE)
        s.bars(a - UP * 0.205, b - UP * 0.205, UP, 0.03, 0.09, paint=paint, cls=FINE)
        s.bars(a - UP * 0.045, b - UP * 0.045, UP, 0.09, 0.09, shape=ROUND, paint=paint, cls=MINOR)
        a, b = cut(p[:-1], p[1:], 4.8768)
        s.bars(a - UP * 1.5, a - UP * 0.02, A3, 0.09, 0.12, paint=paint, cls=FINE)
        m = (a + b) / 2
        s.bars(m - UP * 0.2, m - UP * 0.02, A3, 0.05, 0.05, paint=paint, cls=CLOSE)


def horizontal(solid, struts, outline_, start, lift, paint):
    """Flat gussets at both ends of the struts, on top."""
    for m in struts:
        a, b = m[:3], m[3:]
        f = unit(b - a)
        x = np.cross(UP, f)
        for o, d in ((a, f), (b, -f)):
            ring_ = [o + d * (start + v) + x * u + UP * (0.42 + lift) for u, v in outline_]
            solid.raw(np.array(ring_), UP, [[p[0], p[1], 1.0, 0.8] for p in outline_], outward_fan(ring_, UP), PLATE, paint)


# --- Frisco ------------------------------------------------------------------------------------------------------

F = L.S["frisco"]


# Half a floor beam of the Frisco, from the middle outwards: metres across the bridge and height of its upper and its lower
# edge. Sight lines through the edges of three beams in a photograph from the river (January to March 2023) agree within
# 5 cm, and the lidar finds the raised ends at the same height.
BEAM_TOP = [(0, 34.52), (2.5, 34.6), (3.0, 34.8), (3.6, 35.07), (4.2, 35.26), (4.95, 35.29)]
BEAM_FOOT = [(0, 33.33), (2.2, 33.33), (4.95, 34.27)]


def floor_beams(site, at, paint):
    """They hang between the trusses with their ends drawn up, so the track lies low. at: places along the bridge."""
    import shapely

    s = site.steel
    whole = lambda half: [(-x, y) for x, y in half[:0:-1]] + list(half)
    top, foot = whole(BEAM_TOP), whole(BEAM_FOOT)
    web = shapely.Polygon(foot + top[::-1])
    for u in at:
        o = L.uv(u, -21.84, 0)
        point = lambda q: o + T3 * q[0] + UP * q[1]
        framework(site.solid, o, T3, UP, web, A3, paint, half=0.025, faces=(1,))
        for line, side in ((top, 1), (foot, -1)):
            for a, b in zip(line[:-1], line[1:]):
                a, b = point(a), point(b)
                n = unit(np.cross(A3, b - a))
                s.bars([a - n * 0.016 * side * np.sign(n[1])], [b - n * 0.016 * side * np.sign(n[1])], n, 0.032, 0.36, pat=(PLAIN, PLAIN, PLAIN), paint=paint, cls=FINE)
        # What is left of it from afar, hidden inside the plate
        for a, b, d in (((-2.3, 33.94), (2.3, 33.94), 1.1), ((2.2, 33.9), (4.9, 34.77), 0.96), ((-2.2, 33.9), (-4.9, 34.77), 0.96)):
            s.bars([point(a)], [point(b)], A3, 0.03, d, paint=paint, cls=BRACE)
    # A light strut from chord to chord just below each
    s.bars(*seg(at, -26.39, 33.2, at, -17.29, 33.2), UP, 0.15, 0.3, shape=OPEN, pat=(PLAIN, ZIGZAG, ZIGZAG), period=0.4, paint=paint, cls=FINE)


def frisco(site):
    s, q = site.steel, site.solid
    P, C_ = "frisco", "frisco_chord"
    boxy = dict(shape=OPEN, pat=(RIVETED, RIVETED, LATTICE), paint=P, cls=MAIN)
    laced = dict(shape=OPEN, pat=(RIVETED, LATTICE, LATTICE), paint=P, cls=MAIN)
    pair = dict(shape=OPEN, pat=(RIVETED, ZIGZAG, ZIGZAG), paint=P, cls=MAIN, period=0.45)
    # Lidar points spread across a member show two packs of bars in every tie, a chain almost without gaps over the piers,
    # and posts as wide as the chords
    bar = dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint=P, cls=MAIN, period=0.06)
    rod = dict(shape=ROUND, paint=P, cls=BRACE)
    table = {
        # The survey took the lower chords of the hung spans for eyebars. Seen from the river they are the same laced box
        # as elsewhere, and the lidar finds their tops 0.4 m above the pins; one survey alone gives a little over a metre
        "top_eyebar": dict(bar, w=1.36, period=0.26, paint=C_), "bottom_chord": dict(laced, w=1.04), "bottom_chord_s": dict(laced, w=1.04, d=0.8), "diag_tie": dict(bar, w=1.05, period=2.22), "diag_comp": dict(laced, w=0.64),
        "post": dict(pair, w=0.95), "hanger": dict(bar, w=0.5, period=2.06), "end_post": dict(boxy, shape=BOX, pat=(RIVETED,) * 3), "wide_end_posts": dict(boxy, pat=(RIVETED, GROOVE, LATTICE), period=2.5), "suspender": bar,
        "top_chord_s": dict(shape=OPEN, pat=(RIVETED, SLOT, LATTICE), paint=C_, cls=MAIN), "diag_s": dict(laced, w=0.62), "top_chord": dict(boxy, paint=C_), "diag_c": laced, "pier_post": dict(shape=BOX, pat=(RIVETED,) * 3, paint=P, cls=MAIN),
        "link": dict(paint=P, cls=MAIN), "mid_strut": dict(pair, w=0.95),
        "top_struts": dict(shape=OPEN, pat=(LATTICE,) * 3, paint=P, cls=BRACE), "frame_struts": dict(shape=OPEN, pat=(LATTICE,) * 3, paint=P, cls=BRACE),
        "top_laterals": rod, "bottom_laterals": rod,
        "lattice_frames": dict(paint=P, cls=BRACE), "west_end_portal": dict(paint=P, cls=MAIN),
        "east_end_portal": dict(paint="frisco_pale", cls=MAIN, pat=(RIVETED, PLAIN, PLAIN)),
        "viaduct_girders": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint="weathering", cls=MAIN, period=2.2),
        "viaduct_girders_mid": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint="weathering", cls=MAIN, period=2.2),
        "viaduct_girders_long": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint="weathering", cls=MAIN, period=3.0),
        "east_approach_girders": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=P, cls=MAIN, period=1.4),
        "east_approach_columns": dict(shape=IBEAM, pat=(RIVETED, PLAIN, PLAIN), paint=P, cls=MAIN), "east_approach_braces": dict(paint=P, cls=BRACE),
        "east_approach_beams": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=P, cls=MAIN, period=1.2),
    }
    inner = lambda name, mid: name.startswith("viaduct_girders") & (np.abs(L.to_uv(mid)[1] + 21.93) < 1.0)
    # The first diagonal at the Arkansas end has been renewed in both trusses and is still pale
    sort = []
    for g in F["members"]:
        if g["name"] == "diag_s":
            m = np.array(g["members"], float)
            mid = (m[:, :3] + m[:, 3:]) / 2
            u, _ = L.to_uv(mid)
            new = (u > 691) & (u < 709) & (np.abs(mid[:, 1] - 50.7 + (u - 691.4)) < 1.0) & ((m[:, 4] - m[:, 1]) * (L.to_uv(m[:, 3:])[0] - L.to_uv(m[:, :3])[0]) < 0)
            sort += [{**g, "members": m[~new].tolist()}, {**g, "name": "diag_new", "members": m[new].tolist()}]
        else:
            sort.append(g)
    table["diag_new"] = dict(table["diag_s"], paint="frisco_pale")
    groups(site, {**F, "members": sort}, table, {"t": T3, "x": A3, "h": UP}, skip=("portal_knees", "floorbeams"), under=inner)
    for p in (v for v in F["portal_plates"].values() if isinstance(v, dict)):
        plate_frame(site, p, P)
    # A pin holds the members in every joint. Plates strengthen the chord around it and hardly stand out above or below
    seen = []
    for name, size, out in (("bottom_chord", (1.5, 0.78), 0.52), ("bottom_chord_s", (1.5, 0.8), 0.52), ("top_chord", (1.4, 0.84), 0.457), ("top_chord_s", (1.4, 0.7), 0.457), ("top_eyebar", (0.62, 0.42), 0.45)):
        m = np.concatenate([np.array(g["members"], float) for g in F["members"] if g["name"] == name])
        for p in joints(m[:, :3], m[:, 3:]):
            if seen and np.min(np.linalg.norm(np.array(seen) - p, axis=1)) < 0.6:
                continue
            seen.append(p)
            for side in (1, -1):
                plate(q, p + T3 * side * out, A3, UP, size, PLATE, P, T3 * side, cut=0.293 if size[0] < 1 else 0.12)
            s.bars([p - T3 * (out + 0.13)], [p + T3 * (out + 0.13)], UP, 0.2, 0.2, shape=ROUND, paint=P, cls=FINE)
    struts = np.array(next(g for g in F["members"] if g["name"] == "top_struts")["members"], float)
    horizontal(q, struts, [[-0.95, 0], [-0.35, 0.62], [0.35, 0.62], [0.95, 0]], 0.45, 0.0, "harahan_plate")
    # Track: stringers from beam to beam, open ties, walkway boards beside them, thin handrails
    fb = np.array(next(g for g in F["members"] if g["name"] == "floorbeams")["members"], float)
    u, _ = L.to_uv((fb[:, :3] + fb[:, 3:]) / 2)
    u = np.sort(u)
    floor_beams(site, u, P)
    for v in (-23.1, -20.58):
        s.bars(*seg(u[:-1], v, 34.0, u[1:], v, 34.0), T3, 0.3, 1.04, shape=IBEAM, pat=(WEB, PLAIN, PLAIN), period=1.2, paint=P, cls=BRACE)
    line = L.track("frisco")[:, 0]
    rails(site, line)
    lu, _ = L.to_uv(line)
    at = lambda x: float(np.interp(x, lu, L.along(line[:, None])))
    first, last = F["viaduct_2017"]["spans"][0]["from_u"], F["viaduct_2017"]["spans"][-1]["to_u"]
    ties(site, line, at(12), at(first), length=3.1)
    on_ground(site, line, -60, 12)
    ties(site, line, at(first), at(last), step=TIE, length=2.6, thick=0.2, y=-0.165, ladder=False, paint="tie_dusty")
    on_ground(site, line, last, lu[-1])
    # The floor beside the track, from sections through the lidar points and photographs from above: brown planks on the
    # approach, grey panels on the trusses, a timber along the ends of the ties, handrails outside
    e = np.r_[12.0, 25.0, u]
    yy, vv = np.interp(e, lu, line[:, 1]), np.interp(e, lu, L.to_uv(line)[1])
    def strip(i, j, x0, x1, height, paint, cls, thick=0.05):
        a, b = np.arange(i, j), np.arange(i, j) + 1
        s.bars(*seg(e[a] + 0.01, vv[a] + (x0 + x1) / 2, yy[a] + height - thick / 2, e[b] - 0.01, vv[b] + (x0 + x1) / 2, yy[b] + height - thick / 2), UP, thick, x1 - x0, paint=paint, cls=cls)
    end = len(e) - 1
    for side in (1, -1):
        out = 2.76 if side > 0 else 2.96
        strip(0, 2, *sorted((side * 1.58, side * 2.0)), -0.12, "old_boards", BRACE)
        strip(0, 2, *sorted((side * 2.0, side * 2.92)), -0.10, "brown_planks", BRACE)
        strip(2, end, *sorted((side * 1.90, side * out)), -0.095, "grey_panels", BRACE)
        strip(2, end, *sorted((side * 1.57, side * 1.85)), -0.09, "guard_timber", FINE, 0.12)
        # Three timbers a panel carry them and the posts of the handrail
        c = np.concatenate([u[:-1] + (u[1:] - u[:-1]) * k / 4 for k in (1, 2, 3)])
        cv, cy = np.interp(c, e, vv), np.interp(c, e, yy) - 0.25
        s.bars(*seg(c, cv + side * 1.45, cy, c, cv + side * (out + 0.14), cy), UP, 0.2, 0.2, paint="guard_timber", cls=FINE)
        s.bars(*seg(e[:-1], vv[:-1] + side * (out + 0.1), yy[:-1] + 0.5, e[1:], vv[1:] + side * (out + 0.1), yy[1:] + 0.5), T3, 0.04, 1.1, shape=SCREEN, pat=(POSTS,) * 3, period=2.15, paint=P, cls=MINOR)
    viaduct(site, line)
    signals(site)
    for p in F["east_approach"]["parts"]:
        ashlar, steel = "ashlar" in p.get("material", ""), "steel" in p["part"]
        low = 0 if steel else 1.2
        block(q, p["X"], p["Z"], p["y0"] - low, p["y1"], p["size_along"] / 2, p["size_across"] / 2, "ashlar" if ashlar else P if steel else "cap_concrete", ax=(A3[0], A3[2]), mat=STONE if ashlar else PAINTED if steel else CONCRETE, course=0.45)
    for r in F["east_approach"]["block_railings"]:
        p = np.array(r["points"], float) - UP * r["height_m"] / 2
        s.bars(p[:-1], p[1:], np.cross(unit(p[1:] - p[:-1]), UP), 0.05, r["height_m"], shape=SCREEN, pat=(POSTS,) * 3, period=2.0, paint="harahan_floor", cls=MINOR)
    for u in (106.33, 347.25, 536.55, 725.85):
        for v in (-26.39, -17.29):
            bell(site, u, v, 30.53, 32.35, 2.12, 0.85)
        # Between them a post with two braces keeps the floor from swaying
        if u < 700:
            for a, b in (((-21.84, 30.5), (-21.84, 33.3)), ((-23.4, 30.5), (-21.84, 32.6)), ((-20.28, 30.5), (-21.84, 32.6))):
                s.bars(*seg(u, a[0], a[1], u, b[0], b[1]), A3, 0.3, 0.3, paint="cast_shoe", cls=BRACE)
            s.bars(*seg(u, -26.4, 33.0, u, -17.3, 33.0), A3, 0.5, 0.7, paint=P, cls=BRACE)
    for i, p in enumerate(F["piers"]):
        # The deck span that rested in the fourth pier was taken down with the old viaduct
        stone_pier(site, p, "frisco", niches=[[v, 0.64, 20.4, 24.1, 1.0] for v in (3.55, -3.55)] if i == 3 else None)
    for sign in ("red", "green"):
        for x in F["lights"]["navigation"][sign]:
            site.light(sign, x, 0, 1)


def signals(site):
    """At the end of the open deck on the bluff: the signal for trains toward Arkansas, dark while no train is near, and
    two lattice masts with cameras. Placed through a photograph of 2023; one mast is in the lidar points of 2017 too."""
    s, q = site.steel, site.solid
    u, v, foot = -4.64, -26.1, 34.6
    s.bars(*seg(u, v, foot, u, v, foot + 5.6), A3, 0.12, 0.12, shape=ROUND, paint="signal_grey", cls=BRACE)
    s.bars(*seg(u + 0.32, v, foot + 0.4, u + 0.32, v, foot + 4.6), A3, 0.42, 0.04, shape=SCREEN, pat=(PICKETS,) * 3, period=0.3, paint="signal_grey", cls=MINOR)
    q.box(L.uv(u, v, foot + 0.35), A3 * 0.3, UP * 0.55, T3 * 0.3, PAINTED, "silver")
    for y, n in ((4.98, 3), (3.5, 3)):  # two heads, three lamps each, on black targets that face the city
        o = L.uv(u - 0.2, v, foot + y)
        ring = np.array([o - T3 * np.sin(t) * 0.32 + UP * (np.cos(t) * 0.32 + (0.34 if np.cos(t) > 0 else -0.34)) for t in np.linspace(0, 2 * np.pi, 16, endpoint=False) + 0.2])
        q.prism(ring + A3 * 0.03, ring, PAINTED, "signal_black", bottom=True)
        for k in range(n):
            c = o + UP * (0.36 - 0.36 * k) - A3 * 0.12
            s.bars([c], [c + A3 * 0.3], UP, 0.22, 0.22, shape=ROUND, paint="signal_black", cls=CLOSE)
        q.box(o + A3 * 0.17, A3 * 0.14, UP * 0.5, T3 * 0.14, PAINTED, "signal_black")
    for u, v, h in ((5.96, -27.76, 9.1), (5.63, -15.25, 9.0)):
        s.bars(*seg(u, v, foot, u, v, foot + h), A3, 0.32, 0.32, shape=OPEN, pat=(ZIGZAG,) * 3, period=0.36, paint="silver", cls=BRACE)
        q.box(L.uv(u, v, foot + 0.9), A3 * 0.24, UP * 0.4, T3 * 0.2, PAINTED, "silver")
        for t, y in ((0.5, 0.05), (2.6, -0.1), (4.4, 0.12)):  # cameras toward the track, the river and the street
            d = A3 * np.cos(t) + T3 * np.sin(t)
            c = L.uv(u, v, foot + h + y) + d * 0.32
            q.box(c, d * 0.2, UP * 0.07, np.cross(d, UP) * 0.07, PAINTED, "mast_white")
            s.bars([L.uv(u, v, foot + h + y - 0.14)], [c - UP * 0.1], UP, 0.05, 0.05, paint="silver", cls=FINE)


def viaduct(site, line):
    """The western approach of 2016 and 2017, span by span: concrete decks on the four long spans that were rolled in,
    steel ballast pans on the others."""
    s, q = site.steel, site.solid
    V = F["viaduct_2017"]
    v0, v1 = V["deck"]["edges_v"]
    mid, half = (v0 + v1) / 2, (v1 - v0) / 2
    lu, lv = L.to_uv(line)
    edge = lambda u, v: L.uv(u, v, np.interp(u, lu, line[:, 1]) - 0.12)
    # On the long spans two broad strips of concrete leave less than four metres for the stones (photo of 2023)
    broad, narrow = (-23.65 - mid, -19.9 - mid), (-half + 0.25, half - 0.25)
    rims = lambda a, b: [[-half, 0], [a, 0], [a, -0.09], [b, -0.09], [b, 0], [half, 0]]
    s0 = L.along(line[:, None])
    first = np.interp(V["spans"][0]["from_u"], lu, s0)
    lip = [[half, -0.10], [half - 0.65, -0.25], [half - 0.65, -0.45]]
    pan = [[half, -0.38], [half - 0.5, -0.45]]
    for x in V["spans"]:
        long = x["girder"].endswith("long")
        u = np.linspace(x["from_u"] + 0.04, x["to_u"] - 0.04, max(2, int(x["bay_m"] / 13)))
        k = edge(u, mid)
        r = L.right_of(L.directions(k))
        side = lip if long else pan
        l, h = broad if long else narrow
        ring_ = [*[[-a, b] for a, b in side[::-1]], *rims(l, h), *side]
        ring_.append(ring_[0])
        n = len(side)
        rim, body = ("viaduct_concrete", CONCRETE) if long else ("weathering", PAINTED)
        mats = [body] * (len(ring_) - 1)
        paint = [rim] * len(mats)
        mats[n + 2] = None  # the stones between the rims
        w = u.copy()
        w[[0, -1]] = x["from_u"], x["to_u"]
        c = np.interp(w, lu, lv)
        bed(site, edge(w, mid + l) - UP * 0.09, edge(w, mid + h) - UP * 0.09, mid + l - c, mid + h - c, np.interp(w, lu, s0) - first, DARK_STONES)
        if long:
            paint[-1] = "deck_under"
        q.sweep(k, r, ring_, mats, paint)
        if long:  # drain pipes held off the girders
            for a in np.arange(x["from_u"] + 5.3, x["to_u"] - 3, 10.6):
                for v, w in ((v0 + 0.3, v0 + 1.3), (v1 - 0.3, v1 - 1.3)):  # below the overhang, two arms to the web
                    p = edge(a, v)
                    s.bars([p - UP * 0.8], [p - UP * 4.4], T3, 0.2, 0.2, shape=ROUND, paint="drain", cls=MINOR)
                    for y in (1.5, 3.3):
                        s.bars([p - UP * y], [edge(a, w) - UP * y], UP, 0.09, 0.09, paint="weathering", cls=FINE)
    u = np.r_[np.arange(V["spans"][0]["from_u"], V["spans"][-1]["to_u"], 19.3), V["spans"][-1]["to_u"]]
    for v in (v0 + 0.06, v1 - 0.06):
        p = edge(u, v) + UP * 0.435
        s.bars(p[:-1], p[1:], T3, 0.04, 0.87, shape=SCREEN, pat=(POSTS,) * 3, period=1.93, paint="galvanised", cls=MINOR)
    for b in V["bents"]:
        bent_parts(site, b, "viaduct_column", -A3, cap="viaduct_column")
        caps = [p for p in b["parts"] if "cap" in p["part"]]
        if caps:  # caged ladder from the deck down to the cap
            p = edge(b["u"] + 0.9, v0 - 0.38)
            s.bars([p - UP * 0.1 + UP * 0.9], [np.array([p[0], caps[0]["y1"], p[2]])], T3, 0.7, 0.7, shape=OPEN, pat=(BATTENS,) * 3, period=0.6, paint="galvanised", cls=FINE)


def layers(rec, first):
    """What lies on what. The app paints thin bars over each other from far to near, by the distance of their middles, and
    that does not tell whether a rail lies on the ties or below them. 1: below the ties, 2: stringers, 3: ties, 4 to 6:
    what lies on them, 0: all the rest of the three old bridges, 7: the bridges further north."""
    a = unit(rec["p1"] - rec["p0"])
    high = np.abs(rec["n"][:, 1]) * rec["w"] / 2 + np.abs(np.cross(a, rec["n"])[:, 1]) * rec["d"] / 2
    frisco_ = np.array([z[4] == "frisco" for z in first.steel.zones])[rec["zone"]]
    tops, lows = [], []
    for p in (rec["p0"], rec["p1"]):
        u, _ = L.to_uv(p)
        rail = np.zeros(len(u))
        for mine, name in ((~frisco_, "harahan_south"), (frisco_, "frisco")):
            line = L.track(name)[:, 0]
            rail[mine] = np.interp(u[mine], L.to_uv(line)[0], line[:, 1])
        tops.append(p[:, 1] + high - rail)
        lows.append(p[:, 1] - high - rail)
    top, low = np.maximum(*tops), np.minimum(*lows)
    flat = np.abs(a[:, 1]) < 0.1
    long = flat & (np.abs(a @ A3) > 0.95) & (np.linalg.norm(rec["p1"] - rec["p0"], axis=1) > 3)
    on = flat & (low > -0.45) & (top <= 0.12)
    out = np.where(top <= -0.3, np.where(long, 2, 1), np.where(on, np.where(top < -0.14, 4, np.where(top < -0.06, 5, 6)), 0))
    out[np.isin(rec["paint"], [first.paints["tie"], first.paints["tie_dusty"]])] = 3
    out[(rec["p0"] + rec["p1"])[:, 2] / 2 < 600] = 7
    return out


def build(site):
    paints(site.paints)
    for v, make, channel in ((39.1, harahan, RAIL_CHANNEL), (47.8, walk.crossing, NO_CHANNEL), (-21.8, frisco, RAIL_CHANNEL)):
        site.steel.zone(L.uv(0, v, 0), A3, T3, make.__name__, channel)
        site.solid.channel = channel
        make(site)
