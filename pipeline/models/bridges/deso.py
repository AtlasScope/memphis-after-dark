"""Hernando de Soto Bridge (I-40, 1973): two tied arches, the approaches on both banks and the ramps."""
import numpy as np

from . import lines as L
from .kit import *
from .roads import *
from .site import *

M = L.M
SOUTH, NORTH_Z = M["frame"]["truss_planes_Z"]
MID = L.MEDIAN
T, X = np.array([0, 0, 1.0]), np.array([1.0, 0, 0])
PIERS = L.PIER_A, L.PIER_B, L.PIER_C
HANG = 48.0  # height of the light screen that the hangers make, from the tie up


def paints(p):
    p.add("m_steel", [160, 181, 180], rough=0.62, rust=0.22, chalk=0.75)
    p.add("m_fresh", [112, 154, 152], rough=0.5, rust=0.12, chalk=0.25)
    p.add("m_girder", [97, 129, 123], rough=0.55, rust=0.18, chalk=0.45)
    p.add("m_rope", [118, 124, 124], rough=0.5, metal=0.5, rust=0.2)
    p.add("galvanised", [152, 156, 156], rough=0.48, metal=0.6, rust=0.12)
    p.add("lamp_post", [146, 150, 150], rough=0.45, metal=0.6, rust=0.1)
    p.add("lamp_head", [120, 122, 120], rough=0.5, rust=0.0)
    p.add("gantry", [104, 92, 78], rough=0.75, metal=0.2, rust=0.6)
    p.add("deck_concrete", [150, 143, 130], rough=0.9)
    p.add("barrier", [158, 152, 140], rough=0.9)
    p.add("deck_under", [118, 113, 103], rough=0.95)
    p.add("tan_concrete", [157, 138, 110], rough=0.92)
    p.add("cap_concrete", [170, 163, 149], rough=0.9)
    p.add("blue_grey", [150, 162, 170], rough=0.85)
    p.add("girder_concrete", [158, 147, 126], rough=0.92)
    p.add("bearing", [88, 128, 118], rough=0.5)
    p.add("drain", [196, 198, 194], rough=0.6)


def show(p0, p1):
    """Place in the light show: along the arches 0..1 from west to east, and lower chord 0 to top chord 1."""
    span = PIERS[2] - PIERS[0]
    top = np.array(sorted({(round(m[0], 2), m[1]) for g in M["members"] if g["name"] == "top_chord" for m in g["members"]}))
    low = np.array(sorted({(round(m[0], 2), m[1]) for g in M["members"] if g["name"] == "lower_chord" for m in g["members"]}))

    def at(p):
        a, b = np.interp(p[:, 0], low[:, 0], low[:, 1]), np.interp(p[:, 0], top[:, 0], top[:, 1])
        return (p[:, 0] - PIERS[0]) / span, np.clip((p[:, 1] - a) / np.maximum(b - a, 1), 0, 1)

    u0, v0 = at(p0)
    u1, v1 = at(p1)
    return np.stack([u0, v0, u1, v1], 1)


