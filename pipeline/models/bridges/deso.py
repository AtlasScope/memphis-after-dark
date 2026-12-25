"""Hernando de Soto Bridge (I-40, 1973): two tied arches, the approaches on both banks and the ramps."""
import numpy as np

from . import lines as L
from . import repair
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
    # against a white trailer in a photograph of February 2023: pale where the paint has chalked, greener where rain runs
    p.add("m_steel", [151, 161, 156], rough=0.62, rust=0.2, chalk=0.8)
    p.add("m_plate", [122, 146, 132], rough=0.6, rust=0.2, chalk=0.55)
    p.add("m_fresh", [92, 117, 106], rough=0.5, rust=0.12, chalk=0.25)
    p.add("m_girder", [128, 140, 132], rough=0.55, rust=0.16, chalk=0.5)
    p.add("m_rope", [118, 124, 124], rough=0.5, metal=0.5, rust=0.2)
    p.add("galvanised", [136, 140, 140], rough=0.5, metal=0.5, rust=0.12)
    p.add("handrail", [84, 92, 88], rough=0.6, rust=0.2)
    p.add("lamp_post", [146, 150, 150], rough=0.45, metal=0.6, rust=0.1)
    p.add("lamp_head", [120, 122, 120], rough=0.5, rust=0.0)
    p.add("gantry", [104, 92, 78], rough=0.75, metal=0.2, rust=0.6)
    p.add("deck_concrete", [142, 135, 122], rough=0.9)
    p.add("barrier", [146, 138, 124], rough=0.9)
    p.add("median", [126, 118, 104], rough=0.92)
    p.add("deck_under", [118, 113, 103], rough=0.95)
    p.add("tan_concrete", [158, 138, 111], rough=0.92)  # columns and ribs of 1973, brown with age
    p.add("wall_concrete", [157, 147, 130], rough=0.92)  # the walls between them, greyer and newer
    p.add("cap_concrete", [160, 153, 139], rough=0.9)
    p.add("blue_grey", [150, 162, 170], rough=0.85)
    p.add("girder_concrete", [150, 139, 119], rough=0.92)
    p.add("bearing", [94, 128, 111], rough=0.55, chalk=0.2)
    p.add("drain", [196, 198, 194], rough=0.6)
    p.add("sign_yellow", [226, 178, 30], rough=0.5, rust=0.0, chalk=0.2)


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
        "pier_struts": dict(main, paint="m_girder"),
        "struts_top": dict(thin, cls=MAIN), "struts_mid": dict(thin, cls=BRACE), "struts_low": dict(thin, cls=MAIN),
        "struts_low_arched": dict(thin, cls=MAIN), "sway_frames": dict(thin, cls=BRACE), "sway_frames_portal": dict(thin, cls=BRACE),
        "top_laterals": dict(thin, cls=BRACE),
        "floorbeams": dict(paint="m_fresh", shape=IBEAM, pat=(WELDED, PLAIN, PLAIN), period=1.4, cls=BRACE),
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
        a = np.stack([x, y(x) - 0.53 - abs(o) * 0.011, np.full(48, MID + o)], 1)
        b = np.stack([x + 11.43, y(x + 11.43) - 0.53 - abs(o) * 0.011, np.full(48, MID + o)], 1)
        s.bars(a, b, T, 0.2, 0.53, shape=IBEAM, paint="m_girder", cls=MINOR, under=True)
    gussets(site)
    # A cable on thin posts along both top chords, for the people who paint and inspect it
    top = np.array(next(g for g in M["members"] if g["name"] == "top_chord")["members"], float)
    a, b = top[:, :3] + UP * 1.33, top[:, 3:] + UP * 1.33
    s.bars(a, b, UP, 0.022, 0.022, shape=ROUND, paint="handrail", cls=FINE)
    for t in (0.0, 0.25, 0.5, 0.75):
        p = a + (b - a) * t
        s.bars(p - UP * 0.92, p + UP * 0.03, X, 0.05, 0.05, paint="handrail", cls=FINE)
    # Light fixtures of the shows, one box per flood
    f = M["lights"]["mighty_lights"]
    for key, size in (("top_chord_floods", 0.42), ("lower_chord_floods", 0.42), ("interior_floods", 0.3)):
        p = np.array(f[key], float)
        s.bars(p - X * size / 2, p + X * size / 2, T, 0.18, 0.34, paint="lamp_head", cls=FINE)
    for p in f["top_chord_floods"]:
        site.light("flood", p, (p[0] - PIERS[0]) / (PIERS[2] - PIERS[0]), 1)
    for p in f["lower_chord_floods"]:
        site.light("flood", p, (p[0] - PIERS[0]) / (PIERS[2] - PIERS[0]), 0)
    # Caged ladder from the top of Pier B to the deck, beside both trusses
    for z, out_ in ((SOUTH, 1.0), (NORTH_Z, -1.0)):
        a = np.array([PIERS[1] + 2.1, 34.6, z + out_ * 1.35])
        s.bars([a], [a + UP * 5.0], T, 0.05, 0.5, shape=SCREEN, pat=(TIES,) * 3, period=0.3, paint="bearing", cls=MINOR)
        s.bars([a + T * out_ * 0.35 + UP * 1.6], [a + T * out_ * 0.35 + UP * 5.6], T, 0.75, 0.7, shape=OPEN, pat=(BATTENS,) * 3, period=0.75, paint="bearing", cls=MINOR)


