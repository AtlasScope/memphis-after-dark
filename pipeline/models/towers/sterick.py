"""Sterick Building, 1930: cream piers from the street to a brown Gothic crown, and a steep tiled roof that has lost most of
its green. Empty since 1986. The crown is floodlit; the windows stay dark.

Widths and storeys from photographs of 2010, 2023 and 2026, plan and heights from lidar, the plain east side from aerial imagery.
"""
import numpy as np
import shapely
from shapely import affinity

from arch import flag, railing
from mesh_format import BRICK, CONCRETE, CORRUGATED, GLASS, MATTE, METAL, OFFICE, PAINT, STONE

from .parts import Site, bays, deck, flood, lancet, middles, painted, parapet, reflect, rounded, shine, tip, urn, wash

CREAM, BUFF, TERRA, PANEL = (223, 210, 190), (212, 202, 182), (104, 75, 60), (146, 121, 98)
HEAD, TURRET, LACE = (158, 125, 98), (124, 97, 79), (168, 146, 122)  # LACE: panels under cream tracery as they look from afar
BASE, GRANITE, STEEL = (166, 136, 108), (142, 140, 138), (66, 72, 74)
TAN, GOLD, TURQUOISE, LIME, CREST = (170, 164, 154), (190, 160, 118), (64, 152, 139), (148, 186, 150), (200, 192, 176)
S, ROW0 = 3.304, 96.8
ROW = lambda k: ROW0 - k * S     # middle of the k-th row of windows from the top
LINE = lambda k: ROW(k) + S / 2  # floor line above it
W, E = -18.9, -0.7               # tower
V = 13.9
ENDS, EAST = -22.8, 23.8         # Third Street ends and alley ends of the wings
SOUTH, NORTH, COURT = -22.7, 22.7, 8.6
PIER = [(-0.64, 0), (-0.64, 0.30), (-0.46, 0.30), (-0.42, 0.20), (-0.30, 0.20), (-0.26, 0.42), (0.26, 0.42), (0.30, 0.20), (0.42, 0.20), (0.46, 0.30), (0.64, 0.30), (0.64, 0)]


# Whether a street side goes round the corner at its left and right end; the east side is plain.
SIDES = {"W": (1, 1), "S": (1, 0), "N": (0, 1)}


def windows(b):
    kw = dict(frame=STEEL, glass=(24, 26, 30), blinds=0.12, level=0.0, use=OFFICE, bar=0.045)
    return {
        "pair": b.glazing(bay=3.83, storey=S, w=2.36, h=1.92, recess=0.22, mull=(1.18, 0.96), seed=0.41, **kw),
        "one": b.glazing(bay=2.7, storey=S, w=1.12, h=1.92, recess=0.22, mull=(0, 0.96), seed=0.43, **kw),
        "wide": b.glazing(bay=3.83, storey=S, w=2.52, h=2.0, recess=0.22, mull=(0, 1.5), seed=0.45, **kw),
        "plain": b.glazing(bay=4.0, storey=S, w=2.36, h=1.86, recess=0.2, mull=(1.18, 0.93), seed=0.47, **kw),
        "small": b.glazing(bay=4.0, storey=S, w=1.0, h=1.6, recess=0.2, mull=(0, 0.8), seed=0.49, **kw),
    }


def rosettes(fine, w, s, k0, k1):
    """Raised ornament on the brown panels under the windows, and the cream sills above them."""
    ring = shapely.box(-0.47, -0.45, 0.47, 0.45).difference(shapely.box(-0.38, -0.36, 0.38, 0.36))
    boss = shapely.union_all([shapely.Point(0.16 * a, 0.15 * c).buffer(0.13, quad_segs=1) for a in (-1, 1) for c in (-1, 1)])
    at = [(x + q, LINE(k) - S) for x in s for q in (-0.59, 0.59) for k in range(k0, k1 + 1)]
    w.plate(fine, ring, 0, 0.05, at=at, color=(156, 128, 100), mat=CONCRETE)
    w.plate(fine, boss, 0, 0.07, at=at, color=(160, 132, 104), mat=CONCRETE)
    a, z = [q.ravel() for q in np.meshgrid(np.asarray(s) - 1.2, [ROW(k) - 0.96 for k in range(k0, k1 + 1)], indexing="ij")]
    w.moulds(fine, a, a + 2.4, z, [(0, -0.2), (0.12, -0.2), (0.12, -0.06), (-0.2, 0.0)], ends=False, color=CREAM, mat=CONCRETE)


def dressed(b, fine, w, g, n, m, k0, k1, z0, z1, ornament=True, ends=(1, 1)):
    """A street wall: fluted piers, paired sashes, brown panels between the storeys.

    ends: 1 where it goes round a corner, 0 where it ends flush beside a plain wall.
    """
    e = bays(n, w.length, m)
    lo, hi = LINE(k1) - S, LINE(k0)
    cream = dict(color=CREAM, mat=CONCRETE)
    w.wall(b, 0, w.length, z0, lo, **cream)
    w.wall(b, 0, w.length, hi, z1, **cream)
    for a, c in ((0, m), (w.length - m, w.length)):
        w.wall(b, a, c, lo, hi, **cream)
    single = e[1] - e[0] < 3.0
    w.wall(b, m, w.length - m, lo, hi, part=g["one" if single else "pair"], cols=n, rows=k1 - k0 + 1, color=PANEL, mat=CONCRETE)
    if n > 1:
        w.shafts(b, e[1:-1], PIER, z0, z1, top=True, **cream)
    a, c = -0.3 * ends[0], w.length + 0.3 * ends[1]
    w.boxes(b, [(a, m + 0.62, z0, z1, 0, 0.3), (0.15, m + 0.42, z0, z1, 0.3, 0.42), (w.length - m - 0.62, c, z0, z1, 0, 0.3), (w.length - m - 0.42, w.length - 0.15, z0, z1, 0.3, 0.42)], **cream)
    if single:
        x = middles(e)
        w.boxes(b, [(p, q, z0, z1, 0, 0.16) for c, d in zip(e, e[1:]) for p, q in ((c, (c + d) / 2 - 0.56), ((c + d) / 2 + 0.56, d))], **cream)
        a, z = [q.ravel() for q in np.meshgrid(x - 0.56, [ROW(k) - 0.96 for k in range(k0, k1 + 1)], indexing="ij")]
        w.moulds(fine, a, a + 1.12, z, [(0, -0.2), (0.12, -0.2), (0.12, -0.06), (-0.2, 0.0)], ends=False, **cream)
        return e
    w.boxes(b, [(x - 0.13, x + 0.13, z0, z1, -0.05, 0.14) for x in middles(e)], **cream)
    if ornament:
        rosettes(fine, w, middles(e), k0, k1)
    return e