def arches(site):
    s = site.steel
    main = dict(paint="m_steel", pat=(BOLTED, BOLTED, PLAIN), cls=MAIN, group=ARCH)
    thin = dict(paint="m_steel", pat=(PLAIN, PLAIN, PLAIN), group=INNER)
    table = {
        "top_chord": main, "lower_chord": main, "tie": dict(main, group=DARK), "pier_post": main, "end_post": main,
        **{f"verticals_{k}": main for k in ("heavy", "medium", "light")},
        "diagonals_heavy": main, "diagonals": main, "diagonals_light": main,
        "pier_struts": dict(main, paint="m_fresh"),
        "struts_top": dict(thin, cls=MAIN), "struts_mid": dict(thin, cls=BRACE), "struts_low": dict(thin, cls=MAIN),
        "struts_low_arched": dict(thin, paint="m_fresh", cls=MAIN),
        "sway_frames": dict(thin, shape=IBEAM, cls=BRACE), "sway_frames_portal": dict(thin, shape=IBEAM, cls=BRACE),
        "top_laterals": dict(thin, shape=IBEAM, cls=BRACE),
        "floorbeams": dict(paint="m_fresh", shape=IBEAM, pat=(WEB, PLAIN, PLAIN), period=1.4, cls=BRACE),
        "fascia_stringers": dict(paint="m_girder", shape=IBEAM, cls=BRACE),
    }
    normals = {"t": T, "x": X, "h": UP}
    groups(site, M, table, normals, show, skip=("hangers",))
    # Hangers: a rope with a light every foot. In the show they make one screen on each face.
    h = np.array(next(g for g in M["members"] if g["name"] == "hangers")["members"], float)
    lo, hi = np.where(h[:, 1:2] < h[:, 4:5], h[:, :3], h[:, 3:]), np.where(h[:, 1:2] < h[:, 4:5], h[:, 3:], h[:, :3])
    u = (lo[:, 0] - PIERS[0]) / (PIERS[2] - PIERS[0])
    tie = 36.7
    s.bars(lo, hi, T, 0.075, 0.075, shape=ROUND, pat=(LEDS, LEDS, LEDS), period=FT, paint="m_rope", cls=MAIN, group=ROPE,
           show=np.stack([u, (lo[:, 1] - tie) / HANG, u, (hi[:, 1] - tie) / HANG], 1))
    # Socket and shield plate on the outer face of the tie, and the sleeve below the lower chord
    out = np.where(lo[:, 2] > MID, 1.0, -1.0)[:, None] * T
    s.bars(lo + UP * -0.55 + out * 0.36, lo + UP * 0.6 + out * 0.36, T, 0.12, 0.36, paint="galvanised", pat=(BOLTED, PLAIN, PLAIN), cls=MINOR)
    s.bars(hi - UP * 0.9, hi, T, 0.18, 0.18, shape=ROUND, paint="m_steel", cls=MINOR)
    # Interior stringers carry the slab between the floor beams; their number is an estimate
    k = np.arange(-24, 24)
    x = -151.82 + 11.43 * k
    y = lambda q: np.interp(q, L.deso()["i40_arches"][:, 0, 0], L.deso()["i40_arches"][:, 0, 1])
    for o in (-11.0, -8.4, -5.7, -3.0, 3.0, 5.7, 8.4, 11.0):
        a = np.stack([x, y(x) - 0.32 - abs(o) * 0.011, np.full(48, MID + o)], 1)
        b = np.stack([x + 11.43, y(x + 11.43) - 0.32 - abs(o) * 0.011, np.full(48, MID + o)], 1)
        s.bars(a, b, T, 0.2, 0.5, shape=IBEAM, paint="m_girder", cls=MINOR)
    # Gussets on both faces of every node
    for px, py, pz, w, hgt in M["gussets"]["plates"]:
        at = np.array([[px, py, pz]])
        site.solid.show = round(1 + 254 * float(show(at, at)[0, 1])) if py > 37.5 else 0
        for side in (1, -1):
            plate(site.solid, [px, py, pz + side * 0.34], X, UP, (w, hgt), PLATE, "m_steel", T * side)
    site.solid.show = 0
    # A cable on stanchions along both top chords, for the people who paint and inspect it
    top = np.array(next(g for g in M["members"] if g["name"] == "top_chord")["members"], float)
    lift = 0.432 + 0.5
    s.bars(top[:, :3] + UP * lift, top[:, 3:] + UP * lift, T, 0.03, 1.0, shape=SCREEN, pat=(POSTS,) * 3, period=2.857, paint="m_steel", cls=FINE, group=ARCH, show=show(top[:, :3], top[:, 3:]))
    # Light fixtures of the shows, one box per flood
    f = M["lights"]["mighty_lights"]
    for key, size in (("top_chord_floods", 0.42), ("lower_chord_floods", 0.42), ("interior_floods", 0.3)):
        p = np.array(f[key], float)
        s.bars(p - X * size / 2, p + X * size / 2, T, 0.18, 0.34, paint="lamp_head", cls=FINE)
    for p in f["top_chord_floods"]:
        site.light("flood", p, (p[0] - PIERS[0]) / (PIERS[2] - PIERS[0]), 1)
    for p in f["lower_chord_floods"]:
        site.light("flood", p, (p[0] - PIERS[0]) / (PIERS[2] - PIERS[0]), 0)
    # Caged ladder on the river side of Pier B
    a = np.array([PIERS[1] - 1.2, 36.2, SOUTH + 1.9])
    s.bars([a], [a - UP * 21], X, 0.05, 0.7, shape=SCREEN, pat=(TIES,) * 3, period=0.3, paint="m_fresh", cls=FINE)
    s.bars([a + T * 0.45], [a + T * 0.45 - UP * 21], T, 0.05, 0.75, shape=SCREEN, pat=(BATTENS,) * 3, period=1.2, paint="m_fresh", cls=CLOSE)


