"""The three bridges below the bluff: Harahan (1916) with Big River Crossing, Frisco (1892), Memphis & Arkansas (1949)."""
import numpy as np

from . import lines as L
from .kit import *
from .roads import *
from .site import *

A3, T3 = np.array(L.AXIS, float), np.array(L.SIDE, float)
GAUGE = 1.435


def seg(u0, v0, y0, u1, v1, y1):
    return L.uv(u0, v0, y0), L.uv(u1, v1, y1)


def paints(p):
    p.add("harahan", [112, 91, 85], rough=0.78, rust=0.75, chalk=0.25)
    p.add("harahan_plate", [128, 92, 83], rough=0.8, rust=0.8, chalk=0.2)
    p.add("harahan_floor", [83, 63, 53], rough=0.85, rust=0.85, chalk=0.05)
    p.add("frisco", [92, 68, 60], rough=0.8, rust=0.7, chalk=0.2)
    p.add("frisco_pale", [130, 122, 115], rough=0.85, rust=0.35, chalk=0.6)
    p.add("weathering", [110, 58, 42], rough=0.85, rust=0.9)
    p.add("silver", [188, 192, 192], rough=0.5, metal=0.0, rust=0.28, chalk=0.35)
    p.add("limestone", [168, 156, 136], rough=0.93)
    p.add("limestone_pale", [178, 168, 151], rough=0.93)
    p.add("viaduct_concrete", [185, 172, 149], rough=0.9)
    p.add("rail", [92, 80, 74], rough=0.42, metal=0.7, rust=0.25)
    p.add("rail_top", [150, 148, 146], rough=0.22, metal=0.9, rust=0.0)
    p.add("tie", [82, 73, 66], rough=0.95, rust=0.0)
    p.add("ballast", [118, 107, 97], rough=1.0)
    p.add("aluminium", [186, 188, 188], rough=0.42, metal=0.5, rust=0.0)
    p.add("canopy", [182, 184, 188], rough=0.4, metal=0.55, rust=0.05)
    p.add("gate_blue", [38, 78, 140], rough=0.45, rust=0.02)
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


def stone_pier(site, pier, paint="limestone", niches=0, cap=0.32):
    """Tapering shafts of coursed stone with a belt between them and a coping on top."""
    ax = np.array(pier["long_axis_app"], float)
    ay = np.cross(UP, ax)
    o = np.array([pier["X"], 0, pier["Z"]], float)

    def ringed(p, y):
        r = o + ax * p[:, :1] + ay * p[:, 1:] + UP * y
        q = r[:, [0, 2]]
        area = np.sum(q[:, 0] * -np.roll(q[:, 1], -1) + np.roll(q[:, 0], -1) * q[:, 1])
        return r if area > 0 else r[::-1]

    q = site.solid
    for i, s in enumerate(pier["sections"]):
        a, b = outline(s["shape"], s["L0"], s["W0"]), outline(s["shape"], s["L1"], s["W1"])
        smooth = np.ones(len(a), bool)
        if s["shape"] == "pointed":
            smooth[np.argmax(a[:, 0])] = smooth[np.argmin(a[:, 0])] = True
        last = i == len(pier["sections"]) - 1
        y1 = s["y1"] - (0.9 if last else 0.0)
        # split the height, so that light and stains follow the taper
        q.prism(ringed(a, s["y0"]), ringed(a + (b - a) * (y1 - s["y0"]) / (s["y1"] - s["y0"]), y1), STONE, paint, top=not last, smooth=smooth)
        c = outline(s["shape"], s["L1"] + 2 * cap, s["W1"] + 2 * cap)
        if last:
            q.prism(ringed(c, y1), ringed(c, s["y1"]), STONE, paint + "_pale", smooth=smooth, bottom=True)
        else:
            q.prism(ringed(c, s["y1"] - 0.65), ringed(c, s["y1"]), STONE, paint + "_pale", smooth=smooth, bottom=True)
    if niches:
        s = pier["sections"][-1]
        for side in (1, -1):
            for e in (-1, 1):
                y0, y1 = s["y0"] + 4.5, s["y1"] - 3.4
                half = 1.0
                mid = (y0 + y1) / 2
                w = s["W0"] + (s["W1"] - s["W0"]) * (mid - s["y0"]) / (s["y1"] - s["y0"])
                c = o + ax * e * s["L1"] * 0.2 + ay * side * (w / 2 + 0.03)
                t = np.linspace(0, np.pi, 9)
                ring_ = [c + ax * half * k + UP * y for k, y in [(-1, y0), (1, y0), *[(np.cos(a), y1 + np.sin(a)) for a in t]]]
                q.raw(np.array(ring_), ay * side, [[0, 0, 0, 0]] * len(ring_), fan_of(ring_, ay * side), STONE, "harahan_floor")


