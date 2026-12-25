"""The three bridges below the bluff: Harahan (1916) with Big River Crossing, Frisco (1892), Memphis & Arkansas (1949)."""
import numpy as np

from . import lines as L
from . import walk
from .kit import *
from .roads import *
from .site import *

A3, T3 = np.array(L.AXIS, float), np.array(L.SIDE, float)
GAUGE = 1.435
BALLAST = (0.148, 0.123, 0.107, -1.0)  # stones on the bluff, from the aerial photo of June 2025; no traffic
DARK_STONES = (0.070, 0.056, 0.046, -1.0)  # on the viaduct of the Frisco, against its concrete in a photo of 2023
TIE = 0.495  # metres from tie to tie on the ground, as on the tracks that go on from here


def seg(u0, v0, y0, u1, v1, y1):
    return L.uv(u0, v0, y0), L.uv(u1, v1, y1)


def paints(p):
    p.add("harahan", [112, 90, 83], rough=0.78, rust=0.66, chalk=0.25)
    p.add("harahan_plate", [116, 89, 80], rough=0.8, rust=0.6, chalk=0.2)
    p.add("harahan_floor", [83, 63, 53], rough=0.85, rust=0.85, chalk=0.05)
    p.add("harahan_web", [104, 88, 82], rough=0.8, rust=0.75, chalk=0.25)
    p.add("eyebar_grey", [104, 108, 114], rough=0.78, rust=0.4, chalk=0.4)
    p.add("red_box", [170, 34, 34], rough=0.6, rust=0.1)
    p.add("mast_red", [196, 74, 44], rough=0.6, rust=0.05)
    p.add("mast_white", [214, 214, 210], rough=0.6, rust=0.05)
    p.add("ashlar", [150, 140, 122], rough=0.95)
    p.add("frisco", [92, 68, 60], rough=0.8, rust=0.7, chalk=0.2)
    p.add("frisco_pale", [130, 122, 115], rough=0.85, rust=0.35, chalk=0.6)
    p.add("weathering", [110, 58, 42], rough=0.85, rust=0.9)
    p.add("silver", [188, 192, 192], rough=0.5, metal=0.0, rust=0.28, chalk=0.35)
    p.add("limestone", [180, 167, 144], rough=0.93, rust=0.0)
    p.add("limestone_pale", [186, 175, 154], rough=0.93, rust=0.0)
    p.add("granite", [177, 163, 136], rough=0.93, rust=1.0)
    p.add("granite_pale", [184, 172, 149], rough=0.93, rust=0.4)
    p.add("coping_brown", [96, 68, 55], rough=0.9, rust=0.4)
    p.add("coping_grey", [116, 108, 98], rough=0.9, rust=0.0)
    p.add("shoe", [150, 128, 114], rough=0.85, rust=0.5, chalk=0.6)
    p.add("viaduct_concrete", [185, 172, 149], rough=0.9)
    p.add("rail", [80, 63, 53], rough=0.85, rust=0.0)
    p.add("rail_top", [188, 184, 179], rough=0.34, metal=0.6, rust=0.0)
    p.add("tie", [84, 77, 69], rough=0.92, rust=0.0)
    p.add("cast_shoe", [56, 48, 44], rough=0.8, rust=0.5, chalk=0.1)
    p.add("old_boards", [92, 86, 79], rough=0.92, rust=0.0, chalk=0.0)
    p.add("silver_shoe", [150, 148, 142], rough=0.7, rust=0.6, chalk=0.2)
    p.add("aluminium", [164, 167, 168], rough=0.55, rust=0.0)
    p.add("canopy", [182, 184, 188], rough=0.4, metal=0.55, rust=0.05)
    p.add("frame", [118, 122, 124], rough=0.55, metal=0.4, rust=0.12)
    p.add("canvas", [226, 226, 222], rough=0.8)
    p.add("asphalt_deck", [96, 94, 92], rough=0.9)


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
# turned the long sides of the two old bridges red; under the trusses of the youngest one the stone is black with soot.
STONES = {
    "harahan": {"paint": "granite", "coping": "coping_brown", "course": 0.95, "belt": 1.1, "trusses": 0.0},
    "frisco": {"paint": "granite", "coping": "coping_brown", "course": 0.61, "belt": 0.0, "trusses": 0.0},
    "i55": {"paint": "limestone", "coping": "coping_grey", "course": 0.9, "belt": 1.4, "trusses": 8.9},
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
            stain = -(0.16 + 0.84 * np.exp(-(((x - under) / 1.9) ** 2)))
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
            shaft(wide(0.14, y1), wide(0.14, y1 + 0.42), mat=CONCRETE, colour=paint + "_pale", bottom=True, top=False)
            shaft(wide(0.14, y1 + 0.42), wide(0.30, y1 + 0.55), mat=CONCRETE, colour=paint + "_pale", top=False)
            shaft(wide(0.36, y1 + 0.55), wide(0.36, s["y1"]), mat=CONCRETE, colour=k["coping"], bottom=True)
        elif k["belt"]:  # the lower shaft slopes up to the narrower one
            t = pier["sections"][i + 1]
            y1 = s["y1"] - 0.15
            shaft(lower, at(y1), top=False)
            shaft(at(y1), [t["shape"], t["L0"], t["W0"], y1 + k["belt"]], mat=CONCRETE, colour=paint + "_pale", top=False)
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
    """Rungs up both noses of a pier, from the belt to a man's height above the coping."""
    s = pier["sections"][-1]
    ax = np.array(pier["long_axis_app"], float)
    o = np.array([pier["X"], 0, pier["Z"]], float)
    for e in (1, -1):
        a, b = o + ax * e * (s["L0"] / 2 + 0.3) + UP * (s["y0"] + 1.0), o + ax * e * (s["L1"] / 2 + 0.55) + UP * (s["y1"] + 1.1)
        site.steel.bars([a], [b], np.cross(UP, ax), 0.46, 0.04, shape=SCREEN, pat=(PICKETS,) * 3, period=0.3, paint="harahan", cls=MINOR)
        for t in (0.04, 0.32, 0.6, 0.88):
            c = a + (b - a) * t
            for side in (0.22, -0.22):
                site.steel.bars([c + np.cross(UP, ax) * side], [c + np.cross(UP, ax) * side - ax * e * 0.55], UP, 0.05, 0.05, paint="harahan", cls=CLOSE)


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


def ties(site, line, a, b, step=0.4, length=2.9, thick=0.24, y=-0.19, off=0.0, ladder=True):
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
    site.steel.bars(c - r * (length / 2 - 0.05 * j[:, None]), c + r * (length / 2 - 0.05 * (1 - j[:, None])), UP, thick, 0.229, pat=(TIMBER,) * 3, paint="tie", cls=CLOSE)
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


def harahan(site):
    s, q = site.steel, site.solid
    P, F_ = "harahan", "harahan_floor"
    laced = dict(shape=OPEN, pat=(RIVETED, LATTICE, LATTICE), paint=P, cls=MAIN)
    pair = dict(shape=OPEN, pat=(RIVETED, ZIGZAG, ZIGZAG), paint=P, cls=MAIN, period=0.7)
    frame = dict(shape=OPEN, pat=(LATTICE,) * 3, paint=P, cls=BRACE)
    angle = dict(shape=OPEN, pat=(ZIGZAG,) * 3, paint=P, cls=BRACE, period=0.6)
    batten = dict(shape=OPEN, pat=(BATTENS, PLAIN, PLAIN), paint=P, cls=BRACE, period=1.1)
    web = dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=F_, cls=BRACE, period=1.3)
    long = dict(shape=IBEAM, paint=F_, cls=BRACE, longest=25.0)
    table = {
        "top_chord_eyebars": dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint=P, cls=MAIN),
        "top_chord_suspended": dict(shape=OPEN, pat=(RIVETED, STRIPS, LATTICE), paint=P, cls=MAIN),
        "top_chord_central": dict(shape=OPEN, pat=(RIVETED, RIVETED, LATTICE), paint=P, cls=MAIN),
        "bottom_chord_central": laced, "bottom_chord_suspended": laced, "diagonal_heavy": laced, "diagonal": laced, "east_end_post": laced,
        "end_post": dict(shape=BOX, pat=(RIVETED, RIVETED, LATTICE), paint=P, cls=MAIN),
        "sub_diagonal": pair, "mid_strut": pair, "diagonal_thin": dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint=P, cls=MAIN),
        "verticals": pair, "pier_posts": laced, "top_struts": frame, "cross_struts": frame,
        "top_laterals": angle, "top_centre_struts": angle, "sway_frames": angle,
        "telegraph_racks": dict(paint=P, cls=MINOR), "west_telegraph_beam": dict(paint=P, cls=BRACE, shape=OPEN, pat=(LATTICE,) * 3),
        "deck_truss_top_chord": laced, "deck_truss_bottom_chord": dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint="eyebar_grey", cls=MAIN),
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
        s.bars(a, b, n, sec["w"], sec["d"], group=np.where(lit, NORTH, DARK), show=L.h_show(a, b), **k)
    for upper, lower in (((702.4, 50.3), (720.6, 33.5)), ((49.5, 50.0), (49.5, 33.5))):
        cross_portal(site, upper, lower)
    # Pins and plates where the members meet
    for p in H["panel_points"]:
        for v in (33.9, 44.34):
            for y, size in ((p.get("top_chord_centre"), (1.9, 1.5)), (p.get("bottom_chord_centre"), (2.0, 1.7))):
                if y is None:
                    continue
                c = L.uv(p["u"], v, y)
                q.show = round(1 + 254 * float(np.clip((y - 34) / 30, 0, 1))) if v > 39 else 0
                for side in (1, -1):
                    plate(q, c + T3 * side * 0.86, A3, UP, size, PLATE, "harahan_plate" if side * (v - 39) > 0 else P, T3 * side, cut=0.3)
    q.show = 0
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
        block(q, x, z, min(w["ground_Y"], sample_ground(site.ground, x, z)) - 0.8, y, w["base_size_m"] / 2, w["base_size_m"] / 2, "limestone_pale", ax=(A3[0], A3[2]), a1=w["top_size_m"] / 2, b1=w["top_size_m"] / 2, bottom=False)
    bent_parts(site, {"parts": TRESTLE["abutment"]["parts"]}, "cap_concrete", A3)
    # The truss end rests on a seat cut into the bluff
    c = L.uv(47.6, 39.1, 0)
    block(q, c[0], c[2], 27.5, 32.9, 1.5, 7.4, "limestone", ax=(A3[0], A3[2]), mat=STONE)
    for sign in ("red", "green"):
        for x in H["lights"]["navigation"][sign]:
            site.light(sign, x, 0, 1)
    for x in H["lights"]["portal_lamps"]["positions"]:
        x = np.array(x, float)
        s.bars([x], [x + UP * 1.2], A3, 0.05, 0.05, paint="lamp_head", cls=FINE)
        s.bars([x - A3 * 0.3], [x + A3 * 0.3], UP, 0.12, 0.25, paint="lamp_head", cls=FINE)
        site.light("path", x - UP * 0.1)
        site.lamps.append([*(x - UP * 0.1), 900.0])