def cap_rail(site, x, z, y, r, paint="m_steel"):
    q = np.array([[x + r * np.cos(t), y + 0.55, z - r * np.sin(t)] for t in np.linspace(0, 2 * np.pi, 17)])
    site.steel.bars(q[:-1], q[1:], L.right_of(L.directions(q))[:-1], 0.03, 1.1, shape=SCREEN, pat=(POSTS,) * 3, period=1.2, paint=paint, cls=FINE)


def piers(site):
    q = site.solid
    for i, p in enumerate(M["piers"]):
        for part in p["parts"]:
            x, z, y0, y1 = part["X"], part["Z"], part["y0"], part["y1"]
            name = part["part"]
            if part["type"] == "cylinder":
                paint = "bearing" if "bearing" in name else "cap_concrete" if "cap" in name else "tan_concrete"
                n = 28 if "column" in name or "cap" in name else 16
                # the column in three lifts, so that stains and form lines follow its taper
                column(q, x, z, y0, y1, part["r0"], part["r1"], paint, n=n, mat=PAINTED if paint == "bearing" else CONCRETE)
                if "drum" in name:
                    cap_rail(site, x, z, y1, part["r1"] - 0.15)
            else:
                block(q, x, z, y0, y1, part["size_x"] / 2, part["size_z"] / 2, "cap_concrete" if "cap" in name else "tan_concrete")


def west_approach(site, D):
    q, s = site.solid, site.steel
    k = D["i40_girders"]
    under = lambda x: float(np.interp(x, k[:, 0, 0], k[:, 0, 1]))
    for b in M["west_approach"]["bents"]:
        if not (isinstance(b, dict) and "parts" in b):
            continue
        for part in b["parts"]:
            x, z, y0, y1 = part.get("X", b["x"]), part["Z"], part["y0"], part["y1"]
            if part["type"] == "cylinder":
                column(q, x, z, y0, y1, part["r0"], part["r1"], "tan_concrete", n=20 if part["r0"] > 1.5 else 14, top=False)
            else:
                cap = y1 > under(x) - 8
                block(q, x, z, y0, y1, part["size_x"] / 2, part["size_z"] / 2, "cap_concrete" if cap else "tan_concrete")
    piece = lambda a, b, n: L.resample(k, at=np.interp(np.linspace(a, b, n), k[:, 0, 0], L.along(k)))
    # concrete girders on the short spans, one per 2.6 m
    a = piece(-1657.0, -1291.8, 19)
    girders(s, a, [-11.6, -9.0, -6.4, -3.8, 3.8, 6.4, 9.0, 11.6], 1.37, 0.24, "girder_concrete", flange=0.52, pattern=PLAIN, cls=BRACE)
    # plate girders, a pair under each roadway with cross frames
    a = piece(-1291.8, -993.1, 8)
    girders(s, a, [-11.4, -4.4, 4.4, 11.4], 2.0, 0.25, "m_girder", flange=0.5)
    cross(s, piece(-1291.8, -993.1, 43), [(-11.4, -4.4), (4.4, 11.4)], 1.7, 0.45, "m_girder")
    # box girders of the river spans on the Arkansas side
    a = piece(-993.1, -426.14, 49)
    boxes(site, a, [(-10.6, -5.2), (5.2, 10.6)], 3.0, "m_girder")
    cross(s, a, [(-5.2, 5.2)], 2.2, 0.5, "m_girder")