def gussets(site):
    """Plates on both faces of every node, cut as photographs show them. On the top chord they are as deep as the chord
    and taper below it to where the web members enter. On the lower chord they are the hull of three things: the sides
    of the chord, the seat of the web members above it and the lug below that holds the hanger."""
    from shapely import MultiPoint

    q = site.solid
    nodes = {k: np.array(sorted({(round(p[0], 2), p[1]) for m in next(g for g in M["members"] if g["name"] == k)["members"] for p in (m[:3], m[3:])})) for k in ("top_chord", "lower_chord")}
    depth = M["sections"][next(g for g in M["members"] if g["name"] == "top_chord")["section"]]["d"] / 2
    for px, py, pz, w, hgt in M["gussets"]["plates"]:
        kind, line = min(nodes.items(), key=lambda x: abs(np.interp(px, x[1][:, 0], x[1][:, 1]) - py))
        before, at_, after = np.interp([px - 6, px, px + 6], line[:, 0], line[:, 1])
        along = unit(np.array([12.0, after - before, 0.0]))
        up = np.cross(T, along)
        here = np.array([[px, py, pz]])
        q.show = round(1 + 254 * float(show(here, here)[0, 1])) if py > 37.5 else 0
        for side in (1, -1):
            c = np.array([px, at_, pz + side * 0.34])
            if min(abs(px - x) for x in PIERS) < 0.2 and py < 38:
                bearing_plates(q, np.array([px, py, pz + side * 0.34]), w, hgt, side)
            elif kind == "top_chord":
                half = w / 2 + 0.05
                ring_ = [c + along * u + up * v for u, v in ((-half, -depth), (-half, depth - 0.01), (half, depth - 0.01), (half, -depth), (0.74, -depth - 1.3), (-0.74, -depth - 1.3))]
                edge_plate(q, ring_, T * side, "m_steel", (half, 1.15))
            else:
                k = (w / 2 + 0.2) / 1.6
                pts = [along * u * 1.6 * k + up * v * depth for u in (1, -1) for v in (1, -1)]
                pts += [X * u * 0.5 - UP * (1.72 if abs(px - PIERS[1]) > 1 else 1.2) for u in (1, -1)] + [X * u * 0.95 * k + UP * 1.35 * k for u in (1, -1)]
                hull = np.array(MultiPoint([(p[0], p[1]) for p in pts]).convex_hull.exterior.coords)[:-1]
                edge_plate(q, [c + X * x + UP * y for x, y in hull], T * side, "m_steel", (1.6 * k, 1.5))
    q.show = 0


def edge_plate(solid, ring_, n, paint, half, thick=0.03):
    """A flat plate of any outline, facing n, with its rim."""
    r = np.array(ring_, float)
    outline_plate(solid, r + n * thick, n, PLATE, paint, half)
    c = r.mean(0)
    for a, b in zip(r, np.roll(r, -1, 0)):
        if np.dot(np.cross(b - a, n), (a + b) / 2 - c) < 0:
            a, b = b, a
        solid.quad(a, b, b + n * thick, a + n * thick, PLATE, paint, uv=[[9, 9]] * 4)