def members(site, m, kind, sec):
    """Members of the Harahan drawn apart from their group, lit like the rest of the truss they belong to."""
    a, b = m[:, :3], m[:, 3:]
    north = np.abs((L.to_uv(a)[1] + L.to_uv(b)[1]) / 2 - 44.34) < 0.8
    site.steel.bars(a, b, T3, sec["w"], sec["d"], group=np.where(north, NORTH, DARK), show=L.h_show(a, b), **kind)


def slope(upper, lower, v):
    """Middle line of a portal, given as (u, height) at its top and foot: a point, the way down and the outward normal."""
    a, b = L.uv(upper[0], v, upper[1]), L.uv(lower[0], v, lower[1])
    down = unit(b - a)
    n = unit(np.cross(T3, down))
    return a, down, n, np.linalg.norm(b - a) / (upper[1] - lower[1])


def cross_portal(site, upper, lower):
    """End frame of the Harahan: a cross of flat plate arms with rounded corners between a strut on top and one with
    knees below, all of it in the plane of the end posts. Heights from the survey, shapes from two photographs."""
    from shapely import LineString, box, unary_union

    a, down, n, k = slope(upper, lower, 39.12)
    t = lambda y: (upper[1] - y) * k
    w = 4.75  # half the width between the middles of the posts, less half a post
    strut, under = t(43.6), t(42.65)
    arms = [LineString([(-w, 0.25), (w, strut + 0.35)]).buffer(0.42, cap_style="flat"), LineString([(w, 0.25), (-w, strut + 0.35)]).buffer(0.42, cap_style="flat")]
    sides = [box(-w - 0.1, -0.42, -w + 0.3, t(39.9)), box(w - 0.3, -0.42, w + 0.1, t(39.9))]
    s = unary_union([*arms, *sides, box(-w, -0.42, w, 0.42), box(-w, strut, w, under)])
    s = s.buffer(1.15, quad_segs=5).buffer(-1.15, quad_segs=5)
    framework(site.solid, a, T3, down, s, n, "harahan_plate")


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
    ties(site, line, s0, s1, step=TIE, length=2.6, thick=0.2, y=-0.165, ladder=False)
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
    n = L.right_of(L.directions(mid))
    u, _ = L.to_uv(mid)
    on = (u > 49) & (u < end + 5)
    g = mid[on] - UP * 0.12
    s.bars(g[:-1], g[1:], UP, 0.04, 1.35, shape=SCREEN, pat=(GRATE,) * 3, period=0.12, paint="galvanised", cls=BRACE)
    # Along the trestle light grating lies on the tie ends too; a rusty pipe, bare posts and wires stand beside it
    on = (u > 826) & (u < end + 5)
    c, n = mid[on], n[on]
    v = L.to_uv(c)[1][:, None]
    for v0, v1 in ((34.7, 35.6), (42.95, 43.8)):
        g = c + n * ((v0 + v1) / 2 - v) - UP * 0.12
        s.bars(g[:-1], g[1:], UP, 0.04, v1 - v0, shape=SCREEN, pat=(GRATE,) * 3, period=0.12, paint="galvanised", cls=BRACE)
    g = c + n * (34.42 - v) - UP * 0.2
    s.bars(g[:-1], g[1:], UP, 0.25, 0.25, shape=ROUND, paint="harahan_web", cls=BRACE)
    e = np.stack([c, n], 1)
    e = L.resample(e, 4.6)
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
    """Railings of the wagon roads: double lattice between riveted posts, a pipe on top."""
    s = site.steel
    for part in (*H["approaches"]["truss_span_wagonway"]["railings"], *TRESTLE["wagonway"]["railings"]):
        p, h = np.array(part["top_rail"], float), part["height_m"]
        a, b = cut(p[:-1], p[1:], 4.8768 * 5)
        s.bars(a - UP * h / 2, b - UP * h / 2, T3, 0.05, h, shape=SCREEN, pat=(DIAMONDS,) * 3, period=0.42, paint="harahan_floor", cls=BRACE)
        s.bars(a, b, UP, 0.09, 0.09, shape=ROUND, paint="harahan_floor", cls=MINOR)
        a, b = cut(p[:-1], p[1:], 4.8768)
        s.bars(a - UP * (h + 0.1), a, A3, 0.11, 0.11, paint="harahan_floor", cls=MINOR)
    # Old pipe railing outside the path on the trusses, as far as it still stands
    e = np.arange(49.5, 530, 11.0)
    for v, y in ((50.25, 36.3), (45.15, 36.28)):
        s.bars(*seg(e[:-1], v, y, e[1:], v, y), T3, 0.05, 1.22, shape=SCREEN, pat=(POSTS,) * 3, period=2.2, paint="harahan_floor", cls=MINOR)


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