def crown(b, fine, w, heads, z0, z1, ends=(1, 1)):
    """Brown Gothic parapet: dark tracery set back between paler pier heads that hang down over the wall and rise above it.

    heads: where the piers stand; a shoulder has one at its outer corner only.
    """
    terra, head = dict(color=TERRA, mat=CONCRETE), dict(color=HEAD, mat=CONCRETE)
    rim = z1 - 0.7
    w.wall(b, 0, w.length, z0, rim, d=0.06, **terra)
    w.boxes(b, [(0, w.length, rim - 0.25, rim, -0.3, 0.2)], skip="", **terra)
    w.boxes(b, [(0.3, w.length - 0.3, z0, rim - 0.02, -0.3, 0.0)], skip="FLRB", back=True, **terra)
    x = np.clip(heads, 0.62, w.length - 0.62)
    corners = [q for q, on in (((-0.32, 0.3), ends[0]), ((w.length - 0.3, w.length + 0.32), ends[1])) if on]
    w.boxes(b, [(a, c, z0 - 0.35, z1 - 0.4, -0.3, 0.32) for a, c in corners], skip="", back=True, **head)
    w.boxes(b, [(c - 0.54, c + 0.54, z0 - 0.35, z1 - 0.15, -0.12, 0.48) for c in x], back=True, **head)
    w.boxes(b, [(c - 0.26, c + 0.26, z0 - 0.35, z1 + 0.05, 0.48, 0.6) for c in x], **head)
    for c in x:
        tip(b, w, c, z0 - 0.35, 0.54, 0.0, 0.58, -0.8, lean=0.35, **head)
        for q in (-0.38, 0.38):
            tip(fine, w, c + q, z1 - 0.15, 0.14, 0.1, 0.46, 0.35, **head)
    h = rim - 0.25 - z0
    stops = np.concatenate([[-0.5] if x[0] > 1 else [], x, [w.length + 0.5] if x[-1] < w.length - 1 else []])
    for s0, s1 in zip(stops + 0.55, stops[1:] - 0.55):
        if s1 - s0 < 0.6:
            continue
        frame = shapely.box(s0, z0 + 0.05, s1, rim - 0.25)
        n = max(1, round((s1 - s0) / 0.62))
        step = (s1 - s0) / n
        holes = [lancet(s0 + (i + 0.5) * step, step * 0.68, z0 + h * 0.22, rim - 0.25 - h * 0.12) for i in range(n)]
        w.plate(fine, frame.difference(shapely.union_all(holes)), 0.06, 0.18, color=(126, 100, 82), mat=CONCRETE)
        w.plate(fine, shapely.union_all([lancet(s0 + (i + 0.5) * step / 2, step * 0.36, 0, 0.62) for i in range(2 * n)]), 0.0, 0.1, at=((0, z0 - 0.62),), **terra)
        for q in ((s0 + s1) / 2, (3 * s0 + s1) / 4, (s0 + 3 * s1) / 4):
            tip(fine, w, q, rim, 0.1, -0.05, 0.15, 0.34, **terra)
    return b


def turrets(b, fine, w, e, n, m, g, ends=(1, 1)):
    """Top storey of a wing: cream uprights round the windows, brown bands under and over them, a turret on every pier.

    Drawn after a photograph from Third Street, July 2023. The turrets have eight sides, a hood near the top, a flat cap
    above the parapet and a boss that hangs down over the storey below.
    """
    cream, terra, brown = (dict(color=c, mat=CONCRETE) for c in (CREAM, TERRA, TURRET))
    z0, z1, rim = LINE(17), LINE(16), 46.6
    w.wall(b, 0, w.length, z0, z1, **cream)
    w.wall(b, m, w.length - m, z0, z1, d=0.02, part=g["pair"], cols=n, rows=1, **cream)
    w.boxes(b, [(x - 0.17, x + 0.17, z0, z1, 0, 0.16) for x in middles(e)], **cream)
    w.wall(b, 0, w.length, z1, rim, d=0.06, **terra)
    w.boxes(b, [(0, w.length, z1 - 0.62, z1 - 0.4, 0, 0.2), (0, w.length, rim - 0.22, rim + 0.02, 0, 0.24)], skip="", **terra)
    x = np.clip(e, 0.62, w.length - 0.62)
    sides = [[c - 0.64, c + 0.64] for c in x]
    sides[0][0], sides[-1][1] = -0.3 * ends[0], w.length + 0.3 * ends[1]
    w.boxes(b, [(a, c, z0, rim + 0.15, -0.1, 0.3) for a, c in sides], back=True, **cream)
    w.boxes(b, [(a - 0.03, c + 0.03, rim + 0.15, rim + 0.27, -0.14, 0.34) for a, c in sides], skip="", back=True, **terra)
    gaps = [(p[1], q[0]) for p, q in zip(sides, sides[1:]) if q[0] - p[1] > 0.3]
    w.boxes(b, [(a, c, 41.62, 42.84, 0, 0.1) for a, c in gaps], skip="BLR", **terra)
    w.boxes(b, [(a, c, 41.6, 41.84, 0.0, 0.3) for a, c in gaps], skip="BLR", **terra)
    shaft = [(-0.36, 0.28), (-0.36, 0.44), (-0.16, 0.62), (0.16, 0.62), (0.36, 0.44), (0.36, 0.28)]
    w.shafts(b, x, shaft, 41.5, rim + 0.3, top=False, **brown)
    hood = shapely.Polygon([(-0.44, 0), (-0.4, 0.14), (-0.12, 0.4), (0, 0.82), (0.12, 0.4), (0.4, 0.14), (0.44, 0), (0.1, 0.26), (0, 0.4), (-0.1, 0.26)])
    w.plate(fine, hood, 0.44, 0.7, at=[(c, 45.35) for c in x], **brown)
    for c in x:
        tip(b, w, c, 41.5, 0.38, 0.0, 0.64, -0.85, lean=0.35, **brown)
        b.lathe([(0.4, rim + 0.2), (0.4, rim + 0.5), (0.53, rim + 0.58), (0.53, rim + 0.8), (0.0, rim + 0.92)], center=w.pts(c, 0, 0.24), sides=8, color=(98, 78, 66), mat=CONCRETE)
        for z in (42.4, 43.2, 44.0, 44.8):
            w.boxes(fine, [(c - 0.07, c + 0.07, z, z + 0.14, 0.62, 0.68)], **brown)
    loop = shapely.Point(0, 0).buffer(0.15, quad_segs=3).difference(shapely.Point(0, 0).buffer(0.09, quad_segs=3)).union(shapely.box(-0.03, -0.26, 0.03, 0.22))
    leaf = shapely.union_all([shapely.Point(q, 0.0).buffer(0.21, quad_segs=3).difference(shapely.Point(q * 0.8, 0.04).buffer(0.12, quad_segs=2)) for q in (-0.24, 0.24)] + [shapely.box(-0.05, -0.2, 0.05, 0.3)])
    panes = [c + q for c in middles(e) for q in (-0.59, 0.59)]
    w.plate(fine, loop, 0.1, 0.16, at=[(c + q, 42.5) for c in panes for q in (-0.4, 0.0, 0.4)], **cream)
    w.plate(fine, leaf, 0.06, 0.15, at=[(c, 45.95) for c in panes], color=(126, 100, 82), mat=CONCRETE)
    for c in (*panes, *middles(e)):
        tip(fine, w, c, rim, 0.12, 0.0, 0.22, 0.42, **terra)
    for c in middles(e):
        tip(b, w, c, 41.84, 0.2, 0.0, 0.34, -0.7, lean=0.3, **terra)
    return b