def bearing_plates(q, c, w, hgt, side):
    """Where a truss stands on its bearing. In the middle of the bridge both arches come down on one node: green plates
    behind one another, each a little smaller than the one behind it, cut like a bell. At the ends it is a box."""
    if abs(c[0] - PIERS[1]) < 0.2:
        for i, off in enumerate((0.0, 0.2, 0.4, 0.6, 0.8)):
            e = c + T * side * off
            half, top = 2.95 - 0.26 * i, 1.9 - 0.24 * i
            ring_ = [e + X * u * half + UP * v for u, v in ((-1.0, -1.35), (-0.96, 0.1), (-0.84, top * 0.55), (-0.6, top * 0.9), (-0.34, top), (0.34, top), (0.6, top * 0.9), (0.84, top * 0.55), (0.96, 0.1), (1.0, -1.35))]
            edge_plate(q, ring_, T * side, "m_plate", (9.0, 9.0), thick=0.035)
    else:
        inward = 1.0 if c[0] < PIERS[1] else -1.0
        plate(q, c + X * inward * 0.35 + UP * 0.1, X, UP, (w * 0.86, hgt * 0.8), PLATE, "m_plate", T * side, cut=0.06)


def cap_rail(site, x, z, y, r, paint="bearing"):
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
                block(q, x, z, y0, y1, part["size_x"] / 2, part["size_z"] / 2, "cap_concrete" if "cap" in name else "tan_concrete" if "rib" in name else "wall_concrete")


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
            steel.bars(p - UP * i, q - UP * j, L.directions(c), 0.12, 0.12, shape=IBEAM, paint=paint, cls=cls, under=True)


def boxes(site, k, pairs, depth, paint):
    """Closed steel boxes with sloping webs, stiffened inside, so they look plain from outside."""
    c = k[:, 0]
    r = L.right_of(L.directions(c))
    for a, b in pairs:
        prof = [[a - 0.25, -0.24], [a + 0.35, -0.24 - depth], [b - 0.35, -0.24 - depth], [b + 0.25, -0.24]]
        site.solid.sweep(c, r, prof, PAINTED, paint, flip=True)


# Painted lines, read off the aerial picture of June 2025 after taking out the lean of the high decks in it (15.3 m to
# the west and 1.7 m to the south at 39 m). Offsets are good to about 0.3 m, ends to about 2 m.
EAST = [(C, 0.95, 0.12, YELLOW, *ALL), (C, 4.97, 0.12, DASHED, *ALL)]
WEST = [(C, -0.95, 0.12, YELLOW, *ALL), (C, -4.75, 0.12, DASHED, *ALL)]
PLAIN_THREE = EAST + [(C, 8.65, 0.12, DASHED, *ALL), (C, 12.35, 0.12, WHITE, *ALL)]
WEST_THREE = WEST + [(C, -8.3, 0.12, DASHED, *ALL), (C, -11.95, 0.12, WHITE, *ALL)]