def frisco(site):
    s, q = site.steel, site.solid
    P = "frisco"
    boxy = dict(shape=OPEN, pat=(RIVETED, RIVETED, LATTICE), paint=P, cls=MAIN)
    laced = dict(shape=OPEN, pat=(RIVETED, LATTICE, LATTICE), paint=P, cls=MAIN)
    pair = dict(shape=OPEN, pat=(RIVETED, ZIGZAG, ZIGZAG), paint=P, cls=MAIN, period=0.45)
    bar = dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint=P, cls=MAIN)
    rod = dict(shape=ROUND, paint=P, cls=BRACE)
    table = {
        "top_eyebar": bar, "bottom_chord": dict(laced), "diag_tie": bar, "diag_comp": laced,
        "post": pair, "hanger": bar, "end_post": dict(boxy, shape=BOX, pat=(RIVETED,) * 3), "suspender": bar, "bottom_chord_s": bar,
        "top_chord_s": dict(shape=OPEN, pat=(RIVETED, SLOT, LATTICE), paint=P, cls=MAIN), "diag_s": laced, "top_chord": boxy, "diag_c": laced, "pier_post": dict(shape=BOX, pat=(RIVETED,) * 3, paint=P, cls=MAIN),
        "link": dict(paint=P, cls=MAIN), "mid_strut": pair,
        "top_struts": dict(shape=OPEN, pat=(LATTICE,) * 3, paint=P, cls=BRACE), "frame_struts": dict(shape=OPEN, pat=(LATTICE,) * 3, paint=P, cls=BRACE),
        "top_laterals": rod, "bottom_laterals": rod, "floorbeams": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=P, cls=BRACE, period=1.2),
        "lattice_frames": dict(paint=P, cls=BRACE), "portal_knees": dict(paint=P, cls=MINOR), "west_end_portal": dict(paint=P, cls=MAIN),
        "east_end_portal": dict(paint="frisco_pale", cls=MAIN, pat=(RIVETED, PLAIN, PLAIN)),
        "viaduct_girders": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint="weathering", cls=MAIN, period=2.2),
        "viaduct_girders_mid": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint="weathering", cls=MAIN, period=2.2),
        "viaduct_girders_long": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint="weathering", cls=MAIN, period=3.0),
        "east_approach_girders": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=P, cls=MAIN, period=1.4),
        "east_approach_columns": dict(shape=IBEAM, pat=(RIVETED, PLAIN, PLAIN), paint=P, cls=MAIN), "east_approach_braces": dict(paint=P, cls=BRACE),
        "east_approach_beams": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=P, cls=MAIN, period=1.2),
    }
    inner = lambda name, mid: name.startswith("viaduct_girders") & (np.abs(L.to_uv(mid)[1] + 21.93) < 1.0)
    skip = ("wide_end_posts", "portal_knees")
    groups(site, F, table, {"t": T3, "x": A3, "h": UP}, skip=skip, under=inner)
    for g in F["members"]:
        m = np.array(g["members"], float)
        if g["name"] == "wide_end_posts":  # the slot in their faces lies toward the outside
            sec = F["sections"][g["section"]]
            for side in (1, -1):
                here = (L.to_uv(m[:, :3])[1] + 21.84) * side > 0
                s.bars(m[here, :3], m[here, 3:], T3 * side, sec["w"], sec["d"], shape=OPEN, pat=(RIVETED, SLOT, LATTICE), paint=P, cls=MAIN)
        elif g["name"] == "portal_knees":  # those of the western portal are part of its plates
            m = m[np.minimum(L.to_uv(m[:, :3])[0], L.to_uv(m[:, 3:])[0]) < 715]
            sec = F["sections"][g["section"]]
            s.bars(m[:, :3], m[:, 3:], A3, sec["w"], sec["d"], paint=P, cls=MINOR)
    plate_portal(site)
    seen = set()
    for g in F["members"]:  # pin plates where chords and diagonals meet
        if g["name"] in ("top_chord", "top_chord_s", "bottom_chord", "bottom_chord_s", "top_eyebar"):
            for m in np.array(g["members"], float):
                for p in (m[:3], m[3:]):
                    key = tuple(np.round(p, 0))
                    if key in seen:
                        continue
                    seen.add(key)
                    for side in (1, -1):
                        plate(q, p + T3 * side * 0.5, A3, UP, (1.5, 1.25), PLATE, P, T3 * side, cut=0.34)
    struts = np.array(next(g for g in F["members"] if g["name"] == "top_struts")["members"], float)
    horizontal(q, struts, [[-0.95, 0], [-0.35, 0.62], [0.35, 0.62], [0.95, 0]], 0.45, 0.0, "harahan_plate")
    # Track: stringers from beam to beam, open ties, walkway boards beside them, thin handrails
    fb = np.array(next(g for g in F["members"] if g["name"] == "floorbeams")["members"], float)
    u, _ = L.to_uv((fb[:, :3] + fb[:, 3:]) / 2)
    u = np.sort(u)
    for v in (-22.5, -20.9):
        s.bars(*seg(u[:-1], v, 33.85, u[1:], v, 33.85), T3, 0.3, 1.0, shape=IBEAM, pat=(WEB, PLAIN, PLAIN), period=1.2, paint=P, cls=BRACE)
    line = L.track("frisco")[:, 0]
    rails(site, line)
    lu, _ = L.to_uv(line)
    at = lambda x: float(np.interp(x, lu, L.along(line[:, None])))
    first, last = F["viaduct_2017"]["spans"][0]["from_u"], F["viaduct_2017"]["spans"][-1]["to_u"]
    ties(site, line, at(12), at(first), length=3.1)
    on_ground(site, line, -60, 12)
    ties(site, line, at(first), at(last), step=TIE, length=2.6, thick=0.2, y=-0.165, ladder=False)
    on_ground(site, line, last, lu[-1])
    e = np.r_[12.0, 25.0, np.arange(37.5, 728, 12.3)]
    yy = np.interp(e, lu, line[:, 1])
    for v, w in ((-24.2, 1.4), (-19.2, 0.9)):  # weathered boards, a wide walk downstream and a narrow one upstream
        s.bars(*seg(e[:-1], v, yy[:-1] - 0.16, e[1:], v, yy[1:] - 0.16), UP, 0.05, w, shape=SCREEN, pat=(GRATE,) * 3, period=0.12, paint="old_boards", cls=BRACE)
    for v in (-24.9, -18.6):
        s.bars(*seg(e[:-1], v, yy[:-1] + 0.5, e[1:], v, yy[1:] + 0.5), T3, 0.04, 1.1, shape=SCREEN, pat=(POSTS,) * 3, period=2.4, paint=P, cls=MINOR)
    viaduct(site, line)
    for p in F["east_approach"]["parts"]:
        ashlar, steel = "ashlar" in p.get("material", ""), "steel" in p["part"]
        low = 0 if steel else 1.2
        block(q, p["X"], p["Z"], p["y0"] - low, p["y1"], p["size_along"] / 2, p["size_across"] / 2, "ashlar" if ashlar else P if steel else "cap_concrete", ax=(A3[0], A3[2]), mat=STONE if ashlar else PAINTED if steel else CONCRETE, course=0.45)
    for r in F["east_approach"]["block_railings"]:
        p = np.array(r["points"], float) - UP * r["height_m"] / 2
        s.bars(p[:-1], p[1:], np.cross(unit(p[1:] - p[:-1]), UP), 0.05, r["height_m"], shape=SCREEN, pat=(POSTS,) * 3, period=2.0, paint="harahan_floor", cls=MINOR)
    for u in (106.33, 347.25, 536.55, 725.85):
        for v in (-26.39, -17.29):
            shoe(site, u, v, 30.53, 33.12, (3.2, 3.2), (1.7, 2.1), ribs=7)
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