def cross(steel, k, pairs, depth, top, paint, cls=MINOR):
    """X frames between two girders at every station."""
    c = k[:, 0]
    r = L.right_of(L.directions(c))
    for a, b in pairs:
        p, q = c + r * a, c + r * b
        for i, j in ((top, top + depth), (top + depth, top), (top + depth, top + depth)):
            steel.bars(p - UP * i, q - UP * j, L.directions(c), 0.12, 0.12, shape=IBEAM, paint=paint, cls=cls)


def boxes(site, k, pairs, depth, paint):
    """Closed steel boxes with sloping webs, stiffened inside, so they look plain from outside."""
    c = k[:, 0]
    r = L.right_of(L.directions(c))
    for a, b in pairs:
        prof = [[a - 0.25, -0.24], [a + 0.35, -0.24 - depth], [b - 0.35, -0.24 - depth], [b + 0.25, -0.24]]
        site.solid.sweep(c, r, prof, PAINTED, paint, flip=True)


THREE = lambda e, w: [
    (C, 0.95, 0.12, YELLOW, -1e4, 1e4), (C, 5.02, 0.12, DASHED, -1e4, 1e4), (C, 8.67, 0.12, DASHED, -1e4, 1e4), (C, e, 0.12, WHITE, -1e4, 1e4),
    (C, -0.95, 0.12, YELLOW, -1e4, 1e4), (C, -4.73, 0.12, DASHED, -1e4, 1e4), (C, -8.23, 0.12, DASHED, -1e4, 1e4), (C, -w, 0.12, WHITE, -1e4, 1e4)]


def decks(site, D):
    q, s, lay = site.solid, site.steel, site.layouts
    plain = lay.add("i40_plain", [])
    main = lay.add("i40_three", THREE(12.35, 11.85))
    west = lay.add("i40_embankment", [
        (C, 1.5, 0.12, YELLOW, -1e4, 1e4), (C, 5.2, 0.12, DASHED, -1e4, 1e4), (C, 8.9, 0.12, DASHED, -1e4, 1e4), (C, 12.6, 0.12, WHITE, -1e4, 1e4),
        (C, -1.5, 0.12, YELLOW, -1e4, 1e4), (C, -5.2, 0.12, DASHED, -1e4, 1e4), (C, -8.9, 0.12, DASHED, -1e4, 1e4), (C, -12.6, 0.12, WHITE, -1e4, 1e4)])
    at = lambda n, step: L.resample(D[n], step)
    v = at("i40_relief_viaduct", 12.0)
    deck(q, v, west, surface=ASPHALT, parapet=(0.81, 0.81), edge=0.42)
    barrier(q, v[:, 0])
    girders(s, v[::1], [-13.4, -10.6, -7.8, -5.0, -2.0, 2.0, 5.0, 7.8, 10.6, 13.4], 1.1, 0.24, "girder_concrete", flange=0.45, pattern=PLAIN)
    e = at("i40_embankment", 15.0)
    e = e + UP * 0.1  # clear of the terrain mesh, which follows the same measured surface
    deck(q, e, west, surface=ROAD, parapet=(0, 0), sides=(False, False), slab=1.2)
    barrier(q, e[:, 0])
    g = at("i40_girders", 5.1)
    deck(q, g, main, parapet=(0.81, 0.81))
    barrier(q, g[:, 0])
    a = at("i40_arches", 5.715)
    deck(q, a, main, parapet=(0.58, 0.58), slab=0.2)
    barrier(q, a[:, 0], height=0.72)
    # pipe rail on the parapets of the arches, posts at the quarter points of each panel
    for side in (1, 2):
        out = (a[:, side] - a[:, 0]) * [1, 0, 1]
        p = a[:, side] + unit(out) * 0.3 + UP * (0.58 + 0.18)
        s.bars(p[:-1], p[1:], T, 0.06, 0.36, shape=SCREEN, pat=(POSTS,) * 3, period=2.857, paint="galvanised", cls=MINOR)
    # joints: dark steel fingers across the road
    for x in (*PIERS[::2], -993.1, -1291.8, 339.0):
        n = next(n for n in ("i40_girders", "i40_arches", "i40_trunk") if D[n][0, 0, 0] - 0.5 <= x <= D[n][-1, 0, 0] + 0.5)
        k = L.resample(D[n], at=np.interp([x - 0.35, x + 0.35], D[n][:, 0, 0], L.along(D[n])))
        for a0, b0 in ((2, 0), (0, 1)):
            pos = np.stack([k[:, a0], k[:, b0]], 1) + UP * 0.012
            w = np.linalg.norm(pos[0, 1] - pos[0, 0])
            q.grid(pos, [[[0, 0], [0, w]], [[0.7, 0], [0.7, w]]], JOINT, "galvanised")