# Bays of the highest three storeys, from the left, whose pair of windows has given way to one wide pane: west and north in
# photographs of 2023 and 2026, the south side like the north one.
WIDE = {"W": ((4, 5, 6), range(7), (4, 5, 6)), "N": ((), (0, 3), ()), "S": ((), (0, 3), ())}


def top(b, fine, s, g):
    """The highest three storeys, with cream tracery on the panels under their windows, and the crown.

    Returns where the light on the roof comes from.
    """
    for side, n, m in (("W", 7, 0.5), ("S", 4, 1.1), ("N", 4, 1.1)):
        w = s.faces(W, -V, E, V)[side]
        lo, hi = LINE(2) - S, LINE(0) - 1.0
        e = bays(n, w.length, m)
        w.wall(b, 0, w.length, lo, hi, color=CREAM, mat=CONCRETE)
        for k in range(3):
            for i, (x0, x1) in enumerate(zip(e, e[1:])):
                w.wall(b, x0, x1, LINE(k) - S, LINE(k), d=0.01, part=g["wide" if i in WIDE[side][k] else "pair"], cols=1, rows=1, color=LACE if k < 2 else PANEL, mat=CONCRETE)
        slim = [((x0 + x1) / 2, k) for k in range(3) for i, (x0, x1) in enumerate(zip(e, e[1:])) if i not in WIDE[side][k]]
        w.boxes(b, [(x - 0.13, x + 0.13, LINE(k) - S - (0.0 if k == 2 else 0.35), min(LINE(k) - 0.35, 97.6), 0, 0.14) for x, k in slim], color=CREAM, mat=CONCRETE)
        w.shafts(b, e[1:-1], PIER, lo, 97.5, top=False, color=CREAM, mat=CONCRETE)
        ends = SIDES[side]
        a, c = -0.3 * ends[0], w.length + 0.3 * ends[1]
        w.boxes(b, [(a, m + 0.62, lo, 97.5, 0, 0.3), (0.15, m + 0.42, lo, 97.5, 0.3, 0.42), (w.length - m - 0.62, c, lo, 97.5, 0, 0.3), (w.length - m - 0.42, w.length - 0.15, lo, 97.5, 0.3, 0.42)], color=CREAM, mat=CONCRETE)
        w.boxes(b, [(a, c, 91.0, 91.12, 0, 0.46)], skip="", color=(150, 141, 124), mat=CONCRETE)
        arcs = shapely.union_all([lancet(-1.05 + 0.42 * i, 0.3, -0.42, 0.42) for i in range(6)])
        w.plate(fine, shapely.box(-1.26, -0.6, 1.26, 0.6).difference(shapely.union_all([arcs, affinity.translate(arcs, 0, 0.55).intersection(shapely.box(-2, -1, 2, 0.55))])), 0.01, 0.08, at=[(x, LINE(k) - S) for x in middles(e) for k in (0, 1)], color=CREAM, mat=CONCRETE)
        crown(b, fine, w, e, 97.6, 100.65, ends=ends)
    ring = [(W, -V), (E, -V), (E, V), (W, V)]
    deck(b, s, ring, 99.7, color=(120, 116, 108))
    parapet(b, s, ring, 99.7, 0.24, thick=0.4, color=TERRA, mat=CONCRETE)
    # Its floodlights cannot be seen from the street, so they must stand behind the parapet. How they spread their light is a guess.
    lamps = []
    for a, c, n in (((W, V), (W, -V), 7), ((W, -V), (E, -V), 4), ((E, V), (W, V), 4)):
        w = s.face(a, c)
        for x in middles(bays(n, w.length, 0.5)):
            fine.box(w.pts(x, 99.86, -0.52), (0.4, 0.26, 0.2), yaw=w.heading, color=(54, 54, 54), mat=PAINT)
            lamps.append(w.pts(x, 101.5, 1.8))
    return lamps