def plate_portal(site):
    """Western end frame of the Frisco: webs along both posts, joined on top and by an arched strut, with a lattice of
    flat bars in the opening between them."""
    from shapely import Polygon, box, unary_union

    a, down, n, k = slope((708.6, 50.6), (725.85, 33.53), -21.84)
    t = lambda y: (50.6 - y) * k
    foot = t(35.2)
    webs = [Polygon([(e * 4.5, -0.3), (e * 3.05, -0.3), (e * 3.05, t(40.2)), (e * 3.55, foot), (e * 4.5, foot)]) for e in (1, -1)]
    s = unary_union([*webs, box(-3.2, -0.3, 3.2, 0.25), box(-3.2, t(42.0), 3.2, t(41.45)), Polygon([(-3.1, t(42.0)), (3.1, t(42.0)), (3.1, t(40.0)), (2.4, t(41.0)), (1.5, t(41.45)), (-1.5, t(41.45)), (-2.4, t(41.0)), (-3.1, t(40.0))])])
    s = s.buffer(0.5, quad_segs=4).buffer(-0.5, quad_segs=4)
    framework(site.solid, a, T3, down, s, n, "frisco", half=0.12)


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
    broad, narrow = (-23.05 - mid, -19.5 - mid), (-half + 0.25, half - 0.25)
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
                for v, w in ((v0 - 0.3, v0 + 0.95), (v1 + 0.3, v1 - 0.95)):
                    p = edge(a, v)
                    s.bars([p - UP * 0.8], [p - UP * 4.4], T3, 0.2, 0.2, shape=ROUND, paint="drain", cls=MINOR)
                    for y in (1.3, 3.2):
                        s.bars([p - UP * y], [edge(a, w) - UP * y], UP, 0.06, 0.06, paint="galvanised", cls=CLOSE)
    u = np.r_[np.arange(V["spans"][0]["from_u"], V["spans"][-1]["to_u"], 19.3), V["spans"][-1]["to_u"]]
    for v in (v0 + 0.06, v1 - 0.06):
        p = edge(u, v) + UP * 0.435
        s.bars(p[:-1], p[1:], T3, 0.04, 0.87, shape=SCREEN, pat=(POSTS,) * 3, period=1.93, paint="galvanised", cls=MINOR)
    for b in V["bents"]:
        bent_parts(site, b, "viaduct_concrete", -A3, cap="viaduct_concrete")
        caps = [p for p in b["parts"] if "cap" in p["part"]]
        if caps:  # caged ladder from the deck down to the cap
            p = edge(b["u"] + 0.9, v0 - 0.38)
            s.bars([p - UP * 0.1 + UP * 0.9], [np.array([p[0], caps[0]["y1"], p[2]])], T3, 0.7, 0.7, shape=OPEN, pat=(BATTENS,) * 3, period=0.6, paint="galvanised", cls=FINE)