def tennessee(site, D):
    q, s, lay = site.solid, site.steel, site.layouts
    at = lambda n, step: L.resample(D[n], step)
    # The exit lanes leave on the south side and the entrance joins on the north side; the closed shoulders are hatched.
    trunk = lay.add("i40_trunk", THREE(12.35, 11.85)[:3] + [(C, 12.35, 0.12, DOTTED, 60, 1e4), (C, 12.35, 0.12, WHITE, -1e4, 60), (R, 1.4, 0.12, WHITE, 60, 1e4), (C, 16.1, 0.12, DASHED, 150, 1e4), *THREE(12.35, 11.85)[4:]])
    a_ = lay.add("i40_main_a", THREE(12.35, 11.85)[:2] + [(C, 8.67, 0.12, WHITE, -1e4, 1e4), (R, 0.4, 4.6, HATCH, -1e4, 1e4), *THREE(12.35, 11.85)[4:7], (C, -11.85, 0.12, DOTTED, -1e4, 1e4), (LEFT, 1.2, 0.12, WHITE, -1e4, 1e4)])
    two = lay.add("i40_two", [(C, 0.95, 0.12, YELLOW, -1e4, 1e4), (C, 4.7, 0.12, DASHED, -1e4, 1e4), (C, 8.4, 0.12, WHITE, -1e4, 1e4), (C, -0.95, 0.12, YELLOW, -1e4, 1e4), (C, -4.7, 0.12, DASHED, -1e4, 1e4), (C, -8.4, 0.12, WHITE, -1e4, 1e4)])
    end = lay.add("i40_main_c", [(C, 0.95, 0.12, YELLOW, -1e4, 1e4), (C, 4.65, 0.12, DASHED, -1e4, 1e4), (C, 8.35, 0.12, DASHED, -1e4, 1e4), (R, 2.4, 0.12, WHITE, -1e4, 1e4), (C, -0.95, 0.12, YELLOW, -1e4, 1e4), (C, -4.65, 0.12, DASHED, -1e4, 1e4), (C, -8.35, 0.12, DASHED, -1e4, 1e4), (LEFT, 2.4, 0.12, WHITE, -1e4, 1e4)])
    one = lay.add("ramp_one", [(LEFT, 1.0, 0.12, YELLOW, -1e4, 1e4), (R, 2.4, 0.12, WHITE, -1e4, 1e4)])
    pair = lay.add("ramp_two", [(LEFT, 0.6, 0.12, YELLOW, -1e4, 1e4), (C, 0, 0.12, DASHED, -1e4, 1e4), (R, 0.6, 0.12, WHITE, -1e4, 1e4)])
    stub = lay.add("ramp_none", [])
    which = {
        "i40_trunk": trunk, "i40_main_a": a_, "i40_main_b": two, "i40_main_c": end,
        "i40_eb_exit_a": pair, "i40_eb_exit_b": pair, "i40_eb_exit_c": one, "i40_eb_stub": stub, "i40_eb_front": pair,
        "i40_wb_common": pair, "i40_wb_loop": one, "i40_entrance": stub, "i40_wb_north_a": pair, "i40_wb_north_b": pair,
        "i40_eb_entrance": one, "i40_wb_exit": one}
    # Edges that open onto the neighbouring piece have no parapet: found by looking for another deck beside them.
    flat = [np.concatenate([D[n][:, 1], D[n][::-1, 2]])[:, [0, 2]] for n in which]
    from shapely import Polygon, contains_xy
    polys = {n: Polygon(f).buffer(0.0) for n, f in zip(which, flat)}
    for n, layout in which.items():
        k = at(n, 5.0)
        c, r, l = k[:, 0], k[:, 1], k[:, 2]
        out = unit((r - l) * [1, 0, 1])
        beside = lambda p: np.any([contains_xy(g, p[:, 0], p[:, 2]) for m, g in polys.items() if m != n], 0)
        open_r, open_l = beside(r + out * 0.9), beside(l - out * 0.9)
        runs(site, k, layout, open_r, open_l, ramp=n not in ("i40_trunk", "i40_main_a", "i40_main_b", "i40_main_c"))
        if n in ("i40_trunk", "i40_main_a", "i40_main_b", "i40_main_c"):
            line = c if n != "i40_main_c" else c[c[:, 0] < 1207]
            barrier(q, line)
            for part, depth in deep(L.resample(k, 12.0)):
                girders(s, part, main_girders, depth, 0.25, "m_girder", flange=0.6, cls=MAIN)
        elif n not in ("i40_entrance",):
            girders(s, L.resample(k, 9.0), lambda a, b: [a * 0 + 0.0, a - 1.2, 1.2 - b], 1.55, 0.25, "m_girder", flange=0.45, cls=BRACE)
        if n == "i40_eb_stub":
            end_face(q, k, -1, 1.9, "deck_concrete", 1)