def mansard(b, fine, s):
    """Tiles laid in upright rolls. Most of their gold paint has peeled off, in three places the first green shows.

    Colours of the west side after a photograph of 23 February 2026, the other sides follow it with less certainty.
    """
    rng = np.random.default_rng(29)
    foot, head = (-18.2, -13.0, -2.7, 13.0), (-17.0, -11.9, -3.7, 11.9)
    z0, z1 = 99.75, 106.85
    ring = lambda q: [(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])]
    ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    lo, hi = ring(foot), ring(head)
    # Low dark openings: how far along the west side, height, width.
    slots = {3: ((2.4, 1.3, 1.4), (9.0, 2.3, 2.2), (19.4, 1.3, 1.3), (21.2, 1.3, 1.1)), 0: ((4.0, 1.3, 1.3), (10.6, 1.3, 1.1)), 1: ((6.2, 1.3, 1.3), (17.5, 1.3, 1.3)), 2: ((5.0, 1.3, 1.3), (11.4, 2.3, 1.2))}
    for i in range(4):
        j = (i + 1) % 4
        a, c, p, q = (np.array(r, float) for r in (lo[i], lo[j], hi[i], hi[j]))
        length = np.linalg.norm(c - a)
        n, m = 2 * int(round(length / 0.8)), 10
        spot = lambda t, h: (a + (c - a) * t) * (1 - h) + (p + (q - p) * t) * h
        T, H = np.meshgrid(np.arange(n + 1) / n, np.arange(m + 1) / m, indexing="ij")
        plan = spot(T[..., None], H[..., None])
        at = np.array([s.at(*uv, z0 + (z1 - z0) * h) for uv, h in zip(plan.reshape(-1, 2), H.ravel())])
        nrm = np.cross(np.array(s.at(*c, z0)) - s.at(*a, z0), np.array(s.at(*p, z1)) - s.at(*a, z0))
        nrm /= np.linalg.norm(nrm)
        # Rolls and hollows, and weather that ran down along them.
        streak, grain = rng.normal(0, 1, (n + 1, 1)), rng.normal(0, 1, (n + 1, m + 1))
        tone = np.where(np.arange(n + 1) % 2, 1.08, 0.92)[:, None] * (1 + 0.045 * streak + 0.03 * grain)
        v, z = plan[..., 1], z0 + (z1 - z0) * H + 0.45
        gold, green = 0.25 * ease((H - 0.55) / 0.45), np.zeros_like(H)
        if i == 3:
            gold = np.maximum(gold, ease((v - 1.0) / 9.0) * ease((z - 101.6) / 3.2))
            path = np.where((v > -1.2) & (v < 6.9), 1.1 - np.abs(z - 102.9 - (5.6 - v) * 0.60) / 1.2, 0)
            green = np.maximum.reduce([1.25 - np.hypot((v - 7.4) / 2.6, (z - 101.9) / 1.35), path, 1.25 - np.hypot((v + 10.4) / 2.0, (z - 101.7) / 1.25)])
        elif i == 0:
            green = 1 - np.hypot((plan[..., 0] + 5) / 2.2, (z - 101.8) / 1.0)
        green = ease(1.5 * green + 0.14 * streak + 0.1 * grain) * (green > 0)
        mix = lambda one, two, k: np.asarray(one, float) * (1 - k[..., None]) + np.asarray(two, float) * k[..., None]
        color = mix(mix(TAN, GOLD, gold), mix(TURQUOISE, LIME, ease((z - 102.6) / 1.6)), green) * tone[..., None]
        k = (np.arange(n)[:, None] * (m + 1) + np.arange(m)).ravel()
        tri = np.concatenate([np.stack([k, k + m + 1, k + m + 2], 1), np.stack([k, k + m + 2, k + 1], 1)])
        b.add(at, np.tile(nrm, (len(at), 1)), tri, color=np.clip(color, 0, 255).reshape(-1, 3), uv=np.stack([T.ravel() * length, H.ravel() * 7.3], 1), mat=PAINT)
        lift = lambda t, h, d: np.array(s.at(*spot(t, h), z0 + (z1 - z0) * h)) + nrm * d
        for k in range(0, n + 1, 2):
            fine.beam(lift(k / n, 0, 0.03), lift(k / n, 1, 0.03), 0.13, 0.1, up=nrm, color=(178, 170, 158), mat=PAINT)
        for h in np.linspace(0.12, 0.98, 10):
            fine.beam(lift(0, h, 0.01), lift(1, h, 0.01), 0.05, 0.05, up=nrm, color=(120, 112, 100), mat=PAINT)
        b.beam(lift(0, 0, 0.0), lift(0, 1, 0.0), 0.34, 0.2, up=nrm, color=(190, 176, 152), mat=PAINT)
        for x, up, wide in slots[i]:
            t, h = x / length, up / (z1 - z0)
            b.beam(lift(t - wide / 2 / length, h, 0.05), lift(t + wide / 2 / length, h, 0.05), 0.36, 0.14, up=nrm, color=(50, 46, 42), mat=MATTE)
        w = s.face(tuple(p), tuple(q))
        w.boxes(b, [(-0.1, w.length + 0.1, z1 - 0.15, z1 + 0.35, -0.3, 0.12)], skip="", back=True, color=CREST, mat=METAL)
        lily = shapely.Polygon([(-0.1, 0), (0.1, 0), (0.08, 0.35), (0.3, 0.5), (0.26, 0.72), (0.1, 0.62), (0, 1.1), (-0.1, 0.62), (-0.26, 0.72), (-0.3, 0.5), (-0.08, 0.35)])
        nl = int(w.length / 0.85)
        spots = [((k + 0.5) * w.length / nl, z1 + 0.35) for k in range(nl)]
        for face, d in ((w, 0.0), (s.face(tuple(q), tuple(p)), 0.06)):  # the second one is seen across the roof
            face.plate(fine, lily, d - 0.02, d, at=spots, color=CREST, mat=METAL)
        w.boxes(fine, [(0, w.length, z1 + 0.62, z1 + 0.72, -0.05, 0.0)], skip="", back=True, color=CREST, mat=METAL)
    summit(b, s, head, z1)
    p = s.at(-6.0, 6.8, 100)
    b.tube([p, (p[0], s.y(110.95), p[2])], 0.52, sides=10, color=(28, 28, 28), mat=PAINT)
    b.lathe([(0.52, 110.95), (0.66, 110.95), (0.66, 111.35), (0.3, 111.35)], center=(p[0], s.base, p[2]), sides=10, color=(28, 28, 28), mat=PAINT)


def summit(b, s, head, z):
    """The flat top: a pale rim round a field that standing water has stained nearly black, a low hatch and two vents in it.

    Tones and outline after the aerial image of June 2025, heights after the laser returns.
    """
    rng = np.random.default_rng(47)
    u, v = np.linspace(head[0], head[2], 17), np.linspace(head[1], head[3], 29)
    U, V = np.meshgrid(u, v, indexing="ij")
    grain = rng.normal(0, 1, U.shape)
    grain = (grain + np.roll(grain, 1, 0) + np.roll(grain, 1, 1) + np.roll(grain, -1, 1)) / 2
    edge = np.minimum.reduce([U - head[0] - 2.4, head[2] - 1.0 - U, V - head[1] - 2.2, head[3] - 1.6 - V])
    dark = np.clip(0.5 + 0.9 * edge + 0.35 * grain, 0, 1) * (0.92 + 0.1 * grain).clip(0.6, 1)
    dark *= np.clip(2 * np.hypot((U + 10.2) / 2.8, (V + 0.2) / 3.0) - 1.6, 0.15, 1)   # dry round the hatch
    color = np.array((172, 175, 168)) * (1 - dark[..., None]) + np.array((74, 73, 78)) * dark[..., None]
    at = np.array([s.at(p, r, z) for p, r in zip(U.ravel(), V.ravel())])
    n = len(v)
    k = (np.arange(len(u) - 1)[:, None] * n + np.arange(n - 1)).ravel()
    tri = np.concatenate([np.stack([k, k + n, k + n + 1], 1), np.stack([k, k + n + 1, k + 1], 1)])
    b.add(at, np.tile((0.0, 1.0, 0.0), (len(at), 1)), tri, color=color.reshape(-1, 3), mat=MATTE)
    s.box(b, -12.0, -2.4, -8.4, 2.0, z, z + 0.8, color=(196, 198, 192), mat=PAINT)
    s.box(b, -7.6, 1.5, -6.4, 2.9, z, z + 0.7, color=(188, 190, 186), mat=PAINT)
    for p, r in ((-9.0, 6.6), (-9.2, -5.6)):
        s.box(b, p - 0.7, r - 0.7, p + 0.7, r + 0.7, z, z + 0.55, color=(222, 222, 214), mat=PAINT)