def fan_of(ring_, n):
    r = np.asarray(ring_)
    f = [[0, i, i + 1] for i in range(1, len(r) - 1)]
    s = sum(np.dot(np.cross(r[i] - r[0], r[j] - r[0]), n) for _, i, j in f)
    return f if s > 0 else [t[::-1] for t in f]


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


def ties(site, line, a, b, step=0.4, length=2.9, thick=0.24, y=-0.19, off=0.0):
    """Open deck from a to b metres along the line: every tie near by, one ladder pattern from further away."""
    p = np.asarray(line, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = int((b - a) / step)
    q = a + (np.arange(n) + 0.5) * step
    c = np.stack([np.interp(q, s, p[:, i]) for i in range(3)], 1)
    r = L.right_of(L.directions(c))
    c = c + UP * (y - thick / 2) + r * off
    j = np.sin(np.arange(n) * 12.9898) * 43758.5453
    j = j - np.floor(j)  # no two ties sit quite the same
    site.steel.bars(c - r * (length / 2 - 0.05 * j[:, None]), c + r * (length / 2 - 0.05 * (1 - j[:, None])), UP, thick, 0.23, paint="tie", cls=CLOSE)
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


def h_show(p0, p1):
    """Along the lit bridge from Memphis to Arkansas, and height above the walkway in 30 m."""
    def at(p):
        u, _ = L.to_uv(p)
        return (u + 60) / 1560, np.clip((p[:, 1] - 34) / 30, 0, 1)

    a, b = at(p0)
    c, d = at(p1)
    return np.stack([a, b, c, d], 1)


def harahan(site):
    s, q = site.steel, site.solid
    P = "harahan"
    laced = dict(shape=OPEN, pat=(RIVETED, LATTICE, LATTICE), paint=P, cls=MAIN)
    pair = dict(shape=OPEN, pat=(RIVETED, ZIGZAG, ZIGZAG), paint=P, cls=MAIN, period=0.7)
    frame = dict(shape=OPEN, pat=(LATTICE,) * 3, paint=P, cls=BRACE)
    angle = dict(shape=OPEN, pat=(ZIGZAG,) * 3, paint=P, cls=BRACE, period=0.6)
    table = {
        "top_chord_eyebars": dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint=P, cls=MAIN),
        "top_chord_suspended": dict(shape=OPEN, pat=(RIVETED, SLOT, LATTICE), paint=P, cls=MAIN),
        "top_chord_central": dict(shape=OPEN, pat=(RIVETED, RIVETED, LATTICE), paint=P, cls=MAIN),
        "bottom_chord_central": laced, "bottom_chord_suspended": laced, "diagonal_heavy": laced, "diagonal": laced, "east_end_post": laced,
        "sub_diagonal": pair, "mid_strut": pair, "diagonal_thin": dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint=P, cls=MAIN),
        "verticals": pair, "pier_posts": laced, "top_struts": frame, "cross_struts": frame,
        "top_laterals": angle, "top_centre_struts": angle, "sway_frames": angle,
        "portals": dict(pat=(RIVETED, PLAIN, PLAIN), paint="harahan_plate", cls=MAIN), "portal_knees": dict(pat=(RIVETED, PLAIN, PLAIN), paint="harahan_plate", cls=BRACE),
        "telegraph_racks": dict(paint=P, cls=MINOR), "west_telegraph_beam": dict(paint=P, cls=BRACE, shape=OPEN, pat=(LATTICE,) * 3),
        "deck_truss_top_chord": laced, "deck_truss_bottom_chord": dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint=P, cls=MAIN),
        "deck_truss_diagonals": pair, "deck_truss_posts": pair, "deck_truss_hangers": dict(shape=BARS, pat=(PLAIN, EDGES, EDGES), paint=P, cls=BRACE), "deck_truss_bottom_laterals": angle,
        "trestle_legs": dict(frame, cls=MAIN), "trestle_bracing": dict(angle, cls=BRACE), "trestle_girders": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=P, cls=MAIN, period=1.5),
    }
    # Members of the north truss are lit in the shows; the south truss stays dim behind it.
    north = 44.34
    for g in H["members"]:
        m = np.array(g["members"], float)
        k = dict(table[g["name"]])
        sec = H["sections"][g["section"]]
        _, v0 = L.to_uv(m[:, :3])
        _, v1 = L.to_uv(m[:, 3:])
        u, _ = L.to_uv(m[:, :3])
        lit = (np.abs((v0 + v1) / 2 - north) < 0.8) & (u > 40) & (u < 830)
        n = {"t": T3, "x": A3, "h": UP}[g["normal"]]
        w, d = sec["w"], sec["d"]
        s.bars(m[:, :3], m[:, 3:], n, w, d, group=np.where(lit, NORTH, DARK), show=h_show(m[:, :3], m[:, 3:]), **k)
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
    # Horizontal gussets at the ends of the top struts
    struts = np.array(next(g for g in H["members"] if g["name"] == "top_struts")["members"], float)
    horizontal(q, struts, [[-1.0, 0], [-0.45, 0.8], [0.45, 0.8], [1.0, 0]], 0.62, 0.05, "harahan_plate")
    # Floor: beams with brackets that carried the wagonways, stringers under the rails, laterals below
    ends = [u for u in HU if u < 725]
    us = np.array([*ends, *np.linspace(ends[-1], 831.2, 11)[1:]])  # the deck truss west of Pier V, in ten panels
    s.bars(*seg(us, 33.0, 33.95, us, 45.2, 33.95), A3, 0.42, 1.55, shape=IBEAM, pat=(WEB, PLAIN, PLAIN), period=1.3, paint="harahan_floor", cls=BRACE)
    for v0, v1 in ((33.3, 28.4), (45.0, 50.2)):
        s.bars(*seg(us, v0, 33.4, us, v1, 34.75), A3, 0.3, 0.42, shape=IBEAM, paint="harahan_floor", cls=BRACE)
        s.bars(*seg(us, v0, 34.95, us, v1, 34.95), A3, 0.3, 0.3, shape=IBEAM, paint="harahan_floor", cls=BRACE)
    c = [L.uv(us, v, 33.2) for v in (33.9, 44.34)]
    for a, b in ((c[0][:-1], c[1][1:]), (c[1][:-1], c[0][1:])):
        s.bars(a, b, UP, 0.25, 0.3, shape=OPEN, pat=(ZIGZAG,) * 3, period=0.5, paint="harahan_floor", cls=MINOR)
    for v in (36.45, 37.95, 40.8, 42.3):
        s.bars(*seg(us[:-1], v, 34.35, us[1:], v, 34.35), T3, 0.32, 1.1, shape=IBEAM, pat=(WEB, PLAIN, PLAIN), period=1.4, paint="harahan_floor", cls=BRACE)
    # Both tracks, ties and walkway grating between them
    for name, v in (("harahan", 37.2), ("harahan", 41.55)):
        line = L.track(name, v)[:, 0]
        full = np.concatenate([at_uv(line, -60, 1500, 20)])
        rails(site, full)
        ties(site, full, 0, 1572)
    mid = L.track("harahan", 39.37)[:, 0]
    g = at_uv(mid, -58, 1500, 24) - UP * 0.1
    s.bars(g[:-1], g[1:], UP, 0.04, 1.0, shape=SCREEN, pat=(GRATE,) * 3, period=0.12, paint="galvanised", cls=BRACE)
    # South wagonway: bare stringers between lattice railings, planks long gone
    a, b = 49.5, 826.6
    e = np.linspace(a, b, 72)
    for v in (28.5, 29.5, 30.5, 31.5, 32.4):
        s.bars(*seg(us[:-1], v, 35.24, us[1:], v, 35.24), T3, 0.2, 0.4, shape=IBEAM, paint="harahan_floor", cls=BRACE)
    for v in (28.25, 32.75):
        s.bars(*seg(e[:-1], v, 36.2, e[1:], v, 36.2), T3, 0.05, 1.4, shape=SCREEN, pat=(DIAMONDS,) * 3, period=0.42, paint="harahan_floor", cls=BRACE)
        s.bars(*seg(e[:-1], v, 36.92, e[1:], v, 36.92), UP, 0.08, 0.16, paint="harahan_floor", cls=MINOR)
    s.bars(*seg(us, 28.25, 36.2, us, 28.25, 35.0), A3, 0.12, 0.12, paint="harahan_floor", cls=MINOR)
    # Old pipe railing outside the boardwalk, as far as it still stands
    e = np.arange(a, 530, 11.0)
    s.bars(*seg(e[:-1], 50.25, 36.3, e[1:], 50.25, 36.3), T3, 0.05, 1.25, shape=SCREEN, pat=(POSTS,) * 3, period=2.2, paint="harahan_floor", cls=MINOR)
    # East approach: plate girders over the bluff on two steel bents (their places are an estimate)
    u = np.array([-60, -24, 13, 49.5])
    y = np.interp(u, *zip(*[(L.to_uv(np.array([[p[0], 0, p[2]]]))[0][0], p[1]) for p in H["alignment"]["points"]]))
    for v in (36.3, 38.1, 40.65, 42.45):
        s.bars(*seg(u[:-1], v, y[:-1] - 1.45, u[1:], v, y[1:] - 1.45), T3, 0.4, 1.9, shape=IBEAM, pat=(WEB, PLAIN, PLAIN), period=1.5, paint=P, cls=MAIN)
    for k in (1, 2):
        g = min(sample_ground(site.ground, *L.uv(u[k], v, 0)[[0, 2]]) for v in (36, 42.5))
        c = L.uv(u[k], 39.4, 0)
        if y[k] - 2.5 > g + 1:
            block(q, c[0], c[2], g - 1, y[k] - 2.45, 0.9, 4.4, "limestone", ax=(A3[0], A3[2]), mat=STONE)
    # Masonry
    for p in H["piers"]:
        stone_pier(site, p, niches=1 if "seat" not in p["name"] and "5" not in p["name"] else 0)
    for g in H["members"]:  # pedestals under the trestle towers
        if g["name"] == "trestle_legs":
            for x0, y0, z0, *_ in g["members"]:
                e = sample_ground(site.ground, x0, z0)
                block(q, x0, z0, min(e, y0) - 1, y0 + 0.05, 0.75, 0.75, "limestone_pale", ax=(A3[0], A3[2]))
    y = 27.25
    g = sample_ground(site.ground, *L.uv(1500, 39.4, 0)[[0, 2]])
    c = L.uv(1509, 39.4, 0)
    block(q, c[0], c[2], g - 2, y - 0.5, 4.0, 5.2, "limestone", ax=(A3[0], A3[2]), mat=STONE)