def deep(k):
    """Girders are 2.95 m deep over the harbour and 1.5 m from bent E1 on (measured)."""
    i = int(np.searchsorted(k[:, 0, 0], M["tennessee_approach"].get("deep_until_X", 562.0)))
    if i < 1:
        return [(k, 1.5)]
    if i >= len(k):
        return [(k, 2.95)]
    return [(k[:i + 1], 2.95), (k[i:], 1.5)]


def main_girders(right, left):
    """Outer webs 1.2 m inside the deck edge, the rest spread evenly between them."""
    n = 6
    return [(1 - t) * (right - 1.2) + t * (1.2 - left) for t in np.linspace(0, 1, n)]


def runs(site, k, layout, open_r, open_l, ramp):
    """The same deck cut where a parapet begins or ends."""
    n = len(k)
    state = list(zip(open_r.tolist(), open_l.tolist()))
    s = L.along(k)
    i = 0
    while i < n - 1:
        j = i + 1
        while j < n - 1 and state[j] == state[i]:
            j += 1
        a, b = state[i]
        h = 0.81
        deck(site.solid, k[i:j + 1], layout, parapet=(h, h), sides=(not a, not b), s0=s[i], concrete="deck_concrete")
        i = j


def tennessee_piers(site, D):
    q = site.solid
    done = []
    for p in M["tennessee_approach"]["piers"]:
        bent_parts(site, p, "blue_grey", X, n=20)
        done += [(c["X"], c["Z"]) for c in p["parts"]]
    done = np.array(done)
    # Ramps and the east end: single columns with a hammerhead about every 35 m. Their places are an estimate, kept off the roads below.
    from .under import clear_of_roads
    for n, step in (("i40_eb_exit_b", 36), ("i40_eb_exit_c", 34), ("i40_eb_stub", 30), ("i40_eb_front", 34), ("i40_wb_common", 38), ("i40_wb_loop", 34), ("i40_wb_north_a", 36), ("i40_wb_north_b", 34), ("i40_eb_entrance", 34), ("i40_wb_exit", 34), ("i40_main_c", 32)):
        k = D[n]
        total = L.along(k)[-1]
        for t in np.arange(step * 0.6, total - 6, step):
            best = None
            for d in (0, 3, -3, 6, -6, 9, -9):
                if not 2 < t + d < total - 2:
                    continue
                a = L.resample(k, at=np.array([t + d - 0.5, t + d + 0.5]))
                c, r, l = a.mean(0)
                if clear_of_roads(c[0], c[2], 2.6):
                    best = (c, r, l, unit((a[1, 0] - a[0, 0]) * [1, 0, 1]))
                    break
            if best is None:
                continue
            c, r, l, f = best
            if len(done) and np.min(np.hypot(done[:, 0] - c[0], done[:, 1] - c[2])) < 13:
                continue
            g = sample_ground(site.ground, c[0], c[2])
            depth = 1.55 + 0.25
            mid = (r + l) / 2
            wide = np.linalg.norm((r - l)[[0, 2]])
            top = min(r[1], l[1]) - depth - 0.12
            if top - g < 2.2:
                continue
            ax = (f[0], f[2])
            block(q, mid[0], mid[2], top - 1.5, top, 1.0, wide / 2 - 0.7, "cap_concrete", ax=ax)
            side = np.array([-f[2], f[0]])
            feet = [0.0] if wide < 12 else [-wide / 4, wide / 4]
            for o in feet:
                column(q, mid[0] + side[0] * o, mid[2] + side[1] * o, g - 1.5, top - 1.5, 1.1, 1.1, "blue_grey", n=16, top=False)
            done = np.vstack([done, [c[0], c[2]]])
    # Abutment where the deck reaches the hill
    k = D["i40_main_c"]
    e = k[-1]
    g = sample_ground(site.ground, e[0][0], e[0][2])
    f = unit((k[-1, 0] - k[-2, 0]) * [1, 0, 1])
    mid = (e[1] + e[2]) / 2
    block(q, mid[0] + f[0], mid[2] + f[2], min(g, e[0][1] - 4) - 4, e[:, 1].min() - 0.3, 1.0, np.linalg.norm((e[1] - e[2])[[0, 2]]) / 2 + 0.4, "cap_concrete", ax=(f[0], f[2]))