def tower(b, fine, s, g):
    f = s.faces(W, -V, E, V)
    dressed(b, fine, f["W"], g, 7, 0.5, 3, 26, 9.4, LINE(2) - S)
    shoulders = ((17.4, 7, 10, 62.0, 77.6), (20.1, 11, 15, 45.7, 63.6))
    for sign, side in ((-1, "S"), (1, "N")):
        dressed(b, fine, f[side], g, 4, 1.1, 3, 6, 75.1, LINE(2) - S, ends=SIDES[side])
        v_in = V
        for v, k0, k1, z0, z1 in shoulders:
            q = s.faces(W, -v, E, v)[side]
            e = dressed(b, fine, q, g, 4, 1.1, k0, k1, z0, z1 - 2.6, ends=SIDES[side])
            crown(b, fine, q, e, z1 - 2.6, z1, ends=SIDES[side])
            west = s.face((W, sign * v), (W, sign * v_in)) if sign > 0 else s.face((W, sign * v_in), (W, sign * v))
            dressed(b, fine, west, g, 1, 0.42, k0, 26, 45.7, z1 - 2.6)
            crown(b, fine, west, np.array([0.0 if sign > 0 else west.length]), z1 - 2.6, z1, ends=(1, 0) if sign > 0 else (0, 1))
            east = s.face((E, sign * v_in), (E, sign * v)) if sign > 0 else s.face((E, sign * v), (E, sign * v_in))
            east.wall(b, 0, east.length, 45.7, z1 - 2.6, part=g["small"], cols=1, rows=max(1, round((z1 - 48.3) / S)), color=BUFF, mat=BRICK)
            east.wall(b, 0, east.length, z1 - 2.6, z1 - 0.6, color=TERRA, mat=CONCRETE)
            east.boxes(b, [(0, east.length, z1 - 2.4, z1 - 0.6, -0.3, -0.01)], skip="FLRB", back=True, color=TERRA, mat=CONCRETE)
            plan = [(W, sign * v_in), (E, sign * v_in), (E, sign * v), (W, sign * v)]
            deck(b, s, plan, z1 - 2.4, color=(124, 120, 112))
            v_in = v
    e = f["E"]
    kw = dict(color=BUFF, mat=BRICK)
    lo, hi = LINE(16) - S, 98.0
    e.wall(b, 0, e.length, lo, LINE(2) - S, part=g["plain"], cols=7, rows=14, margin=0.3, **kw)
    e.wall(b, 0, e.length, LINE(2) - S, LINE(0), part=g["plain"], cols=7, rows=3, margin=0.3, **kw)
    e.wall(b, 0, e.length, LINE(0), 99.94, color=TERRA, mat=CONCRETE)
    a, c = V - COURT, V + COURT
    e.wall(b, a, c, LINE(26) - S, lo, part=g["plain"], cols=4, rows=10, margin=0.6, **kw)
    e.wall(b, a, c, 5.0, LINE(26) - S, **kw)
    e.boxes(b, [(0, e.length, z, z + 0.3, 0, 0.1) for z in (LINE(0), LINE(2) - S)], skip="", color=CREAM, mat=CONCRETE)


def wings(b, fine, s, g):
    k0, k1, foot, head = 17, 26, 9.4, 46.9
    cream = dict(color=CREAM, mat=CONCRETE)

    def street(w, n, m, ends=(1, 1)):
        e = dressed(b, fine, w, g, n, m, k0, k1, foot, LINE(k0), ends=ends)
        turrets(b, fine, w, e, n, m, g, ends)
        return e

    def plain(w, n, m, z0, pilasters=False):
        kw = dict(color=BUFF, mat=BRICK)
        lo = LINE(26) - S
        w.wall(b, 0, w.length, z0, lo, **kw)
        w.wall(b, 0, w.length, lo, LINE(16), part=g["plain"], cols=n, rows=11, margin=m, **kw)
        w.wall(b, 0, w.length, LINE(16), head - 0.3, **kw)
        w.boxes(b, [(0, w.length, head - 0.5, head - 0.2, -0.3, 0.12)], skip="", **cream)
        if pilasters:
            for c in np.clip(bays(n, w.length, m), 0.4, w.length - 0.4):
                w.boxes(b, [(c - 0.35, c + 0.35, z0, head, 0, 0.18)], **kw)
                urn(b, w.pts(c, head, 0.0), 1.3, 0.3, (138, 118, 100), mat=CONCRETE)

    street(s.face((ENDS, SOUTH), (EAST, SOUTH)), 11, 1.2, ends=(1, 0))
    street(s.face((ENDS, -13.2), (ENDS, SOUTH)), 2, 0.8)
    street(s.face((ENDS, NORTH), (ENDS, 12.9)), 2, 0.9)
    street(s.face((W, -13.2), (ENDS, -13.2)), 1, 0.05)
    street(s.face((ENDS, 12.9), (W, 12.9)), 1, 0.05)
    street(s.face((-13.6, NORTH), (ENDS, NORTH)), 2, 0.7, ends=(0, 1))
    plain(s.face((EAST, NORTH), (-13.6, NORTH)), 9, 0.4, -1.5, pilasters=True)
    plain(s.face((EAST, SOUTH), (EAST, -COURT)), 3, 1.4, -2.5)
    plain(s.face((EAST, COURT), (EAST, NORTH)), 3, 1.4, -2.5)
    plain(s.face((EAST, -COURT), (E, -COURT)), 6, 0.5, 5.0)
    plain(s.face((E, COURT), (EAST, COURT)), 6, 0.5, 5.0)
    roof = dict(color=(132, 128, 120))
    south, north = [(ENDS, SOUTH), (EAST, SOUTH), (EAST, -COURT), (E, -COURT), (E, -13.2), (ENDS, -13.2)], [(ENDS, 12.9), (E, 12.9), (E, COURT), (EAST, COURT), (EAST, NORTH), (ENDS, NORTH)]
    for plan in (south, north):
        deck(b, s, plan, 45.7, **roof)
        parapet(b, s, plan, 45.7, 0.9, thick=0.4, color=(150, 122, 98), mat=CONCRETE)
    for v0, v1, u in ((10.5, 14.3, 5.2), (-14.2, -10.2, 5.5)):  # stair heads
        s.box(b, u, v0, u + 8.8, v1, 45.7, 48.6, color=BUFF, mat=BRICK)
        s.box(b, u - 0.1, v0 - 0.1, u + 8.9, v1 + 0.1, 48.5, 48.75, color=CREAM)
    deck(b, s, [(E, -COURT), (EAST, -COURT), (EAST, COURT), (E, COURT)], 5.7, color=(140, 134, 124))
    back = s.face((EAST, -COURT), (EAST, COURT))
    back.wall(b, 0, back.length, -2.5, 6.2, color=BUFF, mat=BRICK)
    back.boxes(b, [(4.0, 8.0, -1.0, 2.8, 0, 0.05)], color=(96, 100, 100), mat=CORRUGATED)
    # Steel fire escapes on the alley ends.
    for v0, v1 in ((13.0, 19.0), (-19.0, -11.0)):
        w = s.face((EAST, v0), (EAST, v1))
        steel = dict(color=(74, 70, 66), mat=PAINT)
        for k in range(17, 27):
            z = LINE(k) - S + 0.3
            w.boxes(fine, [(0, w.length, z - 0.1, z, 0, 1.1)], skip="", **steel)
            railing(fine, [(*w.plan(0, 1.1), s.y(z)), (*w.plan(w.length, 1.1), s.y(z))], h=1.0, kind="rails", color=(74, 70, 66))
            a, c = (0.6, w.length - 0.6) if k % 2 else (w.length - 0.6, 0.6)
            if k < 26:
                fine.beam(w.pts(a, z - S, 0.6), w.pts(c, z, 0.6), 0.7, 0.14, **steel)
        w.boxes(fine, [(x - 0.05, x + 0.05, 4.5, LINE(17), 1.02, 1.12) for x in (0.05, w.length / 2, w.length - 0.05)], **steel)