def decks(site, D):
    q, s, lay = site.solid, site.steel, site.layouts
    at = lambda n, step: L.resample(D[n], step)
    v = at("i40_relief_viaduct", 12.0)
    three = lay.add(PLAIN_THREE + WEST_THREE, BANK)
    deck(q, v, lay.add(PLAIN_THREE + WEST_THREE, RELIEF), surface=ASPHALT, parapet=(0.81, 0.81), edge=0.42)
    barrier(q, v[:, 0])
    girders(s, v[::1], [-13.4, -10.6, -7.8, -5.0, -2.0, 2.0, 5.0, 7.8, 10.6, 13.4], 1.1, 0.24, "girder_concrete", flange=0.45, pattern=PLAIN)
    e = at("i40_embankment", 15.0)
    e = e + UP * 0.1  # clear of the terrain mesh, which follows the same measured surface
    wide = lay.add(PLAIN_THREE + WEST + [(C, -8.5, 0.12, DASHED, *ALL), (C, -12.4, 0.12, DOTTED, *ALL), (C, -15.8, 0.12, WHITE, *ALL)], BANK)
    for i, j, look in ((0, 42, wide), (42, 86, three), (86, 111, wide), (111, len(e) - 1, three)):  # an entrance and an exit of the next junction
        deck(q, e[i:j + 1], look, surface=ROAD, parapet=(0, 0), sides=(False, False), slab=1.2, s0=L.along(e)[i])
    barrier(q, e[:, 0])
    main = lay.add(PLAIN_THREE + WEST_THREE, RIVER)
    # Over the river wide dots warn that the right lane will leave at Exit 1; they join 26 m before the last pier
    exit_only = lay.add(EAST + [(C, 8.67, 0.2, DOTTED, -1e4, 517), (C, 8.67, 0.2, WHITE, 521, 1e4), (C, 12.35, 0.12, WHITE, *ALL)] + WEST_THREE, RIVER)
    g = at("i40_girders", 5.1)
    deck(q, g, main, parapet=(0.81, 0.81))
    barrier(q, g[:, 0], "median")
    a = at("i40_arches", 5.715)
    deck(q, a, exit_only, parapet=(0.63, 0.63), slab=0.25)
    barrier(q, a[:, 0], "median", height=0.76)
    # pipe rail on the parapets of the arches, posts at the quarter points of each panel
    for side in (1, 2):
        out = (a[:, side] - a[:, 0]) * [1, 0, 1]
        p = a[:, side] + unit(out) * 0.3 + UP * (0.63 + 0.18)
        s.bars(p[:-1], p[1:], T, 0.06, 0.36, shape=SCREEN, pat=(POSTS,) * 3, period=2.857, paint="galvanised", cls=MINOR)
    # Joints. At both ends of the arches steel fingers reach across the lanes in a dark band two metres wide, from edge
    # line to edge line; the others are a hand's breadth of rubber and steel.
    for x, half in ((PIERS[0], 0.95), (PIERS[2], 0.95), (-993.1, 0.22), (-1291.8, 0.22), (339.0, 0.3)):
        n = next(n for n in ("i40_girders", "i40_arches", "i40_trunk") if D[n][0, 0, 0] - 0.5 <= x <= D[n][-1, 0, 0] + 0.5)
        ends = [D[m] for m in ("i40_girders", "i40_arches", "i40_trunk") if D[m][0, 0, 0] - 1 <= x + half and x - half <= D[m][-1, 0, 0] + 1]
        k = np.concatenate([L.resample(D[n], at=np.interp([max(x - half, D[n][0, 0, 0]), min(x + half, D[n][-1, 0, 0])], D[n][:, 0, 0], L.along(D[n])))])
        if len(ends) > 1:  # the band lies on two pieces of deck
            k = np.stack([np.stack([[np.interp(q_, np.concatenate([d[:, 0, 0] for d in ends]), np.concatenate([d[:, i, j] for d in ends])) for j in range(3)] for i in range(3)]) for q_ in (x - half, x + half)])
        for a0 in (1, 2):
            c, e = k[:, 0], k[:, a0]
            f = unit((e - c) * [1, 0, 1])
            wide = np.linalg.norm((e - c)[:, [0, 2]], axis=1)
            on = lambda d: c + (e - c) * (d / wide)[:, None] + UP * 0.012
            near, far_ = on(np.full(2, 0.62)), on(np.minimum(12.4, wide - 0.1))
            pos = np.stack([far_, near], 1) if a0 == 2 else np.stack([near, far_], 1)
            w = np.linalg.norm(pos[0, 1] - pos[0, 0])
            q.grid(pos, [[[0, 0, half, 0], [0, w, half, 0]], [[2 * half, 0, half, 0], [2 * half, w, half, 0]]], JOINT, "galvanised")