def lamps(site, D):
    foot = {}
    names = [n for n in D if n.startswith("i40_") and n not in ("i40_embankment", "i40_relief_viaduct")]
    edge = np.concatenate([L.resample(D[n], 1.0)[:, i] for n in names for i in (1, 2)])
    poles = [(p["X"], p["Z"], p["lamp_Y"]) for p in M["lights"]["roadway"]["poles"]]
    for x, z, y in poles:
        p = np.array([x, y, z])
        d = np.hypot(edge[:, 0] - x, edge[:, 2] - z)
        i = int(np.argmin(d + np.abs(edge[:, 1] - (y - 10.7)) * 3))
        e = edge[i]
        away = unit((e - p) * [1, 0, 1]) if d[i] > 0.5 else T
        f = e + away * 0.28 + UP * 0.75
        head = np.array([x, y, z])
        if np.linalg.norm((head - f)[[0, 2]]) > 4.2:  # arms are about three metres long
            head = f + unit((head - f) * [1, 0, 1]) * 3.4
            head[1] = y
        lamp_post(site.steel, site.solid, f, head, lamps=site.lamps, candela=4200.0, cls=BRACE)
        site.light("road", head + UP * -0.1)


def gantries(site, D):
    s = site.steel
    road = np.concatenate([D[n] for n in ("i40_embankment", "i40_girders", "i40_trunk", "i40_main_a", "i40_main_b")])
    h = lambda x: float(np.interp(x, road[:, 0, 0], road[:, 0, 1]))
    truss_gantry(site, (265.7, -898.0), (265.7, -878.4), 45.51, 46.91, (0.0, 1.0), h(265.7) - 0.2)
    truss_gantry(site, (442.7, -868.4), (442.7, -854.5), 44.21, 45.41, (0.0, 1.0), 37.0)
    truss_gantry(site, (587.0, -838.5), (580.0, -825.7), 41.7, 43.0, (0.0, 1.0), 32.0)
    # Over the Arkansas approach, extents and heights from the lidar points
    for x, a, b, lo, hi, legs in ((-1284.7, -910.1, -884.9, 7.8, 9.3, (0.0, 1.0)), (-2701.0, -917.5, -897.1, 7.6, 8.8, (0.0, 1.0)), (-2983.0, -895.8, -879.5, 7.9, 9.1, (0.0, 1.0)), (-2111.8, -921.6, -910.3, 7.6, 8.4, (0.0,)), (-3353.0, -920.0, -900.0, 7.7, 8.9, (0.0, 1.0))):
        y = h(x) if x > L.VIADUCT_EAST else float(np.interp(x, D["i40_embankment"][:, 0, 0], D["i40_embankment"][:, 0, 1]))
        truss_gantry(site, (x, a), (x, b), y + lo, y + hi, legs, y - 0.6)