# Wall paintings that fill the closed shopfronts: colours and outlines after photographs of July 2023, simplified.
SEA, MAROON, SKY, WHITE, NAVY = (58, 142, 160), (92, 34, 44), (124, 186, 216), (238, 236, 226), (34, 44, 82)
ORANGE, YELLOW, SKIN, GREEN, ROSE = (226, 138, 66), (236, 204, 116), (176, 120, 88), (78, 134, 74), (206, 92, 104)


def mural(b, fine, w, s0, s1, z0, z1, kind, r=0.8):
    frame = rounded(s0, z0, s1, z1, r)
    L, H = s1 - s0, z1 - z0
    E1 = lambda x, z, a, c, turn=0: affinity.rotate(affinity.scale(shapely.Point(s0 + x * L, z0 + z * H).buffer(1, quad_segs=6), a, c), turn)
    P1 = lambda *q: shapely.Polygon([(s0 + x * L, z0 + z * H) for x, z in q])
    ground = {"hat": MAROON, "drum": (122, 74, 62), "sun": SEA, "a": YELLOW, "b": SKY, "c": SEA}[kind]
    w.plate(b, frame, 0.0, 0.02, color=ground, mat=PAINT)
    w.plate(fine, rounded(s0 - 0.2, z0, s1 + 0.2, z1 + 0.2, r + 0.2).difference(frame), 0.0, 0.14, color=BASE, mat=CONCRETE)
    if kind == "hat":  # the bluesman at the corner of Madison
        c = [(P1((0.3, 0), (1, 0), (1, 1), (0.62, 1), (0.45, 0.6)), (86, 128, 158)), (P1((0.72, 0.42), (1, 0.42), (1, 1), (0.8, 1)), (196, 196, 170)), (E1(0.80, 0.86, 1.5, 0.7), GREEN), (E1(0.70, 0.78, 0.9, 0.5), (98, 150, 84)), (P1((0.0, 0.3), (0.12, 0.45), (0.3, 0.62), (0.2, 0.3), (0.34, 0.2), (0.16, 0.12), (0, 0.1)), SKY), (P1((0.05, 0.52), (0.22, 0.86), (0.36, 0.7), (0.22, 0.6)), WHITE), (E1(0.30, 0.36, 0.95, 1.2, -14), (210, 180, 170)), (E1(0.31, 0.28, 0.4, 0.2, -10), (190, 72, 72)), (E1(0.62, 0.26, 0.95, 1.25), SKIN), (P1((0.5, 0), (0.86, 0), (0.78, 0.2), (0.56, 0.18)), NAVY), (E1(0.63, 0.12, 0.62, 0.5), WHITE), (E1(0.64, 0.50, 1.9, 0.42, -8), NAVY), (E1(0.65, 0.62, 0.95, 0.75, -8), NAVY), (P1((0.56, 0.52), (0.74, 0.46), (0.74, 0.51), (0.56, 0.57)), ORANGE), (E1(0.57, 0.35, 0.3, 0.2), (36, 60, 60)), (E1(0.67, 0.34, 0.3, 0.2), (36, 60, 60)), (P1((0.42, 0.72), (0.58, 0.76), (0.58, 0.97), (0.42, 0.94)), (208, 176, 110))]
    elif kind == "drum":
        c = [(P1((0, 0), (0.3, 0), (0.22, 0.4), (0.34, 0.8), (0, 1)), SKY), (P1((0.04, 0.3), (0.16, 0.9), (0.24, 0.5), (0.14, 0.2)), (232, 120, 88)), (E1(0.1, 0.2, 0.9, 0.7), YELLOW), (P1((0.56, 0), (1, 0), (1, 1), (0.6, 0.94), (0.56, 0.4)), (120, 176, 206)), (P1((0.5, 0.2), (0.66, 0.96), (0.84, 0.3), (0.7, 0)), NAVY), (E1(0.78, 0.72, 0.95, 0.95), ROSE), (E1(0.8, 0.72, 0.62, 0.7), (236, 150, 140)), (P1((0.7, 0), (0.92, 0), (0.86, 0.34), (0.76, 0.4)), WHITE), (P1((0.32, 0.5), (0.54, 0.52), (0.54, 0.98), (0.32, 0.95)), (208, 176, 110)), (P1((0.24, 0.06), (0.46, 0.06), (0.46, 0.46), (0.24, 0.46)), WHITE), (P1((0.27, 0.12), (0.43, 0.12), (0.43, 0.32), (0.27, 0.32)), (50, 48, 52))]
    elif kind == "sun":
        c = [(P1((0, 0), (0.5, 0), (0.4, 0.45), (0, 0.6)), YELLOW), (P1((0.55, 0), (1, 0), (1, 1), (0.8, 1), (0.66, 0.5)), (176, 206, 120)), (E1(0.64, 0.45, 0.62, 0.95), SKIN), (E1(0.64, 0.76, 0.66, 0.5), (44, 34, 34)), (P1((0.5, 0), (0.8, 0), (0.74, 0.22), (0.56, 0.22)), WHITE), (P1((0.22, 0.44), (0.42, 0.46), (0.42, 0.92), (0.22, 0.9)), (208, 176, 110)), (E1(0.1, 0.25, 0.4, 0.4), NAVY)]
    else:
        rng = np.random.default_rng({"a": 3, "b": 7, "c": 12}[kind])
        tones = [ORANGE, YELLOW, SEA, WHITE, ROSE, GREEN, SKY, SKIN, NAVY, (232, 170, 120)]
        c = []
        for i in range(13):
            x, z = rng.uniform(0, 1), rng.uniform(0, 1)
            c.append((E1(x, z, rng.uniform(0.3, 0.9), rng.uniform(0.25, 1.1), rng.uniform(-50, 50)), tones[rng.integers(len(tones))]))
    painted(fine, w, [(q.intersection(frame), color) for q, color in c], d=0.03, mat=PAINT)