# --- Memphis & Arkansas ------------------------------------------------------------------------------------------

I = L.S["memphis_arkansas"]


def arkansas(site):
    s, q, lay = site.steel, site.solid, site.layouts
    P = "silver"
    plate_box = dict(shape=OPEN, pat=(RIVETED, RIVETED, OVALS), paint=P, cls=MAIN, period=1.4)
    holes = dict(shape=OPEN, pat=(RIVETED, OVALS, OVALS), paint=P, cls=MAIN, period=1.25)
    h = dict(shape=IBEAM, paint=P, cls=BRACE)
    table = {
        "top_chord": plate_box, "bottom_chord": dict(plate_box, pat=(RIVETED, OVALS, OVALS)), "end_posts": plate_box, "diagonals": holes, "verticals": dict(holes, period=1.1), "pier_posts": dict(shape=BOX, pat=(RIVETED,) * 3, paint=P, cls=MAIN),
        "top_struts": dict(shape=OPEN, pat=(OVALS, RIVETED, RIVETED), paint=P, cls=BRACE, period=1.3), "arched_struts": dict(shape=IBEAM, pat=(RIVETED, PLAIN, PLAIN), paint=P, cls=BRACE),
        "sway_frames": h, "frame_struts": dict(shape=OPEN, pat=(OVALS, RIVETED, RIVETED), paint=P, cls=BRACE, period=1.3), "pier_struts": dict(shape=OPEN, pat=(OVALS, RIVETED, RIVETED), paint=P, cls=BRACE, period=1.3),
        "top_laterals": h, "floorbeams": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=P, cls=BRACE, period=1.4),
        "deck_truss_spans": dict(shape=BOX, pat=(RIVETED,) * 3, paint=P, cls=MAIN), "approach_girders": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=P, cls=MAIN, period=1.8),
    }
    # the light top struts between the braced frames are laced, not perforated
    for g in I["members"]:
        if g["name"] == "top_struts" and g["section"] == "strut_light":
            m = np.array(g["members"], float)
            s.bars(m[:, :3], m[:, 3:], A3, 0.4, 0.45, shape=OPEN, pat=(LATTICE,) * 3, paint=P, cls=BRACE)
    inner = lambda name, mid: (name == "approach_girders") & (np.abs(L.to_uv(mid)[1] + 82.8) < 5.0)
    groups(site, {**I, "members": [g for g in I["members"] if not (g["name"] == "top_struts" and g["section"] == "strut_light")]}, table, {"t": T3, "x": A3, "h": UP}, under=inner)
    seen = set()
    for g in I["members"]:
        if g["name"] in ("top_chord", "bottom_chord"):
            for m in np.array(g["members"], float):
                for p in (m[:3], m[3:]):
                    key = tuple(np.round(p, 0))
                    if key in seen:
                        continue
                    seen.add(key)
                    for side in (1, -1):
                        plate(q, p + T3 * side * 0.38, A3, UP, (2.3, 1.9), PLATE, P, T3 * side, cut=0.36)
    struts = np.array([m for g in I["members"] if g["name"] == "top_struts" for m in g["members"]], float)
    horizontal(q, struts, [[-0.8, 0], [-0.35, 0.6], [0.35, 0.6], [0.8, 0]], 0.36, 0.05, P)
    # Deck: 52 feet of road between curbs, sidewalks nobody walks on, a tall median barrier
    whole = L.i55()
    u, _ = L.to_uv(whole[:, 0])
    ground = L.resample(whole[u < -3.9], 4.0)
    k = L.resample(whole[u > -4.1], 5.6)
    mark = lambda r, o, kind: (r, o, 0.12, kind, *ALL)
    line = lay.add([mark(C, 0.55, YELLOW), mark(C, 3.75, DASHED), mark(R, 0.35, WHITE), mark(C, -0.55, YELLOW), mark(C, -3.75, DASHED), mark(LEFT, 0.35, WHITE)], OLD, (C, 0.55, 3.35, 2))
    wide = lay.add([mark(C, 0.55, YELLOW), mark(C, 3.75, DASHED), mark(C, 7.35, WHITE), mark(C, -0.55, YELLOW), mark(C, -3.75, DASHED), mark(C, -7.65, WHITE)], OLD, (C, 0.55, 3.35, 2))
    deck(q, ground, wide, surface=ASPHALT, slab=0.3)
    c, r, l = k[:, 0], k[:, 1], k[:, 2]
    deck(q, k, line, surface=ASPHALT, sides=(False, False), slab=0.3)
    # the centre line of this loft lies midway between the trusses; the barrier stands on it
    barrier(q, np.concatenate([ground[:-1, 0], c]), height=1.3, width=0.85, mat=CONCRETE)
    rt = L.right_of(L.directions(c))
    wr = float(np.linalg.norm((r - c)[0, [0, 2]]))
    wl = float(np.linalg.norm((c - l)[0, [0, 2]]))
    right = [[wr, 0.0], [wr, 0.8], [wr + 0.3, 0.8], [wr + 0.3, 0.2], [wr + 2.55, 0.2], [wr + 2.55, 0.32], [wr + 2.8, 0.32], [wr + 2.8, -0.4], [wr + 0.2, -0.4]]
    left = [[-a - (wl - wr), b] for a, b in right[::-1]]
    drop = r[:, 1] - c[:, 1]
    for prof in (right, left):
        pr = np.broadcast_to(np.array(prof, float), (len(c), len(prof), 2)).copy()
        pr[..., 1] += drop[:, None]
        q.sweep(c, rt, pr, CONCRETE, "deck_concrete")
    q.sweep(c, rt, [[wr + 0.2, -0.45], [-wl - 0.2, -0.45]], CONCRETE, "deck_under")
    for side, w in ((1, wr + 2.68), (-1, wl + 2.68)):
        p = c + rt * side * w + UP * (drop[:, None] + 0.32)
        s.bars(p[:-1] + UP * 0.44, p[1:] + UP * 0.44, rt[:-1], 0.04, 0.8, shape=SCREEN, pat=(PICKETS,) * 3, period=0.14, paint=P, cls=BRACE)
        s.bars(p[:-1] + UP * 0.88, p[1:] + UP * 0.88, UP, 0.09, 0.09, shape=ROUND, paint=P, cls=MINOR)
        t = L.resample(np.stack([p, rt], 1), 2.2)
        s.bars(t[:, 0], t[:, 0] + UP * 0.88, t[:, 1], 0.09, 0.09, paint=P, cls=FINE)
        p = c + rt * side * ((wr if side > 0 else wl) + 0.15) + UP * (drop[:, None] + 0.8)
        s.bars(p[:-1] + UP * 0.14, p[1:] + UP * 0.14, rt[:-1], 0.08, 0.28, shape=SCREEN, pat=(POSTS,) * 3, period=2.2, paint=P, cls=MINOR)
    # Stringers under the slab
    fb = np.array(next(g for g in I["members"] if g["name"] == "floorbeams")["members"], float)
    o = (fb[:, :3] + fb[:, 3:]) / 2
    u, _ = L.to_uv(o)
    ix = np.argsort(u)
    u, yy = u[ix], o[ix, 1]
    for v in (-90.4, -88.2, -86.0, -83.9, -81.7, -79.5, -77.4, -75.2):
        far = np.diff(u) < 14
        s.bars(*seg(u[:-1][far], v, yy[:-1][far] + 0.42, u[1:][far], v, yy[1:][far] + 0.42), T3, 0.25, 0.6, shape=IBEAM, paint=P, cls=MINOR, under=True)
    # East abutment: a wall below the end of the trusses and two curved wings with parapets
    e = I["east_abutment"]
    w = L.uv(e["face_u"] - 1.0, -82.8, 0)
    block(q, w[0], w[2], 29.5, c[0, 1] - 0.45, 1.0, 10.9, "cap_concrete", ax=(A3[0], A3[2]))
    for wing in e["wing_edges"]:
        p = np.array(wing, float)
        z = L.resample(np.stack([p, p], 1), 1.2)[:, 0]
        n = L.right_of(L.directions(z))
        low = min(sample_ground(site.ground, x[0], x[2]) for x in z) - 1.5 - p[0, 1]
        q.sweep(z, n, [[-0.18, low], [-0.18, e["parapet_height_m"]], [0.18, e["parapet_height_m"]], [0.18, low]], CONCRETE, "cap_concrete", caps=True)
    for i, p in enumerate(I["piers"]):
        stone_pier(site, p, "i55")
        u = float(L.to_uv(np.array([[p["X"], 0, p["Z"]]]))[0][0])
        low = (35.42, 35.47, 34.95, 34.34, 33.26, 31.56, 29.89)[i] - 0.45
        for v in (-91.42, -74.18):
            # Two trusses end on each of the last piers, side by side
            for e in ((0.0,) if i < 4 else (-0.78, 0.78)):
                shoe(site, u + e, v, p["sections"][-1]["y1"], low, (2.1, 1.7) if i < 4 else (1.35, 1.6), (1.2, 1.1) if i < 4 else (0.8, 1.0), ribs=4, paint="silver_shoe")
    for b in I["approach"]["bents"]:
        bent_parts(site, b, "cap_concrete", -A3)
        cyl = [p for p in b["parts"] if p["type"] == "cylinder"]
        if len(cyl) == 2:  # cap beam across the columns
            a, z = (np.array([p["X"], 0, p["Z"]]) for p in cyl)
            m, f = (a + z) / 2, unit(z - a)
            block(q, m[0], m[2], cyl[0]["y1"] - 0.2, cyl[0]["y1"] + 1.0, np.linalg.norm(z - a) / 2 + 1.7, 0.8, "cap_concrete", ax=(f[0], f[2]))
    # Lamps on the Arkansas approach only; spacing estimated
    uu, _ = L.to_uv(c)
    for i, x in enumerate(np.arange(1235, 1560, 42)):
        j = int(np.argmin(np.abs(uu - x)))
        side = 1 if i % 2 else -1
        w = wr if side > 0 else wl
        foot = c[j] + rt[j] * side * (w + 0.35) + UP * 0.5
        head = c[j] + rt[j] * side * (w - 2.4) + UP * 10.2
        lamp_post(s, q, foot, head, lamps=site.lamps, candela=3800.0, cls=BRACE)
        site.light("road", head - UP * 0.1)
    for g in I["signs"]:
        a, b = g["v_range"]
        y0, y1 = g["y_range"]
        site.signs.append(["arkansas_blue", L.uv(g["u"], b, y0).tolist(), (T3 * (a - b)).tolist(), [0, y1 - y0, 0]])
    for sign in ("red", "green"):
        for x in I["lights"]["navigation"][sign]:
            site.light(sign, x, 0, 1)


def build(site):
    paints(site.paints)
    for v, make, channel in ((39.1, harahan, RAIL_CHANNEL), (47.8, walk.crossing, NO_CHANNEL), (-21.8, frisco, RAIL_CHANNEL), (-82.8, arkansas, ROAD_CHANNEL)):
        site.steel.zone(L.uv(0, v, 0), A3, T3, make.__name__, channel)
        site.solid.channel = channel
        make(site)