def tennessee(site, D):
    q, s, lay = site.solid, site.steel, site.layouts
    at = lambda n, step: L.resample(D[n], step)
    # Exit 1: the right lane of the arches leaves, the middle one splits, and chevrons fill the wedge between them
    trunk = lay.add(EAST + [
        (C, 8.67, 0.2, WHITE, 0, 42, 9.15), (C, 9.15, 0.2, WHITE, 42, 82, 11.5), (C, 11.5, 0.2, WHITE, 82, 132, 13.2), (R, 4.95, 0.2, WHITE, 132, 1e4),
        (R, 0.95, 0.12, WHITE, *ALL), (C, 8.8, 0.2, WHITE, 121, 1e4), (C, 8.9, 0.12, DOTTED, 125, 156, 10.7), (R, 9.0, 0.2, WHITE, 156, 1e4),
        (C, 8.8, 1.9, CHEVRONS, 155, 208, 8.8, 8.0), (C, 8.8, 4.7, HATCH, 212, 1e4),
    ] + WEST + [(C, -8.3, 0.12, DASHED, -1e4, 212), (C, -8.35, 0.12, WHITE, 212, 1e4), (LEFT, 1.2, 0.12, WHITE, *ALL)], CITY, (C, 1.2, 3.72, 2))
    a_ = lay.add(EAST + [(C, 8.7, 0.2, WHITE, *ALL), (C, 8.8, 4.8, HATCH, *ALL)] + WEST + [
        (C, -8.35, 0.12, WHITE, *ALL), (C, -8.5, 0.12, WHITE, 0, 58, -12.0), (LEFT, 5.85, 0.12, DASHED, *ALL), (LEFT, 1.2, 0.12, WHITE, *ALL)], CITY, (C, 1.2, 3.72, 2))
    two = lay.add(EAST + [
        (C, 8.65, 0.2, WHITE, *ALL), (C, 8.8, 4.8, HATCH, 0, 133, 8.8, 3.0),
    ] + WEST + [(C, -8.35, 0.2, WHITE, *ALL), (C, -10.9, 2.5, HATCH, 345, 392, -13.4, 5.0), (C, -13.4, 5.0, HATCH, 392, 1e4)], CITY, (C, 1.2, 3.72, 2))
    end = lay.add(EAST + [
        (C, 9.0, 0.2, WHITE, -1e4, 118), (C, 8.65, 0.12, DASHED, 126, 1e4), (C, 13.2, 0.2, WHITE, 0, 60, 9.8), (C, 9.8, 0.2, WHITE, 60, 85, 9.0),
        (C, 9.0, 3.6, CHEVRONS, 17, 64, 9.0, 0.7), (R, 1.9, 0.12, WHITE, -1e4, 60), (R, 1.9, 0.12, WHITE, 60, 110, 3.4), (R, 3.4, 0.12, WHITE, 110, 260, 3.0),
    ] + WEST + [
        (C, -8.5, 0.2, WHITE, -1e4, 157), (C, -8.7, 0.12, DASHED, 157, 1e4), (C, -17.4, 0.2, WHITE, 0, 53, -10.7), (C, -10.7, 0.2, WHITE, 53, 95, -8.6),
        (C, -15.2, 6.7, BACKWARDS, 17, 53, -10.7, 2.2), (C, -10.7, 2.2, BACKWARDS, 53, 95, -8.7, 0.2), (C, -14.5, 5.9, HATCH, -1e4, 10),
        (LEFT, 1.6, 0.12, WHITE, -1e4, 60), (LEFT, 1.7, 0.12, WHITE, 60, 137, 3.4), (LEFT, 3.4, 0.12, WHITE, 137, 1e4)], CITY, (C, 1.2, 3.72, 2))
    exit_a = lay.add([
        (R, 0.95, 0.12, WHITE, *ALL), (R, 4.95, 0.12, DASHED, *ALL), (R, 8.9, 0.15, YELLOW, 0, 50), (R, 8.9, 0.15, YELLOW, 50, 90, 8.2), (R, 8.2, 0.15, YELLOW, 90, 1e4),
        (R, 8.4, 2.6, GOLD_HATCH, 58, 90, 8.3, 4.4), (R, 8.3, 4.6, GOLD_HATCH, 90, 1e4)], RAMP, (R, 0.95, 4.0, 2))
    exit_b = lay.add([
        (R, 0.95, 0.12, WHITE, *ALL), (LEFT, 2.0, 0.15, YELLOW, *ALL), (LEFT, 7.9, 0.12, DASHED, -1e4, 16), (LEFT, 7.9, 0.12, DASHED, 16, 46, 6.0), (LEFT, 6.0, 0.12, DASHED, 46, 104, 3.9),
        (C, -4.15, 0.2, WHITE, 98, 120, -8.9), (C, -4.15, 0.2, WHITE, 98, 120, -4.8), (C, -6.3, 1.9, CHEVRONS, 107, 120, -8.7, 3.9)], RAMP, (R, 0.95, 4.2, 2))
    front = lay.add([(LEFT, 0.9, 0.15, YELLOW, *ALL), (C, -0.5, 0.12, DASHED, -1e4, 78), (C, -0.5, 0.12, WHITE, 78, 1e4), (R, 1.5, 0.12, WHITE, *ALL)], RAMP, (LEFT, 0.9, 4.6, 2))
    joined = lay.add([
        (LEFT, 1.4, 0.12, WHITE, *ALL), (LEFT, 6.3, 0.12, DASHED, -1e4, 103), (R, 0.9, 0.15, YELLOW, *ALL), (C, 0.95, 0.2, WHITE, 115, 145, 0.5), (C, 0.95, 0.2, WHITE, 115, 150, 5.9)], RAMP, (LEFT, 1.4, 4.9, 2))
    north = lay.add([(C, -3.9, 0.12, WHITE, 0, 20, -2.6), (C, -2.6, 0.12, WHITE, 20, 1e4), (R, 0.9, 0.15, YELLOW, *ALL), (C, 0.8, 0.12, DASHED, 105, 1e4)], RAMP, (R, 0.9, 5.2, 1))
    north_two = lay.add([(LEFT, 0.9, 0.12, WHITE, *ALL), (C, 0, 0.12, DASHED, *ALL), (R, 0.9, 0.15, YELLOW, *ALL)], RAMP, (LEFT, 0.9, 4.5, 2))
    loop = lay.add([(C, -1.4, 0.12, WHITE, 0, 90, -3.1), (C, -3.1, 0.12, WHITE, 90, 1e4), (R, 1.1, 0.15, YELLOW, *ALL)], RAMP, (R, 1.1, 5.0, 1))
    one = lay.add([(LEFT, 1.7, 0.15, YELLOW, *ALL), (R, 1.6, 0.12, WHITE, *ALL)], RAMP, (LEFT, 1.7, 5.2, 1))
    stub = lay.add([], RAMP, (C, 0, 4, 0))
    which = {
        "i40_trunk": trunk, "i40_main_a": a_, "i40_main_b": two, "i40_main_c": end,
        "i40_eb_exit_a": exit_a, "i40_eb_exit_b": exit_b, "i40_eb_exit_c": one, "i40_eb_stub": stub, "i40_eb_front": front,
        "i40_wb_common": joined, "i40_wb_loop": loop, "i40_entrance": stub, "i40_wb_north_a": north, "i40_wb_north_b": north_two,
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
            barrier(q, line, "median")
            for part, depth in deep(L.resample(k, 12.0)):
                girders(s, part, main_girders, depth, 0.25, "m_girder", flange=0.6, cls=MAIN)
            drains(s, k, out, open_r, open_l)
        elif n not in ("i40_entrance",):
            girders(s, L.resample(k, 9.0), lambda a, b: [a - 1.2, a * 0, 1.2 - b], 1.55, 0.25, "m_girder", flange=0.45, cls=BRACE)
        if n == "i40_eb_stub":
            end_face(q, k, -1, 1.9, "deck_concrete", 1)


def drains(steel, k, out, open_r, open_l):
    """Pipes from the gutters down the outer girders: 13.8 m apart and ending just under the girder in photographs."""
    s, x = L.along(k), k[:, 0, 0]
    first = np.interp(137.8, x, s) if x[0] < 137.8 else 6.9
    at = np.arange(first, s[-1] - 2, 13.8)
    deep_to = M["tennessee_approach"].get("deep_until_X", 562.0)
    for edge, shut, side in ((1, ~open_r, 1.0), (2, ~open_l, -1.0)):
        keep = at[np.interp(at, s, shut.astype(float)) > 0.99]
        if not len(keep):
            continue
        here = lambda a: np.stack([np.interp(keep, s, a[:, i]) for i in range(3)], 1)
        p = here(k[:, edge]) - side * 0.86 * here(out)
        low = np.where(p[:, 0] < deep_to, 3.5, 2.05)
        steel.bars(p - UP * 0.42, p - UP * low[:, None], X, 0.21, 0.21, shape=ROUND, paint="drain", cls=MINOR)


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
        done += [(c["X"], c["Z"] if "Z" in c else float(np.mean([z for z, _ in c["outline"]]))) for c in p["parts"]]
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
    names = {"Tennessee, The Volunteer State, Welcomes You (state outline in white, small state flag at lower right)": "tennessee", "Tennessee / Welcome Center / Exit 1 / No Trucks": "welcome_center", "Welcome to Arkansas / The Natural State / Buckle Up For Safety": "arkansas", "Mississippi River": "river", "I-40 East Nashville": "nashville", "Riverside Dr / Front St, North, South, Exit 1, Welcome Center": "riverside", "South Front St / Riverside Dr / Welcome Center": "south_front", "North Front St": "north_front", "EXIT 1": "exit1"}
    # Lidar catches only part of the two state signs. Their full size comes from photographs, measured against the strut
    # they hang on
    whole = {"tennessee": ([-895.6, -885.8], [46.9, 50.5]), "arkansas": ([-910.0, -899.6], [46.6, 50.7])}
    panels = [(names[g["text"]], g["X0"], g["z_range"], g["y_range"], g["faces"] == "west") for g in M["signs"]]
    # The name of the river hangs one frame further west than the survey has it, back to back with a larger panel for
    # drivers from Arkansas: two photographs of 2023 and the lidar points agree to 10 cm
    panels = [("river", 99.64, [-906.65, -902.95], [46.6, 48.15], False) if p[0] == "river" else p for p in panels]
    panels.append(("exit_only", 99.64, [-889.85, -884.9], [46.3, 50.15], True))
    for name, x, zs, ys, west in panels:
        zs, ys = whole.get(name, (zs, ys))
        x += -0.45 if west else 0.45
        # seen from the west, north is on the left
        a, b = zs if west else zs[::-1]
        y0, y1 = ys
        site.signs.append([name, [x, y0, a], [0, 0, b - a], [0, y1 - y0, 0]])
        n = X * (-1 if west else 1)
        for t in np.linspace(0.1, 0.9, max(2, int(abs(b - a) / 2.4))):  # brackets behind the panel
            p = np.array([x - n[0] * 0.12, y0, a + (b - a) * t])
            site.steel.bars([p], [p + UP * (y1 - y0)], X, 0.12, 0.1, shape=IBEAM, paint="galvanised", cls=FINE)
    # Clearance boards on the pier to the right of a pilot in the east arch: Pier C going up, Pier B coming down. The
    # directions they face and their width come from photographs, the heights from the survey.
    for x, z, r0, r1, azimuth in ((PIERS[2], SOUTH, 2.75, 2.35, 171), (PIERS[1], NORTH_Z, 3.05, 2.5, 20)):
        n = np.array([np.sin(np.radians(azimuth)), 0, -np.cos(np.radians(azimuth))])
        right = np.cross(UP, n)
        for text in M["clearance_boards"]:
            y, w, h = text["Y"], 2.1, text["h"]
            r = np.interp(y, [-11.09, 29.96], [r0, r1])
            o = np.array([x, y - h / 2, z]) + n * (r + 0.3) - right * w / 2
            site.signs.append([f"board_{text['text']}", o.tolist(), (right * w).tolist(), [0, h, 0]])
            for t in (0.15, 0.85):
                p = o + right * w * t - n * 0.03 + UP * 0.1
                site.steel.bars([p], [p + UP * (h - 0.2)], n, 0.05, 0.08, paint="galvanised", cls=CLOSE)
                for k in (0.2, h - 0.4):
                    site.steel.bars([p + UP * k], [p + UP * k - n * 0.75], UP, 0.06, 0.06, paint="galvanised", cls=CLOSE)
    # Crash cushion at the nose of the exit
    k = L.resample(D["i40_trunk"], 2.0)
    c, r = k[:, 0], k[:, 1]
    spot = lambda x: np.array([x, float(np.interp(x, c[:, 0], c[:, 1] + (r[:, 1] - c[:, 1]) * 15.2 / np.maximum(np.linalg.norm((r - c)[:, [0, 2]], axis=1), 1))), MID + 15.2])
    a, b = spot(342.0), spot(348.0)
    block(site.solid, 345.4, MID + 15.2, a[1] - 0.05, b[1] + 0.85, 3.1, 0.45, "galvanised", mat=PAINTED)
    block(site.solid, 341.9, MID + 15.2, a[1] - 0.05, a[1] + 0.82, 0.5, 0.45, "sign_yellow", mat=PAINTED, chamfer=0.25)
    # Marker for the exit gore
    site.steel.bars([[371.0, 38.8, -882.4], [371.0, 38.8, -881.4]], [[371.0, 42.2, -882.4], [371.0, 42.2, -881.4]], X, 0.1, 0.1, shape=IBEAM, paint="galvanised", cls=FINE)


def marks(site):
    """Navigation and obstruction lights, and where a click hits the bridge."""
    li = M["lights"]
    for p in li["obstruction"]["positions"]:
        site.light("beacon", p)
    for x, _, z in li["navigation"]["red"]:  # on the railing of each drum, as a photograph from the harbour shows
        site.light("red", [x, 35.3, z], 0, -1 if z < MID else 1)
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
    repair.build(site, X, T, ROAD_CHANNEL)
    return D