def gateway(b, fine, w, m, s, stone, brown):
    """The granite portal on Third Street: a deep round arch between two eight-sided turrets, its doors boarded up.

    Turrets, wall and vault from lidar returns, the arch from photographs of 2010 and 2023.
    """
    arch = lambda r, z0=-1.6: shapely.box(-r, z0, r, 4.75).union(shapely.Point(0, 4.75).buffer(r, quad_segs=9))
    block = shapely.Polygon([(-3.5, -1.5), (3.5, -1.5), (3.5, 6.65), (3.1, 7.0), (1.8, 7.0), (1.8, 7.55), (-1.8, 7.55), (-1.8, 7.0), (-3.1, 7.0), (-3.5, 6.65)])
    at = ((m, 0),)
    dim = dict(color=(118, 116, 114), mat=STONE)
    w.plate(b, block.difference(arch(1.95)), -0.4, 0.42, at=at, **stone)
    w.plate(b, arch(2.0).difference(arch(1.76)), -1.2, -0.4, at=at, **stone)
    w.plate(b, arch(1.8).difference(arch(1.56)), -2.0, -1.2, at=at, **dim)
    w.plate(b, arch(2.17, 2.4).difference(arch(1.95)).intersection(shapely.box(-3, 2.4, 3, 9)), 0.42, 0.5, at=at, color=(158, 156, 152), mat=STONE)
    w.boxes(b, [(m - 3.56, m - 1.95, -1.5, 2.4, 0.0, 0.52), (m + 1.95, m + 3.56, -1.5, 2.4, 0.0, 0.52)], skip="B", **stone)
    w.boxes(b, [(m - 1.8, m + 1.8, 7.0, 8.4, -0.65, 0.0)], skip="B", back=True, **stone)
    w.boxes(b, [(m - 1.95, m + 1.95, -1.5, 0.86, -2.0, 0.42)], skip="BLR", color=(176, 172, 164), mat=STONE)
    w.boxes(b, [(m - 3.5, m + 3.5, 5.6, 6.65, -0.45, -0.4)], skip="FB", back=True, **stone)
    # Turrets with ribs, and the vault behind the front, over the low roof.
    for x in (m - 2.46, m + 2.46):
        c = w.pts(x, 0, -0.38)
        b.lathe([(0.66, 6.6), (0.66, 7.0), (0.56, 7.15), (0.56, 8.72), (0.64, 8.8), (0.64, 9.0), (0.0, 9.5)], center=c, sides=8, **stone)
        for k in range(8):
            t = np.pi / 8 * (2 * k)
            q = (c[0] + 0.58 * np.cos(t), c[2] + 0.58 * np.sin(t))
            fine.box((q[0], c[1] + 8.05, q[1]), (0.13, 2.1, 0.13), yaw=-t, **stone)
    vault = shapely.Polygon([(-1.95, 5.6), (1.95, 5.6), (1.95, 6.3), (1.0, 7.05), (-1.0, 7.05), (-1.95, 6.3)])
    w.plate(b, vault, -2.2, -0.42, at=at, color=(140, 134, 126), mat=CONCRETE)
    w.boxes(b, [(m - 1.95, m + 1.95, 5.6, 6.5, -2.25, -2.2)], skip="FB", back=True, color=(140, 134, 126), mat=CONCRETE)
    # Doors, metal canopy, and terra cotta tracery with a wheel over it.
    w.plate(b, arch(1.6), -2.06, -2.0, at=at, color=(38, 36, 36), mat=GLASS)
    w.boxes(b, [(m - 1.8, m + 1.8, 4.3, 4.66, -2.0, 0.36)], skip="", color=(74, 76, 80), mat=PAINT)
    w.boxes(b, [(m + 0.1, m + 0.95, 0.86, 3.05, -2.0, -1.94), (m - 1.5, m - 0.1, 0.86, 2.9, -2.0, -1.95)], color=(206, 186, 138), mat=MATTE)
    w.boxes(b, [(m + 0.98, m + 1.5, 0.86, 3.0, -2.0, -1.95)], color=(70, 84, 106), mat=MATTE)
    w.boxes(b, [(m + x - 0.05, m + x + 0.05, 0.86, 4.3, -2.0, -1.92) for x in (-1.5, -0.05, 0.97, 1.5)] + [(m - 1.5, m + 1.5, 3.05, 3.17, -2.0, -1.92)], skip="B", color=(92, 78, 64), mat=PAINT)
    half = shapely.Point(0, 4.7).buffer(1.56, quad_segs=9).intersection(shapely.box(-2, 4.66, 2, 7))
    wheel = shapely.Point(0, 5.4)
    gaps = shapely.union_all([wheel.buffer(0.62, quad_segs=5).difference(wheel.buffer(0.42, quad_segs=5)), *(shapely.Polygon([(q * 0.72, 4.8), (q * 1.36, 4.8), (q * 0.86, 5.4)]) for q in (-1, 1))])
    w.plate(fine, half.difference(gaps), -2.0, -1.86, at=at, **brown)
    # A flag on a slanting pole.
    b.beam(w.pts(m, 8.4, -0.35), w.pts(m, 11.6, 2.9), 0.1, 0.1, color=(74, 72, 70), mat=PAINT)
    flag(fine, w.plan(m, 2.7), s.y(11.35), w=2.4, h=1.5, heading=-w.heading + np.pi)