def signs(site, D):
    """Text and place from the survey; the layout of each panel is drawn in signs.py."""
    names = {"Tennessee Welcomes You": "tennessee", "Welcome to Arkansas / The Natural State / Buckle Up For Safety": "arkansas", "Mississippi River": "river", "I-40 East Nashville": "nashville", "Riverside Dr / Front St, North, South, Exit 1, Welcome Center": "riverside", "South Front St / Riverside Dr / Welcome Center": "south_front", "North Front St": "north_front", "EXIT 1": "exit1"}
    for g in M["signs"]:
        z0, z1 = g["z_range"]
        y0, y1 = g["y_range"]
        west = g["faces"] == "west"
        x = g["X0"] + (-0.45 if west else 0.45)
        # seen from the west, north is on the left
        a, b = (z0, z1) if west else (z1, z0)
        site.signs.append([names[g["text"]], [x, y0, a], [0, 0, b - a], [0, y1 - y0, 0]])
        n = X * (-1 if west else 1)
        for t in (0.25, 0.75):  # brackets behind the panel
            p = np.array([x - n[0] * 0.12, y0, a + (b - a) * t])
            site.steel.bars([p], [p + UP * (y1 - y0)], X, 0.12, 0.1, shape=IBEAM, paint="galvanised", cls=FINE)
    e = D["i40_trunk"]
    for text in M["clearance_boards"]:
        y, x, z, w, h = text["Y"], text["X"], text["Z"], text["w"], text["h"]
        # on the river face of the south column of Pier C
        o = np.array([x - 0.35, y - h / 2, z - w / 2])
        site.signs.append([f"board_{text['text']}", o.tolist(), [0, 0, w], [0, h, 0]])
        for t in (0.15, 0.85):
            p = o + np.array([0.12, 0.2, w * t])
            site.steel.bars([p], [p + X * 0.9], UP, 0.08, 0.08, paint="galvanised", cls=CLOSE)
    # Marker for the exit gore
    site.steel.bars([[371.0, 38.8, -882.4], [371.0, 38.8, -881.4]], [[371.0, 42.2, -882.4], [371.0, 42.2, -881.4]], X, 0.1, 0.1, shape=IBEAM, paint="galvanised", cls=FINE)


def marks(site):
    """Navigation and obstruction lights, and where a click hits the bridge."""
    li = M["lights"]
    for p in li["obstruction"]["positions"]:
        site.light("beacon", p)
    for p in li["navigation"]["red"]:
        site.light("red", p, 0, -1 if p[2] < MID else 1)
    for p in li["navigation"]["green"]:
        site.light("green", p, 0, -1 if p[2] < MID else 1)


def build(site):
    paints(site.paints)
    D = L.deso()
    s = site.steel
    site.solid.channel = ROAD_CHANNEL
    s.zone([PIERS[0], 0, MID], X, T, "deso", ROAD_CHANNEL)
    arches(site)
    piers(site)
    s.zone([PIERS[0], 0, MID], X, T, "deso", ROAD_CHANNEL)
    decks(site, D)
    west_approach(site, D)
    s.zone([120, 0, MID], X, T, "deso", ROAD_CHANNEL)
    tennessee(site, D)
    tennessee_piers(site, D)
    lamps(site, D)
    gantries(site, D)
    signs(site, D)
    marks(site)
    return D