def horizontal(solid, struts, outline_, start, lift, paint):
    """Flat gussets at both ends of the struts, on top."""
    for m in struts:
        a, b = m[:3], m[3:]
        f = unit(b - a)
        x = np.cross(UP, f)
        for o, d in ((a, f), (b, -f)):
            ring_ = [o + d * (start + v) + x * u + UP * (0.42 + lift) for u, v in outline_]
            solid.raw(np.array(ring_), UP, [[p[0], p[1], 1.0, 0.8] for p in outline_], fan_of(ring_, UP), PLATE, paint)


def crossing(site):
    """Big River Crossing: aluminium planks, a leaning fence toward the trains, canopy, gates and the light strip."""
    s, q = site.steel, site.solid
    k = L.crossing()
    fine = L.resample(k, 6.0)
    c, r, l = fine[:, 0], fine[:, 1], fine[:, 2]  # right is upstream, away from the trains
    out = unit((r - l) * [1, 0, 1])
    y = L.along(fine)
    base = np.mod(y, 480)
    lay = site.layouts.add("boardwalk", [])
    for a, b in ((0, 141), (140, len(fine))):
        z = slice(a, b)
        t = y[z] - y[a]
        w = np.linalg.norm((r - l)[z], axis=1)
        uv = np.stack([np.stack([0 * t, t, w, 0 * t], 1), np.stack([w, t, 0 * t, w], 1)], 1)
        q.grid(np.stack([l[z], r[z]], 1), uv, PLANKS, "aluminium")
    u, _ = L.to_uv(c)
    s.bars(c[:-1] - UP * 0.16 + out[:-1] * 0.9, c[1:] - UP * 0.16 + out[1:] * 0.9, out[:-1], 0.14, 0.26, shape=IBEAM, paint="galvanised", cls=MINOR)
    s.bars(c[:-1] - UP * 0.16 - out[:-1] * 0.9, c[1:] - UP * 0.16 - out[1:] * 0.9, out[:-1], 0.14, 0.26, shape=IBEAM, paint="galvanised", cls=MINOR)
    # Outer railing: mesh between posts, flat rail on top
    p = r + out * 0.12
    s.bars(p[:-1] + UP * 0.52, p[1:] + UP * 0.52, out[:-1], 0.04, 1.0, shape=SCREEN, pat=(MESH,) * 3, period=1.5, paint="galvanised", cls=BRACE)
    s.bars(p[:-1] + UP * 1.06, p[1:] + UP * 1.06, UP, 0.045, 0.12, paint="galvanised", cls=MINOR)
    # Fence toward the tracks: upright, then leaning 45 degrees over the path
    p = l - out * 0.1
    foot = np.where(u < 725, 1.0, 0.0)[:, None]
    low = p - out * foot
    s.bars(low[:-1] + UP * 1.1, low[1:] + UP * 1.1, out[:-1], 0.04, 2.2, shape=SCREEN, pat=(MESH,) * 3, period=3.0, paint="galvanised", cls=BRACE)
    # the leaning panel exists on the trusses, where trains pass at the same height
    m = u < 725
    a = low[m] + UP * 2.2
    b = low[m] + out[m] * 1.1 + UP * 3.3
    half = (a + b) / 2
    lean = unit(np.cross(b[0] - a[0], half[1] - half[0]))
    s.bars(half[:-1], half[1:], lean, 0.04, 1.55, shape=SCREEN, pat=(MESH,) * 3, period=3.0, paint="galvanised", cls=BRACE)
    # posts every six metres
    s.bars(low, low + UP * 2.2, out, 0.1, 0.1, paint="galvanised", cls=MINOR)
    s.bars(a, b, UP, 0.08, 0.08, paint="galvanised", cls=MINOR)
    # The strip of light along the outer edge
    strip = np.array(H["lights"]["big_river_crossing"]["linear_strip"] if "big_river_crossing" in H["lights"] else H["lights"]["linear_strip"], float)
    line = L.resample(k, 12.0)
    o = unit((line[:, 1] - line[:, 2]) * [1, 0, 1])
    e = line[:, 1] + o * 0.24 + UP * 0.12
    g = h_show(e, e)
    s.bars(e[:-1], e[1:], o[:-1], 0.05, 0.07, shape=ROUND, pat=(LEDS, LEDS, LEDS), period=0.3, paint="galvanised", cls=MAIN, group=STRIP, show=np.stack([g[:-1, 0], 0 * g[:-1, 0], g[1:, 0], 0 * g[1:, 0]], 1))
    # Luminaires on short arms at the panel points
    for u0 in HU:
        if not 49 < u0 < 727:
            continue
        w = L.uv(u0, 45.6, 39.35)
        s.bars([w], [w + T3 * 0.7], A3, 0.32, 0.09, paint="lamp_head", cls=FINE)
        site.light("path", w + T3 * 0.45 - UP * 0.08)
        site.lamps.append([*(w + T3 * 0.45 - UP * 0.08), 420.0])
    # Canopy of the trestle part: half an octagon on close frames
    ridge = np.array(H["big_river_crossing"]["canopy"]["ridge_points"], float)
    # evenly along the path below it
    cu, _ = L.to_uv(ridge)
    n = int((cu[-1] - cu[0]) / 12)
    at = np.linspace(cu[0], cu[-1], n + 1)
    lu, _ = L.to_uv(k[:, 0])
    pc = np.stack([np.interp(at, lu, k[:, 0, i]) for i in range(3)], 1)
    ry = np.interp(at, cu, ridge[:, 1])
    rt = L.right_of(L.directions(pc))
    h = ry - pc[:, 1]
    prof = np.stack([np.stack([np.full(n + 1, a), h - b], 1) for a, b in ((-2.05, 2.0), (-2.05, 1.05), (-0.95, 0.0), (0.95, 0.0), (2.05, 1.05), (2.05, 1.5))], 1)
    q.sweep(pc, rt, prof, ROOF, "canopy")
    q.sweep(pc, rt, prof - [0, 0.03], ROOF, "canopy", flip=True)
    f = np.linspace(at[0], at[-1], int((at[-1] - at[0]) / 2.44) + 1)
    fc = np.stack([np.interp(f, at, pc[:, i]) for i in range(3)], 1)
    fr = np.stack([np.interp(f, at, rt[:, i]) for i in range(3)], 1)
    fh = np.interp(f, at, h)
    pts = [(-2.0, None), (-2.0, 1.1), (-0.92, 0.06), (0.92, 0.06), (2.0, 1.1), (2.0, None)]
    w = [fc + fr * a + UP * (0.0 if b is None else (fh - b)[:, None]) for a, b in pts]
    for a, b in zip(w[:-1], w[1:]):
        s.bars(a, b, A3, 0.07, 0.07, paint="galvanised", cls=MINOR)
    for i in range(2, len(f), 5):
        g = fc[i] + UP * (fh[i] - 0.25)
        site.light("path", g)
        site.lamps.append([*g, 380.0])
    # Gates at both ends: an arch with a diamond and blue panels
    for u0, v0 in ((-38.0, 47.75), (1483.0, 47.1)):
        i = np.argmin(np.abs(u - u0))
        o, w, f = c[i], out[i], unit((c[min(i + 1, len(c) - 1)] - c[i - 1]) * [1, 0, 1])
        half = 1.75 if u0 < 0 else 2.0
        for e in (-half, half):
            s.bars([o + w * e], [o + w * e + UP * 2.7], w, 0.22, 0.22, paint="galvanised", cls=MINOR)
        t = np.linspace(0, np.pi, 13)
        arc = np.array([o + w * half * np.cos(a) + UP * (2.7 + 1.1 * np.sin(a)) for a in t])
        s.path(arc, f, 0.16, 0.16, paint="galvanised", cls=MINOR)
        s.path(arc - UP * 0.42, f, 0.1, 0.1, paint="galvanised", cls=FINE)
        d = 0.52
        m = o + UP * 3.42
        ring_ = [m + w * d, m + UP * d, m - w * d, m - UP * d]
        for side in (1, -1):
            outline_plate(q, [p + f * side * 0.06 for p in ring_], f * side, PAINTED, "gate_blue")
        for e in (-1, 1):  # open gate leaves
            a = o + w * e * half
            s.bars([a + UP * 1.1], [a + f * 1.7 + UP * 1.1], w, 0.05, 2.0, shape=SCREEN, pat=(PICKETS,) * 3, period=0.12, paint="gate_blue", cls=MINOR)
    # Landing on the batture, with white sails for shade
    for name, z in L.landing().items():
        t = L.along(z)
        z = L.resample(z, 3.0)
        t = L.along(z)
        cc, rr, ll = z[:, 0], z[:, 1], z[:, 2]
        w = np.linalg.norm(rr - ll, axis=1)
        uv = np.stack([np.stack([0 * t, t, w, 0 * t], 1), np.stack([w, t, 0 * t, w], 1)], 1)
        q.grid(np.stack([ll, rr], 1), uv, PLANKS, "aluminium")
        q.grid(np.stack([rr, ll], 1) - UP * 0.3, uv, PLANKS, "tie")
        for e, inner in ((rr, ll), (ll, rr)):
            o = unit((e - inner) * [1, 0, 1])
            s.bars(e[:-1] + UP * 0.5, e[1:] + UP * 0.5, o[:-1], 0.04, 1.05, shape=SCREEN, pat=(MESH,) * 3, period=1.5, paint="galvanised", cls=MINOR)
            s.bars(e[:-1] + UP * 1.05, e[1:] + UP * 1.05, UP, 0.05, 0.12, paint="galvanised", cls=FINE)
            for i in range(0, len(e), 2):
                g = sample_ground(site.ground, e[i, 0], e[i, 2])
                if e[i, 1] - g > 0.8:
                    column(q, e[i, 0], e[i, 2], g - 0.5, e[i, 1] - 0.3, 0.22, 0.22, "viaduct_concrete", n=8, top=False)
    for ring_ in L.CANOPIES:
        r3 = np.array([[a, 20.2 + 0.7 * (i % 2), -b] for i, (a, b) in enumerate(ring_)])
        m = r3.mean(0) + UP * -0.35
        for i in range(4):
            a, b = r3[i], r3[(i + 1) % 4]
            for nn, tri in ((1, [0, 1, 2]), (-1, [0, 2, 1])):
                n = unit(np.cross(a - m, b - m))
                n = n if n[1] > 0 else -n
                p3 = [m, a, b] if np.dot(np.cross(a - m, b - m), UP) > 0 else [m, b, a]
                q.raw(np.array(p3), n * nn, [[0, 0]] * 3, tri, CANVAS, "canvas")
            s.bars([a], [np.array([a[0], 17.0, a[2]])], A3, 0.12, 0.12, shape=ROUND, paint="galvanised", cls=MINOR)
    for sign, p in (("red", H["lights"]["navigation"]["red"]), ("green", H["lights"]["navigation"]["green"])):
        for x in p:
            site.light(sign, x, 0, 1)
    # The mast in West Memphis whose red light hangs over the west end of the bridge at night
    m = H["background"]["west_memphis_mast"] if "background" in H else None
    if m:
        o = np.array([m["X"], 0, m["Z"]])
        site.paints.add("mast_red", [196, 74, 44], rough=0.6, rust=0.05)
        site.paints.add("mast_white", [214, 214, 210], rough=0.6, rust=0.05)
        y = np.linspace(m["base_Y"], m["top_Y"], 8)
        for i in range(7):
            for k0 in (0, 1):
                n = A3 if k0 else T3
                s.bars([o + UP * y[i]], [o + UP * y[i + 1]], n, 1.5, 1.5, shape=OPEN, pat=(ZIGZAG,) * 3, period=1.5, paint="mast_red" if i % 2 == 0 else "mast_white", cls=MAIN)
                break
        for y0 in m["red_lights_Y"]:
            site.light("beacon", o + UP * y0)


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
        "top_eyebar": bar, "bottom_chord": dict(laced), "wide_end_posts": dict(shape=OPEN, pat=(RIVETED, SLOT, SLOT), paint=P, cls=MAIN), "diag_tie": bar, "diag_comp": laced,
        "post": pair, "hanger": bar, "end_post": dict(boxy, shape=BOX, pat=(RIVETED,) * 3), "suspender": bar, "bottom_chord_s": bar,
        "top_chord_s": dict(shape=OPEN, pat=(RIVETED, SLOT, LATTICE), paint=P, cls=MAIN), "diag_s": laced, "top_chord": boxy, "diag_c": laced, "pier_post": dict(shape=BOX, pat=(RIVETED,) * 3, paint=P, cls=MAIN),
        "link": dict(paint=P, cls=MAIN), "mid_strut": pair,
        "top_struts": dict(shape=OPEN, pat=(LATTICE,) * 3, paint=P, cls=BRACE), "frame_struts": dict(shape=OPEN, pat=(LATTICE,) * 3, paint=P, cls=BRACE),
        "top_laterals": rod, "bottom_laterals": rod, "floorbeams": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint=P, cls=BRACE, period=1.2),
        "lattice_frames": dict(paint=P, cls=BRACE), "portal_knees": dict(paint=P, cls=MINOR), "west_end_portal": dict(paint=P, cls=MAIN),
        "east_end_portal": dict(paint="frisco_pale", cls=MAIN, pat=(RIVETED, PLAIN, PLAIN)),
        "viaduct_girders": dict(shape=IBEAM, pat=(WEB, PLAIN, PLAIN), paint="weathering", cls=MAIN, period=2.2),
    }
    groups(site, F, table, {"t": T3, "x": A3, "h": UP})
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
    on = at_uv(line, -60, 1560, 20)
    rails(site, on)
    a = np.interp(37.5, L.to_uv(on)[0], L.along(on[:, None]))
    b = np.interp(727, L.to_uv(on)[0], L.along(on[:, None]))
    ties(site, on, a, b, length=3.1)
    e = np.arange(37.5, 728, 12.3)
    yy = np.interp(e, *(L.to_uv(on)[0], on[:, 1]))
    for v, w in ((-24.35, 1.5), (-19.35, 1.3)):
        s.bars(*seg(e[:-1], v, yy[:-1] - 0.16, e[1:], v, yy[1:] - 0.16), UP, 0.05, w, shape=SCREEN, pat=(GRATE,) * 3, period=0.12, paint="galvanised", cls=BRACE)
    for v in (-24.9, -18.6):
        s.bars(*seg(e[:-1], v, yy[:-1] + 0.5, e[1:], v, yy[1:] + 0.5), T3, 0.04, 1.1, shape=SCREEN, pat=(POSTS,) * 3, period=2.4, paint=P, cls=MINOR)
    # The viaduct of 2017: a ballast trough with curbs on four girders
    v0, v1 = 727, 1556
    k = at_uv(line, v0, v1, 12)
    r = L.right_of(L.directions(k))
    prof = [[2.9, -0.1], [2.9, 0.2], [3.25, 0.2], [3.25, -0.95], [2.6, -0.95]]
    q.sweep(k, r, prof, CONCRETE, "viaduct_concrete")
    q.sweep(k, r, [[-a, b] for a, b in prof[::-1]], CONCRETE, "viaduct_concrete")
    q.sweep(k, r, [[2.6, -0.95], [-2.6, -0.95]], CONCRETE, "deck_under")
    shape = [[-2.9, -0.32], [-1.75, -0.2], [1.75, -0.2], [2.9, -0.32]]
    q.sweep(k, r, shape, CONCRETE, "ballast")
    t0 = np.interp(v0, L.to_uv(on)[0], L.along(on[:, None]))
    ties(site, on, t0, L.along(on[:, None])[-1] - 4, step=0.5, length=2.6, thick=0.2, y=-0.16)
    for o in (-3.1, 3.1):
        p = k + r * o
        s.bars(p[:-1] + UP * 0.75, p[1:] + UP * 0.75, r[:-1], 0.04, 1.1, shape=SCREEN, pat=(POSTS,) * 3, period=2.4, paint="galvanised", cls=MINOR)
    for b in F["viaduct_2017"]["bents"]:
        bent_parts(site, b, "viaduct_concrete", -A3, cap="viaduct_concrete")
    # East end: the track comes off the bluff on short girders
    u = np.array([-10.0, 14.0, 37.5])
    y = np.interp(u, *(L.to_uv(on)[0], on[:, 1]))
    g = [sample_ground(site.ground, *L.uv(x, -21.7, 0)[[0, 2]]) for x in u]
    for v in (-22.7, -20.7):
        s.bars(*seg(u[:-1], v, y[:-1] - 1.35, u[1:], v, y[1:] - 1.35), T3, 0.35, 1.7, shape=IBEAM, pat=(WEB, PLAIN, PLAIN), period=1.4, paint=P, cls=BRACE)
    ties(site, on, np.interp(-60, L.to_uv(on)[0], L.along(on[:, None])), a, length=3.0)
    for i in (1, 2):
        c = L.uv(u[i], -21.7, 0)
        if y[i] - 2.3 > g[i] + 0.5:
            block(q, c[0], c[2], g[i] - 1, y[i] - 2.2, 1.0, 5.6 if i == 2 else 3.2, "limestone", ax=(A3[0], A3[2]), mat=STONE)
    for i, p in enumerate(F["piers"]):
        stone_pier(site, p, niches=1 if i in (1, 2) else 0)
    for sign in ("red", "green"):
        for x in F["lights"]["navigation"][sign]:
            site.light(sign, x, 0, 1)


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
    groups(site, {**I, "members": [g for g in I["members"] if not (g["name"] == "top_struts" and g["section"] == "strut_light")]}, table, {"t": T3, "x": A3, "h": UP})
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
    k = L.resample(L.i55(), 5.6)
    line = lay.add("i55", [
        (C, 0.55, 0.12, YELLOW, -1e4, 1e4), (C, 3.75, 0.12, DASHED, -1e4, 1e4), (R, 0.35, 0.12, WHITE, -1e4, 1e4),
        (C, -0.55, 0.12, YELLOW, -1e4, 1e4), (C, -3.75, 0.12, DASHED, -1e4, 1e4), (LEFT, 0.35, 0.12, WHITE, -1e4, 1e4)])
    c, r, l = k[:, 0], k[:, 1], k[:, 2]
    deck(q, k, line, surface=ASPHALT, sides=(False, False), slab=0.3)
    # the centre line of this loft lies midway between the trusses; the barrier stands on it
    barrier(q, c, paint="barrier", height=1.3, width=0.85)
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
        s.bars(*seg(u[:-1][far], v, yy[:-1][far] + 0.42, u[1:][far], v, yy[1:][far] + 0.42), T3, 0.25, 0.6, shape=IBEAM, paint=P, cls=MINOR)
    # East end: from the trusses to the bluff
    y = float(np.interp(-3, L.to_uv(c)[0], c[:, 1]))
    u = np.array([-46.0, -24.0, -2.9])
    for v in (-90.6, -85.4, -80.2, -75.0):
        s.bars(*seg(u[:-1], v, y - 1.5, u[1:], v, y - 1.5), T3, 0.4, 1.8, shape=IBEAM, pat=(WEB, PLAIN, PLAIN), period=1.6, paint=P, cls=MAIN)
    for x in u:
        w = L.uv(x, -82.8, 0)
        g = min(sample_ground(site.ground, *L.uv(x, v, 0)[[0, 2]]) for v in (-91, -83, -75))
        if y - 2.5 > g + 0.4:
            block(q, w[0], w[2], g - 1.5, y - 2.45, 1.1 if x > -10 else 0.7, 9.6, "limestone_pale", ax=(A3[0], A3[2]), mat=STONE if x > -10 else CONCRETE)
    for p in I["piers"]:
        stone_pier(site, p, paint="limestone")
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
    for v, make, channel in ((39.1, harahan, RAIL_CHANNEL), (47.8, crossing, NO_CHANNEL), (-21.8, frisco, RAIL_CHANNEL), (-82.8, arkansas, ROAD_CHANNEL)):
        site.steel.zone(L.uv(0, v, 0), A3, T3, make.__name__, channel)
        site.solid.channel = channel
        make(site)