def base(b, fine, s):
    """Brown terra cotta on grey granite, with Gothic piers; the shop windows are boarded and painted."""
    brown, stone, cream = dict(color=BASE, mat=CONCRETE), dict(color=GRANITE, mat=STONE), dict(color=CREAM, mat=CONCRETE)

    def second(w, e, n):
        """Second storey: windows with round shoulders, and a belt of quatrefoils over them."""
        for x in middles(e):
            for q in (-0.62, 0.62) if n > 1 else (0,):
                w.plate(b, rounded(x + q - 0.52, 6.75, x + q + 0.52, 8.7, 0.24, quad=2), 0.12, 0.14, color=(96, 96, 92), mat=PAINT)
                shut = (int(x * 3) + int(q * 5)) % 3 == 0  # some are boarded
                w.plate(b, rounded(x + q - 0.45, 6.82, x + q + 0.45, 8.62, 0.2, quad=2), 0.14, 0.145, color=(186, 158, 118) if shut else (40, 44, 48), mat=MATTE if shut else GLASS)
                w.boxes(fine, [(x + q - 0.45, x + q + 0.45, 7.72, 7.78, 0.14, 0.17)], color=(96, 96, 92), mat=PAINT)
        quads = shapely.box(-0.42, -0.24, 0.42, 0.24).difference(shapely.union_all([shapely.Point(0.12 * a, 0.09 * c).buffer(0.09, quad_segs=2) for a in (-1, 1) for c in (-1, 1)]))
        nq = int(w.length / 0.95)
        w.plate(fine, quads, 0.12, 0.2, at=[((k + 0.5) * w.length / nq, 9.0 - 0.02) for k in range(nq)], **brown)

    def shop(w, n, m, kinds, wide=1, ends=(1, 1)):
        """ends: 1 where the dressed front goes round the corner, 0 where a plain wall goes on beside it."""
        e = bays(n, w.length, m)
        over = lambda d: (-d * ends[0], w.length + d * ends[1])
        w.wall(b, *over(0.45), -2.5, 6.3, d=0.45, **brown)
        w.wall(b, *over(0.12), 6.3, 9.6, d=0.12, **cream)
        w.boxes(b, [(*over(0.45), 0.75, 6.3, 0, 0.45)], skip="FTB", **brown)
        w.boxes(b, [(*over(0.12), 6.3, 9.6, 0, 0.12)], skip="FTB", **cream)
        w.boxes(b, [(*over(0.6), 6.1, 6.45, 0, 0.62), (*over(0.45), 9.2, 9.45, 0, 0.45)], skip="", **brown)
        w.boxes(b, [(*over(0.6), -2.5, 0.75, 0, 0.6)], **stone)
        heads = e[::wide]
        for c in np.clip(heads, 0.7, w.length - 0.7):
            w.boxes(b, [(c - 0.62, c + 0.62, -2.5, 1.7, 0.4, 1.0)], **stone)
            w.boxes(b, [(c - 0.5, c + 0.5, 1.7, 6.7, 0.4, 0.88), (c - 0.2, c + 0.2, 1.7, 7.5, 0.8, 1.02)], **brown)
            for q, h in ((-0.36, 6.7), (0.0, 7.5), (0.36, 6.7)):
                tip(b, w, c + q, h, 0.16, 0.6, 0.95, 0.9, **brown)
        for i, (a, c) in enumerate(zip(heads, heads[1:])):
            mural(b, fine, _Shift(w, 0.46), max(a, 0.7) + 0.75, min(c, w.length - 0.7) - 0.75, 0.75, 5.1, kinds[i % len(kinds)], r=0.8)
        second(w, e, n)

    south = s.face((ENDS, SOUTH), (EAST, SOUTH))
    shop(south, 11, 1.2, ["a", "b", "c", "sun", "b", "a", "c", "b", "a", "c", "b"], ends=(1, 0))
    shop(s.face((ENDS, -13.2), (ENDS, SOUTH)), 2, 0.8, ["hat"], wide=2)
    shop(s.face((ENDS, NORTH), (ENDS, 12.9)), 2, 0.9, ["a"], wide=2)
    shop(s.face((-13.6, NORTH), (ENDS, NORTH)), 2, 0.7, ["c"], wide=2, ends=(0, 1))
    for p, q in (((W, -13.2), (ENDS, -13.2)), ((ENDS, 12.9), (W, 12.9))):  # the wing ends towards the gateway, over its roof
        w = s.face(p, q)
        w.wall(b, 0, w.length, 5.6, 9.6, d=0.12, **cream)
        w.boxes(b, [(0, w.length, 9.2, 9.45, 0, 0.45)], skip="", **brown)
    # Two older doorways near the alley: a white classical one and a small granite arch.
    x = EAST - ENDS
    south.boxes(b, [(x - 9.0, x - 5.2, -2.5, 5.9, 0.6, 1.0)], color=(226, 222, 210), mat=STONE)
    south.boxes(b, [(x - 9.3, x - 4.9, 5.3, 5.9, 0.6, 1.3)], skip="", color=(226, 222, 210), mat=STONE)
    south.boxes(b, [(x - 8.0, x - 6.2, -2.0, 3.2, 1.0, 1.02)], color=(52, 48, 46), mat=GLASS)
    south.boxes(b, [(x - 4.6, x - 1.2, -2.5, 4.9, 0.6, 1.05)], **stone)
    south.plate(b, shapely.box(x - 3.7, -2.0, x - 2.1, 2.2).union(shapely.Point(x - 2.9, 2.2).buffer(0.8, quad_segs=5)), 1.05, 1.07, color=(40, 38, 38))

    # Between the wing ends a low front with the main door; the tower's second storey looks over its roof.
    w = s.face((W, 12.9), (W, -13.2))
    w.wall(b, 0, w.length, 5.6, 9.6, d=0.12, **cream)
    w.boxes(b, [(0, w.length, 9.2, 9.45, 0, 0.45)], skip="", **brown)
    second(w, bays(7, w.length, 0.4), 7)
    w = s.face((ENDS, 12.9), (ENDS, -13.2))
    m = w.length / 2
    for p, q in ((0, m - 3.3), (m + 3.3, w.length)):
        w.wall(b, p, q, -1.5, 6.1, **brown)
        w.boxes(b, [(p, q, 5.85, 6.35, -0.4, 0.25)], skip="", back=True, **brown)
        w.boxes(b, [(p, q, -1.5, 0.75, 0, 0.12)], **stone)
        for x in (p + (q - p) * k for k in (0.3, 0.7)):
            w.boxes(b, [(x - 0.13, x + 0.13, 5.3, 6.6, 0.2, 0.4)], skip="", **brown)
            tip(b, w, x, 6.6, 0.13, 0.17, 0.43, 0.55, **brown)
    deck(b, s, [(ENDS, -13.2), (W, -13.2), (W, 12.9), (ENDS, 12.9)], 5.7, color=(140, 132, 120))
    mural(b, fine, _Shift(w, 0.02), 1.6, m - 4.3, 0.75, 5.0, "sun")
    mural(b, fine, _Shift(w, 0.02), m + 4.3, w.length - 1.6, 0.75, 5.0, "drum")
    for c in (0.6, m - 3.9, m + 3.9, w.length - 0.6):
        w.boxes(b, [(c - 0.38, c + 0.38, -1.5, 6.4, 0, 0.34), (c - 0.18, c + 0.18, 1.0, 7.0, 0.3, 0.5)], **brown)
        tip(b, w, c, 7.0, 0.18, 0.25, 0.5, 0.9, **brown)
    gateway(b, fine, w, m, s, stone, brown)
    # Bridge at the fifth floor to the next building, and a low link under it.
    s.box(b, -8.4, NORTH, -5.6, 27.6, 15.4, 19.2, skip=(), color=BUFF, mat=BRICK)
    s.box(b, -15.6, NORTH, -9.0, 27.6, -1.0, 5.6, color=(176, 166, 150), mat=BRICK)


class _Shift:
    """The same wall, moved out by a fixed distance."""

    def __init__(self, w, d):
        self.w, self.d = w, d

    def plate(self, b, shape, d0, d1, **kw):
        return self.w.plate(b, shape, d0 + self.d, d1 + self.d, **kw)


def build(b, fine, origin):
    s = Site("sterick", origin)
    s.start(b, fine)
    g = windows(b)
    lamps = top(b, fine, s, g)
    # The dusk photograph of March 2022 shows the side towards Third Street in warm light from below, dark above the crown's foot.
    west = s.face((W, V), (W, -V)).o, flood(s.y(18), s.y(97), 0.0010, 0.0007)
    first = len(b.p), len(fine.p)
    mansard(b, fine, s)
    for mesh, k in zip((b, fine), first):
        shine(mesh, k, [(p, 110) for p in lamps])
    tower(b, fine, s, g)
    wings(b, fine, s, g)
    base(b, fine, s)
    for mesh in (b, fine):
        wash(mesh, 0, *west)
        reflect(mesh)
    detail = "1930, Wyatt C. Hedrick, 29 stories. Empty since 1986 and bought for renovation in 2023. The lights on its crown were repaired that autumn."
    wing = [(ENDS, SOUTH), (EAST, SOUTH), (EAST, NORTH), (ENDS, NORTH)]
    places = [s.place("Sterick Building", detail, wing, 47.0, key="sterick_wings"), s.place("Sterick Building", detail, [(W, -20.1), (E, -20.1), (E, 20.1), (W, 20.1)], 108.5)]
    return places, [s.world.ring(*wing)]
